"""Cuerpos de los casos de RF-03 (Mantenimiento de Artefactos) que no graban."""
CUERPOS = {}

CUERPOS["CP044"] = '''
app, frame = abrir_artefactos(page)
leer(app, frame, "024")
expect(frame.locator("#txtDescripcion")).to_have_value("Refrigeradora", timeout=30000)
e = estado(frame)
capturar_anotada(app, frame, "lectura_024", 2, "Código 024 existente: muestra sus datos y habilita Modificar y Eliminar.",
                 [("#txtDescripcion", "Refrigeradora", VERDE), ("#cmdModificar", "habilitado", VERDE), ("#cmdEliminar", "habilitado", VERDE)], VERDE, e)
assert (frame.locator("#txtPotencia").input_value(), frame.locator("#txtTotalH").input_value()) == ("160", "180"), e
assert frame.locator("#txtUsoDiario").input_value().startswith("6"), e
expect(frame.locator("#cmdModificar")).to_be_enabled()
expect(frame.locator("#cmdEliminar")).to_be_enabled()
frame.locator("#cmdCancelar").click()
expect(frame.locator("#txtCodigo")).to_be_enabled(timeout=15000)

leer(app, frame, "099")
dlg = frame.locator(".ma-ventana")
dlg.wait_for(timeout=30000)
capturar_anotada(app, frame, "pregunta_crear_099", 3, "Código 099 inexistente: la pantalla pregunta si se desea crear.",
                 [(".ma-ventana", "Pregunta", AZUL)], AZUL, {"Mensaje": dlg.locator(".ma-mensaje").inner_text()})
assert "No Existe" in dlg.inner_text(), dlg.inner_text()
frame.locator("#cmdAceptar").click()
expect(frame.locator("#txtDescripcion")).to_be_enabled(timeout=15000)
capturar_anotada(app, frame, "aceptar_habilita_alta", 4, "Al aceptar, el bloque de datos queda habilitado para el alta (no se graba).",
                 [("#txtDescripcion", "habilitado", VERDE), ("#cmdModificar", "acción de grabación", VERDE)], VERDE, estado(frame))
frame.locator("#cmdCancelar").click()
app.wait_for_timeout(1500)
confirma = frame.locator("[role=dialog] button", has_text=re.compile("Aceptar|^\\\\s*Si\\\\s*$|Sí"))
if confirma.count():
    confirma.first.click()
expect(frame.locator("#txtCodigo")).to_be_enabled(timeout=15000)

leer(app, frame, "099")
dlg.wait_for(timeout=30000)
frame.locator("#cmdRechazar").click()
app.wait_for_timeout(1500)
e = estado(frame)
capturar_anotada(app, frame, "rechazar_bloque_deshabilitado", 5, "Al rechazar, el bloque sigue deshabilitado y no se puede grabar.",
                 [("#txtDescripcion", "deshabilitado", VERDE), ("#cmdModificar", "deshabilitado", VERDE)], VERDE, e)
for s in ("#txtDescripcion", "#txtPotencia", "#txtUsoDiario", "#cmdModificar"):
    expect(frame.locator(s)).to_be_disabled()
'''

CUERPOS["CP061"] = '''
# Pasos 1-5. El paso 6 (usuario de solo lectura) NO se ejecuta: no hay cuenta disponible.
app, frame = abrir_artefactos(page)
e = estado(frame)
foco = frame.locator("app-mantar").evaluate("r => r.ownerDocument.activeElement.id")
e["Foco"] = foco
capturar_anotada(app, frame, "estado_al_abrir", 2, "Al abrir: campos vacíos; Leer, Ingresar y Eliminar deshabilitadas; foco en Código.",
                 [("#txtCodigo", "foco", VERDE), ("#cmdLeer", "", VERDE), ("#cmdModificar", "rótulo Ingresar", VERDE), ("#cmdEliminar", "", VERDE)], VERDE, e)
assert foco == "txtCodigo", e
for s in ("#txtCodigo", "#txtDescripcion", "#txtUsoDiario", "#txtPotencia"):
    assert frame.locator(s).input_value() == "", e
for s in ("#txtDescripcion", "#txtUsoDiario", "#txtPotencia", "#cmdLeer", "#cmdModificar", "#cmdEliminar"):
    expect(frame.locator(s)).to_be_disabled()
expect(frame.locator("#cmdModificar")).to_have_text(re.compile("Ingresar"))
assert frame.locator("button", has_text=re.compile("Cerrar|Salir")).count() == 0, "La pantalla ofrece Cerrar/Salir"
frame.locator("#txtCodigo").fill("024")
expect(frame.locator("#cmdLeer")).to_be_enabled()
capturar_anotada(app, frame, "codigo_informado", 3, "Con el código 024 informado se habilita Leer.", [("#cmdLeer", "habilitado", VERDE)], VERDE, estado(frame))
frame.locator("#cmdLeer").click()
expect(frame.locator("#txtDescripcion")).to_have_value("Refrigeradora", timeout=30000)
original = frame.locator("#txtUsoDiario").input_value()
expect(frame.locator("#txtUsoDiario")).to_be_enabled()
frame.locator("#txtUsoDiario").fill("5")
frame.locator("#txtUsoDiario").press("Tab")
capturar_anotada(app, frame, "antes_de_cancelar", 4, "Uso diario modificado sin grabar; se ejecuta Cancelar.",
                 [("#txtUsoDiario", "modificado sin grabar", AZUL), ("#cmdCancelar", "clic", AZUL)], AZUL, estado(frame))
frame.locator("#cmdCancelar").click()
app.wait_for_timeout(2500)
dlg = frame.locator("[role=dialog]")
pidio = dlg.count() > 0
capturar_anotada(app, frame, "respuesta_a_cancelar", 5,
                 "Cancelar pide confirmación." if pidio else "NO CUMPLE: Cancelar no pidió confirmación con datos sin grabar.",
                 [("[role=dialog]", "Confirmación", VERDE)] if pidio else [("#txtUsoDiario", "se descartó sin preguntar", ROJO)],
                 VERDE if pidio else ROJO, dict(estado(frame), **({"Diálogo": dlg.first.inner_text()} if pidio else {})))
assert pidio, "Cancelar no pidió confirmación habiendo datos sin grabar"
dlg.locator("button", has_text=re.compile("Aceptar|^\\\\s*Si\\\\s*$|Sí")).first.click()
expect(frame.locator("#txtCodigo")).to_have_value("", timeout=15000)
for s in ("#cmdLeer", "#cmdModificar", "#cmdEliminar", "#txtDescripcion"):
    expect(frame.locator(s)).to_be_disabled()
leer(app, frame, "024")
expect(frame.locator("#txtUsoDiario")).to_have_value(original, timeout=30000)
capturar_anotada(app, frame, "releido_sin_cambios", 5, f"Relectura de 024: el uso diario sigue en {original}; no se grabó.",
                 [("#txtUsoDiario", "sin cambios", VERDE)], VERDE, estado(frame))
'''

CUERPOS["CP068"] = '''
app, frame = abrir_artefactos(page)
md = abrir_buscador(app, frame)
titulo = md.locator(".xq-titulo").inner_text().strip()
cols = [t.strip() for t in md.locator("th").all_inner_texts()]
capturar_anotada(app, frame, "buscador_abierto", 2, f"Buscador «{titulo}» con {len(cols)} columnas: {', '.join(cols)}.", [("table.sm-tabla thead", "Columnas", AZUL)], AZUL)
assert titulo == "Consulta de Artefactos" and len(cols) == 4, (titulo, cols)
res, aviso = buscar(app, frame, md, "STEREO")
capturar_anotada(app, frame, "resultado_stereo", 4, f"Búsqueda STEREO: {res}. Incluye 007 Equipo Stereo.", [("tr.sm-fila", "007 Equipo Stereo", VERDE)], VERDE, {"Filas": res})
assert [r[:2] for r in res] == [["007", "Equipo Stereo"]] and aviso is None, (res, aviso)
'''

CUERPOS["CP069"] = '''
app, frame = abrir_artefactos(page)
md = abrir_buscador(app, frame)
res, aviso = buscar(app, frame, md, "")
sgtes = md.locator("button.sm-btn", has_text="Sgtes")
capturar_anotada(app, frame, "busqueda_sin_texto", 3, f"Sin texto: {len(res)} filas en la primera página; Sgtes {'habilitado' if sgtes.is_enabled() else 'deshabilitado'}.",
                 [("button.sm-btn:has-text('Sgtes')", "paginación", AZUL)], AZUL, {"Filas": len(res), "Primera": res[:1], "Última": res[-1:]})
assert res and aviso is None, (res, aviso)
codigos = [r[0] for r in res]
paginas = 1
while sgtes.is_enabled() and paginas < 10:
    sgtes.click()
    app.wait_for_timeout(2500)
    md.locator(".sm-tabla-loading").wait_for(state="hidden", timeout=45000)
    cerrar_aviso(app, frame)
    nuevos = [r[0] for r in filas(md) if r[0] not in codigos]
    if not nuevos:
        break
    codigos += nuevos
    paginas += 1
capturar_anotada(app, frame, "paginacion_completa", 3, f"Recorridas {paginas} página(s): {len(codigos)} artefactos distintos (BD: 32).", [], AZUL, {"Total": len(codigos)})
assert len(codigos) == 32, f"La búsqueda sin texto trae {len(codigos)} artefactos y la BD tiene 32"
fallas = []
def falla(m):
    fallas.append(m)
    print("  [NO CUMPLE]", m)
res, aviso = buscar(app, frame, md, "ZZZZ")
modal_abierto = md.count() > 0 and md.is_visible()
capturar_anotada(app, frame, "sin_coincidencias", 5, f"ZZZZ: aviso «{aviso}»; la ventana de búsqueda {'sigue abierta' if modal_abierto else 'se cerró sola'}.", [(".av-ventana", "Aviso", VERDE if modal_abierto else ROJO)], VERDE if modal_abierto else ROJO, {"Filas": len(res), "Aviso": aviso, "Ventana de búsqueda abierta": modal_abierto})
cerrar_aviso(app, frame)
if not (aviso and "No Existen" in aviso):
    falla(f"ZZZZ no informa resultado vacío: {aviso}")
if not modal_abierto:
    falla("Con ZZZZ la ventana de búsqueda se cierra sola al informar «No Existen más Registros»: no queda la grilla sin filas a la vista, como indica la matriz")
if not modal_abierto:
    md = abrir_buscador(app, frame)
largo = "ABCDEFGHIJ" * 6
md.locator("input.sm-input").fill(largo)
admitido = md.locator("input.sm-input").input_value()
md.locator("button.sm-btn", has_text="Buscar").click()
app.wait_for_timeout(3500)
aviso = frame.locator(".av-ventana .av-mensaje").inner_text().strip() if frame.locator(".av-ventana").count() else None
modal_abierto = md.count() > 0 and md.is_visible()
capturar_anotada(app, frame, "texto_de_60", 6, f"Texto de {len(admitido)} caracteres admitido; aviso «{aviso}»; la ventana {'sigue abierta' if modal_abierto else 'se cerró sola'}.",
                 [(".av-ventana", "Aviso", VERDE if modal_abierto else ROJO)], VERDE if modal_abierto else ROJO, {"Largo": len(admitido), "Aviso": aviso, "Ventana abierta": modal_abierto})
cerrar_aviso(app, frame)
if len(admitido) != 60:
    falla(f"El campo admite {len(admitido)} caracteres en vez de 60")
if aviso is not None and "No Existen" not in aviso:
    falla(f"El texto de 60 caracteres produce un mensaje de error: {aviso}")
if not modal_abierto:
    falla("Con el texto de 60 caracteres la ventana de búsqueda también se cierra sola")
capturar_anotada(app, frame, "cierre", 7, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Sin texto trae el listado; ZZZZ y 60 caracteres sin filas ni error.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''

CUERPOS["CP071"] = '''
app, frame = abrir_artefactos(page)
md = abrir_buscador(app, frame)
ok = md.locator("button.sm-btn-ok")
expect(ok).to_be_disabled()
capturar_anotada(app, frame, "confirmar_sin_fila", 2, "Sin fila elegida, Seleccionar está deshabilitado: no devuelve código y la búsqueda sigue abierta, sin mensaje.",
                 [("button.sm-btn-ok", "deshabilitado", VERDE)], VERDE, estado(frame))
assert md.is_visible() and frame.locator("#txtCodigo").input_value() == "" and frame.locator(".av-ventana").count() == 0
buscar(app, frame, md, "STEREO")
md.locator("tr.sm-fila", has_text="Equipo Stereo").click()
capturar_anotada(app, frame, "antes_de_seleccionar", 4, "Fila 007 Equipo Stereo elegida; se confirma con Seleccionar.", [("button.sm-btn-ok", "clic", AZUL)], AZUL)
ok.click()
md.wait_for(state="hidden", timeout=15000)
expect(frame.locator("#txtDescripcion")).to_have_value("Equipo Stereo", timeout=30000)
e = estado(frame)
capturar_anotada(app, frame, "codigo_elegido_leido", 5, "El código 007 queda en el campo, se despliegan sus datos y se habilitan Modificar y Eliminar.",
                 [("#txtCodigo", "007", VERDE), ("#txtDescripcion", "", VERDE), ("#cmdModificar", "habilitado", VERDE), ("#cmdEliminar", "habilitado", VERDE)], VERDE, e)
assert frame.locator("#txtCodigo").input_value() == "007" and frame.locator("#txtPotencia").input_value() == "100", e
expect(frame.locator("#cmdModificar")).to_be_enabled()
expect(frame.locator("#cmdEliminar")).to_be_enabled()
antes = estado(frame)
md = abrir_buscador(app, frame)
buscar(app, frame, md, "REFRIGERADORA")
md.locator("tr.sm-fila", has_text="Refrigeradora").click()
capturar_anotada(app, frame, "antes_de_cerrar", 6, "Fila 024 elegida; la búsqueda se cierra sin confirmar.", [("button.sm-btn-cancel", "clic", AZUL)], AZUL)
md.locator("button.sm-btn-cancel").click()
md.wait_for(state="hidden", timeout=15000)
app.wait_for_timeout(1500)
e = estado(frame)
capturar_anotada(app, frame, "pantalla_sin_cambios", 7, "Al cerrar sin confirmar, la pantalla conserva el 007.", [("#txtCodigo", "sigue 007", VERDE)], VERDE, e)
assert e == antes, (antes, e)
'''

CUERPOS["CP078"] = '''
fallas = []
def falla(m):
    fallas.append(m)
    print("  [NO CUMPLE]", m)
app, frame = abrir_artefactos(page)
md = abrir_buscador(app, frame)
capturar_anotada(app, frame, "buscador_abierto", 2, "Buscador de artefactos abierto.", [("input.sm-input", "Descripción", AZUL)], AZUL)
res, aviso = buscar(app, frame, md, "hornillas")
codigos = [r[0] for r in res]
orden_ok = codigos == ["005", "004"]
capturar_anotada(app, frame, "texto_intermedio", 3, f"«hornillas»: filas {codigos}; BD por descripción: ['005', '004']." + ("" if orden_ok else " NO CUMPLE: orden por código, no por descripción."),
                 [("table.sm-tabla tbody", "orden", VERDE if orden_ok else ROJO)], VERDE if orden_ok else ROJO, {"Filas": res})
if sorted(codigos) != ["004", "005"] or aviso:
    falla(f"«hornillas» no trae las 2 descripciones que lo contienen: {res} / {aviso}")
elif not orden_ok:
    falla(f"El resultado de «hornillas» sale en el orden {codigos} (por código); la matriz pide orden alfabético por descripción: 005 «Cocina con 2 hornillas grandes» antes que 004 «Cocina de 2 hornillas chicas»")
if not md.count():
    md = abrir_buscador(app, frame)
res, aviso = buscar(app, frame, md, "EST ES UNA PRUEBA")
capturar_anotada(app, frame, "mayusculas_sobre_minusculas", 4, f"Texto en mayúsculas encuentra la descripción en minúsculas: {res}.",
                 [("tr.sm-fila", "est es una prueba", VERDE)], VERDE, {"Filas": res})
if [r[0] for r in res] != ["051"] or aviso:
    falla(f"El texto en mayúsculas no trae la descripción en minúsculas (051): {res} / {aviso}")
capturar_anotada(app, frame, "cierre", 5, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Búsqueda por contenido, sin distinguir mayúsculas y en orden alfabético.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''

