"""RF-02: casos de solo consulta (CP019, CP021, CP025, CP026, CP031, CP096). Ninguno graba.
La matriz usa 0000/2005/153316 con 3 medidores y 1 artefacto; en Pruebas no los tiene (BD, 17/12/2026),
asi que se usan 0000/2003/142942 (medidores) y 0000/1996/12252, 1998/47426, 2001/116685 (artefactos)."""
from casos_expedientes import PRE as _BASE

PRE = _BASE + r'''
def pulsar(app, frame, ident, seg=4.5):
    frame.locator("#" + ident).click()
    app.wait_for_timeout(int(seg * 1000))

def grilla(frame, ventana=".mx-ventana"):
    return frame.locator(ventana + " tbody tr").evaluate_all("""rs => rs.map(r => [...r.cells].map(c => {const i = c.querySelector('input,select');
        return i ? (i.type === 'checkbox' || i.type === 'radio' ? String(i.checked) : i.value.trim()) : c.innerText.trim()}))""")

def medidores(frame):
    return [(f[0], f[1], f[2], f[-1]) for f in grilla(frame) if len(f) > 5 and f[0]]

def artefactos(frame):
    return [(f[0], f[4]) for f in grilla(frame) if len(f) > 5 and f[0]]

MED_142942 = [("529479", "FAE", "M", "false"), ("2545274", "SCH", "M", "false"), ("2583652", "SMS", "M", "true")]
'''

CUERPOS = {}

CUERPOS["CP019"] = PRE + r'''
app, frame = abrir_exp()
paso = 1
for anio, num, extra in (("2005", "153316", ()), ("2009", "168900", ("5,11",))):
    leer_exp(app, frame, "0000", anio, num)
    aviso(app, frame)
    antes = valores(frame)
    datos = {"Cliente": antes["txtNumero"], "Acta": antes.get("txtNroActa"), "Monto facturado": antes.get("txtMontoFacturado"), "Recupero": antes.get("txtRecuperoCalculado")}
    cap(app, frame, f"leido_{num}", paso, f"Expediente 0000/{anio}/{num} leído.", [("#cmdImprimir", "Imprimir", AZUL)], True, datos)
    with app.expect_download(timeout=90000) as dinfo:
        frame.locator("#cmdImprimir").click()
    destino = EVIDENCIA / f"listado_{anio}_{num}.lst"
    dinfo.value.save_as(str(destino))
    app.wait_for_timeout(3000)
    m = aviso(app, frame, cerrar=False)
    texto = destino.read_text(encoding="latin-1")
    print(f"  LISTADO {num}:\n{texto[:2500]}")
    faltan = [x for x in (num, antes["txtNumero"], antes.get("txtNroActa") or "") + extra if x and x not in texto]
    ok = not faltan and bool(m) and "Terminada" in m
    if not ok:
        falla(f"Listado de {num}: faltan {faltan}, aviso '{m}'")
    cap(app, frame, f"emitido_{num}", paso + 1, f"Aviso '{m}'; archivo {dinfo.value.suggested_filename} " + (f"sin {faltan}." if faltan else "con la clave, el cliente y el acta de la pantalla."),
        [("app-aviso .av-ventana", "generado", VERDE if ok else ROJO)], ok, {"Archivo": dinfo.value.suggested_filename, "Faltan": faltan, **datos})
    aviso(app, frame)
    leer_exp(app, frame, "0000", anio, num)
    aviso(app, frame)
    dif = {k: (v, valores(frame).get(k)) for k, v in antes.items() if valores(frame).get(k) != v}
    if dif:
        falla(f"Al volver a leer {num} cambian campos: {dif}")
    paso += 2
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: emite con aviso y no altera el expediente; usuario sin permiso no probado.", [], not fallas)
fin()
'''

CUERPOS["CP021"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "2003", "142942")
aviso(app, frame)
pulsar(app, frame, "cmdMedidores")
f = medidores(frame)
if f != MED_142942:
    falla(f"Grilla de 142942 distinta de medcnr: {f}")
cap(app, frame, "con_medidores", 2, "142942: cabecera y 3 medidores iguales a medcnr, principal SMS.", [(".mx-ventana tbody", "medcnr", VERDE)], f == MED_142942, {"Filas": f})
pulsar(app, frame, "cmdMedidoresCerrar", 2)
leer_exp(app, frame, "0000", "2005", "153316")
aviso(app, frame)
pulsar(app, frame, "cmdMedidores")
f = medidores(frame)
ok = f == [("1228358", "GAN", "M", "false")]
if not ok:
    falla(f"Sin medidores en medcnr, la grilla muestra {f}")
cap(app, frame, "sin_medidores", 4, "153316 (sin filas en medcnr): carga el medidor 1228358 GAN del cliente 1041300.", [(".mx-ventana tbody", "del cliente", VERDE)], ok, {"Filas": f})
pulsar(app, frame, "cmdMedidoresCerrar", 2)
cap(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Con medidores carga los suyos; sin ellos, los del cliente.", [], not fallas)
fin()
'''

CUERPOS["CP025"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "2003", "142942")
aviso(app, frame)
pulsar(app, frame, "cmdMedidores")
original = grilla(frame)
cap(app, frame, "abierto", 1, "Diálogo de medidores de 142942 con sus 3 filas.", [(".mx-ventana tbody", "original", AZUL)], True, {"Filas": medidores(frame)})
celda = frame.locator(".mx-ventana tbody tr").nth(1).locator("td").nth(6).locator("input")
celda.fill("99")
celda.press("Tab")
app.wait_for_timeout(2000)
aviso(app, frame)
pulsar(app, frame, "cmdMedidoresCerrar", 3)
boton = frame.locator("#cmdMedidoresCerrarSinGrabar")
pide = boton.count() and boton.is_visible()
if not pide:
    falla("Cerrar con cambios no pide confirmación")
cap(app, frame, "confirmacion", 2, "Lectura del medidor 529479 cambiada a 99: al cerrar pide confirmación.", [("#cmdMedidoresCerrarSinGrabar", "confirmación", VERDE)], bool(pide))
if pide:
    pulsar(app, frame, "cmdMedidoresCerrarSinGrabar", 2)
pulsar(app, frame, "cmdMedidores")
ahora = grilla(frame)
if ahora != original:
    falla("Los cambios descartados siguen en la grilla")
cap(app, frame, "reabierto", 3, "Al volver a abrir, la grilla tiene los valores originales.", [(".mx-ventana tbody", "sin el 99", VERDE if ahora == original else ROJO)], ahora == original, {"Filas": medidores(frame)})
pulsar(app, frame, "cmdMedidoresCerrar", 3)
pide = boton.count() and boton.is_visible()
abierto = frame.locator("#cmdMedidoresCerrar").count()
if pide or abierto:
    falla(f"Cerrar sin cambios: confirmación={bool(pide)}, diálogo abierto={bool(abierto)}")
cap(app, frame, "sin_cambios", 4, "Sin modificar nada, el cierre es inmediato.", [("#cmdMedidores", "cerrado", VERDE)], not (pide or abierto))
cap(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Con cambios confirma y descarta; sin cambios cierra de inmediato.", [], not fallas)
fin()
'''

CUERPOS["CP026"] = PRE + r'''
app, frame = abrir_exp()
CASOS = (("1996", "12252", [("015", "0"), ("022", "0"), ("024", "0"), ("027", "0")], "0", 1),
         ("1998", "47426", [("010", "8"), ("011", "10")], "0", 3),
         ("2001", "116685", [("015", "5")], "900", 3),
         ("1997", "30231", [], "0", 4))
for anio, num, esperado, total, paso in CASOS:
    leer_exp(app, frame, "0000", anio, num)
    aviso(app, frame)
    pulsar(app, frame, "cmdArtefactos")
    f = artefactos(frame)
    t = frame.locator("#txtTotalKwh").input_value()
    ok = sorted(f) == sorted(esperado) and t.split(".")[0].replace(",", "") == total
    if not ok:
        falla(f"{num}: filas {f}, total {t}; esperado {esperado}, total {total}")
    cap(app, frame, f"artefactos_{num}", paso, f"0000/{anio}/{num}: {len(f)} artefacto(s), Total KWH {t} (cnr.consumo_pot_ins {total}).",
        [(".mx-ventana tbody", "artecnr", VERDE if ok else ROJO), ("#txtTotalKwh", "total", VERDE if ok else ROJO)], ok, {"Filas (código, cantidad)": f, "Total KWH": t})
    pulsar(app, frame, "cmdArtefactosCerrar", 2)
    assert frame.locator("#cmdArtefactosCerrar").count() == 0, "El diálogo no cerró"
cap(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Con artefactos carga grilla y total; sin ellos, grilla vacía y total cero.", [], not fallas)
fin()
'''

CUERPOS["CP031"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "2005", "153316")
aviso(app, frame)
pulsar(app, frame, "cmdArtefactos")
frame.locator("#txtArtefactoCodigo0").dblclick()
frame.locator("#txtConsultaArtefactoTexto").wait_for(timeout=20000)
app.wait_for_timeout(3000)
sig = frame.locator("#cmdConsultaArtefactoSiguiente")

def buscar(texto):
    frame.locator("#txtConsultaArtefactoTexto").fill(texto)
    pulsar(app, frame, "cmdConsultaArtefactoLeer")
    return [(f[0], f[1]) for f in grilla(frame, ".mx-ventana--consulta") if len(f) > 2]

cap(app, frame, "consulta", 1, "Consulta de Artefactos abierta desde una fila de la grilla.", [(".mx-ventana--consulta", "consulta", AZUL)], True)
f = buscar("Focos")
ok = [c for c, _ in f] == ["012", "013", "014", "015"]
if not ok:
    falla(f"'Focos' devuelve {f}")
cap(app, frame, "focos", 2, "'Focos' devuelve 012, 013, 014 y 015, en orden de código.", [(".mx-ventana--consulta tbody", "4 focos", VERDE)], ok, {"Filas": f})
f = buscar("a")
codigos = [c for c, _ in f]
if len(codigos) != len(set(codigos)):
    falla(f"Códigos repetidos: {codigos}")
cap(app, frame, "amplia", 3, f"Búsqueda amplia: {len(f)} filas en una sola página; Siguiente deshabilitado desde el inicio.", [("#cmdConsultaArtefactoSiguiente", "deshabilitado" if sig.is_disabled() else "habilitado", NARANJA)], True,
    {"Filas": len(f), "Primera": f[0], "Última": f[-1], "Siguiente deshabilitado": sig.is_disabled()})
frame.locator("#txtConsultaArtefactoTexto").fill("zzz")
frame.locator("#cmdConsultaArtefactoLeer").click()
app.wait_for_timeout(4000)
m = aviso(app, frame, cerrar=False)
libre = frame.locator("#txtConsultaArtefactoTexto").is_editable()
ok = bool(m) and libre
if not ok:
    falla(f"Sin coincidencias: aviso={m}, campo editable={libre}")
cap(app, frame, "sin_resultados", 6, f"'zzz': '{m}'; el campo queda editable.", [("app-aviso .av-ventana", "informa", VERDE if ok else ROJO)], ok, {"Mensaje": m})
aviso(app, frame)
pulsar(app, frame, "cmdConsultaArtefactoCerrar", 2)
pulsar(app, frame, "cmdArtefactosCerrar", 2)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: búsqueda y sin coincidencias cumplen; la paginación no es observable (catálogo en una página).", [], not fallas)
fin()
'''

CUERPOS["CP096"] = PRE + r'''
app, frame = abrir_exp()
ACCIONES = (("cmdCalculoCnr", "Cálculo CNR"), ("cmdMedidores", "Medidores"), ("cmdArtefactos", "Artefactos"), ("cmdBuscarExpediente", "Consulta de expedientes"))
abiertas = []
for modo, radio in (("Nuevo Expediente", "rdoNuevo"), ("Consulta de Expediente", "rdoConsulta")):
    frame.locator("#" + radio).click()
    app.wait_for_timeout(1500)
    for ident, nombre in ACCIONES:
        pulsar(app, frame, ident)
        m = aviso(app, frame, cerrar=False)
        abre = frame.locator(".mx-ventana").count() > 0 and not m
        ok = bool(m) and "Debe leer el expediente" in m
        if not ok:
            abiertas.append(f"{nombre} ({modo})")
        cap(app, frame, f"{radio}_{ident}", 1, f"{modo}, sin expediente, {nombre}: " + (f"'{m}'." if m else "se abre la pantalla sin informar." if abre else "sin respuesta."),
            [("app-aviso .av-ventana", "informa", VERDE)] if m else [(".mx-ventana", "se abre sin expediente", ROJO)], ok, {"Mensaje": m, "Ventana abierta": abre})
        aviso(app, frame)
        if frame.locator("#cmdConsultaCerrar").count():
            pulsar(app, frame, "cmdConsultaCerrar", 2)
if abiertas:
    falla(f"Sin expediente leído no informan: {abiertas}")
leer_exp(app, frame, "0000", "2005", "153316")
aviso(app, frame)
n = len(app.context.pages)
pulsar(app, frame, "cmdCalculoCnr", 15)
assert len(app.context.pages) == n + 1, "El cálculo no abrió una pestaña"
calc = app.context.pages[-1]
cf = calc.main_frame
clave = {i: cf.locator("#" + i).input_value() for i in ("txtSucursal", "txtExpedienteAnio", "txtExpedienteNro", "txtNumero")}
ok = (clave["txtSucursal"], clave["txtExpedienteAnio"], clave["txtExpedienteNro"]) == ("0000", "2005", "153316")
if not ok:
    falla(f"Cálculo abre con {clave}")
cap(calc, cf, "calculo", 2, "Cálculo CNR abre con la clave del expediente leído.", [("#txtExpedienteNro", "clave", VERDE if ok else ROJO)], ok, clave)
calc.close()
app.wait_for_timeout(1500)
for ident, nombre, cerrar, paso in (("cmdMedidores", "Medidores", "cmdMedidoresCerrar", 3), ("cmdArtefactos", "Artefactos", "cmdArtefactosCerrar", 4), ("cmdBuscarExpediente", "Consulta de expedientes", "cmdConsultaCerrar", 5)):
    pulsar(app, frame, ident)
    t = " ".join(frame.locator(".mx-ventana").first.inner_text().split())
    clave_ok = ("0000" in t) if paso == 5 else ("153316" in t and "2005" in t)
    if not clave_ok:
        falla(f"{nombre} no muestra la clave: {t[:120]}")
    cap(app, frame, f"con_{ident}", paso, f"{nombre} se abre con " + ("la sucursal 0000." if paso == 5 else "la clave 2005/153316."), [(".mx-ventana", nombre, VERDE if clave_ok else ROJO)], clave_ok, {"Cabecera": t[:200]})
    pulsar(app, frame, cerrar, 2)
cap(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Sin expediente informa; con expediente abre con su clave.", [], not fallas)
fin()
'''
