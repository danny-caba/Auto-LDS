"""
generate_scripts.py de MS024999 - FUENTE DE VERDAD que genera los CPxxx.py.

Proyecto: [FAB] Medidores cambiados sin MANSER finalizado / Sector 13. La web aplica al finalizar una
orden MANSER las reglas de bloqueo por facturacion del MANSER App (BOManser.vb). 5 casos: CP-001/CP-002
(RF-01: no permite finalizar) y CP-003/CP-004/CP-005 (RF-02: finalizacion pendiente / regresion).

Pantalla (validada en vivo 20/11/2026): Comercial > Incorporacion Y Modificacion De Clientes > Gestion De
Datos De Clientes > Administrador De Solicitudes (app MVC clasica, NO la Angular de adsoltra.py). Helpers en
_framework/modulos/administrador_solicitudes_manser.py.

Cuenta: DCABA_DW/Melquisedec_02 (rol DACD, ya tiene MANSER.0000). EMPGHUS7 de la matriz es un usuario ajeno.

Estado: CP-001 y CP-002 escritos. CP-003/004/005 en pendientes_revision.json (datos consumidos: ordenes con
finalizacion pendiente o ya finalizadas; ademas finalizar escribe).
Las verificaciones de BD de la matriz (orden sigue en RQ, sin fila en MM_CARGA_FINALIZA) se hacen por fuera
del script (el CPxxx.py es autonomo y no se conecta a la BD).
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
import administrador_solicitudes_manser as modulo_manser  # noqa: E402

PROYECTO = "MS024999"  # debe coincidir con el nombre de esta carpeta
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
    return fuente.replace("{", "{{").replace("}", "}}")


HELPERS_MODULOS = fuente_modulo(modulo_manser)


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
            # Video se arma SIEMPRE que GRABAR_VIDEO, sin importar
            # _CASO_OK (ver PR000349-SP10, 18/11/2026: descartar el
            # video en un caso NO OK dejaba el .webm truncado a medio
            # flushear en vez de completo - confirmado con ffmpeg).
            # Word sigue siendo exclusivo de los casos OK.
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
        cp=cp, rf=m["rf"], cu=m.get("cu") or "CU-01", name=m["name"], desc=m["desc"],
        precond=m["precond"], datos=m["datos"], esperado=m["esperado"],
        pasos=m["pasos"], body=body, usuario=usuario, password=password,
    ))


def _body_pendiente(cp, rf, name):
    mensaje = f"{cp} ({rf} - {name}): falta escribir el body real - falta exploracion en vivo o dato real."
    return f"raise NotImplementedError({mensaje!r})"


CUERPOS_REALES = {}

CUERPOS_REALES["CP-001"] = '''
# Orden 3984331 (RQ, cliente 1950823 en facturacion, agenda sector 1 estado E, lectura 2026/10 = A no
# confirmada). Medidor a instalar HXG 264617 (sin uso en ninguna finalizacion pendiente). Se espera rechazo.
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
ver_orden(app, frame, 3984331)
texto_orden = " ".join(frame.locator("body").inner_text().split())
assert "Mantenimiento de Servicio - Orden : 3984331" in texto_orden and "Estado : Requerimiento" in texto_orden, f"La orden no esta en Requerimiento: {texto_orden[:200]!r}"
capturar_paso(app, "orden_3984331_en_requerimiento", paso_excel=2)
elegir_medidor_a_instalar(app, frame, "264617", "HXG")
datos_finalizacion(app, frame, "1490", "2026-11-20")
capturar_paso(app, "datos_de_finalizacion_ingresados", paso_excel=3)
mensaje = finalizar_y_leer_mensaje(app, frame)
print(f"  Mensaje: {mensaje!r}")
capturar_paso(app, "mensaje_de_validacion", paso_excel=4)
assert mensaje == "No es posible cambiar el medidor del cliente debido a que se encuentra en facturación.", f"Mensaje inesperado: {mensaje!r}"
cerrar_ventana_validacion(app, frame)
assert "Estado : Requerimiento" in " ".join(frame.locator("body").inner_text().split()), "La orden ya no figura en Requerimiento"
capturar_paso(app, "orden_se_mantiene_en_requerimiento", paso_excel=5)
'''

CUERPOS_REALES["CP-002"] = '''
# Ordenes fuera de Requerimiento: 40009800 (FI), 4128454 (DV), 4128458 (AN). Finalizar debe estar deshabilitado.
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
casos = (("40009800", "Finalizacion", 2), ("4128454", "Devolucion", 4), ("4128458", "Anulado", 6))
for orden, estado, paso in casos:
    fila = buscar_orden(app, frame, orden)
    assert estado in " ".join(fila.inner_text().split()), f"La orden {orden} no figura como {estado}: {fila.inner_text()!r}"
    ver_orden(app, frame, orden)
    botones = estado_botones_orden(frame)
    print(f"  {orden} ({estado}): {botones}")
    assert botones["Finalizar"] is False, f"El boton Finalizar deberia estar deshabilitado en la orden {orden} ({estado}): {botones}"
    capturar_paso(app, f"orden_{orden}_finalizar_deshabilitado", paso_excel=paso + 1)
    cerrar_orden(app, frame)
'''

CUERPOS_REALES["CP-003"] = '''
# DATOS PREPARADOS POR BD FUERA DEL SCRIPT (_cp003_ms024999_bd.py prep): lectura 2026/10 temporalmente confirmada
# (CA/CR1/CF) en 3 clientes del sector 1 (agenda E 03/10/2026) con orden RQ existente. La ejecucion 1 de la matriz
# (Nueva Orden con el cliente 1940459) NO se puede repetir: el cliente ya tiene 1 MANSER pendiente.
# Reversa por BD: lectura -> 'A' y DELETE de la fila pendiente de mm_carga_finaliza.
EJECUCIONES = (
    ("CA", 3984452, "264619", "23510"),
    ("CR1", 3984459, "264620", "49090"),
    ("CF", 3984823, "264617", "70170"),
)
MSG_OK = "El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar."
MSG_PENDIENTE = "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación."
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
for n, (lectura, orden, medidor, lect_retiro) in enumerate(EJECUCIONES, start=1):
    print(f"  --- Ejecucion {n} (lectura {lectura}) orden {orden} ---")
    ver_orden(app, frame, orden)
    assert "Estado : Requerimiento" in " ".join(frame.locator("body").inner_text().split()), f"La orden {orden} no esta en Requerimiento"
    capturar_paso(app, f"ej{n}_orden_{orden}_abierta", paso_excel=2)
    elegir_medidor_a_instalar(app, frame, medidor, "HXG")
    datos_finalizacion(app, frame, lect_retiro, "2026-11-20")
    capturar_paso(app, f"ej{n}_datos_de_finalizacion", paso_excel=3)
    confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, f"ej{n}_{nombre}", paso_excel=4))
    print(f"  Confirmaciones: {confirmaciones!r}")
    print(f"  Aviso: {aviso!r}")
    capturar_paso(app, f"ej{n}_mensaje_de_finalizacion_pendiente", paso_excel=4)
    assert aviso is not None and MSG_OK in aviso, f"Mensaje inesperado en la ejecucion {n}: {aviso!r}"
    cerrar_aviso(app, frame)
    app.wait_for_timeout(2000)
    texto = " ".join(frame.locator("body").inner_text().split())
    assert "Mantenimiento de Servicio - Orden" not in texto, f"La ventana de la orden {orden} no se cerro tras el mensaje"
    capturar_paso(app, f"ej{n}_ventana_de_la_orden_cerrada", paso_excel=5)
    # Reintento: no debe permitir finalizar de nuevo.
    ver_orden(app, frame, orden)
    elegir_medidor_a_instalar(app, frame, medidor, "HXG")
    datos_finalizacion(app, frame, lect_retiro, "2026-11-20")
    confirmaciones2, aviso2 = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, f"ej{n}_reintento_{nombre}", paso_excel=6))
    print(f"  Aviso reintento: {aviso2!r}")
    capturar_paso(app, f"ej{n}_reintento_de_finalizacion", paso_excel=6)
    assert aviso2 is not None and MSG_PENDIENTE in aviso2, f"Mensaje inesperado en el reintento {n}: {aviso2!r}"
    cerrar_aviso(app, frame)
    cerrar_orden(app, frame)
'''

CUERPOS_REALES["CP-004"] = '''
# Orden 4125346 (RQ, cliente 4043034 en facturacion, sector 7 con agenda NO en E, lectura 2026/07 = R1N no confirmada;
# sustituye a la 4125217 de la matriz, que ya tiene una finalizacion pendiente). Sin modificar datos: la reversa por BD
# (_cp004_ms024999_bd.py restaurar) solo borra la fila pendiente creada en mm_carga_finaliza.
MSG_OK = "El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar."
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
ver_orden(app, frame, 4125346)
assert "Estado : Requerimiento" in " ".join(frame.locator("body").inner_text().split()), "La orden 4125346 no esta en Requerimiento"
capturar_paso(app, "orden_4125346_abierta", paso_excel=2)
ultima = frame.locator("#txtMAActUltimaLectura").input_value()
lectura_retiro = str(int(float(ultima)) + 6)
elegir_medidor_a_instalar(app, frame, "264619", "HXG")
datos_finalizacion(app, frame, lectura_retiro, "2026-11-20")
capturar_paso(app, "datos_de_finalizacion", paso_excel=3)
confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, nombre, paso_excel=3))
print(f"  Confirmaciones: {confirmaciones!r}")
print(f"  Aviso: {aviso!r}")
capturar_paso(app, "mensaje_de_finalizacion_pendiente", paso_excel=4)
assert aviso is not None and MSG_OK in aviso, f"Mensaje inesperado: {aviso!r}"
cerrar_aviso(app, frame)
app.wait_for_timeout(2000)
assert "Mantenimiento de Servicio - Orden" not in " ".join(frame.locator("body").inner_text().split()), "La ventana de la orden no se cerro tras el mensaje"
capturar_paso(app, "ventana_de_la_orden_cerrada", paso_excel=4)
'''

CUERPOS_REALES["CP-005"] = '''
# Orden 4128449 (RQ, cliente 1886700 con estado de facturacion 0, sector 18, medidor actual HXG 3640708, accion
# CAMBIO); sustituye a la 3986587 de la matriz (ya finalizada el 12/11). ESCRIBE de verdad (finalizacion normal:
# la orden pasa a FI): respaldo y diff por BD fuera del script (_cp005_ms024999_bd.py antes|ahora).
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
ver_orden(app, frame, 4128449)
assert "Estado : Requerimiento" in " ".join(frame.locator("body").inner_text().split()), "La orden 4128449 no esta en Requerimiento"
capturar_paso(app, "orden_4128449_abierta", paso_excel=2)
ultima = frame.locator("#txtMAActUltimaLectura").input_value()
lectura_retiro = str(int(float(ultima)) + 6)
elegir_medidor_a_instalar(app, frame, "264620", "HXG")
datos_finalizacion(app, frame, lectura_retiro, "2026-11-20")
capturar_paso(app, "datos_de_finalizacion", paso_excel=3)
confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, nombre, paso_excel=3))
print(f"  Confirmaciones: {confirmaciones!r}")
print(f"  Aviso: {aviso!r}")
capturar_paso(app, "mensaje_de_finalizacion", paso_excel=4)
assert aviso is not None and "MANSER Finalizado correctamente" in aviso, f"Mensaje inesperado: {aviso!r}"
assert "pendiente de actualizar" not in aviso, f"La orden se registro como pendiente: {aviso!r}"
cerrar_aviso(app, frame)
app.wait_for_timeout(2500)
if "Mantenimiento de Servicio - Orden" in " ".join(frame.locator("body").inner_text().split()):
    cerrar_orden(app, frame)
fila = buscar_orden(app, frame, 4128449)
assert "Finalizacion" in " ".join(fila.inner_text().split()), f"La orden no figura como Finalizada: {fila.inner_text()!r}"
capturar_paso(app, "orden_en_estado_finalizado", paso_excel=5)
'''


_CPS_ESCRITOS = sorted(CUERPOS_REALES, key=lambda c: int(c.split("-")[1]))
for _cp in _CPS_ESCRITOS:
    add(_cp, CUERPOS_REALES[_cp])

if __name__ == "__main__":
    if not CASES:
        raise SystemExit("CASES vacio - no hay nada que generar.")
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
