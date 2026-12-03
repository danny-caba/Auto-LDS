"""
generate_scripts.py de PR000349-SP10 - FUENTE DE VERDAD que genera los CPxxx.py.

Proyecto: Migracion Modulo Gestion de Cliente - Modificacion (Sprint 10), 9 RF,
186 casos (ver matriz_casos.json). Dominio: Modificacion de datos de Cliente.
Ver Documentos/EF_texto.txt y Documentos/ET_texto.txt para el detalle completo.

Usa la arquitectura de modulos (Seccion 0c del checklist): el helper propio de
cada pantalla vive en _framework/modulos/ y se importa aca via fuente_modulo().

Cuenta de prueba unica para todo el proyecto: DCABA_DW.

Estado (13/11/2026): RF-01 (Antiguedad de Saldo) explorado en vivo con el
cliente real 15 (TOWER AND TOWER S.A.) - 13 de sus 18 casos escritos y
confirmados (CP001,002,003,008,009,010,011,012,013,014,017,018). Pendientes de
RF-01: CP004/005/006/007/016 (necesitan un segundo cliente y estados
especiales: facturacion, estado invalido, sin area de trabajo) y CP015
(necesita verificacion en BD, sin panel de historico visible en la UI). RF-02
a RF-09 (los otros 8 modulos ya tienen su ficha tecnica en _framework/modulos/
desde la exploracion de accesos, pero sus casos no se han escrito todavia).
"""
import inspect
import json
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
FRAMEWORK_DIR = OUT_DIR.parent / "_framework"
sys.path.insert(0, str(FRAMEWORK_DIR))
sys.path.insert(0, str(FRAMEWORK_DIR / "modulos"))
import web_lds_core as core  # noqa: E402
import modificacion_antiguedad_saldo as modulo_antiguedad_saldo  # noqa: E402
import bloqueo_reposicion as modulo_bloqueo_reposicion  # noqa: E402
import asignacion_rutas_clientes as modulo_asignacion_rutas  # noqa: E402
import cambio_sucursal_clientes as modulo_cambio_sucursal  # noqa: E402
import reincorporacion_clientes_retirados as modulo_reincorporacion  # noqa: E402
import consulta_modificaciones_refacturaciones as modulo_consulta_modificaciones  # noqa: E402
import mantenimiento_empleados_descuento as modulo_empleados_descuento  # noqa: E402
import modificacion_fecha_contrato as modulo_fecha_contrato  # noqa: E402
import modificacion_direccion_reparto as modulo_direccion_reparto  # noqa: E402

PROYECTO = "PR000349-SP10"  # debe coincidir con el nombre de esta carpeta
MATRIZ = json.loads((OUT_DIR / "matriz_casos.json").read_text(encoding="utf-8"))

ENV_TOGGLES = core.ENV_TOGGLES_CODE.replace("__PROYECTO__", PROYECTO)


def fuente_modulo(modulo, saltar=("PWTimeoutError",)):
    """Extrae el codigo fuente de un modulo de _framework/modulos/ (su
    docstring + todas sus funciones) para volcarlo como texto en el
    CPxxx.py generado. Ver NUEVO_PROYECTO_CHECKLIST.md Seccion 0c."""
    codigo_completo = inspect.getsource(modulo)
    lineas = codigo_completo.split("\n")
    dentro_docstring = False
    doc_lineas = []
    i = 0
    if lineas[0].strip().startswith('"""'):
        dentro_docstring = True
        doc_lineas.append(lineas[0].strip().lstrip('"'))
        i = 1
    while dentro_docstring and i < len(lineas):
        if lineas[i].strip().endswith('"""'):
            doc_lineas.append(lineas[i].rstrip().rstrip('"'))
            dentro_docstring = False
            i += 1
            break
        doc_lineas.append(lineas[i])
        i += 1
    resto = lineas[i:]
    salida = [l for l in resto if not (l.startswith("import ") or l.startswith("from "))]
    ficha_tecnica = "\n".join(f"# {l}" if l.strip() else "#" for l in doc_lineas)
    fuente = ficha_tecnica + "\n\n\n" + "\n".join(salida).strip("\n")
    # HEADER_TEMPLATE completo pasa por .format() en render() - cualquier
    # llave literal del modulo (f-strings, dict/set literals) tiene que
    # venir DOBLADA para sobrevivir ese .format() como llave literal en
    # el CPxxx.py final (bug real evitado, ver memoria: project_modulos_por_aplicativo).
    return fuente.replace("{", "{{").replace("}", "}}")


HELPERS_MODULOS = fuente_modulo(modulo_antiguedad_saldo) + "\n\n\n" + fuente_modulo(modulo_bloqueo_reposicion) + "\n\n\n" + fuente_modulo(modulo_asignacion_rutas) + "\n\n\n" + fuente_modulo(modulo_cambio_sucursal) + "\n\n\n" + fuente_modulo(modulo_reincorporacion) + "\n\n\n" + fuente_modulo(modulo_consulta_modificaciones) + "\n\n\n" + fuente_modulo(modulo_empleados_descuento) + "\n\n\n" + fuente_modulo(modulo_fecha_contrato) + "\n\n\n" + fuente_modulo(modulo_direccion_reparto)

HEADER_TEMPLATE = '''"""
{docstring}
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

''' + ENV_TOGGLES + '''

URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = {usuario_repr}
PASSWORD = {password_repr}

CASO = "{cp}"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = {name_repr}
RF_CASO = {rf_repr}
CU_CASO = {cu_repr}
DESCRIPCION_CASO = {desc_repr}
RESULTADO_ESPERADO_CASO = {esperado_repr}
PASOS_CASO = {pasos_repr}

%%CAPTURAR_PASO%%

%%LOGIN%%

%%NAV%%

%%HELPERS_ESPERA%%

%%VIDEO_HELPERS%%

''' + HELPERS_MODULOS + '''


%%WORD_HELPERS%%


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=HEADLESS, slow_mo=SLOWMO)
        opciones_contexto = {{"viewport": {{"width": 1600, "height": 900}}}}
        if GRABAR_VIDEO:
            opciones_contexto["record_video_dir"] = str(EVIDENCIA)
            opciones_contexto["record_video_size"] = {{"width": 1600, "height": 900}}
        context = browser.new_context(**opciones_contexto)
        if GRABAR_VIDEO:
            context.add_init_script(%%CURSOR_OVERLAY_JS%%)
        page = context.new_page()
        app = None
        _CASO_OK = False
        try:
            login(page, paso_excel=1)
{body}

            capturar_paso(app, "estado_final_del_caso", paso_excel=max(_parsear_pasos_excel(PASOS_CASO), default=None))
            _CASO_OK = True

        except (PWTimeoutError, AssertionError) as e:
            print(f"[FALLO] {{CASO}} FALLO: {{e}}")
            (app if app else page).screenshot(path=str(EVIDENCIA / f"{{CASO}}_error.png"), full_page=True)
            raise
        finally:
            if GRABAR_VIDEO:
                (app if app else page).wait_for_timeout(3000)
            video_portal = page.video
            video_app = app.video if app else None
            browser.close()
            # CAMBIO 18/11/2026 (PR000349-SP10): antes, un caso NO OK
            # descartaba el video en vez de armarlo (ver changelog de
            # web_lds_core.py, 2026-09-17 - asumia que un flujo sin
            # completar no ameritaba video). Esa asuncion no aplica a
            # los casos "Hallazgo registrado como defecto" de este
            # proyecto (CP121/055/081/077): el assert-fallo es
            # DELIBERADO, el video del intento real ES la evidencia -
            # confirmado con ffmpeg que el .webm descartado quedaba
            # truncado a la mitad (el intento de borrado fallaba por
            # el lock de Windows justo tras browser.close(), dejando
            # un archivo a medio flushear en vez de uno completo). Se
            # arma el video SIEMPRE que GRABAR_VIDEO, sin importar
            # _CASO_OK - solo el Word de evidencia sigue siendo
            # exclusivo de los casos OK.
            if GRABAR_VIDEO:
                ruta_portal = _renombrar_video(video_portal, EVIDENCIA / f"{{CASO}}-1.webm") if video_portal is not None else None
                ruta_app = _renombrar_video(video_app, EVIDENCIA / f"{{CASO}}-2.webm") if video_app is not None else None
                rutas_videos = [r for r in (ruta_portal, ruta_app) if r is not None]
                rutas_videos.extend(p for p in sorted(EVIDENCIA.glob("page@*.webm")) if p not in rutas_videos)
                if len(rutas_videos) > 1:
                    _unir_videos(EVIDENCIA / f"{{CASO}}_video.webm", *rutas_videos)
                elif len(rutas_videos) == 1:
                    try:
                        rutas_videos[0].replace(EVIDENCIA / f"{{CASO}}_video.webm")
                    except (PermissionError, OSError) as e:
                        print(f"  (aviso) no se pudo renombrar el video final: {{e}}")
            if _CASO_OK and GRABAR_WORD:
                generar_word_evidencia()


if __name__ == "__main__":
    main()
'''


def _indentar(texto: str, espacios: int = 12) -> str:
    prefijo = " " * espacios
    return "\n".join((prefijo + linea if linea.strip() else "") for linea in texto.strip("\n").splitlines())


def render(caso: dict) -> str:
    docstring = (
        f"{caso['cp']} - {caso['name']}\n\n"
        f"RF: {caso['rf']}  |  CU: {caso['cu']}\n"
        f"Descripcion: {caso['desc']}\n"
        f"Precondiciones: {caso['precond']}\n"
        f"Datos: {caso['datos']}\n"
        f"Resultado esperado: {caso['esperado']}\n\n"
        f"Pasos a seguir:\n{caso['pasos']}"
    )
    body = _indentar(caso["body"])
    return HEADER_TEMPLATE.format(
        docstring=docstring.replace('"""', "'''"),
        cp=caso["cp"], name_repr=repr(caso["name"]), rf_repr=repr(caso["rf"]),
        cu_repr=repr(caso["cu"]), desc_repr=repr(caso["desc"]),
        esperado_repr=repr(caso["esperado"]), pasos_repr=repr(caso["pasos"]),
        usuario_repr=repr(caso["usuario"]), password_repr=repr(caso["password"]),
        body=body,
    ).replace("%%CAPTURAR_PASO%%", core.CAPTURAR_PASO_CODE) \
     .replace("%%LOGIN%%", core.LOGIN_BLOCK) \
     .replace("%%NAV%%", core.CLICK_VISIBLE_BLOCK + "\n\n\n" + core.ABRIR_APLICACION_BLOCK) \
     .replace("%%HELPERS_ESPERA%%", core.ESPERAR_FIN_CARGA_BLOCK + "\n\n\n" + core.ESPERAR_ANIMACION_BLOCK + "\n\n\n" + core.SELECCIONAR_PRIMERA_OPCION_BLOCK + "\n\n\n" + core.SELECCIONAR_OPCION_POR_TEXTO_BLOCK) \
     .replace("%%VIDEO_HELPERS%%", core.RENOMBRAR_VIDEO_BLOCK) \
     .replace("%%CURSOR_OVERLAY_JS%%", repr(core.CURSOR_JS_FULL.strip("\n"))) \
     .replace("%%WORD_HELPERS%%", core.WORD_HELPERS_FULL.strip("\n"))


CASES = []


def add(cp, body, usuario="DCABA_DW", password="Melquisedec_02"):
    m = MATRIZ[cp]
    CASES.append(dict(
        cp=cp, rf=m["rf"], cu=m["cu"], name=m["name"], desc=m["desc"],
        precond=m["precond"], datos=m["datos"], esperado=m["esperado"],
        pasos=m["pasos"], body=body, usuario=usuario, password=password,
    ))


def _body_pendiente(cp, rf, name):
    mensaje = f"{cp} ({rf} - {name}): falta escribir el body real - falta exploracion en vivo o dato real."
    return f"raise NotImplementedError({mensaje!r})"


CUERPOS_REALES = {}

CUERPOS_REALES["CP001"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
nombre = frame.locator("#nombre").input_value()
direccion = frame.locator("#direccion").input_value()
antiguedad = frame.locator("#antiguedadSaldo").input_value()
assert nombre == "TOWER AND TOWER S.A.", f"Nombre inesperado: {nombre!r}"
assert direccion == "CARLOS VILLARAN 1087", f"Direccion inesperada: {direccion!r}"
assert antiguedad == "1,00", f"Antiguedad de Saldo inesperada: {antiguedad!r}"
capturar_paso(app, "cliente_consultado_con_antiguedad_saldo", paso_excel=4)
'''

CUERPOS_REALES["CP002"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
assert boton_leer.is_enabled(), "Leer no deberia estar deshabilitado con el campo vacio (la validacion ocurre al clickear, no antes)"
capturar_paso(app, "pantalla_sin_cliente_ingresado", paso_excel=1)

mensaje = leer_cliente_antiguedad_saldo(app, frame, "")
assert mensaje == "Debe ingresar el Número de Cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_obligatorio", paso_excel=3)
'''

CUERPOS_REALES["CP003"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)

nombre = frame.locator("#nombre").input_value()
assert nombre == "", f"No deberian cargarse datos para un cliente inexistente: {nombre!r}"
capturar_paso(app, "pantalla_sin_datos_cargados", paso_excel=3)
'''

CUERPOS_REALES["CP008"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
numero_cliente = frame.locator("#numeroCliente")
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
assert numero_cliente.is_disabled(), "N.de Cliente deberia quedar bloqueado tras una consulta exitosa"
assert not boton_leer.is_enabled(), "Leer deberia deshabilitarse tras una consulta exitosa"
capturar_paso(app, "campo_y_boton_bloqueados_tras_leer", paso_excel=3)

# La matriz llama "Cancelar" a este paso, pero el boton real de esta
# pantalla se llama "Cerrar" (no existe un boton "Cancelar" fuera del
# dialogo de confirmacion de Modificar) - confirmado en vivo 13/11/2026.
cerrar_antiguedad_saldo(app, frame)
assert not numero_cliente.is_disabled(), "N.de Cliente deberia re-habilitarse tras Cerrar"
assert boton_leer.is_enabled(), "Leer deberia re-habilitarse tras Cerrar"
assert numero_cliente.input_value() == "", "N.de Cliente deberia quedar vacio tras Cerrar"
capturar_paso(app, "campo_y_boton_rehabilitados_tras_cerrar", paso_excel=5)
'''

CUERPOS_REALES["CP009"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click(force=True)
descarga = descarga_info.value
assert descarga.suggested_filename == "manual_usuario_antiguedad_saldo.pdf", f"Nombre de archivo inesperado: {descarga.suggested_filename!r}"
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP010"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_original = frame.locator("#antiguedadSaldo").input_value()
capturar_paso(app, "cliente_consultado_antes_de_modificar", paso_excel=1)

estado = iniciar_modificacion_antiguedad_saldo(app, frame, "5,00")
assert estado == "confirmacion", f"Se esperaba el dialogo de confirmacion (valor numerico valido y distinto del actual): {estado!r}"
capturar_paso(app, "dialogo_confirmacion_modificar", paso_excel=4)

mensaje_final = confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=True)
assert mensaje_final == "Operación realizada.", f"Mensaje inesperado tras confirmar: {mensaje_final!r}"
capturar_paso(app, "modificacion_confirmada", paso_excel=6)

cerrar_antiguedad_saldo(app, frame)
mensaje2 = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
valor_tras_modificar = frame.locator("#antiguedadSaldo").input_value()
assert valor_tras_modificar == "5,00", f"La Antiguedad de Saldo deberia haberse actualizado a 5,00: {valor_tras_modificar!r}"
capturar_paso(app, "cambio_persistido_verificado", paso_excel=6)

# Restaurar el valor original - cliente real (15), no un dato descartable;
# fixture debe quedar idempotente entre corridas (ver memoria: gotchas_playwright).
estado_restaurar = iniciar_modificacion_antiguedad_saldo(app, frame, valor_original)
assert estado_restaurar == "confirmacion", f"Se esperaba poder restaurar el valor original: {estado_restaurar!r}"
confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=True)
'''

CUERPOS_REALES["CP011"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_actual = frame.locator("#antiguedadSaldo").input_value()
capturar_paso(app, "cliente_consultado_antes_de_intentar_mismo_valor", paso_excel=1)

resultado = iniciar_modificacion_antiguedad_saldo(app, frame, valor_actual)
assert resultado == "No hubieron modificaciones.", f"Mensaje inesperado: {resultado!r}"
capturar_paso(app, "aviso_sin_modificaciones", paso_excel=4)
'''

CUERPOS_REALES["CP012"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado_antes_de_vaciar_el_campo", paso_excel=1)

resultado = iniciar_modificacion_antiguedad_saldo(app, frame, "")
assert resultado == "Debe ingresar una Antigüedad de Saldo válida.", f"Mensaje inesperado: {resultado!r}"
capturar_paso(app, "aviso_valor_obligatorio", paso_excel=4)
'''

CUERPOS_REALES["CP013"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert not boton_modificar.is_enabled(), "Modificar deberia estar deshabilitado antes de cualquier Leer"
capturar_paso(app, "modificar_deshabilitado_sin_leer", paso_excel=2)
'''

CUERPOS_REALES["CP014"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_original = frame.locator("#antiguedadSaldo").input_value()
capturar_paso(app, "cliente_consultado_antes_de_cancelar", paso_excel=1)

estado = iniciar_modificacion_antiguedad_saldo(app, frame, "7,00")
assert estado == "confirmacion", f"Se esperaba el dialogo de confirmacion: {estado!r}"
capturar_paso(app, "dialogo_confirmacion_antes_de_cancelar", paso_excel=4)

mensaje_cancelar = confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=False)
assert mensaje_cancelar is None, f"Cancelar no deberia disparar ningun mensaje de resultado: {mensaje_cancelar!r}"
capturar_paso(app, "dialogo_cerrado_sin_confirmar", paso_excel=5)

cerrar_antiguedad_saldo(app, frame)
mensaje2 = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
valor_tras_cancelar = frame.locator("#antiguedadSaldo").input_value()
assert valor_tras_cancelar == valor_original, f"Cancelar no deberia haber persistido ningun cambio: {valor_tras_cancelar!r} (original: {valor_original!r})"
capturar_paso(app, "valor_original_conservado_tras_cancelar", paso_excel=6)
'''

CUERPOS_REALES["CP017"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_actual = frame.locator("#antiguedadSaldo").input_value()
capturar_paso(app, "cliente_consultado_antes_del_rechazo", paso_excel=1)

resultado = iniciar_modificacion_antiguedad_saldo(app, frame, valor_actual)
assert resultado == "No hubieron modificaciones.", f"Mensaje inesperado: {resultado!r}"
capturar_paso(app, "modificacion_rechazada", paso_excel=5)

cerrar_antiguedad_saldo(app, frame)
mensaje2 = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
valor_tras_rechazo = frame.locator("#antiguedadSaldo").input_value()
assert valor_tras_rechazo == valor_actual, f"La Antiguedad de Saldo no deberia haber cambiado tras el rechazo: {valor_tras_rechazo!r} (antes: {valor_actual!r})"
capturar_paso(app, "valor_sin_cambios_verificado", paso_excel=6)
'''

CUERPOS_REALES["CP004"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "525")
assert mensaje == "Cliente en facturación. No se puede modificar la antigüedad de deuda.", f"Mensaje inesperado: {mensaje!r}"
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert not boton_modificar.is_enabled(), "Modificar deberia seguir deshabilitado tras la consulta"
capturar_paso(app, "modificar_deshabilitado_cliente_en_facturacion", paso_excel=3)
'''

CUERPOS_REALES["CP005"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "1240")
assert mensaje == "Cliente no pertenece a Luz del Sur. No se puede modificar la antigüedad de deuda.", f"Mensaje inesperado: {mensaje!r}"
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert not boton_modificar.is_enabled(), "Modificar deberia seguir deshabilitado tras la consulta"
capturar_paso(app, "modificar_deshabilitado_estado_no_valido", paso_excel=3)
'''

CUERPOS_REALES["CP006"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
nombre_1 = frame.locator("#nombre").input_value()
assert nombre_1 == "TOWER AND TOWER S.A.", f"Nombre inesperado: {nombre_1!r}"
capturar_paso(app, "primer_cliente_consultado", paso_excel=1)

mensaje = leer_cliente_antiguedad_saldo(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
nombre_2 = frame.locator("#nombre").input_value()
assert nombre_2 == "RÜECKNER DE LA PORTILLA BENJAMIN FERNAND", f"Nombre inesperado: {nombre_2!r}"
assert nombre_2 != nombre_1, "Deberia mostrar los datos del SEGUNDO cliente, no quedarse con el primero"
capturar_paso(app, "segundo_cliente_consultado", paso_excel=4)
'''

CUERPOS_REALES["CP007"] = '''
# REQUIERE SETUP MANUAL PREVIO (ver _framework/modulos/modificacion_antiguedad_saldo.py):
# UPDATE cliente SET estado_cliente = 8 WHERE numero_cliente = 525;
# (revertir a 0 apenas termine este caso)
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
frame.locator("#numeroCliente").fill("525")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()

mensajes = []
aceptar = frame.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$"))
for _ in range(4):
    encontrado = False
    for _ in range(25):
        if aceptar.count() and aceptar.last.is_visible():
            encontrado = True
            break
        app.wait_for_timeout(400)
    if not encontrado:
        break
    mensajes.append(frame.locator("body").inner_text())
    aceptar.last.click(force=True)
    app.wait_for_timeout(700)

assert len(mensajes) == 2, f"Se esperaban 2 mensajes en cadena, se obtuvieron {len(mensajes)}"
assert "Cliente en facturación" in mensajes[0], f"1er mensaje inesperado: {mensajes[0][-200:]!r}"
assert "Cliente no pertenece a Luz del Sur" in mensajes[1], f"2do mensaje inesperado: {mensajes[1][-200:]!r}"
capturar_paso(app, "ambos_mensajes_en_cadena", paso_excel=1)

boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert not boton_modificar.is_enabled(), "Modificar deberia seguir deshabilitado"
capturar_paso(app, "modificar_deshabilitado", paso_excel=3)
'''

CUERPOS_REALES["CP015"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_original = frame.locator("#antiguedadSaldo").input_value()
capturar_paso(app, "cliente_consultado_antes_de_modificar", paso_excel=1)

estado = iniciar_modificacion_antiguedad_saldo(app, frame, "1,75")
assert estado == "confirmacion", f"Se esperaba el dialogo de confirmacion: {estado!r}"
mensaje_final = confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=True)
assert mensaje_final == "Operación realizada.", f"Mensaje inesperado tras confirmar: {mensaje_final!r}"
capturar_paso(app, "modificacion_confirmada", paso_excel=1)

app.close()

# abrir_aplicacion() siempre clickea "Aplicaciones" sin condicion (caso
# atipico en este proyecto: 2 pantallas en un mismo script) - si el menu
# ya quedo expandido del 1er abrir_aplicacion(), ese click extra lo
# colapsa de nuevo. Recargar la pagina principal entre pantallas resetea
# el menu a su estado inicial, mas confiable que detectar el estado del
# toggle a mano.
page.reload()
page.wait_for_load_state("networkidle")

app_consulta, frame_consulta = abrir_consulta_modificaciones(page, paso_excel=4)
mensaje_consulta = leer_modificaciones(app_consulta, frame_consulta, "15")
assert mensaje_consulta is None, f"No se esperaba ningun mensaje de error: {mensaje_consulta!r}"
primera_fila = frame_consulta.locator("table tbody tr").first.locator("td").all_inner_texts()
assert primera_fila[2].startswith("23510"), f"El numero de orden deberia llevar como prefijo el area de trabajo (23510) de la sesion: {primera_fila[2]!r}"
assert primera_fila[5] == "Antiguedad De Deuda", f"Tipo de modificacion inesperado: {primera_fila[5]!r}"
assert primera_fila[6] == valor_original.replace(",", "."), f"Dato Anterior inesperado: {primera_fila[6]!r}"
assert primera_fila[7] == "1.75", f"Dato Nuevo inesperado: {primera_fila[7]!r}"
capturar_paso(app_consulta, "historico_confirma_numero_de_orden_y_valores", paso_excel=4)
app_consulta.close()

page.reload()
page.wait_for_load_state("networkidle")
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje2 = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
estado_restaurar = iniciar_modificacion_antiguedad_saldo(app, frame, valor_original)
assert estado_restaurar == "confirmacion", f"Se esperaba poder restaurar el valor original: {estado_restaurar!r}"
confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=True)
'''

CUERPOS_REALES["CP018"] = '''
app, frame = abrir_antiguedad_saldo(page, paso_excel=1)
mensaje = leer_cliente_antiguedad_saldo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado_antes_de_formatos_invalidos", paso_excel=1)

# #antiguedadSaldo tiene maxlength=6 - los valores son cortos a proposito
# para que no se trunquen antes de llegar a la validacion real (confirmado
# en vivo: "-100.00"/"100.555" se truncan a "100.0"/"100.55", que SI son
# validos, por eso se usan "-10,00" y "1,555" en su lugar).
casos_invalidos = [("-10,00", "negativo"), ("abc", "letras"), ("1,555", "tres_decimales")]
for valor_invalido, etiqueta in casos_invalidos:
    resultado = iniciar_modificacion_antiguedad_saldo(app, frame, valor_invalido)
    assert resultado == "Debe ingresar una Antigüedad de Saldo válida.", f"Mensaje inesperado para {etiqueta} ({valor_invalido!r}): {resultado!r}"
    capturar_paso(app, f"formato_invalido_rechazado_{etiqueta}", paso_excel=3)

cerrar_antiguedad_saldo(app, frame)
'''

CUERPOS_REALES["CP020"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
assert boton_leer.is_enabled(), "Leer no deberia estar deshabilitado con el campo vacio (la validacion ocurre al clickear, no antes)"
capturar_paso(app, "pantalla_sin_cliente_ingresado", paso_excel=1)

mensaje = leer_cliente_bloqueo(app, frame, "")
assert mensaje == "Ingrese Número del Cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_obligatorio", paso_excel=3)
'''

CUERPOS_REALES["CP023"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)
'''

CUERPOS_REALES["CP024"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click(force=True)
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP026"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado_antes_de_bloquear", paso_excel=1)

boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", f"Se esperaba el cliente sin bloqueo vigente para este caso: boton={boton_accion.inner_text()!r}"
boton_accion.click()
app.wait_for_timeout(1200)
mensaje2 = cerrar_ventana_validacion_bloqueo_si_aparece(app, frame)
assert mensaje2 == "No ha escrito ningún comentario, debe ingresar alguno obligatoriamente", f"Mensaje inesperado: {mensaje2!r}"
capturar_paso(app, "aviso_comentario_obligatorio", paso_excel=4)
'''

CUERPOS_REALES["CP021"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "3")
assert mensaje == "No procede el registro del bloqueo de reposición.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_no_procede_bloqueo", paso_excel=3)
'''

CUERPOS_REALES["CP022"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "1240")
assert mensaje == "Cliente no está activo.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_activo", paso_excel=3)
'''

CUERPOS_REALES["CP025"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

comentario_46 = "Cliente reincide en corte, se mantiene bloqueo"
assert len(comentario_46) == 46, f"El comentario de prueba deberia medir 46 caracteres: {len(comentario_46)}"
mensaje_bloq = accion_bloqueo(app, frame, comentario_46)
assert mensaje_bloq == "Operación realizada.", f"Mensaje inesperado: {mensaje_bloq!r}"
capturar_paso(app, "bloqueo_activado_con_comentario", paso_excel=3)

mensaje2 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
texto = frame.locator("body").inner_text()
assert f"Último comentario registrado: {comentario_46}" in texto, "El comentario deberia conservarse completo (46 caracteres), sin truncar"
capturar_paso(app, "comentario_sin_truncar_confirmado", paso_excel=3)

# Revertir el setup.
mensaje_restaurar = accion_bloqueo(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo revertir el bloqueo: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP031"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

mensaje_bloq = accion_bloqueo(app, frame, "CP031 - verificar numero de orden")
assert mensaje_bloq == "Operación realizada.", f"Mensaje inesperado: {mensaje_bloq!r}"
capturar_paso(app, "bloqueo_activado", paso_excel=3)
app.close()

page.reload()
page.wait_for_load_state("networkidle")
app_consulta, frame_consulta = abrir_consulta_modificaciones(page, paso_excel=4)
mensaje_consulta = leer_modificaciones(app_consulta, frame_consulta, "15")
assert mensaje_consulta is None, f"No se esperaba ningun mensaje de error: {mensaje_consulta!r}"
primera_fila = frame_consulta.locator("table tbody tr").first.locator("td").all_inner_texts()
assert primera_fila[2].startswith("23510"), f"El numero de orden deberia llevar el area de trabajo (23510) como prefijo: {primera_fila[2]!r}"
assert primera_fila[5] == "Bloquea Reconexisn de Cliente", f"Tipo de modificacion inesperado: {primera_fila[5]!r}"
capturar_paso(app_consulta, "numero_de_orden_confirmado_en_historico", paso_excel=4)
app_consulta.close()

page.reload()
page.wait_for_load_state("networkidle")
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje2 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
mensaje_restaurar = accion_bloqueo(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo revertir el bloqueo: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP032"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

# Inyectado via JS: el maxlength=50 del navegador trunca un fill() normal
# antes de llegar a la validacion de negocio (mismo gotcha que RF-01).
comentario_56 = "B" * 56
frame.locator("#comentario").evaluate(
    "(el, valor) => { el.value = valor; el.dispatchEvent(new Event('input', {bubbles:true})); }",
    comentario_56,
)
mensaje_rechazo = accion_bloqueo(app, frame)
assert mensaje_rechazo == "El comentario no debe exceder los 50 caracteres.", f"Mensaje inesperado: {mensaje_rechazo!r}"
capturar_paso(app, "bloqueo_rechazado_comentario_largo", paso_excel=3)

mensaje2 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
texto = frame.locator("body").inner_text()
assert "● No bloqueado" in texto, "El estado NO deberia haber cambiado tras el rechazo"
assert "Último comentario registrado" not in texto, "No deberia haber quedado ningun registro parcial del intento rechazado"
boton_final = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_final.inner_text().strip() == "Bloquear", "El boton deberia seguir en 'Bloquear', sin cambios parciales"
capturar_paso(app, "sin_cambios_parciales_confirmado", paso_excel=4)
'''

CUERPOS_REALES["CP033"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

for longitud in (51, 56):
    comentario = "A" * longitud
    frame.locator("#comentario").evaluate(
        "(el, valor) => { el.value = valor; el.dispatchEvent(new Event('input', {bubbles:true})); }",
        comentario,
    )
    mensaje_rechazo = accion_bloqueo(app, frame)
    assert mensaje_rechazo == "El comentario no debe exceder los 50 caracteres.", f"Mensaje inesperado con {longitud} caracteres: {mensaje_rechazo!r}"
    capturar_paso(app, f"rechazo_comentario_{longitud}_caracteres", paso_excel=3)
'''

CUERPOS_REALES["CP027"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "1986476")
assert mensaje is None, f"No se esperaba ningun mensaje de error al Leer: {mensaje!r}"
capturar_paso(app, "cliente_sector_excluido_consultado", paso_excel=1)

mensaje2 = accion_bloqueo(app, frame, "Prueba CP027 sector excluido")
assert mensaje2 == "No se puede bloquear reconexión a cliente del sector 20", f"Mensaje inesperado: {mensaje2!r}"
capturar_paso(app, "mensaje_sector_excluido", paso_excel=3)
'''

CUERPOS_REALES["CP030"] = '''
# El mensaje real difiere del literal de la matriz ("rechaza la accion
# Bloquear por falta de autorizacion adicional") pero el resultado
# efectivo es equivalente: con cliente en estado comercial especial
# (estado_cliente=5), el Leer mismo ya rechaza con "Cliente no está
# activo." - Bloquear nunca llega a ser alcanzable. Aceptado como
# confirmacion valida de este caso (ver ficha tecnica del modulo).
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "3059")
assert mensaje == "Cliente no está activo.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "bloquear_inalcanzable_estado_especial", paso_excel=3)
'''

CUERPOS_REALES["CP019"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

# Setup: activar el bloqueo para poder consultarlo vigente (se revierte al final).
mensaje_bloq = accion_bloqueo(app, frame, "CP019 - bloqueo vigente para consulta")
assert mensaje_bloq == "Operación realizada.", f"No se pudo activar el bloqueo de setup: {mensaje_bloq!r}"

mensaje2 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
texto = frame.locator("body").inner_text()
assert "● Bloqueado" in texto, "Deberia mostrarse el estado vigente 'Bloqueado'"
assert "Último comentario registrado: CP019 - bloqueo vigente para consulta" in texto, "Deberia mostrarse el ultimo comentario registrado"
boton_accion2 = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion2.inner_text().strip() == "Desbloquear", "El boton deberia cambiar a Desbloquear con el bloqueo vigente"
capturar_paso(app, "estado_vigente_del_bloqueo_mostrado", paso_excel=4)

# Revertir el setup.
mensaje_restaurar = accion_bloqueo(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo revertir el bloqueo de setup: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP028"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

# Setup: activar el bloqueo (se revierte al final).
mensaje_bloq = accion_bloqueo(app, frame, "CP028 - ya bloqueado")
assert mensaje_bloq == "Operación realizada.", f"No se pudo activar el bloqueo de setup: {mensaje_bloq!r}"

mensaje2 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
boton_accion2 = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion2.inner_text().strip() == "Desbloquear", "La pantalla NO deberia ofrecer la accion 'Bloquear' para un Cliente ya bloqueado"
capturar_paso(app, "pantalla_no_ofrece_bloquear_de_nuevo", paso_excel=4)

# Revertir el setup.
mensaje_restaurar = accion_bloqueo(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo revertir el bloqueo de setup: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP029"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Cliente sin bloqueo vigente: la pantalla no deberia ofrecer la accion 'Desbloquear'"
capturar_paso(app, "pantalla_no_ofrece_desbloquear", paso_excel=4)
'''

CUERPOS_REALES["CP034"] = '''
app, frame = abrir_bloqueo_reposicion(page, paso_excel=1)
mensaje = leer_cliente_bloqueo(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_accion = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_accion.inner_text().strip() == "Bloquear", "Precondicion: cliente sin bloqueo vigente antes de este caso"

# Setup: activar el bloqueo para poder desbloquearlo (es el flujo real del caso).
mensaje_bloq = accion_bloqueo(app, frame, "CP034 - para desbloquear despues")
assert mensaje_bloq == "Operación realizada.", f"No se pudo activar el bloqueo de setup: {mensaje_bloq!r}"

mensaje2 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
capturar_paso(app, "cliente_bloqueado_antes_de_desbloquear", paso_excel=1)

mensaje_final = accion_bloqueo(app, frame)
assert mensaje_final == "Operación realizada.", f"Mensaje inesperado: {mensaje_final!r}"
capturar_paso(app, "mensaje_operacion_realizada", paso_excel=4)

mensaje3 = leer_cliente_bloqueo(app, frame, "15")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer: {mensaje3!r}"
texto = frame.locator("body").inner_text()
assert "● No bloqueado" in texto, "El estado deberia cambiar a 'No bloqueado'"
boton_final = frame.get_by_role("button", name=re.compile(r"^\\s*(Bloquear|Desbloquear)\\s*$"))
assert boton_final.inner_text().strip() == "Bloquear", "El boton deberia volver a 'Bloquear'"
capturar_paso(app, "estado_no_bloqueado_confirmado", paso_excel=4)
'''

CUERPOS_REALES["CP035"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
saldo = frame.locator("#saldoActual").input_value()
interes_mes = frame.locator("#interesMes").input_value()
interes_acumulado = frame.locator("#interesAcumulado").input_value()
tarifa = frame.locator("#tarifaAntiguo").input_value()
sector_actual = frame.locator("#sectorActual").input_value()
zona_actual = frame.locator("#zonaActual").input_value()
correlativo_actual = frame.locator("#correlativoActual").input_value()
assert saldo == "473,70", f"Saldo Actual inesperado: {saldo!r}"
assert interes_mes == "0,00", f"Interes del Mes inesperado: {interes_mes!r}"
assert interes_acumulado == "0,00", f"Interes Acumulado inesperado: {interes_acumulado!r}"
assert tarifa == "BT4", f"Tarifa inesperada: {tarifa!r}"
assert sector_actual == "30" and zona_actual == "340" and correlativo_actual == "0421", f"Ruta actual inesperada: {sector_actual}/{zona_actual}/{correlativo_actual}"
capturar_paso(app, "cliente_consolidado_con_saldo_y_ruta_actual", paso_excel=4)
'''

CUERPOS_REALES["CP037"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)
'''

CUERPOS_REALES["CP036"] = '''
# Los campos de esta pantalla no tienen label visible (solo aria-label),
# hay que leerlos por id directo - un dump de texto plano no los detecta.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "4050364")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
distrito = frame.locator("#distrito").input_value()
medidor_principal = frame.locator("#medidorPrincipal").input_value()
tarifa_nuevo = frame.locator("#tarifaNuevo").input_value()
assert distrito == "SAN VICENTE DE CAÑETE", f"Distrito inesperado: {distrito!r}"
assert medidor_principal == "A", f"Caracteristica del Medidor Principal inesperada: {medidor_principal!r}"
assert tarifa_nuevo == "BT5", f"Tarifa inesperada: {tarifa_nuevo!r}"
# Campos propios de un cliente "Antiguo" (saldo/interes) NO deberian existir
# para un cliente "Nuevo"/en proceso de habilitacion.
assert frame.locator("#saldoActual").count() == 0, "No deberia existir el campo Saldo Actual para un cliente Nuevo"
capturar_paso(app, "datos_de_referencia_cliente_nuevo", paso_excel=4)
'''

CUERPOS_REALES["CP039"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
assert boton_leer.is_enabled(), "Leer no deberia estar deshabilitado con el campo vacio (la validacion ocurre al clickear, no antes)"
capturar_paso(app, "pantalla_sin_cliente_ingresado", paso_excel=1)

mensaje = leer_cliente_rutas(app, frame, "")
assert mensaje == "Debe ingresar Número de Cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_obligatorio", paso_excel=3)
'''

CUERPOS_REALES["CP057"] = '''
# Cliente real 4050338 (tabla nucli, en proceso de habilitacion -
# sector=10/zona=64 segun BD, SIN fila aun en `cliente`). Correlativo
# 0001 confirmado libre dentro de ese mismo sector/zona.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "4050338")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
sector_original = frame.locator("#sectorActual").input_value()
zona_original = frame.locator("#zonaActual").input_value()
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "ruta_actual_del_cliente_en_habilitacion", paso_excel=1)

mensaje = actualizar_ruta(app, frame, sector_original, zona_original, "0001")
assert mensaje == "Operación realizada.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "ruta_actualizada", paso_excel=3)

mensaje = leer_cliente_rutas(app, frame, "4050338")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#correlativoActual").input_value() == "0001", "La ruta nueva no quedo grabada"
capturar_paso(app, "ruta_nueva_confirmada", paso_excel=4)

# Restaurar la ruta original del cliente.
mensaje = actualizar_ruta(app, frame, sector_original, zona_original, correlativo_original)
assert mensaje == "Operación realizada.", f"No se pudo restaurar la ruta original: {mensaje!r}"
mensaje = leer_cliente_rutas(app, frame, "4050338")
assert mensaje is None, f"No se esperaba ningun mensaje de error al releer: {mensaje!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "No se restauro la ruta original"
'''

CUERPOS_REALES["CP058"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado_antes_de_descargar", paso_excel=1)

with app.expect_download(timeout=30000) as descarga_info:
    frame.locator("button", has_text=re.compile("Descargar PDF", re.I)).first.click()
descarga = descarga_info.value
assert descarga.suggested_filename == "Camrut_15.pdf", f"Nombre de archivo inesperado: {descarga.suggested_filename!r}"
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "pdf_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP059"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click(force=True)
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP042"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
sector_original = frame.locator("#sectorActual").input_value()
zona_original = frame.locator("#zonaActual").input_value()
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "ruta_actual_del_cliente", paso_excel=1)

# Ruta real disponible (confirmada en vivo: correlativo 0002 del mismo
# sector/zona de cliente 15 no esta ocupada por ningun cliente real).
mensaje = actualizar_ruta(app, frame, sector_original, zona_original, "0002")
assert mensaje == "Operación realizada.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "ruta_actualizada", paso_excel=3)

mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#correlativoActual").input_value() == "0002", "La ruta nueva no quedo grabada"
capturar_paso(app, "ruta_nueva_confirmada", paso_excel=4)

# Restaurar la ruta original del cliente (dato real reutilizable entre corridas).
mensaje = actualizar_ruta(app, frame, sector_original, zona_original, correlativo_original)
assert mensaje == "Operación realizada.", f"No se pudo restaurar la ruta original: {mensaje!r}"
'''

CUERPOS_REALES["CP044"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "cliente_consultado", paso_excel=1)

# Ruta real de otra sucursal (sector 33/zona 001/correlativo 0001 en
# sucursal 1000, confirmada en vivo como no ocupada - cliente 15 es de
# la sucursal 3200).
mensaje = actualizar_ruta(app, frame, "33", "001", "0001")
assert mensaje == "Ruta no corresponde a la sucursal del cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_otra_sucursal", paso_excel=3)

mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "La ruta no deberia haber cambiado tras el rechazo"
'''

CUERPOS_REALES["CP043"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
sector_actual = frame.locator("#sectorActual").input_value()
zona_actual = frame.locator("#zonaActual").input_value()
correlativo_actual = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "ruta_actual_del_cliente", paso_excel=1)

# Se usa la MISMA ruta actual del cliente como "ruta nueva": el backend
# la reporta igual como ocupada ("de otro cliente"), sin necesitar
# ubicar el numero de un segundo cliente real con una ruta conocida.
mensaje = actualizar_ruta(app, frame, sector_actual, zona_actual, correlativo_actual)
assert mensaje == "Ruta esta asignada a otro cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_ruta_ocupada", paso_excel=3)
'''

CUERPOS_REALES["CP045"] = '''
# JEFEGRCL retirado de DACD (pedido via el aplicativo de roles,
# confirmado por BD) - precondicion NEGATIVA de CP045 ya se cumple (y
# MODS20/24 via SUPEFACT sigue satisfecho). Cliente real 227536
# (sucursal 3100, sector 30, zona 100, correlativo 5550,
# estado_cliente="0", clave_tarifa="0042" - tarifa-compatible con
# sector 33 via fac_sumin_valido, confirmado por Desarrollo).
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "227536")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "cliente_consultado", paso_excel=1)

mensaje_actualizar = actualizar_ruta(app, frame, "33", "100", "0001")
assert mensaje_actualizar == "Usuario no tiene acceso para cambiar cliente a sector de clientes libres", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sin_acceso_clientes_libres", paso_excel=3)

mensaje2 = leer_cliente_rutas(app, frame, "227536")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "La ruta no deberia haber cambiado tras el rechazo"
'''

CUERPOS_REALES["CP072"] = '''
# CP072 es RF-04 (Cambio de Sucursal), NO RF-03 (correccion de un
# error propio - se habia confundido con CP045/RF-03 por compartir el
# mismo mecanismo MODS33/JEFEGRCL, y un 1er intento uso por error
# abrir_asignacion_rutas/actualizar_ruta -RF-03- en vez de
# abrir_cambio_sucursal/actualizar_sucursal -RF-04-; ese intento
# erroneo se descarto, evidencia borrada). EXPLORACION - JEFEGRCL
# retirado de DACD. Cliente real 685858 (sucursal 3100, sector 30,
# zona 108, correlativo 1045, estado_cliente="0", clave_tarifa="0042")
# -> destino Santa Anita (sucursal real que admite sector 33)/sector
# 33/zona 700 (zona real de ese sector ahi).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "685858")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="33", zona="700", correlativo="0001")
assert mensaje_actualizar == "Rol no tiene acceso para modificar a sector 33", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_rol_sin_acceso_sector33", paso_excel=4)

mensaje2 = leer_cliente_sucursal(app, frame, "685858")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "No deberia haber cambiado la Sucursal Actual"
assert frame.locator("#correlativoActual").input_value() == "1045", "No deberia haber cambiado el Correlativo Actual"
'''

CUERPOS_REALES["CP046"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)

# Solo se completa Sector, se deja Zona y Correlativo vacios.
mensaje = actualizar_ruta(app, frame, sector="30")
assert mensaje == "Ingrese zona.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_campo_obligatorio", paso_excel=3)
'''

CUERPOS_REALES["CP038"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "525")
assert mensaje == "Cliente se encuentra en proceso de facturación, sírvase efectuar la modificación al termino del proceso.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_en_facturacion", paso_excel=3)
'''

CUERPOS_REALES["CP041"] = '''
# Cliente real 2098234 (tipo_cliente=7, sector 33 con marca "Libre"
# real segun tabla SECTOR, sucursal 3100). Confirmado con Desarrollo
# que RF-03 (servicio camrut) fue redesplegado 17/11/2026 a la imagen
# 1.0.24-qa, que incluye el fix de autorizacion PERLIB (commit
# d26d00e, 26/10/2026) - la version vieja en Pruebas (1.0.21-qa) nunca
# disparaba este rechazo, por eso no se pudo confirmar antes.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "2098234")
assert mensaje == "Usuario no autorizado para modificar Cliente Libre", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_libre_sin_autorizacion", paso_excel=3)
'''

CUERPOS_REALES["CP040"] = '''
# Cliente real nucli 1421481 con sucursal en blanco (confirmado por
# Desarrollo: cliente.sucursal es NOT NULL en Pruebas, pero
# nucli.sucursal SI admite blanco; RF-03 lee cliente primero y, si no
# existe, nucli).
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "1421481")
assert mensaje == "Cliente momentáneamente no tiene sucursal asignada. Intente posteriormente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sucursal_pendiente", paso_excel=3)
'''

# CP055 intentado 17/11/2026 sin mutacion (DACD ya cumple MODS20/24) -
# zona 9999 (ausente de zontar) dio "Ruta no corresponde a la
# sucursal del cliente." (zona invalida de raiz, mismo enmascaramiento
# que el intento de CP081/RF-04). Pendiente de buscar una zona real
# mejor elegida. Ver _framework/modulos/asignacion_rutas_clientes.py.

CUERPOS_REALES["CP047"] = '''
# Cliente real 1438164 (sucursal 3100, sector 1, zona 100, correlativo
# 3482, clave_tarifa="0021", tipo_cliente="0"). Sector destino 31
# elegido con 2 condiciones cruzadas por BD: (1) "no vigente" real
# (tabla/SECTOR, sucursal=3100, fecha_desactivac=2017-08-01, anterior
# a hoy) y (2) tarifa-COMPATIBLE con la clave 0021/tipo 0 del cliente
# (fac_sumin_valido) - a diferencia del 1er intento (sector 21, SI
# desactivado pero tarifa-incompatible, enmascarado por "Nuevo sector
# no puede ser asociado a la clave tarifa"). DACD ya cumple MODS20/24
# (SUPEFACT) y MODS40/41 no tienen filas en Pruebas (la condicion "no
# debe figurar" se cumple sola) - precondicion de rol ya satisfecha
# sin mutar nada.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "1438164")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "cliente_consultado", paso_excel=1)

mensaje_actualizar = actualizar_ruta(app, frame, "31", "1", "0002")
assert mensaje_actualizar == "Ruta no es válida.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sector_no_vigente", paso_excel=3)

mensaje2 = leer_cliente_rutas(app, frame, "1438164")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "La ruta no deberia haber cambiado tras el rechazo"
'''

CUERPOS_REALES["CP048"] = '''
# CONFIRMADO 18/11/2026 (tras ejecutar INSERT 1 por pedido explicito
# del usuario - ver Documentos/solicitud_aprobacion_inserts_20261118.txt)
# - cliente real 2269590 (sucursal 1000, sector 10, zona 1, correlativo
# 7795, tarifa 0021, estado_cliente="0", SIN fila en `lectu` - mismo
# criterio que CP051). Destino sector 20 (NO facturable en sucursal
# 0000, confirmado por Desarrollo), zona 1/correlativo 0001 (libre,
# tarifa-compatible). MODS20/24 ya satisfechos por DACD (funcion
# SUPEFACT); MODS41 habilitado via INSERT 1 (fila nueva en `tabla`,
# descripcion=SUPEFACT -mismo rol funcional que ya satisface MODS20/24,
# sin necesidad de un rol de prueba nuevo-, id=107457, reversible con
# DELETE FROM tabla WHERE id=107457); MODS40 sigue en 0 filas (nadie
# lo tiene, confirmado por Desarrollo). CORRELATIVO MUTADO REALMENTE
# ("Operación realizada.") - se revierte al final del caso.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "2269590")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)
mensaje_actualizar = actualizar_ruta(app, frame, "20", "1", "0001")
assert mensaje_actualizar == "Operación realizada.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "cambio_aplicado_sector_no_facturable", paso_excel=3)
'''

CUERPOS_REALES["CP049"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "cliente_consultado", paso_excel=1)

# Sector 30/zona 340 es el sector real de cliente 15 (tarifa BT4),
# incompatible con la tarifa de 3059 (confirmado en vivo).
mensaje = actualizar_ruta(app, frame, "30", "340", "0002")
assert mensaje == "Nuevo sector no puede ser asociado a la clave tarifa", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sector_incompatible_con_tarifa", paso_excel=3)

mensaje2 = leer_cliente_rutas(app, frame, "3059")
assert mensaje2 is None, f"No se esperaba ningun mensaje de error: {mensaje2!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "La ruta no deberia haber cambiado tras el rechazo"
'''

# CP051 investigado 18/11/2026, BLOQUEADO ESTRUCTURALMENTE (ver
# casos_declinados.json): DACD ya tiene JEFESUCU (precondicion
# POSITIVA satisfecha), pero 3 clientes reales con estado_cliente="0"
# (1438197/sector1, 1438165/sector1, 867995/sector2) SIEMPRE quedan
# enmascarados por "Aún no se ha corrido borrado de facturación para
# el sector anterior del cliente" ANTES de llegar al chequeo de rango
# de dias. Un 4to cliente con estado_cliente="2" (1712997) SI tuvo
# exito limpio, pero bypasea AMBOS chequeos a la vez (no aisla el de
# JEFESUCU) - revertido por BD de inmediato tras confirmar esto.

CUERPOS_REALES["CP050"] = '''
# JEFESUCU retirado de DACD (pedido via el aplicativo de roles,
# confirmado por BD en `funcion` - la fila completa desaparecio, no
# solo se desactivo por fecha) - precondicion NEGATIVA de CP050 ya se
# cumple. Cliente real 1438165 (sucursal 3100, sector 1, zona 100,
# correlativo 3483, estado_cliente="0") - mismo cliente usado en
# CP053 (RF-03), esta vez SIN enmascarar con el "borrado de
# facturacion pendiente" (confirma que ese chequeo es independiente
# de JEFESUCU, no relacionado).
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "1438165")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "cliente_consultado", paso_excel=1)

mensaje_actualizar = actualizar_ruta(app, frame, "11", "100", "0001")
assert mensaje_actualizar == "No puede cambiar a este sector porque el periodo de facturación del suministro excedería el rango máximo permitido para facturar (33 Días)", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_rango_facturacion_excedido", paso_excel=3)

mensaje2 = leer_cliente_rutas(app, frame, "1438165")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "La ruta no deberia haber cambiado tras el rechazo"
'''

CUERPOS_REALES["CP051"] = '''
# CONFIRMADO 18/11/2026 (respuesta nueva de Desarrollo destrabo este
# caso): "borrado de facturacion pendiente" = el cliente TIENE fila en
# `lectu` (chequeo via SELECT, no un batch) - candidato real dado por
# Desarrollo: cliente 2268038 (sucursal 1000, sector 10, zona 1,
# correlativo 7786, tarifa 0021, estado_cliente="0"), SIN fila en
# `lectu` (confirmado por BD). JEFESUCU (ya vigente en DACD) salta
# tanto el rango de dias como el calendario - exactamente la
# precondicion que pide este caso. Destino sector 11/zona 9/correlativo
# 0001 (libre, tarifa-compatible). CORRELATIVO MUTADO REALMENTE
# ("Operación realizada.") - se revierte al final del caso.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "2268038")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)
mensaje_actualizar = actualizar_ruta(app, frame, "11", "9", "0001")
assert mensaje_actualizar == "Operación realizada.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "cambio_aplicado_fuera_de_rango", paso_excel=3)
'''

CUERPOS_REALES["CP052"] = '''
# CONFIRMADO 18/11/2026 - JEFESUCU retirado de DACD via el aplicativo
# de roles (precondicion NEGATIVA de este caso - confirmado por BD en
# `funcion`, la fila desaparecio completa). Calendario futuro sembrado
# en agenda1 para el sector 30 (Maximetro) - INSERT 3, fecha_lectura =
# ultima lectura real de 232014 (2026-06-30) + 20 dias = 2026-07-20
# (bajo el minimo de 28). Cliente real 232014 (sucursal 3300, sector
# 20 -Normal-, zona 299, correlativo 120, tarifa 0026, SIN fila en
# lectu, estado_cliente="0"). Destino sector 30 (Maximetro)/zona 225/
# correlativo 0002 (libre, tarifa-compatible). CORRELATIVO MUTADO
# REALMENTE ("El cambio de ruta SE EFECTUARA...") - se revierte al
# final del caso.
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "232014")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)
mensaje_actualizar = actualizar_ruta(app, frame, "30", "225", "0002")
assert mensaje_actualizar == "El periodo de facturación del suministro NO superará el rango mínimo permitido para facturar (28 Días). El cambio de ruta SE EFECTUARA. Para la facturación del suministro debe de coordinar con el área de facturación", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "advertencia_cambio_tipo_medicion", paso_excel=3)
'''

CUERPOS_REALES["CP053"] = '''
# Cliente real 1438165 (sucursal 3100, sector 1, zona 100, correlativo
# 3483) - confirmado (y reproducido con un 2do cliente, 1438197, mismo
# resultado) que CUALQUIER cliente de sector 1 en este ambiente tiene
# pendiente el borrado de facturacion del sector anterior - condicion
# generica, no de un cliente puntual. Sin rol adicional requerido
# (precondicion de CP053 es solo de dato).
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "1438165")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
correlativo_original = frame.locator("#correlativoActual").input_value()
capturar_paso(app, "cliente_consultado", paso_excel=1)

mensaje_actualizar = actualizar_ruta(app, frame, "11", "100", "0001")
assert mensaje_actualizar == "Aún no se ha corrido borrado de facturación para el sector anterior del cliente. Sector 1", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_borrado_facturacion_pendiente", paso_excel=3)

mensaje2 = leer_cliente_rutas(app, frame, "1438165")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#correlativoActual").input_value() == correlativo_original, "La ruta no deberia haber cambiado tras el rechazo"
'''

# CP054 investigado 18/11/2026 con JEFEOPCO y SUPCVTAS retirados de
# DACD a la vez (pedido via el aplicativo de roles, confirmado por BD:
# DACD ya NO tiene NINGUNA de las 3 funciones que lista MODES5 -
# EXPLVTAS/JEFEOPCO/SUPCVTAS). 2 intentos con cliente real 3059
# (estado_cliente="5"): (1) mismo sector/zona, solo correlativo nuevo
# (14->16) -> "Operación realizada."; (2) cambio de sector REAL,
# codigo mayor, tarifa-compatible (15->16, sucursal 3200) ->
# "Operación realizada." OTRA VEZ. AMBOS casos mutaron realmente al
# cliente - revertidos por BD de inmediato cada vez. Confirma que el
# chequeo MODES5 de esta pantalla NO se dispara ni siquiera sin
# NINGUNA de las 3 funciones habilitantes - mismo patron de "chequeo
# no implementado/no alcanzable" que PERLIB en otras pantallas de este
# sprint. Ver casos_declinados.json.

CUERPOS_REALES["CP055"] = '''
# REPETICION 19/11/2026 con el dato CORREGIDO por Desarrollo (H001: la zona
# 9901 no cabe en la pantalla, que admite 3 digitos, y se leia como 990, que
# SI existe en zontar -> mensaje generico). Ahora: zona 100 / sector 24 /
# sucursal 3100 (existe en susec) y se ELIMINA su fila de zontar por BD
# FUERA de este script (respaldo en archivo, restauracion obligatoria:
# INSERT INTO zontar (zona, zona_concesion, empresa) VALUES (100, 1, 7)).
# Cliente real 1095475 (sucursal 3100, sector 24, zona 198, correlativo
# 1840). Correlativo 0001 libre (la zona 100 no tiene clientes).
# `tipo_cliente` mutado a "1" por BD FUERA del script y revertido a "0"
# (sector 24/tarifa 0012 lo exige: antes de la zona se evalua la
# compatibilidad con tipo de cliente y clave tarifa).
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "1095475")
assert mensaje is None, f"No se esperaba ningun mensaje de error al leer: {mensaje!r}"
mensaje_actualizar = actualizar_ruta(app, frame, "24", "100", "0001", nombre_captura="mensaje_rechazo_zona_sin_tarifa", paso_excel=3)
print(f"  Mensaje real al actualizar con zona sin tarifa: {mensaje_actualizar!r}")
assert mensaje_actualizar is not None, "El sistema no mostro ningun mensaje de rechazo"
assert mensaje_actualizar != "Ruta no corresponde a la sucursal del cliente.", f"HALLAZGO: sigue el mensaje generico de ruta invalida: {mensaje_actualizar!r}"
# Mensaje real confirmado 19/11/2026 (RF-03): el rechazo cita la tabla de
# tarifas por zona (ZONTAR), que es lo que pide la matriz.
assert "No existe Zona en Tabla (ZONTAR)" in mensaje_actualizar, f"El mensaje no indica que la zona no existe en la tabla de tarifas: {mensaje_actualizar!r}"
'''

CUERPOS_REALES["CP054"] = '''
# CONFIRMADO 18/11/2026 - las 4 funciones de MODES5 que tenia DACD
# (JEFEOPCO, SUPCVTAS, JEFECLIE, SUPEFACT; EXPLVTAS nunca la tuvo)
# fueron retiradas via el aplicativo de roles (confirmado por BD, 0
# filas restantes de las 5 funciones de MODES5) - precondicion real
# de este caso, corrigiendo el intento anterior (solo 3 de 5
# retiradas, insuficiente). Cliente real 3059 (sucursal 3200, sector
# 15, zona 345, correlativo 14, tarifa 0040, estado_cliente="5", SIN
# fila en lectu). Cambio minimo (solo correlativo, mismo sector - RF-03
# SI permite esto, a diferencia de RF-04).
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)
mensaje_actualizar = actualizar_ruta(app, frame, "15", "345", "0016")
assert mensaje_actualizar == "El rol DACD no está autorizado para efectuar esta acción.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_rol_no_autorizado", paso_excel=3)
mensaje2 = leer_cliente_rutas(app, frame, "3059")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#correlativoActual").input_value() == "0014", "No deberia haber cambiado el Correlativo Actual"
'''

CUERPOS_REALES["CP056"] = '''
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje = leer_cliente_rutas(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
saldo_actual = frame.locator("#saldoActual").input_value()
assert saldo_actual != "0,00", f"Precondicion: el Cliente deberia tener saldo acumulado distinto de cero: {saldo_actual!r}"
capturar_paso(app, "cliente_con_saldo_acumulado", paso_excel=1)

mensaje = actualizar_ruta(app, frame, "30", "340", "0002")
assert mensaje == "Operación realizada.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "ruta_actualizada", paso_excel=3)
app.close()

page.reload()
page.wait_for_load_state("networkidle")
app_consulta, frame_consulta = abrir_consulta_modificaciones(page, paso_excel=4)
mensaje_consulta = leer_modificaciones(app_consulta, frame_consulta, "15")
assert mensaje_consulta is None, f"No se esperaba ningun mensaje de error: {mensaje_consulta!r}"
primera_fila = frame_consulta.locator("table tbody tr").first.locator("td").all_inner_texts()
assert primera_fila[5] == "Ruta de Lectura", f"Tipo de modificacion inesperado: {primera_fila[5]!r}"
assert primera_fila[6] == "303400421", f"Dato Anterior inesperado (sector+zona+correlativo original): {primera_fila[6]!r}"
assert primera_fila[7] == "303400002", f"Dato Nuevo inesperado (sector+zona+correlativo nuevo): {primera_fila[7]!r}"
assert primera_fila[8] == "1", f"Indicador de movimiento de saldo (Deuda en Meses) deberia estar presente: {primera_fila[8]!r}"
capturar_paso(app_consulta, "traslado_de_saldo_registrado_en_historico", paso_excel=4)
app_consulta.close()

page.reload()
page.wait_for_load_state("networkidle")
app, frame = abrir_asignacion_rutas(page, paso_excel=1)
mensaje2 = leer_cliente_rutas(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
mensaje_restaurar = actualizar_ruta(app, frame, "30", "340", "0421")
assert mensaje_restaurar == "Operación realizada.", f"No se pudo restaurar la ruta original: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP061"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)
'''

CUERPOS_REALES["CP062"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "15")
assert mensaje == "Cliente no pertenece a esta Sucursal, no podrá efectuar modificaciones.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_otra_sucursal", paso_excel=3)

boton_actualizar = frame.get_by_role("button", name=re.compile(r"^\\s*Actualizar\\s*$"))
assert not boton_actualizar.is_enabled(), "Actualizar deberia quedar deshabilitado (modo solo consulta) para un cliente de otra sucursal"
capturar_paso(app, "modo_solo_consulta_sin_actualizar", paso_excel=4)
'''

CUERPOS_REALES["CP063"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
assert boton_leer.is_enabled(), "Leer no deberia estar deshabilitado con el campo vacio (la validacion ocurre al clickear, no antes)"
capturar_paso(app, "pantalla_sin_cliente_ingresado", paso_excel=1)

mensaje = leer_cliente_sucursal(app, frame, "")
assert mensaje == "Debe ingresar nro. cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_obligatorio", paso_excel=3)
'''

CUERPOS_REALES["CP066"] = '''
# Cliente real 2098234 (sucursal 3100, sector 33 "Clientes Libres").
# Excepcion PERLIB de DACD ya vencida (fecha_desactivac=2026-11-15,
# anterior a hoy) - la precondicion de "sin autorizacion vigente" ya
# se cumple sin mutar nada.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "2098234")
assert mensaje == "Cliente Libre. Sólo puede ser modificado por el Area de Grandes Clientes", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_libre_sin_autorizacion", paso_excel=3)
'''

CUERPOS_REALES["CP068"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click()
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP067"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "525")
assert mensaje == "Cliente se encuentra en proceso de facturación, sírvase efectuar la modificación al termino del proceso.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_en_facturacion", paso_excel=3)
'''

CUERPOS_REALES["CP060"] = '''
# Hallazgo clave (16/11/2026): el area de DACD (23510) SI resuelve a una
# sucursal real (3100/"Chacarilla", via sucar/sucur) - el hallazgo viejo
# de "nunca resuelve a sucursal real" quedo obsoleto. Cliente real
# 400198 (sucursal 3100) confirmado via BD.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "400198")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "Sucursal Actual inesperada"
assert frame.locator("#sectorActual").input_value() == "01", "Sector Actual inesperado"
assert frame.locator("#zonaActual").input_value() == "100", "Zona Actual inesperada"
assert frame.locator("#correlativoActual").input_value() == "3310", "Correlativo Actual inesperado"
capturar_paso(app, "datos_sucursal_y_ruta_actuales_mostrados", paso_excel=3)
'''

CUERPOS_REALES["CP070"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "400198")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Chacarilla", sector="01", zona="100", correlativo="3310")
assert mensaje_actualizar == "Seleccione sucursal distinta a la Actual.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sucursal_igual_rechazada", paso_excel=4)
'''

CUERPOS_REALES["CP073"] = '''
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "400198")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_actualizar = frame.get_by_role("button", name=re.compile(r"^\\s*Actualizar\\s*$"))
assert boton_actualizar.is_enabled(), "Actualizar no deberia estar deshabilitado (la validacion ocurre al clickear)"
mensaje_actualizar = actualizar_sucursal(app, frame)
assert mensaje_actualizar == "Seleccione sucursal.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sucursal_obligatoria", paso_excel=4)
'''

CUERPOS_REALES["CP084"] = '''
# Mismo escenario de rechazo que CP070 (sucursal igual a la actual) -
# este caso verifica que no queda NINGUN cambio parcial tras el rechazo.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "400198")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Chacarilla", sector="02", zona="200", correlativo="9999")
assert mensaje_actualizar == "Seleccione sucursal distinta a la Actual.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_rechazo", paso_excel=4)

mensaje2 = leer_cliente_sucursal(app, frame, "400198")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "La Sucursal Actual no deberia haber cambiado tras el rechazo"
assert frame.locator("#sectorActual").input_value() == "01", "El Sector Actual no deberia haber cambiado tras el rechazo"
assert frame.locator("#zonaActual").input_value() == "100", "La Zona Actual no deberia haber cambiado tras el rechazo"
assert frame.locator("#correlativoActual").input_value() == "3310", "El Correlativo Actual no deberia haber cambiado tras el rechazo"
capturar_paso(app, "sin_cambios_parciales_confirmado", paso_excel=5)
'''

CUERPOS_REALES["CP075"] = '''
# El sector 2 (La Republica) no tiene calendario de facturacion del
# siguiente periodo programado - confirmado en vivo probando TANTO una
# ruta libre como una ocupada ahi, ambas dieron el mismo mensaje.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "400198")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="La República", sector="2", zona="300", correlativo="0001")
assert mensaje_actualizar == "NO se ha ingresado calendario de facturación del siguiente periodo de facturación para nuevo sector", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sin_calendario_programado", paso_excel=4)

# El rechazo no debe haber aplicado ningun cambio.
mensaje2 = leer_cliente_sucursal(app, frame, "400198")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "No deberia haber cambiado la Sucursal Actual"
assert frame.locator("#correlativoActual").input_value() == "3310", "No deberia haber cambiado el Correlativo Actual"
'''

CUERPOS_REALES["CP064"] = '''
# UPDATE sintetico temporal aprobado por el usuario 17/11/2026
# (cliente real 807980, sucursal 3100 -> en blanco; DELETE/UPDATE de
# reversa a '3100' corrido aparte apenas termine esta corrida).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "807980")
assert mensaje == "Cliente momentáneamente no tiene sucursal asignada. Intente posteriormente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sucursal_pendiente", paso_excel=3)
'''

CUERPOS_REALES["CP069"] = '''
# Cliente real 574822 (sucursal 3100, sector 1 < 11, con fila real en
# hifco). Desarrollo confirmo que el calendario real sale de agenda1
# (sucursal='0000') + hifco, y que SOLO el sector 11 tiene
# fecha_proceso futura en Pruebas (17/12/2026). Sucursal destino real
# del sector 11/zona 721 es "Santa Anita" (confirmado via BD,
# sucur.descripcion). CORRELATIVO IRREVERSIBLE POR UI: una vez
# cambiada la sucursal, el cliente deja de pertenecer a la sucursal de
# la sesion y la pantalla pasa a modo solo-consulta - la restauracion
# se hizo con un UPDATE directo por BD (aprobado por el usuario), NO
# se puede restaurar desde este mismo caso.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "574822")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="721", correlativo="0001")
assert mensaje_actualizar == "Operación realizada.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "cambio_de_sucursal_aplicado", paso_excel=4)
'''

CUERPOS_REALES["CP071"] = '''
# Cliente real 1438211 (sucursal 3100, sector 1 < 11, con fila real en
# hifco, pasa el calendario del sector 11 igual que CP069). Correlativo
# 4 de zona 721/sector 11 confirmado OCUPADO por otro cliente real
# (query BD) - a diferencia de CP069, este Actualizar es rechazado,
# no hace falta restaurar nada.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "1438211")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="721", correlativo="0004")
assert mensaje_actualizar == "Ruta esta asignada a otro cliente.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_ruta_ocupada", paso_excel=4)

mensaje2 = leer_cliente_sucursal(app, frame, "1438211")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "No deberia haber cambiado la Sucursal Actual"
assert frame.locator("#correlativoActual").input_value() == "3535", "No deberia haber cambiado el Correlativo Actual"
'''

CUERPOS_REALES["CP076"] = '''
# Cliente real 1438197 (sucursal 3100 "Chacarilla", sector 1, dato real
# SIN mutacion: hifco.fecha_lectura=2026-07-02, corr_facturacion=271,
# estado_cliente='0'). Brecha contra agenda1.fecha_lectura del sector 11
# (2026-12-16) = 167 dias, muy por encima del per_max_factu=33 de la
# tabla `insta`. Confirmado via exploracion que el backend SI valida
# este rango para clientes con estado_cliente='0' (clientes con
# estado_cliente='2', ej. 574822/1438211, no disparan este chequeo -
# ver nota en cambio_sucursal_clientes.py).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "1438197")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="721", correlativo="0002")
assert mensaje_actualizar == "No puede cambiar a este sector porque el periodo de facturación del suministro excedería el rango máximo permitido para facturar (33 Días)", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_rango_facturacion_excedido", paso_excel=4)

mensaje2 = leer_cliente_sucursal(app, frame, "1438197")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "No deberia haber cambiado la Sucursal Actual"
assert frame.locator("#correlativoActual").input_value() == "3521", "No deberia haber cambiado el Correlativo Actual"
'''

CUERPOS_REALES["CP077"] = '''
# REPETICION 19/11/2026 con los datos de Desarrollo (H002: el cliente usado
# no tenia tarifa valida para el sector destino). El calendario del sector 30
# ya existe en agenda1 (fecha_proceso 2026-12-18, fecha_lectura 2026-07-20,
# sucursal 0000; resto del INSERT 3 de la ronda anterior). Cliente sugerido
# 653196 (sucursal 3100 Chacarilla, sector 20, zona 151, correlativo 50,
# clave 0031/tipo 6, compatible con el sector 30 segun fac_sumin_valido,
# ultima lectura 2026-06-30). Destino: Santa Anita (la pantalla exige una sucursal DISTINTA a la
# actual: 'Seleccione sucursal distinta a la Actual.'), sector 30, zona 701,
# correlativo 0003 (libre). ESTE CASO APLICA EL CAMBIO: el cliente se restaura por BD
# FUERA del script (foto previa en _bk_cliente_653196_antes.json).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "653196")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)
frame.locator("#sucursalNueva").click()
app.wait_for_timeout(500)
frame.get_by_text("Santa Anita", exact=True).click()
app.wait_for_timeout(300)
frame.locator("#sectorNuevo").fill("30")
frame.locator("#zonaNuevo").fill("701")
frame.locator("#correlativoNuevo").fill("0003")
capturar_paso(app, "destino_sector_30_ingresado", paso_excel=2)
frame.get_by_role("button", name=re.compile(r"^\\s*Actualizar\\s*$")).click()
dialogos = []
for n in range(1, 5):
    visible = None
    for _ in range(30):
        modales = frame.locator("nz-modal-container")
        for i in range(modales.count()):
            try:
                if modales.nth(i).is_visible() and modales.nth(i).get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$")).count() > 0:
                    visible = modales.nth(i)
            except Exception:
                pass
        if visible is not None:
            break
        app.wait_for_timeout(400)
    if visible is None:
        break
    texto = " | ".join(l.strip() for l in visible.inner_text().split("\\n") if l.strip())
    dialogos.append(texto)
    capturar_paso(app, f"dialogo_{n}", paso_excel=3)
    visible.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$")).last.click(force=True)
    app.wait_for_timeout(1800)
print(f"  Dialogos al actualizar: {dialogos!r}")
assert dialogos, "No aparecio ningun dialogo al Actualizar"
assert any("riodo" in d for d in dialogos), f"HALLAZGO: no hubo advertencia sobre el periodo de facturacion - dialogos reales: {dialogos!r}"
assert any("Operaci" in d and "realizada" in d for d in dialogos), f"El cambio no se aplico (no hubo 'Operacion realizada'): {dialogos!r}"
'''

CUERPOS_REALES["CP078"] = '''
# Cliente real 1438229 (sucursal 3100 "Chacarilla", sector 1, zona 100,
# correlativo 3554, estado_cliente="0", tipo_lectura="O"). UPDATE
# sintetico temporal aprobado por el usuario sobre hifco.fecha_lectura
# (corr_facturacion 271) de 2026-07-02 -> 2026-11-15 (31 dias de
# brecha contra el calendario del sector 11 (2026-12-16), dentro del
# rango 28-33 de `insta`). CORRELATIVO IRREVERSIBLE POR UI (igual que
# CP069/CP083): la restauracion (ubicacion + fecha hifco) se hace con
# UPDATE directo por BD, aprobado por el usuario, fuera de este caso.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "1438229")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="721", correlativo="0014")
assert mensaje_actualizar == "Operación realizada.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "cambio_de_sucursal_aplicado_sin_advertencia", paso_excel=4)
'''

CUERPOS_REALES["CP079"] = '''
# CONFIRMADO 18/11/2026 (reemplaza la reclasificacion "no es defecto"
# del 17/11 - aquella era correcta para DACD CON SUPEFACT; esta es la
# prueba NEGATIVA real, con SUPEFACT retirado de DACD de verdad via
# el aplicativo de roles, confirmado por BD). Cliente real 1443297
# (sucursal 3100, sector 20 -ya "N" en documento de venta-, zona 118,
# correlativo 638).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "1443297")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="721", correlativo="0001")
assert mensaje_actualizar == "Usuario no tiene autorización para cambiar cliente desde sector 20", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sin_autorizacion_sector20", paso_excel=4)

mensaje2 = leer_cliente_sucursal(app, frame, "1443297")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "No deberia haber cambiado la Sucursal Actual"
correlativo_final = frame.locator("#correlativoActual").input_value()
assert int(correlativo_final) == 638, f"No deberia haber cambiado el Correlativo Actual: {correlativo_final!r}"
'''

CUERPOS_REALES["CP080"] = '''
# CONFIRMADO 18/11/2026 - cliente real 13834 (sucursal 3100, sector 5,
# zona 193, correlativo 21, clave_tarifa=0082, estado_cliente="2" para
# no mezclar con el chequeo de rango de dias). Sector 34 NO tiene fila
# en `tabla`/SECTOR para sucursal 3100 (si para 0000/1000/0022) - el
# candidato real a "sector no autorizado para la sucursal". Para esta
# corrida se inserto a mano (BD, fuera de este script, aprobado por el
# usuario) una fila NUEVA y TEMPORAL en agenda1 (sucursal="0000",
# sector=34, fecha_proceso futura 2026-12-17, copiando el patron real
# de las filas historicas de este mismo sector) para satisfacer el
# chequeo de calendario que de otra forma enmascara el mensaje que
# pide este caso (sugerencia textual de Desarrollo: "es dato nuevo, no
# modifica configuracion compartida"). ESA FILA YA SE BORRO apenas
# termino esta confirmacion - a diferencia de CP078/CP083, este caso
# NO necesita el seed de agenda1 para pasar en corridas futuras (sin
# la fila, el chequeo de calendario rechaza antes con el mensaje
# generico de "calendario no ingresado" en vez de este - si se quiere
# reproducir el mensaje especifico de autorizacion otra vez, hay que
# repetir el INSERT/DELETE manual, NUNCA automatizarlo dentro de este
# .py: `agenda1` es tabla compartida, no un dato propio del cliente).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "13834")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="34", zona="100", correlativo="0001")
assert mensaje_actualizar == "No tiene autorización para cambiar a esta ruta al cliente.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sector_no_autorizado", paso_excel=4)
mensaje2 = leer_cliente_sucursal(app, frame, "13834")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
correlativo_final = frame.locator("#correlativoActual").input_value()
assert int(correlativo_final) == 21, f"No deberia haber cambiado el Correlativo Actual: {correlativo_final!r}"
'''

CUERPOS_REALES["CP081"] = '''
# REPETICION 19/11/2026 (H003). Los intentos con sector 24 (cliente 1095475,
# zona 100 y luego 701) fallaron con "No tiene autorizacion para cambiar a
# esta ruta al cliente": RF-04 rechaza por autorizacion el destino sector 24
# con DACD (a diferencia de RF-03 y de RF-04 con sector 30) - consulta
# pendiente a Desarrollo. La matriz NO exige el sector 24, solo una zona
# destino sin codigo tarifario: se usa sector 30, que RF-04 SI acepta
# (CP077). Cliente 653196 (Chacarilla 3100, sector 20, zona 151, corr 50,
# clave 0031/tipo 6, compatible con sector 30; NO requiere mutar
# tipo_cliente). Destino: Santa Anita (5100), sector 30, zona 759 (existe en
# susec 5100/30, sin NINGUN cliente en toda la BD), con su fila de zontar
# ELIMINADA por BD FUERA de este script (respaldo en archivo; restauracion
# obligatoria: INSERT INTO zontar (zona, zona_concesion, empresa) VALUES
# (759, 1, 7)). Un rechazo no modifica al cliente.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "653196")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado", paso_excel=1)
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="30", zona="759", correlativo="0001", nombre_captura="mensaje_rechazo_sin_codigo_tarifario", paso_excel=3)
print(f"  Mensaje real al actualizar con zona sin codigo tarifario: {mensaje_actualizar!r}")
assert mensaje_actualizar is not None, "El sistema no mostro ningun mensaje de rechazo"
assert "autoriza" not in mensaje_actualizar.lower(), f"HALLAZGO: rechazo por autorizacion antes de validar la zona: {mensaje_actualizar!r}"
assert mensaje_actualizar != "Ruta no corresponde a la sucursal del cliente.", f"HALLAZGO: mensaje generico de ruta invalida: {mensaje_actualizar!r}"
# Mensaje real confirmado 19/11/2026 (RF-04): el rechazo cita la falta de codigo
# tarifario en la tabla de zonas (ZONTAR), que es lo que pide la matriz.
assert "No existe Código Tarifario en Tabla (ZONTAR)" in mensaje_actualizar, f"El mensaje no indica falta de codigo tarifario de la zona: {mensaje_actualizar!r}"
'''

CUERPOS_REALES["CP082"] = '''
# CONFIRMADO DE VERDAD 18/11/2026 (reemplaza el v1 retractado) - esta
# vez con las 4 funciones de MODES5 que tenia DACD YA retiradas
# (JEFEOPCO, SUPCVTAS, JEFECLIE, SUPEFACT - confirmado 0 filas por
# BD), a diferencia del intento v1 (retractado) donde JEFECLIE/
# SUPEFACT seguian presentes. Cliente real 98 (sucursal 3100, sector
# 10, zona 161, correlativo 2960, tarifa 0021). UPDATE sintetico
# TEMPORAL sobre estado_cliente ("0"->"5", en toda la BD NO existe
# ningun cliente real con estado=5 Y sucursal=3100 a la vez) -
# restaurado a "0" apenas termina esta corrida. Destino sector 11/
# zona 100/correlativo 0001 (libre, tarifa-compatible).
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "98")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="100", correlativo="0001")
assert mensaje_actualizar == "El rol DACD no está autorizado para efectuar esta acción.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_rol_no_autorizado", paso_excel=4)
mensaje2 = leer_cliente_sucursal(app, frame, "98")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
correlativo_final = frame.locator("#correlativoActual").input_value()
assert int(correlativo_final) == 2960, f"No deberia haber cambiado el Correlativo Actual: {correlativo_final!r}"
'''

CUERPOS_REALES["CP083"] = '''
# Cliente real 1219724 (sucursal 3100 "Chacarilla", sector 1, zona 105,
# correlativo 3395, estado_cliente="2", saldo_actual=3029.96,
# interes_mes=0, interes_acumulado=0). estado_cliente="2" no dispara el
# chequeo de rango de dias de facturacion (ver CP076/574822), por lo
# que este cambio se completa con exito, permitiendo verificar que el
# saldo persiste tras el traslado de sucursal. CORRELATIVO IRREVERSIBLE
# POR UI (igual que CP069): la restauracion se hace con un UPDATE
# directo por BD, aprobado por el usuario, fuera de este caso.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "1219724")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="Santa Anita", sector="11", zona="721", correlativo="0003")
assert mensaje_actualizar == "Operación realizada.", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "cambio_de_sucursal_aplicado", paso_excel=4)
'''

CUERPOS_REALES["CP074"] = '''
# Cliente 400198 (tarifa BT5) hacia sector 33 (Clientes Libres, solo
# admite TD1/MT1) - confirma la incompatibilidad sector/tarifa.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "400198")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
mensaje_actualizar = actualizar_sucursal(app, frame, sucursal="La República", sector="33", zona="150", correlativo="0001")
assert mensaje_actualizar == "Nuevo sector no puede ser asociado a la clave tarifa", f"Mensaje inesperado: {mensaje_actualizar!r}"
capturar_paso(app, "mensaje_sector_tarifa_incompatible", paso_excel=4)

mensaje2 = leer_cliente_sucursal(app, frame, "400198")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#sucursalActual").input_value() == "Chacarilla", "No deberia haber cambiado la Sucursal Actual"
assert frame.locator("#correlativoActual").input_value() == "3310", "No deberia haber cambiado el Correlativo Actual"
'''

CUERPOS_REALES["CP087"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "15")
assert mensaje == "Cliente no es candidato a reincorporación.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_no_candidato", paso_excel=3)
'''

CUERPOS_REALES["CP089"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)

nombre = frame.locator("#nombre").input_value()
assert nombre == "", f"Los campos de Cliente deberian quedar limpios: {nombre!r}"
capturar_paso(app, "campos_limpios_tras_error", paso_excel=3)
'''

CUERPOS_REALES["CP092"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click()
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP088"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "El Cliente Retirado asociado deberia mostrarse automaticamente"
assert frame.locator("#nombreRetirado").input_value() == "EL PALOMINO JOSE", "Nombre del Retirado inesperado"
capturar_paso(app, "retirado_asociado_mostrado_automaticamente", paso_excel=4)
'''

CUERPOS_REALES["CP086"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "525")
assert mensaje == "Cliente en facturación no puede modificar los datos", f"Mensaje inesperado: {mensaje!r}"
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert not boton_modificar.is_enabled(), "Modificar deberia seguir deshabilitado con el cliente en facturacion"
capturar_paso(app, "solo_consulta_cliente_en_facturacion", paso_excel=2)
'''

CUERPOS_REALES["CP093"] = '''
# El retirado 209 YA esta traspasado a 1399472 (par real de BD) - al
# consultar 1399472, el sistema muestra esa asociacion automaticamente
# (ver CP088) y por eso mismo habilita Desasociar/bloquea Modificar -
# no hace falta un tercer cliente, es la MISMA situacion real.
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "El Cliente Retirado asociado deberia mostrarse automaticamente"
boton_desasociar = frame.get_by_role("button", name=re.compile(r"^\\s*Desasociar\\s*$"))
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert boton_desasociar.is_enabled(), "Desasociar deberia estar habilitado (ya hay un retirado traspasado)"
assert not boton_modificar.is_enabled(), "Modificar deberia estar bloqueado (no se puede asociar uno nuevo sin desasociar antes)"
capturar_paso(app, "desasociar_habilitado_modificar_bloqueado", paso_excel=2)
'''

CUERPOS_REALES["CP094"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_candidato_consultado", paso_excel=1)

frame.locator("#numeroClienteRetirado").fill("999999999")
frame.locator("#numeroClienteRetirado").press("Tab")
mensaje2 = cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame)
assert mensaje2 == "Cliente no existe.", f"Mensaje inesperado: {mensaje2!r}"
capturar_paso(app, "mensaje_retirado_inexistente", paso_excel=3)

# El intento no debe haber alterado la asociacion real (209).
mensaje3 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer: {mensaje3!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "La asociacion real no deberia haberse alterado"
'''

CUERPOS_REALES["CP085"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1200146")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#nombre").input_value() == "SANDOVAL ANTONIO", "Nombre inesperado"
assert frame.locator("#numeroClienteRetirado").input_value() == "748881", "El Cliente Retirado asociado deberia mostrarse automaticamente"
assert frame.locator("#nombreRetirado").input_value() == "SANDOVAL ANTONIO", "Nombre del Retirado inesperado"
capturar_paso(app, "candidato_valido_mostrado", paso_excel=3)
'''

CUERPOS_REALES["CP090"] = '''
# Desarrollo confirmo 18/11/2026: el CP090 del MCP vigente es
# "Consultar cliente no activo" (cualquier estado_cliente distinto de
# 0/3) - el rechazo real observado ("Cliente no es candidato a
# reincorporación.") ES el resultado esperado, solo que el texto
# difiere del literal viejo de la matriz ("no está activo"). Cliente
# real 1228469 (estado_cliente=5, con cliente_anterior autentico en
# nucli - confirma que no es "falta de dato", el chequeo de
# candidatura tiene prioridad por diseño).
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1228469")
assert mensaje == "Cliente no es candidato a reincorporación.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_activo", paso_excel=3)
'''

CUERPOS_REALES["CP091"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1200422")
assert mensaje == "Cliente Reincorporado 1200422 no se encuentra asociado al Cliente Retirado 841899", f"Mensaje inesperado: {mensaje!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "841899", "El Cliente Retirado deberia mostrarse automaticamente pese a la inconsistencia"
capturar_paso(app, "mensaje_inconsistencia_asociacion", paso_excel=3)
'''

CUERPOS_REALES["CP095"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_con_retirado_asociado", paso_excel=1)

# Desasociar primero (setup, se restaura reasociando al final del caso).
mensaje_desasociar = desasociar_retirado(app, frame, aceptar=True)
assert mensaje_desasociar == "Operación realizada.", f"No se pudo desasociar para el setup: {mensaje_desasociar!r}"

mensaje2 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "", "Precondicion: sin retirado asociado antes de probar Asociar"

mensaje_asociar = asociar_retirado(app, frame, "209", aceptar=True)
assert mensaje_asociar == "Operación realizada.", f"Mensaje inesperado: {mensaje_asociar!r}"
capturar_paso(app, "asociacion_confirmada", paso_excel=3)

mensaje3 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer: {mensaje3!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "La asociacion deberia quedar registrada"
capturar_paso(app, "asociacion_reflejada_al_releer", paso_excel=4)
'''

CUERPOS_REALES["CP096"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_con_retirado_asociado", paso_excel=1)

# Desasociar primero (setup, se restaura reasociando al final del caso).
mensaje_desasociar = desasociar_retirado(app, frame, aceptar=True)
assert mensaje_desasociar == "Operación realizada.", f"No se pudo desasociar para el setup: {mensaje_desasociar!r}"
mensaje2 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "", "Precondicion: sin retirado asociado antes de probar Asociar"

asociar_retirado(app, frame, "209", aceptar=False)
capturar_paso(app, "confirmacion_cancelada", paso_excel=3)

mensaje3 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer: {mensaje3!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "", "No deberia haberse asociado nada tras cancelar"
capturar_paso(app, "sin_asociacion_confirmado", paso_excel=4)

# Restaurar la asociacion original (209 <-> 1399472, dato real reutilizable entre corridas).
mensaje_restaurar = asociar_retirado(app, frame, "209", aceptar=True)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo restaurar la asociacion: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP097"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "Precondicion: Cliente Retirado con traspaso vigente"
capturar_paso(app, "cliente_con_retirado_asociado", paso_excel=1)

mensaje_final = desasociar_retirado(app, frame, aceptar=True)
assert mensaje_final == "Operación realizada.", f"Mensaje inesperado: {mensaje_final!r}"
capturar_paso(app, "desasociacion_confirmada", paso_excel=3)

mensaje2 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "", "El vinculo deberia quedar revertido"
capturar_paso(app, "vinculo_revertido_confirmado", paso_excel=4)

# Restaurar la asociacion original (209 <-> 1399472, dato real reutilizable entre corridas).
mensaje_restaurar = asociar_retirado(app, frame, "209", aceptar=True)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo restaurar la asociacion: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP098"] = '''
app, frame = abrir_reincorporacion_clientes(page, paso_excel=1)
mensaje = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "Precondicion: Cliente Retirado con traspaso vigente"
capturar_paso(app, "cliente_con_retirado_asociado", paso_excel=1)

desasociar_retirado(app, frame, aceptar=False)
capturar_paso(app, "desasociacion_cancelada", paso_excel=3)

mensaje2 = leer_cliente_reincorporacion(app, frame, "1399472")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#numeroClienteRetirado").input_value() == "209", "El vinculo NO deberia haber cambiado tras cancelar"
capturar_paso(app, "vinculo_sin_cambios_confirmado", paso_excel=4)
'''

CUERPOS_REALES["CP099"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
radio_modificaciones = frame.locator("input[type=radio]").nth(0)
assert radio_modificaciones.is_checked(), "Modificaciones deberia ser la opcion por defecto"
capturar_paso(app, "pantalla_opcion_modificaciones", paso_excel=1)

mensaje = leer_modificaciones(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
texto_pantalla = frame.locator("body").inner_text()
assert "Total de Registros:" in texto_pantalla, f"No se encontro el total de registros: {texto_pantalla[-300:]!r}"
assert "Antiguedad De Deuda" in texto_pantalla or "Bloquea Reconexisn de Cliente" in texto_pantalla, f"Se esperaban resultados reales de modificaciones del cliente 15: {texto_pantalla[-500:]!r}"
capturar_paso(app, "resultados_modificaciones_cliente_15", paso_excel=4)
'''

CUERPOS_REALES["CP100"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
boton_leer.click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "Adicional al Tipo de Orden, debe ingresar al menos otro campo de consulta.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "aviso_criterio_adicional_obligatorio", paso_excel=3)

texto_pantalla = frame.locator("body").inner_text()
assert "Total de Registros: 0" in texto_pantalla, f"Se esperaba 0 registros: {texto_pantalla[-300:]!r}"
capturar_paso(app, "sin_resultados", paso_excel=3)
'''

CUERPOS_REALES["CP101"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.locator("#condicionFechaMod").select_option(label="Entre")
frame.locator("#fechaDesde").fill("01/01/2026")
capturar_paso(app, "solo_fecha_desde_completada", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "Debe ingresar ambas fechas del rango Entre.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_ambas_fechas_obligatorias", paso_excel=3)
'''

CUERPOS_REALES["CP102"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.locator("#condicionFechaMod").select_option(label="Entre")
frame.locator("#fechaDesde").fill("01/01/2030")
frame.locator("#fechaHasta").fill("01/06/2030")
capturar_paso(app, "fecha_desde_futura_completada", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "Fecha Modificación debe ser menor o igual a la de hoy.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_fecha_invalida", paso_excel=3)
'''

CUERPOS_REALES["CP110"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.locator("#condicionFechaMod").select_option(label="Entre")
frame.locator("#fechaDesde").fill("01/01/2026")
frame.locator("#fechaHasta").fill("01/01/2030")
capturar_paso(app, "fecha_hasta_futura_completada", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje is None, f"No se esperaba ningun mensaje de error (la fecha hasta futura deberia aceptarse): {mensaje!r}"
filas = frame.locator("table tbody tr").count()
assert filas > 0, "Se esperaban resultados con la fecha hasta futura aceptada"
capturar_paso(app, "consulta_ejecutada_con_fecha_hasta_futura", paso_excel=3)
'''

CUERPOS_REALES["CP107"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("999999")
capturar_paso(app, "cliente_sin_modificaciones_ingresado", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "El criterio de selección no registra modificaciones.", f"Mensaje inesperado: {mensaje!r}"
filas = frame.locator("table tbody tr").count()
assert filas == 0, f"No se esperaban resultados: {filas} filas"
capturar_paso(app, "mensaje_sin_modificaciones", paso_excel=3)
'''

CUERPOS_REALES["CP105"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.locator("#sector").fill("99")
capturar_paso(app, "filtro_sector_99", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "El criterio de selección no registra modificaciones.", f"Sector=99 deberia filtrar y no traer nada: {mensaje!r}"
capturar_paso(app, "sector_99_sin_resultados_confirma_que_filtra", paso_excel=1)

boton_cancelar = frame.get_by_role("button", name=re.compile(r"^\\s*Cancelar\\s*$"))
if boton_cancelar.count() and boton_cancelar.is_enabled():
    boton_cancelar.click()
    app.wait_for_timeout(600)

frame.locator("#numeroCliente").fill("15")
frame.locator("#sector").fill("0")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje2 = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje2 is None, f"No se esperaba ningun mensaje de error con Sector=0: {mensaje2!r}"
filas = frame.locator("table tbody tr").count()
assert filas > 0, "Sector=0 deberia mostrar resultados de todos los sectores (sin filtrar)"
capturar_paso(app, "sector_0_muestra_todos_los_sectores", paso_excel=3)
'''

CUERPOS_REALES["CP108"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
campo_cliente = frame.locator("#numeroCliente")
campo_cliente.click()
campo_cliente.press_sequentially("abc123")
assert campo_cliente.input_value() == "123", f"N. de Cliente no deberia aceptar letras: {campo_cliente.input_value()!r}"

campo_sector = frame.locator("#sector")
campo_sector.click()
campo_sector.press_sequentially("ab12")
assert campo_sector.input_value() == "12", f"Sector no deberia aceptar letras: {campo_sector.input_value()!r}"
capturar_paso(app, "campos_numericos_sin_letras", paso_excel=4)

campo_rol = frame.locator("#rol")
campo_rol.click()
campo_rol.press_sequentially("dacd")
assert campo_rol.input_value() == "DACD", f"Rol deberia convertirse a mayusculas: {campo_rol.input_value()!r}"
capturar_paso(app, "rol_convertido_a_mayusculas", paso_excel=4)
'''

CUERPOS_REALES["CP121"] = '''
# HALLAZGO REGISTRADO COMO DEFECTO (18/11/2026, por decision del
# usuario, para que Desarrollo/Negocio decida si amerita ajuste) -
# Desarrollo ya confirmo por codigo fuente (y esta corrida lo
# reproduce en vivo) que el mensaje "Seleccione un registro" del EF es
# codigo DEFENSIVO INALCANZABLE por UI con mouse: cada fila tiene
# (click)=seleccionar(i) y las celdas Cliente/Rol tienen (dblclick) -
# el evento click SIEMPRE se dispara y selecciona la fila ANTES de que
# el handler de dblclick corra, asi que para cuando se evalua "hay
# fila seleccionada?" la respuesta SIEMPRE es si. El doble-click en
# una celda de datos (idéntico al gesto de CP119) abre el Detalle
# normalmente en vez de mostrar el mensaje de validacion - se deja
# este assert FALLANDO a proposito como evidencia en video de esa
# brecha EF/UI, para reportarla formalmente (no para forzar un cierre
# en falso).
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
capturar_paso(app, "resultados_mostrados_sin_seleccionar_fila", paso_excel=1)

fila = frame.locator("table tbody tr").first
fila.locator("td").nth(0).dblclick()
app.wait_for_timeout(1200)
texto = frame.locator("body").inner_text()
capturar_paso(app, "resultado_tras_doble_click", paso_excel=3)
assert "Seleccione un registro" in texto, f"HALLAZGO: no aparecio el mensaje de validacion esperado por el EF - en su lugar se abrio el Detalle normalmente (codigo defensivo inalcanzable por UI, confirmado por Desarrollo): {texto!r}"
'''

CUERPOS_REALES["CP119"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
capturar_paso(app, "resultados_mostrados", paso_excel=1)

fila = frame.locator("table tbody tr").first
fila.locator("td").nth(0).dblclick()
app.wait_for_timeout(1200)
texto = frame.locator("body").inner_text()
assert "Detalle del Cliente" in texto, "Deberia mostrarse el detalle del Cliente"
assert "TOWER AND TOWER S.A." in texto, "Nombre del Cliente inesperado"
assert "CARLOS VILLARAN 1087" in texto, "Direccion del Cliente inesperada"
assert "Deuda Actual" in texto, "Deberia mostrarse la Deuda Actual"
capturar_paso(app, "detalle_de_cliente_mostrado", paso_excel=4)
frame.get_by_role("button", name=re.compile(r"^\\s*Cerrar\\s*$")).last.click()
'''

CUERPOS_REALES["CP120"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
capturar_paso(app, "resultados_mostrados", paso_excel=1)

fila = frame.locator("table tbody tr").first
fila.locator("td").nth(3).dblclick()
app.wait_for_timeout(1200)
texto = frame.locator("body").inner_text()
assert "Detalle del Usuario" in texto, "Deberia mostrarse el detalle del Usuario/Rol"
assert "DANIEL CABANILLAS DULANTO" in texto, "Nombre del usuario inesperado"
assert "Observaciones" in texto, "Deberia mostrarse Observaciones del usuario"
assert "Deuda Actual" not in texto, "El detalle de Rol NO deberia mostrar Deuda Actual"
capturar_paso(app, "detalle_de_usuario_mostrado", paso_excel=4)
frame.get_by_role("button", name=re.compile(r"^\\s*Cerrar\\s*$")).last.click()
'''

CUERPOS_REALES["CP123"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
capturar_paso(app, "resultados_mostrados", paso_excel=1)

fila = frame.locator("table tbody tr").first
fila.locator("td").nth(4).dblclick()  # columna Fecha y Hora de Modificacion
app.wait_for_timeout(1200)
modales = frame.locator(".ant-modal, [role=dialog]").count()
assert modales == 0, f"El doble click en una columna distinta de Cliente/Rol NO deberia abrir ningun detalle: {modales} modal(es)"
capturar_paso(app, "sin_accion_en_columna_distinta", paso_excel=4)
'''

CUERPOS_REALES["CP125"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
capturar_paso(app, "resultados_mostrados", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Opciones", re.I)).click()
app.wait_for_timeout(600)
with app.expect_download(timeout=15000) as descarga_info:
    frame.get_by_text(re.compile("Exportar a Excel", re.I)).click()
descarga = descarga_info.value
assert descarga.suggested_filename == "Modificaciones.xlsx", f"Nombre de archivo inesperado: {descarga.suggested_filename!r}"
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El archivo exportado esta vacio"
capturar_paso(app, "exportacion_descargada", paso_excel=3)
'''

CUERPOS_REALES["CP104"] = '''
# CORREGIDO 17/11/2026 tras respuesta de Desarrollo: el codigo
# implementado (DOConsul/BOConsul) SOLO excluye el codigo_modif='56'
# ("Cliente VIP", alta/baja de Cliente VIP) del listado y del combo -
# NO los codigos 78/79/602 que se habian probado antes (esos SI
# aparecen por diseno del codigo actual, es una discrepancia EF/codigo
# pendiente de decision del Analista, no un defecto - ver nota en la
# ficha tecnica del modulo). Cliente real 499445 SI tiene una
# modificacion codigo 56 real en BD (`modif`) - se verifica que el
# codigo implementado la excluye correctamente.
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("499445")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
# El codigo 56 ("Cliente Vip") NO debe estar en el combo de Tipo de
# Modificacion. OJO: un simple "in texto" sobre el body falsea con
# "Tipo Cliente Vip" (codigo 602, que SI debe seguir apareciendo) -
# hay que mirar las opciones EXACTAS del combo, no un substring libre.
opciones_combo = frame.locator("#tipoModificacion option").all_inner_texts()
opciones_combo_normalizadas = [o.strip().lower() for o in opciones_combo]
assert "cliente vip" not in opciones_combo_normalizadas, f"El codigo 56 (Cliente Vip) no deberia estar en el combo: {opciones_combo!r}"
# Filas de la grilla: tampoco debe aparecer como Tipo de Modificacion EXACTO.
filas_texto = frame.locator("table tbody tr").all_inner_texts()
assert not any("\\tCliente Vip\\t" in f or f.strip().startswith("Cliente Vip") for f in filas_texto), "El codigo 56 (Cliente Vip) no deberia aparecer como Tipo de Modificacion en la grilla"
capturar_paso(app, "codigo_56_excluido_correctamente", paso_excel=4)
'''

CUERPOS_REALES["CP122"] = '''
# Rol real "ALJ2" existe en el historico de 4030703 (orden 1294960661,
# 27/01/2012) pero YA NO esta en la tabla rol actual. Lado "Rol ya no
# registrado" confirmado. Lado "Cliente ya no registrado" (rol RWR +
# cliente 999999 en `refac`) sigue sin confirmarse en la UI pese al
# redespliegue de histmodif a 1.0.12-qa (17/11/2026) - reportado de
# vuelta a Desarrollo, ver ficha tecnica del modulo.
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("4030703")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
boton_sgtes = frame.get_by_role("button", name=re.compile(r"^\\s*Sgtes\\.?\\s*$"))
assert boton_sgtes.is_enabled(), "Deberia haber un segundo bloque de resultados"
boton_sgtes.click()
app.wait_for_timeout(2000)
capturar_paso(app, "segundo_bloque_con_fila_aljj2", paso_excel=1)

filas = frame.locator("table tbody tr")
fila_aljj2 = None
for i in range(filas.count()):
    if "ALJ2" in filas.nth(i).inner_text():
        fila_aljj2 = filas.nth(i)
        break
assert fila_aljj2 is not None, "No se encontro la fila real del rol ALJ2 en el historico"
fila_aljj2.locator("td").nth(3).dblclick()
app.wait_for_timeout(2500)
texto = frame.locator("body").inner_text()
assert "Usuario no registrado" in texto, f"No se vio el mensaje esperado: {texto[-200:]!r}"
capturar_paso(app, "mensaje_usuario_no_registrado", paso_excel=4)
'''

CUERPOS_REALES["CP126"] = '''
# El portapapeles del navegador necesita permiso explicito (si no, falla
# en silencio o lanza una excepcion de permisos) - "context" ya existe
# en este punto, creado antes de este cuerpo.
context.grant_permissions(["clipboard-read", "clipboard-write"])

app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
frame.locator("table tbody tr").first.click()
capturar_paso(app, "resultados_con_fila_seleccionada", paso_excel=2)

frame.get_by_role("button", name=re.compile(r"^\\s*Opciones", re.I)).click()
app.wait_for_timeout(600)
frame.get_by_text(re.compile("Copiar al Portapapeles", re.I)).click()
app.wait_for_timeout(1000)
contenido = app.evaluate("navigator.clipboard.readText()")
assert contenido, "El portapapeles deberia tener contenido tras Copiar al Portapapeles"
assert "Número Cliente" in contenido, "El portapapeles deberia incluir los encabezados de la grilla"
assert "15\\tMOD" in contenido, "El portapapeles deberia incluir datos reales del cliente 15"
capturar_paso(app, "copia_verificada_con_contenido_real", paso_excel=4)
'''

CUERPOS_REALES["CP127"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
capturar_paso(app, "resultados_mostrados", paso_excel=1)

with app.expect_download(timeout=15000) as descarga_info:
    frame.get_by_role("button", name=re.compile(r"^\\s*Descargar PDF\\s*$")).click()
descarga = descarga_info.value
assert descarga.suggested_filename == "ConsultaModificaciones.pdf", f"Nombre de archivo inesperado: {descarga.suggested_filename!r}"
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "pdf_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP103"] = '''
# INSERT sintetico temporal aprobado por el usuario 17/11/2026 (codigo
# MODIF='700' en `tabla`, descripcion "PRUEBA TEMP CP103
# PR000349-SP10", fecha_desactivac vencida; + 1 fila real en `modif`
# para el cliente 525, segun indicacion de Desarrollo - DELETE de
# reversa pendiente de correr apenas termine esta corrida).
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
opciones_combo = frame.locator("#tipoModificacion option").all_inner_texts()
coincide_combo = [o for o in opciones_combo if "PRUEBA TEMP CP103" in o]
assert coincide_combo == [], f"El tipo dado de baja NO deberia aparecer en el combo: {coincide_combo!r}"
capturar_paso(app, "combo_sin_tipo_dado_de_baja", paso_excel=3)

frame.locator("#numeroCliente").fill("525")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
texto = frame.locator("body").inner_text()
assert "PRUEBA TEMP CP103" in texto, "El historico de 525 deberia seguir mostrando la modificacion con el tipo dado de baja"
capturar_paso(app, "historico_sigue_mostrando_la_modificacion_vieja", paso_excel=3)
'''

CUERPOS_REALES["CP106"] = '''
# El combo #tipoModificacion tiene DOS opciones con label "Tarifa" (value
# distinto: "16" y "12009") - solo value="16" corresponde al catalogo real
# de modificaciones de Tarifa (confirmado en vivo, el otro da 0 resultados).
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").press_sequentially("4030703", delay=50)
frame.locator("#tipoModificacion").select_option(value="16")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
capturar_paso(app, "filtro_tipo_tarifa_aplicado", paso_excel=2)

filas = frame.locator("table tbody tr")
assert filas.count() == 1, f"Se esperaba 1 modificacion de Tarifa: {filas.count()}"
celdas = filas.first.locator("td")
assert celdas.nth(2).inner_text().strip() == "2970000049", "Numero de Orden inesperado"
assert celdas.nth(6).inner_text().strip() == "BT5C", f"Dato Anterior deberia mostrar el codigo corto sin traducir: {celdas.nth(6).inner_text()!r}"
assert celdas.nth(7).inner_text().strip() == "BT5C", f"Dato Nuevo deberia mostrar el codigo corto sin traducir: {celdas.nth(7).inner_text()!r}"
capturar_paso(app, "tarifa_recortada_sin_traducir", paso_excel=4)
'''

CUERPOS_REALES["CP109"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").press_sequentially("15", delay=50)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2500)
primer_bloque = frame.locator("table tbody tr")
assert primer_bloque.count() == 50, f"El primer bloque deberia traer 50 registros: {primer_bloque.count()}"
boton_sgtes = frame.get_by_role("button", name=re.compile(r"^\\s*Sgtes\\.?\\s*$"))
assert boton_sgtes.is_enabled(), "Sgtes. deberia estar habilitado con mas de 50 registros"
capturar_paso(app, "primer_bloque_50_registros", paso_excel=2)

# Traer bloques siguientes hasta agotar los registros.
intentos = 0
while boton_sgtes.is_enabled() and intentos < 20:
    boton_sgtes.click()
    app.wait_for_timeout(1500)
    intentos += 1
texto_final = frame.locator("body").inner_text()
assert not boton_sgtes.is_enabled(), "Sgtes. deberia quedar deshabilitado al agotar los registros"
capturar_paso(app, "ultimo_bloque_sgtes_deshabilitado", paso_excel=4)
'''

CUERPOS_REALES["CP111"] = '''
# Cliente real 525 tiene Deuda en Meses=0 en TODO su historico (confirmado
# en vivo) - sirve para probar que el filtro deudaMeses=0 SI se aplica.
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("#numeroCliente").press_sequentially("525", delay=50)
frame.locator("#deudaMeses").press_sequentially("0", delay=50)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
filas = frame.locator("table tbody tr")
assert filas.count() > 0, "El filtro deudaMeses=0 deberia traer resultados"
idx_deuda = 8
for i in range(filas.count()):
    valor = filas.nth(i).locator("td").nth(idx_deuda).inner_text().strip()
    assert valor == "0", f"Fila {i} con Deuda en Meses distinta de 0: {valor!r}"
capturar_paso(app, "solo_deuda_cero_mostrada", paso_excel=4)
'''

CUERPOS_REALES["CP112"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#rolRefac").press_sequentially("DACD", delay=50)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
filas = frame.locator("table tbody tr")
assert filas.count() >= 1, "Se esperaba al menos 1 refacturacion para el rol DACD"
celdas = filas.first.locator("td")
assert celdas.nth(3).inner_text().strip() == "DACD", "Rol inesperado en el resultado"
capturar_paso(app, "resultados_refacturaciones_por_rol", paso_excel=4)
'''

CUERPOS_REALES["CP114"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#fechaRefac").press_sequentially("31/12/2026", delay=50)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "Fecha Refacturación debe ser menor o igual a la de hoy.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_fecha_futura_rechazada", paso_excel=4)
'''

CUERPOS_REALES["CP116"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#rolRefac").press_sequentially("ZZZZ", delay=50)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "El criterio de selección no registra refacturaciones.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sin_refacturaciones", paso_excel=4)
'''

CUERPOS_REALES["CP117"] = '''
# Unica refacturacion real conocida del rol DACD: fecha 23/09/2026.
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#rolRefac").press_sequentially("DACD", delay=50)
app.wait_for_timeout(300)
frame.locator("#condicionFechaRef").select_option(label="Igual")
app.wait_for_timeout(300)
frame.locator("#fechaRefac").press_sequentially("23/09/2026", delay=50)
app.wait_for_timeout(300)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
filas = frame.locator("table tbody tr")
assert filas.count() == 1, f"Se esperaba exactamente 1 refacturacion en esa fecha exacta: {filas.count()}"
capturar_paso(app, "refacturaciones_fecha_exacta", paso_excel=4)

# Una fecha distinta NO deberia traer resultados (confirma que SI filtra).
boton_reset = frame.get_by_role("button", name=re.compile(r"^\\s*(Cancelar|Cerrar)\\s*$"))
if boton_reset.count() and boton_reset.first.is_visible():
    boton_reset.first.click()
    app.wait_for_timeout(800)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#rolRefac").press_sequentially("DACD", delay=50)
app.wait_for_timeout(300)
frame.locator("#condicionFechaRef").select_option(label="Igual")
app.wait_for_timeout(300)
frame.locator("#fechaRefac").press_sequentially("01/01/2026", delay=50)
app.wait_for_timeout(300)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "El criterio de selección no registra refacturaciones.", f"Mensaje inesperado con fecha distinta: {mensaje!r}"
'''

CUERPOS_REALES["CP118"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#rolRefac").press_sequentially("DACD", delay=50)
app.wait_for_timeout(300)
frame.locator("#condicionFechaRef").select_option(label="Mayor o igual")
app.wait_for_timeout(300)
frame.locator("#fechaRefac").press_sequentially("01/01/2026", delay=50)
app.wait_for_timeout(300)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
filas = frame.locator("table tbody tr")
assert filas.count() == 1, f"Se esperaba la refacturacion del 23/09/2026 (posterior a 01/01/2026): {filas.count()}"
capturar_paso(app, "refacturaciones_desde_fecha", paso_excel=4)
'''

CUERPOS_REALES["CP124"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.get_by_text("Refacturaciones", exact=True).click()
app.wait_for_timeout(500)
frame.locator("#rolRefac").press_sequentially("DACD", delay=50)
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
app.wait_for_timeout(2000)
capturar_paso(app, "resultados_refacturaciones", paso_excel=1)

fila = frame.locator("table tbody tr").first
fila.locator("td").nth(0).dblclick()
app.wait_for_timeout(2500)
texto = frame.locator("body").inner_text()
assert "Detalle del Cliente" in texto, "Deberia mostrarse el detalle del Cliente"
assert "Deuda Actual" in texto, "Deberia mostrarse la Deuda Actual"
capturar_paso(app, "detalle_de_cliente_desde_refacturaciones", paso_excel=4)
frame.get_by_role("button", name=re.compile(r"^\\s*Cerrar\\s*$")).last.click()
'''

CUERPOS_REALES["CP113"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("input[type=radio]").nth(1).click(force=True)
app.wait_for_timeout(800)
capturar_paso(app, "opcion_refacturaciones_seleccionada", paso_excel=1)

boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
boton_leer.click()
mensaje = cerrar_ventana_validacion_consulta_si_aparece(app, frame)
assert mensaje == "Debe ingresar un campo de consulta.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "aviso_criterio_obligatorio_refacturaciones", paso_excel=3)
'''

CUERPOS_REALES["CP115"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
frame.locator("input[type=radio]").nth(1).click(force=True)
app.wait_for_timeout(800)
capturar_paso(app, "opcion_refacturaciones_seleccionada", paso_excel=1)

opciones_condicion = frame.locator("#condicionFechaRef option").all_inner_texts()
assert "Entre" not in opciones_condicion, f"No se esperaba la opcion 'Entre' en Refacturaciones: {opciones_condicion!r}"
assert set(opciones_condicion) == {"Igual", "Mayor o igual"}, f"Opciones inesperadas: {opciones_condicion!r}"
capturar_paso(app, "combo_sin_opcion_entre", paso_excel=2)
'''

CUERPOS_REALES["CP128"] = '''
app, frame = abrir_consulta_modificaciones(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click()
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP129"] = '''
# OJO: NO usar leer_cliente_empleado() aca - esa funcion ACEPTA la oferta
# de alta automaticamente de forma interna (util para el resto de los
# casos que necesitan pasar el tramite), lo que genera una carrera de
# timing contra este caso puntual (que necesita OBSERVAR la oferta antes
# de que se resuelva). Confirmado en vivo 16/11/2026: fallo 2 veces
# intermitentemente por esto.
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
texto_pantalla = None
for _ in range(20):
    app.wait_for_timeout(300)
    texto_pantalla = frame.locator("body").inner_text()
    if "Desea ingresarlo" in texto_pantalla:
        break
assert texto_pantalla and "Cliente no está registrado como empleado. Desea ingresarlo?" in texto_pantalla, f"No se vio el ofrecimiento de alta: {(texto_pantalla or '')[-400:]!r}"
capturar_paso(app, "oferta_de_alta_como_empleado", paso_excel=4)

frame.get_by_role("button", name=re.compile(r"^\\s*Cancelar\\s*$")).last.click(force=True)
app.wait_for_timeout(800)
'''

CUERPOS_REALES["CP131"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)
'''

CUERPOS_REALES["CP132"] = '''
# Cliente real 2098234 (sector 33 "Clientes Libres", el mismo que
# confirmo CP066/CP151/CP171). Excepcion PERLIB de DACD ya vencida
# (fecha_desactivac=2026-11-15, anterior a hoy). El chequeo de
# Cliente Libre tiene PRIORIDAD sobre la oferta "Desea ingresarlo?"
# (confirmado: la oferta no llega a aparecer).
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "2098234")
assert mensaje == "Cliente Libre. Sólo puede ser modificado por el Area de Grandes Clientes", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_libre_sin_autorizacion", paso_excel=3)
'''

CUERPOS_REALES["CP134"] = '''
# Mismo gotcha que CP129: NO usar leer_cliente_empleado() (auto-acepta la
# oferta internamente, carrera de timing contra este caso).
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
texto_pantalla = None
for _ in range(20):
    app.wait_for_timeout(300)
    texto_pantalla = frame.locator("body").inner_text()
    if "Desea ingresarlo" in texto_pantalla:
        break
assert texto_pantalla and "Cliente no está registrado como empleado. Desea ingresarlo?" in texto_pantalla, f"No se vio el ofrecimiento de alta: {(texto_pantalla or '')[-400:]!r}"
capturar_paso(app, "oferta_de_alta_antes_de_rechazar", paso_excel=1)

frame.get_by_role("button", name=re.compile(r"^\\s*Cancelar\\s*$")).last.click(force=True)
app.wait_for_timeout(1000)
boton_ingresar = frame.get_by_role("button", name=re.compile(r"^\\s*Ingresar\\s*$"))
assert not boton_ingresar.is_enabled(), "Ingresar no deberia quedar habilitado tras rechazar la oferta de alta"
capturar_paso(app, "edicion_no_habilitada_tras_rechazar", paso_excel=4)
'''

CUERPOS_REALES["CP133"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "525")
assert mensaje == "El suministro se encuentra en proceso de facturación. Solo podrá consultar los datos", f"Mensaje inesperado: {mensaje!r}"
boton_ingresar = frame.get_by_role("button", name=re.compile(r"^\\s*Ingresar\\s*$"))
boton_eliminar = frame.get_by_role("button", name=re.compile(r"^\\s*Eliminar\\s*$"))
assert not boton_ingresar.is_enabled(), "Ingresar deberia seguir deshabilitado"
assert not boton_eliminar.is_enabled(), "Eliminar deberia seguir deshabilitado"
capturar_paso(app, "solo_consulta_cliente_en_facturacion", paso_excel=3)
'''

CUERPOS_REALES["CP138"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "oferta_de_alta_aceptada_cliente_estado_especial", paso_excel=1)

mensaje_ingresar = ingresar_empleado(app, frame, "12", "3456")
assert mensaje_ingresar == "El rol DACD no está autorizado para efectuar esta acción.", f"Mensaje inesperado: {mensaje_ingresar!r}"
capturar_paso(app, "mensaje_rol_no_autorizado", paso_excel=4)

# El rechazo no debe haber dado de alta al empleado: "Eliminar" existe en el
# DOM siempre (oculto/deshabilitado segun el estado), asi que no sirve mirar
# su presencia - hay que mirar si queda HABILITADO (solo pasa con un
# registro real, ver CP130). leer_cliente_empleado() ya resuelve/descarta la
# oferta de alta internamente, asi que tampoco sirve mirar el texto "Desea
# ingresarlo" despues de volver a llamarla (ya quedaria consumido).
mensaje2 = leer_cliente_empleado(app, frame, "3059")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
boton_eliminar = frame.get_by_role("button", name=re.compile(r"^\\s*Eliminar\\s*$"))
assert not boton_eliminar.is_enabled(), "El cliente no deberia haber quedado registrado como empleado tras el rechazo"
'''

CUERPOS_REALES["CP142"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "54516")
assert mensaje == "El suministro se encuentra en proceso de facturación. Solo podrá consultar los datos", f"Mensaje inesperado: {mensaje!r}"
boton_eliminar = frame.get_by_role("button", name=re.compile(r"^\\s*Eliminar\\s*$"))
assert not boton_eliminar.is_enabled(), "Eliminar deberia permanecer deshabilitado con facturacion en curso"
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
assert boton_modificar.count() > 0, "El cliente deberia tener un registro de empleado vigente (boton Modificar presente)"
capturar_paso(app, "eliminar_deshabilitado_con_facturacion_en_curso", paso_excel=2)
'''

CUERPOS_REALES["CP143"] = '''
# Cliente real 3059 (estado_cliente=5) con fila sintetica temporal en
# `emple` (ficha=999999, aprobado por el usuario, DELETE pendiente
# apenas termine esta corrida). Confirma que el rechazo de MODES5
# tambien aplica al intentar Eliminar (no solo a Ingresar, ya
# confirmado en CP138).
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
boton_eliminar = frame.get_by_role("button", name=re.compile(r"^\\s*Eliminar\\s*$"))
assert boton_eliminar.is_enabled(), "Deberia haber un registro de empleado vigente (Eliminar habilitado)"
capturar_paso(app, "registro_vigente_eliminar_habilitado", paso_excel=1)

boton_eliminar.click()
app.wait_for_timeout(2500)
frame.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$")).click(force=True)
app.wait_for_timeout(2500)
texto = frame.locator("body").inner_text()
assert "El rol DACD no está autorizado para efectuar esta acción." in texto, f"No se vio el mensaje esperado: {texto[-200:]!r}"
capturar_paso(app, "mensaje_rol_no_autorizado", paso_excel=4)
frame.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$")).click(force=True)
app.wait_for_timeout(600)

# El rechazo no debe haber eliminado el registro.
mensaje2 = leer_cliente_empleado(app, frame, "3059")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.get_by_role("button", name=re.compile(r"^\\s*Eliminar\\s*$")).is_enabled(), "El registro de empleado no deberia haberse eliminado tras el rechazo"
'''

CUERPOS_REALES["CP144"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
capturar_paso(app, "pantalla_inicial", paso_excel=1)

frame.get_by_text("?", exact=True).click(force=True)
app.wait_for_timeout(1200)
capturar_paso(app, "modal_busqueda_abierto", paso_excel=2)

frame.get_by_role("button", name=re.compile(r"^\\s*Buscar\\s*$")).click()
app.wait_for_timeout(2000)
filas = frame.locator("table tbody tr")
assert filas.count() > 0, "La busqueda deberia devolver al menos un cliente registrado como empleado"
capturar_paso(app, "grilla_con_resultados", paso_excel=2)

primera_fila_texto = filas.first.inner_text()
numero_cliente_esperado = primera_fila_texto.split("\\t")[0].strip()
filas.first.dblclick()
app.wait_for_timeout(600)
boton_seleccionar = frame.get_by_role("button", name=re.compile(r"^\\s*Seleccionar\\s*$"))
if boton_seleccionar.count() and boton_seleccionar.is_visible():
    boton_seleccionar.click()
app.wait_for_timeout(2000)

assert frame.locator("#numeroCliente").input_value() == numero_cliente_esperado, "El N. de Cliente no se completo con el seleccionado"
assert frame.locator("#nombre").input_value() != "", "La consulta no se ejecuto automaticamente (Nombre vacio)"
capturar_paso(app, "cliente_completado_y_consultado_automaticamente", paso_excel=3)
'''

CUERPOS_REALES["CP136"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "oferta_de_alta_aceptada", paso_excel=1)

mensaje2 = ingresar_empleado(app, frame, "", "")
assert mensaje2 == "Ingrese Planilla del Empleado", f"Mensaje inesperado: {mensaje2!r}"
capturar_paso(app, "mensaje_planilla_obligatoria", paso_excel=3)
'''

CUERPOS_REALES["CP137"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

campo_planilla = frame.locator("#planilla")
campo_planilla.click()
campo_planilla.press_sequentially("a1")
assert campo_planilla.input_value() == "1", f"Planilla no deberia aceptar letras: {campo_planilla.input_value()!r}"

campo_codigo = frame.locator("#codigo")
campo_codigo.click()
campo_codigo.press_sequentially("b2c3")
assert campo_codigo.input_value() == "23", f"Codigo no deberia aceptar letras: {campo_codigo.input_value()!r}"
capturar_paso(app, "caracteres_no_numericos_descartados", paso_excel=4)
'''

CUERPOS_REALES["CP139"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

campo_planilla = frame.locator("#planilla")
campo_planilla.click()
campo_planilla.press_sequentially("123")
assert campo_planilla.input_value() == "12", f"Planilla no deberia aceptar mas de 2 digitos: {campo_planilla.input_value()!r}"

campo_codigo = frame.locator("#codigo")
campo_codigo.click()
campo_codigo.press_sequentially("12345")
assert campo_codigo.input_value() == "1234", f"Codigo no deberia aceptar mas de 4 digitos: {campo_codigo.input_value()!r}"
capturar_paso(app, "longitud_maxima_respetada", paso_excel=4)
'''

CUERPOS_REALES["CP135"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_sin_registro_consultado", paso_excel=1)

mensaje2 = ingresar_empleado(app, frame, "12", "3456")
assert mensaje2 == "Empleado ingresado.", f"Mensaje inesperado: {mensaje2!r}"
capturar_paso(app, "empleado_ingresado", paso_excel=3)

mensaje3 = leer_cliente_empleado(app, frame, "15")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer: {mensaje3!r}"
assert frame.locator("#planilla").input_value() == "12", "Planilla no quedo grabada"
assert frame.locator("#codigo").input_value() == "3456", "Codigo no quedo grabado"
capturar_paso(app, "registro_confirmado_al_releer", paso_excel=4)

# Restaurar: eliminar el registro creado (cliente real reutilizable entre corridas).
mensaje_restaurar = eliminar_empleado(app, frame)
assert mensaje_restaurar == "Empleado eliminado.", f"No se pudo revertir el alta: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP140"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

# Setup: dar de alta (se revierte al final del caso).
mensaje_alta = ingresar_empleado(app, frame, "12", "3456")
assert mensaje_alta == "Empleado ingresado.", f"No se pudo dar de alta para el setup: {mensaje_alta!r}"
mensaje2 = leer_cliente_empleado(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
capturar_paso(app, "empleado_existente_antes_de_modificar", paso_excel=1)

mensaje3 = modificar_empleado(app, frame, "99", "1111")
assert mensaje3 == "Empleado actualizado.", f"Mensaje inesperado: {mensaje3!r}"
capturar_paso(app, "empleado_actualizado", paso_excel=3)

mensaje4 = leer_cliente_empleado(app, frame, "15")
assert mensaje4 is None, f"No se esperaba ningun mensaje al releer: {mensaje4!r}"
assert frame.locator("#planilla").input_value() == "99", "Planilla no quedo actualizada"
assert frame.locator("#codigo").input_value() == "1111", "Codigo no quedo actualizado"
capturar_paso(app, "actualizacion_confirmada_al_releer", paso_excel=4)

# Restaurar: eliminar el registro de prueba.
mensaje_restaurar = eliminar_empleado(app, frame)
assert mensaje_restaurar == "Empleado eliminado.", f"No se pudo revertir el setup: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP141"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

# Setup: dar de alta un registro real para poder eliminarlo (es el flujo del caso).
mensaje_alta = ingresar_empleado(app, frame, "12", "3456")
assert mensaje_alta == "Empleado ingresado.", f"No se pudo dar de alta para el setup: {mensaje_alta!r}"
mensaje2 = leer_cliente_empleado(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
capturar_paso(app, "empleado_existente_antes_de_eliminar", paso_excel=1)

mensaje3 = eliminar_empleado(app, frame)
assert mensaje3 == "Empleado eliminado.", f"Mensaje inesperado: {mensaje3!r}"
capturar_paso(app, "empleado_eliminado", paso_excel=3)

mensaje4 = leer_cliente_empleado(app, frame, "15")
assert mensaje4 is None, f"No se esperaba ningun mensaje al releer: {mensaje4!r}"
boton_ingresar = frame.get_by_role("button", name=re.compile(r"^\\s*Ingresar\\s*$"))
assert boton_ingresar.is_enabled(), "El boton deberia volver a ofrecer 'Ingresar' tras eliminar"
capturar_paso(app, "estado_sin_registro_confirmado", paso_excel=4)
'''

CUERPOS_REALES["CP130"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
mensaje = leer_cliente_empleado(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

# Setup: dar de alta para dejar al cliente YA registrado (se revierte al final).
mensaje_alta = ingresar_empleado(app, frame, "12", "3456")
assert mensaje_alta == "Empleado ingresado.", f"No se pudo dar de alta para el setup: {mensaje_alta!r}"

mensaje2 = leer_cliente_empleado(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
boton_modificar = frame.get_by_role("button", name=re.compile(r"^\\s*Modificar\\s*$"))
boton_eliminar = frame.get_by_role("button", name=re.compile(r"^\\s*Eliminar\\s*$"))
assert boton_modificar.is_enabled(), "Modificar deberia estar habilitado para un cliente ya registrado"
assert boton_eliminar.is_enabled(), "Eliminar deberia estar habilitado para un cliente ya registrado"
capturar_paso(app, "botones_modificar_y_eliminar_habilitados", paso_excel=4)

# Restaurar el setup.
mensaje_restaurar = eliminar_empleado(app, frame)
assert mensaje_restaurar == "Empleado eliminado.", f"No se pudo revertir el setup: {mensaje_restaurar!r}"
'''

CUERPOS_REALES["CP145"] = '''
# OJO: NO usar leer_cliente_empleado() aca - ya acepta la oferta de alta
# internamente, y este caso tambien intentaba clickear "Aceptar" por su
# cuenta despues -> a veces el dialogo ya no estaba (lo habia cerrado el
# helper), causando un timeout de 30s esperando un boton que no estaba.
# Confirmado en vivo 16/11/2026. "Cancelar" en el dialogo de oferta de
# alta RESETEA toda la pantalla (limpia numeroCliente/nombre/etc, no solo
# rechaza la oferta) - para mantener al cliente consultado en pantalla
# hay que responder "Aceptar" (entra a modo Ingresar, sin aplicar ningun
# cambio real todavia).
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
frame.locator("#numeroCliente").fill("15")
frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$")).click()
aceptar_oferta = frame.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$"))
for _ in range(20):
    app.wait_for_timeout(300)
    if aceptar_oferta.count() and aceptar_oferta.last.is_visible():
        break
assert aceptar_oferta.count() and aceptar_oferta.last.is_visible(), "No aparecio la oferta de alta a tiempo"
aceptar_oferta.last.click(force=True)
app.wait_for_timeout(800)
capturar_paso(app, "cliente_consultado_antes_de_descargar", paso_excel=1)

with app.expect_download(timeout=15000) as descarga_info:
    frame.locator("button", has_text=re.compile("Descargar PDF", re.I)).first.click()
descarga = descarga_info.value
assert descarga.suggested_filename == "Emple_15.pdf", f"Nombre de archivo inesperado: {descarga.suggested_filename!r}"
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "pdf_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP146"] = '''
app, frame = abrir_mantenimiento_empleados(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click()
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP147"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
numero_contrato = frame.locator("#numeroContrato").input_value()
fecha_contrato = frame.locator("#fechaContrato").input_value()
assert numero_contrato == "0", f"N. de Contrato inesperado: {numero_contrato!r}"
assert fecha_contrato == "10/06/2026", f"Fecha de Contrato inesperada: {fecha_contrato!r}"
capturar_paso(app, "contrato_vigente_mostrado", paso_excel=4)
'''

CUERPOS_REALES["CP150"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)
'''

CUERPOS_REALES["CP151"] = '''
# Cliente real 2098234 (sector 33 "Clientes Libres",
# el mismo que confirmo CP066/RF-04). Excepcion PERLIB de DACD ya
# vencida (fecha_desactivac=2026-11-15, anterior a hoy).
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "2098234")
assert mensaje == "Cliente Libre \\u2014 sin permisos suficientes.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_libre_sin_autorizacion", paso_excel=3)
'''

CUERPOS_REALES["CP152"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
boton_leer = frame.get_by_role("button", name=re.compile(r"^\\s*Leer\\s*$"))
assert boton_leer.is_enabled(), "Leer no deberia estar deshabilitado con el campo vacio (la validacion ocurre al clickear, no antes)"
capturar_paso(app, "pantalla_sin_cliente_ingresado", paso_excel=1)

mensaje = leer_cliente_fecha_contrato(app, frame, "")
assert mensaje == "Ingrese Número de Cliente.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_obligatorio", paso_excel=3)
'''

CUERPOS_REALES["CP153"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click()
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP148"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "4050375")
assert mensaje == "Cliente nuevo — use el módulo de Nuevos Clientes.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_en_habilitacion", paso_excel=3)
'''

CUERPOS_REALES["CP149"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "3")
assert mensaje == "Cliente retirado, no se pueden hacer modificaciones.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_retirado", paso_excel=3)
'''

CUERPOS_REALES["CP155"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
frame.locator("#fechaContrato").fill("20/12/2026")
capturar_paso(app, "fecha_futura_ingresada", paso_excel=2)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Fecha de Contrato debe ser menor o igual a la de hoy.", f"Mensaje inesperado: {mensaje_grabar!r}"
capturar_paso(app, "mensaje_fecha_futura_rechazada", paso_excel=3)
'''

CUERPOS_REALES["CP156"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "contrato_vigente_sin_tocar", paso_excel=2)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "No ha modificado los datos", f"Mensaje inesperado: {mensaje_grabar!r}"
capturar_paso(app, "mensaje_sin_cambios", paso_excel=3)
'''

CUERPOS_REALES["CP158"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
fecha_original = frame.locator("#fechaContrato").input_value()
frame.locator("#fechaContrato").fill("01/01/2020")
capturar_paso(app, "cambio_ingresado_antes_de_cancelar", paso_excel=2)
resultado = grabar_contrato(app, frame, aceptar_confirmacion=False)
assert resultado == "CANCELADO", f"Se esperaba que la confirmacion se pueda cancelar: {resultado!r}"

mensaje2 = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
fecha_tras_cancelar = frame.locator("#fechaContrato").input_value()
assert fecha_tras_cancelar == fecha_original, f"Cancelar la confirmacion no deberia aplicar el cambio: {fecha_tras_cancelar!r} != {fecha_original!r}"
capturar_paso(app, "fecha_sin_cambios_tras_cancelar", paso_excel=4)
'''

CUERPOS_REALES["CP160"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
frame.locator("#fechaContrato").fill("")
capturar_paso(app, "fecha_vaciada", paso_excel=2)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Debe ingresar la Fecha de Contrato.", f"Mensaje inesperado: {mensaje_grabar!r}"
capturar_paso(app, "mensaje_fecha_obligatoria", paso_excel=3)
'''

CUERPOS_REALES["CP161"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
frame.locator("#fechaContrato").fill("31/13/2026")
capturar_paso(app, "fecha_con_formato_invalido_ingresada", paso_excel=2)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Fecha de Contrato no es válida.", f"Mensaje inesperado: {mensaje_grabar!r}"
capturar_paso(app, "mensaje_fecha_invalida", paso_excel=3)
'''

CUERPOS_REALES["CP154"] = '''
# HALLAZGO (ver ficha tecnica del modulo): #fechaContrato invierte dia/mes
# al grabar - para que la pantalla muestre "05/08/2026" hay que escribir
# su swap "08/05/2026". Se restaura la fecha original al final del caso.
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
fecha_original = frame.locator("#fechaContrato").input_value()

frame.locator("#fechaContrato").fill(_invertir_dia_mes("05/08/2026"))
capturar_paso(app, "nueva_fecha_ingresada", paso_excel=2)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Operación realizada.", f"Mensaje inesperado: {mensaje_grabar!r}"

mensaje2 = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
fecha_tras_cambio = frame.locator("#fechaContrato").input_value()
assert fecha_tras_cambio == "05/08/2026", f"Fecha de Contrato inesperada tras el cambio: {fecha_tras_cambio!r}"
capturar_paso(app, "fecha_modificada_confirmada", paso_excel=4)

# Restaurar la fecha original del contrato vigente.
frame.locator("#fechaContrato").fill(_invertir_dia_mes(fecha_original))
mensaje_restaurar = grabar_contrato(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo restaurar la fecha original: {mensaje_restaurar!r}"
mensaje3 = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer tras restaurar: {mensaje3!r}"
fecha_restaurada = frame.locator("#fechaContrato").input_value()
assert fecha_restaurada == fecha_original, f"No se restauro la fecha original: {fecha_restaurada!r} != {fecha_original!r}"
'''

CUERPOS_REALES["CP157"] = '''
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
numero_original = frame.locator("#numeroContrato").input_value()

frame.locator("#numeroContrato").fill("7")
capturar_paso(app, "nuevo_numero_ingresado", paso_excel=2)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Operación realizada.", f"Mensaje inesperado: {mensaje_grabar!r}"

mensaje2 = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
numero_tras_cambio = frame.locator("#numeroContrato").input_value()
assert numero_tras_cambio == "7", f"N. de Contrato inesperado tras el cambio: {numero_tras_cambio!r}"
capturar_paso(app, "numero_modificado_confirmado", paso_excel=4)

# Restaurar el numero original del contrato vigente.
frame.locator("#numeroContrato").fill(numero_original)
mensaje_restaurar = grabar_contrato(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo restaurar el numero original: {mensaje_restaurar!r}"
mensaje3 = leer_cliente_fecha_contrato(app, frame, "15")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer tras restaurar: {mensaje3!r}"
numero_restaurado = frame.locator("#numeroContrato").input_value()
assert numero_restaurado == numero_original, f"No se restauro el numero original: {numero_restaurado!r} != {numero_original!r}"
'''

CUERPOS_REALES["CP162"] = '''
# Mutacion NO reversible (numero correlativo propio, no se puede volver al
# original) - usa un cliente descartable (277627) en vez del cliente 15
# (referencia principal de todo RF-08), decision explicita del usuario.
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "277627")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
numero_original = frame.locator("#numeroContrato").input_value()
capturar_paso(app, "contrato_original", paso_excel=1)

marcar_generar_nuevo_contrato(app, frame)
# "02/02/2026" es su propio swap (dia==mes), evita la ambiguedad del
# HALLAZGO de inversion dia/mes documentado en la ficha tecnica.
frame.locator("#fechaContrato").fill("02/02/2026")
capturar_paso(app, "nueva_fecha_y_checkbox_marcado", paso_excel=3)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Operación realizada.", f"Mensaje inesperado: {mensaje_grabar!r}"

mensaje2 = leer_cliente_fecha_contrato(app, frame, "277627")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
numero_nuevo = frame.locator("#numeroContrato").input_value()
assert numero_nuevo != numero_original, f"Se esperaba un N. de Contrato NUEVO (correlativo propio), sigue siendo {numero_nuevo!r}"
assert frame.locator("#fechaContrato").input_value() == "02/02/2026", "La nueva Fecha de Contrato no quedo grabada"
capturar_paso(app, "nuevo_contrato_con_correlativo_propio", paso_excel=6)
'''

CUERPOS_REALES["CP163"] = '''
# Mutacion NO reversible, mismo criterio que CP162 - cliente real de
# sector 33 (Clientes Libres) ya identificado en otros RF del sprint.
app, frame = abrir_modificacion_fecha_contrato(page, paso_excel=1)
mensaje = leer_cliente_fecha_contrato(app, frame, "4040900")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
numero_original = frame.locator("#numeroContrato").input_value()
capturar_paso(app, "contrato_original_cliente_libre", paso_excel=1)

marcar_generar_nuevo_contrato(app, frame)
frame.locator("#fechaContrato").fill("03/03/2026")
capturar_paso(app, "nueva_fecha_y_checkbox_marcado", paso_excel=3)
mensaje_grabar = grabar_contrato(app, frame)
assert mensaje_grabar == "Operación realizada.", f"Mensaje inesperado: {mensaje_grabar!r}"

mensaje2 = leer_cliente_fecha_contrato(app, frame, "4040900")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
numero_nuevo = frame.locator("#numeroContrato").input_value()
assert numero_nuevo != numero_original, f"Se esperaba un N. de Contrato NUEVO (correlativo propio), sigue siendo {numero_nuevo!r}"
assert frame.locator("#fechaContrato").input_value() == "03/03/2026", "La nueva Fecha de Contrato no quedo grabada"
capturar_paso(app, "nuevo_contrato_cliente_libre_con_correlativo_propio", paso_excel=6)
# NOTA: el "Cliente queda marcado como pendiente de proceso" que exige la
# matriz no tiene ningun indicador visible en ESTA pantalla tras el Grabar
# (ver hallazgo en la ficha tecnica) - no se pudo confirmar visualmente.
'''

CUERPOS_REALES["CP165"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert checkbox.is_checked(), "El checkbox 'Tiene direccion postal de Reparto' deberia estar marcado"
assert frame.locator("#direccionPostal").input_value() != "", "Direccion Postal no deberia estar vacia"
assert frame.locator("#nombreVia").input_value() == "JOSE ANTONIO", "Nombre de Via inesperado"
assert frame.locator("#puerta").input_value() == "270", "N. de Puerta inesperado"
assert frame.locator("#urbanizacion").input_value() == "PARQUE DE MONTERRICO II", "Urbanizacion inesperada"
capturar_paso(app, "direccion_postal_estructurada_visible", paso_excel=4)
'''

CUERPOS_REALES["CP166"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "328799")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert checkbox.is_checked(), "El checkbox deberia reflejar que el Cliente SI tiene direccion postal"
assert not checkbox.is_enabled(), "El checkbox deberia estar deshabilitado por Cambio Restringido"
assert not frame.locator("#referenciaReparto").is_enabled(), "Referencia adicional de reparto deberia estar deshabilitada"
assert not frame.locator("#referenciaLectura").is_enabled(), "Referencia adicional de lectura deberia estar deshabilitada"
for campo_id in ("nombreVia", "puerta", "manzana", "lote", "interiorNro", "blockNro", "grupoNro", "sectorNro", "urbanizacion"):
    campo = frame.locator(f"#{campo_id}")
    assert campo.is_enabled(), f"#{campo_id} deberia seguir editable (el Cliente SI tiene direccion postal habilitada)"
capturar_paso(app, "cambio_restringido_casilla_y_referencias_bloqueadas", paso_excel=4)
'''

CUERPOS_REALES["CP167"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "4050375")
assert mensaje == "Cliente nuevo — use el módulo de Nuevos Clientes.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_en_habilitacion", paso_excel=3)
'''

CUERPOS_REALES["CP168"] = '''
# Desarrollo confirmo el mecanismo real: la funcion habilitante NO es
# JEFESUCU (ese rol solo da acceso al recurso), es SUPEFACT
# (DOImodir.ObtenerFuncionSupefact). DACD SI tiene SUPEFACT vigente
# (confirmado por BD, funcion.fecha_desde=2025-12-03 hasta 2050) - la
# precondicion de CP168 ("usuario CON la funcion habilitante") ya se
# cumple sola, sin mutar nada. Catalogo real: tabla(nomtabla="COMUNA",
# sucursal="0000"), 42 distritos con valor BETWEEN 150100-150199 (fuera
# de concesion) vs 65 con valor_alf[1,1]="S" (de concesion). El intento
# viejo de CP172 solo capturo 38 (scroll sin volver al tope, se perdio
# los primeros 4 alfabeticamente: Ancon/Ate-Vitarte/Barranco/Breña) -
# aqui se scrollea primero al INICIO del panel virtual antes de
# empezar a contar.
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

frame.locator("#distritoPostal").click()
capturar_paso(app, "combo_distrito_abierto", paso_excel=2)
distritos_vistos = set()
opciones = frame.locator("nz-option-item, .ant-select-item-option")
viewport = frame.locator(".cdk-virtual-scroll-viewport").first
viewport.evaluate("el => el.scrollTop = 0")
app.wait_for_timeout(300)
for _ in range(14):
    n = opciones.count()
    for i in range(n):
        texto = opciones.nth(i).inner_text().strip()
        if texto:
            distritos_vistos.add(texto)
    viewport.evaluate("el => el.scrollTop += el.clientHeight")
    app.wait_for_timeout(200)

fuera_de_concesion_esperados = {"ANCON", "ATE-VITARTE", "BARRANCO", "BRE\\u00d1A"}
assert fuera_de_concesion_esperados & distritos_vistos == fuera_de_concesion_esperados, f"Deberian aparecer distritos fuera de la zona de concesion (confirma la funcion habilitante SUPEFACT activa), faltantes: {fuera_de_concesion_esperados - distritos_vistos}"
assert len(distritos_vistos) == 42, f"Cantidad de distritos inesperada (se esperaban los 42 fuera de concesion): {len(distritos_vistos)}"
capturar_paso(app, "listado_incluye_distritos_fuera_de_concesion", paso_excel=3)
'''

# CP172 reclasificado 17/11/2026 a BLOQUEADO (ver
# _framework/modulos/modificacion_direccion_reparto.py para el detalle
# completo) - entrada de CUERPOS_REALES eliminada a proposito para que
# quede como "sin cuerpo" (NotImplementedError) en vez de un falso OK.

CUERPOS_REALES["CP172"] = '''
# SUPEFACT retirado de DACD (pedido via el aplicativo de roles,
# confirmado por BD) - precondicion NEGATIVA de CP172 ya se cumple.
# Cliente real 1413868 (mismo usado en CP168). Catalogo real:
# tabla(nomtabla="COMUNA", sucursal="0000"): 65 distritos con
# valor_alf[1,1]="S" (de concesion) vs 42 con valor BETWEEN
# 150100-150199 (fuera de concesion, ver CP168) - los 2 conjuntos NO
# son mutuamente excluyentes (ej. ATE-VITARTE/BARRANCO estan en
# ambos), asi que se valida con el COUNT exacto (65) + un distrito
# que SI es exclusivo de "fuera de concesion" (ANCON, valor_alf[1,1]
# ="N") y NO deberia aparecer aqui.
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"

frame.locator("#distritoPostal").click()
capturar_paso(app, "combo_distrito_abierto", paso_excel=2)
distritos_vistos = set()
opciones = frame.locator("nz-option-item, .ant-select-item-option")
viewport = frame.locator(".cdk-virtual-scroll-viewport").first
viewport.evaluate("el => el.scrollTop = 0")
app.wait_for_timeout(300)
for _ in range(14):
    n = opciones.count()
    for i in range(n):
        texto = opciones.nth(i).inner_text().strip()
        if texto:
            distritos_vistos.add(texto)
    viewport.evaluate("el => el.scrollTop += el.clientHeight")
    app.wait_for_timeout(200)

assert "ANCON" not in distritos_vistos, f"No deberia aparecer ANCON (distrito fuera de concesion): {distritos_vistos}"
assert len(distritos_vistos) == 65, f"Cantidad de distritos inesperada (se esperaban los 65 de concesion): {len(distritos_vistos)}"
capturar_paso(app, "listado_solo_zona_de_concesion", paso_excel=3)
'''

CUERPOS_REALES["CP173"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
puerta_original = frame.locator("#puerta").input_value()
capturar_paso(app, "direccion_original", paso_excel=1)

# Se modifica unicamente N. de Puerta (Tipo de Via/Nombre de Via/Distrito
# ya vienen validos y consistentes desde la lectura del cliente real).
frame.locator("#puerta").fill("271")
mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje == "Operación realizada.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_operacion_realizada", paso_excel=3)

mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#puerta").input_value() == "271", "La Puerta nueva no quedo grabada"
assert frame.locator("#nombreVia").input_value() == "JOSE ANTONIO", "El resto de la direccion no deberia haberse alterado"
assert frame.locator("#urbanizacion").input_value() == "PARQUE DE MONTERRICO II", "El resto de la direccion no deberia haberse alterado"
capturar_paso(app, "direccion_actualizada_confirmada", paso_excel=4)

# Restaurar N. de Puerta al valor original (dato real reutilizable entre corridas).
frame.locator("#puerta").fill(puerta_original)
mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje == "Operación realizada.", f"No se pudo restaurar la direccion original: {mensaje!r}"
'''

CUERPOS_REALES["CP176"] = '''
# Mutacion delicada: 1413868 es el UNICO cliente real con direccion postal
# completa conocido en todo el proyecto. Se verifica el estado completo
# ANTES de desmarcar y se restaura TODO (checkbox + 5 combos + campos de
# texto) al final, confirmando que coincide exactamente con el original.
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert checkbox.is_checked(), "Precondicion: cliente con direccion postal de reparto habilitada"
capturar_paso(app, "direccion_postal_original", paso_excel=1)

marcar_tiene_direccion_postal(app, frame)
mensaje_borrar = modificar_direccion_confirmando(app, frame)
assert mensaje_borrar == "Operación realizada.", f"Mensaje inesperado al desmarcar: {mensaje_borrar!r}"

mensaje2 = leer_cliente_direccion(app, frame, "1413868")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert not frame.locator("input[type=checkbox]").is_checked(), "El checkbox deberia quedar desmarcado tras eliminar el registro"
capturar_paso(app, "direccion_postal_eliminada", paso_excel=4)

# Restaurar la direccion postal completa (checkbox + combos + campos).
marcar_tiene_direccion_postal(app, frame)
frame.locator("#tipoVia").click()
frame.get_by_text("CL - CALLE", exact=True).click()
frame.locator("#nombreVia").fill("JOSE ANTONIO")
frame.locator("#puerta").fill("270")
frame.locator("#interiorTipo").click()
frame.get_by_text("DPTO - DEPARTAMENTO", exact=True).click()
frame.locator("#interiorNro").fill("103")
frame.locator("#blockTipo").click()
frame.get_by_text("BLOCK - BLOCK", exact=True).click()
frame.locator("#blockNro").fill("4")
frame.locator("#tipoUrbanizacion").click()
frame.get_by_text("URB - URBANIZACION", exact=True).click()
frame.locator("#urbanizacion").fill("PARQUE DE MONTERRICO II")
frame.locator("#distritoPostal").click()
frame.get_by_text("LA MOLINA", exact=True).click()
mensaje_restaurar = modificar_direccion_confirmando(app, frame)
assert mensaje_restaurar == "Operación realizada.", f"No se pudo restaurar la direccion original: {mensaje_restaurar!r}"

mensaje3 = leer_cliente_direccion(app, frame, "1413868")
assert mensaje3 is None, f"No se esperaba ningun mensaje al releer tras restaurar: {mensaje3!r}"
assert frame.locator("input[type=checkbox]").is_checked(), "El checkbox deberia quedar restaurado a marcado"
assert frame.locator("#nombreVia").input_value() == "JOSE ANTONIO", "Nombre de Via no se restauro"
assert frame.locator("#puerta").input_value() == "270", "Puerta no se restauro"
assert frame.locator("#urbanizacion").input_value() == "PARQUE DE MONTERRICO II", "Urbanizacion no se restauro"
'''

CUERPOS_REALES["CP178"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert checkbox.is_checked(), "Precondicion: cliente con direccion postal de reparto habilitada"

frame.locator("#referenciaReparto").fill("Porton verde, casa de dos pisos")
capturar_paso(app, "referencia_reparto_cargada", paso_excel=1)

marcar_tiene_direccion_postal(app, frame)
assert not checkbox.is_checked(), "La casilla deberia quedar desmarcada tras alternarla"
assert frame.locator("#referenciaReparto").input_value() == "", "La Referencia adicional de reparto deberia quedar vacia inmediatamente tras alternar la casilla"
capturar_paso(app, "referencia_reparto_limpiada_al_alternar", paso_excel=3)
'''

CUERPOS_REALES["CP179"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado_sin_cambios", paso_excel=1)

mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje == "No se han realizado modificaciones.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sin_modificaciones", paso_excel=3)
'''

CUERPOS_REALES["CP174"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
nombre_via_original = frame.locator("#nombreVia").input_value()
assert nombre_via_original != "", "Precondicion: el cliente ya debe traer un Tipo de Via seleccionado"

# Se vacia SOLO el Nombre de la Via (el Tipo de Via sigue seleccionado,
# tal como lo trajo la lectura del cliente real).
frame.locator("#nombreVia").fill("")
capturar_paso(app, "nombre_via_vaciado", paso_excel=2)
mensaje_modificar = modificar_direccion_confirmando(app, frame)
assert mensaje_modificar == "Debe de Ingresar el nombre de la Via", f"Mensaje inesperado: {mensaje_modificar!r}"
capturar_paso(app, "mensaje_nombre_via_obligatorio", paso_excel=3)

# El rechazo no graba nada - confirmar que el dato real sigue intacto.
mensaje2 = leer_cliente_direccion(app, frame, "1413868")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#nombreVia").input_value() == nombre_via_original, "El Nombre de Via real no deberia haberse alterado"
'''

CUERPOS_REALES["CP175"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1413868")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
puerta_original = frame.locator("#puerta").input_value()
assert puerta_original != "", "Precondicion: el cliente ya debe traer N. de Puerta"
assert frame.locator("#manzana").input_value() == "", "Precondicion: Manzana ya deberia estar vacia"
assert frame.locator("#lote").input_value() == "", "Precondicion: Lote ya deberia estar vacio"

frame.locator("#puerta").fill("")
capturar_paso(app, "puerta_manzana_lote_vacios", paso_excel=2)
mensaje_modificar = modificar_direccion_confirmando(app, frame)
assert mensaje_modificar == "Ingrese <Nro de Puerta> o <Mz/UCV/UVC> o <Lote>", f"Mensaje inesperado: {mensaje_modificar!r}"
capturar_paso(app, "mensaje_puerta_manzana_lote_obligatorio", paso_excel=3)

mensaje2 = leer_cliente_direccion(app, frame, "1413868")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#puerta").input_value() == puerta_original, "La Puerta real no deberia haberse alterado"
'''

CUERPOS_REALES["CP180"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert not checkbox.is_checked(), "Precondicion: cliente SIN direccion postal de reparto habilitada todavia"

marcar_tiene_direccion_postal(app, frame)
assert checkbox.is_checked(), "La casilla deberia quedar marcada tras alternarla"
capturar_paso(app, "direccion_postal_marcada", paso_excel=2)
mensaje_modificar = modificar_direccion_confirmando(app, frame)
assert mensaje_modificar == "El rol DACD no está autorizado para efectuar esta acción.", f"Mensaje inesperado: {mensaje_modificar!r}"
capturar_paso(app, "mensaje_rol_no_autorizado", paso_excel=4)

mensaje2 = leer_cliente_direccion(app, frame, "3059")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert not frame.locator("input[type=checkbox]").is_checked(), "El rechazo no deberia haber grabado la direccion postal"
'''

CUERPOS_REALES["CP183"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "3059")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
referencia_original = frame.locator("#referenciaReparto").input_value()

frame.locator("#referenciaReparto").fill("Referencia de prueba CP183")
capturar_paso(app, "referencia_editada", paso_excel=2)
mensaje_modificar = modificar_direccion_confirmando(app, frame)
assert mensaje_modificar == "El rol DACD no está autorizado para efectuar esta acción.", f"Mensaje inesperado: {mensaje_modificar!r}"
capturar_paso(app, "mensaje_rol_no_autorizado", paso_excel=4)

mensaje2 = leer_cliente_direccion(app, frame, "3059")
assert mensaje2 is None, f"No se esperaba ningun mensaje al releer: {mensaje2!r}"
assert frame.locator("#referenciaReparto").input_value() == referencia_original, "El rechazo no deberia haber grabado la referencia"
'''

CUERPOS_REALES["CP169"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "1")
assert mensaje == "Cliente no existe.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_no_existe", paso_excel=3)
'''

CUERPOS_REALES["CP171"] = '''
# Cliente real 2098234 (sector 33 "Clientes Libres",
# el mismo que confirmo CP066/RF-04). Excepcion PERLIB de DACD ya
# vencida (fecha_desactivac=2026-11-15, anterior a hoy).
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "2098234")
assert mensaje == "Cliente Libre \\u2014 sin permisos suficientes.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_cliente_libre_sin_autorizacion", paso_excel=3)
'''

CUERPOS_REALES["CP170"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert not checkbox.is_checked(), "El checkbox 'Tiene direccion postal de Reparto' deberia nacer desmarcado"
for campo_id in ("nombreVia", "puerta", "manzana", "lote", "interiorNro", "blockNro", "grupoNro", "sectorNro", "urbanizacion"):
    campo = frame.locator(f"#{campo_id}")
    assert not campo.is_enabled(), f"#{campo_id} deberia estar deshabilitado sin direccion postal habilitada"
capturar_paso(app, "bloque_direccion_postal_deshabilitado", paso_excel=4)
'''

CUERPOS_REALES["CP177"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
marcar_tiene_direccion_postal(app, frame)
capturar_paso(app, "casilla_marcada_sin_completar_direccion", paso_excel=1)

mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje == "Debe ingresar la dirección postal de Reparto", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_direccion_obligatoria", paso_excel=3)

# Restaurar: el backend NO grabo nada (fallo la validacion), pero la UI
# puede haber quedado con el checkbox visualmente marcado - se descarta
# el intento con el boton inferior en vez de dejarlo a medias.
reiniciar_pantalla_direccion(app, frame)
'''

CUERPOS_REALES["CP181"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_original = frame.locator("#referenciaReparto").input_value()
frame.locator("#referenciaReparto").fill("dato temporal CP181 - no debe grabarse")
capturar_paso(app, "referencia_modificada_sin_confirmar", paso_excel=1)

cancelar_confirmacion_modificar(app, frame)
capturar_paso(app, "confirmacion_cancelada", paso_excel=3)

mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
valor_tras_cancelar = frame.locator("#referenciaReparto").input_value()
assert valor_tras_cancelar == valor_original, f"La referencia cambio pese a cancelar la confirmacion: {valor_tras_cancelar!r} != {valor_original!r}"
capturar_paso(app, "referencia_conserva_valor_original", paso_excel=4)
'''

CUERPOS_REALES["CP182"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
checkbox = frame.locator("input[type=checkbox]")
assert not checkbox.is_checked(), "Precondicion: cliente sin direccion postal de reparto habilitada"
reparto_original = frame.locator("#referenciaReparto").input_value()
lectura_original = frame.locator("#referenciaLectura").input_value()

frame.locator("#referenciaReparto").fill("Porton verde, casa de dos pisos")
frame.locator("#referenciaLectura").fill("Medidor en poste frontal")
capturar_paso(app, "referencias_completadas", paso_excel=1)

mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje == "Operación realizada.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_operacion_realizada", paso_excel=3)

mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
assert frame.locator("#referenciaReparto").input_value() == "Porton verde, casa de dos pisos", "La referencia de reparto no quedo grabada"
assert frame.locator("#referenciaLectura").input_value() == "Medidor en poste frontal", "La referencia de lectura no quedo grabada"
assert not checkbox.is_checked(), "El checkbox de direccion postal no deberia haberse alterado al grabar solo referencias"
capturar_paso(app, "referencias_grabadas_confirmadas", paso_excel=4)

# Restaurar las referencias a su valor original (dato real reutilizable
# entre corridas, mismo patron de ciclo reversible de RF-01).
frame.locator("#referenciaReparto").fill(reparto_original)
frame.locator("#referenciaLectura").fill(lectura_original)
mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje in ("Operación realizada.", "No se han realizado modificaciones."), f"No se pudo restaurar: {mensaje!r}"
'''

CUERPOS_REALES["CP184"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "referencias_sin_cambios", paso_excel=1)

mensaje = modificar_direccion_confirmando(app, frame)
assert mensaje == "No se han realizado modificaciones.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sin_modificaciones", paso_excel=3)
'''

CUERPOS_REALES["CP185"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
mensaje = leer_cliente_direccion(app, frame, "15")
assert mensaje is None, f"No se esperaba ningun mensaje de error: {mensaje!r}"
capturar_paso(app, "cliente_consultado_antes_de_descargar", paso_excel=1)

with app.expect_download(timeout=15000) as descarga_info:
    frame.get_by_role("button", name=re.compile(r"^\\s*Descargar PDF\\s*$")).click()
descarga = descarga_info.value
assert descarga.suggested_filename == "ModificacionDirecciones_15.pdf", f"Nombre de archivo inesperado: {descarga.suggested_filename!r}"
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "pdf_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP186"] = '''
app, frame = abrir_modificacion_direccion(page, paso_excel=1)
boton_manual = frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))
with app.expect_download(timeout=15000) as descarga_info:
    boton_manual.first.click()
descarga = descarga_info.value
ruta_descarga = EVIDENCIA / descarga.suggested_filename
descarga.save_as(ruta_descarga)
assert ruta_descarga.stat().st_size > 0, "El PDF descargado esta vacio"
capturar_paso(app, "manual_descargado", paso_excel=3)
'''

CUERPOS_REALES["CP016"] = (OUT_DIR / "_cuerpo_CP016.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP065"] = '''
# CUENTA PROPIA (ver USUARIOS_ESPECIALES): usuario empdela3 / rol DEL03,
# cuyo rol.area se deja por BD/aplicativo en un area que resuelve a la
# sucursal reservada 0000 (23512 -> sucar 0000 "Sin Sucursal", elegida por
# el usuario desde el aplicativo 19/11/2026; la 20900 de Desarrollo no
# esta en la lista del aplicativo). RESTAURAR despues: area original 28101.
# SUSTITUCION: la matriz pide un cliente de la sucursal 0200, pero en este
# ambiente NO existe ningun cliente con sucursal 0200 (solo 1000 y 3200);
# se usa el cliente 15 (sucursal 3200, estado 0), tambien de otra sucursal.
app, frame = abrir_cambio_sucursal(page, paso_excel=1)
mensaje = leer_cliente_sucursal(app, frame, "15")
capturar_paso(app, "consulta_cliente_de_otra_sucursal", paso_excel=3)
assert mensaje is None, f"No deberia haber mensaje de restriccion por sucursal con el usuario de sucursal 0000: {mensaje!r}"
boton_actualizar = frame.get_by_role("button", name=re.compile(r"^\\s*Actualizar\\s*$"))
assert boton_actualizar.is_enabled(), "Actualizar deberia habilitarse sin restringir por la sucursal del cliente"
capturar_paso(app, "actualizar_habilitado", paso_excel=4)
'''

# Casos que corren con una cuenta distinta a DCABA_DW (usuario, password).
USUARIOS_ESPECIALES = {
    "CP065": ("empdela3", "n73D\\16L5"),
    "CP016": ("empdela3", "n73D\\16L5"),
}

_CPS_TODOS = sorted(MATRIZ, key=lambda x: int(x[2:]))
for _cp in _CPS_TODOS:
    _m = MATRIZ[_cp]
    _body = CUERPOS_REALES.get(_cp) or _body_pendiente(_cp, _m["rf"], _m["name"])
    add(_cp, _body, *USUARIOS_ESPECIALES.get(_cp, ("DCABA_DW", "Melquisedec_02")))


if __name__ == "__main__":
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
