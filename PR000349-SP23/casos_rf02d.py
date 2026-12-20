"""RF-02: casos que GRABAN (CP013, CP014, CP027, CP029, CP097 y el paso 6 de CP023). Autorizado 17/12/2026.
Se ejecutan de a uno y despues se restaura con _bd_rf02w.py (cnr, cliente, medid, medcnr, artecnr, hiscnr)."""
from casos_rf02b import PRE as _EXP
from casos_rf02c import ALTA, CUERPOS as _C

ERR = r'''
MALO = "(?i)error|no se pudo|debe |no existe|no está|no esta"

def grabar(app, frame, boton, nombre, paso, descripcion):
    """Pulsa grabar y registra el aviso. Devuelve (mensaje, True si no parece un rechazo)."""
    frame.locator("#" + boton).click()
    app.wait_for_timeout(8000)
    m = aviso(app, frame, cerrar=False)
    ok = not (m and re.search(MALO, m))
    if not ok:
        falla(f"{descripcion}: '{m}'")
    cap(app, frame, nombre, paso, f"{descripcion}: '{m or 'sin aviso'}'", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m else [("#" + boton, "grabar", AZUL)], ok, {"Mensaje": m})
    aviso(app, frame)
    return m, ok
'''

MED = _EXP + ERR + r'''
def abrir_med():
    pulsar(app, frame, "cmdMedidores")

def cerrar_med():
    pulsar(app, frame, "cmdMedidoresCerrar", 2.5)
    b = frame.locator("#cmdMedidoresCerrarSinGrabar")
    if b.count() and b.is_visible():
        pulsar(app, frame, "cmdMedidoresCerrarSinGrabar", 2)

def celda(fila, col):
    return frame.locator(".mx-ventana--grilla tbody tr").nth(fila).locator("td").nth(col).locator("input")

def escribir(c, v):
    c.fill(v)
    c.press("Tab")
    app.wait_for_timeout(1500)
    return aviso(app, frame)

def abrir_142942():
    app, frame = abrir_exp()
    leer_exp(app, frame, "0000", "2003", "142942")
    aviso(app, frame)
    return app, frame
'''

ART = _EXP + ERR + r'''
def abrir_art(anio, numero):
    leer_exp(app, frame, "0000", anio, numero)
    aviso(app, frame)
    pulsar(app, frame, "cmdArtefactos")

def cerrar_art():
    pulsar(app, frame, "cmdArtefactosCerrar", 2.5)
    b = frame.locator("[class*=ventana] button:visible").filter(has_text=re.compile(r"^\s*Aceptar\s*$"))
    if b.count():
        b.last.click()
        app.wait_for_timeout(2000)

def todas():
    return [f for f in grilla(frame) if len(f) > 6 and f[0]]

def total():
    return frame.locator("#txtTotalKwh").input_value()

def poner_celda(fila, col, v):
    td = frame.locator(".mx-ventana tbody tr").nth(fila).locator("td").nth(col)
    if not td.locator("input").count():
        td.click()
        app.wait_for_timeout(800)
    c = td.locator("input")
    c.fill(v)
    c.press("Tab")
    app.wait_for_timeout(1500)
    return aviso(app, frame)

def quitar_vacias():
    """El codigo repetido rechazado deja una fila vacia que impide grabar: se quita con Eliminar Fila."""
    quitadas = 0
    while True:
        filas = grilla(frame)
        i = next((k for k, x in enumerate(filas) if len(x) > 6 and not x[0]), None)
        if i is None:
            return quitadas
        frame.locator(".mx-ventana tbody tr").nth(i).locator("td").nth(1).click()
        app.wait_for_timeout(600)
        pulsar(app, frame, "cmdArtefactosEliminar", 2)
        aviso(app, frame)
        quitadas += 1
        if quitadas > 3:
            return quitadas

def insertar(codigo):
    pulsar(app, frame, "cmdArtefactosInsertar", 2)
    n = frame.locator(".mx-ventana tbody tr").count() - 1
    return n, poner_celda(n, 0, codigo)
'''

CUERPOS = {}

CUERPOS["CP013"] = ALTA + ERR + r'''
CTA, DV = "1947539", "5"
app, frame = abrir_exp()
frame.locator("#rdoNuevo").click()
app.wait_for_timeout(2500)
cap(app, frame, "precargado", 1, "Nuevo Expediente: sucursal, año, fechas y área de notificación precargadas.", [("#txtFechaAviso", "fecha", AZUL), ("#txtNroNotifArea", "área", AZUL)], True, valores(frame))
nuevo()
cap(app, frame, "cliente", 2, "Datos cargados de la cuenta 1947539.", [("#txtNombre", "cliente", AZUL)], True, valores(frame))
completar()
poner("txtCitadoPara", "17/12/2026")
for campo, pref in (("cmbActividad", "2 ="), ("cmbDivision", None), ("cmbClase", None)):
    if pref:
        t = [o for o in frame.locator("#" + campo + " option").all_inner_texts() if o.startswith(pref)][0]
        frame.locator("#" + campo).select_option(label=t)
    elif not frame.locator("#" + campo).evaluate("e => e.value"):
        frame.locator("#" + campo).select_option(index=1)
    app.wait_for_timeout(2500)
aviso(app, frame)
datos = valores(frame)
cap(app, frame, "completo", 3, "Actividad 2 = DEPARTAMENTO (distinta de la del cliente) y resto de datos.", [("#cmbActividad", "actividad", AZUL), ("#cmbCategoria", "categoría", AZUL)], True, datos)
m, ok = grabar(app, frame, "cmdActualizar", "grabado", 4, "Grabación del alta")
numero = frame.locator("#txtExpedienteNro").input_value()
hallado = re.search(r"\d{5,}", (m or "").replace(".", ""))
numero = numero or (hallado.group(0) if hallado else "")
print("  EXPEDIENTE ASIGNADO:", numero, "| mensaje:", m)
if not numero:
    falla(f"No se asignó número de expediente: '{m}'")
else:
    cap(app, frame, "tras_alta", 4, f"Expediente asignado {numero}; estado de la pantalla tras el alta.", [("#rdoNuevo", "pantalla", AZUL)], True, valores(frame))
    frame.locator("#cmdLimpiar").click()
    app.wait_for_timeout(2500)
    aviso(app, frame)
    leer_exp(app, frame, "0000", "2026", numero)
    aviso(app, frame)
    v = valores(frame)
    dif = {k: (datos.get(k), v.get(k)) for k in ("txtNumero", "cmbActividad", "cmbCategoria", "txtFechaActa", "txtFechaInsp", "txtNroActa") if datos.get(k) != v.get(k)}
    if dif:
        falla(f"Lo leído difiere de lo ingresado: {dif}")
    cap(app, frame, "releido", 5, f"Consulta del expediente {numero}: " + ("coincide con lo ingresado." if not dif else f"difiere en {list(dif)}."), [("#cmbActividad", "actividad", VERDE if not dif else ROJO)], not dif, v)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Expediente grabado con número y datos informados.", [], not fallas)
fin()
'''

CUERPOS["CP014"] = MED + r'''
app, frame = abrir_142942()
abrir_med()
antes = medidores(frame)
cap(app, frame, "antes", 2, "Medidores de 0000/2003/142942 antes del cambio.", [(".mx-ventana--grilla tbody", "3 filas", AZUL)], True, {"Filas": antes})
escribir(celda(2, 6), "99")
pulsar(app, frame, "cmdMedidoresInsertar", 2)
nueva = frame.locator(".mx-ventana--grilla tbody tr").count() - 1
c = celda(nueva, 0)
c.fill("")
c.press_sequentially("3111359", delay=120)
quedo = c.input_value()
maximo = c.get_attribute("maxlength")
if quedo != "3111359":
    falla(f"El número de medidor 3111359 se trunca a {quedo} (maxlength {maximo})")
cap(app, frame, "numero_truncado", 3, f"Se teclea 3111359 y la celda queda '{quedo}' (admite {maximo} caracteres).", [("#txtMedidorNumero3", "número", VERDE if quedo == "3111359" else ROJO)], quedo == "3111359", {"Tecleado": "3111359", "Quedó": quedo, "maxlength": maximo})
c.press("Tab")
app.wait_for_timeout(1500)
aviso(app, frame)
for col, v in ((1, "TEC"), (2, "M"), (6, "0")):
    t = escribir(celda(nueva, col), v)
    if t:
        cap(app, frame, f"aviso_celda_{col}", 3, f"Al salir de la celda: '{t}'", [(".mx-ventana--grilla", "grilla", NARANJA)], True, {"Mensaje": t})
cap(app, frame, "cambios", 3, "Lectura 99 en 2545274 y fila nueva TEC.", [(".mx-ventana--grilla tbody", "cambios", AZUL)], True, {"Filas": medidores(frame)})
mostrado = medidores(frame)
grabar(app, frame, "cmdMedidoresActualizar", "grabado", 4, "Grabación de medidores")
cerrar_med()
abrir_med()
despues = medidores(frame)
lectura = celda(2, 6).input_value()
if len(despues) != 4 or lectura != "99" or sum(f[3] == "true" for f in despues) != 1:
    falla(f"Relectura: {len(despues)} filas, lectura {lectura}, principales {sum(f[3] == 'true' for f in despues)}")
cap(app, frame, "releido", 5, f"Al volver a abrir: {len(despues)} filas, lectura de 2545274 = {lectura}.", [(".mx-ventana--grilla tbody", "relectura", VERDE if len(despues) == 4 else ROJO)], len(despues) == 4, {"Mostrado al grabar": mostrado, "Releído": despues})
cerrar_med()
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Graba, relee igual y queda un principal.", [], not fallas)
fin()
'''

CUERPOS["CP097"] = MED + r'''
app, frame = abrir_142942()
abrir_med()
cap(app, frame, "antes", 1, "Fila 2545274 SCH antes de usar los catálogos.", [(".mx-ventana--grilla tbody", "fila", AZUL)], True, {"Filas": medidores(frame)})
CELDAS = (("marca", 1, "dbl", "SCH"), ("color", 9, "F1", "BL"), ("estado", 10, "F1", "01"), ("ubicacion", 15, "dbl", "18"))

def abrir_catalogo(col, via):
    c = celda(2, col)
    if via == "F1":
        c.click()
        c.press("F1")
    else:
        c.dblclick()
    app.wait_for_timeout(3500)
    v = frame.locator(".xq-ventana")
    return v if v.count() else None

def boton(v, texto):
    v.first.locator("button:visible").filter(has_text=texto).first.click()
    app.wait_for_timeout(1800)

elegidos = {}
paso = 2
for nombre, col, via, codigo in CELDAS:
    v = abrir_catalogo(col, via)
    if v is None:
        falla(f"La celda {nombre} no abre su catálogo con {via}")
        continue
    def posicion():
        return v.first.locator("tbody tr").evaluate_all("(rs, c) => rs.findIndex(r => r.cells.length && r.cells[0].innerText.trim() === c)", codigo)
    pos = posicion()
    if pos < 0 and v.first.locator("input").count() > 1:
        # el catálogo es paginado y ordenado por descripción: se busca por el campo CÓDIGO (segundo filtro)
        v.first.locator("input").nth(1).fill(codigo)
        v.first.locator("button").filter(has_text="Buscar").first.click()
        app.wait_for_timeout(4500)
        pos = posicion()
    if pos < 0:
        falla(f"El código {codigo} no aparece en el catálogo de {nombre} ni al buscarlo por código")
        boton(v, "Cancelar")
        continue
    fila = v.first.locator("tbody tr").nth(pos)
    fila.click()
    app.wait_for_timeout(600)
    cap(app, frame, f"catalogo_{nombre}", paso, f"Catálogo de {nombre} abierto con {'F1' if via == 'F1' else 'doble clic'}.", [(".xq-ventana", nombre, VERDE)], True)
    boton(v, "Seleccionar")
    aviso(app, frame)
    elegidos[nombre] = celda(2, col).input_value()
    if not elegidos[nombre]:
        falla(f"{nombre}: la celda queda vacía tras elegir")
    paso = min(paso + 1, 4)
cap(app, frame, "elegidos", 4, f"Códigos en las celdas: {elegidos}.", [(".mx-ventana--grilla tbody", "elegidos", VERDE)], True, elegidos)
for nombre, col, via, _ in CELDAS:
    antes = celda(2, col).input_value()
    v = abrir_catalogo(col, via)
    if v is None:
        continue
    boton(v, "Cancelar")
    aviso(app, frame)
    if celda(2, col).input_value() != antes:
        falla(f"{nombre}: cancelar cambia {antes} por {celda(2, col).input_value()}")
cap(app, frame, "cancelados", 5, ("Tras abrir y cancelar los cuatro catálogos, las celdas conservan su valor." if not fallas else "Tras cancelar los catálogos: " + "; ".join(fallas)[:150]), [(".mx-ventana--grilla tbody", "conserva", VERDE)], not fallas, elegidos)
grabar(app, frame, "cmdMedidoresActualizar", "grabado", 6, "Grabación de medidores")
cerrar_med()
abrir_med()
releidos = {n: celda(2, col).input_value() for n, col, _, _ in CELDAS}
if releidos != elegidos:
    falla(f"Relectura distinta: {releidos} vs {elegidos}")
cap(app, frame, "releido", 6, f"Al volver a abrir: {releidos}.", [(".mx-ventana--grilla tbody", "relectura", VERDE if releidos == elegidos else ROJO)], releidos == elegidos, releidos)
cerrar_med()
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Las cuatro celdas abren su catálogo, conservan y graban.", [], not fallas)
fin()
'''

paso6 = r'''
if seguir:
    cerrar_med()
    abrir_med()
    antes = medidores(frame)
    pulsar(app, frame, "cmdMedidoresActualizar", 8)
    m = aviso(app, frame, cerrar=False)
    ok = not (m and re.search("(?i)error|no se pudo|debe |no existe|no está", m))
    if not ok:
        falla(f"La grilla correcta no graba: '{m}'")
    cap(app, frame, "valida", 6, f"Grilla con un solo principal: '{m or 'sin aviso'}'", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m else [], ok, {"Mensaje": m, "Filas": antes})
    aviso(app, frame)
    cerrar_med()
    abrir_med()
    despues = medidores(frame)
    if despues != antes:
        falla(f"Tras grabar cambian las filas: {antes} -> {despues}")
    cap(app, frame, "releida", 7, "Relectura tras la grabación válida.", [(".mx-ventana--grilla tbody", "relectura", VERDE if despues == antes else ROJO)], despues == antes, {"Filas": despues})
cerrar_med()
'''
a = 'cerrar_med()\ncap(app, frame, "cierre", 8,'
assert a in _C["CP023"]
CUERPOS["CP023"] = _C["CP023"].replace(a, paso6 + 'cap(app, frame, "cierre", 8,').replace("Parcial: cada dato inválido informa y no graba; el paso 6 (grabación válida) no se ejecutó.", "Cada dato inválido informa y no graba; la grilla correcta graba.")

CUERPOS["CP027"] = ART + r'''
app, frame = abrir_exp()
abrir_art("2001", "116685")
cap(app, frame, "abierto", 1, "Artefactos de 0000/2001/116685.", [(".mx-ventana tbody", "1 fila", AZUL)], True, {"Filas": todas()})
n1, m = insertar("024")
f = todas()
ok = len(f) == 2 and f[-1][1] == "Refrigeradora" and f[-1][2] == "6" and f[-1][3] == "160"
if not ok:
    falla(f"El código 024 no carga sus datos: {f}")
cap(app, frame, "codigo_024", 2, "024 carga descripción, horas y potencia del maestro.", [(".mx-ventana tbody", "024", VERDE if ok else ROJO)], ok, {"Filas": f})
n2, m = insertar("024")
f = todas()
ok = bool(m and "seleccionado" in m) and sum(x[0] == "024" for x in f) == 1
if not ok:
    falla(f"Repetido: mensaje '{m}', filas 024: {sum(x[0] == '024' for x in f)}")
cap(app, frame, "repetido", 3, f"Segundo 024: '{m}'; no se agrega.", [(".mx-ventana tbody", "un solo 024", VERDE if ok else ROJO)], ok, {"Mensaje": m, "Filas": f})
poner_celda(n1, 4, "2")
poner_celda(n1, 5, "9")
poner_celda(n1, 7, "N")
con_n = todas()[-1][7]
if con_n != "NO":
    falla(f"La N se muestra como '{con_n}'")
poner_celda(n1, 7, "S")
f = todas()
estac = [x[7] for x in f]
ok = estac == ["NO", "SI"]
if not ok:
    falla(f"Estacional mostrada: {estac}")
cap(app, frame, "estacional", 5, f"S se muestra como SI y N como NO: {estac}.", [(".mx-ventana tbody", "estacional", VERDE if ok else ROJO)], ok, {"Filas": f, "Total KWH": total()})
vacias = quitar_vacias()
if vacias:
    cap(app, frame, "fila_vacia", 5, f"El código repetido dejó {vacias} fila vacía: se quita con Eliminar Fila antes de grabar.", [(".mx-ventana tbody", "sin vacías", AZUL)], True, {"Filas": todas()})
grabar(app, frame, "cmdArtefactosActualizar", "grabado", 6, "Grabación de artefactos")
cerrar_art()
abrir_art("2001", "116685")
f2 = todas()
ok = [(x[0], x[7]) for x in f2] == [("015", "NO"), ("024", "SI")]
if not ok:
    falla(f"Relectura: {f2}")
cap(app, frame, "releido", 6, "Relectura de la grilla tras grabar.", [(".mx-ventana tbody", "relectura", VERDE if ok else ROJO)], ok, {"Filas": f2, "Total KWH": total()})
cerrar_art()
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Carga del maestro, repetido rechazado y estacional SI/NO.", [], not fallas)
fin()
'''

CUERPOS["CP029"] = ART + r'''
app, frame = abrir_exp()
abrir_art("2001", "116685")
cap(app, frame, "antes", 1, "0000/2001/116685: filas y Total KWH.", [("#txtTotalKwh", "total", AZUL)], True, {"Filas": todas(), "Total KWH": total()})
n, m = insertar("007")
poner_celda(n, 4, "1")
poner_celda(n, 5, "9")
poner_celda(n, 4, "2")
f = todas()
suma = sum(float(x[6].replace(",", "") or 0) for x in f)
t = float(total().replace(",", "") or 0)
ok = abs(suma - t) <= 1
if not ok:
    falla(f"Total {t} distinto de la suma {suma}")
cap(app, frame, "cambios", 2, f"Fila 007 agregada y su cantidad cambiada a 2 (la fila 015 ya grabada no es editable): Total KWH {t:g} {'=' if ok else 'distinto de la'} suma de filas {suma:g}.", [("#txtTotalKwh", "total", VERDE if ok else ROJO)], ok, {"Filas": f, "Total KWH": total()})
al_grabar = total()
grabar(app, frame, "cmdArtefactosActualizar", "grabado", 3, "Grabación de artefactos")
cerrar_art()
abrir_art("2001", "116685")
f2 = todas()
ok = sorted((x[0], x[4], x[5]) for x in f2) == sorted((x[0], x[4], x[5]) for x in f) and abs(float(total().replace(",", "") or 0) - suma) <= 1
if not ok:
    falla(f"Relectura distinta: {f2}, total {total()}; antes de grabar las filas sumaban {suma:g}")
cap(app, frame, "releido", 4, f"Relectura: mismas filas y cantidades (el orden puede variar), Total KWH {total()}; antes de grabar se mostraba {al_grabar}.", [("#txtTotalKwh", "total", VERDE if ok else ROJO)], ok, {"Filas": f2, "Total KWH": total()})
cerrar_art()
abrir_art("1998", "47426")
cap(app, frame, "segundo", 5, "0000/1998/47426 antes de grabar (meses en 0).", [("#txtTotalKwh", "total", AZUL)], True, {"Filas": todas(), "Total KWH": total()})
m, ok = grabar(app, frame, "cmdArtefactosActualizar", "segundo_grabado", 5, "Grabación del segundo expediente")
cerrar_art()
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Graba, Total KWH es la suma y la relectura coincide.", [], not fallas)
fin()
'''

MOD = _EXP + ERR + r'''
def abrir(anio, numero):
    leer_exp(app, frame, "0000", anio, numero)
    aviso(app, frame)

def elegir(campo, inicio):
    t = [o for o in frame.locator("#" + campo + " option").all_inner_texts() if o.startswith(inicio)][0]
    frame.locator("#" + campo).select_option(label=t)
    app.wait_for_timeout(3000)
    aviso(app, frame)

def area():
    """El area emisora grabada en 153316 (4268) es rechazada por el servidor ('Area Emisora no existe'): se informa la vigente."""
    c = frame.locator("#txtAreaEmisora")
    c.fill("6810")
    c.press("Tab")
    app.wait_for_timeout(2000)
    aviso(app, frame)

def causal():
    if not frame.locator("#cmbTipoCausal").evaluate("e => e.selectedOptions[0]?.text.trim()"):
        frame.locator("#cmbTipoCausal").select_option(index=1)
        app.wait_for_timeout(1500)
        aviso(app, frame)
'''

CUERPOS["CP016"] = MOD + r'''
app, frame = abrir_exp()
abrir("2005", "153316")
v = valores(frame)
cap(app, frame, "leido", 1, f"0000/2005/153316: acta {v.get('txtNroActa')} del {v.get('txtFechaActa')}, actividad {v.get('cmbActividad')}.", [("#txtFechaActa", "fecha acta", AZUL), ("#cmbActividad", "actividad", AZUL)], True, v)
frame.locator("#txtFechaActa").fill("")
frame.locator("#txtFechaActa").press("Tab")
app.wait_for_timeout(1500)
aviso(app, frame)
elegir("cmbActividad", "1 =")
for campo in ("cmbDivision", "cmbClase"):
    if frame.locator("#" + campo).evaluate("e => !e.value"):
        frame.locator("#" + campo).select_option(index=1)
        app.wait_for_timeout(2500)
        aviso(app, frame)
causal()
area()
nuevo_v = valores(frame)
cap(app, frame, "cambios", 2, "Fecha de acta borrada y actividad cambiada a 1 = CASA (se informa el tipo causal, obligatorio).", [("#txtFechaActa", "vacía", AZUL), ("#cmbActividad", "nueva", AZUL)], True, nuevo_v)
m, ok = grabar(app, frame, "cmdActualizar", "grabado", 3, "Grabación de la modificación")
frame.locator("#cmdLimpiar").click()
app.wait_for_timeout(2500)
aviso(app, frame)
abrir("2005", "153316")
r = valores(frame)
fecha, nro, act = r.get("txtFechaActa"), r.get("txtNroActa"), r.get("cmbActividad")
if fecha:
    falla(f"La fecha de acta conserva {fecha}")
if not act.startswith("1 ="):
    falla(f"La actividad nueva no queda aplicada: {act}")
cap(app, frame, "releido", 4, f"Relectura: fecha de acta '{fecha or 'vacía'}', acta {nro}, actividad {act}.", [("#txtFechaActa", "fecha acta", VERDE if not fecha else ROJO), ("#cmbActividad", "actividad", VERDE if act.startswith("1 =") else ROJO)], not fecha and act.startswith("1 ="), r)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "La fecha de acta queda vacía y la actividad nueva aplicada.", [], not fallas)
fin()
'''

CUERPOS["CP018"] = MOD + r'''
def buscador():
    v = frame.locator(".xq-ventana").first
    v.wait_for(timeout=20000)
    app.wait_for_timeout(2500)
    return v

def filas_b(v):
    return [" ".join(t.split()) for t in v.locator("tbody tr").all_inner_texts()]

def pulsar_b(v, texto):
    v.locator("button:visible").filter(has_text=texto).first.click()
    app.wait_for_timeout(1800)
    aviso(app, frame)

def inspector():
    return frame.locator("#txtInspectorCia").input_value()

app, frame = abrir_exp()
abrir("2005", "153316")
original = inspector()
cap(app, frame, "inspector", 1, f"0000/2005/153316: inspector {original}.", [("#txtInspectorCia", "inspector", AZUL)], True, {"Inspector": original})
frame.locator("#cmdAyudaInspector").click()
v = buscador()
lista = filas_b(v)
cap(app, frame, "buscador", 2, f"Buscador de inspectores: primera página con {len(lista)} filas.", [(".xq-ventana", "inspectores", AZUL)], True, {"Filas": lista})
pulsar_b(v, "Cancelar")
ok = inspector() == original
if not ok:
    falla(f"Cancelar cambia el inspector a {inspector()}")
cap(app, frame, "cancelado", 2, f"Tras cancelar, el campo conserva {inspector()}.", [("#txtInspectorCia", "conserva", VERDE if ok else ROJO)], ok)
frame.locator("#cmdAyudaInspector").click()
v = buscador()
fila = v.locator("tbody tr").first
codigo = fila.locator("td").first.inner_text().strip()
fila.click()
app.wait_for_timeout(600)
pulsar_b(v, "Seleccionar")
ok = inspector() == codigo
if not ok:
    falla(f"Se eligió {codigo} y el campo muestra {inspector()}")
cap(app, frame, "elegido", 3, f"Elegido {codigo}; queda en el campo sin grabar.", [("#txtInspectorCia", "elegido", VERDE if ok else ROJO)], ok, {"Elegido": codigo})
frame.locator("#cmdLimpiar").click()
app.wait_for_timeout(2500)
aviso(app, frame)
frame.locator("#rdoNuevo").click()
app.wait_for_timeout(2500)
frame.locator("#txtEmpalme").fill("1234")
frame.locator("#cmdAyudaEmpalme").click()
v = buscador()
cap(app, frame, "empalme", 4, "Nuevo Expediente: se teclea 1234 en Empalme y se abre su buscador.", [(".xq-ventana", "empalme", AZUL)], True, {"Filas": filas_b(v)})
pulsar_b(v, "Cancelar")
valor = frame.locator("#txtEmpalme").input_value()
ok = valor == "1234"
if not ok:
    falla(f"Cancelar el buscador de empalme deja '{valor}' en vez de 1234")
cap(app, frame, "empalme_cancelado", 4, f"Tras cancelar, Empalme conserva '{valor}'.", [("#txtEmpalme", "valor", VERDE if ok else ROJO)], ok)
frame.locator("#cmdLimpiar").click()
app.wait_for_timeout(2500)
aviso(app, frame)
frame.locator("#rdoConsulta").click()
abrir("1997", "30231")
cap(app, frame, "segundo", 5, f"0000/1997/30231: inspector {inspector()}.", [("#txtInspectorCia", "inspector", AZUL)], True, {"Inspector": inspector()})
frame.locator("#cmdLimpiar").click()
app.wait_for_timeout(2500)
aviso(app, frame)
abrir("2005", "153316")
frame.locator("#cmdAyudaInspector").click()
v = buscador()
fila = v.locator("tbody tr").first
codigo = fila.locator("td").first.inner_text().strip()
fila.click()
app.wait_for_timeout(600)
pulsar_b(v, "Seleccionar")
causal()
area()
m, ok = grabar(app, frame, "cmdActualizar", "grabado", 6, f"Grabación con el inspector {codigo}")
frame.locator("#cmdLimpiar").click()
app.wait_for_timeout(2500)
aviso(app, frame)
abrir("2005", "153316")
ok = inspector() == codigo
if not ok:
    falla(f"Tras grabar, el inspector es {inspector()} y se eligió {codigo}")
cap(app, frame, "releido", 6, f"Relectura: inspector {inspector()}.", [("#txtInspectorCia", "grabado", VERDE if ok else ROJO)], ok, {"Elegido": codigo, "Leído": inspector()})
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: cancelar conserva y el elegido se graba; el tipo de los inspectores listados no es verificable.", [], not fallas)
fin()
'''
