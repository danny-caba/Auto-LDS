"""Cuerpos de los casos de consulta de RF-02 (Mantenimiento de Expedientes) que no graban: CP015 y CP033-CP043.

Varios datos de control de la matriz no existen asi en Pruebas (verificado en clientes:cnr el 16/12/2026):
se usan equivalentes reales y cada sustitucion queda anotada en las capturas.
Cada caso recorre TODOS sus pasos y junta los incumplimientos en `fallas`; el assert es al final.
"""

PRE = r'''
fallas = []

def falla(t):
    fallas.append(t)
    print("  [NO CUMPLE] " + t)

def abrir_exp():
    app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Expedientes"], "#cmdLeer", timeout_pantalla=60000, paso_excel=1)
    frame.locator("#cmdLimpiar").wait_for(timeout=30000)
    app.wait_for_timeout(3000)
    return app, frame

def valores(frame):
    return frame.locator("body").evaluate("""b => Object.fromEntries([...b.ownerDocument.querySelectorAll('input,select')]
      .filter(e => e.id && e.getClientRects().length && !e.closest('.mx-ventana'))
      .map(e => [e.id, e.tagName === 'SELECT' ? (e.selectedOptions[0]?.text || '').trim()
                       : (e.type === 'radio' || e.type === 'checkbox') ? String(e.checked) : e.value.replace('__/__/____', '').trim()]))""")

def bloqueos(frame):
    return frame.locator("body").evaluate("""b => Object.fromEntries([...b.ownerDocument.querySelectorAll('input,select')]
      .filter(e => e.id && !e.closest('.mx-ventana')).map(e => [e.id, e.disabled || !!e.readOnly]))""")

def aviso(app, frame, cerrar=True):
    """Devuelve el texto del aviso visible (o None) y lo cierra."""
    a = frame.locator("app-aviso .av-ventana")
    if not a.count():
        return None
    t = " ".join(a.first.locator(".av-mensaje").inner_text().split())
    if cerrar:
        frame.locator("app-aviso button.av-aceptar").first.click()
        app.wait_for_timeout(700)
    return t

def limpiar(app, frame):
    frame.locator("#cmdLimpiar").click()
    app.wait_for_timeout(2000)

def poner_sucursal(app, frame, sucursal):
    frame.locator("#txtSucursal").fill(sucursal)
    frame.locator("#txtSucursal").press("Tab")
    app.wait_for_timeout(1500)

def leer_exp(app, frame, sucursal, anio, numero):
    if frame.locator("#txtExpedienteNro").is_disabled():
        limpiar(app, frame)
    for s, v in (("#txtSucursal", sucursal), ("#txtExpedienteAnio", anio), ("#txtExpedienteNro", numero)):
        frame.locator(s).fill(v)
        frame.locator(s).press("Tab")
    frame.locator("#cmdLeer").click()
    expect(frame.locator("#txtNumero")).not_to_have_value("", timeout=45000)
    app.wait_for_timeout(3500)

def abrir_consulta(app, frame):
    frame.locator("#cmdBuscarExpediente").click()
    frame.locator("#cmdConsultaLeer").wait_for(timeout=20000)
    app.wait_for_timeout(1500)

def filas(frame):
    """Filas de datos de la grilla (la fila-mensaje de 'sin resultados' no cuenta)."""
    r = frame.locator(".mx-ventana tbody tr").evaluate_all("rs => rs.map(r => [...r.cells].map(c => c.innerText.trim()))")
    return [x for x in r if len(x) > 1]

def consultar(app, frame, **campos):
    """campos: anio/numero, cliente o acta. Devuelve (filas, mensaje). El aviso queda ABIERTO para capturarlo."""
    ids = {"anio": "#txtConsultaAnio", "numero": "#txtConsultaNumero", "cliente": "#txtConsultaCliente", "acta": "#txtConsultaActa"}
    for k, v in campos.items():
        frame.locator(ids[k]).fill(v)
    app.wait_for_timeout(800)
    previo = aviso(app, frame)
    frame.locator("#cmdConsultaLeer").click()
    app.wait_for_timeout(5000)
    a = frame.locator("app-aviso .av-mensaje")
    msg = " ".join(a.first.inner_text().split()) if a.count() else previo
    return filas(frame), msg

def encabezados(frame):
    return [" ".join(t.split()) for t in frame.locator(".mx-ventana thead th").all_inner_texts()]

def criterios(frame):
    return frame.locator(".mx-ventana").first.evaluate("""m => Object.fromEntries([...m.querySelectorAll('input')]
      .filter(e => e.getClientRects().length).map(e => [e.id, e.type === 'radio' ? e.checked : e.value]))""")

def cerrar_consulta(app, frame):
    aviso(app, frame)
    frame.locator("#cmdConsultaCerrar").click()
    app.wait_for_timeout(1500)

def cap(app, frame, nombre, paso, texto, marcas=(), ok=True, estado=None):
    capturar_anotada(app, frame, nombre, paso, texto, marcas, VERDE if ok else ROJO, estado)

def fin():
    assert not fallas, " | ".join(fallas)

PERSONALES = ("BUSTAMANTE", "VILLANUEVA", "TOLEDO", "PASSALACQUA", "FRANCISCO FERNANDEZ", "LAS GARDENI")
'''

CUERPOS = {}

CUERPOS["CP015"] = PRE + r'''
app, frame = abrir_exp()
b = bloqueos(frame)
modo = {"Habilitados": ", ".join(k for k, v in b.items() if not v)[:400], "Bloqueados": ", ".join(k for k, v in b.items() if v)[:400]}
cap(app, frame, "modo_consulta", 1, "Modo Consulta de Expediente al abrir: campos habilitados y bloqueados.", [("#rdoConsulta", "Consulta de Expediente", AZUL)], True, modo)

leer_exp(app, frame, "0000", "1997", "30231")
v = valores(frame)
cap(app, frame, "lectura_30231", 2, "Lectura 0000/1997/30231. En Pruebas el cliente es 396591 (la matriz dice 789795).",
    [("#txtNumero", "396591", NARANJA), ("#txtNombre", "Nombre", VERDE), ("#txtNroActa", "acta", VERDE)], True, v)
assert (v["txtNumero"], v["txtNombre"].split()[0], v["txtNroActa"], v["txtEstado"]) == ("396591", "BUSTAMANTE", "2527", "3"), v
pie = frame.locator("body").evaluate("b => (b.innerText.match(/No se pudo mostrar[^\\n]*/) || [''])[0]")
editable = not bloqueos(frame)["txtNumero"]
hay_calculista = frame.locator("body").evaluate("b => /Calculista/i.test(b.innerText)")
if pie:
    falla(f"La pantalla avisa '{pie}' (la lectura debe mostrar el giro del cliente)")
if not hay_calculista:
    falla("La pantalla no muestra el calculista")
if editable:
    falla("En modo consulta la cuenta del cliente queda editable")
cap(app, frame, "datos_cliente_30231", 3, ("NO CUMPLE: " + "; ".join(fallas)) if fallas else "Datos del cliente completos y cuenta no editable.",
    [("#txtNumero", "cuenta editable" if editable else "cuenta", ROJO if editable else VERDE), ("#txtCodComuna", "comuna", VERDE)], not fallas,
    {"Pie de pantalla": pie or "(sin aviso)", "Comuna": v["txtCodComuna"], "Matriz": "comuna 43"})

leer_exp(app, frame, "4100", "1996", "10657")
v = valores(frame)
monto = v["txtRecuperoCalculado"]
cap(app, frame, "lectura_10657", 4, "Expediente con importes 4100/1996/10657 (la matriz dice año 2021): recupero 3,296.50.",
    [("#txtRecuperoCalculado", "monto", VERDE)], True, v)
assert monto == "3,296.50", v

leer_exp(app, frame, "0000", "2005", "153316")
with app.context.expect_page(timeout=30000) as pinfo:
    frame.locator("#cmdCalculoCnr").click()
calc = pinfo.value
calc.wait_for_load_state("networkidle", timeout=60000)
calc.wait_for_timeout(5000)
txt = calc.inner_text("body")
vc = calc.evaluate("() => [...document.querySelectorAll('input,select')].filter(e => e.getClientRects().length).map(e => e.tagName === 'SELECT' ? (e.selectedOptions[0]?.text || '') : e.value)")
cap(calc, calc, "calculo_153316", 5, "Ventana Cálculo CNR de 0000/2005/153316: periodo, tipo de conexión y tarifa (solo lectura, no se actualiza).", [], True, {"Valores": " | ".join(vc)})
assert "Período de Cálculo" in txt and any(x.startswith("BT5") for x in vc) and "MONOFASICO" in vc, vc
if "Calculista" not in txt and not hay_calculista:
    falla("La ventana de cálculo tampoco muestra calculista ni lecturas" if "Lectura" not in txt else "La ventana de cálculo tampoco muestra el calculista")
calc.close()
app.wait_for_timeout(1500)
v = valores(frame)
assert (v["txtNumero"], v["txtNroActa"], v["txtRecuperoCalculado"]) == ("1041300", "1743", "832.55"), v
cap(app, frame, "cotejo_bd", 6, "Datos en pantalla iguales a la fila de clientes:cnr (cliente 1041300, acta 1743, monto 832.55).",
    [("#txtNroActa", "nro_acta", VERDE), ("#txtRecuperoCalculado", "monto_cal_cnr", VERDE)], True, v)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "La lectura despliega los datos grabados.", [], not fallas)
fin()
'''

CUERPOS["CP033"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
res, msg = consultar(app, frame, anio="1997", numero="30231")
cab = encabezados(frame)
cap(app, frame, "consulta_30231", 2, "Consulta por 1997-30231: encabezados visibles de la grilla.", [(".mx-ventana thead", "encabezados", AZUL)], True, {"Encabezados": " / ".join(cab)})
assert len(res) == 1 and msg is None, (res, msg)
frame.locator(".mx-ventana .grilla-envoltura").evaluate("e => e.scrollLeft = e.scrollWidth")
app.wait_for_timeout(1000)
if len(cab) != 15:
    falla(f"La grilla tiene {len(cab)} columnas; se esperaban 15 (falta Sucursal)")
if any("Año" in c for c in cab):
    falla("La 8a columna se rotula 'Cod. Año' y muestra el código de anomalía")
cap(app, frame, "encabezados_restantes", 3, (f"NO CUMPLE: {len(cab)} columnas (se esperaban 15, falta Sucursal) y la 8a dice 'Cod. Año'." if fallas else "Encabezados en el orden declarado."),
    [(".mx-ventana thead th:nth-child(8)", "se esperaba anomalía", ROJO)], not fallas, {"Encabezados": " / ".join(cab)})
r = res[0]
cap(app, frame, "valores_30231", 4, "Valores de la fila 1997-30231.", [(".mx-ventana tbody tr", "fila", VERDE)], True, dict(zip(cab, r)))
assert (r[0], r[1], r[2], r[6], r[8], r[9], r[10], r[11], r[12], r[13]) == ("1997-30231", "396591", "2527", "C", "3", "6810", "23/06/1996", "23/05/1997", "576.00", "0.00"), r
cerrar_consulta(app, frame)
limpiar(app, frame)
poner_sucursal(app, frame, "4100")
abrir_consulta(app, frame)
res, msg = consultar(app, frame, anio="1996", numero="10657")
assert len(res) == 1, (res, msg)
r = res[0]
cap(app, frame, "valores_10657", 5, "4100/1996-10657 cotejado con clientes:cnr. La anomalía 'I' aparece bajo 'Cod. Año'.",
    [(".mx-ventana thead th:nth-child(8)", "'Cod. Año'", ROJO), (".mx-ventana tbody td:nth-child(8)", "anomalía I", NARANJA)], False, dict(zip(cab, r)))
assert (r[1], r[7], r[8], r[12], r[13]) == ("207067", "I", "00", "10,695.00", "3,296.50"), r
cap(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Cada encabezado corresponde a su dato.", [], not fallas)
fin()
'''

CUERPOS["CP034"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
c = criterios(frame)
cap(app, frame, "criterio_inicial", 2, "Al abrir, el criterio activo es Nº Expediente y solo se ven sus campos.", [("#rdoBuscarExpediente", "activo", VERDE)], True, c)
assert c["rdoBuscarExpediente"] and "txtConsultaAnio" in c and "txtConsultaCliente" not in c and "txtConsultaActa" not in c, c
frame.locator("#rdoBuscarCliente").check()
app.wait_for_timeout(1000)
c = criterios(frame)
cap(app, frame, "criterio_cliente", 3, "Criterio Nº Cliente: solo su campo; los otros se ocultan.", [("#txtConsultaCliente", "vacío", VERDE)], True, c)
assert c["txtConsultaCliente"] == "" and "txtConsultaAnio" not in c and "txtConsultaActa" not in c, c
res, msg = consultar(app, frame, cliente="789795")
assert len(res) == 2 and all(r[1] == "789795" for r in res), (res, msg)
cap(app, frame, "por_cliente", 4, "Consulta por cliente 789795: 2 expedientes.", [(".mx-ventana tbody", "789795", VERDE)])
frame.locator("#rdoBuscarActa").check()
app.wait_for_timeout(1000)
c = criterios(frame)
assert c["txtConsultaActa"] == "" and "txtConsultaCliente" not in c and not filas(frame), (c, filas(frame))
cap(app, frame, "cambio_a_acta", 4, "Al cambiar a N° Acta la grilla se limpia y solo queda su campo.", [("#txtConsultaActa", "vacío", VERDE)], True, c)
res, msg = consultar(app, frame, acta="16563")
assert res and all(r[2] == "16563" for r in res), (res, msg)
cap(app, frame, "por_acta", 5, "Consulta por acta 16563 (la 123-456 de la matriz no existe en Pruebas).", [(".mx-ventana tbody td:nth-child(3)", "16563", NARANJA)])
frame.locator("#rdoBuscarExpediente").check()
app.wait_for_timeout(1000)
assert not filas(frame) and criterios(frame).get("txtConsultaNumero") == "", (filas(frame), criterios(frame))
res, msg = consultar(app, frame, anio="1997", numero="30231")
assert len(res) == 1, (res, msg)
cap(app, frame, "vuelta_a_expediente", 5, "Vuelta a Nº Expediente (campos y grilla vacíos) y consulta 1997-30231.", [(".mx-ventana tbody tr", "1 fila", VERDE)])
res, msg = consultar(app, frame, anio="999", numero="30231")
ok = bool(msg) and re.search(r"Año Inv[aá]lido, el formato es 4 d[ií]gitos \(aaaa\)", msg) is not None
if not ok:
    falla(f"Con año 999 el mensaje fue: {msg}")
if res:
    falla("Con año inválido la grilla muestra resultados")
cap(app, frame, "anio_999", 6, f"Año 999: '{msg}'; no consulta.", [("#txtConsultaAnio", "999", AZUL)], ok)
aviso(app, frame)
cap(app, frame, "cierre", 7, "Cada criterio habilita solo su campo y la grilla se limpia al cambiar.", [], not fallas)
fin()
'''

CUERPOS["CP035"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
res, msg = consultar(app, frame, anio="1997", numero="30231")
assert [r[0] for r in res] == ["1997-30231"], (res, msg)
cap(app, frame, "existente", 2, "1997-30231: devuelve solo ese expediente.", [(".mx-ventana tbody tr", "única fila", VERDE)])
res, msg = consultar(app, frame, anio="1997", numero="50000")
assert not res and msg and "No Existen Expedientes" in msg, (res, msg)
cap(app, frame, "inexistente", 3, f"1997-50000 (hay números mayores): sin filas, mensaje '{msg}'.", [(".mx-ventana tbody", "grilla vacía", VERDE)])
aviso(app, frame)
res, msg = consultar(app, frame, anio="1997", numero="30231")
assert len(res) == 1, (res, msg)
cap(app, frame, "de_nuevo", 4, "De nuevo 1997-30231: una fila.", [(".mx-ventana tbody tr", "1 fila", VERDE)])
cap(app, frame, "cierre", 5, "El existente se devuelve solo y el inexistente no devuelve rango ni conserva filas.", [])
'''

CUERPOS["CP036"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
frame.locator("#rdoBuscarActa").check()
res, msg = consultar(app, frame, acta="16563")
assert [(r[0], r[2], r[3]) for r in res] == [("2026-220046", "16563", "ACNR..26")], (res, msg)
cap(app, frame, "acta_16563", 2, "Acta 16563 devuelve 2026-220046, con notificación ACNR..26 (dato equivalente al de la matriz).",
    [(".mx-ventana tbody td:nth-child(3)", "acta", VERDE), (".mx-ventana tbody td:nth-child(4)", "notificación", NARANJA)])
res, msg = consultar(app, frame, acta="ACNR..26")
escrito = frame.locator("#txtConsultaActa").input_value()
por_notif = [r for r in res if r[3] == "ACNR..26" and r[2] != "16563"]
assert not por_notif, res
cap(app, frame, "notificacion", 3, f"La notificación no busca: el campo queda '{escrito}' y el mensaje es '{msg}'.",
    [("#txtConsultaActa", "no acepta la notificación", VERDE)], True, {"Mensaje": msg, "Filas en grilla": len(res)})
aviso(app, frame)
res, msg = consultar(app, frame, acta="1743")
assert res and all(r[2] == "1743" for r in res), (res, msg)
cap(app, frame, "acta_1743", 4, "Acta 1743 (la 909090 no existe): todas las filas tienen esa acta.", [(".mx-ventana tbody td:nth-child(3)", "1743", NARANJA)])
aviso(app, frame)
cap(app, frame, "cierre", 5, "El resultado corresponde al número de acta, no al de notificación.", [])
'''

CUERPOS["CP037"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
res, msg = consultar(app, frame, anio="1997", numero="30231")
assert len(res) == 1, (res, msg)
cap(app, frame, "control", 2, "Consulta de control 1997-30231: 1 fila.", [(".mx-ventana tbody tr", "1 fila", VERDE)])
res, msg = consultar(app, frame, anio="2021", numero="999999")
assert not res and msg and "No Existen Expedientes" in msg, (res, msg)
cap(app, frame, "sin_resultados", 3, f"2021-999999: '{msg}' y grilla vacía.", [(".mx-ventana tbody", "vacía", VERDE)])
aviso(app, frame)
campo = frame.locator("#txtConsultaNumero")
assert campo.is_enabled() and campo.input_value() == "999999", campo.input_value()
cap(app, frame, "campo_disponible", 4, "El campo queda habilitado y con el valor informado.", [("#txtConsultaNumero", "999999", VERDE)])
res, msg = consultar(app, frame, anio="1997", numero="30231")
assert len(res) == 1, (res, msg)
cap(app, frame, "corregido", 5, "Corregido a 30231: 1 fila.", [(".mx-ventana tbody tr", "1 fila", VERDE)])
cap(app, frame, "cierre", 6, "Sin resultados informa, deja corregir y no conserva filas.", [])
'''

CUERPOS["CP038"] = PRE + r'''
app, frame = abrir_exp()

def seleccionar(anio, numero):
    res, msg = consultar(app, frame, anio=anio, numero=numero)
    assert len(res) == 1, (res, msg)
    frame.locator(".mx-ventana tbody tr").first.click()
    expect(frame.locator("#cmdConsultaSeleccionar")).to_be_enabled()

def tras_seleccionar():
    frame.locator("#cmdConsultaSeleccionar").click()
    expect(frame.locator("#cmdConsultaLeer")).to_have_count(0, timeout=20000)
    app.wait_for_timeout(6000)
    return valores(frame)

leer_exp(app, frame, "0000", "2005", "153316")
abrir_consulta(app, frame)
cap(app, frame, "consulta_abierta", 1, "Con 0000/2005/153316 leído se abre la consulta.", [(".mx-ventana", "Consulta", AZUL)], True)
seleccionar("1997", "30231")
cap(app, frame, "fila_elegida", 2, "Fila 1997-30231 seleccionada; Seleccionar habilitado.", [(".mx-ventana tbody tr", "elegida", AZUL)])
v = tras_seleccionar()
cap(app, frame, "recibido_30231", 3, "La pantalla recibe 0000/1997/30231, lo lee y reemplaza los datos anteriores.",
    [("#txtExpedienteNro", "30231", VERDE), ("#txtNombre", "nuevo cliente", VERDE)], True, v)
assert (v["txtSucursal"], v["txtExpedienteAnio"], v["txtExpedienteNro"], v["txtNumero"]) == ("0000", "1997", "30231", "396591"), v
en_consulta = frame.locator(".mx-ventana").count()
foco = frame.locator("body").evaluate("b => b.ownerDocument.activeElement.id || b.ownerDocument.activeElement.tagName")
assert en_consulta == 0, "La consulta sigue abierta"
cap(app, frame, "foco", 4, f"La consulta se cierra y el foco queda en la pantalla de expedientes (elemento activo: {foco}).", [])
limpiar(app, frame)
poner_sucursal(app, frame, "4100")
abrir_consulta(app, frame)
seleccionar("1996", "10657")
v = tras_seleccionar()
cap(app, frame, "recibido_otra_sucursal", 5, "Sucursal 4100 (año 1996): la pantalla informa sucursal, año y número, y lee el expediente.",
    [("#txtSucursal", "4100", VERDE), ("#txtExpedienteNro", "10657", VERDE)], True, v)
assert (v["txtSucursal"], v["txtExpedienteAnio"], v["txtExpedienteNro"], v["txtNumero"]) == ("4100", "1996", "10657", "207067"), v
cap(app, frame, "cierre", 6, "La pantalla recibe el expediente elegido, lo lee y muestra sus datos.", [])
'''

CUERPOS["CP039"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
frame.locator("#rdoBuscarActa").check()
p1, msg = consultar(app, frame, acta="1743")
fecha = re.compile(r"^\d{2}/\d{2}/\d{4}$")
assert len(p1) == 5 and all(fecha.match(r[c]) for r in p1 for c in (5, 10, 11) if r[c]), (p1, msg)
cap(app, frame, "pagina_1", 2, "La consulta exige un criterio: se usa acta 1743 (7 expedientes). Página 1: 5 filas, fechas dd/mm/aaaa.",
    [(".mx-ventana tbody", "5 filas", VERDE)], True, {"Claves": ", ".join(r[0] for r in p1)})
frame.locator("#cmdConsultaPaginaSiguiente").click()
app.wait_for_timeout(5000)
p2 = filas(frame)
m = frame.locator("app-aviso .av-mensaje")
fin_msg = " ".join(m.first.inner_text().split()) if m.count() else None
cap(app, frame, "pagina_2", 3, f"Página 2: {len(p2)} filas. Primero {p2[0][0]}, último {p2[-1][0]}.", [(".mx-ventana tbody", "página 2", VERDE)], True, {"Claves": ", ".join(r[0] for r in p2)})
todas = [r[0] for r in p1 + p2]
assert len(todas) == 7 and len(set(todas)) == 7 and "2005-153316" in todas, todas
cap(app, frame, "sin_repetidos", 4, "7 claves distintas = 7 expedientes con acta 1743 en clientes:cnr (sucursal 0000).", [], True, {"Claves": ", ".join(todas)})
siguiente = frame.locator("#cmdConsultaPaginaSiguiente")
ok = bool(fin_msg) and "No Existen" in fin_msg and siguiente.is_disabled() and frame.locator("#cmdConsultaSiguientes").is_disabled()
if not ok:
    falla(f"Al final: mensaje={fin_msg}, siguiente deshabilitado={siguiente.is_disabled()}")
cap(app, frame, "final", 5, f"Final: '{fin_msg}' y Siguiente deshabilitado.", [("#cmdConsultaPaginaSiguiente", "deshabilitado", VERDE)], ok)
aviso(app, frame)
cap(app, frame, "cierre", 6, "Sin repetidos ni omitidos.", [], not fallas)
fin()
'''

CUERPOS["CP040"] = PRE + r'''
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "2005", "153316")
antes = valores(frame)
abrir_consulta(app, frame)
suc = frame.locator("#lblConsultaSucursal").inner_text()
res, msg = consultar(app, frame, anio="1997", numero="30231")
assert len(res) == 1, (res, msg)
fila = frame.locator(".mx-ventana tbody tr").first
fila.click()
cap(app, frame, "fila_seleccionada", 2, "Consulta con resultado y fila 1997-30231 seleccionada.", [(".mx-ventana tbody tr", "seleccionada", AZUL)])
frame.locator(".mx-ventana table").click(position={"x": 300, "y": 5})
frame.locator("#lblConsultaSucursal").click()
frame.locator("#lblConsultaPagina").click()
app.wait_for_timeout(1500)
assert len(filas(frame)) == 1 and "activa" in fila.get_attribute("class") and frame.locator("#cmdConsultaSeleccionar").is_enabled()
cap(app, frame, "clics_libres", 3, "Tras clics en zonas libres la consulta y la selección se conservan.", [(".mx-ventana tbody tr", "sigue seleccionada", VERDE)])
frame.locator("#cmdConsultaCancelar").click()
app.wait_for_timeout(2000)
c = criterios(frame)
assert c["rdoBuscarExpediente"] and c["txtConsultaNumero"] == "" and c["txtConsultaAnio"] == "" and not filas(frame), (c, filas(frame))
assert frame.locator("#cmdConsultaSeleccionar").is_disabled() and frame.locator("#lblConsultaSucursal").inner_text() == suc
cap(app, frame, "cancelar", 4, "Cancelar: criterio por omisión, grilla vacía, sin selección y la sucursal recibida.", [("#cmdConsultaCancelar", "Cancelar", AZUL)], True, c)
consultar(app, frame, anio="1997", numero="30231")
cerrar_consulta(app, frame)
despues = valores(frame)
assert frame.locator(".mx-ventana").count() == 0 and despues == antes, {k: (antes.get(k), despues.get(k)) for k in antes if antes.get(k) != despues.get(k)}
cap(app, frame, "cerrar", 5, "Cerrar: la pantalla conserva 0000/2005/153316 y todos sus datos.", [("#txtExpedienteNro", "153316 intacto", VERDE)], True, despues)
cap(app, frame, "cierre", 6, "Los clics no descartan, Cancelar deja el estado inicial y Cerrar no toca la pantalla.", [])
'''

CUERPOS["CP041"] = PRE + r'''
# El paso 5 (usuario sin permiso de lectura) NO se ejecuta: no hay cuenta disponible.
app, frame = abrir_exp()
leer_exp(app, frame, "0000", "1997", "30231")
abrir_consulta(app, frame)
frame.locator("#rdoBuscarCliente").check()
res, msg = consultar(app, frame, cliente="789795")
assert len(res) == 2 and all(r[1] == "789795" for r in res), (res, msg)
cap(app, frame, "por_cliente", 1, "Consulta del titular 789795: 2 expedientes.", [(".mx-ventana tbody", "789795", VERDE)])
cab = encabezados(frame)
editables = frame.locator(".mx-ventana tbody input, .mx-ventana tbody select, .mx-ventana tbody [contenteditable=true]").count()
assert editables == 0 and "Dirección" in cab and any("Cliente" in c for c in cab), (cab, editables)
cap(app, frame, "columnas", 2, f"{len(cab)} columnas; datos personales: Número Cliente y Dirección, en solo lectura.",
    [(".mx-ventana thead th:nth-child(2)", "Nº Cliente", VERDE), (".mx-ventana thead th:nth-child(5)", "Dirección", VERDE)], True, {"Columnas": " / ".join(cab)})
grilla = frame.locator(".mx-ventana table").inner_text()
assert "VILLANUEVA" not in grilla and not any(re.search("Nombre|Documento", c) for c in cab), grilla
cap(app, frame, "sin_nombre_ni_documento", 3, "La grilla no muestra nombre ni documento del titular (se verifica en CP043).", [(".mx-ventana table", "sin nombre ni documento", VERDE)])
res, msg = consultar(app, frame, cliente="99999999")
assert not res and msg and not any(p in msg for p in PERSONALES), (res, msg)
cap(app, frame, "sin_resultados", 4, f"Sin resultados: '{msg}', sin datos personales.", [(".mx-ventana tbody", "vacía", VERDE)])
aviso(app, frame)
cap(app, frame, "cierre", 6, "Parcial: pasos 1-4 cumplen. El paso 5 requiere un usuario sin permiso de lectura.", [])
'''

CUERPOS["CP042"] = PRE + r'''
app, frame = abrir_exp()
inicial = valores(frame)
propios = ("txtNumero", "txtDigitoVerificador", "txtNombre", "txtDireccion", "txtEstado", "cmbEstado", "txtNroActa", "txtCodComuna", "txtDistrito",
           "cmbActividad", "cmbDivision", "cmbClase", "txtExpedienteAnio", "txtExpedienteNro", "txtObservaciones", "txtRecuperoCalculado")

def residuos(v):
    return {k: v.get(k) for k in propios if v.get(k, "") != inicial.get(k, "")}

frame.locator("#rdoNuevo").check()
app.wait_for_timeout(1500)
cap(app, frame, "modo_nuevo", 1, "Modo Nuevo Expediente.", [("#rdoNuevo", "Nuevo Expediente", AZUL)], True, valores(frame))
frame.locator("#txtNumero").fill("738323")
frame.locator("#txtDigitoVerificador").fill("1")
frame.locator("#txtDigitoVerificador").press("Tab")
expect(frame.locator("#txtNombre")).to_have_value(re.compile("TOLEDO"), timeout=45000)
app.wait_for_timeout(2000)
cap(app, frame, "cuenta_cargada", 2, "Cuenta 738323-1 cargada; se ejecuta Limpiar.", [("#txtNombre", "datos cargados", VERDE), ("#cmdLimpiar", "clic", AZUL)], True, valores(frame))
limpiar(app, frame)
pidio = frame.locator("[role=dialog], app-aviso .av-ventana").count() > 0
v = valores(frame)
r = residuos(v)
assert v["rdoConsulta"] == "true" and v["txtSucursal"] == "0000" and not frame.locator("#rdoNuevo").is_disabled(), v
assert not pidio, "Limpiar pidió confirmación"
if r:
    falla(f"Limpiar (modo Nuevo) deja valores: {r}")
cap(app, frame, "limpio_nuevo", 3, f"NO CUMPLE: quedan valores {r}." if r else "Limpiar vacía todo, sin confirmación y en modo Consulta.",
    [("#txtEstado", "no se vació", ROJO)] if "txtEstado" in r else [], not r, v)
leer_exp(app, frame, "0000", "2002", "127385")
cap(app, frame, "leido_127385", 4, "Expediente 0000/2002/127385 leído en modo Consulta; se ejecuta Limpiar.", [("#cmdLimpiar", "clic", AZUL)], True, valores(frame))
limpiar(app, frame)
v = valores(frame)
r = residuos(v)
assert v["rdoConsulta"] == "true" and v["txtSucursal"] == "0000" and v["txtExpedienteNro"] == "" and v["txtNumero"] == "", v
if r:
    falla(f"Limpiar (modo Consulta) deja valores: {r}")
cap(app, frame, "limpio_consulta", 5, f"NO CUMPLE: quedan valores {r}." if r else "Limpiar vacía expediente y cliente.",
    [("#txtEstado", "no se vació", ROJO)] if "txtEstado" in r else [], not r, v)
assert frame.locator("button:visible", has_text=re.compile(r"^\s*Cancelar\s*$")).count() == 0
cap(app, frame, "sin_cancelar", 6, "La botonera no tiene Cancelar.", [("#cmdLimpiar", "único restablecimiento", VERDE)])
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Limpiar cumple en los dos modos.", [], not fallas)
fin()
'''

CUERPOS["CP043"] = PRE + r'''
# El paso 6 (usuario sin permiso y usuario de la sucursal 3100) NO se ejecuta: no hay cuentas disponibles.
app, frame = abrir_exp()
diez = {"Cuenta del cliente": "txtNumero", "Dígito verificador": "txtDigitoVerificador", "Nombre del cliente": "txtNombre", "Dirección": "txtDireccion",
        "Entre calles": "txtEntreCalles", "Comuna": "txtCodComuna", "Inspector": "txtInspectorCia", "Tipo de documento": "cmbDocIdentidad", "Documento de identidad": "txtDocNumero"}
leer_exp(app, frame, "0000", "1997", "30231")
v = valores(frame)
cap(app, frame, "titular_1", 1, "Titular de 0000/1997/30231 (en Pruebas es el cliente 396591).", [("#txtNombre", "titular", VERDE)], True, v)
b = bloqueos(frame)
lectura = [n for n, i in diez.items() if b[i]]
if not frame.locator("body").evaluate("b => /Calculista/i.test(b.innerText)"):
    falla("La pantalla no muestra el campo Calculista (se esperaban diez campos personales)")
for n in ("Nombre del cliente", "Dirección", "Entre calles"):
    if n not in lectura:
        falla(f"{n} es editable")
for n in diez:
    if n not in ("Nombre del cliente", "Dirección", "Entre calles") and n in lectura:
        falla(f"{n} no es editable")
cap(app, frame, "campos_personales", 2, f"Solo lectura: {', '.join(lectura)}. Calculista no aparece.",
    [("#txtNombre", "lectura", VERDE), ("#txtDireccion", "lectura", VERDE), ("#txtNumero", "editable", VERDE)], not fallas,
    {"Lectura": ", ".join(lectura), "Editables": ", ".join(n for n in diez if n not in lectura)})
assert v["cmbDocIdentidad"] == "--", v
for suc, anio, num, cli in (("0000", "1999", "78218", "173688"), ("4100", "1996", "10657", "207067")):
    leer_exp(app, frame, suc, anio, num)
    v = valores(frame)
    assert v["txtNumero"] == cli and v["txtNombre"], v
    cap(app, frame, f"titular_{num}", 3, f"Titular del expediente {suc}/{anio}/{num} (equivalente en Pruebas).", [("#txtNombre", "titular", VERDE)], True, v)
limpiar(app, frame)
frame.locator("#rdoNuevo").check()
app.wait_for_timeout(1500)
frame.locator("#txtNumero").fill("99999999")
frame.locator("#txtDigitoVerificador").fill("1")
frame.locator("#txtDigitoVerificador").press("Tab")
app.wait_for_timeout(5000)
m1 = aviso(app, frame, cerrar=False)
cap(app, frame, "cuenta_no_cliente", 4, f"Cuenta que no es cliente: '{m1 or 'sin mensaje'}'.", [("#txtNumero", "99999999", AZUL)], bool(m1), {"Mensaje": m1})
aviso(app, frame)
frame.locator("#txtFechaActa").fill("31/02/2026")
frame.locator("#txtFechaActa").press("Tab")
app.wait_for_timeout(3000)
m2 = aviso(app, frame, cerrar=False)
cap(app, frame, "fecha_invalida", 4, f"Fecha inválida 31/02/2026: '{m2 or 'sin mensaje'}'.", [("#txtFechaActa", "31/02/2026", AZUL)], bool(m2), {"Mensaje": m2})
aviso(app, frame)
for et, m in (("cuenta que no es cliente", m1), ("fecha inválida", m2)):
    if not m:
        falla(f"No hubo mensaje de validación para la {et}")
    elif any(p in m for p in PERSONALES):
        falla(f"El mensaje de la {et} incluye datos personales: {m}")
limpiar(app, frame)
leer_exp(app, frame, "0000", "1997", "30231")
with app.expect_download(timeout=90000) as dinfo:
    frame.locator("#cmdImprimir").click()
destino = EVIDENCIA / "listado_1997_30231.lst"
dinfo.value.save_as(str(destino))
app.wait_for_timeout(2000)
listado = destino.read_text(encoding="latin-1")
presentes = [p for p in ("BUSTAMANTE", "FERNANDEZ", "396591") if p in listado]
cap(app, frame, "listado", 5, f"Listado emitido. Contiene: {', '.join(presentes) or 'ningún dato del titular'}. La bitácora no es accesible.",
    [("#cmdImprimir", "Imprimir", AZUL)], True, {"Datos del titular en el listado": ", ".join(presentes)})
aviso(app, frame)
cap(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: pasos 1-5 cumplen; el 6 requiere otras cuentas.", [], not fallas)
fin()
'''
