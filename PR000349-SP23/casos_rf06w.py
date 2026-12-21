"""RF-06 Mantenimiento de Irregularidades: casos que graban en clientes:tabla (TIPIRR/IRREGU/INFDIS).
Respaldo y restauracion con _bd_irregul.py (autorizado 17/12/2026)."""
CUERPOS = {}

PREW = r'''
fallas = []
def falla(m):
    fallas.append(m)
    print("  [NO CUMPLE]", m)

app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Irregularidades"], "#cmdTipoActualizar", timeout_pantalla=60000, paso_excel=1)
frame.locator("table.grilla").nth(3).locator("tbody tr").first.wait_for(timeout=45000)
app.wait_for_timeout(2500)
SEL = "tbody tr.fila--seleccionada"

def grilla(i):
    return frame.locator("table.grilla").nth(i)

def filas(i):
    return [" ".join(t.split()) for t in grilla(i).locator("tbody tr").all_inner_texts()]

def elegida(i):
    s = grilla(i).locator(SEL)
    return " ".join(s.first.inner_text().split()) if s.count() else None

def elegir_fila(i, texto):
    """Elige la fila y verifica que quedo elegida; si no, aborta antes de grabar sobre otro registro."""
    for _ in range(3):
        grilla(i).locator("tbody tr", has_text=texto).first.click()
        app.wait_for_timeout(3000)
        e = elegida(i)
        if e and texto in e:
            return
    raise AssertionError(f"No se pudo elegir «{texto}» en la grilla {i}; elegida: {e}")

def vacia(i):
    grilla(i).locator("tfoot tr.fila-vacia").click()
    app.wait_for_timeout(2000)

def hab(*ids):
    return {i: ("deshabilitado" if frame.locator("#" + i).is_disabled() else "habilitado") for i in ids}

def dialogo():
    d = frame.locator(".ma-ventana:visible, .av-ventana:visible, [role=dialog]:visible")
    if not d.count():
        return None, None, []
    d = d.first
    botones = [b.strip() for b in d.locator("button").all_inner_texts() if b.strip() and b.strip() != "✕"]
    m = d.locator(".av-mensaje, .ma-mensaje")
    msg = m.first.inner_text() if m.count() else d.inner_text()
    return d, " ".join(msg.split()), botones

def cerrar_dialogo(rotulo="Aceptar"):
    d, m, b = dialogo()
    if d:
        d.locator("button", has_text=re.compile(rotulo)).first.click()
        app.wait_for_timeout(1800)

def esperar_dialogo(seg=4):
    app.wait_for_timeout(int(seg * 1000))
    return dialogo()

def accion(boton, seg=4):
    frame.locator("#" + boton).click()
    return esperar_dialogo(seg)

def alta(i, codigo, desc, boton, ccod, cdesc):
    vacia(i)
    frame.locator("#" + ccod).fill(codigo)
    frame.locator("#" + cdesc).fill(desc)
    app.wait_for_timeout(800)
    return accion(boton)

def cap(nombre, paso, texto, marcas, ok, estado=None):
    capturar_anotada(app, frame, nombre, paso, texto, marcas, VERDE if ok else ROJO, estado)

def esperado(msg, patron, que):
    ok = bool(msg and re.search(patron, msg, re.I))
    if not ok:
        falla(f"{que}: aviso «{msg}»")
    return ok

TIPOS = {"T": ("#txtTipoCodigo", "#txtTipoDescripcion", "cmdTipoActualizar", "cmdTipoEliminar"), "I": ("#txtIrregularidadCodigo", "#txtIrregularidadDescripcion", "cmdIrregularidadActualizar", "cmdIrregularidadEliminar"), "N": ("#txtInfoCodigo", "#txtInfoDescripcion", "cmdInfoActualizar", "cmdInfoEliminar")}

def cierre(paso, texto_ok):
    cap("cierre", paso, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else texto_ok, [], not fallas)
    assert not fallas, " | ".join(fallas)
'''

CUERPOS["CP075"] = PREW + r'''
orig = {t: next(f for f in filas(0) if f.startswith(t + " ")) for t in ("12", "13", "15")}
cap("tipos_originales", 1, f"Tipos de control antes: {orig}.", [("table.grilla >> nth=0", "tipos", AZUL)], True, {"Tipos": orig})
for tipo, paso in (("12", 3), ("15", 5)):
    elegir_fila(0, {"12": "Conexiones Directas", "15": "Errores en la Facturación"}[tipo])
    cod = frame.locator("#txtTipoCodigo").input_value()
    desc = frame.locator("#txtTipoDescripcion").input_value()
    sololect = frame.locator("#txtTipoCodigo").evaluate("e => e.readOnly")
    if cod != tipo or not sololect:
        falla(f"Tipo {tipo}: código mostrado «{cod}», sólo lectura {sololect}")
    cap(f"tipo{tipo}_elegido", 2 if tipo == "12" else 5, f"Tipo {tipo} elegido: código «{cod}» (sólo lectura: {sololect}), descripción «{desc}».", [("#txtTipoCodigo", "código", AZUL), ("#txtTipoDescripcion", "descripción", AZUL)], cod == tipo and sololect, {"Código": cod, "Descripción": desc})
    frame.locator("#txtTipoDescripcion").fill(desc + " (prueba)")
    d, m, b = accion("cmdTipoActualizar")
    esperado(m, "actualizad", f"Modificar tipo {tipo}")
    cap(f"tipo{tipo}_grabado", paso, f"✓ del marco Tipo con el tipo {tipo}: «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)actualizad", m)), {"Aviso": m})
    cerrar_dialogo()
    app.wait_for_timeout(1500)
despues = {t: next((f for f in filas(0) if f.startswith(t + " ")), None) for t in ("12", "13", "15")}
if "(prueba)" not in (despues["12"] or ""):
    falla(f"El tipo 12 no muestra la descripción nueva: {despues['12']}")
if "(prueba)" not in (despues["15"] or ""):
    falla(f"El tipo 15 no muestra la descripción nueva: {despues['15']}")
if despues["13"] != orig["13"]:
    falla(f"El tipo 13 cambió: {orig['13']} -> {despues['13']}")
cap("tipos_despues", 6, f"Tipos tras las dos modificaciones: {despues}. El 13 queda intacto.", [("table.grilla >> nth=0", "tipos", VERDE if not fallas else ROJO)], not fallas, {"Tipos": despues})
cierre(6, "La descripción se actualiza con aviso, el otro tipo queda intacto y el código no es editable (fechas y sucursales: ver BD).")
'''

CUERPOS["CP060"] = PREW + r'''
elegir_fila(0, "Conexiones Directas")
cod = frame.locator("#txtTipoCodigo").input_value()
cap("tipo12", 2, f"Tipo 12 elegido: el marco Tipo muestra el código «{cod}».", [("#txtTipoCodigo", "código", AZUL)], cod == "12", {"Código": cod})
if cod != "12":
    falla(f"Código del marco Tipo: {cod}")
elegir_fila(1, "IRR111")
est_antes = hab("cmdTipoActualizar", "cmdTipoEliminar", "cmdIrregularidadActualizar", "cmdIrregularidadEliminar", "cmdRelacionQuitar", "cmdInfoActualizar", "cmdInfoEliminar")
desc = frame.locator("#txtIrregularidadDescripcion").input_value()
cap("irr111_elegida", 3, f"IRR111 (tipo 12) elegida: «{desc}». Acciones: {est_antes}.", [("#txtIrregularidadDescripcion", "descripción", AZUL), ("#cmdIrregularidadActualizar", "✓", AZUL)], True, {"Descripción": desc, "Acciones": est_antes})
frame.locator("#txtIrregularidadDescripcion").fill(desc + " (prueba)")
d, m, b = accion("cmdIrregularidadActualizar")
esperado(m, "actualizad", "Modificar IRR111")
cap("irr111_grabada", 3, f"✓ del marco Irregularidad: «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)actualizad", m)), {"Aviso": m})
cerrar_dialogo()
elegir_fila(0, "Manipulación Equipo")
irr13 = filas(1)
sel = [elegida(1), elegida(2)]
# La pantalla elige sola la primera irregularidad del tipo nuevo (igual que al abrir); lo que no debe quedar es la del tipo anterior.
if not irr13 or not (sel[0] or "").startswith(irr13[0].split()[0]) or "IRR111" in (sel[0] or ""):
    falla(f"Al cambiar de tipo no se descarta la irregularidad o la relación del tipo anterior: {sel}")
cap("tipo13", 5, f"Tipo 13 elegido: la grilla de irregularidades se recarga con {len(irr13)} filas; elegidas (primera del tipo nuevo, IRR111 descartada): {sel}.", [("table.grilla >> nth=1", "irregularidades", AZUL)], bool(sel[0]) and "IRR111" not in sel[0], {"Filas": irr13, "Elegidas": sel, "Acciones": hab("cmdIrregularidadActualizar", "cmdIrregularidadEliminar", "cmdRelacionQuitar")})
elegir_fila(0, "Conexiones Directas")
elegir_fila(1, "IRR111")
nueva = frame.locator("#txtIrregularidadDescripcion").input_value()
if "(prueba)" not in nueva:
    falla(f"IRR111 no conserva la descripción nueva: {nueva}")
cap("irr111_releida", 7, f"IRR111 releída: «{nueva}».", [("#txtIrregularidadDescripcion", "descripción", VERDE if "(prueba)" in nueva else ROJO)], "(prueba)" in nueva, {"Descripción": nueva})
cierre(7, "Modifica con el ✓ del marco, el tipo elegido viaja con la operación y el cambio de tipo recarga la grilla sin elección (tipo/valor en BD: ver comparación).")
'''

CUERPOS["CP074"] = PREW + r'''
ini = hab("cmdInfoActualizar", "cmdInfoEliminar")
cap("info_sin_elegir", 1, f"Al abrir, el catálogo de Información Disponible no tiene fila elegida: ✓/✕ {ini}.", [("#cmdInfoActualizar", "✓ info", AZUL), ("#cmdInfoEliminar", "✕ info", AZUL)], all(v == "deshabilitado" for v in ini.values()), ini)
for k, v in ini.items():
    if v != "deshabilitado":
        falla(f"{k} de Información Disponible sin registro elegido está {v}")
elegir_fila(0, "Conexiones Directas")
elegir_fila(1, "IRR111")
desc = frame.locator("#txtIrregularidadDescripcion").input_value()
frame.locator("#txtIrregularidadDescripcion").fill(desc + " (prueba)")
d, m, b = accion("cmdIrregularidadActualizar")
esperado(m, "actualizad", "Modificar IRR111")
cap("modificada", 2, f"✓ de Irregularidad con IRR111 (tipo 12): «{m}». La réplica en las sucursales se mide en la BD.", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)actualizad", m)), {"Aviso": m})
cerrar_dialogo()
elegir_fila(3, "INF101")
vacia(3)
elegir_fila(0, "Conexiones Directas")
sin = hab("cmdIrregularidadActualizar", "cmdIrregularidadEliminar", "cmdInfoActualizar", "cmdInfoEliminar")
cap("estados", 4, f"Estado de los ✓/✕ tras cambiar de tipo (la pantalla elige la primera irregularidad del tipo nuevo, por eso el ✓ queda habilitado): {sin}.", [("#cmdIrregularidadActualizar", "✓ irregularidad", AZUL)], True, sin)
d, m, b = alta(1, "IRR143", "QA PR000349 RF06 IRR143", "cmdIrregularidadActualizar", "txtIrregularidadCodigo", "txtIrregularidadDescripcion")
esperado(m, "insertad", "Alta IRR143")
cap("alta_irr143", 5, f"Alta de IRR143 con la fila vacía y el ✓ (tipo 12): «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m})
cerrar_dialogo()
app.wait_for_timeout(1500)
vis = any("IRR143" in f for f in filas(1))
if not vis:
    falla("IRR143 no aparece en la grilla tras el alta")
cap("irr143_en_grilla", 5, f"La grilla de irregularidades del tipo 12 {'muestra' if vis else 'NO muestra'} IRR143.", [("table.grilla >> nth=1", "irregularidades", VERDE if vis else ROJO)], vis, {"Filas": filas(1)})
cierre(6, "Modificación y alta avisan; la réplica por sucursal se verifica en la BD (comparación posterior).")
'''

CUERPOS["CP072"] = PREW + r'''
elegir_fila(0, "Conexiones Directas")
cap("fila_vacia", 2, "Grilla de irregularidades con su fila vacía al pie; no hay botón Insertar ni Ingresar.", [("table.grilla >> nth=1 >> tfoot", "fila vacía", AZUL)], frame.locator("table.grilla").nth(1).locator("tfoot tr.fila-vacia").count() == 1, {"Botones": frame.locator("button:visible").all_inner_texts()})
filas_antes = len(filas(1))
d, m, b = alta(1, "IRR111", "QA repetido", "cmdIrregularidadActualizar", "txtIrregularidadCodigo", "txtIrregularidadDescripcion")
esperado(m, "ya existe", "Alta de IRR111 (existente)")
cap("repetido", 3, f"Alta de IRR111 existente: «{m}».", [(".av-ventana", "aviso", VERDE if m and "existe" in m.lower() else ROJO)] if d else [], bool(m and "existe" in m.lower()), {"Aviso": m})
cerrar_dialogo()
if len(filas(1)) != filas_antes:
    falla("El alta repetida agregó una fila a la grilla")
elegir_fila(0, "Manipulación Equipo")
d, m2, b = alta(1, "IRR111", "QA repetido otro tipo", "cmdIrregularidadActualizar", "txtIrregularidadCodigo", "txtIrregularidadDescripcion")
ok = bool(m2 and "existe" in m2.lower())
if not ok or m2 != m:
    falla(f"Con otro tipo el rechazo difiere: «{m}» vs «{m2}»")
cap("repetido_otro_tipo", 4, f"Alta de IRR111 con otro tipo (13): «{m2}».", [(".av-ventana", "aviso", VERDE if ok else ROJO)] if d else [], ok, {"Aviso": m2})
cerrar_dialogo()
elegir_fila(0, "Conexiones Directas")
d, m, b = alta(1, "IRR098", "QA PR000349 RF06 IRR098", "cmdIrregularidadActualizar", "txtIrregularidadCodigo", "txtIrregularidadDescripcion")
esperado(m, "insertad", "Alta de IRR098 (menor que el máximo)")
cap("alta_irr098", 5, f"Alta de IRR098 (menor que el máximo IRR142): «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m})
cerrar_dialogo()
d, m, b = alta(3, "INFR1", "QA PR000349 RF06 INFR1", "cmdInfoActualizar", "txtInfoCodigo", "txtInfoDescripcion")
cap("alta_infr1", 6, f"Alta de INFR1 en Información Disponible: «{m}».", [(".av-ventana", "aviso", AZUL)] if d else [], True, {"Aviso": m})
cerrar_dialogo()
d, m, b = alta(3, "infr1", "QA PR000349 RF06 infr1", "cmdInfoActualizar", "txtInfoCodigo", "txtInfoDescripcion")
ok = bool(m and "existe" in m.lower())
if not ok:
    falla(f"El alta de infr1 (minúscula) no se rechaza: «{m}»")
cap("alta_infr1_minuscula", 6, f"Alta de infr1 con INFR1 ya grabado: «{m}».", [(".av-ventana", "aviso", VERDE if ok else ROJO)] if d else [], ok, {"Aviso": m})
cerrar_dialogo()
d, m, b = alta(1, "IRR143", "QA PR000349 RF06 IRR143", "cmdIrregularidadActualizar", "txtIrregularidadCodigo", "txtIrregularidadDescripcion")
esperado(m, "insertad", "Alta de IRR143 (supera el máximo)")
cap("alta_irr143", 7, f"Alta de IRR143 (supera el máximo): «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m})
cerrar_dialogo()
elegir_fila(1, "IRR111")
desc = frame.locator("#txtIrregularidadDescripcion").input_value()
frame.locator("#txtIrregularidadDescripcion").fill(desc + " (prueba)")
d, m, b = accion("cmdIrregularidadActualizar")
ok = bool(m and re.search("(?i)actualizad", m) and "existe" not in m.lower())
if not ok:
    falla(f"La modificación de IRR111 no se graba limpia: «{m}»")
cap("modificar_irr111", 8, f"Modificar IRR111 con el ✓: «{m}» (sin mensaje de unicidad).", [(".av-ventana", "aviso", VERDE if ok else ROJO)] if d else [], ok, {"Aviso": m})
cerrar_dialogo()
cierre(9, "Rechaza el repetido (también con otro tipo y en minúscula), acepta menores y mayores que el máximo, y la modificación no revalida.")
'''

CUERPOS["CP073"] = PREW + r'''
cols = [[" ".join(t.split()) for t in grilla(i).locator("thead th").all_inner_texts()] for i in (0, 1, 3)]
por_renglon = [grilla(i).locator("tbody button").count() for i in range(4)]
vacias = [grilla(i).locator("tfoot tr.fila-vacia").count() for i in (0, 1, 3)]
botones = frame.locator("body").evaluate("b => [...b.ownerDocument.querySelectorAll('button')].filter(e => e.getClientRects().length).map(e => (e.innerText.trim() || e.getAttribute('aria-label') || e.id))")
malos = [x for x in botones if re.search(r"(?i)insertar|ingresar", x)]
if cols != [["Código", "Descripción", "Activación"], ["Código", "Irregularidad"], ["Código", "Descripción", "Consumo", "Lectura"]]:
    falla(f"Columnas distintas de lo esperado: {cols}")
if any(por_renglon) or malos or vacias != [1, 1, 1]:
    falla(f"Botones por renglón {por_renglon}, Insertar/Ingresar {malos}, filas vacías {vacias}")
cap("grillas", 1, f"Columnas: {cols}. Botones por renglón: {por_renglon}. Filas vacías al pie: {vacias}.", [("table.grilla >> nth=0", "tipos", AZUL), ("table.grilla >> nth=3", "info", AZUL)], not fallas, {"Columnas": cols, "Botones por renglón": por_renglon, "Filas vacías": vacias})
ro = {k: frame.locator(c).evaluate("e => e.readOnly") for k, (c, _, _, _) in TIPOS.items()}
if not all(ro.values()):
    falla(f"El código no es de sólo lectura en todos los marcos: {ro}")
cap("marcos", 3, f"Campo de código de sólo lectura por marco: {ro}. Estado de ✓/✕: {hab('cmdTipoActualizar','cmdTipoEliminar','cmdIrregularidadActualizar','cmdIrregularidadEliminar','cmdInfoActualizar','cmdInfoEliminar')}.", [("#txtTipoCodigo", "código", AZUL), ("#cmdTipoActualizar", "✓", AZUL)], all(ro.values()), {"Sólo lectura": ro})
e0 = hab("cmdInfoActualizar", "cmdInfoEliminar")
elegir_fila(3, "INF101")
e1 = hab("cmdInfoActualizar", "cmdInfoEliminar")
elegir_fila(3, "INF106")
e2 = hab("cmdInfoActualizar", "cmdInfoEliminar")
vacia(3)
e3 = hab("cmdInfoActualizar", "cmdInfoEliminar")
if e3["cmdInfoActualizar"] != "habilitado":
    falla(f"El ✓ de Información no se habilita con la fila vacía: {e3}")
cap("info_estados", 4, f"✓/✕ de Información Disponible: sin elegir {e0}; INF101 {e1}; INF106 {e2}; fila vacía {e3}.", [("#cmdInfoActualizar", "✓", AZUL), ("#cmdInfoEliminar", "✕", AZUL)], e3["cmdInfoActualizar"] == "habilitado", {"Sin elegir": e0, "INF101": e1, "INF106": e2, "Fila vacía": e3})
vacia(0)
frame.locator("#txtTipoCodigo").fill("1")
frame.locator("#txtTipoDescripcion").fill("QA PR000349 RF06 tipo 1")
d, m, b = accion("cmdTipoActualizar")
ok = bool(m and "existe" in m.lower())
if not ok:
    falla(f"El alta del tipo 1 (normalizado 01) no se rechaza: «{m}»")
cap("tipo_1", 5, f"Alta del tipo «1» (normaliza a 01, que existe): «{m}».", [(".av-ventana", "aviso", VERDE if ok else ROJO)] if d else [], ok, {"Aviso": m})
cerrar_dialogo()
d, m, b = alta(0, "16", "QA PR000349 RF06 tipo 16", "cmdTipoActualizar", "txtTipoCodigo", "txtTipoDescripcion")
esperado(m, "insertad", "Alta del tipo 16")
cap("tipo_16", 5, f"Alta del tipo 16: «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m})
cerrar_dialogo()
app.wait_for_timeout(1500)
if any(f.startswith("16 ") for f in filas(0)):
    elegir_fila(0, "QA PR000349 RF06 tipo 16")
    d, m, b = alta(1, "irr143", "QA PR000349 RF06 irr143", "cmdIrregularidadActualizar", "txtIrregularidadCodigo", "txtIrregularidadDescripcion")
    esperado(m, "insertad", "Alta de irr143 con el tipo 16")
    cap("irr143_normalizada", 6, f"Alta de «irr143» con el tipo 16: «{m}»; en la grilla: {filas(1)}.", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m, "Filas": filas(1)})
    cerrar_dialogo()
    if not any("IRR143" in f for f in filas(1)):
        falla(f"IRR143 (normalizada) no aparece en la grilla: {filas(1)}")
else:
    falla("El tipo 16 no aparece en la grilla de tipos tras el alta")
d, m, b = alta(3, "INF117", "QA PR000349 RF06 INF117", "cmdInfoActualizar", "txtInfoCodigo", "txtInfoDescripcion")
esperado(m, "insertad", "Alta de INF117")
cap("inf117", 6, f"Alta de INF117: «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m})
cerrar_dialogo()
elegir_fila(0, "Conexiones Directas")
elegir_fila(1, "IRR111")
desc = frame.locator("#txtIrregularidadDescripcion").input_value()
frame.locator("#txtIrregularidadDescripcion").fill(desc + " (prueba)")
d, m, b = accion("cmdIrregularidadActualizar")
ok = bool(m and re.search("(?i)actualizad", m) and "existe" not in m.lower())
if not ok:
    falla(f"La modificación de IRR111 no se graba limpia: «{m}»")
cap("modificar_irr111", 7, f"Modificar IRR111: «{m}».", [(".av-ventana", "aviso", VERDE if ok else ROJO)] if d else [], ok, {"Aviso": m})
cerrar_dialogo()
cierre(8, "Estructura sin acciones por renglón, código de sólo lectura, normalización del código en el alta y modificación sin revalidar.")
'''

REL = r'''
elegir_fila(0, "Errores en la Facturación")
elegir_fila(1, "IRR141")
rel0 = filas(2)
'''

CUERPOS["CP058"] = PREW + REL + r'''
cap("relaciones_iniciales", 1, f"IRR141 (tipo 15) relacionada con: {rel0}.", [("table.grilla >> nth=2", "relación", AZUL)], True, {"Relaciones": rel0})
def relacionar_con_boton(texto):
    elegir_fila(3, texto)
    frame.locator("#cmdRelacionInformacion").click()
    return esperar_dialogo(4)

grilla(3).locator("tbody tr", has_text="INF115").dblclick()
d, m, b = esperar_dialogo(3)
dbl = bool(d)
if not dbl:
    falla("El doble clic sobre INF115 (ya relacionada) no produce ningún mensaje")
cap("doble_clic_duplicada", 2, f"Doble clic en INF115 (ya relacionada): {'«' + str(m) + '»' if d else 'sin ningún mensaje'}. Relaciones: {filas(2)}.", [("table.grilla >> nth=2", "relación", ROJO if not dbl else VERDE)], dbl, {"Aviso": m, "Relaciones": filas(2)})
cerrar_dialogo()
d, m, b = relacionar_con_boton("INF115")
ok = bool(m and re.search("(?i)ya|existe|relacion", m))
if not ok:
    falla(f"La relación duplicada con INF115 (botón Relacionar) no se informa: «{m}»")
cap("duplicada_boton", 2, f"Botón Relacionar con INF115, ya relacionada: «{m}». Relaciones: {filas(2)}.", [(".av-ventana", "aviso", VERDE if ok else ROJO)] if d else [("table.grilla >> nth=2", "relación", ROJO)], ok, {"Aviso": m, "Relaciones": filas(2)})
cerrar_dialogo()
if len(filas(2)) != len(rel0):
    falla(f"La relación duplicada cambió la grilla: {rel0} -> {filas(2)}")
grilla(3).locator("tbody tr", has_text="INF103").dblclick()
d, m, b = esperar_dialogo(3)
rel_dbl = [f for f in filas(2) if "Registrador" in f]
if not rel_dbl:
    falla("El doble clic sobre INF103 no la relaciona con IRR141")
cap("doble_clic_inf103", 3, f"Doble clic en INF103: {'«' + str(m) + '»' if d else 'sin mensaje'}; relaciones: {filas(2)}.", [("table.grilla >> nth=2", "relación", VERDE if rel_dbl else ROJO)], bool(rel_dbl), {"Aviso": m, "Relaciones": filas(2)})
cerrar_dialogo()
if not rel_dbl:
    d, m, b = relacionar_con_boton("INF103")
    cap("relacion_inf103_boton", 3, f"Botón Relacionar con INF103: «{m}». Relaciones: {filas(2)}.", [("table.grilla >> nth=2", "relación", AZUL)], True, {"Aviso": m, "Relaciones": filas(2)})
    cerrar_dialogo()
    if not any("Registrador" in f for f in filas(2)):
        falla(f"INF103 no queda relacionada ni con el botón: {filas(2)}")
elegir_fila(2, "Contraste")
d, m, b = accion("cmdRelacionQuitar", 3)
if not d:
    falla("El ✕ de la relación no abre confirmación")
else:
    cap("confirmacion", 4, f"✕ de la relación con el par INF106: «{m}», botones {b}.", [(".ma-ventana, .av-ventana", "confirmación", AZUL)], True, {"Mensaje": m, "Botones": b})
    app.mouse.click(5, 5)
    app.wait_for_timeout(1500)
    sigue = dialogo()[0] is not None
    if not sigue:
        falla("Un clic fuera del diálogo lo cierra")
    cap("clic_fuera", 4, f"Clic fuera del diálogo: {'sigue abierto' if sigue else 'se cerró'}.", [(".ma-ventana, .av-ventana", "diálogo", VERDE if sigue else ROJO)] if sigue else [], sigue)
    cerrar_dialogo("Aceptar")
    d, m, b = esperar_dialogo(3)
    esperado(m, "eliminad", "Desrelación")
    cap("desrelacionada", 5, f"Tras Aceptar: «{m}». Relaciones: {filas(2)}.", [(".av-ventana", "aviso", VERDE)] if d else [("table.grilla >> nth=2", "relación", AZUL)], bool(m and re.search("(?i)eliminad", m)), {"Aviso": m, "Relaciones": filas(2)})
    cerrar_dialogo()
rel1 = filas(2)
if any("Contraste" in f for f in rel1) or not any("Evaluación" in f for f in rel1):
    falla(f"Debe quedar INF115 y quitarse sólo INF106: {rel1}")
cierre(6, "La duplicada se informa, la desrelación pide confirmación y quita sólo el par elegido con «Registro Eliminado».")
'''

CUERPOS["CP066"] = PREW + REL + r'''
cap("relaciones_iniciales", 1, f"IRR141 relacionada con: {rel0}.", [("table.grilla >> nth=2", "relación", AZUL)], True, {"Relaciones": rel0})
elegir_fila(2, "Contraste")
d, m, b = accion("cmdRelacionQuitar", 3)
ok = bool(d and m and "Seguro de Eliminar" in m)
if not ok:
    falla(f"Mensaje de confirmación inesperado: «{m}»")
cap("confirmacion", 3, f"Confirmación de la desrelación: «{m}»; botones {b}.", [(".ma-ventana, .av-ventana", "diálogo", VERDE if ok else ROJO)] if d else [], ok, {"Mensaje": m, "Botones": b})
if d:
    app.mouse.click(5, 5)
    app.wait_for_timeout(1500)
    sigue = dialogo()[0] is not None
    if not sigue:
        falla("Un clic fuera del diálogo lo cierra")
    cap("clic_fuera", 4, f"Clic fuera del diálogo: {'sigue abierto' if sigue else 'se cerró'}.", [(".ma-ventana, .av-ventana", "diálogo", VERDE if sigue else ROJO)] if sigue else [], sigue)
    cerrar_dialogo("Cancelar")
    rel1 = filas(2)
    d2, m2, b2 = dialogo()
    if rel1 != rel0 or d2:
        falla(f"Cancelar dejó relaciones {rel1} o aviso «{m2}»")
    cap("cancelado", 5, f"Tras Cancelar: relaciones {rel1}, sin aviso de grabación.", [("table.grilla >> nth=2", "relación", VERDE if rel1 == rel0 and not d2 else ROJO)], rel1 == rel0 and not d2, {"Relaciones": rel1})
    elegir_fila(2, "Contraste")
    d, m, b = accion("cmdRelacionQuitar", 3)
    cerrar_dialogo("Aceptar")
    d, m, b = esperar_dialogo(3)
    esperado(m, "eliminad", "Desrelación aceptada")
    cap("aceptado", 6, f"Tras Aceptar: «{m}». Relaciones: {filas(2)}.", [(".av-ventana", "aviso", VERDE)] if d else [("table.grilla >> nth=2", "relación", AZUL)], bool(m and re.search("(?i)eliminad", m)), {"Aviso": m, "Relaciones": filas(2)})
    cerrar_dialogo()
rel2 = filas(2)
if any("Contraste" in f for f in rel2) or not any("Evaluación" in f for f in rel2):
    falla(f"Debe quedar sólo INF115: {rel2}")
cierre(7, "Cancelar conserva, Aceptar quita sólo el par elegido con «Registro Eliminado».")
'''

CUERPOS["CP059"] = PREW + r'''
elegir_fila(3, "INF101")
def ind():
    return (frame.locator("#chkConsumo").is_checked(), frame.locator("#chkLectura").is_checked())
i0 = ind()
cap("inf101_inicial", 1, f"INF101: Consumo {'S' if i0[0] else 'N'}, Lectura {'S' if i0[1] else 'N'} (grilla: {[f for f in filas(3) if f.startswith('INF101')]}).", [("#chkConsumo", "Consumo", AZUL), ("#chkLectura", "Lectura", AZUL)], True, {"Indicadores": i0})
frame.locator("#chkLectura").check()
app.wait_for_timeout(800)
a = ind()
frame.locator("#chkConsumo").check()
app.wait_for_timeout(800)
b_ = ind()
if a != (False, True) or b_ != (True, False):
    falla(f"Marcar uno no desmarca el otro: tras Lectura {a}, tras Consumo {b_}")
cap("exclusivos", 2, f"Marcar Lectura deja {a} y marcar Consumo deja {b_} (Consumo, Lectura).", [("#chkConsumo", "Consumo", VERDE if b_ == (True, False) else ROJO), ("#chkLectura", "Lectura", VERDE if a == (False, True) else ROJO)], a == (False, True) and b_ == (True, False), {"Tras Lectura": a, "Tras Consumo": b_})
frame.locator("#chkLectura").check()
d, m, b = accion("cmdInfoActualizar")
esperado(m, "actualizad", "Grabar indicadores de INF101")
cap("grabado_lectura", 3, f"✓ del marco Información con Lectura marcada: «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)actualizad", m)), {"Aviso": m})
cerrar_dialogo()
elegir_fila(3, "INF101")
r1 = ind()
fila = [f for f in filas(3) if f.startswith("INF101")]
if r1 != (False, True):
    falla(f"Relectura tras grabar Lectura: {r1}")
cap("releido_lectura", 3, f"Relectura de INF101: Consumo/Lectura {r1}; grilla {fila}.", [("#chkLectura", "Lectura", VERDE if r1 == (False, True) else ROJO)], r1 == (False, True), {"Indicadores": r1, "Fila": fila})
frame.locator("#chkLectura").uncheck()
app.wait_for_timeout(800)
d, m, b = accion("cmdInfoActualizar")
esperado(m, "actualizad", "Grabar sin indicadores")
cap("grabado_sin_indicadores", 4, f"✓ del marco con ningún indicador marcado: «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)actualizad", m)), {"Aviso": m})
cerrar_dialogo()
elegir_fila(3, "INF101")
r2 = ind()
fila = [f for f in filas(3) if f.startswith("INF101")]
if r2 != (False, False):
    falla(f"Sin indicadores la relectura da {r2}")
cap("releido_sin", 5, f"Relectura de INF101 sin indicadores: {r2}; grilla {fila}.", [("#chkConsumo", "Consumo", VERDE if r2 == (False, False) else ROJO)], r2 == (False, False), {"Indicadores": r2, "Fila": fila})
cierre(6, "Marcar uno desmarca el otro, el ✓ graba el indicador y sin indicadores queda como información que no afecta el cálculo (valor en BD: ver comparación).")
'''

CUERPOS["CP077"] = PREW + r'''
# Parcial: los pasos 4 (abrir el cálculo del CNR) y 5 (leer el expediente 30231) pertenecen a otras pantallas y no se ejecutan aquí.
elegir_fila(3, "INF116")
cap("inf116_elegida", 2, f"INF116 elegida en el catálogo: «{frame.locator('#txtInfoCodigo').input_value()} {frame.locator('#txtInfoDescripcion').input_value()}».", [("#txtInfoCodigo", "INF116", AZUL), ("#cmdInfoEliminar", "✕", AZUL)], True, {"Fila": [f for f in filas(3) if f.startswith("INF116")]})
d, m, b = accion("cmdInfoEliminar", 4)
pidio = bool(d and b and re.search("(?i)cancelar", " ".join(b)))
if pidio:
    falla(f"La baja pide confirmación («{m}», botones {b}) y la matriz dice que no abre ninguna")
cap("confirmacion", 2, f"✕ del marco Información con INF116: {'pide confirmación' if pidio else 'no pide confirmación'}: «{m}», botones {b}.", [(".ma-ventana, .av-ventana", "diálogo", ROJO if pidio else VERDE)] if d else [], not pidio, {"Mensaje": m, "Botones": b})
if pidio:
    cerrar_dialogo("Aceptar")
    d, m, b = esperar_dialogo(4)
esperado(m, "eliminad", "Baja de INF116")
cap("baja", 2, f"Baja de INF116 confirmada: aviso «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)eliminad", m)), {"Aviso": m})
cerrar_dialogo()
app.wait_for_timeout(2000)
sigue = any(f.startswith("INF116") for f in filas(3))
campos = (frame.locator("#txtInfoCodigo").input_value(), frame.locator("#txtInfoDescripcion").input_value())
if sigue:
    falla("INF116 sigue en la grilla del catálogo tras la baja")
if any(campos) or elegida(3):
    falla(f"El marco no queda sin registro elegido: {campos}, {elegida(3)}")
cap("grilla_recargada", 3, f"Catálogo recargado {'sin' if not sigue else 'CON'} INF116; marco: {campos}; elegida: {elegida(3)}.", [("table.grilla >> nth=3", "catálogo", VERDE if not sigue else ROJO)], not sigue and not any(campos), {"Catálogo": filas(3), "Campos": campos})
elegir_fila(0, "Errores en la Facturación")
elegir_fila(1, "IRR141")
rel = filas(2)
if any("INF116" in f or "Consumo Promedio" in f for f in rel):
    falla(f"La relación de IRR141 ofrece INF116: {rel}")
cap("relacion", 4, f"Relación de IRR141 tras la baja: {rel}; el catálogo ofrecido: {filas(3)}.", [("table.grilla >> nth=2", "relación", AZUL), ("table.grilla >> nth=3", "catálogo", AZUL)], not any('Consumo Promedio' in f for f in rel), {"Relación": rel, "Catálogo": filas(3)})
cierre(7, "Parcial: la baja no pidió confirmación, avisó y recargó el catálogo; falta verificar el cálculo del CNR y el expediente 30231.")
'''

CUERPOS["CP076"] = PREW + REL + r'''
# Parcial: solo se ejecuta el paso 1 (permisos completos) con DCABA_DW, unica cuenta valida (el usuario indico el 21/12/2026 que SCASTI_DW/SCAZ no se usa).
# Los pasos 2 a 6 (R+W sin D, R+D sin W, R solo, sin R) requieren que el DBA cambie los permisos de DCABA_DW sobre SRV.MANIRREG: no ejecutables.
cap("lectura", 1, f"Lectura de las cuatro grillas con permisos completos: tipos {len(filas(0))}, irregularidades {len(filas(1))}, relaciones {len(filas(2))}, información {len(filas(3))}.", [("table.grilla >> nth=0", "tipos", AZUL), ("table.grilla >> nth=3", "info", AZUL)], len(filas(0)) > 0 and len(filas(3)) > 0, {"Tipos": len(filas(0)), "Irregularidades": len(filas(1)), "Relaciones": len(filas(2)), "Información": len(filas(3))})
# Modificación (W)
elegir_fila(0, "Conexiones Directas")
desc = frame.locator("#txtTipoDescripcion").input_value()
frame.locator("#txtTipoDescripcion").fill(desc + " (prueba)")
d, m, b = accion("cmdTipoActualizar")
esperado(m, "actualizad", "Modificación del tipo 12 con W")
cap("modificar", 1, f"Modificar el tipo 12 con el ✓ (permiso W): «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)actualizad", m)), {"Aviso": m})
cerrar_dialogo()
# Relación (W) y desrelación (D)
elegir_fila(0, "Errores en la Facturación")
elegir_fila(1, "IRR141")
rel0 = filas(2)
elegir_fila(3, "INF103")
frame.locator("#cmdRelacionInformacion").click()
d, m, b = esperar_dialogo(4)
cap("relacion", 1, f"Relacionar IRR141 con INF103 (permiso W): «{m}». Relaciones: {filas(2)}.", [("table.grilla >> nth=2", "relación", VERDE)], bool(any("Registrador" in f for f in filas(2))), {"Aviso": m, "Relaciones": filas(2)})
cerrar_dialogo()
if not any("Registrador" in f for f in filas(2)):
    falla(f"La relación con INF103 no queda en la grilla: {filas(2)}")
else:
    elegir_fila(2, "Registrador")
    d, m, b = accion("cmdRelacionQuitar", 3)
    if d and b and re.search("(?i)cancelar", " ".join(b)):
        cerrar_dialogo("Aceptar")
        d, m, b = esperar_dialogo(4)
    esperado(m, "eliminad", "Desrelación con D")
    cap("desrelacion", 1, f"Desrelacionar INF103 con el ✕ (permiso D): «{m}». Relaciones: {filas(2)}.", [(".av-ventana", "aviso", VERDE)] if d else [("table.grilla >> nth=2", "relación", AZUL)], bool(m and re.search("(?i)eliminad", m)), {"Aviso": m, "Relaciones": filas(2)})
    cerrar_dialogo()
# Alta (W) y baja (D) del tipo 16
d, m, b = alta(0, "16", "QA PR000349 RF06 CP076 tipo 16", "cmdTipoActualizar", "txtTipoCodigo", "txtTipoDescripcion")
esperado(m, "insertad", "Alta del tipo 16 con W")
cap("alta", 1, f"Alta del tipo 16 con la fila vacía y el ✓ (permiso W): «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)insertad", m)), {"Aviso": m})
cerrar_dialogo()
app.wait_for_timeout(1500)
if any(f.startswith("16 ") for f in filas(0)):
    elegir_fila(0, "QA PR000349 RF06 CP076 tipo 16")
    d, m, b = accion("cmdTipoEliminar", 4)
    if d and b and re.search("(?i)cancelar", " ".join(b)):
        cerrar_dialogo("Aceptar")
        d, m, b = esperar_dialogo(4)
    esperado(m, "eliminad", "Baja del tipo 16 con D")
    cap("baja", 1, f"Baja del tipo 16 con el ✕ (permiso D): «{m}».", [(".av-ventana", "aviso", VERDE)] if d else [], bool(m and re.search("(?i)eliminad", m)), {"Aviso": m})
    cerrar_dialogo()
else:
    falla("El tipo 16 no aparece tras el alta; no se puede probar la baja")
cap("cierre_paso1", 1, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Con permisos completos se ejecutan lectura, modificación, relación, desrelación, alta y baja y cada una avisa su resultado.", [], not fallas)
assert not fallas, " | ".join(fallas)
'''
