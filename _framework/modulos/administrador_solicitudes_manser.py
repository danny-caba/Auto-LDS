"""
Modulo: Administrador de Solicitudes (MVC clasica) - Mantenimiento de Servicio (MANSER)
Descubierto/validado en vivo en MS024999 (20/11/2026).

OJO: NO confundir con adsoltra.py (Administrador De Solicitudes De Trabajo, Angular, solo EXTRAC/SEGEN,
sin MANSER). Esta es otra aplicacion, de menu distinto:
    Aplicaciones > Comercial > Incorporacion Y Modificacion De Clientes > Gestion De Datos De Clientes
    > Administrador De Solicitudes          (abre POPUP con iframe #aplicacion)
Titulo interno: "Administrador de Solicitudes de Trabajo" (igual que la Angular).

FICHA TECNICA (confirmada con DCABA_DW / rol DACD, que tiene MANSER.0000 en `funcion`):
- Menu interno: Busqueda de Ordenes | Nueva Orden | Listado de Ordenes | Anulacion Masiva de Ordenes |
  Descarga Masiva de Documentos | Reportes | Exportar Excel | Salir.
- "Busqueda de Ordenes" abre el modal "Busqueda - Todas las ordenes": #cmbEstadoOrdendes, #numeroOrden,
  #cmbTipoOrdendes (.: Todos :. / EXTRAC / MANSER / SEGEN), #numeroCliente, #cmbTema, #txtrolCreador,
  #txtrolActual, fechas, boton #btnBuscar. Encuentra ordenes MANSER por numero SIN filtrar por rol de sesion.
- Fila de resultado: acciones por `title`: 'Ver Orden' (onclick mostrarVistaConsultaManser(orden,cliente)),
  'Ver Historial', 'Reasignar Orden'.
- 'Ver Orden' abre en la MISMA pagina "Mantenimiento de Servicio - Orden : N" con botones #btnImprimir,
  #btnLeerManser, #btnEnviar (Devolver), #btnFinalizar, #btnAnular, #btnCerrar, #btnViajeIndebido,
  #btnListarArchivosFin/#btnListarArchivosDev, #btnDetalleManser. GOTCHA: esos IDs estan DUPLICADOS (hay
  una copia oculta): usar la visible (`_visible(frame, "#btnFinalizar")`), nunca el locator a secas.
- Estado de la orden vs botones: FI / AN -> Finalizar, Devolver y Anular deshabilitados; DV -> Finalizar
  deshabilitado (Devolver/Anular habilitados); RQ -> Finalizar, Devolver, Anular habilitados.
- Roles: rol_actual de la orden MANSER.<sucursal> (1000, 3200, 5200...); la cuenta necesita MANSER.0000.
- Backend: acl_orden (tipo_orden='MANSER', estado RQ/FI/DV/AN), mm_carga_finaliza (pendientes de
  finalizacion; prog_finaliza='WEB', estado '0' pendiente), agenda1 (estado de agenda por sector/fecha_proceso),
  sp_simula_ord.estado_lectura (estado de lectura del periodo: A, CA, CR1, CF, R1N...), cliente.estado_facturacion.
- No ejecutado todavia dentro de un CPxxx (solo exploracion): al escribir los casos, validar los helpers.
"""
import re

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
