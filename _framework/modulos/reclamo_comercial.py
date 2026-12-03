"""
Modulo: Reclamo Comercial (Consulta de Clientes / MAC) - Web LDS
Proyecto donde se confirmo: MS024972-SP3 (RF-1, 27 casos). Exploracion en vivo 30/11/2026, cuenta DCABA_DW.

DOS PUNTOS DE ACCESO (ambos validados en vivo):
 A) "Ultimas Llamadas" (Angular, mac.registroatencion.web). Ruta:
    Comercial > Atencion Integral Al Cliente > Atenciones A Clientes > Consulta De Atenciones Comerciales
    (el ultimo click abre DOS popups: usar el titulado "Atenciones A Clientes"). Buscar el suministro en
    #txtNumeroCodigoSumSST + Enter; expandir "Inf. Tecnica" (sidebar azul) y clickear por JS el icono
    img[title="Ver últimas llamadas"] (esta oculto, el click normal falla). Abre OTRO popup titulado
    "Últimas Llamadas" (host tk0s-web). Hay que poner Meses=TODAS y Filtrar. Columna "Acciones" con boton
    "Ver Reclamo": deshabilitado + tooltip "El código de llamada no corresponde a un Reclamo Comercial vigente",
    habilitado + tooltip "Ver el detalle del Reclamo Comercial". Al presionarlo abre un modal "Reclamo Comercial"
    con un iframe (host dldsweb .../ConsClie/ReclamosComerciales/?codigoLlamada=...). El detalle TARDA ~25 s.
    OJO: RE006912-WEB-2026 sale HABILITADO aunque su codigo no contiene "REC" ni "RCL" (RN-01 del EF dice otra cosa).
 B) "Atencion Integral" (Comercial > Atencion Integral Al Cliente > Consulta De Clientes > Atencion Integral).
    OJO: el primer input visible es el buscador de menu (#menuSearch); el suministro va en #cliente + Enter.
    Item del sidebar li#lnkReclamosComerciales (hay 2 con el mismo id: menu normal y responsive; usar el visible).
    Resuelve solo: 1 reclamo -> detalle directo; >1 -> listado (#rcPanelListado, filas .rcFilaListado con boton
    "Ver detalle"); 0 -> mensaje en #rcSinReclamos. La pantalla se carga DENTRO del mismo iframe #aplicacion.
    NO existe boton "Volver al listado" en el DOM del detalle (confirmado 30/11; RN-06/RNF-5 lo exigen).

DETALLE (ids estables, prefijo rc): encabezado #rcCodigo/#rcInstanciaEncabezado/#rcEstadoEncabezado; cliente
 #rcCliNumero/#rcCliSucursal/#rcCliRuta/#rcCliNombre/#rcCliTelefono/#rcCliEmail/#rcCliDireccion; pestanas
 button[data-tab=cliente|detalle]; sub-pestanas button[data-subtab=primera|reconsideracion|apelacion|citaciones|audiencias];
 paneles #rcPrimeraInstancia/#rcReconsideracion/#rcApelacion (inputs), grillas tbody#rcCuerpoCitaciones,
 #rcCuerpoAudiencias, #rcCuerpoTiposReclamo, #rcCuerpoSeguimiento y listas ul#rcPetitorio/#rcFundamento/
 #rcMediosProbatorios; loader #cargar-modal; menu contextual ul#rcMenuContextual li[data-accion=
 copiar|correo|excel|imprimir|previsualizar] (clic derecho sobre la grilla).
 Semaforo = dos <span class="pastilla X"> por fila de Tipos de Reclamo (X='n' para plazo superado).

Menu contextual (30/11): copiar -> navigator.clipboard.writeText(TSV con encabezados); excel -> descarga
 ReclamoComercial_<grilla>.xls; imprimir y previsualizar -> window.open('', '_blank') (popup about:blank); correo ->
 el iframe navega a chrome-error "Este contenido está bloqueado" (Outlook/mailto bloqueado por Edge): rompe la pantalla.
Hallazgos de datos: Citaciones muestra fecha invalida "31/12/0" en la 2da cita y Tipo Cita "UNICA" (sin tilde) incluso
 para primera instancia (RN-12 dice UNICA solo para Reconsideracion). Datos en BD: citaciones/audiencias estan en
 dbtecnica (csc_rol_audiencia, csc_ses_conciliaci).
"""
import re
import time


# ----------------------------------------------------------------------------------------------- navegacion
RUTA_ATENCIONES = ["Comercial", "Atención Integral Al Cliente", "Atenciones A Clientes", "Consulta De Atenciones Comerciales"]
RUTA_ATENCION_INTEGRAL = ["Comercial", "Atención Integral Al Cliente", "Consulta De Clientes", "Atención Integral"]
TOOLTIP_DESHABILITADO = "El código de llamada no corresponde a un Reclamo Comercial vigente"
MSG_SIN_ACCESO = "Usted no tiene acceso"
MSG_SIN_RECLAMOS = "Este cliente no tiene reclamos comerciales registrados."


def login_como(page, usuario, password, url="https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"):
    """Login minimo con una cuenta distinta a la del CPxxx.py (para comparar con/sin permiso)."""
    page.goto(url)
    page.wait_for_function("document.querySelector('#servidor')?.value", timeout=15000)
    page.wait_for_function("document.querySelector('#Dominios')?.options?.length > 0", timeout=15000)
    page.get_by_role("textbox", name="Usuario").fill(usuario)
    page.get_by_role("textbox", name="Usuario").press("Tab")
    page.get_by_role("textbox", name="Contraseña").fill(password)
    page.wait_for_timeout(1000)
    page.get_by_role("button", name="Ingresar ").click()
    page.wait_for_load_state("networkidle")


def _abrir_por_menu(page, ruta, titulo_esperado, timeout_s=25):
    antes = set(page.context.pages)
    # GOTCHA (30/11): los niveles del menu son toggles y algunas etiquetas se repiten en distintos niveles (p.ej. "Atenciones A
    # Clientes" aparece tambien como item plano bajo Comercial), asi que NO se puede deducir el estado del arbol por visibilidad.
    # Se recarga el portal (la sesion sigue activa, devuelve el menu plegado) y se recorre siempre la ruta completa en orden.
    page.goto("https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(700)
    for texto in ruta:
        _click_visible(page, texto)
        page.wait_for_timeout(600)
    plazo = time.monotonic() + timeout_s
    while time.monotonic() < plazo:
        for pg in [p for p in page.context.pages if p not in antes]:
            try:
                pg.wait_for_load_state("domcontentloaded", timeout=2000)
                if pg.title() == titulo_esperado:
                    return pg
            except Exception:
                pass
        page.wait_for_timeout(300)
    raise RuntimeError(f"No aparecio el popup {titulo_esperado!r}")


def abrir_ultimas_llamadas(page, suministro, paso_excel=None):
    """Ruta A completa hasta el listado de Ultimas Llamadas (Meses=TODAS, ya filtrado). Devuelve (atenciones, ult)."""
    atenciones = _abrir_por_menu(page, RUTA_ATENCIONES, "Atenciones A Clientes")
    atenciones.wait_for_load_state("networkidle")
    fr = atenciones.frame_locator("#aplicacion")
    campo = fr.locator("#txtNumeroCodigoSumSST")
    campo.wait_for(timeout=30000)
    # GOTCHA (30/11): si se busca antes de que el combo Origen tenga valor, aparece el dialogo "Atención: Por favor
    # seleccione el tipo de origen" (backdrop cdk que bloquea todo). Se acepta y se repite la busqueda.
    for _ in range(3):
        campo.fill(str(suministro))
        campo.press("Enter")
        atenciones.wait_for_timeout(5000)
        aviso = fr.locator(".cdk-overlay-container").get_by_role("button", name="Aceptar")
        if aviso.count() and aviso.first.is_visible():
            aviso.first.click()
            atenciones.wait_for_timeout(1500)
            continue
        break
    capturar_paso(atenciones, f"atenciones_a_clientes_suministro_{suministro}", paso_excel=paso_excel)
    fr.get_by_text("Inf. Técnica").first.click()
    atenciones.wait_for_timeout(1000)
    antes = set(page.context.pages)
    fr.locator("img[title='Ver últimas llamadas']").first.evaluate("e => e.click()")
    ult = None
    for _ in range(40):
        nuevas = [p for p in page.context.pages if p not in antes and p.title() == "Últimas Llamadas"]
        if nuevas:
            ult = nuevas[0]
            break
        page.wait_for_timeout(500)
    if ult is None:
        raise RuntimeError("No se abrio el popup 'Últimas Llamadas'")
    ult.wait_for_load_state("domcontentloaded")
    ult.locator("select").first.wait_for(timeout=30000)
    ult.wait_for_timeout(2500)
    # GOTCHA (30/11): si el suministro no tiene llamadas RECIENTES, la carga inicial abre el dialogo "No se encontraron llamadas
    # recientes para el SUMINISTRO" (backdrop que bloquea Filtrar). Se acepta y luego se filtra con Meses=TODAS.
    aviso = ult.locator(".cdk-overlay-container").get_by_role("button", name="Aceptar")
    if aviso.count() and aviso.first.is_visible():
        aviso.first.click()
        ult.wait_for_timeout(1000)
    ult.locator("select").first.select_option(label="TODAS")
    ult.get_by_role("button", name="Filtrar").click()
    ult.locator("tbody tr").first.wait_for(timeout=30000)
    ult.wait_for_timeout(1500)
    return atenciones, ult


def filas_llamadas(ult):
    """Filas de Ultimas Llamadas: dict(codigo, clasificacion, habilitado, tooltip). Deduplicadas por posicion."""
    return ult.locator("tbody tr").evaluate_all(
        """rs => rs.map(r => { const c=[...r.querySelectorAll('td')].map(x=>x.innerText.trim());
            const b=[...r.querySelectorAll('button')].find(x=>/Ver Reclamo/i.test(x.innerText));
            return {codigo:c[2]||'', clasificacion:c[12]||'', habilitado:b?!b.disabled:null,
                    tooltip:b?(b.title||b.getAttribute('mattooltip')||b.getAttribute('ng-reflect-message')||''):null}; })""")


def abrir_ver_reclamo(ult, codigo, timeout_ms=90000):
    """Presiona 'Ver Reclamo' de la fila `codigo` y devuelve el FrameLocator del detalle (modal con iframe)."""
    fila = ult.locator("tbody tr").filter(has_text=codigo).first
    fila.get_by_role("button", name="Ver Reclamo").click()
    fl = ult.frame_locator("iframe[src*='ReclamosComerciales']")
    esperar_detalle(fl, timeout_ms)
    return fl


def abrir_atencion_integral(page, suministro, paso_excel=None):
    """Ruta B hasta cliente cargado en Atencion Integral. Devuelve (app, fl) con fl = frame_locator('#aplicacion')."""
    app = _abrir_por_menu(page, RUTA_ATENCION_INTEGRAL, "Atención Integral")
    app.wait_for_load_state("networkidle")
    fl = app.frame_locator("#aplicacion")
    fl.locator("#cliente").wait_for(timeout=30000)
    fl.locator("#cliente").fill(str(suministro))
    fl.locator("#cliente").press("Enter")
    for _ in range(40):
        try:
            if fl.locator("#nombreCliente").input_value().strip():
                break
        except Exception:
            pass
        app.wait_for_timeout(500)
    capturar_paso(app, f"atencion_integral_cliente_{suministro}", paso_excel=paso_excel)
    return app, fl


def presionar_item_reclamos(app, fl):
    """Click en el item 'Reclamos Comerciales' del sidebar de Atencion Integral (el visible)."""
    item = fl.locator("li#lnkReclamosComerciales:visible").first
    item.wait_for(timeout=15000)
    item.click()


def resolver_pantalla(fl, timeout_ms=90000):
    """Espera a que la pantalla de Reclamos Comerciales resuelva a 'detalle', 'listado' o 'sin_reclamos'."""
    plazo = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < plazo:
        try:
            if fl.locator("#rcSinReclamos").is_visible():
                return "sin_reclamos"
            if fl.locator("#rcPanelListado").is_visible() and fl.locator("#rcCuerpoListado .rcFilaListado").count() > 0:
                return "listado"
            if fl.locator("#rcDetalleReclamo").is_visible() and fl.locator("#rcCodigo").input_value().strip() not in ("", "-"):
                return "detalle"
        except Exception:
            pass
        time.sleep(0.5)
    raise AssertionError("La pantalla de Reclamos Comerciales no resolvio a detalle/listado/sin reclamos")


def esperar_detalle(fl, timeout_ms=90000):
    plazo = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < plazo:
        try:
            # '-' es el valor provisional del campo mientras se consulta (30/11): hay que esperar al codigo real.
            if fl.locator("#rcCodigo").input_value().strip() not in ("", "-"):
                time.sleep(1.5)
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise AssertionError("El detalle del reclamo no cargo (Codigo del Reclamo vacio)")


def abrir_detalle(page, suministro, codigo=None, paso_excel=None):
    """Ruta B + resolucion: deja abierto el detalle (de `codigo` si hay listado). Devuelve (app, fl)."""
    app, fl = abrir_atencion_integral(page, suministro, paso_excel=paso_excel)
    presionar_item_reclamos(app, fl)
    estado = resolver_pantalla(fl)
    if estado == "sin_reclamos":
        raise AssertionError(f"El suministro {suministro} no tiene reclamos comerciales")
    if estado == "listado":
        fila = fl.locator("#rcCuerpoListado .rcFilaListado")
        if codigo:
            fila = fila.filter(has_text=codigo)
            assert fila.count() > 0, f"El reclamo {codigo} no esta en el listado del suministro {suministro}"
        fila.first.locator("button").click()
        esperar_detalle(fl)
    if codigo:
        assert leer_encabezado(fl)[0] == codigo, f"Se abrio {leer_encabezado(fl)[0]!r}, se esperaba {codigo!r}"
    return app, fl


# ----------------------------------------------------------------------------------------------- lectura del detalle
def leer_encabezado(fl):
    return (fl.locator("#rcCodigo").input_value().strip(), fl.locator("#rcInstanciaEncabezado").input_value().strip(),
            fl.locator("#rcEstadoEncabezado").input_value().strip())


def leer_cliente(fl):
    campos = {"numero": "#rcCliNumero", "sucursal": "#rcCliSucursal", "ruta": "#rcCliRuta", "nombre": "#rcCliNombre",
              "telefono": "#rcCliTelefono", "email": "#rcCliEmail", "direccion": "#rcCliDireccion"}
    return {k: fl.locator(s).input_value().strip() for k, s in campos.items()}


def pestana(fl, nombre):
    fl.locator(f'button[data-tab="{nombre}"]').click()
    time.sleep(0.6)


def subpestana(fl, nombre):
    fl.locator(f'button[data-subtab="{nombre}"]').click()
    time.sleep(0.6)


def leer_panel_instancia(fl, panel):
    """Pares (etiqueta, valor) de los inputs de #rcPrimeraInstancia / #rcReconsideracion / #rcApelacion."""
    return fl.locator(panel).evaluate(
        """p => [...p.querySelectorAll('input')].map(i => {
            const l = i.closest('.campo') ? i.closest('.campo').querySelector('b') : null;
            return [l ? l.innerText.trim() : (i.id || ''), (i.value || '').trim()]; })""")


def filas_tbody(fl, tbody):
    """Celdas (texto) de cada fila de un tbody."""
    return fl.locator(f"{tbody} tr").evaluate_all(
        "rs => rs.map(r => [...r.querySelectorAll('td')].map(c => c.innerText.trim()))")


def textos_lista(fl, ul):
    return fl.locator(f"{ul} li").evaluate_all("ls => ls.map(l => l.innerText.trim())")


def semaforo(fl):
    """Por fila de Tipos de Reclamo: (clase_total, clase_estacion, cod_subtipo, nivel, meses)."""
    return fl.locator("#rcCuerpoTiposReclamo tr").evaluate_all(
        """rs => rs.map(r => { const p=[...r.querySelectorAll('span.pastilla')].map(s=>s.className.replace('pastilla','').trim());
            const c=[...r.querySelectorAll('td')].map(x=>x.innerText.trim());
            return [p[0]||'', p[1]||'', c[4]||'', c[6]||'', c[8]||'']; })""")


def lista_columnas(fl, tbody):
    return fl.locator(tbody).evaluate("tb => [...tb.closest('table').querySelectorAll('th')].map(h => h.innerText.trim())")


# ----------------------------------------------------------------------------------------------- menu contextual
GRILLAS = {
    "citaciones": ("#rcCuerpoCitaciones", "tr"),
    "audiencias": ("#rcCuerpoAudiencias", "tr"),
    "tipos": ("#rcCuerpoTiposReclamo", "tr"),
    "seguimiento": ("#rcCuerpoSeguimiento", "tr"),
    "petitorio": ("#rcPetitorio", "li"),
    "fundamento": ("#rcFundamento", "li"),
    "medios": ("#rcMediosProbatorios", "li"),
}


def mostrar_grilla(fl, nombre):
    """Lleva a la vista la sub-pestana que contiene la grilla (citaciones/audiencias viven en sub-pestanas)."""
    pestana(fl, "detalle")
    if nombre in ("citaciones", "audiencias"):
        subpestana(fl, nombre)


def instalar_espias(fl):
    """Espias JS dentro del frame del detalle: clipboard, execCommand, print y window.open (no cambian el comportamiento)."""
    fl.locator("body").evaluate(
        """() => { window.__esp = [];
            if (navigator.clipboard) { navigator.clipboard.writeText = t => { window.__esp.push('clip:' + String(t)); return Promise.resolve(); }; }
            window.print = () => { window.__esp.push('print'); };
            const wo = window.open; window.open = function () { window.__esp.push('open'); return wo.apply(window, arguments); };
        }""")


def leer_espias(fl):
    return fl.locator("body").evaluate("() => (window.__esp || []).splice(0)")


def clic_derecho_grilla(fl, nombre):
    """Clic derecho sobre la grilla y espera a que el menu contextual (#rcMenuContextual) este visible (reintenta 3 veces).
    Para las grillas de TEXTO (Petitorio/Fundamento/Medios) el menu solo muestra "Copiar": las otras 4 opciones se ocultan
    por JS (rcGrillaMenuCtxTexto); las 4 grillas de tabla muestran las 5 opciones."""
    sel, hijo = GRILLAS[nombre]
    objetivo = fl.locator(sel).locator(hijo)
    for _ in range(3):
        fl.locator(sel).scroll_into_view_if_needed()
        if objetivo.count():
            objetivo.first.click(button="right")
        else:  # grilla sin filas: clic derecho sobre el titulo del panel que escucha el evento
            fl.locator(sel).locator("xpath=ancestor::div[contains(@class,'rcGrillaMenuCtx')][1]").locator(".cab").first.click(button="right")
        time.sleep(0.5)
        if fl.locator("#rcMenuContextual").is_visible():
            return
        cerrar_menu_contextual(fl)
    raise AssertionError(f"El menu contextual no aparecio al hacer clic derecho sobre {nombre}")


def opciones_menu_visibles(fl):
    return fl.locator("#rcMenuContextual li").evaluate_all("ls => ls.filter(l => l.offsetParent).map(l => l.dataset.accion)")


def accion_contextual(fl, accion):
    """Ejecuta una opcion del menu contextual. En la grilla Seguimiento (parte baja de la pantalla) el <li> figura como visible
    para el DOM pero Playwright no puede hacerle clic (30/11, probable posicion fuera del area visible del iframe): si el clic
    normal falla en 6 s se dispara el click por JS, que ejecuta el mismo handler, y se deja constancia en el log."""
    li = fl.locator(f'#rcMenuContextual li[data-accion="{accion}"]')
    try:
        li.click(timeout=6000)
    except PWTimeoutError:
        caja = li.bounding_box()
        print(f"  (aviso) clic normal sobre '{accion}' no posible (bounding_box={caja}); se usa click por JS")
        li.evaluate("e => e.click()")


def cerrar_menu_contextual(fl):
    try:
        fl.locator("body").evaluate("() => { const m = document.querySelector('#rcMenuContextual'); if (m) m.style.display = 'none'; }")
    except Exception:
        pass


def sin_acentos(texto):
    import unicodedata
    return unicodedata.normalize("NFD", texto or "").encode("ascii", "ignore").decode().upper().strip()
