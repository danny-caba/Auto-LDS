"""
generate_scripts.py de IP016511-IT3 - FUENTE DE VERDAD que genera los CPxxx.py.

Requerimiento IP016511: el campo Nro. Solicitud (SST) de Emision Documentos Venta no validaba el COPY AND PASTE (solo al digitar).
Pantalla CLASICA (jQuery) de Emidoc: Administrativo > Libro De Ventas > Ventas Manuales > Emision Documentos Venta. Helpers en
_framework/modulos/emision_documentos_venta.py. Cuenta: DCABA_DW/Melquisedec_02 (rol EMI.DIGITACION).
CP01 ESCRIBE: Grabar crea un comprobante REAL (SAP/Bizlinks), irreversible. Las verificaciones de BD (sifco.liv_preventa) se hacen
por fuera del script con consultas_bd.py (el CPxxx.py es autonomo y no se conecta a la BD).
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
import emision_documentos_venta as modulo_manser  # noqa: E402

PROYECTO = "IP016511-IT3"  # debe coincidir con el nombre de esta carpeta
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


_CAPTURAS = {}


def registrar_captura(nombre, paso_excel, texto, estado=None):
    """Guarda en CPxxx/_capturas.json el paso, la explicacion y el estado de cada captura (lo usa el Word detallado)."""
    import json as _json
    _CAPTURAS[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "descripcion": texto, "estado": estado or {}}
    (EVIDENCIA / "_capturas.json").write_text(_json.dumps(_CAPTURAS, ensure_ascii=False, indent=1), encoding="utf-8")


def capturar_anotada(app, frame, nombre, paso_excel, texto, marcas=(), color=VERDE, estado=None):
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
    registrar_captura(nombre, paso_excel, texto, estado)
    try:
        app.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
        frame.locator("body").evaluate("e => e.ownerDocument.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
    except Exception as e:
        print(f"  (aviso) no se pudieron limpiar las marcas: {str(e)[:80]}")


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


def add(cp, body, usuario="DCABA_DW", password="Melquisedec_02"):
    m = MATRIZ[cp]
    CASES.append(dict(
        cp=cp, rf=m["rf"], cu=m.get("cu") or "CU1", name=m["name"], desc=m["desc"],
        precond=m["precond"], datos=m["datos"], esperado=m["esperado"],
        pasos=m["pasos"], body=body, usuario=usuario, password=password,
    ))


def _body_pendiente(cp, rf, name):
    mensaje = f"{cp} ({rf} - {name}): falta escribir el body real - falta exploracion en vivo o dato real."
    return f"raise NotImplementedError({mensaje!r})"


CUERPOS_REALES = {}

CUERPOS_REALES["CP01"] = '''
# ESCRIBE: Grabar crea un comprobante de venta REAL (SAP + Bizlinks), irreversible. Una sola corrida.
# Libro 102 / Factura electronica (serie F102), RUC 20100128056, Ope. Comercial ZV01, CR 23510 (Chacarilla), producto 5103.
context.grant_permissions(["clipboard-read", "clipboard-write"])
LLAMADAS = []


def _registrar_respuesta(r):
    try:
        if r.request.method == "POST":
            LLAMADAS.append((r.status, r.url, r.request.post_data or ""))
    except Exception:
        pass


context.on("response", _registrar_respuesta)
app, frame = abrir_emision_documentos(page, paso_excel=2)
capturar_anotada(app, frame, "pantalla_emision_documentos_venta", 2, "Pantalla Emision Documentos Venta (Administrativo > Libro De Ventas > Ventas Manuales).",
                 [("#libro:visible", "Libro", AZUL)], AZUL)
frame.locator("a, button").filter(has_text=re.compile(r"Agregar Nuevo", re.I)).first.click()
frame.locator("#txtLibroDetalle").wait_for(state="visible", timeout=20000)
app.wait_for_timeout(1500)
capturar_anotada(app, frame, "formulario_nuevo_documento", 3, "Clic en Agregar Nuevo: se abre el formulario del nuevo documento.", color=AZUL)
frame.locator("#ddlTipoDocumentosDetalle").select_option("F")
frame.locator("#txtLibroDetalle").click()
frame.locator("#txtLibroDetalle").fill("102")
frame.locator("#txtLibroDetalle").press("Tab")
app.wait_for_timeout(2500)
serie = frame.locator("#txtSerieDetalle").input_value()
assert serie == "F102", f"La serie deberia ser F102 y es {serie!r}"
capturar_anotada(app, frame, "tipo_documento_y_libro_102", 4, "Libro 102 y Tipo de documento Factura: la serie generada es F102.",
                 [("#ddlTipoDocumentosDetalle:visible", "Tipo documento", VERDE), ("#txtLibroDetalle:visible", "Libro 102", VERDE), ("#txtSerieDetalle:visible", "Serie F102", VERDE)],
                 VERDE, {"Serie": serie})

# Paso 5: pegar desde el portapapeles en Nro. Solicitud (SST). Los 3 ejemplos de la EF; el ultimo (123456789) queda para Grabar.
sst = frame.locator("#txtNroSolicitudDetalle")
EJEMPLOS = (("Nro. SPO 3526547", "3526547"), ("Nro. SPO \\n9856321", "9856321"), ("123456789", "1234567"))
for n, (texto, esperado) in enumerate(EJEMPLOS, start=1):
    app.evaluate("t => navigator.clipboard.writeText(t)", texto)
    sst.click()
    sst.fill("")
    sst.press("Control+V")
    app.wait_for_timeout(700)
    obtenido = sst.input_value()
    ok = obtenido == esperado
    print(f"  Pegado {n}: {texto!r} -> {obtenido!r} (esperado {esperado!r}) {'OK' if ok else 'FALLO'}")
    capturar_anotada(app, frame, f"pegado_{n}_resultado_en_sst", 5,
                     f"Texto copiado al portapapeles: {texto!r}. El campo SST queda con {obtenido!r} (esperado {esperado!r}).",
                     [("#txtNroSolicitudDetalle:visible", f"SST = {obtenido}", VERDE if ok else ROJO)], VERDE if ok else ROJO,
                     {"Texto pegado": texto, "Valor en SST": obtenido, "Esperado": esperado})
    assert ok, f"Pegado {n}: se esperaba {esperado!r} y el campo SST quedo con {obtenido!r}"

# Paso 6: cliente, operacion comercial, CR y producto
frame.locator("#txtNroIdentDetalle").fill("20100128056")
frame.locator("#txtNroIdentDetalle").press("Tab")
for _ in range(20):
    if frame.locator("#txtNombreClienteDetalle").input_value().strip():
        break
    app.wait_for_timeout(500)
cliente = frame.locator("#txtNombreClienteDetalle").input_value().strip()
assert cliente, "El RUC 20100128056 no autocompleto el nombre del cliente"
frame.locator("#ddlOpeComercialDetalle").select_option("ZV01")
frame.locator("#ddlCenresDetalle").evaluate("(e, v) => { e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }", "23510")
app.wait_for_timeout(800)
assert frame.locator("#ddlCenresDetalle").input_value() == "23510", "No quedo seleccionado el CR 23510"
capturar_anotada(app, frame, "cliente_operacion_comercial_y_cr", 6, f"Cliente {cliente}, Operacion Comercial ZV01 y CR 23510 (Sucursal Chacarilla).",
                 [("#txtNroIdentDetalle:visible", "RUC", VERDE), ("#ddlOpeComercialDetalle:visible", "Ope. Comercial ZV01", VERDE)], VERDE,
                 {"Cliente": cliente, "Operacion comercial": "ZV01", "CR": "23510"})
frame.locator("#tabDetalleVenta").click()
app.wait_for_timeout(700)
frame.locator("#btnInsertarDetalle").click(force=True)
app.wait_for_timeout(1500)
frame.locator("#txtProductoInsertarDetalle").fill("5103")
frame.locator("#txtProductoInsertarDetalle").press("Tab")
for _ in range(20):
    if frame.locator("#txtProductoDescripcionInsertarDetalle").input_value().strip():
        break
    app.wait_for_timeout(500)
desc_producto = frame.locator("#txtProductoDescripcionInsertarDetalle").input_value().strip()
assert desc_producto, "El producto 5103 no trajo descripcion"
capturar_anotada(app, frame, "producto_5103_en_panel_insertar_detalle", 6, f"Producto 5103 - {desc_producto} en el panel Insertar Detalle.",
                 [("#txtProductoInsertarDetalle:visible", "Producto 5103", VERDE)], VERDE, {"Producto": f"5103 - {desc_producto}"})
frame.locator("#btnRegistrarDetalle").click(force=True)
app.wait_for_timeout(2500)
assert frame.locator("#txtNroItemsDetalle").input_value().strip() == "1", "El detalle no quedo registrado (items != 1)"
frame.locator("#txtGlosaGenerica").fill("PRUEBA IP016511-IT3 SST POR PORTAPAPELES")
capturar_anotada(app, frame, "detalle_registrado_y_glosa", 6, "Detalle de venta registrado (1 item) y glosa informada.",
                 [("#txtNroItemsDetalle:visible", "Items = 1", VERDE)], VERDE, {"Items": "1"})
frame.locator("#tabDatosCliente").click()
app.wait_for_timeout(800)
valor_sst = sst.input_value()
assert valor_sst == "1234567", f"Antes de Grabar el SST deberia ser 1234567 y es {valor_sst!r}"
capturar_anotada(app, frame, "sst_antes_de_grabar", 7, "Antes de Grabar: el campo SST conserva solo los 7 primeros digitos (1234567).",
                 [("#txtNroSolicitudDetalle:visible", "SST = 1234567", VERDE)], VERDE, {"Valor en SST": valor_sst})

# Pasos 7 y 8: Grabar y esperar la respuesta del servicio
res = grabar_y_leer_resultado(app, frame, paso_excel=7)
for estado_http, url, data in LLAMADAS:
    if "documentos" in url.lower() or "registr" in url.lower() or estado_http >= 400:
        extracto = re.findall(r"(?i)[^&,{}\\"]*solicitud[^&,{}]*", data)[:2]
        print(f"  POST {estado_http} {url} {extracto}")
exito = res["exito"]
capturar_anotada(app, frame, "resultado_del_servicio", 8,
                 f"Resultado de Grabar: {res['serie']}-{res['numero']} correlativo {res['correlativo']} estado {res['estado']}." if exito
                 else f"ERROR al Grabar: {res['mensaje'][:150]}",
                 [("#txtNroSolicitudDetalle:visible", "SST registrado", VERDE if exito else ROJO)], VERDE if exito else ROJO,
                 {"Serie": res["serie"], "Numero": res["numero"], "Correlativo": res["correlativo"], "Estado": res["estado"],
                  "Origen": res["origen"], "SST en pantalla": sst.input_value()})
assert exito, f"No aparecio el mensaje 'El comprobante se creo con exito'. Mensaje: {res['mensaje']!r}"
assert res["numero"] and res["correlativo"], f"El comprobante no tiene Numero/Correlativo asignado: {res}"
assert "OFICIALIZADO" in res["estado"].upper(), f"Estado esperado OFICIALIZADO y es {res['estado']!r}"
print(f"  OK: comprobante {res['serie']}-{res['numero']} correlativo {res['correlativo']} estado {res['estado']}")
'''


_CPS_ESCRITOS = sorted(CUERPOS_REALES)
for _cp in _CPS_ESCRITOS:
    add(_cp, CUERPOS_REALES[_cp])

if __name__ == "__main__":
    if not CASES:
        raise SystemExit("CASES vacio - no hay nada que generar.")
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
