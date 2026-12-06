"""
CP-05 - Validar exclusiones del reporte y del cálculo histórico

RF: RF-04  |  CU: CU-01
Descripcion: Validar sectores 20/33, remarcadores y selección exclusiva BT5CA.
Precondiciones: Sectores y suministros identificados; indicador S/N según escenario.
Datos: • Suministro 1271921 – Sector 20, zona 225, tarifa BT5B; ejecución individual.
• Suministro 4024986 – Sector 33, zona 25, tarifa MT1; ejecución individual.
• Suministros 1271921 y 4024986 – Ejecución con sector 0 e indicador Solo AP = N.
• Suministro 1992819 – Sector 3, zona 13, tarifa BT5B, con remarcadores S.
• Suministro 1992820 – Sector 3, zona 13, tarifa BT5CA, sin remarcadores; ejecución con indicadores S y N.
• Suministro 741537 – Sector 30, zona 165, tarifa BT5A, sin remarcadores; ejecución con indicadores S y N.
Resultado esperado: • Sector 20 no permitido; no generar reporte para dicho sector.
• Sector 33 no permitido; no generar reporte para dicho sector.
• No procesar los sectores 20 y 33. Los suministros 1271921 y 4024986 no deberán aparecer en el reporte generado.
• No publicar el suministro 1992819 ni realizar los cálculos correspondientes.
• Con indicador S, publicar el suministro 1992820 con las columnas 17 y 18 iguales a 0.00. Con indicador N, no publicar el suministro.
• Con indicador S, no publicar el suministro 741537. Con indicador N, publicar el suministro con un consumo promedio histórico de 90.00 (columna 17) y un porcentaje de incremento de 22.22 (columna 18).

Pasos a seguir:
1. Consultar y registrar los datos correspondientes a cada escenario.
2. Ingresar a Web LDS con el rol EXPLFACT y seleccionar la ODT «REPORTE PARA EL ANEXO 4 - OSINERGMIN».
3. Ingresar los parámetros correspondientes a los datos de prueba y ejecutar el proceso (parámetros referenciales).
4. Verificar el resultado de la ejecución y descargar los reportes generados, cuando corresponda.
5. Validar las restricciones por sector, la inclusión o exclusión de suministros según la tarifa, remarcadores e indicador Solo AP, así como los valores de las columnas 17 y 18 del reporte, según corresponda.
"""
import html, json, os, re, shutil, struct, subprocess, sys, time, zipfile
from datetime import datetime
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar PR000379_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("PR000379_HEADLESS", "1") == "1"

# Con PR000379_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("PR000379_VIDEO", "0") == "1"

# Con PR000379_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("PR000379_WORD", "1") == "1"

# Con PR000379_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# PR000379_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("PR000379_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con PR000379_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("PR000379_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP-05"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Validar exclusiones del reporte y del cálculo histórico'
RF_CASO = 'RF-04'
CU_CASO = 'CU-01'
DESCRIPCION_CASO = 'Validar sectores 20/33, remarcadores y selección exclusiva BT5CA.'
RESULTADO_ESPERADO_CASO = '• Sector 20 no permitido; no generar reporte para dicho sector.\n• Sector 33 no permitido; no generar reporte para dicho sector.\n• No procesar los sectores 20 y 33. Los suministros 1271921 y 4024986 no deberán aparecer en el reporte generado.\n• No publicar el suministro 1992819 ni realizar los cálculos correspondientes.\n• Con indicador S, publicar el suministro 1992820 con las columnas 17 y 18 iguales a 0.00. Con indicador N, no publicar el suministro.\n• Con indicador S, no publicar el suministro 741537. Con indicador N, publicar el suministro con un consumo promedio histórico de 90.00 (columna 17) y un porcentaje de incremento de 22.22 (columna 18).'
PASOS_CASO = '1. Consultar y registrar los datos correspondientes a cada escenario.\n2. Ingresar a Web LDS con el rol EXPLFACT y seleccionar la ODT «REPORTE PARA EL ANEXO 4 - OSINERGMIN».\n3. Ingresar los parámetros correspondientes a los datos de prueba y ejecutar el proceso (parámetros referenciales).\n4. Verificar el resultado de la ejecución y descargar los reportes generados, cuando corresponda.\n5. Validar las restricciones por sector, la inclusión o exclusión de suministros según la tarifa, remarcadores e indicador Solo AP, así como los valores de las columnas 17 y 18 del reporte, según corresponda.'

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
# explotacion_odt.py - Explotacion de ODT (Web LDS) + Reporte Regulatorio Anexo 4 (bs_anexo4_osinerg).
#
# Ficha tecnica (validada en vivo 04/12/2026 con DCABA_DW, PR000379):
# - Ruta: Aplicaciones > Interno > Plataforma Web > Administracion > Explotacion Odt. Abre una pestana
#   nueva (Principal/NuevaPestana) con un iframe .../Interno/PlatafWeb/Admin/ExplotadorODT/Home/Index
#   (legacy jQuery/bootstrap, no Angular).
# - Principal: #txtNroOrden, #ddlEstadoOrden (Encolado/En Ejecucion/Finalizado), botones Filtrar,
#   Preparar Orden, Ver Listados, Limpiar. La grilla se llena via POST home/ObtenerOrdenes (JSON con
#   listaOrden[].Estado = BIEN | MAL cuando ya corrio, FechaEjecucion, NroLog).
# - Preparar Orden: #ddlSistemaOdt (CLIENTES) -> #ddlOdtAsociada (value BS_ANEXO4_OSI = "REPORTE PARA EL
#   ANEXO 4 - OSINERGMIN") -> #ddlRolFuncional (EXPLFACT). Procesos (checkbox .checkSeleccionProceso):
#   0 = "REPORTE PARA EL ANEXO 4 - OSINERGMIN" (indicador de emision exclusiva 'N'),
#   1 = "... - ALUMBRADO PUBLICO" (indicador 'S': solo BT5CA).
#   Tipo: SIEMPRE PROGRAMADA (#rdbTipoProgramada + #txtFechaSugerida dd/mm/yyyy + #txtHoraSugerida HH:MM):
#   las NORMAL quedan encoladas hasta que una persona de LDS las ejecuta (decision del usuario 04/12/2026).
#   Continuar abre el modal "Parametros" (#SECTOR, #ZONA_INICIAL, #ZONA_FINAL, #ANHO, #MES); el boton
#   Generar es un <span> dentro del modal. La orden se ejecuta ~10 s despues de la hora programada.
# - Shell: DIROBJ/bs_anexo4_osinerg.exe '7' ORDEN DIRLST &SECTOR &ZONA_INICIAL &ZONA_FINAL &ANHO &MES 'N'.
# - Salida: Ver Listados -> #ddlRolFuncionalListado = EXPLFACT -> rep_anexo4_osinerg_<sector>_<orden>.txt
#   (latin-1, 23 columnas separadas por TAB, fin de linea CRLF, 1 fila de cabecera). NO pulsar Eliminar.
# - Columnas (1-based): 1 Suministro, 5 Codigo de tarifa, 8 Nombre titular, 9 Direccion, 10 Fecha de
#   instalacion, 16 Consumo facturado del mes, 17 Consumo promedio historico, 18 Porcentaje de incremento.
# - El batch es SOLO LECTURA en BD (ET PR000379). Lanzarlo deja un registro de orden y el archivo.
#


RUTA_EXPLOTACION_ODT = ["Interno", "Plataforma Web", "Administración", "Explotación Odt"]
ODT_ANEXO4 = "BS_ANEXO4_OSI"
PROC_NORMAL, PROC_ALUMBRADO = 0, 1
COL_SUMINISTRO, COL_TARIFA, COL_NOMBRE, COL_DIRECCION, COL_FECHA_INST = 1, 5, 8, 9, 10
COL_CONSUMO_ACT, COL_PROMEDIO, COL_PORCENTAJE = 16, 17, 18
_ORDENES_VISTAS = {}

# ---- Capturas ANOTADAS en vivo (copia de _framework/anotar_evidencia.py; el CPxxx.py debe ser autonomo) ----
ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"
_JS_MARCAR = """([el, texto, color, pos]) => {
  const r = el.getBoundingClientRect();
  const b = document.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'4px solid '+color, borderRadius:'6px', zIndex:2147483646, pointerEvents:'none', boxShadow:'0 0 10px '+color});
  document.body.appendChild(b);
  if (!texto) return;
  const l = document.createElement('div'); l.className = '__qa_marca'; l.innerText = texto;
  const izq = pos === 'izq', arriba = pos === 'arriba', abajo = pos === 'abajo';
  Object.assign(l.style, {position:'fixed', top:(arriba ? r.top - 46 : abajo ? r.bottom + 10 : r.top + r.height/2 - 18) + 'px',
    left:(arriba || abajo) ? r.left + 'px' : (izq ? 'auto' : (r.right + 14) + 'px'), right: izq ? (window.innerWidth - r.left + 14) + 'px' : 'auto',
    background:color, color:'#fff', font:'bold 15px Segoe UI, Arial', padding:'6px 10px', borderRadius:'6px', zIndex:2147483647,
    maxWidth:'520px', whiteSpace:'pre-wrap', pointerEvents:'none'});
  document.body.appendChild(l);
}"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'50%', transform:'translateX(-50%)', bottom:'12px', background:c, color:'#fff',
    font:'bold 17px Segoe UI, Arial', padding:'10px 18px', borderRadius:'8px', zIndex:2147483647, maxWidth:'1400px', textAlign:'center',
    boxShadow:'0 2px 12px rgba(0,0,0,.4)'}); document.body.appendChild(d); }"""
_JS_LIMPIAR = "() => document.querySelectorAll('.__qa_marca').forEach(e => e.remove())"


def capturar_anotada(objetivo, nombre, paso_excel, marcas=(), franja_txt="", franja_color=VERDE, frame=None):
    """Dibuja (en vivo, sobre el DOM) recuadros/etiquetas y una franja explicativa, toma la captura y limpia.
    marcas: [(locator, texto, color, pos)] ubicados en `frame` (por defecto `objetivo`). La anotacion NUNCA rompe el caso."""
    frame = frame or objetivo
    try:
        for loc, texto, color, pos in marcas:
            try:
                if loc.count():
                    frame.evaluate(_JS_MARCAR, [loc.first.element_handle(timeout=3000), texto, color, pos])
            except Exception as e:
                print(f"  (aviso) marca omitida en {nombre}: {str(e)[:80]}")
        if franja_txt:
            objetivo.evaluate(_JS_FRANJA, [franja_txt, franja_color])
    except Exception as e:
        print(f"  (aviso) anotacion omitida en {nombre}: {str(e)[:80]}")
    try:
        capturar_paso(objetivo, nombre, paso_excel=paso_excel)
    finally:
        for o in {id(objetivo): objetivo, id(frame): frame}.values():
            try:
                o.evaluate(_JS_LIMPIAR)
            except Exception:
                pass



def abrir_explotacion_odt(page, paso_excel=None):
    """Abre Explotacion Odt (pestana nueva) y devuelve (app, frame)."""
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(1500)
    with page.context.expect_page(timeout=60000) as pi:
        for t in RUTA_EXPLOTACION_ODT:
            page.locator("a", has_text=re.compile(r"^\s*" + re.escape(t) + r"\s*$")).first.click()
            page.wait_for_timeout(1200)
    app = pi.value
    app.wait_for_load_state()
    f = None
    for _ in range(60):
        f = next((x for x in app.frames if "ExplotadorODT" in x.url), None)
        if f is not None and f.locator("#ddlEstadoOrden").count():
            break
        app.wait_for_timeout(1000)
    app.wait_for_timeout(2000)

    def _registrar(r):
        if "ObtenerOrdenes" in r.url:
            try:
                for o in r.json().get("listaOrden", []):
                    _ORDENES_VISTAS[str(o.get("NroOrden"))] = o
            except Exception:
                pass
    app.on("response", _registrar)
    capturar_anotada(app, "explotacion_odt", paso_excel, [
        (f.locator("#ddlEstadoOrden"), "Pantalla Explotacion Odt (rol EXPLFACT)", AZUL, "der"),
        (_boton(f, "Preparar Orden"), "1) Preparar Orden -> ODT del Anexo 4", NARANJA, "der"),
    ], "Explotacion Odt abierta: desde 'Preparar Orden' se crea la ODT 'REPORTE PARA EL ANEXO 4 - OSINERGMIN'", AZUL, frame=f)
    return app, f


def _boton(f, texto):
    return f.locator("button:visible, a:visible").filter(has_text=re.compile(r"^\s*" + re.escape(texto) + r"\s*$")).first


def lanzar_anexo4(app, f, sector, zona_ini, zona_fin, anho="2026", mes="06", proceso=PROC_NORMAL, etiqueta="", paso_excel=None):
    """Prepara y genera la ODT del Anexo 4 como PROGRAMADA (+2 min). Devuelve el numero de orden."""
    _boton(f, "Preparar Orden").click()
    app.wait_for_timeout(4000)
    f.locator("#ddlSistemaOdt").select_option(label="CLIENTES")
    app.wait_for_timeout(4000)
    f.locator("#ddlOdtAsociada").select_option(value=ODT_ANEXO4)
    app.wait_for_timeout(5000)
    assert f.locator("#ddlOdtAsociada").input_value() == ODT_ANEXO4, "No quedo seleccionada la ODT del Anexo 4"
    assert f.locator("#ddlRolFuncional").input_value() == "EXPLFACT", f"Rol funcional: {f.locator('#ddlRolFuncional').input_value()!r}"
    f.locator(".checkSeleccionProceso").nth(proceso).check()
    prog = datetime.now() + timedelta(minutes=2)
    f.locator("#rdbTipoProgramada").check()
    app.wait_for_timeout(800)
    f.locator("#txtFechaSugerida").evaluate(
        "(e,v)=>{e.removeAttribute('disabled'); e.value=v; e.dispatchEvent(new Event('change',{bubbles:true}))}",
        prog.strftime("%d/%m/%Y"))
    f.locator("#txtHoraSugerida").fill(prog.strftime("%H:%M"))
    _boton(f, "Continuar").click()
    app.wait_for_timeout(4000)
    modal = f.locator(".modal:visible").filter(has_text="Parámetros").last
    for campo, valor in (("SECTOR", sector), ("ZONA_INICIAL", zona_ini), ("ZONA_FINAL", zona_fin), ("ANHO", anho), ("MES", mes)):
        f.locator("#" + campo).fill(str(valor))
    capturar_anotada(app, f"parametros_{etiqueta or sector}", paso_excel, [
        (f.locator("#SECTOR"), f"Sector {sector}", VERDE, "der"),
        (f.locator("#ZONA_INICIAL"), f"Zona inicial {zona_ini}", VERDE, "der"),
        (f.locator("#ZONA_FINAL"), f"Zona final {zona_fin}", VERDE, "der"),
        (f.locator("#ANHO"), f"Anho {anho}", VERDE, "der"),
        (f.locator("#MES"), f"Mes {mes}", VERDE, "der"),
        (modal.get_by_text("Generar", exact=True), "2) Generar", NARANJA, "arriba"),
    ], f"Parametros del batch: sector {sector}, zonas {zona_ini}-{zona_fin}, periodo {anho}-{mes}, "
       + ("ALUMBRADO PUBLICO (indicador S)" if proceso == PROC_ALUMBRADO else "indicador N") + ", tipo PROGRAMADA (+2 min)", VERDE, frame=f)
    modal.get_by_text("Generar", exact=True).first.click()
    nro = ""
    for _ in range(30):
        app.wait_for_timeout(1000)
        nro = f.locator("#txtNroOrdenDetalle").input_value().strip()
        if nro:
            break
    assert nro, "La ODT no devolvio numero de orden"
    print(f"  Orden {nro} PROGRAMADA {prog:%H:%M} | sector={sector} zonas={zona_ini}-{zona_fin} periodo={anho}{mes} proceso={proceso}")
    capturar_anotada(app, f"orden_{nro}_encolada", paso_excel, [
        (f.locator("#txtNroOrdenDetalle"), f"Orden {nro} creada", VERDE, "der"),
    ], f"Orden {nro} PROGRAMADA a las {prog:%H:%M} y ENCOLADA (la cola de Pruebas solo procesa ordenes programadas)", VERDE, frame=f)
    _boton(f, "Regresar").click()
    app.wait_for_timeout(3000)
    return nro


def esperar_orden(app, f, nro, timeout_s=900, paso_excel=None, mal_esperado=False):
    """Filtra la orden como Finalizado hasta que tenga Estado BIEN/MAL. Devuelve el dict de ObtenerOrdenes."""
    fin = time.time() + timeout_s
    while time.time() < fin:
        f.locator("#txtNroOrden").fill(str(nro))
        f.locator("#ddlEstadoOrden").select_option(label="Finalizado")
        _boton(f, "Filtrar").click()
        app.wait_for_timeout(5000)
        o = _ORDENES_VISTAS.get(str(nro))
        if o and o.get("Estado") in ("BIEN", "MAL"):
            print(f"  Orden {nro}: {o.get('Estado')} ejecutada {o.get('FechaEjecucion')}")
            fila_o = f.locator("table:visible tbody tr", has_text=str(nro))
            if o.get("Estado") == "BIEN":
                marcas_o, txt_o, col_o = [(fila_o, f"Orden {nro}: BIEN", VERDE, "arriba")], f"Orden {nro} finalizada con estado BIEN: el batch genero el reporte", VERDE
            elif mal_esperado:
                marcas_o, txt_o, col_o = [(fila_o, f"Orden {nro}: MAL (esperado)", NARANJA, "arriba")], f"Orden {nro} MAL, resultado ESPERADO: este sector no se puede ejecutar de forma individual", NARANJA
            else:
                marcas_o, txt_o, col_o = [(fila_o, f"Orden {nro}: MAL", ROJO, "arriba")], f"Orden {nro} finalizo MAL (no esperado)", ROJO
            capturar_anotada(app, f"orden_{nro}_{o.get('Estado').lower()}", paso_excel, marcas_o, txt_o, col_o, frame=f)
            return o
        # Gotcha 04/12/2026: la orden aparece en "Finalizado" con FechaEjecucion (= INICIO) y Estado "" mientras
        # el batch SIGUE corriendo (sector 0 recorre todos los sectores: >15 min). NO darla por terminada ni descargar
        # el TXT: sale truncado (se corto en 416 KB a mitad de fila). Esperar solo BIEN/MAL.
        app.wait_for_timeout(20000)
    raise AssertionError(f"La orden {nro} no termino en {timeout_s} s")


def descargar_reporte(app, f, nro, destino_dir, paso_excel=None):
    """Ver Listados (rol EXPLFACT) -> descarga rep_anexo4_osinerg_*_<nro>.txt. Devuelve (ruta, filas)."""
    f.locator("#txtNroOrden").fill(str(nro))
    f.locator("#ddlEstadoOrden").select_option(label="Finalizado")
    _boton(f, "Filtrar").click()
    app.wait_for_timeout(5000)
    _boton(f, "Ver Listados").click()
    app.wait_for_timeout(4000)
    f.locator("#ddlRolFuncionalListado").select_option(label="EXPLFACT")
    app.wait_for_timeout(4000)
    modal = f.locator(".modal:visible").filter(has_text="Archivos Asociados").last
    fila = modal.locator("tbody tr", has_text=re.compile(r"_" + str(nro) + r"\.txt"))
    for _ in range(10):
        if fila.count():
            break
        app.wait_for_timeout(3000)
    if not fila.count():
        capturar_anotada(app, f"listado_orden_{nro}_sin_archivo", paso_excel, [
            (modal, f"Sin archivo para la orden {nro}", NARANJA, "arriba"),
        ], f"Ver Listados (EXPLFACT): la orden {nro} no genero archivo rep_anexo4_osinerg_*_{nro}.txt", NARANJA, frame=f)
        modal.get_by_text("Cerrar", exact=True).first.click()
        app.wait_for_timeout(1500)
        raise AssertionError(f"No aparece el archivo de la orden {nro} en Ver Listados (EXPLFACT)")
    capturar_anotada(app, f"listado_orden_{nro}", paso_excel, [
        (fila, f"Reporte de la orden {nro}", VERDE, "arriba"),
        (modal.get_by_text("Descargar", exact=True), "Descargar", NARANJA, "abajo"),
    ], f"Ver Listados (EXPLFACT): archivo rep_anexo4_osinerg_*_{nro}.txt generado; se descarga para validar sus columnas", VERDE, frame=f)
    fila.first.locator("input[type=checkbox]").first.check()
    with app.expect_download(timeout=120000) as di:
        modal.get_by_text("Descargar", exact=True).first.click()
    d = di.value
    ruta = Path(destino_dir) / d.suggested_filename
    d.save_as(ruta)
    modal.get_by_text("Cerrar", exact=True).first.click()
    app.wait_for_timeout(1500)
    return ruta, leer_reporte(ruta)


def leer_reporte(ruta):
    """Lee el TXT del Anexo 4: valida CRLF y 23 columnas; devuelve (cabecera, {suministro: [col1..col23]})."""
    raw = Path(ruta).read_bytes()
    assert raw.count(b"\n") == raw.count(b"\r\n"), "El reporte tiene fines de linea distintos de CRLF"
    lineas = [l for l in raw.decode("latin-1").split("\r\n") if l]
    filas = [l.split("\t") for l in lineas]
    malas = [i for i, x in enumerate(filas) if len(x) != 23]
    assert not malas, f"Filas sin 23 columnas (lineas {malas[:5]}): {[len(filas[i]) for i in malas[:5]]}"
    return filas[0], {x[0].strip(): x for x in filas[1:]}


def col(fila, n):
    return fila[n - 1]


def bd(sql, base="clientes"):
    """SELECT de evidencia (solo lectura) via _framework/informix_db.py de esta maquina."""
    ruta = r"C:\AUTOMATIZACION_LDS\_framework"
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    from informix_db import query
    r = query(sql, base=base)
    rows, cols = (r if isinstance(r, tuple) else (r, None))
    return [list(cols)] + [[("" if v is None else str(v)) for v in x] for x in rows] if cols else [[("" if v is None else str(v)) for v in x] for x in rows]


def mostrar_tabla(context, titulo, cabecera, filas, marcas=None, nota="", sql="", franja_txt="", franja_color=VERDE):
    """Abre una pestana con una tabla HTML (evidencia legible de BD o del reporte). marcas: {(fila_idx, col_idx): 'ok'|'error'|'info'}."""
    marcas = marcas or {}
    colores = {"ok": "#c8f7c5", "error": "#ffb3b3", "info": "#ffe0a3"}

    def celda(v, i, j, tag="td"):
        txt = html.escape(v).replace("\t", "<b style='color:#d00'>&lt;TAB&gt;</b>").replace(" ", "&middot;") if isinstance(v, str) else html.escape(str(v))
        bg = colores.get(marcas.get((i, j)), "")
        return f"<{tag} style='background:{bg}'>{txt}</{tag}>"
    cuerpo = "".join("<tr>" + "".join(celda(v, i, j) for j, v in enumerate(fila)) + "</tr>" for i, fila in enumerate(filas))
    cab = "<tr>" + "".join(f"<th>{html.escape(str(c))}</th>" for c in cabecera) + "</tr>"
    doc = (f"<html><head><meta charset='utf-8'><title>{html.escape(titulo)}</title><style>body{{font:14px Segoe UI,Arial;margin:18px}}"
           "table{border-collapse:collapse}td,th{border:1px solid #999;padding:4px 8px;font-family:Consolas,monospace;font-size:13px}"
           "th{background:#1f4e78;color:#fff}h2{color:#1f4e78}.nota{margin-top:10px;color:#333;white-space:pre-wrap}"
           ".sql{background:#1e1e1e;color:#9cdcfe;font:13px Consolas,monospace;padding:10px 14px;border-radius:6px;white-space:pre-wrap;margin-bottom:12px}</style></head>"
           f"<body><h2>{html.escape(titulo)}</h2>"
           + (f"<div><b>Consulta ejecutada en BD (Informix, solo lectura):</b></div><div class='sql'>{html.escape(sql)}</div>" if sql else "")
           + f"<div><b>Resultado ({len(filas)} fila(s)):</b></div><table>{cab}{cuerpo}</table><div class='nota'>{html.escape(nota)}</div>"
           "<div class='nota'>Espacios mostrados como &middot; ; tabuladores como &lt;TAB&gt;. Verde = coincide con lo esperado, rojo = no coincide, naranja = dato de origen.</div></body></html>")
    pg = context.new_page()
    pg.set_content(doc)
    pg.wait_for_timeout(1500)
    try:  # anotacion en vivo: la captura que se tome a continuacion ya sale marcada (el llamador cierra la pestana)
        if sql:
            pg.evaluate(_JS_MARCAR, [pg.locator(".sql").element_handle(), "Consulta SQL ejecutada en BD", NARANJA, "abajo"])
        pg.evaluate(_JS_MARCAR, [pg.locator("table").element_handle(), "", AZUL, "der"])
        if franja_txt:
            pg.evaluate(_JS_FRANJA, [franja_txt, franja_color])
    except Exception as e:
        print(f"  (aviso) anotacion de tabla omitida: {str(e)[:80]}")
    return pg


def evidencia_bd(context, titulo, sql, nota="", paso_excel=None, nombre="bd", base="clientes"):
    """Consulta (solo lectura) + tabla en pantalla + captura. Devuelve las filas (sin cabecera)."""
    res = bd(sql, base=base)
    cab, filas = res[0], res[1:]
    pg = mostrar_tabla(context, titulo, cab, filas, nota=nota, sql=sql, franja_txt=f"Datos de origen en BD ({len(filas)} fila(s)): referencia contra la que se valida el reporte", franja_color=NARANJA)
    capturar_paso(pg, nombre, paso_excel=paso_excel)
    pg.close()
    return filas


def verificar_columnas(context, titulo, reporte, esperados, paso_excel=None, nombre="validacion", recortar=False, nota=""):
    """esperados: lista de (suministro, columna, valor_esperado | None=no publicado, comentario).
    recortar=True compara sin espacios de relleno (columnas de ancho fijo, ej. col 5 de 2 caracteres: '  ' = vacio).
    Muestra la tabla con verde/rojo, captura y devuelve la lista de diferencias."""
    filas, marcas, difs = [], {}, []
    for i, (sum_, c, esp, coment) in enumerate(esperados):
        fila = reporte.get(str(sum_))
        if esp is None:
            obtenido = "(no publicado)" if fila is None else "(PUBLICADO)"
            ok = fila is None
            esp_txt = "(no publicado)"
        else:
            obtenido = "(no publicado)" if fila is None else col(fila, c)
            ok = fila is not None and (obtenido.strip() == esp.strip() if recortar else obtenido == esp)
            esp_txt = esp
        filas.append([str(sum_), str(c) if c else "-", esp_txt, obtenido, "OK" if ok else "NO OK", coment])
        marcas[(i, 3)] = "ok" if ok else "error"
        marcas[(i, 4)] = "ok" if ok else "error"
        if not ok:
            difs.append(f"{sum_} col {c}: esperado {esp_txt!r}, obtenido {obtenido!r}")
    pg = mostrar_tabla(context, titulo, ["Suministro", "Col", "Esperado", "Publicado en el reporte", "Resultado", "Regla"], filas, marcas, nota=nota,
                       franja_txt=f"Validacion del reporte: {len(esperados) - len(difs)} de {len(esperados)} celdas coinciden con lo esperado" + (" - HAY DIFERENCIAS (rojo)" if difs else ""), franja_color=ROJO if difs else VERDE)
    capturar_paso(pg, nombre, paso_excel=paso_excel)
    pg.close()
    return difs


def correr_anexo4(app, f, corridas, destino_dir, paso_lanzar=None, paso_esperar=None, paso_descargar=None):
    """corridas: lista de dicts {etiqueta, sector, zi, zf, proceso(opc), anho(opc), mes(opc)}.
    Lanza TODAS (PROGRAMADAS) y luego espera/descarga cada una. Devuelve {etiqueta: dict(orden, estado, ruta, reporte)}."""
    res = {}
    for c in corridas:
        nro = lanzar_anexo4(app, f, c["sector"], c["zi"], c["zf"], c.get("anho", "2026"), c.get("mes", "06"),
                            c.get("proceso", PROC_NORMAL), etiqueta=c["etiqueta"], paso_excel=paso_lanzar)
        res[c["etiqueta"]] = dict(orden=nro)
    for c in corridas:
        r = res[c["etiqueta"]]
        o = esperar_orden(app, f, r["orden"], timeout_s=c.get("timeout_s", 900), paso_excel=paso_esperar, mal_esperado=bool(c.get("descargar_siempre")))
        r["estado"] = o.get("Estado")
        r["ruta"], r["reporte"] = None, None
        if r["estado"] == "BIEN" or c.get("descargar_siempre"):
            try:
                r["ruta"], (r["cabecera"], r["reporte"]) = descargar_reporte(app, f, r["orden"], destino_dir, paso_excel=paso_descargar)
            except AssertionError as e:
                print(f"  (sin archivo) {c['etiqueta']}: {e}")
        print(f"  {c['etiqueta']}: orden {r['orden']} {r['estado']} filas={len(r['reporte']) if r['reporte'] is not None else '-'}")
    return res


def sql_historial(nc):
    return ("select f.corr_facturacion, f.fecha_facturacion, f.clave_lectura, f.tarifa, c.consumo_activo, c.consumo_activo_hp "
            f"from hisfac f, outer hisco c where c.numero_cliente = f.numero_cliente and c.corr_facturacion = f.corr_facturacion "
            f"and f.numero_cliente = {nc} order by 1 desc")


def calcular_esperado(filas, anho="2026", mes="06"):
    """Regla EF/ET PR000379 (RN-04..RN-07): hasta 6 facturaciones N anteriores a la del periodo, consumo activo + HP,
    sin prorrateo, corte por cambio de tarifa base (3 primeros caracteres), divisor = cantidad usada, 2 decimales;
    % = (actual - promedio) / promedio * 100, 0.00 si negativo o promedio 0; actual = solo consumo activo (nulo -> 0; -1 -> col 16 vacia).
    filas: resultado de sql_historial (sin cabecera). Devuelve dict con c16, c17, c18 y los indices usados/corte."""
    from decimal import Decimal, ROUND_HALF_UP
    per = f"{anho}-{mes}"
    act = [i for i, x in enumerate(filas) if x[1].startswith(per)]
    assert act, f"Sin facturacion del periodo {per}"
    ia = act[0]
    ca = int(filas[ia][0])
    cact = filas[ia][4]
    usados, corte, base, tot = [], None, None, Decimal(0)
    for i, x in enumerate(filas):
        if int(x[0]) >= ca or x[2].strip() != "N":
            continue
        if base is None:
            base = x[3].strip()[:3]
        if x[3].strip()[:3] != base:
            corte = i
            break
        tot += Decimal(x[4] or "0") + Decimal(x[5] or "0")
        usados.append(i)
        if len(usados) == 6:
            break
    n = len(usados)
    prom = (tot / n).quantize(Decimal("0.01"), ROUND_HALF_UP) if n else Decimal("0.00")
    centinela = cact.strip() in ("-1", "-1.0")
    actual = Decimal("0") if (cact in ("", None) or centinela) else Decimal(cact)
    pct = ((actual - prom) / prom * 100).quantize(Decimal("0.01"), ROUND_HALF_UP) if prom > 0 else Decimal("0.00")
    if pct < 0:
        pct = Decimal("0.00")
    return dict(c16="" if centinela else f"{actual:.2f}", c17=f"{prom:.2f}", c18=f"{pct:.2f}", n=n, usados=usados, corte=corte, actual=ia, total=f"{tot:.2f}")


def evidencia_calculo(context, nc, anho="2026", mes="06", paso_excel=None, nota=""):
    """Muestra el historial de facturacion (SQL real) con las facturaciones usadas en verde, la del periodo en naranja
    y la del corte en rojo; captura y devuelve el calculo esperado."""
    sql = sql_historial(nc)
    res = bd(sql)
    cab, filas = res[0], res[1:]
    e = calcular_esperado(filas, anho, mes)
    marcas = {}
    for j in range(len(cab)):
        marcas[(e["actual"], j)] = "info"
        for i in e["usados"]:
            marcas[(i, j)] = "ok"
        if e["corte"] is not None:
            marcas[(e["corte"], j)] = "error"
    hasta = max([e["actual"]] + e["usados"] + ([e["corte"]] if e["corte"] is not None else [])) + 3
    txt = (f"Suministro {nc}: facturacion del periodo (naranja) consumo activo = {filas[e['actual']][4] or 'NULO'}; "
           f"{e['n']} facturacion(es) normal(es) usadas (verde), suma activo+HP = {e['total']} -> promedio esperado {e['c17']}"
           + (f"; CORTE por cambio de tarifa base en la fila roja" if e["corte"] is not None else "")
           + f"; porcentaje esperado {e['c18']}. {nota}")
    pg = mostrar_tabla(context, f"Historial de facturacion - suministro {nc}", cab, filas[:hasta], marcas, nota=txt, sql=sql,
                       franja_txt=f"Suministro {nc}: verde = facturaciones usadas ({e['n']}), naranja = periodo actual, rojo = corte/exclusion -> promedio esperado {e['c17']}, porcentaje {e['c18']}", franja_color=VERDE)
    capturar_paso(pg, f"historial_{nc}", paso_excel=paso_excel)
    pg.close()
    return e


def ver_log_orden(app, f, nro, paso_excel=None):
    """Abre el detalle de la orden (doble clic), pestana Datos de Resultado; captura y devuelve el texto del log."""
    f.locator("#txtNroOrden").fill(str(nro))
    f.locator("#ddlEstadoOrden").select_option(label="Finalizado")
    _boton(f, "Filtrar").click()
    app.wait_for_timeout(5000)
    f.locator("table:visible tbody tr", has_text=str(nro)).first.dblclick()
    app.wait_for_timeout(5000)
    f.get_by_text("Datos de Resultado").first.click()
    app.wait_for_timeout(3000)
    txt = f.locator("#txtLog").input_value() if f.locator("#txtLog").count() else ""
    capturar_anotada(app, f"log_orden_{nro}", paso_excel, [
        (f.locator("#txtLog"), f"Log de la orden {nro}", NARANJA, "arriba"),
    ], f"Log de la orden {nro}: explica por que no se genero reporte del sector", NARANJA, frame=f)
    _boton(f, "Regresar").click()
    app.wait_for_timeout(3000)
    return txt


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
        opciones_contexto = {"viewport": {"width": 1600, "height": 900}, "accept_downloads": True}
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
            login(page, paso_excel=2)
            ctx = page.context
            evidencia_bd(ctx, "Datos de origen: sector, zona, tarifa e indicador de remarcadores",
                "select numero_cliente, sector, zona, tarifa, tiene_remarcadores, estado_cliente, fecha_ultima_fact from cliente where numero_cliente in (1271921, 4024986, 1992819, 1992820) order by 1",
                paso_excel=1, nombre="bd_sectores_remarcadores")
            otros = bd("select first 1 numero_cliente from cliente where sector = 3 and zona = 13 and tarifa <> 'BT5CA' and tiene_remarcadores = 'N' and estado_cliente = '0' and fecha_ultima_fact >= mdy(6,1,2026) order by 1")[1][0]
            app, f = abrir_explotacion_odt(page, paso_excel=2)
            corr = correr_anexo4(app, f, [
                dict(etiqueta="sector20_zona225", sector=20, zi=225, zf=225, descargar_siempre=True),
                dict(etiqueta="sector33_zona25", sector=33, zi=25, zf=25, descargar_siempre=True),
                dict(etiqueta="sector0_zona25", sector=0, zi=25, zf=25, timeout_s=3000),
                dict(etiqueta="sector0_zona225", sector=0, zi=225, zf=225, timeout_s=3000),
                dict(etiqueta="sector3_zona13_N", sector=3, zi=13, zf=13),
                dict(etiqueta="sector3_zona13_S_alumbrado", sector=3, zi=13, zf=13, proceso=PROC_ALUMBRADO),
            ], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)
            for k in ("sector20_zona225", "sector33_zona25"):
                log = ver_log_orden(app, f, corr[k]["orden"], paso_excel=4)
                print(f"  {k}: estado={corr[k]['estado']} filas={len(corr[k]['reporte']) if corr[k]['reporte'] is not None else 'sin archivo'} log={log[-300:]!r}")
            for k in ("sector0_zona25", "sector0_zona225", "sector3_zona13_N", "sector3_zona13_S_alumbrado"):
                assert corr[k]["estado"] == "BIEN" and corr[k]["reporte"] is not None, f"{k}: la ODT termino {corr[k]['estado']} sin reporte"
            r20, r33 = corr["sector20_zona225"]["reporte"] or {}, corr["sector33_zona25"]["reporte"] or {}
            rN, rS = corr["sector3_zona13_N"]["reporte"], corr["sector3_zona13_S_alumbrado"]["reporte"]
            filas, marcas = [], {}
            def fila(desc, ok, obtenido):
                marcas[(len(filas), 2)] = marcas[(len(filas), 3)] = "ok" if ok else "error"
                filas.append([desc, "", obtenido, "OK" if ok else "NO OK"])
            fila("Ejecucion individual sector 20: no genera reporte del sector", len(r20) == 0, f"{corr['sector20_zona225']['estado']} / {len(r20)} fila(s)")
            fila("Ejecucion individual sector 33: no genera reporte del sector", len(r33) == 0, f"{corr['sector33_zona25']['estado']} / {len(r33)} fila(s)")
            fila("Sector 0 zona 25: 4024986 (sector 33) no aparece", "4024986" not in corr["sector0_zona25"]["reporte"], f"{len(corr['sector0_zona25']['reporte'])} fila(s)")
            fila("Sector 0 zona 225: 1271921 (sector 20) no aparece", "1271921" not in corr["sector0_zona225"]["reporte"], f"{len(corr['sector0_zona225']['reporte'])} fila(s)")
            fila("Indicador N: 1992819 con remarcadores S no se publica", "1992819" not in rN, "no publicado" if "1992819" not in rN else "PUBLICADO")
            fila("Indicador N: 1992820 BT5CA no se publica", "1992820" not in rN, "no publicado" if "1992820" not in rN else "PUBLICADO")
            fila(f"Indicador N: {otros} (no BT5CA, sin remarcadores) se publica", otros in rN, "publicado" if otros in rN else "NO publicado")
            fila("Indicador S: 1992820 BT5CA se publica con col 17 = 0.00 y col 18 = 0.00", "1992820" in rS and col(rS["1992820"], COL_PROMEDIO) == "0.00" and col(rS["1992820"], COL_PORCENTAJE) == "0.00",
                 f"col17={col(rS['1992820'], COL_PROMEDIO)!r} col18={col(rS['1992820'], COL_PORCENTAJE)!r}" if "1992820" in rS else "NO publicado")
            fila("Indicador S: 1992819 con remarcadores S no se publica", "1992819" not in rS, "no publicado" if "1992819" not in rS else "PUBLICADO")
            fila(f"Indicador S: {otros} (no BT5CA) no se publica", otros not in rS, "no publicado" if otros not in rS else "PUBLICADO")
            tarifas_S = [x[1].strip() for x in bd("select numero_cliente, tarifa from cliente where numero_cliente in (" + ", ".join(rS) + ")")[1:]] if rS else []
            fila("Indicador S: todos los publicados son BT5CA (tarifa consultada en cliente)", bool(rS) and set(tarifas_S) == {"BT5CA"}, f"{len(rS)} fila(s): {sorted(set(tarifas_S))}")
            pg = mostrar_tabla(ctx, "CP-05 - Exclusiones del reporte y del calculo historico", ["Verificacion", "", "Obtenido", "Resultado"], filas, marcas,
                franja_txt=f"Exclusiones: {sum(1 for x in filas if x[3] == 'OK')} de {len(filas)} verificaciones cumplen lo esperado" + ("" if all(x[3] == "OK" for x in filas) else " - HAY DIFERENCIAS"),
                franja_color=VERDE if all(x[3] == "OK" for x in filas) else ROJO)
            capturar_paso(pg, "validacion_exclusiones", paso_excel=5)
            pg.close()
            malos = [x[0] for x in filas if x[3] != "OK"]
            assert not malos, "Exclusiones incorrectas: " + " | ".join(malos)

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
