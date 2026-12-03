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
descargas = []
app.on("download", lambda d: descargas.append(d.suggested_filename))
boton = boton_texto(fr, "Exportar Suministros")
capturar_paso(app, "grilla_vacia", paso_excel=2)
if boton.is_disabled():
    observar("Con la grilla vacia 'Exportar Suministros' esta deshabilitado (no muestra mensaje).")
    verificar(not descargas, "Con la grilla vacia no se genera archivo")
else:
    boton.click()
    app.wait_for_timeout(3000)
    verificar(("La Grilla está vacía" in mensaje(fr) or "No hay nada para exportar" in mensaje(fr)) and not descargas, f"Grilla vacia: mensaje y sin archivo ({mensaje(fr)!r})")
    aceptar(app, fr)
app.close()
app = page
page.goto(URL)  # el menu queda desplegado: recargar el portal antes de abrir otra pantalla
page.wait_for_load_state("networkidle")
page.wait_for_timeout(1500)
app, fr, api = abrir_pantalla(page, SUM_PREVENTIVO)
descargas2 = []
app.on("download", lambda d: descargas2.append(d.suggested_filename))
leer_solicitud(app, fr, SOL_PREVENTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "preventivo_leido", paso_excel=11)
boton_texto(fr, "Exportar Suministros").click()
esperar_loader(app, fr)
capturar_paso(app, "preventivo_exportar", paso_excel=12)
aviso = mensaje(fr)
exportar = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\s*Exportar\s*$"))
if "Aún no implementado" not in aviso and exportar.count():
    if exportar.first.is_disabled():
        observar("En preventivo el boton 'Exportar' del formulario esta deshabilitado, sin mensaje que lo explique; los cuatro filtros no tienen rotulo.")
    else:
        exportar.first.click()
        esperar_loader(app, fr)
        app.wait_for_timeout(8000)
        aviso = mensaje(fr)
        capturar_paso(app, "preventivo_exportar_confirmado", paso_excel=12)
print(f"  preventivo: mensaje={aviso!r} | descargas={descargas2}")
verificar("Aún no implementado" in aviso and not descargas2, f"En preventivo la exportacion a contratista responde 'Aún no implementado.' (mensaje {aviso!r}, archivos {descargas2})")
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
verificar(sum(marcas.values()) == filas_vis, f"El numero de elementos con data-campo-web coincide con las filas ({sum(marcas.values())} / {filas_vis}: {marcas})")
assert auditoria, "No se llamo a arco/registrar-acceso"
respuesta = auditoria[-1].text()
print("  auditoria:", respuesta[:250])
verificar("No se pudo contactar" not in respuesta, "El evento de auditoria quedo registrado")
cerrar_verificaciones()
'''

# =================================================================================================== RF-04
CUERPOS["CP034"] = LEER + '''
SUMINISTRO = "150003"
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
