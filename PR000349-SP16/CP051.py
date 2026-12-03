"""
CP051 - Registrar los documentos del contraste en Alchemy

RF: RF-04  |  CU: CU-44
Descripcion: Verificar que tras la confirmación la información de la semana queda registrada para ser cargada a la base de Alchemy y se informa el resultado.
Precondiciones: Debe asignarse el rol funcional con el recurso de pantalla `MMBLOBS` de la pantalla de Registro de Documentos en Alchemy, con permiso de `W`, en el sistema de seguridad `SISTEC`. El archivo de cargos fue validado sin registros observados y está elegida la opción de carga (agregar a los archivos existentes o eliminar los existentes).
Datos: **Data de precondición — Tipo B (alta o modificación obligatoria, con reversa al terminar el caso):** -- 1) Semestre y semana del caso: el semestre 2026-S2 está configurado y en estado `R` — medido en PRUEBAS el 2026-10-22: `SELECT anno, sem_anno, estado FROM mm_semestre WHERE nro_empresa = '7' AND anno = 2026 AND sem_anno = 'S2';` y la semana 29 de 2026-S2 existe y va del 2026-07-13 al 2026-07-18: `SELECT anno, sem_anno, nro_semana, fecha_inicio, fecha_termino FROM mm_semana WHERE nro_empresa = '7' AND anno = 2026 AND sem_anno = 'S2' AND nro_semana = 29;`. -- 2) SELECT DE VERIFICACIÓN previo: `SELECT COUNT(*) AS medidores FROM mm_base_contraste WHERE nro_empresa = '7' AND anno = 2026 AND TRIM(sem_anno) = 'S2' AND nro_semana = 29;` — debe devolver 12 después del alta (en PRUEBAS, sin la data, devuelve 0). -- 3) PRECONDICIÓN (INSERT) de los medidores contrastados de la semana: `INSERT INTO mm_base_contraste (nro_empresa, anno, sem_anno, nro_semana, numero_cliente, numero_medidor, marca_medidor, estado, secuencia, tipo_contraste, fase, ruc_contratista, cuadrilla, fecha_real_ctr, hora_real_ctr, aud_ing_rol, aud_ing_fec) SELECT '7', s.anno, s.sem_anno, s.nro_semana, s.numero_cliente, s.numero_medidor, s.marca_medidor, 'N', (SELECT COUNT(*) FROM mm_base_semestral s2 WHERE s2.nro_empresa = '7' AND s2.anno = 2026 AND TRIM(s2.sem_anno) = 'S2' AND s2.nro_semana = 29 AND s2.numero_cliente <= s.numero_cliente AND s2.numero_cliente IN (1303, 7438, 8340, 14703, 21337, 31365, 35867, 36942, 41197, 42554, 44091, 44388)), s.tipo_contraste, s.fase, '20388101971', 1, TO_DATE('2026-07-13','%Y-%m-%d'), 800, 'QAS16', CURRENT FROM mm_base_semestral s WHERE s.nro_empresa = '7' AND s.anno = 2026 AND s.sem_anno = 'S2' AND s.nro_semana = 29 AND s.numero_cliente IN (1303, 7438, 8340, 14703, 21337, 31365, 35867, 36942, 41197, 42554, 44091, 44388);` — 12 filas; suministro, medidor, marca, fase y tipo de contraste se derivan de la base semestral del mismo semestre, así que la pantalla los encuentra con su join de medidor, cliente y sucursal (verificado 12 de 12 antes del alta). El RUC 20388101971 es un contratista vigente de la empresa 7. -- 4) SELECT DE VERIFICACIÓN del contratista y del semestre que se van a registrar: `SELECT anno, sem_anno, descripcion FROM mm_semestre WHERE nro_empresa = '7' AND anno = 2026 AND sem_anno = 'S2';` y `SELECT ruc_contratista, razon_social FROM mm_contratista WHERE empresa = '7' AND estado = 'A';` — existen en PRUEBAS. -- 5) REVERSA obligatoria al terminar el caso: `DELETE FROM mm_base_contraste WHERE nro_empresa = '7' AND anno = 2026 AND TRIM(sem_anno) = 'S2' AND nro_semana = 29 AND aud_ing_rol = 'QAS16';`. — Datos de entrada: Archivo de cargos validado sin registros observados; opción de carga elegida y tipo de documento de la semana.
Resultado esperado: El sistema verifica que el archivo haya sido validado, pide confirmación —«Seguro de grabar la información contenida en el archivo excel ? / Esta información sera cargada posteriormenete a una base de alchemy»—, graba la información de la semana con el tipo de documento y la opción de carga elegidos y avisa «Se actualizó la información lista para ser registrada en alchemy».

Pasos a seguir:
1. Leer (CP045) y validar (CP048) el archivo de cargos. 2. Elegir la opción de carga. 3. Presionar Grabar y confirmar la operación. 4. Verificar el mensaje y la información de la semana lista para su registro en Alchemy.
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar PR000349-SP16_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("PR000349-SP16_HEADLESS", "1") == "1"

# Con PR000349-SP16_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("PR000349-SP16_VIDEO", "0") == "1"

# Con PR000349-SP16_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("PR000349-SP16_WORD", "1") == "1"

# Con PR000349-SP16_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# PR000349-SP16_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("PR000349-SP16_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con PR000349-SP16_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("PR000349-SP16_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP051"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Registrar los documentos del contraste en Alchemy'
RF_CASO = 'RF-04'
CU_CASO = 'CU-44'
DESCRIPCION_CASO = 'Verificar que tras la confirmación la información de la semana queda registrada para ser cargada a la base de Alchemy y se informa el resultado.'
RESULTADO_ESPERADO_CASO = 'El sistema verifica que el archivo haya sido validado, pide confirmación —«Seguro de grabar la información contenida en el archivo excel ? / Esta información sera cargada posteriormenete a una base de alchemy»—, graba la información de la semana con el tipo de documento y la opción de carga elegidos y avisa «Se actualizó la información lista para ser registrada en alchemy».'
PASOS_CASO = '1. Leer (CP045) y validar (CP048) el archivo de cargos. 2. Elegir la opción de carga. 3. Presionar Grabar y confirmar la operación. 4. Verificar el mensaje y la información de la semana lista para su registro en Alchemy.'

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
# Procesos de Calculo de Ruta Optima (PR000349-SP16, RF-01, 24 casos).
#
# Ruta de menu real: Aplicaciones > Comercial > Procesos De Calculo De
# Ruta Optima. Se abre como POPUP (page.expect_popup()), no como iframe
# #aplicacion en la misma pestana (confirmado en vivo 18/11/2026) - la
# popup ES la app directamente (sin wrapper #aplicacion visible en el
# dump inicial - verificar de nuevo al escribir el primer caso real si
# aparece mas adelante, algunas apps de este portal lo usan solo en
# ciertos flujos).
#
# Permiso: recurso SISTEC `MMCALRO` (R/W/D/X, los 4 en uso: R=Leer,
# W=Agregar/Modificar, D=Eliminar, X=Procesar). Ademas, la pantalla
# PRINCIPAL (esta) tiene una validacion ADICIONAL de rol que el EF dice
# explicitamente "no se puede reconstruir del sistema original" -
# posible bloqueo aunque MMCALRO este bien asignado (igual patron que
# MODES5/JEFESUCU de otros proyectos). DCABA_DW (Melquisedec_02) ya
# confirmado con acceso OK (18/11/2026).
#
# Filtros reales (ids confirmados via exploracion en vivo 18/11/2026):
# - select#tipo, select#tipoMedicion, select#modoCalculo (nz-select)
# - select#anno, select#semestre, select#rucContratista (nz-select)
# - button "Leer" (dispara la grilla, SIN filtrar nada por default
#   tambien funciona - confirmado que "Leer" sin tocar ningun filtro
#   trae TODA la grilla real, 42 procesos)
# Botones de la pantalla: Leer, Refrescar, Agregar, Modificar, Eliminar,
# Consultar, Procesar, Visualizar, Cancelar.
#
# **GOTCHA confirmado en vivo**: `get_by_role("button", name=re.compile(...))`
# NO matcheaba el boton "Leer" pese a que su texto visible (confirmado
# via `inner_text()` en un loop manual sobre `get_by_role("button")`)
# decia literalmente "Leer" - el nombre accesible computado por
# Playwright difiere del inner_text en esta pantalla (posible espacio/
# icono dentro del boton). Usar SIEMPRE el patron de iterar
# `frame.get_by_role("button")` y comparar `.inner_text().strip()` en
# vez de `get_by_role("button", name=...)` para encontrar "Leer" en
# esta pantalla especifica.
#
# **Grilla real (CONFIRMADA EN VIVO 18/11/2026, "Leer" sin filtros)**:
# 42 procesos reales, codigos 1-42, TODOS con Tipo="CONTRASTE", Tipo de
# Medicion=VACIO (en blanco para los 42, sin excepcion - posible gotcha
# de decodificacion de catalogo a verificar al escribir CP001, que
# justamente pide verificar "descripciones de catalogo decodificadas"),
# Modo de Calculo="DISTANCIA MINIMA", Anos 2005-2026 (I y II semestre
# cada uno, con huecos puntuales). Columnas: Codigo, Tipo, Tipo de
# Medicion, Modo de Calculo, Ano, Semestre, Config. Conforme, En
# Proceso, Realizado. **TODOS los 42 procesos tienen "En Proceso"="No"**
# - no hay ningun proceso real "en calculo" en este ambiente, lo cual
# bloquea CP004 ("Rechazar modificacion de un proceso con el calculo en
# ejecucion") por falta de dato, salvo que se pueda generar uno
# disparando "Procesar" de verdad (riesgo: mutacion real, confirmar con
# el usuario antes). La mayoria tiene "Config. Conforme"="Si" y
# "Realizado"="Si" (ej. procesos 2-18, 20-24, 28-30, 32, 37-42) - estos
# sirven como candidatos para CP002 (Refrescar) y para RF-02 (necesita
# un proceso Realizado="Si" para CP025).
#
# Componente Angular raiz: pendiente de confirmar (no se vio en el dump
# inicial - revisar con page.content() si hace falta un selector_pantalla
# especifico para abrir_aplicacion(), o si basta usar directamente el
# popup `app` sin iframe).
#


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


#
# Consulta de Resultados de Proceso de Ruta Optima (PR000349-SP16, RF-02,
# 9 casos, SOLO LECTURA).
#
# Ruta de menu real: Aplicaciones > Comercial > Consulta De Resultados
# De Ruta Optima. Se abre como POPUP (page.expect_popup()).
#
# Permiso: recurso SISTEC `MMCSRUT`, SOLO `R` (ningun caso de este RF
# pide W/D/X). DCABA_DW (Melquisedec_02) confirmado con acceso OK
# (18/11/2026).
#
# Campos reales (confirmados via exploracion en vivo 18/11/2026):
# - input#codProceso (type=number) - OBLIGATORIO, sin el, "Leer" da
#   "Ingrese el código del proceso de Ruta Optima." (Ventana de
#   Validacion con boton Aceptar) - confirma el mensaje esperado de
#   CP026 ("Rechazar consulta de un proceso no realizado" - ojo, hay que
#   distinguir el escenario "sin codigo" de "proceso no realizado", ver
#   nota abajo).
# - input#soloProgramados (checkbox) "Visualizar solo medidores
#   anteriormente programados"
# - Filtros secundarios: select#prioridad, select#tipoContraste,
#   select#zona, select#fase, select#sucursal, select#nroSemanaSug,
#   select#distrito; input#rucContratista, input#codSet, input#numAlmd,
#   input#tipNod, input#numeroCliente, input#numNod (todos texto libre)
# - Botones: Leer, Siguientes, Detalles, A Excel, Cancelar (x2).
#
# **Usar el mismo patron de `_boton_por_texto()` (iterar y comparar
# inner_text().strip()) que RF-01** en vez de
# `get_by_role("button", name=...)` - no confirmado si esta pantalla
# tiene el mismo problema de nombre accesible, pero el patron es
# seguro/generico igual.
#
# **Candidatos reales para CP025 (codigo de proceso Realizado="Si")**:
# ver la ficha de `procesos_ruta_optima.py` (RF-01) - los procesos 2-18,
# 20-24, 28-30, 32, 37-42 tienen Realizado="Si" en la grilla de RF-01.
# Falta confirmar cual trae RESULTADOS reales (suministros asignados) en
# ESTA pantalla - no es automatico que "Realizado=Si" en RF-01 implique
# datos en la grilla de RF-02, hay que probarlo en vivo antes de fijar
# el candidato final de CP025.
#
# **CP026 ("Rechazar consulta de un proceso no realizado") - CUIDADO**:
# el mensaje confirmado en vivo ("Ingrese el código del proceso de Ruta
# Optima.") es el de CODIGO VACIO, NO necesariamente el de "proceso no
# realizado" que pide el caso - son 2 validaciones DISTINTAS
# potencialmente con mensajes distintos. Antes de escribir el cuerpo de
# CP026, probar con un codigo de proceso REAL pero con Realizado="No" en
# RF-01 (ej. procesos 1, 19, 25, 26, 27, 31, 33-36) para ver si da un
# mensaje DIFERENTE al de codigo vacio.
#
# **CP026 CONFIRMADO 18/11/2026**: proceso real **33** (2022-I,
# Realizado="No") -> "El Proceso de Cálculo de Ruta Optima aún no ha
# sido realizado." - confirma que ese chequeo tiene PRIORIDAD sobre el
# de RUC vacio cuando el proceso genuinamente no fue calculado (a
# diferencia de procesos Realizado="Si" sin RUC, que piden "Ingrese el
# RUC del contratista." primero).
#
# **GOTCHA 1 confirmado en vivo - "calentamiento" del primer Leer**: el
# PRIMER click en "Leer" de una sesion nueva en esta pantalla da
# "Consulte primero el proceso de Ruta Optima." sin importar el proceso
# que se consulte - el backend parece necesitar un primer "toque" antes
# de validar en serio. El 2do intento en la MISMA sesion (mismo u otro
# codigo) ya da el mensaje real esperado. Hacer SIEMPRE un primer
# `leer_resultados_ruta_optima()` de descarte antes del que se evalua.
#
# **GOTCHA 2 confirmado en vivo - grilla "vacia" con 1 fila fantasma en
# blanco**: tras un rechazo (ej. "no realizado"), `table tbody tr`
# cuenta 1 fila igual, con todas las celdas vacias - NO es la fila de
# medida `.ant-table-measure-now` de otros proyectos (esta pantalla no
# la usa), es una fila propia distinta. Verificar contenido
# (`not filas.first.inner_text().strip()`), no solo `count()==0`. El
# campo `#totalCargados` (input de solo lectura) tambien sirve como
# chequeo cruzado: queda en "0" cuando no hay resultados reales.
#
# **Filtro "Contratista" (RF-01, `select#rucContratista`) confirmado
# DESHABILITADO en Pruebas 18/11/2026**: `class="...ant-select-disabled"`,
# `title="Sin soporte en el contrato del servicio (pendiente de
# ratificación)"` - sin contratistas reales disponibles via ese combo.
# El campo homonimo de RF-02 (`input#rucContratista`, texto libre) SI
# esta habilitado.
#
# **CP025 CONFIRMADO/DESBLOQUEADO 19/11/2026**: el RUC real se encontro
# por BD, NO por la UI - `SELECT fase, ruc_contratista, cant_sugerida,
# cant_real FROM mm_optima_contrat WHERE empresa='7' AND
# cod_proceso_ruta='00002'` (base `dbtecnica`, OJO con el codigo
# zero-padded a 5 digitos en esta tabla especifica, '00002' no '2') da
# RUC **20388101971**, fase 'M', 2002 medidores - coincide exacto con
# `mm_ruta_optima_det` (2002 filas). Usar `leer_resultados_con_contratista()`
# (ver abajo) - NO fill() simple, necesita Tab tras cada campo y maneja
# el dialogo de confirmacion + el polling de espera real (~15s para
# 2002 medidores).


def abrir_consulta_resultados_ruta_optima(page, paso_excel=None):
    """Abre la pantalla de Consulta de Resultados de Proceso de Ruta
    Optima desde Aplicaciones > Comercial. POPUP, sin iframe
    #aplicacion (mismo patron que RF-01)."""
    page.get_by_role("link", name=re.compile(r"Aplicaciones")).click()
    page.wait_for_timeout(500)
    page.get_by_text("Comercial", exact=True).first.click()
    page.wait_for_timeout(800)
    with page.expect_popup() as popup_info:
        page.get_by_text("Consulta De Resultados De Ruta Optima", exact=True).first.click()
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    app.wait_for_timeout(1500)
    if app.locator("#aplicacion").count():
        frame = app.locator("#aplicacion").content_frame
    else:
        frame = app
    if paso_excel is not None:
        capturar_paso(app, "pantalla_consulta_resultados_abierta", paso_excel=paso_excel)
    return app, frame


def _boton_por_texto_rf02(frame, texto):
    botones = frame.get_by_role("button")
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip() == texto:
                return b
        except Exception:
            continue
    return None


def leer_resultados_ruta_optima(app, frame, cod_proceso=None, ruc_contratista=None):
    """Llena codProceso (si se pasa) y presiona 'Leer'. Si aparece una
    'Ventana de Validacion' (ej. codigo vacio, o proceso no
    realizado), la cierra con Aceptar y devuelve su mensaje; si no
    aparece, devuelve None (consulta ejecutada normal)."""
    if cod_proceso is not None:
        frame.locator("#codProceso").fill(str(cod_proceso))
    if ruc_contratista is not None:
        frame.locator("#rucContratista").fill(ruc_contratista)
    boton_leer = _boton_por_texto_rf02(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(2500)
    texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" in texto:
        lineas = [l.strip() for l in texto.split("\n") if l.strip()]
        idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
        mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
        frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).first.click()
        app.wait_for_timeout(600)
        return mensaje
    return None


def leer_resultados_con_contratista(app, frame, cod_proceso, ruc_contratista, max_espera_s=60):
    """Flujo completo de consulta REAL con contratista (CP025):
    llena codProceso+rucContratista CON Tab (blur) despues de cada
    uno - CONFIRMADO EN VIVO 19/11/2026 que sin el Tab el campo
    rucContratista no queda registrado en el modelo Angular pese a
    que `fill()` si cambia el valor visible en pantalla, dando
    "Ingrese el RUC del contratista." como si estuviera vacio.
    Presiona Leer, confirma el dialogo "Este proceso puede demorar
    varios segundos. ¿Desea continuar?" (aparece SIEMPRE con
    contratistas de muchos medidores) y espera en polls de 5s (hasta
    max_espera_s) a que `#totalCargados` deje de ser '0'.

    CONFIRMADO EN VIVO: proceso 2 (2005-II) + RUC 20388101971 tarda
    ~15s en cargar sus 2002 medidores reales (3 polls de 5s). NO
    confundir con el primer "calentamiento" de la sesion (ver
    leer_resultados_ruta_optima) - llamar esa funcion una vez de
    descarte ANTES de esta si es la primera consulta de la sesion."""
    frame.locator("#codProceso").fill(str(cod_proceso))
    frame.locator("#codProceso").press("Tab")
    app.wait_for_timeout(300)
    frame.locator("#rucContratista").fill(ruc_contratista)
    frame.locator("#rucContratista").press("Tab")
    app.wait_for_timeout(500)
    boton_leer = _boton_por_texto_rf02(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(1500)
    confirm = frame.locator("nz-modal-container", has_text="demorar")
    if confirm.count() and confirm.first.is_visible():
        ok_confirm = _boton_por_texto_rf02(confirm.first, "Aceptar")
        if ok_confirm:
            ok_confirm.click()
    for _ in range(max(1, max_espera_s // 5)):
        app.wait_for_timeout(5000)
        total = frame.locator("#totalCargados").input_value() if frame.locator("#totalCargados").count() else "0"
        if total and total != "0":
            break
    return frame.locator("#totalCargados").input_value()


def iniciar_consulta_pesada_y_cancelar(app, frame, cod_proceso, ruc_contratista,
                                       nombre_captura=None, paso_excel=None):
    """CP033: inicia la consulta REAL (proceso de gran volumen +
    contratista) y presiona 'Cancelar' MIENTRAS esta en curso (justo
    tras confirmar el dialogo de demora, sin esperar a que termine la
    carga). Devuelve el mensaje de la Ventana de Validacion resultante.

    CONFIRMADO EN VIVO 19/11/2026 (proceso 2 + RUC 20388101971, 2002
    medidores): el sistema responde "La consulta en curso fue
    cancelada." y #totalCargados queda en '0'.

    Si se pasa `nombre_captura`, captura la Ventana de Validacion
    ABIERTA antes de cerrarla con Aceptar (19/11/2026: la 1ra corrida
    OK de CP033 quedo sin el mensaje en la evidencia porque se
    capturaba despues de cerrar - gotcha conocido)."""
    frame.locator("#codProceso").fill(str(cod_proceso))
    frame.locator("#codProceso").press("Tab")
    app.wait_for_timeout(300)
    frame.locator("#rucContratista").fill(ruc_contratista)
    frame.locator("#rucContratista").press("Tab")
    app.wait_for_timeout(500)
    boton_leer = _boton_por_texto_rf02(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(1500)
    confirm = frame.locator("nz-modal-container", has_text="demorar")
    if confirm.count() and confirm.first.is_visible():
        ok_confirm = _boton_por_texto_rf02(confirm.first, "Aceptar")
        if ok_confirm:
            ok_confirm.click()
    app.wait_for_timeout(1500)
    boton_cancelar = _boton_por_texto_rf02(frame, "Cancelar")
    boton_cancelar.click()
    app.wait_for_timeout(1500)
    modales = frame.locator("nz-modal-container")
    for i in range(modales.count()):
        m = modales.nth(i)
        if m.is_visible():
            texto = m.inner_text()
            lineas = [l.strip() for l in texto.split("\n") if l.strip()]
            mensaje = lineas[2] if len(lineas) > 2 else None
            if nombre_captura:
                capturar_paso(app, nombre_captura, paso_excel=paso_excel)
            ok = _boton_por_texto_rf02(m, "Aceptar")
            if ok:
                ok.click()
                app.wait_for_timeout(500)
            return mensaje
    return None


#
# Supervision de Contrastes / Generacion de Folios de Supervision y
# Calificacion de Contrastes (PR000349-SP16, RF-03, 11 casos).
#
# Ruta de menu real: Aplicaciones > Comercial > Generacion De Folios De
# Supervision Y Calificacion De Contrastes. POPUP (page.expect_popup()),
# CON wrapper #aplicacion (confirmado en vivo 18/11/2026 - distinto de
# RF-01/RF-02 que no lo tienen, usar
# `app.locator('#aplicacion').content_frame if app.locator('#aplicacion').count() else app`
# en vez de asumir un patron fijo).
#
# Permiso: recurso SISTEC `MMSUPERV` (R/W, sin D/X). El listado de
# permisos de tipo I del negocio NO trae filas para este recurso - no
# hay dato de quien YA lo tiene en Pruebas (aclarado en el EF). DCABA_DW
# confirmado con acceso OK (18/11/2026).
#
# Campos reales (exploracion en vivo 18/11/2026):
# - select#accion: '(Ninguna)' / 'Finalizar selección' / 'Finalizar
#   supervisión'
# - select#anno: **SOLO 2003-2018** (confirmado, incluso tras forzar
#   scroll - no es paginacion/virtual-scroll, es el limite real del
#   catalogo en Pruebas). Para CUALQUIER caso de este RF, usar un año
#   <=2018, NUNCA el año actual.
# - select#semestre: '1' / '2'
# - select#folio: **CORRECCION 19/11/2026** - la conclusion anterior
#   ("siempre trae solo (Ninguno)/[Nuevo] folio, no existe ningun folio
#   real") era INCORRECTA, resultado de probar unicamente con 2018-II
#   (año/semestre sin datos). Verificado via BD directa
#   (`mm_folio_sup`, base `dbtecnica`, no `clientes`) + re-exploracion en
#   vivo: SI existen folios reales -
#   **2005/S2: folio 1 (35 medidores, estado 'A') y folio 2 (25
#   medidores, estado 'A')**; 2004/S2: folios 1-6 (estado 'S'). El combo
#   los muestra correctamente al elegir ese año/semestre exacto (4
#   opciones para 2005-S2: Ninguno/1/2/[Nuevo] folio). NINGUN folio con
#   año>=2019 ni año=2026 (consistente con el limite real 2003-2018 del
#   catalogo `select#anno`).
#   **Implicancia para el plan de casos**: CP035+ (que necesitan un
#   folio YA EXISTENTE) pueden usar directamente **folio 1 de 2005/S2**
#   (estado 'A', 35 medidores) SIN necesidad de crear nada - evita el
#   riesgo de alta+reversa para esos casos. CP034 (que prueba
#   especificamente la CREACION de un folio nuevo) sigue necesitando
#   generar uno - usar año=2018 (el maximo permitido por el combo,
#   confirmado SIN folios existentes en BD) en vez del "2026" literal de
#   la matriz, documentado como sustitucion explicita (mismo criterio
#   que CP047 sector 21 vs 31 en PR000349-SP10).
# - input#estadoFolio, input#supervision, input#fecInicialFolio,
#   input#fecFinalFolio, input#responsable, input#cantMedidores,
#   input#saldoTotal/saldoSeleccion/saldoSaldo (resumen, solo lectura
#   probablemente)
# - input#fechaDesde/fechaHasta (type=date), input#horaDesde/horaHasta
#   (type=time), input#zonaDesde/zonaHasta, input#antiguedad
#   (filtros de medidores a incluir)
# - input#dia1..dia7 (checkboxes, dias de la semana)
# - input#soloSeleccionados, input#fueraNorma (checkboxes)
# - select#tipoContraste, select#fase, select#rangoFecha, select#rangoHora,
#   select#semana, select#mes, select#rucContrastadora
# - Botones: Ayuda, Leer (x2 - uno para folio/supervision, otro
#   probablemente para la grilla de medidores contrastados - CONFIRMAR
#   cual es cual al escribir el primer caso), Siguientes, Marcar Todos,
#   Grabar, A Excel, Limpiar.
#
# **DEFECTO REAL confirmado 19/11/2026 - combo #anno capado,
# desincronizado del catalogo real**: `select#anno` (en realidad un
# `nz-select` 100% Angular, SIN `<select>` nativo detras - verificado
# por DOM, 0 selects nativos en toda la pantalla) solo expone
# 2003-2018 (confirmado por innerText COMPLETO del dropdown, no
# artefacto de scroll/virtual-scroll). Pero `mm_semestre` (BD
# `dbtecnica`) tiene semestres configurados hasta **2027-S1**, incluido
# 2026-S2 que la matriz pide como dato de entrada para CP034/035/036 -
# el combo de esta pantalla no se actualizo para esos años. Reportable
# aparte como hallazgo de desarrollo. Mientras tanto, TODOS los casos de
# este RF que necesiten "el año actual" usan años sustitutos dentro de
# 2003-2018, documentados explicitamente por caso.
#
# **CP034 CONFIRMADO 19/11/2026** (año/semestre sustituto **2018/S2**,
# sin folio previo - verificado por BD antes de correr): usar
# `crear_folio_nuevo()` (ver abajo). Ficha real usada como responsable:
# **100037** (CARLOS MICHEL ALARCON HURTADO, vigente/'AC' en
# `cp_trabajador` de empresa 7 - la ficha '5677' que aparecia en folios
# historicos de 2004/2005 NO es un formato de ficha valido para
# `cp_trabajador`, que usa codigos de 6 digitos). Fechas usadas:
# 2018-07-16/2018-07-21 (semana 29 real de 2018-S2, ver
# `mm_semana`). Mensaje confirmado: **"Se ha generado la supervisión
# N° 1."** (el folio generado SIEMPRE necesita reversa por BD despues
# de cada corrida real, ver docstring de `crear_folio_nuevo()`).
#
# **CP035/CP036 CONFIRMADOS 19/11/2026** (ambos con año/semestre
# sustituto **2018/S2**, el MISMO folio 1 y la MISMA semana 29 que
# CP034 - ver `leer_medidores_contrastados()` abajo para el flujo
# completo). A diferencia del plan original, NO se reutilizo el folio
# 2005/S2: la precondicion Tipo B de CP035/036 (INSERT de 12 medidores
# reales en `mm_base_contraste`, atados a semestre+semana+folio)
# necesita que el folio y los medidores sean del MISMO año/semestre, asi
# que se rederivo TODO el precondicion para 2018-S2/semana29 (12
# clientes reales de `mm_base_semestral`, todos tipo_contraste='P'/
# fase='T' para que la lectura de "Contraste"/"Fase" del formulario
# cuente limpio) en vez de 2026-S2 (ver reversa completa en el body de
# cada caso). CP035: grilla OK, `#saldoSeleccion` queda en '12'. CP036
# (2 escenarios en 1 caso): sin folio -> "No ha elegido el folio
# correspondiente a la supervición"; con folio pero sin rango de
# fechas -> "Debe indicar el rango de fechas de contraste de medidores.
# Debe indicar la fecha de contraste del Medidor".
#
# **GOTCHA de timing**: CP036 (2 llamadas completas a
# `leer_medidores_contrastados()` en la misma corrida) necesita MAS de
# 180s bajo slowmo=2500ms - usar `--timeout 300` en `run_all.py` para
# este caso especifico, si no se corta a medio terminar y run_all.py lo
# marca TIMEOUT en vez de dejarlo completar (NO es un cuelgue real,
# solo necesita mas margen).
#
# **Plan para CP037+ (si necesitan folio EXISTENTE sin probar su
# creacion)**: evaluar entre reusar el folio real **2005/S2, folio 1**
# (35 medidores, estado 'A', sin alta/reversa) o rederivar un
# año/semestre sustituto con precondicion Tipo B propia como CP035/036,
# segun que necesite cada caso puntual. Revisar con cuidado cual de los
# 2 botones "Leer" corresponde a cada seccion del formulario antes de
# escribir cada cuerpo nuevo (dump generico de la exploracion no
# distingue botones repetidos por posicion).
#
# **CP040/CP041 CONFIRMADOS EN VIVO 19/11/2026 SIN precondicion Tipo B**
# (solo lectura, data REAL): folio real 1 de 2005-S2 (estado 'A'),
# semana 29, contraste 'P= PROGRAMADO', fase 'M= MONOFASICO',
# 2005-07-11..2005-07-16, 07:00-19:00 -> 1392 medidores reales (estado
# 'N' en mm_base_contraste, sin sup_folio). Grilla carga en bloques de
# 1000: Leer -> 1000, 'Siguientes' -> 1392 y el boton queda
# DESHABILITADO (NO aparece un mensaje explicito de "no hay mas datos"
# - la matriz dice "el sistema lo informa"; lo que informa es el boton
# deshabilitado + MF = Total Registros). 'A Excel' -> descarga
# BaseSemanal.xlsx (1392 filas + encabezado, 16 columnas, xlsx valido)
# y Ventana "La exportación de la base semanal fue descargada
# (BaseSemanal.xlsx)."
#


def abrir_supervision_contrastes(page, paso_excel=None):
    """Abre la pantalla de Generacion de Folios de Supervision y
    Calificacion de Contrastes desde Aplicaciones > Comercial. POPUP
    CON wrapper #aplicacion (a diferencia de RF-01/RF-02)."""
    page.get_by_role("link", name=re.compile(r"Aplicaciones")).click()
    page.wait_for_timeout(500)
    page.get_by_text("Comercial", exact=True).first.click()
    page.wait_for_timeout(800)
    with page.expect_popup() as popup_info:
        page.get_by_text("Generacion De Folios De Supervision Y Calificacion De Contrastes", exact=True).first.click()
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    app.wait_for_timeout(2000)
    frame = app.locator("#aplicacion").content_frame if app.locator("#aplicacion").count() else app
    if paso_excel is not None:
        capturar_paso(app, "pantalla_supervision_contrastes_abierta", paso_excel=paso_excel)
    return app, frame


def seleccionar_nz_select(frame, app, selector_id, texto_opcion):
    """Abre un nz-select por su #id y elige la opcion cuyo texto
    coincide EXACTO (ng-zorro no usa <option> nativo renderizado, hay
    que clickear el item de la lista desplegable)."""
    frame.locator(f"#{selector_id}").click()
    app.wait_for_timeout(600)
    frame.get_by_text(texto_opcion, exact=True).last.click()
    app.wait_for_timeout(500)


def _boton_por_texto_rf03(scope, texto):
    """Itera botones visibles y compara inner_text().strip() - usar
    SIEMPRE con un scope acotado (ej. el contenedor de un dialogo
    especifico) cuando pueda haber 2 modales superpuestos con el
    mismo texto de boton (ver gotcha de 'Aceptar' duplicado abajo)."""
    botones = scope.get_by_role("button")
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip() == texto:
                return b
        except Exception:
            continue
    return None


def crear_folio_nuevo(app, frame, ficha_responsable, fecha_inicial, fecha_final, cant_medidores):
    """Con año y semestre YA elegidos en el formulario principal,
    selecciona '[Nuevo] folio' en el combo #folio, abre la "Consulta
    de Trabajadores" (boton '?' junto a #mCodResponsable) para
    resolver y confirmar la ficha dada, llena fechas programadas
    (formato ISO 'YYYY-MM-DD', #mFecInicial/#mFecFinal SON type=date
    nativo pese a mostrar "dd/mm/aa" en el campo angosto - NO usar
    formato dd/mm/yyyy, Playwright tira "Malformed value") y la
    cantidad referencial de medidores, y presiona el Aceptar final.
    Devuelve el mensaje resultante (ej. 'Se ha generado la
    supervisión N° 1.' o un mensaje de validacion si algo fallo).

    CONFIRMADO EN VIVO 19/11/2026 (año/semestre sustituto 2018/S2,
    ficha real 100037 vigente en cp_trabajador empresa 7): genera
    'Se ha generado la supervisión N° 1.' y el folio 1 queda alta en
    mm_folio_sup (reversa obligatoria por BD despues de cada corrida:
    `DELETE FROM mm_folio_sup WHERE nro_empresa='7' AND anno=<anno>
    AND sem_anno='<sem>' AND nro_folio=<N>` en la base `dbtecnica`,
    NO `clientes` - mm_folio_sup/mm_semestre/mm_semana/
    mm_base_semestral/mm_base_contraste/cp_trabajador viven todos en
    dbtecnica).

    GOTCHA: #mCodResponsable NO autoresuelve el nombre con fill()+Tab
    ni +Enter - HAY que pasar por el dialogo 'Consulta de
    Trabajadores' (se abre con el boton '?' y ya busca sola con la
    ficha tipeada). Ese dialogo tiene SU PROPIO boton 'Aceptar'
    superpuesto al 'Aceptar' del formulario principal - buscar por
    texto sin acotar el scope agarra el boton EQUIVOCADO (el de atras,
    bloqueado por el overlay del dialogo, timeout). Acotar siempre a
    `frame.locator("nz-modal-container", has_text="Consulta de
    Trabajadores").last` antes de buscar su boton."""
    seleccionar_nz_select(frame, app, "folio", "[Nuevo] folio")
    app.wait_for_timeout(600)
    frame.locator("#mCodResponsable").fill(ficha_responsable)
    app.wait_for_timeout(300)
    boton_lupa = frame.locator("#mCodResponsable").locator("xpath=../..").get_by_role("button")
    boton_lupa.first.click()
    app.wait_for_timeout(1200)
    dialogo = frame.locator("nz-modal-container", has_text="Consulta de Trabajadores").last
    dialogo.get_by_text(ficha_responsable, exact=True).last.click()
    app.wait_for_timeout(300)
    _boton_por_texto_rf03(dialogo, "Aceptar").click()
    app.wait_for_timeout(1000)
    frame.locator("#mFecInicial").fill(fecha_inicial)
    frame.locator("#mFecFinal").fill(fecha_final)
    frame.locator("#mCantMedidores").fill(str(cant_medidores))
    app.wait_for_timeout(500)
    _boton_por_texto_rf03(frame, "Aceptar").click()
    app.wait_for_timeout(3000)
    texto = frame.locator("body").inner_text()
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    for l in lineas:
        lw = l.lower()
        if "generad" in lw or "error" in lw or ("valida" in lw and "ventana" not in lw):
            return l
    return None


def _cerrar_modal_si_aparece_rf03(app, frame):
    """Cierra cualquier 'Ventana de Validacion' que aparezca SOLA
    (sin haber presionado Leer) al interactuar con el formulario
    principal mientras año/semestre/semana todavia estan incompletos
    - ver gotcha documentado en leer_medidores_contrastados(). Revisa
    TODOS los nz-modal-container (no solo .first) porque Angular deja
    contenedores viejos ocultos en el DOM."""
    for _ in range(3):
        modales = frame.locator("nz-modal-container")
        cerrado = False
        for i in range(modales.count()):
            m = modales.nth(i)
            try:
                if m.is_visible():
                    ok = _boton_por_texto_rf03(m, "Aceptar")
                    if ok:
                        ok.click()
                        app.wait_for_timeout(500)
                        cerrado = True
            except Exception:
                continue
        if not cerrado:
            break


def elegir_nz_rf03(app, frame, selector_id, texto_opcion):
    """Version robusta de seleccionar_nz_select para ESTA pantalla
    especificamente: el formulario dispara una 'Ventana de
    Validacion' reactiva (sin Leer) apenas se interactua con un combo
    mientras año/semestre/semana siguen incompletos, y esa ventana
    puede cerrar el dropdown que se acababa de abrir - hay que cerrar
    la ventana ANTES y DESPUES de cada seleccion, y volver a abrir el
    combo si quedo cerrado de rebote."""
    _cerrar_modal_si_aparece_rf03(app, frame)
    frame.locator(f"#{selector_id}").click()
    app.wait_for_timeout(500)
    _cerrar_modal_si_aparece_rf03(app, frame)
    if frame.locator("nz-option-item, .ant-select-item-option").count() == 0:
        frame.locator(f"#{selector_id}").click()
        app.wait_for_timeout(500)
    frame.get_by_text(texto_opcion, exact=True).last.click()
    app.wait_for_timeout(500)
    _cerrar_modal_si_aparece_rf03(app, frame)


def leer_pie_totales(frame):
    """Lee la tabla de pie de la grilla 'Medidores contrastados'
    (Total Registros / Medidores MF / Medidores TF / Total MF + TF /
    Medidores diarios) y devuelve un dict {encabezado: int}.

    CONFIRMADO EN VIVO 19/11/2026 (folio real 1 de 2005-S2, semana 29,
    P/M, 11-16/07/2005, 07:00-19:00 - data REAL sin INSERT, solo
    lectura): 'Total Registros' = total de la consulta (1392) y
    'Medidores MF'/'Total MF + TF' = lo YA cargado en la grilla (1000
    tras Leer, bloque de 1000; 1392 tras el 1er 'Siguientes')."""
    tabla = frame.locator("text=Total Registros").locator("xpath=ancestor::table[1]")
    lineas = [l for l in tabla.inner_text().split("\n") if l.strip()]
    claves = [c.strip().rstrip(":") for c in lineas[0].split("\t")]
    valores = [v.strip() for v in lineas[-1].split("\t")]
    return {k: int(v) if v.isdigit() else v for k, v in zip(claves, valores)}


def capturar_y_cerrar_ventana_rf03(app, frame, nombre_captura=None, paso_excel=None):
    """Si hay una Ventana de Validacion visible, la CAPTURA abierta
    (si se pasa nombre_captura) y despues la cierra con Aceptar.
    Devuelve el texto del mensaje o None. Evita el gotcha de cerrar el
    dialogo antes de capturar.

    Solo considera las ventanas cuyo titulo es 'Ventana de Validación'
    (la ultima visible = la de encima del apilado): con otra ventana
    abierta debajo (ej. la ventana de folios) tomar la primera visible
    agarra el boton Aceptar EQUIVOCADO, tapado por el aviso (19/11/2026,
    CP043)."""
    avisos = [m for m in _modales_visibles_rf03(frame) if "Ventana de Validaci" in m.inner_text()]
    if not avisos:
        return None
    m = avisos[-1]
    mensaje = _texto_modal_rf03(m)
    if nombre_captura:
        capturar_paso(app, nombre_captura, paso_excel=paso_excel)
    ok = _boton_por_texto_rf03(m, "Aceptar")
    if ok:
        ok.click()
        app.wait_for_timeout(600)
    return mensaje


def capturar_y_cerrar_todos_los_avisos_rf03(app, frame, nombre_captura=None, paso_excel=None):
    """Captura UNA vez el apilado de 'Ventana de Validación' abiertas,
    devuelve la lista de sus mensajes y las cierra todas (Aceptar con
    force, de a una). Necesario cuando el aviso de exito convive con el
    aviso reactivo 'Debe indicar el año, el semestre y la semana de
    contraste.' (CONFIRMADO en vivo 19/11/2026, CP043: el orden del DOM
    no coincide con el de encima en pantalla, asi que no sirve tomar
    solo el primero/ultimo - hay que leer todos)."""
    avisos = [m for m in _modales_visibles_rf03(frame) if "Ventana de Validaci" in m.inner_text()]
    mensajes = [_texto_modal_rf03(m) for m in avisos]
    if avisos and nombre_captura:
        capturar_paso(app, nombre_captura, paso_excel=paso_excel)
    for _ in range(6):
        restantes = [m for m in _modales_visibles_rf03(frame) if "Ventana de Validaci" in m.inner_text()]
        if not restantes:
            break
        ok = _boton_por_texto_rf03(restantes[-1], "Aceptar")
        if ok is None:
            break
        ok.click(force=True)
        app.wait_for_timeout(700)
    return mensajes


def _modales_visibles_rf03(frame):
    modales = frame.locator("nz-modal-container")
    visibles = []
    for i in range(modales.count()):
        try:
            if modales.nth(i).is_visible():
                visibles.append(modales.nth(i))
        except Exception:
            continue
    return visibles


def _esperar_modales_rf03(app, frame, timeout_ms=20000, estable_ms=1500):
    """Espera a que aparezca al menos una ventana y a que el apilado se
    estabilice (los avisos de Grabar pueden llegar de a uno, con retraso
    variable segun la carga del backend - una pausa fija dio listas
    vacias intermitentes en CP039). Devuelve los modales visibles."""
    transcurrido = 0
    while transcurrido < timeout_ms and not _modales_visibles_rf03(frame):
        app.wait_for_timeout(500)
        transcurrido += 500
    app.wait_for_timeout(estable_ms)
    return _modales_visibles_rf03(frame)


def _texto_modal_rf03(modal):
    lineas = [l.strip() for l in modal.inner_text().split("\n") if l.strip()]
    return " ".join(lineas[2:-1]) if len(lineas) > 3 else " ".join(lineas)


def grabar_y_confirmar(app, frame, nombre_confirmacion, paso_confirmacion,
                       nombre_resultado, paso_resultado, accion_boton="Grabar"):
    """Presiona `accion_boton` (Grabar), CAPTURA el dialogo de
    confirmacion abierto, lo acepta, y luego CAPTURA el resultado antes
    de cerrar. Devuelve (texto_confirmacion, [mensajes_resultado]).

    CONFIRMADO EN VIVO 19/11/2026: Grabar con medidores marcados da
    'Seguro de grabar los medidores seleccionados en esta supervisión ?'
    y, al Aceptar, aparecen DOS "Ventana de Validación" APILADAS
    (ambas nz-modal-container visibles a la vez): 'Se actualizó
    correctamente N medidores para ser supervisados del folio N° X.' y
    'Se liberaron M medidores del folio N° X.' (esta segunda solo si se
    desmarco alguno asociado). Hay que capturar el apilado ANTES de
    cerrar y cerrarlas de arriba hacia abajo, una por una."""
    _boton_por_texto_rf03(frame, accion_boton).click()
    visibles = _esperar_modales_rf03(app, frame, estable_ms=500)
    texto_confirmacion = _texto_modal_rf03(visibles[-1]) if visibles else None
    capturar_paso(app, nombre_confirmacion, paso_excel=paso_confirmacion)
    _boton_por_texto_rf03(visibles[-1], "Aceptar").click()
    app.wait_for_timeout(800)
    visibles = _esperar_modales_rf03(app, frame)
    mensajes = [_texto_modal_rf03(m) for m in visibles]
    capturar_paso(app, nombre_resultado, paso_excel=paso_resultado)
    for _ in range(5):
        visibles = _modales_visibles_rf03(frame)
        if not visibles:
            break
        ok = _boton_por_texto_rf03(visibles[-1], "Aceptar")
        if ok is None:
            break
        ok.click()
        app.wait_for_timeout(800)
    return texto_confirmacion, mensajes


def asociar_medidores_y_grabar(app, frame, suministros):
    """Desmarca TODO lo marcado en 'Medidores contrastados', marca los
    suministros dados y hace Grabar+confirmar (cierra los avisos). Es la
    unica forma de que se llene la tabla 'Medidores supervisados'.

    CONFIRMADO EN VIVO 19/11/2026: tras un Leer nuevo la tabla
    'Medidores supervisados' queda VACIA (aun con folio en estado 'S' y
    medidores ya asociados en BD); solo se llena como resultado de un
    Grabar con cambios reales (un Grabar sin cambios no avisa nada, y en
    estado 'S' rechaza con 'El folio N ya finalizó la etapa de
    selección...'). Devuelve los mensajes del Grabar."""
    cb = frame.locator("table").first.locator("tbody tr input[type=checkbox]")
    for i in range(cb.count()):
        if cb.nth(i).is_checked():
            cb.nth(i).uncheck(force=True)
    for s in suministros:
        frame.locator("table").first.locator("tbody tr", has_text=s).first.locator("input[type=checkbox]").check(force=True)
    app.wait_for_timeout(600)
    _boton_por_texto_rf03(frame, "Grabar").click()
    confirmacion = _esperar_modales_rf03(app, frame, estable_ms=500)
    _boton_por_texto_rf03(confirmacion[-1], "Aceptar").click()
    app.wait_for_timeout(800)
    mensajes = [_texto_modal_rf03(m) for m in _esperar_modales_rf03(app, frame)]
    for _ in range(5):
        visibles = _modales_visibles_rf03(frame)
        if not visibles:
            break
        _boton_por_texto_rf03(visibles[-1], "Aceptar").click()
        app.wait_for_timeout(800)
    return mensajes


def abrir_datos_supervision(app, frame, suministro):
    """DOBLE clic (el clic simple NO abre nada) sobre la fila del
    suministro en la tabla 'Medidores supervisados' (3ra tabla de la
    pantalla) -> abre la ventana 'Datos de Supervisión' (campos
    #cSuministro/#cMedidor/#cMarca/#cSemestre/#cFolio/#cSemana/#cFecha/
    #cHora de solo lectura, nz-select #cCalifContraste/#cCalifPatron con
    opciones 'B= BUENO','M= MALO','MB= MUY BUENO','MM= MUY MALO',
    'R= REGULAR' (catalogo param MM_CALCTR/MM_CALPAT), input
    #cObservaciones). Devuelve el modal."""
    fila = frame.locator("table").nth(2).locator("tbody tr", has_text=suministro).first
    fila.scroll_into_view_if_needed()
    fila.dblclick()
    app.wait_for_timeout(2500)
    visibles = _modales_visibles_rf03(frame)
    assert visibles and "Datos de Supervisi" in visibles[-1].inner_text(), "No se abrio la ventana Datos de Supervisión"
    return visibles[-1]


def calificar_en_ventana(app, frame, modal, calif_contraste, calif_patron, observacion):
    """Elige las 2 calificaciones (texto exacto de la opcion, ej.
    'M= MALO') y escribe la observacion en la ventana abierta."""
    for combo, texto in (("cCalifContraste", calif_contraste), ("cCalifPatron", calif_patron)):
        modal.locator(f"#{combo}").click()
        app.wait_for_timeout(600)
        frame.locator("nz-option-item", has_text=texto).first.click()
        app.wait_for_timeout(500)
    modal.locator("#cObservaciones").fill(observacion)
    app.wait_for_timeout(400)


def filas_xlsx(ruta):
    """Cuenta las filas de la 1ra hoja de un .xlsx usando solo stdlib
    (zipfile) - valida que el archivo exportado sea un xlsx REAL y no
    texto/binario corrupto (gotcha CP073 de otro proyecto)."""
    with zipfile.ZipFile(ruta) as z:
        hojas = sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet"))
        xml = z.read(hojas[0]).decode("utf-8-sig", errors="replace")
    # BaseSemanal.xlsx (generado con OpenXML SDK) usa prefijo de
    # namespace '<x:row ...>', no '<row ...>' - contar ambos.
    return len(re.findall(r"<(?:\w+:)?row[\s>]", xml))


def leer_medidores_contrastados(app, frame, anno, semestre, folio, semana, tipo_contraste, fase, fecha_desde, fecha_hasta, hora_desde, hora_hasta):
    """Completa TODOS los filtros obligatorios de la seccion
    'Seleccionar medidores para la supervisión' (año, semestre,
    folio, semana, tipo de contraste, fase, rango de fecha Y rango de
    hora - los 2 ultimos son obligatorios aunque no lo parezca por el
    label) y presiona Leer. Devuelve el mensaje de la 'Ventana de
    Validación' si Leer fue rechazado, o None si la grilla cargo
    normalmente (caso OK - usar #saldoSeleccion, NO el conteo crudo
    de `table tbody tr`, para verificar cuantos medidores se leyeron:
    ese conteo trae 1 fila extra no-dato, confirmado en vivo).

    CONFIRMADO EN VIVO 19/11/2026 (año/semestre sustituto 2018/S2,
    folio 1 ya creado - ver crear_folio_nuevo, semana 29, 12
    medidores reales precargados en mm_base_contraste via BD con
    tipo_contraste='P' y fase='T' para todos): con
    tipo_contraste="P= PROGRAMADO", fase="T= TRIFASICO",
    fecha_desde=fecha_hasta="2018-07-16" (coincide con el
    fecha_real_ctr de la precondicion), hora_desde/hora_hasta
    cualquier rango que cubra las 08:00 (ej. "07:00"/"09:00", el
    hora_real_ctr precargado es 800 = 8:00am) -> grilla con los 12
    medidores reales, #saldoSeleccion queda en '12'.

    GOTCHA (ver elegir_nz_rf03): el formulario valida reactivamente
    SOLO con elegir combos, sin tocar Leer. El mensaje de Leer en si
    mismo pide, EN ORDEN, lo que falte: primero 'Debe indicar el año,
    el semestre y la semana de contraste.', despues 'Debe indicar el
    año, el semestre, la semana, el tipo de contraste y el tipo de
    medición del saldo.' (fase = 'tipo de medición del saldo'),
    despues 'Debe indicar el rango de fechas de contraste de
    medidores. Debe indicar la fecha de contraste del Medidor',
    despues 'Debe indicar el rango de horas de contraste de
    medidores. Debe indicar la hora de contraste del Medidor' - estos
    2 ultimos mensajes confirman el patron esperado de CP036."""
    elegir_nz_rf03(app, frame, "anno", anno)
    elegir_nz_rf03(app, frame, "semestre", semestre)
    if folio is not None:
        elegir_nz_rf03(app, frame, "folio", folio)
    if semana is not None:
        elegir_nz_rf03(app, frame, "semana", semana)
    if tipo_contraste is not None:
        elegir_nz_rf03(app, frame, "tipoContraste", tipo_contraste)
    if fase is not None:
        elegir_nz_rf03(app, frame, "fase", fase)
    _cerrar_modal_si_aparece_rf03(app, frame)
    # None = dejar VACIO (limpiar), no "no tocar" - esta funcion se
    # puede llamar 2 veces sobre la MISMA pagina (ej. CP036, 2
    # escenarios) y un campo lleno por la llamada anterior se queda
    # con su valor si no se limpia explicitamente.
    frame.locator("#fechaDesde").fill(fecha_desde or "")
    frame.locator("#fechaHasta").fill(fecha_hasta or "")
    frame.locator("#horaDesde").fill(hora_desde or "")
    frame.locator("#horaHasta").fill(hora_hasta or "")
    app.wait_for_timeout(500)
    _cerrar_modal_si_aparece_rf03(app, frame)
    boton_leer = _boton_por_texto_rf03(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(2500)
    modales = frame.locator("nz-modal-container")
    for i in range(modales.count()):
        m = modales.nth(i)
        try:
            if m.is_visible() and "Validaci" in m.inner_text():
                texto = m.inner_text()
                lineas = [l.strip() for l in texto.split("\n") if l.strip()]
                mensaje = lineas[2] if len(lineas) > 2 else None
                ok = _boton_por_texto_rf03(m, "Aceptar")
                if ok:
                    ok.click()
                    app.wait_for_timeout(500)
                return mensaje
        except Exception:
            continue
    return None


#
# Registro de Documentos en Alchemy de Cargos de Aviso de Contraste
# (PR000349-SP16, RF-04, 7 casos).
#
# Ruta de menu real: Aplicaciones > Comercial > Registro De Documentos
# En Alchemy De Cargos De Aviso De Contraste. POPUP
# (page.expect_popup()) - verificar si trae wrapper #aplicacion al
# escribir el primer caso real (no confirmado todavia, el dump inicial
# no lo verifico explicitamente para esta pantalla).
#
# Permiso: recurso SISTEC `MMBLOBS` (R/W, sin D/X). Igual que MMSUPERV,
# el listado de permisos de tipo I del negocio NO trae filas para este
# recurso - sin dato de quien ya lo tiene en Pruebas. DCABA_DW
# confirmado con acceso OK (18/11/2026).
#
# Campos reales (exploracion en vivo 18/11/2026):
# - select#semestre, select#semana, select#tipoDocumento,
#   select#contrastadora, select#anno
# - input#fecInicial, input#fecFinal (texto)
# - input#opcAgregar / input#opcEliminar (radio, name='opcionCarga')
# - input#rutaDir (texto), input type=file (sin id propio en el dump -
#   confirmar selector al escribir el caso), input#filaInicio (number)
# - input#nombreArchivo, input#formatoArchivo, input#totalCargados,
#   input#estadoRegistro (probablemente de solo lectura, se llenan tras
#   cargar el archivo)
# - Botones: Ayuda, 'Examinar…' (abre selector de archivo del SO),
#   Leer (x2), 'Validar inconsistencias' (x2), 'Grabar …', Limpiar.
#
# **CP046 ("Rechazar la operación sin semestre, semana, tipo de
# documento o archivo") es el candidato mas simple para arrancar este
# RF**: NO necesita un archivo real, solo dejar un campo obligatorio sin
# completar y presionar Leer - mismo patron de validacion que CP046 de
# otros proyectos. Confirmar primero el `select#anno` de esta pantalla
# (no explorado todavia si tiene el mismo limite 2003-2018 que RF-03,
# dado que comparten el mismo dominio de "semestre de contraste").
#
# **PENDIENTE (no se escribio ningun caso real todavia, 18/11/2026)**:
# explorar el `select#anno`/`select#semestre` reales de esta pantalla,
# y si CP045 (que SI necesita cargar un archivo real) tiene algun
# archivo de ejemplo disponible en el proyecto o si hay que generar uno
# sintetico con el formato que esta pantalla espera (columnas/formato
# desconocidos todavia - revisar el EF/ET para la estructura del
# archivo de cargos antes de intentarlo).
#


def abrir_registro_alchemy(page, paso_excel=None):
    """Abre la pantalla de Registro de Documentos en Alchemy desde
    Aplicaciones > Comercial. POPUP - verificar wrapper #aplicacion al
    primer uso real (no confirmado todavia)."""
    page.get_by_role("link", name=re.compile(r"Aplicaciones")).click()
    page.wait_for_timeout(500)
    page.get_by_text("Comercial", exact=True).first.click()
    page.wait_for_timeout(800)
    with page.expect_popup() as popup_info:
        page.get_by_text("Registro De Documentos En Alchemy De Cargos De Aviso De Contraste", exact=True).first.click()
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    app.wait_for_timeout(2000)
    frame = app.locator("#aplicacion").content_frame if app.locator("#aplicacion").count() else app
    if paso_excel is not None:
        capturar_paso(app, "pantalla_registro_alchemy_abierta", paso_excel=paso_excel)
    return app, frame


def _boton_por_texto_rf04(frame, texto):
    botones = frame.get_by_role("button")
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip() == texto:
                return b
        except Exception:
            continue
    return None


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
            # DATOS RF-04 (Registro de Documentos en Alchemy), CONFIRMADOS EN VIVO 20/11/2026.
            # SUSTITUCION DOCUMENTADA: el combo de Año de esta pantalla llega solo a 2018
            # (mismo defecto que RF-03), asi que en vez del 2026-S2 de la matriz se usa
            # 2018-S2, semana 29 (16 al 21/07/2018). PRECONDICION por BD (FUERA de este
            # script): `precond_rf03_2018.py setup` deja en mm_base_contraste 12 medidores
            # reales de esa semana (marca QAS16) y la REVERSA es `precond_rf03_2018.py
            # reversa`. Empresa contrastadora: RUC 20388101971 = "CIA AMERICANA DE
            # MULTISERVICIO DEL PERU S.R.L". Los archivos de cargos (5 columnas: SUMINISTRO,
            # MEDIDOR, MARCA, SEMANA, ARCHIVO_CARGO, con encabezado en la fila 1, fila de
            # inicio = 2) estan en documentos/ y se generaron con openpyxl (.xlsx: el
            # selector acepta .xls y .xlsx).
            ARCHIVOS_CARGOS = Path(__file__).resolve().parent / "documentos"


            def _avisos_rf04(frame):
                res = []
                for i in range(frame.locator("nz-modal-container").count()):
                    m = frame.locator("nz-modal-container").nth(i)
                    try:
                        if m.is_visible():
                            res.append(m)
                    except Exception:
                        pass
                return res


            def _texto_rf04(m):
                return " ".join(m.inner_text().split())


            def _esperar_aviso_rf04(frame, app, fragmento, timeout_s=25):
                for _ in range(timeout_s * 2):
                    for m in _avisos_rf04(frame):
                        if fragmento in m.inner_text():
                            return m
                    app.wait_for_timeout(500)
                return None


            def _grabar_habilitado_rf04(frame):
                botones = frame.get_by_role("button")
                for i in range(botones.count()):
                    b = botones.nth(i)
                    try:
                        if b.is_visible() and b.inner_text().strip().startswith("Grabar"):
                            return b.is_enabled()
                    except Exception:
                        pass
                return None


            def _completar_carga_rf04(app, frame, archivo):
                for sid, texto in (("anno", "2018"), ("semestre", "2"), ("semana", "29"),
                                   ("tipoDocumento", "CARGOS= CARGOS DE CONTRASTES"),
                                   ("contrastadora", "CIA AMERICANA DE MULTISERVICIO DEL PERU S.R.L")):
                    seleccionar_nz_select(frame, app, sid, texto)
                    for m in _avisos_rf04(frame):
                        b = _boton_por_texto_rf04(m, "Aceptar")
                        if b:
                            b.click(force=True)
                            app.wait_for_timeout(600)
                capturar_paso(app, "datos_de_la_carga_seleccionados", paso_excel=2)
                frame.locator("input[type=file]").set_input_files(str(ARCHIVOS_CARGOS / archivo))
                app.wait_for_timeout(1200)
                frame.locator("#filaInicio").fill("2")
                frame.locator("#filaInicio").press("Tab")
                app.wait_for_timeout(400)
                capturar_paso(app, "archivo_y_fila_de_inicio", paso_excel=3)
                _boton_por_texto_rf04(frame, "Leer").click()
                for _ in range(40):
                    if frame.locator("#totalCargados").input_value() not in ("", "0"):
                        break
                    app.wait_for_timeout(500)
                app.wait_for_timeout(800)


            def preparar_carga_rf04(page, archivo):
                app, frame = abrir_registro_alchemy(page, paso_excel=1)
                app.wait_for_timeout(1500)
                _completar_carga_rf04(app, frame, archivo)
                return app, frame


            def validar_y_leer_resumen_rf04(app, frame, nombre_aviso, nombre_resumen, paso_aviso=4, paso_resumen=4):
                """Presiona Validar inconsistencias; con datos incorrectos aparece la
                Confirmacion 'Existen datos incorrectos ... ¿Desea visualizar el archivo
                de inconsistencias ?' (se captura abierta); al Aceptar se muestra el
                'Resumen de Inconsistencias' (tambien capturado abierto). Devuelve
                (texto_confirmacion, texto_resumen) y deja el resumen cerrado."""
                _boton_por_texto_rf04(frame, "Validar inconsistencias").click()
                conf = _esperar_aviso_rf04(frame, app, "Existen datos incorrectos")
                assert conf is not None, "El sistema no informo datos incorrectos"
                texto_conf = _texto_rf04(conf)
                capturar_paso(app, nombre_aviso, paso_excel=paso_aviso)
                _boton_por_texto_rf04(conf, "Aceptar").click()
                resumen = _esperar_aviso_rf04(frame, app, "Resumen de Inconsistencias")
                assert resumen is not None, "No se mostro el resumen de inconsistencias al aceptar"
                texto_res = _texto_rf04(resumen)
                capturar_paso(app, nombre_resumen, paso_excel=paso_resumen)
                cancelar = _boton_por_texto_rf04(resumen, "Cancelar")
                if cancelar:
                    cancelar.click(force=True)
                    app.wait_for_timeout(800)
                return texto_conf, texto_res
            # EJECUCION REAL autorizada por el usuario (20/11/2026). Segun el ET, Grabar
            # NO inserta en dbtecnica: arma la carga de la semana y lanza el proceso de
            # servidor que la deja lista para su registro en Alchemy. Antes de correr se
            # tomo una foto de las tablas de carga (_foto_cp051.py antes) y despues se
            # compara (_foto_cp051.py ahora) para saber exactamente que cambio.
            app, frame = preparar_carga_rf04(page, "cargos_2018S2_sem29_ok.xlsx")
            assert frame.locator("#totalCargados").input_value() == "12", "El archivo conforme no se leyo completo"
            # 1) Validar el archivo (CP048): debe dar "Datos Correctos" y habilitar Grabar.
            _boton_por_texto_rf04(frame, "Validar inconsistencias").click()
            ok = _esperar_aviso_rf04(frame, app, "Datos Correctos")
            assert ok is not None, "El archivo conforme deberia validar con 'Datos Correctos'"
            capturar_paso(app, "datos_correctos", paso_excel=2)
            _boton_por_texto_rf04(ok, "Aceptar").click()
            app.wait_for_timeout(1000)
            assert _grabar_habilitado_rf04(frame) is True, "Con datos correctos la grabacion deberia habilitarse"
            # 2) Opcion de carga elegida: "Agregar a archivos existentes" (viene marcada).
            assert frame.locator("#opcAgregar").is_checked(), "La opcion de carga 'Agregar' deberia estar elegida"
            capturar_paso(app, "opcion_de_carga_y_grabar_habilitado", paso_excel=3)
            # 3) Grabar -> confirmacion.
            botones = frame.get_by_role("button")
            for i in range(botones.count()):
                b = botones.nth(i)
                try:
                    if b.is_visible() and b.inner_text().strip().startswith("Grabar"):
                        b.click()
                        break
                except Exception:
                    pass
            conf = _esperar_aviso_rf04(frame, app, "Seguro de grabar")
            assert conf is not None, "El sistema no pidio confirmar el grabado"
            texto_conf = _texto_rf04(conf)
            capturar_paso(app, "confirmacion_de_grabar", paso_excel=4)
            print(f"  Confirmacion: {texto_conf!r}")
            assert "Seguro de grabar la información contenida en el archivo excel" in texto_conf, f"Confirmacion inesperada: {texto_conf!r}"
            assert "alchemy" in texto_conf.lower(), f"La confirmacion no menciona la carga posterior a Alchemy: {texto_conf!r}"
            _boton_por_texto_rf04(conf, "Aceptar").click()
            # 4) Resultado: avisos del sistema (se capturan abiertos y se cierran uno a uno).
            mensajes = []
            capturado = False
            vacios = 0
            for _ in range(120):
                avisos = _avisos_rf04(frame)
                if avisos:
                    vacios = 0
                    for m in avisos:
                        t = _texto_rf04(m)
                        if t not in mensajes:
                            mensajes.append(t)
                            if not capturado:
                                capturar_paso(app, "mensaje_resultado_del_grabado", paso_excel=4)
                                capturado = True
                        if "Error de Servicio" in m.inner_text():
                            # El error trae una pestana "Mensaje Detallado" con el motivo tecnico.
                            pestana = m.get_by_text("Mensaje Detallado", exact=True)
                            if pestana.count():
                                pestana.first.click()
                                app.wait_for_timeout(1000)
                                detalle = " ".join(m.inner_text().split())
                                print(f"  Mensaje detallado: {detalle!r}")
                                capturar_paso(app, "mensaje_detallado_del_error", paso_excel=4)
                        b = _boton_por_texto_rf04(m, "Aceptar") or _boton_por_texto_rf04(m, "Cerrar")
                        if b:
                            b.click(force=True)
                            app.wait_for_timeout(700)
                else:
                    vacios += 1
                    if mensajes and vacios >= 8:
                        break
                app.wait_for_timeout(1000)
            estado_registro = frame.locator("#estadoRegistro").input_value() if frame.locator("#estadoRegistro").count() else None
            print(f"  Mensajes tras grabar: {mensajes!r}")
            print(f"  Estado del registro en pantalla: {estado_registro!r}")
            capturar_paso(app, "pantalla_tras_grabar", paso_excel=4)
            assert mensajes, "El sistema no mostro ningun mensaje tras confirmar el grabado"
            assert any("lista" in m.lower() and "alchemy" in m.lower() for m in mensajes), f"No aparecio el aviso de informacion lista para ser registrada en Alchemy: {mensajes!r}"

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
