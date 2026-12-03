"""
CP002 - Bloqueo de acceso sin permiso

RF: RF-1  |  CU: CU-07
Descripcion: Verificar que, al presionar cualquiera de los dos puntos de acceso sin contar con el permiso del recurso `SRV.CONSCLIE`, el sistema cierre la pantalla y muestre "Usted no tiene acceso"; y que, con ese permiso (asignado por el rol de Consulta de Clientes), el acceso se conceda sin requerir ninguna configuración adicional de seguridad (RN-02).
Precondiciones: Debe asignarse el rol funcional MAC.CONSULTAS, con sesión activa en la Plataforma LDS (permite llegar a la pantalla y presionar el punto de acceso). Debe probarse con un usuario SIN el permiso del recurso `SRV.CONSCLIE`, y luego con un usuario CON ese permiso.
Datos: Usuario con rol funcional MAC.CONSULTAS pero sin el permiso del recurso SRV.CONSCLIE; usuario con rol funcional MAC.CONSULTAS y con el permiso del recurso SRV.CONSCLIE.
Resultado esperado: Con el usuario sin el permiso SRV.CONSCLIE, al presionar "Ver Reclamo" o el ítem de menú de Atención Integral, el sistema cierra automáticamente la pantalla y muestra "Usted no tiene acceso". Con el usuario que sí tiene el permiso, el acceso se concede de inmediato, sin ninguna configuración adicional de seguridad.

Pasos a seguir:
1. Con el usuario sin permiso SRV.CONSCLIE, presionar "Ver Reclamo" en Últimas Llamadas y verificar el mensaje "Usted no tiene acceso". 2. Repetir desde el ítem de menú de Atención Integral y verificar el mismo mensaje. 3. Repetir ambos accesos con el usuario que sí tiene el permiso SRV.CONSCLIE y verificar que el detalle se muestra sin bloqueos.
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar MS024972-SP3_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("MS024972-SP3_HEADLESS", "1") == "1"

# Con MS024972-SP3_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("MS024972-SP3_VIDEO", "0") == "1"

# Con MS024972-SP3_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("MS024972-SP3_WORD", "1") == "1"

# Con MS024972-SP3_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# MS024972-SP3_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("MS024972-SP3_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con MS024972-SP3_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("MS024972-SP3_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP002"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Bloqueo de acceso sin permiso'
RF_CASO = 'RF-1'
CU_CASO = 'CU-07'
DESCRIPCION_CASO = 'Verificar que, al presionar cualquiera de los dos puntos de acceso sin contar con el permiso del recurso `SRV.CONSCLIE`, el sistema cierre la pantalla y muestre "Usted no tiene acceso"; y que, con ese permiso (asignado por el rol de Consulta de Clientes), el acceso se conceda sin requerir ninguna configuración adicional de seguridad (RN-02).'
RESULTADO_ESPERADO_CASO = 'Con el usuario sin el permiso SRV.CONSCLIE, al presionar "Ver Reclamo" o el ítem de menú de Atención Integral, el sistema cierra automáticamente la pantalla y muestra "Usted no tiene acceso". Con el usuario que sí tiene el permiso, el acceso se concede de inmediato, sin ninguna configuración adicional de seguridad.'
PASOS_CASO = '1. Con el usuario sin permiso SRV.CONSCLIE, presionar "Ver Reclamo" en Últimas Llamadas y verificar el mensaje "Usted no tiene acceso". 2. Repetir desde el ítem de menú de Atención Integral y verificar el mismo mensaje. 3. Repetir ambos accesos con el usuario que sí tiene el permiso SRV.CONSCLIE y verificar que el detalle se muestra sin bloqueos.'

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


#
# Modulo: Reclamo Comercial (Consulta de Clientes / MAC) - Web LDS
# Proyecto donde se confirmo: MS024972-SP3 (RF-1, 27 casos). Exploracion en vivo 30/11/2026, cuenta DCABA_DW.
#
# DOS PUNTOS DE ACCESO (ambos validados en vivo):
#  A) "Ultimas Llamadas" (Angular, mac.registroatencion.web). Ruta:
#     Comercial > Atencion Integral Al Cliente > Atenciones A Clientes > Consulta De Atenciones Comerciales
#     (el ultimo click abre DOS popups: usar el titulado "Atenciones A Clientes"). Buscar el suministro en
#     #txtNumeroCodigoSumSST + Enter; expandir "Inf. Tecnica" (sidebar azul) y clickear por JS el icono
#     img[title="Ver últimas llamadas"] (esta oculto, el click normal falla). Abre OTRO popup titulado
#     "Últimas Llamadas" (host tk0s-web). Hay que poner Meses=TODAS y Filtrar. Columna "Acciones" con boton
#     "Ver Reclamo": deshabilitado + tooltip "El código de llamada no corresponde a un Reclamo Comercial vigente",
#     habilitado + tooltip "Ver el detalle del Reclamo Comercial". Al presionarlo abre un modal "Reclamo Comercial"
#     con un iframe (host dldsweb .../ConsClie/ReclamosComerciales/?codigoLlamada=...). El detalle TARDA ~25 s.
#     OJO: RE006912-WEB-2026 sale HABILITADO aunque su codigo no contiene "REC" ni "RCL" (RN-01 del EF dice otra cosa).
#  B) "Atencion Integral" (Comercial > Atencion Integral Al Cliente > Consulta De Clientes > Atencion Integral).
#     OJO: el primer input visible es el buscador de menu (#menuSearch); el suministro va en #cliente + Enter.
#     Item del sidebar li#lnkReclamosComerciales (hay 2 con el mismo id: menu normal y responsive; usar el visible).
#     Resuelve solo: 1 reclamo -> detalle directo; >1 -> listado (#rcPanelListado, filas .rcFilaListado con boton
#     "Ver detalle"); 0 -> mensaje en #rcSinReclamos. La pantalla se carga DENTRO del mismo iframe #aplicacion.
#     NO existe boton "Volver al listado" en el DOM del detalle (confirmado 30/11; RN-06/RNF-5 lo exigen).
#
# DETALLE (ids estables, prefijo rc): encabezado #rcCodigo/#rcInstanciaEncabezado/#rcEstadoEncabezado; cliente
#  #rcCliNumero/#rcCliSucursal/#rcCliRuta/#rcCliNombre/#rcCliTelefono/#rcCliEmail/#rcCliDireccion; pestanas
#  button[data-tab=cliente|detalle]; sub-pestanas button[data-subtab=primera|reconsideracion|apelacion|citaciones|audiencias];
#  paneles #rcPrimeraInstancia/#rcReconsideracion/#rcApelacion (inputs), grillas tbody#rcCuerpoCitaciones,
#  #rcCuerpoAudiencias, #rcCuerpoTiposReclamo, #rcCuerpoSeguimiento y listas ul#rcPetitorio/#rcFundamento/
#  #rcMediosProbatorios; loader #cargar-modal; menu contextual ul#rcMenuContextual li[data-accion=
#  copiar|correo|excel|imprimir|previsualizar] (clic derecho sobre la grilla).
#  Semaforo = dos <span class="pastilla X"> por fila de Tipos de Reclamo (X='n' para plazo superado).
#
# Menu contextual (30/11): copiar -> navigator.clipboard.writeText(TSV con encabezados); excel -> descarga
#  ReclamoComercial_<grilla>.xls; imprimir y previsualizar -> window.open('', '_blank') (popup about:blank); correo ->
#  el iframe navega a chrome-error "Este contenido está bloqueado" (Outlook/mailto bloqueado por Edge): rompe la pantalla.
# Hallazgos de datos: Citaciones muestra fecha invalida "31/12/0" en la 2da cita y Tipo Cita "UNICA" (sin tilde) incluso
#  para primera instancia (RN-12 dice UNICA solo para Reconsideracion). Datos en BD: citaciones/audiencias estan en
#  dbtecnica (csc_rol_audiencia, csc_ses_conciliaci).
#


# ----------------------------------------------------------------------------------------------- navegacion
RUTA_ATENCIONES = ["Comercial", "Atención Integral Al Cliente", "Atenciones A Clientes", "Consulta De Atenciones Comerciales"]
RUTA_ATENCION_INTEGRAL = ["Comercial", "Atención Integral Al Cliente", "Consulta De Clientes", "Atención Integral"]
TOOLTIP_DESHABILITADO = "El código de llamada no corresponde a un Reclamo Comercial vigente"
MSG_SIN_ACCESO = "Usted no tiene acceso"
MSG_SIN_RECLAMOS = "Este cliente no tiene reclamos comerciales registrados."


def login_como(page, usuario, password, url="https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"):
    """Login minimo con una cuenta distinta a la del CPxxx.py (para comparar con/sin permiso)."""
    page.goto(url)
    page.wait_for_function("document.querySelector('#servidor')?.value", timeout=15000)
    page.wait_for_function("document.querySelector('#Dominios')?.options?.length > 0", timeout=15000)
    page.get_by_role("textbox", name="Usuario").fill(usuario)
    page.get_by_role("textbox", name="Usuario").press("Tab")
    page.get_by_role("textbox", name="Contraseña").fill(password)
    page.wait_for_timeout(1000)
    page.get_by_role("button", name="Ingresar ").click()
    page.wait_for_load_state("networkidle")


def _abrir_por_menu(page, ruta, titulo_esperado, timeout_s=25):
    antes = set(page.context.pages)
    # GOTCHA (30/11): los niveles del menu son toggles y algunas etiquetas se repiten en distintos niveles (p.ej. "Atenciones A
    # Clientes" aparece tambien como item plano bajo Comercial), asi que NO se puede deducir el estado del arbol por visibilidad.
    # Se recarga el portal (la sesion sigue activa, devuelve el menu plegado) y se recorre siempre la ruta completa en orden.
    page.goto("https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(700)
    for texto in ruta:
        _click_visible(page, texto)
        page.wait_for_timeout(600)
    plazo = time.monotonic() + timeout_s
    while time.monotonic() < plazo:
        for pg in [p for p in page.context.pages if p not in antes]:
            try:
                pg.wait_for_load_state("domcontentloaded", timeout=2000)
                if pg.title() == titulo_esperado:
                    return pg
            except Exception:
                pass
        page.wait_for_timeout(300)
    raise RuntimeError(f"No aparecio el popup {titulo_esperado!r}")


def abrir_ultimas_llamadas(page, suministro, paso_excel=None):
    """Ruta A completa hasta el listado de Ultimas Llamadas (Meses=TODAS, ya filtrado). Devuelve (atenciones, ult)."""
    atenciones = _abrir_por_menu(page, RUTA_ATENCIONES, "Atenciones A Clientes")
    atenciones.wait_for_load_state("networkidle")
    fr = atenciones.frame_locator("#aplicacion")
    campo = fr.locator("#txtNumeroCodigoSumSST")
    campo.wait_for(timeout=30000)
    # GOTCHA (30/11): si se busca antes de que el combo Origen tenga valor, aparece el dialogo "Atención: Por favor
    # seleccione el tipo de origen" (backdrop cdk que bloquea todo). Se acepta y se repite la busqueda.
    for _ in range(3):
        campo.fill(str(suministro))
        campo.press("Enter")
        atenciones.wait_for_timeout(5000)
        aviso = fr.locator(".cdk-overlay-container").get_by_role("button", name="Aceptar")
        if aviso.count() and aviso.first.is_visible():
            aviso.first.click()
            atenciones.wait_for_timeout(1500)
            continue
        break
    capturar_paso(atenciones, f"atenciones_a_clientes_suministro_{suministro}", paso_excel=paso_excel)
    fr.get_by_text("Inf. Técnica").first.click()
    atenciones.wait_for_timeout(1000)
    antes = set(page.context.pages)
    fr.locator("img[title='Ver últimas llamadas']").first.evaluate("e => e.click()")
    ult = None
    for _ in range(40):
        nuevas = [p for p in page.context.pages if p not in antes and p.title() == "Últimas Llamadas"]
        if nuevas:
            ult = nuevas[0]
            break
        page.wait_for_timeout(500)
    if ult is None:
        raise RuntimeError("No se abrio el popup 'Últimas Llamadas'")
    ult.wait_for_load_state("domcontentloaded")
    ult.locator("select").first.wait_for(timeout=30000)
    ult.wait_for_timeout(2500)
    # GOTCHA (30/11): si el suministro no tiene llamadas RECIENTES, la carga inicial abre el dialogo "No se encontraron llamadas
    # recientes para el SUMINISTRO" (backdrop que bloquea Filtrar). Se acepta y luego se filtra con Meses=TODAS.
    aviso = ult.locator(".cdk-overlay-container").get_by_role("button", name="Aceptar")
    if aviso.count() and aviso.first.is_visible():
        aviso.first.click()
        ult.wait_for_timeout(1000)
    ult.locator("select").first.select_option(label="TODAS")
    ult.get_by_role("button", name="Filtrar").click()
    ult.locator("tbody tr").first.wait_for(timeout=30000)
    ult.wait_for_timeout(1500)
    return atenciones, ult


def filas_llamadas(ult):
    """Filas de Ultimas Llamadas: dict(codigo, clasificacion, habilitado, tooltip). Deduplicadas por posicion."""
    return ult.locator("tbody tr").evaluate_all(
        """rs => rs.map(r => { const c=[...r.querySelectorAll('td')].map(x=>x.innerText.trim());
            const b=[...r.querySelectorAll('button')].find(x=>/Ver Reclamo/i.test(x.innerText));
            return {codigo:c[2]||'', clasificacion:c[12]||'', habilitado:b?!b.disabled:null,
                    tooltip:b?(b.title||b.getAttribute('mattooltip')||b.getAttribute('ng-reflect-message')||''):null}; })""")


def abrir_ver_reclamo(ult, codigo, timeout_ms=90000):
    """Presiona 'Ver Reclamo' de la fila `codigo` y devuelve el FrameLocator del detalle (modal con iframe)."""
    fila = ult.locator("tbody tr").filter(has_text=codigo).first
    fila.get_by_role("button", name="Ver Reclamo").click()
    fl = ult.frame_locator("iframe[src*='ReclamosComerciales']")
    esperar_detalle(fl, timeout_ms)
    return fl


def abrir_atencion_integral(page, suministro, paso_excel=None):
    """Ruta B hasta cliente cargado en Atencion Integral. Devuelve (app, fl) con fl = frame_locator('#aplicacion')."""
    app = _abrir_por_menu(page, RUTA_ATENCION_INTEGRAL, "Atención Integral")
    app.wait_for_load_state("networkidle")
    fl = app.frame_locator("#aplicacion")
    fl.locator("#cliente").wait_for(timeout=30000)
    fl.locator("#cliente").fill(str(suministro))
    fl.locator("#cliente").press("Enter")
    for _ in range(40):
        try:
            if fl.locator("#nombreCliente").input_value().strip():
                break
        except Exception:
            pass
        app.wait_for_timeout(500)
    capturar_paso(app, f"atencion_integral_cliente_{suministro}", paso_excel=paso_excel)
    return app, fl


def presionar_item_reclamos(app, fl):
    """Click en el item 'Reclamos Comerciales' del sidebar de Atencion Integral (el visible)."""
    item = fl.locator("li#lnkReclamosComerciales:visible").first
    item.wait_for(timeout=15000)
    item.click()


def resolver_pantalla(fl, timeout_ms=90000):
    """Espera a que la pantalla de Reclamos Comerciales resuelva a 'detalle', 'listado' o 'sin_reclamos'."""
    plazo = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < plazo:
        try:
            if fl.locator("#rcSinReclamos").is_visible():
                return "sin_reclamos"
            if fl.locator("#rcPanelListado").is_visible() and fl.locator("#rcCuerpoListado .rcFilaListado").count() > 0:
                return "listado"
            if fl.locator("#rcDetalleReclamo").is_visible() and fl.locator("#rcCodigo").input_value().strip() not in ("", "-"):
                return "detalle"
        except Exception:
            pass
        time.sleep(0.5)
    raise AssertionError("La pantalla de Reclamos Comerciales no resolvio a detalle/listado/sin reclamos")


def esperar_detalle(fl, timeout_ms=90000):
    plazo = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < plazo:
        try:
            # '-' es el valor provisional del campo mientras se consulta (30/11): hay que esperar al codigo real.
            if fl.locator("#rcCodigo").input_value().strip() not in ("", "-"):
                time.sleep(1.5)
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise AssertionError("El detalle del reclamo no cargo (Codigo del Reclamo vacio)")


def abrir_detalle(page, suministro, codigo=None, paso_excel=None):
    """Ruta B + resolucion: deja abierto el detalle (de `codigo` si hay listado). Devuelve (app, fl)."""
    app, fl = abrir_atencion_integral(page, suministro, paso_excel=paso_excel)
    presionar_item_reclamos(app, fl)
    estado = resolver_pantalla(fl)
    if estado == "sin_reclamos":
        raise AssertionError(f"El suministro {suministro} no tiene reclamos comerciales")
    if estado == "listado":
        fila = fl.locator("#rcCuerpoListado .rcFilaListado")
        if codigo:
            fila = fila.filter(has_text=codigo)
            assert fila.count() > 0, f"El reclamo {codigo} no esta en el listado del suministro {suministro}"
        fila.first.locator("button").click()
        esperar_detalle(fl)
    if codigo:
        assert leer_encabezado(fl)[0] == codigo, f"Se abrio {leer_encabezado(fl)[0]!r}, se esperaba {codigo!r}"
    return app, fl


# ----------------------------------------------------------------------------------------------- lectura del detalle
def leer_encabezado(fl):
    return (fl.locator("#rcCodigo").input_value().strip(), fl.locator("#rcInstanciaEncabezado").input_value().strip(),
            fl.locator("#rcEstadoEncabezado").input_value().strip())


def leer_cliente(fl):
    campos = {"numero": "#rcCliNumero", "sucursal": "#rcCliSucursal", "ruta": "#rcCliRuta", "nombre": "#rcCliNombre",
              "telefono": "#rcCliTelefono", "email": "#rcCliEmail", "direccion": "#rcCliDireccion"}
    return {k: fl.locator(s).input_value().strip() for k, s in campos.items()}


def pestana(fl, nombre):
    fl.locator(f'button[data-tab="{nombre}"]').click()
    time.sleep(0.6)


def subpestana(fl, nombre):
    fl.locator(f'button[data-subtab="{nombre}"]').click()
    time.sleep(0.6)


def leer_panel_instancia(fl, panel):
    """Pares (etiqueta, valor) de los inputs de #rcPrimeraInstancia / #rcReconsideracion / #rcApelacion."""
    return fl.locator(panel).evaluate(
        """p => [...p.querySelectorAll('input')].map(i => {
            const l = i.closest('.campo') ? i.closest('.campo').querySelector('b') : null;
            return [l ? l.innerText.trim() : (i.id || ''), (i.value || '').trim()]; })""")


def filas_tbody(fl, tbody):
    """Celdas (texto) de cada fila de un tbody."""
    return fl.locator(f"{tbody} tr").evaluate_all(
        "rs => rs.map(r => [...r.querySelectorAll('td')].map(c => c.innerText.trim()))")


def textos_lista(fl, ul):
    return fl.locator(f"{ul} li").evaluate_all("ls => ls.map(l => l.innerText.trim())")


def semaforo(fl):
    """Por fila de Tipos de Reclamo: (clase_total, clase_estacion, cod_subtipo, nivel, meses)."""
    return fl.locator("#rcCuerpoTiposReclamo tr").evaluate_all(
        """rs => rs.map(r => { const p=[...r.querySelectorAll('span.pastilla')].map(s=>s.className.replace('pastilla','').trim());
            const c=[...r.querySelectorAll('td')].map(x=>x.innerText.trim());
            return [p[0]||'', p[1]||'', c[4]||'', c[6]||'', c[8]||'']; })""")


def lista_columnas(fl, tbody):
    return fl.locator(tbody).evaluate("tb => [...tb.closest('table').querySelectorAll('th')].map(h => h.innerText.trim())")


# ----------------------------------------------------------------------------------------------- menu contextual
GRILLAS = {
    "citaciones": ("#rcCuerpoCitaciones", "tr"),
    "audiencias": ("#rcCuerpoAudiencias", "tr"),
    "tipos": ("#rcCuerpoTiposReclamo", "tr"),
    "seguimiento": ("#rcCuerpoSeguimiento", "tr"),
    "petitorio": ("#rcPetitorio", "li"),
    "fundamento": ("#rcFundamento", "li"),
    "medios": ("#rcMediosProbatorios", "li"),
}


def mostrar_grilla(fl, nombre):
    """Lleva a la vista la sub-pestana que contiene la grilla (citaciones/audiencias viven en sub-pestanas)."""
    pestana(fl, "detalle")
    if nombre in ("citaciones", "audiencias"):
        subpestana(fl, nombre)


def instalar_espias(fl):
    """Espias JS dentro del frame del detalle: clipboard, execCommand, print y window.open (no cambian el comportamiento)."""
    fl.locator("body").evaluate(
        """() => { window.__esp = [];
            if (navigator.clipboard) { navigator.clipboard.writeText = t => { window.__esp.push('clip:' + String(t)); return Promise.resolve(); }; }
            window.print = () => { window.__esp.push('print'); };
            const wo = window.open; window.open = function () { window.__esp.push('open'); return wo.apply(window, arguments); };
        }""")


def leer_espias(fl):
    return fl.locator("body").evaluate("() => (window.__esp || []).splice(0)")


def clic_derecho_grilla(fl, nombre):
    """Clic derecho sobre la grilla y espera a que el menu contextual (#rcMenuContextual) este visible (reintenta 3 veces).
    Para las grillas de TEXTO (Petitorio/Fundamento/Medios) el menu solo muestra "Copiar": las otras 4 opciones se ocultan
    por JS (rcGrillaMenuCtxTexto); las 4 grillas de tabla muestran las 5 opciones."""
    sel, hijo = GRILLAS[nombre]
    objetivo = fl.locator(sel).locator(hijo)
    for _ in range(3):
        fl.locator(sel).scroll_into_view_if_needed()
        if objetivo.count():
            objetivo.first.click(button="right")
        else:  # grilla sin filas: clic derecho sobre el titulo del panel que escucha el evento
            fl.locator(sel).locator("xpath=ancestor::div[contains(@class,'rcGrillaMenuCtx')][1]").locator(".cab").first.click(button="right")
        time.sleep(0.5)
        if fl.locator("#rcMenuContextual").is_visible():
            return
        cerrar_menu_contextual(fl)
    raise AssertionError(f"El menu contextual no aparecio al hacer clic derecho sobre {nombre}")


def opciones_menu_visibles(fl):
    return fl.locator("#rcMenuContextual li").evaluate_all("ls => ls.filter(l => l.offsetParent).map(l => l.dataset.accion)")


def accion_contextual(fl, accion):
    """Ejecuta una opcion del menu contextual. En la grilla Seguimiento (parte baja de la pantalla) el <li> figura como visible
    para el DOM pero Playwright no puede hacerle clic (30/11, probable posicion fuera del area visible del iframe): si el clic
    normal falla en 6 s se dispara el click por JS, que ejecuta el mismo handler, y se deja constancia en el log."""
    li = fl.locator(f'#rcMenuContextual li[data-accion="{accion}"]')
    try:
        li.click(timeout=6000)
    except PWTimeoutError:
        caja = li.bounding_box()
        print(f"  (aviso) clic normal sobre '{accion}' no posible (bounding_box={caja}); se usa click por JS")
        li.evaluate("e => e.click()")


def cerrar_menu_contextual(fl):
    try:
        fl.locator("body").evaluate("() => { const m = document.querySelector('#rcMenuContextual'); if (m) m.style.display = 'none'; }")
    except Exception:
        pass


def sin_acentos(texto):
    import unicodedata
    return unicodedata.normalize("NFD", texto or "").encode("ascii", "ignore").decode().upper().strip()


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
            UNO = ('1454472', 'RE006912-WEB-2026')
            CITACION = ('676390', 'RE006745-ESC-2026')
            CITACION2 = ('1788058', 'RE006767-ESC-2026')
            AUDIENCIA = ('569060', 'RE006774-WEB-2026')
            AUDIENCIA2 = ('625657', 'RE005087-ESC-2026')
            CON_RECON = ('1713529', 'RE003943-WEB-2026')
            CON_APEL = ('1437432', 'REC02179-ESC-2017')
            VARIOS = ('1939', 'RE003064-WEB-2026')
            SIN_RECLAMOS = '964733'
            SEG_LARGO = ('413212', 'RE004953-WEB-2026')
            SEMAFORO = [('1129423', 'RE006916-ESC-2026'), ('1610507', 'RE006915-ESC-2026'), ('2054126', 'RE006893-WEB-2026')]

            def _texto_total(*objetivos):
                partes = []
                for o in objetivos:
                    try:
                        partes.append(o.locator("body").inner_text(timeout=3000))
                    except Exception:
                        pass
                return " ".join(partes)


            def _esperar_resultado(ult_o_app, fl, segundos=70):
                """Devuelve 'bloqueado' (mensaje Usted no tiene acceso), 'detalle' (se mostraron datos) o 'nada'."""
                t0 = time.monotonic()
                while time.monotonic() - t0 < segundos:
                    txt = _texto_total(ult_o_app, fl)
                    if MSG_SIN_ACCESO.lower() in txt.lower():
                        return "bloqueado"
                    try:
                        if fl.locator("#rcCodigo").input_value(timeout=1500).strip() not in ("", "-"):
                            return "detalle"
                    except Exception:
                        pass
                    time.sleep(1)
                return "nada"

            resultados = {}
            # --- Parte 1 (DCABA_DW: solo MAC.CONSULTAS, SIN SRV.CONSCLIE): acceso desde Ultimas Llamadas
            atenciones, ult = abrir_ultimas_llamadas(page, UNO[0], paso_excel=1)
            app = ult
            ult.locator("tbody tr").filter(has_text=UNO[1]).first.get_by_role("button", name="Ver Reclamo").click()
            fl = ult.frame_locator("iframe[src*='ReclamosComerciales']")
            resultados["sin_permiso_ultimas_llamadas"] = _esperar_resultado(ult, fl)
            capturar_paso(ult, "sin_permiso_ver_reclamo", paso_excel=1)
            # --- Parte 2 (sin permiso): acceso desde Atencion Integral
            app2, fl2 = abrir_atencion_integral(page, UNO[0], paso_excel=2)
            presionar_item_reclamos(app2, fl2)
            resultados["sin_permiso_atencion_integral"] = _esperar_resultado(app2, fl2)
            capturar_paso(app2, "sin_permiso_atencion_integral", paso_excel=2)
            app = app2
            # --- Parte 3 (SCASTI_DW con ambos roles): el acceso debe concederse
            ctx2 = browser.new_context(viewport={"width": 1600, "height": 900})
            page2 = ctx2.new_page()
            login_como(page2, "SCASTI_DW", "Melquisedec_01")
            atenciones3, ult3 = abrir_ultimas_llamadas(page2, UNO[0], paso_excel=3)
            ult3.locator("tbody tr").filter(has_text=UNO[1]).first.get_by_role("button", name="Ver Reclamo").click()
            fl3 = ult3.frame_locator("iframe[src*='ReclamosComerciales']")
            resultados["con_permiso_ultimas_llamadas"] = _esperar_resultado(ult3, fl3)
            capturar_paso(ult3, "con_permiso_ver_reclamo", paso_excel=3)
            app3, fl4 = abrir_atencion_integral(page2, UNO[0], paso_excel=3)
            presionar_item_reclamos(app3, fl4)
            resultados["con_permiso_atencion_integral"] = _esperar_resultado(app3, fl4)
            capturar_paso(app3, "con_permiso_atencion_integral", paso_excel=3)
            ctx2.close()
            print("  RESULTADOS:", resultados)
            assert resultados["sin_permiso_ultimas_llamadas"] == "bloqueado", f"Sin SRV.CONSCLIE, Ver Reclamo debia mostrar '{MSG_SIN_ACCESO}' y dio: {resultados['sin_permiso_ultimas_llamadas']}"
            assert resultados["sin_permiso_atencion_integral"] == "bloqueado", f"Sin SRV.CONSCLIE, el item de menu debia mostrar '{MSG_SIN_ACCESO}' y dio: {resultados['sin_permiso_atencion_integral']}"
            assert resultados["con_permiso_ultimas_llamadas"] == "detalle" and resultados["con_permiso_atencion_integral"] == "detalle", f"Con SRV.CONSCLIE el acceso debia concederse: {resultados}"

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
            # Video se arma SIEMPRE que GRABAR_VIDEO (ver PR000349-SP10, 18/11/2026); Word solo en casos OK.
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
