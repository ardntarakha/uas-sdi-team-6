import re
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs" / "laporan-final-soundgear.md"
OUT = ROOT / "docs" / "Laporan_Final_Project_SDI_Kelompok6_20261218.docx"
SCREENSHOTS = ROOT / "docs" / "evidence" / "screenshots"
NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
NS_PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"

def clean(s):
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", s)
    return s.replace("**", "").replace("`", "").strip()

def p_xml(text, style=None, align=None, bold=False, keep=False):
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    if keep:
        ppr.append('<w:keepNext/>')
    pp = f'<w:pPr>{"".join(ppr)}</w:pPr>' if ppr else ""
    rpr = '<w:rPr><w:b/></w:rPr>' if bold else ""
    return f'<w:p>{pp}<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'

def table_xml(rows):
    n = max(len(row) for row in rows)
    width = 9360 // n
    out = ['<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblBorders>'
           '<w:top w:val="single" w:sz="4" w:color="B7C8BE"/><w:left w:val="single" w:sz="4" w:color="B7C8BE"/>'
           '<w:bottom w:val="single" w:sz="4" w:color="B7C8BE"/><w:right w:val="single" w:sz="4" w:color="B7C8BE"/>'
           '<w:insideH w:val="single" w:sz="4" w:color="D9E3DD"/><w:insideV w:val="single" w:sz="4" w:color="D9E3DD"/>'
           '</w:tblBorders></w:tblPr><w:tblGrid>' + ''.join(f'<w:gridCol w:w="{width}"/>' for _ in range(n)) + '</w:tblGrid>']
    for ri, row in enumerate(rows):
        out.append('<w:tr>')
        for value in row:
            shade = '<w:shd w:fill="183A2D"/>' if ri == 0 else ''
            color = '<w:color w:val="FFFFFF"/>' if ri == 0 else ''
            text = clean(value)
            out.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}<w:vAlign w:val="center"/></w:tcPr>'
                       f'<w:p><w:pPr><w:spacing w:after="35"/></w:pPr><w:r><w:rPr>{color}<w:sz w:val="18"/></w:rPr>'
                       f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p></w:tc>')
        for _ in range(n-len(row)):
            out.append('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/></w:tcPr><w:p/></w:tc>' % width)
        out.append('</w:tr>')
    out.append('</w:tbl>')
    return ''.join(out)

def image_xml(rid, img_path):
    raw = img_path.read_bytes()
    w, h = struct.unpack('>II', raw[16:24])
    maxw, maxh = 6.1 * 914400, 5.0 * 914400
    scale = min(maxw / w, maxh / h)
    cx, cy = int(w * scale), int(h * scale)
    name = escape(img_path.name)
    return (f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{rid[3:]}" name="{name}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="{NS_PIC}"><pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')

def append_screenshot_appendix(body, images):
    rendered = {f"{n:02d}-" for n in range(31, 36)}
    files = sorted(SCREENSHOTS.glob("*.png"), key=lambda p: p.name.lower())
    for index, img in enumerate(files):
        if index:
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        caption = "Rendered measurement output" if any(img.name.startswith(prefix) for prefix in rendered) else "Screenshot evidence"
        body.append(p_xml(f"{img.stem.replace('-', ' ')} — {caption}", "Heading2", "center", keep=True))
        rid = f'rId{len(images)+3}'
        images.append((rid, img))
        body.append(image_xml(rid, img))

lines = MD.read_text(encoding='utf-8').splitlines()
body, images, rels = [], [], []
i = 0
while i < len(lines):
    line = lines[i].strip()
    if not line:
        i += 1; continue
    if line == "[[SCREENSHOT_APPENDIX]]":
        append_screenshot_appendix(body, images)
        i += 1; continue
    if line.startswith('|'):
        rows = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            row = [c.strip() for c in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-{2,}:?', c.replace(' ', '')) for c in row):
                rows.append(row)
            i += 1
        if rows:
            body.append(table_xml(rows))
        continue
    if line.startswith('!['):
        m = re.match(r'!\[[^]]*\]\(([^)]+)\)', line)
        if m:
            img = (MD.parent / m.group(1)).resolve()
            if img.exists():
                rid = f'rId{len(images)+3}'
                images.append((rid, img))
                body.append(image_xml(rid, img))
        i += 1; continue
    if line.startswith('# '):
        body.append(p_xml(clean(line[2:]), 'Title', 'center', keep=True)); i += 1; continue
    if line.startswith('## '):
        if line.lower().startswith('## lampiran'):
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        body.append(p_xml(clean(line[3:]), 'Heading1', keep=True)); i += 1; continue
    if line.startswith('### '):
        body.append(p_xml(clean(line[4:]), 'Heading2', keep=True)); i += 1; continue
    if line.startswith('---'):
        i += 1; continue
    if re.match(r'^\d+\.\s', line):
        body.append(p_xml(clean(line), 'ListParagraph')); i += 1; continue
    if line.startswith('- '):
        body.append(p_xml('•  ' + clean(line[2:]), 'ListParagraph')); i += 1; continue
    body.append(p_xml(clean(line)))
    i += 1

body_xml = ''.join(body) + ('<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="760" w:right="820" w:bottom="850" w:left="820" w:header="420" w:footer="420" w:gutter="0"/></w:sectPr>')
document = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="{NS_W}" xmlns:r="{NS_R}" xmlns:a="{NS_A}" xmlns:wp="{NS_WP}" xmlns:pic="{NS_PIC}"><w:body>{body_xml}</w:body></w:document>'''
styles = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{NS_W}">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:sz w:val="20"/><w:color w:val="23312A"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:rFonts w:ascii="Aptos Display" w:hAnsi="Aptos Display"/><w:b/><w:sz w:val="32"/><w:color w:val="163D2C"/></w:rPr><w:pPr><w:spacing w:before="120" w:after="120"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:rPr><w:b/><w:sz w:val="26"/><w:color w:val="176B43"/></w:rPr><w:pPr><w:keepNext/><w:spacing w:before="180" w:after="70"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:rPr><w:b/><w:sz w:val="22"/><w:color w:val="183A2D"/></w:rPr><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="50"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="420"/><w:spacing w:after="50"/></w:pPr></w:style>
</w:styles>'''
footer = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="{NS_W}"><w:p><w:pPr><w:jc w:val="right"/></w:pPr><w:r><w:rPr><w:color w:val="607267"/><w:sz w:val="16"/></w:rPr><w:t>SoundGear | Laporan Final Project SDI  •  Halaman </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>'''
rels_doc = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>']
for rid, img in images:
    rels_doc.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{img.name}"/>')
rels_doc_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(rels_doc)+'</Relationships>'
content_types = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>','<Default Extension="xml" ContentType="application/xml"/>','<Default Extension="png" ContentType="image/png"/>','<Default Extension="jpg" ContentType="image/jpeg"/>','<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>','<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>','<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>']
ct_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+''.join(content_types)+'</Types>'
root_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'

OUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', ct_xml)
    z.writestr('_rels/.rels', root_rels)
    z.writestr('word/document.xml', document)
    z.writestr('word/styles.xml', styles)
    z.writestr('word/footer1.xml', footer)
    z.writestr('word/_rels/document.xml.rels', rels_doc_xml)
    for _, img in images:
        z.write(img, f'word/media/{img.name}')
print(f'Created {OUT} ({OUT.stat().st_size} bytes; {len(images)} embedded screenshots)')
