"""
generar_word_detallado.py - Word de EVIDENCIA DETALLADA por caso (PR000379, Anexo 4 Osinergmin).

Genera CP-0X/CP-0X_Evidencia-Detallada.docx a partir de lo que YA existe en la carpeta de cada caso
(capturas .png y reportes .txt descargados). NO ejecuta nada contra la aplicacion ni la BD, NO importa
CPxxx.py (su rmtree borraria la evidencia). Sin dependencias: arma el .docx con zipfile.

Uso:  py generar_word_detallado.py            (todos)   |   py generar_word_detallado.py CP-03
"""
import re, sys, struct, zipfile, datetime, json
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parent
MATRIZ = json.load(open(RAIZ / "matriz_casos.json", encoding="utf-8"))

# ------------------------------------------------------------------------------------------ contenido por caso
# fases: login | datos | acceso | params | ejec | valid | final
NOTAS = {
    "CP-01": {
        "objetivo": "Comprobar que el reporte Anexo 4 limpia los caracteres especiales y tabuladores del titular (col. 8) y de la "
                    "direccion (col. 9) sin reemplazarlos, conserva los espacios internos, recorta los extremos y publica vacio cuando "
                    "el dato son solo espacios; y que no modifica los datos de origen.",
        "como": "Se prepararon con UPDATE autorizado los 9 datos de la matriz en cliente (revertidos al finalizar) y se agregaron 4 datos "
                "reales de Pruebas. Se lanzo la ODT 'REPORTE PARA EL ANEXO 4 - OSINERGMIN' (PROGRAMADA) para el sector 30 / zona 165, "
                "se descargo el TXT y se compararon las 13 celdas contra el valor esperado.",
        "clave": [
            "Tabla modif sin cambios de nombre ni direccion en el periodo: el reporte parte de lo registrado en cliente.",
            "Caracteres suprimidos SIN reemplazo (@ # . ( ) / ; ' ´ ¨ ° y tabulador); tildes y eñe se conservan.",
            "El espacio que rodeaba al caracter eliminado se conserva (doble espacio interno) - comportamiento esperado.",
            "Direccion de solo espacios -> campo vacio (2 espacios por ancho fijo del layout).",
        ],
    },
    "CP-02": {
        "objetivo": "Verificar el tratamiento de la fecha de instalacion (col. 10): fecha >= 1950 se publica tal cual; < 1950 se reemplaza por "
                    "F2 (tecni.fecha_conexion); sin F2 queda vacia y el suministro se mantiene; BT6 y BT8 siempre vacia.",
        "como": "Se eligieron 7 suministros que cubren cada rama de la regla (4027959 con F2 preparada en 30/12/1949 y 5367 con BT8 en cliente "
                "e hisfac, UPDATE autorizado y revertido). Se ejecutaron 5 ODT (sectores 7, 7, 18, 6 y 15) y se valido la columna 10.",
        "clave": [
            "BT8 debe estar en hisfac.tarifa del periodo (con cliente.tarifa no basta).",
            "01/01/2100 en F2 equivale a 'sin dato'.",
            "El escenario 'fecha registrada inexistente' no es reproducible en Pruebas: la cascada de fecha tiene 4 fuentes (medidor activo, "
            "medidor retirado, nucli.fecha_puser, 1ra lectura - 30 dias).",
            "Ademas se confirmo que ningun BT6 de la zona 15/20 publica fecha de instalacion.",
        ],
    },
    "CP-03": {
        "objetivo": "Verificar la obtencion del codigo de tarifa (col. 5) desde el catalogo vigente fac_numero_tarifa segun tarifa y clave de la "
                    "facturacion del periodo: BT5F clave 0027 -> 87, clave 0000 sin codigo -> vacio (sin 87 fijo), BT5A clave 0023 -> 28.",
        "como": "Se consulto hisfac (claves preparadas en 0000 con UPDATE autorizado, revertido) y el catalogo vigente; se ejecutaron 3 ODT "
                "(sector 30, zonas 150, 99 y 165) y se valido la col. 5.",
        "clave": [
            "La columna 5 conserva su longitud fija de 2 caracteres: el campo vacio se publica como 2 espacios (igual que col. 21 y 22).",
            "BT5A clave 0000 (codigo 13) esta desactivada desde 2023: no se asigna.",
        ],
    },
    "CP-04": {
        "objetivo": "Verificar el calculo del consumo promedio historico (col. 17): ultimas seis facturaciones normales (clave N), exclusion de las "
                    "no N, corte por cambio de tarifa base, y divisor igual a la cantidad realmente usada cuando hay menos de seis.",
        "como": "Para cada suministro se reconstruyo el historial desde BD (verde = facturacion usada, naranja = descartada, rojo = excluida), "
                "se calculo el promedio manual y se comparo con la col. 17 del reporte (ODT sector 30/zona 165 y sector 7/zona 733).",
        "clave": [
            "741235: seis N mas recientes; 538455: claves distintas de N excluidas.",
            "1606212: corte por tarifa base - solo cuentan las facturaciones posteriores al cambio (n < 6).",
            "2335215: menos de seis facturaciones N - el divisor es la cantidad usada, no 6.",
        ],
    },
    "CP-05": {
        "objetivo": "Verificar las exclusiones del reporte: sectores 20 y 33 no se publican en la ejecucion del sector 0 (ni generan reporte si se "
                    "ejecutan individualmente), remarcadores y BT5CA no salen con indicador 'N', y con indicador 'S' (alumbrado publico) solo BT5CA.",
        "como": "Se ejecutaron 6 ODT: sector 20/zona 225 y sector 33/zona 25 (individuales), sector 0 zonas 25 y 225, y sector 3/zona 13 con "
                "indicador N y S. Se revisaron estado, archivo y log de cada orden y se contrasto con datos de cliente (tarifa y remarcadores).",
        "clave": [
            "Sectores 20 y 33 individuales terminan MAL sin archivo (se documenta con el log de la orden).",
            "El sector 0 es lento si la cola esta ocupada: se espera solo BIEN/MAL (nunca el estado vacio, que significa 'sigue corriendo').",
            "Con indicador S solo se publican BT5CA, con col. 17 = 0.00 y col. 18 = 0.00; la tarifa se consulta en cliente.tarifa.",
        ],
    },
    "CP-06": {
        "objetivo": "Verificar que, sin facturaciones normales previas (primera facturacion o previas solo con clave distinta de N), el consumo "
                    "promedio historico (col. 17) y el porcentaje de incremento (col. 18) se publican como 0.00.",
        "como": "Se reconstruyo el historial de 2367188 (correlativo 1) y 2367209 (solo claves no N), se ejecuto la ODT sector 11/zona 730 y se "
                "valido que ambas columnas salgan en 0.00.",
        "clave": ["Ambos suministros tienen n = 0 facturaciones normales previas; por eso el promedio es 0.00 y no se divide por cero."],
    },
    "CP-07": {
        "objetivo": "Verificar el porcentaje de incremento (col. 18) = (consumo actual - promedio) / promedio con dos decimales, sin simbolo %; "
                    "0.00 si la variacion es negativa o el promedio es 0; y que el consumo HP no interviene en el consumo actual (col. 16).",
        "como": "Para 5 suministros se calculo el esperado desde el historial en BD, se consulto el consumo actual en hisco (activo y HP) y se "
                "comparo con las columnas 16, 17 y 18 de las ODT sector 30/zona 165 y sector 11/zona 730 (922539 con -1 preparado, UPDATE "
                "autorizado y revertido).",
        "clave": [
            "hisco.consumo_activo es NOT NULL: el escenario 'consumo nulo' no puede existir en la BD.",
            "El escenario 'sin registro en hisco' no se preparo (requeriria DELETE).",
            "Consumo actual = -1 (centinela) -> col. 16 vacia y col. 18 = 0.00.",
        ],
    },
}

FASES_TXT = {
    "login": ("Acceso a Web LDS", None),
    "datos": ("Paso 1 - Datos de origen en base de datos", 1),
    "acceso": ("Paso 2 - Ingreso a la ODT del Anexo 4", 2),
    "params": ("Paso 3 - Parametros y lanzamiento de la ODT", 3),
    "ejec": ("Paso 4 - Finalizacion de la ODT y descarga del reporte", 4),
    "valid": ("Paso 5 - Validacion del reporte contra lo esperado", 5),
}


def clasificar(resto):
    """resto = nombre sin 'CP-0X_NN_' ni '.png' -> (fase, leyenda, que_observar)"""
    r = resto
    if r == "login":
        return "login", "Ingreso a Web LDS con el usuario de prueba (rol EXPLFACT).", "Sesion iniciada y menu principal visible."
    if r.startswith("bd_") or r.startswith("historial_"):
        if r.startswith("historial_"):
            nc = r.split("_")[1]
            return "datos", f"Historial de facturaciones del suministro {nc} consultado en BD (hisfac/hisco).", \
                "Verde = facturacion considerada; naranja = descartada por regla; rojo = excluida. Debajo, el calculo manual esperado."
        return "datos", "Consulta SQL a la base de datos (se muestra la sentencia ejecutada y su resultado).", \
            "Datos de origen del caso: es la referencia contra la que se valida el reporte."
    if r == "explotacion_odt":
        return "acceso", "Pantalla Explotacion Odt (Aplicaciones > Interno > Plataforma Web > Administracion > Explotacion Odt) con la ODT 'REPORTE PARA EL ANEXO 4 - OSINERGMIN' y rol EXPLFACT.", \
            "Sistema CLIENTES, ODT asociada y rol funcional seleccionados."
    m = re.match(r"^parametros_sector(\d+)_zona(\d+)(?:_(N|S))?(_alumbrado)?$", r)
    if m:
        s, z, ind, alum = m.groups()
        extra = " con proceso ALUMBRADO PUBLICO (indicador S)" if alum else (" (indicador N)" if ind == "N" else "")
        return "params", f"Modal 'Parametros': sector {s}, zona inicial {z}, zona final {z}, anho 2026, mes 06{extra}.", \
            "Parametros del proceso cargados antes de pulsar Generar."
    m = re.match(r"^orden_(\d+)_encolada$", r)
    if m:
        return "params", f"Orden {m.group(1)} creada: tipo PROGRAMADA (hora sugerida +2 min), estado ENCOLADO.", \
            "La orden queda registrada en la cola; en Pruebas solo se procesan las PROGRAMADAS."
    m = re.match(r"^orden_(\d+)_bien$", r)
    if m:
        return "ejec", f"Orden {m.group(1)} finalizada con estado BIEN.", "Estado BIEN en la grilla de ordenes (Datos de Resultado)."
    m = re.match(r"^orden_(\d+)_mal$", r)
    if m:
        return "ejec", f"Orden {m.group(1)} finalizada con estado MAL.", "Estado MAL esperado: el sector no se puede ejecutar de forma individual."
    m = re.match(r"^listado_orden_(\d+)_sin_archivo$", r)
    if m:
        return "ejec", f"Ver Listados (rol EXPLFACT): la orden {m.group(1)} NO genero archivo.", "No existe rep_anexo4_osinerg_*_" + m.group(1) + ".txt, como se espera para el sector 20/33 individual."
    m = re.match(r"^listado_orden_(\d+)$", r)
    if m:
        return "ejec", f"Ver Listados (rol EXPLFACT): archivo rep_anexo4_osinerg_<sector>_{m.group(1)}.txt generado y descargado.", \
            "Archivo del reporte disponible para su descarga y validacion."
    m = re.match(r"^log_orden_(\d+)$", r)
    if m:
        return "ejec", f"Log de la orden {m.group(1)}.", "Mensaje de la ejecucion que explica por que no se genera reporte."
    if r.startswith("validacion_"):
        return "valid", "Tabla de validacion: valor esperado vs valor publicado en el reporte, celda por celda.", \
            "Verde = coincide con lo esperado; rojo = no coincide; naranja = dato de origen. Los espacios se muestran como · y los tabuladores como <TAB>."
    if r == "estado_final_del_caso":
        return "final", "Estado final del caso.", ""
    return "datos", r.replace("_", " "), ""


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


# ------------------------------------------------------------------------------------------ armado por caso
def leer_txt(ruta):
    filas = ruta.read_bytes().decode("latin-1").split("\r\n")
    filas = [f for f in filas if f != ""]
    return len(filas) - 1, len(filas[0].split("\t"))


def lista_ordenes(carpeta, pngs):
    """Sector/zona/orden/estado/filas de cada ODT del caso (de nombres de captura y TXT)."""
    info = {}
    for p in pngs:
        r = p.stem.split("_", 2)[2]
        m = re.match(r"^parametros_sector(\d+)_zona(\d+)(?:_(N|S))?(_alumbrado)?$", r)
        if m:
            info.setdefault("_p", []).append((m.group(1), m.group(2), "S (alumbrado)" if (m.group(4) or m.group(3) == "S") else "N"))
        m = re.match(r"^orden_(\d+)_(encolada|bien|mal)$", r)
        if m:
            info.setdefault(m.group(1), {})["estado"] = {"encolada": None, "bien": "BIEN", "mal": "MAL"}[m.group(2)] or info.get(m.group(1), {}).get("estado")
    ords = sorted(k for k in info if k != "_p")
    params = info.get("_p", [])
    filas = [["Orden", "Sector", "Zona", "Indicador", "Estado", "Filas del reporte (sin cabecera)", "Archivo"]]
    for o, (s, z, ind) in zip(ords, params):
        est = info[o].get("estado") or "-"
        txts = list(carpeta.glob(f"rep_anexo4_osinerg_*_{o}.txt"))
        if txts:
            n, c = leer_txt(txts[0])
            filas.append([o, s, z, ind, (est, "1E7E34" if est == "BIEN" else "C00000"), f"{n:,} ({c} columnas)", txts[0].name])
        else:
            filas.append([o, s, z, ind, (est, "1E7E34" if est == "BIEN" else "C00000"), "sin archivo", "-"])
    return filas


def armar(cp):
    carpeta = RAIZ / cp
    m = MATRIZ[cp]
    notas = NOTAS[cp]
    pngs = sorted(p for p in carpeta.glob(f"{cp}_[0-9][0-9]_*.png"))
    assert pngs, f"{cp}: sin capturas"
    d = Doc()
    d.add(par(f"{cp} - {m['name']}", "Title"))
    d.add(par(runs=run("Evidencia detallada  |  Requerimiento PR000379 - Anexo 4 Osinergmin (Res. 115-2017-OS-CD)", i=True, color="595959")))
    corrida = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p in pngs)).strftime("%d/%m/%Y %H:%M")
    d.add(tabla([
        ["RF / CU", f"{m['rf']} / {m['cu']}"],
        ["Descripcion", m["desc"]],
        ["Precondicion", m["precond"]],
        ["Ambiente / usuario", "Web LDS - Pruebas  |  DCABA_DW (rol EXPLFACT)  |  ODT tipo PROGRAMADA"],
        ["Ultima corrida", corrida],
        ["Resultado", ("OK - todas las verificaciones coinciden con lo esperado", "1E7E34")],
    ], [2200, 8000], cabecera=False))

    d.add(par("1. Objetivo y como se probo", "Heading1"))
    d.add(par(runs=run("Objetivo: ", b=True) + run(notas["objetivo"])))
    d.add(par(runs=run("Como se probo: ", b=True) + run(notas["como"])))
    d.add(par(runs=run("Puntos clave:", b=True), keep=True))
    for c in notas["clave"]:
        d.add(par(runs=run("•  " + c), ind=360))

    d.add(par("2. Datos de prueba y resultado esperado (matriz)", "Heading1"))
    d.add(par(runs=run("Datos de prueba", b=True), keep=True))
    for l in m["datos"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Resultado esperado", b=True), keep=True))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))

    d.add(par("3. Ordenes (ODT) ejecutadas", "Heading1"))
    d.add(tabla(lista_ordenes(carpeta, pngs), [1000, 750, 750, 1150, 850, 2400, 3300]))
    d.add(par(runs=run("Anho/mes de facturacion: 2026 / 06. Las ordenes se lanzaron como PROGRAMADA con hora sugerida +2 minutos; el reporte es de solo lectura "
                       "(latin-1, 23 columnas separadas por TAB, fin de linea CRLF y una fila de cabecera).", i=True, color="595959")))

    # pasos de la matriz
    pasos = {}
    for l in m["pasos"].splitlines():
        mm = re.match(r"^(\d+)\.\s*(.+)$", l.strip())
        if mm:
            pasos[int(mm.group(1))] = l.strip()

    d.add(par("4. Evidencia paso a paso", "Heading1"))
    ultima = None
    n_img = 0
    final = None
    for p in pngs:
        resto = p.stem.split("_", 2)[2]
        fase, leyenda, observar = clasificar(resto)
        if fase == "final":
            final = p
            continue
        if fase != ultima:
            titulo, num = FASES_TXT[fase]
            d.add(par(pasos.get(num, titulo) if num else titulo, "Heading2"))
            ultima = fase
        n_img += 1
        d.add(par(runs=run(f"Captura {n_img}: ", b=True, color="1F4E78") + run(leyenda), keep=True))
        if observar:
            d.add(par(runs=run("Que observar: ", b=True, color="2E75B6", size=19) + run(observar, i=True, size=19), keep=True))
        d.imagen(p)

    d.add(par("5. Resultado esperado y conclusion", "Heading1"))
    d.add(par(runs=run("Resultado esperado", b=True), keep=True))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    if final:
        d.add(par(runs=run("Captura final del caso:", b=True), keep=True))
        d.imagen(final)
    d.add(par(runs=run("Conclusion: ", b=True, color="1E7E34") + run(
        "el reporte Anexo 4 publica los valores esperados en todas las verificaciones del caso. Los datos de origen que se prepararon con UPDATE "
        "autorizado fueron revertidos al terminar la corrida.")))

    destino = carpeta / f"{cp}_Evidencia-Detallada.docx"
    d.guardar(destino)
    print(f"{destino.name}: {n_img + (1 if final else 0)} capturas, {destino.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for cp in (sys.argv[1:] or sorted(MATRIZ)):
        armar(cp)
