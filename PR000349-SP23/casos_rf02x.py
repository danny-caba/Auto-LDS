"""RF-02: bajas. CP017 (eliminar expediente) y CP024 (insertar/eliminar fila de medidores). Autorizado 19/12/2026.
Se ejecutan de a uno y se restaura con _bd_rf02x.py (cnr, cliente, medid, medcnr, artecnr, hiscnr, fila temporal RL_CNR).
Los pasos que quitan LUZGENACT en `funcion` NO se ejecutan: la cuenta de BD no tiene permiso UPDATE sobre `funcion`."""
from casos_rf02d import MED as _MED

BAJA = _MED + r'''
SI = "#cmdAvisoConfirmar"
NO = "#cmdAvisoCancelar"

def confirmacion():
    """Texto del diálogo de confirmación visible (o None)."""
    a = frame.locator("app-aviso .av-ventana")
    if not a.count():
        return None
    return " ".join(a.first.locator(".av-mensaje").inner_text().split())

def responder(boton):
    frame.locator(boton).click()
    app.wait_for_timeout(5000)

def nro():
    return frame.locator("#txtNumero").input_value()

def cerrar_art():
    pulsar(app, frame, "cmdArtefactosCerrar", 2.5)
    b = frame.locator("[class*=ventana] button:visible").filter(has_text=re.compile(r"^\\s*Aceptar\\s*$"))
    if b.count():
        b.last.click()
        app.wait_for_timeout(2000)

def grilla_art():
    return [f for f in grilla(frame) if len(f) > 6 and f[0]]

def filas_grilla():
    return frame.locator(".mx-ventana--grilla tbody tr").count()
'''

CUERPOS = {}

CUERPOS["CP024"] = BAJA + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "2005", "153316")
aviso(app, frame)
abrir_med()
reales = medidores(frame)
base = filas_grilla()
cap(app, frame, "medidores", 1, f"Medidores de 0000/2005/153316 ({len(reales)} con datos; la matriz esperaba 142470, 14645 y 1274706, que no existen en Pruebas).", [(".mx-ventana--grilla tbody", "grilla", AZUL)], True, {"Filas con datos": reales, "Filas en grilla": base})

pulsar(app, frame, "cmdMedidoresInsertar", 2)
con = filas_grilla()
ok = con == base + 1
if not ok:
    falla(f"Insertar fila: la grilla pasó de {base} a {con} filas")
cap(app, frame, "fila_insertada", 2, f"Se inserta una fila vacía: la grilla pasa de {base} a {con} filas, sin mensaje.", [(".mx-ventana--grilla tbody tr:last-child", "fila nueva", VERDE if ok else ROJO)], ok, {"Filas": con, "Aviso": aviso(app, frame)})

frame.locator(".mx-ventana--grilla tbody tr").last.locator("td").nth(1).click()
app.wait_for_timeout(800)
frame.locator("#cmdMedidoresEliminar").click()
app.wait_for_timeout(2500)
msg = confirmacion()
ok = bool(msg and "baja de la fila" in msg)
if not ok:
    falla(f"Eliminar fila no pidió confirmación: {msg}")
cap(app, frame, "confirmacion", 2, f"Eliminar fila pide confirmación: '{msg}'.", [("app-aviso .av-ventana", "confirmación", NARANJA)], ok, {"Mensaje": msg})
responder(NO)
tras_no = filas_grilla()
ok = tras_no == con
if not ok:
    falla(f"Al responder No la grilla pasó de {con} a {tras_no} filas")
cap(app, frame, "responde_no", 2, f"Al responder No la fila permanece ({tras_no} filas).", [(".mx-ventana--grilla tbody", "sigue", VERDE if ok else ROJO)], ok, {"Filas": tras_no})

frame.locator(".mx-ventana--grilla tbody tr").last.locator("td").nth(1).click()
app.wait_for_timeout(800)
frame.locator("#cmdMedidoresEliminar").click()
app.wait_for_timeout(2500)
msg2 = confirmacion()
cap(app, frame, "confirmacion_si", 3, f"Se vuelve a eliminar y se responde Sí: '{msg2}'.", [("app-aviso .av-ventana", "confirmación", NARANJA)], bool(msg2), {"Mensaje": msg2})
responder(SI)
aviso_si = aviso(app, frame)
tras_si = filas_grilla()
ok = tras_si == base and not aviso_si
if not ok:
    falla(f"Al responder Sí: {tras_si} filas (esperadas {base}), aviso '{aviso_si}'")
cap(app, frame, "responde_si", 3, f"Al responder Sí la fila desaparece ({tras_si} filas) y no hay mensaje: '{aviso_si or 'sin aviso'}'.", [(".mx-ventana--grilla tbody", "sin la fila", VERDE if ok else ROJO)], ok, {"Filas": tras_si, "Aviso": aviso_si})
cerrar_med()
cap(app, frame, "cierre", 9, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: con los permisos la fila se inserta y se elimina con confirmación (No conserva, Sí quita). Los pasos 5 a 8 (quitar y devolver LUZGENACT en funcion) no se ejecutaron: la cuenta de BD no tiene permiso UPDATE sobre funcion.", [], not fallas)
fin()
'''

CUERPOS["CP017"] = BAJA + r'''
def eliminar(anio, numero, paso):
    leer_exp(app, frame, "0000", anio, numero)
    aviso(app, frame)
    antes = nro()
    hab = not frame.locator("#cmdEliminar").is_disabled()
    if not hab:
        falla(f"Eliminar está deshabilitado en {anio}/{numero}")
    cap(app, frame, f"leido_{numero}", paso, f"Expediente 0000/{anio}/{numero} leído (cliente {antes}); Eliminar {'habilitado' if hab else 'DESHABILITADO'}.", [("#cmdEliminar", "Eliminar", VERDE if hab else ROJO)], hab, {"Cliente": antes, "Eliminar habilitado": hab})
    return antes

app, frame = abrir_exp()
cliente = eliminar("2005", "153316", 2)
abrir_med()
cap(app, frame, "medidores", 3, f"Medidores del expediente antes de la baja: {len(medidores(frame))} con datos (la matriz esperaba 3; en Pruebas no los tiene).", [(".mx-ventana--grilla tbody", "medidores", AZUL)], True, {"Filas": medidores(frame)})
cerrar_med()

frame.locator("#cmdEliminar").click()
app.wait_for_timeout(2500)
msg = confirmacion()
ok = bool(msg and "Eliminación del Expediente" in msg)
if not ok:
    falla(f"Eliminar no pidió confirmación: {msg}")
cap(app, frame, "confirmacion_no", 4, f"Eliminar pide confirmación: '{msg}'. Se responde No.", [("app-aviso .av-ventana", "confirmación", NARANJA)], ok, {"Mensaje": msg})
responder(NO)
sigue = nro() == cliente
ok = sigue and not frame.locator("#cmdEliminar").is_disabled()
if not ok:
    falla(f"Al responder No la pantalla cambió (cliente '{nro()}')")
cap(app, frame, "no_elimina", 4, "Al responder No el expediente sigue en pantalla, sin mensaje y con Eliminar habilitado.", [("#txtNumero", "cliente", VERDE if ok else ROJO)], ok, {"Cliente en pantalla": nro()})

frame.locator("#cmdEliminar").click()
app.wait_for_timeout(2500)
cap(app, frame, "confirmacion_si", 5, f"Se vuelve a pedir Eliminar y se responde Sí: '{confirmacion()}'.", [("app-aviso .av-ventana", "confirmación", NARANJA)], True, {"Mensaje": confirmacion()})
responder(SI)
m = aviso(app, frame, cerrar=False)
ok = not (m and re.search(MALO, m))
if not ok:
    falla(f"Eliminar con Sí: '{m}'")
cap(app, frame, "baja_realizada", 5, f"Tras responder Sí: '{m or 'sin aviso'}'.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m else [("#cmdLeer", "pantalla", AZUL)], ok, {"Aviso": m})
aviso(app, frame)
inicial = nro() == "" and not frame.locator("#txtExpedienteNro").is_disabled()
if not inicial:
    falla(f"La pantalla no volvió a su estado inicial (cliente '{nro()}')")
cap(app, frame, "pantalla_inicial", 5, f"La pantalla {'vuelve' if inicial else 'NO vuelve'} a su estado inicial (cliente '{nro()}').", [("#txtNumero", "cliente", VERDE if inicial else ROJO)], inicial, {"Cliente": nro()})

leer_exp_error = None
for campo, v in (("#txtSucursal", "0000"), ("#txtExpedienteAnio", "2005"), ("#txtExpedienteNro", "153316")):
    frame.locator(campo).fill(v)
    frame.locator(campo).press("Tab")
frame.locator("#cmdLeer").click()
app.wait_for_timeout(8000)
m2 = aviso(app, frame, cerrar=False)
gone = nro() == ""
if not gone:
    falla(f"Al volver a leer 2005/153316 sigue existiendo (cliente {nro()})")
cap(app, frame, "releer_2005", 6, f"Al volver a leer 0000/2005/153316: '{m2 or 'sin aviso'}'; cliente en pantalla '{nro()}'.", [("app-aviso .av-ventana", "aviso", NARANJA)] if m2 else [("#txtNumero", "cliente", AZUL)], gone, {"Aviso": m2})
aviso(app, frame)

cliente2 = eliminar("1996", "3749", 7)
frame.locator("#cmdEliminar").click()
app.wait_for_timeout(2500)
responder(SI)
m3 = aviso(app, frame, cerrar=False)
ok = not (m3 and re.search(MALO, m3)) and nro() == ""
if not ok:
    falla(f"Eliminar 1996/3749: aviso '{m3}', cliente '{nro()}'")
cap(app, frame, "baja_3749", 7, f"Baja de 0000/1996/3749 (cliente {cliente2}) con Sí: '{m3 or 'sin aviso'}'; cliente en pantalla '{nro()}'.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m3 else [("#cmdLeer", "pantalla", AZUL)], ok, {"Aviso": m3})
aviso(app, frame)
cliente3 = eliminar("1998", "47426", 8)
abrir_med()
med3 = medidores(frame)
cap(app, frame, "medidores_47426", 8, f"Medidores de 0000/1998/47426 antes de la baja: {len(med3)} (sustituye al expediente con medidores que no existe en Pruebas).", [(".mx-ventana--grilla tbody", "medidores", AZUL)], True, {"Filas": med3})
cerrar_med()
pulsar(app, frame, "cmdArtefactos", 2.5)
art3 = grilla_art()
cap(app, frame, "artefactos_47426", 8, f"Artefactos de 0000/1998/47426 antes de la baja: {len(art3)}.", [(".mx-ventana tbody", "artefactos", AZUL)], True, {"Filas": art3})
cerrar_art()
frame.locator("#cmdEliminar").click()
app.wait_for_timeout(2500)
responder(SI)
m4 = aviso(app, frame, cerrar=False)
ok = not (m4 and re.search(MALO, m4)) and nro() == ""
if not ok:
    falla(f"Eliminar 1998/47426: aviso '{m4}', cliente '{nro()}'")
cap(app, frame, "baja_47426", 8, f"Baja de 0000/1998/47426 (cliente {cliente3}) con sus medidores y artefactos: '{m4 or 'sin aviso'}'; cliente en pantalla '{nro()}'.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)] if m4 else [("#cmdLeer", "pantalla", AZUL)], ok, {"Aviso": m4})
aviso(app, frame)
cap(app, frame, "cierre", 9, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: la baja exige confirmación (No conserva, Sí elimina) y la pantalla vuelve a su estado inicial. Los pasos 8 y siguientes (quitar y devolver LUZGENACT en funcion) no se ejecutaron: la cuenta de BD no tiene permiso UPDATE sobre funcion.", [], not fallas)
fin()
'''
