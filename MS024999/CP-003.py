"""
CP-003 - Cliente en facturación con la lectura confirmada

RF: RF-02  |  CU: CU-01
Descripcion: Verificar que, con un cliente en facturación, la agenda de facturación de su sector en estado E y la lectura del período en estado CA, CR1, CR2, R o CF, la web permita finalizar la orden MANSER, registre la finalización como pendiente con origen WEB y muestre el mensaje “El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar.” Trazabilidad: CU-01, RN-02, RN-03, CA-04. Datos usados en esta corrida: Ordenes 4125230 (CA), 4127227 (CR1) y 4127228 (CF) en lugar de 4128459, 4127194 y 3984374. La ejecucion 1 usa una orden ya registrada (no se crea con Nueva Orden). La lectura CR1 y CF se prepara por BD y luego se revierte.
Precondiciones: *Cliente en facturación (estado de facturación distinto de "0").
*Agenda de facturación del sector del cliente en estado E.
*Lectura del período en estado CA, CR1, CR2, R o CF.
*Debe asignarse el rol funcional: MANSER.0000
*Orden MANSER en estado Requerimiento, registrada con la acción CAMBIO del medidor actual.
Datos: Ordenes 4125230 (CA), 4127227 (CR1) y 4127228 (CF) en lugar de 4128459, 4127194 y 3984374. La ejecucion 1 usa una orden ya registrada (no se crea con Nueva Orden). La lectura CR1 y CF se prepara por BD y luego se revierte. (datos de la matriz: Ejecución 1 (lectura CA):
- Cliente: 1940459, sector 16, estado de facturación S.
- Agenda de facturación: sector 16, fecha de proceso 24/07/2026, estado E.
- Lectura del período 2026/07: estado CA (confirmada).
- Medidor actual: 6990714 HXG. Medidor a instalar: 235819 HXG.
- Orden MANSER creada para la prueba: 4128459.
- Usuario: EMPGHUS7.

Ejecución 2 (lectura CR1):
- Orden MANSER: 4127194 (Requerimiento).
- Cliente: 2051597, sector 1, estado de facturación S.
- Agenda de facturación: sector 1, fecha de proceso 03/10/2026, estado E.
- Lectura del período 2026/10: estado CR1 (confirmada).
- Medidor actual: 3191126 HXG.
- Usuario: EMPGHUS7.

Ejecución 3 (lectura CF):
- Orden MANSER: 3984374 (Requerimiento).
- Cliente: 2052908, sector 1, estado de facturación S.
- Agenda de facturación: sector 1, fecha de proceso 03/10/2026, estado E.
- Lectura del período 2026/10: estado CF (confirmada).
- Medidor actual: 7041773 HXG.
- Usuario: EMPGHUS7.)
Resultado esperado: La web permite finalizar la orden, muestra el mensaje “El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar.” y cierra la ventana de la orden. La finalización queda registrada en MM_CARGA_FINALIZA con origen WEB y estado pendiente, y la orden se mantiene en Requerimiento hasta que la tarea programada de finalización de MANSER pendientes la complete. Al intentar finalizarla de nuevo, la web no lo permite y muestra el mensaje "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación."; no se registra otra finalización pendiente.

Pasos a seguir:
Ejecución 1 (lectura CA):
1. Validar en la base de datos las precondiciones: cliente en facturación, agenda de facturación del sector en estado E, lectura del período confirmada, medidor actual instalado y rol funcional MANSER.0000 del usuario.
2. Ingresar a Plataforma Web > Administrador De Solicitudes > Nueva Orden > Manser, ingresar el cliente 1924702 y hacer clic en Leer.
3. Registrar la orden con la acción CAMBIO del medidor actual y el tipo de trabajo Cambio Medidor por Antigüedad.
4. Verificar en la base de datos que la orden 4125230 se generó en estado Requerimiento.
5. Buscar la orden 4125230 en Búsqueda de Órdenes y abrirla con Ver Orden.
6. Ingresar los datos de la finalización (lectura de retiro, medidor a instalar 235819 HXG y fecha de instalación) y hacer clic en Finalizar.
7. Validar el mensaje mostrado y que, al aceptarlo, la web cierra la ventana de la orden.
8. Verificar en la base de datos el registro en MM_CARGA_FINALIZA.
9. Volver a abrir la orden 4125230 e intentar finalizarla de nuevo: validar que la web no lo permite y muestra el mensaje "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación.", y verificar en la base de datos que se mantiene un solo registro en MM_CARGA_FINALIZA y que la orden sigue en Requerimiento.

Ejecución 2 (lectura CR1):
1. Validar en la base de datos las precondiciones: cliente en facturación, agenda de facturación del sector en estado E, lectura del período confirmada (estado CR1), orden en Requerimiento y medidor actual instalado.
2. Buscar la orden 4127227 en Búsqueda de Órdenes y abrirla con Ver Orden.
3. Ingresar los datos de la finalización (lectura de retiro, medidor a instalar y fecha de instalación) y hacer clic en Finalizar.
4. Validar el mensaje mostrado y que, al aceptarlo, la web cierra la ventana de la orden.
5. Verificar en la base de datos el registro en MM_CARGA_FINALIZA y que la orden se mantiene en Requerimiento.

Ejecución 3 (lectura CF):
1. Validar en la base de datos las precondiciones: cliente en facturación, agenda de facturación del sector en estado E, lectura del período confirmada (estado CF), orden en Requerimiento y medidor actual instalado.
2. Buscar la orden 4127228 en Búsqueda de Órdenes y abrirla con Ver Orden.
3. Ingresar los datos de la finalización (lectura de retiro, medidor a instalar y fecha de instalación) y hacer clic en Finalizar.
4. Validar el mensaje mostrado y que, al aceptarlo, la web cierra la ventana de la orden.
5. Verificar en la base de datos el registro en MM_CARGA_FINALIZA y que la orden se mantiene en Requerimiento.
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar MS024999_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("MS024999_HEADLESS", "1") == "1"

# Con MS024999_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("MS024999_VIDEO", "0") == "1"

# Con MS024999_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("MS024999_WORD", "1") == "1"

# Con MS024999_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# MS024999_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("MS024999_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con MS024999_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("MS024999_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP-003"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Cliente en facturación con la lectura confirmada'
RF_CASO = 'RF-02'
CU_CASO = 'CU-01'
DESCRIPCION_CASO = 'Verificar que, con un cliente en facturación, la agenda de facturación de su sector en estado E y la lectura del período en estado CA, CR1, CR2, R o CF, la web permita finalizar la orden MANSER, registre la finalización como pendiente con origen WEB y muestre el mensaje “El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar.” Trazabilidad: CU-01, RN-02, RN-03, CA-04. Datos usados en esta corrida: Ordenes 4125230 (CA), 4127227 (CR1) y 4127228 (CF) en lugar de 4128459, 4127194 y 3984374. La ejecucion 1 usa una orden ya registrada (no se crea con Nueva Orden). La lectura CR1 y CF se prepara por BD y luego se revierte.'
RESULTADO_ESPERADO_CASO = 'La web permite finalizar la orden, muestra el mensaje “El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar.” y cierra la ventana de la orden. La finalización queda registrada en MM_CARGA_FINALIZA con origen WEB y estado pendiente, y la orden se mantiene en Requerimiento hasta que la tarea programada de finalización de MANSER pendientes la complete. Al intentar finalizarla de nuevo, la web no lo permite y muestra el mensaje "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación."; no se registra otra finalización pendiente.'
PASOS_CASO = 'Ejecución 1 (lectura CA):\n1. Validar en la base de datos las precondiciones: cliente en facturación, agenda de facturación del sector en estado E, lectura del período confirmada, medidor actual instalado y rol funcional MANSER.0000 del usuario.\n2. Ingresar a Plataforma Web > Administrador De Solicitudes > Nueva Orden > Manser, ingresar el cliente 1924702 y hacer clic en Leer.\n3. Registrar la orden con la acción CAMBIO del medidor actual y el tipo de trabajo Cambio Medidor por Antigüedad.\n4. Verificar en la base de datos que la orden 4125230 se generó en estado Requerimiento.\n5. Buscar la orden 4125230 en Búsqueda de Órdenes y abrirla con Ver Orden.\n6. Ingresar los datos de la finalización (lectura de retiro, medidor a instalar 235819 HXG y fecha de instalación) y hacer clic en Finalizar.\n7. Validar el mensaje mostrado y que, al aceptarlo, la web cierra la ventana de la orden.\n8. Verificar en la base de datos el registro en MM_CARGA_FINALIZA.\n9. Volver a abrir la orden 4125230 e intentar finalizarla de nuevo: validar que la web no lo permite y muestra el mensaje "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación.", y verificar en la base de datos que se mantiene un solo registro en MM_CARGA_FINALIZA y que la orden sigue en Requerimiento.\n\nEjecución 2 (lectura CR1):\n1. Validar en la base de datos las precondiciones: cliente en facturación, agenda de facturación del sector en estado E, lectura del período confirmada (estado CR1), orden en Requerimiento y medidor actual instalado.\n2. Buscar la orden 4127227 en Búsqueda de Órdenes y abrirla con Ver Orden.\n3. Ingresar los datos de la finalización (lectura de retiro, medidor a instalar y fecha de instalación) y hacer clic en Finalizar.\n4. Validar el mensaje mostrado y que, al aceptarlo, la web cierra la ventana de la orden.\n5. Verificar en la base de datos el registro en MM_CARGA_FINALIZA y que la orden se mantiene en Requerimiento.\n\nEjecución 3 (lectura CF):\n1. Validar en la base de datos las precondiciones: cliente en facturación, agenda de facturación del sector en estado E, lectura del período confirmada (estado CF), orden en Requerimiento y medidor actual instalado.\n2. Buscar la orden 4127228 en Búsqueda de Órdenes y abrirla con Ver Orden.\n3. Ingresar los datos de la finalización (lectura de retiro, medidor a instalar y fecha de instalación) y hacer clic en Finalizar.\n4. Validar el mensaje mostrado y que, al aceptarlo, la web cierra la ventana de la orden.\n5. Verificar en la base de datos el registro en MM_CARGA_FINALIZA y que la orden se mantiene en Requerimiento.'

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
_JS_MARCAR = """(el, [texto, color]) => { const d = el.ownerDocument, r = el.getBoundingClientRect();
  const b = d.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'4px solid '+color, borderRadius:'6px', zIndex:2147483646, pointerEvents:'none', boxSizing:'border-box'});
  d.body.appendChild(b);
  if (!texto) return;
  const l = d.createElement('div'); l.className = '__qa_marca'; l.innerText = texto;
  Object.assign(l.style, {position:'fixed', top:Math.max(4, r.top-34)+'px', left:Math.max(4, Math.min(r.left, d.documentElement.clientWidth-340))+'px',
    maxWidth:'330px', background:color, color:'#fff', font:'bold 14px Segoe UI, Arial', padding:'5px 9px', borderRadius:'6px',
    zIndex:2147483647, pointerEvents:'none'});
  d.body.appendChild(l); }"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'8px', right:'8px', bottom:'10px', background:c, color:'#fff',
    font:'bold 16px Segoe UI, Arial', padding:'10px 16px', borderRadius:'8px', zIndex:2147483647, textAlign:'center'});
  document.body.appendChild(d); }"""


def capturar_anotada(app, frame, nombre, paso_excel, texto, marcas=(), color=VERDE):
    """Marca en vivo [(selector, etiqueta, color)] dentro del iframe, agrega la franja y captura.
    La anotacion nunca rompe el caso (si un elemento no existe, solo avisa)."""
    for selector, etiqueta, col in marcas:
        try:
            el = frame.locator(selector).first
            el.scroll_into_view_if_needed(timeout=3000)
            el.element_handle(timeout=3000).evaluate(_JS_MARCAR, [etiqueta, col])
        except Exception as e:
            print(f"  (aviso) no se pudo marcar {selector}: {str(e)[:80]}")
    try:
        app.evaluate(_JS_FRANJA, [texto, color])
    except Exception as e:
        print(f"  (aviso) sin franja: {str(e)[:80]}")
    capturar_paso(app, nombre, paso_excel=paso_excel)
    try:
        app.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
        frame.locator("body").evaluate("e => e.ownerDocument.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
    except Exception as e:
        print(f"  (aviso) no se pudieron limpiar las marcas: {str(e)[:80]}")


def lectura_de_retiro(frame):
    return str(int(float(frame.locator("#txtMAActUltimaLectura").input_value())) + 6)


def texto_pantalla(frame):
    return " ".join(frame.locator("body").inner_text().split())


def marcas_datos():
    return [("#txtMAActLecturaRetiro:visible", "Lectura de retiro", AZUL),
            ("#txtMIActNumero:visible", "Medidor a instalar", AZUL),
            ("#fechaInstalacionMedidor:visible", "Fecha de instalacion", AZUL)]


AVISO = [(".alertify .ajs-dialog:visible", "", VERDE)]
VALIDACION = [("#Error1:visible", "Mensaje mostrado", VERDE)]

#
# Modulo: Administrador de Solicitudes (MVC clasica) - Mantenimiento de Servicio (MANSER)
# Descubierto/validado en vivo en MS024999 (20/11/2026).
#
# OJO: NO confundir con adsoltra.py (Administrador De Solicitudes De Trabajo, Angular, solo EXTRAC/SEGEN,
# sin MANSER). Esta es otra aplicacion, de menu distinto:
#     Aplicaciones > Comercial > Incorporacion Y Modificacion De Clientes > Gestion De Datos De Clientes
#     > Administrador De Solicitudes          (abre POPUP con iframe #aplicacion)
# Titulo interno: "Administrador de Solicitudes de Trabajo" (igual que la Angular).
#
# FICHA TECNICA (confirmada con DCABA_DW / rol DACD, que tiene MANSER.0000 en `funcion`):
# - Menu interno: Busqueda de Ordenes | Nueva Orden | Listado de Ordenes | Anulacion Masiva de Ordenes |
#   Descarga Masiva de Documentos | Reportes | Exportar Excel | Salir.
# - "Busqueda de Ordenes" abre el modal "Busqueda - Todas las ordenes": #cmbEstadoOrdendes, #numeroOrden,
#   #cmbTipoOrdendes (.: Todos :. / EXTRAC / MANSER / SEGEN), #numeroCliente, #cmbTema, #txtrolCreador,
#   #txtrolActual, fechas, boton #btnBuscar. Encuentra ordenes MANSER por numero SIN filtrar por rol de sesion.
# - Fila de resultado: acciones por `title`: 'Ver Orden' (onclick mostrarVistaConsultaManser(orden,cliente)),
#   'Ver Historial', 'Reasignar Orden'.
# - 'Ver Orden' abre en la MISMA pagina "Mantenimiento de Servicio - Orden : N" con botones #btnImprimir,
#   #btnLeerManser, #btnEnviar (Devolver), #btnFinalizar, #btnAnular, #btnCerrar, #btnViajeIndebido,
#   #btnListarArchivosFin/#btnListarArchivosDev, #btnDetalleManser. GOTCHA: esos IDs estan DUPLICADOS (hay
#   una copia oculta): usar la visible (`_visible(frame, "#btnFinalizar")`), nunca el locator a secas.
# - Estado de la orden vs botones: FI / AN -> Finalizar, Devolver y Anular deshabilitados; DV -> Finalizar
#   deshabilitado (Devolver/Anular habilitados); RQ -> Finalizar, Devolver, Anular habilitados.
# - Roles: rol_actual de la orden MANSER.<sucursal> (1000, 3200, 5200...); la cuenta necesita MANSER.0000.
# - Backend: acl_orden (tipo_orden='MANSER', estado RQ/FI/DV/AN), mm_carga_finaliza (pendientes de
#   finalizacion; prog_finaliza='WEB', estado '0' pendiente), agenda1 (estado de agenda por sector/fecha_proceso),
#   sp_simula_ord.estado_lectura (estado de lectura del periodo: A, CA, CR1, CF, R1N...), cliente.estado_facturacion.
# - No ejecutado todavia dentro de un CPxxx (solo exploracion): al escribir los casos, validar los helpers.
#


RUTA_MENU = ["Comercial", "Incorporacion Y Modificacion De Clientes", "Gestion De Datos De Clientes", "Administrador De Solicitudes"]
# El menu real tiene tildes: "Incorporación Y Modificación De Clientes", "Gestión De Datos De Clientes".
RUTA_MENU_REAL = ["Comercial", "Incorporación Y Modificación De Clientes", "Gestión De Datos De Clientes", "Administrador De Solicitudes"]


def _visible(frame, selector):
    """Primer elemento VISIBLE de un selector con IDs duplicados (ver GOTCHA de la ficha)."""
    for el in frame.locator(selector).all():
        if el.is_visible():
            return el
    raise AssertionError(f"No hay ningun {selector} visible")


def abrir_administrador_solicitudes(page, paso_excel=None):
    """Devuelve (app, frame). Selector de pantalla lista: el listado de ordenes."""
    return abrir_aplicacion(page, RUTA_MENU_REAL, "text=Descarga Masiva de Documentos", paso_excel=paso_excel)  # noqa: F821 (core)


def buscar_orden(app, frame, numero_orden):
    """Abre 'Busqueda de Ordenes', busca por numero y deja la fila visible. Devuelve la fila."""
    frame.get_by_text("Búsqueda de Órdenes", exact=False).first.click()
    app.wait_for_timeout(1500)
    frame.locator("#numeroOrden").fill(str(numero_orden))
    frame.locator("#btnBuscar").click()
    app.wait_for_timeout(3000)
    fila = frame.locator("table tbody tr", has_text=str(numero_orden)).first
    assert fila.count() and fila.is_visible(), f"No aparece la orden {numero_orden} en el resultado"
    return fila


def ver_orden(app, frame, numero_orden):
    """Busca la orden y la abre con 'Ver Orden' (ventana Mantenimiento de Servicio)."""
    fila = buscar_orden(app, frame, numero_orden)
    fila.locator("[title='Ver Orden']").first.click()
    app.wait_for_timeout(4500)
    assert "Mantenimiento de Servicio" in frame.locator("body").inner_text(), "No abrio la ventana Mantenimiento de Servicio"


def estado_botones_orden(frame):
    """{'Finalizar': habilitado, 'Devolver': ..., 'Anular': ...} de la orden abierta."""
    return {n: _visible(frame, i).is_enabled() for n, i in (("Finalizar", "#btnFinalizar"), ("Devolver", "#btnEnviar"), ("Anular", "#btnAnular"))}


def elegir_medidor_a_instalar(app, frame, numero, marca="HXG"):
    """Medidor a instalar (fila 'Activa'): abre el buscador '...' (BUSCAR MEDIDOR), filtra por marca y
    numero y pulsa el boton verde 'Seleccionar' (#btnSeleccionarMedidor) de la fila. Alternativa
    equivalente: escribir marca/numero directo en #txtMIActMarca/#txtMIActNumero (autocompleta
    factor/enteros/decimales). Medidores HXG sin usar al 20/11/2026: 264617, 264619, 264620."""
    _visible(frame, "#btnBuscarMedidorFP").click()
    app.wait_for_timeout(2500)
    frame.locator("#txtConsMarca").fill(marca)
    frame.locator("#txtConsNumero").fill(str(numero))
    frame.locator("#btnConsMedidorclass").click()
    app.wait_for_timeout(4000)
    fila = frame.locator("table tbody tr", has_text=str(numero)).first
    fila.locator("#btnSeleccionarMedidor").click()
    app.wait_for_timeout(2500)
    assert frame.locator("#txtMIActNumero").input_value() == str(numero), "No se cargo el medidor a instalar"


def datos_finalizacion(app, frame, lectura_retiro, fecha_instalacion):
    """Lectura de retiro (medidor actual, accion CAMBIO) y fecha de instalacion (formato AAAA-MM-DD)."""
    frame.locator("#txtMAActLecturaRetiro").fill(str(lectura_retiro))
    frame.locator("#fechaInstalacionMedidor").fill(fecha_instalacion)
    app.wait_for_timeout(800)


def finalizar_y_leer_mensaje(app, frame, timeout_s=15):
    """Pulsa Finalizar y devuelve el texto de la pestana 'Validacion Usuario' (#Error1) de la 'Ventana de
    Validacion' si aparece (mensajes de rechazo), o None. NO cierra la ventana (capturar antes)."""
    _visible(frame, "#btnFinalizar").click()
    for _ in range(timeout_s * 2):
        for m in frame.locator(".modal, [role=dialog]").all():
            if m.is_visible() and m.locator("#Error1").count():
                return " ".join((m.locator("#Error1").text_content() or "").split())
        app.wait_for_timeout(500)
    return None


def cerrar_ventana_validacion(app, frame):
    for m in frame.locator(".modal, [role=dialog]").all():
        if m.is_visible():
            for b in m.locator("button").all():
                if b.inner_text().strip() == "Cerrar":
                    b.click()
                    app.wait_for_timeout(1000)
                    return


def cerrar_orden(app, frame):
    """Cierra la ventana 'Mantenimiento de Servicio' (boton #btnCerrar visible, CerrarManser()) y vuelve a
    la bandeja: sin esto el link 'Busqueda de Ordenes' del menu queda oculto."""
    _visible(frame, "#btnCerrar").click()
    app.wait_for_timeout(1500)


def texto_aviso_visible(app, frame, timeout_s=20):
    """Texto del aviso/modal visible: si es la 'Ventana de Validacion' con pestanas devuelve #Error1
    (mensaje al usuario); si es otro aviso (ej. mensaje de exito) devuelve su texto normalizado."""
    for _ in range(timeout_s * 2):
        for a in frame.locator(".alertify .ajs-dialog").all():
            if a.is_visible():
                t = " ".join((a.text_content() or "").split())
                if t:
                    return t
        for m in frame.locator(".modal, [role=dialog], .bootbox").all():
            if m.is_visible():
                if m.locator("#Error1").count():
                    return " ".join((m.locator("#Error1").text_content() or "").split())
                t = " ".join((m.text_content() or "").split())
                if t:
                    return t
        app.wait_for_timeout(500)
    return None


def cerrar_aviso(app, frame):
    """Cierra el aviso visible pulsando OK / Aceptar / Cerrar (el primero que exista, ignorando la 'x').
    Los avisos de AlertifyJS (.alertify) se cierran con su boton .ajs-ok."""
    for a in frame.locator(".alertify .ajs-button.ajs-ok").all():
        if a.is_visible():
            a.click()
            app.wait_for_timeout(1500)
            return
    for m in frame.locator(".modal, [role=dialog], .bootbox").all():
        if m.is_visible():
            for b in m.locator("button").all():
                if b.is_visible() and b.inner_text().replace("×", "").replace("Close", "").strip() in ("OK", "Aceptar", "Cerrar"):
                    b.click()
                    app.wait_for_timeout(1500)
                    return
    raise AssertionError("No se encontro boton para cerrar el aviso")


def finalizar_con_confirmaciones(app, frame, capturar=None, timeout_s=20):
    """Pulsa Finalizar y devuelve (textos_confirmacion, aviso_final). Si el medidor nuevo tiene otra fase que
    el actual, la pantalla pregunta 'Cambio Fase ... ¿Es conforme?' (Si=.ajs-ok / No=.ajs-cancel, AlertifyJS): se captura (callback `capturar`)
    y se responde Si; luego se lee el aviso final (mensaje de exito o rechazo)."""
    _visible(frame, "#btnFinalizar").click()
    confirmaciones = []
    for _ in range(3):
        aviso = texto_aviso_visible(app, frame, timeout_s=timeout_s)
        if aviso and "Es conforme" in aviso:
            confirmaciones.append(aviso)
            if capturar:
                capturar("confirmacion_cambio_de_fase")
            for a in frame.locator(".alertify .ajs-button.ajs-ok").all():
                if a.is_visible():
                    a.click()
                    break
            app.wait_for_timeout(2500)
            continue
        return confirmaciones, aviso
    return confirmaciones, None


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
            # Ejecucion 1: orden 4125230 (cli 1924702, sector 7, lectura 2026/07 CA real). Ejecuciones 2 y 3: ordenes 4127227
            # (cli 4019661) y 4127228 (cli 4019878), sector 1, con la lectura 2026/10 puesta temporalmente en CR1 y CF por BD
            # fuera del script; luego se revierte y se borran las filas pendientes creadas en mm_carga_finaliza.
            EJECUCIONES = (
                ("CA", 4125230, "264619"),
                ("CR1", 4127227, "264621"),
                ("CF", 4127228, "264617"),
            )
            MSG_OK = "El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar."
            MSG_PENDIENTE = "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación."
            app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
            for n, (lectura, orden, medidor) in enumerate(EJECUCIONES, start=1):
                print(f"  --- Ejecucion {n} (lectura {lectura}) orden {orden} ---")
                ver_orden(app, frame, orden)
                assert "Estado : Requerimiento" in texto_pantalla(frame), f"La orden {orden} no esta en Requerimiento"
                capturar_anotada(app, frame, f"ej{n}_orden_{orden}_abierta", 2,
                    f"Ejecucion {n}: orden {orden} en Requerimiento, cliente en facturacion, lectura {lectura} (confirmada).", color=AZUL)
                elegir_medidor_a_instalar(app, frame, medidor, "HXG")
                lect_retiro = lectura_de_retiro(frame)
                datos_finalizacion(app, frame, lect_retiro, date.today().isoformat())
                capturar_anotada(app, frame, f"ej{n}_datos_de_finalizacion", 3, f"Ejecucion {n}: datos de finalizacion antes de Finalizar.", marcas_datos(), AZUL)
                confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, f"ej{n}_{nombre}", paso_excel=4))
                print(f"  Confirmaciones: {confirmaciones!r}")
                print(f"  Aviso: {aviso!r}")
                ok = aviso is not None and MSG_OK in aviso
                capturar_anotada(app, frame, f"ej{n}_mensaje_de_finalizacion_pendiente", 4,
                    f"Ejecucion {n}: la finalizacion queda registrada como pendiente (RN-03)." if ok else f"Ejecucion {n}: ERROR, mensaje distinto al esperado.",
                    AVISO if ok else VALIDACION, VERDE if ok else ROJO)
                assert ok, f"Mensaje inesperado en la ejecucion {n}: {aviso!r}"
                cerrar_aviso(app, frame)
                app.wait_for_timeout(2000)
                assert "Mantenimiento de Servicio - Orden" not in texto_pantalla(frame), f"La ventana de la orden {orden} no se cerro tras el mensaje"
                capturar_anotada(app, frame, f"ej{n}_ventana_de_la_orden_cerrada", 5, f"Ejecucion {n}: la web cerro la ventana de la orden {orden}.")
                # Reintento: no debe permitir finalizar de nuevo.
                ver_orden(app, frame, orden)
                elegir_medidor_a_instalar(app, frame, medidor, "HXG")
                datos_finalizacion(app, frame, lect_retiro, date.today().isoformat())
                confirmaciones2, aviso2 = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, f"ej{n}_reintento_{nombre}", paso_excel=6))
                print(f"  Aviso reintento: {aviso2!r}")
                ok = aviso2 is not None and MSG_PENDIENTE in aviso2
                capturar_anotada(app, frame, f"ej{n}_reintento_de_finalizacion", 6,
                    f"Ejecucion {n}, reintento: la web no permite finalizar de nuevo." if ok else f"Ejecucion {n}, reintento: ERROR, mensaje distinto al esperado.",
                    VALIDACION, VERDE if ok else ROJO)
                assert ok, f"Mensaje inesperado en el reintento {n}: {aviso2!r}"
                cerrar_aviso(app, frame)
                cerrar_orden(app, frame)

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
