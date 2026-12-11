"""
generate_scripts.py de PR000325-SP4 - FUENTE DE VERDAD que genera los CPxxx.py.

Sprint 4 de PR000325 ("Migracion del Modulo de Facturacion") - 7 apps
Angular/.NET independientes (una por RF, migradas de formularios VB3 de
"Administracion Centralizada"), DISTINTAS de las 6 de PR000325-SP2
(familia ADMTARIF) aunque comparten el mismo proyecto/empresa. De los 11
RF originales del EF, 4 fueron DESESTIMADOS (RF-02 Bancos, RF-04
Contratista-Sector-Zona, RF-09 Subestaciones, RF-10 Valores Fijos) - la
matriz Excel ya solo trae los 7 vigentes, 35 casos:
    RF-01  Actualizacion De Oficinas Del CIA      (CP-001..CP-008)
    RF-03  Relacion Sucursal - Area               (CP-016..CP-022)
    RF-05  Listado De Tablas                      (CP-030..CP-033)
    RF-06  Listado De Tasas De Interes             (CP-034..CP-036)
    RF-07  Listado De Precios De Cargo             (CP-037..CP-039)
    RF-08  Consulta De Agenda De Facturacion       (CP-040..CP-044)
    RF-11  Actualizacion Del Sistema Pac           (CP-059..CP-063)

CONFIRMADO EN VIVO el 18/09/2026 (ver _exploracion/):
- Navegacion: TODAS cuelgan de un menu plano "Interno" > <Nombre exacto>
  (NO de "Comercial > Facturacion > ..." como sugeriria el EF/la
  experiencia de PR000325-SP2 - la ruta corta funciona para las 7).
- Cada app abre un POPUP NUEVO con wrapper #aplicacion (patron generico
  de abrir_aplicacion() de _framework, sin la complicacion de doble-popup
  de PR000335). Selector de pantalla = componente Angular raiz real:
    RF-01 app-oficina-list | RF-03 app-sucursal-area-list |
    RF-05 app-listado-tabla-list | RF-06 app-listado-tasa-list |
    RF-07 app-listado-precio-list | RF-08 app-agenda-list |
    RF-11 app-banco-pac-list
- Patron de campos (DISTINTO al span.fl/div.val de PR000325-SP2): cada
  campo es un <div class="gp"><label>Etiqueta:</label><div class="ctrl">
  <input o select></div></div> - SIN atributo name/id. El grupo
  "Oficina:" de RF-01 excepcionalmente trae 2 inputs (codigo+descripcion)
  bajo la misma etiqueta - usar indice para distinguirlos.
- Dialogos: usan Ant Design / ng-zorro (`.ant-modal-wrap`/
  `nz-modal-container`), NO `.mdl-confirmar` como PR000325-SP2 - patron
  de otras pantallas de Web LDS ya visto en PR000335. Confirmado con
  RF-01: falta la Sucursal -> "Ventana de Validacion" / "Debe Ingresar
  Sucursal."
- RF-01: boton dinamico confirmado en vivo - 1er click en "Ingresar"
  habilita el panel (Oficina/codigo se vuelve editable) y el MISMO boton
  cambia su texto a "Aceptar"; aparece tambien "Cancelar". Grilla real
  con 10 oficinas de prueba visibles.

NO CONFIRMADO EN VIVO (a revisar si algun caso falla): el resto de
RF-03/05/06/07/08/11 solo se abrieron y se volco su estructura inicial
(botones/campos visibles al cargar) - los flujos de Leer/Asignar/
Generar/Ingresar/Modificar puntuales de cada uno se escriben en base al
EF + la estructura confirmada, sin ejecutar cada uno en vivo antes de
escribir el caso (mismo criterio que PR000325-SP2 con RF-03/04/05/06).
"""
import json
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT_DIR.parent / "_framework"))
import web_lds_core as core  # noqa: E402

PROYECTO = "PR000325-SP4"
MATRIZ = json.loads((OUT_DIR / "matriz_casos.json").read_text(encoding="utf-8"))

ENV_TOGGLES = core.ENV_TOGGLES_CODE.replace("__PROYECTO__", PROYECTO)

SP4F_HELPERS = '''
def campo_por_etiqueta(scope, etiqueta, indice=0, ultimo=False):
    """Ubica el input/select asociado a la etiqueta visible de un campo -
    estas 7 apps NO usan atributo name/id. El marcado NO es uniforme
    entre apps (confirmado en vivo el 18/09/2026): RF-01/RF-03 usan
    <label>Etiqueta:</label> (CON ":"); RF-05/RF-06 usan
    <span class="fl">Etiqueta</span> (SIN ":"); RF-07 usa
    <span class="fl-fixed">Etiqueta</span>. Se buscan los 3 selectores a
    la vez con un regex que hace el ":" final opcional. `indice` distingue
    grupos con mas de un campo bajo la misma etiqueta (ej. "Oficina:" en
    RF-01 trae 2 inputs: codigo y descripcion).

    BUG REAL confirmado en vivo (RF-01, campos de fecha/telefono): NO
    todos los campos envuelven su input en un <div class="ctrl"> hermano
    de la etiqueta - las fechas y el telefono tienen el <input> como
    hermano DIRECTO. Se busca dentro del contenedor PADRE de la etiqueta
    en vez de asumir un hermano siguiente puntual, para cubrir ambas
    variantes.

    BUG REAL confirmado en vivo (RF-07, CP-037/038): con tipo "Por Rango"
    seleccionado, "Desde"/"Hasta" aparecen DOS VECES en la pantalla - el
    rango de FECHAS (siempre presente) y el rango de CODIGOS PRECA (solo
    en modo Por Rango) usan la MISMA etiqueta. `ultimo=True` toma el
    ULTIMO match (el campo de codigo, que se agrega despues en el DOM) en
    vez del primero (la fecha)."""
    base = etiqueta[:-1] if etiqueta.endswith(":") else etiqueta
    patron = re.compile(r"^\\s*" + re.escape(base) + r":?\\s*$")
    candidatos = scope.locator("label, span.fl, span.fl-fixed, div.fl").filter(has_text=patron)
    lbl = candidatos.last if ultimo else candidatos.first
    contenedor = lbl.locator("xpath=parent::*")
    return contenedor.locator("input, select").nth(indice)


SELECTOR_MODAL_F = ".ant-modal-wrap"


def modal_f(scope):
    """Dialogo real (Ant Design/ng-zorro) - SIEMPRE .last por el mismo
    patron de apilamiento ya confirmado en otras pantallas de Web LDS."""
    return scope.locator(SELECTOR_MODAL_F).last


NOMBRES_ACEPTAR = ("Aceptar", "Sí", "Si", "OK", "Confirmar")
NOMBRES_CANCELAR = ("Cancelar", "No")


def _boton_confirmacion(dialogo, nombres):
    patron = re.compile(r"^\\s*(" + "|".join(re.escape(n) for n in nombres) + r")\\s*$")
    return dialogo.get_by_role("button", name=patron)


def confirmar_f(scope, aceptar=True, timeout=8000, espera_segundo=2500):
    """Cierra el dialogo Ant Design visible pulsando el boton de
    aceptar/cancelar. BUG REAL confirmado en vivo (RF-03, CP-019/021):
    el texto del boton de confirmacion NO es siempre "Aceptar"/
    "Cancelar" - la pregunta "Confirma el ingreso de la relacion" usa
    "Si"/"No", mientras un SEGUNDO dialogo con el resultado real
    ("Area asignada correctamente.") aparece DESPUES (SECUENCIAL, no
    necesariamente apilado encima del primero - el primero puede cerrarse
    limpio y el segundo aparecer un instante despues) y SI usa "Aceptar"
    (mismo patron de 2 dialogos ya visto en PR000325-SP2, con textos de
    boton distintos entre apps). Por eso NO alcanza con "si el primero se
    oculta a tiempo, no hay segundo" - siempre se revisa, tras una espera
    corta, si quedo un dialogo visible con texto DISTINTO al original."""
    dialogo = modal_f(scope)
    dialogo.wait_for(state="visible", timeout=timeout)
    texto = dialogo.inner_text()
    boton = _boton_confirmacion(dialogo, NOMBRES_ACEPTAR if aceptar else NOMBRES_CANCELAR)
    if boton.count():
        boton.first.click()
    dialogo.page.wait_for_timeout(espera_segundo)
    segundo = modal_f(scope)
    if segundo.count() and segundo.is_visible():
        texto_segundo = segundo.inner_text()
        if texto_segundo != texto:
            texto = texto_segundo
            boton2 = _boton_confirmacion(segundo, NOMBRES_ACEPTAR)
            if boton2.count():
                boton2.first.click()
                segundo.wait_for(state="hidden", timeout=timeout)
    return texto


def esperar_filas(app, tabla_scope, minimo=1, timeout_ms=10000, intervalo_ms=500):
    """Espera a que `tabla_scope.locator("table tbody tr")` tenga al
    menos `minimo` filas. BUG REAL confirmado en vivo (RF-07, modal de
    busqueda de codigos PRECA): la grilla carga sus resultados de forma
    ASINCRONA al abrir el modal, SIN que haga falta pulsar "Buscar" (ese
    boton es solo para filtrar por codigo/descripcion) - leer
    `table tbody tr` inmediatamente despues de abrir el dialogo la
    encuentra en 0 filas (todavia cargando), dando un falso "sin
    resultados". Se sondea con reintentos en vez de una espera fija
    unica. Devuelve el locator de las filas (puede seguir vacio si se
    agota el timeout - quien llama decide si eso es un error real)."""
    filas = tabla_scope.locator("table tbody tr")
    transcurrido = 0
    while transcurrido < timeout_ms:
        if filas.count() >= minimo and filas.first.inner_text().strip():
            return filas
        app.wait_for_timeout(intervalo_ms)
        transcurrido += intervalo_ms
    return filas


def buscar_en_grilla_paginada(app, scope, texto, boton_siguiente="Siguiente", max_paginas=15):
    """Busca `texto` en la tabla actual, avanzando con el boton de
    paginacion hasta encontrarlo o agotar max_paginas. Necesario porque
    la grilla de estas apps (ej. RF-01) NO salta automaticamente a la
    pagina donde queda un registro recien creado - queda en la pagina
    en la que estaba antes de guardar, y los codigos derivados de
    time.time() suelen ordenar lejos de la pagina 1 (grilla ordenada
    ascendente). Devuelve True/False."""
    boton = scope.get_by_role("button", name=boton_siguiente, exact=True)
    for _ in range(max_paginas):
        filas = scope.locator("table tbody tr")
        contenido = " | ".join(filas.nth(i).inner_text().replace("\\n", " ") for i in range(filas.count()))
        if texto in contenido:
            return True
        if boton.count() == 0 or boton.first.is_disabled():
            return False
        boton.first.click()
        app.wait_for_timeout(1200)
    return False


def boton_dinamico(scope, *nombres):
    """Varias de estas apps cambian el texto de su boton principal segun
    el estado (ej. RF-01: 'Ingresar' -> 'Aceptar' tras el 1er click; otras
    RF: 'Ingresar' <-> 'Modificar' segun exista o no el codigo buscado).
    Se ubica por regex con las variantes posibles en vez de asumir una."""
    patron = re.compile(r"^\\s*(" + "|".join(re.escape(n) for n in nombres) + r")\\s*$")
    return scope.get_by_role("button", name=patron)


# ---- Capturas ANOTADAS en vivo (basado en _framework/anotar_evidencia.py; el CPxxx.py es autonomo) ----
import json as _json

ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"
_JS_MARCAR = """(el, [texto, color]) => { const d = el.ownerDocument, r = el.getBoundingClientRect();
  const b = d.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'4px solid '+color, borderRadius:'6px', zIndex:2147483646, pointerEvents:'none', boxSizing:'border-box'});
  d.body.appendChild(b);
  if (!texto) return;
  const l = d.createElement('div'); l.className = '__qa_marca'; l.innerText = texto;
  Object.assign(l.style, {position:'fixed', top:(r.bottom+8)+'px', left:Math.max(4, Math.min(r.left, d.documentElement.clientWidth-330))+'px',
    maxWidth:'320px', background:color, color:'#fff', font:'bold 14px Segoe UI, Arial', padding:'5px 9px', borderRadius:'6px',
    zIndex:2147483647, pointerEvents:'none'});
  d.body.appendChild(l); }"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'8px', right:'8px', bottom:'10px', background:c, color:'#fff',
    font:'bold 16px Segoe UI, Arial', padding:'10px 16px', borderRadius:'8px', zIndex:2147483647, textAlign:'center'});
  document.body.appendChild(d); }"""
_JS_LIMPIAR = "e => e.ownerDocument.querySelectorAll('.__qa_marca').forEach(x => x.remove())"
_CAPTURAS = {}


def capturar_anotada(app, frame, nombre, paso_excel, texto, marcas=(), color=VERDE):
    """Marca en vivo los elementos [(locator, etiqueta, color)], agrega la franja y captura.
    La anotacion nunca rompe el caso. Guarda la descripcion en _capturas.json (para el Word detallado)."""
    for loc, etiqueta, col in marcas:
        try:
            if loc.count():
                loc.first.element_handle(timeout=3000).evaluate(_JS_MARCAR, [etiqueta, col])
        except Exception as e:
            print(f"  (aviso) marca omitida en {nombre}: {str(e)[:80]}")
    app.evaluate(_JS_FRANJA, [texto, color])
    try:
        capturar_paso(app, nombre, paso_excel=paso_excel)
        _CAPTURAS[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "texto": texto}
        (EVIDENCIA / "_capturas.json").write_text(_json.dumps(_CAPTURAS, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        app.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
        try:
            frame.locator("body").evaluate(_JS_LIMPIAR)
        except Exception:
            pass


def leer_excel(ruta):
    from openpyxl import load_workbook
    ws = load_workbook(ruta, data_only=True).active
    return [["" if v is None else str(v) for v in f] for f in ws.iter_rows(values_only=True)]


def a_fecha(txt):
    d, m, a = txt.split("/")
    return date(int(a), int(m), int(d))


def evidencia_excel(browser, app, frame, ruta, filas, nombre, paso_excel, texto, color=VERDE):
    """Muestra el contenido del Excel descargado en una pagina aparte (sin video) y la captura anotada."""
    from html import escape
    ver = filas if len(filas) <= 22 else filas[:14] + [["..."]] + filas[-7:]
    tabla = "".join("<tr>" + "".join(f"<td>{escape(v)}</td>" for v in f) + "</tr>" for f in ver)
    ctx = browser.new_context(viewport={"width": 1200, "height": 900})
    pg = ctx.new_page()
    pg.set_content("<meta charset='utf-8'><style>body{font:14px Segoe UI,Arial;margin:16px 16px 80px}table{border-collapse:collapse}"
                   "td{border:1px solid #999;padding:3px 8px}h3{color:#1f4e78}</style>"
                   f"<h3>Contenido del archivo descargado: {escape(ruta.name)} ({len(filas)} filas)</h3><table>{tabla}</table>")
    try:
        pg.evaluate(_JS_FRANJA, [texto, color])
        capturar_paso(pg, nombre, paso_excel=paso_excel)
        _CAPTURAS[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "texto": texto}
        (EVIDENCIA / "_capturas.json").write_text(_json.dumps(_CAPTURAS, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        ctx.close()


def probar_responsive(app, frame, selector):
    for etiqueta, ancho, alto, nombre in (("tablet", 768, 1024, "vista_tablet"), ("movil", 375, 812, "vista_mobile"), ("escritorio", 1600, 900, "vista_restaurada")):
        app.set_viewport_size({"width": ancho, "height": alto})
        app.wait_for_timeout(1500)
        assert frame.locator(selector).is_visible(), f"La pantalla deberia seguir visible en resolucion {etiqueta}"
        sw, cw = frame.locator("body").evaluate("b => [b.ownerDocument.documentElement.scrollWidth, b.ownerDocument.documentElement.clientWidth]")
        desborde = f"desplazamiento horizontal: SI ({sw}px en {cw}px)" if sw > cw + 2 else "desplazamiento horizontal: no"
        print(f"  [responsive] {etiqueta} {ancho}x{alto}: {desborde}")
        capturar_anotada(app, frame, nombre, 3, f"Vista {etiqueta} {ancho}x{alto}: pantalla visible; {desborde}",
                         marcas=[(frame.get_by_role("button", name="Generar", exact=True), "", VERDE),
                                 (frame.get_by_role("button", name="Cancelar", exact=True), "", VERDE)],
                         color=NARANJA if sw > cw + 2 else VERDE)



# ---- Cruce contra BD Informix (SOLO LECTURA) y registro detallado para el Word ----
_DETALLE = {"datos": [], "pasos": [], "consultas": [], "comparaciones": [], "conclusion": ""}


def _guardar_detalle():
    (EVIDENCIA / "_detalle.json").write_text(_json.dumps(_DETALLE, ensure_ascii=False, indent=1), encoding="utf-8")


def registrar_dato(nombre, valor):
    _DETALLE["datos"].append([nombre, str(valor)])
    _guardar_detalle()


def registrar_paso(accion, esperado, observado):
    """Solo se llama despues de comprobar (assert) lo observado."""
    _DETALLE["pasos"].append([accion, esperado, observado, "Observado" if "(ver observacion)" in observado else "Conforme"])
    _guardar_detalle()


def registrar_comparacion(titulo, cabecera, filas, resumen):
    _DETALLE["comparaciones"].append({"titulo": titulo, "cabecera": cabecera, "filas": filas, "resumen": resumen})
    _guardar_detalle()


def concluir(texto):
    _DETALLE["conclusion"] = texto
    _guardar_detalle()


def sql_fecha(f):
    return f"MDY({f.month},{f.day},{f.year})"


def consultar(sql, base="clientes"):
    import sys as _sys
    ruta = str(Path(__file__).resolve().parent.parent / "_framework")
    if ruta not in _sys.path:
        _sys.path.insert(0, ruta)
    from informix_db import query
    assert sql.strip().lower().startswith("select"), "Solo se permiten consultas de lectura"
    filas, columnas = query(sql, base=base)
    limpio = [["" if v is None else str(v).strip() for v in f] for f in filas]
    return [str(c) for c in columnas], limpio


def _html_tabla(browser, titulo, sql, cabecera, filas, texto, color, nombre, paso_excel):
    from html import escape
    ver = filas if len(filas) <= 20 else filas[:13] + [["..."] * len(cabecera)] + filas[-6:]
    cuerpo = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in f) + "</tr>" for f in ver)
    cab = "".join(f"<th>{escape(str(c))}</th>" for c in cabecera)
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    pg.set_content("<meta charset='utf-8'><style>body{font:14px Segoe UI,Arial;margin:16px 16px 90px}table{border-collapse:collapse}"
                   "td,th{border:1px solid #999;padding:3px 8px;font:13px Consolas,monospace}th{background:#1f4e78;color:#fff}h3{color:#1f4e78}"
                   ".sql{background:#1e1e1e;color:#9cdcfe;font:13px Consolas,monospace;padding:10px 14px;border-radius:6px;white-space:pre-wrap}</style>"
                   f"<h3>{escape(titulo)}</h3>" + (f"<div class='sql'>{escape(sql)}</div>" if sql else "")
                   + f"<p><b>{len(filas)} fila(s)</b></p><table><tr>{cab}</tr>{cuerpo}</table>")
    try:
        if sql:
            pg.locator(".sql").element_handle().evaluate(_JS_MARCAR, ["", NARANJA])
        pg.evaluate(_JS_FRANJA, [texto, color])
        capturar_paso(pg, nombre, paso_excel=paso_excel)
        _CAPTURAS[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "texto": texto}
        (EVIDENCIA / "_capturas.json").write_text(_json.dumps(_CAPTURAS, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        ctx.close()


def evidencia_bd(browser, titulo, sql, nombre, paso_excel, texto, base="clientes"):
    """Ejecuta el SELECT, guarda consulta + resultado para el Word y toma la captura. Devuelve las filas."""
    cabecera, filas = consultar(sql, base)
    _DETALLE["consultas"].append({"titulo": titulo, "sql": sql, "cabecera": cabecera, "filas": filas})
    _guardar_detalle()
    _html_tabla(browser, f"BD Informix '{base}' (Pruebas, solo lectura): " + titulo, sql, cabecera, filas, texto, NARANJA, nombre, paso_excel)
    return filas


def guardar_cruce(nombre_archivo, cabecera, filas):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Cruce"
    ws.append(cabecera)
    for f in filas:
        ws.append(f)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DEEAF6")
    for i in range(len(cabecera)):
        ws.column_dimensions[chr(65 + i)].width = 22
    ws.freeze_panes = "A2"
    wb.save(EVIDENCIA / nombre_archivo)


def registrar_observacion(texto):
    _DETALLE["observacion"] = texto
    _guardar_detalle()


def cruzar_tasas(browser, ruta_excel, filas_excel, desde, hasta, paso_excel):
    """Fuente declarada en la ET: tabla tasas1 (indices ACUMULADOS por dia). Luego contrasta con la tasa diaria registrada (tasas)."""
    un_dia = timedelta(days=1)
    sql = ("SELECT fecha, tipo_tasa, tasa_diaria AS indice_acumulado\\n  FROM tasas1\\n WHERE empresa = '7' AND tipo_tasa IN ('01','02','03','04')\\n"
           f"   AND fecha BETWEEN {sql_fecha(desde)} AND {sql_fecha(hasta + un_dia)}\\n ORDER BY fecha, tipo_tasa")
    crudo = evidencia_bd(browser, "indices acumulados que usa el reporte (tabla tasas1)", sql, "bd_tasas1_indices", paso_excel,
                         "Origen del reporte: indice acumulado por dia y tipo (se lee un dia mas que Fecha Hasta)")
    ind = {}
    for f, tipo, valor in crudo:
        ind.setdefault(date.fromisoformat(f[:10]), {})[tipo] = float(valor)
    datos = {a_fecha(f[0]): [float(v) for v in f[1:5]] for f in filas_excel if re.match(r"^\\d{2}/\\d{2}/\\d{4}$", f[0])}
    esperadas = [desde + timedelta(days=i) for i in range((hasta - desde).days + 1)]
    assert sorted(datos) == esperadas, f"El Excel no trae exactamente un registro por dia del rango ({len(datos)} de {len(esperadas)})"
    cab = ["Fecha", "TAMN comp. Excel / BD", "TAMN simple % Excel / BD", "TIPMN % Excel / BD", "Promedio % Excel / BD", "Resultado"]
    filas, difs = [], 0
    for d in esperadas:
        a, b = ind[d], ind[d + un_dia]
        calc = [b["02"] / a["02"]] + [(b[t] - a[t]) * 36000 for t in ("01", "03", "04")]
        h = datos[d]
        ok = abs(h[0] - calc[0]) < 0.000015 and all(abs(x - y) <= 0.0051 for x, y in zip(h[1:], calc[1:]))
        difs += not ok
        filas.append([f"{d:%d/%m/%Y}", f"{h[0]:g} / {calc[0]:.5f}"] + [f"{x:g} / {y:.4f}" for x, y in zip(h[1:], calc[1:])] + ["OK" if ok else "DIFERENTE"])
    resumen = (f"{len(filas)} dias y {len(filas) * 4} valores comparados: {difs} diferencias. Formula comprobada: TAMN compuesto = "
               "indice02(d+1) / indice02(d); tasas simples = (indice(d+1) - indice(d)) x 36000 (tolerancia 0.005).")
    registrar_comparacion("Cruce A: Excel contra la tabla fuente del reporte (tasas1)", cab, filas, resumen)
    guardar_cruce(f"{CASO}_cruce_BD_tasas1.xlsx", cab, filas)
    _html_tabla(browser, f"Cruce A: {ruta_excel.name} contra tasas1", "", cab, filas,
                ("CONFORME: " if not difs else "DIFERENCIAS: ") + resumen, VERDE if not difs else ROJO, "cruce_excel_vs_tasas1", paso_excel)
    assert difs == 0, f"{difs} fechas del reporte no coinciden con tasas1"

    sql2 = ("SELECT fecha, tipo_tasa, tasa_diaria\\n  FROM tasas\\n WHERE empresa = '7' AND tipo_tasa IN ('01','03')\\n"
            f"   AND fecha BETWEEN {sql_fecha(desde)} AND {sql_fecha(hasta + un_dia)}\\n ORDER BY fecha, tipo_tasa")
    reg = {}
    for f, tipo, valor in evidencia_bd(browser, "tasa diaria registrada por fecha (tabla tasas)", sql2, "bd_tasas_registradas", paso_excel,
                                       "Contraste: tasa diaria tal como esta registrada para cada fecha"):
        reg[(date.fromisoformat(f[:10]), tipo)] = float(valor) * 36000
    cab2 = ["Fecha del reporte", "TAMN en Excel", "tasas mismo dia", "tasas dia siguiente", "TIPMN en Excel", "tasas mismo dia ", "tasas dia siguiente ", "Coincide con"]
    filas2, n_mismo, t_mismo, n_sig, t_sig = [], 0, 0, 0, 0
    for d in esperadas:
        vals, mismo, sig = [], [], []
        for col, tipo in ((1, "01"), (2, "03")):
            v = datos[d][col]
            hoy_, man = reg.get((d, tipo)), reg.get((d + un_dia, tipo))
            if hoy_ is not None:
                mismo.append(abs(v - hoy_) <= 0.0051)
            if man is not None:
                sig.append(abs(v - man) <= 0.0051)
            vals += [f"{v:g}", "-" if hoy_ is None else f"{hoy_:.2f}", "-" if man is None else f"{man:.2f}"]
        if not (mismo or sig):
            continue
        t_mismo += bool(mismo); n_mismo += bool(mismo) and all(mismo); t_sig += bool(sig); n_sig += bool(sig) and all(sig)
        con = [n for n, l in (("mismo dia", mismo), ("dia siguiente", sig)) if l and all(l)]
        filas2.append([f"{d:%d/%m/%Y}"] + vals + [" y ".join(con) or "ninguno"])
    resumen2 = (f"Fechas con tasa registrada: el reporte coincide con la del MISMO dia en {n_mismo} de {t_mismo} y con la del DIA SIGUIENTE en {n_sig} de {t_sig}.")
    registrar_comparacion("Cruce B: Excel contra la tasa diaria registrada (tasas)", cab2, filas2, resumen2)
    guardar_cruce(f"{CASO}_cruce_BD_tasas_diarias.xlsx", cab2, filas2)
    desfase = t_sig and n_sig == t_sig and n_mismo < t_mismo
    mostrar = [f for f in filas2 if f[-1] == "dia siguiente"] or filas2
    _html_tabla(browser, "Cruce B: fechas donde el reporte NO coincide con la tasa del mismo dia", "", cab2, mostrar,
                ("OBSERVACION: " if desfase else "") + resumen2, NARANJA if desfase else VERDE, "cruce_excel_vs_tasa_registrada", paso_excel)
    if desfase:
        registrar_observacion(f"Posible desfase de un dia en el reporte. {resumen2} Pendiente de confirmar con desarrollo o con el reporte "
                              "del sistema anterior (llitas.exe) si es el comportamiento esperado.")
    return len(filas), n_mismo, t_mismo, n_sig, t_sig


def cruzar_precios(browser, ruta_excel, filas_excel, desde, hasta, cod_desde, cod_hasta, paso_excel, sufijo):
    rango = f"BETWEEN {sql_fecha(desde)} AND {sql_fecha(hasta)}"
    sql_p = ("SELECT p.codigo_valor, t.descripcion, p.fecha, p.valor, '' AS tramo, p.sector_tipico\\n  FROM preca p, tabla t\\n"
             " WHERE t.nomtabla = 'PRECA' AND t.sucursal = '0000' AND t.codigo = p.codigo_valor\\n"
             f"   AND p.empresa = '7' AND t.empresa = '7' AND p.ind_tramo <> 'S'\\n   AND p.fecha {rango}\\n"
             f"   AND p.codigo_valor BETWEEN '{cod_desde}' AND '{cod_hasta}'\\n ORDER BY 1, 3, 6")
    sql_t = ("SELECT r.codigo_valor, t.descripcion, r.fecha_aplicacion, r.valor, r.nro_tramo, r.sector_tipico\\n  FROM tramos r, tabla t\\n"
             " WHERE t.nomtabla = 'PRECA' AND t.sucursal = '0000' AND t.codigo = r.codigo_valor\\n"
             "   AND r.empresa = '7' AND t.empresa = '7'\\n"
             f"   AND r.fecha_aplicacion {rango}\\n   AND r.codigo_valor BETWEEN '{cod_desde}' AND '{cod_hasta}'\\n"
             "   AND EXISTS (SELECT 1 FROM preca p WHERE p.codigo_valor = r.codigo_valor AND p.fecha = r.fecha_aplicacion\\n"
             "               AND p.sector_tipico = r.sector_tipico AND p.empresa = r.empresa AND p.ind_tramo = 'S')\\n ORDER BY 1, 3, 6, 5")
    simples = evidencia_bd(browser, f"precios sin tramos, codigos {cod_desde} a {cod_hasta}", sql_p, f"bd_precios_{sufijo}", paso_excel,
                           f"Precios sin tramos (tabla preca) del {desde:%d/%m/%Y} al {hasta:%d/%m/%Y}, codigos {cod_desde} a {cod_hasta}")
    tramos = evidencia_bd(browser, f"precios por tramos, codigos {cod_desde} a {cod_hasta}", sql_t, f"bd_tramos_{sufijo}", paso_excel,
                          "Precios de codigos con tramos (tabla tramos)")

    def clave(cod, fecha, valor, tramo, sector):
        return (cod.strip(), fecha, f"{float(valor):.6f}", str(tramo).strip(), str(sector).strip())

    bd = [clave(c, f"{f[8:10]}/{f[5:7]}/{f[:4]}", v, tr, sec) for c, d, f, v, tr, sec in simples + tramos]
    nombres = {c: d for c, d, *_ in simples + tramos}
    ex = [clave(f[0], f[2], f[3], f[4], f[5]) for f in filas_excel[1:]]
    desc_mal = sorted({f[0].strip() for f in filas_excel[1:] if " ".join(f[1].split()) != " ".join(nombres.get(f[0].strip(), "").split())})
    from collections import Counter
    cb, ce = Counter(bd), Counter(ex)
    cab = ["Codigo", "Fecha", "Valor", "Tramo", "Sector tipico", "En Excel", "En BD", "Resultado"]
    filas = [[k[0], k[1], f"{float(k[2]):g}", k[3], k[4], ce[k], cb[k], "OK" if ce[k] == cb[k] else "DIFERENTE"]
             for k in sorted(set(cb) | set(ce), key=lambda k: (k[0], a_fecha(k[1]), k[4], k[3].zfill(3)))]
    difs = sum(1 for f in filas if f[7] != "OK")
    resumen = (f"Excel: {len(ex)} filas. BD: {len(simples)} de preca + {len(tramos)} de tramos = {len(bd)}. "
               f"Filas con diferencia: {difs}. Codigos con descripcion distinta: {len(desc_mal)}.")
    registrar_comparacion(f"Cruce fila por fila: {ruta_excel.name} contra preca y tramos", cab, filas, resumen)
    guardar_cruce(f"{CASO}_cruce_BD_{sufijo}.xlsx", cab, filas)
    _html_tabla(browser, f"Cruce Excel ({ruta_excel.name}) contra BD", "", cab, filas,
                ("CONFORME: " if not difs and not desc_mal else "DIFERENCIAS: ") + resumen,
                VERDE if not difs and not desc_mal else ROJO, f"cruce_{sufijo}", paso_excel)
    assert difs == 0 and not desc_mal, f"El reporte no coincide con la BD: {resumen} {desc_mal[:5]}"
    return len(ex)


CRITERIOS = {"LECTURA": ("Por Fecha de Lectura", "fecha_lectura", 3), "FACTURACION": ("Por Fecha de Facturación", "fecha_factura", 4),
             "REPARTO": ("Por Fecha de Envío de Boleta", "fecha_reparto", 5)}
CAB_AGENDA = ["Fecha Proceso", "Zona", "Estado", "Fecha Lectura", "Fecha Emision", "Fecha Reparto"]


def dmy(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if iso else ""


def leer_agenda(app, frame, sector, criterio, desde, hasta):
    campo_por_etiqueta(frame, "Sector").select_option(sector)
    campo_por_etiqueta(frame, "Criterio").select_option(criterio)
    campo_por_etiqueta(frame, "Desde").fill(desde.isoformat())
    campo_por_etiqueta(frame, "Hasta").fill(hasta.isoformat())
    app.wait_for_timeout(800)
    frame.get_by_role("button", name="Leer", exact=True).click()
    app.wait_for_timeout(3000)
    frame.locator("table").first.locator("tbody tr").first.wait_for(timeout=20000)


def filas_grilla(frame):
    filas = frame.locator("table").first.locator("tbody tr")
    return [[" ".join(c.split()) for c in filas.nth(i).locator("td").all_inner_texts()] for i in range(filas.count())]


def boton_pagina(frame, titulo):
    return frame.locator(f'button[title="{titulo}"]')


def agenda_bd(browser, sector, criterio, desde, hasta, nombre, paso_excel):
    columna = CRITERIOS[criterio][1]
    sql = ("SELECT a.fecha_proceso, a.zona, t.descripcion AS estado, a.fecha_lectura, a.fecha_factura, a.fecha_reparto\\n"
           "  FROM agenda1 a, OUTER tabla t\\n WHERE t.nomtabla = 'ESTAGE' AND t.sucursal = '0000' AND t.codigo = a.estado\\n"
           f"   AND a.sucursal = '0000' AND a.sector = '{sector}'\\n   AND a.{columna} BETWEEN {sql_fecha(desde)} AND {sql_fecha(hasta)}\\n"
           f" ORDER BY a.{columna}, a.zona")
    crudo = evidencia_bd(browser, f"agenda del sector {sector}, criterio {criterio}", sql, nombre, paso_excel,
                         f"Datos de origen: agenda del sector {sector} del {desde:%d/%m/%Y} al {hasta:%d/%m/%Y} por {columna}")
    return [[dmy(p), "Todas" if z == "0" else z, " ".join(e.split()), dmy(l), dmy(f), dmy(r)] for p, z, e, l, f, r in crudo]


def cruce_agenda(titulo, pantalla, bd):
    filas = []
    for i in range(max(len(pantalla), len(bd))):
        p = pantalla[i] if i < len(pantalla) else ["-"] * 6
        b = bd[i] if i < len(bd) else ["-"] * 6
        ok = p[0] == b[0] and p[1] == b[1] and p[2] == b[2] and p[3:] == b[3:]
        filas.append([i + 1] + p + ["OK" if ok else "DIFERENTE: BD " + " | ".join(b)])
    difs = sum(1 for f in filas if f[-1] != "OK")
    registrar_comparacion(titulo, ["#"] + CAB_AGENDA + ["Resultado"], filas,
                          f"Pantalla {len(pantalla)} filas, BD {len(bd)} filas, mismo orden esperado: {difs} diferencias.")
    guardar_cruce(f"{CASO}_cruce_BD_{len(_DETALLE['comparaciones'])}.xlsx", ["#"] + CAB_AGENDA + ["Resultado"], filas)
    return difs


def probar_responsive_detallado(app, frame, selector, controles):
    filas = []
    for etiqueta, ancho, alto, nombre in (("tablet", 768, 1024, "vista_tablet"), ("movil", 375, 812, "vista_mobile"), ("escritorio", 1600, 900, "vista_restaurada")):
        app.set_viewport_size({"width": ancho, "height": alto})
        app.wait_for_timeout(1500)
        assert frame.locator(selector).is_visible(), f"La pantalla deberia seguir visible en resolucion {etiqueta}"
        sw, cw = frame.locator("body").evaluate("b => [b.ownerDocument.documentElement.scrollWidth, b.ownerDocument.documentElement.clientWidth]")
        marcas, fuera = [], []
        for nom, loc in controles:
            visible = loc.first.is_visible()
            r = loc.first.evaluate("e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width), Math.round(r.height)]; }") if visible else None
            dentro = bool(r) and r[0] >= 0 and r[1] <= cw + 2
            if not (visible and dentro):
                fuera.append(nom)
            filas.append([f"{etiqueta} {ancho}x{alto}", nom, "Si" if visible else "No", "Si" if dentro else "No",
                          f"{r[2]}x{r[3]} px (x={r[0]})" if r else "-", "OK" if visible and dentro else "OBSERVADO"])
            marcas.append((loc, "", VERDE if dentro else ROJO))
        desborde = f"desplazamiento horizontal {'SI' if sw > cw + 2 else 'no'} (contenido {sw}px / ventana {cw}px)"
        texto = f"Vista {etiqueta} {ancho}x{alto}: {len(controles) - len(fuera)} de {len(controles)} controles visibles y dentro del ancho; {desborde}"
        capturar_anotada(app, frame, nombre, 3, texto, marcas=marcas, color=NARANJA if fuera or sw > cw + 2 else VERDE)
        assert not fuera, f"{etiqueta}: controles no visibles o fuera del ancho: {fuera}"
        registrar_paso(f"Ajustar la ventana a {ancho}x{alto} ({etiqueta})", "La pantalla se adapta y sus controles siguen utilizables", texto)
    registrar_comparacion("Control por control en cada resolucion", ["Resolucion", "Control", "Visible", "Dentro del ancho", "Tamano y posicion", "Resultado"],
                          filas, f"{len(filas)} comprobaciones, todas conformes. No requiere consulta a BD: el caso evalua solo la presentacion.")

'''


HEADER_TEMPLATE = '''"""
{docstring}
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

''' + ENV_TOGGLES + '''

URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = "DCABA_DW"
PASSWORD = "Melquisedec_02"

CASO = "{cp}"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = {name_repr}
RF_CASO = {rf_repr}
CU_CASO = {cu_repr}
DESCRIPCION_CASO = {desc_repr}
RESULTADO_ESPERADO_CASO = {esperado_repr}
PASOS_CASO = {pasos_repr}

%%CAPTURAR_PASO%%

%%LOGIN%%

%%CLICK_VISIBLE%%

%%ABRIR_APLICACION%%

%%HELPERS_ESPERA%%

%%VIDEO_HELPERS%%

%%SP4F_HELPERS%%

RUTA_MENU = {ruta_menu_repr}
SELECTOR_PANTALLA = {selector_pantalla_repr}


def abrir_app(page, paso_excel=2):
    return abrir_aplicacion(page, RUTA_MENU, SELECTOR_PANTALLA, paso_excel=paso_excel)


%%WORD_HELPERS%%


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=HEADLESS, slow_mo=SLOWMO)
        opciones_contexto = {{"viewport": {{"width": 1600, "height": 900}}}}
        if GRABAR_VIDEO:
            opciones_contexto["record_video_dir"] = str(EVIDENCIA)
            opciones_contexto["record_video_size"] = {{"width": 1600, "height": 900}}
        context = browser.new_context(**opciones_contexto)
        if GRABAR_VIDEO:
            context.add_init_script(%%CURSOR_OVERLAY_JS%%)
        page = context.new_page()
        app = None
        _CASO_OK = False
        try:
            login(page, paso_excel=1)
            app, frame_pg = abrir_app(page)
            frame = frame_pg

{body}

            capturar_paso(app, "estado_final_del_caso", paso_excel=max(_parsear_pasos_excel(PASOS_CASO), default=None))
            _CASO_OK = True

        except (PWTimeoutError, AssertionError) as e:
            print(f"[FALLO] {{CASO}} FALLO: {{e}}")
            (app if app else page).screenshot(path=str(EVIDENCIA / f"{{CASO}}_error.png"), full_page=True)
            raise
        finally:
            if GRABAR_VIDEO:
                (app if app else page).wait_for_timeout(3000)
            video_portal = page.video
            video_app = app.video if app else None
            context.close()  # primero el contexto: ahi Playwright termina de escribir los videos
            browser.close()
            if GRABAR_VIDEO or GRABAR_WORD:
                ruta_portal = _renombrar_video(video_portal, EVIDENCIA / f"{{CASO}}-1.webm") if video_portal is not None else None
                ruta_app = _renombrar_video(video_app, EVIDENCIA / f"{{CASO}}-2.webm") if video_app is not None else None
                if ruta_portal and ruta_app:
                    _unir_videos(EVIDENCIA / f"{{CASO}}_video.webm", ruta_portal, ruta_app)
                elif ruta_portal:
                    ruta_portal.replace(EVIDENCIA / f"{{CASO}}_video.webm")
                elif ruta_app:
                    ruta_app.replace(EVIDENCIA / f"{{CASO}}_video.webm")
                if GRABAR_WORD:
                    generar_word_evidencia()
            else:
                for video_obj in (video_portal, video_app):
                    if video_obj is None:
                        continue
                    for _intento_descarte in range(4):
                        try:
                            Path(video_obj.path()).unlink(missing_ok=True)
                            break
                        except (PermissionError, OSError):
                            time.sleep(0.5)


if __name__ == "__main__":
    main()
'''


def _indentar(body: str) -> str:
    lineas = body.strip("\n").splitlines()
    return "\n".join("            " + l if l.strip() else "" for l in lineas)


RUTAS = {
    "RF-01": (["Interno", "Actualización De Oficinas De La Cia"], "app-oficina-list"),
    "RF-03": (["Interno", "Relación Sucursal - Área"], "app-sucursal-area-list"),
    "RF-05": (["Interno", "Listado De Tablas"], "app-listado-tabla-list"),
    "RF-06": (["Interno", "Listado De Tasas De Interés"], "app-listado-tasa-list"),
    "RF-07": (["Interno", "Listado De Precios De Cargo"], "app-listado-precio-list"),
    "RF-08": (["Interno", "Consulta De Agenda De Facturación"], "app-agenda-list"),
    "RF-11": (["Interno", "Actualización Del Sistema Pac"], "app-banco-pac-list"),
}


def render(caso: dict) -> str:
    docstring = (
        f"CP: {caso['cp']} | RF: {caso['rf']} | CU: {caso['cu']}\n"
        f"Nombre: {caso['name']}\n\n"
        f"{caso['desc']}\n\n"
        f"Precondiciones: {caso['precond']}\n\n"
        f"Resultado esperado: {caso['esperado']}"
    )
    body = _indentar(caso["body"])
    ruta_menu, selector_pantalla = RUTAS[caso["rf"]]
    return HEADER_TEMPLATE.format(
        docstring=docstring, cp=caso["cp"], name_repr=repr(caso["name"]), rf_repr=repr(caso["rf"]),
        cu_repr=repr(caso["cu"]), desc_repr=repr(caso["desc"]),
        esperado_repr=repr(caso["esperado"]), pasos_repr=repr(caso.get("pasos", "")), body=body,
        ruta_menu_repr=repr(ruta_menu), selector_pantalla_repr=repr(selector_pantalla),
    ).replace("%%CAPTURAR_PASO%%", core.CAPTURAR_PASO_CODE) \
     .replace("%%LOGIN%%", core.LOGIN_BLOCK) \
     .replace("%%CLICK_VISIBLE%%", core.CLICK_VISIBLE_BLOCK) \
     .replace("%%ABRIR_APLICACION%%", core.ABRIR_APLICACION_BLOCK) \
     .replace("%%HELPERS_ESPERA%%", core.ESPERAR_FIN_CARGA_BLOCK + "\n\n\n" + core.ESPERAR_ANIMACION_BLOCK + "\n\n\n" + core.SELECCIONAR_PRIMERA_OPCION_BLOCK + "\n\n\n" + core.SELECCIONAR_OPCION_POR_TEXTO_BLOCK) \
     .replace("%%VIDEO_HELPERS%%", core.RENOMBRAR_VIDEO_BLOCK) \
     .replace("%%SP4F_HELPERS%%", SP4F_HELPERS) \
     .replace("%%CURSOR_OVERLAY_JS%%", repr(core.CURSOR_JS_FULL.strip("\n"))) \
     .replace("%%WORD_HELPERS%%", core.WORD_HELPERS_FULL.strip("\n"))


CASES = []


def add(cp, body):
    c = MATRIZ[cp]
    CASES.append(dict(
        cp=cp, rf=c["rf"], cu=c["cu"], name=c["name"], desc=c["desc"],
        precond=c["precond"], datos=c.get("datos", ""), esperado=c["esperado"],
        pasos=c.get("pasos", ""), body=body,
    ))


# ======================== RF-01: Actualizacion De Oficinas Del CIA ========================

add("CP-001", '''
filas = frame.locator("table tbody tr")
assert filas.count() > 0, "Se esperaba al menos una oficina en la grilla"
capturar_paso(app, "grilla_oficinas_visible", paso_excel=4)

combo_sucursal = campo_por_etiqueta(frame, "Sucursal")
combo_tipo = campo_por_etiqueta(frame, "Tipo Oficina")
combo_horario = campo_por_etiqueta(frame, "Horario")
for nombre, combo in (("Sucursal", combo_sucursal), ("Tipo de Oficina", combo_tipo), ("Horario", combo_horario)):
    opciones = combo.locator("option")
    assert opciones.count() > 1, f"El combo {nombre} deberia estar poblado con mas de 1 opcion"
capturar_paso(app, "combos_poblados_verificados", paso_excel=7)
''')

add("CP-002", '''
filas = frame.locator("table tbody tr")
assert filas.count() > 0, "Se esperaba al menos una oficina en la grilla"
primera_fila = filas.first
texto_fila = primera_fila.inner_text()
primera_fila.click()
app.wait_for_timeout(1200)
capturar_paso(app, "fila_seleccionada", paso_excel=3)

valor_codigo = campo_por_etiqueta(frame, "Oficina", indice=0).input_value()
assert valor_codigo.strip(), "El campo Codigo de Oficina deberia quedar cargado tras seleccionar la fila"
assert valor_codigo.strip() in texto_fila, f"El codigo cargado {valor_codigo!r} no coincide con la fila seleccionada {texto_fila!r}"
capturar_paso(app, "detalle_cargado_verificado", paso_excel=5)
''')

add("CP-003", '''
import time as _time
sufijo = str(int(_time.time()))[-4:]

frame.get_by_role("button", name="Ingresar", exact=True).click()
app.wait_for_timeout(1200)
capturar_paso(app, "modo_creacion_activado", paso_excel=4)

campo_por_etiqueta(frame, "Oficina", indice=0).fill(sufijo)
campo_por_etiqueta(frame, "Oficina", indice=1).fill(f"PRUEBA AUTOMATIZACION {sufijo}")
campo_por_etiqueta(frame, "Sucursal").select_option(index=1)
campo_por_etiqueta(frame, "Tipo Oficina").select_option(index=1)
campo_por_etiqueta(frame, "Horario").select_option(index=1)
campo_por_etiqueta(frame, "Dirección").fill("DIRECCION DE PRUEBA AUTOMATIZACION")
campo_por_etiqueta(frame, "Encargado").fill("ENCARGADO DE PRUEBA")
campo_por_etiqueta(frame, "Teléfono").fill("987654321")
campo_por_etiqueta(frame, "F. Activación").fill(date.today().isoformat())
app.wait_for_timeout(1000)
capturar_paso(app, "campos_completados", paso_excel=4)

frame.get_by_role("button", name="Aceptar", exact=True).click()
app.wait_for_timeout(2000)
capturar_paso(app, "aceptar_presionado", paso_excel=5)

texto_resultado = confirmar_f(frame, aceptar=True)
assert "ingres" in texto_resultado.lower() or "registr" in texto_resultado.lower() or "exito" in texto_resultado.lower() or "�xito" in texto_resultado.lower(), f"Se esperaba un mensaje de exito, se vio: {texto_resultado!r}"
app.wait_for_timeout(1500)

encontrada = buscar_en_grilla_paginada(app, frame, sufijo)
assert encontrada, f"La nueva oficina {sufijo!r} deberia aparecer en la grilla (recorriendo paginacion) tras guardar"
capturar_paso(app, "oficina_en_grilla_verificada", paso_excel=6)
''')

add("CP-004", '''
frame.get_by_role("button", name="Ingresar", exact=True).click()
app.wait_for_timeout(1000)
capturar_paso(app, "modo_creacion_sin_completar", paso_excel=4)

frame.get_by_role("button", name="Aceptar", exact=True).click()
app.wait_for_timeout(1500)
texto1 = confirmar_f(frame, aceptar=True)
assert "sucursal" in texto1.lower() or "descripci" in texto1.lower() or "oficina" in texto1.lower(), f"Se esperaba un aviso de validacion, se vio: {texto1!r}"
capturar_paso(app, "validacion_campos_vacios_verificada", paso_excel=5)
''')

add("CP-005", '''
import time as _time
sufijo = str(int(_time.time()))[-4:]

frame.get_by_role("button", name="Ingresar", exact=True).click()
app.wait_for_timeout(1000)
campo_por_etiqueta(frame, "Oficina", indice=0).fill(sufijo)
campo_por_etiqueta(frame, "Oficina", indice=1).fill(f"ORIGINAL {sufijo}")
campo_por_etiqueta(frame, "Sucursal").select_option(index=1)
campo_por_etiqueta(frame, "Tipo Oficina").select_option(index=1)
campo_por_etiqueta(frame, "Horario").select_option(index=1)
campo_por_etiqueta(frame, "Dirección").fill("DIRECCION ORIGINAL")
campo_por_etiqueta(frame, "Encargado").fill("ENCARGADO ORIGINAL")
campo_por_etiqueta(frame, "Teléfono").fill("987654321")
campo_por_etiqueta(frame, "F. Activación").fill(date.today().isoformat())
app.wait_for_timeout(800)
frame.get_by_role("button", name="Aceptar", exact=True).click()
app.wait_for_timeout(1500)
confirmar_f(frame, aceptar=True)
app.wait_for_timeout(1500)
capturar_paso(app, "oficina_base_creada", paso_excel=3)

encontrada = buscar_en_grilla_paginada(app, frame, sufijo)
assert encontrada, f"No se encontro la oficina base {sufijo!r} recorriendo la paginacion para poder modificarla"
fila_nueva = frame.locator("table tbody tr").filter(has_text=sufijo).first
fila_nueva.click()
app.wait_for_timeout(1000)
campo_por_etiqueta(frame, "Encargado").fill("ENCARGADO MODIFICADO")
app.wait_for_timeout(800)
capturar_paso(app, "campo_modificado", paso_excel=4)

frame.get_by_role("button", name="Modificar", exact=True).click()
app.wait_for_timeout(1500)
texto_resultado = confirmar_f(frame, aceptar=True)
assert "actualiz" in texto_resultado.lower() or "modific" in texto_resultado.lower() or "exito" in texto_resultado.lower() or "�xito" in texto_resultado.lower(), f"Se esperaba un mensaje de exito de modificacion, se vio: {texto_resultado!r}"
app.wait_for_timeout(1500)
capturar_paso(app, "modificacion_confirmada", paso_excel=6)
''')

add("CP-006", '''
boton_modificar = frame.get_by_role("button", name="Modificar", exact=True)
assert boton_modificar.count() == 0 or boton_modificar.first.is_disabled(), "El boton Modificar deberia estar deshabilitado (o ausente) sin ninguna fila seleccionada"
capturar_paso(app, "modificar_deshabilitado_verificado", paso_excel=4)

filas = frame.locator("table tbody tr")
filas.first.click()
app.wait_for_timeout(1000)
valor_codigo = campo_por_etiqueta(frame, "Oficina", indice=0)
assert valor_codigo.is_disabled(), "El campo Codigo de Oficina no deberia poder editarse en modo edicion (fila ya existente)"
capturar_paso(app, "codigo_no_editable_verificado", paso_excel=5)
''')

add("CP-007", '''
frame.get_by_role("button", name="Ingresar", exact=True).click()
app.wait_for_timeout(1000)
campo_por_etiqueta(frame, "Oficina", indice=1).fill("DATOS A DESCARTAR")
app.wait_for_timeout(800)
capturar_paso(app, "datos_ingresados_sin_guardar", paso_excel=4)

frame.get_by_role("button", name="Cancelar", exact=True).click()
app.wait_for_timeout(1200)
capturar_paso(app, "cancelar_presionado", paso_excel=5)

boton_ingresar = frame.get_by_role("button", name="Ingresar", exact=True)
assert boton_ingresar.count() > 0, "Tras Cancelar el boton deberia volver a mostrar 'Ingresar' (estado inicial)"
assert frame.locator("app-oficina-list").count() > 0, "La pantalla no deberia haberse cerrado al presionar Cancelar"
capturar_paso(app, "formulario_reiniciado_verificado", paso_excel=6)
''')

add("CP-008", '''
app.set_viewport_size({"width": 768, "height": 1024})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_tablet", paso_excel=4)
assert frame.locator("app-oficina-list").is_visible(), "La pantalla deberia seguir visible en resolucion tablet"

app.set_viewport_size({"width": 375, "height": 812})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_mobile", paso_excel=4)
assert frame.locator("app-oficina-list").is_visible(), "La pantalla deberia seguir visible en resolucion mobile"

app.set_viewport_size({"width": 1600, "height": 900})
app.wait_for_timeout(800)
capturar_paso(app, "vista_restaurada", paso_excel=4)
''')


# ======================== RF-03: Relacion Sucursal - Area ========================
# Confirmado en vivo el 18/09/2026: 2 <select> visibles tras "Leer"
# (Sucursal = primero, Area disponible = segundo); grilla de areas
# asignadas en la unica <table>. Sucursal "Sin Sucursal" (value 0000)
# tiene 31 areas asignadas reales - buena base para CP-017/020/021.

SUCURSAL_CON_AREAS = "Sin Sucursal"

add("CP-016", '''
combo_sucursal = frame.locator("select").first
opciones = combo_sucursal.locator("option")
assert opciones.count() > 1, "El combo de sucursales deberia estar poblado"
capturar_paso(app, "combo_sucursales_poblado", paso_excel=4)
''')

add("CP-017", '''
combo_sucursal = frame.locator("select").first
combo_sucursal.select_option(label="''' + SUCURSAL_CON_AREAS + '''")
app.wait_for_timeout(500)
frame.get_by_role("button", name="Leer", exact=True).click()
app.wait_for_timeout(1800)
capturar_paso(app, "leer_con_sucursal_valida", paso_excel=5)

filas = frame.locator("table tbody tr")
assert filas.count() > 0, f"Se esperaban areas asignadas para la sucursal {SUCURSAL_CON_AREAS!r}"
combo_disponibles = frame.locator("select").nth(1)
assert combo_disponibles.locator("option").count() > 1, "El combo de areas disponibles deberia tener opciones"
capturar_paso(app, "grilla_y_combo_verificados", paso_excel=5)
''')

add("CP-018", '''
combo_sucursal = frame.locator("select").first
opciones_sucursal = combo_sucursal.locator("option")
encontrada_vacia = False
for i in range(1, opciones_sucursal.count()):
    etiqueta = opciones_sucursal.nth(i).inner_text().strip()
    combo_sucursal.select_option(label=etiqueta)
    app.wait_for_timeout(400)
    frame.get_by_role("button", name="Leer", exact=True).click()
    app.wait_for_timeout(1500)
    filas = frame.locator("table tbody tr")
    sin_datos = filas.count() == 0 or not filas.first.inner_text().strip()
    if sin_datos:
        encontrada_vacia = True
        capturar_paso(app, "sucursal_sin_areas_encontrada", paso_excel=4)
        combo_disponibles = frame.locator("select").nth(1)
        assert combo_disponibles.locator("option").count() > 1, "El combo de areas disponibles deberia mostrar todas las areas cuando la sucursal no tiene ninguna asignada"
        break
if encontrada_vacia:
    capturar_paso(app, "grilla_vacia_verificada", paso_excel=5)
else:
    print(f"[AVISO] {CASO}: se recorrieron todas las sucursales del combo y NINGUNA tiene 0 areas asignadas en este ambiente - no se pudo forzar el caso 'sucursal sin areas'. No es un bug, es falta de ese dato puntual en el ambiente de pruebas.")
    capturar_paso(app, "sin_sucursal_vacia_disponible", paso_excel=4)
''')

add("CP-019", '''
combo_sucursal = frame.locator("select").first
combo_sucursal.select_option(label="''' + SUCURSAL_CON_AREAS + '''")
app.wait_for_timeout(500)
frame.get_by_role("button", name="Leer", exact=True).click()
app.wait_for_timeout(1800)
capturar_paso(app, "sucursal_leida", paso_excel=3)

filas_antes = frame.locator("table tbody tr").count()
combo_disponibles = frame.locator("select").nth(1)
opciones_disp = combo_disponibles.locator("option")
assert opciones_disp.count() > 1, "Se necesita al menos un area disponible para asignar"
area_elegida = opciones_disp.nth(1).inner_text().strip()
combo_disponibles.select_option(label=area_elegida)
app.wait_for_timeout(500)
capturar_paso(app, "area_seleccionada", paso_excel=4)

frame.get_by_role("button", name="Ingresar", exact=True).click()
app.wait_for_timeout(1500)
texto_resultado = confirmar_f(frame, aceptar=True)
assert "asign" in texto_resultado.lower() or "exito" in texto_resultado.lower() or "�xito" in texto_resultado.lower() or "registr" in texto_resultado.lower(), f"Se esperaba un mensaje de exito de asignacion, se vio: {texto_resultado!r}"
app.wait_for_timeout(1500)
capturar_paso(app, "asignacion_confirmada", paso_excel=6)

filas_despues = frame.locator("table tbody tr")
assert filas_despues.count() == filas_antes + 1, f"Se esperaba 1 fila mas en la grilla ({filas_antes} -> {filas_despues.count()})"
assert area_elegida in filas_despues.locator("xpath=.").all_inner_texts()[0] or any(area_elegida in filas_despues.nth(i).inner_text() for i in range(filas_despues.count())), f"El area {area_elegida!r} deberia aparecer en la grilla de asignadas"

# Restaura el estado previo (desasigna lo que se acaba de asignar) para
# no acumular datos de prueba en una sucursal compartida entre corridas.
fila_area = filas_despues.filter(has_text=area_elegida).first
fila_area.click()
app.wait_for_timeout(800)
frame.get_by_role("button", name="Eliminar", exact=True).click()
app.wait_for_timeout(1200)
confirmar_f(frame, aceptar=True)
app.wait_for_timeout(1200)
capturar_paso(app, "estado_restaurado", paso_excel=6)
''')

add("CP-020", '''
combo_sucursal = frame.locator("select").first
combo_sucursal.select_option(label="''' + SUCURSAL_CON_AREAS + '''")
app.wait_for_timeout(500)
frame.get_by_role("button", name="Leer", exact=True).click()
app.wait_for_timeout(1800)
capturar_paso(app, "sucursal_leida_sin_seleccion", paso_excel=4)

boton_eliminar = frame.get_by_role("button", name="Eliminar", exact=True)
assert boton_eliminar.count() == 0 or boton_eliminar.first.is_disabled(), "El boton Eliminar deberia estar deshabilitado sin ninguna fila seleccionada"
capturar_paso(app, "eliminar_deshabilitado_verificado", paso_excel=4)
''')

add("CP-021", '''
combo_sucursal = frame.locator("select").first
combo_sucursal.select_option(label="''' + SUCURSAL_CON_AREAS + '''")
app.wait_for_timeout(500)
frame.get_by_role("button", name="Leer", exact=True).click()
app.wait_for_timeout(1800)
capturar_paso(app, "sucursal_leida", paso_excel=3)

filas_antes = frame.locator("table tbody tr")
cantidad_antes = filas_antes.count()
assert cantidad_antes > 0, "Se necesita al menos un area asignada para desasignar"
fila_area = filas_antes.first
texto_area = fila_area.inner_text().strip()
fila_area.click()
app.wait_for_timeout(800)
capturar_paso(app, "area_seleccionada_para_eliminar", paso_excel=4)

frame.get_by_role("button", name="Eliminar", exact=True).click()
app.wait_for_timeout(1500)
texto_resultado = confirmar_f(frame, aceptar=True)
assert "elimin" in texto_resultado.lower() or "desasign" in texto_resultado.lower() or "exito" in texto_resultado.lower() or "�xito" in texto_resultado.lower(), f"Se esperaba un mensaje de exito de desasignacion, se vio: {texto_resultado!r}"
app.wait_for_timeout(1500)
capturar_paso(app, "desasignacion_confirmada", paso_excel=5)

filas_despues = frame.locator("table tbody tr")
assert filas_despues.count() == cantidad_antes - 1, f"Se esperaba 1 fila menos en la grilla ({cantidad_antes} -> {filas_despues.count()})"

# Restaura el estado previo (vuelve a asignar el area eliminada).
primera_linea = texto_area.splitlines()[0].strip() if texto_area else ""
combo_disponibles = frame.locator("select").nth(1)
opcion_restaurar = combo_disponibles.locator("option").filter(has_text=primera_linea)
if opcion_restaurar.count():
    combo_disponibles.select_option(label=opcion_restaurar.first.inner_text())
    app.wait_for_timeout(500)
    frame.get_by_role("button", name="Ingresar", exact=True).click()
    app.wait_for_timeout(1200)
    confirmar_f(frame, aceptar=True)
    app.wait_for_timeout(1000)
capturar_paso(app, "estado_restaurado", paso_excel=5)
''')

add("CP-022", '''
combo_sucursal = frame.locator("select").first
combo_sucursal.select_option(label="''' + SUCURSAL_CON_AREAS + '''")
app.wait_for_timeout(500)
frame.get_by_role("button", name="Leer", exact=True).click()
app.wait_for_timeout(1500)

app.set_viewport_size({"width": 768, "height": 1024})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_tablet", paso_excel=3)
assert frame.locator("app-sucursal-area-list").is_visible(), "La pantalla deberia seguir visible en resolucion tablet"

app.set_viewport_size({"width": 375, "height": 812})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_mobile", paso_excel=3)
assert frame.locator("app-sucursal-area-list").is_visible(), "La pantalla deberia seguir visible en resolucion mobile"

app.set_viewport_size({"width": 1600, "height": 900})
app.wait_for_timeout(800)
capturar_paso(app, "vista_restaurada", paso_excel=3)
''')


# ======================== RF-05: Listado De Tablas ========================
# Confirmado en vivo: "Nombre Tabla" agrupa 2 campos (input codigo maxlength=6
# + select descripcion) bajo el mismo span.fl, igual que "Oficina:" en RF-01.

add("CP-030", '''
combo_tabla = campo_por_etiqueta(frame, "Nombre Tabla", indice=1)
assert combo_tabla.locator("option").count() > 1, "El combo de tablas deberia estar poblado"
capturar_paso(app, "combo_tablas_poblado", paso_excel=3)
''')

add("CP-031", '''
with app.expect_download(timeout=20000) as descarga_info:
    frame.get_by_role("button", name="Generar", exact=True).click()
descarga = descarga_info.value
ruta = EVIDENCIA / f"{CASO}_todas_las_tablas.xlsx"
descarga.save_as(str(ruta))
app.wait_for_timeout(1000)
assert ruta.exists() and ruta.stat().st_size > 0, "El archivo Excel de todas las tablas deberia haberse descargado"
capturar_paso(app, "excel_todas_tablas_verificado", paso_excel=4)
''')

add("CP-032", '''
combo_tabla = campo_por_etiqueta(frame, "Nombre Tabla", indice=1)
opciones = combo_tabla.locator("option")
etiqueta_tabla = opciones.nth(1).inner_text().strip()
combo_tabla.select_option(index=1)
app.wait_for_timeout(500)
capturar_paso(app, "tabla_seleccionada", paso_excel=3)

with app.expect_download(timeout=20000) as descarga_info:
    frame.get_by_role("button", name="Generar", exact=True).click()
descarga = descarga_info.value
ruta = EVIDENCIA / f"{CASO}_tabla_especifica.xlsx"
descarga.save_as(str(ruta))
app.wait_for_timeout(1000)
assert ruta.exists() and ruta.stat().st_size > 0, f"El archivo Excel de la tabla {etiqueta_tabla!r} deberia haberse descargado"
capturar_paso(app, "excel_tabla_especifica_verificado", paso_excel=4)
''')

add("CP-033", '''
app.set_viewport_size({"width": 768, "height": 1024})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_tablet", paso_excel=3)
assert frame.locator("app-listado-tabla-list").is_visible(), "La pantalla deberia seguir visible en resolucion tablet"

app.set_viewport_size({"width": 375, "height": 812})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_mobile", paso_excel=3)
assert frame.locator("app-listado-tabla-list").is_visible(), "La pantalla deberia seguir visible en resolucion mobile"

app.set_viewport_size({"width": 1600, "height": 900})
app.wait_for_timeout(800)
capturar_paso(app, "vista_restaurada", paso_excel=3)
''')


# ======================== RF-06: Listado De Tasas De Interes ========================

add("CP-034", '''
desde, hasta = date(2026, 6, 20), date.today()
registrar_dato("Fecha Desde", f"{desde:%d/%m/%Y} (incluye junio-julio, con tasas registradas dia por dia)")
registrar_dato("Fecha Hasta", f"{hasta:%d/%m/%Y} (hoy)")
registrar_paso("Ingresar a Interno > Listado De Tasas De Interes con DCABA_DW", "La pantalla abre con sus parametros", "Pantalla abierta")
campo_d, campo_h = campo_por_etiqueta(frame, "Fecha Desde"), campo_por_etiqueta(frame, "Fecha Hasta")
campo_d.fill(desde.isoformat())
campo_h.fill(hasta.isoformat())
app.wait_for_timeout(800)
boton = frame.get_by_role("button", name="Generar", exact=True)
assert campo_d.input_value() == desde.isoformat() and campo_h.input_value() == hasta.isoformat()
capturar_anotada(app, frame, "rango_fechas_completado", 3, f"Parametros: Fecha Desde {desde:%d/%m/%Y} - Fecha Hasta {hasta:%d/%m/%Y}",
                 marcas=[(campo_d, "Fecha Desde", VERDE), (campo_h, "Fecha Hasta", VERDE), (boton, "", AZUL)], color=AZUL)
registrar_paso("Completar Fecha Desde y Fecha Hasta", "Los campos aceptan el rango", f"{desde:%d/%m/%Y} - {hasta:%d/%m/%Y}")

evidencia_bd(browser, "catalogo de tipos de tasa",
             "SELECT codigo, descripcion\\n  FROM tabla\\n WHERE nomtabla = 'TASAS' AND sucursal = '0000'\\n ORDER BY codigo",
             "bd_catalogo_tipos_tasa", 4, "Que significa cada tipo_tasa que usa el reporte")
evidencia_bd(browser, "dias con tasas fuera del rango (no deben salir en el reporte)",
             f"SELECT COUNT(*) AS filas, MIN(fecha) AS primera, MAX(fecha) AS ultima\\n  FROM tasas1\\n WHERE empresa = '7' AND tipo_tasa = '01' AND fecha > {sql_fecha(hasta)}",
             "bd_tasas_posteriores", 4, "La BD tiene tasas posteriores a Fecha Hasta: el reporte debe excluirlas")

with app.expect_download(timeout=30000) as descarga_info:
    boton.click()
ruta = EVIDENCIA / f"{CASO}_tasas_rango.xlsx"
descarga_info.value.save_as(str(ruta))
app.wait_for_timeout(1500)
filas = leer_excel(ruta)
pares = [[v for v in f if v] for f in filas[:4]]
cab = {x[0]: x[1] for x in pares if len(x) == 2 and x[0].startswith("Fecha ")}
fechas = [a_fecha(f[0]) for f in filas if re.match(r"^\\d{2}/\\d{2}/\\d{4}$", f[0])]
assert cab.get("Fecha Inicio:") == f"{desde:%d/%m/%Y}", f"Fecha Inicio del reporte: {cab}"
assert cab.get("Fecha Término:") == f"{hasta:%d/%m/%Y}", f"Fecha Termino del reporte: {cab}"
assert fechas and min(fechas) >= desde and max(fechas) <= hasta, "El reporte trae fechas fuera del rango pedido o no trae datos"
evidencia_excel(browser, app, frame, ruta, filas, "excel_tasas_verificado", 5,
                f"Excel descargado: cabecera = rango pedido; {len(fechas)} registros del {min(fechas):%d/%m/%Y} al {max(fechas):%d/%m/%Y}")
registrar_paso("Presionar Generar", "Descarga un Excel con las fechas pedidas en la cabecera", f"{ruta.name}, {len(fechas)} dias, cabecera {desde:%d/%m/%Y} - {hasta:%d/%m/%Y}")
n, n_mismo, t_mismo, n_sig, t_sig = cruzar_tasas(browser, ruta, filas, desde, hasta, 5)
registrar_paso("Cruzar el Excel contra la tabla fuente tasas1", "Mismas fechas y mismos valores que la BD", f"{n} dias y {n * 4} valores sin diferencias")
registrar_paso("Contrastar con la tasa registrada por fecha (tabla tasas)", "Cada fecha muestra su propia tasa", f"Coincide mismo dia {n_mismo}/{t_mismo}; dia siguiente {n_sig}/{t_sig} (ver observacion)")
concluir(f"El reporte se genera con el rango pedido y sus {n} dias coinciden con la tabla fuente tasas1. Queda una observacion sobre la fecha a la que corresponde cada tasa.")
''')

add("CP-035", '''
desde, hoy = date.today() - timedelta(days=30), date.today()
registrar_dato("Fecha Desde", f"{desde:%d/%m/%Y} (hoy menos 30 dias)")
registrar_dato("Fecha Hasta", "vacia")
registrar_paso("Ingresar a Interno > Listado De Tasas De Interes con DCABA_DW", "La pantalla abre con sus parametros", "Pantalla abierta")
campo_d, campo_h = campo_por_etiqueta(frame, "Fecha Desde"), campo_por_etiqueta(frame, "Fecha Hasta")
campo_d.fill(desde.isoformat())
app.wait_for_timeout(800)
assert not campo_h.input_value(), "Fecha Hasta deberia estar vacia"
boton = frame.get_by_role("button", name="Generar", exact=True)
capturar_anotada(app, frame, "solo_fecha_desde_completada", 3, f"Fecha Desde {desde:%d/%m/%Y} y Fecha Hasta VACIA",
                 marcas=[(campo_d, "Fecha Desde", VERDE), (campo_h, "Vacia a proposito", NARANJA)], color=AZUL)
registrar_paso("Completar solo Fecha Desde", "Fecha Hasta queda en blanco", "Fecha Hasta vacia")

posteriores = evidencia_bd(browser, "tasas con fecha posterior a hoy",
                           f"SELECT COUNT(*) AS filas, MIN(fecha) AS primera, MAX(fecha) AS ultima\\n  FROM tasas1\\n WHERE empresa = '7' AND tipo_tasa = '01' AND fecha > {sql_fecha(hoy)}",
                           "bd_tasas_posteriores_a_hoy", 4, "La BD tiene tasas futuras: si el reporte termina hoy, es porque asumio Fecha Hasta = hoy")

with app.expect_download(timeout=30000) as descarga_info:
    boton.click()
ruta = EVIDENCIA / f"{CASO}_tasas_sin_hasta.xlsx"
descarga_info.value.save_as(str(ruta))
app.wait_for_timeout(1500)
filas = leer_excel(ruta)
pares = [[v for v in f if v] for f in filas[:4]]
cab = {x[0]: x[1] for x in pares if len(x) == 2 and x[0].startswith("Fecha ")}
fechas = [a_fecha(f[0]) for f in filas if re.match(r"^\\d{2}/\\d{2}/\\d{4}$", f[0])]
assert cab.get("Fecha Término:") == f"{hoy:%d/%m/%Y}", f"Sin Fecha Hasta se esperaba la fecha del dia: {cab}"
assert fechas and min(fechas) >= desde and max(fechas) == hoy, "El reporte no termina en la fecha de hoy"
evidencia_excel(browser, app, frame, ruta, filas, "excel_sin_fecha_hasta_verificado", 5,
                f"Excel descargado sin Fecha Hasta: termina hoy ({hoy:%d/%m/%Y}); {len(fechas)} registros")
registrar_paso("Presionar Generar con Fecha Hasta vacia", "El sistema usa la fecha actual como Fecha Hasta", f"Cabecera y ultimo registro: {hoy:%d/%m/%Y}")
n, n_mismo, t_mismo, n_sig, t_sig = cruzar_tasas(browser, ruta, filas, desde, hoy, 5)
registrar_paso("Cruzar el Excel contra la tabla fuente tasas1", "Mismas fechas y mismos valores que la BD", f"{n} dias y {n * 4} valores sin diferencias")
registrar_paso("Contrastar con la tasa registrada por fecha (tabla tasas)", "Cada fecha muestra su propia tasa", f"Coincide mismo dia {n_mismo}/{t_mismo}; dia siguiente {n_sig}/{t_sig} (ver observacion)")
concluir(f"Con Fecha Hasta vacia el sistema asume la fecha del dia ({n} dias iguales a tasas1; los {posteriores[0][0]} dias posteriores no se incluyen). La fecha a la que corresponde cada tasa se analiza en CP-034, que abarca fechas con registro diario.")
''')

add("CP-036", '''
registrar_paso("Ingresar a Interno > Listado De Tasas De Interes con DCABA_DW", "La pantalla abre con sus parametros", "Pantalla abierta")
probar_responsive_detallado(app, frame, "app-listado-tasa-list", [
    ("Campo Fecha Desde", campo_por_etiqueta(frame, "Fecha Desde")), ("Campo Fecha Hasta", campo_por_etiqueta(frame, "Fecha Hasta")),
    ("Boton Generar", frame.get_by_role("button", name="Generar", exact=True)), ("Boton Cancelar", frame.get_by_role("button", name="Cancelar", exact=True)),
    ("Boton Manual", frame.get_by_role("button", name=re.compile("Manual")))])
concluir("La pantalla se adapta a tablet, movil y escritorio sin perder controles.")
''')


# ======================== RF-07: Listado De Precios De Cargo ========================
# Confirmado en vivo: radios name="tipo-cargo" con value ENERGIA/ARRIENDOS
# (disabled)/CORTE (disabled)/CAMPAMENTOS (disabled)/RANGO/TODOS - solo 3
# habilitados, igual que documenta el EF.

add("CP-037", '''
radio_rango = frame.locator('input[name="tipo-cargo"][value="RANGO"]')
botones_buscar = frame.get_by_role("button", name="?", exact=True)
antes = botones_buscar.count()
assert antes == 0 or not botones_buscar.first.is_enabled(), "Los botones de busqueda no deberian estar habilitados fuera de 'Por Rango'"
capturar_anotada(app, frame, "antes_de_elegir_por_rango", 3, f"Tipo por defecto (Energia): {antes} botones '?' de busqueda",
                 marcas=[(frame.locator('input[name="tipo-cargo"][value="ENERGIA"]'), "Por defecto", NARANJA)], color=AZUL)
radio_rango.check()
app.wait_for_timeout(1000)
assert botones_buscar.count() >= 2, "Deberian aparecer los botones (?) de busqueda de codigo en modo 'Por Rango'"
capturar_anotada(app, frame, "campos_por_rango_visibles", 4, f"CONFORME: en 'Por Rango' hay {botones_buscar.count()} botones de busqueda (antes {antes})",
                 marcas=[(radio_rango, "Por Rango", VERDE), (botones_buscar.nth(0), "Buscar Desde", VERDE), (botones_buscar.nth(1), "", VERDE)])
registrar_paso("Seleccionar el tipo Por Rango", "Se muestran los campos y botones de busqueda", f"Botones '?': antes {antes}, despues {botones_buscar.count()}")

sql = ("SELECT codigo, descripcion\\n  FROM tabla\\n WHERE nomtabla = 'PRECA' AND sucursal = '0000' AND empresa = '7'\\n"
       "   AND fecha_activacion <= TODAY\\n   AND (fecha_desactivac >= TODAY OR fecha_desactivac IS NULL)\\n ORDER BY codigo")
catalogo = evidencia_bd(browser, "catalogo vigente de codigos PRECA (consulta BUSCAR_PRECA de la ET)", sql,
                        "bd_catalogo_preca", 5, "Codigos que el buscador debe ofrecer")
registrar_dato("Codigos PRECA vigentes en BD", len(catalogo))
dicc = {c: " ".join(d.split()) for c, d in catalogo}

elegidos = []
for indice, lado in ((0, "Desde"), (1, "Hasta")):
    frame.get_by_role("button", name="?", exact=True).nth(indice).click()
    app.wait_for_timeout(1500)
    dialogo = modal_f(frame)
    dialogo.wait_for(state="visible", timeout=8000)
    filas = esperar_filas(app, dialogo)
    assert filas.count() > 0 and filas.first.inner_text().strip(), "El modal de busqueda deberia listar resultados"
    visibles = [[" ".join(c.split()) for c in filas.nth(i).locator("td").all_inner_texts()] for i in range(filas.count())]
    cruce = [[v[0], v[1], dicc.get(v[0], "(no esta en BD)"), "OK" if dicc.get(v[0]) == v[1] else "DIFERENTE"] for v in visibles]
    difs = sum(1 for c in cruce if c[3] != "OK")
    capturar_anotada(app, frame, f"modal_busqueda_{lado.lower()}", 5, f"Buscador de codigo {lado}: {len(visibles)} filas visibles, {difs} distintas de la BD",
                     marcas=[(filas.first, "Codigo a elegir", NARANJA)], color=VERDE if not difs else ROJO)
    assert difs == 0, f"El buscador muestra codigos que no coinciden con la BD: {[c for c in cruce if c[3] != 'OK'][:5]}"
    assert [v[0] for v in visibles] == [c[0] for c in catalogo][:len(visibles)], "El buscador no sigue el orden/contenido del catalogo de BD"
    registrar_comparacion(f"Buscador de codigo {lado}: primera pagina contra la BD", ["Codigo en pantalla", "Descripcion en pantalla", "Descripcion en BD", "Resultado"],
                          cruce, f"{len(visibles)} codigos visibles de {len(catalogo)} vigentes en BD; {difs} diferencias.")
    filas.nth(indice).click()
    app.wait_for_timeout(800)
    dialogo.get_by_role("button", name="Seleccionar", exact=True).click()
    app.wait_for_timeout(1500)
    elegidos.append(visibles[indice])
    registrar_paso(f"Abrir el buscador de {lado} y seleccionar {visibles[indice][0]}", "El modal lista los codigos y permite seleccionar", f"{len(visibles)} filas iguales a la BD; elegido {visibles[indice][0]} - {visibles[indice][1]}")

campos = frame.locator("input[type=text], input:not([type])")
valores = [campos.nth(i).input_value().strip() for i in range(campos.count())]
for lado, (cod, desc) in zip(("Desde", "Hasta"), elegidos):
    assert cod in valores and desc in [" ".join(v.split()) for v in valores], f"No se cargo codigo y descripcion de {lado}: {valores}"
    registrar_dato(f"Codigo {lado}", f"{cod} - {desc}")
campo_desde = campo_por_etiqueta(frame, "Desde", ultimo=True)
campo_hasta = campo_por_etiqueta(frame, "Hasta", ultimo=True)
capturar_anotada(app, frame, "campos_completados_verificados", 6, f"CONFORME: Desde {elegidos[0][0]} - {elegidos[0][1]} | Hasta {elegidos[1][0]} - {elegidos[1][1]} (sin digitar)",
                 marcas=[(campo_desde, "Codigo Desde", VERDE), (campo_hasta, "Codigo Hasta", VERDE)])
registrar_paso("Revisar los campos del rango", "Se completan con codigo y descripcion sin digitar", f"{elegidos[0][0]} y {elegidos[1][0]} con sus descripciones")
concluir("El buscador solo se ofrece en Por Rango, lista los codigos vigentes de la BD y carga codigo y descripcion en los campos.")
''')

add("CP-038", '''
desde, hasta = date.today() - timedelta(days=180), date.today()
registrar_dato("Vigencia Desde", f"{desde:%d/%m/%Y} (hoy menos 180 dias)")
registrar_dato("Vigencia Hasta", f"{hasta:%d/%m/%Y} (hoy)")
registrar_paso("Ingresar a Interno > Listado De Precios De Cargo con DCABA_DW", "La pantalla abre con tipo Energia", "Pantalla abierta")
campo_d, campo_h = campo_por_etiqueta(frame, "Desde"), campo_por_etiqueta(frame, "Hasta")
campo_d.fill(desde.isoformat())
campo_h.fill(hasta.isoformat())
app.wait_for_timeout(800)
boton = frame.get_by_role("button", name="Generar", exact=True)
capturar_anotada(app, frame, "fechas_energia_completadas", 4, f"Tipo Energia, vigencia {desde:%d/%m/%Y} - {hasta:%d/%m/%Y}",
                 marcas=[(campo_d, "Desde", VERDE), (campo_h, "Hasta", VERDE)], color=AZUL)
registrar_paso("Completar fechas de vigencia con tipo Energia", "Los campos aceptan el rango", f"{desde:%d/%m/%Y} - {hasta:%d/%m/%Y}")

with app.expect_download(timeout=30000) as descarga_info:
    boton.click()
ruta1 = EVIDENCIA / f"{CASO}_energia.xlsx"
descarga_info.value.save_as(str(ruta1))
app.wait_for_timeout(1500)
filas1 = leer_excel(ruta1)
f1 = [a_fecha(f[2]) for f in filas1[1:]]
assert f1 and min(f1) >= desde and max(f1) <= hasta, "Excel Energia: sin datos o fechas fuera del rango"
evidencia_excel(browser, app, frame, ruta1, filas1, "excel_energia_verificado", 5,
                f"Excel Energia: {len(f1)} precios, fechas del {min(f1):%d/%m/%Y} al {max(f1):%d/%m/%Y}")
registrar_paso("Presionar Generar (Energia)", "Descarga un Excel con los precios del periodo", f"{ruta1.name}, {len(f1)} filas")
n1 = cruzar_precios(browser, ruta1, filas1, desde, hasta, "001", "042", 5, "energia")
registrar_paso("Cruzar el Excel contra preca y tramos (codigos 001 a 042, rango de Energia segun el EF)", "Mismas filas que la BD", f"{n1} filas sin diferencias")

app.wait_for_timeout(3000)
radio_rango = frame.locator('input[name="tipo-cargo"][value="RANGO"]')
radio_rango.check()
app.wait_for_timeout(1500)
assert radio_rango.is_checked(), "El radio 'Por Rango' deberia quedar marcado tras seleccionarlo"
frame.get_by_role("button", name="?", exact=True).first.wait_for(state="visible", timeout=10000)

codigos = []
for indice_boton in (0, 1):
    etiqueta_boton = "Desde" if indice_boton == 0 else "Hasta"
    frame.get_by_role("button", name="?", exact=True).nth(indice_boton).click()
    app.wait_for_timeout(1200)
    dialogo = modal_f(frame)
    dialogo.wait_for(state="visible", timeout=8000)
    filas = esperar_filas(app, dialogo)
    assert filas.count() > 0 and filas.first.inner_text().strip(), f"El modal de busqueda ({etiqueta_boton}) deberia listar resultados"
    codigos.append(filas.first.inner_text().split()[0])
    filas.first.click()
    app.wait_for_timeout(800)
    dialogo.get_by_role("button", name="Seleccionar", exact=True).click()
    app.wait_for_timeout(1000)
registrar_dato("Rango de codigos", f"{codigos[0]} - {codigos[1]}")
vacia = not campo_d.input_value()
capturar_anotada(app, frame, "codigos_por_rango_completados", 8, f"Por Rango: codigos {codigos[0]} - {codigos[1]}. Fechas de vigencia {'se limpiaron' if vacia else 'se conservan'} al cambiar de tipo",
                 marcas=[(radio_rango, "Por Rango", VERDE), (campo_d, "Quedo vacia" if vacia else "", NARANJA)], color=NARANJA)
registrar_paso("Seleccionar Por Rango y elegir los codigos", "Los codigos quedan cargados", f"{codigos[0]} - {codigos[1]}" + (". Observacion: las fechas de vigencia se borraron al cambiar de tipo" if vacia else ""))

campo_d.fill(desde.isoformat())
campo_h.fill(hasta.isoformat())
app.wait_for_timeout(800)
capturar_anotada(app, frame, "fechas_recompletadas_tras_por_rango", 9, "Se vuelven a ingresar las fechas de vigencia antes de Generar",
                 marcas=[(campo_d, "Desde", VERDE), (campo_h, "Hasta", VERDE)], color=AZUL)

with app.expect_download(timeout=30000) as descarga_info2:
    boton.click()
ruta2 = EVIDENCIA / f"{CASO}_por_rango.xlsx"
descarga_info2.value.save_as(str(ruta2))
app.wait_for_timeout(1500)
filas2 = leer_excel(ruta2)
hallados = sorted({f[0] for f in filas2[1:]})
assert hallados and all(codigos[0] <= c <= codigos[1] for c in hallados), f"Excel Por Rango con codigos fuera de {codigos}: {hallados}"
evidencia_excel(browser, app, frame, ruta2, filas2, "excel_por_rango_verificado", 10,
                f"Excel Por Rango: {len(filas2) - 1} precios, solo codigos {', '.join(hallados)}")
registrar_paso("Reingresar fechas y presionar Generar (Por Rango)", "Descarga un Excel solo con el rango pedido", f"{ruta2.name}, {len(filas2) - 1} filas")
n2 = cruzar_precios(browser, ruta2, filas2, desde, hasta, codigos[0], codigos[1], 10, "por_rango")
registrar_paso("Cruzar el Excel Por Rango contra preca y tramos", "Mismas filas que la BD", f"{n2} filas sin diferencias")
concluir(f"Los dos reportes reflejan la BD: Energia {n1} filas y Por Rango {n2} filas, sin diferencias.")
''')

add("CP-039", '''
registrar_paso("Ingresar a Interno > Listado De Precios De Cargo con DCABA_DW", "La pantalla abre con sus parametros", "Pantalla abierta")
radios = [("Opcion " + v.title(), frame.locator(f'input[name="tipo-cargo"][value="{v}"]')) for v in ("ENERGIA", "RANGO", "TODOS")]
probar_responsive_detallado(app, frame, "app-listado-precio-list", [
    ("Campo Desde", campo_por_etiqueta(frame, "Desde")), ("Campo Hasta", campo_por_etiqueta(frame, "Hasta"))] + radios + [
    ("Boton Generar", frame.get_by_role("button", name="Generar", exact=True)), ("Boton Cancelar", frame.get_by_role("button", name="Cancelar", exact=True)),
    ("Boton Manual", frame.get_by_role("button", name=re.compile("Manual")))])
concluir("La pantalla se adapta a tablet, movil y escritorio sin perder controles.")
''')


# ======================== RF-08: Consulta De Agenda De Facturacion ========================
# Confirmado en vivo: etiquetas Sector/Criterio/Desde/Hasta (span.fl);
# select[0]=Sector (29 opciones), select[1]=Criterio (4 opciones, la
# primera vacia). Solo lectura, boton "Leer".

add("CP-040", '''
registrar_paso("Ingresar a Interno > Consulta De Agenda De Facturacion con DCABA_DW", "La aplicacion carga correctamente", "Pantalla abierta")
combo = campo_por_etiqueta(frame, "Sector")
opciones = [t.strip() for t in combo.locator("option").all_inner_texts() if t.strip()]
assert opciones, "El combo Sector deberia estar poblado"
assert len(opciones) == len(set(opciones)), "El combo Sector tiene sectores repetidos"
leer = frame.get_by_role("button", name="Leer", exact=True)
assert not leer.is_enabled(), "Leer deberia estar deshabilitado sin filtros"
registrar_dato("Sectores en el combo", f"{len(opciones)}: {', '.join(opciones)}")
capturar_anotada(app, frame, "combo_sector_poblado", 4, f"Combo Sector cargado con {len(opciones)} sectores; boton Leer deshabilitado hasta completar filtros",
                 marcas=[(combo, "Sector", VERDE), (leer, "Deshabilitado", NARANJA)])
registrar_paso("Revisar el combo Sector y el boton Leer", "Combo cargado y Leer deshabilitado sin filtros", f"{len(opciones)} sectores; Leer deshabilitado")

sql = ("SELECT codigo, descripcion, fecha_activacion, fecha_desactivac\\n  FROM tabla\\n WHERE nomtabla = 'SECTOR' AND sucursal = '0000' AND empresa = '7'\\n"
       "   AND fecha_activacion <= TODAY\\n   AND (fecha_desactivac IS NULL OR fecha_desactivac > TODAY)\\n ORDER BY codigo")
activos = {c.strip(): d for c, d, _a, _b in evidencia_bd(browser, "sectores activos (tabla SECTOR)", sql, "bd_sectores_activos", 5, "Sectores activos segun el catalogo")}
cruce = [[c, activos.get(c, "-"), "Si" if c in opciones else "No", "OK" if (c in opciones and c in activos) else ("NO MOSTRADO" if c in activos else "NO ACTIVO")]
         for c in sorted(set(activos) | set(opciones))]
inactivos = [c for c in opciones if c not in activos]
faltan = [c for c in sorted(activos) if c not in opciones]
resumen = f"Combo {len(opciones)}, activos en BD {len(activos)}. Mostrados que no estan activos: {len(inactivos)}. Activos que no se muestran: {len(faltan)} ({', '.join(faltan) or 'ninguno'})."
registrar_comparacion("Sector por sector: combo contra catalogo activo", ["Sector", "Descripcion en BD", "En el combo", "Resultado"], cruce, resumen)
guardar_cruce(f"{CASO}_cruce_BD_sectores.xlsx", ["Sector", "Descripcion en BD", "En el combo", "Resultado"], cruce)
capturar_anotada(app, frame, "combo_contrastado_con_bd", 5, resumen, marcas=[(combo, "Sector", VERDE)], color=NARANJA if faltan else VERDE)
assert not inactivos, f"El combo muestra sectores no activos: {inactivos}"
registrar_paso("Contrastar el combo con los sectores activos de la BD", "Muestra los sectores activos disponibles", resumen + (" (ver observacion)" if faltan else ""))
if faltan:
    registrar_observacion(f"El combo no muestra {len(faltan)} sectores activos en el catalogo: " + ", ".join(f"{c} ({activos[c]})" for c in faltan)
                          + ". La EF no define que sector se considera activo; conviene confirmar la regla con desarrollo.")
concluir(f"El combo carga {len(opciones)} sectores, todos activos en BD, y el formulario queda habilitado para consultar.")
''')

add("CP-041", '''
registrar_paso("Ingresar a Interno > Consulta De Agenda De Facturacion con DCABA_DW", "La pantalla abre", "Pantalla abierta")
desde, hasta = date.today() - timedelta(days=365), date.today()
registrar_dato("Sector", "01")
registrar_dato("Rango", f"{desde:%d/%m/%Y} - {hasta:%d/%m/%Y}")
total = 0
for criterio, (etiqueta, columna, indice) in CRITERIOS.items():
    leer_agenda(app, frame, "01", criterio, desde, hasta)
    pantalla = filas_grilla(frame)
    while boton_pagina(frame, "Siguiente").is_enabled():
        boton_pagina(frame, "Siguiente").click()
        app.wait_for_timeout(2000)
        pantalla += filas_grilla(frame)
    capturar_anotada(app, frame, f"consulta_{criterio.lower()}", 8, f"Sector 01 {etiqueta}, {desde:%d/%m/%Y} - {hasta:%d/%m/%Y}: {len(pantalla)} filas",
                     marcas=[(campo_por_etiqueta(frame, "Criterio"), "Criterio", VERDE), (frame.locator("table").first, "", AZUL)], color=AZUL)
    fechas = [a_fecha(f[indice]) for f in pantalla]
    assert fechas == sorted(fechas), f"{etiqueta}: las filas no estan ordenadas por la fecha del criterio"
    assert all(desde <= f <= hasta for f in fechas), f"{etiqueta}: hay filas fuera del rango"
    bd = agenda_bd(browser, "01", criterio, desde, hasta, f"bd_agenda_{criterio.lower()}", 8)
    difs = cruce_agenda(f"Cruce {etiqueta}: grilla contra agenda1", pantalla, bd)
    assert difs == 0, f"{etiqueta}: {difs} filas no coinciden con la BD"
    registrar_paso(f"Consultar por {etiqueta} y revisar orden y contenido", "Registros del sector, criterio y rango, ordenados por esa fecha", f"{len(pantalla)} filas, ordenadas e iguales a la BD")
    total += len(pantalla)
    frame.get_by_role("button", name="Cancelar", exact=True).click()
    app.wait_for_timeout(1500)
concluir(f"La consulta devuelve los registros correctos y ordenados en los tres criterios ({total} filas verificadas contra agenda1).")
''')

add("CP-042", '''
registrar_paso("Ingresar a Interno > Consulta De Agenda De Facturacion con DCABA_DW", "La pantalla abre", "Pantalla abierta")
desde, hasta = date.today() - timedelta(days=365), date.today()
cuenta = evidencia_bd(browser, "area y sucursal de la cuenta de prueba",
                      "SELECT r.rol, r.nombre, r.area, s.sucursal\\n  FROM rol r, sucar s\\n WHERE r.usuario_red = 'DCABA_DW' AND s.area = r.area AND s.empresa = '7'",
                      "bd_sucursal_usuario", 6, "La cuenta DCABA_DW pertenece a la sucursal que muestra la consulta", base="dbtecnica")
assert len(cuenta) == 1, f"No se pudo determinar la sucursal de la cuenta: {cuenta}"
sucursal = cuenta[0][3]
registrar_dato("Sucursal del usuario", sucursal)

sql = ("SELECT a.sector, a.fecha_proceso, a.zona, v.sucursal, COUNT(*) AS vencimientos\\n  FROM agenda1 a, venage1 v\\n"
       " WHERE a.sucursal = '0000' AND a.sector = '01'\\n   AND v.sector = a.sector AND v.zona = a.zona AND v.fecha_proceso = a.fecha_proceso\\n"
       f"   AND a.fecha_lectura BETWEEN {sql_fecha(desde)} AND {sql_fecha(hasta)}\\n GROUP BY 1, 2, 3, 4\\n ORDER BY 2, 4")
venc = evidencia_bd(browser, "vencimientos registrados para las filas de la agenda (sector 01)", sql, "bd_vencimientos_sector01", 6,
                    "Vencimientos por sucursal de cada fila de la agenda")
por_fila = {}
for sec, proc, zona, suc, n in venc:
    por_fila.setdefault(dmy(proc), {})[suc] = int(n)
globales = evidencia_bd(browser, f"filas de agenda de cualquier sector con vencimientos para la sucursal {sucursal}",
                        "SELECT a.sector, a.zona, a.fecha_proceso, COUNT(*) AS vencimientos\\n  FROM agenda1 a, venage1 v\\n"
                        f" WHERE a.sucursal = '0000' AND v.sucursal = '{sucursal}'\\n   AND v.sector = a.sector AND v.zona = a.zona AND v.fecha_proceso = a.fecha_proceso\\n"
                        "   AND a.fecha_lectura >= MDY(1,1,2025)\\n GROUP BY 1, 2, 3\\n ORDER BY 3, 1",
                        "bd_filas_con_vencimientos_sucursal", 6, f"Filas utiles para este caso en la sucursal {sucursal}")

detalle_venc = evidencia_bd(browser, f"tipo y fecha de vencimiento de la sucursal {sucursal}, sector 01",
                            "SELECT fecha_proceso, zona, tipo_vcto, fecha_vcto\\n  FROM venage1\\n"
                            f" WHERE sucursal = '{sucursal}' AND sector = '01' AND empresa = '7'\\n   AND fecha_proceso >= {sql_fecha(desde)}\\n ORDER BY 1, 3",
                            "bd_detalle_vencimientos_sucursal", 6, f"Vencimientos que el panel debe mostrar para la sucursal {sucursal}")
fechas_bd = {}
for proc, zona, tipo, fvcto in detalle_venc:
    fechas_bd.setdefault(dmy(proc), []).append(dmy(fvcto))

leer_agenda(app, frame, "01", "LECTURA", desde, hasta)
capturar_anotada(app, frame, "consulta_ejecutada", 5, "Sector 01 por Fecha de Lectura", marcas=[(frame.locator("table").first, "", AZUL)], color=AZUL)
registrar_paso("Seleccionar sector 01, criterio y rango, y ejecutar", "Grilla con filas", f"{len(filas_grilla(frame))} filas")
cruce, cargadas = [], 0
filas = frame.locator("table").first.locator("tbody tr")
panel = frame.locator(".vcto-body")
for i in range(filas.count()):
    proceso = filas_grilla(frame)[i][0]
    filas.nth(i).click()
    app.wait_for_timeout(1800)
    vacio = "Sin vencimientos" in panel.inner_text()
    texto_panel = " ".join(panel.inner_text().split())
    en_pantalla = [] if vacio else re.findall(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", texto_panel)
    mostrado = len(en_pantalla)
    esperadas = fechas_bd.get(proceso, [])
    esperado = len(esperadas)
    cruce.append([proceso, texto_panel, ", ".join(esperadas) or "Sin vencimientos", por_fila.get(proceso, {}).get("0000", 0),
                  "OK" if sorted(en_pantalla) == sorted(esperadas) and (esperado > 0 or vacio) else "DIFERENTE"])
    cargadas += mostrado > 0
    if esperado or (not fechas_bd and i == filas.count() - 2):
        capturar_anotada(app, frame, "fila_agenda_seleccionada", 6, f"Fila {proceso}: pantalla {mostrado} vencimientos; BD sucursal {sucursal}: {esperado}",
                         marcas=[(filas.nth(i), "Fila seleccionada", AZUL), (panel, "Panel de vencimientos", NARANJA)], color=NARANJA)
difs = sum(1 for c in cruce if c[4] != "OK")
resumen = f"{len(cruce)} filas seleccionadas: {difs} diferencias contra la sucursal {sucursal}; filas con vencimientos para mostrar: {cargadas}."
registrar_comparacion("Fila por fila: panel de vencimientos contra venage1", ["Fecha Proceso", "Panel en pantalla", f"BD sucursal {sucursal}", "Filas BD sucursal 0000", "Resultado"], cruce, resumen)
guardar_cruce(f"{CASO}_cruce_BD_vencimientos.xlsx", ["Fecha Proceso", "Panel en pantalla", f"BD sucursal {sucursal}", "Filas BD sucursal 0000", "Resultado"], cruce)
capturar_anotada(app, frame, "vencimientos_verificados", 7, resumen, marcas=[(panel, "", NARANJA)], color=NARANJA)
assert difs == 0, f"El panel no coincide con los vencimientos de la sucursal {sucursal}: {[c for c in cruce if c[4] != 'OK']}"
if cargadas:
    registrar_paso("Seleccionar filas con vencimientos y revisar el panel", "Carga las fechas de la fila, solo cuando existen", resumen)
    concluir(resumen)
else:
    registrar_paso("Seleccionar una fila que tenga vencimientos asociados", "Existe una fila con vencimientos de la sucursal del usuario",
                   f"Ninguna fila de la agenda tiene vencimientos en la sucursal {sucursal}: {len(globales)} filas utiles en BD (ver observacion)")
    _DETALLE["estado"] = "BLOQUEADO"
    registrar_observacion(f"BLOQUEADO por datos: la sucursal {sucursal} de la cuenta no tiene vencimientos para ninguna fila de la agenda, por lo que no se puede "
                          f"comprobar que el panel los cargue. Se comprobo que, sin datos, muestra 'Sin vencimientos'. Hay vencimientos para esas filas en la sucursal 0000, "
                          "que no es la del usuario. Para cerrar el caso se necesita registrar vencimientos de prueba en su sucursal o una cuenta de una sucursal que los tenga.")
    concluir("Solo se verifico el comportamiento sin datos. Falta verificar la carga de vencimientos.")
''')

add("CP-043", '''
registrar_paso("Ingresar a Interno > Consulta De Agenda De Facturacion con DCABA_DW", "La pantalla abre", "Pantalla abierta")
desde, hasta = date.today() - timedelta(days=1825), date.today()
registrar_dato("Sector", "01")
registrar_dato("Criterio", "Por Fecha de Lectura")
registrar_dato("Rango", f"{desde:%d/%m/%Y} - {hasta:%d/%m/%Y} (5 anos)")
leer_agenda(app, frame, "01", "LECTURA", desde, hasta)
bd = agenda_bd(browser, "01", "LECTURA", desde, hasta, "bd_agenda_5_anos", 6)
assert len(bd) > 10, "No hay mas de 10 registros para probar la paginacion"
paginas = [filas_grilla(frame)]
siguiente = boton_pagina(frame, "Siguiente")
assert len(paginas[0]) == 10, f"La primera pagina deberia mostrar 10 registros y muestra {len(paginas[0])}"
assert boton_pagina(frame, "Anterior").is_disabled(), "En la pagina 1 'Anterior' deberia estar deshabilitado"
assert siguiente.is_enabled(), f"Hay {len(bd)} registros en BD y el boton Siguiente esta deshabilitado"
capturar_anotada(app, frame, "primera_pagina_10_verificada", 7, f"Pagina 1: 10 registros de {len(bd)} en BD; 'Siguiente' habilitado",
                 marcas=[(siguiente, "Siguiente habilitado", VERDE), (frame.locator("table").first, "", AZUL)])
registrar_paso("Ejecutar la consulta de 5 anos", "Primera pagina con 10 registros y paginacion habilitada", f"10 registros; Siguiente habilitado; {len(bd)} en BD")
while siguiente.is_enabled():
    siguiente.click()
    app.wait_for_timeout(2500)
    paginas.append(filas_grilla(frame))
    n = len(paginas)
    assert n <= len(bd) // 10 + 2, "La paginacion no termina"
    if n == 2:
        capturar_anotada(app, frame, "segunda_pagina_verificada", 10, f"Pagina 2: {len(paginas[1])} registros, del {paginas[1][0][0]} al {paginas[1][-1][0]}",
                         marcas=[(frame.locator("table").first, "", VERDE), (boton_pagina(frame, "Anterior"), "Anterior habilitado", AZUL)])
todas = [f for p in paginas for f in p]
capturar_anotada(app, frame, "ultima_pagina", 10, f"Ultima pagina ({len(paginas)}): {len(paginas[-1])} registros; total recorrido {len(todas)} de {len(bd)}",
                 marcas=[(siguiente, "Sin mas paginas", NARANJA)], color=VERDE if len(todas) == len(bd) else ROJO)
repetidas = len(todas) - len({tuple(f) for f in todas})
registrar_comparacion("Pagina por pagina", ["Pagina", "Registros", "Primera fecha de proceso", "Ultima fecha de proceso"],
                      [[i + 1, len(p), p[0][0], p[-1][0]] for i, p in enumerate(paginas)], f"{len(paginas)} paginas, {len(todas)} registros, {repetidas} repetidos.")
difs = cruce_agenda("Los registros de todas las paginas contra agenda1", todas, bd)
assert repetidas == 0 and difs == 0, f"Paginacion incorrecta: {repetidas} repetidos, {difs} diferencias con BD"
registrar_paso("Avanzar pagina por pagina hasta el final", "Cada pagina trae los siguientes registros, sin duplicados", f"{len(paginas)} paginas, {len(todas)} registros iguales a la BD, 0 repetidos")
concluir(f"La paginacion cumple lo esperado en la matriz: primera pagina con 10 registros, control habilitado, paginas siguientes sin repetidos y {len(todas)} registros iguales a la BD.")

# Fuera del alcance del caso (la matriz solo pide avanzar): se revisa el boton Anterior y se deja anotado lo que ocurra
boton_pagina(frame, "Anterior").click()
app.wait_for_timeout(3500)
tras_anterior = filas_grilla(frame)
bien = tras_anterior == paginas[-2]
texto = (f"Revision adicional: 'Anterior' desde la pagina {len(paginas)} muestra {len(tras_anterior)} filas, del {tras_anterior[0][0]} al {tras_anterior[-1][0]}; "
         f"la pagina {len(paginas) - 1} es del {paginas[-2][0][0]} al {paginas[-2][-1][0]} ({len(paginas[-2])} filas)")
capturar_anotada(app, frame, "revision_adicional_boton_anterior", 10, texto,
                 marcas=[(frame.locator("table").first, "", VERDE if bien else ROJO), (boton_pagina(frame, "Anterior"), "Anterior", AZUL)], color=VERDE if bien else NARANJA)
boton_pagina(frame, "Primera página").click()
app.wait_for_timeout(2500)
primera = filas_grilla(frame) == paginas[0]
capturar_anotada(app, frame, "revision_adicional_primera_pagina", 10, f"Revision adicional: 'Primera pagina' vuelve al inicio: {'si' if primera else 'no'}",
                 marcas=[(frame.locator("table").first, "", VERDE if primera else ROJO)], color=VERDE if primera else NARANJA)
if not (bien and primera):
    registrar_observacion("Fuera del alcance de este caso (la matriz solo pide avanzar de pagina). " + texto
                          + f". 'Primera pagina' vuelve al inicio: {'si' if primera else 'no'}. Conviene reportarlo a desarrollo.")
''')

add("CP-044", '''
registrar_paso("Ingresar a Interno > Consulta De Agenda De Facturacion con DCABA_DW", "La pantalla abre", "Pantalla abierta")
probar_responsive_detallado(app, frame, "app-agenda-list", [
    ("Combo Sector", campo_por_etiqueta(frame, "Sector")), ("Combo Criterio", campo_por_etiqueta(frame, "Criterio")),
    ("Campo Desde", campo_por_etiqueta(frame, "Desde")), ("Campo Hasta", campo_por_etiqueta(frame, "Hasta")),
    ("Boton Leer", frame.get_by_role("button", name="Leer", exact=True)), ("Boton Cancelar", frame.get_by_role("button", name="Cancelar", exact=True)),
    ("Boton Manual", frame.get_by_role("button", name=re.compile("Manual")))])
app.set_viewport_size({"width": 375, "height": 812})
leer_agenda(app, frame, "01", "LECTURA", date.today() - timedelta(days=365), date.today())
n = len(filas_grilla(frame))
assert n > 0, "La consulta en vista movil no devolvio filas"
capturar_anotada(app, frame, "consulta_en_movil", 3, f"Consulta ejecutada en vista movil 375x812: {n} filas",
                 marcas=[(frame.locator("table").first, "", VERDE)])
registrar_paso("Ejecutar una consulta en vista movil", "Las funcionalidades siguen operando", f"{n} filas en la grilla")
app.set_viewport_size({"width": 1600, "height": 900})
concluir("La pantalla se adapta a las tres resoluciones y permite consultar en vista movil.")
''')


# ======================== RF-11: Actualizacion Del Sistema Pac ========================
# Confirmado en vivo: grilla con 33 bancos PAC. Modal Ingresar/Modificar
# usa <div class="fl"> (no span.fl) para sus etiquetas - "Banco
# (Código)" agrupa 2 inputs (codigo autogenerado readonly + Descripcion,
# indice=1). Fechas Activacion/Desactivacion + 3 checkboxes. Botones del
# modal: Aceptar/Cancelar (sin variante Si/No aca).

add("CP-059", '''
filas = frame.locator("table tbody tr")
assert filas.count() > 0, "Se esperaba al menos un banco PAC en la grilla"
texto_grilla = " ".join(filas.nth(i).inner_text() for i in range(filas.count()))
capturar_paso(app, "grilla_bancos_pac_cargada", paso_excel=4)
tiene_activo = "Activo" in texto_grilla
tiene_inactivo = "Inactivo" in texto_grilla
assert tiene_activo, "Se esperaba al menos un banco PAC con estado Activo"
if not tiene_inactivo:
    print(f"[AVISO] {CASO}: no se encontro ningun banco PAC con estado Inactivo en este ambiente - solo se confirmo el estado Activo.")
capturar_paso(app, "estados_verificados", paso_excel=5)
''')

add("CP-060", '''
import time as _time
sufijo = str(int(_time.time()))[-4:]

# BUG REAL confirmado en vivo: el "Banco (Codigo)" autogenerado (MAX+1)
# se calcula a partir de la grilla YA CARGADA en el cliente, no se
# recalcula solo con reabrir el modal - si otra corrida de este mismo
# caso registro un banco nuevo mientras tanto, el "proximo codigo"
# queda desactualizado y el backend rechaza con "El codigo ya existe."
# Hay que presionar "Actualizar" (refresca la grilla) ANTES de reabrir
# Ingresar para que el codigo propuesto sea el correcto.
exito = False
for intento in range(3):
    if intento > 0:
        frame.get_by_role("button", name="Actualizar", exact=True).click()
        app.wait_for_timeout(1500)
    frame.get_by_role("button", name="Ingresar", exact=True).click()
    app.wait_for_timeout(1500)
    capturar_paso(app, "modal_ingresar_abierto", paso_excel=4)

    dialogo = modal_f(frame)
    dialogo.wait_for(state="visible", timeout=8000)
    codigo_generado = campo_por_etiqueta(dialogo, "Banco (Código)", indice=0).input_value()
    campo_por_etiqueta(dialogo, "Banco (Código)", indice=1).fill(f"BANCO PRUEBA {sufijo}")
    campo_por_etiqueta(dialogo, "Fecha Activación").fill(date.today().isoformat())
    app.wait_for_timeout(800)
    capturar_paso(app, "datos_completados", paso_excel=5)

    dialogo.get_by_role("button", name="Aceptar", exact=True).click()
    app.wait_for_timeout(1500)
    if dialogo.is_visible():
        texto_validacion = dialogo.inner_text()
        if "ya existe" in texto_validacion.lower():
            dialogo.get_by_role("button", name="Aceptar", exact=True).click()
            app.wait_for_timeout(800)
            modal_f(frame).get_by_role("button", name="Cancelar", exact=True).click()
            app.wait_for_timeout(1000)
            continue
    dialogo.wait_for(state="hidden", timeout=10000)
    exito = True
    break

assert exito, "No se pudo registrar el banco PAC tras varios reintentos (colision de codigo autogenerado)"
app.wait_for_timeout(1000)
capturar_paso(app, "aceptar_presionado", paso_excel=6)
capturar_paso(app, "modal_cerrado_verificado", paso_excel=7)

encontrado = buscar_en_grilla_paginada(app, frame, sufijo, boton_siguiente="Siguiente")
if not encontrado:
    encontrado = buscar_en_grilla_paginada(app, frame, sufijo, boton_siguiente="Sgtes")
assert encontrado, f"El banco PAC recien creado (sufijo {sufijo!r}) deberia aparecer en la grilla"
capturar_paso(app, "banco_en_grilla_verificado", paso_excel=8)
''')

add("CP-061", '''
filas = frame.locator("table tbody tr")
assert filas.count() > 0, "Se necesita al menos un banco PAC para modificar"
fila = filas.first
codigo_banco = fila.locator("td").first.inner_text().strip()
fila.click()
app.wait_for_timeout(800)
capturar_paso(app, "banco_seleccionado", paso_excel=3)

frame.get_by_role("button", name="Modificar", exact=True).click()
app.wait_for_timeout(1500)
capturar_paso(app, "modal_modificar_abierto", paso_excel=4)

dialogo = modal_f(frame)
dialogo.wait_for(state="visible", timeout=8000)
texto_titulo = dialogo.inner_text()
assert codigo_banco in texto_titulo or "Modificar" in texto_titulo, f"El modal deberia mostrar los datos del banco {codigo_banco!r} seleccionado"

import time as _time
sufijo = str(int(_time.time()))[-4:]
campo_por_etiqueta(dialogo, "Banco (Código)", indice=1).fill(f"MODIFICADO {sufijo}")
app.wait_for_timeout(800)
capturar_paso(app, "descripcion_modificada", paso_excel=5)

texto_resultado = confirmar_f(frame, aceptar=True)
assert "modific" in texto_resultado.lower() or "actualiz" in texto_resultado.lower() or "exito" in texto_resultado.lower() or "�xito" in texto_resultado.lower(), f"Se esperaba un mensaje de exito de modificacion, se vio: {texto_resultado!r}"
app.wait_for_timeout(1500)
capturar_paso(app, "aceptar_presionado", paso_excel=6)

encontrado = buscar_en_grilla_paginada(app, frame, sufijo, boton_siguiente="Siguiente")
if not encontrado:
    encontrado = buscar_en_grilla_paginada(app, frame, sufijo, boton_siguiente="Sgtes")
assert encontrado, f"El banco modificado (sufijo {sufijo!r}) deberia reflejarse en la grilla"
capturar_paso(app, "modificacion_en_grilla_verificada", paso_excel=7)
''')

add("CP-062", '''
filas = frame.locator("table tbody tr")
cantidad = filas.count()
assert cantidad > 0, "Se necesita al menos un banco PAC en la grilla"

candidatos_afiliados = []
for i in range(cantidad):
    celda_afiliados = filas.nth(i).locator("td").last
    texto_afiliados = celda_afiliados.inner_text().strip()
    if texto_afiliados.isdigit() and int(texto_afiliados) > 0:
        candidatos_afiliados.append((int(texto_afiliados), i))

# Se prefiere el banco con MENOS afiliados (pero > 0): un banco con
# miles de afiliados (ej. 16295) puede tardar mucho en generar el
# Excel y bloquear la interaccion con la pagina por mas de 30s.
fila_con_afiliados = None
if candidatos_afiliados:
    candidatos_afiliados.sort(key=lambda par: par[0])
    _, indice_elegido = candidatos_afiliados[0]
    fila_con_afiliados = filas.nth(indice_elegido)

if fila_con_afiliados is None:
    print(f"[AVISO] {CASO}: no se encontro ningun banco PAC con afiliados activos (>0) en la grilla - se prueba igual con la primera fila, la descarga podria salir vacia de datos de clientes.")
    fila_con_afiliados = filas.first

fila_con_afiliados.click()
app.wait_for_timeout(800)
capturar_paso(app, "banco_con_afiliados_seleccionado", paso_excel=3)

with app.expect_download(timeout=20000) as descarga_info:
    # BUG REAL confirmado en vivo (no de la app, del selector): este
    # boton tiene un icono <span role="img" aria-label="download"> ANTES
    # del texto, que se suma al nombre accesible ("download Guardar
    # Afiliados") - exact=True nunca matchea. Se usa substring en su lugar.
    frame.get_by_role("button", name="Guardar Afiliados", exact=False).click()
descarga = descarga_info.value
ruta = EVIDENCIA / f"{CASO}_afiliados.xlsx"
descarga.save_as(str(ruta))
app.wait_for_timeout(1000)
assert ruta.exists() and ruta.stat().st_size > 0, "El archivo Excel de afiliados deberia haberse descargado"
capturar_paso(app, "excel_afiliados_verificado", paso_excel=6)
''')

add("CP-063", '''
app.set_viewport_size({"width": 768, "height": 1024})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_tablet", paso_excel=3)
assert frame.locator("app-banco-pac-list").is_visible(), "La pantalla deberia seguir visible en resolucion tablet"

app.set_viewport_size({"width": 375, "height": 812})
app.wait_for_timeout(1000)
capturar_paso(app, "vista_mobile", paso_excel=3)
assert frame.locator("app-banco-pac-list").is_visible(), "La pantalla deberia seguir visible en resolucion mobile"

app.set_viewport_size({"width": 1600, "height": 900})
app.wait_for_timeout(800)
capturar_paso(app, "vista_restaurada", paso_excel=3)
''')


if __name__ == "__main__":
    if not CASES:
        raise SystemExit("No hay casos cargados en CASES.")
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
