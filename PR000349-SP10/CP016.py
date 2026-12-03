"""
CP016 - Intentar modificar con usuario sin área de trabajo asignada

RF: RF-01  |  CU: CU-02
Descripcion: Verifica que el sistema no permite confirmar la operación si el usuario no tiene un área de trabajo válida asignada.
Precondiciones: Debe asignarse el rol funcional: MODANTI (permiso de escritura). Cliente consultado y habilitado para modificar. El usuario de sesión no tiene un área de trabajo válida asignada (quitar la asignación antes de la prueba y restaurarla al finalizar).
Datos: Nuevo valor de Antigüedad de Saldo distinto del actual.
Resultado esperado: El sistema no permite confirmar la operación y muestra un mensaje indicando que debe regularizarse la asignación de área.

Pasos a seguir:
1. Consultar un Cliente válido con un usuario sin área de trabajo asignada. 2. Presionar "Modificar". 3. Ingresar un nuevo valor. 4. Confirmar. 5. Verificar el mensaje de regularización de área y que no se aplica el cambio.
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar PR000349-SP10_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("PR000349-SP10_HEADLESS", "1") == "1"

# Con PR000349-SP10_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("PR000349-SP10_VIDEO", "0") == "1"

# Con PR000349-SP10_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("PR000349-SP10_WORD", "1") == "1"

# Con PR000349-SP10_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# PR000349-SP10_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("PR000349-SP10_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con PR000349-SP10_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("PR000349-SP10_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'empdela3'
PASSWORD = 'n73D\\16L5'

CASO = "CP016"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Intentar modificar con usuario sin área de trabajo asignada'
RF_CASO = 'RF-01'
CU_CASO = 'CU-02'
DESCRIPCION_CASO = 'Verifica que el sistema no permite confirmar la operación si el usuario no tiene un área de trabajo válida asignada.'
RESULTADO_ESPERADO_CASO = 'El sistema no permite confirmar la operación y muestra un mensaje indicando que debe regularizarse la asignación de área.'
PASOS_CASO = '1. Consultar un Cliente válido con un usuario sin área de trabajo asignada. 2. Presionar "Modificar". 3. Ingresar un nuevo valor. 4. Confirmar. 5. Verificar el mensaje de regularización de área y que no se aplica el cambio.'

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
# Modulo: Modificacion de Antiguedad de Saldo (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Modificacion De Antiguedad
#   De Saldo
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.Antsald)
#
# Acceso inicialmente bloqueado para DCABA_DW y SCASTI_DW (falta el rol
# MODANTI, ver CONO-0023 en la memoria central) - CONFIRMADO RESUELTO
# 13/11/2026 tras una correccion de configuracion de roles pedida al
# usuario (ver CONO-0025).
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente)
# - boton "Leer"
# - #nombre, #direccion (solo lectura tras Leer)
# - #antiguedadSaldo (nace DISABLED - se habilita con "Modificar", es el
#   unico dato editable de esta pantalla)
# - boton "Cerrar"
# - boton "Modificar" (nace DISABLED hasta un Leer exitoso; segun el EF
#   tiene doble uso: 1er click habilita edicion de #antiguedadSaldo, 2do
#   click confirma el cambio)
#
# Es la pantalla con MENOS campos de las 9 del sprint (solo 1 dato
# editable).
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A.,
# antiguedadSaldo original 1,00 - restaurado tras cada prueba)
# ============================================================================
# - Leer con cliente valido: carga nombre/direccion/antiguedadSaldo,
#   bloquea #numeroCliente (disabled) y deshabilita "Leer"; "Modificar" se
#   habilita. "Cerrar" (la matriz lo llama "Cancelar" pero el boton real
#   se llama "Cerrar") limpia los 3 campos y re-habilita #numeroCliente y
#   "Leer" - es el UNICO camino visible para "soltar" el bloqueo (no hay
#   un boton "Cancelar" en la pantalla principal, solo dentro del dialogo
#   de confirmacion).
# - Leer con campo vacio: el boton "Leer" NO esta deshabilitado (al
#   contrario de lo que podria asumirse) - el click dispara una "Ventana
#   de Validacion" con "Debe ingresar el Número de Cliente."
# - Leer con cliente inexistente: HTTP 404 real del backend
#   ({"statusCode":404,"mensaje":"Cliente no existe.","detalle":"Cliente
#   no existe."}), Ventana de Validacion con "Cliente no existe.",
#   nombre/direccion quedan vacios.
# - "Modificar" nace DISABLED hasta un Leer exitoso (confirmado en una
#   pantalla recien abierta, sin ningun Leer previo).
# - Doble uso confirmado de "Modificar" (RN-6/RN-9): 1er click habilita
#   #antiguedadSaldo para edicion; 2do click dispara UNA de dos rutas:
#   (a) rechazo inmediato via Ventana de Validacion si el valor no pasa
#   la validacion basica (vacio, con letras, o un numero con mas de 2
#   decimales - mismo mensaje "Debe ingresar una Antigüedad de Saldo
#   válida." en los 3 casos) o si el valor es igual al actual
#   ("No hubieron modificaciones.") - en NINGUNO de estos casos pasa por
#   el dialogo de confirmacion; (b) si el valor es numerico, distinto del
#   actual y con <=2 decimales, aparece el dialogo "Confirmación -
#   ¿Está seguro de la modificación a realizar?" con botones
#   Cancelar/Aceptar. Aceptar dispara el POST real y muestra
#   "Operación realizada." (confirmado persistido con una relectura
#   fresca). Cancelar cierra el dialogo sin llamar al backend (el campo
#   quedo mostrando el valor tipeado, SIN persistir - confirmado con una
#   relectura tras Cerrar que seguia en el valor original).
# - #antiguedadSaldo tiene maxlength=6 - un valor como "-100.00"/"100.555"
#   se trunca a 6 caracteres ANTES de llegar a la validacion de negocio
#   (ej. "100.555" -> "100.55", que es valido) - para probar realmente
#   "mas de 2 decimales" hay que usar un valor corto que quepa entero,
#   ej. "1,555".
# - boton "Manual": descarga directa (Playwright expect_download, sin
#   popup) de manual_usuario_antiguedad_saldo.pdf desde
#   tk0s-web.luzdelsur.com.pe/comercial/gesclie/modificacion/antsald/web/assets/manuales/.
#
# CONFIRMADO EN VIVO 14/11/2026 (clientes reales de BD, Informix schema
# clientes, tabla cliente):
# - CP004: cliente **525** (`estado_facturacion='S'`) -> "Cliente en
#   facturación. No se puede modificar la antigüedad de deuda.",
#   Modificar queda disabled.
# - CP005: cliente **1240** (`estado_cliente=8`, unico con ese valor en
#   toda la BD) -> "Cliente no pertenece a Luz del Sur. No se puede
#   modificar la antigüedad de deuda.", Modificar disabled. OJO:
#   `estado_cliente=6` (56218 clientes reales) NO dispara este rechazo
#   (probado con cliente 1643, Modificar quedo habilitado) - no es
#   cualquier estado "raro", especificamente el 8. **estado_cliente=5**
#   (el mismo usado como "estado comercial especial" en MODES5/otros RF
#   de este sprint, ej. cliente 3059) **TAMBIEN** dispara este mismo
#   mensaje en ESTA pantalla - confirmado sin querer al usar 3059 como
#   segundo cliente de CP006 (fallo con el mismo mensaje de CP005). Si se
#   necesita un "segundo cliente valido cualquiera" para otro caso de
#   este sprint, evitar estado_cliente 5/8, preferir 0 (la mayoria) o 3.
# - CP007: no existe en esta BD ningun cliente con `estado_facturacion=
#   'S'` Y `estado_cliente=8` simultaneamente (ni con estado=3, probado
#   con cliente 2370539 - solo disparo el mensaje de facturacion, no el
#   de estado invalido). **CONFIRMADO 14/11/2026 con un UPDATE sintetico
#   TEMPORAL** (aprobado explicitamente por el usuario antes de
#   aplicarlo): `UPDATE cliente SET estado_cliente = 8 WHERE
#   numero_cliente = 525;` sobre el cliente 525 (que ya tenia
#   `estado_facturacion='S'` real) - con eso aparecen AMBOS mensajes en
#   cadena (primero "Cliente en facturación...", despues "Cliente no
#   pertenece a Luz del Sur...") y Modificar queda disabled, exactamente
#   como describe la matriz. El UPDATE se revirtio enseguida (`estado_
#   cliente` vuelve a 0, su valor real). **IMPORTANTE: a diferencia de
#   todos los demas casos de este sprint, CP007 NO se puede correr en
#   cualquier momento** - antes de ejecutar `CP007.py` (standalone o via
#   `run_all.py`) hay que volver a aplicar el UPDATE de arriba sobre 525,
#   y revertirlo (`estado_cliente = 0`) apenas termine. Si se necesita
#   una corrida automatica recurrente sin este paso manual, pedirle a
#   Desarrollo una combinacion real o un cliente de prueba dedicado.
#
# **CP015 CONFIRMADO 14/11/2026**: el numero de orden que asigna el
# sistema al modificar lleva como PREFIJO el codigo del area de trabajo
# de la sesion (`23510` para DCABA_DW) + un correlativo que incrementa
# de a 1 por cada modificacion real (confirmado en vivo: 2 modificaciones
# seguidas dieron `23510436987` y `23510436988`). El historico (pantalla
# RF-06, `_framework/modulos/consulta_modificaciones_refacturaciones.py`)
# muestra Dato Anterior/Dato Nuevo con formato de PUNTO decimal
# ("1.75"), distinto del campo de edicion que usa COMA ("1,75") -
# convertir con `.replace(",", ".")` al comparar. Caso escrito abriendo
# 2 pantallas en un mismo script (atipico en este proyecto) - ver gotcha
# de navegacion abajo.
#
# **GOTCHA de navegacion (afecta a CUALQUIER caso futuro que abra 2+
# pantallas distintas en un mismo script)**: `abrir_aplicacion()` siempre
# clickea el link "Aplicaciones" sin condicion; si ya se abrio una
# pantalla antes en el mismo script, ese link puede estar actuando como
# TOGGLE (el 1er click expande el arbol, un 2do click en el MISMO link
# lo vuelve a colapsar) - la 2da pantalla falla con "Comercial"/el item
# final no visible, de forma intermitente segun en que estado haya
# quedado el arbol. **Fix que SI funciono de forma confiable**:
# `page.reload()` + `page.wait_for_load_state("networkidle")` entre
# pantallas (resetea el menu a su estado inicial) ANTES de volver a
# llamar a `abrir_X(page, ...)` normalmente - mas simple y confiable que
# detectar a mano si el link ya esta expandido. **Cuidado real vivido
# escribiendo este caso**: cada intento fallido de navegacion sucedia
# DESPUES de que la modificacion de Antiguedad de Saldo ya se hubiera
# confirmado con exito, dejando a cliente 15 mutado (1,00->1,75) sin
# restaurar - hubo que verificar y restaurar el valor a mano varias veces
# entre reintentos. Si un caso similar vuelve a fallar en la navegacion
# DESPUES de una mutacion real, siempre revisar/restaurar el dato antes
# de reintentar, no asumir que el fallo de navegacion implica que nada
# se grabo.
#
# PENDIENTE:
# - **CP016 BLOQUEADO 17/11/2026 (Desarrollo respondio con el mecanismo
#   exacto, pero sin forma practica de reproducirlo)**: la regla real NO
#   depende de un "area 1000" generico - el area se deduce del rol de
#   sesion (`SELECT a.area FROM area a, rol r WHERE r.rol=<rol> AND
#   a.empresa=r.empresa AND a.area=r.area AND r.empresa=7`), y se
#   rechaza SOLO si el rol no tiene fila en `area` para empresa=7
#   (`rol.area` vacia o inexistente). El area 1000 SI existe en `area`
#   (para otras empresas: 10, 2, 24, 25, 26...), por eso el intento viejo
#   grabo normal - explica por completo el resultado negativo anterior.
#   **Mensaje real del codigo**: "No se encontró el área asignada al rol
#   <ROL>." (el texto "Sin área de trabajo válida" del EF no existe en
#   el servicio real). Desarrollo identifico 2 usuarios reales que YA
#   cumplen la condicion sin tocar DACD - **JCCB** (area=23360) y **SDC**
#   (area=6520), ambos con MODANTI vigente y SIN fila en `area` para
#   empresa=7 (confirmado por BD) - pero el QA no tiene sus credenciales
#   de login. **2 intentos de mutar el area de DACD fallaron**: (1) BD
#   directa - `UPDATE rol SET area='' WHERE rol='DACD' AND empresa=7` en
#   `dbtecnica` da "No UPDATE permission for rol" (el usuario `userqa`
#   solo tiene SELECT sobre esa tabla); (2) pantalla de administracion de
#   roles del sistema - el campo Area es un desplegable que NO acepta
#   escribir un valor arbitrario ni valida los codigos 23360/6520
#   directamente (confirmado por el usuario en vivo). **Queda bloqueado
#   por credenciales/permisos, no por falta de entender el mecanismo** -
#   destrabable solo si se consiguen las credenciales de JCCB o SDC, o
#   permiso de escritura sobre `dbtecnica.rol`. Password de DCABA_DW
#   cambio a `Melquisedec_02` el 14/11/2026 (portal forzo el cambio
#   durante esta sesion) - actualizar `generate_scripts.py` (funcion
#   `add()`) de CUALQUIER proyecto que siga usando la contraseña vieja.
# - CP015 (correlativo de orden por area de trabajo + historico): esta
#   pantalla NO tiene un panel de historico visible en el DOM (solo
#   Nombre/Direccion/Antiguedad de Saldo) - no se puede confirmar solo
#   con UI, necesita verificacion en BD.
# ============================================================================
#


def abrir_antiguedad_saldo(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Modificacion De Antiguedad De Saldo"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_antiguedad_saldo(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_cerrar = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_cerrar.count() and boton_cerrar.first.is_visible():
            boton_cerrar.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_si_aparece(app, frame)


def cerrar_ventana_validacion_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion' (rechazo inmediato, sin pasar
    por el dialogo de confirmacion Si/No; o el aviso final tras confirmar
    con Aceptar, ej. 'Operación realizada.'), la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el aviso final puede
    tardar en aparecer bajo slowmo/video (confirmado en vivo: 1.2s no
    siempre alcanza). Si no aparece tras los reintentos, devuelve None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


def iniciar_modificacion_antiguedad_saldo(app, frame, nuevo_valor):
    """Ejecuta el flujo de 'Modificar' con un nuevo valor (RN-6/RN-9): si
    #antiguedadSaldo ya esta habilitado (quedo asi tras un rechazo previo
    que no lo deshabilita), reusa ese estado en vez de volver a clickear
    Modificar (evita un click extra que el boton interpretaria como el
    2do click = confirmar). Devuelve 'confirmacion' si aparecio el
    dialogo Cancelar/Aceptar (valor numerico valido y distinto del
    actual), o el mensaje de rechazo inmediato (Ventana de Validacion)
    en cualquier otro caso."""
    boton_modificar = frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$"))
    campo = frame.locator("#antiguedadSaldo")
    if campo.is_disabled():
        boton_modificar.click(force=True)
        app.wait_for_timeout(800)
    campo.fill(nuevo_valor)
    app.wait_for_timeout(300)
    boton_modificar.click(force=True)
    app.wait_for_timeout(1200)
    texto = frame.locator("body").inner_text()
    if "está seguro" in texto.lower():
        return "confirmacion"
    return cerrar_ventana_validacion_si_aparece(app, frame)


def confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=True):
    """Responde el dialogo 'Confirmación - ¿Está seguro de la modificación
    a realizar?' con Aceptar (aceptar=True, dispara el POST real) o
    Cancelar (aceptar=False, no llama al backend). Devuelve el mensaje
    final de la Ventana de Validacion si aparece despues (ej. 'Operación
    realizada.')."""
    patron = r"^\s*Aceptar\s*$" if aceptar else r"^\s*Cancelar\s*$"
    frame.get_by_role("button", name=re.compile(patron)).last.click(force=True)
    app.wait_for_timeout(1200)
    return cerrar_ventana_validacion_si_aparece(app, frame)


def cerrar_antiguedad_saldo(app, frame):
    """Click en 'Cerrar' - resetea el formulario completo (limpia los 3
    campos y re-habilita #numeroCliente y 'Leer')."""
    frame.get_by_role("button", name=re.compile(r"^\s*Cerrar\s*$")).click(force=True)
    app.wait_for_timeout(1000)


#
# Modulo: Bloqueo de Reposicion / "Bloqueo De Reconexion" (Web LDS)
# Componente Angular: app-root (shell generico de la plataforma - el
#   componente interno real de la pantalla todavia no se identifico, ver
#   PENDIENTE abajo)
# Ruta de menu confirmada en vivo: Tecnico > Bloqueo De Reconexion (OJO:
#   bajo "Tecnico", NO bajo "Comercial" como el resto de pantallas de
#   PR000349-SP10 - y el nombre real del menu es "Bloqueo De Reconexion",
#   no "Bloqueo de Reposicion" como lo llama el EF; el propio EF aclara
#   que "bloqueo de reconexion" es el termino literal del sistema)
# Sistema/frente de negocio: Modificacion de datos de Cliente (PR000349-SP10,
#   servicio backend Modificacion.Bloqrcnx)
#
# Este archivo es el INSUMO reutilizable para generar casos de prueba de
# este modulo en CUALQUIER proyecto/sprint que vuelva a tocarlo - no
# depende de ningun proyecto puntual.
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales del formulario (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente) + #dvNumeroCliente (digito verificador,
#   campo separado, NO se digita segun el EF)
# - boton "Leer" (sin aria especial, texto exacto "Leer")
# - Solo lectura tras Leer: #saldo, #antiguedad, #nombre, #direccion,
#   #tipoCliente, #tarifa, #categoria, #sucursal, #rutaLectura,
#   #dvRutaLectura, #comuna, #accionCorte, #fechaCorte
# - #comentario (textarea, PLACEHOLDER "Obligatorio unicamente al activar
#   el bloqueo" - nace DISABLED, se habilita recien al activar el bloqueo)
# - boton "Bloquear" (nace DISABLED hasta un Leer exitoso; el EF dice que
#   cambia de texto a "Desbloquear" segun el estado vigente del cliente -
#   no confirmado en vivo todavia, ver PENDIENTE)
# - boton "Cerrar"
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'
# (el componente raiz es app-root generico de la plataforma, no sirve
# para confirmar que ESTA pantalla en particular cargo).
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, "No bloqueado" antes y
# despues de las pruebas - restaurado)
# ============================================================================
# - Leer sin N.de Cliente: boton "Leer" NO esta deshabilitado (igual que
#   RF-01) - el click dispara "Ventana de Validacion" con "Ingrese Número
#   del Cliente."
# - Cliente inexistente (probado con "1"): Ventana de Validacion con
#   "Cliente no existe."
# - El boton de accion SI cambia de texto segun el estado vigente:
#   "Bloquear" (cliente sin bloqueo) <-> "Desbloquear" (cliente con
#   bloqueo vigente) - confirmado RN-26.
# - #comentario nace DISABLED tras Leer y tiene `maxlength=50` (truncado
#   SILENCIOSO en el navegador - mismo gotcha que RF-01: un valor de 51+
#   caracteres nunca llega completo a ninguna validacion de negocio,
#   hace falta setear el value via JS para probar ese escenario de
#   verdad).
# - Click en "Bloquear"/"Desbloquear" con #comentario vacio (incluso
#   estando disabled) dispara DE INMEDIATO la Ventana de Validacion "No
#   ha escrito ningún comentario, debe ingresar alguno obligatoriamente"
#   - NO hay un primer click que solo "habilite" el campo como en RF-01;
#   este primer click YA es un intento real de confirmar, simplemente
#   rechazado por falta de comentario (que de paso deja el campo
#   habilitado para reintentar).
# - Con un comentario valido cargado, un click adicional en el mismo
#   boton puede responder con la misma Ventana de Validacion mostrando
#   "Operación realizada." - PERO esto NO se pudo confirmar como 100%
#   persistente todavia (ver PENDIENTE abajo): una corrida mostro el
#   mensaje de exito y el #comentario paso a disabled=True, pero una
#   relectura posterior en una sesion nueva mostro al cliente
#   TODAVIA "No bloqueado" - necesita re-confirmarse con mas cuidado
#   (puede ser un problema de timing del script, o un comportamiento
#   real asincrono/optimista de la pantalla que vale la pena reportar).
#
# ============================================================================
# PENDIENTE
# ============================================================================
# - Re-confirmar de forma 100% reproducible el Bloquear exitoso (ver
#   nota arriba) antes de escribir CP019/CP025/CP028/CP029/CP031/CP032/
#   CP034 con confianza.
# - Datos reales para: CP021 (cliente retirado SIN bloqueo vigente),
#   CP022 (cliente en estado no valido), CP027 (cliente de sector
#   excluido/Alumbrado Publico/suministro totalizador), CP030 (cliente
#   en estado comercial especial, + verificar el rol de sesion contra
#   SELECT codigo, descripcion, sucursal, fecha_desactivac FROM tabla
#   WHERE empresa='7' AND nomtabla='MODES5').
# ============================================================================
#


def abrir_bloqueo_reposicion(page, paso_excel=None):
    return abrir_aplicacion(page, ["Tecnico", "Bloqueo De Reconexion"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_bloqueo(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_bloqueo_si_aparece(app, frame)


def accion_bloqueo(app, frame, comentario=None):
    """Clickea el boton de accion (Bloquear/Desbloquear, cambia de texto
    segun RN-26), llenando #comentario antes si se pasa uno (solo tiene
    sentido al bloquear - Desbloquear no lo usa). Devuelve el mensaje de
    la 'Ventana de Validacion' resultante."""
    if comentario is not None:
        frame.locator("#comentario").fill(comentario)
    frame.get_by_role("button", name=re.compile(r"^\s*(Bloquear|Desbloquear)\s*$")).click()
    return cerrar_ventana_validacion_bloqueo_si_aparece(app, frame, intentos=25)


def cerrar_ventana_validacion_bloqueo_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar (confirmado en vivo: un solo chequeo tras un
    wait fijo no siempre alcanza). Si no aparece tras los reintentos,
    devuelve None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


#
# Modulo: Asignacion de Rutas a Clientes (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Asignación De Rutas A Clientes
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.Camrut)
#
# No confundir con "Traslado De Clientes" (modulos/traslado_clientes.py,
# dominio Retiro y Castigo de Clientes - app distinta) ni con "Relacion
# Sucursal - Sector - Zona" (modulos/relacion_sucursal_sector_zona.py,
# mantenedor de catalogo, no de clientes).
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente)
# - boton "Leer"
# - Solo lectura tras Leer: #nombre, #direccion, #distrito, #tarifa
# - #sectorActual, #zonaActual, #correlativoActual (solo lectura, ruta
#   vigente)
# - #sectorNuevo, #zonaNueva, #correlativoNuevo (nacen DISABLED hasta Leer
#   exitoso - EDITABLES despues, es la "Ruta Nueva" del EF)
# - boton "Descargar PDF" (siempre habilitado, no depende de backend segun
#   el EF - exportacion local de la pantalla)
# - boton "Cerrar"
# - boton "Actualizar" (CORRECCION 14/11/2026: queda HABILITADO apenas
#   Leer carga el cliente, con los 3 campos de Ruta Nueva todavia vacios
#   - NO nace deshabilitado como se penso al principio. La validacion de
#   campos obligatorios ocurre recien al clickear, no antes.)
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A. -
# tipo "Antiguo"/historial consolidado, saldoActual=473,70 DISTINTO DE
# CERO - util tambien para probar traslado de saldo)
# ============================================================================
# - Cliente 15 es del tipo "Antiguo" (RN-35): #sectorActual=30,
#   #zonaActual=340, #correlativoActual=0421, #sucursal=3200,
#   #saldoActual=473,70, #interesMes=0,00, #interesAcumulado=0,00,
#   #tarifaAntiguo=BT4. #numeroCliente tras Leer muestra "15 - 9"
#   (numero + digito verificador) y queda disabled.
# - Leer vacio: Ventana de Validacion "Debe ingresar Número de Cliente."
# - Cliente inexistente (probado con "1"): Ventana de Validacion
#   "Cliente no existe."
# - "Descargar PDF" funciona con cliente 15: descarga directa
#   "Camrut_15.pdf" (nombre = Camrut_<numeroCliente>.pdf, sin dialogo
#   de confirmacion).
# - boton "Manual" existe (confirmado en el listado de botones) pero
#   el locator `button.filter(has_text=regex)` con anclas ^$ no lo
#   encontro en un intento - usar el mismo patron que funciono en RF-01/
#   RF-02: `frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))`.
# - GOTCHA real: el click en "Descargar PDF" con `click(force=True)`
#   NUNCA dispara el evento `download` de Playwright (timeout de 30s
#   confirmado 2 veces, con capturas que muestran la pantalla
#   perfectamente normal, sin ningun error visible) - un click NORMAL
#   (sin `force=True`) sobre el mismo boton SI funciona al toque. No se
#   investigo la causa exacta (posible: el handler real necesita un
#   evento de click "de verdad" con hover/focus previos que `force=True`
#   se salta). Aplica probablemente a cualquier boton de descarga de
#   PDF/Excel en pantallas nuevas de este sprint - probar primero SIN
#   `force=True` en botones de descarga, reservar `force=True` para
#   casos donde de verdad hay un overlay tapando el elemento.
#
# ============================================================================
# CONFIRMADO EN VIVO 14/11/2026 (cliente real 3059 - LOMBARDI GALLARDO
# GLORIA, estado_cliente=5 en BD "estado comercial especial", sucursal
# 3200, ruta actual sector=15/zona=345/correlativo=0014)
# ============================================================================
# - Leer carga sin ningun rechazo (Actualizar queda habilitado, igual que
#   con cliente 15) - el cargo/puesto de la sesion DCABA_DW esta VACIO en
#   la tabla `rol` (BD Informix, verificado en vivo con el usuario), lo
#   que significa que NUNCA matchea ningun codigo de MODES5 (1-5) - por
#   eso los 9 casos "estado comercial especial SIN autorizacion" del
#   sprint (incluyendo CP054 aca) no necesitan NINGUN cambio de BD, solo
#   este cliente real.
# - Al intentar Actualizar usando la MISMA ruta actual del cliente como
#   "ruta nueva" (sector=15, zona=345, correlativo=0014): "Ventana de
#   Validacion" -> "Ruta esta asignada a otro cliente." - el backend NO
#   distingue "la ruta ya es tuya" de "la ruta es de otro", asi que esto
#   sirve igual de bien como la ruta-ya-ocupada que pide CP043, sin
#   necesitar encontrar el numero de OTRO cliente real con una ruta
#   conocida.
# - Con Nueva Ruta parcialmente llena (solo #sectorNuevo, #zonaNueva y
#   #correlativoNuevo vacios) y Actualizar: "Ventana de Validacion" ->
#   "Ingrese zona." (mensaje especifico por campo faltante, no uno
#   generico) - sirve para CP046.
# - CP038 (cliente 525, facturacion en curso): "Cliente se encuentra en
#   proceso de facturación, sírvase efectuar la modificación al termino
#   del proceso."
# - CP049 (sector incompatible con la tarifa): cliente 3059 (tarifa
#   propia) + sector destino 30/zona 340 (tarifa de cliente 15, BT4) ->
#   "Nuevo sector no puede ser asociado a la clave tarifa" - confirma que
#   3059 y 15 tienen tarifas incompatibles entre si, util dato para
#   futuros casos de este tipo.
# - Huecos de ruta confirmados DENTRO del propio sector/zona de cliente
#   3059 (sector=15/zona=345/sucursal=3200): correlativo 0016 LIBRE
#   (0014=el mismo 3059, 0015=ocupado por otro cliente real).
#
# **HALLAZGO IMPORTANTE (14/11/2026) sobre CP054 (estado comercial
# especial sin autorizacion)**: a diferencia de RF-01/RF-02 (donde
# `estado_cliente=5` dispara un rechazo generico de "cliente no
# activo/no pertenece a LDS" ANTES de llegar a la accion), en ESTA
# pantalla el Leer de 3059 carga sin ningun rechazo Y el Actualizar
# TAMBIEN se aplica normal ("Operación realizada.", confirmado moviendo
# a 3059 al correlativo 0016 libre y restaurando a 0014 despues) - la
# autorizacion MODES5 NO bloquea nada aca tampoco (cargo vacio de DACD).
# **CP054 EXPLICADO POR DESARROLLO 17/11/2026 - NO ES DEFECTO, es una
# diferencia de implementacion entre pantallas, ya trackeada
# internamente (D-06 pendiente, D-35)**: en RF-03 (y RF-04) MODES5 se
# valida contra los ROLES FUNCIONALES del usuario (tabla `funcion`,
# BD XNEAR) ADEMAS del rol personal, y solo en Modificar (el estado 5
# deja Leer libre). DACD tiene **JEFEOPCO** y **SUPCVTAS** (ambos
# figuran en MODES5), por eso queda autorizado y nunca se bloquea -
# explica por completo el "Operación realizada." observado. En
# RF-07/08/09 la comparacion es solo contra el ROL/USUARIO de sesion
# como string literal (legado `idRol(0)`) - como las descripciones de
# MODES5 son nombres de FUNCIONES (EXPLVTAS/JEFEOPCO/SUPCVTAS, no
# nombres de usuario), "DACD" nunca coincide ahi y SI se bloquea -
# coherente con el patron ya confirmado en RF-07 (CP138/CP143) y
# documentado tambien para RF-08/09. **Para ver el rechazo en RF-03
# haria falta un usuario SIN esas funciones** (Desarrollo sugirio ACR,
# ACR2, AINTE1, AINTE2 o ALAL, con acceso a SRV.CAMRUT, sobre cliente
# 3059/sucursal 3200) - credenciales que el QA no tiene (mismo patron
# que JCCB/SDC de CP016 en RF-01). **Decision del usuario: documentar
# como hallazgo explicado, no agregar a la lista de credenciales a
# pedir por ahora.** No se escribe caso con assert invertido.
#
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (CP036, clientes nucli)
# ============================================================================
# - **CP036 CONFIRMADO**: 5 clientes reales de tabla `nucli` (4050375,
#   4050364, 4050338, 4050324, 4050309 - `SELECT numero_cliente FROM
#   nucli WHERE numero_cliente NOT IN (SELECT numero_cliente FROM
#   cliente)`) cargan SIN rechazo. **GOTCHA de verificacion: los campos
#   de esta pantalla NO tienen texto de label visible, solo
#   `aria-label`** - un dump con `body.inner_text()` NO los detecta (dio
#   un falso negativo la primera vez, parecia que la pantalla no tenia
#   los campos del EF) - hay que usar `input.evaluate("el =>
#   el.getAttribute('aria-label')")` o directamente los ids reales.
#   **La pantalla SI renderiza un set de campos DISTINTO segun el tipo de
#   cliente** (confirma la logica condicional del EF): cliente "Antiguo"
#   (ej. 15) -> `#saldoActual`/`#interesMes`/`#interesAcumulado`/
#   `#tarifaAntiguo`/`#sucursal`; cliente "Nuevo"/nucli -> `#distrito`/
#   `#entreCalles`/`#cooge`/`#destinoServicio`/`#medidorPrincipal`/
#   `#tarifaNuevo` (nombres de ids CASI identicos a los del EF: Cooge,
#   Entrecalles, Destino Servicio, Caracteristica del Medidor Principal).
#   `#entreCalles`/`#cooge`/`#destinoServicio` vienen VACIOS en los 5
#   candidatos (sin dato real cargado en BD para esos 3 campos
#   puntuales), pero `#distrito` y `#medidorPrincipal` SI tienen valores
#   reales ('A'/'M') - caso escrito con **4050364** (distrito='SAN
#   VICENTE DE CAÑETE', medidorPrincipal='A', tarifaNuevo='BT5').
# - **CP057 (cambiar ruta de cliente en proceso de habilitacion) -
#   INTENTADO, sin exito todavia**: la ruta conocida libre de cliente 15
#   (sector 30/zona 340/correlativo 0002) NO sirve para ninguno de los 5
#   nucli de arriba (da "Sector no tienen atributos definidos" en 3,
#   "Nuevo sector no puede ser asociado a la clave tarifa" en 1, "Ruta no
#   corresponde a la sucursal del cliente." en 1) - cada nucli
#   probablemente pertenece a una sucursal/tarifa DISTINTA a la de
#   cliente 15 y necesita su PROPIA ruta libre real, no identificada
#   todavia.
# ============================================================================
# PENDIENTE (necesita datos/precondiciones que el cliente 15/3059 no cubren)
# ============================================================================
# - **CP040 (sin sucursal asignada) - BLOQUEADO POR FALTA DE DATO,
#   confirmado 16/11/2026**: no existe NINGUN cliente en toda la BD de
#   Pruebas con `sucursal` NULL/'0000'/vacia (confirmado exhaustivamente
#   en PR000349-SP10/RF-04 CP064 - `SELECT sucursal, COUNT(*) FROM
#   cliente GROUP BY sucursal` solo devuelve las 10 sucursales reales,
#   cada una con decenas de miles de filas). Se probo tambien un UPDATE
#   sintetico (ver CP064) que dio el mensaje GENERICO de "otra
#   sucursal", no el especifico de "intentar mas tarde" - mismo
#   enmascaramiento. Documentado como hallazgo, no se escribe caso.
# - **CP057 CONFIRMADO 16/11/2026**: cliente real `nucli` **4050338**
#   (sucursal 1000, sector=10/zona=064/correlativo=3430 - en proceso de
#   habilitacion, sin fila todavia en `cliente`) -> ruta libre real
#   dentro del mismo sector/zona: correlativo **0001** (confirmado 0
#   ocupado via `cliente`) -> "Operación realizada." -> restaurado a
#   3430 al final, verificado con 2 Leer independientes (antes/despues).
#   **OJO/CUIDADO para casos futuros con clientes nucli**: a diferencia
#   de clientes "Antiguo" normales, estos SI pueden tener una ruta ya
#   asignada (no vienen necesariamente vacios) - NO asumir que un
#   cliente nucli esta "sin ruta" sin Leerlo primero (un intento inicial
#   de solo explorar sin preguntar mutó la ruta real de 4050338 de 3430
#   a 0001 antes de notar que tenia una ruta previa real; se revirtio de
#   inmediato). La tabla real donde se guarda esta ruta NO es `cliente`
#   ni `caruta` (ambas sin fila para este cliente) - sigue sin
#   identificar, no bloqueante porque la UI misma confirma el valor.
# - **CP041 CONFIRMADO 17/11/2026** (reemplaza el hallazgo viejo de
#   abajo, que quedo OBSOLETO): Desarrollo identifico 2 causas reales
#   combinadas por las que nunca se reprodujo antes:
#   1. El servicio `camrut` (RF-03) tenia un bug real de autorizacion
#      PERLIB, corregido en el commit `d26d00e` (26/10/2026) - pero
#      Pruebas seguia corriendo la imagen VIEJA `1.0.21-qa` (sin el fix)
#      hasta que se redesplego a `1.0.24-qa` el 17/11/2026.
#   2. El criterio de "Cliente Libre" en ESTA pantalla es DISTINTO al
#      de RF-04/07/08/09: aqui se basa en que el SECTOR del cliente
#      tenga la marca Libre (tabla `tabla`/nomtabla='SECTOR',
#      `valor_alf[4,4]='S'`, ej. sector 33) - NO en `cliente.tipo_cliente`.
#      El sector 33 tiene 1165 clientes en Pruebas: 783 con
#      `tipo_cliente='6'` (NO son Libres para efectos de autorizacion,
#      el rechazo NO debe aparecer con ellos - comportamiento correcto)
#      y 382 con `tipo_cliente='7'` (SI deberian disparar el rechazo).
#      4040900 (usado en todos los intentos viejos) es `tipo_cliente='6'`
#      - por eso nunca broteo el rechazo, con razon.
#   Confirmado en vivo con cliente real **2098234** (`tipo_cliente='7'`,
#   sector 33, sucursal 3100 - mismo cliente que desbloquea CP066/132/
#   151/171 de otros RF) -> **"Usuario no autorizado para modificar
#   Cliente Libre"**.
#
# HALLAZGO VIEJO (14-15/11/2026), QUEDO OBSOLETO - ver arriba:
#   se probo con 4040900 (tipo_cliente='6', por eso nunca aplicaba) con
#   la excepcion PERLIB vigente y desactivada, sin reproducir el
#   rechazo - se penso que el chequeo no estaba implementado en ninguna
#   de las 5 pantallas del sprint, pero en realidad era una combinacion
#   de version vieja del servicio (RF-03) + cliente con el tipo
#   incorrecto (todas las pantallas). Ver tambien
#   `cambio_sucursal_clientes.py`/`mantenimiento_empleados_descuento.py`/
#   `modificacion_fecha_contrato.py`/`modificacion_direccion_reparto.py`
#   para el estado de CP066/132/151/171 con este mismo cliente real.
# - **CP048/050/052 - DECLINADOS 17-18/11/2026** (ver
#   `casos_declinados.json` del proyecto para el motivo exacto de cada
#   uno - CP050/052 necesitan JEFESUCU retirado PERO ADEMAS tienen un
#   2do bloqueo estructural -ver CP051/053 abajo-, CP048 imposible para
#   cualquier usuario porque MODS41 no tiene filas en Pruebas).
# - **CP054 - NO CONFIRMABLE, probado EXHAUSTIVAMENTE 18/11/2026
#   quitando las 3 funciones de MODES5 a la vez (ya NO es un problema
#   de credenciales)**: JEFEOPCO y SUPCVTAS retirados de DACD via el
#   aplicativo de roles (confirmado por BD) - DACD YA NO tiene NINGUNA
#   de las 3 funciones que lista MODES5 (EXPLVTAS/JEFEOPCO/SUPCVTAS). 2
#   intentos con cliente real **3059** (estado_cliente='5'): (1) mismo
#   sector/zona, solo correlativo nuevo (14->16) -> "Operación
#   realizada."; (2) cambio de sector REAL con codigo mayor y
#   tarifa-compatible (15->16, sucursal 3200) -> "Operación realizada."
#   OTRA VEZ. AMBOS mutaron realmente al cliente - revertidos por BD de
#   inmediato cada vez. **El chequeo MODES5 de esta pantalla no se
#   dispara ni siquiera sin ninguna autorizacion** - mismo patron de
#   "chequeo no implementado/no alcanzable" que PERLIB en otras
#   pantallas de este sprint (CP041/etc.). La explicacion de Desarrollo
#   ("DACD tiene las funciones, por eso no bloquea") resulto incompleta
#   - quitando las funciones, SIGUE sin bloquear. Pendiente de reportar
#   esto a Desarrollo como nuevo hallazgo (no se resuelve solo con
#   roles). JEFEOPCO/SUPCVTAS pendientes de restaurar (ya no hace falta
#   mantenerlos retirados, el resultado ya esta confirmado).
# - **CP045 CONFIRMADO 18/11/2026**: JEFEGRCL retirado de DACD via el
#   aplicativo de roles del usuario (confirmado por BD: la fila
#   `funcion`/DACD/JEFEGRCL desaparecio completa, el resto de funciones
#   de DACD -SUPEFACT/JEFEOPCO/JEFETARI/JEFECLIE/JEFEMCM- intactas).
#   Cliente real **227536** (sucursal 3100, sector 30, zona 100,
#   correlativo 5550, estado_cliente="0", clave_tarifa="0042") ->
#   Actualizar a sector 33/zona 100 -> **"Usuario no tiene acceso para
#   cambiar cliente a sector de clientes libres"** (mensaje real, calza
#   casi literal con el esperado del EF). Confirmado `--video`, sin
#   mutacion.
# - **CP072 CONFIRMADO 18/11/2026 (en este modulo por error la primera
#   vez - CP072 es en realidad RF-04/Cambio de Sucursal, NO RF-03; ver
#   `cambio_sucursal_clientes.py` para el detalle completo y el error de
#   clasificacion que se corrigio en el momento)**.
#
# **CP053 CONFIRMADO / CP051 BLOQUEADO ESTRUCTURALMENTE / CP055
# BLOQUEADO POR DATO - 18/11/2026**:
# - **CP053 CONFIRMADO**: cliente real **1438165** (sucursal 3100,
#   sector 1, estado_cliente="0") -> Actualizar a sector 11/zona 100 ->
#   **"Aún no se ha corrido borrado de facturación para el sector
#   anterior del cliente. Sector 1"** (reproducido 2 veces con clientes
#   distintos - 1438197 y 1438165, ambos sector 1 - y confirmado que NO
#   es una condicion de un cliente puntual). Confirmado con `--video`,
#   sin mutacion.
# - **CP051 BLOQUEADO ESTRUCTURALMENTE (no por credenciales - DACD YA
#   tiene JEFESUCU, la precondicion POSITIVA ya se cumple sola)**: el
#   MISMO mensaje de "borrado de facturación pendiente" aparecio con 3
#   clientes reales distintos con estado_cliente="0" (1438197/sector1,
#   1438165/sector1, **867995/sector2** - confirma que no es exclusivo
#   del sector 1) - SIEMPRE antes de llegar al chequeo de rango de dias
#   que JEFESUCU exceptua. Un 4to cliente con estado_cliente="2"
#   (1712997) tuvo exito limpio ("Operación realizada.") pero bypasea
#   AMBOS chequeos a la vez (rango de dias Y borrado pendiente), no
#   permite aislar el efecto especifico de JEFESUCU - revertido por BD
#   de inmediato (`UPDATE cliente SET sector=2, zona=100,
#   correlativo_ruta=318 WHERE numero_cliente=1712997`). No se encontro
#   ningun cliente real con estado_cliente="0" Y sin el borrado
#   pendiente en este ambiente - el chequeo de "borrado pendiente"
#   parece aplicarse a TODOS los clientes estado="0" por igual (misma
#   familia de hallazgos que "solo sector 11 tiene calendario" de
#   RF-04).
# - **CP050/052 - inicialmente con DOBLE BLOQUEO, ACTUALIZADO el mismo
#   dia tras retirar JEFESUCU de verdad**: ver seccion siguiente.
# - **CP055 BLOQUEADO POR DATO, confirmado EXHAUSTIVAMENTE**: se busco
#   por BD, en TODA la tabla `cliente` (no solo sucursal 3100 o sector
#   1), cualquier combinacion sector/zona real con 0 fila en `zontar` -
#   **0 resultados en toda la base**. Ninguna zona real alguna vez
#   asignada a un cliente carece de tarifa configurada. El unico
#   candidato posible (zona 9999) da "Ruta no corresponde a la sucursal
#   del cliente." (ruta invalida de raiz, enmascara el mensaje
#   especifico que pide el caso) - mismo patron que CP081/RF-04.
#
# ============================================================================
# CP050 CONFIRMADO / CP052 BLOQUEADO POR DATO - 18/11/2026 (JEFESUCU
# retirado de verdad via el aplicativo de roles del usuario, no solo
# intentado)
# ============================================================================
# - **JEFESUCU retirado de DACD**: a diferencia de los intentos de BD
#   bloqueados por permisos (CP016/`rol`), el usuario gestiono el retiro
#   de la funcion JEFESUCU via el aplicativo de roles que administra
#   (distinto de la BD directa) - confirmado por BD en `funcion`: la
#   fila `DACD/JEFESUCU` desaparecio COMPLETA (no solo se desactivo por
#   fecha). El resto de las funciones de DACD (JEFEGRCL, JEFEOPCO,
#   JEFETARI, JEFECLIE, JEFEMCM) quedaron intactas - sin colateral.
# - **CP050 CONFIRMADO**: cliente real **1438165** (sucursal 3100,
#   sector 1, estado_cliente="0" - el MISMO cliente que confirmo CP053)
#   -> Actualizar a sector 11/zona 100 -> esta vez, SIN JEFESUCU, salio
#   el mensaje CORRECTO (y distinto del "borrado pendiente" que lo
#   enmascaraba antes con JEFESUCU presente): **"No puede cambiar a
#   este sector porque el periodo de facturación del suministro
#   excedería el rango máximo permitido para facturar (33 Días)"**
#   (mismo mensaje real ya confirmado en CP076/RF-04). Esto demuestra
#   que el "borrado de facturación pendiente" y el chequeo de rango de
#   dias son DOS validaciones INDEPENDIENTES - con JEFESUCU presente, se
#   evalua primero el borrado (y lo bloquea ahi); sin JEFESUCU, el
#   camino de codigo es distinto y llega directo al chequeo de rango
#   (que ya no esta exceptuado). Confirmado con `--video`, sin mutacion
#   (rechazo limpio).
# - **CP052 - BLOQUEADO ESTRUCTURALMENTE, MISMA CAUSA RAIZ QUE CP051
#   (confirmado con un 2do UPDATE sintetico el mismo dia)**: no existe
#   en toda la BD ningun cliente real Maximetro+estado_cliente='0'+
#   sector<11 (misma limitacion exacta que CP077/RF-04), asi que se
#   probo con un **doble UPDATE sintetico temporal** (cliente real
#   **1438212**: `tipo_lectura` 'O'->'M' + `hifco.fecha_lectura` movida
#   a 2026-11-15 -dentro del rango valido-, ambos aprobados por el
#   usuario y revertidos de inmediato despues). Con la fecha FUERA de
#   rango dio el rechazo de rango de dias (enmascarando el chequeo de
#   tipo de medicion que pide este caso); con la fecha DENTRO del rango
#   (necesario para llegar a ese chequeo) dio el MISMO "Aún no se ha
#   corrido borrado de facturación para el sector anterior del cliente.
#   Sector 1" que bloquea CP051 - **esto confirma que el "borrado
#   pendiente" es la causa raiz UNIVERSAL de cualquier intento de
#   cambio EXITOSO en RF-03 para un cliente estado_cliente='0'**,
#   independiente de JEFESUCU, de Maximetro, o de cualquier condicion
#   especifica de un caso puntual. No es un problema de credenciales ni
#   de dato especifico de CP052 - es el mismo bloqueo estructural de
#   CP051/CP053.
# - **Nota sobre JEFESUCU**: el pedido de restauracion via el aplicativo
#   externo de roles quedo pendiente por un error de Cloudflare en ese
#   sistema (fuera de nuestro control) - JEFESUCU seguia retirado de
#   DACD durante esta investigacion de CP052 (confirmado por BD), lo
#   cual en los hechos no cambio la conclusion (el bloqueo real es el
#   borrado pendiente, no JEFESUCU).
#
# ============================================================================
# CP051 CONFIRMADO DE VERDAD / CP048 CONFIRMADO / CP052 Y CP055 CON RUTA
# CLARA (via INSERT) - 18/11/2026, tarde (2da ronda de respuesta de
# Desarrollo, Documentos/Respuestas-Ronda-Cierre-SP10.xlsx)
# ============================================================================
# HALLAZGO VIEJO (18/11, mañana) sobre "borrado de facturación
#   pendiente", QUEDO OBSOLETO (incompleto) - la busqueda propia nunca
#   encontro la tabla real porque buscaba nombres con "borrado"/
#   "proceso"+"sector"; Desarrollo dio la respuesta exacta.
#
# - **MECANISMO REAL de "borrado de facturación pendiente" (Desarrollo)**:
#   el cliente TIENE fila en la tabla `lectu` - es un chequeo via SELECT
#   directo, NO un proceso batch como se habia asumido. JEFESUCU (ya
#   vigente en DACD) salta TANTO el rango de dias COMO el calendario.
# - **CP051 CONFIRMADO DE VERDAD**: Desarrollo dio 5 clientes reales SIN
#   fila en `lectu` (estado="0", tipo="0", sector 10, sucursal 1000):
#   2268038, 2269590, 2268327, 2270586, 2262341. Probado con **2268038**
#   -> Actualizar a sector 11/zona 9/correlativo 0001 (libre,
#   tarifa-compatible con 0021) -> **"Operación realizada."** limpio -
#   exactamente lo que pide el caso (cambio fuera de rango, exceptuado
#   por JEFESUCU). Revertido por BD (sector=10/zona=1/correlativo=7786)
#   y verificado. Confirmado `--video`+Word. Sacado de
#   `casos_declinados.json`.
# - **CP048 CONFIRMADO**: Desarrollo precisa que el sector destino debe
#   ser NO facturable en sucursal '0000' Y vigente (20/24/42/51/52) - y
#   dio el script "INSERT 1" para habilitar MODS41 (que no tenia NINGUNA
#   fila en Pruebas) sobre un rol de prueba. **Ejecutado por pedido
#   explicito del usuario 18/11/2026**: `INSERT INTO tabla (...)
#   VALUES ('MODS41', '1', '0000', 7, 'SUPEFACT', ...)` - se reuso
#   `SUPEFACT` (el MISMO rol funcional que ya satisface MODS20/24 para
#   DACD) en vez de crear un rol de prueba nuevo, asi DACD queda
#   autorizado automaticamente sin tocar nada mas (fila nueva, id=107457,
#   reversible con `DELETE FROM tabla WHERE id=107457`). Probado con
#   cliente real **2269590** (otro de los 5 sin fila en `lectu`) ->
#   Actualizar a sector 20/zona 1/correlativo 0001 (libre,
#   tarifa-compatible con 0021) -> **"Operación realizada."** - exacto
#   a lo que pide el caso. Confirmado `--video`+Word, cliente revertido.
#   Sacado de `casos_declinados.json`.
# - **CP052 CONFIRMADO DE VERDAD 18/11/2026 (INSERT 3 ejecutado +
#   JEFESUCU retirado otra vez)**: ADEMAS de usar un cliente sin fila en
#   `lectu`, un cambio de tipo de medicion (Normal->Maximetro) hacia un
#   sector de codigo mayor exige calendario en `agenda1` para ESE sector
#   destino - hoy SOLO existia para el 11 (Normal). Desarrollo escribio
#   el script "INSERT 3" (calendario futuro del sector 30 -Maximetro-,
#   fecha_lectura = ultima lectura real del cliente de prueba + 20 dias,
#   bajo el minimo de 28) - **EJECUTADO**. Precondicion NEGATIVA de
#   CP052 (JEFESUCU AUSENTE) tambien satisfecha via el aplicativo de
#   roles (a diferencia de CP051, que lo necesita PRESENTE - **riesgo de
#   regresion**: con JEFESUCU retirado de nuevo, una corrida futura de
#   CP051 fallaria hasta que se restaure). Cliente real **232014**
#   (sucursal 3300, sector 20 -Normal-, zona 299, correlativo 120,
#   tarifa 0026, SIN fila en `lectu`, estado_cliente="0") -> Actualizar a
#   sector 30/zona 225/correlativo 0002 -> **"El periodo de facturación
#   del suministro NO superará el rango mínimo permitido para facturar
#   (28 Días). El cambio de ruta SE EFECTUARA. Para la facturación del
#   suministro debe de coordinar con el área de facturación"** - mensaje
#   real completo (sin recortar, verificado via `inner_text()` crudo del
#   dialogo antes de usar el helper de 1 sola linea) - el cambio SI se
#   aplico (correlativo mutado a 0002, revertido y verificado). Confirmado
#   `--video`+Word. Sacado de `casos_declinados.json`.
# - **CP077 (RF-04) - el INSERT 3 NO alcanza, problema distinto al de
#   CP052**: esta pantalla exige que el cliente sea de la MISMA sucursal
#   de la sesion (3100) - y NINGUN cliente real de sucursal 3100 tiene
#   una tarifa compatible con el sector 30 (ni con ningun otro sector
#   genuinamente Maximetro: 28/30/31/33), confirmado por BD DESPUES de
#   sembrar el calendario. El INSERT 3 resuelve la mitad del problema
#   (calendario) pero no la falta de un cliente candidato en la
#   sucursal correcta - sigue bloqueado por dato.
# - **CP055 (y CP081/RF-04) - causa raiz real distinta de lo que se
#   habia buscado, pero el INSERT 2 de Desarrollo NO alcanzo**:
#   Desarrollo aclara que la zona se valida contra `susec`
#   (sucursal+sector+zona), NO contra `cliente` - por eso la busqueda
#   exhaustiva propia (0 huecos en las 999 zonas de `zontar`) nunca iba
#   a encontrar nada, estaba mirando la tabla equivocada. Desarrollo
#   escribio el script "INSERT 2" (zona de prueba 9901 en `susec` sin
#   fila en `zontar`) - **EJECUTADO 18/11/2026** (fila nueva en `susec`,
#   3100/24/9901/7/N) pero **NO llega al mensaje esperado**: zona=9901
#   excede el rango real de `zontar` (MAX=999) y dispara el mismo
#   generico "Ruta no corresponde a la sucursal del cliente." que ya
#   daba zona=9999 antes del insert - hay una validacion de rango
#   (<=999) anterior al chequeo de zontar que el insert no evita.
#   Probado con cliente real **1095475** (sucursal 3100, sector 24 -ya
#   ahi, evita el problema de CP080 de sectores "no autorizados"-, SIN
#   fila en `lectu`, `tipo_cliente` mutado temporalmente "0"->"1" para
#   pasar `fac_sumin_valido` -que exige tipo_cliente=1 para sector24/
#   tarifa0012, combinacion inexistente en TODA la BD real-, revertido).
#   Pendiente de reportar a Desarrollo (pedir zona de prueba DENTRO de
#   1-999).
#
# **CP055/CP081/CP077 RECLASIFICADOS A "HALLAZGO (DEFECTO)" 18/11/2026
# por decision explicita del usuario** (criterio nuevo: si al ejecutar
# EXACTAMENTE lo que indico Desarrollo no se obtiene la evidencia
# correcta, se registra como hallazgo en vez de quedar "declinado"
# silenciosamente): movidos de `casos_declinados.json` a
# `casos_fallidos_confirmados.json`, con cuerpo que ejecuta el intento
# real (INSERT ya aplicado) y assert-falla mostrando el mensaje real
# obtenido en vez del esperado - mismo patron que CP121. Los 4 quedaron
# con video (CP055/081 recorridos con `--video` el mismo dia a pedido
# del usuario, tras un primer intento sin video). **CP081 tenia un
# error de documentacion que se corrigio**: un borrador anterior de su
# motivo decia que daba el mismo mensaje generico que CP055 ("Ruta no
# corresponde a la sucursal del cliente.") - el mensaje REAL, confirmado
# 2 veces en corridas independientes con video, es **"No tiene
# autorización para cambiar a esta ruta al cliente."** (DISTINTO al de
# CP055, pese a compartir el mismo INSERT 2) - vale la pena preguntarle
# a Desarrollo si camsuc tiene un chequeo de autorizacion de ruta
# independiente del de `zontar`. CP077 corrido con --video completo
# (mensaje real: "Nuevo sector no puede ser asociado a la clave
# tarifa").
#
# **CP047 CONFIRMADO 18/11/2026 (corrige la nota vieja de abajo, QUEDO
# OBSOLETA)**: a diferencia del resto del grupo, CP047 NO necesitaba
# ningun rol adicional (DACD ya cumple MODS20/24 via SUPEFACT, y
# MODS40/41 no tienen filas para nadie en Pruebas - la precondicion
# completa ya se cumplia sola). El bloqueo real era de DATO: el primer
# intento (sector 21, desactivado desde 1999) quedo enmascarado por
# "Nuevo sector no puede ser asociado a la clave tarifa" (incompatible
# con la clave_tarifa=0021 del cliente). Se cruzo por BD que sectores
# desactivados en sucursal 3100 (`tabla`/SECTOR, fecha_desactivac NOT
# NULL) tambien admiten esa clave tarifa (`fac_sumin_valido`) - unica
# interseccion: **sector 31** (desactivado desde 2017-08-01). Cliente
# real **1438164** (sucursal 3100, sector 1, clave_tarifa=0021) ->
# Actualizar a sector 31/zona 1 (zona real historica de ese sector, no
# cualquier zona - zona 100 copiada del cliente dio "Ruta no es
# válida." igual, pero por motivo de zona invalida, no de sector)/
# correlativo libre -> **"Ruta no es válida."** (mensaje real,
# reproducible 2 veces con zonas distintas - distinto del parafraseo
# del EF "el sector no es facturable", mismo patron de divergencia
# EF/mensaje real ya visto en el resto del proyecto). Sin mutacion
# (releido, ruta sin cambios).
#
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CP047 arriba: se
#   pensaba que CP047/048/050-053/055 necesitaban todos el mismo rol
#   GLOBAL de DACD + una ruta libre identica al patron de CP043 - CP047
#   en particular no necesitaba ningun rol, solo el sector/zona
#   correctos.
# ============================================================================
#


def abrir_asignacion_rutas(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Asignación De Rutas A Clientes"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_rutas(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_rutas_si_aparece(app, frame)


def actualizar_ruta(app, frame, sector="", zona="", correlativo="", nombre_captura=None, paso_excel=None):
    """Llena los 3 campos de Ruta Nueva (cualquiera puede quedar vacio,
    para probar validaciones de campo obligatorio) y clickea
    'Actualizar'. Devuelve el mensaje de la 'Ventana de Validacion'
    resultante (via cerrar_ventana_validacion_rutas_si_aparece)."""
    frame.locator("#sectorNuevo").fill(sector)
    frame.locator("#zonaNueva").fill(zona)
    frame.locator("#correlativoNuevo").fill(correlativo)
    frame.get_by_role("button", name=re.compile(r"^\s*Actualizar\s*$")).click()
    return cerrar_ventana_validacion_rutas_si_aparece(app, frame, intentos=25, nombre_captura=nombre_captura, paso_excel=paso_excel)


def cerrar_ventana_validacion_rutas_si_aparece(app, frame, intentos=6, nombre_captura=None, paso_excel=None):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar (confirmado en vivo: un solo chequeo tras un
    wait fijo no siempre alcanza). Si no aparece tras los reintentos,
    devuelve None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    if nombre_captura:
        # 19/11/2026: capturar con el dialogo ABIERTO, antes de cerrarlo
        # (si no, el Word muestra el formulario sin el mensaje de rechazo).
        capturar_paso(app, nombre_captura, paso_excel=paso_excel)
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


#
# Modulo: Cambio de Sucursal de Clientes (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Cambio De Sucursal De Clientes
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.Camsuc)
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente)
# - boton "Leer"
# - Solo lectura tras Leer: #direccion, #tarifa, #sucursalActual,
#   #sectorActual, #zonaActual, #correlativoActual
# - Un <select> de Sucursal Nueva SIN id propio en el dump (apareció como
#   input disabled sin id entre #correlativoActual y #sectorNuevo - hace
#   falta re-explorar con foco en ese combo especifico antes de escribir
#   el cuerpo real del caso)
# - #sectorNuevo, #zonaNuevo, #correlativoNuevo (nacen DISABLED hasta Leer
#   exitoso)
# - boton "Cerrar"
# - boton "Actualizar" (nace DISABLED)
#
# A diferencia de RF-03 (Asignacion de Rutas), esta pantalla NO tiene
# "Descargar PDF" - el ET aclara que la opcion de emision del formulario
# original (CAMSUC.FRM) nunca tuvo implementacion real (mostraba
# "Impresion terminada" sin generar nada), por eso no se migra.
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A. -
# sucursal "La República", DISTINTA de la del usuario DCABA_DW)
# ============================================================================
# - Leer vacio: Ventana de Validacion "Debe ingresar nro. cliente." (OJO:
#   texto distinto al de RF-01/02/03, en minuscula "nro.").
# - Cliente inexistente (probado con "1"): Ventana de Validacion
#   "Cliente no existe."
# - Cliente 15 confirma RN "SoloConsulta": al ser de otra sucursal
#   ("La República", distinta de la sesion), la Ventana de Validacion
#   muestra "Cliente no pertenece a esta Sucursal, no podrá efectuar
#   modificaciones." y el boton "Actualizar" queda DESHABILITADO (modo
#   solo consulta real, confirmado con `is_enabled()` False) - esto
#   resuelve CP062 completo.
# - "Manual" funciona con click NORMAL (sin force): descarga
#   "manual_usuario_cambio_sucursal.pdf".
# - Campos de cliente 15: #tarifa=BT4, #sucursalActual="La República",
#   #sectorActual=30, #zonaActual=340, #correlativoActual=0421.
#
# ============================================================================
# CONFIRMADO EN VIVO 14/11/2026
# ============================================================================
# - **CP067** (cliente 525, facturacion en curso): "Cliente se encuentra
#   en proceso de facturación, sírvase efectuar la modificación al
#   termino del proceso." - este chequeo tiene PRIORIDAD sobre el de
#   "otra sucursal" de abajo (525 da este mensaje, no el de sucursal).
# - Selector real del combo "Sucursal Nueva" identificado: `#sucursalNueva`
#   (ng-zorro `nz-select` con `nzshowsearch`). El boton "Actualizar" nace
#   DISABLED (a diferencia de RF-03) y solo se habilita cuando este combo
#   tiene una seleccion valida.
#
# ============================================================================
# **HALLAZGO VIEJO (14/11/2026), QUEDO OBSOLETO el 16/11/2026 - ver
# seccion siguiente.** Se habia documentado que el Leer de esta pantalla
# rechaza con "Cliente no pertenece a esta Sucursal..." a CUALQUIER
# cliente real que no este en la sucursal de la sesion, y que DCABA_DW
# nunca resolvia a una sucursal real (solo 0000/0022/9100 sinteticas).
# Eso sigue siendo cierto EN SI MISMO (es el comportamiento real de la
# pantalla, confirma CP062), pero la premisa de que "DCABA_DW nunca
# resuelve a sucursal real" era una conclusion vieja que una consulta
# BD fresca demostro FALSA - ver abajo. Leccion: no aceptar un "bloqueo
# estructural permanente" de la memoria sin re-verificarlo con una
# consulta nueva primero.
# ============================================================================
# RUPTURA DEL BLOQUEO - CONFIRMADO EN VIVO 16/11/2026
# ============================================================================
# El area de DCABA_DW (23510) SI resuelve a una sucursal real via el
# join `rol.area -> sucar.area -> sucur.sucursal`:
# ```sql
# SELECT r.area, sc.sucursal, su.descripcion
#   FROM rol r
#   LEFT JOIN sucar sc ON sc.area = r.area
#   LEFT JOIN sucur su ON su.sucursal = sc.sucursal
#  WHERE r.rol = 'DACD'
# ```
# -> **area=23510, sucursal=3100, descripcion="Chacarilla"** (sucursal
# REAL, no sintetica). Clientes reales confirmados en sucursal 3100:
# **400198, 1280938, 807980, 574822, 1438211**. Probado con **400198**
# (tarifa=BT5, sectorActual=01, zonaActual=100, correlativoActual=3310):
# Leer carga limpio, SIN el rechazo de "otra sucursal", y el combo
# `#sucursalNueva` SI se habilita.
#
# Nuevos helpers reusables: `actualizar_sucursal(app, frame, sucursal=,
# sector=, zona=, correlativo=)` (selecciona el combo nz-select
# `#sucursalNueva` por texto EXACTO, llena Sector/Zona/Correlativo
# Nuevo, clickea Actualizar, resuelve 1 o 2 dialogos en cadena) y
# `_ultimo_mensaje_sucursal()`. El boton "Actualizar" SI esta habilitado
# tras un Leer exitoso (la validacion ocurre al clickear, no antes -
# corrige lo documentado antes).
#
# Combo real `#sucursalNueva` (10 sucursales reales + 2 entradas
# sinteticas de pruebas viejas): Cañete, Chacarilla, Chorrillos, Chosica,
# La República, Miraflores, Pedro Miotta, San Bartolo, San Juan, Santa
# Anita.
#
# **CP060/070/073/084/075 CONFIRMADOS** (cliente 400198):
# - CP060: Leer limpio, datos Actuales correctos.
# - CP070: sucursal nueva = misma que la actual -> "Seleccione sucursal
#   distinta a la Actual."
# - CP073: Actualizar sin elegir sucursal -> "Seleccione sucursal."
# - CP084: mismo rechazo de CP070 + releer confirma CERO cambios
#   parciales (Sucursal/Sector/Zona/Correlativo Actual intactos).
# - CP075: destino sector=2/zona=300 ("La República") -> "NO se ha
#   ingresado calendario de facturación del siguiente periodo de
#   facturación para nuevo sector" - este sector NO tiene calendario de
#   facturacion del siguiente periodo configurado.
#
# **CP069/CP071 CONFIRMADOS 17/11/2026** (reemplaza la conclusion vieja
# de abajo, QUEDO OBSOLETA). Desarrollo dio la query real del backend
# (`DOCamsuc.ObtenerCalendarioFacturacion`):
# ```sql
# SELECT FIRST 1 c.estado_cliente, a.fecha_lectura, h.fecha_lectura, a.fecha_proceso
#   FROM agenda1 a, cliente c, hifco h
#  WHERE c.numero_cliente = <cliente> AND a.sector = <sector nuevo>
#    AND a.fecha_proceso > TODAY AND a.sucursal = '0000'
#    AND h.numero_cliente = c.numero_cliente AND h.corr_facturacion = c.corr_facturacion
# ```
# Solo se evalua cuando el sector nuevo es MAYOR que el sector actual.
# El mensaje de "sin calendario" sale si no hay fila: o `agenda1` no
# tiene ese sector con fecha futura en sucursal='0000', o el cliente no
# tiene fila en `hifco` para su `corr_facturacion` actual (asi se
# explica por que 400198 -sin fila en hifco- seguia fallando pese a
# elegir un sector con calendario). **En Pruebas (17/11/2026) SOLO el
# sector 11 tiene `fecha_proceso` futura** (17/12/2026) - sucursal real
# de ese sector/zona 721 es **Santa Anita** (sucursal 5100, confirmado
# via `sucur.descripcion`). Clientes reales con sector<11 Y fila en
# `hifco`: **574822** (usado en CP069: cambio exitoso a Santa Anita/
# sector 11/zona 721/correlativo 0001 -> "Operación realizada."; el
# cliente dejo de pertenecer a la sesion tras el cambio -release en modo
# solo-consulta- asi que la restauracion se hizo con un **UPDATE directo
# por BD** en vez de por la UI, aprobado explicitamente por el usuario)
# y **1438211** (usado en CP071: mismo sector/zona pero correlativo 4,
# YA OCUPADO por otro cliente real -> "Ruta esta asignada a otro
# cliente.", sin mutacion).
#
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver arriba: se probo
#   sector 2/zona 300 con cliente 400198 (sin fila en hifco) y un
#   INSERT sintetico en `fac_rt_proceso`/`fac_rt_proceso_det` que
#   resulto ser la tabla EQUIVOCADA - la real es `agenda1`+`hifco`.
#
# **CP076/CP083 CONFIRMADOS 17/11/2026 - mecanismo del rango de dias
# RESUELTO** (reemplaza la nota vieja de "AUN PENDIENTES"). El rango
# real es `insta.per_min_factu`/`per_max_factu` (28-33 dias, mismo tipo
# de medicion) contra `agenda1.fecha_lectura - hifco.fecha_lectura`,
# PERO el backend solo lo aplica si `cliente.estado_cliente='0'`
# (mayoria real, 1.4M filas) - con `estado_cliente='2'` (574822,
# 1438211 entre otros, 107K filas) el chequeo NO se evalua, lo que
# explica por que CP069/CP071 (con esos 2 clientes) nunca lo dispararon
# pese a brechas de 23/11 anos:
# - **CP076**: cliente real **1438197** (`estado_cliente='0'`,
#   `hifco.fecha_lectura`=2026-07-02, `corr_facturacion`=271, SIN
#   mutacion) -> cambio a Santa Anita/sector 11/zona 721 -> "No puede
#   cambiar a este sector porque el periodo de facturación del
#   suministro excedería el rango máximo permitido para facturar (33
#   Días)" (brecha real de 167 dias contra el calendario de sector 11,
#   2026-12-16).
# - **CP083**: cliente real **1219724** (`estado_cliente='2'`,
#   saldo_actual=3029.96, sucursal 3100/sector 1/zona 105/correlativo
#   3395) -> cambio a Santa Anita/sector 11/zona 721/correlativo 0003 ->
#   "Operación realizada." (bypasa el chequeo por su `estado_cliente`) ->
#   BD confirma `saldo_actual`=3029.96 intacto (traslado de saldo
#   verificado). Mismo patron irreversible-por-UI de CP069 - revertido
#   por UPDATE directo de BD, 2 veces (exploracion + corrida final).
# - **CP078 CONFIRMADO** con UPDATE sintetico temporal sobre
#   `hifco.fecha_lectura`: cliente real **1438229** (`estado_cliente='0'`,
#   `tipo_lectura='O'`, sucursal 3100/sector 1/zona 100/correlativo 3554)
#   -> fecha movida de 2026-07-02 a 2026-11-15 (31 dias, dentro de
#   28-33) -> "Operación realizada." SIN advertencias. Revertidas ambas
#   mutaciones (ubicacion + fecha) por BD, correlativo original 3554
#   recuperado del historico real `modif` (codigo_modif=2,
#   `011003554`->`117210014`, formato sector(2)+zona(3)+correlativo(4)).
# HALLAZGO VIEJO (16/11/2026) sobre CP077, QUEDO OBSOLETO - ver CP077
#   CONFIRMADO mas abajo: se creia que faltaba un cliente real con
#   `tipo_lectura='M'` AND `estado_cliente='0'` AND `sector<11` a la vez;
#   la causa real resulto ser otra (incompatibilidad de TARIFA, no de
#   estado_cliente).
#
# **CP077 CONFIRMADO COMO BLOQUEADO ESTRUCTURALMENTE 18/11/2026 (sin
# necesidad de mutar nada)**: pide un cliente con suministro Normal
# cambiando a un sector destino "tipo Maximetro". Los sectores
# genuinamente Maximetro en Pruebas (33, 34, 28 - 100% de sus clientes
# reales son `tipo_lectura='M'`) solo aceptan, segun `fac_sumin_valido`,
# las tarifas 0033/0034/0038/0042/0054 - y se confirmo por BD que **en
# TODA la plataforma**, el 100% de los clientes con esas tarifas son
# TAMBIEN `tipo_lectura='M'`. Ningun cliente Normal puede tener una
# tarifa compatible con un sector genuinamente Maximetro - el chequeo de
# tarifa rechaza ANTES de llegar al chequeo de tipo de medicion que pide
# este caso, para cualquier cliente real de este ambiente. Un intento
# adicional con cliente real **98** (Normal, sector 10) moviendose al
# sector 11 (el unico con calendario real, pero NO genuinamente
# Maximetro: 85971 'O' vs solo 4 'M') con `hifco.fecha_lectura` movido
# temporalmente (UPDATE sintetico, aprobado y revertido) a 11 dias del
# calendario (por debajo del minimo de 28) dio **bloqueo DURO** ("el
# periodo de facturación del suministro no superaría el rango mínimo
# permitido para facturar (28 Días)"), no la advertencia que pide el
# caso - confirma que sector 11 tampoco es un destino valido para este
# escenario. Movido a `casos_declinados.json`.
#
# **CP079 (documento de venta) - 3 intentos reales SIN CONFIRMAR, LUEGO
# RECLASIFICADO A "NO ES DEFECTO" 17/11/2026 (corrige un ERROR PROPIO,
# ver abajo)**: `tabla` (nomtabla='SECTOR') tiene un campo `valor_alf`
# (string empaquetado de 14 posiciones S/N por sucursal+sector) - el
# indicador real, confirmado por Desarrollo en **posicion 6** (no las
# posiciones 14/1 que se probaron a ciegas antes de tener la respuesta).
# Sectores reales con 'N' (identico en toda sucursal): 20, 24, 42, 51,
# 52. Cliente real 1443297 (sucursal 3100, sector 20, ya "N") -> intento
# de cambio -> "Operación realizada." sin rechazo.
#
# **ERROR PROPIO IDENTIFICADO Y CORREGIDO**: se habia concluido "DACD
# NO figura en `tabla` nomtabla IN ('MODS20','MODS24')" tratando esto
# como la precondicion de rol ya cumplida para ver el RECHAZO - este
# razonamiento esta MAL. El mecanismo real (confirmado por Desarrollo
# para CP045/CP054, y explicitamente para CP079 - "exige la funcion
# MODS20 o MODS24, ver la respuesta de catalogos MODS") compara la
# descripcion del catalogo ("SUPEFACT") contra los roles FUNCIONALES
# del usuario (tabla `funcion`, BD XNEAR/dbtecnica) - NO contra si el
# nombre de usuario aparece literal en `tabla`. **DACD SI tiene la
# funcion SUPEFACT** (confirmado por BD:
# `SELECT rol, rol_a, fecha_desde, fecha_hasta FROM funcion WHERE
# rol='DACD' AND TRIM(rol_a)='SUPEFACT'` -> vigente desde 2025-12-03
# hasta 2050), por lo que DACD SI esta autorizado - el "Operación
# realizada." observado es el comportamiento CORRECTO, no un defecto.
# **Se habia registrado por error en `casos_fallidos_confirmados.json`
# como "defecto real confirmado"** (con un assert escrito para fallar a
# proposito) - revertido: registro eliminado de ese archivo, movido a
# `casos_declinados.json` (mismo patron que CP045/CP054 - sustentado por
# Desarrollo, necesitaria un usuario sin la funcion SUPEFACT como ACR,
# ACR2, BAOC, BRLB o CAVI3 para ver el rechazo, credenciales que el QA
# no tiene), evidencia vieja borrada (`CP079/` + el CSV que lo marcaba
# FALLO). **Leccion para la proxima vez**: antes de concluir "el rol de
# la sesion no figura en el catalogo" para CUALQUIER mecanismo de
# autorizacion de este tipo (MODS2x, MODES5, etc.), verificar
# `funcion.rol_a` del usuario de sesion directamente por BD - NUNCA
# asumir a partir de si el NOMBRE DE USUARIO aparece como valor literal
# en `tabla` (ese es el mecanismo de RF-07/08/09, no el de RF-03/04).
#
# **CP079 CONFIRMADO DE VERDAD 18/11/2026 (prueba NEGATIVA real, cierra
# el ciclo completo)**: SUPEFACT retirado de DACD via el aplicativo de
# roles del usuario (confirmado por BD, sin fila - resto de funciones
# intactas). Mismo cliente real **1443297** (sucursal 3100, sector 20,
# ya "N" en documento de venta) -> intento de cambio -> esta vez SI dio
# **"Usuario no tiene autorización para cambiar cliente desde sector
# 20"** (mensaje real, calza con lo que predijo Desarrollo). Confirmado
# `--video`, sin mutacion (releido, Sucursal/Correlativo Actual
# intactos). Esto CIERRA el ciclo: la reclasificacion del 17/11 (DACD
# CON SUPEFACT = autorizado = comportamiento correcto) y esta
# confirmacion del 18/11 (DACD SIN SUPEFACT = no autorizado = rechazo
# correcto) son consistentes entre si y con la explicacion de
# Desarrollo - el mecanismo esta 100% validado en ambos sentidos.
# Eliminado de `casos_declinados.json`.
#
# **CP066 CONFIRMADO 17/11/2026 (hallazgo colateral de investigar
# CP079)**: el intento 3 de arriba revelo un cliente real (**2098234**,
# sucursal 3100, sector 33 "Clientes Libres") que SI dispara "Cliente
# Libre. Sólo puede ser modificado por el Area de Grandes Clientes" -
# contradice la conclusion vieja ("ningun cliente Libre real en
# sucursal 3100"). Precondicion de PERLIB para DACD ya estaba vencida
# (`fecha_desactivac` en el pasado) - sin mutar nada, solo Leer.
# CP082 ya esta cerrado por otra razon (interseccion de datos, ver
# abajo).
#
# HALLAZGO VIEJO (17/11/2026) sobre CP082, QUEDO OBSOLETO - ver CP082
#   CONFIRMADO mas abajo: se habia concluido "bloqueado por interseccion
#   de datos (0 clientes con estado_cliente=5 AND sucursal=3100)" y se
#   dejo ahi, sin buscar una alternativa reversible.
#
# HALLAZGO VIEJO (18/11/2026, tarde) sobre CP082, QUEDO OBSOLETO (ERROR
#   PROPIO) - ver CP082 RETRACTADO mas abajo: se habia marcado CP082
#   como "CONFIRMADO" con un A/B (cliente 98, sector 11/zona 100/
#   correlativo 0001, estado_cliente "0" vs "5") que parecia mostrar un
#   rechazo real ligado al estado - result FALSO POSITIVO, ver abajo.
#
# **CP082 RETRACTADO 18/11/2026 (respuesta nueva de Desarrollo
# contradijo la confirmacion de arriba - correctamente)**: Desarrollo
# dijo "mismo chequeo MODES5 que CP054 (BOCamsuc.cs:338), se espera el
# mismo resultado [no bloquea]; no se probó en la aplicación". Se
# repitio el A/B con un cliente totalmente NUEVO (**1430923**, sucursal
# 3100, sector 5, zona 105, correlativo 4130, tarifa 0021) y un destino
# DISTINTO (sector 1/zona 100/correlativo 0020, sector MENOR para evitar
# el chequeo de calendario) - el MISMO mensaje generico ("Ruta no
# corresponde a la nueva sucursal del cliente.") aparecio con
# `estado_cliente="0"` Y con `"5"` - **prueba que ese mensaje NO depende
# del estado del cliente**, el A/B original (cliente 98) tenia algun
# otro problema no identificado con esa ruta especifica que coincidio
# por casualidad con el cambio de estado. Desarrollo tenia razon: CP082
# comparte el MISMO problema de credenciales que CP054 (MODES5 tiene 5
# funciones, DACD conserva JEFECLIE/SUPEFACT de baja pero no filtradas),
# no es un chequeo faltante ni un defecto. **LECCION**: un A/B con UNA
# sola ruta/cliente no alcanza para aislar una variable - repetir con un
# segundo cliente/destino independiente antes de dar una confirmacion
# por buena, sobre todo si el mensaje obtenido es generico (no menciona
# el concepto especifico que pide el caso, como "autorizacion").
#
# **GOTCHA de testing confirmado en el camino (aplica a CUALQUIER caso
# de esta pantalla)**: intentar un cambio de ruta dentro del MISMO
# sector de origen (solo correlativo distinto, sin cambiar de sector)
# SIEMPRE da el mensaje generico "Ruta no corresponde a la nueva
# sucursal", independiente del estado del cliente - esta pantalla exige
# un cambio de SECTOR real para completar la operacion, no solo de
# correlativo. Pero el mismo mensaje generico TAMBIEN puede aparecer por
# otras razones no identificadas (ver CP082 arriba) incluso con un
# cambio de sector genuino - probarlo SIEMPRE con al menos 2 clientes/
# destinos independientes antes de atribuirle un significado especifico
# a este mensaje en particular.
#
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CP072 CONFIRMADO mas
#   abajo: se creia que sector 33 (Clientes Libres) solo admitia
#   tarifas "TD1/MT1" (nombres de tarifa, no la clave real que valida
#   el sistema) - Desarrollo aclaro despues que la clave real es
#   0033/0034/0038/0042/0054 (via `fac_sumin_valido`), con clientes
#   reales compatibles en sucursal 3100 (227536, 1903059, 1677475,
#   685858, 404406).
#
# **CP072 CONFIRMADO 18/11/2026 (RF-04 - CU-09, NO RF-03; se habia
# confundido con CP045/RF-03 por compartir el mismo mecanismo MODS33/
# JEFEGRCL, y un 1er intento uso por error las funciones de RF-03
# -abrir_asignacion_rutas/actualizar_ruta- en vez de las de esta
# pantalla; ese intento erroneo se descarto, evidencia borrada)**:
# JEFEGRCL retirado de DACD via el aplicativo de roles del usuario
# (confirmado por BD, resto de funciones de DACD intactas). Cliente
# real **685858** (sucursal 3100, sector 30, zona 108, correlativo
# 1045, estado_cliente="0", clave_tarifa="0042") -> Actualizar a
# Santa Anita (sucursal real que admite sector 33)/sector 33/zona 700
# (zona real de ese sector ahi) -> **"Rol no tiene acceso para
# modificar a sector 33"** (mensaje real, distinto del de CP045/RF-03
# que usa otra redaccion para el mismo concepto - cada pantalla tiene
# su propio texto). Confirmado `--video`, sin mutacion (Sucursal/
# Correlativo Actual intactos tras el rechazo).
# ============================================================================
# PENDIENTE
# ============================================================================
# - CP069/071/076/078/083/066: CONFIRMADOS (ver seccion de arriba y
#   CP066 mas abajo, reclasificado 17/11/2026), no cuentan como
#   pendientes. CP077/080/081/082: siguen bloqueados por dato (ver
#   arriba) - no cuentan como pendientes reales, ya investigados a
#   fondo. **CP080 ademas probado con una mutacion GLOBAL temporal**
#   (desactivar `tabla` id=4693, sector 11/sucursal 3100,
#   `fecha_desactivac` en el pasado) - no tuvo efecto, revertido de
#   inmediato.
# - **CP079 CONFIRMADO DE VERDAD 18/11/2026** (ver detalle completo
#   arriba, prueba negativa real con SUPEFACT retirado) - no cuenta
#   como pendiente, eliminado de `casos_declinados.json`.
# HALLAZGO VIEJO (18/11/2026, mañana) sobre CP080, QUEDO OBSOLETO - ver
#   CP080 CONFIRMADO DE VERDAD mas abajo: se habia concluido "100%
#   estructural, sin forma de aislar el mensaje sin mutar `agenda1`" -
#   en realidad SI se pudo aislar, sembrando una fila NUEVA (no
#   modificando ninguna existente) en esa misma tabla, tal como
#   sugirio Desarrollo.
#
# **CP080 CONFIRMADO DE VERDAD 18/11/2026 (reemplaza el hallazgo
# "100% estructural" de la mañana)**: se identifico que el sector **34**
# NO tiene fila en `tabla`/SECTOR para la sucursal 3100 (si para
# 0000/1000/0022) - candidato real a "sector no autorizado para la
# sucursal". Se sembro a mano por BD (fuera del script, aprobado por el
# usuario) una fila NUEVA y TEMPORAL en `agenda1` (sucursal='0000',
# sector=34, fecha_proceso futura 2026-12-17, copiando el patron real de
# las filas historicas de ese mismo sector) para satisfacer el chequeo
# de calendario - exactamente la sugerencia textual de Desarrollo ("es
# dato nuevo, no modifica configuracion compartida"). Con esa fila
# presente, cliente real **13834** (sucursal 3100, sector 5, zona 193,
# correlativo 21, clave_tarifa=0082, `estado_cliente='2'`) -> Actualizar
# a sector 34/zona 100/correlativo 0001 -> **"No tiene autorización para
# cambiar a esta ruta al cliente."** (mensaje real, rechazo genuino, NO
# "Operación realizada." como en los 2 intentos previos). Confirmado
# `--video` + Word, sin mutacion real del cliente (correlativo intacto:
# 21). La fila de `agenda1` se borro apenas termino la corrida - **OJO:
# sin esa fila, una corrida futura de este caso vuelve a enmascarar con
# el mensaje generico de "calendario no ingresado para nuevo sector"**;
# si se necesita reproducir el mensaje especifico otra vez, hay que
# repetir el INSERT/DELETE manual por BD (NUNCA automatizarlo dentro del
# .py: `agenda1` es tabla compartida, no un dato propio del cliente).
# Eliminado de `casos_declinados.json`.
# - CP065: SUSTENTADO (ver seccion siguiente) - no cuenta como pendiente
#   real. CP064 CONFIRMADO, ver abajo.
# ============================================================================
# CP064 CONFIRMADO 17/11/2026 (corrige la nota vieja de abajo, QUEDO
# OBSOLETA) / CP065 CERRADO (declinado)
# ============================================================================
# - **CP064 CONFIRMADO**: Desarrollo aclaro la causa real del intento
#   fallido de 16/11 - la condicion real es sucursal **vacia/en
#   blanco**, NO `'0000'` (esa SI es una sucursal valida real, la
#   "central" - por eso el UPDATE viejo a '0000' nunca disparaba el
#   mensaje especifico, caia en el generico de "otra sucursal").
#   `cliente.sucursal` es NOT NULL en Pruebas (ninguna fila en blanco de
#   forma natural), asi que hace falta un UPDATE sintetico a blanco
#   (`sucursal=''`, Informix la pad-ea a 4 espacios) - probado con
#   cliente real **807980** (sucursal 3100, sin uso en otro caso de este
#   sprint), aprobado por el usuario, revertido a `'3100'` de inmediato
#   despues -> **"Cliente momentáneamente no tiene sucursal asignada.
#   Intente posteriormente."** (confirma tambien el mensaje exacto para
#   CP040 de RF-03, mismo texto).
#
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver arriba: se probo
#   UPDATE a sucursal='0000' (cliente 1280938) pensando que ese era el
#   valor "sin sucursal", dio el rechazo generico de "otra sucursal" en
#   vez del especifico - la causa real era que '0000' es una sucursal
#   VALIDA, no el valor correcto a usar.
# - **CP065 SUSTENTADO POR DESARROLLO 18/11/2026 (no es defecto, no
#   hace falta mutar DACD)**: la matriz exige un usuario de sesion cuya
#   sucursal configurada sea "0000" - Desarrollo confirmo que la
#   sucursal de sesion sale de `rol.area` + `sucar.sucursal` (BD
#   `clientes`), y que SI existen usuarios reales con `sucar.sucursal`
#   ='0000' SIN tocar DACD: areas 1100, 20010, 20030, 20900, 20910
#   (192 areas en total, empresa 7). Usuarios vigentes con acceso a
#   SRV.CAMSUC en el area 20900 (sucursal 0000): **EBGV y WCG2** - con
#   ellos "Leer no queda en 'solo consulta'" (confirma el escenario
#   POSITIVO exacto que pide CP065). Credenciales que el QA no tiene
#   (mismo patron que JCCB/SDC de CP016, ACR/ACR2/etc. de CP045/054) -
#   movido a `casos_declinados.json`, no se mutara el area de DACD (la
#   vieja preocupacion de "tabla GLOBAL, riesgo de romper otro
#   proyecto" sigue vigente como motivo para NO tocar DACD, pero ya no
#   es necesaria porque Desarrollo dio una alternativa sin tocarlo).
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CP066 CONFIRMADO
#   mas arriba: se creia que de los 5 clientes reales conocidos en
#   sucursal 3100 (400198, 1280938, 807980, 574822, 1438211) NINGUNO era
#   sector 33, por lo que no habia forma de aislar el mensaje. La
#   investigacion de CP079 (17/11/2026) encontro un 6to cliente real en
#   sucursal 3100 (2098234, sector 33) que SI confirma el caso.
# - **CP074 CONFIRMADO**: cliente 400198 (tarifa BT5) -> destino sector
#   33 (Clientes Libres, solo admite TD1/MT1) -> "Nuevo sector no puede
#   ser asociado a la clave tarifa", sin cambios tras releer.
# **CP072 CONFIRMADO**: ver seccion dedicada mas arriba (reemplaza esta
#   nota vieja, que se basaba en la tarifa equivocada "TD1/MT1" -
#   Desarrollo aclaro que la clave real es 0033/0034/0038/0042/0054, con
#   clientes compatibles reales en sucursal 3100 que no estan en sector
#   33, lo que si permitio aislar el rechazo).
# ============================================================================
#


def abrir_cambio_sucursal(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Cambio De Sucursal De Clientes"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_sucursal(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_sucursal_si_aparece(app, frame)


def actualizar_sucursal(app, frame, sucursal=None, sector="", zona="", correlativo="", nombre_captura=None, paso_excel=None):
    """Selecciona la Sucursal Nueva (combo nz-select, click + texto
    exacto) y llena Sector/Zona/Correlativo Nuevo, luego clickea
    'Actualizar'. Puede aparecer UN SOLO dialogo (validacion de campos
    antes de confirmar) o DOS en cadena (Confirmacion -> Ventana de
    Validacion) - mismo patron que el resto de los modulos de este
    sprint. Devuelve el mensaje final."""
    if sucursal:
        frame.locator("#sucursalNueva").click()
        app.wait_for_timeout(500)
        frame.get_by_text(sucursal, exact=True).click()
        app.wait_for_timeout(300)
    if sector:
        frame.locator("#sectorNuevo").fill(sector)
    if zona:
        frame.locator("#zonaNuevo").fill(zona)
    if correlativo:
        frame.locator("#correlativoNuevo").fill(correlativo)
    frame.get_by_role("button", name=re.compile(r"^\s*Actualizar\s*$")).click()
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    texto1 = None
    for _ in range(25):
        if aceptar.count() and aceptar.last.is_visible():
            texto1 = frame.locator("body").inner_text()
            break
        app.wait_for_timeout(400)
    if texto1 is None:
        return None
    if "¿Está seguro" in texto1:
        aceptar.last.click(force=True)
        texto2 = None
        for _ in range(30):
            app.wait_for_timeout(400)
            actual = frame.locator("body").inner_text()
            if actual != texto1 and "Ventana de Validaci" in actual:
                texto2 = actual
                break
        if texto2 is None:
            return None
        if nombre_captura:
            capturar_paso(app, nombre_captura, paso_excel=paso_excel)
        aceptar.last.click(force=True)
        app.wait_for_timeout(600)
        return _ultimo_mensaje_sucursal(texto2)
    if nombre_captura:
        # 19/11/2026: capturar con el dialogo ABIERTO, antes de cerrarlo.
        capturar_paso(app, nombre_captura, paso_excel=paso_excel)
    aceptar.last.click(force=True)
    app.wait_for_timeout(600)
    return _ultimo_mensaje_sucursal(texto1)


def _ultimo_mensaje_sucursal(texto):
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def cerrar_ventana_validacion_sucursal_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar (confirmado en vivo: un solo chequeo tras un
    wait fijo no siempre alcanza). Si no aparece tras los reintentos,
    devuelve None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


#
# Modulo: Reincorporacion de Clientes Retirados (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Reincorporacion De
#   Clientes Retirados (OJO: el EF la llama "Asignacion de Clientes
#   Reincorporados" pero el nombre real del menu es "Reincorporacion De
#   Clientes Retirados")
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.CliRein)
#
# Acceso inicialmente bloqueado para DCABA_DW y SCASTI_DW (falta el rol
# LUZRETIC, ver CONO-0023) - CONFIRMADO RESUELTO 13/11/2026 tras una
# correccion de configuracion de roles pedida al usuario (ver CONO-0025).
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM) - es la unica de las 9
# pantallas del sprint con DOS clientes en pantalla a la vez (el
# reincorporado que se consulta y el retirado que se asocia/desasocia):
# - #numeroCliente (N.° de Cliente - el cliente REINCORPORADO/actual)
# - boton "Leer"
# - #nombre, #direccion (del cliente reincorporado, solo lectura)
# - #numeroClienteRetirado (nace DISABLED - dato del Cliente Retirado a
#   asociar)
# - #nombreRetirado, #direccionRetirado (EDITABLES desde el inicio, no se
#   desactivan - revisar si son realmente de entrada o deberian ser solo
#   lectura tras buscar el retirado)
# - #saldoActual (EDITABLE desde el inicio - raro para un dato que
#   debería ser de solo lectura, re-explorar)
# - boton "Cerrar"
# - boton "Desasociar" (nace DISABLED)
# - boton "Modificar" (nace DISABLED)
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A.)
# ============================================================================
# - Leer vacio: Ventana de Validacion "Ingrese Número del Cliente."
# - Cliente inexistente (probado con "1"): Ventana de Validacion
#   "Cliente no existe.", campos #nombre/#direccion quedan vacios.
# - Cliente 15 confirma CP087 (no candidato): Ventana de Validacion
#   "Cliente no es candidato a reincorporación." - cliente 15 NO sirve
#   para los casos que necesitan un candidato real (CP085, CP088, CP091,
#   CP093-098), necesitan otro N.de Cliente.
# - "Manual" funciona con click NORMAL (sin force): descarga
#   "manual_usuario_clientes_reincorporados.pdf".
#
# ============================================================================
# CONFIRMADO EN VIVO 14/11/2026 (par real de BD, tabla `clire`:
# numero_cliente=209 con cliente_traspaso=1399472 ya asociado desde
# 2002-03-08)
# ============================================================================
# - El INSUMO de abajo (hipotesis del manual) se confirmo CORRECTO en
#   vivo: Leer el cliente activo (1399472) trae automaticamente los
#   datos del Retirado YA asociado (#numeroClienteRetirado="209",
#   #nombreRetirado="EL PALOMINO JOSE") sin ninguna accion extra -
#   resuelve CP088.
# - **"Modificar" NO se habilita con un `fill()` normal de
#   #numeroClienteRetirado** - hace falta un evento adicional (`.press
#   ("Tab")` tras el fill, o cualquier blur) para que Angular detecte el
#   cambio y habilite el boton. Sin esto, "Modificar" queda disabled
#   indefinidamente (timeout de 30s al clickearlo).
# - Flujo real de "Desasociar" (boton siempre visible si hay un retirado
#   asociado): dialogo "Confirmación" / "¿Está seguro de la
#   desasociación?" (Cancelar/Aceptar) -> si Aceptar, segundo dialogo
#   "Ventana de Validación" / "Operación realizada." - mismo patron de 2
#   dialogos en cadena que RF-09. Cancelar NO dispara el segundo dialogo
#   y no cambia nada (confirmado: el retirado asociado permanece igual).
# - Flujo real de "Modificar" (asociar un retirado via
#   #numeroClienteRetirado): mismo patron de 2 dialogos - "¿Está seguro
#   de las modificaciones?" -> "Operación realizada." si se confirma; si
#   se cancela, el campo #numeroClienteRetirado vuelve a quedar vacio al
#   releer (no se aplico nada).
# - Ciclo completo confirmado reversible: Desasociar (209 se
#   desvincula) -> Asociar de nuevo escribiendo "209" en
#   #numeroClienteRetirado + Modificar -> vuelve a quedar 209 asociado,
#   identico al estado original real.
#
# ============================================================================
# PENDIENTE
# ============================================================================
# - CP085 (candidato valido - cliente ACTIVO sin retirado asociado
#   todavia pero que SI matchea un candidato real), CP086 (en
#   facturacion), CP091 (asociacion inconsistente CLIRE/NUCLI), CP093
#   (retirado ya traspasado A OTRO cliente - necesita un TERCER cliente
#   activo distinto de 1399472 que intente asociarse al mismo retirado
#   209), CP094 (retirado inexistente) - todos necesitan un segundo/
#   tercer candidato real de BD, el par 209/1399472 ya esta "consumido"
#   como activo-retirado 1:1 para las demas pruebas.
#
# **CP090 CONFIRMADO 18/11/2026 (corrige la conclusion vieja "NO
# CONFIRMABLE" de abajo, QUEDO OBSOLETA)**: Desarrollo aclaro que el
# CP090 del MCP VIGENTE es "Consultar cliente no activo" (cualquier
# estado_cliente distinto de 0/3) - ya coincide con la matriz actual de
# este proyecto (`matriz_casos.json`), que YA dice "Consultar cliente no
# activo" (no "estado comercial especial en reincorporacion" como se
# investigo originalmente). El rechazo real observado ("Cliente no es
# candidato a reincorporación.") **ES el resultado esperado** - el
# texto difiere del literal viejo de la matriz ("no está activo") pero
# el COMPORTAMIENTO (bloquear la operacion) es exactamente el correcto,
# mismo patron que otros casos del proyecto donde el EF/MCP usa una
# paráfrasis distinta del mensaje real de la UI. Confirmado con
# `--video` usando el cliente real **1228469** (estado_cliente=5, CON
# `cliente_anterior` autentico en `nucli` - descarta "falta de dato").
#
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CONFIRMADO arriba:
# se concluyo "NO CONFIRMABLE" porque el chequeo de "candidato" tiene
# prioridad sobre el de estado - probado primero con 1240/estado=8 y
# 3059/estado=5 (sin `cliente_anterior`, ambos dieron "no candidato").
# Para descartar que fuera solo "falta de dato" se busco la
# INTERSECCION real por BD (`SELECT n.numero_cliente, n.cliente_anterior,
# c.estado_cliente FROM nucli n, cliente c WHERE n.cliente_anterior IS
# NOT NULL AND n.numero_cliente=c.numero_cliente AND c.estado_cliente IN
# (5,8)`) - dio 36 candidatos reales con cliente_anterior autentico Y
# estado_cliente=5 a la vez. Se probaron 3 (1228469, 1557217, 1644590) -
# los 3 dieron "Cliente no es candidato a reincorporación." - en su
# momento se interpreto como "mutuamente excluyente, no confirmable",
# sin saber todavia que ESE es el resultado correcto del MCP vigente.
# ============================================================================
#


def abrir_reincorporacion_clientes(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Reincorporacion De Clientes Retirados"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_reincorporacion(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame)


def cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar. Si no aparece tras los reintentos, devuelve
    None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


def _confirmar_o_cancelar(app, frame, aceptar, intentos=25):
    boton_texto = r"^\s*Aceptar\s*$" if aceptar else r"^\s*Cancelar\s*$"
    boton = frame.get_by_role("button", name=re.compile(boton_texto))
    for _ in range(intentos):
        if boton.count() and boton.last.is_visible():
            boton.last.click()
            app.wait_for_timeout(800)
            return True
        app.wait_for_timeout(500)
    return False


def desasociar_retirado(app, frame, aceptar=True):
    """Clickea 'Desasociar'. Si aceptar=True, confirma y devuelve el
    mensaje final ('Operación realizada.'). Si aceptar=False, cancela
    la confirmacion y devuelve None (no hay dialogo final en ese
    caso)."""
    frame.get_by_role("button", name=re.compile(r"^\s*Desasociar\s*$")).click()
    if not _confirmar_o_cancelar(app, frame, aceptar):
        return None
    if not aceptar:
        return None
    return cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame, intentos=20)


def asociar_retirado(app, frame, numero_retirado, aceptar=True):
    """Llena #numeroClienteRetirado (con Tab para que Angular detecte el
    cambio y habilite 'Modificar') y clickea 'Modificar'. Si aceptar=True,
    confirma y devuelve el mensaje final. Si aceptar=False, cancela la
    confirmacion y devuelve None."""
    campo = frame.locator("#numeroClienteRetirado")
    campo.fill(numero_retirado)
    campo.press("Tab")
    app.wait_for_timeout(500)
    frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$")).click()
    if not _confirmar_o_cancelar(app, frame, aceptar):
        return None
    if not aceptar:
        return None
    return cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame, intentos=20)


#
# Modulo: Consulta historica de Modificaciones y Refacturaciones (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Consulta De Modificaciones
#   Y Refacturaciones
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.Histmodif)
#
# Reutiliza el modal pasivo FOCONSU (ver EF/ET) - esta es la unica
# pantalla de este sprint que es de SOLO CONSULTA (no tiene operacion de
# escritura propia).
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Pantalla de filtros (es la mas rica en campos de las 7 mapeadas):
# - boton "Opciones" y boton "Manual"
# - radios "Modificaciones" / "Refacturaciones" (sin id propio, localizar
#   por aria-label) - cambia el set de resultados/columnas de la grilla
# - #numeroCliente, #tipoOrden, #numeroOrden, #rol, #sector,
#   #deudaMeses (filtros)
# - #condicionFechaMod (<select>, opciones "Igual"/"Mayor o igual"/"Entre")
# - #fechaDesde (siempre editable) y #fechaHasta (nace DISABLED - se
#   habilita seguramente solo cuando condicionFechaMod = "Entre", no
#   confirmado en vivo todavia)
# - #tipoModificacion (<select>, ya trae opciones reales cargadas: "Todos",
#   "ANULACION DE PROVISIONA...", "Accion realiz..." truncado en el dump -
#   releer completo antes de escribir el cuerpo del caso)
# - boton "Leer" (dispara la consulta)
# - boton "Sgtes." (nace DISABLED - paginacion "en bloques" que menciona
#   el EF para RF-06, se habilita con resultados)
# - boton "Cancelar"
# - boton "Descargar PDF"
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15 - tiene historico real
# de modificaciones, incluyendo las que generaron los propios casos de
# RF-01/RF-02 de esta sesion: "Antiguedad De Deuda", "Bloquea Reconexisn
# de Cliente")
# ============================================================================
# - "Modificaciones" con SOLO Tipo Orden (sin otro criterio): Ventana de
#   Validacion "Adicional al Tipo de Orden, debe ingresar al menos otro
#   campo de consulta." y "Total de Registros: 0".
# - "Modificaciones" + #numeroCliente=15 + Leer: SIN mensaje de error,
#   trae filas reales de la grilla (columnas: Número Cliente, Tipo Orden,
#   Número de Orden, Rol, Fecha y Hora de Modificación, Tipo de
#   Modificación, Dato Anterior, Dato Nuevo, Deuda en Meses, Sector,
#   Sucursal, Tarifa).
# - Radio "Refacturaciones" usa OTROS campos (no #numeroCliente):
#   #rolRefac, #condicionFechaRef (<select>), #fechaRefac. Con el radio
#   en Refacturaciones y sin llenar ningun campo, Leer da Ventana de
#   Validacion (ver CP113 - confirmar mensaje exacto al escribir el
#   caso).
# - "Manual" funciona con click normal: descarga
#   "manual_usuario_consulta_historica.pdf".
#
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (CP106/109/111/112/114/116/117/118/124)
# ============================================================================
# - **GOTCHA CRITICO**: `#rolRefac` y `#fechaRefac` (filtros de
#   Refacturaciones) **NO aceptan `fill()`** - el filtro simplemente NO
#   se aplica (siempre da 0 resultados pese a que el dato es correcto) -
#   hace falta tipeo real (`press_sequentially`), mismo patron ya
#   documentado en CP108 para `#numeroCliente`/`#sector` de
#   Modificaciones. **Agregar un `app.wait_for_timeout(300)` entre llenar
#   el combo `#condicionFechaRef` y tipear `#fechaRefac`** - sin esa
#   pausa intermedia el filtro de fecha combinado con rol fallo de forma
#   intermitente en la exploracion (dio 0 resultados un par de veces
#   pese a usar press_sequentially en ambos campos).
# - **GOTCHA del combo `#tipoModificacion`**: tiene **2 opciones con el
#   mismo label "Tarifa"** (y tambien 2 "Clave Tarifa") con `value`
#   distinto ("16" y "12009") - `select_option(label=...)` toma la
#   PRIMERA que encuentra, que puede ser la incorrecta (value="12009" da
#   0 resultados siempre). Para Tarifa, usar `select_option(value="16")`
#   explicito.
# - **CP106 CONFIRMADO**: cliente 4030703 + Tipo Modificacion
#   value="16" ("Tarifa") -> exactamente 1 fila, orden 2970000049, Dato
#   Anterior="BT5C" Y Dato Nuevo="BT5C" (AMBOS recortados a 4 caracteres,
#   mismo valor) mientras la columna "Tarifa" (actual, no historica)
#   muestra el valor completo "BT5CA" sin recortar - confirma la regla
#   exacta de la matriz.
# - **CP109 CONFIRMADO**: cliente 15 tiene **100 registros totales**
#   (confirmado contando clicks reales de "Sgtes." hasta deshabilitarse:
#   2 clicks exactos, 50+50 registros, el 3er intento ya no trae mas y
#   deshabilita el boton).
# - **CP111 CONFIRMADO**: cliente real **525** tiene Deuda en Meses=0 en
#   TODO su historico (a diferencia de cliente 15 que SIEMPRE tiene 1) -
#   confirma que el filtro deudaMeses=0 SI se aplica (no se ignora como
#   "vacio").
# - **CP112/114/116/117/118 CONFIRMADOS** (Refacturaciones): rol real
#   **DACD** tiene exactamente **1 refacturacion** registrada (cliente
#   100001/SEGURA RAMOS ALEX JUAN, fecha **23/09/2026**, Tipo CARGO,
#   Motivo CONSUMO) - unico dato real de Refacturaciones encontrado en
#   toda la BD de Pruebas hasta ahora. CP114 (fecha futura) ->
#   "Fecha Refacturación debe ser menor o igual a la de hoy."; CP116 (rol
#   inexistente "ZZZZ") -> "El criterio de selección no registra
#   refacturaciones."; CP117 (condicion "Igual"=23/09/2026) -> 1 fila, y
#   con una fecha distinta (01/01/2026) -> 0 filas/mismo mensaje de
#   CP116, confirma el filtro exacto; CP118 (condicion "Mayor o
#   igual"=01/01/2026) -> 1 fila (incluye la de 23/09/2026).
# - **CP124 CONFIRMADO**: doble-click en la columna Cliente desde
#   Refacturaciones (rol DACD) -> "Detalle del Cliente" con Nombre/
#   Direccion/Deuda Actual, identico patron a CP119 (Modificaciones) -
#   **necesita un wait largo (2.5s+)**, con un wait corto (1.2s, el
#   mismo que alcanza para CP119) el dialogo todavia no habia aparecido.
# - **CP121 CERRADO 17/11/2026 - NO EJECUTABLE POR UI, confirmado por
#   Desarrollo (codigo defensivo inalcanzable)**: Desarrollo reviso el
#   codigo fuente real de la grilla y confirmo que el mensaje "Seleccione
#   un registro" es IMPOSIBLE de reproducir con mouse: cada fila tiene
#   `(click)=seleccionar(i)` y las celdas Cliente/Rol tienen
#   `(dblclick)` - un doble-click dispara PRIMERO el evento `click`
#   (que burbujea a la fila y la selecciona) ANTES de que el `dblclick`
#   se ejecute, asi que para el momento en que el handler de doble-click
#   corre, SIEMPRE ya hay una fila seleccionada. No existe otra secuencia
#   de UI posible segun el codigo. Coincide exactamente con mis propios
#   2 intentos (doble-click en celda de datos y en encabezado, ninguno
#   reprodujo el mensaje) - Desarrollo llego a la misma conclusion por
#   su lado, de forma independiente. **Recomendacion explicita de
#   Desarrollo**: registrar como "no ejecutable por UI (codigo
#   defensivo)", no como defecto - el EF describe un mensaje de
#   validacion que el codigo SI tiene escrito pero que la UI nunca
#   permite alcanzar. No se escribe caso con assert (no hay forma de
#   confirmar o refutar algo inalcanzable), queda cerrado como hallazgo
#   final.
# ============================================================================
# CONFIRMADO EN VIVO 16/11/2026 (CP104/CP122 via BD - tabla real
# `tabla`/nomtabla='MODIF' para el catalogo de Tipo de Modificacion,
# tabla `modif` para el historial real, tabla `rol` para usuarios)
# ============================================================================
# - **Catalogo real de "Tipo de Modificacion" identificado**: vive en la
#   MISMA tabla `tabla` que MODES5/PERLIB/MODS2x, bajo
#   `nomtabla='MODIF'` (`codigo`=id numerico, `descripcion`=texto exacto
#   que aparece en el combo, `fecha_desactivac`=vigencia). **Tabla real
#   del historial**: `modif` (columnas: numero_cliente, tipo_orden,
#   numero_orden, ficha=ROL que hizo el cambio, fecha_modif,
#   codigo_modif=FK a tabla.codigo, dato_anterior, dato_nuevo, etc.) - OJO,
#   la columna del rol se llama `ficha`, no `rol`.
# - **CP103 - BLOQUEADO POR FALTA DE DATO (confirmado, no hay forma de
#   armarlo sin BD)**: `SELECT ... FROM tabla WHERE nomtabla='MODIF' AND
#   fecha_desactivac IS NOT NULL` no devuelve NINGUNA fila - no existe
#   NINGUN tipo de modificacion dado de baja en toda la BD de Pruebas.
# - **CP104 - RECLASIFICADO 17/11/2026, YA NO es defecto confirmado**
#   (corrige la nota vieja de abajo, QUEDO OBSOLETA). Respuesta oficial
#   de Desarrollo: el codigo implementado (DOConsul/BOConsul, igual que
#   el legado `consul.frm`) excluye UNICAMENTE el `codigo_modif='56'`
#   ("Cliente VIP", alta/baja de Cliente VIP) del listado y del combo -
#   los codigos 78/79/602 (Muestra Nombre Vip/Nombre Vip/Tipo Cliente
#   Vip) NUNCA estuvieron pensados para excluirse en el codigo real, SI
#   aparecen por diseno. Es una discrepancia entre el EF (RN-85, redacta
#   "cambios de estado de Cliente VIP" de forma mas amplia) y el
#   codigo/legado (que excluye solo el 56) - **pendiente de decision del
#   Analista** sobre si ampliar el codigo a 78/79/602 tambien, no un bug
#   a corregir por Desarrollo. **CP104 corregido para validar el
#   comportamiento REAL implementado**: cliente real **499445**
#   (`SELECT numero_cliente FROM modif WHERE codigo_modif=56` - 5
#   candidatos: 499445, 2184670, 2046650, 268802, 1084712) tiene una
#   modificacion codigo 56 real - se confirma que "Cliente Vip" NO
#   aparece en su historico (exclusion correcta). Removido de
#   `casos_fallidos_confirmados.json`.
#
# HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver arriba: se penso que
#   los codigos 78/79/602 (vigentes, probados con 615130/464519/8582)
#   eran un defecto por aparecer en la grilla - en realidad el codigo
#   real nunca los excluyo a proposito, solo el 56. No hay defecto que
#   reportar a Desarrollo sobre esto.
# - **CP122 CONFIRMADO (mitad "Rol")**: rol real **ALJ2** aparece en el
#   historico de cliente 4030703 (orden 1294960661, 27/01/2012) pero
#   `SELECT rol FROM rol WHERE rol IN (...)` confirma que YA NO existe en
#   la tabla `rol` actual (a diferencia de RWR/JOCV/VPBN/MIVG/CCQ/JCCB
#   que SI siguen vigentes) - doble-click en esa fila -> "Usuario no
#   registrado", confirmado.
# ============================================================================
# PENDIENTE
# ============================================================================
# - CP121: CERRADO (ver arriba) - no ejecutable por UI, confirmado por
#   Desarrollo, no cuenta como pendiente real.
# - **CP122 (mitad "Cliente ya no registrado") - SIGUE sin confirmarse
#   en la UI tras el redespliegue de Desarrollo (17/11/2026)**:
#   Desarrollo confirmo que `refac` SI es la tabla real (filtro
#   `rol_creador`+`fecha_refacturac`, orden `fecha_refacturac DESC`,
#   50 filas/pagina) y explico el "Total de Registros: 0" como causado
#   por una version vieja de `histmodif` (1.0.10-qa, previa al fix de
#   paginacion lenta commit 8b0ead6 del 26/10) - RWR tiene 25.900
#   refacturaciones totales (1996-2024), las de 2002 quedaban en una
#   pagina muy lejana con la version vieja. Desarrollo redesplego
#   `histmodif` a **1.0.12-qa** el 17/11/2026 y sugirio reintentar con
#   Rol="RWR" + Condicion Fecha="Igual" + fecha="12/08/2002" (fecha
#   exacta de las 5 filas reales del cliente 999999). **Reintentado en
#   vivo tras el redespliegue: SIGUE dando "Total de Registros: 0"**,
#   igual que antes. Desarrollo ya anticipo este escenario ("si aun
#   muestra 0, abrir incidencia con la hora de la prueba") - PENDIENTE
#   reportar de vuelta con hora exacta del reintento, ya que ellos mismos
#   no descartaron que la lentitud fuera la UNICA causa.
# - **HALLAZGO COLATERAL (posible drift, no bloqueante)**: CP107
#   documentaba "cliente real 999999 (existe pero sin modificaciones)"
#   - confirmado AHORA (17/11/2026) que 999999 YA NO existe en
#   `cliente`. Es un ambiente compartido (ver precedente de
#   `cliente 4040900`/numeroContrato en la memoria del proyecto) - si
#   CP107 se vuelve a correr y falla, empezar revisando esto antes que
#   nada.
# - **CP126 CONFIRMADO 16/11/2026**: funciona OK en headless - solo hace
#   falta `context.grant_permissions(["clipboard-read",
#   "clipboard-write"])` (el `context` ya existe antes del cuerpo del
#   caso, no hace falta tocar el header compartido). "Opciones" ->
#   "Copiar al Portapapeles" copia la grilla completa (encabezados +
#   filas) separada por tabs, verificable con
#   `app.evaluate("navigator.clipboard.readText()")`.
# ============================================================================
#


def abrir_consulta_modificaciones(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Consulta De Modificaciones Y Refacturaciones"], "#numeroCliente", paso_excel=paso_excel)


def leer_modificaciones(app, frame, numero_cliente):
    frame.locator("#numeroCliente").fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_consulta_si_aparece(app, frame)


def cerrar_ventana_validacion_consulta_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar. Si no aparece tras los reintentos, devuelve
    None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


#
# Modulo: Mantenimiento de Empleados con Descuento (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Mantenimiento De Empleados
#   Con Descuento
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.Empleado - unico RF de
#   este sprint que orquesta Plataforma.Sqlgui para busqueda)
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente)
# - boton "?" (aria-label "Buscar cliente") - abre un modal propio, titulo
#   real confirmado: "Búsqueda de Clientes Registrados como Empleados"
#   (SOLO busca entre clientes YA registrados como empleado con
#   descuento, NO es un buscador generico de cualquier cliente - util
#   para RF-07 puntual, no sirve como fuente de un cliente cualquiera
#   para las otras 6 pantallas de este sprint).
# - boton "Leer"
# - Solo lectura tras Leer: #nombre, #direccion, #distrito, #tarifa
# - #descuentoPlanilla (checkbox, nace DISABLED), #planilla, #codigo
#   (nacen DISABLED - datos de la condicion de Empleado con Descuento)
# - boton "Descargar PDF"
# - boton "Cerrar"
# - boton "Eliminar" (nace DISABLED)
# - boton "Ingresar" (nace DISABLED)
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, sin registro de
# empleado con descuento)
# ============================================================================
# - Leer vacio: Ventana de Validacion "Ingrese Número de Cliente del
#   Empleado".
# - Cliente inexistente (probado con "1"): Ventana de Validacion
#   "Cliente no existe."
# - Cliente SIN registro de empleado (cliente 15): tras Leer aparece de
#   INMEDIATO (no al clickear "Ingresar") un dialogo de Confirmacion
#   "Cliente no está registrado como empleado. Desea ingresarlo?" con
#   Cancelar/Aceptar. "Cancelar" RESETEA TODA LA PANTALLA (limpia
#   #numeroCliente/#nombre/etc, no solo rechaza la oferta - confirma
#   CP134 "la consulta se cancela"); "Aceptar" entra a modo Ingresar
#   (habilita #planilla/#codigo para completar el alta, MANTENIENDO los
#   datos del cliente en pantalla - util si se necesita el cliente
#   consultado visible sin aplicar ningun cambio real todavia, ej. para
#   CP145 Descargar PDF).
# - "Manual" (click normal, sin force): descarga
#   "manual_usuario_empleados_descuento.pdf".
# - "Descargar PDF" (click normal, sin force): descarga "Emple_15.pdf"
#   (nombre = Emple_<numeroCliente>.pdf).
# - Campos de cliente 15: #distrito="LA VICTORIA", #tarifa="BT4".
#
# ============================================================================
# CONFIRMADO EN VIVO 14-15/11/2026 (ciclo completo Ingresar->Modificar->
# Eliminar sobre cliente 15, restaurado a "sin registro" al final)
# ============================================================================
# - **CP133**: cliente 525 (facturacion en curso) -> "El suministro se
#   encuentra en proceso de facturación. Solo podrá consultar los datos"
#   (Leer da esto directo, sin ni siquiera ofrecer el alta).
# - Tras aceptar la oferta de alta, #planilla (maxlength=2) y #codigo
#   (maxlength=4) quedan editables - escribir mas digitos de los que
#   entran se trunca solo (gotcha de navegador, no hace falta JS) y las
#   letras se descartan automaticamente con tipeo real
#   (`press_sequentially`, NO `fill()` que no dispara el filtro).
# - **"Ingresar" vacio** -> "Ingrese Planilla del Empleado" (CP136).
# - **"Ingresar" con datos validos** (planilla=12, codigo=3456): dialogo
#   "Confirmación" / "¿Está seguro de ingresar empleado?" -> "Empleado
#   ingresado." (CP135). Tras esto los botones pasan de
#   "Ingresar" a "Modificar"+"Eliminar" (confirma CP130 de paso).
# - **"Modificar"**: el 1er click SOLO habilita #planilla/#codigo (igual
#   patron que RF-01); hay que rellenar y clickear una 2da vez para que
#   dispare el mismo flujo de 2 dialogos -> "Empleado actualizado."
# - **"Eliminar"**: dialogo "¿Está seguro de eliminar empleado?" ->
#   "Empleado eliminado." - vuelve al estado "sin registro" (boton
#   vuelve a "Ingresar").
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (CP138/CP144, reusando el hallazgo de
# autorizacion MODES5 recien confirmado en RF-09)
# ============================================================================
# - **CP138 - a diferencia de RF-03/RF-04 (donde el chequeo MODES5 no
#   bloquea nada), en RF-07 "Ingresar" SI rechaza con el mismo mensaje
#   generico ya visto en RF-09**: cliente real **3059** (estado=5, sin
#   registro de empleado), aceptar la oferta de alta -> llenar
#   Planilla=12/Codigo=3456 -> "Ingresar" -> Confirmacion (Aceptar) ->
#   "El rol DACD no está autorizado para efectuar esta acción." Nada se
#   graba (releer sigue ofreciendo el alta, confirma que NO quedo
#   registrado). **OJO de timing**: el 2do dialogo puede tardar mas de
#   800ms+400ms*pocos intentos en aparecer (confirmado en vivo necesito
#   ~2-3s reales) - `_resolver_dialogos_empleado()` ya tiene margen
#   suficiente (hasta 10s de polling), no hace falta tocarlo.
# HALLAZGO VIEJO, QUEDO OBSOLETO - ver CP132 CONFIRMADO mas abajo:
#   cliente real Cliente Libre 4040900 pasaba el Leer normal en esta
#   pantalla (sin rechazo) - 4040900 simplemente no sirve para esto.
#
# **CP132 CONFIRMADO 17/11/2026**: cliente real **2098234** (sector 33
# "Clientes Libres", el mismo que confirmo CP066/RF-04) -> Leer ->
# "Cliente Libre. Sólo puede ser modificado por el Area de Grandes
# Clientes" (MISMO mensaje literal que CP066/RF-04). El chequeo tiene
# PRIORIDAD sobre la oferta "Desea ingresarlo?" (confirmado: la oferta
# no llega a aparecer). Excepcion PERLIB de DACD ya vencida - sin mutar
# nada. RF-07 queda 18/18 (100%).
# - **CP144 (buscador auxiliar) CONFIRMADO**: el elemento "?" es un
#   `<span>` plano (NO tiene role=button ni aria-label - la ficha vieja
#   decia lo contrario, corregido), ubicado justo despues del texto "N.°
#   de Cliente". Click (force=True) abre el modal "Búsqueda de Clientes
#   Registrados como Empleados"; su boton "Buscar" (con la grilla de
#   busqueda vacia) devuelve LA LISTA COMPLETA de clientes ya registrados
#   como empleado (**27 filas reales** confirmadas: 54516, 277627,
#   429422, 580284, 621937, 716592, 742187, 982037, 1079500, 1087744,
#   1206199, 1243061, 1277616, 1279269, 1279823, 1291549, 1385145,
#   1410218, 1466503, 1498808, 1572491, 1674925, 1721259, 1829042,
#   1873192, 1917161, 2082047 - columnas CLIENTE/PLANILLA/CODIGO/
#   DESCUENTO/ROWID). Doble-click en una fila + "Seleccionar" cierra el
#   modal, completa `#numeroCliente` y ejecuta el Leer automaticamente
#   (confirmado con cliente 54516: nombre y planilla quedaron poblados
#   sin un click adicional en "Leer"). **Util tambien como fuente de
#   datos reales para CP142** (cualquiera de estos 27 YA tiene un
#   registro de empleado vigente, sin necesitar armar el alta primero).
# ============================================================================
# - **CP142 CONFIRMADO**: escaneando los 27 clientes de arriba (solo
#   Leer, sin mutar nada), 3 tienen ADEMAS facturacion en curso -
#   **54516, 716592, 1279823** - los 3 muestran "El suministro se
#   encuentra en proceso de facturación. Solo podrá consultar los datos"
#   Y mantienen `Eliminar` deshabilitado pese a ya tener un registro de
#   empleado vigente (`Modificar` SI existe en el DOM, confirma que el
#   cliente esta registrado). Caso escrito con cliente **54516**.
# - **GOTCHA de esta pantalla**: "Eliminar" (e "Ingresar") SIEMPRE existen
#   en el DOM, nunca desaparecen - lo que cambia segun el estado real es
#   si quedan `is_enabled()` o no (mientras el dialogo de oferta de alta
#   sigue abierto, AMBOS quedan deshabilitados por el overlay del modal).
#   **NO usar `.count()==0` para verificar "no deberia estar registrado"
#   - usar `is_enabled()`**, igual criterio que CP130.
# - **CP143 CONFIRMADO 16/11/2026** con un INSERT sintetico temporal
#   aprobado por el usuario. Se confirmo primero por BD (no solo
#   escaneando los 27 ya conocidos por UI) que NINGUN cliente real tiene
#   a la vez fila en `emple` Y `estado_cliente=5`
#   (`SELECT e.* FROM emple e, cliente c WHERE e.numero_cliente =
#   c.numero_cliente AND c.estado_cliente=5` -> 0 filas). Tabla real
#   `emple` (numero_cliente, ficha, consumo_acum, limite_jubilado, rol,
#   filial, tipo_empleado, tiene_descuento, empresa) - ejemplo real:
#   filial='03', tipo_empleado='A', tiene_descuento='S'. Insertado para
#   cliente **3059** con ficha='999999' (libre, confirmado antes),
#   revertido con DELETE apenas termino la corrida. Con el registro
#   sintetico, "Eliminar" SI queda habilitado (a diferencia de
#   "Ingresar" en CP138, que arranca deshabilitado hasta aceptar la
#   oferta de alta) - al clickearlo + confirmar "¿Está seguro de
#   eliminar empleado?" -> MISMO mensaje de CP138: "El rol DACD no está
#   autorizado para efectuar esta acción." - confirma que el rechazo
#   MODES5 aplica tanto a Ingresar como a Eliminar en esta pantalla. El
#   registro NO se elimino tras el rechazo (verificado releyendo,
#   "Eliminar" sigue habilitado).
# ============================================================================
# CORREGIDO EN VIVO 16/11/2026 (CP129/CP134/CP145 - bug real de carrera
# contra leer_cliente_empleado())
# ============================================================================
# **`leer_cliente_empleado()` ACEPTA la oferta de alta ("Desea
# ingresarlo?") automaticamente de forma interna** (util para el resto de
# los casos que necesitan pasar el tramite sin interactuar con ella). Los
# 3 casos que necesitan OBSERVAR la oferta antes de que se resuelva
# (CP129, verificarla y luego Cancelar; CP134, lo mismo; CP145, verla y
# Aceptar manualmente para mantener el cliente en pantalla) estaban
# escritos usando este helper igual, generando una carrera de timing:
# a veces el helper capturaba y resolvia la oferta ANTES de que el cuerpo
# del caso pudiera verificarla/actuar sobre ella (fallo intermitente -
# "no se vio el ofrecimiento" o timeout esperando un boton "Aceptar" que
# el helper ya habia clickeado). **Confirmado en vivo reproduciendo el
# fallo 2 veces en cada uno de los 3 casos durante un backfill de video
# masivo.** Fix: estos 3 casos ahora hacen el Leer MANUAL (sin pasar por
# `leer_cliente_empleado()`) y pollean ellos mismos el boton "Aceptar" de
# la oferta antes de decidir que hacer con ella - `leer_cliente_empleado()`
# sigue siendo la opcion correcta para CUALQUIER otro caso que solo
# necesite pasar el tramite sin inspeccionar el dialogo en si.
# ============================================================================
# PENDIENTE: ninguno - RF-07 queda 18/18 (100%), CP132 CONFIRMADO
# 17/11/2026 (ver arriba)
# ============================================================================
# ============================================================================
#


def abrir_mantenimiento_empleados(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Mantenimiento De Empleados Con Descuento"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_empleado(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    # Si el Cliente no esta registrado como empleado, aparece de
    # INMEDIATO (no al clickear "Ingresar") una "Confirmación" generica
    # ("Desea ingresarlo?", Cancelar/Aceptar) - DISTINTA de la "Ventana
    # de Validacion" que maneja cerrar_ventana_validacion_empleado_si_aparece()
    # de abajo. Hay que aceptarla (entra a modo Ingresar, sin aplicar
    # ningun cambio real todavia) ANTES de poder usar #planilla/#codigo.
    aceptar_oferta = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(10):
        if aceptar_oferta.count() and aceptar_oferta.last.is_visible():
            texto_oferta = frame.locator("body").inner_text()
            if "Desea ingresarlo" in texto_oferta:
                aceptar_oferta.last.click(force=True)
                app.wait_for_timeout(800)
            break
        app.wait_for_timeout(300)
    return cerrar_ventana_validacion_empleado_si_aparece(app, frame)


def cerrar_ventana_validacion_empleado_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar. Si no aparece tras los reintentos, devuelve
    None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


def _dialogo_actual_empleado(app, frame, intentos=25, espera_ms=400):
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            return frame.locator("body").inner_text(), aceptar.last
        app.wait_for_timeout(espera_ms)
    return None, None


def _ultimo_mensaje_empleado(texto):
    if not texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def _resolver_dialogos_empleado(app, frame):
    """Tras un click en Ingresar/Modificar/Eliminar puede aparecer UN
    SOLO dialogo (si la validacion de campos obligatorios falla ANTES
    de llegar a pedir confirmacion, ej. Planilla vacia) o DOS en
    cadena: 'Confirmación' / '¿Está seguro...?' (Aceptar) -> 'Ventana
    de Validación' con el resultado real. Detecta cual es cual por el
    texto y devuelve siempre el mensaje FINAL (el de la Ventana de
    Validación si hubo 2, o el del dialogo unico si solo hubo 1)."""
    texto1, aceptar1 = _dialogo_actual_empleado(app, frame)
    if aceptar1 is None:
        return None
    if "¿Está seguro" in (texto1 or ""):
        aceptar1.click()
        app.wait_for_timeout(800)
        texto2, aceptar2 = _dialogo_actual_empleado(app, frame)
        if aceptar2 is not None:
            aceptar2.click()
            app.wait_for_timeout(600)
        return _ultimo_mensaje_empleado(texto2)
    aceptar1.click()
    app.wait_for_timeout(600)
    return _ultimo_mensaje_empleado(texto1)


def ingresar_empleado(app, frame, planilla, codigo):
    """Llena Planilla/Codigo y clickea 'Ingresar'. Devuelve el mensaje
    final (ver _resolver_dialogos_empleado)."""
    frame.locator("#planilla").fill(planilla)
    frame.locator("#codigo").fill(codigo)
    frame.get_by_role("button", name=re.compile(r"^\s*Ingresar\s*$")).click()
    return _resolver_dialogos_empleado(app, frame)


def modificar_empleado(app, frame, planilla=None, codigo=None):
    """Primer click en 'Modificar' solo habilita los campos (si vienen
    disabled); si se pasan planilla/codigo, los llena y hace el 2do
    click real. Devuelve el mensaje final."""
    boton = frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$"))
    if frame.locator("#planilla").is_disabled():
        boton.click()
        app.wait_for_timeout(600)
    if planilla is not None:
        frame.locator("#planilla").fill(planilla)
    if codigo is not None:
        frame.locator("#codigo").fill(codigo)
    boton.click()
    return _resolver_dialogos_empleado(app, frame)


def eliminar_empleado(app, frame):
    """Clickea 'Eliminar', confirma, y devuelve el mensaje final
    ('Empleado eliminado.')."""
    frame.get_by_role("button", name=re.compile(r"^\s*Eliminar\s*$")).click()
    return _resolver_dialogos_empleado(app, frame)


#
# Modulo: Modificacion de Fecha de Contrato (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Modificacion De Fecha De
#   Contrato
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.FecContrat)
#
# Es la pantalla con MENOS campos de las 7 mapeadas - formulario simple.
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente)
# - boton "Leer"
# - #numeroContrato (nace DISABLED)
# - #fechaContrato (nace DISABLED)
# - un checkbox sin id (probablemente "Generar Nuevo Contrato", nace
#   DISABLED - el EF aclara que esta opcion NO crea un contrato desde
#   cero: cierra el vigente y genera una nueva version)
# - boton "Cerrar"
# - boton "Grabar" (nace DISABLED)
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 14/11/2026 (cliente real 15 - contrato vigente
# N.de Contrato=0, Fecha=10/06/2026)
# ============================================================================
# - Leer vacio: Ventana de Validacion "Ingrese Número de Cliente."
# - Cliente inexistente (probado con "1"): Ventana de Validacion
#   "Cliente no existe."
# - Cliente 15 con contrato vigente (CP147): tras Leer, sin mensaje de
#   error, #numeroContrato="0" y #fechaContrato="10/06/2026" visibles -
#   #numeroCliente queda disabled ("15 - 9"); el boton "Cerrar" cambia
#   a "Cerrar"->"Cancelar" tras un Leer exitoso (mismo patron de otros
#   RF de este sprint).
# - "Manual" (click normal, sin force): descarga
#   "manual_usuario_fecha_contrato.pdf".
# - El dialogo de este cliente 15 tardo >6s en renderizar en un intento
#   (mismo gotcha sistemico de delay ya documentado en otros modulos de
#   este sprint) - usar SIEMPRE polling largo (8-10s), nunca un wait fijo
#   corto.
#
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (ciclo de Grabar sobre cliente 15)
# ============================================================================
# - **CP149**: cliente 3 (retirado) -> "Cliente retirado, no se pueden
#   hacer modificaciones."
# - **CP156** (Grabar sin cambios reales): "No ha modificado los datos"
#   (un SOLO dialogo, sin paso de Confirmacion - el sistema detecta la
#   ausencia de cambio ANTES de pedir confirmar, comparando el string
#   tal cual se ve en pantalla contra lo recibido).
# - **CP155** (fecha futura): "Fecha de Contrato debe ser menor o igual
#   a la de hoy." (un solo dialogo, sin mutacion).
# - **CP160** (fecha vacia): "Debe ingresar la Fecha de Contrato."
# - **CP161** (formato invalido, probado con "31/13/2026"): "Fecha de
#   Contrato no es válida."
# - **CP158** (cancelar confirmacion): el flujo real con un cambio SI
#   valido pasa por "Confirmación"/"¿Está seguro de la modificación?"
#   (Cancelar/Aceptar) - clickeando "Cancelar" NO se aplica nada
#   (confirmado: el dato vuelve exactamente al original al releer).
# - **CP154/CP157** (Grabar con un cambio real valido): "Operación
#   realizada." - PERO ver el HALLAZGO critico de abajo antes de asumir
#   que el valor grabado es el que se escribio.
#
# **HALLAZGO CRITICO - posible defecto real (15/11/2026): #fechaContrato
# INVIERTE dia y mes al grabar**, pese a que el placeholder del campo
# dice literalmente "dd/mm/aaaa". Confirmado de forma reproducible
# (varias veces, con `fill()` Y con tipeo real via `press_sequentially`,
# y verificado en sesiones de browser COMPLETAMENTE NUEVAS para
# descartar cache): escribir "10/06/2026" y grabar hace que la
# RELECTURA posterior muestre "06/10/2026" (dia y mes intercambiados,
# mismo año). La comparacion de "sin cambios" (CP156) SI usa el string
# tal cual se ve en pantalla (sin invertir) - esto genera un
# comportamiento contraintuitivo: para que la pantalla vuelva a mostrar
# un valor especifico "DD/MM/AAAA" hay que escribir "MM/DD/AAAA"
# (invertido) en el campo. Si el valor actual en pantalla coincide
# exactamente con lo que se quiere escribir invertido, hace falta un
# paso intermedio con una fecha distinta primero (sino "no change" lo
# bloquea sin aplicar el cambio real). **Esto afecta a CUALQUIER caso
# que dependa de verificar el valor EXACTO de #fechaContrato tras un
# Grabar exitoso (CP154, CP157, CP162) - usar SIEMPRE el valor
# invertido al armar el assert, y restaurar con el mismo cuidado (puede
# necesitar el paso intermedio).** Vale la pena reportarlo como hallazgo
# a validar con el usuario/Desarrollo (no confirmado si es un bug real
# del frontend o una conversion de formato de fecha intencional pero mal
# documentada).
#
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (CP151/CP159/CP164 - intentos)
# ============================================================================
# HALLAZGO VIEJO (15/11/2026), QUEDO OBSOLETO - ver CP151 CONFIRMADO
#   mas abajo: cliente real 4040900 pasaba el Leer normal en esta
#   pantalla, concluyendo "no confirmable". 4040900 simplemente no
#   sirve para esto (motivo no determinado) - no significa que el
#   chequeo no exista.
#
# **CP151 CONFIRMADO 17/11/2026**: cliente real **2098234** (sector 33
# "Clientes Libres", el mismo que confirmo CP066/RF-04) -> Leer ->
# "Cliente Libre — sin permisos suficientes." (em-dash real,
# confirmado evitando la perdida de datos de capturar el mensaje crudo
# via subprocess - ver GOTCHA de encoding en la memoria del proyecto).
# Excepcion PERLIB de DACD ya vencida (`fecha_desactivac`=2026-11-15,
# anterior a hoy) - sin mutar nada, Leer puro. OJO: mensaje literal
# DISTINTO del de RF-04/RF-07 ("Cliente Libre. Sólo puede ser
# modificado por el Area de Grandes Clientes") - cada pantalla tiene su
# propia redaccion para el mismo chequeo conceptual.
# - **CP159/CP164 CERRADO 17/11/2026 - NO EJECUTABLE POR UI (para NINGUN
#   usuario), confirmado por codigo real de Desarrollo**: se probaron
#   los 5 clientes reales con `estado_cliente=5` conocidos en toda la BD
#   de Pruebas (3059, 2526, 2535, 2669, 3225) y **los 5, sin excepcion,
#   dan "Cliente retirado, no se pueden hacer modificaciones."** en esta
#   pantalla, con #numeroContrato/#fechaContrato vacios - pese a que
#   `tecni` SI tiene una fila de contrato para todos ellos
#   (`numero_contrato='0'`). **Desarrollo confirmo por codigo (no es el
#   mismo mecanismo que CP054 - ver nota aparte, aqui NO es cuestion de
#   credenciales/roles)**: el `Leer` de esta pantalla rechaza PRIMERO
#   cualquier estado distinto de '0'/'3' con ese mismo mensaje
#   (`BOFeccont`, `ESTADOS_VIGENTES = 0 y 3`, coherente con el legado
#   `feccont.frm:432` que rechaza ANTES que el `:283` de MODES5) - un
#   cliente en estado 5 NUNCA llega a Modificar, para NINGUN usuario
#   (ni siquiera uno sin las funciones MODES5 llegaria mas lejos, porque
#   el bloqueo de "retirado" es anterior e independiente del usuario).
#   La validacion MODES5 de Modificar solo seria alcanzable llamando al
#   endpoint directamente (prueba de servicio), no por interfaz.
#   **Recomendacion explicita de Desarrollo**: marcar como no ejecutable
#   por UI - mismo criterio que CP121 (RF-06). Documentado como
#   hallazgo, no se escribe caso (no cuenta como pendiente real).
#   **OJO: esto es DISTINTO de CP054 (RF-03)** - ahi SI haria falta otro
#   usuario (credenciales), aca NINGUN usuario llega a ver el chequeo.
#   **ACTUALIZACION 18/11/2026 (PR000349-SP10): por instruccion explicita
#   del usuario, CP159/CP164 quedaron RETIRADOS de la MCP (Matriz de
#   Casos de Prueba) en vez de solo "declinados" dentro de ella** - al
#   estar confirmado que son no ejecutables por UI para ningun usuario,
#   se eliminaron del Excel fuente, de `matriz_casos.json` y de los
#   `.py` generados. Si otro proyecto encuentra este mismo mecanismo
#   (estado_cliente especial bloqueado por un chequeo de prioridad mas
#   alta antes de MODES5), considerar el mismo criterio de retiro en vez
#   de dejarlo como "declinado".
# ============================================================================
# PENDIENTE
# ============================================================================
# - Confirmar el id/selector real del checkbox "Generar Nuevo Contrato"
#   (no vino con id en el dump, value="on" pero no se confirmo is_checked()).
# - CP148 (en proceso de habilitacion - necesita cliente de tabla
#   `nucli`, mismo bloqueo de RF-03 CP036/057 y RF-07 CP144 fuente).
# - CP159/164: CERRADO (ver arriba) - no ejecutable por UI para ningun
#   usuario, confirmado por codigo, no cuenta como pendiente real.
# - **CP162/163 CONFIRMADOS 15/11/2026, decision del usuario: usar
#   clientes reales DESCARTABLES, no el cliente 15** (mutacion
#   irreversible - numero correlativo propio, nunca vuelve al valor
#   anterior):
#   - **CP162**: cliente real **277627** (de los 27 ya registrados como
#     empleado en RF-07, sin otro uso que choque) - original
#     numeroContrato='0'/fechaContrato='02/05/2026' -> marcar "Generar
#     Nuevo Contrato" + fecha "01/01/2026" (elegida porque dia==mes, su
#     propio swap - evita la ambiguedad del HALLAZGO de inversion de
#     arriba) + Grabar (2 dialogos, Confirmacion->Validacion) ->
#     "Operación realizada." -> nuevo numeroContrato='1855547'
#     (correlativo GLOBAL de toda la plataforma, no por cliente).
#   - **CP163**: cliente real **4040900** (sector 33, Clientes Libres, ya
#     usado en RF-04/RF-09) - original numeroContrato='21747' -> mismo
#     flujo -> nuevo numeroContrato='1855548' (correlativo consecutivo al
#     de CP162, confirma que es un contador global compartido entre
#     todos los clientes). **"Cliente queda marcado como pendiente de
#     proceso" (que exige la matriz) NO tiene ningun indicador visible en
#     ESTA pantalla tras el Grabar** - no se pudo confirmar visualmente,
#     el caso se escribio solo con lo que SI es verificable en esta UI
#     (nuevo numero de contrato + fecha).
#   - Nuevo helper reusable: `marcar_generar_nuevo_contrato()` (mismo
#     patron de ant-checkbox que RF-09).
# ============================================================================
#


def abrir_modificacion_fecha_contrato(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Modificacion De Fecha De Contrato"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_fecha_contrato(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_contrato_si_aparece(app, frame)


def marcar_generar_nuevo_contrato(app, frame):
    """Clickea el checkbox visual 'Generar Nuevo Contrato' (ant-checkbox
    de ng-zorro, el <input> real esta oculto - requiere force=True sobre
    el wrapper visible, mismo patron que RF-09)."""
    frame.locator("label.ant-checkbox-wrapper, span.ant-checkbox").first.click(force=True)
    app.wait_for_timeout(600)


def _invertir_dia_mes(fecha):
    """'10/06/2026' -> '06/10/2026' (ver HALLAZGO CRITICO en la ficha
    tecnica: el campo #fechaContrato invierte dia/mes al grabar)."""
    dia, mes, anio = fecha.split("/")
    return f"{mes}/{dia}/{anio}"


def grabar_contrato(app, frame, aceptar_confirmacion=True):
    """Clickea 'Grabar'. Puede aparecer UN SOLO dialogo (si la
    validacion falla antes de pedir confirmacion, ej. sin cambios o
    fecha invalida) o DOS en cadena ('Confirmación' -> 'Ventana de
    Validación', solo cuando el cambio es real y valido). Devuelve el
    mensaje final, o 'CANCELADO' si se cancelo la confirmacion."""
    frame.get_by_role("button", name=re.compile(r"^\s*Grabar\s*$")).click()
    texto1, aceptar1 = _dialogo_contrato(app, frame)
    if aceptar1 is None:
        return None
    if "¿Está seguro" in (texto1 or ""):
        if not aceptar_confirmacion:
            cancelar1 = frame.get_by_role("button", name=re.compile(r"^\s*Cancelar\s*$"))
            if cancelar1.count() and cancelar1.last.is_visible():
                cancelar1.last.click()
                app.wait_for_timeout(600)
            return "CANCELADO"
        aceptar1.click()
        app.wait_for_timeout(800)
        texto2, aceptar2 = _dialogo_contrato(app, frame)
        if aceptar2 is not None:
            aceptar2.click()
            app.wait_for_timeout(600)
        return _ultimo_mensaje_contrato(texto2)
    aceptar1.click()
    app.wait_for_timeout(600)
    return _ultimo_mensaje_contrato(texto1)


def _dialogo_contrato(app, frame, intentos=25, espera_ms=400):
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            return frame.locator("body").inner_text(), aceptar.last
        app.wait_for_timeout(espera_ms)
    return None, None


def _ultimo_mensaje_contrato(texto):
    if not texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def cerrar_ventana_validacion_contrato_si_aparece(app, frame, intentos=12):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling largo (hasta 6s) porque el
    dialogo de esta pantalla puede tardar bastante en renderizar
    (confirmado en vivo). Si no aparece tras los reintentos, devuelve
    None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje


#
# Modulo: Modificacion de Direccion de Reparto (Web LDS)
# Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
# Ruta de menu confirmada en vivo: Comercial > Modificacion De Direccion
#   De Reparto (OJO: el EF la llama "Modificacion de Direcciones" pero el
#   nombre real en el menu es "Modificacion De Direccion De Reparto")
# Sistema/frente de negocio: Modificacion de datos de Cliente
#   (PR000349-SP10, servicio backend Modificacion.DirPostal)
#
# Es la pantalla con MAS campos de direccion estructurada de las 7
# mapeadas (via/puerta/manzana/lote/interior/block/grupo/sector/
# urbanizacion, todos por separado).
#
# ============================================================================
# FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
# ============================================================================
#
# Campos reales (ids confirmados via dump del DOM):
# - #numeroCliente (N.° de Cliente)
# - boton "Leer"
# - #fechaModificacion (EDITABLE desde el inicio, no se desactiva - raro,
#   confirmar si es un filtro o un dato que se escribe)
# - Solo lectura tras Leer: #nombre (aria "Nombre / Razón Social"),
#   #direccionSuministro, #distritoSuministro
# - #direccionPostal, #ciudadPostal (EDITABLES desde el inicio)
# - un checkbox sin id (probablemente "Tiene dirección postal de Reparto"
#   del EF - activa/desactiva los "Cambios Restringidos")
# - Direccion estructurada (todos EDITABLES, nacen DISABLED hasta Leer):
#   #nombreVia, #puerta, #manzana, #lote, #interiorNro, #blockNro,
#   #grupoNro, #sectorNro, #urbanizacion (+ varios inputs SIN id
#   intercalados entre estos - probablemente los selects de Tipo de Via/
#   Tipo de Urbanizacion que menciona el EF, re-explorar con mas detalle)
# - boton "Limpiar" (nace DISABLED)
# - #referenciaReparto, #referenciaLectura (EDITABLES, nacen DISABLED)
# - boton "Descargar PDF"
# - boton "Cerrar"
# - boton "Modificar" (nace DISABLED)
#
# selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.
#
# ============================================================================
# CONFIRMADO EN VIVO 14/11/2026 (cliente real 15 - SIN direccion postal de
# reparto habilitada: checkbox desmarcado, direccionPostal/ciudadPostal
# vacios, todo el bloque DIRECCION POSTAL estructurado deshabilitado)
# ============================================================================
# - Leer vacio: Ventana de Validacion "Ingrese Número de Cliente." (mismo
#   patron de los otros 8 modulos de este sprint).
# - Cliente inexistente (probado con "1"): "Cliente no existe."
# - Cliente 15: tras Leer, #numeroCliente queda disabled, el checkbox
#   "Tiene dirección postal de Reparto" nace DESMARCADO y el bloque
#   DIRECCION POSTAL estructurado (nombreVia/puerta/manzana/lote/
#   interiorNro/blockNro/grupoNro/sectorNro/urbanizacion + combos) queda
#   deshabilitado - el bloque REFERENCIAS (#referenciaReparto,
#   #referenciaLectura) SI queda editable aun sin direccion habilitada
#   (confirma CP170/CP182). El boton inferior "Cerrar" cambia a
#   "Cancelar" tras un Leer exitoso (mismo patron de otros RF).
# - El checkbox visual es un ant-checkbox de ng-zorro: el <input
#   type=checkbox> real esta oculto (is_visible()=False); hay que
#   clickear el wrapper visible (`label.ant-checkbox-wrapper` o
#   `span.ant-checkbox`) con force=True, NO el input directamente (timeout
#   de 30s si se intenta click() normal sobre el input).
# - FLUJO REAL de "Modificar" (no documentado en el EF/matriz, descubierto
#   en vivo): no es un solo dialogo. Son SIEMPRE 2 en cadena:
#     1. "Confirmación" / "¿Está seguro de la modificación?" (botones
#        Cancelar/Aceptar) - SIEMPRE aparece primero, pase lo que pase.
#     2. Solo si se responde "Aceptar" al (1): un segundo dialogo
#        "Ventana de Validación" con el resultado real - "Operación
#        realizada." si grabo OK, "No se han realizado modificaciones."
#        si no habia cambios, o el mensaje de error de validacion
#        especifico (ej. "Debe ingresar la dirección postal de Reparto"
#        para CP177) si fallo una regla de negocio.
#   Si se responde "Cancelar" al dialogo (1), el dialogo (2) NUNCA
#   aparece y NINGUN dato cambia (confirmado CP181) - pero la UI del
#   checkbox puede quedar visualmente marcada/desmarcada segun el ultimo
#   click del usuario aunque el backend no haya grabado nada: SIEMPRE
#   re-Leer (no solo mirar el DOM) para verificar el estado real tras
#   cualquier intento fallido o cancelado de Modificar.
# - Para volver a Leer un cliente cuando #numeroCliente ya esta disabled
#   (tras un Leer o un intento de Modificar previo), hay que clickear
#   primero el boton inferior "Cancelar"/"Cerrar" (reinicia la pantalla)
#   - sino el siguiente fill() sobre #numeroCliente cuelga 30s.
# - "Descargar PDF" (cliente 15 consultado, click normal SIN force):
#   descarga "ModificacionDirecciones_15.pdf".
# - "Manual" (click normal, sin force): descarga
#   "manual_usuario_direcciones.pdf".
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (CP174/175/180/183)
# ============================================================================
# - **CP174** (Tipo de Via seleccionado, Nombre de Via vacio): cliente
#   real **1413868** (ya tiene "CL - CALLE" cargado de antes) - vaciar
#   SOLO `#nombreVia` y Modificar -> pasa la Confirmacion normal (2
#   dialogos) y el SEGUNDO dialogo da "Debe de Ingresar el nombre de la
#   Via." Nada se graba (confirmado: `#nombreVia` sigue con su valor
#   real tras un re-Leer, sin necesidad de restaurar).
# - **CP175** (Puerta/Manzana/Lote los 3 vacios): cliente real 1413868,
#   vaciar SOLO `#puerta` (manzana/lote ya estaban vacios) y Modificar ->
#   "Ingrese <Nro de Puerta> o <Mz/UCV/UVC> o <Lote>" - **UN SOLO
#   dialogo, SIN el paso previo de Confirmacion** (contradice lo que
#   decia la ficha tecnica vieja de "siempre 2 dialogos sin excepcion" -
#   corregido: ver `modificar_direccion_confirmando()`, algunas
#   validaciones de campo se disparan ANTES de la Confirmacion, igual
#   patron que RF-07/RF-08). Tampoco graba nada.
# - **CP180/CP183 - el chequeo de autorizacion MODES5 SI aplica en esta
#   pantalla, a diferencia de RF-03/RF-04** (ahi el Leer deja pasar
#   normal a un cliente estado_cliente=5, el chequeo de autorizacion NO
#   bloquea nada - ver CP054/CP082). En RF-09 el Leer de un cliente
#   estado=5 (cliente real **3059**) tambien pasa normal, PERO el click
#   en **"Modificar" SI rechaza** con "El rol DACD no está autorizado
#   para efectuar esta acción." - confirmado 2 veces: (CP183) editando
#   solo `#referenciaReparto` sin tocar el checkbox de direccion postal,
#   y (CP180) marcando el checkbox "Tiene dirección postal de Reparto"
#   (que SI se puede marcar/editar para este cliente) sin siquiera llenar
#   la direccion - el rechazo de autorizacion tiene PRIORIDAD sobre
#   cualquier validacion de campos incompletos. Confirmado que nada se
#   graba en ambos casos (checkbox vuelve a quedar desmarcado al
#   re-Leer).
# HALLAZGO VIEJO (15/11/2026), QUEDO OBSOLETO - ver CP171 CONFIRMADO
#   mas abajo: a diferencia de CP180/183 (que SI bloquean), el cliente
#   real Cliente Libre **4040900** pasaba el Leer Y el Modificar
#   COMPLETAMENTE normal (con la fila PERLIB de DACD todavia vigente en
#   esa sesion, lo cual en realidad explicaba el pase sin bloqueo - no
#   era evidencia de que el chequeo no existiera). Un intento de
#   confirmar esto en vivo dejo temporalmente `#referenciaReparto` de
#   4040900 con texto de prueba ("PRUEBA CP171 TEMPORAL") tras un
#   "Operación realizada." real - restaurado a vacio y verificado en esa
#   misma sesion.
#
# **CP171 CONFIRMADO 17/11/2026**: cliente real **2098234** (sector 33
# "Clientes Libres", el mismo que confirmo CP066/RF-04) -> Leer ->
# "Cliente Libre — sin permisos suficientes." (em-dash real, mismo
# mensaje que CP151/RF-08, distinto del de RF-04/RF-07). Excepcion
# PERLIB de DACD ya vencida - sin mutar nada, Leer puro.
#
# ============================================================================
# COMBOS ng-select RESUELTOS 15/11/2026 (tienen id real en el <nz-select>,
# no en el <input> de busqueda interno - por eso el dump anterior de
# `input:not([id])` no los encontraba)
# ============================================================================
# #tipoVia (Via), #tipoManzana (Mz/Ucv/Uvc), #interiorTipo (Interior),
# #blockTipo (Block), #grupoTipo (Bar/Cmte/Grupo), #sectorTipo (Anexo/
# Sector), #tipoUrbanizacion (Tipo Urbanizacion), #distritoPostal
# (Distrito (Postal)). Abrir con `.click()` normal sobre el `nz-select`,
# las opciones salen en `nz-option-item`/`.ant-select-item-option`.
# **OJO - combo con virtual scroll** (mismo gotcha ya documentado del
# proyecto, "combo cdk-virtual-scroll subcontado"): un dump simple de
# `nz-option-item` tras abrir `#distritoPostal` para cliente 1413868 solo
# devolvio 26 de los distritos de Lima en orden alfabetico (hasta "SAN
# BARTOLO") - la lista real es mas larga, hace falta scrollear el panel
# virtual para leerla completa antes de usar esto para CP168/172.
#
# ============================================================================
# CONFIRMADO EN VIVO 15/11/2026 (CP167/CP172)
# ============================================================================
# - **CP167 CONFIRMADO**: cliente real de tabla `nucli` **4050375**
#   (mismo origen que CP148/CP036/CP057) -> "Cliente nuevo — use el
#   módulo de Nuevos Clientes." (mismo mensaje exacto de CP148/RF-08).
#
# HALLAZGO VIEJO (15/11/2026), QUEDO OBSOLETO Y REVERTIDO (ver CP168
#   CONFIRMADO y CP172 BLOQUEADO mas abajo, 17/11/2026) - evidencia
#   vieja borrada (`CP172/` + el CSV que lo marcaba OK): se armo el
#   scroll virtual del combo `#distritoPostal` (cliente 1413868) y dio
#   "38 distritos, todos dentro de Lima", interpretado como "DACD SIN la
#   funcion habilitante especial". **Este analisis estaba mal en 2
#   puntos**: (1) el scroll nunca volvia al tope del panel virtual
#   (`scrollTop += clientHeight` arrancando desde donde el combo abre,
#   nunca hacia atras) - perdio los primeros 4 distritos alfabeticamente
#   (Ancon, Ate-Vitarte, Barranco, Breña); (2) el criterio "fuera de
#   concesion = provincia de Cañete" (QUILMANA/NUEVO IMPERIAL/SAN
#   VICENTE DE CAÑETE) era una hipotesis de otra sesion/caso (RF-03,
#   via `nucli`), nunca confirmada por Desarrollo para este catalogo
#   especifico.
# ============================================================================
# CP168 CONFIRMADO / CP172 BLOQUEADO 17/11/2026 (Desarrollo respondio)
# ============================================================================
# - **Mecanismo real confirmado por Desarrollo**: la funcion habilitante
#   NO es JEFESUCU (ese rol en RF-09 solo da acceso al RECURSO
#   SRV.IMODIR, no a la funcion), es **SUPEFACT**
#   (`DOImodir.ObtenerFuncionSupefact`: `SELECT FIRST 1 rol_a FROM
#   funcion WHERE rol=<rol sesion> AND TRIM(rol_a)='SUPEFACT' AND
#   empresa=7 AND DATE(fecha_desde)<=TODAY AND DATE(fecha_hasta)>=TODAY`,
#   BD XNEAR/`dbtecnica`, tabla `funcion`). Catalogo real del combo:
#   `tabla` (nomtacla="COMUNA", `empresa='7' AND sucursal='0000'`) -
#   **42 distritos** con `valor BETWEEN 150100 AND 150199` (fuera de
#   concesion) vs **65** con `valor_alf[1,1]='S'` (de concesion) -
#   ambos numeros verificados exactos por BD. **DACD SI tiene SUPEFACT
#   vigente** (`funcion.fecha_desde=2025-12-03`, `fecha_hasta=2050-12-31`,
#   confirmado por BD) - por eso el combo de DACD SIEMPRE muestra los 42
#   fuera de concesion, nunca los 65 de concesion.
# - **CP168 CONFIRMADO SIN MUTAR NADA**: la precondicion ("usuario CON la
#   funcion habilitante") ya se cumple con DACD. Cuerpo corregido para
#   scrollear el panel virtual PRIMERO al tope (`scrollTop = 0`) antes de
#   empezar a contar - confirma los 42 distritos completos (incluye
#   Ancon/Ate-Vitarte/Barranco/Breña, que el intento viejo se perdia).
# - **CP172 CONFIRMADO 18/11/2026 (corrige el bloqueo de abajo, QUEDO
#   OBSOLETO)**: SUPEFACT retirado de DACD de verdad via el aplicativo
#   de roles del usuario (confirmado por BD, sin fila - resto de
#   funciones de DACD intactas, restaurado despues de confirmar).
#   Cliente real **1413868** (mismo de CP168) -> combo Distrito con
#   scroll completo (al tope primero, igual que CP168) -> **65
#   distritos exactos, SIN "ANCON"** (el unico de los 3 marcadores
#   originales que es realmente EXCLUSIVO de "fuera de concesion" -
#   `tabla`.COMUNA, `valor_alf[1,1]`; los otros 2 marcadores viejos,
#   Ate-Vitarte/Barranco, resultaron estar en AMBOS conjuntos a la vez,
#   no son mutuamente excluyentes - se valida con el COUNT exacto +
#   ANCON como marcador unico). Confirmado `--video`, sin mutacion
#   (Leer puro).
#
# HALLAZGO VIEJO (17/11/2026), QUEDO OBSOLETO - ver CP172 CONFIRMADO
#   arriba: se penso que la unica forma de probarlo era mutar SUPEFACT
#   (riesgoso, Desarrollo habia advertido sobre otro proyecto), y se
#   decidio no mutar, dejando `CUERPOS_REALES["CP172"]` eliminada a
#   proposito (`NotImplementedError`/"sin cuerpo"). El usuario
#   consiguio el retiro real de SUPEFACT via su aplicativo de roles
#   (mismo mecanismo ya usado para CP045/050/072/079/080), sin
#   necesidad de tocar BD directo.
# ============================================================================
# PENDIENTE
# ============================================================================
# - Por que #fechaModificacion aparece editable desde el inicio (sin Leer
#   previo) - confirmar si es realmente un campo de la cabecera o un
#   filtro de otra naturaleza.
# - CP176 (desmarcar casilla elimina el registro completo de direccion
#   postal) sigue DELIBERADAMENTE sin intentar sobre 1413868 (unico
#   cliente real con direccion postal completa conocido) hasta resolver
#   los combos de arriba, para no arriesgar perder la base de datos de
#   prueba sin forma de restaurarla.
# ============================================================================
#


def abrir_modificacion_direccion(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Modificacion De Direccion De Reparto"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_direccion(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        reiniciar_pantalla_direccion(app, frame)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_direccion_si_aparece(app, frame)


def reiniciar_pantalla_direccion(app, frame):
    """Clickea el boton inferior Cancelar/Cerrar para reactivar
    #numeroCliente antes de un nuevo Leer (ver gotcha en la ficha
    tecnica)."""
    boton = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
    if boton.count() and boton.first.is_visible():
        boton.first.click()
        app.wait_for_timeout(800)


def marcar_tiene_direccion_postal(app, frame):
    """Clickea el checkbox visual 'Tiene direccion postal de Reparto'
    (ant-checkbox de ng-zorro, el <input> real esta oculto - requiere
    force=True sobre el wrapper visible, ver ficha tecnica)."""
    frame.locator("label.ant-checkbox-wrapper, span.ant-checkbox").first.click(force=True)
    app.wait_for_timeout(500)


def cerrar_ventana_validacion_direccion_si_aparece(app, frame, intentos=15):
    """Polling para el dialogo simple 'Ventana de Validacion' con un
    solo boton Aceptar (Leer vacio/inexistente/OK). NO usar para
    Modificar - ese flujo son 2 dialogos en cadena, ver
    modificar_direccion_confirmando()/cancelar_confirmacion_modificar()."""
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            texto = frame.locator("body").inner_text()
            lineas = [l.strip() for l in texto.split("\n") if l.strip()]
            idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
            mensaje = lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None
            aceptar.last.click(force=True)
            app.wait_for_timeout(600)
            return mensaje
        app.wait_for_timeout(500)
    return None


def _dialogo_actual(app, frame, intentos, espera_ms=600):
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            return frame.locator("body").inner_text(), aceptar.last
        app.wait_for_timeout(espera_ms)
    return None, None


def _ultimo_mensaje(texto):
    if not texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def modificar_direccion_confirmando(app, frame):
    """Click 'Modificar' -> normalmente dialogo 'Confirmacion' (responde
    Aceptar) -> segundo dialogo 'Ventana de Validacion' con el resultado
    real (responde Aceptar), devuelve el mensaje del SEGUNDO dialogo
    ('Operación realizada.' / 'No se han realizado modificaciones.' /
    mensaje de error de validacion).

    EXCEPCION confirmada en vivo 15/11/2026 (CP175): algunas
    validaciones de campo (ej. Puerta/Manzana/Lote todos vacios) se
    disparan ANTES de llegar a pedir confirmacion - en ese caso aparece
    UN SOLO dialogo directo con el mensaje de error (sin "¿Está
    seguro"), igual que en RF-07/RF-08. Se detecta mirando si el primer
    dialogo contiene "¿Está seguro" antes de asumir que viene un
    segundo."""
    frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$")).click()
    texto1, aceptar1 = _dialogo_actual(app, frame, intentos=25)
    if aceptar1 is None:
        return None
    if "¿Está seguro" not in (texto1 or ""):
        aceptar1.click(force=True)
        app.wait_for_timeout(600)
        return _ultimo_mensaje(texto1)
    aceptar1.click(force=True)
    texto2 = None
    for _ in range(25):
        app.wait_for_timeout(400)
        actual = frame.locator("body").inner_text()
        if actual != texto1 and "Ventana de Validaci" in actual:
            texto2 = actual
            break
    aceptar2 = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    if texto2 is not None and aceptar2.count() and aceptar2.last.is_visible():
        aceptar2.last.click(force=True)
        app.wait_for_timeout(600)
    return _ultimo_mensaje(texto2)


def cancelar_confirmacion_modificar(app, frame):
    """Click 'Modificar' -> en el dialogo 'Confirmacion' responde
    'Cancelar' (no 'Aceptar') - el segundo dialogo NUNCA aparece y
    ningun dato cambia (confirmado en vivo, CP181)."""
    frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$")).click()
    cancelar = frame.get_by_role("button", name=re.compile(r"^\s*Cancelar\s*$"))
    for _ in range(25):
        if cancelar.count() and cancelar.last.is_visible():
            cancelar.last.click(force=True)
            app.wait_for_timeout(600)
            return
        app.wait_for_timeout(400)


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
            # CUENTA PROPIA (USUARIOS_ESPECIALES): empdela3 / rol DEL03 con `rol.area` = ''
            # (vacia) en dbtecnica.rol, dejada por el DBA tras la respuesta de Desarrollo
            # (H005: falta de acceso, no defecto). Mecanismo segun Desarrollo: rol.area vacia
            # o sin fila en `area` -> "No se encontró el área asignada al rol <ROL>."
            # Cliente 15 (el de RF-01). Si el sistema NO bloqueara y aplicara el cambio, el
            # caso falla y el valor original de la antigüedad de saldo hay que restaurarlo.
            app, frame = abrir_antiguedad_saldo(page, paso_excel=1)


            def _aviso_abierto(timeout_s=8):
                for _ in range(timeout_s * 2):
                    texto = frame.locator("body").inner_text()
                    if "Ventana de Validaci" in texto:
                        lineas = [l.strip() for l in texto.split("\n") if l.strip()]
                        idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
                        return lineas[idx + 2] if idx + 2 < len(lineas) else None
                    app.wait_for_timeout(500)
                return None


            def _cerrar_aviso():
                frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
                app.wait_for_timeout(700)


            mensajes = []
            frame.locator("#numeroCliente").fill("15")
            frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
            m = _aviso_abierto()
            if m:
                mensajes.append(("al consultar", m))
                capturar_paso(app, "mensaje_al_consultar_el_cliente", paso_excel=2)
                _cerrar_aviso()
            print(f"  Mensajes tras Leer: {mensajes!r}")
            if not mensajes:
                valor_original = frame.locator("#antiguedadSaldo").input_value()
                capturar_paso(app, "cliente_consultado_sin_area", paso_excel=2)
                boton_modificar = frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$"))
                if frame.locator("#antiguedadSaldo").is_disabled():
                    boton_modificar.click(force=True)
                    app.wait_for_timeout(800)
                m = _aviso_abierto(3)
                if m:
                    mensajes.append(("al presionar Modificar", m))
                    capturar_paso(app, "mensaje_al_presionar_modificar", paso_excel=2)
                    _cerrar_aviso()
                else:
                    frame.locator("#antiguedadSaldo").fill("3,00")
                    app.wait_for_timeout(300)
                    capturar_paso(app, "nuevo_valor_ingresado", paso_excel=3)
                    boton_modificar.click(force=True)
                    app.wait_for_timeout(1500)
                    texto = frame.locator("body").inner_text()
                    if "está seguro" in texto.lower():
                        capturar_paso(app, "dialogo_de_confirmacion", paso_excel=4)
                        frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
                        app.wait_for_timeout(1200)
                    m = _aviso_abierto(15)
                    if m:
                        mensajes.append(("al confirmar", m))
                        capturar_paso(app, "mensaje_de_regularizacion_de_area", paso_excel=5)
                        _cerrar_aviso()
            print(f"  Mensajes del sistema: {mensajes!r}")
            assert mensajes, "El sistema no mostro ningun mensaje: no se bloqueo la operacion por falta de area"
            assert any("No se encontró el área asignada al rol" in t for _, t in mensajes), f"El mensaje no pide regularizar la asignacion de area: {mensajes!r}"
            assert not any("Operación realizada" in t for _, t in mensajes), f"HALLAZGO: la modificacion SE APLICO pese a no tener area: {mensajes!r}"
            # El cambio no se aplico: el valor del cliente sigue siendo el original.
            cerrar_antiguedad_saldo(app, frame)
            leer_cliente_antiguedad_saldo(app, frame, "15")
            valor_final = frame.locator("#antiguedadSaldo").input_value()
            print(f"  Antigüedad de saldo del cliente 15 tras el rechazo: {valor_final!r}")
            assert valor_final != "3,00", f"El valor nuevo quedo aplicado: {valor_final!r}"
            capturar_paso(app, "valor_sin_cambios", paso_excel=5)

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
            # CAMBIO 18/11/2026 (PR000349-SP10): antes, un caso NO OK
            # descartaba el video en vez de armarlo (ver changelog de
            # web_lds_core.py, 2026-09-17 - asumia que un flujo sin
            # completar no ameritaba video). Esa asuncion no aplica a
            # los casos "Hallazgo registrado como defecto" de este
            # proyecto (CP121/055/081/077): el assert-fallo es
            # DELIBERADO, el video del intento real ES la evidencia -
            # confirmado con ffmpeg que el .webm descartado quedaba
            # truncado a la mitad (el intento de borrado fallaba por
            # el lock de Windows justo tras browser.close(), dejando
            # un archivo a medio flushear en vez de uno completo). Se
            # arma el video SIEMPRE que GRABAR_VIDEO, sin importar
            # _CASO_OK - solo el Word de evidencia sigue siendo
            # exclusivo de los casos OK.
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
