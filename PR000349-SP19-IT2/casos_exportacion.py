"""Cuerpos de RF-09 (exportacion de suministros), RF-06 y RF-07 (cargas Excel) de PR000349-SP19.

La exportacion es de lectura. Las cargas Excel hoy no pasan de 'Validar' (HTTP 500), asi que solo se prueban plantillas,
mensajes sin archivo, cancelacion y el intento de validar/cargar (cualquier carga que funcionara crearia suministros: autorizado).
NO escritos: CP058/060-065 (escriben sobre datos existentes), CP075/077 (necesitan una carga terminada), CP076 (falta un usuario con perfil de consulta
en esta pantalla), CP095 (sin dato con medidor encontrado), CP078-086/100 (transferencias), CP045-055 (ejecucion de suministros).
"""

CUERPOS = {}

ABRIR_EXPORT = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
leer_solicitud(app, fr, SOL_EJECUTADOS)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_con_ejecutados", paso_excel=4)
abrir_modal(app, fr, "Exportar Suministros")
capturar_paso(app, "modal_exportar", paso_excel=5)
'''

# CP087 re-escrito 02/12/2026 con el dato de la matriz (1933575, estado Asignado) y criterio validado con QA:
# sin ningun estado tildado basta con que 'Exportar' muestre un mensaje de validacion y no genere archivo (no hace
# falta que el boton quede deshabilitado); 'ofrecer abrir el archivo' no aplica en la version web.
CUERPOS["CP087"] = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_leida", paso_excel=3)
abrir_modal(app, fr, "Exportar Suministros")
app.wait_for_timeout(2000)
capturar_paso(app, "modal_exportar", paso_excel=4)
est = estados_exportacion(fr)
print("  estados al abrir:", est)
descargas = []
app.on("download", lambda d: descargas.append(d.suggested_filename))
cajas = fr.locator(".modal input[type=checkbox]")
for i in range(cajas.count()):
    if cajas.nth(i).is_checked():
        cajas.nth(i).uncheck()
        app.wait_for_timeout(500)
capturar_paso(app, "todos_destildados", paso_excel=5)
boton = boton_modal(fr, "Exportar")
if boton.is_disabled():
    aviso = ""
    print("  sin estados: 'Exportar' deshabilitado")
else:
    boton.click()
    app.wait_for_timeout(3000)
    aviso = mensaje(fr)
    capturar_paso(app, "exportar_sin_estados", paso_excel=6)
    print("  sin estados: mensaje", repr(aviso))
    aceptar(app, fr)
verificar((boton.is_disabled() or bool(aviso)) and not descargas, f"Sin estados tildados no se exporta: deshabilitado o mensaje de validacion, sin archivo ({aviso!r}, archivos {descargas})")
total_a = int(est[0]["total"] or 0)
destino = EVIDENCIA / f"{CASO}_asignados.xlsx"
nombre = exportar_programacion(app, fr, [0], destino)
app.wait_for_timeout(2000)
capturar_paso(app, "exportado", paso_excel=8)
assert nombre, "No se genero el archivo"
cab, datos = tabla_xlsx(destino, "Suministro", "Suministros")
print(f"  archivo {nombre!r}: {len(cab)} columnas, {len(datos)} filas | estados en el archivo: {sorted({d.get('Estado') for d in datos})}")
verificar(len(datos) == total_a and all(str(d.get("Estado", "")).upper().startswith("ASIGNADO") for d in datos), f"El archivo trae los suministros del estado Asignado ({len(datos)} de {total_a})")
verificar(len(cab) == 64, f"La hoja tiene 64 columnas ({len(cab)})")
col_sec = next((c for c in cab if str(c).strip().lower().startswith("sec")), None)
claves = [(int(d["Suministro"]), int(d[col_sec]) if col_sec and str(d.get(col_sec, "")).strip().isdigit() else 0) for d in datos]
verificar(claves == sorted(claves), f"Ordenado por suministro y secuencia (columna de secuencia: {col_sec!r})")
cerrar_modal(app, fr)
cerrar_verificaciones()
'''

CUERPOS["CP089"] = ABRIR_EXPORT + '''
est = estados_exportacion(fr)
print("  estados:", est)
for e in est:
    if e["total"] == "0":
        verificar(e["deshabilitado"] and not e["marcado"], f"Estado {e['estado']} sin registros: total 0, deshabilitado y sin marcar")
verificar(any(e["total"] == "0" for e in est) and any(e["total"] != "0" for e in est), "La solicitud tiene estados con y sin registros")
sin_registros = [i for i, e in enumerate(est) if e["total"] == "0"]
fr.locator(".modal input[type=checkbox]").nth(sin_registros[0]).click(force=True)
app.wait_for_timeout(800)
verificar(not estados_exportacion(fr)[sin_registros[0]]["marcado"] and boton_modal(fr, "Exportar").is_disabled(), "No se puede incluir en la exportacion")
capturar_paso(app, "estado_sin_registros", paso_excel=6)
cerrar_verificaciones()
'''

CUERPOS["CP090"] = ABRIR_EXPORT + '''
destino = EVIDENCIA / f"{CASO}_ejecutados.xlsx"
nombre = exportar_programacion(app, fr, [2], destino)
capturar_paso(app, "exportado", paso_excel=6)
assert nombre, "No se genero el archivo"
cab, datos = tabla_xlsx(destino, "Suministro", "Suministros")
verificar(len(datos) > 0 and all(d["Estado"] == "EJECUTADO" for d in datos), f"El archivo incluye los suministros ejecutados con sus datos ({len(datos)})")
con_cant = {c: sum(1 for d in datos if str(d[c]).strip() not in ("", "0", "None")) for c in cab if c.startswith("Cantidad FTE")}
print("  filas con valor en las columnas de cantidad:", con_cant)
verificar(not any(con_cant.values()), f"Las columnas de cantidad aparecen sin valor ({con_cant})")
cerrar_verificaciones()
'''

CUERPOS["CP091"] = ABRIR_EXPORT + '''
destino = EVIDENCIA / f"{CASO}_ejecutados.xlsx"
nombre = exportar_programacion(app, fr, [2], destino)
capturar_paso(app, "exportado", paso_excel=6)
assert nombre, "No se genero el archivo"
cab, datos = tabla_xlsx(destino, "Suministro", "Suministros")
cols = [c for c in cab if c.startswith("Actividad") and ("Prog" in c or "Real" in c)]
verificar(len(cols) == 8, f"Trae las cuatro actividades programadas y las cuatro reales ({cols})")
fila = next(d for d in datos if str(d["Actividad 1 Real."]).strip() not in ("", "None"))
print("  ejemplo:", {c: fila[c] for c in cols})
verificar(all(re.match(r"^\\d{3}=.+", str(d[c])) for d in datos for c in cols if str(d[c]).strip() not in ("", "None")),
          f"Cada actividad como codigo=descripcion (ejemplo: {fila['Actividad 1 Real.']!r})")
cerrar_verificaciones()
'''

CUERPOS["CP092"] = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
leer_solicitud(app, fr, SOL_SIN_ESTADOS)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_sin_asignados_ni_ejecutados", paso_excel=4)
descargas = []
app.on("download", lambda d: descargas.append(d.suggested_filename))
abrir_modal(app, fr, "Exportar Suministros")
capturar_paso(app, "modal_sin_datos", paso_excel=5)
est = estados_exportacion(fr)
print("  estados:", est)
habilitado = not boton_modal(fr, "Exportar").is_disabled()
if habilitado:
    boton_modal(fr, "Exportar").click()
    esperar_loader(app, fr)
aviso = mensaje(fr)
capturar_paso(app, "exportar_sin_datos", paso_excel=6)
print(f"  Exportar habilitado={habilitado} | mensaje={aviso!r} | archivos={descargas}")
# Criterio validado con QA 02/12/2026: sin datos basta con que no se pueda exportar. Con todos los estados en 0 la
# pantalla los deshabilita y deja 'Exportar' deshabilitado (RN-203/RN-205), por eso el mensaje de RN-213 no se alcanza.
# El mensaje solo se exige si el boton llega a estar habilitado.
if habilitado:
    verificar("No existe data para exportar" in aviso, f"Mensaje 'No existe data para exportar.' (se vio {aviso!r})")
else:
    verificar(all(e["total"] in ("0", None) and e["deshabilitado"] and not e["marcado"] for e in est), f"Sin datos: los estados en 0 quedan deshabilitados y sin marcar ({est})")
    verificar(True, "Sin datos: 'Exportar' queda deshabilitado (no se puede exportar; RN-203/RN-205)")
verificar(not descargas, "No se entrega ningun archivo")
cerrar_verificaciones()
'''

CUERPOS["CP093"] = ABRIR_EXPORT + '''
destino = EVIDENCIA / f"{CASO}_ejecutados.xlsx"
nombre = exportar_programacion(app, fr, [2], destino)
capturar_paso(app, "exportado", paso_excel=6)
assert nombre, "No se genero el archivo"
protegida, desbloqueadas = hoja_protegida(destino, "Suministros")
protegida_opc, _ = hoja_protegida(destino, "Opciones")
print(f"  hoja Suministros protegida={protegida}, estilos con celdas desbloqueadas={desbloqueadas}; hoja Opciones protegida={protegida_opc}")
verificar(nombre.lower().endswith(".xlsx") and EVIDENCIA.joinpath(f"{CASO}_ejecutados.xlsx").stat().st_size > 0, f"Se genera el archivo de Excel exportado ({nombre})")
observar(f"La hoja 'Suministros' del archivo NO esta protegida (protegida={protegida}) y no deja columnas de programacion desbloqueadas ({desbloqueadas} estilos); solo la hoja 'Opciones' esta protegida ({protegida_opc}). Hallazgo H027 NO APLICA segun desarrollo (17/12/2026): error preexistente, el Excel nunca esta protegido.")
cerrar_verificaciones()
'''

CUERPOS["CP094"] = ABRIR_EXPORT + '''
destino = EVIDENCIA / f"{CASO}_ejecutados.xlsx"
import datetime as _d
t0 = _d.datetime.now()
nombre = exportar_programacion(app, fr, [2], destino)
capturar_paso(app, "exportado", paso_excel=6)
assert nombre, "No se genero el archivo"
cerrar_modal(app, fr)
api.clear()
abrir_modal(app, fr, "Cargar Mant. de Excel")
capturar_paso(app, "modal_carga_mantenimientos", paso_excel=7)
botones = [t.strip() for t in fr.locator(".modal button:visible").all_inner_texts()]
r = llamadas(api, "ObtenerUltimoArchivo")
print("  botones del modal:", botones, "| llamadas ObtenerUltimoArchivo:", len(r), "| exportado ahora:", nombre)
verificar(nombre.lower().endswith(".xlsx"), f"Se exporta el archivo de Excel ({nombre})")
observar(f"El modal 'Cargar Mant. de Excel' no propone el ultimo archivo generado (botones: {botones}; llamadas ObtenerUltimoArchivo: {len(r)}) y el sistema no ofrece abrir el archivo exportado. Hallazgo H028: caso desestimado segun desarrollo (17/12/2026), la funcionalidad no existe en el sistema legado.")
cerrar_verificaciones()
'''

# =================================================================================================== RF-06
ABRIR_CARGA_MANT = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_leida", paso_excel=2)
abrir_modal(app, fr, "Cargar Mant. de Excel")
capturar_paso(app, "modal_carga_mantenimientos", paso_excel=3)
'''

CUERPOS["CP066"] = ABRIR_CARGA_MANT + '''
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
nombre = descargar(app, lambda: fr.get_by_role("button", name="Generar Plantilla", exact=True).click(), destino, 120)
capturar_paso(app, "plantilla_generada", paso_excel=4)
assert nombre, "No se descargo la plantilla"
cab, datos = tabla_xlsx(destino, "Item")
print(f"  {nombre!r}: {len(cab)} cabeceras: {cab}")
verificar(len(cab) == 55, f"La plantilla trae 55 cabeceras ({len(cab)})")
esperado = ["Item", "Solicitud", "Fecha Asignación", "Actualizar a", "Alimentador", "Sed", "Suministro", "Medidor Sel", "Marca Sel", "Fase Sel"]
verificar(cab[:10] == esperado, f"Las cabeceras siguen el orden del documento (primeras: {cab[:10]})")
verificar(not datos, "No hay filas de datos ni columnas de mas")
opc = leer_xlsx(destino, "Opciones")
print("  hoja Opciones:", opc)
verificar(len(opc) >= 2 and len(opc[0]) >= 2, f"La hoja de opciones trae las listas de valores permitidos ({opc[0]})")
observar("La hoja Opciones solo trae las listas de Actualizar a y Condicion Mant.; las demas columnas (area, tipo de orden, actividades, contratista, medidor/marca/fase) no tienen lista.")
cerrar_verificaciones()
'''

_VALIDAR_MANT = '''
import datetime as _dt
hoy = _dt.date.today().strftime("%d/%m/%Y")
base = {"Item": "1", "Solicitud": SOL_CORRECTIVA, "Actualizar a": "E (Ejecutado)", "Suministro": "1816799", "Fecha Ejecución": hoy,
        "Area Solicitante": "M=MEDIDORES", "Tipo Orden": "OP=OP", "Fecha Recepción": "04/12/2019", "Contratista": "20206018411",
        "Actividad 1": "073=Retemplar, fijar DMS, entubar acometida", "Cant FTE 1": "1", "Ejecutado Por": "QA PR000349-SP19"}
filas = __FILAS__
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
descargar(app, lambda: fr.get_by_role("button", name="Generar Plantilla", exact=True).click(), destino, 120)
archivo = EVIDENCIA / f"{CASO}_archivo.xlsx"
llenar_plantilla(destino, archivo, filas)
fr.locator(".modal input[type=file]").nth(1).set_input_files(str(archivo))
app.wait_for_timeout(1500)
api.clear()
boton_modal(fr, "Validar").click()
esperar_loader(app, fr, 120)
aviso = mensaje(fr)
capturar_paso(app, "resultado_validacion", paso_excel=4)
r = llamadas(api, "ValidarArchivoMantenimientos")
print(f"  Validar: HTTP {r[-1].status if r else None} | {aviso!r} | {r[-1].text()[:200] if r else ''}")
__VERIFICAR__
aceptar(app, fr)
cerrar_verificaciones()
'''

_VER_OK = '''verificar(bool(r) and r[-1].status == 200 and "inconsistente" not in aviso.lower(), f"La validacion recorre el archivo sin errores e informa los suministros validos (HTTP {r[-1].status if r else None}: {aviso!r})")'''
_VER_MAL = '''verificar("El Archivo Excel tiene información inconsistente. Revise Log." in aviso, f"Mensaje de informacion inconsistente (se vio {aviso!r})")
verificar(not boton_modal(fr, "Log").is_disabled(), "El boton de registro se habilita")'''

CUERPOS["CP056"] = ABRIR_CARGA_MANT + _VALIDAR_MANT.replace("__FILAS__", "[base]").replace("__VERIFICAR__", _VER_OK)
CUERPOS["CP057"] = ABRIR_CARGA_MANT + _VALIDAR_MANT.replace("__FILAS__", '[dict(base, Suministro="9999999"), dict(base, Item="2", **{"Fecha Ejecución": "31/12/2099"}), dict(base, Item="3", Solicitud="123")]').replace("__VERIFICAR__", _VER_MAL)

CUERPOS["CP059"] = ABRIR_CARGA_MANT + '''
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
descargar(app, lambda: fr.get_by_role("button", name="Generar Plantilla", exact=True).click(), destino, 120)
archivo = EVIDENCIA / f"{CASO}_archivo.xlsx"
llenar_plantilla(destino, archivo, [{"Item": "1", "Solicitud": SOL_CORRECTIVA, "Actualizar a": "E (Ejecutado)", "Suministro": "1816799",
 "Area Solicitante": "M=MEDIDORES", "Tipo Orden": "OP=OP", "Fecha Recepción": "04/12/2019", "Contratista": "20206018411",
                                      "Fecha Ejecución": date.today().strftime("%d/%m/%Y"), "Actividad 1": "073=Retemplar, fijar DMS, entubar acometida", "Cant FTE 1": "1"}])
fr.locator(".modal input[type=file]").nth(1).set_input_files(str(archivo))
app.wait_for_timeout(1500)
enviadas, soltar = interceptar_grabado(page)
nombre_antes = fr.locator(".modal input[type=text]").nth(1).input_value()
boton_modal(fr, "Cargar").click()
esperar_loader(app, fr)
capturar_paso(app, "confirmar_carga", paso_excel=4)
textos = fr.locator(".modal").all_inner_texts()
print("  confirmacion:", [" ".join(t.split())[-200:] for t in textos][-1:])
cancelar = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\\s*Cancelar\\s*$"))
verificar(cancelar.count() > 0, "Se pide confirmar la carga y se ofrece Cancelar")
if cancelar.count():
    cancelar.first.click()
    app.wait_for_timeout(1500)
capturar_paso(app, "carga_cancelada", paso_excel=5)
verificar(not enviadas, f"Al cancelar no se envia ninguna carga ({enviadas})")
verificar(fr.locator(".modal input[type=text]").nth(1).input_value() == nombre_antes and nombre_antes != "", "La pantalla queda en su estado anterior, con el archivo indicado")
soltar()
cerrar_verificaciones()
'''

# =================================================================================================== RF-07
ABRIR_CARGA_SUM = '''app, fr, api = abrir_pantalla(page, SUM_CORRECTIVO)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_leida", paso_excel=2)
abrir_modal(app, fr, "Cargar Sum. de Excel")
capturar_paso(app, "modal_carga_suministros", paso_excel=3)
'''

CUERPOS["CP074"] = ABRIR_CARGA_SUM + '''
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
nombre = descargar(app, lambda: boton_modal(fr, "Generar Plantilla").click(), destino, 120)
capturar_paso(app, "plantilla_generada", paso_excel=4)
assert nombre, "No se descargo la plantilla"
cab, datos = tabla_xlsx(destino, "Suministro")
print(f"  {nombre!r}: {cab}")
verificar(cab[:4] == ["Suministro", "Area Solicitante", "Tipo Orden", "Fecha Recepción"] and len(cab) == 18, f"La plantilla trae las columnas del suministro ({len(cab)})")
opc = leer_xlsx(destino, "Opciones")
listas = [c for c in opc[0].values() if c]
print("  hoja Opciones:", listas)
verificar(len(listas) == 5, f"La hoja de opciones trae las cinco listas ({listas})")
import zipfile
with zipfile.ZipFile(destino) as z:
    hoja = z.read("xl/worksheets/sheet1.xml").decode("utf-8-sig")
desplegables = len(re.findall(r"dataValidation[ >]", hoja))
print("  validaciones de lista en la hoja Carga:", desplegables)
verificar(desplegables >= 4, f"Las columnas que necesitan lista quedan con lista desplegable ({desplegables})")
cerrar_verificaciones()
'''

_SUM_ARCHIVOS = {
 "CP068": ('[{"Suministro": "150012"}, {"Suministro": "150009"}]', "dos suministros validos"),
 "CP070": ('[{"Suministro": "150016"}, {"Suministro": "150029"}, {"Suministro": "9999999"}, {"Suministro": "2293868"}]', "dos validos, uno inexistente y uno sin calificacion"),
 "CP071": ('[{"Suministro": "1816799"}]', "suministro ya agregado a la solicitud"),
 "CP072": ('[{"Suministro": "150018"}]', "carga sin validar"),
 "CP073": ('[{"Suministro": "150025", "Actividad 2": "079=Limpieza de Caja y Ajuste de Conexiones"}, {"Suministro": "150026"}]', "una fila con actividades y otra sin ellas"),
}
for _cp, (_filas, _desc) in _SUM_ARCHIVOS.items():
    _validar = _cp != "CP072"
    CUERPOS[_cp] = (ABRIR_CARGA_SUM + ('''
api.clear()
boton_modal(fr, "Validar").click()
esperar_loader(app, fr)
aviso = mensaje(fr)
capturar_paso(app, "validar_sin_archivo", paso_excel=4)
verificar("Falta ingresar Archivo." in aviso, f"Validar sin archivo: 'Falta ingresar Archivo.' (se vio {aviso!r})")
verificar(not llamadas(api, "carga-suministros"), "No se ejecuta ninguna operacion")
aceptar(app, fr)
boton_modal(fr, "Cargar").click()
esperar_loader(app, fr)
aviso = mensaje(fr)
verificar("Falta ingresar Archivo." in aviso, f"Cargar sin archivo: 'Falta ingresar Archivo.' (se vio {aviso!r})")
verificar(not llamadas(api, "carga-suministros"), "Cargar sin archivo no abre ninguna transaccion")
aceptar(app, fr)
''' if _cp == "CP068" else '') + f'''
destino = EVIDENCIA / f"{{CASO}}_plantilla.xlsx"
descargar(app, lambda: boton_modal(fr, "Generar Plantilla").click(), destino, 120)
archivo = EVIDENCIA / f"{{CASO}}_archivo.xlsx"
filas = [dict({{"Area Solicitante": "M=MEDIDORES", "Tipo Orden": "IP=IP", "Fecha Recepción": date.today().strftime("%d/%m/%Y"),
               "Actividad 1": "073=Retemplar, fijar DMS, entubar acometida", "Contratista": "20206018411=TECSUR  S.A.",
               "Observación": "QA PR000349-SP19 prueba automatizada"}}, **f) for f in {_filas}]
llenar_plantilla(destino, archivo, filas)
fr.locator(".modal input[type=file]").first.set_input_files(str(archivo))
app.wait_for_timeout(1500)
api.clear()
''' + ('''boton_modal(fr, "Validar").click()
esperar_loader(app, fr, 120)
aviso = mensaje(fr)
capturar_paso(app, "resultado_validacion", paso_excel=5)
r = llamadas(api, "ValidarArchivoSuministros")
print(f"  Validar (__DESC__): HTTP {r[-1].status if r else None} | {aviso!r}")
verificar(bool(r) and r[-1].status == 200, f"La validacion del archivo (__DESC__) responde bien (HTTP {r[-1].status if r else None}: {aviso!r})")
aceptar(app, fr)
''' if _validar else '') + '''boton_modal(fr, "Cargar").click()
esperar_loader(app, fr)
confirmar = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\\s*Cargar\\s*$"))
for i in range(confirmar.count()):
    if "Cancelar" in confirmar.nth(i).evaluate("b => b.parentElement.innerText"):
        confirmar.nth(i).click()
        break
esperar_loader(app, fr)
aviso = mensaje(fr)
capturar_paso(app, "resultado_carga", paso_excel=6)
r = llamadas(api, "RegistrarCargaSuministros")
print(f"  Cargar: HTTP {r[-1].status if r else None} | {aviso!r} | {r[-1].text()[:220] if r else ''}")
verificar(bool(r) and r[-1].status == 200 and "satisfactoriamente" in aviso, f"La carga se realiza (HTTP {r[-1].status if r else None}: {aviso!r})")
aceptar(app, fr)
cerrar_verificaciones()
''').replace('__DESC__', _desc)


# =================================================================================================== sin escritura (22/12/2026, IT2)
CUERPOS["CP067"] = CUERPOS["CP074"]  # misma verificacion: la plantilla de suministros trae 18 columnas y la hoja Opciones con 5 listas

CUERPOS["CP075"] = ABRIR_CARGA_SUM + '''
mismo = [fr.locator(".modal #archivo").input_value()]
print("  campos de texto en la misma solicitud:", mismo)
capturar_paso(app, "misma_solicitud_archivo_propuesto", paso_excel=3)
verificar(any(v.strip() for v in mismo), f"En la misma solicitud ({SOL_CORRECTIVA}) el sistema propone el ultimo archivo usado ({mismo})")
cerrar_modal(app, fr)
leer_solicitud(app, fr, "3910217")
mensajes_pendientes(app, fr)
abrir_modal(app, fr, "Cargar Sum. de Excel")
otra = [fr.locator(".modal #archivo").input_value()]
print("  campos de texto en otra solicitud (3910217):", otra)
capturar_paso(app, "otra_solicitud_campo_vacio", paso_excel=4)
verificar(not any(v.strip() for v in otra), f"En la otra solicitud el campo aparece vacio ({otra})")
cerrar_verificaciones()
'''

CUERPOS["CP077"] = ABRIR_CARGA_SUM + '''
inicial = {n: (not boton_modal(fr, n).is_disabled()) for n in ("Validar", "Log", "Cargar", "Generar Plantilla")}
print("  estado inicial de los botones:", inicial)
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
descargar(app, lambda: boton_modal(fr, "Generar Plantilla").click(), destino, 120)
archivo = EVIDENCIA / f"{CASO}_archivo.xlsx"
llenar_plantilla(destino, archivo, [{"Suministro": "150018", "Area Solicitante": "M=MEDIDORES", "Tipo Orden": "IP=IP", "Fecha Recepción": date.today().strftime("%d/%m/%Y"),
    "Actividad 1": "073=Retemplar, fijar DMS, entubar acometida", "Contratista": "20206018411=TECSUR  S.A.", "Observación": "QA PR000349-SP19-IT2 sin carga"}])
fr.locator(".modal input[type=file]").first.set_input_files(str(archivo))
app.wait_for_timeout(1500)
boton_modal(fr, "Validar").click()
esperar_loader(app, fr, 120)
capturar_paso(app, "validacion_con_cuadro_confirmar_carga", paso_excel=3)
# Tras validar sin errores la pantalla abre 'Confirmar carga' (Cargar / Cancelar): hay que cerrarlo con Cancelar (no se carga nada) antes de Limpiar
cancelar = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\\s*Cancelar\\s*$"))
for i in range(cancelar.count()):
    if "Confirmar carga" in cancelar.nth(i).evaluate("b => b.closest('.modal').innerText"):
        cancelar.nth(i).click()
        break
app.wait_for_timeout(1500)
antes = {n: (not boton_modal(fr, n).is_disabled()) for n in ("Validar", "Log", "Cargar", "Generar Plantilla")}
nombre_antes = [fr.locator(".modal #archivo").input_value()]
print("  botones antes de Limpiar:", antes, "| archivo:", nombre_antes)
capturar_paso(app, "proceso_terminado_carga_cancelada", paso_excel=4)
fr.locator(".modal:visible button").filter(has_text=re.compile(r"^\\s*Limpiar\\s*$")).first.click()
app.wait_for_timeout(2000)
capturar_paso(app, "tras_limpiar", paso_excel=5)
despues = {n: (not boton_modal(fr, n).is_disabled()) for n in ("Validar", "Log", "Cargar", "Generar Plantilla")}
nombre_despues = [fr.locator(".modal #archivo").input_value()]
progreso = fr.locator(".modal").first.inner_text()
print("  tras Limpiar:", despues, "| archivo:", nombre_despues)
verificar(any(v.strip() for v in nombre_antes), f"Antes de Limpiar hay un archivo indicado ({nombre_antes})")
verificar(despues == inicial, f"Los botones vuelven a su estado inicial (inicial={inicial}, tras Limpiar={despues})")
verificar(not any(v.strip() for v in nombre_despues), f"El archivo indicado se limpia ({nombre_despues})")
verificar(despues.get("Generar Plantilla"), "Se puede iniciar un proceso nuevo (Generar Plantilla habilitado)")
observar("Version 23/12/2026: tras Validar la pantalla abre 'Confirmar carga' (Cargar/Cancelar) que tapa Limpiar; se cierra con Cancelar (no se carga nada). La matriz pide una carga completa antes de Limpiar; aqui se valida y se cancela la carga para no escribir datos reales (confirmado en sesion visible 23/12/2026 que el resultado de Limpiar es el mismo).")
cerrar_verificaciones()
'''


# CP071: lo esperado es que el suministro NO se duplique y la fila quede como invalida con su causa (la carga con filas invalidas puede ser rechazada)
_old = '''verificar(bool(r) and r[-1].status == 200 and "satisfactoriamente" in aviso, f"La carga se realiza (HTTP {r[-1].status if r else None}: {aviso!r})")'''
_new = '''verificar(not (bool(r) and r[-1].status == 200 and "satisfactoriamente" in aviso), f"La fila con el suministro ya agregado no se incorpora (HTTP {r[-1].status if r else None}: {aviso!r})")
aceptar(app, fr)
registro = boton_modal(fr, "Log")
verificar(not registro.is_disabled(), "El boton de registro se habilita para ver la causa de la fila invalida")
cerrar_modal(app, fr)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
filas_1816799 = fr.locator("tbody tr:visible").filter(has_text="1816799").count()
verificar(filas_1816799 == 1, f"El suministro no se duplica en la solicitud ({filas_1816799} fila(s) con 1816799)")'''
assert _old in CUERPOS["CP071"]
CUERPOS["CP071"] = CUERPOS["CP071"].replace(_old, _new)

# =================================================================================================== Cargar mantenimientos (escrituras autorizadas 22/12/2026)
# CP058: ejecutar 1816799; CP062: devolver 1844032; CP064: ejecutar 1873954 con actividades 1 y 3. Los tres estaban Asignados (respaldo _bk_mant_cp058_062_064.json).
_CARGA_MANT = ABRIR_CARGA_MANT + '''
import datetime as _dt
hoy = _dt.date.today().strftime("%d/%m/%Y")
def fila(sum_, **kw):
    b = {"Item": "1", "Solicitud": SOL_CORRECTIVA, "Actualizar a": "E (Ejecutado)", "Suministro": sum_, "Fecha Ejecución": hoy,
         "Actividad 1": "073=Retemplar, fijar DMS, entubar acometida", "Cant FTE 1": "1", "Ejecutado Por": "QA PR000349-SP19",
         "Area Solicitante": "M=MEDIDORES", "Tipo Orden": "OP=OP", "Fecha Recepción": "04/12/2019", "Contratista": "20206018411"}
    b.update(kw)
    return b
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
descargar(app, lambda: fr.get_by_role("button", name="Generar Plantilla", exact=True).click(), destino, 120)
archivo = EVIDENCIA / f"{CASO}_archivo.xlsx"
llenar_plantilla(destino, archivo, __FILAS__)
fr.locator(".modal input[type=file]").nth(1).set_input_files(str(archivo))
app.wait_for_timeout(1500)
api.clear()
boton_modal(fr, "Validar").click()
esperar_loader(app, fr, 120)
aviso = mensaje(fr)
rv = llamadas(api, "ValidarArchivoMantenimientos")
print(f"  Validar: HTTP {rv[-1].status if rv else None} | {aviso!r} | {rv[-1].text()[:200] if rv else ''}")
capturar_paso(app, "validacion", paso_excel=4)
verificar(bool(rv) and rv[-1].status == 200 and "inconsistente" not in aviso.lower(), f"La validacion del archivo no encuentra errores ({aviso!r})")
aceptar(app, fr)
api.clear()
boton_modal(fr, "Cargar").click()
esperar_loader(app, fr)
confirmar = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\\s*Cargar\\s*$"))
for i in range(confirmar.count()):
    if "Cancelar" in confirmar.nth(i).evaluate("b => b.parentElement.innerText"):
        confirmar.nth(i).click()
        break
esperar_loader(app, fr, 200)
aviso = mensaje(fr)
capturar_paso(app, "resultado_carga", paso_excel=5)
rc = [x for x in api if "carga-mantenimientos" in x.url and "Validar" not in x.url] if isinstance(api, list) else []
rc = rc or llamadas(api, "carga-mantenimientos")
print("  llamadas:", [(x.status, x.url.split("/")[-1]) for x in rc], "| mensaje:", repr(aviso), "|", rc[-1].text()[:250] if rc else "")
print("  CAMBIO REAL: carga de mantenimientos de __SUMS__ en la solicitud", SOL_CORRECTIVA, "(autorizado 22/12/2026).")
verificar(bool(rc) and rc[-1].status == 200 and "satisfactoriamente" in aviso, f"La carga se procesa (HTTP {rc[-1].status if rc else None}: {aviso!r})")
aceptar(app, fr)
cerrar_modal(app, fr)
leer_solicitud(app, fr, SOL_CORRECTIVA)
mensajes_pendientes(app, fr)
capturar_paso(app, "solicitud_releida", paso_excel=6)
__POST__
cerrar_verificaciones()
'''
_POST = '''
for s_, est_ in __ESTADOS__:
    texto_fila = ""
    for pg in range(1, 9):
        f_ = fr.locator("tbody tr:visible").filter(has_text=s_)
        if f_.count():
            texto_fila = f_.first.locator("td").nth(30).inner_text().strip()
            break
        sig = fr.locator("button:visible").filter(has_text=re.compile(rf"^\\s*{pg + 1}\\s*$"))
        if not sig.count():
            break
        sig.first.click(); app.wait_for_timeout(1500); esperar_loader(app, fr)
    print(f"  {s_}: estado en pantalla {texto_fila!r}")
    verificar(texto_fila.startswith(est_), f"{s_} queda en estado {est_} (pantalla: {texto_fila!r})")
'''
CUERPOS["CP058"] = _CARGA_MANT.replace("__FILAS__", '[fila("1816799")]').replace("__SUMS__", "1816799").replace("__POST__", _POST.replace("__ESTADOS__", '[("1816799", "E=")]'))
CUERPOS["CP062"] = _CARGA_MANT.replace("__FILAS__", '[fila("1844032", **{"Actualizar a": "D (Devuelto)", "Condición Mant.": "D (Devuelto)", "Tip. Mot. Desestimado": "1", "Mot. Desestimado": "QA PR000349-SP19", "Actividad 1": "", "Cant FTE 1": ""})]').replace("__SUMS__", "1844032").replace("__POST__", _POST.replace("__ESTADOS__", '[("1844032", "D=")]'))
CUERPOS["CP064"] = _CARGA_MANT.replace("__FILAS__", '[fila("1873954", **{"Actividad 3": "079=Limpieza de Caja y Ajuste de Conexiones", "Cant FTE 3": "1"})]').replace("__SUMS__", "1873954").replace("__POST__", _POST.replace("__ESTADOS__", '[("1873954", "E=")]'))

# CP060 / CP061 / CP063 (escrituras autorizadas 22/12/2026; respaldo _bk_mant_cp060_061_063.json)
CUERPOS["CP063"] = _CARGA_MANT.replace("__FILAS__", '[fila("1864164", **{"Condición Mant.": "F (No Requiere)", "Actividad 1": "", "Cant FTE 1": "", "Mot. Desestimado": "Ejecutado por otro contratista QA PR000349-SP19"})]').replace("__SUMS__", "1864164").replace("__POST__", _POST.replace("__ESTADOS__", '[("1864164", "E=")]'))
CUERPOS["CP061"] = _CARGA_MANT.replace("__FILAS__", '[fila("1878113")]').replace("__SUMS__", "1878113").replace("__POST__", _POST.replace("__ESTADOS__", '[("1878113", "E=")]'))
_i = _CARGA_MANT.index('api.clear()\nboton_modal(fr, "Validar")')
_j = _CARGA_MANT.index('aceptar(app, fr)\napi.clear()\nboton_modal(fr, "Cargar")')
_SIN_VALIDAR = _CARGA_MANT[:_i] + _CARGA_MANT[_j + len('aceptar(app, fr)\n'):]
CUERPOS["CP060"] = _SIN_VALIDAR.replace("__FILAS__", '[fila("1876999"), fila("1816799", Item="2")]').replace("__SUMS__", "1876999").replace(
    'aceptar(app, fr)\ncerrar_modal(app, fr)',
    'verificar("de 1 suministros" in aviso, f"Se informa la cantidad procesada: solo 1 (la fila del suministro ya cargado 1816799 se ignora) ({aviso!r})")\nobservar("Version 23/12/2026: la fila no procesable es un suministro ya cargado (1816799, ejecutado en CP058), que el modal indica que se ignora; la version del 22/12 usaba un suministro inexistente (error, rechazado por el servidor).")\naceptar(app, fr)\ncerrar_modal(app, fr)', 1
).replace("__POST__", _POST.replace("__ESTADOS__", '[("1876999", "E=")]'))

# CP065 (23/12/2026): suministro BT6 sin medidor Asignado en otra correctiva (solicitud 3940001, suministro 1421701; solo se VALIDA, no se carga)
_VER_BT6 = '''import json as _json
cuerpo = _json.loads(r[-1].text()) if r else {}
print("  respuesta de la validacion:", {k: cuerpo.get(k) for k in ("totalFilas", "totalValidas", "totalInvalidas", "totalInformativos")}, [(x.get("codigo"), x.get("mensaje")) for x in cuerpo.get("lineas", [])][:5])
verificar(bool(r) and r[-1].status == 200 and cuerpo.get("totalInvalidas") == 0, f"La fila BT6 sin medidor no se rechaza (HTTP {r[-1].status if r else None}, invalidas={cuerpo.get('totalInvalidas')}, validas={cuerpo.get('totalValidas')})")
verificar(cuerpo.get("totalInformativos", 0) >= 1 or any(x.get("codigo") != "ERROR" for x in cuerpo.get("lineas", [])), f"La condicion BT6 sin medidor se informa como mensaje (informativos={cuerpo.get('totalInformativos')}, aviso={aviso!r})")
observar("Solo se valida; no se carga (la carga cambiaria el suministro 1421701 de A a E). Dato sustituido: la solicitud 1933575 no tiene suministros BT6 sin medidor; se uso la correctiva 3940001 (CR 60132) con el suministro 1421701 (tarifa BT6, 0 medidores).")'''
CUERPOS["CP065"] = (ABRIR_CARGA_MANT.replace("SOL_CORRECTIVA", '"3940001"') + _VALIDAR_MANT.replace("SOL_CORRECTIVA", '"3940001"').replace('"Suministro": "1816799"', '"Suministro": "1421701"').replace('"OP=OP"', '"CO=CO"').replace("__FILAS__", '[dict(base, **{"Medidor Sel": "6970783", "Marca Sel": "HXG", "Fase Sel": "T"})]').replace("__VERIFICAR__", _VER_BT6 + '\nobservar("Variante 23/12/2026: el archivo informa Medidor Sel, Marca Sel y Fase Sel. La primera corrida del mismo dia, con esas columnas vacias, dio 1 valida, 0 con error y 0 avisos informativos.")'))

# CP072 (23/12/2026): sigue la matriz: validar un archivo, agregarle una fila a mano y cargar SIN revalidar. ESCRIBE en BD (autorizado 23/12/2026): 150018 y 150016 pasan a estado I en 1933575.
CUERPOS["CP072"] = ABRIR_CARGA_SUM + '''
destino = EVIDENCIA / f"{CASO}_plantilla.xlsx"
descargar(app, lambda: boton_modal(fr, "Generar Plantilla").click(), destino, 120)
def _fila(sum_):
    return {"Suministro": sum_, "Area Solicitante": "M=MEDIDORES", "Tipo Orden": "IP=IP", "Fecha Recepción": date.today().strftime("%d/%m/%Y"),
            "Actividad 1": "073=Retemplar, fijar DMS, entubar acometida", "Contratista": "20206018411=TECSUR  S.A.",
            "Observación": "QA PR000349-SP19-IT2 carga sin revalidar"}
archivo = EVIDENCIA / f"{CASO}_archivo.xlsx"
llenar_plantilla(destino, archivo, [_fila("150018")])
fr.locator(".modal input[type=file]").first.set_input_files(str(archivo))
app.wait_for_timeout(1500)
api.clear()
boton_modal(fr, "Validar").click()
esperar_loader(app, fr, 120)
aviso = mensaje(fr)
capturar_paso(app, "archivo_validado", paso_excel=2)
r = llamadas(api, "ValidarArchivoSuministros")
print(f"  Validar (1 fila: 150018): HTTP {r[-1].status if r else None} | {aviso!r} | {r[-1].text()[:200] if r else ''}")
verificar(bool(r) and r[-1].status == 200 and "inconsistente" not in aviso.lower(), f"El archivo original se valida sin errores (HTTP {r[-1].status if r else None}: {aviso!r})")
aceptar(app, fr)
archivo2 = EVIDENCIA / f"{CASO}_archivo_modificado.xlsx"
llenar_plantilla(destino, archivo2, [_fila("150018"), _fila("150016")])
fr.locator(".modal input[type=file]").first.set_input_files(str(archivo2))
app.wait_for_timeout(1500)
capturar_paso(app, "archivo_modificado_con_fila_agregada", paso_excel=3)
print("  CAMBIO REAL: carga de suministros 150018 y 150016 en la solicitud", SOL_CORRECTIVA, "(autorizado 23/12/2026).")
api.clear()
boton_modal(fr, "Cargar").click()
esperar_loader(app, fr)
confirmar = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\\s*Cargar\\s*$"))
for i in range(confirmar.count()):
    if "Cancelar" in confirmar.nth(i).evaluate("b => b.parentElement.innerText"):
        confirmar.nth(i).click()
        break
esperar_loader(app, fr)
aviso = mensaje(fr)
capturar_paso(app, "resultado_carga_sin_revalidar", paso_excel=4)
r = llamadas(api, "RegistrarCargaSuministros")
print(f"  Cargar sin revalidar: {[(x.status, x.url.split('/')[-1]) for x in r]} | {aviso!r} | {r[-1].text()[:260] if r else ''}")
verificar(bool(r) and r[-1].status == 200 and "satisfactoriamente" in aviso, f"La carga se realiza sin revalidar (HTTP {r[-1].status if r else None}: {aviso!r})")
verificar(not llamadas(api, "ValidarArchivoSuministros"), "No se vuelve a validar el archivo al cargar")
aceptar(app, fr)
cerrar_verificaciones()
'''
