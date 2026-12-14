"""
CP-012 - Datos del caso editables y vista previa actualizada

RF: RF-02  |  CU: CU-02
Descripcion: Verifica que todos los campos de la sección B sean editables, que la fecha y hora del hecho se presente por defecto con la fecha y hora del sistema admitiendo su modificación, y que la vista previa no admita edición, se actualice en el acto al modificar cualquier dato de la sección B y ajuste el texto largo en varias líneas con desplazamiento sólo vertical
Precondiciones: Se debe asignar el rol funcional MAC.CONSULTAS. La atención debe estar abierta en Denuncia con el motivo completo. El equipo desde el que se ejecuta debe permitir leer la fecha y la hora del sistema
Datos: Suministro A-01 y teléfono V-01 de la hoja Data. Texto de prueba T-01, distinguible del resto del contenido de la plantilla. Fecha y hora del sistema del equipo de ejecución
Resultado esperado: Todos los campos de la sección B) Datos del caso son editables: actividad realizada, monto solicitado, fecha y hora del hecho, hecho sucedido, datos del personal, datos de la empresa, testigos adicionales y la pregunta «¿El cliente tiene evidencia?». Al abrir la ventana, la fecha y hora del hecho se presenta propuesta con la fecha y la hora del sistema del equipo, y el asesor puede modificarla por otra fecha y hora del pasado, que se acepta y se conserva. Ningún campo de la sección B exige completarse para poder escribir en él. La sección C) Vista previa del correo se presenta con el cuerpo de la denuncia armado y con las marcas resueltas: la línea del código de atención —siempre presente, como primera del cuerpo, con el valor de la maqueta, que no se contrasta—, el saludo «Estimado/a,», el párrafo de remisión al área, los datos del cliente, los datos del caso, los párrafos de cierre y la firma, que se presenta con «Saludos,» y, en la línea siguiente, el literal {Nombre asesor} mostrado tal cual, con sus llaves, como texto de la maqueta que no se reemplaza por ningún dato. La sección no admite edición. Al modificar un dato de la sección B, la vista previa muestra el valor nuevo en el acto, en la línea que corresponde a ese dato. El texto que no cabe en el ancho de la vista previa baja de línea dentro del margen —también un texto largo sin espacios— y la sección se desplaza sólo en vertical: no aparece desplazamiento horizontal ni el contenido se desborda hacia los lados

Pasos a seguir:
1. Ingresar a la plataforma web LDS.
2. Anotar la fecha y la hora del sistema del equipo de ejecución.
3. Ingresar a la aplicación Genesys Demo IVR e informar el teléfono V-01, abrir la atención con el suministro A-01 en Denuncia, elegir tipo y subtipo y pulsar el botón Plantilla.
4. Verificar que la fecha y hora del hecho de la sección B coincida con la fecha y la hora del sistema anotadas en el paso 2, con día, mes, año, hora y minutos, admitiendo una diferencia de hasta 2 minutos entre la anotación y la apertura de la ventana.
5. Escribir el texto T-01 en la actividad realizada, en el hecho sucedido, en los datos del personal, en los datos de la empresa y en los testigos adicionales, y un importe en el monto solicitado; verificar que los seis campos admitan edición y conserven lo escrito.
6. Modificar la fecha y hora del hecho por otra fecha y hora del pasado y verificar que el cambio se acepte y se conserve.
7. Responder la pregunta «¿El cliente tiene evidencia?» con Sí y con No, y verificar que la sección B admita las dos respuestas.
8. Verificar que la sección C presente el cuerpo de la denuncia armado, con la línea del código de atención como primera línea, el saludo «Estimado/a,», el párrafo de remisión al área, los bloques de datos del cliente y del caso, los párrafos de cierre y la firma —«Saludos,» y, en la línea siguiente, el literal {Nombre asesor}, tal cual y con sus llaves—, y que no quede sin resolver ninguna marca entre llaves correspondiente a los datos de las secciones A y B.
9. Intentar escribir sobre la sección C y verificar que no admita edición.
10. Escribir el texto T-01 en la actividad realizada y verificar que la línea «Actividad realizada» de la vista previa muestre el texto en el acto, sin ninguna acción adicional; repetir con el hecho sucedido, los datos del personal, los datos de la empresa y los testigos adicionales, y verificar en cada uno que la vista previa se actualice en el acto y en la línea correcta.
11. Contraste de los campos Teléfono y Celular de la sección A contra el response de la petición ObtenerAtencionDetalle: abrir las herramientas de desarrollo y refrescar la pestaña Network antes de abrir la atención —la petición se dispara al abrir la atención y no al abrir la plantilla, de modo que si el Network se refrescó después hay que volver a abrirla para capturarla—, ubicar la petición y leer en su response el valor de detalle.contacto.telefonoFijo1 y el de detalle.contacto.telefonoMovil. El campo que lleva el número del speech —el informado en el paso 3, que quien ejecuta anota al informarlo— muestra ese número, comparado dígito por dígito; el otro campo muestra el valor leído del response, comparado carácter por carácter. No se juzga la forma del número: si el contacto de la atención no informa teléfono fijo, el servicio devuelve el teléfono comercial del cliente como respaldo y ese valor es el correcto, y el campo Celular se presenta con su etiqueta y sin valor cuando el contacto no informa el móvil. Verificar además que las restantes líneas de la vista previa que reproducen la sección A —suministro, cliente, dirección, distrito y referencias— coincidan con el valor que muestra la sección A del mismo cliente y que ninguna cambie por lo cargado en la sección B.
12. Escribir en el hecho sucedido un texto largo sin espacios y verificar que la vista previa lo presente en varias líneas dentro del margen, que no aparezca desplazamiento horizontal en la sección y que el único desplazamiento sea el vertical.
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar MS024706-SP4-IT2_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("MS024706-SP4-IT2_HEADLESS", "1") == "1"

# Con MS024706-SP4-IT2_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("MS024706-SP4-IT2_VIDEO", "0") == "1"

# Con MS024706-SP4-IT2_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("MS024706-SP4-IT2_WORD", "1") == "1"

# Con MS024706-SP4-IT2_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# MS024706-SP4-IT2_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("MS024706-SP4-IT2_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con MS024706-SP4-IT2_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("MS024706-SP4-IT2_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP-012"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Datos del caso editables y vista previa actualizada'
RF_CASO = 'RF-02'
CU_CASO = 'CU-02'
DESCRIPCION_CASO = 'Verifica que todos los campos de la sección B sean editables, que la fecha y hora del hecho se presente por defecto con la fecha y hora del sistema admitiendo su modificación, y que la vista previa no admita edición, se actualice en el acto al modificar cualquier dato de la sección B y ajuste el texto largo en varias líneas con desplazamiento sólo vertical'
RESULTADO_ESPERADO_CASO = 'Todos los campos de la sección B) Datos del caso son editables: actividad realizada, monto solicitado, fecha y hora del hecho, hecho sucedido, datos del personal, datos de la empresa, testigos adicionales y la pregunta «¿El cliente tiene evidencia?». Al abrir la ventana, la fecha y hora del hecho se presenta propuesta con la fecha y la hora del sistema del equipo, y el asesor puede modificarla por otra fecha y hora del pasado, que se acepta y se conserva. Ningún campo de la sección B exige completarse para poder escribir en él. La sección C) Vista previa del correo se presenta con el cuerpo de la denuncia armado y con las marcas resueltas: la línea del código de atención —siempre presente, como primera del cuerpo, con el valor de la maqueta, que no se contrasta—, el saludo «Estimado/a,», el párrafo de remisión al área, los datos del cliente, los datos del caso, los párrafos de cierre y la firma, que se presenta con «Saludos,» y, en la línea siguiente, el literal {Nombre asesor} mostrado tal cual, con sus llaves, como texto de la maqueta que no se reemplaza por ningún dato. La sección no admite edición. Al modificar un dato de la sección B, la vista previa muestra el valor nuevo en el acto, en la línea que corresponde a ese dato. El texto que no cabe en el ancho de la vista previa baja de línea dentro del margen —también un texto largo sin espacios— y la sección se desplaza sólo en vertical: no aparece desplazamiento horizontal ni el contenido se desborda hacia los lados'
PASOS_CASO = '1. Ingresar a la plataforma web LDS.\n2. Anotar la fecha y la hora del sistema del equipo de ejecución.\n3. Ingresar a la aplicación Genesys Demo IVR e informar el teléfono V-01, abrir la atención con el suministro A-01 en Denuncia, elegir tipo y subtipo y pulsar el botón Plantilla.\n4. Verificar que la fecha y hora del hecho de la sección B coincida con la fecha y la hora del sistema anotadas en el paso 2, con día, mes, año, hora y minutos, admitiendo una diferencia de hasta 2 minutos entre la anotación y la apertura de la ventana.\n5. Escribir el texto T-01 en la actividad realizada, en el hecho sucedido, en los datos del personal, en los datos de la empresa y en los testigos adicionales, y un importe en el monto solicitado; verificar que los seis campos admitan edición y conserven lo escrito.\n6. Modificar la fecha y hora del hecho por otra fecha y hora del pasado y verificar que el cambio se acepte y se conserve.\n7. Responder la pregunta «¿El cliente tiene evidencia?» con Sí y con No, y verificar que la sección B admita las dos respuestas.\n8. Verificar que la sección C presente el cuerpo de la denuncia armado, con la línea del código de atención como primera línea, el saludo «Estimado/a,», el párrafo de remisión al área, los bloques de datos del cliente y del caso, los párrafos de cierre y la firma —«Saludos,» y, en la línea siguiente, el literal {Nombre asesor}, tal cual y con sus llaves—, y que no quede sin resolver ninguna marca entre llaves correspondiente a los datos de las secciones A y B.\n9. Intentar escribir sobre la sección C y verificar que no admita edición.\n10. Escribir el texto T-01 en la actividad realizada y verificar que la línea «Actividad realizada» de la vista previa muestre el texto en el acto, sin ninguna acción adicional; repetir con el hecho sucedido, los datos del personal, los datos de la empresa y los testigos adicionales, y verificar en cada uno que la vista previa se actualice en el acto y en la línea correcta.\n11. Contraste de los campos Teléfono y Celular de la sección A contra el response de la petición ObtenerAtencionDetalle: abrir las herramientas de desarrollo y refrescar la pestaña Network antes de abrir la atención —la petición se dispara al abrir la atención y no al abrir la plantilla, de modo que si el Network se refrescó después hay que volver a abrirla para capturarla—, ubicar la petición y leer en su response el valor de detalle.contacto.telefonoFijo1 y el de detalle.contacto.telefonoMovil. El campo que lleva el número del speech —el informado en el paso 3, que quien ejecuta anota al informarlo— muestra ese número, comparado dígito por dígito; el otro campo muestra el valor leído del response, comparado carácter por carácter. No se juzga la forma del número: si el contacto de la atención no informa teléfono fijo, el servicio devuelve el teléfono comercial del cliente como respaldo y ese valor es el correcto, y el campo Celular se presenta con su etiqueta y sin valor cuando el contacto no informa el móvil. Verificar además que las restantes líneas de la vista previa que reproducen la sección A —suministro, cliente, dirección, distrito y referencias— coincidan con el valor que muestra la sección A del mismo cliente y que ninguna cambie por lo cargado en la sección B.\n12. Escribir en el hecho sucedido un texto largo sin espacios y verificar que la vista previa lo presente en varias líneas dentro del margen, que no aparezca desplazamiento horizontal en la sección y que el único desplazamiento sea el vertical.'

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
# Modulo: Atencion Integral MAC abierta desde el simulador "Genesys Demo Ivr" (Web LDS)
# Proyecto donde se confirmo: MS024706-SP4 (RF-01 motivo de la llamada, RF-02 plantilla de Denuncia).
# Exploracion en vivo 04/12/2026 con DCABA_DW (MS024706-SP4/_exploracion exp01..exp07).
#
# NAVEGACION: Aplicaciones > Comercial > "Genesys Demo Ivr" (popup con iframe #aplicacion, host tk0s-web
#  .../mac/genesysdemoivr). Formulario: #opcionIvr (values "(OP.2)" Consultas, "(OP.1)" Atenciones tecnicas,
#  "(OP.1-2)" Alumbrado publico, "(OP.4)" Proyectos, "" sin opcion; NO hay opcion para Denuncia: se llega con
#  clic en la pestana), #tipoOrigen (SUMINISTRO/SST), #suministro, #celular (obligatorio), boton "Ir".
#  "Ir" abre OTRA pagina (tk0s-web .../mac/atenintegral/web/?tokenId=..&celular=..); el popup del IVR queda
#  abierto y se puede volver a invocar (cada "Ir" abre una vista nueva). La vista vive en un frame cuya url
#  contiene 'atenintegral'.
#
# VISTA UNICA: pestanas button.clasificacion__tab (activa: .clasificacion__tab--activa) Consultas,
#  Atenciones tecnicas, Alumbrado publico, Denuncia, Proyectos. Motivo: selects nativos #motivo-clasificacion
#  (encabezado "Seleccione la clasificacion" + 12 del catalogo), #motivo-tipo, #motivo-subtipo, textarea
#  #motivo-descripcion (tope 500), checkboxes #motivo-reiterativo / #motivo-importante (antes #motivo-critico, rotulo "Importante" desde 14/12/2026). Poste: #motivo-poste y
#  #motivo-poste-elemento (Exacto*/Referencia), visibles solo con T + AP + subtipo que requiere poste
#  (en Pruebas: subtipos 1..12 de AP lo requieren, el 13 (value 530) no; el 12 (value 135) marca Caso critico).
#  Al salir del poste: ObtenerInformacionPoste (204 = no existe -> "El poste no existe en el sistema, por
#  favor verifiquelo." y campo vacio) y VerificarBloqueoDePoste (api/mac-atencion) -> dialogo "Bloqueo del
#  poste" con botones Si/No. Speech: #speech-celular, #speech-nombre, etc. Buscador de cliente:
#  #buscador-termino + boton "Buscar". "Relacion de contactos": button.lds-btn--outline (hay otro icono con
#  el mismo nombre accesible) -> app-relacion-contactos-modal (cerrar con su "Cancelar").
#  Los dialogos son div.overlay propios (no cdk-overlay): un overlay abierto intercepta los clics.
#
# PLANTILLA (solo pestana Denuncia, boton "Plantilla" habilitado con clasificacion+tipo+subtipo): titulo
#  #titulo-plantilla-denuncia; A) readonly #plantilla-suministro/cliente/direccion/distrito/referencias/
#  telefono/celular; B) #plantilla-actividad(50) #plantilla-monto (formatea al salir: "S/ 1,500.50")
#  #plantilla-fecha (datetime-local, max = ahora) #plantilla-hecho(500, contador #plantilla-hecho-contador
#  "N de 500 caracteres") #plantilla-personal(50) #plantilla-empresa(60) #plantilla-testigos(100, contador)
#  radios #plantilla-evidencia-si/no; C) div #plantilla-vista-previa (texto). Botones Copiar (toast
#  "Cuerpo de la denuncia copiado al portapapeles."), Cancelar, Guardar. Copiar usa navigator.clipboard:
#  el contexto debe tener permissions=["clipboard-read","clipboard-write"].
#
# DATOS (BD Pruebas 04/12/2026): A-01 4000462 (2 contactos visibles, sin telefono fijo), A-03 100014,
#  S-01 3926791, N-01 011000002 (el 011000001 de la matriz no existe en Pruebas), N-02 1234567,
#  N-03 191004223 (bloqueo vigente hasta 2030). Ningun helper escribe en BD (no se pulsa "Registrar llamada").
#


A01, A03, S01 = "4000462", "100014", "3926791"
N01, N02, N03 = "011000002", "1234567", "191004223"
V01, V02, V03 = "987654321", "4567890", "912345678"
OP_CONSULTAS, OP_AT, OP_AP, OP_PROYECTOS = "(OP.2)", "(OP.1)", "(OP.1-2)", "(OP.4)"
MSG_POSTE_NO_EXISTE = "El poste no existe en el sistema, por favor verifíquelo."
MSG_COPIADO = "Cuerpo de la denuncia copiado al portapapeles."
TITULO_PLANTILLA = "Plantilla para temas relacionados a sobornos – Línea Ética (O-E-1 / O-CX-2 O-F-1 / O-M-1 / D-C-1)"
CATALOGO = ["APC", "C", "CO", "D", "L", "O", "OT", "P", "RC", "S", "T", "X"]
PESTANA_CLASIF = {"Consultas": "C - CONSULTAS", "Atenciones técnicas": "T - ATENCIONES TECNICAS",
                  "Alumbrado público": "T - ATENCIONES TECNICAS", "Denuncia": "D - DENUNCIAS",
                  "Proyectos": "P - PROYECTOS"}
PESTANAS = list(PESTANA_CLASIF)
SUBTIPO_CON_POSTE = "126"     # AP 1 - LAMPARA APAGADA
SUBTIPO_SIN_POSTE = "530"     # AP 13 - DIFUSOR DESCOLGADO/OPACO/ROTO
SUBTIPO_CRITICO = "135"       # AP 12 - LAMPARA/LUMINARIA (CHISPEA/HUMEA/ZUMBA)


# ----------------------------------------------------------------------------------------------- navegacion
def abrir_ivr(page, paso_excel=None):
    """Aplicaciones > Comercial > Genesys Demo Ivr. Devuelve la pagina del simulador."""
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(800)
    _click_visible(page, "Comercial")
    page.wait_for_timeout(600)
    with page.expect_popup() as info:
        _click_visible(page, "Genesys Demo Ivr")
    ivr = info.value
    ivr.wait_for_load_state("networkidle")
    # La 1ra carga del simulador a veces tarda >30 s (visto con 3 casos en paralelo): se espera y se recarga una vez.
    for intento in range(2):
        try:
            ivr.frame_locator("#aplicacion").locator("#celular").wait_for(timeout=60000)
            break
        except Exception:
            if intento:
                raise
            ivr.reload()
            ivr.wait_for_load_state("networkidle")
    return ivr


def frame_vista(v):
    for _ in range(60):
        fs = [f for f in v.frames if "atenintegral" in f.url]
        if fs:
            return fs[-1]
        v.wait_for_timeout(500)
    raise RuntimeError("No aparecio el frame de Atencion Integral MAC")


def invocar(ivr, numero=A01, celular=V01, opcion=OP_CONSULTAS, origen="SUMINISTRO", paso_excel=None):
    """Llena el simulador y pulsa Ir. Devuelve (v, f): pagina nueva de la atencion y su frame."""
    ivr.bring_to_front()
    fr = ivr.frame_locator("#aplicacion")
    fr.locator("#opcionIvr").select_option(opcion)
    fr.locator("#tipoOrigen").select_option(origen)
    fr.locator("#suministro").fill(numero)
    fr.locator("#celular").fill(celular)
    capturar_paso(ivr, f"ivr_{origen.lower()}_{numero}_{celular}", paso_excel=paso_excel)
    ctx = ivr.context
    antes = set(ctx.pages)
    fr.get_by_role("button", name="Ir").click()
    v = None
    for _ in range(60):
        nuevas = [x for x in ctx.pages if x not in antes]
        if nuevas:
            v = nuevas[-1]
            break
        ivr.wait_for_timeout(500)
    if v is None:
        raise RuntimeError("El IVR no abrio la atencion")
    v.wait_for_load_state("networkidle")
    f = frame_vista(v)
    f.locator("#motivo-clasificacion").wait_for(timeout=60000)
    esperar_vista(v, f)
    return v, f


def esperar_vista(v, f, extra_ms=2500):
    """Espera a que el combo de clasificacion tenga opciones y no haya overlay de carga."""
    for _ in range(60):
        try:
            if f.locator("#motivo-clasificacion option").count() > 1:
                break
        except Exception:
            pass
        v.wait_for_timeout(500)
    v.wait_for_timeout(extra_ms)


# ----------------------------------------------------------------------------------------------- pestanas y combos
def pestana(v, f, nombre, espera_ms=2500):
    f.locator(".clasificacion__tab").filter(has_text=nombre).first.click()
    v.wait_for_timeout(espera_ms)


def pestana_activa(f):
    return f.locator(".clasificacion__tab--activa").inner_text().strip()


def texto_sel(f, sel):
    return f.locator(sel).evaluate("s => s.selectedIndex >= 0 ? s.options[s.selectedIndex].text.trim() : ''")


def opciones(f, sel):
    return f.locator(sel).evaluate("s => [...s.options].map(o => o.text.trim())")


def valores(f, sel):
    return f.locator(sel).evaluate("s => [...s.options].map(o => o.value)")


def elegir(v, f, sel, label=None, value=None, index=None, espera_ms=1800):
    if label is not None:
        f.locator(sel).select_option(label=label)
    elif value is not None:
        f.locator(sel).select_option(value=value)
    else:
        f.locator(sel).select_option(index=index)
    v.wait_for_timeout(espera_ms)


def elegir_por_texto(v, f, sel, patron, espera_ms=1800):
    ops = opciones(f, sel)
    for o in ops:
        if re.search(patron, o, re.I):
            elegir(v, f, sel, label=o, espera_ms=espera_ms)
            return o
    raise AssertionError(f"{sel}: no hay opcion que coincida con {patron!r} (opciones: {ops})")


def motivo_at_ap(v, f, subtipo=SUBTIPO_CON_POSTE):
    """Clasificacion T + tipo AP + subtipo (por value)."""
    elegir(v, f, "#motivo-clasificacion", label="T - ATENCIONES TECNICAS")
    elegir_por_texto(v, f, "#motivo-tipo", r"ALUMBRADO")
    if subtipo is not None:
        elegir(v, f, "#motivo-subtipo", value=subtipo)


def visible(f, sel):
    loc = f.locator(sel)
    return loc.count() > 0 and loc.first.is_visible()


def estado_motivo(f):
    return {
        "clasificacion": texto_sel(f, "#motivo-clasificacion"),
        "tipo": texto_sel(f, "#motivo-tipo"),
        "subtipo": texto_sel(f, "#motivo-subtipo"),
        "n_subtipos": len(opciones(f, "#motivo-subtipo")),
        "descripcion": f.locator("#motivo-descripcion").input_value(),
        "reiterativo": f.locator("#motivo-reiterativo").is_checked(),
        "critico": f.locator("#motivo-importante").is_checked(),
        "poste_visible": visible(f, "#motivo-poste"),
        "poste": f.locator("#motivo-poste").input_value() if visible(f, "#motivo-poste") else None,
    }


def etiqueta_descripcion(f):
    """Texto del rotulo del campo Descripcion (con o sin asterisco)."""
    return f.locator("#motivo-descripcion").evaluate(
        """t => { const l = document.querySelector('label[for="motivo-descripcion"]');
                 if (l) return l.innerText.trim();
                 let n = t.parentElement;
                 while (n) { const x = [...n.querySelectorAll('label')].find(e => /Descripci/.test(e.innerText));
                             if (x) return x.innerText.trim(); n = n.parentElement; }
                 return ''; }""")


def cargar_motivo_completo(v, f, poste=N01, descripcion="Texto de prueba QA motivo"):
    motivo_at_ap(v, f, SUBTIPO_CON_POSTE)
    escribir_poste(v, f, poste)
    f.locator("#motivo-descripcion").fill(descripcion)
    for sel in ("#motivo-reiterativo", "#motivo-importante"):
        if not f.locator(sel).is_checked():
            f.locator(sel).click()
    v.wait_for_timeout(600)


# ----------------------------------------------------------------------------------------------- poste y dialogos
def textos_visibles(f, patron):
    return f.evaluate(
        """p => { const r = new RegExp(p, 'i');
                 return [...document.querySelectorAll('body *')].filter(e => e.children.length === 0
                   && e.offsetParent !== null && r.test(e.innerText || '')).map(e => e.innerText.trim()); }""", patron)


def dialogo_abierto(f):
    """Texto del div.overlay visible (dialogo propio de la app), o '' si no hay."""
    ov = f.locator("div.overlay")
    for i in range(ov.count()):
        if ov.nth(i).is_visible():
            return ov.nth(i).inner_text().strip()
    return ""


def botones_dialogo(f):
    ov = f.locator("div.overlay")
    for i in range(ov.count()):
        if ov.nth(i).is_visible():
            return [b.strip() for b in ov.nth(i).locator("button").all_inner_texts() if b.strip()]
    return []


def pulsar_dialogo(v, f, texto):
    ov = f.locator("div.overlay:visible")
    ov.locator("button").filter(has_text=re.compile(r"^\s*" + re.escape(texto) + r"\s*$")).first.click()
    v.wait_for_timeout(1200)


def escribir_poste(v, f, numero, esperar_s=12):
    """Escribe el poste, sale del campo y espera la verificacion (aviso, dialogo o fin de llamadas)."""
    f.locator("#motivo-poste").fill("")
    f.locator("#motivo-poste").type(numero, delay=30)
    f.locator("#motivo-poste").press("Tab")
    plazo = time.monotonic() + esperar_s
    v.wait_for_timeout(2500)
    while time.monotonic() < plazo:
        if dialogo_abierto(f) or textos_visibles(f, "poste no existe|no pudo validarse|no se pudo validar"):
            break
        v.wait_for_timeout(500)
    v.wait_for_timeout(800)


# ----------------------------------------------------------------------------------------------- plantilla
def abrir_plantilla(v, f, tipo_idx=1, subtipo_idx=1):
    if pestana_activa(f) != "Denuncia":
        pestana(v, f, "Denuncia")
    if texto_sel(f, "#motivo-subtipo").lower().startswith("seleccione"):
        elegir(v, f, "#motivo-tipo", index=tipo_idx)
        elegir(v, f, "#motivo-subtipo", index=subtipo_idx)
    boton_plantilla(f).click()
    f.locator("#plantilla-vista-previa").wait_for(timeout=15000)
    v.wait_for_timeout(1200)


def boton_plantilla(f):
    return f.get_by_role("button", name=re.compile(r"Plantilla", re.I)).first


def vista_previa(f):
    return f.locator("#plantilla-vista-previa").inner_text()


def linea_vp(f, etiqueta):
    for l in vista_previa(f).splitlines():
        if l.strip().startswith(etiqueta):
            return l.strip()
    return None


def boton_ventana(f, texto):
    return f.locator("button:visible").filter(has_text=re.compile(r"^\s*" + re.escape(texto) + r"\s*$")).last


def plantilla_abierta(f):
    return visible(f, "#plantilla-vista-previa")


def campos_b(f):
    return {k: f.locator(f"#plantilla-{k}").input_value()
            for k in ("actividad", "monto", "fecha", "hecho", "personal", "empresa", "testigos")}


def campos_a(f):
    return {k: f.locator(f"#plantilla-{k}").input_value()
            for k in ("suministro", "cliente", "direccion", "distrito", "referencias", "telefono", "celular")}


def copiar(v, f):
    """Pulsa Copiar y devuelve (toast_visible, texto_portapapeles)."""
    boton_ventana(f, "Copiar").click()
    v.wait_for_timeout(1200)
    toast = bool(textos_visibles(f, re.escape(MSG_COPIADO)))
    try:
        clip = v.evaluate("navigator.clipboard.readText()")
    except Exception as e:
        clip = f"<<no se pudo leer el portapapeles: {e}>>"
    return toast, clip


def normalizar(texto):
    return "\n".join(l.rstrip() for l in texto.replace("\r\n", "\n").strip().splitlines() if l.strip())


def buscar_cliente(v, f, numero):
    f.locator("#buscador-termino").fill(numero)
    f.locator("button").filter(has_text=re.compile(r"^\s*Buscar\s*$")).first.click()
    for _ in range(40):
        v.wait_for_timeout(500)
        try:
            if numero in f.locator("body").inner_text()[:3000]:
                break
        except Exception:
            pass
    v.wait_for_timeout(3000)


# ----------------------------------------------------------------------------------------------- capturas ANOTADAS en vivo
# Desde 06/12/2026 el Word de evidencia lleva capturas ya anotadas: cada capturar_paso() dibuja, sobre la pantalla REAL
# y antes del screenshot, recuadros (pestana activa, combos y campos del motivo, dialogos, mensajes, vista previa de la
# plantilla, formulario del IVR) y una franja inferior con el texto del paso de la matriz + el estado de la pantalla.
# Es mejor esfuerzo: si algo falla se toma la captura sin marcas. Guarda ademas _capturas.json (paso/estado por captura)
# que usa generar_word_detallado.py. Copia autocontenida del criterio de _framework/anotar_evidencia.py.
_JS_ANOTAR = """() => {
  const vis = e => !!(e && (e.offsetWidth || e.offsetHeight) && getComputedStyle(e).visibility !== 'hidden');
  const caja = (e, color, txt, pos) => {
    const r = e.getBoundingClientRect();
    const b = document.createElement('div'); b.className = '__qa_marca';
    Object.assign(b.style, {position:'fixed', left:(r.left-3)+'px', top:(r.top-3)+'px', width:(r.width+6)+'px', height:(r.height+6)+'px',
      border:'3px solid '+color, borderRadius:'5px', zIndex:2147483646, pointerEvents:'none', boxShadow:'0 0 8px '+color});
    document.body.appendChild(b);
    if (!txt) return;
    const l = document.createElement('div'); l.className = '__qa_marca'; l.innerText = txt;
    Object.assign(l.style, {position:'fixed', left:Math.max(4, r.left)+'px', top:Math.max(2, (pos === 'abajo' ? r.bottom + 6 : r.top - 30))+'px',
      background:color, color:'#fff', font:'bold 13px Segoe UI, Arial', padding:'3px 8px', borderRadius:'5px', zIndex:2147483647,
      maxWidth:'420px', whiteSpace:'nowrap', overflow:'hidden', textOverflow:'ellipsis', pointerEvents:'none'});
    document.body.appendChild(l);
  };
  const q = s => document.querySelector(s);
  const sel = id => { const e = q(id); return e && e.selectedIndex >= 0 ? e.options[e.selectedIndex].text.trim() : ''; };
  const est = {};
  const plant = vis(q('#plantilla-vista-previa'));  // con la ventana de la plantilla abierta NO se marca lo que queda detras
  const tab = q('.clasificacion__tab--activa');
  if (!plant && vis(tab)) { caja(tab, '#1f4e78', 'Pestana activa', 'arriba'); est.pestana = tab.innerText.trim(); }
  for (const id of ['#motivo-clasificacion', '#motivo-tipo', '#motivo-subtipo']) {
    const e = q(id); if (!plant && vis(e)) { caja(e, '#1e7e34', '', 'arriba'); est[id.slice(8)] = sel(id); }
  }
  const d = q('#motivo-descripcion'); if (!plant && vis(d)) { caja(d, '#1e7e34', '', 'arriba'); est.descripcion = d.value.length + ' car.'; }
  for (const id of ['#motivo-poste', '#motivo-poste-elemento']) { const e = q(id); if (!plant && vis(e)) { caja(e, '#e67e00', id === '#motivo-poste' ? 'Poste' : '', 'arriba'); if (id === '#motivo-poste') est.poste = e.value || '(vacio)'; } }
  for (const id of ['#motivo-reiterativo', '#motivo-importante']) { const e = q(id); if (!plant && vis(e)) { est[id === '#motivo-importante' ? 'critico' : id.slice(8)] = e.checked ? 'si' : 'no'; caja(e.closest('label') || e, '#1e7e34', '', 'arriba'); } }
  for (const id of ['#opcionIvr', '#tipoOrigen', '#suministro', '#celular']) { const e = q(id); if (!plant && vis(e)) caja(e, '#1e7e34', id === '#celular' ? 'Datos del IVR' : '', 'arriba'); }
  const vp = q('#plantilla-vista-previa'); if (vis(vp)) { caja(vp, '#1e7e34', 'Vista previa', 'arriba'); est.plantilla = 'abierta'; }
  for (const id of ['#plantilla-telefono', '#plantilla-celular']) { const e = q(id); if (vis(e)) { caja(e, '#e67e00', id === '#plantilla-telefono' ? 'Telefono' : 'Celular', 'arriba'); est[id.slice(11)] = e.value || '(vacio)'; } }
  let n = 0;
  for (const e of document.querySelectorAll('div.overlay')) if (vis(e) && n < 2) { if (!plant) caja(e, '#e67e00', 'Dialogo', 'arriba'); est.dialogo = e.innerText.trim().split('\\n')[0].slice(0, 70); n++; }
  const re = /poste no existe|no pudo validarse|no se pudo validar|copiado al portapapeles|obligatori|requerid|no es v.lid|inv.lid/i;
  let m = 0;
  for (const e of document.querySelectorAll('body *')) {
    if (m >= 3) break;
    if (e.children.length === 0 && !['OPTION', 'SCRIPT', 'STYLE', 'LABEL'].includes(e.tagName) && vis(e) && e.innerText && e.innerText.length < 170 && re.test(e.innerText) && !(e.closest('p') && e.closest('p').innerText.length > 120)) {
      caja(e, '#d00000', 'Mensaje', 'arriba'); est.mensaje = e.innerText.trim().slice(0, 80); m++;
    }
  }
  return est;
}"""
_JS_FRANJA_MAC = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'50%', transform:'translateX(-50%)', bottom:'10px', background:c, color:'#fff',
    font:'bold 15px Segoe UI, Arial', padding:'8px 16px', borderRadius:'8px', zIndex:2147483647, maxWidth:'1450px', textAlign:'center',
    whiteSpace:'pre-wrap', boxShadow:'0 2px 12px rgba(0,0,0,.4)'}); document.body.appendChild(d); }"""
_JS_LIMPIAR_MAC = "() => document.querySelectorAll('.__qa_marca').forEach(e => e.remove())"
try:
    _capturar_paso_base = capturar_paso  # la definida en el CPxxx.py (al importar el modulo suelto no existe)
except NameError:
    _capturar_paso_base = None


def capturar_paso(objetivo, descripcion, paso_excel=None):
    """Version anotada de capturar_paso (ver bloque de arriba). Misma firma y mismo archivo .png de salida."""
    estado, marcados = {}, []
    try:
        for fr in objetivo.frames:
            if "atenintegral" in fr.url or "genesysdemoivr" in fr.url:
                e = fr.evaluate(_JS_ANOTAR)
                estado.update({k: v for k, v in (e or {}).items() if v not in ("", None)})
                marcados.append(fr)
        pasos = _parsear_pasos_excel(PASOS_CASO)
        txt_paso = pasos.get(paso_excel, "") if paso_excel is not None else ""
        resumen = " | ".join(f"{k}: {v}" for k, v in estado.items())
        franja = (txt_paso[:230] + "\n" if txt_paso else "") + (resumen[:260] if resumen else descripcion.replace("_", " "))
        objetivo.evaluate(_JS_FRANJA_MAC, [franja, "#1f4e78"])
    except Exception as e:
        print(f"  (aviso) anotacion omitida en {descripcion}: {str(e)[:80]}")
        estado = estado or {}
    try:
        _capturar_paso_base(objetivo, descripcion, paso_excel=paso_excel)
        try:  # sidecar para el Word detallado (paso, descripcion y estado de la pantalla en cada captura)
            import json as _json
            ruta = EVIDENCIA / "_capturas.json"
            datos = _json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
            datos[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "descripcion": descripcion, "estado": estado}
            ruta.write_text(_json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
    finally:
        for o in [objetivo] + marcados:
            try:
                o.evaluate(_JS_LIMPIAR_MAC)
            except Exception:
                pass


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
        opciones_contexto = {"viewport": {"width": 1600, "height": 900}, "permissions": ["clipboard-read", "clipboard-write"]}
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
            respuestas = []

            def buscar_contacto(nodo):
                if isinstance(nodo, dict):
                    for k, v in nodo.items():
                        if k.lower() == "contacto" and isinstance(v, dict):
                            return {x.lower(): y for x, y in v.items()}
                    nodo = list(nodo.values())
                if isinstance(nodo, list):
                    for x in nodo:
                        r = buscar_contacto(x)
                        if r is not None:
                            return r
                return None

            def escuchar(contexto):
                contexto.on("response", lambda r: respuestas.append(r) if "ObtenerAtencionDetalle" in r.url and r.request.method != "OPTIONS" else None)

            def contacto_del_servicio(ctx, paso):
                assert respuestas, "No se capturo la respuesta de ObtenerAtencionDetalle"
                c = buscar_contacto(respuestas[-1].json())
                assert c is not None, "La respuesta no trae detalle.contacto"
                fijo = str(c.get("telefonofijo1") or "").strip()
                movil = str(c.get("telefonomovil") or "").strip()
                print(f"  Response ObtenerAtencionDetalle: contacto.telefonoFijo1={fijo!r} contacto.telefonoMovil={movil!r}")
                hoja = ctx.new_page()
                hoja.set_content("<html><body style='font-family:Segoe UI;padding:30px'><h2>Response de ObtenerAtencionDetalle</h2>"
                                 f"<p style='font-size:13px'>HTTP {respuestas[-1].status} · {respuestas[-1].url.split('?')[0]}</p>"
                                 "<table border='1' cellpadding='10' style='border-collapse:collapse;font-size:18px'>"
                                 f"<tr><td>detalle.contacto.telefonoFijo1</td><td><b>{fijo or '(vacio)'}</b></td></tr>"
                                 f"<tr><td>detalle.contacto.telefonoMovil</td><td><b>{movil or '(vacio)'}</b></td></tr></table></body></html>")
                capturar_paso(hoja, "response_obtener_atencion_detalle", paso_excel=paso)
                hoja.close()
                return fijo, movil

            from datetime import datetime
            ahora = datetime.now()
            print("  Fecha y hora del sistema:", ahora.strftime("%Y-%m-%d %H:%M"))
            ivr = abrir_ivr(page)
            escuchar(ivr.context)
            app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=3)
            abrir_plantilla(app, f)
            fecha = f.locator("#plantilla-fecha").input_value()
            dif = abs((datetime.strptime(fecha, "%Y-%m-%dT%H:%M") - ahora).total_seconds())
            print(f"  Fecha propuesta: {fecha} (diferencia {dif:.0f}s)")
            assert dif <= 120, f"La fecha propuesta {fecha} difiere mas de 2 minutos del sistema"
            capturar_paso(app, "fecha_propuesta", paso_excel=4)
            T01 = "QA-T01 prueba 4321"
            campos = {"actividad": "Actividad realizada:", "hecho": "Hecho sucedido:", "personal": "Datos del personal involucrado:",
                      "empresa": "Datos de la empresa contratista:", "testigos": "Datos de testigos adicionales:"}
            for k, etq in campos.items():
                f.locator(f"#plantilla-{k}").fill(f"{T01} {k}")
                app.wait_for_timeout(300)
                assert f.locator(f"#plantilla-{k}").input_value() == f"{T01} {k}", f"{k} no conserva lo escrito"
                assert linea_vp(f, etq) == f"{etq} {T01} {k}", f"Vista previa no actualizada en el acto para {k}: {linea_vp(f, etq)!r}"
            f.locator("#plantilla-monto").fill("250.75"); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(500)
            assert f.locator("#plantilla-monto").input_value() == "S/ 250.75", f"Monto: {f.locator('#plantilla-monto').input_value()!r}"
            capturar_paso(app, "seccion_b_editable_y_vista_previa", paso_excel=5)
            f.locator("#plantilla-fecha").fill("2026-01-15T09:30"); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(600)
            assert f.locator("#plantilla-fecha").input_value() == "2026-01-15T09:30", "La fecha del pasado no se conservo"
            print("  Linea fecha:", linea_vp(f, "Fecha y hora:"))
            assert "15/01/2026 09:30" in (linea_vp(f, "Fecha y hora:") or ""), f"La vista previa no refleja la fecha: {linea_vp(f, 'Fecha y hora:')!r}"
            capturar_paso(app, "fecha_del_pasado", paso_excel=6)
            for r, esp in (("si", "Sí"), ("no", "No")):
                f.locator(f"#plantilla-evidencia-{r}").check(); app.wait_for_timeout(500)
                assert linea_vp(f, "Evidencia presentada:") == f"Evidencia presentada: {esp}", f"Evidencia {esp}: {linea_vp(f, 'Evidencia presentada:')!r}"
            capturar_paso(app, "evidencia_si_y_no", paso_excel=7)
            vp = vista_previa(f)
            lineas = [l for l in vp.splitlines() if l.strip()]
            print("  Vista previa:\n" + vp)
            assert lineas[0].startswith("Código de atención de la llamada:"), f"Primera linea: {lineas[0]!r}"
            assert "Estimado/a," in vp and "Datos del cliente" in vp and "Datos del caso" in vp, "Faltan bloques del cuerpo"
            assert lineas[-2] == "Saludos," and lineas[-1] == "{Nombre asesor}", f"Firma: {lineas[-2:]}"
            assert not re.findall(r"\{(?!Nombre asesor\})[^}]*\}", vp), f"Marcas sin resolver: {re.findall(r'[{][^}]*[}]', vp)}"
            capturar_paso(app, "seccion_c_armada", paso_excel=8)
            antes = vista_previa(f)
            f.locator("#plantilla-vista-previa").click()
            app.keyboard.type("XYZ")
            assert vista_previa(f) == antes, "La vista previa admitio edicion"
            capturar_paso(app, "seccion_c_sin_edicion", paso_excel=9)
            a = campos_a(f)
            fijo, movil = contacto_del_servicio(ivr.context, 11)
            assert a["celular"] == V01 and a["telefono"] == fijo, f"Telefono/Celular no coinciden con el speech y el servicio: {a} / fijo={fijo!r}"
            for etq, k in (("Suministro:", "suministro"), ("Cliente:", "cliente"), ("Distrito:", "distrito"), ("Referencias:", "referencias"), ("Teléfono:", "telefono"), ("Celular:", "celular")):
                assert linea_vp(f, etq) == f"{etq} {a[k]}".strip(), f"{etq} vista previa {linea_vp(f, etq)!r} != seccion A {a[k]!r}"
            capturar_paso(app, "seccion_a_en_vista_previa", paso_excel=11)
            f.locator("#plantilla-hecho").fill("X" * 400)
            w = f.locator("#plantilla-vista-previa").evaluate("e => [e.scrollWidth, e.clientWidth]")
            print("  Vista previa scrollWidth/clientWidth con texto largo sin espacios:", w)
            assert w[0] <= w[1] + 2, f"Desplazamiento horizontal en la vista previa: {w}"
            capturar_paso(app, "texto_largo_sin_espacios", paso_excel=12)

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
