"""RF-05 (Irregularidad vs Hurto). Requiere IRR141 e IRR142 SIN fila en cnr_irregularidad (_bd_irreghurto.py aplicar)."""
CUERPOS = {}

_ABRIR = '''
app, frame = abrir_aplicacion(page, ["Comercial", "Irregularidad Vs Hurto"], "app-irreghur", timeout_pantalla=60000, paso_excel=1)
frame.locator("tbody tr").first.wait_for(timeout=45000)
app.wait_for_timeout(1500)
combo = frame.locator("#txtIrregularidadDesc")
chk = frame.locator("#chkIndicadorHurto")


def ver():
    return {"Código": frame.locator("#txtIrregularidad").input_value(), "Indicador de Hurto": "marcado (S)" if chk.is_checked() else "sin marcar"}
'''

CUERPOS["CP055"] = _ABRIR + '''
texto = frame.locator("app-irreghur").inner_text()
total = re.search(r"(\\d+) registros", texto).group(1)
pagina = re.search(r"Página \\d+ de \\d+", texto).group(0)
e = dict(ver(), **{"Total": total, "Paginación": pagina})
capturar_anotada(app, frame, "grilla_al_abrir", 1, f"La grilla informa {total} registros, {pagina}; queda elegido el primero (IRR001).",
                 [("tbody tr:first-child", "primer registro", VERDE), ("#txtIrregularidad", "IRR001", VERDE)], VERDE, e)
filas = []
siguiente = frame.get_by_role("button", name="Siguiente")
for n in range(1, 6):
    filas += [[c.strip() for c in t.split("\\t")] for t in frame.locator("tbody tr").all_inner_texts() if t.strip()]
    capturar_anotada(app, frame, f"pagina_{n}", 2, f"Página {n}: {len(filas)} filas recorridas.", [("tbody", "registros con calificación", AZUL)], AZUL)
    if siguiente.is_disabled():
        break
    siguiente.click()
    app.wait_for_timeout(1500)
codigos = [f[0] for f in filas]
ausentes = [c for c in ("IRR141", "IRR142") if c not in codigos]
capturar_anotada(app, frame, "irr141_e_irr142_ausentes", 3, f"{len(codigos)} filas; sin calificación y ausentes de la grilla: {', '.join(ausentes)}.",
                 [("tbody", "última página: no figuran IRR141 ni IRR142", VERDE)], VERDE, {"Filas": len(codigos), "Ausentes": ausentes})
assert int(total) == 55 and len(codigos) == 55 and len(set(codigos)) == 55, (total, len(codigos))
assert ausentes == ["IRR141", "IRR142"], ausentes
assert all(f[-1] in ("S", "N") for f in filas), filas
assert e["Código"] == "IRR001", e
'''

CUERPOS["CP056"] = _ABRIR + '''
def elegir(codigo, esperado, paso, nombre, texto):
    combo.select_option(codigo)
    app.wait_for_timeout(2000)
    e = ver()
    bien = e["Código"] == codigo and chk.is_checked() == esperado
    capturar_anotada(app, frame, nombre, paso, texto if bien else f"NO CUMPLE: {codigo} muestra {e['Indicador de Hurto']}.",
                     [("#txtIrregularidad", codigo, VERDE if bien else ROJO), ("#chkIndicadorHurto", e["Indicador de Hurto"], VERDE if bien else ROJO)],
                     VERDE if bien else ROJO, e)
    assert bien, (codigo, esperado, e)


elegir("IRR022", True, 1, "irr022_marcado", "IRR022 (S): el indicador aparece marcado.")
elegir("IRR141", False, 2, "irr141_en_blanco", "IRR141 sin calificación: el indicador queda sin marcar, no hereda el S anterior.")
elegir("IRR022", True, 3, "irr022_otra_vez", "De vuelta a IRR022: marcado.")
elegir("IRR010", False, 4, "irr010_sin_marcar", "IRR010 (N): sin marcar.")
'''

CUERPOS["CP057"] = _ABRIR + '''
def catalogo():
    return frame.locator("#txtIrregularidadDesc option").evaluate_all("o => o.map(x => [x.value, x.text.trim()])")

cat0 = catalogo()
combo.select_option("IRR131")
app.wait_for_timeout(2000)
antes = chk.is_checked()
capturar_anotada(app, frame, "irr131_antes", 1, f"IRR131 antes: indicador {'marcado' if antes else 'sin marcar'}; el catálogo tiene {len(cat0)} irregularidades.",
                 [("#txtIrregularidad", "IRR131", AZUL), ("#chkIndicadorHurto", "indicador", AZUL)], AZUL, dict(ver(), Catálogo=len(cat0)))
chk.check()
app.wait_for_timeout(1000)
capturar_anotada(app, frame, "irr131_marcado", 2, "IRR131 con «Indicador de Hurto» marcado, antes de grabar.", [("#chkIndicadorHurto", "marcado", AZUL), ("#cmdModificar", "Modificar", AZUL)], AZUL, ver())
fallas = []
frame.locator("#cmdModificar").click()
app.wait_for_timeout(4000)
dlg = frame.locator(".ma-ventana")
confirmo_antes = dlg.count() > 0
av = frame.locator(".av-ventana")
m = " ".join(av.locator(".av-mensaje").first.inner_text().split()) if av.count() else None
if confirmo_antes:
    fallas.append("Pidió confirmación previa: " + dlg.first.inner_text().replace(chr(10), " "))
if not m:
    fallas.append("No informa aviso tras grabar")
capturar_anotada(app, frame, "grabado", 3, f"Grabación de IRR131: aviso «{m}»; la pantalla muestra {ver()['Indicador de Hurto']}.",
                 [(".av-ventana", "aviso", VERDE if m and not confirmo_antes else ROJO), ("#chkIndicadorHurto", "indicador", VERDE)], VERDE if m and not confirmo_antes else ROJO, dict(ver(), Aviso=m))
if av.count():
    frame.locator(".av-ventana button.av-aceptar").first.click()
    app.wait_for_timeout(1500)
mostrado = chk.is_checked()
if not mostrado:
    fallas.append("La pantalla no muestra el indicador marcado tras grabar")
page.reload()
app, frame = abrir_aplicacion(page, ["Comercial", "Irregularidad Vs Hurto"], "app-irreghur", timeout_pantalla=60000, paso_excel=1)
frame.locator("tbody tr").first.wait_for(timeout=45000)
combo = frame.locator("#txtIrregularidadDesc")
chk = frame.locator("#chkIndicadorHurto")
combo.select_option("IRR131")
app.wait_for_timeout(2000)
despues = chk.is_checked()
cat1 = catalogo()
if not despues:
    fallas.append("Tras recargar, IRR131 no conserva el indicador")
if cat1 != cat0:
    fallas.append("El catálogo cambió de códigos o descripciones")
capturar_anotada(app, frame, "releido", 4, f"Relectura de IRR131: {'marcado' if despues else 'sin marcar'}; catálogo {'idéntico' if cat1 == cat0 else 'DISTINTO'} ({len(cat1)} irregularidades).",
                 [("#chkIndicadorHurto", "indicador", VERDE if despues else ROJO)], VERDE if not fallas else ROJO, dict(ver(), Catálogo=len(cat1)))
capturar_anotada(app, frame, "cierre", 5, ("NO CUMPLE: " + "; ".join(fallas))[:220] if fallas else "Graba de inmediato, sin confirmación previa; el catálogo conserva códigos y descripciones.", [], VERDE if not fallas else ROJO)
assert not fallas, " | ".join(fallas)
'''
