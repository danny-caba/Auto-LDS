"""
Procesos de Calculo de Ruta Optima (PR000349-SP16, RF-01, 24 casos).

Ruta de menu real: Aplicaciones > Comercial > Procesos De Calculo De
Ruta Optima. Se abre como POPUP (page.expect_popup()), no como iframe
#aplicacion en la misma pestana (confirmado en vivo 18/11/2026) - la
popup ES la app directamente (sin wrapper #aplicacion visible en el
dump inicial - verificar de nuevo al escribir el primer caso real si
aparece mas adelante, algunas apps de este portal lo usan solo en
ciertos flujos).

Permiso: recurso SISTEC `MMCALRO` (R/W/D/X, los 4 en uso: R=Leer,
W=Agregar/Modificar, D=Eliminar, X=Procesar). Ademas, la pantalla
PRINCIPAL (esta) tiene una validacion ADICIONAL de rol que el EF dice
explicitamente "no se puede reconstruir del sistema original" -
posible bloqueo aunque MMCALRO este bien asignado (igual patron que
MODES5/JEFESUCU de otros proyectos). DCABA_DW (Melquisedec_02) ya
confirmado con acceso OK (18/11/2026).

Filtros reales (ids confirmados via exploracion en vivo 18/11/2026):
- select#tipo, select#tipoMedicion, select#modoCalculo (nz-select)
- select#anno, select#semestre, select#rucContratista (nz-select)
- button "Leer" (dispara la grilla, SIN filtrar nada por default
  tambien funciona - confirmado que "Leer" sin tocar ningun filtro
  trae TODA la grilla real, 42 procesos)
Botones de la pantalla: Leer, Refrescar, Agregar, Modificar, Eliminar,
Consultar, Procesar, Visualizar, Cancelar.

**GOTCHA confirmado en vivo**: `get_by_role("button", name=re.compile(...))`
NO matcheaba el boton "Leer" pese a que su texto visible (confirmado
via `inner_text()` en un loop manual sobre `get_by_role("button")`)
decia literalmente "Leer" - el nombre accesible computado por
Playwright difiere del inner_text en esta pantalla (posible espacio/
icono dentro del boton). Usar SIEMPRE el patron de iterar
`frame.get_by_role("button")` y comparar `.inner_text().strip()` en
vez de `get_by_role("button", name=...)` para encontrar "Leer" en
esta pantalla especifica.

**Grilla real (CONFIRMADA EN VIVO 18/11/2026, "Leer" sin filtros)**:
42 procesos reales, codigos 1-42, TODOS con Tipo="CONTRASTE", Tipo de
Medicion=VACIO (en blanco para los 42, sin excepcion - posible gotcha
de decodificacion de catalogo a verificar al escribir CP001, que
justamente pide verificar "descripciones de catalogo decodificadas"),
Modo de Calculo="DISTANCIA MINIMA", Anos 2005-2026 (I y II semestre
cada uno, con huecos puntuales). Columnas: Codigo, Tipo, Tipo de
Medicion, Modo de Calculo, Ano, Semestre, Config. Conforme, En
Proceso, Realizado. **TODOS los 42 procesos tienen "En Proceso"="No"**
- no hay ningun proceso real "en calculo" en este ambiente, lo cual
bloquea CP004 ("Rechazar modificacion de un proceso con el calculo en
ejecucion") por falta de dato, salvo que se pueda generar uno
disparando "Procesar" de verdad (riesgo: mutacion real, confirmar con
el usuario antes). La mayoria tiene "Config. Conforme"="Si" y
"Realizado"="Si" (ej. procesos 2-18, 20-24, 28-30, 32, 37-42) - estos
sirven como candidatos para CP002 (Refrescar) y para RF-02 (necesita
un proceso Realizado="Si" para CP025).

Componente Angular raiz: pendiente de confirmar (no se vio en el dump
inicial - revisar con page.content() si hace falta un selector_pantalla
especifico para abrir_aplicacion(), o si basta usar directamente el
popup `app` sin iframe).
"""
import re


def abrir_procesos_ruta_optima(page, paso_excel=None):
    """Abre la pantalla de Procesos de Calculo de Ruta Optima desde el
    menu Aplicaciones > Comercial. Se abre como POPUP (no iframe
    #aplicacion en la misma pestana) - devuelve (app, frame) donde
    frame es el propio `app` si no hay wrapper #aplicacion, o el
    content_frame de #aplicacion si lo hay."""
    page.get_by_role("link", name=re.compile(r"Aplicaciones")).click()
    page.wait_for_timeout(500)
    page.get_by_text("Comercial", exact=True).first.click()
    page.wait_for_timeout(800)
    with page.expect_popup() as popup_info:
        page.get_by_text("Procesos De Calculo De Ruta Optima", exact=True).first.click()
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    app.wait_for_timeout(1500)
    if app.locator("#aplicacion").count():
        frame = app.locator("#aplicacion").content_frame
    else:
        frame = app
    if paso_excel is not None:
        capturar_paso(app, "pantalla_procesos_ruta_optima_abierta", paso_excel=paso_excel)
    return app, frame


def _boton_por_texto(frame, texto):
    """Busca un boton visible cuyo inner_text() (no el 'accessible
    name') coincida EXACTO con `texto` - ver gotcha de modulo arriba,
    get_by_role(name=...) no matchea 'Leer' en esta pantalla."""
    botones = frame.get_by_role("button")
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip() == texto:
                return b
        except Exception:
            continue
    return None


def _elegir_nz_rf01(app, frame, selector_id, texto_opcion):
    """Selecciona una opcion en un nz-select de esta pantalla (ids
    tipo/tipoMedicion/modoCalculo/anno/semestre/rucContratista son
    TODOS nz-select custom, CONFIRMADO en vivo 19/11/2026 - no son
    <select> nativos pese a que el dump inicial los listaba como
    'select/nz-select'; select_option() falla con 'undefined is not
    iterable' porque no tienen .options). Reabre el combo si quedo
    cerrado tras un primer click sin opciones visibles (mismo patron
    defensivo que RF-03)."""
    frame.locator(f"#{selector_id}").click()
    app.wait_for_timeout(500)
    if frame.locator("nz-option-item, .ant-select-item-option").count() == 0:
        frame.locator(f"#{selector_id}").click()
        app.wait_for_timeout(500)
    frame.get_by_text(texto_opcion, exact=True).last.click()
    app.wait_for_timeout(500)


def leer_procesos_ruta_optima(app, frame, tipo=None, tipo_medicion=None, modo_calculo=None, anno=None, semestre=None, ruc_contratista=None):
    """Aplica los filtros que se pasen (nz-select, ver
    _elegir_nz_rf01) y presiona 'Leer'. Sin ningun filtro, trae TODA
    la grilla real (42 procesos confirmados 18/11/2026). Devuelve la
    cantidad de filas de la grilla resultante (tbody tr, sin filtrar
    fila-medida de ant-design - confirmar si aplica a esta pantalla al
    usarla)."""
    if tipo is not None:
        _elegir_nz_rf01(app, frame, "tipo", tipo)
    if tipo_medicion is not None:
        _elegir_nz_rf01(app, frame, "tipoMedicion", tipo_medicion)
    if modo_calculo is not None:
        _elegir_nz_rf01(app, frame, "modoCalculo", modo_calculo)
    if anno is not None:
        _elegir_nz_rf01(app, frame, "anno", str(anno))
    if semestre is not None:
        _elegir_nz_rf01(app, frame, "semestre", semestre)
    if ruc_contratista is not None:
        _elegir_nz_rf01(app, frame, "rucContratista", ruc_contratista)
    boton_leer = _boton_por_texto(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(3000)
    return frame.locator("table tbody tr").count()


def _fila_por_codigo_proceso(frame, codigo):
    """Busca en la grilla la fila cuya primera celda (columna
    Codigo) coincide EXACTO con el codigo dado y la devuelve, o None
    si no esta en la grilla actual."""
    filas = frame.locator("table tbody tr")
    for i in range(filas.count()):
        fila = filas.nth(i)
        try:
            primera_celda = fila.inner_text().split("\t")[0].strip()
        except Exception:
            continue
        if primera_celda == str(codigo):
            return fila
    return None


def abrir_pantalla_preparacion(page, ruta, paso_excel=None):
    """Abre una de las pantallas de 'Preparacion del Semestre' (RF-01).

    DESCUBIERTO 20/11/2026: NO estan en el menu "Aplicaciones" pero SI son
    rutas de la misma app Angular (Calrutaopt.Web, iframe `#aplicacion`).
    Rutas (bajo `{base}/web/`): `preparacion/suministros-alternos`,
    `preparacion/datos-contratista`, `preparacion/bloqueo-medidores`,
    `preparacion/proceso-ruta-optima`. Se abre primero la pantalla de
    Procesos (que fija el token de sesion) y se navega el iframe con el
    mismo `tokenId`. Devuelve (app, frame) con `frame` = FrameLocator de
    `#aplicacion` (se re-resuelve solo tras la navegacion)."""
    app, _ = abrir_procesos_ruta_optima(page)
    app.wait_for_timeout(1500)
    fr = [f for f in app.frames if f.name == "aplicacion"][0]
    base = fr.url.split("/web/")[0]
    token = fr.url.split("tokenId=")[1]
    fr.evaluate("u => { window.location.href = u }", f"{base}/web/{ruta}?tokenId={token}")
    app.wait_for_timeout(5000)
    frame = app.locator("#aplicacion").content_frame
    frame.locator("#anno, #tipo").first.wait_for(timeout=30000)
    app.wait_for_timeout(1000)
    if paso_excel is not None:
        capturar_paso(app, "pantalla_preparacion_abierta", paso_excel=paso_excel)
    return app, frame


def boton_prep(frame, texto, n=0):
    """n-esimo boton visible cuyo texto EMPIEZA con `texto` (hay botones
    repetidos como 'Leer' y 'Cancelar' en las pantallas de preparacion)."""
    botones = frame.get_by_role("button")
    c = 0
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip().startswith(texto):
                if c == n:
                    return b
                c += 1
        except Exception:
            continue
    return None


def esperar_valor_prep(app, frame, selector, distinto_de=("", "0"), timeout_s=40):
    """Sondea un input hasta que su valor deje de ser uno de `distinto_de`
    (los totales se llenan DESPUES de que termina la lectura; una pausa
    fija dio '0' de forma intermitente). Devuelve el valor final."""
    valor = ""
    for _ in range(timeout_s * 2):
        valor = frame.locator(selector).input_value()
        if valor.strip() not in distinto_de:
            return valor.strip()
        app.wait_for_timeout(500)
    return valor.strip()


def abrir_datos_contratista(page, paso_excel=None):
    """Abre `preparacion/datos-contratista`, lee el proceso de los valores por
    defecto (2026 / I / DIRECTA -> proceso 43) y elige el PRIMER contratista
    de la lista (SERVCONSA - Monofasica). Las ventanas 'Pendientes'
    (`app-distritos-pendientes`) y 'Distritos' (`app-distritos`) NO son
    nz-modal: son componentes propios con overlay `.mld-overlay`; su zona es
    un nz-select (unica opcion 'S') y las filas se eligen con CLIC (sin
    casillas). Nada se persiste hasta presionar el 'Aceptar' de la pantalla."""
    app, frame = abrir_pantalla_preparacion(page, "preparacion/datos-contratista", paso_excel=paso_excel)
    boton_prep(frame, "Leer").click()
    esperar_valor_prep(app, frame, "#codProceso", distinto_de=("",))
    frame.locator("#contratista").click()
    app.wait_for_timeout(700)
    frame.locator("nz-option-item").first.click()
    esperar_valor_prep(app, frame, "#rucContratista", distinto_de=("", "—"))
    app.wait_for_timeout(800)
    return app, frame
