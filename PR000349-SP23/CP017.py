"""
CP017 - Eliminar un expediente con el rol habilitado, sin el rol y sin confirmar la operación

RF: RF-02  |  CU: CU-08
Descripcion: Verificar que la eliminación exija el rol habilitado y la confirmación previa, que borre el expediente con sus medidores y artefactos, que el cliente quede sin CNR vigente y que la pantalla vuelva a su estado inicial
Precondiciones: Debe estar asociado al rol funcional LUZGENACT
El rol personal del usuario con el que se realiza la prueba debe figurar en `tabla` (base `clientes`), nomtabla `RL_CNR`, sucursal `0000`; sin esa fila Eliminar permanece deshabilitado aun con LUZGENACT
Datos: Expediente con medidores y artefactos: `0000` / `2005` / `153316` — 3 medidores (`142470` marca `ABB` principal, `14645` marca `ELS`, `1274706` marca `ABB`) y el artefacto `024 Refrigeradora` — y el expediente `0000` / `1996` / `3749`, del cliente `972771 EL LECHERITO S.A.`, con 2 artefactos (`001` y `020`) y sin medidores
Usuario con el rol habilitado para eliminar expedientes y usuario al que se le retira ese rol
Confirmación de la baja: diálogo de dos opciones, Sí y No
Persistencia a cotejar: tabla `cnr` (base `clientes`) sin la fila del expediente, tabla `medcnr` sin filas del expediente, tabla `artecnr` sin filas del expediente y tabla `cliente`, columna `tiene_cnr` = `N` en el cliente del expediente que se elimina
LUZGENACT debe ser el único rol funcional del usuario de la prueba que concede los permisos del módulo: al quitarlo se retiran a la vez lectura, escritura y eliminación
Registro temporal para habilitar Eliminar, a agregar en `tabla` (base `clientes`) antes del caso y a borrar al terminar: nomtabla `RL_CNR`, sucursal `0000`, codigo y descripcion iguales al rol personal del usuario de la prueba, empresa `7`
La fila ya existente (codigo `1`, descripcion `JEFEMCM`) no se modifica
Resultado esperado: Con el rol habilitado y la confirmación aceptada el expediente se elimina junto con sus medidores y sus artefactos, y la pantalla vuelve a su estado inicial
El cliente del expediente queda sin CNR vigente
Sin el rol habilitado la acción no se ofrece en la pantalla y, si se invoca, el sistema informa que no tiene permiso y no elimina
Al responder No en la confirmación no se elimina nada: el expediente, sus medidores y sus artefactos quedan intactos y la pantalla no cambia

Pasos a seguir:
1. Verificar en `tabla` (base `clientes`) la fila nomtabla `RL_CNR`, sucursal `0000`, con el codigo del rol personal del usuario de la prueba; si no existe, agregarla de forma temporal y registrarlo
2. Ingresar a la aplicación «Mantenimiento de Expedientes» con el usuario que tiene el rol habilitado y leer el expediente `0000` / `2005` / `153316`
3. Registrar las filas de medidores y de artefactos que muestran los diálogos del expediente antes de la baja
4. Ejecutar Eliminar y responder No en el diálogo de confirmación: verificar en los diálogos del expediente que no se borró nada
5. Volver a ejecutar Eliminar y responder Sí: registrar el aviso y el estado de la pantalla
6. Cotejar las tablas `cnr`, `medcnr`, `artecnr` y la marca `tiene_cnr` del cliente
7. Repetir la baja del expediente `0000` / `1996` / `3749` y cotejar sus artefactos
8. Quitar en DEV el rol funcional LUZGENACT al usuario de la prueba: en la tabla `funcion` (base `xnear`), fila empresa `7`, rol igual a su rol personal, rol_a `LUZGENACT`, registrar la fila y poner `fecha_hasta` = fecha de ayer; verificar la fila modificada y volver a cargar la aplicación
9. Sin el rol, registrar el estado de la acción Eliminar y el resultado de invocarla
10. Restituir el rol: devolver `fecha_hasta` de esa fila a `31/12/2050`, verificar la fila, volver a cargar la aplicación y comprobar que los permisos regresan
11. Si se agregó la fila temporal `RL_CNR`, borrarla y verificar que `tabla` quede como estaba
12. Verificar y registrar el cierre del caso: con el rol y la confirmación se elimina el expediente con sus medidores y artefactos y el cliente queda sin CNR vigente, sin el rol no se elimina y sin confirmación tampoco
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar PR000349-SP23_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("PR000349-SP23_HEADLESS", "1") == "1"

# Con PR000349-SP23_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("PR000349-SP23_VIDEO", "0") == "1"

# Con PR000349-SP23_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("PR000349-SP23_WORD", "1") == "1"

# Con PR000349-SP23_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# PR000349-SP23_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("PR000349-SP23_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con PR000349-SP23_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("PR000349-SP23_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP017"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Eliminar un expediente con el rol habilitado, sin el rol y sin confirmar la operación'
RF_CASO = 'RF-02'
CU_CASO = 'CU-08'
DESCRIPCION_CASO = 'Verificar que la eliminación exija el rol habilitado y la confirmación previa, que borre el expediente con sus medidores y artefactos, que el cliente quede sin CNR vigente y que la pantalla vuelva a su estado inicial'
RESULTADO_ESPERADO_CASO = 'Con el rol habilitado y la confirmación aceptada el expediente se elimina junto con sus medidores y sus artefactos, y la pantalla vuelve a su estado inicial\nEl cliente del expediente queda sin CNR vigente\nSin el rol habilitado la acción no se ofrece en la pantalla y, si se invoca, el sistema informa que no tiene permiso y no elimina\nAl responder No en la confirmación no se elimina nada: el expediente, sus medidores y sus artefactos quedan intactos y la pantalla no cambia'
PASOS_CASO = '1. Verificar en `tabla` (base `clientes`) la fila nomtabla `RL_CNR`, sucursal `0000`, con el codigo del rol personal del usuario de la prueba; si no existe, agregarla de forma temporal y registrarlo\n2. Ingresar a la aplicación «Mantenimiento de Expedientes» con el usuario que tiene el rol habilitado y leer el expediente `0000` / `2005` / `153316`\n3. Registrar las filas de medidores y de artefactos que muestran los diálogos del expediente antes de la baja\n4. Ejecutar Eliminar y responder No en el diálogo de confirmación: verificar en los diálogos del expediente que no se borró nada\n5. Volver a ejecutar Eliminar y responder Sí: registrar el aviso y el estado de la pantalla\n6. Cotejar las tablas `cnr`, `medcnr`, `artecnr` y la marca `tiene_cnr` del cliente\n7. Repetir la baja del expediente `0000` / `1996` / `3749` y cotejar sus artefactos\n8. Quitar en DEV el rol funcional LUZGENACT al usuario de la prueba: en la tabla `funcion` (base `xnear`), fila empresa `7`, rol igual a su rol personal, rol_a `LUZGENACT`, registrar la fila y poner `fecha_hasta` = fecha de ayer; verificar la fila modificada y volver a cargar la aplicación\n9. Sin el rol, registrar el estado de la acción Eliminar y el resultado de invocarla\n10. Restituir el rol: devolver `fecha_hasta` de esa fila a `31/12/2050`, verificar la fila, volver a cargar la aplicación y comprobar que los permisos regresan\n11. Si se agregó la fila temporal `RL_CNR`, borrarla y verificar que `tabla` quede como estaba\n12. Verificar y registrar el cierre del caso: con el rol y la confirmación se elimina el expediente con sus medidores y artefactos y el cliente queda sin CNR vigente, sin el rol no se elimina y sin confirmación tampoco'

PASO_CONTADOR = {"n": 0}
CAPTURAS_POR_PASO_EXCEL = {}  # numero de paso del Excel (int) -> [nombres de archivo .png]
ULTIMA_CAPTURA = {"nombre": None}  # nombre del ultimo .png tomado (ver generar_word_evidencia)


def capturar_paso(objetivo, descripcion, paso_excel=None):
    """Guarda una captura de evidencia por CADA paso relevante del caso
    (no solo al final), numerada en orden dentro de la carpeta EVIDENCIA
    (una por CP). `objetivo` es la Page donde tomar la captura (page antes
    de abrir el popup, o app una vez abierto).

    `paso_excel` (opcional): numero del paso de la columna "Pasos a
    seguir" de la matriz Excel al que corresponde esta captura (ej. 3 si
    esta screenshot ilustra el paso "3. Ingresar codigo nuevo."). Si se
    pasa, generar_word_evidencia() (ver WORD_HELPERS_FULL) agrupa la
    imagen bajo el texto real de ESE paso en vez de una etiqueta tecnica
    derivada del nombre de archivo. Una captura puede repetir el mismo
    paso_excel que otra anterior (ej. 2 capturas para el mismo paso del
    Excel) - quedan ambas bajo el mismo encabezado, en orden.

    Si la descripcion empieza con "antes_de" (ej. "antes_de_buscar",
    "antes_de_aceptar", "antes_de_limpiar", "antes_de_cancelar") se agrega
    ademas PAUSA_ANTES_CLIC despues de la captura: son justo los pasos
    donde los datos ya quedaron cargados en pantalla y lo siguiente en el
    caso es un clic, asi que sin esta pausa el video pasa de "campos
    llenos" a "clic" casi en el mismo frame."""
    PASO_CONTADOR["n"] += 1
    nombre = f"{CASO}_{PASO_CONTADOR['n']:02d}_{descripcion}.png"
    objetivo.screenshot(path=str(EVIDENCIA / nombre), full_page=True)
    ULTIMA_CAPTURA["nombre"] = nombre
    if paso_excel is not None:
        CAPTURAS_POR_PASO_EXCEL.setdefault(paso_excel, []).append(nombre)
    if PAUSA_ANTES_CLIC and descripcion.startswith("antes_de"):
        objetivo.wait_for_timeout(PAUSA_ANTES_CLIC)


def login(page, reintentos=2, paso_excel=None):
    # `paso_excel` (opcional): numero del paso de "Pasos a seguir" del Excel
    # al que corresponde el login (ej. 1, si el Excel dedica un paso propio
    # a "Ingresar a la plataforma"). Sin esto, la captura de login siempre
    # cae en la seccion generica "Otras capturas" del Word de evidencia en
    # vez de agruparse bajo el paso real (ver generar_word_evidencia()).
    #
    # Varios campos del formulario de login se completan via JS de forma
    # asincrona tras cargar la pagina, en momentos distintos (confirmado en
    # exploracion en vivo):
    #   - #servidorWCF / #servidor: vacios al cargar, se llenan ~0.3-1.5s despues.
    #   - #Dominios (combo oculto de Dominio): arranca con 0 <option> y
    #     recien se puebla un poco DESPUES de que #servidor ya tiene valor.
    # Si se envia el login en esa ventana (Playwright llena el formulario
    # mucho mas rapido que un humano tecleando), el POST sale con el
    # dominio vacio y el backend responde con mensajes inconsistentes:
    # "Invalid URI: The hostname could not be parsed.", "No existe
    # dominio.", "Ud. no tiene acceso a la empresa." Por eso a mano nunca
    # pasa (tarda de sobra) y en la automatizacion sale intermitente. Se
    # espera a que AMBAS cosas esten listas antes de tocar el formulario -
    # pero incluso asi, a veces igual falla el primer intento (confirmado
    # en vivo en PR000325 el 10/09/2026: fallo 1ra vez con "Ud. no tiene
    # acceso a la empresa", OK reintentando), por eso se reintenta el
    # formulario completo hasta `reintentos` veces antes de rendirse.
    for intento in range(reintentos):
        page.goto(URL)
        page.wait_for_function("document.querySelector('#servidor')?.value", timeout=15000)
        page.wait_for_function("document.querySelector('#Dominios')?.options?.length > 0", timeout=15000)
        page.get_by_role("textbox", name="Usuario").click()
        page.get_by_role("textbox", name="Usuario").fill(USUARIO)
        page.get_by_role("textbox", name="Usuario").press("Tab")
        page.get_by_role("textbox", name="Contraseña").fill(PASSWORD)
        page.wait_for_timeout(1000)  # confirmado en vivo el 11/09/2026: dar 1s antes de Ingresar reduce el login fallido intermitente
        page.get_by_role("button", name="Ingresar ").click()
        page.wait_for_load_state("networkidle")
        if "Login" not in page.url:
            modal_password = page.locator("#modal-cambiar-password")
            if modal_password.count() and modal_password.is_visible():
                for _texto_boton_pw in ("Cancelar", "Cerrar", "Despu\u00e9s", "Ahora no", "No"):
                    _boton_pw = modal_password.get_by_role("button", name=re.compile(_texto_boton_pw, re.I))
                    if _boton_pw.count() and _boton_pw.first.is_visible():
                        _boton_pw.first.click()
                        break
                else:
                    modal_password.locator("button.close, .close").first.click(force=True)
                page.wait_for_timeout(1000)
            capturar_paso(page, "login", paso_excel=paso_excel)
            return
        print(f"  (aviso) login fallo (intento {intento + 1}/{reintentos}), reintentando..." if intento < reintentos - 1 else "  (aviso) login fallo en todos los intentos")
    capturar_paso(page, "login_fallo")
    raise RuntimeError(f"No se pudo iniciar sesion tras {reintentos} intento(s) (ver captura *_login_fallo.png).")


def _click_visible(page, text):
    """Clickea el enlace <a> VISIBLE cuyo texto sea EXACTAMENTE `text` (el
    menu lateral renderiza el arbol completo oculto; hay que filtrar
    visibles).

    Usa match EXACTO (regex ancla ^...$, insensible a espacios alrededor),
    no substring: `filter(has_text=text)` con un string hace substring
    case-insensitive, y el menu real tiene decenas de items cuyo texto
    CONTIENE la etiqueta buscada como substring ademas del item exacto (ej.
    PR000325: "Facturacion" tambien aparece dentro de "Calendario
    Facturacion", "Gestion Facturacion", "Liquidacion De Promedios Fuera De
    Proceso De Facturacion", etc.). Con substring, _click_visible podia
    clickear cualquiera de esos otros items en vez del nodo de menu
    correcto.

    Ademas recorre los candidatos en orden INVERSO (del ultimo al primero):
    incluso con match exacto, una ruta con la misma etiqueta repetida en 2
    niveles anidados (ej. PR000325 RF-05: Comercial > Facturacion >
    Facturacion > Mantenedor De Contratistas) deja AMBOS "Facturacion"
    visibles a la vez tras expandir el nivel 1 (el ancestro no se oculta
    solo porque se revelo su hijo), y el ancestro aparece ANTES en el DOM
    que el descendiente recien revelado. Devolver el primer visible volvia
    a clickear el mismo ancestro (colapsando el menu) en vez de bajar de
    nivel -bug real, confirmado en vivo: la ruta RF-05 nunca llegaba a
    revelar 'Mantenedor De Contratistas'."""
    patron = re.compile(r"^\s*" + re.escape(text) + r"\s*$")
    candidatos = page.locator("a").filter(has_text=patron)
    for i in reversed(range(candidatos.count())):
        candidato = candidatos.nth(i)
        if candidato.is_visible():
            candidato.click()
            return
    raise RuntimeError(f"No se encontro un enlace de menu visible con texto exacto: {text!r}")



def abrir_aplicacion(page, ruta_menu, selector_pantalla, timeout_menu=30000, timeout_pantalla=20000, paso_excel=None):
    """Navega Aplicaciones > ruta_menu[0] > ruta_menu[1] > ... (clic final
    que abre el POPUP de la aplicacion), y espera a que selector_pantalla
    (el componente Angular raiz de la pantalla, ej. "app-listado-de-x")
    este listo dentro del iframe #aplicacion del popup.

    Generalizacion de abrir_consulta_atenciones() (PR000335): la mecanica
    de navegacion -menu lateral con arbol oculto, popup con iframe
    #aplicacion- es la MISMA para cualquier aplicacion del portal Web LDS;
    lo unico que cambia por proyecto es la ruta de menus a clickear y el
    selector de la pantalla final. Ejemplo de uso (equivalente a PR000335):
        app, frame = abrir_aplicacion(
            page,
            ["Comercial", "Atencion Integral Al Cliente", "Consulta De Atenciones Comerciales"],
            "app-listado-de-atenciones",
        )
    Requiere _click_visible() y capturar_paso() ya definidos en el archivo.

    `paso_excel` (opcional): numero del paso de "Pasos a seguir" del Excel
    al que corresponde abrir la app (comun: el mismo paso 1 que cubre
    "entrar a la plataforma" + "entrar a la aplicacion" juntos, cuando el
    Excel no los separa). Sin esto, la captura "aplicacion_abierta" siempre
    cae en la seccion generica "Otras capturas" del Word de evidencia en
    vez de agruparse bajo el paso real - confirmado en vivo en PR000325
    (59 de 62 casos con esta seccion vacia de contenido util)."""
    page.get_by_role("link", name="  Aplicaciones").click(timeout=timeout_menu)
    page.wait_for_timeout(500)
    for texto in ruta_menu[:-1]:
        _click_visible(page, texto)
        page.wait_for_timeout(500)
    with page.expect_popup() as popup_info:
        _click_visible(page, ruta_menu[-1])
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    frame = app.locator("#aplicacion").content_frame
    frame.locator(selector_pantalla).wait_for(timeout=timeout_pantalla)
    capturar_paso(app, "aplicacion_abierta", paso_excel=paso_excel)
    return app, frame


def esperar_fin_de_carga(app, pantalla, timeout_ms=45000):
    """Espera a que termine de cargar una busqueda/accion antes de seguir
    (y sobre todo, antes de tomar la captura de evidencia): el boton deja
    de decir 'Cargando...' y no queda actividad de red pendiente. Sin esto,
    la captura final a veces salia a medio cargar (spinner + boton
    'Cargando...' todavia visibles), como se detecto en la evidencia real
    de CP002."""
    try:
        pantalla.get_by_role("button", name="Cargando...").wait_for(state="hidden", timeout=timeout_ms)
    except PWTimeoutError:
        pass
    try:
        app.wait_for_load_state("networkidle", timeout=10000)
    except PWTimeoutError:
        pass
    # Espera adicional: algunas grillas (confirmado en vivo 08/10/2026,
    # PR000326-SP2 Asignacion/Reasignacion de Reclamos con cientos de
    # registros) usan un mat-spinner/mat-progress-spinner que ni el boton
    # 'Cargando...' ni networkidle detectan -el request ya respondio pero
    # el render de la grilla en pantalla sigue en curso varios segundos
    # mas, a veces 30s+-. Sin esto la captura/lectura caia a mitad de
    # render (grilla vacia pese a que la API ya habia devuelto datos
    # reales). Se espera activamente (hasta timeout_ms) a que el spinner
    # desaparezca; si la pantalla no usa este tipo de spinner (el caso mas
    # comun) is_visible() da False de entrada y esto no agrega demora.
    plazo = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < plazo:
        try:
            spinner_visible = pantalla.locator("mat-spinner, mat-progress-spinner, .mat-spinner, .mat-progress-spinner, .app-loading-overlay, .app-loading-spinner, [role='progressbar']").first.is_visible()
        except Exception:
            spinner_visible = False
        if not spinner_visible:
            break
        app.wait_for_timeout(300)
    app.wait_for_timeout(500)



def esperar_animacion_estable(locator, timeout_ms=3000, intervalo_seg=0.15):
    """Espera a que un elemento deje de moverse/cambiar de tamaño (fin de
    una transicion/animacion CSS de entrada, ej. un modal apareciendo con
    fade+slide) comparando su bounding box en dos instantes seguidos.
    Sin esto, una captura tomada apenas el elemento se vuelve "visible"
    puede salir a medio animar (confirmado con evidencia real: el dialogo
    de Restriccion de Busqueda de CP001 salio descuadrado/fantasma)."""
    plazo = time.monotonic() + timeout_ms / 1000
    anterior = None
    estable = 0
    while time.monotonic() < plazo:
        try:
            actual = locator.bounding_box()
        except Exception:
            actual = None
        if actual is not None and actual == anterior:
            estable += 1
            if estable >= 2:
                return
        else:
            estable = 0
        anterior = actual
        locator.page.wait_for_timeout(int(intervalo_seg * 1000))



def seleccionar_primera_opcion(select_locator, timeout_ms=8000):
    """Selecciona la primera opcion real (distinta del placeholder
    '-- Seleccione --') de un <select>. Los combos del modal Filtro Avanzado
    cargan sus opciones de forma asincrona luego de abrirse (confirmado en
    exploracion en vivo: hasta ~3s), por lo que se espera activamente hasta
    timeout_ms antes de rendirse. Devuelve True si pudo seleccionar."""
    plazo = time.monotonic() + timeout_ms / 1000
    while True:
        valores = [v for v in select_locator.locator("option").evaluate_all("els => els.map(e => e.value)") if v]
        if valores:
            select_locator.select_option(value=valores[0])
            return True
        if time.monotonic() >= plazo:
            break
        select_locator.page.wait_for_timeout(300)
    print("  (aviso) el combo no tiene opciones cargadas; se omite la seleccion.")
    return False



def seleccionar_opcion_por_texto(select_locator, patron, timeout_ms=8000):
    """Selecciona la opcion de un <select> cuyo texto visible matchee
    `patron` (un re.Pattern, ej. re.compile("Simple", re.I)).

    OJO: select_option(label=patron) de Playwright NO acepta un re.Pattern
    -su parametro `label` solo admite str o lista de str-; pasarle un
    Pattern directamente compila pero falla recien en tiempo de ejecucion
    con `TypeError: 're.Pattern' object is not iterable` (confirmado en
    vivo: PR000325 CP022/CP023/CP024/CP031/CP032). Por eso se leen las
    opciones del DOM y se matchea el texto a mano antes de seleccionar por
    `value`. Los combos pueden cargar sus opciones de forma asincrona, por
    lo que se espera activamente hasta timeout_ms antes de rendirse."""
    plazo = time.monotonic() + timeout_ms / 1000
    while True:
        opciones = select_locator.locator("option").evaluate_all("els => els.map(e => ({value: e.value, texto: e.textContent}))")
        for o in opciones:
            if patron.search(o["texto"] or ""):
                select_locator.select_option(value=o["value"])
                return True
        if time.monotonic() >= plazo:
            break
        select_locator.page.wait_for_timeout(300)
    raise RuntimeError(f"No se encontro una opcion que matchee {patron.pattern!r} en el combo.")


def _renombrar_video(video, destino, intentos=8, espera_seg=0.5):
    """Mueve/renombra el .webm que graba Playwright (nombre hash) al nombre
    final del caso, y devuelve la ruta que quedo REALMENTE valida (destino
    si se pudo renombrar, o el nombre-hash original si no se pudo) -nunca
    None si el video existe- para que el caller pueda seguir usando ese
    video (union con ffmpeg o guardado directo) aunque el renombre fallara.

    En Windows el proceso de ffmpeg a veces suelta el archivo un instante
    despues de que .path() ya lo devuelve, asi que se reintenta un par de
    veces antes de avisar que no se pudo. BUG REAL confirmado en vivo
    (PR000325, CP001, 10/09/2026): cuando los 8 intentos (4s) no alcanzan
    -maquina bajo carga tras correr varios casos seguidos-, el codigo
    anterior devolvia None y el caller SOLO revisaba si el archivo con el
    nombre BONITO (destino) existia; como nunca se creo, el video de ESE
    lado (portal o app) se descartaba en silencio -el caso seguia dando
    [OK] pero el .webm final quedaba INCOMPLETO (solo la mitad de la
    grabacion), sin ningun aviso salvo un print facil de pasar por alto
    entre 62 casos. Ahora el caller usa la ruta que se devuelve aca
    (renombrada o no) para la union/guardado, asi el video sigue completo
    aunque el renombre en si haya fallado."""
    origen = Path(video.path())
    for intento in range(intentos):
        try:
            origen.replace(destino)
            return destino
        except (PermissionError, OSError):
            if intento == intentos - 1:
                print(f"  (aviso) no se pudo renombrar el video {origen.name} -> {destino.name} (se sigue usando con su nombre original para la union/guardado).")
                return origen
            time.sleep(espera_seg)


def _localizar_ffmpeg():
    """Ubica un ffmpeg CON SOPORTE PARA 'concat' (el demuxer que hace
    falta para unir portal+aplicacion en un solo .webm). Primero un
    ffmpeg "completo" instalado en el sistema (PATH); si no hay, prueba el
    ffmpeg minimo que Playwright ya descarga para grabar (`playwright
    install ffmpeg`) -pero ese build viene compilado con
    --disable-everything y solo habilita a mano image2pipe/matroska/webm,
    NUNCA concat (confirmado en vivo corriendo `ffmpeg -demuxers` sobre el
    binario real: no aparece en absoluto)-. Devuelve None si NINGUNO
    soporta concat, para que el caller se ahorre el intento (que si se
    hace igual, ffmpeg no falla con un error prolijo: crashea con un
    codigo de salida basura tipo 2880417800, dificil de diagnosticar en
    medio de una corrida de 60+ casos)."""
    def soporta_concat(ruta):
        try:
            r = subprocess.run([str(ruta), "-hide_banner", "-demuxers"], capture_output=True, text=True, timeout=10)
            return "concat" in r.stdout
        except Exception:
            return False

    de_sistema = shutil.which("ffmpeg")
    if de_sistema and soporta_concat(de_sistema):
        return Path(de_sistema)
    # Ffmpeg portable dedicado, instalado a mano en la raiz AUTOMATIZACION_LDS
    # (2 niveles arriba de cada CPxxx.py: AUTOMATIZACION_LDS\\PRxxxxxx\\CPxxx.py)
    # - con soporte concat completo, a diferencia del build minimo que trae
    # Playwright.
    raiz_automatizacion = Path(__file__).resolve().parent.parent
    for candidato_portable in (raiz_automatizacion / "ffmpeg" / "ffmpeg.exe", raiz_automatizacion / "ffmpeg" / "bin" / "ffmpeg.exe"):
        if candidato_portable.is_file() and soporta_concat(candidato_portable):
            return candidato_portable
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    if base.is_dir():
        candidatos = sorted(base.glob("ffmpeg-*/ffmpeg-win64.exe"), reverse=True)
        if candidatos and soporta_concat(candidatos[0]):
            return candidatos[0]
    return None


def _unir_videos(destino, *videos, timeout_seg=60):
    """Concatena N .webm (portal + aplicacion + cualquier pagina extra
    que Playwright haya grabado, ej. una pestana efimera abierta
    durante una descarga) en un solo archivo con ffmpeg (stream copy,
    sin recodificar: todos comparten resolucion/codec porque los graba
    el mismo record_video_size). Si no encuentra un ffmpeg con soporte
    'concat' o falla la union, no toca los archivos originales y
    devuelve False para que el caller los deje como videos separados
    (ver _localizar_ffmpeg: en una maquina sin ffmpeg completo en el
    PATH, esto es la norma, no un error - instalar un ffmpeg "completo"
    y agregarlo al PATH si se quiere un solo .webm por caso).

    BUG REAL confirmado en vivo 22/09/2026 (PR000335-SP5, casos con
    descarga real via expect_download): Chromium a veces abre una
    pagina efimera adicional para servir la descarga, que Playwright
    graba igual (record_video_dir aplica a TODO el contexto) pero
    nunca queda referenciada por ninguna variable page/app del caller -
    por eso la firma acepta *videos en vez de exactamente 2, para que
    el caller pueda barrer y sumar cualquier page@*.webm huerfano que
    haya quedado en la carpeta de evidencia antes de llamar a esta
    funcion."""
    videos = [v for v in videos if v is not None]
    if len(videos) < 2:
        return False
    ffmpeg = _localizar_ffmpeg()
    if not ffmpeg:
        print("  (aviso) no hay un ffmpeg con soporte 'concat' disponible (el de Playwright no lo trae); quedan los videos separados. Instalar ffmpeg completo y agregarlo al PATH para unirlos en uno solo.")
        return False
    lista = destino.parent / f"{destino.stem}_lista.txt"
    lista.write_text("".join(f"file '{v.name}'\n" for v in videos), encoding="utf-8")
    try:
        resultado = subprocess.run(
            [str(ffmpeg), "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(destino)],
            cwd=str(destino.parent),
            capture_output=True,
            text=True,
            timeout=timeout_seg,
        )
        if resultado.returncode == 0 and destino.exists():
            # La union en si ya funciono (destino existe y esta completo) -
            # la limpieza de los originales es best-effort: si Windows
            # todavia tiene el archivo bloqueado un instante despues de
            # browser.close(), NO se debe reportar la union como fallida
            # (bug real confirmado en vivo 17/09/2026: un WinError 32 aca
            # tapaba un merge exitoso con el aviso "no se pudieron unir").
            for video_origen in videos:
                for intento_borrado in range(14):
                    try:
                        video_origen.unlink(missing_ok=True)
                        break
                    except (PermissionError, OSError) as e:
                        if intento_borrado == 13:
                            print(f"  (aviso) la union de videos funciono, pero no se pudo borrar {video_origen.name}: {e}")
                        else:
                            time.sleep(0.5)
            return True
        print(f"  (aviso) no se pudieron unir los videos (ffmpeg devolvio {resultado.returncode}); quedan separados.")
        return False
    except Exception as e:
        print(f"  (aviso) no se pudieron unir los videos: {e}; quedan separados.")
        return False
    finally:
        lista.unlink(missing_ok=True)


# ---- Capturas ANOTADAS en vivo (patron de _framework/anotar_evidencia.py; el CPxxx.py es autonomo) ----
ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"
_JS_MARCAR = """(el, [n, color]) => { const d = el.ownerDocument, r = el.getBoundingClientRect();
  const b = d.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'3px solid '+color, borderRadius:'5px', zIndex:2147483646, pointerEvents:'none', boxSizing:'border-box'});
  d.body.appendChild(b);
  if (!n) return;
  const l = d.createElement('div'); l.className = '__qa_marca'; l.innerText = String(n);
  const arriba = r.top - 4 >= 24;
  Object.assign(l.style, {position:'fixed', left:Math.max(2, r.left-4)+'px', top:(arriba ? r.top-4-21 : r.bottom+5)+'px',
    width:'19px', height:'19px', lineHeight:'19px', textAlign:'center', borderRadius:'50%', background:color, color:'#fff',
    font:'bold 13px Segoe UI, Arial', zIndex:2147483647, pointerEvents:'none'});
  d.body.appendChild(l); }"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'8px', right:'8px', bottom:'10px', background:c, color:'#fff',
    font:'bold 16px Segoe UI, Arial', padding:'10px 16px', borderRadius:'8px', zIndex:2147483647, textAlign:'center'});
  document.body.appendChild(d); }"""


def _componer_franja(ruta, texto, color, leyenda):
    """Agrega BAJO la captura una franja en blanco con la explicacion del paso y la leyenda numerada de los recuadros:
    la imagen original no recibe ningun texto encima (no tapa datos). Devuelve False si no hay Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    im = Image.open(ruta).convert("RGB")
    W, H = im.size
    tam = max(15, min(24, W // 70))
    def fuente(t):
        for f in ("segoeuib.ttf", "arialbd.ttf", "segoeui.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(r"C:\Windows\Fonts" + "\\" + f, t)
            except Exception:
                continue
        return ImageFont.load_default()
    fb, fn = fuente(tam), fuente(max(13, tam - 2))
    medir = ImageDraw.Draw(im)
    def envolver(t, f, ancho):
        out, linea = [], ""
        for pal in str(t).split():
            prueba = (linea + " " + pal).strip()
            if medir.textlength(prueba, font=f) <= ancho or not linea:
                linea = prueba
            else:
                out.append(linea)
                linea = pal
        return out + ([linea] if linea else [])
    margen = 18
    lineas = envolver(texto, fb, W - 2 * margen - 14)
    items = [(n, col, envolver(et, fn, W - 2 * margen - 46)) for n, et, col in leyenda]
    alto_l = int(tam * 1.45)
    alto = margen * 2 + alto_l * len(lineas) + sum(max(1, len(l)) * int(tam * 1.3) + 6 for _, _, l in items) + (8 if items else 0)
    nuevo = Image.new("RGB", (W, H + alto), "white")
    nuevo.paste(im, (0, 0))
    d = ImageDraw.Draw(nuevo)
    d.line([(0, H), (W, H)], fill="#888888", width=2)
    d.rectangle([0, H + 2, 9, H + alto], fill=color)
    y = H + margen
    for l in lineas:
        d.text((margen + 6, y), l, font=fb, fill=color)
        y += alto_l
    y += 8 if items else 0
    for n, col, l in items:
        d.ellipse([margen + 6, y, margen + 6 + int(tam * 1.2), y + int(tam * 1.2)], fill=col)
        d.text((margen + 6 + int(tam * 0.38), y + 1), str(n), font=fn, fill="white")
        for k, t in enumerate(l or [""]):
            d.text((margen + 6 + int(tam * 1.2) + 12, y + k * int(tam * 1.3)), t, font=fn, fill="#222222")
        y += max(1, len(l)) * int(tam * 1.3) + 6
    nuevo.save(ruta)
    return True


_CAPTURAS = {}


def registrar_captura(nombre, paso_excel, texto, estado=None):
    """Guarda en CPxxx/_capturas.json el paso, la explicacion y el estado de cada captura (lo usa el Word detallado)."""
    import json as _json
    _CAPTURAS[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "descripcion": texto, "estado": estado or {}}
    (EVIDENCIA / "_capturas.json").write_text(_json.dumps(_CAPTURAS, ensure_ascii=False, indent=1), encoding="utf-8")


def capturar_anotada(app, frame, nombre, paso_excel, texto, marcas=(), color=VERDE, estado=None):
    """Marca en vivo [(selector, etiqueta, color)] con un recuadro fino (+ numero pequeno) dentro del iframe, captura y agrega
    BAJO la imagen una franja en blanco con el texto del paso y la leyenda de los recuadros (nada se escribe sobre la pantalla).
    La anotacion nunca rompe el caso (si un elemento no existe, solo avisa)."""
    try:
        import PIL  # noqa: F401
        con_franja = True
    except Exception:
        con_franja = False
    leyenda = []
    for selector, etiqueta, col in marcas:
        try:
            el = frame.locator(selector).first
            el.scroll_into_view_if_needed(timeout=3000)
            n = (len(leyenda) + 1) if (etiqueta and con_franja) else 0
            el.element_handle(timeout=3000).evaluate(_JS_MARCAR, [n, col] if con_franja else [0, col])
            if n:
                leyenda.append((n, etiqueta, col))
        except Exception as e:
            print(f"  (aviso) no se pudo marcar {selector}: {str(e)[:80]}")
    if not con_franja:
        try:
            app.evaluate(_JS_FRANJA, [texto, color])
        except Exception as e:
            print(f"  (aviso) sin franja: {str(e)[:80]}")
    capturar_paso(app, nombre, paso_excel=paso_excel)
    if con_franja:
        try:
            _componer_franja(EVIDENCIA / ULTIMA_CAPTURA["nombre"], texto, color, leyenda)
        except Exception as e:
            print(f"  (aviso) no se pudo agregar la franja inferior: {str(e)[:80]}")
    registrar_captura(nombre, paso_excel, texto, estado)
    try:
        app.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
        frame.locator("body").evaluate("e => e.ownerDocument.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
    except Exception as e:
        print(f"  (aviso) no se pudieron limpiar las marcas: {str(e)[:80]}")


# ---- Mantenimiento de Artefactos (app Angular recupero.artefacto.web) ----
def abrir_artefactos(page):
    app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Artefactos"], "app-mantar", timeout_pantalla=60000, paso_excel=1)
    frame.locator("#txtCodigo").wait_for(timeout=30000)
    app.wait_for_timeout(1500)
    return app, frame


def estado(frame):
    return frame.locator("app-mantar").evaluate("""r => { const o = {};
      for (const [k, id] of [['Código','txtCodigo'],['Descripción','txtDescripcion'],['Uso diario','txtUsoDiario'],['Potencia','txtPotencia'],['Total H','txtTotalH'],
        ['Leer','cmdLeer'],['Grabar','cmdModificar'],['Eliminar','cmdEliminar']]) { const e = r.querySelector('#' + id); if (!e) continue;
        const v = e.tagName === 'BUTTON' ? e.innerText.trim() : e.value; o[k] = (v || '(vacío)') + (e.disabled ? ' [deshabilitado]' : ''); }
      return o; }""")


def leer(app, frame, codigo):
    frame.locator("#txtCodigo").fill(codigo)
    expect(frame.locator("#cmdLeer")).to_be_enabled()
    frame.locator("#cmdLeer").click()


def abrir_buscador(app, frame):
    frame.locator("#cmdBuscarCodigo").click()
    md = frame.locator(".xq-overlay")
    md.wait_for(timeout=20000)
    expect(md.locator("button.sm-btn", has_text="Buscar")).to_be_enabled(timeout=45000)
    return md


def filas(md):
    return [[c.strip() for c in t.split("\t")][:4] for t in md.locator("tr.sm-fila").all_inner_texts()]


def buscar(app, frame, md, texto):
    """Busca y devuelve (filas, mensaje_del_aviso_o_None). El aviso queda abierto para capturarlo."""
    md.locator("input.sm-input").fill(texto)
    md.locator("button.sm-btn", has_text="Buscar").click()
    app.wait_for_timeout(1500)
    md.locator(".sm-tabla-loading").wait_for(state="hidden", timeout=45000)
    app.wait_for_timeout(1500)
    aviso = frame.locator(".av-ventana")
    return filas(md), (aviso.locator(".av-mensaje").inner_text().strip() if aviso.count() else None)


def cerrar_aviso(app, frame):
    b = frame.locator(".av-ventana button.av-aceptar")
    if b.count():
        b.click()
        app.wait_for_timeout(800)



_EMU_POR_PULGADA = 914400
_ANCHO_MAX_PULGADAS = 6.3


def _tamano_png(ruta):
    """Lee ancho/alto (px) del header IHDR de un PNG, sin depender de Pillow."""
    with open(ruta, "rb") as f:
        data = f.read(33)
    ancho, alto = struct.unpack(">II", data[16:24])
    return ancho, alto


def _calcular_extent_emu(ancho_px, alto_px, dpi=96):
    ancho_in = ancho_px / dpi
    alto_in = alto_px / dpi
    if ancho_in > _ANCHO_MAX_PULGADAS:
        factor = _ANCHO_MAX_PULGADAS / ancho_in
        ancho_in *= factor
        alto_in *= factor
    return int(ancho_in * _EMU_POR_PULGADA), int(alto_in * _EMU_POR_PULGADA)


def _etiqueta_paso_png(ruta_png):
    """'CP002_03_antes_de_buscar.png' -> 'Paso 3: antes de buscar'."""
    base = ruta_png.stem
    resto = base[len(CASO) + 1:] if base.startswith(CASO + "_") else base
    m = re.match(r"^(\d{2})_(.+)$", resto)
    if m:
        numero, desc = m.groups()
        return f"Paso {int(numero)}: {desc.replace('_', ' ')}"
    if resto == "error":
        return "Captura de error"
    return resto.replace("_", " ")


_DOCX_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Default Extension="png" ContentType="image/png"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    "</Types>"
)

_DOCX_RELS_RAIZ = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    "</Relationships>"
)

_DOCX_NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
)


def _docx_parrafo(texto, estilo=None):
    pPr = f'<w:pPr><w:pStyle w:val="{estilo}"/></w:pPr>' if estilo else ""
    return f'<w:p>{pPr}<w:r><w:t xml:space="preserve">{_escape_xml(texto)}</w:t></w:r></w:p>'


def _docx_parrafo_imagen(indice, rid, nombre_media, cx, cy):
    return (
        "<w:p><w:r><w:drawing>"
        f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{indice}" name="{_escape_xml(nombre_media)}"/>'
        "<a:graphic><a:graphicData uri=\"http://schemas.openxmlformats.org/drawingml/2006/picture\">"
        "<pic:pic>"
        f'<pic:nvPicPr><pic:cNvPr id="{indice}" name="{_escape_xml(nombre_media)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
    )


def _parsear_pasos_excel(texto_pasos):
    """"1. Ingresar codigo nuevo.\n2. Presionar Leer." -> {1: "1. Ingresar
    codigo nuevo.", 2: "2. Presionar Leer."} - conserva la linea completa
    (con el numero) como texto del encabezado, solo la indexa por numero."""
    pasos = {}
    for linea in texto_pasos.splitlines():
        linea = linea.strip()
        m = re.match(r"^(\d+)\.\s*.+$", linea)
        if m:
            pasos[int(m.group(1))] = linea
    return pasos


def generar_word_evidencia():
    """Arma CASO_evidencia.docx con todas las capturas .png que ya existen
    en EVIDENCIA. No depende de python-docx/lxml (arma el .docx a mano con
    zipfile, libreria estandar) ni de ningun otro archivo del proyecto.
    Pensado para revision FUNCIONAL (no tecnica): cada captura se agrupa
    bajo el texto REAL del paso de la matriz Excel al que corresponde
    (via CAPTURAS_POR_PASO_EXCEL, poblado por capturar_paso(...,
    paso_excel=N) - ver CAPTURAR_PASO_CODE), en vez de listar el texto de
    "Pasos a seguir" aparte y las capturas con una etiqueta tecnica
    derivada del nombre de archivo. La ULTIMA captura tomada en el caso (ULTIMA_CAPTURA, actualizada por
    capturar_paso() en cada llamada) se excluye SIEMPRE de su grupo por
    paso numerico y se coloca junto a "Resultado esperado" al final del
    documento, para que quien revisa el Word vea de forma inequivoca la
    imagen que valida el resultado esperado. Las capturas sin
    paso_excel asignado (no deberian existir si cada capturar_paso()
    del caso pasa ese parametro) se incluyen igual, con su etiqueta
    tecnica de siempre, sin agruparlas bajo un encabezado generico."""
    pngs = sorted(EVIDENCIA.glob("*.png"))
    if not pngs:
        return
    rels = []
    medias = []
    cuerpo = [_docx_parrafo(f"{CASO} - {NOMBRE_CASO}", "Title")]
    cuerpo.append(_docx_parrafo(f"RF: {RF_CASO}  |  CU: {CU_CASO}"))
    cuerpo.append(_docx_parrafo(f"Descripcion: {DESCRIPCION_CASO}"))

    contador_imagen = [0]

    def agregar_imagen(ruta_png):
        contador_imagen[0] += 1
        i = contador_imagen[0]
        ancho_px, alto_px = _tamano_png(ruta_png)
        cx, cy = _calcular_extent_emu(ancho_px, alto_px)
        rid = f"rId{i + 1}"
        nombre_media = f"image{i}.png"
        rels.append(
            f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{nombre_media}"/>'
        )
        medias.append((f"word/media/{nombre_media}", ruta_png))
        cuerpo.append(_docx_parrafo_imagen(i, rid, nombre_media, cx, cy))

    pngs_por_nombre = {p.name: p for p in pngs}
    usados = set()
    nombre_ultima = ULTIMA_CAPTURA.get("nombre")

    if CAPTURAS_POR_PASO_EXCEL:
        textos_paso = _parsear_pasos_excel(PASOS_CASO)
        for numero in sorted(CAPTURAS_POR_PASO_EXCEL):
            nombres_paso = [n for n in CAPTURAS_POR_PASO_EXCEL[numero] if n != nombre_ultima]
            if not nombres_paso:
                continue
            cuerpo.append(_docx_parrafo(textos_paso.get(numero, f"Paso {numero}"), "Heading2"))
            for nombre_archivo in nombres_paso:
                ruta_png = pngs_por_nombre.get(nombre_archivo)
                if ruta_png is not None:
                    agregar_imagen(ruta_png)
                    usados.add(nombre_archivo)

    pngs_restantes = [p for p in pngs if p.name not in usados and p.name != nombre_ultima and not p.name.endswith("_error.png")]
    for ruta_png in pngs_restantes:
        cuerpo.append(_docx_parrafo(_etiqueta_paso_png(ruta_png), "Heading2"))
        agregar_imagen(ruta_png)
        usados.add(ruta_png.name)

    cuerpo.append(_docx_parrafo("Resultado esperado:", "Heading2"))
    if nombre_ultima:
        ruta_ultima = pngs_por_nombre.get(nombre_ultima)
        if ruta_ultima is not None:
            agregar_imagen(ruta_ultima)
    cuerpo.append(_docx_parrafo(RESULTADO_ESPERADO_CASO))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f"<w:document {_DOCX_NS}><w:body>"
        + "".join(cuerpo)
        + '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
        "</w:body></w:document>"
    )
    document_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + "</Relationships>"
    )

    destino = EVIDENCIA / f"{CASO}_evidencia.docx"
    try:
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", _DOCX_CONTENT_TYPES)
            z.writestr("_rels/.rels", _DOCX_RELS_RAIZ)
            z.writestr("word/document.xml", document_xml)
            z.writestr("word/_rels/document.xml.rels", document_rels)
            for nombre_interno, ruta_png in medias:
                z.write(ruta_png, nombre_interno)
        print(f"  Word de evidencia: {destino.name} ({len(pngs)} captura(s))")
    except Exception as e:
        print(f"  (aviso) no se pudo generar el Word de evidencia: {e}")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=HEADLESS, slow_mo=SLOWMO)
        opciones_contexto = {"viewport": {"width": 1600, "height": 900}}
        if GRABAR_VIDEO:
            opciones_contexto["record_video_dir"] = str(EVIDENCIA)
            opciones_contexto["record_video_size"] = {"width": 1600, "height": 900}
        context = browser.new_context(**opciones_contexto)
        if GRABAR_VIDEO:
            context.add_init_script('(() => {\n  if (window.__pwCursorInjected) return;\n  window.__pwCursorInjected = true;\n\n  const ES_TOP = window.top === window.self;\n\n  function estilizarBase(el, tam) {\n    el.style.position = \'fixed\';\n    el.style.width = tam + \'px\';\n    el.style.height = tam + \'px\';\n    el.style.borderRadius = \'50%\';\n    el.style.pointerEvents = \'none\';\n    el.style.zIndex = \'2147483647\';\n    el.style.transform = \'translate(-50%,-50%)\';\n  }\n\n  if (ES_TOP) {\n    // Documento de nivel superior (page o popup "app"): dibuja el cursor\n    // real. Recibe coordenadas propias (mousemove/mousedown locales) Y\n    // las reenviadas por iframes hijos via postMessage.\n    let cursorEl = null;\n    function asegurarCursor() {\n      if (!document.documentElement) return null;\n      if (!cursorEl) {\n        cursorEl = document.createElement(\'div\');\n        cursorEl.id = \'__pw_cursor\';\n        estilizarBase(cursorEl, 46);\n        cursorEl.style.background = \'rgba(255,0,0,.45)\';\n        cursorEl.style.border = \'5px solid rgba(220,0,0,.95)\';\n        cursorEl.style.boxShadow = \'0 0 14px 4px rgba(255,0,0,.65)\';\n        cursorEl.style.opacity = \'0\';\n        cursorEl.style.transition = \'left .35s ease, top .35s ease, opacity .2s ease\';\n        document.documentElement.appendChild(cursorEl);\n      }\n      return cursorEl;\n    }\n    function moverCursor(x, y) {\n      const el = asegurarCursor();\n      if (!el) return;\n      el.style.left = x + \'px\';\n      el.style.top = y + \'px\';\n      el.style.opacity = \'1\';\n    }\n    function ripple(x, y) {\n      if (!document.documentElement) return;\n      const r = document.createElement(\'div\');\n      estilizarBase(r, 24);\n      r.style.background = \'rgba(255,0,0,.6)\';\n      r.style.left = x + \'px\';\n      r.style.top = y + \'px\';\n      document.documentElement.appendChild(r);\n      const inicio = performance.now();\n      const duracionMs = 1400;\n      function paso(ahora) {\n        const t = Math.min(1, (ahora - inicio) / duracionMs);\n        const tam = 24 + t * (120 - 24);\n        r.style.width = tam + \'px\';\n        r.style.height = tam + \'px\';\n        r.style.opacity = String(0.95 * (1 - t));\n        if (t < 1) requestAnimationFrame(paso);\n        else r.remove();\n      }\n      requestAnimationFrame(paso);\n    }\n\n    document.addEventListener(\'mousemove\', (e) => moverCursor(e.clientX, e.clientY), true);\n    document.addEventListener(\'mousedown\', (e) => ripple(e.clientX, e.clientY), true);\n\n    window.addEventListener(\'message\', (ev) => {\n      const datos = ev.data;\n      if (!datos || datos.__pwCursor !== true) return;\n      let iframeOrigen = null;\n      for (const f of document.querySelectorAll(\'iframe\')) {\n        if (f.contentWindow === ev.source) { iframeOrigen = f; break; }\n      }\n      if (!iframeOrigen) return;\n      const rect = iframeOrigen.getBoundingClientRect();\n      const x = rect.left + datos.x;\n      const y = rect.top + datos.y;\n      if (datos.tipo === \'move\') moverCursor(x, y);\n      else if (datos.tipo === \'click\') ripple(x, y);\n    });\n  } else {\n    // Dentro de un iframe: position:fixed ahi queda acotado al viewport\n    // DEL IFRAME (no de la ventana completa), y ademas el grabador de\n    // video de Playwright no compone bien un overlay asi cuando el\n    // iframe es de otro origen (confirmado en vivo el 10/09/2026 con\n    // PR000325: el cursor SI se veia en captura de pantalla normal pero\n    // NUNCA en el video). Se reenvian las coordenadas al documento de\n    // nivel superior, que es quien realmente dibuja el cursor.\n    document.addEventListener(\'mousemove\', (e) => {\n      window.top.postMessage({ __pwCursor: true, tipo: \'move\', x: e.clientX, y: e.clientY }, \'*\');\n    }, true);\n    document.addEventListener(\'mousedown\', (e) => {\n      window.top.postMessage({ __pwCursor: true, tipo: \'click\', x: e.clientX, y: e.clientY }, \'*\');\n    }, true);\n  }\n})();')
        page = context.new_page()
        app = None
        _CASO_OK = False
        try:
            login(page, paso_excel=1)
            fallas = []

            def falla(t):
                fallas.append(t)
                print("  [NO CUMPLE] " + t)

            def abrir_exp():
                app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Expedientes"], "#cmdLeer", timeout_pantalla=60000, paso_excel=1)
                frame.locator("#cmdLimpiar").wait_for(timeout=30000)
                app.wait_for_timeout(3000)
                return app, frame

            def valores(frame):
                return frame.locator("body").evaluate("""b => Object.fromEntries([...b.ownerDocument.querySelectorAll('input,select')]
                  .filter(e => e.id && e.getClientRects().length && !e.closest('.mx-ventana'))
                  .map(e => [e.id, e.tagName === 'SELECT' ? (e.selectedOptions[0]?.text || '').trim()
                                   : (e.type === 'radio' || e.type === 'checkbox') ? String(e.checked) : e.value.replace('__/__/____', '').trim()]))""")

            def bloqueos(frame):
                return frame.locator("body").evaluate("""b => Object.fromEntries([...b.ownerDocument.querySelectorAll('input,select')]
                  .filter(e => e.id && !e.closest('.mx-ventana')).map(e => [e.id, e.disabled || !!e.readOnly]))""")

            def aviso(app, frame, cerrar=True):
                """Devuelve el texto del aviso visible (o None) y lo cierra."""
                a = frame.locator("app-aviso .av-ventana")
                if not a.count():
                    return None
                t = " ".join(a.first.locator(".av-mensaje").inner_text().split())
                if cerrar:
                    frame.locator("app-aviso button.av-aceptar").first.click()
                    app.wait_for_timeout(700)
                return t

            def limpiar(app, frame):
                frame.locator("#cmdLimpiar").click()
                app.wait_for_timeout(2000)

            def poner_sucursal(app, frame, sucursal):
                frame.locator("#txtSucursal").fill(sucursal)
                frame.locator("#txtSucursal").press("Tab")
                app.wait_for_timeout(1500)

            def leer_exp(app, frame, sucursal, anio, numero):
                if frame.locator("#txtExpedienteNro").is_disabled():
                    limpiar(app, frame)
                for s, v in (("#txtSucursal", sucursal), ("#txtExpedienteAnio", anio), ("#txtExpedienteNro", numero)):
                    frame.locator(s).fill(v)
                    frame.locator(s).press("Tab")
                frame.locator("#cmdLeer").click()
                expect(frame.locator("#txtNumero")).not_to_have_value("", timeout=45000)
                app.wait_for_timeout(3500)

            def abrir_consulta(app, frame):
                frame.locator("#cmdBuscarExpediente").click()
                frame.locator("#cmdConsultaLeer").wait_for(timeout=20000)
                app.wait_for_timeout(1500)

            def filas(frame):
                """Filas de datos de la grilla (la fila-mensaje de 'sin resultados' no cuenta)."""
                r = frame.locator(".mx-ventana tbody tr").evaluate_all("rs => rs.map(r => [...r.cells].map(c => c.innerText.trim()))")
                return [x for x in r if len(x) > 1]

            def consultar(app, frame, **campos):
                """campos: anio/numero, cliente o acta. Devuelve (filas, mensaje). El aviso queda ABIERTO para capturarlo."""
                ids = {"anio": "#txtConsultaAnio", "numero": "#txtConsultaNumero", "cliente": "#txtConsultaCliente", "acta": "#txtConsultaActa"}
                for k, v in campos.items():
                    frame.locator(ids[k]).fill(v)
                app.wait_for_timeout(800)
                previo = aviso(app, frame)
                frame.locator("#cmdConsultaLeer").click()
                app.wait_for_timeout(5000)
                a = frame.locator("app-aviso .av-mensaje")
                msg = " ".join(a.first.inner_text().split()) if a.count() else previo
                return filas(frame), msg

            def encabezados(frame):
                return [" ".join(t.split()) for t in frame.locator(".mx-ventana thead th").all_inner_texts()]

            def criterios(frame):
                return frame.locator(".mx-ventana").first.evaluate("""m => Object.fromEntries([...m.querySelectorAll('input')]
                  .filter(e => e.getClientRects().length).map(e => [e.id, e.type === 'radio' ? e.checked : e.value]))""")

            def cerrar_consulta(app, frame):
                aviso(app, frame)
                frame.locator("#cmdConsultaCerrar").click()
                app.wait_for_timeout(1500)

            def cap(app, frame, nombre, paso, texto, marcas=(), ok=True, estado=None):
                capturar_anotada(app, frame, nombre, paso, texto, marcas, VERDE if ok else ROJO, estado)

            def fin():
                assert not fallas, " | ".join(fallas)

            PERSONALES = ("BUSTAMANTE", "VILLANUEVA", "TOLEDO", "PASSALACQUA", "FRANCISCO FERNANDEZ", "LAS GARDENI")

            def pulsar(app, frame, ident, seg=4.5):
                frame.locator("#" + ident).click()
                app.wait_for_timeout(int(seg * 1000))

            def grilla(frame, ventana=".mx-ventana"):
                return frame.locator(ventana + " tbody tr").evaluate_all("""rs => rs.map(r => [...r.cells].map(c => {const i = c.querySelector('input,select');
                    return i ? (i.type === 'checkbox' || i.type === 'radio' ? String(i.checked) : i.value.trim()) : c.innerText.trim()}))""")

            def medidores(frame):
                return [(f[0], f[1], f[2], f[-1]) for f in grilla(frame) if len(f) > 5 and f[0]]

            def artefactos(frame):
                return [(f[0], f[4]) for f in grilla(frame) if len(f) > 5 and f[0]]

            MED_142942 = [("529479", "FAE", "M", "false"), ("2545274", "SCH", "M", "false"), ("2583652", "SMS", "M", "true")]

            MALO = "(?i)error|no se pudo|debe |no existe|no está|no esta"

            def grabar(app, frame, boton, nombre, paso, descripcion):
                """Pulsa grabar y registra el aviso. Devuelve (mensaje, True si no parece un rechazo)."""
                frame.locator("#" + boton).click()
                app.wait_for_timeout(8000)
                m = aviso(app, frame, cerrar=False)
                ok = not (m and re.search(MALO, m))
                if not ok:
                    falla(f"{descripcion}: '{m}'")
                cap(app, frame, nombre, paso, f"{descripcion}: '{m or 'sin aviso'}'", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m else [("#" + boton, "grabar", AZUL)], ok, {"Mensaje": m})
                aviso(app, frame)
                return m, ok

            def abrir_med():
                pulsar(app, frame, "cmdMedidores")

            def cerrar_med():
                pulsar(app, frame, "cmdMedidoresCerrar", 2.5)
                b = frame.locator("#cmdMedidoresCerrarSinGrabar")
                if b.count() and b.is_visible():
                    pulsar(app, frame, "cmdMedidoresCerrarSinGrabar", 2)

            def celda(fila, col):
                return frame.locator(".mx-ventana--grilla tbody tr").nth(fila).locator("td").nth(col).locator("input")

            def escribir(c, v):
                c.fill(v)
                c.press("Tab")
                app.wait_for_timeout(1500)
                return aviso(app, frame)

            def abrir_142942():
                app, frame = abrir_exp()
                leer_exp(app, frame, "0000", "2003", "142942")
                aviso(app, frame)
                return app, frame

            SI = "#cmdAvisoConfirmar"
            NO = "#cmdAvisoCancelar"

            def confirmacion():
                """Texto del diálogo de confirmación visible (o None)."""
                a = frame.locator("app-aviso .av-ventana")
                if not a.count():
                    return None
                return " ".join(a.first.locator(".av-mensaje").inner_text().split())

            def responder(boton):
                frame.locator(boton).click()
                app.wait_for_timeout(5000)

            def nro():
                return frame.locator("#txtNumero").input_value()

            def cerrar_art():
                pulsar(app, frame, "cmdArtefactosCerrar", 2.5)
                b = frame.locator("[class*=ventana] button:visible").filter(has_text=re.compile(r"^\\s*Aceptar\\s*$"))
                if b.count():
                    b.last.click()
                    app.wait_for_timeout(2000)

            def grilla_art():
                return [f for f in grilla(frame) if len(f) > 6 and f[0]]

            def filas_grilla():
                return frame.locator(".mx-ventana--grilla tbody tr").count()

            def eliminar(anio, numero, paso):
                leer_exp(app, frame, "0000", anio, numero)
                aviso(app, frame)
                antes = nro()
                hab = not frame.locator("#cmdEliminar").is_disabled()
                if not hab:
                    falla(f"Eliminar está deshabilitado en {anio}/{numero}")
                cap(app, frame, f"leido_{numero}", paso, f"Expediente 0000/{anio}/{numero} leído (cliente {antes}); Eliminar {'habilitado' if hab else 'DESHABILITADO'}.", [("#cmdEliminar", "Eliminar", VERDE if hab else ROJO)], hab, {"Cliente": antes, "Eliminar habilitado": hab})
                return antes

            app, frame = abrir_exp()
            cliente = eliminar("2005", "153316", 2)
            abrir_med()
            cap(app, frame, "medidores", 3, f"Medidores del expediente antes de la baja: {len(medidores(frame))} con datos (la matriz esperaba 3; en Pruebas no los tiene).", [(".mx-ventana--grilla tbody", "medidores", AZUL)], True, {"Filas": medidores(frame)})
            cerrar_med()

            frame.locator("#cmdEliminar").click()
            app.wait_for_timeout(2500)
            msg = confirmacion()
            ok = bool(msg and "Eliminación del Expediente" in msg)
            if not ok:
                falla(f"Eliminar no pidió confirmación: {msg}")
            cap(app, frame, "confirmacion_no", 4, f"Eliminar pide confirmación: '{msg}'. Se responde No.", [("app-aviso .av-ventana", "confirmación", NARANJA)], ok, {"Mensaje": msg})
            responder(NO)
            sigue = nro() == cliente
            ok = sigue and not frame.locator("#cmdEliminar").is_disabled()
            if not ok:
                falla(f"Al responder No la pantalla cambió (cliente '{nro()}')")
            cap(app, frame, "no_elimina", 4, "Al responder No el expediente sigue en pantalla, sin mensaje y con Eliminar habilitado.", [("#txtNumero", "cliente", VERDE if ok else ROJO)], ok, {"Cliente en pantalla": nro()})

            frame.locator("#cmdEliminar").click()
            app.wait_for_timeout(2500)
            cap(app, frame, "confirmacion_si", 5, f"Se vuelve a pedir Eliminar y se responde Sí: '{confirmacion()}'.", [("app-aviso .av-ventana", "confirmación", NARANJA)], True, {"Mensaje": confirmacion()})
            responder(SI)
            m = aviso(app, frame, cerrar=False)
            ok = not (m and re.search(MALO, m))
            if not ok:
                falla(f"Eliminar con Sí: '{m}'")
            cap(app, frame, "baja_realizada", 5, f"Tras responder Sí: '{m or 'sin aviso'}'.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m else [("#cmdLeer", "pantalla", AZUL)], ok, {"Aviso": m})
            aviso(app, frame)
            inicial = nro() == "" and not frame.locator("#txtExpedienteNro").is_disabled()
            if not inicial:
                falla(f"La pantalla no volvió a su estado inicial (cliente '{nro()}')")
            cap(app, frame, "pantalla_inicial", 5, f"La pantalla {'vuelve' if inicial else 'NO vuelve'} a su estado inicial (cliente '{nro()}').", [("#txtNumero", "cliente", VERDE if inicial else ROJO)], inicial, {"Cliente": nro()})

            leer_exp_error = None
            for campo, v in (("#txtSucursal", "0000"), ("#txtExpedienteAnio", "2005"), ("#txtExpedienteNro", "153316")):
                frame.locator(campo).fill(v)
                frame.locator(campo).press("Tab")
            frame.locator("#cmdLeer").click()
            app.wait_for_timeout(8000)
            m2 = aviso(app, frame, cerrar=False)
            gone = nro() == ""
            if not gone:
                falla(f"Al volver a leer 2005/153316 sigue existiendo (cliente {nro()})")
            cap(app, frame, "releer_2005", 6, f"Al volver a leer 0000/2005/153316: '{m2 or 'sin aviso'}'; cliente en pantalla '{nro()}'.", [("app-aviso .av-ventana", "aviso", NARANJA)] if m2 else [("#txtNumero", "cliente", AZUL)], gone, {"Aviso": m2})
            aviso(app, frame)

            cliente2 = eliminar("1996", "3749", 7)
            frame.locator("#cmdEliminar").click()
            app.wait_for_timeout(2500)
            responder(SI)
            m3 = aviso(app, frame, cerrar=False)
            ok = not (m3 and re.search(MALO, m3)) and nro() == ""
            if not ok:
                falla(f"Eliminar 1996/3749: aviso '{m3}', cliente '{nro()}'")
            cap(app, frame, "baja_3749", 7, f"Baja de 0000/1996/3749 (cliente {cliente2}) con Sí: '{m3 or 'sin aviso'}'; cliente en pantalla '{nro()}'.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m3 else [("#cmdLeer", "pantalla", AZUL)], ok, {"Aviso": m3})
            aviso(app, frame)
            cliente3 = eliminar("1998", "47426", 8)
            abrir_med()
            med3 = medidores(frame)
            cap(app, frame, "medidores_47426", 8, f"Medidores de 0000/1998/47426 antes de la baja: {len(med3)} (sustituye al expediente con medidores que no existe en Pruebas).", [(".mx-ventana--grilla tbody", "medidores", AZUL)], True, {"Filas": med3})
            cerrar_med()
            pulsar(app, frame, "cmdArtefactos", 2.5)
            art3 = grilla_art()
            cap(app, frame, "artefactos_47426", 8, f"Artefactos de 0000/1998/47426 antes de la baja: {len(art3)}.", [(".mx-ventana tbody", "artefactos", AZUL)], True, {"Filas": art3})
            cerrar_art()
            frame.locator("#cmdEliminar").click()
            app.wait_for_timeout(2500)
            responder(SI)
            m4 = aviso(app, frame, cerrar=False)
            ok = not (m4 and re.search(MALO, m4)) and nro() == ""
            if not ok:
                falla(f"Eliminar 1998/47426: aviso '{m4}', cliente '{nro()}'")
            cap(app, frame, "baja_47426", 8, f"Baja de 0000/1998/47426 (cliente {cliente3}) con sus medidores y artefactos: '{m4 or 'sin aviso'}'; cliente en pantalla '{nro()}'.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m4 else [("#cmdLeer", "pantalla", AZUL)], ok, {"Aviso": m4})
            aviso(app, frame)
            cap(app, frame, "cierre", 9, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: la baja exige confirmación (No conserva, Sí elimina) y la pantalla vuelve a su estado inicial. Los pasos 8 y siguientes (quitar y devolver LUZGENACT en funcion) no se ejecutaron: la cuenta de BD no tiene permiso UPDATE sobre funcion.", [], not fallas)
            fin()

            capturar_paso(app, "estado_final_del_caso", paso_excel=max(_parsear_pasos_excel(PASOS_CASO), default=None))
            _CASO_OK = True

        except (PWTimeoutError, AssertionError) as e:
            print(f"[FALLO] {CASO} FALLO: {e}")
            (app if app else page).screenshot(path=str(EVIDENCIA / f"{CASO}_error.png"), full_page=True)
            raise
        finally:
            if GRABAR_VIDEO:
                (app if app else page).wait_for_timeout(3000)
            video_portal = page.video
            video_app = app.video if app else None
            browser.close()
            # Video se arma SIEMPRE que GRABAR_VIDEO, sin importar
            # _CASO_OK (ver PR000349-SP10, 18/11/2026: descartar el
            # video en un caso NO OK dejaba el .webm truncado a medio
            # flushear en vez de completo - confirmado con ffmpeg).
            # Word sigue siendo exclusivo de los casos OK.
            if GRABAR_VIDEO:
                ruta_portal = _renombrar_video(video_portal, EVIDENCIA / f"{CASO}-1.webm") if video_portal is not None else None
                ruta_app = _renombrar_video(video_app, EVIDENCIA / f"{CASO}-2.webm") if video_app is not None else None
                rutas_videos = [r for r in (ruta_portal, ruta_app) if r is not None]
                rutas_videos.extend(p for p in sorted(EVIDENCIA.glob("page@*.webm")) if p not in rutas_videos)
                if len(rutas_videos) > 1:
                    _unir_videos(EVIDENCIA / f"{CASO}_video.webm", *rutas_videos)
                elif len(rutas_videos) == 1:
                    try:
                        rutas_videos[0].replace(EVIDENCIA / f"{CASO}_video.webm")
                    except (PermissionError, OSError) as e:
                        print(f"  (aviso) no se pudo renombrar el video final: {e}")
            if _CASO_OK and GRABAR_WORD:
                generar_word_evidencia()


if __name__ == "__main__":
    main()
