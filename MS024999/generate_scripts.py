"""
generate_scripts.py de MS024999 - FUENTE DE VERDAD que genera los CPxxx.py.

Proyecto: [FAB] Medidores cambiados sin MANSER finalizado / Sector 13. La web aplica al finalizar una
orden MANSER las reglas de bloqueo por facturacion del MANSER App (BOManser.vb). 5 casos: CP-001/CP-002
(RF-01: no permite finalizar) y CP-003/CP-004/CP-005 (RF-02: finalizacion pendiente / regresion).

Pantalla (validada en vivo 20/11/2026): Comercial > Incorporacion Y Modificacion De Clientes > Gestion De
Datos De Clientes > Administrador De Solicitudes (app MVC clasica, NO la Angular de adsoltra.py). Helpers en
_framework/modulos/administrador_solicitudes_manser.py.

Cuenta: DCABA_DW/Melquisedec_02 (rol DACD, ya tiene MANSER.0000). EMPGHUS7 de la matriz es un usuario ajeno.

Estado: 5 casos escritos, con los datos del 14/12/2026 (ver DATOS_1412) y capturas anotadas en vivo.
Las verificaciones de BD de la matriz se hacen por fuera del script (el CPxxx.py es autonomo).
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

ANOTADAS = r'''
# ---- Capturas ANOTADAS en vivo (patron de _framework/anotar_evidencia.py; el CPxxx.py es autonomo) ----
ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"
_JS_MARCAR = """(el, [texto, color]) => { const d = el.ownerDocument, r = el.getBoundingClientRect();
  const b = d.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'4px solid '+color, borderRadius:'6px', zIndex:2147483646, pointerEvents:'none', boxSizing:'border-box'});
  d.body.appendChild(b);
  if (!texto) return;
  const l = d.createElement('div'); l.className = '__qa_marca'; l.innerText = texto;
  Object.assign(l.style, {position:'fixed', top:Math.max(4, r.top-34)+'px', left:Math.max(4, Math.min(r.left, d.documentElement.clientWidth-340))+'px',
    maxWidth:'330px', background:color, color:'#fff', font:'bold 14px Segoe UI, Arial', padding:'5px 9px', borderRadius:'6px',
    zIndex:2147483647, pointerEvents:'none'});
  d.body.appendChild(l); }"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'8px', right:'8px', bottom:'10px', background:c, color:'#fff',
    font:'bold 16px Segoe UI, Arial', padding:'10px 16px', borderRadius:'8px', zIndex:2147483647, textAlign:'center'});
  document.body.appendChild(d); }"""


def capturar_anotada(app, frame, nombre, paso_excel, texto, marcas=(), color=VERDE):
    """Marca en vivo [(selector, etiqueta, color)] dentro del iframe, agrega la franja y captura.
    La anotacion nunca rompe el caso (si un elemento no existe, solo avisa)."""
    for selector, etiqueta, col in marcas:
        try:
            el = frame.locator(selector).first
            el.scroll_into_view_if_needed(timeout=3000)
            el.element_handle(timeout=3000).evaluate(_JS_MARCAR, [etiqueta, col])
        except Exception as e:
            print(f"  (aviso) no se pudo marcar {selector}: {str(e)[:80]}")
    try:
        app.evaluate(_JS_FRANJA, [texto, color])
    except Exception as e:
        print(f"  (aviso) sin franja: {str(e)[:80]}")
    capturar_paso(app, nombre, paso_excel=paso_excel)
    try:
        app.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
        frame.locator("body").evaluate("e => e.ownerDocument.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
    except Exception as e:
        print(f"  (aviso) no se pudieron limpiar las marcas: {str(e)[:80]}")


def lectura_de_retiro(frame):
    return str(int(float(frame.locator("#txtMAActUltimaLectura").input_value())) + 6)


def texto_pantalla(frame):
    return " ".join(frame.locator("body").inner_text().split())


def marcas_datos():
    return [("#txtMAActLecturaRetiro:visible", "Lectura de retiro", AZUL),
            ("#txtMIActNumero:visible", "Medidor a instalar", AZUL),
            ("#fechaInstalacionMedidor:visible", "Fecha de instalacion", AZUL)]


AVISO = [(".alertify .ajs-dialog:visible", "", VERDE)]
VALIDACION = [("#Error1:visible", "Mensaje mostrado", VERDE)]
'''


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

%%ANOTADAS%%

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
     .replace("%%ANOTADAS%%", ANOTADAS.strip("\n")) \
     .replace("%%LOGIN%%", core.LOGIN_BLOCK) \
     .replace("%%NAV%%", core.CLICK_VISIBLE_BLOCK + "\n\n\n" + core.ABRIR_APLICACION_BLOCK) \
     .replace("%%HELPERS_ESPERA%%", core.ESPERAR_FIN_CARGA_BLOCK + "\n\n\n" + core.ESPERAR_ANIMACION_BLOCK + "\n\n\n" + core.SELECCIONAR_PRIMERA_OPCION_BLOCK + "\n\n\n" + core.SELECCIONAR_OPCION_POR_TEXTO_BLOCK) \
     .replace("%%VIDEO_HELPERS%%", core.RENOMBRAR_VIDEO_BLOCK) \
     .replace("%%CURSOR_OVERLAY_JS%%", repr(core.CURSOR_JS_FULL.strip("\n"))) \
     .replace("%%WORD_HELPERS%%", core.WORD_HELPERS_FULL.strip("\n"))


CASES = []


# Datos usados en la corrida del 14/12/2026 cuando difieren de la matriz (los de la matriz ya no cumplen la
# precondicion): (nota para la descripcion, reemplazos en los pasos).
DATOS_1412 = {
    "CP-001": ("Orden 4127240 / cliente 4026807 en lugar de la 3984331 (su cliente ya no esta en facturacion).",
               {"3984331": "4127240"}),
    "CP-003": ("Ordenes 4125230 (CA), 4127227 (CR1) y 4127228 (CF) en lugar de 4128459, 4127194 y 3984374. La ejecucion 1 usa "
               "una orden ya registrada (no se crea con Nueva Orden). La lectura CR1 y CF se prepara por BD y luego se revierte.",
               {"4128459": "4125230", "4127194": "4127227", "3984374": "4127228", "1940459": "1924702"}),
    "CP-004": ("Orden 4125215 / cliente 1816496 (sector 6 sin agenda en E) en lugar de la 4125217.", {"4125217": "4125215"}),
    "CP-005": ("Orden 3984452 / cliente 4015792 en lugar de la 3986587 (ya finalizada). Medidor a instalar 264617 HXG.",
               {"3986587": "3984452", "235843": "264617"}),
}


def add(cp, body, usuario="DCABA_DW", password="Melquisedec_02"):
    m = MATRIZ[cp]
    desc, pasos, datos = m["desc"], m["pasos"], m["datos"]
    if cp in DATOS_1412:
        nota, cambios = DATOS_1412[cp]
        for viejo, nuevo in cambios.items():
            pasos = pasos.replace(viejo, nuevo)
        desc = f"{desc} Datos usados en esta corrida: {nota}"
        datos = f"{nota} (datos de la matriz: {datos})"
    CASES.append(dict(
        cp=cp, rf=m["rf"], cu=m.get("cu") or "CU-01", name=m["name"], desc=desc,
        precond=m["precond"], datos=datos, esperado=m["esperado"],
        pasos=pasos, body=body, usuario=usuario, password=password,
    ))


def _body_pendiente(cp, rf, name):
    mensaje = f"{cp} ({rf} - {name}): falta escribir el body real - falta exploracion en vivo o dato real."
    return f"raise NotImplementedError({mensaje!r})"


CUERPOS_REALES = {}

CUERPOS_REALES["CP-001"] = '''
# Orden 4127240 (RQ, cliente 4026807 en facturacion S, agenda sector 1 estado E 03/10/2026, lectura 2026/10 = A
# no confirmada). Sustituye a la 3984331 de la matriz (su cliente ya no esta en facturacion). Se espera rechazo.
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
ver_orden(app, frame, 4127240)
assert "Estado : Requerimiento" in texto_pantalla(frame), "La orden 4127240 no esta en Requerimiento"
capturar_anotada(app, frame, "orden_4127240_en_requerimiento", 2,
    "Orden 4127240 en Requerimiento. Cliente 4026807 en facturacion, agenda sector 1 en E, lectura 2026/10 = A (no confirmada).", color=AZUL)
elegir_medidor_a_instalar(app, frame, "264617", "HXG")
datos_finalizacion(app, frame, lectura_de_retiro(frame), date.today().isoformat())
capturar_anotada(app, frame, "datos_de_finalizacion_ingresados", 3, "Datos de finalizacion ingresados antes de Finalizar.", marcas_datos(), AZUL)
confirmaciones, mensaje = finalizar_con_confirmaciones(app, frame, capturar=lambda n: capturar_paso(app, n, paso_excel=3))
print(f"  Confirmaciones: {confirmaciones!r}")
print(f"  Mensaje: {mensaje!r}")
ESPERADO = "No es posible cambiar el medidor del cliente debido a que se encuentra en facturación."
ok = mensaje == ESPERADO
capturar_anotada(app, frame, "mensaje_de_validacion", 4,
    "La web NO permite finalizar y muestra el mensaje de la RN-02." if ok else "ERROR: mensaje distinto al esperado.",
    VALIDACION if ok else AVISO, VERDE if ok else ROJO)
assert ok, f"Mensaje inesperado: {mensaje!r}"
cerrar_ventana_validacion(app, frame)
assert "Estado : Requerimiento" in texto_pantalla(frame), "La orden ya no figura en Requerimiento"
capturar_anotada(app, frame, "orden_se_mantiene_en_requerimiento", 5, "La orden 4127240 se mantiene en Requerimiento.")
'''

CUERPOS_REALES["CP-002"] = '''
# Ordenes fuera de Requerimiento: 40009800 (FI), 4128454 (DV), 4128458 (AN). Finalizar debe estar deshabilitado.
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
casos = (("40009800", "Finalizacion", "Finalizado", 2), ("4128454", "Devolucion", "Devuelto", 4), ("4128458", "Anulado", "Anulado", 6))
for orden, estado, nombre_estado, paso in casos:
    fila = buscar_orden(app, frame, orden)
    assert estado in " ".join(fila.inner_text().split()), f"La orden {orden} no figura como {estado}: {fila.inner_text()!r}"
    ver_orden(app, frame, orden)
    botones = estado_botones_orden(frame)
    print(f"  {orden} ({estado}): {botones}")
    ok = botones["Finalizar"] is False
    capturar_anotada(app, frame, f"orden_{orden}_finalizar_deshabilitado", paso + 1,
        f"Orden {orden} en estado {nombre_estado}: el boton Finalizar " + ("esta deshabilitado." if ok else "esta HABILITADO (ERROR)."),
        [("#btnFinalizar:visible", "Finalizar", VERDE if ok else ROJO)], VERDE if ok else ROJO)
    assert ok, f"El boton Finalizar deberia estar deshabilitado en la orden {orden} ({estado}): {botones}"
    cerrar_orden(app, frame)
'''

CUERPOS_REALES["CP-003"] = '''
# Ejecucion 1: orden 4125230 (cli 1924702, sector 7, lectura 2026/07 CA real). Ejecuciones 2 y 3: ordenes 4127227
# (cli 4019661) y 4127228 (cli 4019878), sector 1, con la lectura 2026/10 puesta temporalmente en CR1 y CF por BD
# fuera del script; luego se revierte y se borran las filas pendientes creadas en mm_carga_finaliza.
EJECUCIONES = (
    ("CA", 4125230, "264619"),
    ("CR1", 4127227, "264621"),
    ("CF", 4127228, "264617"),
)
MSG_OK = "El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar."
MSG_PENDIENTE = "La orden Manser se encuentra pendiente de finalización debido a que el cliente se encuentra en facturación."
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
for n, (lectura, orden, medidor) in enumerate(EJECUCIONES, start=1):
    print(f"  --- Ejecucion {n} (lectura {lectura}) orden {orden} ---")
    ver_orden(app, frame, orden)
    assert "Estado : Requerimiento" in texto_pantalla(frame), f"La orden {orden} no esta en Requerimiento"
    capturar_anotada(app, frame, f"ej{n}_orden_{orden}_abierta", 2,
        f"Ejecucion {n}: orden {orden} en Requerimiento, cliente en facturacion, lectura {lectura} (confirmada).", color=AZUL)
    elegir_medidor_a_instalar(app, frame, medidor, "HXG")
    lect_retiro = lectura_de_retiro(frame)
    datos_finalizacion(app, frame, lect_retiro, date.today().isoformat())
    capturar_anotada(app, frame, f"ej{n}_datos_de_finalizacion", 3, f"Ejecucion {n}: datos de finalizacion antes de Finalizar.", marcas_datos(), AZUL)
    confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, f"ej{n}_{nombre}", paso_excel=4))
    print(f"  Confirmaciones: {confirmaciones!r}")
    print(f"  Aviso: {aviso!r}")
    ok = aviso is not None and MSG_OK in aviso
    capturar_anotada(app, frame, f"ej{n}_mensaje_de_finalizacion_pendiente", 4,
        f"Ejecucion {n}: la finalizacion queda registrada como pendiente (RN-03)." if ok else f"Ejecucion {n}: ERROR, mensaje distinto al esperado.",
        AVISO if ok else VALIDACION, VERDE if ok else ROJO)
    assert ok, f"Mensaje inesperado en la ejecucion {n}: {aviso!r}"
    cerrar_aviso(app, frame)
    app.wait_for_timeout(2000)
    assert "Mantenimiento de Servicio - Orden" not in texto_pantalla(frame), f"La ventana de la orden {orden} no se cerro tras el mensaje"
    capturar_anotada(app, frame, f"ej{n}_ventana_de_la_orden_cerrada", 5, f"Ejecucion {n}: la web cerro la ventana de la orden {orden}.")
    # Reintento: no debe permitir finalizar de nuevo.
    ver_orden(app, frame, orden)
    elegir_medidor_a_instalar(app, frame, medidor, "HXG")
    datos_finalizacion(app, frame, lect_retiro, date.today().isoformat())
    confirmaciones2, aviso2 = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, f"ej{n}_reintento_{nombre}", paso_excel=6))
    print(f"  Aviso reintento: {aviso2!r}")
    ok = aviso2 is not None and MSG_PENDIENTE in aviso2
    capturar_anotada(app, frame, f"ej{n}_reintento_de_finalizacion", 6,
        f"Ejecucion {n}, reintento: la web no permite finalizar de nuevo." if ok else f"Ejecucion {n}, reintento: ERROR, mensaje distinto al esperado.",
        VALIDACION, VERDE if ok else ROJO)
    assert ok, f"Mensaje inesperado en el reintento {n}: {aviso2!r}"
    cerrar_aviso(app, frame)
    cerrar_orden(app, frame)
'''

CUERPOS_REALES["CP-004"] = '''
# Orden 4125215 (RQ, cliente 1816496 en facturacion S, sector 6 sin agenda en E, lectura 2026/07 = P no confirmada);
# sustituye a la 4125217 de la matriz. La fila pendiente creada en mm_carga_finaliza se borra despues por BD.
MSG_OK = "El Cliente está en etapa de facturación, la finalización del MANSER ha sido ingresado y pendiente de actualizar."
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
ver_orden(app, frame, 4125215)
assert "Estado : Requerimiento" in texto_pantalla(frame), "La orden 4125215 no esta en Requerimiento"
capturar_anotada(app, frame, "orden_4125215_abierta", 2,
    "Orden 4125215 en Requerimiento. Cliente 1816496 en facturacion, agenda del sector 6 fuera de estado E, lectura P (no confirmada).", color=AZUL)
elegir_medidor_a_instalar(app, frame, "264619", "HXG")
datos_finalizacion(app, frame, lectura_de_retiro(frame), date.today().isoformat())
capturar_anotada(app, frame, "datos_de_finalizacion", 3, "Datos de finalizacion antes de Finalizar.", marcas_datos(), AZUL)
confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, nombre, paso_excel=3))
print(f"  Confirmaciones: {confirmaciones!r}")
print(f"  Aviso: {aviso!r}")
ok = aviso is not None and MSG_OK in aviso
capturar_anotada(app, frame, "mensaje_de_finalizacion_pendiente", 4,
    "La finalizacion queda registrada como pendiente (RN-03)." if ok else "ERROR: mensaje distinto al esperado.",
    AVISO if ok else VALIDACION, VERDE if ok else ROJO)
assert ok, f"Mensaje inesperado: {aviso!r}"
cerrar_aviso(app, frame)
app.wait_for_timeout(2000)
assert "Mantenimiento de Servicio - Orden" not in texto_pantalla(frame), "La ventana de la orden no se cerro tras el mensaje"
capturar_anotada(app, frame, "ventana_de_la_orden_cerrada", 4, "La web cerro la ventana de la orden 4125215.")
'''

CUERPOS_REALES["CP-005"] = '''
# Orden 3984452 (RQ, cliente 4015792 con estado de facturacion 0, sector 1); sustituye a la 3986587 de la matriz
# (ya finalizada). ESCRIBE de verdad y es irreversible: la orden pasa a FI. Verificacion por BD fuera del script.
app, frame = abrir_administrador_solicitudes(page, paso_excel=2)
ver_orden(app, frame, 3984452)
assert "Estado : Requerimiento" in texto_pantalla(frame), "La orden 3984452 no esta en Requerimiento"
capturar_anotada(app, frame, "orden_3984452_abierta", 2, "Orden 3984452 en Requerimiento. Cliente 4015792 que NO esta en facturacion (estado 0).", color=AZUL)
elegir_medidor_a_instalar(app, frame, "264617", "HXG")
datos_finalizacion(app, frame, lectura_de_retiro(frame), date.today().isoformat())
capturar_anotada(app, frame, "datos_de_finalizacion", 3, "Datos de finalizacion antes de Finalizar.", marcas_datos(), AZUL)
confirmaciones, aviso = finalizar_con_confirmaciones(app, frame, capturar=lambda nombre: capturar_paso(app, nombre, paso_excel=3))
print(f"  Confirmaciones: {confirmaciones!r}")
print(f"  Aviso: {aviso!r}")
ok = aviso is not None and "MANSER Finalizado correctamente" in aviso and "pendiente de actualizar" not in aviso
capturar_anotada(app, frame, "mensaje_de_finalizacion", 4,
    "La web finaliza la orden como hoy." if ok else "ERROR: mensaje distinto al esperado.", AVISO if ok else VALIDACION, VERDE if ok else ROJO)
assert ok, f"Mensaje inesperado: {aviso!r}"
cerrar_aviso(app, frame)
app.wait_for_timeout(2500)
if "Mantenimiento de Servicio - Orden" in texto_pantalla(frame):
    cerrar_orden(app, frame)
fila = buscar_orden(app, frame, 3984452)
assert "Finalizacion" in " ".join(fila.inner_text().split()), f"La orden no figura como Finalizada: {fila.inner_text()!r}"
capturar_anotada(app, frame, "orden_en_estado_finalizado", 5, "La orden 3984452 figura en estado Finalizado.",
    [("table tbody tr:has-text('3984452')", "Orden finalizada", VERDE)])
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
