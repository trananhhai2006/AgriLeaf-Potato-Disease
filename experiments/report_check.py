"""Cross-check every page, table and caption against the actual deliverables."""
import json,sys
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from docx import Document
from PIL import Image
from experiments.academic import pages

sys.path.append('outputs/audit26/tools')
import pymupdf

def norm(s):
    return ''.join(s.split()).replace('−','-')

def check(folder):
    archive=next(folder.glob('*.zip'))
    root=folder/archive.stem
    meta=json.loads(Path('submission.json').read_bytes())
    tables=json.loads((root/'docs/tables.json').read_bytes())
    report=[]
    for pdf,source in [(next(root.glob('BaoCao*.pdf')),Path('docs/audit/REPORT_SOURCE.md')),(root/'docs/OnTap.pdf',Path('docs/LIVE_TUNING_CHEATSHEET.md'))]:
        with ZipFile(archive) as z:
            assert not z.testzip()
            for f in [pdf,pdf.with_suffix('.docx')]:
                assert f.read_bytes()==z.read(f.relative_to(folder).as_posix())
        doc=Document(pdf.with_suffix('.docx'))
        with ZipFile(pdf.with_suffix('.docx')) as z:
            xml=ET.fromstring(z.read('word/document.xml'))
        word=norm(''.join(el.text or '' for el in xml.iter() if el.tag.endswith('}t')))
        blocks=pages(source,meta)
        d=pymupdf.open(pdf)
        assert len(d)==len(blocks)==len(d.get_toc())
        sheet=Image.new("RGB",(6*162,((len(d)+5)//6)*228),"#ccdbd6")
        fig=table=0
        missing=[]
        for i,(title,lines) in enumerate(blocks):
            page=d[i]
            t=norm(page.get_text())
            assert abs(page.rect.width-595)<1 and abs(page.rect.height-842)<1
            assert "�" not in t and "□" not in t and title==d.get_toc()[i][1]
            assert all(x[0]>=0 and x[2]<596 and x[1]>0 and x[3]<843 for x in page.get_text('blocks'))
            content=[title]
            for line in lines:
                if isinstance(line,tuple):
                    kind,key,caption=line
                    content.append(caption)
                    if kind=='!':fig+=1
                    else:
                        rows=[[cell.text for cell in row.cells] for row in doc.tables[table].rows]
                        assert tables[key]==rows
                        content.extend(s for row in rows for s in row)
                        table+=1
                else:content.append(line.lstrip('*~='))
            for item in content:
                if norm(item) not in t or norm(item) not in word:
                    missing.append((i+1,item[:60],norm(item) in t,norm(item) in word))
            pix=page.get_pixmap(matrix=pymupdf.Matrix(1.4,1.4))
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            im.save(folder/(pdf.stem+f'_{i+1:02d}.png'))
            im.thumbnail((158,224))
            sheet.paste(im,((i%6)*162,(i//6)*228))
        assert fig==len(doc.inline_shapes) and table==len(doc.tables)
        sheet.save(folder/(pdf.stem+'_all.png'))
        report.append(dict(file=pdf.name,sha256=sha256(pdf.read_bytes()).hexdigest(),pages=len(d),figures=fig,tables=table,differences=missing))
    (folder/'pages.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    for r in report:print(r['file'],r['pages'],r['figures'],r['tables'],len(r['differences']),r['differences'][:4])
    assert all(not r['differences'] for r in report)

if __name__=='__main__':check(Path(sys.argv[1]))
