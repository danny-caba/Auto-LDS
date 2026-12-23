"""
Modulo: Suministros para Mantenimiento (MMXMC/MMXMP/MMXMRA/MMXMRH) - Web LDS
Proyecto donde se confirmo: PR000349-SP19 (RF-03 / RF-04). Exploracion en vivo 01/12/2026, DCABA_DW.
Se inyecta junto a mantenimiento_conexion_consultas.py (usa abrir_pantalla, esperar_loader, mensaje, aceptar, verificar).

Grilla: #nroSol + Enter, #casos, #estadoMant, #orden; 50 filas por pagina. Solicitud correctiva de la matriz: 1933575.
Alta ("Agregar"): modal con #suministro, #tipoMantCtx (NO viene preseleccionado), #area, #tipoOrden, #fecRecep (date; precarga
dd/mm/aaaa que el input no muestra), #act1..#act4, #contratista; botones Grabar/Salir. "Grabar" escribe SIN confirmacion.
Una vez cargado un cliente, el formulario no lo vuelve a consultar al cambiar el numero: abrir uno nuevo por suministro.
El 01/12 el alta (RegistrarSuministro) respondia 400 "Falta ingresar Suministro" y la carga Excel no pasaba de Validar (500).
CUIDADO: Eliminar / Asignar / Finalizar SAES actuan sobre datos reales de la solicitud.
"""
import re

SUM_CORRECTIVO = "Suministros Para Mantenimiento Correctivo"
SUM_PREVENTIVO = "Suministros Para Mantenimiento Preventivo"
SOL_CORRECTIVA = "1933575"
SOL_PREVENTIVA = "3935720"


def leer_solicitud(app, fr, solicitud, casos="TODOS"):
    fr.locator("#casos").select_option(label=casos)
    app.wait_for_timeout(800)
    fr.locator("#nroSol").fill(solicitud)
    fr.locator("#nroSol").press("Enter")
    esperar_loader(app, fr)


def estado_grilla(fr):
    return fr.evaluate("() => ({solicitud: document.querySelector('#nroSol').value, motivo: document.querySelector('#motivo').value,"
                       " estadoDeshabilitado: document.querySelector('#estadoMant').disabled, estadoIndice: document.querySelector('#estadoMant').selectedIndex,"
                       " filas: [...document.querySelectorAll('tbody tr')].filter(r => r.offsetParent && r.children.length > 10).length})")


def boton_texto(fr, nombre):
    """Los botones de esta pantalla llevan espacios no separables: buscar por texto, no por nombre exacto."""
    return fr.locator("button:visible").filter(has_text=re.compile(r"^\s*" + re.escape(nombre) + r"\s*$")).first


def mensajes_pendientes(app, fr):
    vistos = []
    for _ in range(4):
        if not mensaje(fr):
            break
        vistos.append(mensaje(fr))
        aceptar(app, fr)
    return vistos


def abrir_alta(app, fr):
    boton_texto(fr, "Agregar").click()
    esperar_loader(app, fr)
    mensajes_pendientes(app, fr)


def cerrar_alta(app, fr):
    mensajes_pendientes(app, fr)
    boton_texto(fr, "Salir").click()
    app.wait_for_timeout(1500)


def informar_suministro(app, fr, suministro, tipo="Correctivo"):
    """Escribe el suministro, elige el tipo y devuelve los avisos mostrados (ya aceptados)."""
    campo = fr.locator("#suministro")
    campo.fill(str(suministro))
    campo.press("Tab")
    esperar_loader(app, fr)
    vistos = mensajes_pendientes(app, fr)
    if tipo and fr.locator("#tipoMantCtx").count():  # IT2 (22/12/2026): el combo ya no existe, el tipo sale de la solicitud
        fr.locator("#tipoMantCtx").select_option(label=tipo)
        esperar_loader(app, fr)
        vistos += mensajes_pendientes(app, fr)
    return vistos


def elegir_actividad(app, fr, posicion, codigo):
    opcion = fr.locator(f"#act{posicion} option").filter(has_text=re.compile("^" + codigo + "="))
    if not opcion.count():
        return False
    fr.locator(f"#act{posicion}").select_option(value=opcion.first.get_attribute("value"))
    app.wait_for_timeout(500)
    return True


def completar_programacion(app, fr, actividades=("073",), fecha=None):
    fr.locator("#area").select_option(index=4)
    fr.locator("#tipoOrden").select_option(label="IP=IP")
    fr.locator("#contratista").select_option(label="20206018411=TECSUR  S.A.")
    fr.locator("#obsLds").fill("QA PR000349-SP19 prueba automatizada")
    fr.locator("#fecRecep").fill(fecha or date.today().isoformat())
    for i, codigo in enumerate(actividades, 1):
        elegir_actividad(app, fr, i, codigo)


def interceptar_grabado(page):
    """Descarta en el navegador cualquier peticion Registrar*/Modificar* (no llega al servidor) y la anota.
    Sirve para comprobar que la pantalla NO envia un grabado que debia bloquear, sin riesgo de escribir datos."""
    enviadas = []

    def _manejar(ruta):
        enviadas.append(ruta.request.url.split("/api/")[-1] + " " + (ruta.request.post_data or "")[:3000])
        ruta.abort()

    patron = re.compile(r"/api/.*/(Registrar|Modificar|Eliminar|Desautorizar|Actualizar)[A-Z][A-Za-z]*")
    page.context.route(patron, _manejar)
    return enviadas, lambda: page.context.unroute(patron)


def pulsar_grabar(app, fr):
    boton = boton_texto(fr, "Grabar")
    if boton.is_disabled():
        return "(Grabar deshabilitado)"
    boton.click()
    app.wait_for_timeout(3000)
    texto = mensaje(fr)
    aceptar(app, fr)
    return texto


def abrir_modal(app, fr, nombre_boton):
    boton_texto(fr, nombre_boton).click()
    esperar_loader(app, fr)


def cerrar_modal(app, fr):
    s = fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\s*Salir\s*$"))
    if s.count():
        s.last.click()
        app.wait_for_timeout(1000)


def boton_modal(fr, nombre):
    return fr.locator(".modal button:visible").filter(has_text=re.compile(r"^\s*" + re.escape(nombre) + r"\s*$")).first


def estados_exportacion(fr):
    """(total, deshabilitado, marcado) por estado A/R/E/D en el modal 'Exportar Suministros'."""
    texto = fr.locator(".modal").first.inner_text()
    numeros = re.findall(r"^\s*(\d+)\s*$", texto.split("TOTAL", 1)[-1].split("Los estados", 1)[0], flags=re.M)
    marcas = fr.evaluate("() => [...document.querySelectorAll('.modal input[type=checkbox]')].map(c => [c.disabled, c.checked])")
    return [{"estado": "ARED"[i], "total": numeros[i] if i < len(numeros) else None, "deshabilitado": m[0], "marcado": m[1]} for i, m in enumerate(marcas)]


def exportar_programacion(app, fr, indices, destino):
    """Marca los estados (indices 0..3) y exporta; devuelve el nombre del archivo descargado o None."""
    for i in indices:
        fr.locator(".modal input[type=checkbox]").nth(i).check()
        app.wait_for_timeout(500)
    return descargar(app, lambda: boton_modal(fr, "Exportar").click(), destino, 200)


def hoja_protegida(ruta, hoja):
    """(hoja_con_proteccion, celdas_desbloqueadas) leyendo el XML del .xlsx."""
    import zipfile
    import xml.etree.ElementTree as ET
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(ruta) as z:
        libro = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rid = next(h.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id") for h in libro.iter(ns + "sheet") if h.get("name") == hoja)
        destino = "xl/" + next(r.get("Target") for r in rels if r.get("Id") == rid).lstrip("/").replace("xl/", "")
        xml = z.read(destino).decode("utf-8-sig")
        estilos = z.read("xl/styles.xml").decode("utf-8-sig")
    return ("sheetProtection" in xml), len(re.findall(r'locked="0"', estilos))


SOL_EJECUTADOS = "3910217"
SOL_SIN_ESTADOS = "3244177"


def llenar_plantilla(plantilla, destino, filas):
    """Copia la plantilla oficial de carga (la que genera la propia pantalla) escribiendo `filas` (dicts {cabecera: valor})
    como celdas de texto en la hoja 'Carga'; el resto del archivo queda intacto (openpyxl lo reescribe y rompe las listas)."""
    import zipfile
    from xml.sax.saxutils import escape
    cabeceras = leer_xlsx(plantilla)[0]  # {letra: titulo}
    letra = {titulo: col for col, titulo in cabeceras.items()}
    xml = ""
    for n, fila in enumerate(filas, 2):
        celdas = "".join(f'<x:c r="{letra[k]}{n}" t="inlineStr"><x:is><x:t xml:space="preserve">{escape(str(v))}</x:t></x:is></x:c>'
                         for k, v in sorted(fila.items(), key=lambda kv: (len(letra[kv[0]]), letra[kv[0]])) if str(v) != "")
        xml += f'<x:row r="{n}">{celdas}</x:row>'
    with zipfile.ZipFile(plantilla) as z, zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as o:
        for it in z.infolist():
            datos = z.read(it.filename)
            if it.filename == "xl/worksheets/sheet1.xml":
                texto = datos.decode("utf-8-sig").replace("</x:sheetData>", xml + "</x:sheetData>")
                texto = re.sub(r'<x:dimension ref="A1:([A-Z]+)\d+"', lambda m: f'<x:dimension ref="A1:{m.group(1)}{len(filas) + 1}"', texto)
                datos = texto.encode("utf-8")
            o.writestr(it, datos)
    return destino


# ----------------------------------------------------------------------------------------------- RF-05 / RF-08
SOL_ORIGEN_TRANSFERENCIA = "3910217"   # unica solicitud correctiva con suministros TRANSFERIBLES (devueltos)
SOL_DESTINO_TRANSFERENCIA = "1933575"
SOL_PREVENTIVA_OTRO_TIPO = "3935720"


def marcar_suministro(app, fr, suministro):
    fila = fr.locator("tbody tr:visible").filter(has_text=str(suministro)).first
    fila.locator("input[type=checkbox]").check()
    app.wait_for_timeout(500)


def marcar_filas(app, fr, indices):
    """Marca las filas por posicion (0 = primera) y devuelve los numeros de suministro marcados."""
    marcados = []
    for i in indices:
        fila = fr.locator("tbody tr:visible").nth(i)
        marcados.append(fila.locator("td").nth(4).inner_text().strip())
        fila.locator("input[type=checkbox]").check()
        app.wait_for_timeout(300)
    return marcados


def abrir_ejecucion(app, fr, suministro):
    marcar_suministro(app, fr, suministro)
    boton_texto(fr, "Actualizar Mantenimiento").click()
    esperar_loader(app, fr)
    fr.locator("#fecEje").wait_for(timeout=20000)


def grabar_ejecucion(app, fr):
    """Pulsa Grabar y acepta, en orden, todos los avisos que aparezcan. Devuelve la lista de mensajes."""
    boton_texto(fr, "Grabar").click()
    app.wait_for_timeout(2500)
    esperar_loader(app, fr)
    vistos = []
    for _ in range(6):
        texto = mensaje(fr)
        if not texto:
            break
        vistos.append(texto)
        aceptar(app, fr)
        app.wait_for_timeout(1500)
        esperar_loader(app, fr)
    return vistos


def llenar_ejecucion(fr, supervisor="JHF", tecnico="QA SUB", fecha=None, actividades=(("001", "2"),)):
    fr.locator("#fecEje").fill(fecha or date.today().isoformat())
    fr.locator("#sup").fill(supervisor)
    fr.locator("#tecSub").fill(tecnico)
    for i, (codigo, cantidad) in enumerate(actividades, 1):
        fr.locator(f"#real{i}").fill(codigo)
        if cantidad is not None:
            fr.locator(f"#fte{i}").fill(cantidad)


def abrir_transferencia(app, fr, origen=SOL_ORIGEN_TRANSFERENCIA):
    """Lee `origen` con Casos = TRANSFERIBLES (hay que haber abierto la pantalla de Correctivo)."""
    leer_solicitud(app, fr, origen, casos="T=TRANSFERIBLES")
    mensajes_pendientes(app, fr)


def ventana_transferencia(fr):
    return fr.locator(".modal:has-text('Transferencia de Suministros')").first


def confirmar_transferencia_visible(fr):
    return fr.locator(".modal:has-text('Confirmar transferencia')").count() > 0


def pulsar_en_confirmacion(app, fr, boton):
    fr.locator(".modal:has-text('Confirmar transferencia') button").filter(has_text=re.compile(r"^\s*" + boton + r"\s*$")).first.click()
    app.wait_for_timeout(2000)
    esperar_loader(app, fr)


def aceptar_transferencia(app, fr):
    """Pulsa 'Aceptar' de la ventana de transferencia (valida; no escribe todavia) y devuelve el aviso mostrado."""
    ventana_transferencia(fr).locator("button").filter(has_text=re.compile(r"^\s*Aceptar\s*$")).first.click()
    app.wait_for_timeout(2500)
    esperar_loader(app, fr)
    return mensaje(fr)


def escribir_transferencia(fr, destino, observacion):
    v = ventana_transferencia(fr)
    v.locator("input[type=text]").first.fill(destino)
    v.locator("input[type=text]").first.press("Tab")
    v.locator("textarea[name=observacion]").fill(observacion)
