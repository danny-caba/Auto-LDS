"""RF-02: CP020, CP023, CP094, CP095. Ninguno debe grabar; si una grabacion se acepta, se deja de intentar y se
restaura con _bd_alta.py / _bd_med142942.py. CP020 requiere el CR temporal (_bd_cr_cnr.py). Autorizado 17/12/2026."""
from casos_calculo import PRE2 as _CALC
from casos_rf02b import PRE as _EXP

COMUN = r'''
def confirmacion(app, frame):
    """Si hay un dialogo de confirmacion, responde que NO y devuelve su texto."""
    b = frame.locator("[class*=ventana] button:visible").filter(has_text=re.compile(r"^\s*(No|Cancelar)\s*$")).last
    if frame.locator("app-aviso .av-ventana").count() or not b.count():
        return None
    t = " ".join(b.locator("xpath=ancestor::*[contains(@class,'ventana')][1]").inner_text().split())
    if not re.search("¿", t):
        return None
    b.click()
    app.wait_for_timeout(2000)
    return t
'''

CUERPOS = {}

CUERPOS["CP020"] = _CALC + r'''
def sino(app, frame):
    b = frame.locator("#cmdConfirmarCancelar:visible, [role=dialog] button:visible").filter(has_text=re.compile(r"^\s*(Aceptar|Sí|Si)\s*$")).first
    if not b.count():
        return None
    t = " ".join(b.locator("xpath=ancestor::*[contains(@class,'ventana') or @role='dialog'][1]").inner_text().split())
    b.click()
    app.wait_for_timeout(2500)
    return t

def otra(ruta, selector):
    page.reload()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2500)
    a, fr = abrir_aplicacion(page, ["Comercial", ruta], selector, timeout_pantalla=60000)
    fr.locator(selector).first.wait_for(timeout=30000)
    a.wait_for_timeout(4000)
    return a, fr

app, frame = abrir_calc()
leer2(app, frame, "1999", "78218")
calcular(app, frame)
cerrar_avisos(app, frame)
t = cancelar(app, frame, respuesta=None)
cap(app, frame, "calc_confirma", 1, "Cálculo sin grabar: Cancelar pide confirmación." if t else "NO CUMPLE: sin confirmación.", [("#cmdConfirmarCancelar", "confirmar", VERDE)] if t else [], bool(t), {"Confirmación": t})
if not t:
    falla("Cálculo sin grabar: Cancelar no pide confirmación")
else:
    frame.locator("#cmdConfirmarCancelar").click()
    app.wait_for_timeout(2500)
limpio = not frame.locator("#txtExpedienteNro").input_value()
if not limpio:
    falla("Cálculo: al aceptar no vuelve al estado inicial")
cap(app, frame, "calc_inicial", 1, "Al aceptar, la pantalla vuelve a su estado inicial.", [("#cmdLeer", "inicial", VERDE)], limpio)
t = cancelar(app, frame, respuesta=None)
if t:
    falla(f"Cálculo sin datos pide confirmación: {t}")
    sino(app, frame)
cap(app, frame, "calc_sin_datos", 2, "Sin datos: Cancelar no pide confirmación." if not t else "NO CUMPLE: pide confirmación sin datos.", [("#cmdCancelar", "clic", VERDE)], not t)

app, frame = otra("Mantenimiento De Artefactos", "#txtCodigo")
frame.locator("#txtCodigo").fill("024")
frame.locator("#cmdLeer").click()
expect(frame.locator("#txtDescripcion")).to_have_value("Refrigeradora", timeout=30000)
original = frame.locator("#txtPotencia").input_value()
frame.locator("#txtPotencia").fill("161")
frame.locator("#txtPotencia").press("Tab")
frame.locator("#cmdCancelar").click()
app.wait_for_timeout(2500)
dlg = frame.locator("[role=dialog]")
pide = dlg.count() > 0 and dlg.first.is_visible()
cap(app, frame, "artefactos_confirma", 3, "024 modificado sin grabar: Cancelar pide confirmación." if pide else "NO CUMPLE: 024 modificado sin grabar y Cancelar no pide confirmación.",
    [("[role=dialog]", "confirmación", VERDE)] if pide else [("#txtCodigo", "se limpió sin preguntar", ROJO)], pide, {"Potencia original": original})
if pide:
    sino(app, frame)
else:
    falla("Maestro de Artefactos: Cancelar no pide confirmación con cambios sin grabar")
if frame.locator("#txtCodigo").input_value():
    falla("Maestro de Artefactos no vuelve al estado inicial")
frame.locator("#cmdCancelar").click()
app.wait_for_timeout(2000)
pide = dlg.count() > 0 and dlg.first.is_visible()
if pide:
    falla("Artefactos sin datos pide confirmación")
    sino(app, frame)
cap(app, frame, "artefactos_sin_datos", 3, "Sin datos: estado inicial sin confirmación.", [("#txtCodigo", "vacío", VERDE)], not pide)

cap(app, frame, "inspectores_no", 4, "Paso 4 no ejecutado: Mantenimiento de Inspectores no carga (error de conexión conocido, RF-04).", [], True)

app, frame = otra("Irregularidad Vs Hurto", "#cmdCancelar")
frame.locator("#txtIrregularidadDesc").select_option("IRR021")
app.wait_for_timeout(2500)
chk = frame.locator("#chkIndicadorHurto")
antes = chk.is_checked()
chk.click()
app.wait_for_timeout(1500)
frame.locator("#cmdCancelar").click()
app.wait_for_timeout(2500)
t = sino(app, frame)
cap(app, frame, "hurto_cancelar", 5, "IRR021 con el indicador cambiado sin grabar: " + ("Cancelar pide confirmación." if t else "NO CUMPLE: Cancelar no pide confirmación."),
    [("#chkIndicadorHurto", "indicador", VERDE if t else ROJO)], bool(t), {"Indicador original": antes, "Tras Cancelar": chk.is_checked(), "Confirmación": t})
if not t:
    falla("Irregularidad vs Hurto: Cancelar no pide confirmación con el indicador cambiado")
frame.locator("#txtIrregularidadDesc").select_option("IRR021")
app.wait_for_timeout(2000)
if chk.is_checked() != antes:
    falla("El indicador de IRR021 no quedó como estaba")

for ruta, sel, nombre in (("Mantenimiento De Expedientes", "#cmdLeer", "expedientes"), ("Mantenimiento De Irregularidades", "#txtTipoCodigo", "irregularidades")):
    app, frame = otra(ruta, sel)
    hay = frame.locator("button:visible").filter(has_text=re.compile(r"^\s*Cancelar\s*$")).count()
    if hay:
        falla(f"{ruta} expone Cancelar")
    cap(app, frame, nombre, 6, f"{ruta}: sin botón Cancelar en la botonera." if not hay else f"NO CUMPLE: {ruta} expone Cancelar.", [(sel, ruta.split()[-1], VERDE if not hay else ROJO)], not hay)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: confirmación y estado inicial correctos; Inspectores no probado.", [], not fallas)
fin()
'''

CUERPOS["CP023"] = _EXP + COMUN + r'''
def abrir_med():
    de_fila.clear()
    pulsar(app, frame, "cmdMedidores")
    return frame.locator(".mx-ventana--grilla tbody tr")

def cerrar_med():
    pulsar(app, frame, "cmdMedidoresCerrar", 2.5)
    b = frame.locator("#cmdMedidoresCerrarSinGrabar")
    if b.count() and b.is_visible():
        pulsar(app, frame, "cmdMedidoresCerrarSinGrabar", 2)

de_fila = []

def insertar(numero="", marca="", conex=""):
    de_fila.clear()
    pulsar(app, frame, "cmdMedidoresInsertar", 2)
    fila = frame.locator(".mx-ventana--grilla tbody tr").last
    for i, v in ((0, numero), (1, marca), (2, conex)):
        c = fila.locator("td").nth(i).locator("input")
        if c.is_editable():
            c.fill(v)
            c.press("Tab")
            app.wait_for_timeout(1500)
            t = aviso(app, frame)
            if t:
                de_fila.append(t)
    return fila

def intento(nombre, paso, descripcion, patron):
    """Intenta grabar. Devuelve False si la grabacion se acepto (no se sigue intentando)."""
    aviso(app, frame)
    pulsar(app, frame, "cmdMedidoresActualizar", 5)
    pregunta = confirmacion(app, frame)
    m = aviso(app, frame, cerrar=False)
    if not m and de_fila and not pregunta:
        m = de_fila[-1]
    grabo = bool(m and re.search("(?i)actualizad|grabad|correctamente|éxito", m))
    ok = bool(m and re.search(patron, m)) and not grabo
    if not ok:
        falla(f"{descripcion}: mensaje '{m or pregunta}'" + (" (GRABÓ)" if grabo else ""))
    cap(app, frame, nombre, paso, f"{descripcion}: '{m or pregunta}'", [("app-aviso .av-ventana", "mensaje", VERDE if ok else ROJO)] if frame.locator("app-aviso .av-ventana").count() else [(".mx-ventana--grilla", "grilla", VERDE if ok else ROJO)], ok, {"Avisos al salir de la celda": list(de_fila), "Mensaje": m, "Confirmación": pregunta, "Grabó": grabo})
    aviso(app, frame)
    return not grabo and not pregunta

def marcadas():
    return frame.locator(".mx-ventana--grilla tbody input[type=checkbox]:checked").count()

app, frame = abrir_exp()
leer_exp(app, frame, "0000", "2003", "142942")
aviso(app, frame)
abrir_med()
cap(app, frame, "abierto", 1, "Medidores de 0000/2003/142942: 3 filas, un principal (SMS).", [(".mx-ventana--grilla tbody", "original", AZUL)], True, {"Filas": medidores(frame)})
seguir = True
fila = insertar()
seguir = intento("sin_numero", 2, "Fila sin número de medidor", "(?i)n[uú]mero|medidor")
for datos, nombre, desc, patron in ((("142470", "", ""), "sin_marca", "Fila sin marca", "(?i)marca"), (("142470", "ABB", ""), "sin_conexion", "Fila sin tipo de conexión", "(?i)conex|f[aá]sico"),
                                    (("529479", "FAE", "M"), "repetido", "Medidor repetido 529479 FAE", "(?i)repetid|duplicad|ya ")):
    if not seguir:
        break
    cerrar_med()
    abrir_med()
    insertar(*datos)
    paso = 3 if nombre == "repetido" else 2
    seguir = intento(nombre, paso, desc, patron)
if seguir:
    cerrar_med()
    filas = abrir_med()
    filas.nth(1).locator("input[type=checkbox]").check()
    app.wait_for_timeout(1500)
    n = marcadas()
    if n == 2:
        seguir = intento("dos_principales", 4, "Dos medidores principales", "(?i)principal")
    else:
        cap(app, frame, "un_solo_principal", 4, f"La grilla no permite dos principales: al marcar otro queda {n}.", [(".mx-ventana--grilla tbody", "un principal", VERDE)], n == 1, {"Marcados": n})
if seguir:
    cerrar_med()
    abrir_med()
    for c in frame.locator(".mx-ventana--grilla tbody input[type=checkbox]:checked").all():
        c.uncheck()
    app.wait_for_timeout(1500)
    if marcadas() == 0:
        seguir = intento("sin_principal", 4, "Ningún medidor principal", "(?i)principal")
    else:
        cap(app, frame, "no_desmarca", 4, "La grilla no permite dejar los medidores sin principal.", [(".mx-ventana--grilla tbody", "queda principal", VERDE)], True)
if seguir:
    cerrar_med()
    abrir_med()
    insertar("52986063", "ABB", "M")
    seguir = intento("no_disponible", 5, "Medidor no disponible 52986063 ABB", "(?i)disponible|no existe|no se encuentra|cliente")
cerrar_med()
cap(app, frame, "cierre", 8, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: cada dato inválido informa y no graba; el paso 6 (grabación válida) no se ejecutó.", [], not fallas)
fin()
'''

ALTA = _EXP + COMUN + r'''
CTA, DV = "1947545", "0"

def nuevo():
    frame.locator("#cmdLimpiar").click()
    app.wait_for_timeout(2500)
    aviso(app, frame)
    frame.locator("#rdoNuevo").click()
    app.wait_for_timeout(2000)
    frame.locator("#txtNumero").fill(CTA)
    frame.locator("#txtNumero").press("Tab")
    app.wait_for_timeout(1500)
    frame.locator("#txtDigitoVerificador").fill(DV)
    frame.locator("#txtDigitoVerificador").press("Tab")
    app.wait_for_timeout(6000)
    aviso(app, frame)
    assert frame.locator("#txtNombre").input_value(), "No cargó el cliente"

al_salir = []

def poner(campo, valor):
    al_salir.clear()
    c = frame.locator("#" + campo)
    c.fill(valor)
    c.press("Tab")
    app.wait_for_timeout(1500)
    t = aviso(app, frame)
    if t:
        al_salir.append(t)

def completar():
    frame.locator("#cmbCategoria").select_option(label="0 = RESIDENCIAL")
    frame.locator("#cmbTipoCausal").select_option(index=1)
    frame.locator("#cmbDocIdentidad").select_option(label="D.N.I.")
    frame.locator("#cmbLugarCitacion").select_option(label="CNR")
    frame.locator("#cmbEstado").select_option(label="EN CALCULO")
    app.wait_for_timeout(800)
    for campo, valor in (("txtInspectorCia", "6795"), ("txtDocNumero", "12345678"), ("txtIrregularidadesDemostradas", "PRUEBA QA"), ("txtNroAviso", "99917121"),
                         ("txtNroActa", "99917122"), ("txtNroNotifCorel", "99917"), ("txtFechaNotif", "17/12/2026"), ("txtFechaInsp", "17/12/2026"), ("txtCitadoPara", "24/12/2026")):
        poner(campo, valor)
    app.wait_for_timeout(1500)
    aviso(app, frame)

grabo_algo = []

def intento(nombre, paso, descripcion, patron, foco_en):
    if grabo_algo:
        return
    aviso(app, frame)
    frame.locator("#cmdActualizar").click()
    app.wait_for_timeout(6000)
    pregunta = confirmacion(app, frame)
    m = aviso(app, frame, cerrar=False)
    al_grabar = m
    m = m or (al_salir[-1] if al_salir else None)
    numero = frame.locator("#txtExpedienteNro").input_value()
    grabo = bool(numero) or bool(m and re.search("(?i)grabad|registrad|correctamente|éxito|ingresad", m))
    if grabo:
        grabo_algo.append(descripcion)
    ok = bool(m and re.search(patron, m)) and not grabo
    cap(app, frame, nombre, paso, f"{descripcion}: '{m or pregunta}'", [("app-aviso .av-ventana", "mensaje", VERDE if ok else ROJO)] if al_grabar else [("#cmdActualizar", "Actualizar", VERDE if ok else ROJO)], ok, {"Aviso al salir del campo": list(al_salir), "Aviso al pulsar Actualizar": al_grabar, "Confirmación": pregunta, "Expediente asignado": numero})
    if not ok:
        falla(f"{descripcion}: mensaje '{m or pregunta}'" + (" (GRABÓ)" if grabo else ""))
    aviso(app, frame)
    app.wait_for_timeout(1000)
    f = foco(frame)
    if ok and foco_en and f not in foco_en:
        falla(f"{descripcion}: el foco queda en {f}, no en {foco_en[0]}")

def foco(frame):
    return frame.locator("body").evaluate("b => b.ownerDocument.activeElement.id || b.ownerDocument.activeElement.tagName")
'''

CUERPOS["CP094"] = ALTA + r'''
app, frame = abrir_exp()
nuevo()
completar()
cap(app, frame, "formulario", 1, f"Nuevo expediente para la cuenta {CTA} con los datos completos.", [("#txtNombre", "cliente", AZUL)], True, valores(frame))
original = {c: frame.locator("#" + c).evaluate("e => e.value") for c in ("cmbActividad", "cmbDivision", "cmbClase")}
frame.locator("#cmbActividad").select_option(index=0)
app.wait_for_timeout(1500)
intento("sin_actividad", 2, "Sin actividad del suministro", "(?i)actividad", ("cmbActividad",))
frame.locator("#cmbActividad").select_option(value=original["cmbActividad"])
app.wait_for_timeout(2500)
frame.locator("#cmbDivision").select_option(value=original["cmbDivision"])
app.wait_for_timeout(2500)
frame.locator("#cmbClase").select_option(index=0)
app.wait_for_timeout(1500)
intento("sin_clase", 3, "Sin clase del suministro", "(?i)clase", ("cmbClase",))
frame.locator("#cmbClase").select_option(value=original["cmbClase"])
app.wait_for_timeout(1500)
frame.locator("#cmbTipoCausal").select_option(index=0)
poner("txtTipoCausal", "")
intento("sin_causal", 4, "Sin tipo causal", "(?i)causal", ("cmbTipoCausal", "txtTipoCausal"))
frame.locator("#cmbTipoCausal").select_option(index=1)
poner("txtDocNumero", "")
intento("sin_documento", 5, "Sin número de documento", "(?i)documento|identidad", ("txtDocNumero",))
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Cada dato faltante se informa, el foco vuelve a su campo y no se graba.", [], not fallas)
fin()
'''

CUERPOS["CP095"] = ALTA + r'''
app, frame = abrir_exp()
nuevo()
completar()
cap(app, frame, "formulario", 1, f"Nuevo expediente para la cuenta {CTA} con los datos completos.", [("#txtNombre", "cliente", AZUL)], True, valores(frame))
poner("txtFechaAviso", "18/12/2026")
intento("aviso_futuro", 2, "Fecha de aviso 18/12/2026 (mañana)", "(?i)aviso|fecha", ())
poner("txtFechaAviso", "17/12/2026")
poner("txtFechaActa", "18/12/2026")
intento("acta_futura", 3, "Fecha de acta 18/12/2026 (mañana)", "(?i)acta|fecha", ())
poner("txtFechaActa", "17/12/2026")
poner("txtFechaInsp", "31/12/1999")
intento("insp_1999", 4, "Fecha de inspección 31/12/1999", "(?i)inspecci|2000|fecha", ())
poner("txtFechaInsp", "17/12/2026")
poner("txtCitadoPara", "17/12/2026")
poner("txtNroSas", "999999999")
intento("solicitud", 5, "Número de solicitud 999999999", "(?i)solicitud|sas", ())
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Cada valor fuera de rango se informa y no se graba.", [], not fallas)
fin()
'''
