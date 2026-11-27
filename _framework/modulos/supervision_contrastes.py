"""
Supervision de Contrastes / Generacion de Folios de Supervision y
Calificacion de Contrastes (PR000349-SP16, RF-03, 11 casos).

Ruta de menu real: Aplicaciones > Comercial > Generacion De Folios De
Supervision Y Calificacion De Contrastes. POPUP (page.expect_popup()),
CON wrapper #aplicacion (confirmado en vivo 18/11/2026 - distinto de
RF-01/RF-02 que no lo tienen, usar
`app.locator('#aplicacion').content_frame if app.locator('#aplicacion').count() else app`
en vez de asumir un patron fijo).

Permiso: recurso SISTEC `MMSUPERV` (R/W, sin D/X). El listado de
permisos de tipo I del negocio NO trae filas para este recurso - no
hay dato de quien YA lo tiene en Pruebas (aclarado en el EF). DCABA_DW
confirmado con acceso OK (18/11/2026).

Campos reales (exploracion en vivo 18/11/2026):
- select#accion: '(Ninguna)' / 'Finalizar selección' / 'Finalizar
  supervisión'
- select#anno: **SOLO 2003-2018** (confirmado, incluso tras forzar
  scroll - no es paginacion/virtual-scroll, es el limite real del
  catalogo en Pruebas). Para CUALQUIER caso de este RF, usar un año
  <=2018, NUNCA el año actual.
- select#semestre: '1' / '2'
- select#folio: **CORRECCION 19/11/2026** - la conclusion anterior
  ("siempre trae solo (Ninguno)/[Nuevo] folio, no existe ningun folio
  real") era INCORRECTA, resultado de probar unicamente con 2018-II
  (año/semestre sin datos). Verificado via BD directa
  (`mm_folio_sup`, base `dbtecnica`, no `clientes`) + re-exploracion en
  vivo: SI existen folios reales -
  **2005/S2: folio 1 (35 medidores, estado 'A') y folio 2 (25
  medidores, estado 'A')**; 2004/S2: folios 1-6 (estado 'S'). El combo
  los muestra correctamente al elegir ese año/semestre exacto (4
  opciones para 2005-S2: Ninguno/1/2/[Nuevo] folio). NINGUN folio con
  año>=2019 ni año=2026 (consistente con el limite real 2003-2018 del
  catalogo `select#anno`).
  **Implicancia para el plan de casos**: CP035+ (que necesitan un
  folio YA EXISTENTE) pueden usar directamente **folio 1 de 2005/S2**
  (estado 'A', 35 medidores) SIN necesidad de crear nada - evita el
  riesgo de alta+reversa para esos casos. CP034 (que prueba
  especificamente la CREACION de un folio nuevo) sigue necesitando
  generar uno - usar año=2018 (el maximo permitido por el combo,
  confirmado SIN folios existentes en BD) en vez del "2026" literal de
  la matriz, documentado como sustitucion explicita (mismo criterio
  que CP047 sector 21 vs 31 en PR000349-SP10).
- input#estadoFolio, input#supervision, input#fecInicialFolio,
  input#fecFinalFolio, input#responsable, input#cantMedidores,
  input#saldoTotal/saldoSeleccion/saldoSaldo (resumen, solo lectura
  probablemente)
- input#fechaDesde/fechaHasta (type=date), input#horaDesde/horaHasta
  (type=time), input#zonaDesde/zonaHasta, input#antiguedad
  (filtros de medidores a incluir)
- input#dia1..dia7 (checkboxes, dias de la semana)
- input#soloSeleccionados, input#fueraNorma (checkboxes)
- select#tipoContraste, select#fase, select#rangoFecha, select#rangoHora,
  select#semana, select#mes, select#rucContrastadora
- Botones: Ayuda, Leer (x2 - uno para folio/supervision, otro
  probablemente para la grilla de medidores contrastados - CONFIRMAR
  cual es cual al escribir el primer caso), Siguientes, Marcar Todos,
  Grabar, A Excel, Limpiar.

**DEFECTO REAL confirmado 19/11/2026 - combo #anno capado,
desincronizado del catalogo real**: `select#anno` (en realidad un
`nz-select` 100% Angular, SIN `<select>` nativo detras - verificado
por DOM, 0 selects nativos en toda la pantalla) solo expone
2003-2018 (confirmado por innerText COMPLETO del dropdown, no
artefacto de scroll/virtual-scroll). Pero `mm_semestre` (BD
`dbtecnica`) tiene semestres configurados hasta **2027-S1**, incluido
2026-S2 que la matriz pide como dato de entrada para CP034/035/036 -
el combo de esta pantalla no se actualizo para esos años. Reportable
aparte como hallazgo de desarrollo. Mientras tanto, TODOS los casos de
este RF que necesiten "el año actual" usan años sustitutos dentro de
2003-2018, documentados explicitamente por caso.

**CP034 CONFIRMADO 19/11/2026** (año/semestre sustituto **2018/S2**,
sin folio previo - verificado por BD antes de correr): usar
`crear_folio_nuevo()` (ver abajo). Ficha real usada como responsable:
**100037** (CARLOS MICHEL ALARCON HURTADO, vigente/'AC' en
`cp_trabajador` de empresa 7 - la ficha '5677' que aparecia en folios
historicos de 2004/2005 NO es un formato de ficha valido para
`cp_trabajador`, que usa codigos de 6 digitos). Fechas usadas:
2018-07-16/2018-07-21 (semana 29 real de 2018-S2, ver
`mm_semana`). Mensaje confirmado: **"Se ha generado la supervisión
N° 1."** (el folio generado SIEMPRE necesita reversa por BD despues
de cada corrida real, ver docstring de `crear_folio_nuevo()`).

**CP035/CP036 CONFIRMADOS 19/11/2026** (ambos con año/semestre
sustituto **2018/S2**, el MISMO folio 1 y la MISMA semana 29 que
CP034 - ver `leer_medidores_contrastados()` abajo para el flujo
completo). A diferencia del plan original, NO se reutilizo el folio
2005/S2: la precondicion Tipo B de CP035/036 (INSERT de 12 medidores
reales en `mm_base_contraste`, atados a semestre+semana+folio)
necesita que el folio y los medidores sean del MISMO año/semestre, asi
que se rederivo TODO el precondicion para 2018-S2/semana29 (12
clientes reales de `mm_base_semestral`, todos tipo_contraste='P'/
fase='T' para que la lectura de "Contraste"/"Fase" del formulario
cuente limpio) en vez de 2026-S2 (ver reversa completa en el body de
cada caso). CP035: grilla OK, `#saldoSeleccion` queda en '12'. CP036
(2 escenarios en 1 caso): sin folio -> "No ha elegido el folio
correspondiente a la supervición"; con folio pero sin rango de
fechas -> "Debe indicar el rango de fechas de contraste de medidores.
Debe indicar la fecha de contraste del Medidor".

**GOTCHA de timing**: CP036 (2 llamadas completas a
`leer_medidores_contrastados()` en la misma corrida) necesita MAS de
180s bajo slowmo=2500ms - usar `--timeout 300` en `run_all.py` para
este caso especifico, si no se corta a medio terminar y run_all.py lo
marca TIMEOUT en vez de dejarlo completar (NO es un cuelgue real,
solo necesita mas margen).

**Plan para CP037+ (si necesitan folio EXISTENTE sin probar su
creacion)**: evaluar entre reusar el folio real **2005/S2, folio 1**
(35 medidores, estado 'A', sin alta/reversa) o rederivar un
año/semestre sustituto con precondicion Tipo B propia como CP035/036,
segun que necesite cada caso puntual. Revisar con cuidado cual de los
2 botones "Leer" corresponde a cada seccion del formulario antes de
escribir cada cuerpo nuevo (dump generico de la exploracion no
distingue botones repetidos por posicion).

**CP040/CP041 CONFIRMADOS EN VIVO 19/11/2026 SIN precondicion Tipo B**
(solo lectura, data REAL): folio real 1 de 2005-S2 (estado 'A'),
semana 29, contraste 'P= PROGRAMADO', fase 'M= MONOFASICO',
2005-07-11..2005-07-16, 07:00-19:00 -> 1392 medidores reales (estado
'N' en mm_base_contraste, sin sup_folio). Grilla carga en bloques de
1000: Leer -> 1000, 'Siguientes' -> 1392 y el boton queda
DESHABILITADO (NO aparece un mensaje explicito de "no hay mas datos"
- la matriz dice "el sistema lo informa"; lo que informa es el boton
deshabilitado + MF = Total Registros). 'A Excel' -> descarga
BaseSemanal.xlsx (1392 filas + encabezado, 16 columnas, xlsx valido)
y Ventana "La exportación de la base semanal fue descargada
(BaseSemanal.xlsx)."
"""
import re
import zipfile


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
