"""RF-03 Mantenimiento de Artefactos: casos que graban en artefac (respaldo/restauracion con _bd_artefac.py). Autorizado 17/12/2026."""
CUERPOS = {}

COMUN = r'''
fallas = []
def falla(m):
    fallas.append(m)
    print("  [NO CUMPLE]", m)

def esperar(pag, seg=3):
    pag.wait_for_timeout(int(seg * 1000))

def aviso(pag, fr, cerrar=True):
    a = fr.locator(".av-ventana")
    if not a.count():
        return None
    t = " ".join(a.locator(".av-mensaje").first.inner_text().split())
    if cerrar:
        fr.locator(".av-ventana button.av-aceptar").first.click()
        esperar(pag, 1)
    return t

def leer_cod(pag, fr, codigo):
    if fr.locator("#txtCodigo").is_disabled():
        fr.locator("#cmdCancelar").click()
        esperar(pag, 1.5)
        d = fr.locator(".ma-ventana")
        if d.count():
            fr.locator("#cmdAceptar").click()
            esperar(pag, 1.5)
    fr.locator("#txtCodigo").fill(codigo)
    fr.locator("#cmdLeer").click()
    esperar(pag, 4)

def pregunta(fr):
    d = fr.locator(".ma-ventana")
    return " ".join(d.first.inner_text().split()) if d.count() else None

def crear(pag, fr, codigo, desc, uso, pot):
    leer_cod(pag, fr, codigo)
    p = pregunta(fr)
    if not p or "No Existe" not in p:
        falla(f"El código inexistente {codigo} no ofrece crearlo: {p}")
        return p
    fr.locator("#cmdAceptar").click()
    esperar(pag, 2)
    fr.locator("#txtDescripcion").fill(desc)
    fr.locator("#txtUsoDiario").fill(uso)
    fr.locator("#txtUsoDiario").press("Tab")
    fr.locator("#txtPotencia").fill(pot)
    fr.locator("#txtPotencia").press("Tab")
    esperar(pag, 1)
    if not fr.locator("#txtTotalH").input_value():
        fr.locator("#txtTotalH").fill("30")
        fr.locator("#txtTotalH").press("Tab")
    return p

def grabar_cod(pag, fr, boton="cmdModificar"):
    fr.locator("#" + boton).click()
    esperar(pag, 4)
    return aviso(pag, fr, cerrar=False)

def valores_art(fr):
    return {k: fr.locator(i).input_value() for k, i in (("Código", "#txtCodigo"), ("Descripción", "#txtDescripcion"), ("Uso diario", "#txtUsoDiario"), ("Potencia", "#txtPotencia"), ("Total H", "#txtTotalH"))}

def segunda_sesion(app, frame):
    p2 = app.context.new_page()
    p2.goto(next(f.url for f in app.frames if "/artefacto/" in f.url))
    p2.wait_for_selector("#txtCodigo", timeout=60000)
    esperar(p2, 2)
    return p2
'''

CUERPOS["CP045"] = COMUN + r'''
app, frame = abrir_artefactos(page)
p = crear(app, frame, "032", "QA PR000349 RF03 ART 032", "2", "100")
capturar_anotada(app, frame, "alta_032_preparada", 1, f"032 no existe: «{p}». Se acepta crear y se completan descripción, uso diario y potencia.",
                 [("#txtDescripcion", "alta", AZUL), ("#cmdModificar", "Ingresar", AZUL)], AZUL, valores_art(frame))
m = grabar_cod(app, frame)
capturar_anotada(app, frame, "alta_032_grabada", 2, f"Grabación del código 032: «{m}».", [(".av-ventana", "aviso", VERDE if m else ROJO)], VERDE if m else ROJO, {"Aviso": m, **valores_art(frame)})
if not m:
    falla("La alta de 032 no informa aviso de grabación")
aviso(app, frame)
leer_cod(app, frame, "032")
v = valores_art(frame)
ok = v["Descripción"] == "QA PR000349 RF03 ART 032" and frame.locator("#cmdModificar").inner_text().strip() == "Modificar"
if not ok:
    falla(f"032 no queda legible tras grabar: {v}")
capturar_anotada(app, frame, "releido_032", 3, f"Relectura de 032: {v['Descripción']}, acción «{frame.locator('#cmdModificar').inner_text().strip()}».", [("#txtDescripcion", "032", VERDE if ok else ROJO)], VERDE if ok else ROJO, v)
leer_cod(app, frame, "024")
v24 = valores_art(frame)
ok = v24["Descripción"] == "Refrigeradora" and frame.locator("#cmdModificar").inner_text().strip() == "Modificar"
if not ok:
    falla(f"024 no se lee como existente: {v24}")
capturar_anotada(app, frame, "existente_024", 4, f"024 ya existe: la pantalla lo lee como existente (acción Modificar), no ofrece crearlo.", [("#cmdModificar", "Modificar, no Ingresar", VERDE if ok else ROJO)], VERDE if ok else ROJO, v24)
# alta simultanea de un mismo codigo nuevo (034) desde dos sesiones: la segunda debe informar que ya existe
p2 = segunda_sesion(app, frame)
crear(p2, p2, "034", "QA PR000349 RF03 ART 034 B", "1", "60")
capturar_anotada(p2, p2, "sesion2_034_preparada", 4, "Segunda sesión: 034 inexistente, alta preparada sin grabar.", [("#txtDescripcion", "alta 034", AZUL)], AZUL, valores_art(p2))
crear(app, frame, "034", "QA PR000349 RF03 ART 034 A", "1", "60")
m1 = grabar_cod(app, frame)
capturar_anotada(app, frame, "sesion1_034_grabada", 4, f"Primera sesión graba 034: «{m1}».", [(".av-ventana", "aviso", VERDE)], VERDE, {"Aviso": m1})
aviso(app, frame)
m2 = grabar_cod(p2, p2)
bien = bool(m2 and re.search("(?i)existe|ya ", m2) and not re.search("(?i)grabad|correctamente|actualizad", m2))
if not bien:
    falla(f"La segunda alta de un código ya existente responde «{m2}» en vez de informar que ya existe")
capturar_anotada(p2, p2, "sesion2_034_existente", 4, f"Segunda sesión intenta crear 034 ya existente: «{m2}».", [(".av-ventana", "aviso", VERDE if bien else ROJO)], VERDE if bien else ROJO, {"Aviso": m2})
aviso(p2, p2)
p2.close()
# codigo de cuatro posiciones
leer_cod(app, frame, "1234")
m = aviso(app, frame, cerrar=False)
cod = frame.locator("#txtCodigo").input_value()
ok = bool(m and "tres" in m) and cod == "1234" and frame.locator("#cmdModificar").is_disabled()
if not ok:
    falla(f"1234: aviso «{m}», campo «{cod}»")
capturar_anotada(app, frame, "codigo_1234", 5, f"Código 1234: «{m}»; el campo conserva «{cod}» (sin truncar) y Ingresar sigue deshabilitado.", [(".av-ventana", "aviso", VERDE if ok else ROJO), ("#txtCodigo", cod, VERDE if ok else ROJO)], VERDE if ok else ROJO, {"Aviso": m, "Campo": cod})
aviso(app, frame)
capturar_anotada(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "El nuevo se graba con aviso, el existente informa y no graba, y 1234 se rechaza sin truncarse.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''

CUERPOS["CP046"] = COMUN + r'''
app, frame = abrir_artefactos(page)
leer_cod(app, frame, "002")
antes = valores_art(frame)
capturar_anotada(app, frame, "leido_002", 1, f"002 antes de modificar: {antes}.", [("#txtPotencia", "potencia", AZUL), ("#txtUsoDiario", "uso diario", AZUL)], AZUL, antes)
frame.locator("#txtPotencia").fill("210")
frame.locator("#txtPotencia").press("Tab")
frame.locator("#txtUsoDiario").fill("0,50")
frame.locator("#txtUsoDiario").press("Tab")
esperar(app, 1)
m = grabar_cod(app, frame)
capturar_anotada(app, frame, "modificado_002", 2, f"Modificación de 002 (potencia 210, uso diario 0,50): «{m}».", [(".av-ventana", "aviso", VERDE if m else ROJO)], VERDE if m else ROJO, {"Aviso": m, **valores_art(frame)})
if not m:
    falla("La modificación de 002 no informa aviso")
aviso(app, frame)
leer_cod(app, frame, "002")
v = valores_art(frame)
ok = v["Potencia"] == "210" and v["Uso diario"].startswith("0,5")
if not ok:
    falla(f"002 no conserva lo grabado: {v}")
capturar_anotada(app, frame, "releido_002", 2, f"Relectura de 002: potencia {v['Potencia']}, uso diario {v['Uso diario']}.", [("#txtPotencia", "potencia", VERDE if ok else ROJO), ("#txtUsoDiario", "uso diario", VERDE if ok else ROJO)], VERDE if ok else ROJO, v)
# 003: segunda sesion lo lee para modificarlo; la primera lo elimina; la segunda graba
p2 = segunda_sesion(app, frame)
leer_cod(p2, p2, "003")
p2.locator("#txtPotencia").fill("510")
p2.locator("#txtPotencia").press("Tab")
capturar_anotada(p2, p2, "sesion2_003", 3, "Segunda sesión: 003 leído y modificado (potencia 510), sin grabar.", [("#txtPotencia", "510 sin grabar", AZUL)], AZUL, valores_art(p2))
leer_cod(app, frame, "003")
frame.locator("#cmdEliminar").click()
esperar(app, 2)
d = pregunta(frame)
frame.locator("#cmdAceptar").click()
esperar(app, 4)
m = aviso(app, frame, cerrar=False)
capturar_anotada(app, frame, "sesion1_elimina_003", 4, f"Primera sesión elimina 003 («{d}»): «{m}».", [(".av-ventana", "aviso", VERDE)], VERDE, {"Confirmación": d, "Aviso": m})
aviso(app, frame)
m2 = grabar_cod(p2, p2)
bien = bool(m2 and re.search("(?i)no (hay|existe|se encontr)|registro", m2) and not re.search("(?i)modificado|actualizado|grabado", m2))
if not bien:
    falla(f"Grabar la modificación de un artefacto eliminado responde «{m2}» en vez de informar que no hay registro que actualizar")
capturar_anotada(p2, p2, "sesion2_grabar_003", 5, f"Segunda sesión graba 003 ya eliminado: «{m2}».", [(".av-ventana", "aviso", VERDE if bien else ROJO)], VERDE if bien else ROJO, {"Aviso": m2})
aviso(p2, p2)
p2.close()
leer_cod(app, frame, "003")
p = pregunta(frame)
ok = bool(p and "No Existe" in p)
if not ok:
    falla(f"003 reaparece en el maestro tras grabar la modificación: {p}")
capturar_anotada(app, frame, "003_sigue_eliminado", 6, f"Relectura de 003: «{p}» (el maestro no lo recupera).", [(".ma-ventana", "no existe", VERDE if ok else ROJO)] if p else [], VERDE if ok else ROJO, {"Pregunta": p})
capturar_anotada(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Modifica y avisa; la modificación de un eliminado informa que no hay registro, sin avisar que quedó modificado.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''

CUERPOS["CP047"] = COMUN + r'''
# Parcial: el paso 5 (usuario sin permiso de eliminacion) no se ejecuta, no hay cuenta disponible. El referenciado es 015 (007 ya no figura en artecnr).
app, frame = abrir_artefactos(page)
leer_cod(app, frame, "002")
capturar_anotada(app, frame, "leido_002", 1, f"002 sin uso en expedientes: {valores_art(frame)}.", [("#cmdEliminar", "Eliminar", AZUL)], AZUL, valores_art(frame))
frame.locator("#cmdEliminar").click()
esperar(app, 2)
d = pregunta(frame)
ok = bool(d and "¿" in d and "?" in d and "002" in d)
if not ok:
    falla(f"Confirmación de baja inesperada: «{d}»")
capturar_anotada(app, frame, "confirmar_baja", 2, f"Confirmación de la baja: «{d}».", [(".ma-ventana", "confirmación", VERDE if ok else ROJO)], VERDE if ok else ROJO, {"Mensaje": d})
frame.locator("#cmdRechazar").click()
esperar(app, 2)
leer_cod(app, frame, "002")
sigue = valores_art(frame)["Descripción"] == "Batidora"
if not sigue:
    falla("002 desapareció pese a cancelar la confirmación")
capturar_anotada(app, frame, "cancelado_002", 2, "Con la confirmación cancelada, 002 sigue en el maestro.", [("#txtDescripcion", "Batidora", VERDE if sigue else ROJO)], VERDE if sigue else ROJO, valores_art(frame))
frame.locator("#cmdEliminar").click()
esperar(app, 2)
frame.locator("#cmdAceptar").click()
esperar(app, 4)
m = aviso(app, frame, cerrar=False)
capturar_anotada(app, frame, "baja_002", 2, f"Baja de 002 con la confirmación aceptada: «{m}».", [(".av-ventana", "aviso", VERDE if m else ROJO)], VERDE if m else ROJO, {"Aviso": m})
if not m:
    falla("La baja de 002 no informa aviso")
aviso(app, frame)
leer_cod(app, frame, "002")
p = pregunta(frame)
ok = bool(p and "No Existe" in p)
if not ok:
    falla(f"002 sigue en el maestro tras la baja: {p}")
capturar_anotada(app, frame, "002_ya_no_esta", 2, f"Relectura de 002: «{p}».", [(".ma-ventana", "no existe", VERDE if ok else ROJO)] if p else [], VERDE if ok else ROJO, {"Pregunta": p})
if p:
    frame.locator("#cmdRechazar").click()
    esperar(app, 2)
leer_cod(app, frame, "015")
capturar_anotada(app, frame, "leido_015", 3, f"015 referenciado por expedientes: {valores_art(frame)}.", [("#cmdEliminar", "Eliminar", AZUL)], AZUL, valores_art(frame))
frame.locator("#cmdEliminar").click()
esperar(app, 2)
d = pregunta(frame)
frame.locator("#cmdAceptar").click()
esperar(app, 4)
m = aviso(app, frame, cerrar=False)
enuso = bool(m and re.search("(?i)en uso|referenc|expediente", m))
if enuso:
    falla(f"La baja del referenciado informa «{m}»; se esperaba la baja sin informar que está en uso")
if not m:
    falla("La baja del referenciado no informa aviso")
capturar_anotada(app, frame, "baja_015", 3, f"Baja de 015 (en 2 filas de artecnr), confirmación «{d}»: «{m}».", [(".av-ventana", "aviso", VERDE if m and not enuso else ROJO)], VERDE if m and not enuso else ROJO, {"Confirmación": d, "Aviso": m})
aviso(app, frame)
leer_cod(app, frame, "015")
p = pregunta(frame)
ok = bool(p and "No Existe" in p)
if not ok:
    falla(f"015 sigue en el maestro tras la baja: {p}")
capturar_anotada(app, frame, "015_ya_no_esta", 4, f"Relectura de 015: «{p}». Sus filas de artecnr se verifican con la BD (siguen apuntando al código).", [(".ma-ventana", "no existe", VERDE if ok else ROJO)] if p else [], VERDE if ok else ROJO, {"Pregunta": p})
capturar_anotada(app, frame, "cierre", 6, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: baja del referenciado y del sin uso con confirmación, y cancelar no elimina; falta el usuario sin permiso.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''
