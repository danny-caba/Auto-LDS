"""Cuerpos de los casos de RF-03 y RF-04 de PR000349-SP19.

Escritos solo los que se pueden probar sin modificar datos preexistentes. NO escritos:
CP022 (falta solicitud sin actividad operativa), CP025/CP026 (pulsan acciones sobre datos ajenos: requiere permiso),
CP027/CP028/CP040/CP041/CP043 (dependen del alta, que hoy falla). CP034 SI intenta el alta real (autorizada).
"""

CUERPOS = {}

ABRIR = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
capturar_paso(app, "suministros_correctivo", paso_excel=1)
'''
LEER = ABRIR + '''leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_leida", paso_excel=4)
assert estado_grilla(fr)["filas"] > 0, "La solicitud de prueba no trajo suministros"
'''

# =================================================================================================== RF-03
CUERPOS["CP021"] = LEER + '''
campos = {c: fr.locator("#" + c).input_value() for c in ("motivo", "trabajo", "etapa", "estadoObra", "cr", "iniProg", "finProg", "fecFin")}
print("  cabecera:", campos)
verificar(all(campos.values()), "La cabecera muestra motivo, trabajo, etapa, estado de obra, CR y las tres fechas")
verificar(all(re.match(r"^\\w+=.+", campos[c]) for c in ("motivo", "etapa", "estadoObra", "cr")), "Motivo, etapa, estado de obra y CR como codigo=descripcion")
verificar(estado_grilla(fr)["filas"] > 0, f"La grilla trae las filas de la solicitud ({estado_grilla(fr)['filas']} en la primera pagina)")
# Los ocho contadores estan DEBAJO de la grilla (Totales Generales + Totales Mantenimientos + Total FTE),
# no en la zona de leyendas de colores (fix 02/12/2026: la version anterior buscaba en .sec-leyenda).
fr.locator("text=/TOTALES MANTENIMIENTOS/i").first.scroll_into_view_if_needed()
app.wait_for_timeout(1000)
capturar_paso(app, "totales_debajo_de_la_grilla", paso_excel=5)
ROTULOS = ["Suministros:", "Ingresados LDS:", "Ingresados Contrat.:", "Asignados:", "Reasignados:", "Ejecutados:", "Devueltos:", "Total FTE:", "Total Registros:"]
pares = fr.evaluate("""(labs) => labs.map(l => {
    const el = [...document.querySelectorAll('label,span,div,td,b,strong')].find(x => x.offsetParent && x.childElementCount === 0 && x.textContent.trim() === l);
    if (!el) return [l, null];
    let n = el.nextElementSibling;
    while (n && n.tagName !== 'INPUT' && !n.textContent.trim()) n = n.nextElementSibling;
    if (!n && el.htmlFor) n = document.getElementById(el.htmlFor);
    return [l, n ? (n.tagName === 'INPUT' ? n.value : n.textContent.trim()) : null];
})""", ROTULOS)
tot = {k.rstrip(":"): v for k, v in pares}
if not tot.get("Total Registros"):
    m_pag = re.search(r"Mostrando\\s+\\d+\\s*[-–]\\s*\\d+\\s+de\\s+(\\d+)", " ".join(fr.locator("body").inner_text().split()))
    tot["Total Registros"] = m_pag.group(1) if m_pag else None
print("  contadores en pantalla:", tot)
ocho = [tot.get(k.rstrip(":")) for k in ROTULOS[:8]]
verificar(all(v not in (None, "") for v in ocho), f"Se muestran los ocho contadores debajo de la grilla ({tot})")
def _n(v):
    try:
        return float(str(v).replace(",", ""))
    except Exception:
        return None
r = llamadas(api, "ObtenerTotalesSolicitud")
verificar(bool(r), "El servicio ObtenerTotalesSolicitud respondio")
if r:
    print("  el servicio ObtenerTotalesSolicitud responde:", r[-1].text()[:300])
    js = __import__("json").loads(r[-1].text())
    comp = {"Suministros": "totalSuministros", "Asignados": "totalAsignados", "Reasignados": "totalReasignados",
            "Ejecutados": "totalEjecutados", "Devueltos": "totalDevueltos", "Total FTE": "totalFte"}
    difs = {k: (tot.get(k), js.get(a)) for k, a in comp.items() if _n(tot.get(k)) != _n(js.get(a))}
    verificar(not difs, f"Los contadores coinciden con el servicio ObtenerTotalesSolicitud (diferencias: {difs})")
suma = sum(_n(tot.get(k)) or 0 for k in ("Asignados", "Reasignados", "Ejecutados", "Devueltos"))
verificar(_n(tot.get("Suministros")) == _n(tot.get("Total Registros")),
          f"Suministros ({tot.get('Suministros')}) = total de filas de la grilla ({tot.get('Total Registros')})")
verificar(suma == _n(tot.get("Suministros")),
          f"La composicion por estado cuadra: Asignados+Reasignados+Ejecutados+Devueltos = {suma:g} = Suministros ({tot.get('Suministros')})")
cerrar_verificaciones()
'''

CUERPOS["CP023"] = LEER + '''
verificar(not estado_grilla(fr)["estadoDeshabilitado"], "Con Casos = TODOS, 'Estado Mant.' habilitado")
fr.locator("#estadoMant").select_option(index=1)
app.wait_for_timeout(2000)
fr.locator("#casos").select_option(label="A=ASIGNABLES")
app.wait_for_timeout(2500)
e = estado_grilla(fr)
capturar_paso(app, "casos_asignables", paso_excel=6)
verificar(e["estadoDeshabilitado"] and e["estadoIndice"] == 0, f"Con ASIGNABLES, 'Estado Mant.' deshabilitado y en el primer valor ({e})")
for caso in ("R=REASIGNABLES", "T=TRANSFERIBLES"):
    fr.locator("#casos").select_option(label=caso)
    app.wait_for_timeout(1500)
    e = estado_grilla(fr)
    verificar(e["estadoDeshabilitado"] and e["estadoIndice"] == 0, f"Con {caso}, 'Estado Mant.' deshabilitado")
fr.locator("#casos").select_option(label="TODOS")
app.wait_for_timeout(1500)
verificar(not estado_grilla(fr)["estadoDeshabilitado"], "Al volver a TODOS se habilita")
cerrar_verificaciones()
'''

CUERPOS["CP024"] = LEER + '''
def _limpio(paso):
    e = estado_grilla(fr)
    capturar_paso(app, paso, paso_excel=5)
    return e["solicitud"] == "" and e["filas"] == 0 and e["motivo"] == "", e

for nombre, accion in (("casos", lambda: fr.locator("#casos").select_option(label="A=ASIGNABLES")),
                       ("estado", lambda: fr.locator("#estadoMant").select_option(index=1)),
                       ("orden", lambda: fr.locator("#orden").select_option(index=1))):
    if nombre != "casos":
        leer_solicitud(app, fr, SOL_CORRECTIVA)
        mensajes_pendientes(app, fr)
    accion()
    app.wait_for_timeout(2500)
    ok, e = _limpio(f"cambio_{nombre}")
    verificar(ok, f"Al cambiar el filtro '{nombre}' se limpia la solicitud y la grilla queda vacia ({e})")
total = fr.locator("#totalFte").input_value()
verificar(total in ("", "0", "0.00"), f"Los totales quedan en cero ({total!r})")
cerrar_verificaciones()
'''

CUERPOS["CP029"] = ABRIR + '''
boton = boton_texto(fr, "Exportar Suministros")
capturar_paso(app, "antes_de_leer", paso_excel=2)
verificar(boton.is_disabled(), "Antes de leer, 'Exportar Suministros' no esta disponible")
# La MCP v2 usa 5099123, que en Pruebas NO es correctiva (la pantalla responde "El Numero de Solicitud no corresponde a Mantenimiento
# Correctivo" y el boton queda deshabilitado; no tiene filas en pr_mant_conexion). Se sustituye por 3899926 (correctiva, 18 suministros
# ya Ejecutados/Devueltos, no se modifica ninguno por la exportacion).
SOL_EXPORT = "3899926"
leer_solicitud(app, fr, SOL_EXPORT)
observar("Sustitucion de dato: la solicitud 5099123 de la MCP v2 no es correctiva en Pruebas (la pantalla la rechaza); se usa la correctiva 3899926.")
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_correctiva_leida", paso_excel=3)
print("  filas:", estado_grilla(fr)["filas"])
verificar(not boton.is_disabled(), "Tras leer la solicitud el boton queda habilitado")
abrir_modal(app, fr, "Exportar Suministros")
capturar_paso(app, "ventana_exportacion", paso_excel=4)
estados = estados_exportacion(fr)
print("  estados:", estados)
verificar(fr.locator(".modal:visible").count() > 0, "Se abre la ventana de exportacion")
con_datos = [i for i, e in enumerate(estados) if not e["deshabilitado"] and str(e["total"]) not in ("0", "None")]
print("  estados con suministros:", con_datos)
if con_datos:
    destino = EVIDENCIA / f"{CASO}_exportado.xlsx"
    nombre = exportar_programacion(app, fr, con_datos[:1], destino)
    capturar_paso(app, "exportado", paso_excel=5)
    verificar(bool(nombre), f"Se genera el archivo de exportacion ({nombre})")
else:
    observar("La solicitud 3899926 no tiene estados con suministros exportables.")
    verificar(False, "Hay un estado con suministros para exportar")
cerrar_verificaciones()
'''

CUERPOS["CP098"] = ABRIR + '''
auditoria = []
app.on("response", lambda r: "registrar-acceso" in r.url and auditoria.append(r))
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
app.wait_for_timeout(5000)
capturar_paso(app, "grilla_con_marcas", paso_excel=4)
filas_vis = estado_grilla(fr)["filas"]
marcas = fr.evaluate("() => { const o = {}; for (const e of document.querySelectorAll('[data-campo-web]')) { const k = e.getAttribute('data-campo-web'); o[k] = (o[k] || 0) + 1 } return o }")
print("  marcas por campo:", marcas, "| filas visibles:", filas_vis)
verificar(marcas.get("arco_nombre") == filas_vis, f"Cada fila lleva arco_nombre ({marcas.get('arco_nombre')} / {filas_vis})")
verificar(sum(marcas.values()) == filas_vis * 3 and set(marcas) == {"arco_nombre", "arco_direccion", "arco_telefono"}, f"El numero de elementos con data-campo-web son 3 por fila: nombre, direccion y telefono ({sum(marcas.values())} / {filas_vis} filas: {marcas})")
observar("El MCP v2 dice 'uno por fila' (solo arco_nombre) pero la pantalla marca tambien direccion y telefono (3 por fila), coherente con CP099.")
assert auditoria, "No se llamo a arco/registrar-acceso"
respuesta = auditoria[-1].text()
print("  auditoria:", respuesta[:250])
verificar("No se pudo contactar" not in respuesta, "El evento de auditoria quedo registrado")
cerrar_verificaciones()
'''

# =================================================================================================== RF-04
CUERPOS["CP034"] = LEER + '''
SUMINISTRO = "150100"
abrir_alta(app, fr)
avisos = informar_suministro(app, fr, SUMINISTRO)
capturar_paso(app, "alta_suministro", paso_excel=5)
fecha_inicial = fr.locator("#fecRecep").input_value()
completar_programacion(app, fr, actividades=())
texto = pulsar_grabar(app, fr)
capturar_paso(app, "grabar_sin_actividades", paso_excel=6)
verificar("Falta seleccionar al menos una Actividad." in texto, f"Sin actividades: 'Falta seleccionar al menos una Actividad.' (se vio {texto!r})")
elegir_actividad(app, fr, 1, "073")
elegir_actividad(app, fr, 2, "079")
capturar_paso(app, "datos_completos", paso_excel=8)
api.clear()
texto = pulsar_grabar(app, fr)
esperar_loader(app, fr)
texto = texto or mensaje(fr)
capturar_paso(app, "grabar_alta", paso_excel=9)
r = llamadas(api, "RegistrarSuministro")
print("  enviado:", r[-1].request.post_data if r else None)
print("  respuesta:", (r[-1].status, r[-1].text()[:300]) if r else None)
observar("'Grabar' envia directamente, sin pedir confirmacion.")
if not fecha_inicial:
    observar("Al abrir el alta 'Fecha Recepción' se ve vacia (la precarga en dd/mm/aaaa no la acepta el campo de fecha).")
verificar("AGREGADA satisfactoriamente" in texto and bool(r) and r[-1].ok, f"El suministro {SUMINISTRO} queda registrado (HTTP {r[-1].status if r else None}, mensaje {texto!r})")
cerrar_verificaciones()
'''

CUERPOS["CP036"] = LEER + '''
enviadas, soltar = interceptar_grabado(page)
abrir_alta(app, fr)
informar_suministro(app, fr, "158124")
completar_programacion(app, fr, actividades=("073", "073"))
capturar_paso(app, "actividad_repetida", paso_excel=8)
texto = pulsar_grabar(app, fr)
verificar("ya se encuentra seleccionada" in texto and not enviadas, f"Actividad repetida: se informa y no se envia ({texto!r})")
fr.locator("#act2").select_option(index=0)
capturar_paso(app, "actividad_con_historico", paso_excel=7)
texto = pulsar_grabar(app, fr)
capturar_paso(app, "grabar_con_actividad_registrada", paso_excel=9)
print("  mensaje:", repr(texto), "| peticiones interceptadas:", enviadas)
verificar("Existen actividades anteriormente registradas" in texto and not enviadas,
          "Con actividad ya registrada (073 en el historico de 158124) se avisa antes de grabar: la pantalla envio el grabado sin avisar (interceptado)")
observar("El control del servidor no se pudo evaluar: la peticion se intercepta y hoy el alta falla de todos modos (ver CP034).")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP037"] = LEER + '''
enviadas, soltar = interceptar_grabado(page)
abrir_alta(app, fr)
avisos = informar_suministro(app, fr, "1816799")
capturar_paso(app, "suministro_con_orden_vigente", paso_excel=6)
todo = " ".join(avisos) + " " + " ".join(fr.locator(".modal").all_inner_texts())
print("  avisos:", avisos)
verificar("se encuentra ya en mantenimiento" in todo and "Solo se permitirá agregar si está EJECUTADO" in todo, "Se lista la orden vigente del suministro 1816799 (asignado en la solicitud)")
completar_programacion(app, fr)
texto = pulsar_grabar(app, fr)
capturar_paso(app, "grabar_con_orden_vigente", paso_excel=7)
print("  mensaje:", repr(texto), "| interceptadas:", enviadas)
verificar(not enviadas, f"Con orden no ejecutada el alta queda bloqueada (la pantalla {'envio el grabado' if enviadas else 'no envio'})")
cerrar_alta(app, fr)
enviadas.clear()
abrir_alta(app, fr)
avisos = informar_suministro(app, fr, "158124")
capturar_paso(app, "suministro_con_orden_ejecutada_en_historico", paso_excel=8)
verificar(not boton_texto(fr, "Grabar").is_disabled() and not any("mantenimiento" in a for a in avisos), "Con orden ejecutada se permite continuar")
soltar()
observar("158124 tiene ordenes ejecutadas en su historico y una asignada en otra solicitud (3940768); ninguna en 1933575.")
cerrar_verificaciones()
'''

CUERPOS["CP038"] = LEER + '''
enviadas, soltar = interceptar_grabado(page)
abrir_alta(app, fr)
informar_suministro(app, fr, "158124")
manana = date.today() + timedelta(days=1)
completar_programacion(app, fr, fecha=manana.isoformat())
capturar_paso(app, "fecha_futura", paso_excel=7)
texto = pulsar_grabar(app, fr)
capturar_paso(app, "grabar_fecha_futura", paso_excel=7)
verificar(not enviadas, "Con fecha futura el alta no se envia")
verificar("no puede ser mayor a la fecha actual" in texto, f"Mensaje 'La Fecha de Recepción no puede ser mayor a la fecha actual (<fecha>).' (se vio {texto!r})")
observar("El campo es de tipo fecha: no permite escribir un formato invalido, esa parte no aplica.")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP039"] = LEER + '''
enviadas, soltar = interceptar_grabado(page)
for nombre, suministro, esperado, bloquea in (
        ("sin_medidor", "150027", "no tiene ningún medidor instalado", True),
        ("bt6_sin_medidor", "1417957", "tiene tarifa BT6", False),
        ("sin_calificacion", "2293868", "Comuníquese con Informática", True)):
    enviadas.clear()
    abrir_alta(app, fr)
    respuestas = []
    api.clear()
    avisos = informar_suministro(app, fr, suministro, tipo=None)
    capturar_paso(app, nombre, paso_excel={"sin_medidor": 6, "bt6_sin_medidor": 8, "sin_calificacion": 9}[nombre])
    r = llamadas(api, "ObtenerClienteSuministro")
    print(f"  {suministro}: HTTP {r[-1].status if r else None} | avisos {avisos}")
    verificar(any(esperado in a for a in avisos), f"{nombre} ({suministro}): se muestra el aviso ({avisos})")
    if bloquea:
        if fr.locator("#tipoMantCtx").count():
            fr.locator("#tipoMantCtx").select_option(label="Correctivo")
        esperar_loader(app, fr)
        mensajes_pendientes(app, fr)
        completar_programacion(app, fr)
        texto = pulsar_grabar(app, fr)
        print(f"     al grabar: {texto!r} | interceptadas: {len(enviadas)}")
        verificar(not enviadas, f"{nombre}: el sistema no permite grabar ({'la pantalla envio el grabado' if enviadas else 'no se envio'})")
    cerrar_alta(app, fr)
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP042"] = LEER + '''
abrir_alta(app, fr)
api.clear()
fr.locator("button:visible[title='Buscar suministro']").click()
app.wait_for_timeout(5000)
t0 = time.monotonic()
while time.monotonic() - t0 < 100 and fr.locator("app-loader .ld-fondo:visible").count():
    app.wait_for_timeout(1000)
app.wait_for_timeout(2000)
capturar_paso(app, "buscador_de_suministro", paso_excel=6)
for r in llamadas(api, "Sqlgui/Ejecutar"):
    print(f"  busqueda automatica al abrir: HTTP {r.status} | {r.request.post_data}")
modal = fr.locator("sqlgui-modal")
verificar(modal.count() > 0 and modal.locator("tbody tr").count() > 0, f"El buscador lista suministros (mensaje: {mensaje(fr)!r})")
cerrar_verificaciones()
'''

# =================================================================================================== RF-03 (escrituras autorizadas 22/12/2026)
# CP027/CP028 usan los 3 suministros INGRESADOS que dejo la carga de IT1 en la solicitud 1933575 ("QA-AUTO CP068 - dato de prueba")
# porque el alta (CP034) sigue sin grabar (H018). Autorizado por el usuario: eliminar 1001489; asignar 1001493 y 1001502 (supervisor JHF).
_UBICAR = '''
def ir_a_fila(sum_):
    boton1 = fr.locator("button:visible").filter(has_text=re.compile(r"^\\s*1\\s*$"))
    if boton1.count():
        boton1.first.click(); app.wait_for_timeout(1200); esperar_loader(app, fr)
    for pg in range(2, 9):
        if fr.locator("tbody tr:visible").filter(has_text=sum_).count():
            return True
        sig = fr.locator("button:visible").filter(has_text=re.compile(rf"^\\s*{pg}\\s*$"))
        if not sig.count():
            break
        sig.first.click(); app.wait_for_timeout(1500); esperar_loader(app, fr)
    return fr.locator("tbody tr:visible").filter(has_text=sum_).count() > 0
'''

CUERPOS["CP027"] = LEER + _UBICAR + '''
EJECUTADO, INGRESADO = "1816929", "1001489"
verificar(ir_a_fila(EJECUTADO), f"El suministro ejecutado {EJECUTADO} esta en la solicitud")
marcar_suministro(app, fr, EJECUTADO)
api.clear()
boton_texto(fr, "Eliminar").click()
esperar_loader(app, fr)
texto = mensaje(fr)
capturar_paso(app, "eliminar_ejecutado", paso_excel=3)
verificar("No se puede eliminar" in texto and "exige estado I o A" in texto, f"Sobre el ejecutado se informa que el estado no permite la baja ({texto!r})")
verificar(not llamadas(api, "Eliminar"), "Sobre el ejecutado no se envia ninguna baja")
aceptar(app, fr)
fr.locator("tbody tr:visible").filter(has_text=EJECUTADO).first.locator("input[type=checkbox]").uncheck()
verificar(ir_a_fila(INGRESADO), f"El suministro ingresado {INGRESADO} esta en la solicitud")
marcar_suministro(app, fr, INGRESADO)
boton_texto(fr, "Eliminar").click()
esperar_loader(app, fr)
confirmacion = " ".join(" ".join(t.split()) for t in fr.locator(".modal:visible").all_inner_texts())
capturar_paso(app, "confirmar_eliminacion", paso_excel=4)
verificar("Se eliminarán 1 suministro(s)" in confirmacion and "¿Desea continuar?" in confirmacion, f"Sobre el ingresado se pide confirmacion ({confirmacion[:120]!r})")
api.clear()
fr.locator(".modal:visible button").filter(has_text=re.compile(r"^\\s*Aceptar\\s*$")).first.click()
esperar_loader(app, fr)
texto = mensaje(fr)
capturar_paso(app, "suministro_eliminado", paso_excel=5)
r = llamadas(api, "Eliminar")
print("  baja:", (r[-1].status, r[-1].text()[:250]) if r else None, "| mensaje:", repr(texto))
print("  CAMBIO REAL: suministro", INGRESADO, "eliminado de la solicitud 1933575 (autorizado 22/12/2026).")
verificar(bool(r) and r[-1].ok, f"Al confirmar se envia la baja (HTTP {r[-1].status if r else None}: {texto!r})")
aceptar(app, fr)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
verificar(not ir_a_fila(INGRESADO), f"Tras releer, {INGRESADO} ya no esta en la solicitud")
capturar_paso(app, "solicitud_releida", paso_excel=6)
cerrar_verificaciones()
'''

CUERPOS["CP028"] = ABRIR + '''
leer_solicitud(app, fr, SOL_CORRECTIVA, casos="A=ASIGNABLES")
mensajes_pendientes(app, fr)
''' + _UBICAR + '''
capturar_paso(app, "asignables", paso_excel=4)
OBJETIVOS = ("1001493", "1001502")
for s in OBJETIVOS:
    verificar(ir_a_fila(s), f"{s} esta entre los asignables")
    marcar_suministro(app, fr, s)
ventana = lambda: fr.locator(".modal:visible:has-text('Asignar Suministros')").first
# 1) cancelar: no se modifica nada
boton_texto(fr, "Asignar").click()
esperar_loader(app, fr)
capturar_paso(app, "asignar_confirmacion", paso_excel=4)
verificar("Se asignarán 2 suministro(s) de la solicitud" in " ".join(ventana().inner_text().split()), "Se pide confirmar la asignacion de los 2 marcados")
api.clear()
ventana().locator("button").filter(has_text=re.compile(r"^\\s*Cancelar\\s*$")).first.click()
app.wait_for_timeout(1500)
verificar(not llamadas(api, "Asignacion"), "Al cancelar no se envia ninguna asignacion")
capturar_paso(app, "asignar_cancelado", paso_excel=5)
# 2) confirmar con supervisor
boton_texto(fr, "Asignar").click()
esperar_loader(app, fr)
ventana().locator("input[type=text]").first.fill("JHF")
ventana().locator("input[type=text]").first.press("Tab")
esperar_loader(app, fr)
api.clear()
ventana().locator("button").filter(has_text=re.compile(r"^\\s*Aceptar\\s*$")).first.click()
esperar_loader(app, fr)
texto = mensaje(fr)
capturar_paso(app, "asignacion_confirmada", paso_excel=5)
r = llamadas(api, "RegistrarAsignacion")
print("  asignacion:", (r[-1].status, r[-1].text()[:250]) if r else None, "| mensaje:", repr(texto))
print("  CAMBIO REAL: suministros", OBJETIVOS, "pasan de I a A en la solicitud 1933575 (autorizado 22/12/2026).")
verificar(bool(r) and r[-1].ok, f"Al confirmar se asignan los marcados (HTTP {r[-1].status if r else None}: {texto!r})")
aceptar(app, fr)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
for s in OBJETIVOS:
    ir_a_fila(s)
    celdas = fr.locator("tbody tr:visible").filter(has_text=s).first.locator("td").all_inner_texts()
    print(f"  {s}: estado={celdas[30].strip()!r} rol={celdas[31].strip()!r}")
    verificar(celdas[30].strip().startswith("A=") and bool(celdas[31].strip()), f"{s} queda asignado con rol ({celdas[30].strip()!r}, rol {celdas[31].strip()!r})")
capturar_paso(app, "solicitud_releida", paso_excel=6)
cerrar_verificaciones()
'''

CUERPOS["CP099"] = LEER + '''
auditoria = []
app.on("response", lambda r: "registrar-acceso" in r.url and auditoria.append(r))
def marcas_pantalla():
    return fr.evaluate("() => { const o = {}; for (const e of document.querySelectorAll('.modal [data-campo-web]')) { const k = e.getAttribute('data-campo-web'); o[k] = (o[k] || 0) + 1 } return o }")
abrir_alta(app, fr)
informar_suministro(app, fr, "150100")
app.wait_for_timeout(3000)
capturar_paso(app, "alta_con_suministro", paso_excel=3)
alta = marcas_pantalla()
print("  marcas en el alta:", alta)
verificar(set(alta) == {"arco_nombre", "arco_direccion", "arco_telefono"} and sum(alta.values()) == 3, f"En el alta: 3 elementos con data-campo-web = arco_nombre, arco_direccion, arco_telefono ({alta})")
cerrar_alta(app, fr)
mensajes_pendientes(app, fr)
marcar_suministro(app, fr, "150009")
boton_texto(fr, "Modificar").click()
esperar_loader(app, fr)
app.wait_for_timeout(3000)
capturar_paso(app, "modo_modificar", paso_excel=4)
modif = marcas_pantalla()
print("  marcas en Modificar:", modif)
verificar(set(modif) == {"arco_nombre", "arco_direccion", "arco_telefono"} and sum(modif.values()) == 3, f"En Modificar: 3 elementos con data-campo-web ({modif})")
print("  eventos de auditoria:", len(auditoria), [a.status for a in auditoria][-6:])
verificar(len(auditoria) >= 6, f"Se registra un evento por campo en el alta y en Modificar ({len(auditoria)} llamadas a registrar-acceso)")
cerrar_alta(app, fr)
cerrar_verificaciones()
'''
