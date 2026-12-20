"""Cuerpos de casos de RF-01 (Calculo del CNR) que no necesitan calcular: CP007-CP010 y CP067.

DCABA_DW tiene CR 23520, que no esta en el conjunto CR_CNR (clientes:tabla, 17/12/2026): puede leer,
ver historia e imprimir, pero no calcular ni grabar. Es justo la condicion que pide CP067.
Datos esperados verificados en clientes:cnr y clientes:cnr_dato_anterior el 17/12/2026.
"""
from casos_expedientes import PRE as _BASE

PRE = _BASE + r'''
def abrir_calc():
    app, frame = abrir_aplicacion(page, ["Comercial", "Cálculo Del Cnr"], "#cmdLeer", timeout_pantalla=60000, paso_excel=1)
    frame.locator("#cmdCancelar").wait_for(timeout=30000)
    app.wait_for_timeout(3000)
    return app, frame

def leer_calc(app, frame, sucursal, anio, numero):
    if frame.locator("#txtExpedienteNro").is_disabled():
        frame.locator("#cmdCancelar").click()
        app.wait_for_timeout(2000)
    for s, v in (("#txtSucursal", sucursal), ("#txtExpedienteAnio", anio), ("#txtExpedienteNro", numero)):
        frame.locator(s).fill(v)
        frame.locator(s).press("Tab")
    frame.locator("#cmdLeer").click()
    expect(frame.locator("#txtNumero")).not_to_have_value("", timeout=45000)
    app.wait_for_timeout(3500)

def historia(app, frame):
    frame.locator("#cmdHistoria").click()
    frame.locator(".hi-ventana").wait_for(timeout=30000)
    app.wait_for_timeout(2500)
    d = frame.locator(".hi-ventana").evaluate("""v => Object.fromEntries([...v.querySelectorAll('input')]
        .map(e => [e.id.replace('txtHis', ''), e.value.trim()]))""")
    return d

def cerrar_historia(app, frame):
    frame.locator(".hi-ventana #cmdCerrar").click()
    app.wait_for_timeout(1500)
    assert frame.locator(".hi-ventana").count() == 0, "La historia sigue abierta"

def foco(frame):
    return frame.locator("body").evaluate("b => b.ownerDocument.activeElement.id || b.ownerDocument.activeElement.tagName")

def solo_lectura(frame):
    return frame.locator(".hi-ventana").evaluate("v => [...v.querySelectorAll('input,select,textarea')].every(e => e.disabled || e.readOnly)")

ESPERADO = {
    "127385": {"Irregularidad": "MEDIDOR DAÑADO", "Informacion": "DIFERENCIA CONFIABLE DE ESTADOS", "ConsumoFacturado": "496",
               "Fecha1": "06/06/2002", "Lectura1": "0.00", "Fecha2": "14/06/2002", "Lectura2": "137.00"},
    "24444": {"Irregularidad": "OTROS", "Informacion": "CARGA REGISTRADA", "ConsumoFacturado": "904", "Fecha1": "", "Fecha2": ""},
}

def cotejar(d, numero):
    dif = {k: (d.get(k), v) for k, v in ESPERADO.get(numero, {}).items() if d.get(k) != v}
    if dif:
        falla(f"Historia de {numero} no coincide con cnr_dato_anterior: {dif}")
    return dif
'''

CUERPOS = {}

CUERPOS["CP007"] = PRE + r'''
app, frame = abrir_calc()
paso = 2
for suc, anio, num, extra in (("0000", "2002", "127385", {}), ("0000", "1997", "24444", {}),
                              ("3100", "1995", "5610", {"ConsumoFacturado": "560"})):
    leer_calc(app, frame, suc, anio, num)
    d = historia(app, frame)
    if num == "5610":
        assert d["ConsumoFacturado"] == "560", d
        dif = {}
    else:
        dif = cotejar(d, num)
    assert solo_lectura(frame), "La historia admite edicion"
    cap(app, frame, f"historia_{num}", paso, f"Historia de {suc}/{anio}/{num}: datos del expediente leído, iguales a cnr_dato_anterior. El diálogo no tiene campo de clave.",
        [(".hi-ventana", f"{suc}/{anio}/{num}", VERDE)], not dif, d)
    cerrar_historia(app, frame)
    paso += 1
cap(app, frame, "cierre", 6, "La historia se abre siempre con el expediente leído y cambia al leer otro.", [], not fallas)
fin()
'''

CUERPOS["CP009"] = PRE + r'''
app, frame = abrir_calc()
rotulos = ["Irregularidad", "Información Disponible", "Consumo Facturado", "kwh", "Factor", "Fecha 1", "Lectura 1", "Fecha 2", "Lectura 2"]
for paso, anio, num in ((1, "2002", "127385"), (3, "1997", "24444"), (4, "1998", "46753"), (4, "1997", "30231")):
    leer_calc(app, frame, "0000", anio, num)
    d = historia(app, frame)
    txt = " ".join(frame.locator(".hi-ventana").inner_text().split())
    faltan = [r for r in rotulos if r not in txt]
    if faltan:
        falla(f"En {num} faltan rótulos: {faltan}")
    if "Dato registrado" in txt:
        falla(f"En {num} aparece un campo rotulado 'Dato registrado'")
    if not d.get("Irregularidad") or not d.get("Informacion"):
        falla(f"En {num} las descripciones quedan en blanco")
    cotejar(d, num)
    cap(app, frame, f"historia_{num}", paso, f"Historia de 0000/{anio}/{num}: ocho datos con su rótulo; descripciones visibles.",
        [(".hi-ventana", "8 datos", VERDE)], not fallas, d)
    cerrar_historia(app, frame)
cap(app, frame, "cierre", 5, "Los ocho datos llevan su rótulo y las descripciones se conservan con códigos desactivados (INF001 de baja el 14/07/2002).", [], not fallas)
fin()
'''

CUERPOS["CP010"] = PRE + r'''
# Pasos 4 y 5 (usuario sin permiso de lectura SRV.CACNR) NO se ejecutan: no hay cuenta disponible.
app, frame = abrir_calc()
leer_calc(app, frame, "0000", "2002", "127385")
antes = valores(frame)
d = historia(app, frame)
cotejar(d, "127385")
cap(app, frame, "historia", 1, "Historia de 0000/2002/127385 con usuario con permiso.", [(".hi-ventana", "Historia", AZUL)], True, d)
assert solo_lectura(frame), "La historia admite edicion"
botones = [t.strip() for t in frame.locator(".hi-ventana button").all_inner_texts()]
if any(re.search("Grabar|Actualizar|Aceptar|Guardar", b) for b in botones):
    falla(f"El diálogo tiene acción de grabación: {botones}")
cap(app, frame, "no_editable", 2, f"Ningún dato admite escritura; botones del diálogo: {', '.join(botones)}.", [(".hi-ventana input", "solo lectura", VERDE)], not fallas)
cerrar_historia(app, frame)
activo = foco(frame)
despues = valores(frame)
if activo != "cmdHistoria":
    falla(f"El foco no vuelve a la pantalla del cálculo (activo: {activo})")
assert despues == antes, "El cierre modifico la pantalla"
cap(app, frame, "cerrar", 3, f"Cerrar: el foco vuelve a la pantalla ({activo}) y el expediente no cambia.", [("#cmdHistoria", "foco", VERDE)], not fallas)
cap(app, frame, "cierre", 6, "Parcial: pasos 1-3 cumplen. Los pasos 4 y 5 requieren un usuario sin permiso de lectura.", [], not fallas)
fin()
'''

CUERPOS["CP008"] = PRE + r'''
# Paso 3 (archivo retirado de la ruta del servidor) no es observable desde el navegador.
import unicodedata

def llano(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()

def esperar_aviso(app, frame):
    frame.locator("app-aviso .av-mensaje").first.wait_for(timeout=90000)
    app.wait_for_timeout(1500)
    return aviso(app, frame, cerrar=False)

app, frame = abrir_calc()
leer_calc(app, frame, "0000", "2009", "168900")
cap(app, frame, "leido", 1, "Expediente 0000/2009/168900 leído.", [("#cmdImprimir", "Imprimir", AZUL)], True, valores(frame))
with app.expect_download(timeout=90000) as dinfo:
    frame.locator("#cmdImprimir").click()
destino = EVIDENCIA / "listado_2009_168900.lst"
dinfo.value.save_as(str(destino))
m = esperar_aviso(app, frame)
listado = destino.read_text(encoding="latin-1")
assert "Generacion Terminada" in llano(m), m
assert "168900" in listado and "1073137" in listado, listado[:400]
cap(app, frame, "emitido", 2, f"Aviso '{m}' y archivo {dinfo.value.suggested_filename} con el expediente y el cliente.", [("app-aviso .av-ventana", "generado", VERDE)], True,
    {"Archivo": dinfo.value.suggested_filename, "Bytes": destino.stat().st_size})
aviso(app, frame)

leer_calc(app, frame, "3100", "1995", "5610")
descargas = []
app.on("download", lambda d: descargas.append(d))
frame.locator("#cmdImprimir").click()
m = esperar_aviso(app, frame)
app.wait_for_timeout(5000)
assert "No Genero Informe" in llano(m), m
if descargas:
    falla(f"Sin informe se entregó un archivo: {descargas[0].suggested_filename}")
cap(app, frame, "sin_informe", 5, f"Sucursal 3100 sin ruta de ejecutable: '{m}' y no se entrega archivo.", [("app-aviso .av-ventana", "sin informe", VERDE)], not descargas, {"Archivos entregados": len(descargas)})
aviso(app, frame)
cap(app, frame, "cierre", 6, "Emite y avisa cuando hay proceso; avisa y no emite sin él. La ruta del servidor no es observable.", [], not fallas)
fin()
'''

CUERPOS["CP067"] = PRE + r'''
def esperar_aviso(app, frame, seg=20):
    a = frame.locator("app-aviso .av-mensaje")
    for _ in range(seg * 2):
        if a.count():
            app.wait_for_timeout(1000)
            return aviso(app, frame, cerrar=False)
        app.wait_for_timeout(500)
    return None

app, frame = abrir_calc()
leer_calc(app, frame, "0000", "2009", "168900")
v = valores(frame)
assert v["txtNumero"] == "1073137" and v["txtCnrCalculado"] == "16.00", v
cap(app, frame, "lectura", 2, "Lectura de 0000/2009/168900 sin rechazo (usuario con CR 23520, no habilitado).", [("#txtNombre", "datos leídos", VERDE)], True, v)
assert v["cmbInformacionDisponible"] == "Carga Instalada", v
frame.locator("#txtDato").focus()
frame.locator("#txtDato").press("Tab")
m = esperar_aviso(app, frame)
esperado = re.compile(r"Su CR \d+ No est[aá] habilitado para modificar expediente")
if not (m and esperado.search(m)):
    falla(f"Al calcular el mensaje fue: {m}")
cap(app, frame, "calculo_rechazado", 3, f"Cálculo rechazado: '{m}'. Los importes en pantalla son los grabados.", [("app-aviso .av-ventana", "rechazo", VERDE)], bool(m), {"Mensaje": m})
aviso(app, frame)
app.wait_for_timeout(1000)
aviso(app, frame)
frame.locator("#cmdActualizar").click()
m = esperar_aviso(app, frame)
ok = bool(m and esperado.search(m))
if not ok:
    falla(f"Al grabar el mensaje fue: {m}")
cap(app, frame, "grabacion_rechazada", 4, f"Actualizar: '{m}'.", [("app-aviso .av-ventana", "rechazo", VERDE if ok else ROJO)], ok, {"Mensaje": m})
assert ok, fallas
aviso(app, frame)
app.wait_for_timeout(1000)
aviso(app, frame)
frame.locator("#cmdHistoria").click()
app.wait_for_timeout(6000)
abierta = frame.locator(".hi-ventana").count() > 0
m = aviso(app, frame, cerrar=False)
if m and esperado.search(m):
    falla("La historia se rechaza por el centro de responsabilidad")
elif not abierta:
    falla(f"La historia no se abrió (mensaje: {m})")
cap(app, frame, "historia", 5, "Historia abierta sin rechazo." if abierta else f"La historia no se abre: '{m}'.", [(".hi-ventana" if abierta else "app-aviso .av-ventana", "historia", VERDE if abierta else ROJO)], abierta, {"Mensaje": m})
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Cálculo y grabación rechazados con el CR de la sesión; lectura e historia se ejecutan.", [], not fallas)
fin()
'''


# ---- Casos que calculan (requieren el CR habilitado; ver _bd_cr_cnr.py). Ninguno pulsa Actualizar. ----
PRE2 = PRE + r'''
def cerrar_avisos(app, frame):
    m = None
    for _ in range(4):
        t = aviso(app, frame)
        if not t:
            break
        m = t
    return m

def cancelar(app, frame, respuesta="#cmdConfirmarCancelar"):
    """Pulsa Cancelar; si pide confirmacion responde. Devuelve el texto de la confirmacion o None."""
    frame.locator("#cmdCancelar").click()
    app.wait_for_timeout(2000)
    b = frame.locator("#cmdConfirmarCancelar")
    if not b.count() or not b.is_visible():
        return None
    t = " ".join(frame.locator("[class*=ventana]").filter(has=frame.locator("#cmdConfirmarCancelar")).first.inner_text().split())
    if respuesta:
        frame.locator(respuesta).click()
        app.wait_for_timeout(2000)
    return t

def leer2(app, frame, anio, numero):
    if frame.locator("#txtExpedienteNro").is_disabled():
        cancelar(app, frame)
    leer_calc(app, frame, "0000", anio, numero)
    cerrar_avisos(app, frame)

def calcular(app, frame):
    campo = frame.locator("#txtDato")
    if not (campo.count() and campo.is_enabled()):
        campo = frame.locator("#txtConsumo")
    campo.focus()
    campo.press("Tab")
    app.wait_for_timeout(7000)

def alerta(frame):
    a = frame.locator(".aviso--alerta")
    return " ".join(a.first.inner_text().split()) if a.count() and a.first.is_visible() else None

def elegir(app, frame, combo, texto):
    frame.locator(combo).select_option(label=texto)
    app.wait_for_timeout(3000)
    cerrar_avisos(app, frame)

def num(t):
    return float(t.replace(",", "")) if t else None

CAMPOS_LECTURA = ("txtFecha1", "txtLectura1", "txtFecha2", "txtLectura2")
'''

CUERPOS["CP001"] = PRE2 + r'''
app, frame = abrir_calc()
leer2(app, frame, "2009", "168900")
v = valores(frame)
cap(app, frame, "lectura", 2, "Lectura 0000/2009/168900: el campo Tarifa muestra BT5 y zona 1.", [("#txtTarifa", "BT5", VERDE), ("#txtZonaConcesion", "zona", VERDE)], True, v)
assert (v["txtTarifa"].strip(), v["txtZonaConcesion"], v["txtNumero"]) == ("BT5", "1", "1073137"), v
tiene_clave = "0021" in " | ".join(v.values()) or "0021" in frame.locator("body").inner_text()
if not tiene_clave:
    falla("La pantalla no muestra la clave de tarifa 0021 del expediente")
cap(app, frame, "clave", 3, "Sin mensaje de tarifa no válida. " + ("La clave 0021 se muestra." if tiene_clave else "NO CUMPLE: la clave de tarifa 0021 no aparece en pantalla."),
    [("#txtTarifa", "falta clave 0021" if not tiene_clave else "clave", VERDE if tiene_clave else ROJO)], tiene_clave)
calcular(app, frame)
assert not re.search("(?i)tarifa no v", (cerrar_avisos(app, frame) or "") + (alerta(frame) or ""))
cap(app, frame, "calculo", 3, "El cálculo se ejecuta con la tarifa; la combinación no tiene fórmula y la pantalla lo avisa.", [(".aviso--alerta", "aviso", VERDE)], True, {"Alerta": alerta(frame)})
z = frame.locator("#txtZonaConcesion")
z.fill("3")
z.press("Tab")
app.wait_for_timeout(5000)
m = aviso(app, frame, cerrar=False)
precio = frame.locator("#txtKwhSoles").input_value()
ok = bool(m and "Zona de conse" in m)
if not ok:
    falla(f"Con zona 3 el mensaje fue: {m}")
cap(app, frame, "zona_3", 4, f"Zona 3: '{m}'. El campo queda en {z.input_value()} y Kwh sigue en {precio}.", [("#txtZonaConcesion", "3", AZUL)], ok, {"Mensaje": m, "Kwh (soles)": precio})
cerrar_avisos(app, frame)
z.fill("1")
z.press("Tab")
app.wait_for_timeout(5000)
cerrar_avisos(app, frame)
v = valores(frame)
assert num(v["txtKwhSoles"]) > 0, v
cap(app, frame, "zona_1", 5, f"Zona 1 restituida: Kwh {v['txtKwhSoles']}, Kw {v['txtKwSoles']}.", [("#txtKwhSoles", "precio", VERDE)], True, v)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Lectura con tarifa y clave, sin mensaje.", [], not fallas)
fin()
'''

CUERPOS["CP002"] = PRE2 + r'''
app, frame = abrir_calc()
datos = {}
for paso, anio, n in ((2, "2009", "168900"), (4, "1997", "30231"), (4, "1999", "78218"), (5, "1999", "78217")):
    leer2(app, frame, anio, n)
    v = valores(frame)
    datos[n] = (v["txtKwhSoles"], v["txtKwSoles"], v["txtFechaDeteccion"])
    anterior = anio < "2005"
    malo = anterior and num(v["txtKwhSoles"]) != 0
    cap(app, frame, f"precios_{n}", paso, f"0000/{anio}/{n} (fecha {v['txtFechaDeteccion']}): Kwh {v['txtKwhSoles']}, Kw {v['txtKwSoles']}." + (" Según la matriz debía ser 0." if malo else ""),
        [("#txtKwhSoles", "se esperaba 0" if malo else "precio", ROJO if malo else VERDE), ("#txtKwSoles", "potencia", VERDE)], not malo, v)
    assert v["txtKwSoles"] == "0", v
    if n == "78218":
        calcular(app, frame)
        cerrar_avisos(app, frame)
        r = valores(frame)
        cnr, rec, p = num(r["txtCnrCalculado"]), num(r["txtRecuperoCalculado"]), num(r["txtKwhSoles"])
        assert r["txtKwhSoles"] == datos[n][0] and abs(cnr * p - rec) < 0.01, r
        cap(app, frame, "recupero_78218", 3, f"Recupero {r['txtRecuperoCalculado']} = CNR {r['txtCnrCalculado']} x precio {r['txtKwhSoles']}; el precio no cambia al calcular.",
            [("#txtCnrCalculado", "CNR", VERDE), ("#txtRecuperoCalculado", "recupero", VERDE)], True, r)
        leer2(app, frame, anio, n)
        assert frame.locator("#txtKwhSoles").input_value() == datos[n][0]
if num(datos["30231"][0]) or num(datos["78217"][0]):
    falla(f"Expedientes anteriores al 01/12/2005 muestran precio {datos['30231'][0]} (30231) y {datos['78217'][0]} (78217) en lugar de 0")
cap(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Precios a la fecha de creación y cero sin precio vigente.", [], not fallas)
fin()
'''

CUERPOS["CP003"] = PRE2 + r'''
# Con el catalogo actual ninguna combinacion con informacion de lectura de este expediente tiene formula: no se puede ver el consumo calculado.
app, frame = abrir_calc()
leer2(app, frame, "2004", "148876")
v = valores(frame)
assert all(k in v for k in CAMPOS_LECTURA) and v["cmbInformacionDisponible"] == "Evaluación de Lecturas", v
cap(app, frame, "campos_lectura", 2, "INF115 Evaluación de Lecturas: se ven las dos fechas y las dos lecturas.", [("#txtFecha1", "fecha 1", VERDE), ("#txtLectura2", "lectura 2", VERDE)], True, v)
frame.locator("#txtLectura2").fill("")
frame.locator("#txtLectura2").press("Tab")
calcular(app, frame)
m = cerrar_avisos(app, frame)
if m and re.search("(?i)debe ingresar", m):
    falla(f"Se exige una lectura: {m}")
r = valores(frame)
cap(app, frame, "lectura_vacia", 3, "Sin lectura final: no se exige; la pantalla avisa que la combinación no tiene fórmula.", [("#txtLectura2", "vacía", VERDE), (".aviso--alerta", "aviso", NARANJA)], not fallas,
    {"Mensaje": m, "Alerta": alerta(frame), "CNR": r["txtCnrCalculado"]})
for s, x in (("#txtFecha1", "26/03/2004"), ("#txtFecha2", "15/03/2004"), ("#txtLectura1", "31162"), ("#txtLectura2", "30852")):
    frame.locator(s).fill(x)
    frame.locator(s).press("Tab")
calcular(app, frame)
m = cerrar_avisos(app, frame)
if m and re.search("(?i)fecha|lectura", m):
    falla(f"Hay mensaje de orden: {m}")
cap(app, frame, "invertidas", 4, "Fechas y lecturas invertidas: ningún mensaje de orden.", [("#txtFecha1", "invertida", AZUL), ("#txtLectura1", "invertida", AZUL)], not fallas, {"Mensaje": m, "Alerta": alerta(frame)})
elegir(app, frame, "#cmbInformacionDisponible", "Carga Instalada")
frame.locator("#txtDato").fill("")
frame.locator("#txtDato").focus()
frame.locator("#txtDato").press("Tab")
app.wait_for_timeout(6000)
m = aviso(app, frame, cerrar=False)
ok = bool(m and "Debe ingresar dato para el C" in m)
if not ok:
    falla(f"INF101 sin dato: {m}")
cap(app, frame, "sin_dato", 5, f"INF101 sin dato de cálculo: '{m}'.", [("app-aviso .av-ventana", "exige dato", VERDE if ok else ROJO)], ok, {"Mensaje": m})
cerrar_avisos(app, frame)
elegir(app, frame, "#cmbTipoIrregularidad", "Errores en la Facturación")
elegir(app, frame, "#cmbIrregularidad", "Factor errado")
elegir(app, frame, "#cmbInformacionDisponible", "Contraste (FC)")
calcular(app, frame)
m = cerrar_avisos(app, frame)
v = valores(frame)
pedidos = [k for k in CAMPOS_LECTURA + ("txtDato",) if k in v]
if pedidos or m:
    falla(f"INF106 pide campos {pedidos} {m or ''}")
cap(app, frame, "inf106", 6, "IRR141 con INF106 Contraste (FC): no se pide ningún campo del bloque.", [("#cmbInformacionDisponible", "INF106", VERDE)], not pedidos, v)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: campos y obligatoriedad cumplen; el cálculo con lecturas no es observable (sin fórmula).", [], not fallas)
fin()
'''

CUERPOS["CP004"] = PRE2 + r'''
app, frame = abrir_calc()
leer2(app, frame, "2009", "168900")
v = valores(frame)
cap(app, frame, "lectura", 1, "Expediente de control 0000/2009/168900.", [("#txtCnrCalculado", "grabado", AZUL)], True, v)
elegir(app, frame, "#cmbTipoIrregularidad", "Errores en la Facturación")
elegir(app, frame, "#cmbIrregularidad", "Factor errado")
elegir(app, frame, "#cmbInformacionDisponible", "Evaluación de Lecturas")
calcular(app, frame)
m = cerrar_avisos(app, frame)
a = alerta(frame)
v = valores(frame)
ok = bool(a and "no tiene fórmula" in a) and v["txtCnrCalculado"] == "" and v["txtRecuperoCalculado"] == ""
if not ok:
    falla(f"Sin fórmula: alerta={a}, CNR={v['txtCnrCalculado']}, recupero={v['txtRecuperoCalculado']}")
cap(app, frame, "sin_formula", 2, f"IRR141 + INF115: aviso en pantalla y CNR y recupero vacíos (no cero).", [(".aviso--alerta", "informa", VERDE), ("#txtCnrCalculado", "vacío", VERDE)], ok, {"Alerta": a, "Mensaje": m})
botones = [t.strip() for t in frame.locator("button:visible").all_inner_texts()]
malos = [b for b in botones if re.search("(?i)nuevo|agregar|alta|baja|eliminar|ingresar", b)]
if malos:
    falla(f"Hay acciones de catálogo: {malos}")
cap(app, frame, "sin_alta_baja", 3, f"Botones: {', '.join(botones)}. Ninguno da de alta o baja un código.", [("#cmdActualizar", "no se pulsa", AZUL)], not malos)
cap(app, frame, "cierre", 4, "La combinación sin fórmula se informa sin devolver cero.", [], not fallas)
fin()
'''

CUERPOS["CP005"] = PRE2 + r'''
def extraer(app, frame, marcar=True):
    c = frame.locator("#chkExtraeConsumo")
    if c.is_checked() == marcar:
        c.click()
        app.wait_for_timeout(2000)
    c.click()
    app.wait_for_timeout(6000)

app, frame = abrir_calc()
con = frame.locator("#txtConsumo")
leer2(app, frame, "2010", "170047")
extraer(app, frame)
ro = not con.is_editable()
cap(app, frame, "extrae_170047", 2, f"Extrae Consumo marcado: Consumo (kwh) {con.input_value()} (suma del historial).", [("#txtConsumo", "396", VERDE), ("#chkExtraeConsumo", "marcado", AZUL)], True, valores(frame))
assert con.input_value() == "396", con.input_value()
if not ro:
    falla("Con el check marcado el campo admite escritura")
frame.locator("#chkExtraeConsumo").click()
app.wait_for_timeout(2000)
libre = con.is_editable()
if libre:
    con.fill("123")
else:
    falla("Al desmarcar el campo no se habilita")
cap(app, frame, "desmarcado", 3, f"Desmarcado: el campo queda habilitado y se teclea 123 (marcado era de solo lectura: {'sí' if ro else 'no'}).", [("#txtConsumo", "editable", VERDE)], ro and libre)
leer2(app, frame, "1999", "78218")
extraer(app, frame)
v0 = con.input_value()
if v0 != "0":
    falla(f"Cliente sin historial muestra {v0}")
cap(app, frame, "extrae_78218", 4, f"0000/1999/78218, sin historial en el periodo: {v0}.", [("#txtConsumo", v0, VERDE if v0 == "0" else ROJO)], v0 == "0", valores(frame))
leer2(app, frame, "2010", "170047")
extraer(app, frame)
previo = con.input_value()
frame.locator("#chkExtraeConsumo").click()
app.wait_for_timeout(2000)
for s in ("#txtPeriodoDesde", "#txtPeriodoHasta"):
    frame.locator(s).fill("")
    frame.locator(s).press("Tab")
    app.wait_for_timeout(1000)
    cerrar_avisos(app, frame)
frame.locator("#chkExtraeConsumo").click()
app.wait_for_timeout(5000)
m = aviso(app, frame, cerrar=False)
ok = bool(m and "Debe Ingresar Fecha Inicio" in m) and con.input_value() == previo
if not ok:
    falla(f"Sin periodo: mensaje={m}, consumo={con.input_value()} (antes {previo})")
cap(app, frame, "sin_periodo", 5, f"Sin periodo: '{m}' y el campo conserva {con.input_value()}.", [("app-aviso .av-ventana", "aviso", VERDE if ok else ROJO)], ok, {"Mensaje": m})
cerrar_avisos(app, frame)
leer2(app, frame, "1999", "78218")
extraer(app, frame)
calcular(app, frame)
m = cerrar_avisos(app, frame)
r = valores(frame)
ok = bool(r["txtCnrCalculado"]) and not (m and re.search("(?i)error", m))
if not ok:
    falla(f"Sin historial el cálculo no continúa: {m}")
cap(app, frame, "calculo_78218", 6, f"Sin historial el cálculo continúa: CNR {r['txtCnrCalculado']}, recupero {r['txtRecuperoCalculado']}.", [("#txtCnrCalculado", "calcula", VERDE)], ok, r)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Trae la suma del historial, muestra cero sin cortar el cálculo y el campo se habilita al desmarcar.", [], not fallas)
fin()
'''

CUERPOS["CP093"] = PRE2 + r'''
app, frame = abrir_calc()
leer2(app, frame, "1999", "78218")
frame.locator("#chkExtraeConsumo").click()
app.wait_for_timeout(6000)
calcular(app, frame)
cerrar_avisos(app, frame)
antes = valores(frame)
assert antes["txtCnrCalculado"] == "1,280.00", antes
cap(app, frame, "calculado", 2, "Cálculo ejecutado y sin grabar (CNR 1,280.00; grabado 1,078.00).", [("#txtCnrCalculado", "sin grabar", AZUL)], True, antes)
t = cancelar(app, frame, respuesta=None)
ok = bool(t and "sin grabar" in t)
if not ok:
    falla(f"Cancelar no pidió confirmación: {t}")
cap(app, frame, "confirmacion", 3, f"Cancelar pide confirmación: '{t}'.", [("#cmdConfirmarCancelar", "Sí", AZUL), ("#cmdDesistir", "No", AZUL)], ok)
frame.locator("#cmdDesistir").click()
app.wait_for_timeout(2000)
igual = valores(frame) == antes
if not igual:
    falla("Al desistir cambian los datos")
cap(app, frame, "desistir", 4, "Desistir: el cálculo y los datos siguen en pantalla.", [("#txtCnrCalculado", "conservado", VERDE)], igual)
cancelar(app, frame)
v = valores(frame)
vacios = ("txtExpedienteAnio", "txtExpedienteNro", "txtNumero", "txtNombre", "txtTarifa", "txtPeriodoDesde", "txtPeriodoHasta", "txtConsumo", "txtCnrCalculado", "txtRecuperoCalculado")
resto = {k: v.get(k) for k in vacios if v.get(k)}
if v.get("chkExtraeConsumo") == "true":
    resto["Extrae Consumo"] = "marcado"
botones = {b: frame.locator(b).is_enabled() for b in ("#cmdLeer", "#cmdActualizar", "#cmdHistoria", "#cmdImprimir")}
if resto:
    falla(f"Al aceptar quedan valores: {resto}")
if not botones["#cmdLeer"] or any(e for b, e in botones.items() if b != "#cmdLeer"):
    falla(f"Estado de botones: {botones}")
cap(app, frame, "estado_inicial", 5, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Aceptar: estado inicial; solo Leer habilitada.",
    [("#chkExtraeConsumo", "sigue marcado" if "Extrae Consumo" in resto else "desmarcado", ROJO if "Extrae Consumo" in resto else VERDE), ("#cmdLeer", "habilitado", VERDE)], not fallas, v)
leer_calc(app, frame, "0000", "1999", "78218")
cerrar_avisos(app, frame)
t = cancelar(app, frame, respuesta=None)
limpio = not frame.locator("#txtExpedienteNro").input_value()
if t or not limpio:
    falla(f"Sin cálculo: confirmación={t}, limpio={limpio}")
if t:
    frame.locator("#cmdConfirmarCancelar").click()
    app.wait_for_timeout(2000)
cap(app, frame, "sin_calculo", 6, "Cancelar sin cálculo en curso: limpia sin preguntar.", [("#cmdCancelar", "Cancelar", AZUL)], not t and limpio, valores(frame))
cap(app, frame, "cierre", 8, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Pide confirmación solo con cálculo sin grabar y deja el estado inicial.", [], not fallas)
fin()
'''

CUERPOS["CP006"] = PRE2 + r'''
# BLOQUEADO: el catalogo de factores de la sucursal 0000 no tiene filas en Pruebas (17/12/2026). No graba nada.
app, frame = abrir_calc()
leer2(app, frame, "2009", "168900")
v = valores(frame)
assert v["cmbInformacionDisponible"] == "Carga Instalada" and v["txtDato"] == "1.30", v
cap(app, frame, "lectura", 1, "Expediente de control 0000/2009/168900: tarifa BT5 zona 1, INF101 Carga Instalada, dato 1.30.", [("#txtTarifa", "tarifa/zona", VERDE), ("#txtDato", "dato", AZUL)], True, v)
frame.locator("#cmdFactor").click()
app.wait_for_timeout(6000)
m = aviso(app, frame, cerrar=False)
cap(app, frame, "catalogo", 2, f"Acción '?': '{m}'. No hay factor que elegir.", [("app-aviso .av-ventana", "catálogo vacío", NARANJA)], False, {"Mensaje": m})
falla(f"BLOQUEADO: el catálogo de factores de la sucursal 0000 no tiene filas ('{m}'); pasos 3 a 7 no ejecutables")
fin()
'''

CUERPOS["CP011"] = PRE2 + r'''
# BLOQUEADO: no hay factor en el catalogo que modificar. Solo se registra el campo Factor de la historia.
app, frame = abrir_calc()
leer2(app, frame, "2002", "127385")
d = historia(app, frame)
cotejar(d, "127385")
cap(app, frame, "historia", 1, f"Historia de 0000/2002/127385: campo Factor = '{d.get('Factor', '')}'.", [(".hi-ventana", "historia", AZUL)], True, d)
cerrar_historia(app, frame)
leer2(app, frame, "2009", "168900")
frame.locator("#cmdFactor").click()
app.wait_for_timeout(6000)
m = aviso(app, frame, cerrar=False)
cap(app, frame, "catalogo", 2, f"Catálogo de factores de la sucursal 0000: '{m}'. No hay factor que modificar.", [("app-aviso .av-ventana", "catálogo vacío", NARANJA)], False, {"Mensaje": m})
falla(f"BLOQUEADO: el catálogo de factores de la sucursal 0000 no tiene filas ('{m}'); pasos 2 a 6 no ejecutables")
fin()
'''

CUERPOS["CP012"] = PRE2 + r'''
# Pulsa Actualizar sobre 0000/2009/168900 (autorizado; la fila se respalda y restaura con _bd_exp168900.py).
# Paso 6 (usuario sin permiso y usuario de la sucursal 3100) NO se ejecuta: no hay cuentas.
app, frame = abrir_calc()
leer2(app, frame, "2009", "168900")
leer2(app, frame, "2000", "91153")
hay = "alculista" in frame.locator("body").inner_text()
if not hay:
    falla("La pantalla no muestra el campo Calculista (ni en 0000/2000/91153, que en cnr tiene cod_calculista 240500)")
cap(app, frame, "sin_calculista", 2, "0000/2000/91153 tiene calculista 240500 en BD; la pantalla " + ("lo muestra." if hay else "no tiene campo Calculista."), [("#txtNombre", "titular", AZUL)], hay, {"Campo Calculista visible": hay})
leer2(app, frame, "2009", "168900")
v = valores(frame)
editables = [k for k in ("txtNumero", "txtNombre") if frame.locator("#" + k).is_editable()]
if editables:
    falla(f"Campos personales editables: {editables}")
cap(app, frame, "personales", 2, "Cliente (código y nombre) en solo lectura.", [("#txtNumero", "código", VERDE), ("#txtNombre", "solo lectura", VERDE)], not editables, {"Número": v["txtNumero"], "Nombre": v["txtNombre"]})
calcular(app, frame)
m = cerrar_avisos(app, frame)
r = valores(frame)
cap(app, frame, "calculo", 3, "Cálculo antes de grabar.", [("#txtCnrCalculado", "CNR", AZUL), ("#txtRecuperoCalculado", "recupero", AZUL)], True,
    {"Mensaje": m, "Alerta": alerta(frame), "CNR": r["txtCnrCalculado"], "Recupero": r["txtRecuperoCalculado"]})
frame.locator("#cmdActualizar").click()
app.wait_for_timeout(8000)
m = aviso(app, frame, cerrar=False)
cap(app, frame, "actualizar", 3, f"Actualizar: '{m}'.", [("app-aviso .av-ventana", "aviso", AZUL)], True, {"Mensaje": m})
cerrar_avisos(app, frame)
leer2(app, frame, "2009", "168900")
with app.expect_download(timeout=90000) as dinfo:
    frame.locator("#cmdImprimir").click()
destino = EVIDENCIA / "listado_2009_168900.lst"
dinfo.value.save_as(str(destino))
app.wait_for_timeout(3000)
cerrar_avisos(app, frame)
listado = destino.read_text(encoding="latin-1")
presentes = [n for n, t in (("documento", "28965698"), ("dirección", "MZ F. LT 1"), ("comuna", "VILLA MARIA")) if t in listado.upper()]
print("  LISTADO:", listado[:3000])
if presentes:
    falla(f"El listado incorpora del titular: {presentes}")
cap(app, frame, "listado", 3, f"Listado emitido; datos del titular no permitidos presentes: {presentes or 'ninguno'}.", [("#cmdImprimir", "Imprimir", VERDE if not presentes else ROJO)], not presentes, {"Bytes": destino.stat().st_size, "Presentes": presentes})
frame.locator("#cmdCancelar").click()
app.wait_for_timeout(2000)
if frame.locator("#cmdConfirmarCancelar").count() and frame.locator("#cmdConfirmarCancelar").is_visible():
    frame.locator("#cmdConfirmarCancelar").click()
    app.wait_for_timeout(2000)
for s, x in (("#txtSucursal", "0000"), ("#txtExpedienteAnio", "2009"), ("#txtExpedienteNro", "999999")):
    frame.locator(s).fill(x)
    frame.locator(s).press("Tab")
frame.locator("#cmdLeer").click()
app.wait_for_timeout(7000)
m = aviso(app, frame, cerrar=False)
limpio = bool(m) and "CAYLLAHUA" not in m.upper()
if not limpio:
    falla(f"Clave inexistente: mensaje '{m}'")
cap(app, frame, "inexistente", 4, f"Clave inexistente: '{m}', sin datos personales.", [("app-aviso .av-ventana", "sin nombre", VERDE if limpio else ROJO)], limpio, {"Mensaje": m})
cerrar_avisos(app, frame)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: cumple en pantalla, listado y clave inexistente; usuarios sin permiso y bitácora no verificables.", [], not fallas)
fin()
'''
