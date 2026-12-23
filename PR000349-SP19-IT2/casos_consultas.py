"""Cuerpos de los casos de RF-01 y RF-02 de PR000349-SP19 (se insertan en cada CPxxx.py desde generate_scripts.py)."""

CUERPOS = {}

ABRIR_A = '''app, fr, api = abrir_pantalla(page, RUTA_CONSULTA)
capturar_paso(app, "pantalla_consulta", paso_excel=1)
'''
ABRIR_B = '''app, fr, api = abrir_pantalla(page, RUTA_GENERAL)
capturar_paso(app, "pantalla_consulta_general", paso_excel=1)
'''
# consulta general base: rango de una semana en Recepcion y Asignacion
LEER_B = '''poner_fechas(fr)
status, total = leer_general(app, fr, api)
capturar_paso(app, "resultado_rango", paso_excel=3)
assert status == 200 and filas(fr), f"La consulta base no devolvio filas (HTTP {status}, mensaje: {mensaje(fr)!r})"
print(f"  consulta base {RANGO}: totalRegistros={total}, filas cargadas={len(filas(fr))}")
'''

# =================================================================================================== RF-01
CUERPOS["CP001"] = ABRIR_A + '''
api.clear()
boton(fr, "Leer").click()
app.wait_for_timeout(2500)
capturar_paso(app, "leer_sin_suministro", paso_excel=2)
verificar("Falta ingresar Suministro." in mensaje(fr), f"Leer sin suministro muestra 'Falta ingresar Suministro.' (se vio: {mensaje(fr)!r})")
verificar(not llamadas(api, "ObtenerMantenimientos"), "Leer sin suministro no envia ninguna consulta")
aceptar(app, fr)
verificar(not filas(fr) and boton(fr, "Consultar").is_disabled(), "La pantalla queda en su estado inicial")
leer_suministro(app, fr, "158124")
capturar_paso(app, "suministro_158124_leido", paso_excel=5)
texto = " ".join(fr.locator("body").inner_text().split())
verificar(fr.locator("#arco_nombre").input_value() in texto and fr.locator("#arco_nombre").input_value() != "", "Muestra el nombre del cliente")
verificar(fr.locator("#arco_direccion").input_value() in texto and fr.locator("#arco_direccion").input_value() != "", "Muestra la direccion")
verificar("Calificación: 006" in texto, "Muestra la calificacion")
verificar("Tarifa: BT5" in texto, "Muestra la tarifa")
verificar("Fecha Insta. Cnx.: 03/07/1987" in texto, "Muestra la fecha de instalacion")
verificar(len(filas(fr)) > 0, f"La grilla queda con los mantenimientos del suministro ({len(filas(fr))} filas)")
observar("La Calificacion se muestra solo como codigo (006), sin descripcion (el servicio devuelve calificacionDescripcion=null).")
cerrar_verificaciones()
'''

CUERPOS["CP003"] = ABRIR_A + '''
leer_suministro(app, fr, "9999999")
capturar_paso(app, "suministro_inexistente", paso_excel=3)
verificar("El Suministro ingresado no existe." in mensaje(fr), f"Muestra 'El Suministro ingresado no existe.' (se vio: {mensaje(fr)!r})")
aceptar(app, fr)
verificar(not filas(fr), "No se cargan filas en la grilla")
verificar(fr.locator("#arco_nombre").input_value() == "" and fr.locator("#arco_direccion").input_value() == "", "No se cargan datos del cliente")
cerrar_verificaciones()
'''

CUERPOS["CP004"] = ABRIR_A + '''
leer_suministro(app, fr, "158124")
capturar_paso(app, "grilla_suministro_158124", paso_excel=2)
f = filas(fr)
cab = encabezados(fr)
i_estado, i_asig, i_secaux, i_fecmant = cab.index("Estado"), cab.index("Fecha Asignación"), cab.index("Sec Aux"), cab.index("Fecha Mantenimiento")
fechas = [fecha_iso(x[i_asig]) for x in f]
estados = {x[i_estado] for x in f}
print("  fechas de asignacion en el orden de la grilla:", [x[i_asig] for x in f][:12], "...")
verificar(any(e.startswith("E=") for e in estados) and any(not e.startswith("E=") for e in estados), f"La lista unica incluye programados y ejecutados ({sorted(estados)})")
fuera = [(f[k][i_asig], f[k + 1][i_asig]) for k in range(len(f) - 1) if fechas[k] < fechas[k + 1]]
# H001 (IT1): desarrollo respondio el 17/12/2026 "No aplica": los datos se obtienen tal cual del sistema original (se actualizara la MCP).
# Por eso el orden ya no se verifica: se deja como observacion.
observar(f"Orden por fecha de asignacion: {len(fuera)} saltos fuera de orden (p.ej. {fuera[:2]}). Hallazgo H001 NO APLICA segun desarrollo (17/12/2026): los datos salen tal cual del sistema original.")
verificar(all(re.match(r"^[A-Z]=.+", e) for e in estados), "El estado se muestra como codigo=descripcion")
rellenos = [c for x in f for c in x if c.lower() in ("null", "undefined", "-", "n/a", "01/01/1900")]
verificar(not rellenos, f"Las celdas sin dato quedan vacias ({rellenos[:3]})")
llenas = [x[i_fecmant] for x in f if not x[i_estado].startswith("E=") and x[i_fecmant]]
observar(f"{len(llenas)} movimiento(s) NO ejecutado(s) muestran 'Fecha Mantenimiento' (el EF dice que va vacia mientras no se ejecuta).")
cerrar_verificaciones()
'''

CUERPOS["CP005"] = ABRIR_A + '''
# Valores esperados tomados de pr_mant_conexion (BD Pruebas, 01/12/2026)
leer_suministro(app, fr, "158124")
capturar_paso(app, "grilla_suministro_158124", paso_excel=2)
f = filas(fr)
cab = encabezados(fr)
col = {n: cab.index(n) for n in ("Nro. OT", "Tipo Mantenimiento", "Estado", "Sec Aux", "Actividad", "Técnico Subcontratista")}
prog = [x for x in f if x[col["Nro. OT"]] == "3940768"]
ejec = [x for x in f if x[col["Nro. OT"]] == "3885578"]
assert prog and ejec, "No estan las OT 3940768 (asignada) y 3885578 (ejecutada) del dato de prueba"
verificar(prog[0][col["Actividad"]].startswith("073="), f"OT 3940768 (no ejecutada) muestra la actividad programada 073 ({prog[0][col['Actividad']]!r})")
verificar(prog[0][col["Sec Aux"]] == "0", "OT 3940768 (no ejecutada) tiene Sec Aux 0")
acts = sorted(x[col["Actividad"]][:3] for x in ejec)
verificar(acts == ["079", "156", "157", "159"], f"OT 3885578 (ejecutada) muestra las actividades reales 079/156/157/159 ({acts})")
verificar(all(x[col["Sec Aux"]] not in ("", "0") for x in ejec), "OT 3885578 muestra la secuencia auxiliar del ejecutado")
verificar(all(x[col["Técnico Subcontratista"]] == "DURAN" for x in ejec), "OT 3885578 muestra el tecnico del ejecutado (DURAN)")
sin_tipo = [x for x in f if not x[col["Tipo Mantenimiento"]]]
# H002 (IT1): desarrollo respondio el 17/12/2026 "No aplica": los datos se obtienen tal cual del sistema original. Se deja como observacion.
observar(f"Columna Tipo Mantenimiento vacia en {len(sin_tipo)} de {len(f)} filas (en BD son C/P). Hallazgo H002 NO APLICA segun desarrollo (17/12/2026): los datos salen tal cual del sistema original.")
r = llamadas(api, "ObtenerMantenimientos")
if r:
    tipos = {m.get("tipoMant") for m in r[-1].json().get("mantenimientos", [])}
    print(f"  el servicio ObtenerMantenimientos devuelve tipoMant = {tipos}")
fila = fr.locator("tbody tr:visible").filter(has_text="3940768").first
fila.click()
boton(fr, "Consultar").click()
esperar_loader(app, fr)
capturar_paso(app, "detalle_ot_3940768_muestra_tipo", paso_excel=3)
print(f"  en el detalle de la misma OT el Tipo es: {valores_detalle(fr).get('amcxTipo')!r}")
fr.locator(".es-modal").get_by_role("button", name="Salir").click()
vacias = [x for x in f if x[col["Estado"]].startswith("E=") and not x[col["Actividad"]]]
if vacias:
    observar(f"{len(vacias)} movimiento(s) ejecutado(s) sin actividad ni Sec Aux (OT {[x[col['Nro. OT']] for x in vacias]}).")
cerrar_verificaciones()
'''

CUERPOS["CP006"] = ABRIR_A + '''
q = fr.locator("button").filter(has_text="?").first
verificar(boton(fr, "Consultar").is_disabled() and boton(fr, "A Excel").is_disabled(), "Al abrir, Consultar y A Excel deshabilitados")
capturar_paso(app, "estado_inicial", paso_excel=2)
leer_suministro(app, fr, "158124")
capturar_paso(app, "estado_tras_leer", paso_excel=5)
verificar(boton(fr, "Consultar").is_enabled() and boton(fr, "A Excel").is_enabled(), "Al leer, Consultar y A Excel habilitados")
verificar(fr.locator("#sum").is_disabled() and q.is_disabled(), "Al leer, campo de suministro y buscador bloqueados")
boton(fr, "Limpiar").click()
app.wait_for_timeout(2000)
capturar_paso(app, "estado_tras_limpiar", paso_excel=6)
verificar(fr.locator("#sum").input_value() == "" and fr.locator("#arco_nombre").input_value() == "", "Limpiar borra los datos")
verificar(not filas(fr), "Limpiar vacia las grillas")
verificar(boton(fr, "Consultar").is_disabled() and boton(fr, "A Excel").is_disabled() and fr.locator("#sum").is_enabled() and q.is_enabled(), "Limpiar devuelve botones y campos a su estado inicial")
cerrar_verificaciones()
'''

CUERPOS["CP007"] = ABRIR_A + '''
import json
# Parte 1: comportamiento tal cual (busqueda automatica SIN filtros). Desarrollo (17/12/2026) respondio H003 "No aplica": el HTTP 504
# es capacidad del servidor y el legado usa la misma sentencia; por eso aqui solo se OBSERVA y la verificacion se hace con volumen menor.
api.clear()
modal, n = abrir_buscador(app, fr, 0)
capturar_paso(app, "buscador_busqueda_automatica_sin_filtros", paso_excel=2)
for r in llamadas(api, "Sqlgui/Ejecutar"):
    print(f"  busqueda automatica sin filtros al abrir: HTTP {r.status} | enviado: {r.request.post_data}")
observar(f"Sin acotar el volumen, la busqueda automatica al abrir el buscador responde 504 y el buscador se cierra (mensaje: {mensaje(fr)!r}, buscador abierto: {modal.count() > 0}). Desarrollo: H003 'No aplica' (capacidad del servidor).")
if mensaje(fr):
    aceptar(app, fr)

# Parte 2: volumen menor. En el navegador se acota SOLO la busqueda automatica sin filtros (nombre 'HUILLCAHUARI C%'); el resto del
# flujo (abrir, listar, seleccionar, completar el suministro y leer) es el real de la pantalla.
def _acotar(ruta):
    try:
        d = json.loads(ruta.request.post_data or "{}")
    except Exception:
        return ruta.continue_()
    fl = d.get("filtros", {})
    if d.get("codigo") == "BUSCAR_SUMINISTRO" and fl and all(v == "%" for v in fl.values()):
        d["filtros"] = {"numero_cliente": "%", "nombre": "HUILLCAHUARI C%", "direccion": "%"}
        return ruta.continue_(post_data=json.dumps(d))
    ruta.continue_()
page.context.route("**/Sqlgui/Ejecutar", _acotar)
api.clear()
modal, n = abrir_buscador(app, fr, 0)
capturar_paso(app, "buscador_con_volumen_menor", paso_excel=3)
verificar(modal.count() > 0 and n > 0, f"Con volumen menor el buscador queda abierto y lista registros ({n} filas)")
if modal.count() and n:
    texto_fila = modal.locator("tbody tr").nth(min(2, n - 1)).inner_text().replace("\\n", " | ")
    modal.locator("tbody tr").nth(min(2, n - 1)).click()
    capturar_paso(app, "registro_seleccionado", paso_excel=4)
    modal.get_by_role("button", name="Seleccionar").click()
    esperar_loader(app, fr)
    app.wait_for_timeout(5000)
    capturar_paso(app, "suministro_completado_y_leido", paso_excel=4)
    sum_ = fr.locator("#sum").input_value()
    verificar(sum_ != "" and sum_ in texto_fila, f"Al seleccionar se completa el numero de suministro ({sum_!r} de la fila {texto_fila[:60]!r})")
    verificar(len(filas(fr)) > 0, f"Se ejecuta la lectura y la grilla queda cargada ({len(filas(fr))} filas)")
    verificar(bool(fr.locator("body").inner_text().count("HUILLCAHUARI")), "Se muestran los datos del cliente (nombre)")
page.context.unroute("**/Sqlgui/Ejecutar")
cerrar_verificaciones()
'''

CUERPOS["CP008"] = ABRIR_A + '''
leer_suministro(app, fr, "158124")
boton(fr, "Consultar").click()
app.wait_for_timeout(2000)
capturar_paso(app, "consultar_sin_fila", paso_excel=3)
verificar("Falta seleccionar registro." in mensaje(fr), f"Sin fila marcada muestra 'Falta seleccionar registro.' (se vio: {mensaje(fr)!r})")
verificar(fr.locator(".es-modal:visible").count() == 0, "Sin fila marcada no se abre el detalle")
aceptar(app, fr)
fr.locator("tbody tr:visible").first.click()
boton(fr, "Consultar").click()
esperar_loader(app, fr)
capturar_paso(app, "detalle_en_consulta", paso_excel=6)
verificar("Consultar Mantenimiento" in fr.locator(".es-modal").inner_text(), "El detalle se abre con titulo de consulta")
verificar(detalle_editables(fr) == [], f"Todos los campos del detalle bloqueados ({detalle_editables(fr)})")
verificar(botones_detalle(fr) == ["Salir"], f"Sin boton de grabado ({botones_detalle(fr)})")
v = valores_detalle(fr)
ot = filas(fr)[0][0]
verificar(ot in fr.locator(".es-modal").inner_text() and bool(v.get("amcxActividad")), f"Muestra los datos del movimiento marcado (OT {ot}, actividad {v.get('amcxActividad')!r})")
fr.locator(".es-modal").get_by_role("button", name="Salir").click()
cerrar_verificaciones()
'''

CUERPOS["CP010"] = ABRIR_A + '''
leer_suministro(app, fr, "169515")
n_mant = len(filas(fr))
capturar_paso(app, "suministro_169515_pestana_mantenimiento", paso_excel=2)
destino = EVIDENCIA / f"{CASO}_mantenimientos.xlsx"
nombre = descargar(app, lambda: boton(fr, "A Excel").click(), destino, 90)
app.wait_for_timeout(2000)
capturar_paso(app, "exportar_mantenimientos", paso_excel=3)
assert nombre, f"'A Excel' no genero archivo en la pestana Mantenimiento ({mensaje(fr)!r})"
cab, datos = tabla_xlsx(destino, "Nro. OT")
print(f"  archivo: {nombre!r} | filas: {len(datos)} | mensaje: {mensaje(fr)!r}")
verificar(len(datos) == n_mant and "Archivos Adjuntados" not in cab, f"El archivo trae solo las filas de la pestana visible ({len(datos)} de {n_mant})")
verificar("169515" in leer_xlsx(destino)[0].get("A", ""), "El titulo del archivo incluye el suministro")
aceptar(app, fr)
pestana_tab(app, fr, "Documentos")
n_doc = len(filas(fr))
destino2 = EVIDENCIA / f"{CASO}_documentos.xls"
nombre2 = descargar(app, lambda: boton(fr, "A Excel").click(), destino2, 90)
capturar_paso(app, "exportar_documentos", paso_excel=3)
assert nombre2, f"'A Excel' no genero archivo en la pestana Documentos ({mensaje(fr)!r})"
print(f"  archivo de documentos: {nombre2!r}")
cab2, datos2 = tabla_xlsx(destino2, "Archivos Adjuntados")
verificar(len(datos2) == n_doc and "Nro. OT" not in cab2, f"En Documentos exporta solo esa grilla ({len(datos2)} de {n_doc})")
aceptar(app, fr)
pestana_tab(app, fr, "Mantenimiento")
boton(fr, "Limpiar").click()
app.wait_for_timeout(1500)
leer_suministro(app, fr, "158124")
pestana_tab(app, fr, "Documentos")
descargas = []
app.on("download", lambda d: descargas.append(d.suggested_filename))
if boton(fr, "A Excel").is_enabled():
    boton(fr, "A Excel").click()
    app.wait_for_timeout(8000)
capturar_paso(app, "grilla_vacia_a_excel", paso_excel=5)
print(f"  grilla vacia: boton habilitado={boton(fr, 'A Excel').is_enabled()} | mensaje={mensaje(fr)!r}")
verificar(not descargas, f"Con la grilla vacia no se genera archivo ({descargas})")
aceptar(app, fr)
observar(f"La pantalla no pide nombre de archivo (descarga directa del navegador como {nombre!r}); el titulo dice 'Mantenimientos Preventivos' aunque la lista mezcla correctivos y preventivos.")
observar("No existe pestana de Reposicion (solo Mantenimiento y Documentos): la parte del sub-tipo en el titulo no se puede probar.")
cerrar_verificaciones()
'''

CUERPOS["CP011"] = ABRIR_A + '''
leer_suministro(app, fr, "169515")
pestana_tab(app, fr, "Documentos")
capturar_paso(app, "pestana_documentos", paso_excel=3)
f = filas(fr)
verificar(len(f) >= 1, f"La pestana lista los documentos vigentes del suministro ({len(f)}: {[x[1:3] for x in f]})")
boton(fr, "Bajar Docs. Elect...").click()
app.wait_for_timeout(2500)
capturar_paso(app, "bajar_sin_marcar", paso_excel=6)
verificar("Debe de seleccionar el registro para poder visualizarlo" in mensaje(fr), f"Sin marcar: 'Debe de seleccionar el registro para poder visualizarlo.' ({mensaje(fr)!r})")
aceptar(app, fr)
verificar(fr.get_by_role("button", name=re.compile(r"^\\s*Ver\\b")).count() > 0, "Existe el boton 'Ver' para previsualizar el documento sin descargarlo")
fr.locator("tbody tr:visible").first.click()
api.clear()
destino = EVIDENCIA / f"{CASO}_documento_descargado"
nombre = descargar(app, lambda: boton(fr, "Bajar Docs. Elect...").click(), destino, 45)
capturar_paso(app, "bajar_documento", paso_excel=5)
estados = [r.status for r in llamadas(api, "ObtenerDocumento")]
print(f"  descarga: {nombre!r} | HTTP {estados} | mensaje: {mensaje(fr)!r}")
verificar(bool(nombre) and "ruta" in mensaje(fr).lower(), f"'Bajar Docs. Elect.' descarga el documento e informa la ruta (HTTP {estados}, mensaje: {mensaje(fr)!r})")
aceptar(app, fr)
observar("Cobertura parcial: el dato de prueba tiene un solo documento, no permite comprobar el orden por fecha de ejecucion ni los cinco sub-tipos.")
cerrar_verificaciones()
'''

CUERPOS["CP096"] = ABRIR_A + '''
visibles_antes = fr.evaluate("() => document.querySelectorAll('[data-campo-web]').length")
api.clear()
leer_suministro(app, fr, "158124")
app.wait_for_timeout(5000)
capturar_paso(app, "cliente_con_marcas", paso_excel=2)
marcas = fr.evaluate("() => [...document.querySelectorAll('[data-campo-web]')].map(e => [e.getAttribute('data-campo-web'), e.value || e.innerText, !!e.offsetParent])")
print("  marcas:", marcas)
texto = " ".join(fr.locator("body").inner_text().split())
verificar(len(marcas) == 2, f"Hay exactamente 2 elementos con data-campo-web ({len(marcas)})")
verificar([m[0] for m in marcas] == ["arco_nombre", "arco_direccion"], "Marcas arco_nombre y arco_direccion")
verificar(all(" ".join(m[1].split()) in texto for m in marcas), "El valor marcado coincide con el mostrado")
verificar(not any(m[2] for m in marcas), "No aparece ningun elemento visible agregado")
reg = llamadas(api, "arco/registrar-acceso")
assert reg, "No se llamo al registro de auditoria arco/registrar-acceso"
print("  enviado:", reg[-1].request.post_data)
print("  respuesta auditoria:", reg[-1].status, reg[-1].text())
enviados = [d["idCampoWeb"] for e in reg[-1].request.post_data_json["entidades"] for d in e["detalle"]]
verificar(enviados == ["arco_nombre", "arco_direccion"], f"Se emite un evento por campo visualizado ({enviados})")
verificar(reg[-1].json().get("codigo") != -1, f"La auditoria quedo registrada (respuesta del servicio: {reg[-1].json().get('descripcion')!r})")
cerrar_verificaciones()
'''

# =================================================================================================== RF-02
CUERPOS["CP012"] = ABRIR_B + LEER_B + '''
cab = encabezados(fr)
f = filas(fr)
i_asig, i_estado = cab.index("Fecha Asignación"), cab.index("Estado")
verificar(all(fecha_iso(RANGO[0]) <= fecha_iso(x[i_asig]) <= fecha_iso(RANGO[1]) for x in f), "Las filas cargadas son del rango")
destino = EVIDENCIA / f"{CASO}_resultado.xlsx"
nombre = descargar(app, lambda: boton(fr, "A Excel").click(), destino, 200)
assert nombre, "No se pudo exportar el resultado para revisar el orden completo"
_, datos = tabla_xlsx(destino, "Suministro")
serie = [float(d["Fec. asignación"]) for d in datos if d.get("Fec. asignación")]
dias = [int(s) for s in serie]
fuera = sum(1 for k in range(len(dias) - 1) if dias[k] < dias[k + 1])
primer_dia = fecha_iso(f[0][i_asig])
ultimo_dia = (date(1899, 12, 30) + timedelta(days=max(dias))).isoformat()
print(f"  exportadas {len(datos)} filas | primera fila en pantalla: {f[0][i_asig]} | fecha mas reciente del resultado: {ultimo_dia}")
verificar(fuera == 0 and primer_dia == ultimo_dia, f"Orden por fecha de asignacion descendente (en el resultado completo hay {fuera} saltos fuera de orden; pantalla empieza en {primer_dia} y lo mas reciente es {ultimo_dia})")
estados = sorted({x[i_estado] for x in f})
verificar(all(re.match(r"^[A-Z]=.+", e) for e in estados), f"Estado como codigo=descripcion (se muestra {estados})")
rellenos = [c for x in f for c in x if c.lower() in ("null", "undefined", "-", "n/a", "01/01/1900")]
verificar(not rellenos, f"Celdas sin dato vacias ({rellenos[:3]})")
# observacion aparte: las fechas con las que la pantalla se abre (todo el ano)
cancelar_general(app, fr)
poner_fechas(fr, "01/01/2026", "31/12/2026", parejas=("rec", "asi", "eje", "dev"))
status, _t = leer_general(app, fr, api)
capturar_paso(app, "consulta_con_fechas_por_defecto", paso_excel=4)
observar(f"Con las fechas que la pantalla trae por defecto (01/01/2026-31/12/2026 en las 4 parejas) la consulta responde HTTP {status}: {mensaje(fr)!r}")
aceptar(app, fr)
cerrar_verificaciones()
'''

CUERPOS["CP013"] = ABRIR_B + LEER_B + '''
base = total
cancelar_general(app, fr)
poner_fechas(fr)
fr.locator("#areaResponsable").select_option(index=1)
fr.locator("#contratista").select_option(index=1)
for campo, valor in (("devDesde", "2020-01-01"), ("devHasta", "2020-01-02")):
    fr.locator("#" + campo).fill(valor)
    fr.locator("#" + campo).press("Tab")
status, con = leer_general(app, fr, api)
capturar_paso(app, "con_area_contratista_devolucion", paso_excel=5)
verificar(status == 200 and con == base, f"Area responsable, contratista y fecha de devolucion no alteran el resultado ({con} vs {base}; HTTP {status})")
aceptar(app, fr)
cancelar_general(app, fr)
fr.locator("#areaResponsable").select_option(index=0)
fr.locator("#contratista").select_option(index=0)
poner_fechas(fr)
fr.locator("#tarifa").select_option(label="BT5")
status, con_tarifa = leer_general(app, fr, api)
capturar_paso(app, "con_tarifa_bt5", paso_excel=7)
# H014 (IT1): desarrollo respondio el 17/12/2026 "No aplica": se actualizo el caso con la aclaracion de que la busqueda se hace mediante filtros.
verificar(status == 200, f"El criterio de tarifa no rompe la consulta (HTTP {status})")
observar(f"Con tarifa BT5 la consulta devuelve {con_tarifa} de {base} registros (la MCP esperaba vacio). Hallazgo H014 NO APLICA segun desarrollo (17/12/2026): se actualizo el caso con la aclaracion de la busqueda mediante filtros.")
aceptar(app, fr)
observar("No existe en la pantalla un criterio de 'calificacion del mantenimiento'. El total comparado es el totalRegistros del servicio (la pantalla solo muestra los cargados).")
cerrar_verificaciones()
'''

CUERPOS["CP014"] = ABRIR_B + '''
def _listas():
    return fr.evaluate("() => [...document.querySelectorAll('input[type=checkbox]')].filter(e => e.offsetParent && e.id !== 'filtrarOdt').length")

poner_fechas(fr)
valor = fr.locator("#tipoMant option").filter(has_text="C=").get_attribute("value")
fr.locator("#tipoMant").select_option(value=valor)
app.wait_for_timeout(4000)
capturar_paso(app, "tipo_correctivo_sin_lista_de_actividades", paso_excel=3)
observar(f"Al informar el tipo de mantenimiento la pantalla muestra {_listas()} casillas de actividades (MCP v2: los pasos de marcar actividades se quitaron, H013).")
verificar(fr.locator("#tipoMant").input_value() == valor, "El tipo de mantenimiento Correctivo queda seleccionado")
status, con_tipo = leer_general(app, fr, api)
capturar_paso(app, "resultado_por_tipo", paso_excel=5)
print(f"  consulta por tipo Correctivo: HTTP {status}, totalRegistros={con_tipo}")
cerrar_verificaciones()
'''

CUERPOS["CP015"] = ABRIR_B + '''
verificar(boton(fr, "Siguientes").is_disabled(), "Siguientes deshabilitado sin resultado")
''' + LEER_B + '''
primeras = filas(fr)
verificar(total_cargados(fr) == len(primeras), f"Se informa el total cargado (Total Cargados={total_cargados(fr)}, filas={len(primeras)})")
verificar(boton(fr, "Siguientes").is_enabled(), "Siguientes habilitado con resultado")
boton(fr, "Siguientes").click()
esperar_loader(app, fr)
capturar_paso(app, "tras_siguientes", paso_excel=5)
f = filas(fr)
verificar(len(f) > len(primeras) and f[:len(primeras)] == primeras, f"Los registros siguientes se acumulan ({len(primeras)} -> {len(f)})")
verificar(total_cargados(fr) == len(f), f"El total cargado se actualiza ({total_cargados(fr)})")
verificar(fr.locator("#asiDesde").input_value() == fecha_iso(RANGO[0]) and fr.locator("#asiHasta").input_value() == fecha_iso(RANGO[1]), "El criterio informado no se pierde")
cerrar_verificaciones()
'''

CUERPOS["CP016"] = ABRIR_B + LEER_B + '''
descargas = []
app.on("download", lambda d: descargas.append(d))
boton(fr, "A Excel").click()
app.wait_for_timeout(4000)
aviso = mensaje(fr)
capturar_paso(app, "a_excel_advertencia", paso_excel=3)
for _ in range(120):
    if descargas or aviso:
        break
    app.wait_for_timeout(1000)
    aviso = mensaje(fr)
advirtio = bool(aviso) and not descargas
# H007 (IT1): desarrollo respondio el 17/12/2026 "No aplica" (el error 500 era por capacidad del servidor al exportar). La falta de
# advertencia previa queda como observacion; la verificacion pasa a ser que la exportacion se genera.
if not advirtio:
    observar(f"Al pulsar 'A Excel' la exportacion se descarga directamente, sin advertencia previa ni opcion de cancelar (descargas: {[d.suggested_filename for d in descargas]}, mensaje: {aviso!r}). Hallazgo H007 NO APLICA segun desarrollo (17/12/2026).")
verificar(bool(descargas) or advirtio, "La exportacion a Excel se genera (con o sin advertencia previa)")
if advirtio:
    observar("Revisar manualmente el texto de la advertencia y cancelar/confirmar.")
assert descargas, "No se genero archivo"
destino = EVIDENCIA / f"{CASO}_resultado.xlsx"
descargas[0].save_as(str(destino))
_, datos = tabla_xlsx(destino, "Suministro")
verificar(len(datos) == total and len(datos) > len(filas(fr)), f"El archivo trae todos los registros del criterio ({len(datos)} de {total}; en pantalla {len(filas(fr))})")
capturar_paso(app, "exportacion_realizada", paso_excel=6)
aceptar(app, fr)
observar("No se pudo provocar un fallo de exportacion para verificar 'La Exportación no fue realizada.'.")
cerrar_verificaciones()
'''

CUERPOS["CP017"] = ABRIR_B + LEER_B + '''
verificar(boton(fr, "Consultar").count() > 0, f"Existe el boton 'Consultar' (botones visibles: {[t.strip() for t in fr.locator('button:visible').all_inner_texts()]})")
fr.locator("tbody tr:visible").first.dblclick()
app.wait_for_timeout(3000)
capturar_paso(app, "detalle_por_doble_clic", paso_excel=5)
verificar(fr.locator(".es-modal:visible").count() == 1, "Doble clic abre el detalle")
verificar(detalle_editables(fr) == [], "Detalle en solo lectura")
verificar(botones_detalle(fr) == ["Salir"], f"Sin boton de grabado ({botones_detalle(fr)})")
fr.locator(".es-modal").get_by_role("button", name="Salir").click()
observar("Sin boton Consultar no se puede provocar el mensaje 'Falta seleccionar registro.'.")
cerrar_verificaciones()
'''

CUERPOS["CP018"] = ABRIR_B + LEER_B + '''
cab = encabezados(fr)
f = filas(fr)
idx = next(i for i, x in enumerate(f) if x[cab.index("Estado")].endswith("DEVUELTO"))
fila = f[idx]
fecha_dev, area = fila[cab.index("Fecha Devolución")], fila[cab.index("Área Responsable")]
fr.locator("tbody tr:visible").nth(idx).dblclick()
app.wait_for_timeout(3000)
capturar_paso(app, "detalle_movimiento_devuelto", paso_excel=3)
v = valores_detalle(fr)
ot = fila[cab.index("Nro. Solicitud")]
print(f"  fila OT {ot}: Fecha Devolucion={fecha_dev!r}, Fecha Hora Devolucion={fila[cab.index('Fecha Hora Devolución')]!r}, Fecha Hora Finalizacion={fila[cab.index('Fecha Hora Finalización')]!r}, area={area!r}")
print(f"  detalle: Fecha Mantenimiento={v.get('amcxFecMant')!r}, Fecha Devolucion={v.get('amcxFecDev')!r}, Area Responsable={v.get('amcxAreaResp')!r}")
verificar(v.get("amcxFecDev") != "" and v.get("amcxFecDev") == v.get("amcxFecMant"), f"El rotulo Fecha de Devolucion del detalle muestra la fecha de ejecucion (detalle: {v.get('amcxFecDev')!r}; ejecucion: {v.get('amcxFecMant')!r})")
verificar(v.get("amcxAreaResp") == area and area != "", "El area responsable muestra el area solicitante")
observar("El detalle no tiene el rotulo 'fecha y hora de finalizacion'; en la grilla las columnas Fecha Hora Devolucion/Finalizacion salen vacias.")
fr.locator(".es-modal").get_by_role("button", name="Salir").click()
cerrar_verificaciones()
'''

CUERPOS["CP019"] = ABRIR_B + '''
fr.locator("#filtrarOdt").check()
app.wait_for_timeout(4000)
capturar_paso(app, "modo_odt_activado", paso_excel=2)
valores = {c: fr.locator("#" + c).input_value() for c in FECHAS_GENERAL}
texto = " ".join(fr.locator("body").inner_text().split())
llenas = {k: v for k, v in valores.items() if v}
verificar(not llenas, f"Al activar la marca se limpian las cuatro parejas de fecha (quedan con valor: {llenas})")
verificar("Última ejecución ODT" in texto, "Aparece la fecha de la ultima ejecucion del extractor")
m = re.search(r"Última ejecución ODT: ?(sin registro|[\\d/: ]+)", texto)
observar(f"Ultima ejecucion ODT mostrada: {m.group(1) if m else '?'!r}.")
poner_fechas(fr, parejas=("rec",))
status, con = leer_general(app, fr, api)
capturar_paso(app, "consulta_modo_odt", paso_excel=5)
errores = [(r.status, r.text()[:150]) for r in llamadas(api, "ObtenerMantenimientosOdt")]
print("  ", errores)
verificar(bool(errores) and errores[-1][0] == 200, f"La consulta devuelve el resultado del extractor (respuesta: {errores[-1] if errores else None}; mensaje: {mensaje(fr)!r})")
aceptar(app, fr)
cancelar_general(app, fr)
fr.locator("#filtrarOdt").uncheck()
app.wait_for_timeout(2000)
capturar_paso(app, "modo_odt_desactivado", paso_excel=6)
texto = fr.locator("body").inner_text()
verificar("Última ejecución ODT" not in texto, "Al desactivar, el campo se oculta")
verificar(all(fr.locator("#" + c).is_enabled() for c in FECHAS_GENERAL), "Las fechas vuelven a habilitarse")
cerrar_verificaciones()
'''

CUERPOS["CP020"] = ABRIR_B + '''
criterios = FECHAS_GENERAL + ["tipoMant", "subTipoMant", "estado", "zona", "sucursal", "distrito", "tarifa", "nroSuministro", "nroSolicitud"]
capturar_paso(app, "estado_al_ingresar", paso_excel=2)
verificar(boton(fr, "Leer").is_enabled(), "Al ingresar, Leer habilitado")
verificar(all(boton(fr, b).is_disabled() for b in ("Siguientes", "A Excel", "Cancelar")), "Al ingresar, Siguientes, A Excel y Cancelar deshabilitados")
''' + LEER_B + '''
verificar(all(boton(fr, b).is_enabled() for b in ("Siguientes", "A Excel", "Cancelar")), "Con resultado, Siguientes, A Excel y Cancelar habilitados")
activos = [k for k, v in estados_controles(fr, criterios).items() if v]
verificar(not activos, f"Con resultado, los criterios quedan deshabilitados ({activos})")
boton(fr, "Cancelar").click()
app.wait_for_timeout(2000)
capturar_paso(app, "tras_cancelar", paso_excel=5)
foco = fr.evaluate("() => document.activeElement && document.activeElement.id")
verificar(not filas(fr), "Cancelar vacia el resultado")
verificar(all(estados_controles(fr, criterios).values()), "Cancelar habilita los criterios")
verificar(foco == "recDesde", f"El cursor queda en el primer criterio de fecha ({foco!r})")
observar("La pantalla web no tiene boton 'Salir' (se cierra la pestana).")
cerrar_verificaciones()
'''

CUERPOS["CP097"] = ABRIR_B + LEER_B + '''
def _marcas(raiz="document"):
    return fr.evaluate("() => [...document.querySelectorAll('[data-campo-web]')].map(e => [e.getAttribute('data-campo-web'), (e.value || e.innerText || '').trim()])")

m = _marcas()
f = filas(fr)
cab = encabezados(fr)
verificar(len(m) == 2 * len(f), f"data-campo-web = el doble de las filas visibles ({len(m)} / {len(f)})")
esperado = []
for x in f:
    esperado += [["arco_nombre", " ".join(x[cab.index("Nombre")].split())], ["arco_direccion", " ".join(x[cab.index("Dirección")].split())]]
verificar([[a, " ".join(b.split())] for a, b in m] == esperado, "Cada fila lleva arco_nombre y arco_direccion con el valor mostrado")
boton(fr, "Siguientes").click()
esperar_loader(app, fr)
capturar_paso(app, "segundo_bloque", paso_excel=3)
verificar(len(_marcas()) == 2 * len(filas(fr)), f"Tras Siguientes se mantiene la proporcion ({len(_marcas())} / {len(filas(fr))})")
reg = llamadas(api, "arco/registrar-acceso")
if reg:
    observar(f"Registro de auditoria: HTTP {reg[-1].status} {reg[-1].text()[:160]}")
cancelar_general(app, fr)
# H003 (IT1) NO APLICA segun desarrollo (17/12/2026): la busqueda automatica sin filtros da 504 por capacidad del servidor. Se valida con
# volumen menor: en el navegador se acota SOLO esa busqueda (nombre 'HUILLCAHUARI C%'); el resto del buscador es el real.
import json
def _acotar(ruta):
    try:
        d = json.loads(ruta.request.post_data or "{}")
    except Exception:
        return ruta.continue_()
    fl = d.get("filtros", {})
    if d.get("codigo") == "BUSCAR_SUMINISTRO" and fl and all(v == "%" for v in fl.values()):
        d["filtros"] = {"numero_cliente": "%", "nombre": "HUILLCAHUARI C%", "direccion": "%"}
        return ruta.continue_(post_data=json.dumps(d))
    ruta.continue_()
page.context.route("**/Sqlgui/Ejecutar", _acotar)
observar("La busqueda automatica sin filtros del buscador da 504 por capacidad del servidor (H003 NO APLICA segun desarrollo); se valida con volumen menor.")
api.clear()
modal, n = abrir_buscador(app, fr, 1)
capturar_paso(app, "buscador_de_suministro_volumen_menor", paso_excel=4)
for r in llamadas(api, "Sqlgui/Ejecutar"):
    print(f"  busqueda automatica al abrir: HTTP {r.status}")
verificar(n > 0, f"El buscador de suministro devuelve resultados para revisar sus marcas (mensaje: {mensaje(fr)!r})")
if n:
    verificar(modal.locator("[data-campo-web]").count() >= 2 * n, "Los resultados del buscador llevan las dos marcas")
page.context.unroute("**/Sqlgui/Ejecutar")
cerrar_verificaciones()
'''
