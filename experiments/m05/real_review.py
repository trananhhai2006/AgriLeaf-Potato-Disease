"""Build a local, provenance-preserving visual review queue from PlantVillage."""

from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np

from modules.m01_quality import rgb_to_gray
from modules.m02_point_piecewise import process_image
from modules.m03_histogram import process_histogram
from modules.m04_spatial_filter import process_spatial
from modules.m05_frequency import process_frequency

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARCHIVE = ROOT.parent / "archive.zip"
DEFAULT_OUTPUT = ROOT / "outputs/research/m05/real_review"
CLASSES = ("Potato___Early_blight", "Potato___Late_blight", "Potato___healthy")
EXPECTED_IMAGES = 2152


def _save_rgb(path: Path, image: np.ndarray) -> None:
    if not cv2.imwrite(str(path), cv2.cvtColor(image, cv2.COLOR_RGB2BGR)):
        raise OSError(f"Cannot write review image: {path}")


def _mask_overlay(image: np.ndarray, leaf: np.ndarray, lesion: np.ndarray) -> np.ndarray:
    overlay = image.copy()
    contours, _ = cv2.findContours(
        leaf.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    cv2.drawContours(overlay, contours, -1, (0, 255, 0), 1)
    contours, _ = cv2.findContours(
        lesion.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    cv2.drawContours(overlay, contours, -1, (255, 0, 0), 1)
    return overlay


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _card(row: dict) -> str:
    uid = html.escape(row["image_id"])
    label = html.escape(row["label"].replace("Potato___", ""))
    label_value = html.escape(row["label"])
    asset = html.escape(row.get("asset_prefix", row["image_id"]))
    reasons = html.escape(", ".join(json.loads(row["review_reasons"])))
    peaks = html.escape(row["peak_summary"])
    group = html.escape(row["queue_group"])
    return f"""
    <article class="card" data-id="{uid}" data-label="{label_value}" data-group="{group}"
      data-reasons="{html.escape(row["review_reasons"])}"
      data-filter="{html.escape(row["selected_filter"])}" data-peaks="{peaks}">
      <header><strong>{label}</strong><code>{uid}</code>
        <span class="flags">{group}</span></header>
      <p>Review reasons: {reasons or "none reported"}</p>
      <p>Detected peak summary: {peaks or "none"}</p>
      <div class="images">
        <figure><img loading="lazy" src="assets/{asset}_input.png"><figcaption>M4 output / M5 input</figcaption></figure>
        <figure><img loading="lazy" src="assets/{asset}_spectrum.png"><figcaption>M5 spectrum</figcaption></figure>
        <figure><img loading="lazy" src="assets/{asset}_masks.png"><figcaption>Leaf outline (green), candidate outline (red)</figcaption></figure>
        <figure><img loading="lazy" src="assets/{asset}_output.png"><figcaption>M5 output ({html.escape(row["selected_filter"])})</figcaption></figure>
      </div>
      <label>Manual review outcome
        <select class="outcome">
          <option value="">Not reviewed</option>
          <option value="preserve">Preserve / no visible periodic artifact</option>
          <option value="suspected_periodic">Suspected periodic artifact</option>
          <option value="visible_damage">Visible detail/color damage</option>
          <option value="expert_review">Needs expert review</option>
          <option value="uncertain">Cannot determine</option>
        </select>
      </label>
      <label>Notes<textarea class="notes" rows="2" placeholder="Optional visual observations"></textarea></label>
    </article>"""


def _write_gallery(path: Path, rows: list[dict], report: dict) -> None:
    content = "\n".join(_card(row) for row in rows)
    title = (
        "M5 real-image review queue · "
        f"{report['review_required']} review-required, "
        f"{report['spectral_uncertainty']} spectrally uncertain"
    )
    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body{{font:15px system-ui,sans-serif;margin:1rem;background:#f4f6f8;color:#20252b}}
.sticky{{position:sticky;top:0;background:#fff;padding:1rem;z-index:2;border-bottom:1px solid #ccd}}
.card{{background:#fff;margin:1rem 0;padding:1rem;border:1px solid #ccd;border-radius:8px}}
header,.images{{display:flex;gap:1rem;align-items:center;flex-wrap:wrap}}
header{{justify-content:space-between}} code{{font-size:.9rem}} figure{{margin:0;flex:1 1 240px}}
img{{width:100%;max-width:360px;height:auto;background:#222}} figcaption{{font-size:.85rem}}
label{{display:inline-flex;flex-direction:column;gap:.3rem;margin:.7rem 1rem .2rem 0}}
textarea{{min-width:320px}} select,textarea,button{{font:inherit;padding:.4rem}}
.flags{{background:#ffe8b0;border-radius:4px;padding:.2rem .5rem}}
.filtered{{display:none}} .count{{font-weight:600}}
</style></head><body>
<section class="sticky">
<h1>{html.escape(title)}</h1>
<p>This is a decision-support review aid, not a disease diagnosis or expert annotation.
The plant class shown is the dataset label. Review each image and spectrum, save notes,
then export your decisions as CSV. Reviews are stored in this browser until exported.</p>
<label>Show queue
<select id="filter"><option value="all">All queued cases</option>
<option value="review_required">Review required</option>
<option value="spectral_uncertainty">Spectral uncertainty</option></select></label>
<span class="count" id="count"></span>
<button id="export">Download review CSV</button>
</section>
{content}
<script>
const prefix="agrileaf-m05-review-v1:";
const cards=[...document.querySelectorAll(".card")];
for(const card of cards){{
  const key=prefix+card.dataset.id, saved=JSON.parse(localStorage.getItem(key)||"{{}}");
  card.querySelector(".outcome").value=saved.outcome||"";
  card.querySelector(".notes").value=saved.notes||"";
  const save=()=>localStorage.setItem(key,JSON.stringify({{
    outcome:card.querySelector(".outcome").value,
    notes:card.querySelector(".notes").value
  }}));
  card.querySelector(".outcome").addEventListener("change",save);
  card.querySelector(".notes").addEventListener("input",save);
}}
const filter=document.querySelector("#filter");
function refresh(){{
  let shown=0;
  for(const card of cards){{
    const visible=filter.value==="all"||card.dataset.group.split(",").includes(filter.value);
    card.classList.toggle("filtered",!visible); if(visible)shown++;
  }}
  document.querySelector("#count").textContent=`Showing ${{shown}} / ${{cards.length}} queued cases`;
}}
filter.addEventListener("change",refresh); refresh();
document.querySelector("#export").addEventListener("click",()=>{{
  const quote=value=>'"'+String(value??"").replaceAll('"','""')+'"';
  const lines=[["image_id","label","queue_group","review_reasons","selected_filter",
    "peak_summary","manual_outcome","notes"].join(",")];
  for(const card of cards){{
    const saved=JSON.parse(localStorage.getItem(prefix+card.dataset.id)||"{{}}");
    const values=[card.dataset.id,card.dataset.label,card.dataset.group,
      card.dataset.reasons,card.dataset.filter,card.dataset.peaks,
      saved.outcome||"",saved.notes||""];
    lines.push(values.map(quote).join(","));
  }}
  const blob=new Blob(["\\ufeff"+lines.join("\\r\\n")],{{type:"text/csv;charset=utf-8"}});
  const link=document.createElement("a");link.href=URL.createObjectURL(blob);
  link.download="m05_real_image_review.csv";link.click();URL.revokeObjectURL(link.href);
}});
</script></body></html>"""
    path.write_text(document, encoding="utf-8")


def build(archive: Path, output: Path) -> dict:
    if not archive.is_file():
        raise FileNotFoundError(f"PlantVillage ZIP not found: {archive}")
    cv2.setNumThreads(1)
    output.mkdir(parents=True, exist_ok=True)
    assets = output / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as source:
        members = sorted(
            path
            for path in source.namelist()
            if "/plantvillage dataset/color/" in path and path.lower().endswith(".jpg")
        )
        if len(members) != EXPECTED_IMAGES:
            raise ValueError(f"Expected {EXPECTED_IMAGES} color images, found {len(members)}")
        rows = []
        seen_ids = set()
        class_counts = {label: 0 for label in CLASSES}
        totals = {
            "images": 0,
            "review_required": 0,
            "spectral_uncertainty": 0,
            "periodic_detected": 0,
            "filter_applied": 0,
            "images_with_raw_peaks": 0,
            "inherited_review": 0,
        }
        for index, member in enumerate(members, 1):
            label = Path(member).parent.name
            if label not in CLASSES:
                raise ValueError(f"Unexpected dataset class in archive: {label}")
            encoded = np.frombuffer(source.read(member), dtype=np.uint8)
            bgr = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
            if bgr is None:
                raise ValueError(f"Cannot decode source image: {member}")
            image = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            m2 = process_image(image)
            leaf, lesion = m2["leaf_mask"], m2["lesion_mask"]
            m3 = process_histogram(m2["rgb"], leaf, lesion, m2)
            m4 = process_spatial(m3["rgb"], leaf, lesion, m3)
            m5 = process_frequency(m4["rgb"], leaf, lesion, m4)
            uid = m5["image_id"]
            if not isinstance(uid, str) or not uid:
                raise ValueError(f"Missing stable image ID for {member}")
            if uid in seen_ids:
                raise ValueError(f"Duplicate image ID in dataset: {uid}")
            seen_ids.add(uid)
            class_counts[label] += 1
            totals["images"] += 1
            totals["review_required"] += int(m5["review_required"])
            totals["spectral_uncertainty"] += int(m5["spectral_uncertainty"])
            totals["periodic_detected"] += int(bool(m5["periodic_noise_detected"]))
            totals["filter_applied"] += int(m5["selected_filter"] != "identity")
            totals["images_with_raw_peaks"] += int(bool(m5["spectral_peaks"]))
            totals["inherited_review"] += int(m5["inherited_review"])
            if m5["review_required"] or m5["spectral_uncertainty"]:
                group = []
                if m5["review_required"]:
                    group.append("review_required")
                if m5["spectral_uncertainty"]:
                    group.append("spectral_uncertainty")
                asset_prefix = uid
                _save_rgb(assets / f"{uid}_input.png", m4["rgb"])
                _save_rgb(assets / f"{uid}_output.png", m5["rgb"])
                _save_rgb(assets / f"{uid}_masks.png", _mask_overlay(m4["rgb"], leaf, lesion))
                if not cv2.imwrite(
                    str(assets / f"{uid}_spectrum.png"), m5["spectrum"]
                ):
                    raise OSError(f"Cannot write spectrum for {uid}")
                peaks = [
                    {
                        "frequency": [round(p["fy"], 5), round(p["fx"], 5)],
                        "amplitude": round(p["amplitude"], 3),
                        "phase": round(p["phase"], 3),
                        "coverage": round(p["coverage"], 3),
                    }
                    for p in m5["spectral_peaks"]
                ]
                rows.append(
                    {
                        "image_id": uid,
                        "label": label,
                        "source_path": member,
                        "asset_prefix": asset_prefix,
                        "queue_group": ",".join(group),
                        "inherited_review": m5["inherited_review"],
                        "review_required": m5["review_required"],
                        "review_reasons": json.dumps(m5["review_reasons"], ensure_ascii=False),
                        "spectral_uncertainty": m5["spectral_uncertainty"],
                        "periodic_noise_detected": m5["periodic_noise_detected"],
                        "selected_filter": m5["selected_filter"],
                        "peak_summary": json.dumps(peaks, ensure_ascii=False),
                        "manual_outcome": "",
                        "notes": "",
                    }
                )
            if index % 100 == 0:
                print(f"{index}/{len(members)}", flush=True)

    if totals["images"] != EXPECTED_IMAGES:
        raise ValueError(f"Processed {totals['images']} images, expected {EXPECTED_IMAGES}")
    expected_classes = {
        "Potato___Early_blight": 1000,
        "Potato___Late_blight": 1000,
        "Potato___healthy": 152,
    }
    if class_counts != expected_classes:
        raise ValueError(f"Unexpected PlantVillage class counts: {class_counts}")
    fields = [
        "image_id",
        "label",
        "source_path",
        "queue_group",
        "inherited_review",
        "review_required",
        "review_reasons",
        "spectral_uncertainty",
        "periodic_noise_detected",
        "selected_filter",
        "peak_summary",
        "manual_outcome",
        "notes",
    ]
    rows.sort(key=lambda row: (row["label"], row["image_id"]))
    _write_csv(output / "review_queue.csv", rows, fields)
    report = {
        **totals,
        "queued_images": len(rows),
        "class_counts": class_counts,
        "real_image_review": "PENDING HUMAN REVIEW",
        "source_archive": archive.name,
    }
    (output / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    _write_gallery(output / "review_gallery.html", rows, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Review gallery: {output / 'review_gallery.html'}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.archive.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
