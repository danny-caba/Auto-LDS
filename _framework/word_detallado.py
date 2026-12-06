"""
word_detallado.py - motor reutilizable para armar el Word de EVIDENCIA DETALLADA de un caso (sin dependencias: zipfile).
Origen: PR000379 / MS024706-SP4 (06/12/2026). Expone Doc (imagen/guardar), par, run, tabla.
Uso: from word_detallado import Doc, par, run, tabla ; ver MS024706-SP4/generar_word_detallado.py
"""
import struct, zipfile
from xml.sax.saxutils import escape

# ------------------------------------------------------------------------------------------ helpers docx
EMU = 914400
ANCHO_MAX_IN = 7.0
ALTO_MAX_IN = 8.0
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')


def _estilo(id_, nombre, size, color="1F4E78", bold=True, antes=0, despues=80, extra=""):
    return (f'<w:style w:type="paragraph" w:styleId="{id_}"><w:name w:val="{nombre}"/><w:basedOn w:val="Normal"/>'
            f'<w:pPr>{extra}<w:spacing w:before="{antes}" w:after="{despues}"/></w:pPr>'
            f'<w:rPr>{"<w:b/>" if bold else ""}<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr></w:style>')


STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
          '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="21"/></w:rPr></w:rPrDefault></w:docDefaults>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:spacing w:after="80"/></w:pPr></w:style>'
          + _estilo("Title", "Title", 40, despues=60)
          + _estilo("Heading1", "heading 1", 30, antes=280, despues=100, extra='<w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="2" w:color="1F4E78"/></w:pBdr>')
          + _estilo("Heading2", "heading 2", 25, color="2E75B6", antes=200, despues=80, extra="<w:keepNext/>")
          + _estilo("Caption", "caption", 20, color="404040", bold=False, antes=40, despues=40, extra="<w:keepNext/>")
          + '</w:styles>')


def run(texto, b=False, color=None, i=False, size=None):
    pr = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + (f'<w:color w:val="{color}"/>' if color else "") + (f'<w:sz w:val="{size}"/>' if size else "")
    pr = f"<w:rPr>{pr}</w:rPr>" if pr else ""
    return f'<w:r>{pr}<w:t xml:space="preserve">{escape(texto)}</w:t></w:r>'


def par(texto="", estilo=None, runs=None, ind=None, keep=False):
    ppr = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") + ("<w:keepNext/>" if keep else "") + (f'<w:ind w:left="{ind}" w:hanging="260"/>' if ind else "")
    ppr = f"<w:pPr>{ppr}</w:pPr>" if ppr else ""
    return f"<w:p>{ppr}{runs if runs is not None else run(texto)}</w:p>"


def tabla(filas, anchos, cabecera=True, sombra="DEEAF6"):
    x = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>' + "".join(
        f'<w:{l} w:val="single" w:sz="4" w:space="0" w:color="9DB2C8"/>' for l in ("top", "left", "bottom", "right", "insideH", "insideV"))
         + '</w:tblBorders><w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
         + "".join(f'<w:gridCol w:w="{a}"/>' for a in anchos) + "</w:tblGrid>"]
    for n, f in enumerate(filas):
        cab = cabecera and n == 0
        x.append("<w:tr>" + ("<w:trPr><w:tblHeader/></w:trPr>" if cab else ""))
        for c, a in zip(f, anchos):
            sh = f'<w:shd w:val="clear" w:color="auto" w:fill="{sombra}"/>' if cab else ""
            colr, txt = None, c
            if isinstance(c, tuple):
                txt, colr = c
            x.append(f'<w:tc><w:tcPr><w:tcW w:w="{a}" w:type="dxa"/>{sh}</w:tcPr>'
                     + par(runs=run(str(txt), b=cab, color=colr, size=19)) + "</w:tc>")
        x.append("</w:tr>")
    x.append("</w:tbl>")
    return "".join(x) + par("")


def tam_png(ruta):
    with open(ruta, "rb") as f:
        d = f.read(33)
    return struct.unpack(">II", d[16:24])


class Doc:
    def __init__(self):
        self.cuerpo, self.rels, self.medias, self.n = [], [], [], 0

    def add(self, x):
        self.cuerpo.append(x)

    def imagen(self, ruta):
        self.n += 1
        i = self.n
        w, h = tam_png(ruta)
        wi, hi = w / 96, h / 96
        k = min(1, ANCHO_MAX_IN / wi, ALTO_MAX_IN / hi)
        cx, cy = int(wi * k * EMU), int(hi * k * EMU)
        nm = f"image{i}.png"
        self.rels.append(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{nm}"/>')
        self.medias.append((f"word/media/{nm}", ruta))
        self.add(f'<w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="4" w:space="1" w:color="BFBFBF"/><w:left w:val="single" w:sz="4" w:space="1" w:color="BFBFBF"/>'
                 f'<w:bottom w:val="single" w:sz="4" w:space="1" w:color="BFBFBF"/><w:right w:val="single" w:sz="4" w:space="1" w:color="BFBFBF"/></w:pBdr></w:pPr>'
                 f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
                 f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{i}" name="{nm}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                 f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{i}" name="{nm}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rId{i+1}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                 f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
                 f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')

    def guardar(self, destino):
        body = "".join(self.cuerpo)
        doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{body}'
               '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1000" w:right="1000" w:bottom="1000" w:left="1000"/></w:sectPr></w:body></w:document>')
        rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1000" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                + "".join(self.rels) + "</Relationships>")
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", CT)
            z.writestr("_rels/.rels", RELS)
            z.writestr("word/document.xml", doc)
            z.writestr("word/_rels/document.xml.rels", rels)
            z.writestr("word/styles.xml", STYLES)
            for nm, ruta in self.medias:
                z.write(ruta, nm)


