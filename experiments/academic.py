"""Render a common, editable Vietnamese report source to A4 PDF and DOCX."""

import json
from pathlib import Path

import matplotlib
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

W, H = A4
GREEN = "#086554"
INK = "#14333B"
GRAY = "#46656B"
for face, suffix in [("DV", ""), ("DB", "-Bold")]:
    pdfmetrics.registerFont(
        TTFont(
            face,
            str(Path(matplotlib.get_data_path()) / "fonts/ttf" / ("DejaVuSans" + suffix + ".ttf")),
        )
    )


def pages(source, meta):
    blocks = []
    indexes = {"!": [], "@": []}
    for i, s in enumerate(source.read_text(encoding="utf-8-sig").strip().split("\n# "), 1):
        title, *lines = s.splitlines()
        block = []
        for line in lines:
            if not line:
                continue
            if line[0] in indexes:
                key, label = line[1:].split(" ", 1)
                idx = indexes[line[0]]
                caption = ("Hình" if line[0] == "!" else "Bảng") + f" {len(idx) + 1}. " + label
                idx.append((caption, i))
                block.append((line[0], key, caption))
            elif line == "%cover":
                block.append("**" + "   •   ".join(m["name"] for m in meta["members"]))
                if meta.get("group"):
                    block.append("Nhóm " + meta["group"])
            elif line == "%members":
                for j, m in enumerate(meta["members"], 1):
                    block.append(f"**{j}. {m['name']}")
                    block.append(m["role"])
            else:
                block.append(line)
        blocks.append((title.lstrip("# "), block))
    for _, b in blocks:
        for tag, rows in [
            ("%contents", [(t, i) for i, (t, _) in enumerate(blocks, 1)]),
            ("%figures", indexes["!"]),
            ("%tables", indexes["@"]),
        ]:
            if tag in b:
                j = b.index(tag)
                b[j : j + 1] = [f"~{n:02d}     {t}" for t, n in rows]
    return blocks


def render(source, meta, assets, target, draft=True):
    blocks = pages(source, meta)
    tables = json.loads((assets / "tables.json").read_bytes())
    c = Canvas(str(target.with_suffix(".pdf")), pagesize=A4)
    c.setAuthor("AgriLeaf")
    c.setTitle(source.stem + " • CSE456")
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = section.right_margin = Mm(19)
    section.top_margin = section.bottom_margin = Mm(19)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.1
    normal.paragraph_format.widow_control = True
    header = "AGRILEAF    /    CSE456" + (
        "     DRAFT" if draft else "     NHÓM " + meta.get("group", "")
    )
    section.header.paragraphs[0].text = header
    foot = section.footer.paragraphs[0]
    foot.add_run(header + "   •   ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    foot._p.append(field)

    def line(s, x, y, size=10.5, col=INK, font="DV"):
        if pdfmetrics.stringWidth(s, font, size) > W - 39 - x:
            raise ValueError((i, s))
        c.setFont(font, size)
        c.setFillColor(col)
        c.drawString(x, y, s)

    for i, (title, block) in enumerate(blocks, 1):
        c.bookmarkPage(str(i))
        c.addOutlineEntry(title, str(i))
        line(header, 48, 797, 9, GREEN, "DB")
        line(f"{i:02d}   /   {len(blocks):02d}", 492, 797, 9, GRAY)
        c.setStrokeColor("#AACCC2")
        c.line(48, 783, 547, 783)
        c.line(48, 51, 547, 51)
        line(header, 48, 33, 8, GRAY)
        y = 752
        heading = doc.add_heading(title, level=1)
        heading.paragraph_format.page_break_before = i > 1
        heading.paragraph_format.space_before = Pt(0)
        for row in simpleSplit(title, "DB", 20, 493):
            line(row, 48, y, 20, INK, "DB")
            y -= 27
        y -= 7
        for b in block:
            if isinstance(b, tuple):
                kind, key, cap = b
                if kind == "!":
                    path = assets / (key + ".png")
                    with Image.open(path) as img:
                        w, h = img.size
                    scale = min(487 / w, 284 / h)
                    ww, hh = w * scale, h * scale
                    c.drawImage(str(path), (W - ww) / 2, y - hh, ww, hh)
                    y -= hh + 14
                    doc.add_picture(str(path), width=Pt(ww * 0.94))
                    doc.paragraphs[-1].alignment = 1
                line(cap, 48, y, 9, GREEN, "DB")
                doc.add_paragraph(cap, style="Caption").paragraph_format.keep_with_next = (
                    kind == "@"
                )
                y -= 19
                if kind == "@":
                    data = tables[key]
                    widths = [
                        max(pdfmetrics.stringWidth(str(v), "DB", 9) for v in column) + 18
                        for column in zip(*data)
                    ]
                    width = sum(widths)
                    widths = [v * 498 / width for v in widths]
                    table = doc.add_table(rows=0, cols=len(widths))
                    table.style = "Light Shading Accent 1"
                    table.autofit = False
                    for column, w in zip(table.columns, widths):
                        column.width = Pt(w * 0.95)
                    for j, row in enumerate(data):
                        c.setFillColor(GREEN if not j else ("#E8F3EF" if j % 2 else "#F5F8F7"))
                        c.rect(48, y - 14, 498, 20, stroke=0, fill=1)
                        x = 48
                        for cell, w, v in zip(table.add_row().cells, widths, row, strict=True):
                            cell.width = Pt(w * 0.95)
                            f = "DB" if not j else "DV"
                            size = min(9, (w - 11) / max(0.1, pdfmetrics.stringWidth(str(v), f, 1)))
                            assert size >= 7, (i, key, w, v)
                            line(str(v), x + 5, y - 7, size, "white" if not j else INK, f)
                            cell.paragraphs[0].add_run(str(v)).font.size = Pt(size)
                            x += w
                        y -= 20
                    y -= 12
                continue
            sub = b.startswith("**")
            compact = b.startswith("~")
            formula = b.startswith("=")
            b = b[2:] if sub else b[1:] if compact or formula else b
            font = "DB" if sub else "DV"
            size = 12 if sub else 9 if compact else 10.5
            color = GREEN if sub or formula else INK
            p = doc.add_paragraph()
            if sub:
                p.style = "Heading 2"
            if compact:
                p.paragraph_format.space_after = Pt(1)
            if formula:
                math = OxmlElement("m:oMath")
                mr = OxmlElement("m:r")
                mt = OxmlElement("m:t")
                mt.text = b
                mr.append(mt)
                math.append(mr)
                p._p.append(math)
            run = p.add_run("" if formula else b)
            run.font.color.rgb = RGBColor.from_string(color[1:])
            run.font.size = Pt(size)
            if formula:
                run.font.name = "DejaVu Sans"
            for row in simpleSplit(b, font, size, 496):
                line(row, 48, y, size, color, font)
                y -= 16 if not compact else 13
            y -= 1 if compact else 7
        if y < 48:
            raise ValueError((i, title, y))
        c.showPage()
    c.save()
    doc.save(target.with_suffix(".docx"))
    return len(blocks)
