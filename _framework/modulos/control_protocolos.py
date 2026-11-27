"""
Modulo: Control de Protocolos de Calidad (MS024725) - Control De Protocolos / Registro De Protocolos
Descubierto/validado en vivo en MS024725 (24/11/2026) con DCABA_DW.

Rutas de menu (ambas abren POPUP con iframe #aplicacion, app Angular MPT.Protocolos servida desde
tk0s-web.luzdelsur.com.pe/tecnico/spo/proytran/protocolos/web):
    Aplicaciones > Tecnico > Proyectos Y Obras > Proyectos De Transmisión > Control De Protocolos
    Aplicaciones > Tecnico > Proyectos Y Obras > Proyectos De Transmisión > Registro De Protocolos

GOTCHA DE CARGA (intermitente, confirmado 24/11/2026): a veces el iframe NO carga y queda en 'chrome-error'
(401 en Formato/Obtener*, ObtenerOpciones bloqueado por ORB y un intento de framing de dldsweb bloqueado por CSP).
Reabrir la pantalla (cerrar el popup y volver a clickear) suele cargar bien. Por eso abrir_protocolos() reintenta
y espera hasta 30 s a que aparezca la raiz Angular Y un <select> dentro del iframe.

FICHA TECNICA - Control De Protocolos (raiz app-principal):
- Filtros: #filterDepartamento (Seleccione/DICLT/DICSET, OBLIGATORIO), #filterCodigoSap, #filterPc, #filterHes,
  #filterContratista (Todos/Montajes e Ingeniería Arce/Tecsur), #filterActividad, #filterProtocolo (ambos dependen
  del departamento), Estado (boton/dropdown SIN id, no es <select>), #filterFechaOperador (=,<,>,<=,>=,Entre) +
  #filterFechaRealizado (type=date, nace deshabilitado hasta elegir operador).
- Botones: Leer, Registrar, Descargar ZIP, Exportar Excel, Aprobar, Observar, Anular, Limpiar. Descargar ZIP, Aprobar,
  Observar y Anular nacen DESHABILITADOS hasta marcar una fila (#selectAll marca todas).
- Grilla: encabezado 'Resultado (N documentos)'. Sin Leer muestra 'Seleccione los filtros deseados y haga clic en Leer'.
  Columnas DICLT: Codigo de Documento, PC, VAL/HES, CODIGO SAP, CONTRATISTA, ACTIVIDAD, NOMBRE DEL PROTOCOLO, TRAMO,
  PROGRESIVA INICIAL, PROGRESIVA FINAL, ESTRUCTURA, METRADO EJECUTADO, UNIDAD, FECHA REALIZADA, HIPERVINCULO,
  FORMATO DEL PROTOCOLO, CORRELATIVO, FECHA DE APROBACION EN SISTEMA, ESTADO, COMENTARIOS Y/O OBSERVACIONES,
  COMENTARIOS DE CONTRATISTA. DICSET cambia TRAMO/PROGRESIVAS por ELEMENTO.
- Catalogos: DICLT = Excavación y movimiento de tierras (DICLT-FR-OC-007), Instalación de tuberías HDPE (-018),
  Vaciado de concreto en cámaras (-019). DICSET = Encofrado de estructuras (DICSET-FR-OC-008), Excavación en
  subestación (-009), Vaciado de concreto en subestación (-010).
- Estados vistos en datos reales: Registrado, Anulado, Aprobado Por Monitor De Calidad, Aprobado Por Supervisor.

FICHA TECNICA - Registro De Protocolos (raiz app-registro-protocolos, subcomponentes app-informacion-general,
app-codigo-sap, app-evidencias-documento):
- #reg_departamento (DICLT/DICSET), #reg_proyecto (Proyecto Cañete=CAC25, Proyecto Chasqui=CHAQUISTEMC),
  #reg_tipo_documento (Protocolo de Calidad), #reg_contratista (value = RUC: Arce 20550259321, Tecsur 20206018411),
  #ig_4 (Actividad, aparece al elegir Departamento), #reg_protocolo (depende de Actividad), #ig_1/#ig_2/#ig_3
  (PC / VAL/HES / CODIGO SAP), #ig_8..#ig_11 (estructura/metrado/unidad/fecha realizada), #reg_comentarios_contratista.
- Botones: Nuevo Registro, Cancelar, Guardar en Servidor (ESCRIBE). Los helpers de este modulo NUNCA guardan.
- DICLT agrega TRAMO/PROGRESIVA INICIAL/PROGRESIVA FINAL; DICSET agrega ELEMENTO.

SEGURIDAD: Documento/ObtenerPermisos confirma que DCABA_DW tiene DIGPRO, CONPRO, SUPEXTPRO y SUPOBRPRO para los 2 contratistas.
Los casos que aprueban/observan/anulan/guardan consumen datos reales y dejan PDF inmutable en Laserfiche: no automatizar sin OK.
"""
import re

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
