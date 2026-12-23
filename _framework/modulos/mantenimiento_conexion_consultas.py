"""
Modulo: Consultas de Mantenimientos de Conexion (MMCMANT y MMCOMAG) - Web LDS
Proyecto donde se confirmo: PR000349-SP19 (RF-01 y RF-02, 20 casos). Exploracion en vivo 01/12/2026, DCABA_DW (MANMEDADM).

RUTA: Aplicaciones > Comercial > "Consulta De Mantenimientos De Conexión De Cliente" (A) o
"Consulta General De Mantenimientos De Conexión De Cliente" (B). Cada una abre un popup (titulo = nombre del menu) con un iframe.

(A) por suministro: #sum, botones "?", "Leer", pestanas role=tab "Mantenimiento"/"Documentos", "Consultar", "A Excel",
"Limpiar", "Bajar Docs. Elect..." (solo en Documentos; NO existe boton "Ver"). Grilla de 13 columnas. Fila: clic = clase "sel".
Marcas de auditoria: input hidden #arco_nombre / #arco_direccion con data-campo-web.
(B) general: #recDesde/#recHasta (OBLIGATORIAS), #asiDesde/#asiHasta, #ejeDesde/#ejeHasta, #devDesde/#devHasta,
#tipoMant, #subTipoMant, #estado, #zona, #sucursal, #distrito, #tarifa, #areaResponsable, #contratista, #nroSolicitud,
#nroSuministro, #rolSupervisor, #filtrarOdt. Botones Leer/Siguientes/A Excel/Cancelar (NO hay "Consultar" ni "Salir").
Grilla de 28 columnas, bloques de 20, pie "Total Cargados: N". Detalle: doble clic -> .es-modal (campos #amcx*), boton Salir.

Dialogos de aviso: .av-ventana + boton "Aceptar". Loader global: app-loader .ld-fondo.
Buscadores (sqlgui-modal): al abrir lanzan solos una busqueda con "%" en todos los filtros; el 01/12 respondia 504 a los 60 s.
Rangos de todo 2026 en (B) devolvian HTTP 500 a los ~30 s; con una semana (02/03/2026-06/03/2026: 2100 registros) responde bien.
Documentos de medidor con dato real: suministros 169515, 1676152, 1388906 (pr_documento tipo MMEDIDOCUM, estado S).
"""
import re
import time


RUTA_CONSULTA = "Consulta De Mantenimientos De Conexión De Cliente"
RUTA_GENERAL = "Consulta General De Mantenimientos De Conexión De Cliente"
FECHAS_GENERAL = ["recDesde", "recHasta", "asiDesde", "asiHasta", "ejeDesde", "ejeHasta", "devDesde", "devHasta"]
RANGO = ("02/03/2026", "06/03/2026")


# ------------------------------------------------------------------------------------------------ verificaciones acumuladas
FALLAS = []


def verificar(condicion, descripcion):
    """No corta el caso: deja constancia de cada verificacion y cerrar_verificaciones() falla al final con todas juntas."""
    print(f"  [{'OK' if condicion else 'NO CUMPLE'}] {descripcion}")
    if not condicion:
        FALLAS.append(descripcion)
    return bool(condicion)


def observar(texto):
    print(f"  OBSERVACION: {texto}")


def cerrar_verificaciones():
    assert not FALLAS, f"{len(FALLAS)} verificacion(es) no cumplida(s): " + " || ".join(FALLAS)


# ------------------------------------------------------------------------------------------------ navegacion y esperas
def abrir_pantalla(page, item):
    """Menu Comercial > item. Devuelve (app, fr, api): popup, Frame del aplicativo y lista de respuestas /api/."""
    antes = set(page.context.pages)
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(700)
    for texto in ("Comercial", item):
        _click_visible(page, texto)
        page.wait_for_timeout(600)
    app = None
    for _ in range(60):
        nuevas = [p for p in page.context.pages if p not in antes]
        if nuevas:
            app = nuevas[0]
            break
        page.wait_for_timeout(500)
    if app is None:
        raise RuntimeError(f"No se abrio el popup de {item!r}")
    api = []
    app.on("response", lambda r: "/api/" in r.url and api.append(r))
    app.wait_for_load_state("networkidle")
    for _ in range(60):
        marcos = [f for f in app.frames if f != app.main_frame and "/web/" in f.url]
        if marcos and marcos[0].locator("button").count():
            break
        app.wait_for_timeout(500)
    fr = marcos[0]
    app.wait_for_timeout(2500)
    return app, fr, api


def esperar_loader(app, fr, segundos=150):
    app.wait_for_timeout(1500)
    t0 = time.monotonic()
    while time.monotonic() - t0 < segundos and fr.locator("app-loader .ld-fondo:visible").count():
        app.wait_for_timeout(500)
    app.wait_for_timeout(1000)


def mensaje(fr):
    """Texto del dialogo de aviso visible ('' si no hay)."""
    d = fr.locator(".av-ventana:visible")
    return " ".join(d.first.inner_text().split()) if d.count() else ""


def aceptar(app, fr):
    # el aviso (.av-ventana) va primero: una ventana de la pantalla (p. ej. Transferencia) tambien tiene su propio 'Aceptar'
    a = fr.locator(".av-ventana:visible").get_by_role("button", name="Aceptar")
    if not a.count():
        a = fr.get_by_role("button", name="Aceptar")
    if a.count() and a.first.is_visible():
        a.first.click()
        app.wait_for_timeout(800)


def llamadas(api, fragmento):
    return [r for r in api if fragmento in r.url]


def boton(fr, nombre):
    return fr.get_by_role("button", name=nombre, exact=True)


def filas(fr):
    return fr.evaluate("() => [...document.querySelectorAll('tbody tr')].filter(r => r.offsetParent && r.children.length > 3)"
                       ".map(r => [...r.children].map(c => c.innerText.trim()))")


def encabezados(fr):
    return fr.evaluate("() => { const t = [...document.querySelectorAll('table')].filter(t => t.offsetParent)[0];"
                       " return t ? [...t.querySelectorAll('th')].map(h => h.innerText.split(String.fromCharCode(10)).join(' ').trim()) : []; }")


def fecha_iso(texto):
    m = re.match(r"(\d\d)/(\d\d)/(\d{4})", texto or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def valores_detalle(fr):
    return fr.evaluate("() => Object.fromEntries([...document.querySelectorAll('.es-modal input, .es-modal textarea')]"
                       ".map(e => [e.id, (e.value || '').trim()]))")


def detalle_editables(fr):
    return fr.evaluate("() => [...document.querySelectorAll('.es-modal input, .es-modal textarea, .es-modal select')]"
                       ".filter(e => !e.disabled && !e.readOnly).map(e => e.id)")


def botones_detalle(fr):
    return [t.strip() for t in fr.locator(".es-modal button:visible").all_inner_texts()]


# ------------------------------------------------------------------------------------------------ (A) por suministro
def leer_suministro(app, fr, suministro):
    fr.locator("#sum").fill(str(suministro))
    boton(fr, "Leer").click()
    esperar_loader(app, fr)


def pestana_tab(app, fr, nombre):
    fr.get_by_role("tab", name=nombre).click()
    app.wait_for_timeout(1000)


# ------------------------------------------------------------------------------------------------ (B) consulta general
def poner_fechas(fr, desde=RANGO[0], hasta=RANGO[1], parejas=("rec", "asi")):
    """Llena las parejas indicadas y vacia las demas (todo el ano 2026 en las 4 parejas devuelve HTTP 500)."""
    for campo in FECHAS_GENERAL:
        valor = ""
        if campo[:3] in parejas:
            valor = desde if campo.endswith("Desde") else hasta
        if valor and fr.locator("#" + campo).get_attribute("type") == "date":  # IT2: inputs nativos, exigen aaaa-mm-dd
            dd, mm, aa = valor.split("/")
            valor = f"{aa}-{mm}-{dd}"
        fr.locator("#" + campo).fill(valor)
        fr.locator("#" + campo).press("Tab")


def leer_general(app, fr, api):
    """Clic en Leer; devuelve (status, totalRegistros) de la consulta."""
    api.clear()
    boton(fr, "Leer").click()
    esperar_loader(app, fr)
    r = llamadas(api, "ObtenerMantenimientos")
    if not r:
        return None, None
    try:
        return r[-1].status, r[-1].json().get("totalRegistros")
    except Exception:
        return r[-1].status, None


def cancelar_general(app, fr):
    c = boton(fr, "Cancelar")
    if c.is_enabled():
        c.click()
        app.wait_for_timeout(1500)


def total_cargados(fr):
    m = re.search(r"Total Cargados:\s*([\d.,]+)", fr.locator("body").inner_text())
    return int(re.sub(r"\D", "", m.group(1))) if m else None


def estados_controles(fr, ids):
    return {i: fr.locator("#" + i).is_enabled() for i in ids}


# ------------------------------------------------------------------------------------------------ archivos
def leer_xlsx(ruta, hoja=None):
    """Filas de la primera hoja de un .xlsx (solo libreria estandar). Cada fila: dict {letra_columna: valor}."""
    import zipfile
    import xml.etree.ElementTree as ET
    if not zipfile.is_zipfile(ruta):
        # la grilla de Documentos exporta .xls en formato XML de Excel 2003 (SpreadsheetML), no .xlsx
        ss = "{urn:schemas-microsoft-com:office:spreadsheet}"
        raiz = ET.fromstring(open(ruta, encoding="utf-8-sig").read().encode("utf-8"))
        return [{str(i): "".join(d.itertext()) for i, d in enumerate(fila.findall(ss + "Cell"))} for fila in raiz.iter(ss + "Row")]
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(ruta) as z:
        compartidas = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si"):
                compartidas.append("".join(t.text or "" for t in si.iter(ns + "t")))
        destino_hoja = "xl/worksheets/sheet1.xml"
        if hoja:
            libro = ET.fromstring(z.read("xl/workbook.xml"))
            rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            rid = next(h.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id") for h in libro.iter(ns + "sheet") if h.get("name") == hoja)
            destino_hoja = "xl/" + next(r.get("Target") for r in rels if r.get("Id") == rid).lstrip("/").replace("xl/", "")
        hoja = ET.fromstring(z.read(destino_hoja))
    salida = []
    for fila in hoja.iter(ns + "row"):
        celdas = {}
        for c in fila.iter(ns + "c"):
            columna = re.match(r"[A-Z]+", c.get("r")).group(0)
            v = c.find(ns + "v")
            if c.get("t") == "s" and v is not None:
                celdas[columna] = compartidas[int(v.text)]
            elif c.get("t") == "inlineStr":
                celdas[columna] = "".join(t.text or "" for t in c.iter(ns + "t"))
            else:
                celdas[columna] = v.text if v is not None else ""
        salida.append(celdas)
    return salida


def tabla_xlsx(ruta, encabezado_clave, hoja=None):
    """(encabezados, filas) a partir de la fila que contiene `encabezado_clave`."""
    todas = leer_xlsx(ruta, hoja)
    for i, fila in enumerate(todas):
        if encabezado_clave in fila.values():
            cab = fila
            datos = [{cab[k]: f.get(k, "") for k in cab} for f in todas[i + 1:] if any(str(v).strip() for v in f.values())]
            return list(cab.values()), datos
    raise AssertionError(f"El archivo no tiene una fila de encabezados con {encabezado_clave!r}")


def descargar(app, accion, destino, segundos=240):
    """Ejecuta `accion` esperando una descarga; la guarda en `destino` y devuelve el nombre sugerido (None si no hubo)."""
    try:
        with app.expect_download(timeout=segundos * 1000) as info:
            accion()
    except PWTimeoutError:
        return None
    d = info.value
    d.save_as(str(destino))
    return d.suggested_filename


# ------------------------------------------------------------------------------------------------ buscador (sqlgui)
def abrir_buscador(app, fr, indice=0):
    """Abre el buscador '?' numero `indice` (0 solicitud, 1 suministro en la general) y espera hasta 100 s a que resuelva."""
    fr.locator("button:visible").filter(has_text="?").nth(indice).click()
    app.wait_for_timeout(5000)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 100 and fr.locator("app-loader .ld-fondo:visible").count():
        app.wait_for_timeout(1000)
    app.wait_for_timeout(2000)
    modal = fr.locator("sqlgui-modal")
    return modal, (modal.locator("tbody tr").count() if modal.count() else 0)
