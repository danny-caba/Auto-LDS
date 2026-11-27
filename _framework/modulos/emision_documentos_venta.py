"""
Modulo: Emision Documentos Venta (Emidoc) - Administrativo > Libro De Ventas > Ventas Manuales
Descubierto/validado en vivo en MS024748 (26/11/2026) con DCABA_DW (rol EMI.DIGITACION). Pantalla CLASICA
(jQuery/bootbox, NO Angular): popup con iframe #aplicacion; mismo menu que IP016511/IP016521.

Ruta de menu: Aplicaciones > Administrativo > Libro De Ventas > Ventas Manuales > Emisión Documentos Venta.

FICHA TECNICA:
- Pantalla principal: filtros (#libro, #nrodocini, #nrodocfin, #nroident...), botones Filtrar / Limpiar / Agregar Nuevo / Salir.
- Agregar Nuevo: radio Facturacion Electronica (#rdoElectronicaDetalle, ya marcado) o Manual (#rdoManualDetalle);
  #ddlTipoDocumentosDetalle (B/C/D/F); #txtLibroDetalle (Libro; fill + Tab genera la serie en #txtSerieDetalle, ej. 121 -> F121).
  El Numero (#txtNumeroDetalle) NO se escribe: lo asigna el sistema al grabar (con FE).
- Pestanas #tabDatosCliente / #tabDetalleVenta / #tabOtrasOpciones.
- Datos Cliente: #txtNroIdentDetalle (RUC; fill + Tab autocompleta #txtNombreClienteDetalle), #ddlCenresDetalle (CR, select
  OCULTO por widget: setear con evaluate + evento change; el manual uso 2111), #ddlOpeComercialDetalle (default ZV06).
- Detalle de Venta: #btnInsertarDetalle ABRE un panel inline (no modal); ahi #txtProductoInsertarDetalle (fill + Tab trae la
  descripcion; 1102 = CARGO FIJO AT1), #txtPrecioInsertarDetalle (default 1.00), #txtCantidadInsertarDetalle; se CONFIRMA con
  #btnRegistrarDetalle ("Registrar"). La fila queda en la grilla y #txtNroItemsDetalle pasa a 1. #txtGlosaGenerica = glosa (textarea).
- Barra: #btnRegistrar (Grabar, ESCRIBE: crea comprobante real en SAP/Bizlinks), #btnLimpiarDocumento, #btnCancelar1 (Volver).
- Tras Grabar OK: toast "Emisión de Documentos / El comprobante se creó con éxito."; Estado OFICIALIZADO, Numero y Correlativo
  asignados, Origen EMIDOC.
"""

RUTA_MENU_EMISION = ["Administrativo", "Libro De Ventas", "Ventas Manuales", "Emisión Documentos Venta"]


def abrir_emision_documentos(page, paso_excel=None):
    """Abre Emision Documentos Venta y devuelve (app, frame)."""
    return abrir_aplicacion(page, RUTA_MENU_EMISION, "#libro", paso_excel=paso_excel)


def _norm(s):
    s = (s or "").lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s)


def _activar_pestana(app, frame, tab_id):
    frame.locator(f"#{tab_id}").click()
    app.wait_for_timeout(700)


def preparar_venta(app, frame, libro="121", ruc="20100128056", producto="1102", precio="100", glosa=None, cr="2111",
                   pasos=None):
    """Llena el formulario de una venta (Factura, FE) SIN grabar. `glosa=None` o '' deja la glosa vacia.
    `pasos` = {'form': n, 'cliente': n, 'detalle': n, 'glosa': n} numeros de paso del Excel para las capturas."""
    pasos = pasos or {}
    frame.locator("a, button").filter(has_text=re.compile(r"Agregar Nuevo", re.I)).first.click()
    frame.locator("#txtLibroDetalle").wait_for(state="visible", timeout=20000)
    app.wait_for_timeout(1500)
    frame.locator("#ddlTipoDocumentosDetalle").select_option("F")
    frame.locator("#txtLibroDetalle").click()
    frame.locator("#txtLibroDetalle").fill(libro)
    frame.locator("#txtLibroDetalle").press("Tab")
    app.wait_for_timeout(2500)
    assert frame.locator("#txtSerieDetalle").input_value() == f"F{libro}", \
        f"La serie deberia ser F{libro} y es {frame.locator('#txtSerieDetalle').input_value()!r}"
    capturar_paso(app, "tipo_factura_libro_serie", paso_excel=pasos.get("form"))
    # Cliente
    frame.locator("#txtNroIdentDetalle").fill(ruc)
    frame.locator("#txtNroIdentDetalle").press("Tab")
    for _ in range(20):
        if frame.locator("#txtNombreClienteDetalle").input_value().strip():
            break
        app.wait_for_timeout(500)
    nombre = frame.locator("#txtNombreClienteDetalle").input_value().strip()
    assert nombre, f"El RUC {ruc} no autocompleto el nombre del cliente"
    if cr and frame.locator(f"#ddlCenresDetalle option[value='{cr}']").count():
        frame.locator("#ddlCenresDetalle").evaluate(
            "(e, v) => { e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }", cr)
        app.wait_for_timeout(500)
    print(f"  Cliente: {nombre} | CR: {frame.locator('#ddlCenresDetalle').input_value()}")
    capturar_paso(app, "datos_cliente", paso_excel=pasos.get("cliente"))
    # Detalle
    _activar_pestana(app, frame, "tabDetalleVenta")
    frame.locator("#btnInsertarDetalle").click(force=True)
    app.wait_for_timeout(1500)
    frame.locator("#txtProductoInsertarDetalle").fill(producto)
    frame.locator("#txtProductoInsertarDetalle").press("Tab")
    for _ in range(20):
        if frame.locator("#txtProductoDescripcionInsertarDetalle").input_value().strip():
            break
        app.wait_for_timeout(500)
    desc = frame.locator("#txtProductoDescripcionInsertarDetalle").input_value().strip()
    assert desc, f"El producto {producto} no trajo descripcion"
    frame.locator("#txtPrecioInsertarDetalle").fill(precio)
    frame.locator("#txtPrecioInsertarDetalle").press("Tab")
    app.wait_for_timeout(800)
    capturar_paso(app, "producto_en_panel_insertar_detalle", paso_excel=pasos.get("detalle"))
    frame.locator("#btnRegistrarDetalle").click(force=True)
    app.wait_for_timeout(2500)
    assert frame.locator("#txtNroItemsDetalle").input_value().strip() == "1", "El detalle no quedo registrado (items != 1)"
    print(f"  Detalle insertado: {producto} {desc} precio {precio}")
    # Glosa
    glosa_ctl = frame.locator("#txtGlosaGenerica")
    glosa_ctl.fill(glosa or "")
    capturar_paso(app, "glosa_con_texto" if glosa else "glosa_vacia", paso_excel=pasos.get("glosa"))
    return {"cliente": nombre, "producto_desc": desc}


def grabar_y_leer_resultado(app, frame, paso_excel=None, espera_s=120):
    """Clic en Grabar y espera el resultado. Devuelve dict con exito, mensaje, estado, numero, correlativo.
    Si aparece un mensaje de error, exito=False con el texto real (no se oculta)."""
    capturar_paso(app, "antes_de_grabar", paso_excel=paso_excel)
    frame.locator("#btnRegistrar").click()
    mensaje = ""
    exito = False
    fin = time.time() + espera_s
    while time.time() < fin:
        app.wait_for_timeout(1000)
        textos = []
        for ctx in (app, frame):
            try:
                textos.append(ctx.locator(".toast, #toast-container, .bootbox, .modal.show, .modal.in, .alert").all_inner_texts())
            except Exception:
                pass
        plano = _norm(" | ".join(t for lst in textos for t in lst if t.strip()))
        if "se creo con exito" in plano:
            exito = True
            mensaje = plano
            break
        if any(k in plano for k in ("error", "no se pudo", "no valido", "invalido", "obligatorio", "debe ")):
            mensaje = plano
            break
    capturar_paso(app, "resultado_tras_grabar", paso_excel=paso_excel)
    app.wait_for_timeout(2500)
    res = {"exito": exito, "mensaje": mensaje}
    for clave, sel in (("estado", "#txtEstadoDetalle"), ("numero", "#txtNumeroDetalle"), ("correlativo", "#txtCorrelativoDetalle"),
                       ("origen", "#txtOrigenDetalle"), ("serie", "#txtSerieDetalle")):
        try:
            res[clave] = frame.locator(sel).input_value().strip()
        except Exception:
            res[clave] = ""
    print(f"  Resultado Grabar: {res}")
    return res
