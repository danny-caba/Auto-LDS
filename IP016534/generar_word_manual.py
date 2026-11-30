"""Genera CP001_evidencia.docx y CP002_evidencia.docx de IP016534 a partir de las capturas
extraidas de los videos de la prueba MANUAL en la aplicacion de escritorio
(Explorador de Aplicaciones > Modulo de Atenciones a Clientes). Sin dependencias externas."""
import json
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

BASE = Path(__file__).parent
MATRIZ = json.loads((BASE / "matriz_casos.json").read_text(encoding="utf-8"))
ANCHO_MAX_IN = 6.3
EMU = 914400

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')


def parrafo(texto, estilo=None, negrita=False):
    ppr = f'<w:pPr><w:pStyle w:val="{estilo}"/></w:pPr>' if estilo else ""
    rpr = "<w:rPr><w:b/></w:rPr>" if negrita else ""
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{escape(texto)}</w:t></w:r></w:p>'


def parrafo_imagen(i, rid, nombre, cx, cy):
    return ("<w:p><w:r><w:drawing><wp:inline distT=\"0\" distB=\"0\" distL=\"0\" distR=\"0\">"
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{i}" name="{escape(nombre)}"/>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
            f'<pic:nvPicPr><pic:cNvPr id="{i}" name="{escape(nombre)}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>")


def tamano_png(ruta):
    with open(ruta, "rb") as f:
        d = f.read(33)
    return struct.unpack(">II", d[16:24])


def construir(caso, titulo_extra, bloques, resultado_esperado, resultado_obtenido):
    """bloques: lista de (encabezado, [archivos png]) ; el ultimo png del ultimo bloque se mueve a 'Resultado esperado'."""
    m = MATRIZ[caso]
    carpeta = BASE / caso
    cuerpo = [parrafo(f"{caso} - {m['name']}", "Title"),
              parrafo(f"RF: {m['rf']}  |  CU: {m['cu']}"),
              parrafo(f"Descripcion: {m['desc']}"),
              parrafo(titulo_extra)]
    rels, medias = [], []

    def img(nombre):
        ruta = carpeta / nombre
        i = len(medias) + 1
        w, h = tamano_png(ruta)
        wi, hi = w / 96, h / 96
        if wi > ANCHO_MAX_IN:
            f = ANCHO_MAX_IN / wi
            wi, hi = wi * f, hi * f
        rid = f"rId{i + 1}"
        rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image{i}.png"/>')
        medias.append((f"word/media/image{i}.png", ruta))
        cuerpo.append(parrafo_imagen(i, rid, f"image{i}.png", int(wi * EMU), int(hi * EMU)))

    ultima = bloques[-1][1][-1]
    for encabezado, pngs in bloques:
        pngs = [p for p in pngs if p != ultima]
        if not pngs:
            continue
        cuerpo.append(parrafo(encabezado, "Heading2"))
        for p in pngs:
            img(p)
    cuerpo.append(parrafo("Resultado esperado:", "Heading2"))
    img(ultima)
    cuerpo.append(parrafo(resultado_esperado))
    cuerpo.append(parrafo("Resultado obtenido:", "Heading2"))
    for linea in resultado_obtenido:
        cuerpo.append(parrafo(linea))

    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' f"<w:document {NS}><w:body>" + "".join(cuerpo) +
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>')
    drels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(rels) + "</Relationships>")
    destino = carpeta / f"{caso}_evidencia.docx"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", doc)
        z.writestr("word/_rels/document.xml.rels", drels)
        for interno, ruta in medias:
            z.write(ruta, interno)
    print(f"{destino.name}: {len(medias)} captura(s)")


# ---------------------------------------------------------------- CP001
construir(
    "CP001",
    "Ejecucion: prueba MANUAL en la aplicacion de escritorio (Explorador de Aplicaciones > Modulo de Atenciones a Clientes), "
    "ambiente Pruebas, registrada en video (CP001.mp4). Validada con las capturas del video y con consulta SQL a la BD.",
    [
        ("1. Ejecutar las consultas de la columna Datos de pruebas y anotar SUMINISTRO y COD_RECLAMO. "
         "Consulta: estado N + admisible 0 -> suministro 1454472, reclamo RE006912-WEB-2026 (catalogo: NO FUNDADO; "
         "estado esperado en pantalla: INADMISIBLE).",
         ["CP001_01_consulta_bd_reclamo_inadmisible.png"]),
        ("4-6. Atenciones Telefonicas: Tipo SUMINISTRO, escribir 1454472 y presionar la lupa. Se cargan Nombre, Direccion, Tarifa y Sucursal.",
         ["CP001_02_cliente_suministro_1454472.png"]),
        ("7-9. Ver Ultimas Llamadas: Listado de Llamadas con el reclamo RE006912-WEB-2026 en la columna Codigo Llamada.",
         ["CP001_03_listado_de_llamadas_RE006912.png"]),
        ("10-11. Doble clic sobre la fila: ventana Registro de Reclamos Comerciales, campo Estado.",
         ["CP001_04_registro_reclamos_estado_INADMISIBLE.png"]),
    ],
    MATRIZ["CP001"]["esperado"],
    ["OK. La ventana Registro de Reclamos Comerciales del reclamo RE006912-WEB-2026 (suministro 1454472) muestra Estado = INADMISIBLE.",
     "En la BD el reclamo tiene rcl_estado = N y rcl_admisible = 0, y el catalogo ESTADO_COMER para 'N' es NO FUNDADO: "
     "el valor mostrado proviene de la derivacion (CASE) de LeerDatosCliente, no del catalogo."],
)

# ---------------------------------------------------------------- CP002
construir(
    "CP002",
    "Ejecucion: prueba MANUAL en la aplicacion de escritorio (Explorador de Aplicaciones > Modulo de Atenciones a Clientes), "
    "ambiente Pruebas, registrada en video (CP002.mp4). Se probaron 5 estados distintos de 'N'. Validada con las capturas del video y con consulta SQL a la BD.",
    [
        ("1. Consulta de datos de prueba (estado distinto de N), ejemplo con estado T (EN PROCESO).",
         ["CP002_01_consulta_bd_estados.png"]),
        ("Estado INGRESADO (BD: estado I, admisible 0) - suministro 1129423, reclamo RE006916-ESC-2026",
         ["CP002_02_INGRESADO_cliente_1129423.png", "CP002_03_INGRESADO_listado_RE006916.png", "CP002_04_INGRESADO_estado_en_pantalla.png"]),
        ("Estado EN PROCESO (BD: estado T, admisible 0) - suministro 576642, reclamo RE006911-WEB-2026",
         ["CP002_05_EN_PROCESO_cliente_576642.png", "CP002_06_EN_PROCESO_listado_RE006911.png", "CP002_07_EN_PROCESO_estado_en_pantalla.png"]),
        ("Estado DESISTIMIENTO (BD: estado D, admisible 1) - suministro 498226, reclamo RE006517-WEB-2026",
         ["CP002_08_DESISTIMIENTO_listado_RE006517.png", "CP002_09_DESISTIMIENTO_estado_en_pantalla.png"]),
        ("Estado CONCILIADO (BD: estado C, admisible 0) - suministro 1250566, reclamo REC03061-ESC-2006 (filtro Meses = TODAS)",
         ["CP002_10_CONCILIADO_listado_REC03061.png", "CP002_11_CONCILIADO_estado_en_pantalla.png"]),
        ("Estado SUSPENDIDO (BD: estado S, admisible 1) - suministro 1101138, reclamo RE006232-WEB-2026",
         ["CP002_12_SUSPENDIDO_listado_RE006232.png", "CP002_13_SUSPENDIDO_estado_en_pantalla.png"]),
    ],
    MATRIZ["CP002"]["esperado"],
    ["OK. En los 5 reclamos probados el campo Estado muestra exactamente la descripcion del catalogo y en ningun caso INADMISIBLE:",
     "INGRESADO (I/0, RE006916-ESC-2026), EN PROCESO (T/0, RE006911-WEB-2026), DESISTIMIENTO (D/1, RE006517-WEB-2026), "
     "CONCILIADO (C/0, REC03061-ESC-2006), SUSPENDIDO (S/1, RE006232-WEB-2026).",
     "Los estados I, T y C se probaron con admisible = 0, el caso mas exigente para la nueva condicion (solo N + admisible 0 debe cambiar). "
     "Todos los reclamos fueron cruzados contra la BD (estado y admisible coinciden).",
     "Nota: no se obtuvo captura de un reclamo en estado TERMINADO (Z): el intento con el suministro 331879 (RE004248-PER-2026) no mostro llamadas recientes y no se llego a abrir la ventana. "
     "Por SQL la query nueva devuelve TERMINADO para Z/0 y Z/1."],
)
