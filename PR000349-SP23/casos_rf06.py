"""RF-06 Mantenimiento de Irregularidades (ANDESE1). CP064 solo observa; el resto graba en el catalogo (pedir autorizacion)."""
CUERPOS = {}

PRE = r'''
fallas = []
def falla(m):
    fallas.append(m)
    print("  [NO CUMPLE]", m)

escrituras = []
def guardia(route):
    u = route.request.url.split("/api/")[-1].split("?")[0]
    if route.request.method != "GET" and not re.match(r"(?i).*/(obtener|leer|buscar|consultar|listar|validar)", u):
        escrituras.append(u)
        route.abort()
    else:
        route.continue_()
page.context.route(re.compile(r"/api/", re.I), guardia)

app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Irregularidades"], "#cmdTipoActualizar", timeout_pantalla=60000, paso_excel=1)
frame.locator("table.grilla").nth(3).locator("tbody tr").first.wait_for(timeout=45000)
app.wait_for_timeout(2500)
G = ["Tipo de Irregularidad", "Irregularidad", "Relación", "Información Disponible"]

def grilla(i):
    return frame.locator("table.grilla").nth(i)

def filas(i):
    return [" ".join(t.split()) for t in grilla(i).locator("tbody tr").all_inner_texts()]

def elegida(i):
    s = grilla(i).locator("tbody tr.fila--seleccionada")
    return " ".join(s.first.inner_text().split()) if s.count() else None

def hab(*ids):
    return {i: ("deshabilitado" if frame.locator("#" + i).is_disabled() else "habilitado") for i in ids}

BOTONES = ("cmdTipoActualizar", "cmdTipoEliminar", "cmdIrregularidadActualizar", "cmdIrregularidadEliminar", "cmdRelacionQuitar", "cmdInfoActualizar", "cmdInfoEliminar")

def pie(i):
    m = re.search(r"Página \d+ de \d+ · [^\n]*", grilla(i).locator("xpath=ancestor::*[contains(., 'Página')][1]").first.inner_text())
    return m.group(0) if m else None

def elegir_fila(i, texto):
    grilla(i).locator("tbody tr", has_text=texto).first.click()
    app.wait_for_timeout(2500)
'''

CUERPOS["CP064"] = PRE + r'''
# Parcial: el paso 8 (usuario de solo lectura) no se ejecuta, no hay cuenta disponible.
sel = [elegida(i) for i in range(4)]
est = hab(*BOTONES)
e = {"Filas elegidas": sel, "Acciones": est}
ok = bool(sel[0] and sel[1] and sel[2]) and sel[3] is None
if not ok:
    falla(f"Selección inicial inesperada: {sel}")
capturar_anotada(app, frame, "estado_al_abrir", 2, f"Al abrir: elegidas {sel}; el catálogo de información disponible sin fila elegida.",
                 [("table.grilla >> nth=0", "tipo", VERDE), ("table.grilla >> nth=3", "sin elegir", VERDE if sel[3] is None else ROJO)], VERDE if ok else ROJO, e)
por_renglon = [grilla(i).locator("tbody button").count() for i in range(4)]
if any(por_renglon):
    falla(f"Hay botones por renglón: {por_renglon}")
esperado = {"cmdTipoActualizar": "habilitado", "cmdTipoEliminar": "habilitado", "cmdIrregularidadActualizar": "habilitado", "cmdIrregularidadEliminar": "habilitado", "cmdInfoActualizar": "deshabilitado", "cmdInfoEliminar": "deshabilitado"}
dif = {k: est[k] for k, v in esperado.items() if est[k] != v}
if dif:
    falla(f"Acciones al abrir distintas de lo esperado: {dif}")
capturar_anotada(app, frame, "acciones_al_abrir", 2, f"Acciones al abrir: {est}. Botones por renglón: {por_renglon}.",
                 [("#cmdTipoActualizar", "✓ tipo", VERDE), ("#cmdInfoActualizar", "✓ info", AZUL), ("#cmdRelacionQuitar", "✕ relación", AZUL)], VERDE if not dif else ROJO, {"Acciones": est, "Botones por renglón": por_renglon})
elegir_fila(0, "Conexiones Directas")
irr = filas(1)
if not any("IRR021" in f for f in irr):
    falla(f"IRR021 no está entre las irregularidades del tipo 12: {irr}")
else:
    elegir_fila(1, "IRR021")
est3 = hab(*BOTONES)
capturar_anotada(app, frame, "tipo12_irr021", 3, f"Tipo 12 e IRR021 elegidos: {est3}. Filas del tipo 12: {len(irr)}.",
                 [("#txtTipoCodigo", "12", AZUL), ("#txtIrregularidadCodigo", "IRR021", AZUL)], AZUL, {"Tipo": frame.locator("#txtTipoCodigo").input_value(), "Irregularidad": frame.locator("#txtIrregularidadCodigo").input_value(), "Acciones": est3, "Filas del tipo": irr})
antes_desc = frame.locator("#txtIrregularidadDescripcion").input_value()
frame.locator("#txtIrregularidadDescripcion").fill(antes_desc + " (prueba)")
app.wait_for_timeout(1500)
botones = frame.locator("body").evaluate("b => [...b.ownerDocument.querySelectorAll('button')].filter(e => e.getClientRects().length).map(e => [e.id, e.innerText.trim(), e.getAttribute('aria-label') || e.title || '', Math.round(e.getBoundingClientRect().top)])")
fuera = [b for b in botones if re.search(r"(?i)cerrar|salir|limpiar|reiniciar|cancelar|insertar|ingresar|nuevo", b[1] + b[2])]
if fuera:
    falla(f"Botones de reinicio/cierre/alta presentes: {fuera}")
capturar_anotada(app, frame, "descripcion_sin_grabar", 4, f"Descripción escrita sin grabar; controles visibles: {len(botones)} (solo Manual, ✓/✕ de cada marco y paginadores; sin cierre, reinicio ni salida).",
                 [("#txtIrregularidadDescripcion", "sin grabar", AZUL), (".btn-manual", "Manual", AZUL)], VERDE if not fuera else ROJO, {"Botones": [b[:3] for b in botones]})
if escrituras:
    falla(f"Se emitió una escritura al solo escribir en el campo: {escrituras}")
if frame.locator("#txtIrregularidadDescripcion").input_value() == antes_desc:
    falla("El texto escrito no quedó en el campo")
# volver a restablecer el campo sin grabar: se re-elige la fila
elegir_fila(1, "IRR021") if any("IRR021" in f for f in irr) else None
# mayor tipo visible
cuentas = {}
for t in ("11", "12", "13", "14", "15"):
    elegir_fila(0, t + " ")
    cuentas[t] = pie(1)
mayor = max(cuentas, key=lambda k: int(re.search(r"de (\d+)$", cuentas[k] or "de 0").group(1)))
elegir_fila(0, mayor + " ")
p1 = filas(1)
pie1 = pie(1)
capturar_anotada(app, frame, "paginacion", 6, f"Tipo con más filas visible: {mayor}. Primera página: {len(p1)} filas; {pie1}. Pies por tipo: {cuentas}.",
                 [("table.grilla >> nth=1", "irregularidades", AZUL)], AZUL, {"Pies por tipo": cuentas, "Primera página": p1})
if not any(int(re.search(r"de (\d+)$", c or "de 0").group(1)) >= 10 for c in cuentas.values()):
    falla(f"Ningún tipo visible en la grilla de tipos reúne 11 o 10 irregularidades (los tipos 4 y 1 no se muestran): {cuentas}")
capturar_anotada(app, frame, "cierre", 8, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Parcial: estado y acciones OK; falta el usuario de solo lectura.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''
