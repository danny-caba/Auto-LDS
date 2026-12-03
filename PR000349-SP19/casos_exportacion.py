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
verificar(protegida, "La hoja de suministros esta protegida")
verificar(desbloqueadas > 0, f"Las columnas de programacion del contratista estan habilitadas ({desbloqueadas} estilos desbloqueados)")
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
boton_modal(fr, "Último archivo generado").click()
esperar_loader(app, fr)
capturar_paso(app, "ultimo_archivo", paso_excel=7)
r = llamadas(api, "ObtenerUltimoArchivo")
ultimo = r[-1].json() if r else {}
print("  ultimo archivo registrado:", ultimo, "| exportado ahora:", nombre)
verificar(ultimo.get("fechaGeneracion", "")[:10] == t0.date().isoformat(), f"El archivo queda registrado como ultimo usado (el servicio devuelve {ultimo.get('nombreArchivo')!r} del {ultimo.get('fechaGeneracion')})")
verificar("Programacion_" in str(ultimo.get("nombreArchivo")), "El ultimo archivo es el que se acaba de exportar")
observar("El sistema no ofrece abrir el archivo.")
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
base = {"Item": "1", "Solicitud": SOL_CORRECTIVA, "Actualizar a": "Ejecutado", "Suministro": "1816799", "Fecha Ejecución": hoy,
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
llenar_plantilla(destino, archivo, [{"Item": "1", "Solicitud": SOL_CORRECTIVA, "Actualizar a": "Ejecutado", "Suministro": "1816799",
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
 "CP068": ('[{"Suministro": "150003"}, {"Suministro": "150012"}]', "dos suministros validos"),
 "CP070": ('[{"Suministro": "150016"}, {"Suministro": "150029"}, {"Suministro": "9999999"}, {"Suministro": "2293868"}]', "dos validos, uno inexistente y uno sin calificacion"),
 "CP071": ('[{"Suministro": "1816799"}]', "suministro ya agregado a la solicitud"),
 "CP072": ('[{"Suministro": "150093"}]', "carga sin validar"),
 "CP073": ('[{"Suministro": "150098", "Actividad 2": "079=Limpieza de Caja y Ajuste de Conexiones"}, {"Suministro": "150099"}]', "una fila con actividades y otra sin ellas"),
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

