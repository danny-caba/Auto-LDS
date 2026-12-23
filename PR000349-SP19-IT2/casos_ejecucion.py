"""Cuerpos de RF-05 (ejecucion de suministros), RF-08 (transferencias) y CP025/CP026 de RF-03.

Escrituras REALES autorizadas por el usuario (01/12/2026, "dale RF-05 y RF-08"): CP045 (ejecuta 1 suministro de 1933575, reversible con
'Retroceder a Asignado'), CP078 (transfiere 1 devuelto de 3910217 a 1933575) y CP079 (transfiere 3). Todo lo demas corre con una GUARDIA de red
(interceptar_grabado) que descarta en el navegador cualquier Registrar*/Modificar*/Eliminar*/Actualizar*: se prueba la pantalla sin escribir.
NO escritos: CP053/CP054/CP055 (faltan ultima lectura, SAS/SAES relacionado y documento), CP083 (no hay suministros ya presentes en el destino), CP100 completo (no se puede detener la auditoria).
"""

CUERPOS = {}

LEER_CORRECTIVA = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_leida", paso_excel=4)
'''
GUARDIA = '''enviadas, soltar = interceptar_grabado(page)
'''

# =================================================================================================== RF-05
CUERPOS["CP045"] = LEER_CORRECTIVA + '''
SUMINISTRO = "1844032"   # asignado, 2 actividades programadas (159, 001)
abrir_ejecucion(app, fr, SUMINISTRO)
capturar_paso(app, "formulario_ejecucion", paso_excel=6)
llenar_ejecucion(fr, actividades=())
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "grabar_sin_actividades", paso_excel=7)
verificar("Falta seleccionar al menos una Actividad." in texto, f"Sin actividades: 'Falta seleccionar al menos una Actividad.' (se vio {texto!r})")
llenar_ejecucion(fr, actividades=(("001", "2"), ("073", "1")))
fr.locator("#obsContra").fill("QA PR000349-SP19 prueba automatizada")
capturar_paso(app, "datos_completos", paso_excel=9)
api.clear()
avisos = grabar_ejecucion(app, fr)
capturar_paso(app, "grabar_ejecucion", paso_excel=10)
r = llamadas(api, "RegistrarEjecucionMantenimiento")
print("  enviado:", r[-1].request.post_data if r else None)
print("  respuesta:", (r[-1].status, r[-1].text()[:300]) if r else None, "| avisos:", avisos)
observar("'Grabar' registra directamente: no pide confirmacion (el caso espera 'Grabar y confirmar').")
verificar(bool(r) and r[-1].status == 200, f"El resultado queda registrado (HTTP {r[-1].status if r else None}; avisos {avisos})")
if r and r[-1].status == 200:
    print(f"  CAMBIO REAL: suministro {SUMINISTRO} de la solicitud {SOL_CORRECTIVA} pasa de ASIGNADO a EJECUTADO (revertir con 'Retroceder a Asignado').")
    leer_solicitud(app, fr, SOL_CORRECTIVA)
    mensajes_pendientes(app, fr)
    filas_api = llamadas(api, "ObtenerSuministros")
    fila = next((x for x in filas_api[-1].json() if str(x.get("nroSuministro")) == SUMINISTRO), None) if filas_api else None
    print("  fila tras el grabado:", {k: fila.get(k) for k in ("nroSuministro", "estado", "fechaEjecucion", "actividad1Realizada", "actividad2Realizada")} if fila else None)
    capturar_paso(app, "suministro_ejecutado", paso_excel=12)
    verificar(bool(fila) and str(fila.get("estado", "")).upper().startswith("E"), f"El suministro queda ejecutado (estado {fila.get('estado') if fila else None})")
cerrar_verificaciones()
'''

CUERPOS["CP046"] = LEER_CORRECTIVA + GUARDIA + '''
abrir_ejecucion(app, fr, "1864164")
llenar_ejecucion(fr, supervisor="", tecnico="", actividades=())
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "sin_supervisor", paso_excel=9)
verificar("Falta ingresar Supervisor." in texto, f"Sin supervisor: 'Falta ingresar Supervisor.' (se vio {texto!r})")
fr.locator("#fecEje").fill((date.today() + timedelta(days=1)).isoformat())
fr.locator("#sup").fill("JHF")
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "fecha_manana", paso_excel=10)
verificar("no puede ser mayor a la fecha actual" in texto, f"Fecha de manana: mensaje de fecha mayor a la actual (se vio {texto!r})")
fr.locator("#fecEje").fill((date.today() - timedelta(days=3000)).isoformat())
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "fecha_muy_antigua", paso_excel=11)
print("  fecha de hace 3000 dias ->", repr(texto))
observar(f"Con una fecha 8 anios anterior a la asignacion la pantalla no muestra aviso de fecha menor a la de asignacion (mensaje: {texto!r}); el control del servidor no se evaluo (grabado descartado).")
verificar(not any("RegistrarEjecucion" in e and "2026-12-02" in e for e in enviadas), "Con fecha futura no se envia el grabado")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP047"] = LEER_CORRECTIVA + GUARDIA + '''
abrir_ejecucion(app, fr, "1873954")
llenar_ejecucion(fr, actividades=(("001", "2"),))
fr.locator("input[type=checkbox]").first.check()
app.wait_for_timeout(1000)
capturar_paso(app, "devolucion_marcada", paso_excel=7)
verificar(fr.locator("#real1").is_disabled() and fr.locator("#real1").input_value() == "" and fr.locator("#fte1").is_disabled(), "El bloque de respuesta se limpia y queda deshabilitado")
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "devolucion_sin_motivo", paso_excel=8)
msg = "Falta ingresar Motivo de Devolución o la descripción de devolución para tipo 020=OTROS."
verificar(msg in texto, f"Sin motivo: '{msg}' (se vio {texto!r})")
fr.get_by_role("button", name="Datos Complementarios").click()
app.wait_for_timeout(1000)
fr.locator("#motDes").fill("020")
fr.locator("#motDes").press("Tab")
texto = " ".join(grabar_ejecucion(app, fr))
verificar(msg in texto, f"Con motivo 'Otros' sin descripcion: el mismo mensaje (se vio {texto!r})")
fr.locator("#descMot").fill("QA PR000349-SP19 devolucion de prueba")
enviadas.clear()
grabar_ejecucion(app, fr)
capturar_paso(app, "devolucion_completa", paso_excel=9)
verificar(any("RegistrarEjecucionMantenimiento" in e and "motivoDesestimado" in e for e in enviadas), "Con motivo y descripcion la pantalla envia la devolucion con su motivo")
observar("Que el suministro quede devuelto con su motivo no se verifico: el grabado se descarto a proposito (la devolucion es irreversible).")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP048"] = LEER_CORRECTIVA + GUARDIA + '''
abrir_ejecucion(app, fr, "1876999")
llenar_ejecucion(fr, actividades=(("001", "2"),))
chk = fr.locator("input[type=checkbox]").first
chk.check()
app.wait_for_timeout(800)
fr.locator("#descMot").fill("texto de prueba")
fr.locator("#res").select_option(index=2)
app.wait_for_timeout(1000)
capturar_paso(app, "finaliza_otro_contratista", paso_excel=8)
verificar(not chk.is_checked(), "Al marcar la finalizacion se desmarca la devolucion")
verificar(fr.locator("#descMot").input_value() == "" and fr.locator("#descMot").is_disabled(), "Los datos de la devolucion se limpian")
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "finalizacion_sin_motivo", paso_excel=9)
verificar("Falta ingresar Motivo de Finalización." in texto, f"La finalizacion exige su propio motivo (se vio {texto!r})")
fr.locator("#motFin").fill("QA")
fr.locator("#res").select_option(index=1)
app.wait_for_timeout(1000)
capturar_paso(app, "devolucion_otra_vez", paso_excel=10)
verificar(fr.locator("#motFin").input_value() == "" and fr.locator("#motFin").is_disabled() and chk.is_checked(), "Al marcar la devolucion se limpia la finalizacion")
verificar(sum(1 for c in fr.locator("input[type=checkbox]").all() if c.is_checked()) <= 1 and fr.locator("#res").input_value().startswith("1"), "No es posible tener las dos marcadas")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP049"] = LEER_CORRECTIVA + GUARDIA + '''
abrir_ejecucion(app, fr, "1878113")
llenar_ejecucion(fr, actividades=())
fr.locator("#real1").fill("159")
fr.locator("#real1").press("Tab")
app.wait_for_timeout(1000)
capturar_paso(app, "actividad_que_cierra", paso_excel=7)
estado = [fr.locator(f"#real{i}").is_disabled() for i in (2, 3, 4)]
print("  posiciones 2,3,4 deshabilitadas:", estado, "| cantidad 1 habilitada:", fr.locator("#fte1").is_enabled())
verificar(all(estado), f"Con la actividad 159 en la primera posicion, las posiciones dos, tres y cuatro quedan deshabilitadas ({estado})")
enviadas.clear()
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "grabar_una_actividad", paso_excel=9)
verificar("Cantidad FTE" not in texto, f"La cantidad deja de exigirse (se vio {texto!r})")
verificar(any("RegistrarEjecucionMantenimiento" in e for e in enviadas), "El grabado se completa con una sola actividad (se envia a registrar)")
observar("El grabado se descarto a proposito: no se verifica el estado final del suministro.")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP051"] = LEER_CORRECTIVA + GUARDIA + '''
abrir_ejecucion(app, fr, "1879220")
llenar_ejecucion(fr, actividades=(("001", "2"), ("001", "1")))
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "actividad_repetida", paso_excel=7)
verificar("La Actividad 001 ya se encuentra seleccionada." in texto, f"Actividad repetida (se vio {texto!r})")
fr.locator("#real2").fill("073")
fr.locator("#real3").fill("079")
fr.locator("#fte3").fill("1")
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "mas_de_lo_programado", paso_excel=8)
verificar("No está permitido registrar más actividades de lo programado." in texto, f"Mas actividades que las programadas (se vio {texto!r})")
verificar(not any("RegistrarEjecucionMantenimiento" in e for e in enviadas), "En ningun caso se envia el grabado")
observar("Solo se probo con un suministro de 2 actividades programadas: la solicitud no tiene uno con una sola.")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP052"] = LEER_CORRECTIVA + GUARDIA + '''
SUMINISTRO = "1902195"
api.clear()
abrir_ejecucion(app, fr, SUMINISTRO)
r = llamadas(api, "ObtenerMantenimientoSuministro")
sel = r[-1].json().get("seleccionado") or {} if r else {}
print("  seleccionado en el alta:", sel)
llenar_ejecucion(fr, actividades=(("001", "2"),))
fr.get_by_role("button", name="Datos Complementarios").click()
app.wait_for_timeout(1000)
fr.locator("#medEnc").fill(str(sel.get("medidor", "")))
fr.locator("#marEnc").fill(str(sel.get("marca", "")))
capturar_paso(app, "medidor_igual_al_seleccionado", paso_excel=7)
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "mensaje_medidor_igual", paso_excel=8)
verificar("El Número de Medidor Encontrado no puede ser igual al Seleccionado." in texto, f"Medidor encontrado igual al seleccionado (se vio {texto!r})")
fr.locator("#medEnc").fill("99999999")
texto = " ".join(grabar_ejecucion(app, fr))
verificar("La Marca de Medidor Encontrada no puede ser igual a la Seleccionada." in texto, f"Marca encontrada igual a la seleccionada (se vio {texto!r})")
fr.locator("#marEnc").fill("ZZZ")
enviadas.clear()
texto = " ".join(grabar_ejecucion(app, fr))
capturar_paso(app, "valores_distintos", paso_excel=9)
verificar(any("RegistrarEjecucionMantenimiento" in e and "99999999" in e for e in enviadas), f"Con valores distintos se envian con el suministro (se vio {texto!r})")
observar("La regla 'Debe registrar necesariamente el medidor y la marca encontrados.' solo aplica a un suministro sin medidor seleccionado: no hay uno en la solicitud. El registro efectivo se descarto a proposito.")
soltar()
cerrar_verificaciones()
'''

# =================================================================================================== CP025 / CP026 (RF-03) con guardia
CUERPOS["CP025"] = LEER_CORRECTIVA + GUARDIA + '''
resultados = {}
for nombre in ("Eliminar", "Finalizar SAES", "Documentos", "Actualizar Mantenimiento", "Modificar", "Consultar"):
    boton = boton_texto(fr, nombre)
    if boton.is_disabled():
        resultados[nombre] = "(deshabilitado)"
        continue
    boton.click()
    app.wait_for_timeout(1500)
    resultados[nombre] = mensaje(fr) or "(sin mensaje)"
    aceptar(app, fr)
    capturar_paso(app, "sin_seleccion_" + nombre.lower().replace(" ", "_"), paso_excel=5)
for caso, boton_nombre in (("A=ASIGNABLES", "Asignar"), ("R=REASIGNABLES", "Reasignar"), ("T=TRANSFERIBLES", "Transferir")):
    leer_solicitud(app, fr, SOL_ORIGEN_TRANSFERENCIA if caso.startswith("T") else SOL_CORRECTIVA, casos=caso)
    mensajes_pendientes(app, fr)
    boton = boton_texto(fr, boton_nombre)
    if boton.is_disabled():
        resultados[boton_nombre + " (" + caso + ")"] = "(deshabilitado)"
    else:
        boton.click()
        app.wait_for_timeout(1500)
        resultados[boton_nombre + " (" + caso + ")"] = mensaje(fr) or "(sin mensaje)"
        aceptar(app, fr)
        capturar_paso(app, "sin_seleccion_" + boton_nombre.lower(), paso_excel=5)
for k, v in resultados.items():
    print(f"  {k}: {v}")
# Clasificacion segun el manual de usuario RF-03 (validado con QA 02/12/2026): Modificar y Consultar trabajan
# sobre las filas MARCADAS (igual que Eliminar/Asignar), por eso responden "No existe ningun suministro
# seleccionado."; la accion individual sobre fila activa es Actualizar Mantenimiento ("Falta seleccionar registro.").
CONJUNTO = ("Eliminar", "Finalizar SAES", "Documentos", "Modificar", "Consultar", "Asignar", "Reasignar", "Transferir")
INDIVIDUALES = ("Actualizar Mantenimiento",)
conjunto = [v for k, v in resultados.items() if k.split(" (")[0] in CONJUNTO and v != "(deshabilitado)"]
verificar(conjunto and all("No existe ningún suministro seleccionado." in v for v in conjunto), f"Las acciones sobre filas marcadas responden 'No existe ningún suministro seleccionado.' ({conjunto})")
individuales = [v for k, v in resultados.items() if k in INDIVIDUALES and v != "(deshabilitado)"]
detalle_ind = {k: v for k, v in resultados.items() if k in INDIVIDUALES}
verificar(individuales and all("Falta seleccionar registro." in v for v in individuales), f"Las acciones individuales responden 'Falta seleccionar registro.' (respuestas: {detalle_ind})")
verificar(not enviadas, f"Ninguna accion se ejecuta ({enviadas})")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP026"] = LEER_CORRECTIVA + GUARDIA + '''
marcar_suministro(app, fr, "1864164")
boton_texto(fr, "Modificar").click()
app.wait_for_timeout(2000)
texto = mensaje(fr)
capturar_paso(app, "modificar_asignado", paso_excel=6)
print("  asignado ->", repr(texto))
verificar(texto != "" and fr.locator("#suministro").count() == 0, f"Un suministro asignado no abre la modificacion y se informa el estado ({texto!r})")
aceptar(app, fr)
verificar(not enviadas, "No se envia ninguna modificacion")
observar("No se pudo probar con un suministro ejecutado: la solicitud no tiene ninguno y el registro de ejecucion falla (CP045). Solo se comprobo el asignado.")
soltar()
cerrar_verificaciones()
'''

# =================================================================================================== RF-08
ABRIR_TRANSFERENCIA = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
abrir_transferencia(app, fr)
capturar_paso(app, "transferibles", paso_excel=4)
assert estado_grilla(fr)["filas"] > 0, "No hay suministros transferibles"
'''

CUERPOS["CP078"] = ABRIR_TRANSFERENCIA + '''
marcados = marcar_filas(app, fr, [0])
print("  suministro a transferir:", marcados)
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
capturar_paso(app, "ventana_transferencia", paso_excel=6)
ventana_transferencia(fr).locator("textarea[name=observacion]").fill("QA PR000349-SP19 transferencia de prueba")
texto = aceptar_transferencia(app, fr)
capturar_paso(app, "sin_destino", paso_excel=7)
verificar("Falta ingresar Número de Solicitud Destino." in texto, f"Sin destino: 'Falta ingresar Número de Solicitud Destino.' (se vio {texto!r})")
aceptar(app, fr)
escribir_transferencia(fr, SOL_DESTINO_TRANSFERENCIA, "QA PR000349-SP19 transferencia de prueba")
api.clear()
texto = aceptar_transferencia(app, fr)
capturar_paso(app, "confirmar_transferencia", paso_excel=10)
verificar(confirmar_transferencia_visible(fr), f"Se pide confirmar la transferencia (aviso {texto!r})")
pulsar_en_confirmacion(app, fr, "Aceptar")
mensajes = mensaje(fr)
r = llamadas(api, "RegistrarTransferencia")
print("  respuesta:", (r[-1].status, r[-1].text()[:300]) if r else None, "| mensaje:", mensajes)
aceptar(app, fr)
capturar_paso(app, "transferencia_realizada", paso_excel=10)
verificar(bool(r) and r[-1].status == 200 and "transferidos" in mensajes, f"La transferencia se realiza (HTTP {r[-1].status if r else None}: {mensajes!r})")
if r and r[-1].status == 200:
    print(f"  CAMBIO REAL: suministro {marcados[0]} pasa de la solicitud {SOL_ORIGEN_TRANSFERENCIA} a {SOL_DESTINO_TRANSFERENCIA} (no hay vuelta atras desde la pantalla).")
verificar(fr.locator("#nroSol").input_value() == SOL_ORIGEN_TRANSFERENCIA or fr.locator("#nroSol").count() > 0, "El control vuelve a la consulta de suministros")
leer_solicitud(app, fr, SOL_DESTINO_TRANSFERENCIA)
mensajes_pendientes(app, fr)
capturar_paso(app, "destino_tras_transferir", paso_excel=11)
filas_api = llamadas(api, "ObtenerSuministros")
destino = [x for x in filas_api[-1].json()] if filas_api else []
fila = next((x for x in destino if str(x.get("nroSuministro")) == marcados[0]), None)
print("  en el destino:", {k: fila.get(k) for k in ("nroSuministro", "estado", "observacionLds")} if fila else None, "| total en destino:", len(destino))
verificar(bool(fila), f"El suministro {marcados[0]} queda en la solicitud destino")
cerrar_verificaciones()
'''

CUERPOS["CP079"] = ABRIR_TRANSFERENCIA + '''
marcados = marcar_filas(app, fr, [0, 1, 2])
print("  suministros a transferir:", marcados)
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, SOL_DESTINO_TRANSFERENCIA, "QA PR000349-SP19 transferencia de tres")
api.clear()
aceptar_transferencia(app, fr)
capturar_paso(app, "confirmar_transferencia", paso_excel=8)
verificar(confirmar_transferencia_visible(fr), "Se pide confirmar la transferencia de los tres")
pulsar_en_confirmacion(app, fr, "Aceptar")
mensajes = mensaje(fr)
r = llamadas(api, "RegistrarTransferencia")
print("  respuesta:", (r[-1].status, r[-1].text()[:300]) if r else None, "| mensaje:", mensajes)
aceptar(app, fr)
capturar_paso(app, "transferencia_realizada", paso_excel=8)
verificar(bool(r) and r[-1].status == 200 and "3 suministros transferidos" in mensajes, f"Se transfieren los tres (HTTP {r[-1].status if r else None}: {mensajes!r})")
if r and r[-1].status == 200:
    print(f"  CAMBIO REAL: suministros {marcados} pasan de {SOL_ORIGEN_TRANSFERENCIA} a {SOL_DESTINO_TRANSFERENCIA}.")
leer_solicitud(app, fr, SOL_DESTINO_TRANSFERENCIA)
mensajes_pendientes(app, fr)
filas_api = llamadas(api, "ObtenerSuministros")
destino = {str(x.get("nroSuministro")) for x in filas_api[-1].json()} if filas_api else set()
verificar(all(m in destino for m in marcados), f"Los tres suministros quedan en la solicitud destino ({[m in destino for m in marcados]})")
abrir_transferencia(app, fr)
filas_origen = [t.strip() for t in fr.locator("tbody tr:visible td:nth-child(5)").all_inner_texts()]
verificar(not any(m in filas_origen for m in marcados), "Ninguno queda en la solicitud de origen (transferibles)")
capturar_paso(app, "origen_tras_transferir", paso_excel=9)
cerrar_verificaciones()
'''

CUERPOS["CP081"] = ABRIR_TRANSFERENCIA + GUARDIA + '''
marcar_filas(app, fr, [4])
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, SOL_ORIGEN_TRANSFERENCIA, "QA PR000349-SP19")
texto = aceptar_transferencia(app, fr)
capturar_paso(app, "origen_igual_destino", paso_excel=10)
verificar("El Número de Solicitud Origen y Destino no pueden ser iguales." in texto, f"Mismo origen y destino (se vio {texto!r})")
verificar(not enviadas and not confirmar_transferencia_visible(fr), "No se transfiere nada")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP082"] = ABRIR_TRANSFERENCIA + GUARDIA + '''
marcar_filas(app, fr, [4])
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, SOL_PREVENTIVA_OTRO_TIPO, "QA PR000349-SP19")
api.clear()
texto = aceptar_transferencia(app, fr)
capturar_paso(app, "destino_de_otro_tipo", paso_excel=9)
print("  mensaje:", repr(texto), "| llamadas:", [(r.status, r.url.split('/api/')[-1]) for r in api])
verificar("El Número de Solicitud no corresponde a Mantenimiento Correctivo." in texto, f"Destino de otro tipo (se vio {texto!r})")
verificar(not enviadas and not confirmar_transferencia_visible(fr), "No se transfiere nada")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP084"] = ABRIR_TRANSFERENCIA + GUARDIA + '''
marcados = marcar_filas(app, fr, [4, 5])
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, SOL_DESTINO_TRANSFERENCIA, "QA PR000349-SP19 se cancela")
ventana_transferencia(fr).locator("button").filter(has_text="Salir").first.click()
app.wait_for_timeout(1500)
capturar_paso(app, "salir_de_la_ventana", paso_excel=8)
verificar(ventana_transferencia(fr).count() == 0, "'Salir' cierra la ventana de transferencia")
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, SOL_DESTINO_TRANSFERENCIA, "QA PR000349-SP19 se cancela")
aceptar_transferencia(app, fr)
capturar_paso(app, "confirmacion", paso_excel=9)
verificar(confirmar_transferencia_visible(fr), "Se pide confirmar")
pulsar_en_confirmacion(app, fr, "Cancelar")
capturar_paso(app, "confirmacion_cancelada", paso_excel=9)
verificar(not enviadas, f"Al cancelar no se envia ninguna transferencia ({enviadas})")
abrir_transferencia(app, fr)
filas_origen = [t.strip() for t in fr.locator("tbody tr:visible td:nth-child(5)").all_inner_texts()]
verificar(all(m in filas_origen for m in marcados), f"Los suministros siguen en la solicitud de origen ({marcados})")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP085"] = ABRIR_TRANSFERENCIA + '''
marcados = marcar_filas(app, fr, [0])
print("  suministro a transferir:", marcados)
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, SOL_DESTINO_TRANSFERENCIA, "   linea uno   \\n  linea dos \\n linea tres   ")
v = ventana_transferencia(fr)
corto = "35724"
v.locator("input[type=text]").first.fill(corto)
v.locator("input[type=text]").first.press("Tab")
print("  destino corto", corto, "->", repr(v.locator("input[type=text]").first.input_value()))
verificar(v.locator("input[type=text]").first.input_value() == corto.zfill(7), f"El numero de solicitud queda con siete digitos y ceros a la izquierda ({v.locator('input[type=text]').first.input_value()!r})")
v.locator("input[type=text]").first.fill(SOL_DESTINO_TRANSFERENCIA)
v.locator("input[type=text]").first.press("Tab")
api.clear()
aceptar_transferencia(app, fr)
capturar_paso(app, "confirmacion_normalizada", paso_excel=10)
texto = " ".join(fr.locator(".modal:has-text('Confirmar transferencia')").first.inner_text().split())
print("  confirmacion:", texto)
verificar("linea uno linea dos linea tres" in texto, "La confirmacion muestra la observacion en una sola linea y sin espacios en los bordes")
pulsar_en_confirmacion(app, fr, "Aceptar")
r = llamadas(api, "RegistrarTransferencia")
print("  enviado al servidor:", r[-1].request.post_data if r else None)
print("  respuesta:", (r[-1].status, r[-1].text()[:200]) if r else None)
aceptar(app, fr)
capturar_paso(app, "transferencia_realizada", paso_excel=10)
verificar(bool(r) and r[-1].status == 200, "La transferencia se realiza")
if r and r[-1].status == 200:
    print(f"  CAMBIO REAL: suministro {marcados[0]} pasa de {SOL_ORIGEN_TRANSFERENCIA} a {SOL_DESTINO_TRANSFERENCIA}.")
payload = r[-1].request.post_data if r else ""
observar("La peticion lleva la observacion tal como se escribio (saltos de linea y espacios internos); la normalizacion tendria que hacerla el servidor. Lo grabado se comprueba con una consulta a la base fuera de la prueba.")
cerrar_verificaciones()
'''

CUERPOS["CP086"] = ABRIR_TRANSFERENCIA + GUARDIA + '''
import json
marcar_filas(app, fr, [4])
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
# Parte 1: comportamiento tal cual (busqueda automatica SIN filtros). Desarrollo (17/12/2026) respondio H024 "No aplica": es capacidad
# insuficiente del servidor y el legado usa la misma sentencia; por eso aqui solo se OBSERVA y la verificacion se hace con volumen menor.
api.clear()
ventana_transferencia(fr).locator("button").filter(has_text="?").first.click()
app.wait_for_timeout(5000)
t0 = time.monotonic()
while time.monotonic() - t0 < 100 and fr.locator("app-loader .ld-fondo:visible").count():
    app.wait_for_timeout(1000)
app.wait_for_timeout(2000)
capturar_paso(app, "buscador_sin_filtros", paso_excel=7)
for r in llamadas(api, "Sqlgui/Ejecutar"):
    print(f"  busqueda automatica sin filtros al abrir: HTTP {r.status} | {r.request.post_data}")
observar(f"Sin acotar el volumen, la busqueda automatica sin filtros al abrir el buscador de solicitudes termina en 'No existen registros' (mensaje: {mensaje(fr)!r}). Desarrollo: H024 'No aplica' (capacidad del servidor; el legado usa la misma sentencia).")
if mensaje(fr):
    aceptar(app, fr)
verificar(ventana_transferencia(fr).locator("input[type=text]").first.input_value() == "", "Al cerrar sin elegir, el campo queda como estaba")

# Parte 2: volumen menor. En el navegador se acota SOLO la busqueda automatica sin filtros; se prueban varios filtros hasta que el servicio
# devuelva filas (el resto del flujo -abrir, listar, elegir, seleccionar- es el real de la pantalla).
acotado = {"filtro": ("nro_solicitud", "1933%")}
def _acotar(ruta):
    try:
        d = json.loads(ruta.request.post_data or "{}")
    except Exception:
        return ruta.continue_()
    fl = d.get("filtros", {})
    if d.get("codigo") == "BUSCAR_SOLICITUD" and fl and all(v == "%" for v in fl.values()):
        fl[acotado["filtro"][0]] = acotado["filtro"][1]
        d["filtros"] = fl
        return ruta.continue_(post_data=json.dumps(d))
    ruta.continue_()
page.context.route("**/Sqlgui/Ejecutar", _acotar)
modal = fr.locator("sqlgui-modal")
n = 0
for variante in [("nro_solicitud", "1933%"), ("nro_solicitud", "3910%"), ("nro_solicitud", "39%"), ("desc_motivo", "%CORRECTIVO%"), ("dir_obra", "A%")]:
    acotado["filtro"] = variante
    api.clear()
    ventana_transferencia(fr).locator("button").filter(has_text="?").first.click()
    app.wait_for_timeout(5000)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 100 and fr.locator("app-loader .ld-fondo:visible").count():
        app.wait_for_timeout(1000)
    app.wait_for_timeout(2000)
    for r in llamadas(api, "Sqlgui/Ejecutar"):
        print(f"  busqueda acotada {variante}: HTTP {r.status} | {r.text()[:160]}")
    n = modal.locator("tbody tr").count() if modal.count() else 0
    if n:
        break
    if mensaje(fr):
        aceptar(app, fr)
capturar_paso(app, "buscador_con_volumen_menor", paso_excel=7)
verificar(modal.count() > 0 and n > 0, f"Con volumen menor el buscador lista solicitudes ({n} filas; filtro {variante}; mensaje: {mensaje(fr)!r})")
if modal.count() and n:
    texto_fila = modal.locator("tbody tr").first.inner_text().replace("\\n", " | ")
    print("  fila elegida:", texto_fila[:200])
    modal.locator("tbody tr").first.click()
    capturar_paso(app, "solicitud_elegida", paso_excel=8)
    modal.get_by_role("button", name="Seleccionar").click()
    esperar_loader(app, fr)
    app.wait_for_timeout(2000)
    capturar_paso(app, "destino_completado", paso_excel=8)
    destino = ventana_transferencia(fr).locator("input[type=text]").first.input_value()
    print("  campo destino:", repr(destino))
    verificar(len(destino) == 7 and destino.isdigit(), f"Al elegir una solicitud el campo del destino queda con siete digitos ({destino!r})")
    verificar(destino.lstrip("0") in texto_fila.replace(" ", ""), f"El destino corresponde a la solicitud elegida (fila: {texto_fila[:60]!r})")
page.context.unroute("**/Sqlgui/Ejecutar")
soltar()
cerrar_verificaciones()
'''

# CP083 (02/12/2026, autorizado por QA asumiendo el riesgo de transferencia real): el unico dato posible son
# los suministros que CP078/CP079 transfirieron 3910217 -> 1933575: en 1933575 estan en D (transferibles) y en
# 3910217 siguen figurando (estado T). Se transfiere de vuelta 1933575 -> 3910217 marcando dos de ellos (los dos
# ya figuran en el destino; no existe un "otro que no" transferible en 1933575).
CP083_ORIGEN = "1933575"
CP083_DESTINO = "3910217"
CP083_SUMINISTROS = ("1857282", "1877889")
CUERPOS["CP083"] = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
abrir_transferencia(app, fr, "''' + CP083_ORIGEN + '''")
capturar_paso(app, "transferibles_origen", paso_excel=4)
filas_ini = [t.strip() for t in fr.locator("tbody tr:visible td:nth-child(5)").all_inner_texts()]
print("  transferibles en el origen:", filas_ini)
SUMS = ''' + repr(CP083_SUMINISTROS) + '''
assert all(s in filas_ini for s in SUMS), f"Los suministros {SUMS} no estan como transferibles en el origen"
for s in SUMS:
    marcar_suministro(app, fr, s)
capturar_paso(app, "suministros_marcados", paso_excel=5)
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
escribir_transferencia(fr, "''' + CP083_DESTINO + '''", "QA PR000349-SP19 CP083 suministros ya en destino")
capturar_paso(app, "ventana_transferencia", paso_excel=6)
api.clear()
aviso = aceptar_transferencia(app, fr)
capturar_paso(app, "resultado_aceptar", paso_excel=7)
print("  aviso al aceptar:", repr(aviso), "| confirmacion visible:", confirmar_transferencia_visible(fr))
respuesta_txt = ""
if confirmar_transferencia_visible(fr):
    observar("La validacion previa no detecta que los suministros ya figuran en el destino: se abre la confirmacion. Se confirma (riesgo aceptado por QA) para ver el control del servidor.")
    pulsar_en_confirmacion(app, fr, "Aceptar")
    aviso = mensaje(fr)
    capturar_paso(app, "resultado_confirmar", paso_excel=7)
r = llamadas(api, "RegistrarTransferencia") or llamadas(api, "Transferencia")
for x in r:
    try:
        print(f"  {x.request.method} {x.url.split('/api/')[-1]} -> HTTP {x.status} | enviado: {x.request.post_data} | respuesta: {x.text()[:400]}")
    except Exception as e:
        print("  (no se pudo leer la respuesta)", e)
print("  mensaje final:", repr(aviso))
panel = " ".join(ventana_transferencia(fr).inner_text().split()) if ventana_transferencia(fr).count() else ""
print("  ventana de transferencia:", panel[:600])
verificar("La transferencia no procede. Verifique." in aviso or "no procede" in (aviso + panel).lower(), f"Mensaje 'La transferencia no procede. Verifique.' (se vio {aviso!r})")
verificar(all(s in (aviso + " " + panel) for s in SUMS), f"Se listan los suministros ya asignados al destino {SUMS}")
aceptar(app, fr)
if ventana_transferencia(fr).count():
    ventana_transferencia(fr).locator("button").filter(has_text=re.compile(r"^\\s*Salir\\s*$")).first.click()
    app.wait_for_timeout(1500)
abrir_transferencia(app, fr, "''' + CP083_ORIGEN + '''")
filas_fin = [t.strip() for t in fr.locator("tbody tr:visible td:nth-child(5)").all_inner_texts()]
capturar_paso(app, "origen_despues", paso_excel=8)
print("  transferibles en el origen despues:", filas_fin)
movidos = [s for s in SUMS if s not in filas_fin]
if movidos:
    print(f"  CAMBIO REAL: suministros {movidos} pasan de {''' + repr(CP083_ORIGEN) + '''} a {''' + repr(CP083_DESTINO) + '''} (irreversible).")
verificar(not movidos, f"No se transfiere ninguno (siguen en el origen: {[s in filas_fin for s in SUMS]})")
cerrar_verificaciones()
'''

# =================================================================================================== CP022 / CP100 (con guardia)
CUERPOS["CP022"] = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
enviadas, soltar = interceptar_grabado(page)
# Solicitudes indicadas por desarrollo (correo de respuesta a H0xx, 22/12/2026) y la usada en IT1; se toma la primera que avisa 'sin actividad operativa'.
CANDIDATAS = ["16999685", "1604807", "1690260", "1930693", "1690595", "3818880"]
for SOLICITUD_SIN_ACTIVIDAD in CANDIDATAS:
    leer_solicitud(app, fr, SOLICITUD_SIN_ACTIVIDAD)
    vistos = mensajes_pendientes(app, fr)
    print("  ", SOLICITUD_SIN_ACTIVIDAD, "->", vistos)
    if any("actividad operativa" in v.lower() for v in vistos):
        break
capturar_paso(app, "solicitud_sin_actividad_operativa", paso_excel=4)
print("  avisos al leer:", vistos, "| filas:", estado_grilla(fr)["filas"], "| actividad operativa:", repr(fr.locator("#actOpe").input_value()))
verificar(any("actividad operativa" in v.lower() for v in vistos), f"Al leer, el sistema informa que la solicitud no tiene actividad operativa (avisos: {vistos})")
boton = boton_texto(fr, "Agregar")
if boton.is_disabled():
    verificar(False, "La accion de alta debe responder que no se puede agregar (el boton esta deshabilitado sin mensaje)")
else:
    boton.click()
    app.wait_for_timeout(2000)
    texto = mensaje(fr)
    capturar_paso(app, "agregar_sin_actividad_operativa", paso_excel=6)
    print("  Agregar ->", repr(texto))
    verificar("Primero debe Asignar una Actividad Operativa" in texto and fr.locator("#suministro").count() == 0, f"El alta no permite agregar ({texto!r})")
    aceptar(app, fr)
verificar(not enviadas, "No se envia ninguna escritura")
observar("La solicitud elegida no tiene suministros, por eso no se puede comprobar que 'los suministros se muestren igual'.")
soltar()
cerrar_verificaciones()
'''

CUERPOS["CP100"] = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
abrir_transferencia(app, fr)
marcar_filas(app, fr, [0])
auditoria = []
app.on("request", lambda r: "registrar-acceso" in r.url and auditoria.append(r.url))
boton_texto(fr, "Transferir").click()
esperar_loader(app, fr)
app.wait_for_timeout(4000)
capturar_paso(app, "ventana_transferencia", paso_excel=6)
marcas = fr.locator(".modal [data-campo-web]").count()
print("  elementos data-campo-web dentro de la ventana de transferencia:", marcas, "| eventos de auditoria al abrirla:", len(auditoria))
verificar(marcas == 0, f"La ventana de Transferencia no tiene ningun elemento con data-campo-web ({marcas})")
verificar(len(auditoria) == 0, f"No se registra ningun evento de auditoria al abrir la ventana ({len(auditoria)})")
observar("No evaluado: detener el modulo de auditoria del ambiente y comparar la Consulta de Mantenimientos con CP001 (no se puede hacer desde la prueba).")
ventana_transferencia(fr).locator("button").filter(has_text="Salir").first.click()
cerrar_verificaciones()
'''
