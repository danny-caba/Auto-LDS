"""
Modulo: Atencion Integral MAC abierta desde el simulador "Genesys Demo Ivr" (Web LDS)
Proyecto donde se confirmo: MS024706-SP4 (RF-01 motivo de la llamada, RF-02 plantilla de Denuncia).
Exploracion en vivo 04/12/2026 con DCABA_DW (MS024706-SP4/_exploracion exp01..exp07).

NAVEGACION: Aplicaciones > Comercial > "Genesys Demo Ivr" (popup con iframe #aplicacion, host tk0s-web
 .../mac/genesysdemoivr). Formulario: #opcionIvr (values "(OP.2)" Consultas, "(OP.1)" Atenciones tecnicas,
 "(OP.1-2)" Alumbrado publico, "(OP.4)" Proyectos, "" sin opcion; NO hay opcion para Denuncia: se llega con
 clic en la pestana), #tipoOrigen (SUMINISTRO/SST), #suministro, #celular (obligatorio), boton "Ir".
 "Ir" abre OTRA pagina (tk0s-web .../mac/atenintegral/web/?tokenId=..&celular=..); el popup del IVR queda
 abierto y se puede volver a invocar (cada "Ir" abre una vista nueva). La vista vive en un frame cuya url
 contiene 'atenintegral'.

VISTA UNICA: pestanas button.clasificacion__tab (activa: .clasificacion__tab--activa) Consultas,
 Atenciones tecnicas, Alumbrado publico, Denuncia, Proyectos. Motivo: selects nativos #motivo-clasificacion
 (encabezado "Seleccione la clasificacion" + 12 del catalogo), #motivo-tipo, #motivo-subtipo, textarea
 #motivo-descripcion (tope 500), checkboxes #motivo-reiterativo / #motivo-critico. Poste: #motivo-poste y
 #motivo-poste-elemento (Exacto*/Referencia), visibles solo con T + AP + subtipo que requiere poste
 (en Pruebas: subtipos 1..12 de AP lo requieren, el 13 (value 530) no; el 12 (value 135) marca Caso critico).
 Al salir del poste: ObtenerInformacionPoste (204 = no existe -> "El poste no existe en el sistema, por
 favor verifiquelo." y campo vacio) y VerificarBloqueoDePoste (api/mac-atencion) -> dialogo "Bloqueo del
 poste" con botones Si/No. Speech: #speech-celular, #speech-nombre, etc. Buscador de cliente:
 #buscador-termino + boton "Buscar". "Relacion de contactos": button.lds-btn--outline (hay otro icono con
 el mismo nombre accesible) -> app-relacion-contactos-modal (cerrar con su "Cancelar").
 Los dialogos son div.overlay propios (no cdk-overlay): un overlay abierto intercepta los clics.

PLANTILLA (solo pestana Denuncia, boton "Plantilla" habilitado con clasificacion+tipo+subtipo): titulo
 #titulo-plantilla-denuncia; A) readonly #plantilla-suministro/cliente/direccion/distrito/referencias/
 telefono/celular; B) #plantilla-actividad(50) #plantilla-monto (formatea al salir: "S/ 1,500.50")
 #plantilla-fecha (datetime-local, max = ahora) #plantilla-hecho(500, contador #plantilla-hecho-contador
 "N de 500 caracteres") #plantilla-personal(50) #plantilla-empresa(60) #plantilla-testigos(100, contador)
 radios #plantilla-evidencia-si/no; C) div #plantilla-vista-previa (texto). Botones Copiar (toast
 "Cuerpo de la denuncia copiado al portapapeles."), Cancelar, Guardar. Copiar usa navigator.clipboard:
 el contexto debe tener permissions=["clipboard-read","clipboard-write"].

DATOS (BD Pruebas 04/12/2026): A-01 4000462 (2 contactos visibles, sin telefono fijo), A-03 100014,
 S-01 3926791, N-01 011000002 (el 011000001 de la matriz no existe en Pruebas), N-02 1234567,
 N-03 191004223 (bloqueo vigente hasta 2030). Ningun helper escribe en BD (no se pulsa "Registrar llamada").
"""
import re
import time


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
        "critico": f.locator("#motivo-critico").is_checked(),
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
    for sel in ("#motivo-reiterativo", "#motivo-critico"):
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
