"""
CP045 - Registro de la ejecución de un suministro

RF: RF-05  |  CU: CU-37
Descripcion: Verificar que al informar la Fecha de Ejecución, el Técnico Subcontratista, dos actividades con su cantidad y la observación, y confirmar el grabado, el sistema registre el resultado, deje el suministro en estado ejecutado y confirme la operación
Precondiciones: Debe estar asociado al rol funcional MANMEDADM, MANMEDACT o MANMEDANT. El caso se ejecuta con un usuario de perfil ADMINISTRADOR: en el sistema original el perfil CONSULTA sólo habilita Leer, Consultar y A Excel y no ve «Actualizar Mantenimiento». La solicitud debe leerse con Casos = TODOS, único valor con el que el botón queda habilitado. No marcar «No Requiere» ni «Mantenimiento Devuelto» y no usar un suministro que provenga de otro contratista: las dos casillas cambian el desenlace —«No Requiere» se marca sola cuando el suministro llega como otro contratista (FRMACSUM.TXT:1663-1666) y «Mantenimiento Devuelto» deja el resultado en devolución (FRMACSUM.TXT:824-826)—, y el aviso de actividades sólo se emite cuando el resultado es ejecución y «No Requiere» está desmarcada (FRMACSUM.TXT:1818).
Datos: Un suministro en estado asignado: SELECT nro_solicitud, secuencia, estado FROM pr_mant_conexion WHERE nro_empresa = 7 AND estado = 'A' AND tipo_mant = 'C' ORDER BY fecha_prim_insta. El suministro debe pertenecer a una solicitud del tipo Correctivo —motivo 303 o 305—. El tipo de mantenimiento lo deduce el sistema del motivo de la solicitud (302 y 304 Preventivo, 303 y 305 Correctivo, 306 Reposición por Antigüedad, 309 Reposición por Hurto) y la pantalla sólo opera sobre el tipo con que se abrió, de modo que el dato debe ser de una solicitud de ese tipo: con un suministro de otro tipo el registro no procede en esta pantalla. El suministro debe estar en estado Asignado o Reasignado: con otro estado el botón no abre la pantalla y muestra el motivo.
Solicitud de prueba: 1933575 — ambiente de PRUEBAS (QA, base pldswcf), variante Correctivo (menú MMXMC), motivo 305 (MANTENIMIENTO CONEXIONES B.T. CORRECTIVO) y cod_sscc 60137, uno de los 23 del gate: sus 360 suministros están en estado A —el catálogo MMESTMC de gen_tabcod define A como ASIGNADO— y ninguno en D, E, R, I, C, N ni T (composición medida por estado: A = 360, total 360). Número verificado contra el gate del tipo de mantenimiento, que es la consulta con la que el sistema decide si la solicitud corresponde a la pantalla: select count() as total from pr_orden_obra a, pr_solicitudes b where b.nro_empresa = a.nro_empresa and b.nro_solicitud = a.nro_solicitud and b.tip_solicitud in ('CP','TD') and b.cod_sscc in ('60100','60110','60120','60122','60124','60125','60126','60128','60130','60132','60133','60134','60135','60136','60137','60138','60139','60140','60142','60144','60150','60151','90200') and a.nro_empresa = '7' and a.nro_solicitud = '1933575' and b.motivo in ('020','021','022','023','024','301','303','305','307','308','005'); la lista de cod_sscc es el parámetro PGMM_MANTX (60100) con su jerarquía en con_cenres más el 90200, y la de motivos es pr_vmotivo con codigo1 = 'E' menos 302, 304, 306 y 309 más el 005; con un número de otro tipo la misma consulta devuelve 0. Salida real en QA: total = 1, y con los motivos de las otras tres variantes (Preventivo, Reposición por Antigüedad y Reposición por Hurto) la misma consulta devuelve 0.
De esas 360 filas sale el suministro que se marca en la grilla: son las únicas en estado Asignado de la solicitud, el estado que abre «Actualizar Mantenimiento» (el caso admite Asignado o Reasignado). La 1976850 no sirve para este paso: no tiene ningún suministro asignado (462 filas: 236 en D y 226 en E, medido). Se usa en CP078, porque el filtro TRANSFERIBLES lee el estado D.
Salida real esperada: con Casos = TODOS y esta solicitud la grilla debe traer 360 filas en estado A (medido: 360 filas, ninguna en otro estado), y de ellas se marca una para registrar su ejecución.
El suministro debe tener al menos dos actividades programadas: con una sola el sistema corta antes con «No está permitido registrar más actividades de lo programado.» (FRMACSUM.TXT:2093) y no se llega al aviso que prueba el caso.
Cómo obtener un dato en estado Reasignado (R) — hoy no hay ninguno en solicitudes correctivas (medido: 0 filas en 16 ventanas con EXISTS sobre motivos correctivos; la única fila R del ambiente es de una solicitud preventiva), aunque este caso admita Asignado o Reasignado. En la grilla el estado R se ve con Casos = TODOS y Estado = R: el caso REASIGNABLES filtra por D, no por R (DOSuministrosSolicitud.cs:316-328). NO EJECUTADA. Las cuatro sentencias siguientes NO se ejecutaron: son escrituras de negocio sobre un ambiente compartido y quedan aquí para que las ejecute quien tome la decisión. Esquema medido: 129 columnas, la clave (nro_empresa, nro_solicitud, numero_cliente, secuencia) identifica una sola fila —360 filas y 360 pares suministro/secuencia distintos en la 1933575—, estado es de un carácter (largo observado 1), aud_asg_fec y aud_mod_fec son fecha-hora y secuencia es numérica; los catálogos syscolumns y sysindexes no son legibles con el usuario del canal, así que la clave se estableció por unicidad medida y coincide con el WHERE del producto (DOTransferencia.cs:621-646). (1) Control previo, que además devuelve los valores a restaurar: select trim(estado) as estado, trim(supervisor) as supervisor, trim(aud_asg_rol) as aud_asg_rol, aud_asg_fec, aud_mod_fec from pr_mant_conexion where nro_empresa = 7 and nro_solicitud = '1933575' and tipo_mant = 'C' and numero_cliente = 1816799 and secuencia = 1 — debe devolver estado A. (2) Generación: update pr_mant_conexion set estado = 'R', supervisor = 'CJDF', aud_asg_rol = 'CJDF', aud_asg_fec = current, aud_mod_rol = 'CJDF', aud_mod_fec = current where nro_empresa = 7 and nro_solicitud = '1933575' and tipo_mant = 'C' and numero_cliente = 1816799 and secuencia = 1 — 'CJDF' es el rol que ya tienen las 360 filas en supervisor, aud_asg_rol y aud_ing_rol, y R es REASIGNADO en el catálogo MMESTMC de gen_tabcod, de modo que no se introduce ningún valor nuevo en columnas de texto. (3) Control posterior, porque el canal no informa filas afectadas: select trim(estado) as estado, trim(supervisor) as supervisor, aud_asg_fec from pr_mant_conexion where nro_empresa = 7 and nro_solicitud = '1933575' and numero_cliente = 1816799 and secuencia = 1 — debe devolver estado R. (4) Reversa: update pr_mant_conexion set estado = 'A', aud_asg_fec = to_date('2019-12-04 19:16:18','%Y-%m-%d %H:%M:%S'), aud_mod_fec = to_date('2019-12-04 19:08:35','%Y-%m-%d %H:%M:%S') where nro_empresa = 7 and nro_solicitud = '1933575' and tipo_mant = 'C' and numero_cliente = 1816799 and secuencia = 1, con las fechas que devuelva el control previo de la fila elegida (las del ejemplo son las que tiene hoy). El reasignar del producto deja además el registro original en estado N e inserta una copia en estado R con secuencia MAX+1, o sea dos filas por suministro (DOTransferencia.cs:605-714); para un dato de prueba se usa esta única actualización, que deja una sola fila en R y se deshace con un solo UPDATE.
Resultado esperado: El resultado queda registrado con sus actividades y sus tres importes por actividad: se actualiza el estado del suministro en pr_mant_conexion con la auditoría de ejecución —rol y fecha— (FRMACSUM.TXT:1082 y :1100-1104), se inserta una fila en mm_clientes_mant por cada actividad grabada (FRMACSUM.TXT:1166, MM_MANTX.TXT:3751-3752) y se registra la marca de carga del SPO (FRMACSUM.TXT:1210). El suministro queda en estado ejecutado, E, y no se escribe ningún histórico: con «Mantenimiento Devuelto» marcado el estado sería D y con la actividad 159 (CATASTRADO) sería C (FRMACSUM.TXT:824-833); como el dato de prueba usa dos actividades ordinarias, el esperado es E. Mensaje «La información fue grabada satisfactoriamente.» Al grabar sin ninguna actividad y sin haber marcado «No Requiere» se muestra «Falta seleccionar al menos una Actividad.» (FRMACSUM.TXT:1821), el resultado no se registra y el suministro sigue asignado

Pasos a seguir:
1) Ingresar a Suministros para Mantenimiento Correctivo
2) Escribir el Nro. de Solicitud
3) Elegir Casos = TODOS
4) Ejecutar «Leer»
5) Marcar un solo suministro
6) Ejecutar «Actualizar Mantenimiento»
7) Completar la Fecha de Ejecución y el Técnico Subcontratista sin actividades y ejecutar «Grabar»
8) Verificar que se muestre «Falta seleccionar al menos una Actividad.» y que el suministro siga asignado
9) Escribir la Fecha de Ejecución, el Técnico Subcontratista y dos actividades con su cantidad y su observación
10) Ejecutar «Grabar» y confirmar
11) Ejecutar «Consultar» sobre el suministro
12) Revisar el resultado registrado
13) Verificar que el resultado quede registrado con sus actividades y sus tres importes por actividad, que el suministro quede en estado ejecutado con su auditoría de ejecución y una fila de mantenimiento por cada actividad, y que se muestre «La información fue grabada satisfactoriamente.»
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

# Por defecto corre en segundo plano (headless), sin abrir ventana de
# Edge. Para verlo trabajar en pantalla (util para un tester que quiere
# mirar el caso paso a paso), fijar PR000349-SP19_HEADLESS=0 antes de correrlo.
HEADLESS = os.environ.get("PR000349-SP19_HEADLESS", "1") == "1"

# Con PR000349-SP19_VIDEO=1 se graba un video (.webm) de toda la ejecucion,
# ademas de las capturas por paso. Apagado por defecto (un video por caso
# pesa/tarda mas; para una corrida masiva mejor dejarlo apagado y prenderlo
# solo cuando haga falta revisar un caso en detalle).
GRABAR_VIDEO = os.environ.get("PR000349-SP19_VIDEO", "0") == "1"

# Con PR000349-SP19_WORD=0 se omite el Word de evidencia (por defecto SI se
# genera: cada CPxxx.py arma su propio .docx con sus capturas, sin
# depender de ningun otro archivo del proyecto -asi se puede copiar este
# archivo solo a otra maquina y sigue generando su evidencia completa-).
GRABAR_WORD = os.environ.get("PR000349-SP19_WORD", "1") == "1"

# Con PR000349-SP19_SLOWMO=<milisegundos> Playwright agrega esa pausa entre
# CADA accion (click, fill, etc.). Sirve sobre todo junto con
# PR000349-SP19_VIDEO=1: sin esto, un fill() llena el campo de golpe y en
# el video no alcanza a verse el cambio. 0 = sin pausa (default, no afecta
# la velocidad normal de la corrida).
try:
    SLOWMO = int(os.environ.get("PR000349-SP19_SLOWMO", "0"))
except ValueError:
    SLOWMO = 0

# Pausa (ms) que se agrega justo despues de dejar los datos listos en
# pantalla y ANTES del clic que dispara la accion (capturar_paso con una
# descripcion "antes_de_*", ej. "antes_de_buscar", "antes_de_aceptar"): sin
# esto, con fill() llenando los campos de golpe, el video pasa de campos
# vacios a clic casi en el mismo instante y no da tiempo a ver los datos ya
# cargados antes de que se dispare la busqueda/accion. Por defecto se activa
# solo si se esta grabando video (GRABAR_VIDEO); se puede ajustar o apagar
# a mano con PR000349-SP19_PAUSA_ANTES_CLIC=<ms> (0 = sin pausa).
try:
    PAUSA_ANTES_CLIC = int(os.environ.get("PR000349-SP19_PAUSA_ANTES_CLIC", "1200" if GRABAR_VIDEO else "0"))
except ValueError:
    PAUSA_ANTES_CLIC = 0


URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = 'DCABA_DW'
PASSWORD = 'Melquisedec_02'

CASO = "CP045"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = 'Registro de la ejecución de un suministro'
RF_CASO = 'RF-05'
CU_CASO = 'CU-37'
DESCRIPCION_CASO = 'Verificar que al informar la Fecha de Ejecución, el Técnico Subcontratista, dos actividades con su cantidad y la observación, y confirmar el grabado, el sistema registre el resultado, deje el suministro en estado ejecutado y confirme la operación'
RESULTADO_ESPERADO_CASO = 'El resultado queda registrado con sus actividades y sus tres importes por actividad: se actualiza el estado del suministro en pr_mant_conexion con la auditoría de ejecución —rol y fecha— (FRMACSUM.TXT:1082 y :1100-1104), se inserta una fila en mm_clientes_mant por cada actividad grabada (FRMACSUM.TXT:1166, MM_MANTX.TXT:3751-3752) y se registra la marca de carga del SPO (FRMACSUM.TXT:1210). El suministro queda en estado ejecutado, E, y no se escribe ningún histórico: con «Mantenimiento Devuelto» marcado el estado sería D y con la actividad 159 (CATASTRADO) sería C (FRMACSUM.TXT:824-833); como el dato de prueba usa dos actividades ordinarias, el esperado es E. Mensaje «La información fue grabada satisfactoriamente.» Al grabar sin ninguna actividad y sin haber marcado «No Requiere» se muestra «Falta seleccionar al menos una Actividad.» (FRMACSUM.TXT:1821), el resultado no se registra y el suministro sigue asignado'
PASOS_CASO = '1) Ingresar a Suministros para Mantenimiento Correctivo\n2) Escribir el Nro. de Solicitud\n3) Elegir Casos = TODOS\n4) Ejecutar «Leer»\n5) Marcar un solo suministro\n6) Ejecutar «Actualizar Mantenimiento»\n7) Completar la Fecha de Ejecución y el Técnico Subcontratista sin actividades y ejecutar «Grabar»\n8) Verificar que se muestre «Falta seleccionar al menos una Actividad.» y que el suministro siga asignado\n9) Escribir la Fecha de Ejecución, el Técnico Subcontratista y dos actividades con su cantidad y su observación\n10) Ejecutar «Grabar» y confirmar\n11) Ejecutar «Consultar» sobre el suministro\n12) Revisar el resultado registrado\n13) Verificar que el resultado quede registrado con sus actividades y sus tres importes por actividad, que el suministro quede en estado ejecutado con su auditoría de ejecución y una fila de mantenimiento por cada actividad, y que se muestre «La información fue grabada satisfactoriamente.»'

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
# Modulo: Consultas de Mantenimientos de Conexion (MMCMANT y MMCOMAG) - Web LDS
# Proyecto donde se confirmo: PR000349-SP19 (RF-01 y RF-02, 20 casos). Exploracion en vivo 01/12/2026, DCABA_DW (MANMEDADM).
#
# RUTA: Aplicaciones > Comercial > "Consulta De Mantenimientos De Conexión De Cliente" (A) o
# "Consulta General De Mantenimientos De Conexión De Cliente" (B). Cada una abre un popup (titulo = nombre del menu) con un iframe.
#
# (A) por suministro: #sum, botones "?", "Leer", pestanas role=tab "Mantenimiento"/"Documentos", "Consultar", "A Excel",
# "Limpiar", "Bajar Docs. Elect..." (solo en Documentos; NO existe boton "Ver"). Grilla de 13 columnas. Fila: clic = clase "sel".
# Marcas de auditoria: input hidden #arco_nombre / #arco_direccion con data-campo-web.
# (B) general: #recDesde/#recHasta (OBLIGATORIAS), #asiDesde/#asiHasta, #ejeDesde/#ejeHasta, #devDesde/#devHasta,
# #tipoMant, #subTipoMant, #estado, #zona, #sucursal, #distrito, #tarifa, #areaResponsable, #contratista, #nroSolicitud,
# #nroSuministro, #rolSupervisor, #filtrarOdt. Botones Leer/Siguientes/A Excel/Cancelar (NO hay "Consultar" ni "Salir").
# Grilla de 28 columnas, bloques de 20, pie "Total Cargados: N". Detalle: doble clic -> .es-modal (campos #amcx*), boton Salir.
#
# Dialogos de aviso: .av-ventana + boton "Aceptar". Loader global: app-loader .ld-fondo.
# Buscadores (sqlgui-modal): al abrir lanzan solos una busqueda con "%" en todos los filtros; el 01/12 respondia 504 a los 60 s.
# Rangos de todo 2026 en (B) devolvian HTTP 500 a los ~30 s; con una semana (02/03/2026-06/03/2026: 2100 registros) responde bien.
# Documentos de medidor con dato real: suministros 169515, 1676152, 1388906 (pr_documento tipo MMEDIDOCUM, estado S).
#


RUTA_CONSULTA = "Consulta De Mantenimientos De Conexión De Cliente"
RUTA_GENERAL = "Consulta General De Mantenimientos De Conexión De Cliente"
FECHAS_GENERAL = ["recDesde", "recHasta", "asiDesde", "asiHasta", "ejeDesde", "ejeHasta", "devDesde", "devHasta"]
RANGO = ("02/03/2026", "06/03/2026")


# ------------------------------------------------------------------------------------------------ verificaciones acumuladas
FALLAS = []


def verificar(condicion, descripcion):
    """No corta el caso: deja constancia de cada verificacion y cerrar_verificaciones() falla al final con todas juntas."""
    print(f"  [{'OK' if condicion else 'NO CUMPLE'}] {descripcion}")
    if not condicion:
        FALLAS.append(descripcion)
    return bool(condicion)


def observar(texto):
    print(f"  OBSERVACION: {texto}")


def cerrar_verificaciones():
    assert not FALLAS, f"{len(FALLAS)} verificacion(es) no cumplida(s): " + " || ".join(FALLAS)


# ------------------------------------------------------------------------------------------------ navegacion y esperas
def abrir_pantalla(page, item):
    """Menu Comercial > item. Devuelve (app, fr, api): popup, Frame del aplicativo y lista de respuestas /api/."""
    antes = set(page.context.pages)
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(700)
    for texto in ("Comercial", item):
        _click_visible(page, texto)
        page.wait_for_timeout(600)
    app = None
    for _ in range(60):
        nuevas = [p for p in page.context.pages if p not in antes]
        if nuevas:
            app = nuevas[0]
            break
        page.wait_for_timeout(500)
    if app is None:
        raise RuntimeError(f"No se abrio el popup de {item!r}")
    api = []
    app.on("response", lambda r: "/api/" in r.url and api.append(r))
    app.wait_for_load_state("networkidle")
    for _ in range(60):
        marcos = [f for f in app.frames if f != app.main_frame and "/web/" in f.url]
        if marcos and marcos[0].locator("button").count():
            break
        app.wait_for_timeout(500)
    fr = marcos[0]
    app.wait_for_timeout(2500)
    return app, fr, api


def esperar_loader(app, fr, segundos=150):
    app.wait_for_timeout(1500)
    t0 = time.monotonic()
    while time.monotonic() - t0 < segundos and fr.locator("app-loader .ld-fondo:visible").count():
        app.wait_for_timeout(500)
    app.wait_for_timeout(1000)


def mensaje(fr):
    """Texto del dialogo de aviso visible ('' si no hay)."""
    d = fr.locator(".av-ventana:visible")
    return " ".join(d.first.inner_text().split()) if d.count() else ""


def aceptar(app, fr):
    # el aviso (.av-ventana) va primero: una ventana de la pantalla (p. ej. Transferencia) tambien tiene su propio 'Aceptar'
    a = fr.locator(".av-ventana:visible").get_by_role("button", name="Aceptar")
    if not a.count():
        a = fr.get_by_role("button", name="Aceptar")
    if a.count() and a.first.is_visible():
        a.first.click()
        app.wait_for_timeout(800)


def llamadas(api, fragmento):
    return [r for r in api if fragmento in r.url]


def boton(fr, nombre):
    return fr.get_by_role("button", name=nombre, exact=True)


def filas(fr):
    return fr.evaluate("() => [...document.querySelectorAll('tbody tr')].filter(r => r.offsetParent && r.children.length > 3)"
                       ".map(r => [...r.children].map(c => c.innerText.trim()))")


def encabezados(fr):
    return fr.evaluate("() => { const t = [...document.querySelectorAll('table')].filter(t => t.offsetParent)[0];"
                       " return t ? [...t.querySelectorAll('th')].map(h => h.innerText.split(String.fromCharCode(10)).join(' ').trim()) : []; }")


def fecha_iso(texto):
    m = re.match(r"(\d\d)/(\d\d)/(\d{4})", texto or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def valores_detalle(fr):
    return fr.evaluate("() => Object.fromEntries([...document.querySelectorAll('.es-modal input, .es-modal textarea')]"
                       ".map(e => [e.id, (e.value || '').trim()]))")


def detalle_editables(fr):
    return fr.evaluate("() => [...document.querySelectorAll('.es-modal input, .es-modal textarea, .es-modal select')]"
                       ".filter(e => !e.disabled && !e.readOnly).map(e => e.id)")


def botones_detalle(fr):
    return [t.strip() for t in fr.locator(".es-modal button:visible").all_inner_texts()]


# ------------------------------------------------------------------------------------------------ (A) por suministro
def leer_suministro(app, fr, suministro):
    fr.locator("#sum").fill(str(suministro))
    boton(fr, "Leer").click()
    esperar_loader(app, fr)


def pestana_tab(app, fr, nombre):
    fr.get_by_role("tab", name=nombre).click()
    app.wait_for_timeout(1000)


# ------------------------------------------------------------------------------------------------ (B) consulta general
def poner_fechas(fr, desde=RANGO[0], hasta=RANGO[1], parejas=("rec", "asi")):
    """Llena las parejas indicadas y vacia las demas (todo el ano 2026 en las 4 parejas devuelve HTTP 500)."""
    for campo in FECHAS_GENERAL:
        valor = ""
        if campo[:3] in parejas:
            valor = desde if campo.endswith("Desde") else hasta
        fr.locator("#" + campo).fill(valor)
        fr.locator("#" + campo).press("Tab")


def leer_general(app, fr, api):
    """Clic en Leer; devuelve (status, totalRegistros) de la consulta."""
    api.clear()
    boton(fr, "Leer").click()
    esperar_loader(app, fr)
    r = llamadas(api, "ObtenerMantenimientos")
    if not r:
        return None, None
    try:
        return r[-1].status, r[-1].json().get("totalRegistros")
    except Exception:
        return r[-1].status, None


def cancelar_general(app, fr):
    c = boton(fr, "Cancelar")
    if c.is_enabled():
        c.click()
        app.wait_for_timeout(1500)


def total_cargados(fr):
    m = re.search(r"Total Cargados:\s*([\d.,]+)", fr.locator("body").inner_text())
    return int(re.sub(r"\D", "", m.group(1))) if m else None


def estados_controles(fr, ids):
    return {i: fr.locator("#" + i).is_enabled() for i in ids}


# ------------------------------------------------------------------------------------------------ archivos
def leer_xlsx(ruta, hoja=None):
    """Filas de la primera hoja de un .xlsx (solo libreria estandar). Cada fila: dict {letra_columna: valor}."""
    import zipfile
    import xml.etree.ElementTree as ET
    if not zipfile.is_zipfile(ruta):
        # la grilla de Documentos exporta .xls en formato XML de Excel 2003 (SpreadsheetML), no .xlsx
        ss = "{urn:schemas-microsoft-com:office:spreadsheet}"
        raiz = ET.fromstring(open(ruta, encoding="utf-8-sig").read().encode("utf-8"))
        return [{str(i): "".join(d.itertext()) for i, d in enumerate(fila.findall(ss + "Cell"))} for fila in raiz.iter(ss + "Row")]
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(ruta) as z:
        compartidas = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si"):
                compartidas.append("".join(t.text or "" for t in si.iter(ns + "t")))
        destino_hoja = "xl/worksheets/sheet1.xml"
        if hoja:
            libro = ET.fromstring(z.read("xl/workbook.xml"))
            rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            rid = next(h.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id") for h in libro.iter(ns + "sheet") if h.get("name") == hoja)
            destino_hoja = "xl/" + next(r.get("Target") for r in rels if r.get("Id") == rid).lstrip("/").replace("xl/", "")
        hoja = ET.fromstring(z.read(destino_hoja))
    salida = []
    for fila in hoja.iter(ns + "row"):
        celdas = {}
        for c in fila.iter(ns + "c"):
            columna = re.match(r"[A-Z]+", c.get("r")).group(0)
            v = c.find(ns + "v")
            if c.get("t") == "s" and v is not None:
                celdas[columna] = compartidas[int(v.text)]
            elif c.get("t") == "inlineStr":
                celdas[columna] = "".join(t.text or "" for t in c.iter(ns + "t"))
            else:
                celdas[columna] = v.text if v is not None else ""
        salida.append(celdas)
    return salida


def tabla_xlsx(ruta, encabezado_clave, hoja=None):
    """(encabezados, filas) a partir de la fila que contiene `encabezado_clave`."""
    todas = leer_xlsx(ruta, hoja)
    for i, fila in enumerate(todas):
        if encabezado_clave in fila.values():
            cab = fila
            datos = [{cab[k]: f.get(k, "") for k in cab} for f in todas[i + 1:] if any(str(v).strip() for v in f.values())]
            return list(cab.values()), datos
    raise AssertionError(f"El archivo no tiene una fila de encabezados con {encabezado_clave!r}")


def descargar(app, accion, destino, segundos=240):
    """Ejecuta `accion` esperando una descarga; la guarda en `destino` y devuelve el nombre sugerido (None si no hubo)."""
    try:
        with app.expect_download(timeout=segundos * 1000) as info:
            accion()
    except PWTimeoutError:
        return None
    d = info.value
    d.save_as(str(destino))
    return d.suggested_filename


# ------------------------------------------------------------------------------------------------ buscador (sqlgui)
def abrir_buscador(app, fr, indice=0):
    """Abre el buscador '?' numero `indice` (0 solicitud, 1 suministro en la general) y espera hasta 100 s a que resuelva."""
    fr.locator("button:visible").filter(has_text="?").nth(indice).click()
    app.wait_for_timeout(5000)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 100 and fr.locator("app-loader .ld-fondo:visible").count():
        app.wait_for_timeout(1000)
    app.wait_for_timeout(2000)
    modal = fr.locator("sqlgui-modal")
    return modal, (modal.locator("tbody tr").count() if modal.count() else 0)


#
# Modulo: Suministros para Mantenimiento (MMXMC/MMXMP/MMXMRA/MMXMRH) - Web LDS
# Proyecto donde se confirmo: PR000349-SP19 (RF-03 / RF-04). Exploracion en vivo 01/12/2026, DCABA_DW.
# Se inyecta junto a mantenimiento_conexion_consultas.py (usa abrir_pantalla, esperar_loader, mensaje, aceptar, verificar).
#
# Grilla: #nroSol + Enter, #casos, #estadoMant, #orden; 50 filas por pagina. Solicitud correctiva de la matriz: 1933575.
# Alta ("Agregar"): modal con #suministro, #tipoMantCtx (NO viene preseleccionado), #area, #tipoOrden, #fecRecep (date; precarga
# dd/mm/aaaa que el input no muestra), #act1..#act4, #contratista; botones Grabar/Salir. "Grabar" escribe SIN confirmacion.
# Una vez cargado un cliente, el formulario no lo vuelve a consultar al cambiar el numero: abrir uno nuevo por suministro.
# El 01/12 el alta (RegistrarSuministro) respondia 400 "Falta ingresar Suministro" y la carga Excel no pasaba de Validar (500).
# CUIDADO: Eliminar / Asignar / Finalizar SAES actuan sobre datos reales de la solicitud.
#


SUM_CORRECTIVO = "Suministros Para Mantenimiento Correctivo"
SUM_PREVENTIVO = "Suministros Para Mantenimiento Preventivo"
SOL_CORRECTIVA = "1933575"
SOL_PREVENTIVA = "3935720"


def leer_solicitud(app, fr, solicitud, casos="TODOS"):
    fr.locator("#casos").select_option(label=casos)
    app.wait_for_timeout(800)
    fr.locator("#nroSol").fill(solicitud)
    fr.locator("#nroSol").press("Enter")
    esperar_loader(app, fr)


def estado_grilla(fr):
    return fr.evaluate("() => ({solicitud: document.querySelector('#nroSol').value, motivo: document.querySelector('#motivo').value,"
                       " estadoDeshabilitado: document.querySelector('#estadoMant').disabled, estadoIndice: document.querySelector('#estadoMant').selectedIndex,"
                       " filas: [...document.querySelectorAll('tbody tr')].filter(r => r.offsetParent && r.children.length > 10).length})")


def boton_texto(fr, nombre):
    """Los botones de esta pantalla llevan espacios no separables: buscar por texto, no por nombre exacto."""
    return fr.locator("button:visible").filter(has_text=re.compile(r"^\s*" + re.escape(nombre) + r"\s*$")).first


def mensajes_pendientes(app, fr):
    vistos = []
    for _ in range(4):
        if not mensaje(fr):
            break
        vistos.append(mensaje(fr))
        aceptar(app, fr)
    return vistos


def abrir_alta(app, fr):
    boton_texto(fr, "Agregar").click()
    esperar_loader(app, fr)
    mensajes_pendientes(app, fr)


def cerrar_alta(app, fr):
    mensajes_pendientes(app, fr)
    boton_texto(fr, "Salir").click()
    app.wait_for_timeout(1500)


def informar_suministro(app, fr, suministro, tipo="Correctivo"):
    """Escribe el suministro, elige el tipo y devuelve los avisos mostrados (ya aceptados)."""
    campo = fr.locator("#suministro")
    campo.fill(str(suministro))
    campo.press("Tab")
    esperar_loader(app, fr)
    vistos = mensajes_pendientes(app, fr)
    if tipo:
        fr.locator("#tipoMantCtx").select_option(label=tipo)
        esperar_loader(app, fr)
        vistos += mensajes_pendientes(app, fr)
    return vistos


def elegir_actividad(app, fr, posicion, codigo):
    opcion = fr.locator(f"#act{posicion} option").filter(has_text=re.compile("^" + codigo + "="))
    if not opcion.count():
        return False
    fr.locator(f"#act{posicion}").select_option(value=opcion.first.get_attribute("value"))
    app.wait_for_timeout(500)
    return True


def completar_programacion(app, fr, actividades=("073",), fecha=None):
    fr.locator("#area").select_option(index=4)
    fr.locator("#tipoOrden").select_option(label="IP=IP")
    fr.locator("#contratista").select_option(label="20206018411=TECSUR  S.A.")
    fr.locator("#obsLds").fill("QA PR000349-SP19 prueba automatizada")
    fr.locator("#fecRecep").fill(fecha or date.today().isoformat())
    for i, codigo in enumerate(actividades, 1):
        elegir_actividad(app, fr, i, codigo)


def interceptar_grabado(page):
    """Descarta en el navegador cualquier peticion Registrar*/Modificar* (no llega al servidor) y la anota.
    Sirve para comprobar que la pantalla NO envia un grabado que debia bloquear, sin riesgo de escribir datos."""
    enviadas = []

    def _manejar(ruta):
        enviadas.append(ruta.request.url.split("/api/")[-1] + " " + (ruta.request.post_data or "")[:3000])
        ruta.abort()

    patron = re.compile(r"/api/.*/(Registrar|Modificar|Eliminar|Desautorizar|Actualizar)[A-Z][A-Za-z]*")
    page.context.route(patron, _manejar)
    return enviadas, lambda: page.context.unroute(patron)


def pulsar_grabar(app, fr):
    boton = boton_texto(fr, "Grabar")
    if boton.is_disabled():
        return "(Grabar deshabilitado)"
    boton.click()
    app.wait_for_timeout(3000)
    texto = mensaje(fr)
    aceptar(app, fr)
    return texto


def abrir_modal(app, fr, nombre_boton):
    boton_texto(fr, nombre_boton).click()
    esperar_loader(app, fr)


def cerrar_modal(app, fr):
    s = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\s*Salir\s*$"))
    if s.count():
        s.last.click()
        app.wait_for_timeout(1000)


def boton_modal(fr, nombre):
    return fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\s*" + re.escape(nombre) + r"\s*$")).first


def estados_exportacion(fr):
    """(total, deshabilitado, marcado) por estado A/R/E/D en el modal 'Exportar Suministros'."""
    texto = fr.locator(".modal").first.inner_text()
    numeros = re.findall(r"^\s*(\d+)\s*$", texto.split("TOTAL", 1)[-1].split("Los estados", 1)[0], flags=re.M)
    marcas = fr.evaluate("() => [...document.querySelectorAll('.modal input[type=checkbox]')].map(c => [c.disabled, c.checked])")
    return [{"estado": "ARED"[i], "total": numeros[i] if i < len(numeros) else None, "deshabilitado": m[0], "marcado": m[1]} for i, m in enumerate(marcas)]


def exportar_programacion(app, fr, indices, destino):
    """Marca los estados (indices 0..3) y exporta; devuelve el nombre del archivo descargado o None."""
    for i in indices:
        fr.locator(".modal input[type=checkbox]").nth(i).check()
        app.wait_for_timeout(500)
    return descargar(app, lambda: boton_modal(fr, "Exportar").click(), destino, 200)


def hoja_protegida(ruta, hoja):
    """(hoja_con_proteccion, celdas_desbloqueadas) leyendo el XML del .xlsx."""
    import zipfile
    import xml.etree.ElementTree as ET
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(ruta) as z:
        libro = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rid = next(h.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id") for h in libro.iter(ns + "sheet") if h.get("name") == hoja)
        destino = "xl/" + next(r.get("Target") for r in rels if r.get("Id") == rid).lstrip("/").replace("xl/", "")
        xml = z.read(destino).decode("utf-8-sig")
        estilos = z.read("xl/styles.xml").decode("utf-8-sig")
    return ("sheetProtection" in xml), len(re.findall(r'locked="0"', estilos))


SOL_EJECUTADOS = "3910217"
SOL_SIN_ESTADOS = "3244177"


def llenar_plantilla(plantilla, destino, filas):
    """Copia la plantilla oficial de carga (la que genera la propia pantalla) escribiendo `filas` (dicts {cabecera: valor})
    como celdas de texto en la hoja 'Carga'; el resto del archivo queda intacto (openpyxl lo reescribe y rompe las listas)."""
    import zipfile
    from xml.sax.saxutils import escape
    cabeceras = leer_xlsx(plantilla)[0]  # {letra: titulo}
    letra = {titulo: col for col, titulo in cabeceras.items()}
    xml = ""
    for n, fila in enumerate(filas, 2):
        celdas = "".join(f'<x:c r="{letra[k]}{n}" t="inlineStr"><x:is><x:t xml:space="preserve">{escape(str(v))}</x:t></x:is></x:c>'
                         for k, v in sorted(fila.items(), key=lambda kv: (len(letra[kv[0]]), letra[kv[0]])) if str(v) != "")
        xml += f'<x:row r="{n}">{celdas}</x:row>'
    with zipfile.ZipFile(plantilla) as z, zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as o:
        for it in z.infolist():
            datos = z.read(it.filename)
            if it.filename == "xl/worksheets/sheet1.xml":
                texto = datos.decode("utf-8-sig").replace("</x:sheetData>", xml + "</x:sheetData>")
                texto = re.sub(r'<x:dimension ref="A1:([A-Z]+)\d+"', lambda m: f'<x:dimension ref="A1:{m.group(1)}{len(filas) + 1}"', texto)
                datos = texto.encode("utf-8")
            o.writestr(it, datos)
    return destino


# ----------------------------------------------------------------------------------------------- RF-05 / RF-08
SOL_ORIGEN_TRANSFERENCIA = "3910217"   # unica solicitud correctiva con suministros TRANSFERIBLES (devueltos)
SOL_DESTINO_TRANSFERENCIA = "1933575"
SOL_PREVENTIVA_OTRO_TIPO = "3935720"


def marcar_suministro(app, fr, suministro):
    fila = fr.locator("tbody tr:visible").filter(has_text=str(suministro)).first
    fila.locator("input[type=checkbox]").check()
    app.wait_for_timeout(500)


def marcar_filas(app, fr, indices):
    """Marca las filas por posicion (0 = primera) y devuelve los numeros de suministro marcados."""
    marcados = []
    for i in indices:
        fila = fr.locator("tbody tr:visible").nth(i)
        marcados.append(fila.locator("td").nth(4).inner_text().strip())
        fila.locator("input[type=checkbox]").check()
        app.wait_for_timeout(300)
    return marcados


def abrir_ejecucion(app, fr, suministro):
    marcar_suministro(app, fr, suministro)
    boton_texto(fr, "Actualizar Mantenimiento").click()
    esperar_loader(app, fr)
    fr.locator("#fecEje").wait_for(timeout=20000)


def grabar_ejecucion(app, fr):
    """Pulsa Grabar y acepta, en orden, todos los avisos que aparezcan. Devuelve la lista de mensajes."""
    boton_texto(fr, "Grabar").click()
    app.wait_for_timeout(2500)
    esperar_loader(app, fr)
    vistos = []
    for _ in range(6):
        texto = mensaje(fr)
        if not texto:
            break
        vistos.append(texto)
        aceptar(app, fr)
        app.wait_for_timeout(1500)
        esperar_loader(app, fr)
    return vistos


def llenar_ejecucion(fr, supervisor="JHF", tecnico="QA SUB", fecha=None, actividades=(("001", "2"),)):
    fr.locator("#fecEje").fill(fecha or date.today().isoformat())
    fr.locator("#sup").fill(supervisor)
    fr.locator("#tecSub").fill(tecnico)
    for i, (codigo, cantidad) in enumerate(actividades, 1):
        fr.locator(f"#real{i}").fill(codigo)
        if cantidad is not None:
            fr.locator(f"#fte{i}").fill(cantidad)


def abrir_transferencia(app, fr, origen=SOL_ORIGEN_TRANSFERENCIA):
    """Lee `origen` con Casos = TRANSFERIBLES (hay que haber abierto la pantalla de Correctivo)."""
    leer_solicitud(app, fr, origen, casos="T=TRANSFERIBLES")
    mensajes_pendientes(app, fr)


def ventana_transferencia(fr):
    return fr.locator(".modal:has-text('Transferencia de Suministros')").first


def confirmar_transferencia_visible(fr):
    return fr.locator(".modal:has-text('Confirmar transferencia')").count() > 0


def pulsar_en_confirmacion(app, fr, boton):
    fr.locator(".modal:has-text('Confirmar transferencia') button").filter(has_text=re.compile(r"^\s*" + boton + r"\s*$")).first.click()
    app.wait_for_timeout(2000)
    esperar_loader(app, fr)


def aceptar_transferencia(app, fr):
    """Pulsa 'Aceptar' de la ventana de transferencia (valida; no escribe todavia) y devuelve el aviso mostrado."""
    ventana_transferencia(fr).locator("button").filter(has_text=re.compile(r"^\s*Aceptar\s*$")).first.click()
    app.wait_for_timeout(2500)
    esperar_loader(app, fr)
    return mensaje(fr)


def escribir_transferencia(fr, destino, observacion):
    v = ventana_transferencia(fr)
    v.locator("input[type=text]").first.fill(destino)
    v.locator("input[type=text]").first.press("Tab")
    v.locator("textarea[name=observacion]").fill(observacion)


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
            app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
            leer_solicitud(app, fr, SOL_CORRECTIVA)
            mensajes_pendientes(app, fr)
            capturar_paso(app, "solicitud_leida", paso_excel=4)

            SUMINISTRO = "1844032"   # asignado, 2 actividades programadas (159, 001)
            abrir_ejecucion(app, fr, SUMINISTRO)
            capturar_paso(app, "formulario_ejecucion", paso_excel=6)
            llenar_ejecucion(fr, actividades=())
            texto = " ".join(grabar_ejecucion(app, fr))
            capturar_paso(app, "grabar_sin_actividades", paso_excel=7)
            verificar("Falta seleccionar al menos una Actividad." in texto, f"Sin actividades: 'Falta seleccionar al menos una Actividad.' (se vio {texto!r})")
            llenar_ejecucion(fr, actividades=(("001", "2"), ("073", "1")))
            fr.locator("#obsContra").fill("QA PR000349-SP19 prueba automatizada")
            capturar_paso(app, "datos_completos", paso_excel=9)
            api.clear()
            avisos = grabar_ejecucion(app, fr)
            capturar_paso(app, "grabar_ejecucion", paso_excel=10)
            r = llamadas(api, "RegistrarEjecucionMantenimiento")
            print("  enviado:", r[-1].request.post_data if r else None)
            print("  respuesta:", (r[-1].status, r[-1].text()[:300]) if r else None, "| avisos:", avisos)
            observar("'Grabar' registra directamente: no pide confirmacion (el caso espera 'Grabar y confirmar').")
            verificar(bool(r) and r[-1].status == 200, f"El resultado queda registrado (HTTP {r[-1].status if r else None}; avisos {avisos})")
            if r and r[-1].status == 200:
                print(f"  CAMBIO REAL: suministro {SUMINISTRO} de la solicitud {SOL_CORRECTIVA} pasa de ASIGNADO a EJECUTADO (revertir con 'Retroceder a Asignado').")
                leer_solicitud(app, fr, SOL_CORRECTIVA)
                mensajes_pendientes(app, fr)
                filas_api = llamadas(api, "ObtenerSuministros")
                fila = next((x for x in filas_api[-1].json() if str(x.get("nroSuministro")) == SUMINISTRO), None) if filas_api else None
                print("  fila tras el grabado:", {k: fila.get(k) for k in ("nroSuministro", "estado", "fechaEjecucion", "actividad1Realizada", "actividad2Realizada")} if fila else None)
                capturar_paso(app, "suministro_ejecutado", paso_excel=12)
                verificar(bool(fila) and str(fila.get("estado", "")).upper().startswith("E"), f"El suministro queda ejecutado (estado {fila.get('estado') if fila else None})")
            cerrar_verificaciones()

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
