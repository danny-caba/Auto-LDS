"""
CP018 - Aprobación del Supervisor Contratista

RF: RF-4  |  CU: CU-03
Descripcion: Validar que el Supervisor Contratista revisa en modo lectura (solo puede registrar el Código SAP) un documento Aprobado por Monitor de Calidad y lo aprueba.
Precondiciones: Usuario con rol Supervisor Contratista (Rol Funcional: MPT.SUPEXT.TEC / MPT.SUPEXT.ARCE) Documento en estado Aprobado por Monitor de Calidad de la empresa del Supervisor Contratista.
Datos: Documento en estado Aprobado por Monitor de Calidad generado en CP-MS024725-016. Para la advertencia: documento registrado sin Código SAP en CP-MS024725-007 y enviado a aprobación por el Monitor de Calidad (estado Aprobado por Monitor de Calidad, sin Código SAP).
Resultado esperado: El documento pasa a estado Aprobado por Contratista, avanza al Supervisor de Obra y se registra la auditoría con usuario y fecha/hora. Si el documento no tiene Código SAP, el sistema muestra una advertencia antes de confirmar la aprobación.

Pasos a seguir:
1. Ingresar a la Plataforma LDS con el usuario de la precondición y abrir Tecnico > Proyectos Y Obras > Proyectos De Transmisión > Control De Protocolos.
2. Acceder a Consulta General, elegir el Departamento y filtrar.
3. Seleccionar el documento y abrir el detalle en modo lectura.
4. Revisar datos, estado de aprobaciones, historial y evidencia.
5. Dar clic en Aprobar.
6. Verificar el PDF en el modal de aprobación.
7. Dar clic en Aceptar.
8. Verificar el estado.
9. Repetir los pasos 2 y 3 con el documento sin Código SAP registrado en CP-MS024725-007.
10. Dar clic en Aprobar y verificar en la pantalla emergente de Aprobación la advertencia «Falta el código SAP en [código del documento]. Al confirmar se le pedirá omitirlo».
11. Dar clic en Aceptar y, en el mensaje «¿Desea omitir y aprobar de todas formas?», dar clic en Aceptar.
12. Verificar que el documento pasa a estado Aprobado por Contratista sin Código SAP.
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar MS024725_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("MS024725_HEADLESS", "1") == "1"

# Con MS024725_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("MS024725_VIDEO", "0") == "1"

# Con MS024725_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("MS024725_WORD", "1") == "1"

# Con MS024725_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# MS024725_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("MS024725_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con MS024725_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("MS024725_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP018"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Aprobación del Supervisor Contratista'
RF_CASO = 'RF-4'
CU_CASO = 'CU-03'
DESCRIPCION_CASO = 'Validar que el Supervisor Contratista revisa en modo lectura (solo puede registrar el Código SAP) un documento Aprobado por Monitor de Calidad y lo aprueba.'
RESULTADO_ESPERADO_CASO = 'El documento pasa a estado Aprobado por Contratista, avanza al Supervisor de Obra y se registra la auditoría con usuario y fecha/hora. Si el documento no tiene Código SAP, el sistema muestra una advertencia antes de confirmar la aprobación.'
PASOS_CASO = '1. Ingresar a la Plataforma LDS con el usuario de la precondición y abrir Tecnico > Proyectos Y Obras > Proyectos De Transmisión > Control De Protocolos.\n2. Acceder a Consulta General, elegir el Departamento y filtrar.\n3. Seleccionar el documento y abrir el detalle en modo lectura.\n4. Revisar datos, estado de aprobaciones, historial y evidencia.\n5. Dar clic en Aprobar.\n6. Verificar el PDF en el modal de aprobación.\n7. Dar clic en Aceptar.\n8. Verificar el estado.\n9. Repetir los pasos 2 y 3 con el documento sin Código SAP registrado en CP-MS024725-007.\n10. Dar clic en Aprobar y verificar en la pantalla emergente de Aprobación la advertencia «Falta el código SAP en [código del documento]. Al confirmar se le pedirá omitirlo».\n11. Dar clic en Aceptar y, en el mensaje «¿Desea omitir y aprobar de todas formas?», dar clic en Aceptar.\n12. Verificar que el documento pasa a estado Aprobado por Contratista sin Código SAP.'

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
# Modulo: Control de Protocolos de Calidad (MS024725) - Control De Protocolos / Registro De Protocolos
# Descubierto/validado en vivo en MS024725 (24/11/2026) con DCABA_DW.
#
# Rutas de menu (ambas abren POPUP con iframe #aplicacion, app Angular MPT.Protocolos servida desde
# tk0s-web.luzdelsur.com.pe/tecnico/spo/proytran/protocolos/web):
#     Aplicaciones > Tecnico > Proyectos Y Obras > Proyectos De Transmisión > Control De Protocolos
#     Aplicaciones > Tecnico > Proyectos Y Obras > Proyectos De Transmisión > Registro De Protocolos
#
# GOTCHA DE CARGA (intermitente, confirmado 24/11/2026): a veces el iframe NO carga y queda en 'chrome-error'
# (401 en Formato/Obtener*, ObtenerOpciones bloqueado por ORB y un intento de framing de dldsweb bloqueado por CSP).
# Reabrir la pantalla (cerrar el popup y volver a clickear) suele cargar bien. Por eso abrir_protocolos() reintenta
# y espera hasta 30 s a que aparezca la raiz Angular Y un <select> dentro del iframe.
#
# FICHA TECNICA - Control De Protocolos (raiz app-principal):
# - Filtros: #filterDepartamento (Seleccione/DICLT/DICSET, OBLIGATORIO), #filterCodigoSap, #filterPc, #filterHes,
#   #filterContratista (Todos/Montajes e Ingeniería Arce/Tecsur), #filterActividad, #filterProtocolo (ambos dependen
#   del departamento), Estado (boton/dropdown SIN id, no es <select>), #filterFechaOperador (=,<,>,<=,>=,Entre) +
#   #filterFechaRealizado (type=date, nace deshabilitado hasta elegir operador).
# - Botones: Leer, Registrar, Descargar ZIP, Exportar Excel, Aprobar, Observar, Anular, Limpiar. Descargar ZIP, Aprobar,
#   Observar y Anular nacen DESHABILITADOS hasta marcar una fila (#selectAll marca todas).
# - Grilla: encabezado 'Resultado (N documentos)'. Sin Leer muestra 'Seleccione los filtros deseados y haga clic en Leer'.
#   Columnas DICLT: Codigo de Documento, PC, VAL/HES, CODIGO SAP, CONTRATISTA, ACTIVIDAD, NOMBRE DEL PROTOCOLO, TRAMO,
#   PROGRESIVA INICIAL, PROGRESIVA FINAL, ESTRUCTURA, METRADO EJECUTADO, UNIDAD, FECHA REALIZADA, HIPERVINCULO,
#   FORMATO DEL PROTOCOLO, CORRELATIVO, FECHA DE APROBACION EN SISTEMA, ESTADO, COMENTARIOS Y/O OBSERVACIONES,
#   COMENTARIOS DE CONTRATISTA. DICSET cambia TRAMO/PROGRESIVAS por ELEMENTO.
# - Catalogos: DICLT = Excavación y movimiento de tierras (DICLT-FR-OC-007), Instalación de tuberías HDPE (-018),
#   Vaciado de concreto en cámaras (-019). DICSET = Encofrado de estructuras (DICSET-FR-OC-008), Excavación en
#   subestación (-009), Vaciado de concreto en subestación (-010).
# - Estados vistos en datos reales: Registrado, Anulado, Aprobado Por Monitor De Calidad, Aprobado Por Supervisor.
#
# FICHA TECNICA - Registro De Protocolos (raiz app-registro-protocolos, subcomponentes app-informacion-general,
# app-codigo-sap, app-evidencias-documento):
# - #reg_departamento (DICLT/DICSET), #reg_proyecto (Proyecto Cañete=CAC25, Proyecto Chasqui=CHAQUISTEMC),
#   #reg_tipo_documento (Protocolo de Calidad), #reg_contratista (value = RUC: Arce 20550259321, Tecsur 20206018411),
#   #ig_4 (Actividad, aparece al elegir Departamento), #reg_protocolo (depende de Actividad), #ig_1/#ig_2/#ig_3
#   (PC / VAL/HES / CODIGO SAP), #ig_8..#ig_11 (estructura/metrado/unidad/fecha realizada), #reg_comentarios_contratista.
# - Botones: Nuevo Registro, Cancelar, Guardar en Servidor (ESCRIBE). Los helpers de este modulo NUNCA guardan.
# - DICLT agrega TRAMO/PROGRESIVA INICIAL/PROGRESIVA FINAL; DICSET agrega ELEMENTO.
#
# SEGURIDAD: Documento/ObtenerPermisos confirma que DCABA_DW tiene DIGPRO, CONPRO, SUPEXTPRO y SUPOBRPRO para los 2 contratistas.
# Los casos que aprueban/observan/anulan/guardan consumen datos reales y dejan PDF inmutable en Laserfiche: no automatizar sin OK.
#


RUTA_MENU_PROTOCOLOS = ["Tecnico", "Proyectos Y Obras", "Proyectos De Transmisión"]
PANTALLA_CONTROL = "Control De Protocolos"
PANTALLA_REGISTRO = "Registro De Protocolos"
RAIZ_CONTROL = "app-principal"
RAIZ_REGISTRO = "app-registro-protocolos"


def _enlace_visible(page, texto):
    patron = re.compile(r"^\s*" + re.escape(texto) + r"\s*$")
    candidatos = page.locator("a").filter(has_text=patron)
    return any(candidatos.nth(i).is_visible() for i in range(candidatos.count()))


def abrir_protocolos(page, pantalla, raiz, paso_excel=None, reintentos=3, espera_s=30):
    """Abre `pantalla` por menu y devuelve (app, frame) con la raiz Angular `raiz` lista.
    Reintenta ante la carga fallida intermitente del iframe (ver GOTCHA)."""
    ultimo_error = None
    for intento in range(1, reintentos + 1):
        if not _enlace_visible(page, pantalla):
            if not _enlace_visible(page, RUTA_MENU_PROTOCOLOS[0]):
                page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
                page.wait_for_timeout(500)
            for texto in RUTA_MENU_PROTOCOLOS:
                try:
                    _click_visible(page, texto)  # noqa: F821 (core)
                except RuntimeError:
                    pass
                page.wait_for_timeout(500)
        with page.expect_popup() as popup_info:
            _click_visible(page, pantalla)  # noqa: F821 (core)
        app = popup_info.value
        app.wait_for_load_state("networkidle")
        frame = app.locator("#aplicacion").content_frame
        listo = False
        for _ in range(espera_s * 2):
            try:
                if frame.locator(raiz).count() and frame.locator("select").count():
                    listo = True
                    break
            except Exception:
                pass
            app.wait_for_timeout(500)
        if listo:
            app.wait_for_timeout(1500)
            capturar_paso(app, "aplicacion_abierta", paso_excel=paso_excel)  # noqa: F821 (core)
            return app, frame
        ultimo_error = f"intento {intento}/{reintentos}: el iframe de {pantalla} no cargo"
        print(f"  (aviso) {ultimo_error}, reintentando...")
        app.close()
        page.wait_for_timeout(1500)
    raise RuntimeError(f"No se pudo abrir {pantalla}: {ultimo_error}")


def abrir_control_protocolos(page, paso_excel=None):
    return abrir_protocolos(page, PANTALLA_CONTROL, RAIZ_CONTROL, paso_excel=paso_excel)


def abrir_registro_protocolos(page, paso_excel=None):
    return abrir_protocolos(page, PANTALLA_REGISTRO, RAIZ_REGISTRO, paso_excel=paso_excel)


def elegir_departamento(app, frame, depto, selector="#filterDepartamento"):
    """Elige DICLT/DICSET y deja que carguen los catalogos dependientes (actividad/protocolo)."""
    frame.locator(selector).select_option(depto)
    app.wait_for_timeout(1500)


def opciones_select(frame, selector):
    """[(texto, value), ...] de un <select> del iframe."""
    return frame.locator(selector).evaluate("s => Array.from(s.options).map(o => [o.text.trim(), o.value])")


def total_resultado(frame):
    """N de 'Resultado (N documentos)' o None si el encabezado no esta."""
    m = re.search(r"Resultado \((\d+) documentos?\)", frame.locator("body").inner_text())
    return int(m.group(1)) if m else None


def leer_consulta(app, frame, espera_s=30):
    """Clic en Leer y espera a que termine la carga. Devuelve el total del encabezado (o None)."""
    frame.get_by_role("button", name="Leer").click()
    app.wait_for_timeout(1500)
    for _ in range(espera_s * 2):
        try:
            if not frame.locator("app-loading-overlay").first.is_visible():
                break
        except Exception:
            break
        app.wait_for_timeout(500)
    app.wait_for_timeout(1000)
    return total_resultado(frame)


def columnas_grilla(frame):
    """Textos de los <th> de la grilla de resultados (incluye la columna vacia del checkbox)."""
    return frame.locator("thead th").evaluate_all("t => t.map(x => x.innerText.trim())")


def filas_grilla(frame, max_filas=None):
    """Filas visibles como lista de listas de texto de celda (tbody tr)."""
    filas = frame.locator("tbody tr").evaluate_all("rs => rs.map(r => Array.from(r.cells).map(c => c.innerText.trim()))")
    return filas[:max_filas] if max_filas else filas


def estados_en_grilla(frame):
    """Valores de la columna ESTADO de las filas visibles."""
    columnas = [c.upper() for c in columnas_grilla(frame)]
    if "ESTADO" not in columnas:
        return []
    i = columnas.index("ESTADO")
    return [f[i] for f in filas_grilla(frame) if len(f) > i]


# ---------------------------------------------------------------------------------------------------------------
# Helpers de Fase 2 (validados en vivo 24/11/2026). NINGUNO confirma Aprobar/Observar/Anular/Guardar.
# - Detalle: clic en el codigo (button.code-link) abre un modal 'Detalle: <codigo>' (pestanas Informacion, Estado de
#   Aprobaciones, Historial, Evidencia Multimedia). Registrado -> 'Edicion habilitada (Monitor de Calidad)' con botones
#   Aprobar/Anular/Guardar; Aprobado por Monitor -> 'Solo lectura' (Aprobar/Observar); Aprobado por Supervisor ->
#   'Solo lectura' solo con Cerrar. Departamento/Proyecto/Tipo/Actividad/Contratista (#detalle_*) siempre deshabilitados.
# - Con 2+ filas marcadas los botones muestran contador: 'Descargar ZIP (2)', 'Aprobar (2)', etc. (usar regex, no exact).
# - Botones de accion segun fila marcada: Registrado -> Aprobar y Anular habilitados, Observar no; Aprobado por Monitor ->
#   Aprobar/Observar habilitados, Anular no; Aprobado por Supervisor -> solo Descargar ZIP.
# - Modal Aprobar: pestanas 'Resumen de Aprobacion' / 'Previsualizacion Documento' (iframe con el PDF), botones
#   'Cancelar' / 'Confirmar y Aprobar'. Modal Observar: 'Observacion y Resumen' / 'Previsualizacion Documento',
#   textarea de comentario, 'Cancelar' / 'Confirmar Observacion'.
# - Descargar ZIP: solo incluye Aprobado por Supervisor (PDF final en Laserfiche); documentos omitidos -> app-alert
#   'ZIP descargado con documentos omitidos'; si ninguno califica -> 'No se pudo descargar el ZIP' (sin descarga).
# - Registro: SAP inexistente muestra 'Codigo SAP no valido.' al salir del campo; Guardar con obligatorios incompletos
#   muestra app-alert 'Campos requeridos' y NO envia ningun POST.
# ---------------------------------------------------------------------------------------------------------------
def filas_por_estado(frame):
    """{estado: [indices de fila en tbody]} segun la columna ESTADO de la grilla actual."""
    columnas = [c.upper() for c in columnas_grilla(frame)]
    i = columnas.index("ESTADO")
    resultado = {}
    for n, fila in enumerate(filas_grilla(frame)):
        if len(fila) > i:
            resultado.setdefault(fila[i].strip(), []).append(n)
    return resultado


def codigo_de_fila(frame, indice):
    return frame.locator("tbody tr").nth(indice).locator("button.code-link").inner_text().strip()


def marcar_fila(frame, indice):
    frame.locator("tbody tr").nth(indice).locator("input[type=checkbox]").check()


def desmarcar_fila(frame, indice):
    frame.locator("tbody tr").nth(indice).locator("input[type=checkbox]").uncheck()


def estado_botones_accion(frame):
    """{'Descargar ZIP'|'Aprobar'|'Observar'|'Anular': habilitado(bool)}."""
    return {n: not frame.get_by_role("button", name=re.compile(r"^\s*" + re.escape(n) + r"(\s*\(\d+\))?\s*$")).is_disabled() for n in ("Descargar ZIP", "Aprobar", "Observar", "Anular")}


def texto_alerta(frame):
    alerta = frame.locator("app-alert")
    return re.sub(r"\s+", " ", alerta.first.inner_text()) if alerta.count() else ""


def cerrar_alerta(app, frame):
    """Cierra el app-alert con 'Aceptar' (si hay). Devuelve su texto."""
    texto = texto_alerta(frame)
    if texto:
        frame.locator("app-alert").get_by_role("button", name="Aceptar").first.click()
        app.wait_for_timeout(800)
    return texto


def abrir_detalle(app, frame, indice):
    """Abre el modal de detalle de la fila y devuelve el locator del modal."""
    frame.locator("tbody tr").nth(indice).locator("button.code-link").click()
    modal = frame.locator(".modal.show")
    modal.first.wait_for(timeout=20000)
    app.wait_for_timeout(2500)
    return modal.first


def _esperar_alerta(app, frame, max_s):
    """Texto del app-alert en cuanto aparece (hasta max_s s); '' si no aparece. Las alertas de aprobacion final tardan (Laserfiche)."""
    for _ in range(int(max_s * 2)):
        texto = texto_alerta(frame)
        if texto.strip():
            return texto
        app.wait_for_timeout(500)
    return ""


def esperar_sin_carga(app, frame, espera_s=30):
    """Espera a que desaparezca el app-loading-overlay (bloquea los clics mientras la app trabaja)."""
    for _ in range(espera_s * 2):
        try:
            if not frame.locator("app-loading-overlay .loading-backdrop").first.is_visible():
                return
        except Exception:
            return
        app.wait_for_timeout(500)


def cerrar_detalle(app, frame):
    esperar_sin_carga(app, frame)
    if frame.locator(".modal.show").count():
        frame.locator(".modal.show").get_by_role("button", name="Cerrar").first.click()
        app.wait_for_timeout(1000)


def guardar_detalle(app, frame, modal, capturar=None):
    """Pulsa Guardar en el detalle y acepta las alertas (ESCRIBE). Devuelve los textos vistos. Desde Observado la app
    pregunta 'Al guardar la correccion volvera a estado Registrado. ?Desea continuar?'."""
    modal.get_by_role("button", name="Guardar", exact=True).click()
    vistos = []
    for k in range(8):
        texto = _esperar_alerta(app, frame, 40 if k == 0 else 6)
        if not texto.strip():
            break
        vistos.append(texto)
        if capturar:
            capturar("alerta_guardar")
        frame.locator("app-alert").get_by_role("button", name="Aceptar").first.click()
    app.wait_for_timeout(1500)
    esperar_sin_carga(app, frame)
    return vistos


def abrir_modal_accion(app, frame, boton):
    """Clic en Aprobar u Observar (con una fila marcada) y devuelve el modal. NO confirma."""
    frame.get_by_role("button", name=re.compile(r"^\s*" + re.escape(boton) + r"(\s*\(\d+\))?\s*$")).click()
    modal = frame.locator(".modal.show").first
    modal.wait_for(timeout=20000)
    app.wait_for_timeout(2000)
    return modal


def cancelar_modal(app, frame):
    frame.locator(".modal.show").get_by_role("button", name=re.compile("Cancelar|Cerrar")).first.click()
    app.wait_for_timeout(1000)


def descargar_zip(app, frame, destino, timeout_ms=30000):
    """Clic en Descargar ZIP. Devuelve el nombre sugerido del archivo (guardado en `destino`) o None si no hubo descarga
    (la app responde con un app-alert; leerlo con texto_alerta)."""
    try:
        with app.expect_download(timeout=timeout_ms) as descarga:
            frame.get_by_role("button", name=re.compile("Descargar ZIP", re.I)).click()
        descarga.value.save_as(str(destino))
        app.wait_for_timeout(1200)
        return descarga.value.suggested_filename
    except Exception as e:
        if "Timeout" in type(e).__name__:
            app.wait_for_timeout(1000)
            return None
        raise


# ---------------------------------------------------------------------------------------------------------------
# Helpers de Fase 3 (ESCRIBEN datos reales; validados en vivo 24/11/2026 sobre documentos PROPIOS de la automatizacion).
# Regla de seguridad: los casos solo operan sobre documentos creados por ellos, identificados por un MARCADOR unico en
# 'Comentarios del contratista' (ej. 'AUTO-QA MS024725 CP009 <timestamp>'). Nunca tocar los documentos preexistentes: el
# rol no distingue autoria. Guardar crea el documento (POST Documento/GuardarDocumento) con alerta
# 'Se ha registrado satisfactoriamente el documento <CODIGO>.'; el codigo lleva correlativo y fecha: CACN25-DICLT-FR-OC-007-N006_24.11.26_<RUC>.
# Campos obligatorios al crear: Departamento, Proyecto, Contratista, Actividad, Formato de protocolo y Fecha realizada (#ig_11, type=date).
# Ciclo de aprobacion (grilla: marcar fila + Aprobar -> modal 'Confirmar y Aprobar' -> alerta 'Aprobacion Concluida ... Aceptar'):
#   Registrado -> Aprobado Por Monitor De Calidad -> Aprobado Por Contratista -> Aprobado Por Supervisor (3er nivel: PDF inmutable en Laserfiche).
#   Sin Codigo SAP: en el nivel 2 el modal avisa 'Falta el codigo SAP ... Al confirmar se le pedira omitirlo' y tras confirmar sale la alerta
#   '?Desea omitir y aprobar de todas formas?' (Cancelar/Aceptar); en el nivel 3 el modal dice 'No se aprobara hasta registrar un codigo SAP valido'.
# Registrar SAP: detalle del documento, #detalle_codigo_sap + Tab (spinner de validacion) y boton 'Registrar' (se habilita al validar).
# ---------------------------------------------------------------------------------------------------------------
def marca_unica(caso):
    return f"AUTO-QA MS024725 {caso} " + time.strftime("%Y%m%d-%H%M%S")


def _norm(s):
    import unicodedata
    return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().upper().strip()


def crear_documento(app, frame, caso, proyecto="CACÑ25", ruc="20550259321", actividad="Excavación y movimiento de tierras",
                    protocolo="DICLT-FR-OC-007", departamento="DICLT", fecha=None, comentario=None, sap=None, guardar=True, capturar=None, evidencia=None):
    """Llena el formulario de Registro De Protocolos (ya abierto) y Guarda. Devuelve (codigo, marca). Si guardar=False deja
    el formulario lleno sin guardar (codigo=None)."""
    marca = comentario if comentario is not None else marca_unica(caso)
    elegir_departamento(app, frame, departamento, selector="#reg_departamento")
    frame.locator("#reg_proyecto").select_option(proyecto)
    frame.locator("#reg_contratista").select_option(ruc)
    opciones = {_norm(t): v for t, v in opciones_select(frame, "#ig_4") if v}
    frame.locator("#ig_4").select_option(opciones[_norm(actividad)])
    app.wait_for_timeout(1200)
    frame.locator("#reg_protocolo").select_option(protocolo)
    app.wait_for_timeout(1800)
    frame.locator("#ig_11").fill(fecha or date.today().isoformat())
    if marca:
        frame.locator("#reg_comentarios_contratista").fill(marca)
    if sap:
        frame.locator("#ig_3").fill(sap)
        frame.locator("#ig_3").press("Tab")
        app.wait_for_timeout(4000)
    if evidencia:
        entradas = frame.locator("app-evidencias-documento input[type=file]")
        if not entradas.count():
            raise RuntimeError("El formulario de Registro no tiene un campo de evidencia (app-evidencias-documento input[type=file])")
        entradas.first.set_input_files(str(evidencia))
        app.wait_for_timeout(2000)
    if capturar:
        capturar("formulario_completo")
    if not guardar:
        return None, marca
    frame.get_by_role("button", name="Guardar en Servidor").click()
    for _ in range(40):
        app.wait_for_timeout(500)
        texto = texto_alerta(frame)
        if texto:
            break
    m = re.search(r"documento\s+(\S+?)\.?\s+Aceptar", texto)
    if not m:
        raise RuntimeError(f"No se pudo guardar el documento: {texto!r}")
    if capturar:
        capturar("documento_registrado")
    cerrar_alerta(app, frame)
    return m.group(1).rstrip("."), marca


def abrir_control_dicl(app_page, paso_excel=None, departamento="DICLT"):
    app, frame = abrir_control_protocolos(app_page, paso_excel=paso_excel)
    elegir_departamento(app, frame, departamento)
    leer_consulta(app, frame)
    return app, frame


def fila_por_codigo(frame, codigo, espera_s=12):
    """Indice de la fila del documento. Reintenta unos segundos: la grilla puede estar todavia cargando tras Leer."""
    for intento in range(max(1, espera_s // 2)):
        for i, fila in enumerate(filas_grilla(frame)):
            if len(fila) > 1 and fila[1].strip() == codigo:
                return i
        frame.owner.page.wait_for_timeout(2000)
    raise AssertionError(f"El documento {codigo} no aparece en la grilla")


def estado_de_codigo(frame, codigo):
    columnas = [c.upper() for c in columnas_grilla(frame)]
    return filas_grilla(frame)[fila_por_codigo(frame, codigo)][columnas.index("ESTADO")].strip()


def releer(app, frame):
    return leer_consulta(app, frame)


def _clic_boton_accion(frame, nombre):
    frame.get_by_role("button", name=re.compile(r"^\s*" + re.escape(nombre) + r"(\s*\(\d+\))?\s*$")).click()


def aprobar_documento(app, frame, codigo, capturar=None, omitir_sap=True, previsualizar=False):
    """Marca el documento, Aprobar -> Confirmar y Aprobar. Devuelve la lista de textos de alerta vistos. Con omitir_sap
    acepta '?Desea omitir y aprobar de todas formas?'. CONFIRMA una aprobacion real."""
    i = fila_por_codigo(frame, codigo)
    marcar_fila(frame, i)
    app.wait_for_timeout(500)
    modal = abrir_modal_accion(app, frame, "Aprobar")
    texto_modal = re.sub(r"\s+", " ", modal.inner_text())
    if capturar:
        capturar("modal_aprobacion")
    if previsualizar:
        modal.get_by_text(re.compile("Previsualizaci")).first.click()
        app.wait_for_timeout(3500)
        if capturar:
            capturar("modal_previsualizacion_pdf")
        if not modal.locator("iframe, embed, object").count():
            raise AssertionError("El modal de aprobacion no muestra el visor de PDF")
    modal.get_by_role("button", name=re.compile("Confirmar y Aprobar")).click()
    vistos = [texto_modal]
    for k in range(6):
        texto = _esperar_alerta(app, frame, 40 if k == 0 else 6)
        if not texto.strip():
            break
        vistos.append(texto)
        if capturar:
            capturar("alerta_aprobacion")
        if "omitir y aprobar" in texto and not omitir_sap:
            frame.locator("app-alert").get_by_role("button", name="Cancelar").first.click()
            app.wait_for_timeout(1000)
            break
        frame.locator("app-alert").get_by_role("button", name="Aceptar").first.click()
    app.wait_for_timeout(2000)
    releer(app, frame)
    return vistos


def observar_documento(app, frame, codigo, comentario, capturar=None):
    """Marca el documento, Observar, escribe el comentario y confirma (OBSERVA de verdad). Devuelve textos de alerta."""
    i = fila_por_codigo(frame, codigo)
    marcar_fila(frame, i)
    app.wait_for_timeout(500)
    modal = abrir_modal_accion(app, frame, "Observar")
    modal.locator("textarea").fill(comentario)
    app.wait_for_timeout(800)
    if capturar:
        capturar("modal_observacion_con_comentario")
    modal.get_by_role("button", name=re.compile("Confirmar Observaci")).click()
    vistos = []
    for k in range(6):
        texto = _esperar_alerta(app, frame, 40 if k == 0 else 6)
        if not texto.strip():
            break
        vistos.append(texto)
        if capturar:
            capturar("alerta_observacion")
        frame.locator("app-alert").get_by_role("button", name="Aceptar").first.click()
    app.wait_for_timeout(2000)
    releer(app, frame)
    return vistos


def anular_documento(app, frame, codigo, capturar=None):
    """Marca el documento y pulsa Anular (ANULA de verdad). Devuelve (texto_modal_o_alerta_previa, textos_alerta)."""
    i = fila_por_codigo(frame, codigo)
    marcar_fila(frame, i)
    app.wait_for_timeout(500)
    _clic_boton_accion(frame, "Anular")
    app.wait_for_timeout(2000)
    previo = re.sub(r"\s+", " ", frame.locator(".modal.show").first.inner_text()) if frame.locator(".modal.show").count() else texto_alerta(frame)
    if capturar:
        capturar("confirmacion_anulacion")
    return previo


def registrar_sap_en_detalle(app, frame, modal, sap):
    """En el modal de detalle: escribe el SAP, sale del campo (validacion) y pulsa Registrar. NO aprueba."""
    campo = modal.locator("#detalle_codigo_sap")
    campo.fill(sap)
    campo.press("Tab")
    app.wait_for_timeout(4000)
    modal.get_by_role("button", name="Registrar", exact=True).click()
    texto = _esperar_alerta(app, frame, 20)
    if texto.strip():
        cerrar_alerta(app, frame)
    return texto


def historial_de_detalle(app, modal):
    modal.get_by_text("Historial").first.click()
    app.wait_for_timeout(1500)
    return re.sub(r"\s+", " ", modal.inner_text())


def aprobaciones_de_detalle(app, modal):
    modal.get_by_text("Estado de Aprobaciones").first.click()
    app.wait_for_timeout(1500)
    return re.sub(r"\s+", " ", modal.inner_text())


def nuevo_registro(app, frame):
    """'Nuevo Registro' limpia el formulario; la app pide confirmacion con un app-alert (Aceptar)."""
    frame.get_by_role("button", name="Nuevo Registro").click()
    app.wait_for_timeout(1200)
    if texto_alerta(frame).strip():
        frame.locator("app-alert").get_by_role("button", name="Aceptar").first.click()
        app.wait_for_timeout(1200)


def buscar_por_marca(frame, prefijo):
    """Codigo del documento PROPIO mas reciente cuyo 'Comentarios del contratista' empieza con `prefijo`
    (ej. 'AUTO-QA MS024725 CP019'). None si no hay. Solo identifica documentos creados por la automatizacion."""
    columnas = [c.upper() for c in columnas_grilla(frame)]
    i_com = [k for k, c in enumerate(columnas) if "COMENTARIOS" in c and "CONTRATISTA" in c][0]
    candidatos = []
    for fila in filas_grilla(frame):
        if len(fila) > i_com and fila[i_com].strip().startswith(prefijo):
            candidatos.append((fila[i_com].strip(), fila[1].strip()))
    return max(candidatos)[1] if candidatos else None


def fila_completa(frame, codigo):
    """dict {COLUMNA: valor} de la fila del documento."""
    columnas = [c.upper() for c in columnas_grilla(frame)]
    fila = filas_grilla(frame)[fila_por_codigo(frame, codigo)]
    return {columnas[k]: fila[k].strip() for k in range(min(len(columnas), len(fila)))}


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
            import unicodedata
            def _n(s):
                return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().upper().strip()
            def _cols(frame):
                return [_n(c) for c in columnas_grilla(frame) if c.strip()]
            def _idx_col(frame, parte):
                cols = [_n(c) for c in columnas_grilla(frame)]
                for i, c in enumerate(cols):
                    if parte in c:
                        return i
                raise AssertionError(f"No hay columna que contenga {parte!r}: {cols}")
            def _valores(frame, parte):
                i = _idx_col(frame, parte)
                return [f[i].strip() for f in filas_grilla(frame) if len(f) > i]

            SAP_VALIDO_A = "2000011589"
            SAP_VALIDO_B = "2000011591"
            def _v(fila, parte):
                for k, v in fila.items():
                    if parte in _n(k):
                        return v
                raise AssertionError(f"No hay columna con {parte!r} en {list(fila)}")
            def _crear(caso, paso=3, **kw):
                ar, fr_ = abrir_registro_protocolos(page, paso_excel=1)
                cod, marca = crear_documento(ar, fr_, caso, capturar=lambda n: capturar_paso(ar, f"{caso.lower()}_{n}", paso_excel=paso), **kw)
                print(f"  Documento creado: {cod} | marca: {marca!r}")
                ar.close()
                return cod, marca
            def _estado(frame, cod, esperado):
                est = estado_de_codigo(frame, cod)
                print(f"  Estado de {cod}: {est}")
                assert est == esperado, f"{cod}: se esperaba {esperado!r} y esta {est!r}"
            def _flujo_hasta_contratista(app, frame, cod, paso, omitir=True):
                v1 = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"nivel1_{n}", paso_excel=paso))
                _estado(frame, cod, "Aprobado Por Monitor De Calidad")
                v2 = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"nivel2_{n}", paso_excel=paso), omitir_sap=omitir)
                _estado(frame, cod, "Aprobado Por Contratista")
                return v1, v2
            def _historial(app, frame, cod):
                """(modal, texto_del_historial, texto_de_informacion): el texto de Informacion se toma ANTES de cambiar de pestana
                (la nota 'Edicion habilitada'/'Solo lectura' solo esta en la pestana Informacion)."""
                modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
                info = modal.inner_text()
                texto = historial_de_detalle(app, modal)
                return modal, texto, info

            # ESCRIBE: (1) documento con SAP valido -> aprobacion del Supervisor Contratista sin advertencia; (2) documento SIN SAP -> advertencia y omision.
            cod_a, _ = _crear("CP018", paso=2, sap=SAP_VALIDO_A)
            cod_b, _ = _crear("CP018B", paso=2)
            app, frame = abrir_control_dicl(page, paso_excel=3)
            v1, v2 = _flujo_hasta_contratista(app, frame, cod_a, paso=5)
            print(f"  Documento con SAP - mensajes nivel 2: {[v[:140] for v in v2]}")
            assert "Falta el código SAP" not in v2[0], "Un documento con SAP no deberia mostrar la advertencia de SAP"
            assert any("Se aprobaron con éxito 1" in v for v in v2)
            modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod_a))
            hist = historial_de_detalle(app, modal)
            print(f"  Historial: {hist[-340:]!r}")
            capturar_paso(app, "auditoria_supervisor_contratista", paso_excel=8)
            assert re.search(r"Aprobado Supervisor Contratista Aprobado .+ \d{2}/\d{2}/\d{4}|\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2} Aprobado Supervisor Contratista Aprobado", hist), "No se registro la auditoria del Supervisor Contratista"
            cerrar_detalle(app, frame)
            # Segundo documento: sin SAP
            v1b = aprobar_documento(app, frame, cod_b, capturar=lambda n: capturar_paso(app, f"b_nivel1_{n}", paso_excel=9))
            _estado(frame, cod_b, "Aprobado Por Monitor De Calidad")
            v2b = aprobar_documento(app, frame, cod_b, capturar=lambda n: capturar_paso(app, f"b_nivel2_{n}", paso_excel=10), omitir_sap=True)
            print(f"  Documento sin SAP - mensajes nivel 2: {[v[:200] for v in v2b]}")
            assert f"Falta el código SAP en {cod_b}" in v2b[0] and "OMITIRLO" in _n(v2b[0]), f"El modal no muestra la advertencia esperada: {v2b[0][:300]!r}"
            assert any("omitir y aprobar de todas formas" in v for v in v2b[1:]), f"No se pidio confirmar la omision: {v2b}"
            capturar_paso(app, "documento_sin_sap_aprobado_por_contratista", paso_excel=12)
            _estado(frame, cod_b, "Aprobado Por Contratista")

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
