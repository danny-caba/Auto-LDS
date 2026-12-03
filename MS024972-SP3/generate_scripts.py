"""
generate_scripts.py de MS024972-SP3 - FUENTE DE VERDAD que genera los CPxxx.py.

Proyecto: MAC - Adicionales LuzDelSur, Sprint 3. RF-1 "Consulta de Reclamo Comercial" (27 casos), 2 puntos de acceso:
 (A) boton "Ver Reclamo" en Ultimas Llamadas (modal con iframe) y (B) item "Reclamos Comerciales" en Atencion Integral.
Helpers/ficha tecnica: _framework/modulos/reclamo_comercial.py. Datos de prueba reales: queries_datos_prueba.sql.
Cuentas (30/11/2026): DCABA_DW (hoy SOLO MAC.CONSULTAS, sin SRV.CONSCLIE) y SCASTI_DW (ambos roles).
CP002/CP027 comparan con/sin permiso y hoy FALLAN a proposito: ambas cuentas ven el detalle (posible defecto RN-02 o cache de permisos).
Casos con cobertura parcial (falta dato real): CP001 (sin llamada ONBASE), CP007 (ningun reclamo sin estado), CP014 (sin naranja/rojo/limites),
CP017 (sin >1 fundamento/medios en 2026), CP020 (correo bloquea el iframe), CP026 (fidelidad visual = revision humana).
Ningun cuerpo ESCRIBE datos: todo es consulta.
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
import reclamo_comercial as modulo_reclamo  # noqa: E402

PROYECTO = "MS024972-SP3"  # debe coincidir con el nombre de esta carpeta
MATRIZ = json.loads((OUT_DIR / "matriz_casos.json").read_text(encoding="utf-8"))

ENV_TOGGLES = core.ENV_TOGGLES_CODE.replace("__PROYECTO__", PROYECTO)


def fuente_modulo(modulo, saltar=("PWTimeoutError",)):
    """Extrae el codigo fuente de un modulo de _framework/modulos/ (docstring + funciones) como texto para el CPxxx.py."""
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


HELPERS_MODULOS = fuente_modulo(modulo_reclamo)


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
            # Video se arma SIEMPRE que GRABAR_VIDEO (ver PR000349-SP10, 18/11/2026); Word solo en casos OK.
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


# ------------------------------------------------------------------------------------------------ datos reales (BD Pruebas, 30/11/2026)
# suministro -> reclamos utiles. Ver queries_datos_prueba.sql.
UNO = ("1454472", "RE006912-WEB-2026")           # 1 solo reclamo, sin Reconsideracion/Apelacion, Estado NO FUNDADO
CITACION = ("676390", "RE006745-ESC-2026")       # 1 reclamo, 1 citacion (C), Estado EN PROCESO, petitorio de 3 lineas
CITACION2 = ("1788058", "RE006767-ESC-2026")     # 13 reclamos (listado), citaciones E y G
AUDIENCIA = ("569060", "RE006774-WEB-2026")      # 1 reclamo, audiencia (S) + citaciones
AUDIENCIA2 = ("625657", "RE005087-ESC-2026")     # 1 reclamo, audiencia (T)
CON_RECON = ("1713529", "RE003943-WEB-2026")     # 24 reclamos, Reconsideracion
CON_APEL = ("1437432", "REC02179-ESC-2017")      # Apelacion con fecha de envio a OSINERGMIN
VARIOS = ("1939", "RE003064-WEB-2026")           # 2 reclamos (listado), TERMINADO, Fin con valor, Notificacion en blanco
SIN_RECLAMOS = "964733"
SEG_LARGO = ("413212", "RE004953-WEB-2026")      # 35 reclamos, Apelacion, seguimiento largo
SEMAFORO = [("1129423", "RE006916-ESC-2026"), ("1610507", "RE006915-ESC-2026"), ("2054126", "RE006893-WEB-2026")]
DATOS_PY = f'''
UNO = {UNO!r}
CITACION = {CITACION!r}
CITACION2 = {CITACION2!r}
AUDIENCIA = {AUDIENCIA!r}
AUDIENCIA2 = {AUDIENCIA2!r}
CON_RECON = {CON_RECON!r}
CON_APEL = {CON_APEL!r}
VARIOS = {VARIOS!r}
SIN_RECLAMOS = {SIN_RECLAMOS!r}
SEG_LARGO = {SEG_LARGO!r}
SEMAFORO = {SEMAFORO!r}
'''

CUERPOS = {}

# ------------------------------------------------------------------------------------------------ CP001
CUERPOS["CP001"] = DATOS_PY + '''
# Ultimas Llamadas de 3 suministros: 1454472 (RE...), 575918 (REC11706-TEL-2017), 648470 (RCL-0069897).
todas = []
for i, sumin in enumerate(("1454472", "575918", "648470")):
    atenciones, ult = abrir_ultimas_llamadas(page, sumin, paso_excel=1)
    filas = filas_llamadas(ult)
    capturar_paso(ult, f"ultimas_llamadas_{sumin}", paso_excel=2 + i)
    for f in filas:
        print(f"  {sumin} | {f['codigo']:<22} | clasif={f['clasificacion'][:22]:<22} | habilitado={f['habilitado']} | tooltip={f['tooltip']!r}")
    todas.append((sumin, filas))
    app = ult
    if i < 2:
        ult.close(); atenciones.close(); app = page
filas_all = [f for _, fs in todas for f in fs]
assert filas_all, "Ultimas Llamadas no mostro filas"
con_rec = [f for f in filas_all if "REC" in f["codigo"] and "ONBASE" not in f["clasificacion"].upper()]
con_rcl = [f for f in filas_all if "RCL" in f["codigo"] and "ONBASE" not in f["clasificacion"].upper()]
assert con_rec, "No hay llamada con codigo REC para probar"
assert con_rcl, "No hay llamada con codigo RCL para probar"
for f in con_rec + con_rcl:
    assert f["habilitado"], f"'Ver Reclamo' deberia estar habilitado en {f['codigo']} (codigo REC/RCL, sin ONBASE)"
no_reclamo = [f for f in filas_all if not any(k in f["codigo"] for k in ("REC", "RCL")) and not f["codigo"].startswith("RE")]
assert no_reclamo, "No hay llamadas sin codigo de reclamo para probar el boton deshabilitado"
for f in no_reclamo:
    assert f["habilitado"] is False, f"'Ver Reclamo' deberia estar DESHABILITADO en {f['codigo']}"
    assert f["tooltip"] == TOOLTIP_DESHABILITADO, f"Tooltip inesperado en {f['codigo']}: {f['tooltip']!r}"
onbase = [f for f in filas_all if "ONBASE" in f["clasificacion"].upper()]
for f in onbase:
    assert f["habilitado"] is False, f"{f['codigo']} es ONBASE y debe estar deshabilitado"
print(f"  OK: {len(con_rec)} fila(s) REC y {len(con_rcl)} fila(s) RCL habilitadas; {len(no_reclamo)} fila(s) sin codigo de reclamo deshabilitadas con el tooltip literal.")
print(f"  PENDIENTE DE DATO: llamadas con clasificacion ONBASE encontradas = {len(onbase)} (si es 0, esa parte de la regla no se pudo probar).")
extra = [f["codigo"] for f in filas_all if f["habilitado"] and not any(k in f["codigo"] for k in ("REC", "RCL"))]
print(f"  OBSERVACION RN-01: filas habilitadas cuyo codigo NO contiene REC ni RCL (el EF solo admite esas variantes): {sorted(set(extra))}")
'''

# ------------------------------------------------------------------------------------------------ CP002 / CP027 (con / sin permiso)
_PERMISO_AUX = '''
def _texto_total(*objetivos):
    partes = []
    for o in objetivos:
        try:
            partes.append(o.locator("body").inner_text(timeout=3000))
        except Exception:
            pass
    return " ".join(partes)


def _esperar_resultado(ult_o_app, fl, segundos=70):
    """Devuelve 'bloqueado' (mensaje Usted no tiene acceso), 'detalle' (se mostraron datos) o 'nada'."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < segundos:
        txt = _texto_total(ult_o_app, fl)
        if MSG_SIN_ACCESO.lower() in txt.lower():
            return "bloqueado"
        try:
            if fl.locator("#rcCodigo").input_value(timeout=1500).strip() not in ("", "-"):
                return "detalle"
        except Exception:
            pass
        time.sleep(1)
    return "nada"
'''

CUERPOS["CP002"] = DATOS_PY + _PERMISO_AUX + '''
resultados = {}
# --- Parte 1 (DCABA_DW: solo MAC.CONSULTAS, SIN SRV.CONSCLIE): acceso desde Ultimas Llamadas
atenciones, ult = abrir_ultimas_llamadas(page, UNO[0], paso_excel=1)
app = ult
ult.locator("tbody tr").filter(has_text=UNO[1]).first.get_by_role("button", name="Ver Reclamo").click()
fl = ult.frame_locator("iframe[src*='ReclamosComerciales']")
resultados["sin_permiso_ultimas_llamadas"] = _esperar_resultado(ult, fl)
capturar_paso(ult, "sin_permiso_ver_reclamo", paso_excel=1)
# --- Parte 2 (sin permiso): acceso desde Atencion Integral
app2, fl2 = abrir_atencion_integral(page, UNO[0], paso_excel=2)
presionar_item_reclamos(app2, fl2)
resultados["sin_permiso_atencion_integral"] = _esperar_resultado(app2, fl2)
capturar_paso(app2, "sin_permiso_atencion_integral", paso_excel=2)
app = app2
# --- Parte 3 (SCASTI_DW con ambos roles): el acceso debe concederse
ctx2 = browser.new_context(viewport={"width": 1600, "height": 900})
page2 = ctx2.new_page()
login_como(page2, "SCASTI_DW", "Melquisedec_01")
atenciones3, ult3 = abrir_ultimas_llamadas(page2, UNO[0], paso_excel=3)
ult3.locator("tbody tr").filter(has_text=UNO[1]).first.get_by_role("button", name="Ver Reclamo").click()
fl3 = ult3.frame_locator("iframe[src*='ReclamosComerciales']")
resultados["con_permiso_ultimas_llamadas"] = _esperar_resultado(ult3, fl3)
capturar_paso(ult3, "con_permiso_ver_reclamo", paso_excel=3)
app3, fl4 = abrir_atencion_integral(page2, UNO[0], paso_excel=3)
presionar_item_reclamos(app3, fl4)
resultados["con_permiso_atencion_integral"] = _esperar_resultado(app3, fl4)
capturar_paso(app3, "con_permiso_atencion_integral", paso_excel=3)
ctx2.close()
print("  RESULTADOS:", resultados)
assert resultados["sin_permiso_ultimas_llamadas"] == "bloqueado", f"Sin SRV.CONSCLIE, Ver Reclamo debia mostrar '{MSG_SIN_ACCESO}' y dio: {resultados['sin_permiso_ultimas_llamadas']}"
assert resultados["sin_permiso_atencion_integral"] == "bloqueado", f"Sin SRV.CONSCLIE, el item de menu debia mostrar '{MSG_SIN_ACCESO}' y dio: {resultados['sin_permiso_atencion_integral']}"
assert resultados["con_permiso_ultimas_llamadas"] == "detalle" and resultados["con_permiso_atencion_integral"] == "detalle", f"Con SRV.CONSCLIE el acceso debia concederse: {resultados}"
'''

CUERPOS["CP027"] = DATOS_PY + _PERMISO_AUX + '''
resultados = {}
# --- Sin SRV.CONSCLIE (DCABA_DW): los datos personales NO deben mostrarse
atenciones, ult = abrir_ultimas_llamadas(page, UNO[0], paso_excel=1)
app = ult
ult.locator("tbody tr").filter(has_text=UNO[1]).first.get_by_role("button", name="Ver Reclamo").click()
fl = ult.frame_locator("iframe[src*='ReclamosComerciales']")
resultados["sin_permiso"] = _esperar_resultado(ult, fl)
datos_visibles = {}
if resultados["sin_permiso"] == "detalle":
    datos_visibles = leer_cliente(fl)
capturar_paso(ult, "sin_permiso_datos_personales", paso_excel=1)
# --- Con SRV.CONSCLIE (SCASTI_DW): los 5 datos personales deben verse
ctx2 = browser.new_context(viewport={"width": 1600, "height": 900})
page2 = ctx2.new_page()
login_como(page2, "SCASTI_DW", "Melquisedec_01")
app3, fl3 = abrir_detalle(page2, UNO[0], UNO[1], paso_excel=2)
cli = leer_cliente(fl3)
capturar_paso(app3, "con_permiso_pestana_cliente", paso_excel=2)
ctx2.close()
print("  Sin permiso:", resultados["sin_permiso"], datos_visibles)
print("  Con permiso:", cli)
assert resultados["sin_permiso"] == "bloqueado" and not any(datos_visibles.values()), f"Sin SRV.CONSCLIE no debian verse datos personales: {resultados} {datos_visibles}"
for k in ("numero", "nombre", "direccion", "telefono", "email"):
    assert cli[k], f"Con SRV.CONSCLIE falta el dato personal {k!r}: {cli}"
'''

# ------------------------------------------------------------------------------------------------ CP003
CUERPOS["CP003"] = DATOS_PY + '''
atenciones, ult = abrir_ultimas_llamadas(page, UNO[0], paso_excel=1)
app = ult
t0 = time.monotonic()
fl = abrir_ver_reclamo(ult, UNO[1])
segs = time.monotonic() - t0
capturar_paso(ult, "ventana_reclamo_comercial_abierta", paso_excel=1)
codigo, instancia, estado = leer_encabezado(fl)
cli = leer_cliente(fl)
print(f"  Detalle abierto en {segs:.0f} s | encabezado: {codigo!r} / {instancia!r} / {estado!r} | cliente: {cli}")
assert codigo == UNO[1], f"El detalle mostro {codigo!r}, se esperaba el reclamo de la llamada {UNO[1]!r}"
assert instancia and estado, "El encabezado debe mostrar Instancia y Estado"
assert cli["numero"] == UNO[0] and cli["nombre"], f"Datos del cliente incompletos: {cli}"
expect(fl.locator('button[data-tab="cliente"].activa')).to_be_visible()
capturar_paso(ult, "encabezado_y_pestana_cliente", paso_excel=2)
assert segs < 90, f"El detalle tardo {segs:.0f} s (se esperaba inmediato)"
'''

# ------------------------------------------------------------------------------------------------ CP004
CUERPOS["CP004"] = DATOS_PY + '''
app, fl = abrir_atencion_integral(page, UNO[0], paso_excel=1)
item = fl.locator("li#lnkReclamosComerciales:visible").first
item.wait_for(timeout=15000)
assert "Reclamos Comerciales" in item.inner_text(), "El item de menu 'Reclamos Comerciales' no esta disponible"
capturar_paso(app, "item_reclamos_comerciales_disponible", paso_excel=2)
presionar_item_reclamos(app, fl)
estado = resolver_pantalla(fl)
capturar_paso(app, "consulta_de_reclamos_iniciada", paso_excel=3)
assert estado in ("detalle", "listado", "sin_reclamos"), estado
print(f"  La consulta de reclamos del cliente {UNO[0]} resolvio a: {estado}; frames: {[f.url[-60:] for f in app.frames]}")
assert estado == "detalle", f"El cliente {UNO[0]} tiene 1 reclamo y debia abrir directo el detalle (resolvio {estado})"
'''

# ------------------------------------------------------------------------------------------------ CP005
CUERPOS["CP005"] = DATOS_PY + '''
for i, (sumin, esperado) in enumerate([(UNO[0], "detalle"), (VARIOS[0], "listado"), (SIN_RECLAMOS, "sin_reclamos")]):
    app, fl = abrir_atencion_integral(page, sumin, paso_excel=i + 1)
    presionar_item_reclamos(app, fl)
    estado = resolver_pantalla(fl)
    capturar_paso(app, f"resolucion_{esperado}_cliente_{sumin}", paso_excel=i + 1)
    print(f"  Cliente {sumin}: resolvio a {estado!r} (esperado {esperado!r})")
    assert estado == esperado, f"Cliente {sumin}: se esperaba {esperado} y resolvio {estado}"
    if estado == "listado":
        cols = [sin_acentos(c) for c in lista_columnas(fl, "#rcCuerpoListado")]
        assert cols[:4] == ["CODIGO DE LLAMADA", "FECHA INICIO", "INSTANCIA", "ESTADO"], f"Columnas del listado: {cols}"
        assert fl.locator("#rcCuerpoListado .rcFilaListado").count() > 1
    if estado == "sin_reclamos":
        assert MSG_SIN_RECLAMOS in fl.locator("#rcSinReclamos").inner_text(), "Mensaje de cliente sin reclamos distinto al literal"
    if i < 2:
        app.close(); app = page
'''

# ------------------------------------------------------------------------------------------------ CP006
CUERPOS["CP006"] = DATOS_PY + '''
app, fl = abrir_atencion_integral(page, VARIOS[0], paso_excel=1)
presionar_item_reclamos(app, fl)
assert resolver_pantalla(fl) == "listado", "El cliente con mas de un reclamo debia mostrar el listado"
capturar_paso(app, "listado_de_reclamos", paso_excel=1)
fila = fl.locator("#rcCuerpoListado .rcFilaListado").first
codigo_fila = fila.locator("td").first.inner_text().strip()
fila.locator("button").click()
esperar_detalle(fl)
codigo, instancia, estado = leer_encabezado(fl)
capturar_paso(app, "detalle_del_reclamo_seleccionado", paso_excel=2)
print(f"  Fila seleccionada: {codigo_fila!r} -> detalle {codigo!r}")
assert codigo == codigo_fila, f"El detalle abierto ({codigo}) no es el de la fila elegida ({codigo_fila})"
volver = fl.get_by_text(re.compile(r"Volver al listado", re.I))
capturar_paso(app, "busqueda_boton_volver_al_listado", paso_excel=3)
assert volver.count() > 0 and volver.first.is_visible(), "No existe el boton 'Volver al listado' en el detalle (RN-06 / CP006 lo exigen)"
'''

# ------------------------------------------------------------------------------------------------ CP007
CUERPOS["CP007"] = DATOS_PY + '''
print("  PASO 1 (reclamo SIN estado -> 'EN PROCESO'): sin dato real - ningun reclamo en BD tiene rcl_estado nulo o vacio.")
app, fl = abrir_detalle(page, CITACION[0], CITACION[1], paso_excel=2)
cod, inst, est = leer_encabezado(fl)
capturar_paso(app, "encabezado_en_proceso", paso_excel=2)
print(f"  {cod} / {inst} / {est}")
assert cod == CITACION[1] and inst and est == "EN PROCESO", f"Encabezado inesperado: {cod!r} {inst!r} {est!r}"
app.close(); app = page
app, fl = abrir_detalle(page, VARIOS[0], VARIOS[1], paso_excel=2)
cod, inst, est = leer_encabezado(fl)
capturar_paso(app, "encabezado_con_estado_registrado", paso_excel=2)
print(f"  {cod} / {inst} / {est}")
assert cod == VARIOS[1] and inst and est == "TERMINADO", f"El reclamo con estado registrado debe mostrar su valor (TERMINADO): {est!r}"
'''

# ------------------------------------------------------------------------------------------------ CP008
CUERPOS["CP008"] = DATOS_PY + '''
app, fl = abrir_detalle(page, UNO[0], UNO[1], paso_excel=1)
pestana(fl, "cliente")
cli = leer_cliente(fl)
capturar_paso(app, "pestana_cliente", paso_excel=3)
print("  ", cli)
assert cli["numero"] == UNO[0], f"Numero de cliente: {cli['numero']!r}"
for k in ("sucursal", "ruta", "nombre", "telefono", "email", "direccion"):
    assert cli[k], f"El campo {k!r} de la pestana Cliente esta vacio: {cli}"
'''

# ------------------------------------------------------------------------------------------------ CP009
CUERPOS["CP009"] = DATOS_PY + '''
app, fl = abrir_detalle(page, VARIOS[0], VARIOS[1], paso_excel=1)
pestana(fl, "detalle")
subpestana(fl, "primera")
pares = leer_panel_instancia(fl, "#rcPrimeraInstancia")
capturar_paso(app, "primera_instancia", paso_excel=2)
print("  ", pares)
con_valor = [p for p in pares if p[1]]
en_blanco = [p for p in pares if not p[1]]
assert len(con_valor) >= 4, f"Se esperaban varios campos con valor en Primera Instancia: {pares}"
assert en_blanco, f"Se esperaba al menos un campo sin valor (Notificacion/Cargo) mostrado en blanco: {pares}"
capturar_paso(app, "campos_con_valor_y_en_blanco", paso_excel=3)
'''

# ------------------------------------------------------------------------------------------------ CP010
CUERPOS["CP010"] = DATOS_PY + '''
app, fl = abrir_detalle(page, CON_RECON[0], CON_RECON[1], paso_excel=1)
pestana(fl, "detalle")
subpestana(fl, "reconsideracion")
con = leer_panel_instancia(fl, "#rcReconsideracion")
capturar_paso(app, "reconsideracion_con_datos", paso_excel=1)
print("  Con Reconsideracion:", con)
assert len([p for p in con if p[1]]) >= 3, f"El reclamo con Reconsideracion debe mostrar sus datos: {con}"
app.close(); app = page
app, fl = abrir_detalle(page, UNO[0], UNO[1], paso_excel=2)
pestana(fl, "detalle")
subpestana(fl, "reconsideracion")
sin = leer_panel_instancia(fl, "#rcReconsideracion")
capturar_paso(app, "reconsideracion_sin_datos", paso_excel=2)
print("  Sin Reconsideracion:", sin)
assert not [p for p in sin if p[1]], f"Sin Reconsideracion la sub-pestana debe verse sin datos: {sin}"
'''

# ------------------------------------------------------------------------------------------------ CP011
CUERPOS["CP011"] = DATOS_PY + '''
app, fl = abrir_detalle(page, CON_APEL[0], CON_APEL[1], paso_excel=1)
pestana(fl, "detalle")
subpestana(fl, "apelacion")
con = leer_panel_instancia(fl, "#rcApelacion")
capturar_paso(app, "apelacion_con_datos", paso_excel=1)
print("  Con Apelacion:", con)
assert len([p for p in con if p[1]]) >= 3, f"El reclamo con Apelacion debe mostrar sus datos: {con}"
osi = [p for p in con if "OSINERG" in sin_acentos(p[0])]
assert osi and osi[0][1], f"Falta la fecha de envio a OSINERGMIN con valor: {con}"
app.close(); app = page
app, fl = abrir_detalle(page, UNO[0], UNO[1], paso_excel=2)
pestana(fl, "detalle")
subpestana(fl, "apelacion")
sin = leer_panel_instancia(fl, "#rcApelacion")
capturar_paso(app, "apelacion_sin_datos", paso_excel=2)
print("  Sin Apelacion:", sin)
assert not [p for p in sin if p[1]], f"Sin Apelacion la sub-pestana debe verse sin datos: {sin}"
'''

# ------------------------------------------------------------------------------------------------ CP012
CUERPOS["CP012"] = DATOS_PY + '''
ESTADOS = {"GENERADA", "EMITIDA", "CONFIRMADA"}
for i, (sumin, cod) in enumerate([CITACION, CITACION2]):
    app, fl = abrir_detalle(page, sumin, cod, paso_excel=1)
    pestana(fl, "detalle")
    subpestana(fl, "citaciones")
    filas = filas_tbody(fl, "#rcCuerpoCitaciones")
    capturar_paso(app, f"citaciones_{cod}", paso_excel=3)
    print(f"  {cod}: {filas}")
    assert filas, f"{cod} no muestra citaciones"
    for f in filas:
        assert sin_acentos(f[8]) in ESTADOS, f"Estado de citacion fuera de catalogo: {f[8]!r}"
        reconsid = "RECONSID" in sin_acentos(f[10])
        esperado = "UNICA" if (reconsid and f[0].strip() == "1") else "ESPECIAL"
        assert sin_acentos(f[11]) == esperado, f"{cod}: Tipo Cita {f[11]!r} con Instancia {f[10]!r} y Cita {f[0]!r}; segun RN-12 debia ser {esperado}"
    if i == 0:
        app.close(); app = page
'''

# ------------------------------------------------------------------------------------------------ CP013
CUERPOS["CP013"] = DATOS_PY + '''
RESULTADOS = {"CONCILIACION TOTAL", "SIN CONCILIACION", "CONCILIACION PARCIAL"}
ESPERADO = {AUDIENCIA[1]: "SIN CONCILIACION", AUDIENCIA2[1]: "CONCILIACION TOTAL"}  # BD: sco_ind_concilia S / T
for i, (sumin, cod) in enumerate([AUDIENCIA, AUDIENCIA2]):
    app, fl = abrir_detalle(page, sumin, cod, paso_excel=1)
    pestana(fl, "detalle")
    subpestana(fl, "audiencias")
    filas = filas_tbody(fl, "#rcCuerpoAudiencias")
    capturar_paso(app, f"audiencias_{cod}", paso_excel=3)
    print(f"  {cod}: {filas}")
    assert filas, f"{cod} no muestra audiencias"
    for f in filas:
        assert sin_acentos(f[3]) in RESULTADOS, f"Resultado fuera de catalogo: {f[3]!r}"
        for h in (f[1], f[2]):
            m = re.fullmatch(r"(\\d{1,2}):([0-5]\\d)", h.strip())
            assert m and 1 <= int(m.group(1)) <= 12, f"Hora no esta en formato de 12 horas sin AM/PM: {h!r}"
        reconsid = "RECONSID" in sin_acentos(f[5])
        esperado_tipo = "UNICA" if reconsid else "ESPECIAL"
        assert sin_acentos(f[6]) == esperado_tipo, f"{cod}: Tipo Audiencia {f[6]!r} para instancia {f[5]!r}; segun RN-13 debia ser {esperado_tipo}"
    assert sin_acentos(filas[0][3]) == ESPERADO[cod], f"{cod}: resultado {filas[0][3]!r}, la BD dice {ESPERADO[cod]}"
    if i == 0:
        app.close(); app = page
'''

# ------------------------------------------------------------------------------------------------ CP014
CUERPOS["CP014"] = DATOS_PY + '''
# Clases CSS de la pastilla observadas: 'n' = plazo superado (negro). Se registran las demas para completar el mapa.
vistos = {}
for i, (sumin, cod) in enumerate(SEMAFORO):
    app, fl = abrir_detalle(page, sumin, cod, paso_excel=1)
    pestana(fl, "detalle")
    filas = semaforo(fl)
    capturar_paso(app, f"tipos_de_reclamo_{cod}", paso_excel=2 + i)
    vistos[cod] = filas
    print(f"  {cod}: (clase_total, clase_estacion, subtipo, nivel, meses) = {filas}")
    assert filas, f"{cod} no muestra tipos de reclamo"
    for f in filas:
        assert f[0] and f[1], f"Falta algun indicador de color del semaforo en {cod}: {f}"
    if i < len(SEMAFORO) - 1:
        app.close(); app = page
clases = sorted({c for fs in vistos.values() for f in fs for c in f[:2]})
print("  Clases de pastilla observadas:", clases)
# Reglas comprobables con los datos reales de Pruebas: reclamo con plazo largamente superado => negro; reclamo reciente => no negro.
assert all(f[0] == "n" for f in vistos[SEMAFORO[2][1]]), "RE006893 (84 dias vs plazo 30) debia mostrar el indicador total en negro"
assert any(f[0] != "n" for f in vistos[SEMAFORO[0][1]]), "RE006916 (5 dias vs plazo 30) no debia estar en negro"
print("  COBERTURA PARCIAL: faltan datos reales para naranja, rojo (dias == plazo) y los limites 50%/80%/100%; ver pendientes_revision.json")
'''

# ------------------------------------------------------------------------------------------------ CP015
CUERPOS["CP015"] = DATOS_PY + '''
app, fl = abrir_detalle(page, SEMAFORO[1][0], SEMAFORO[1][1], paso_excel=1)
pestana(fl, "detalle")
filas = semaforo(fl)
capturar_paso(app, "meses_registrados", paso_excel=3)
print("  Tipos de reclamo:", filas)
assert len(filas) >= 2, f"Se necesitan al menos 2 tipos de reclamo para validar la acumulacion: {filas}"
meses = [set(m.strip() for m in f[4].split(",") if m.strip()) for f in filas]
assert meses[0], "La primera fila no muestra meses registrados"
assert meses[0] <= meses[1], f"La segunda fila debia incluir los meses de la primera: {meses}"
assert meses[1] - meses[0] or meses[1] == meses[0], meses
capturar_paso(app, "segunda_fila_incluye_primera", paso_excel=4)
'''

# ------------------------------------------------------------------------------------------------ CP016
CUERPOS["CP016"] = DATOS_PY + '''
ACCIONES = {"INGRESADO", "FUNDADO", "NO FUNDADO", "TRASPASAR", "DERIVAR", "DEVOLVER", "TERMINADO", "CONCILIADO",
            "IMPROCEDENTE", "APELADO", "REASIGNAR", "ELIMINADO"}
app, fl = abrir_detalle(page, SEG_LARGO[0], SEG_LARGO[1], paso_excel=1)
pestana(fl, "detalle")
filas = filas_tbody(fl, "#rcCuerpoSeguimiento")
capturar_paso(app, "seguimiento", paso_excel=2)
print(f"  {len(filas)} movimientos")
for f in filas:
    print("   ", f[0], "|", f[1], "|", f[2], "|", f[3], "|", f[4])
assert len(filas) >= 2
for f in filas:
    assert sin_acentos(f[3]) in ACCIONES, f"Accion realizada fuera del catalogo RN-16: {f[3]!r}"
fechas = [f[4] for f in filas]
assert fechas == sorted(fechas), f"El seguimiento debia ordenarse por el TEXTO de la Fecha de Creacion: {fechas}"
capturar_paso(app, "orden_por_fecha_de_creacion", paso_excel=4)
'''

# ------------------------------------------------------------------------------------------------ CP017
CUERPOS["CP017"] = DATOS_PY + '''
app, fl = abrir_detalle(page, CITACION[0], CITACION[1], paso_excel=1)
pestana(fl, "detalle")
pet, fun, med = textos_lista(fl, "#rcPetitorio"), textos_lista(fl, "#rcFundamento"), textos_lista(fl, "#rcMediosProbatorios")
capturar_paso(app, "petitorio_fundamento_medios", paso_excel=2)
print(f"  Petitorio ({len(pet)}): {pet}\\n  Fundamento ({len(fun)}): {fun}\\n  Medios ({len(med)}): {med}")
assert len(pet) > 1, f"El petitorio debia mostrar varios registros: {pet}"
assert all(t.strip() for t in pet)
app.close(); app = page
app, fl = abrir_detalle(page, SEMAFORO[1][0], SEMAFORO[1][1], paso_excel=1)
pestana(fl, "detalle")
med2 = textos_lista(fl, "#rcMediosProbatorios")
capturar_paso(app, "medios_probatorios", paso_excel=4)
print("  Medios probatorios RE006915:", med2)
assert med2, "El reclamo RE006915-ESC-2026 tiene un medio probatorio en BD y no se muestra"
print("  COBERTURA PARCIAL: en 2026 no hay reclamos con mas de un Fundamento; el orden por correlativo solo se vio en Petitorio.")
'''

# ------------------------------------------------------------------------------------------------ CP018 / CP019 (menu contextual: copiar)
_GRILLAS_AUX = '''
def _copiar_grilla(app, fl, nombre):
    """Click izquierdo sobre la grilla (la marca activa), click derecho y Copiar. Devuelve el texto copiado o None si no tiene filas."""
    mostrar_grilla(fl, nombre)
    sel, hijo = GRILLAS[nombre]
    if fl.locator(sel).locator(hijo).count() == 0:
        return None
    instalar_espias(fl)
    fl.locator(sel).locator(hijo).first.click()
    clic_derecho_grilla(fl, nombre)
    accion_contextual(fl, "copiar")
    time.sleep(1.2)
    esp = [e for e in leer_espias(fl) if e.startswith("clip:")]
    cerrar_menu_contextual(fl)
    return esp[-1][5:] if esp else ""
'''

CUERPOS["CP018"] = DATOS_PY + _GRILLAS_AUX + '''
app, fl = abrir_detalle(page, AUDIENCIA[0], AUDIENCIA[1], paso_excel=1)
copiado = {}
for n, nombre in enumerate(GRILLAS):
    txt = _copiar_grilla(app, fl, nombre)
    capturar_paso(app, f"grilla_activa_{nombre}", paso_excel=3)
    print(f"  {nombre}: {'sin filas' if txt is None else repr(txt[:90])}")
    if txt is not None:
        assert txt, f"La grilla {nombre} no copio nada al ser la activa"
        copiado[nombre] = txt
assert len(copiado) >= 4, f"Se necesitan al menos 4 grillas con datos para validar la grilla activa: {list(copiado)}"
assert len(set(copiado.values())) == len(copiado), "Dos grillas distintas copiaron el mismo contenido: el menu no actua sobre la grilla clickeada"
for nombre in ("citaciones", "audiencias", "tipos", "seguimiento"):
    if nombre in copiado:
        cols = [c for c in lista_columnas(fl, GRILLAS[nombre][0]) if c]
        assert cols[0] in copiado[nombre].split("\\n")[0], f"Al activar {nombre} el menu no copio sus propios encabezados: {copiado[nombre][:100]!r}"
print("  Grillas sin datos en este reclamo (no verificadas):", [g for g in GRILLAS if g not in copiado])
'''

CUERPOS["CP019"] = DATOS_PY + _GRILLAS_AUX + '''
app, fl = abrir_detalle(page, AUDIENCIA[0], AUDIENCIA[1], paso_excel=1)
verificadas = []
for nombre in GRILLAS:
    txt = _copiar_grilla(app, fl, nombre)
    capturar_paso(app, f"copiar_{nombre}", paso_excel=2)
    if txt is None:
        print(f"  {nombre}: sin filas en este reclamo")
        continue
    lineas = txt.split("\\n")
    print(f"  {nombre}: {len(lineas)} linea(s); primera: {lineas[0][:100]!r}")
    assert len(lineas) >= 2 or nombre in ("petitorio", "fundamento", "medios"), f"{nombre}: lo copiado no trae encabezado + fila: {txt!r}"
    if nombre in ("citaciones", "audiencias", "tipos", "seguimiento"):
        cols = [c for c in lista_columnas(fl, GRILLAS[nombre][0]) if c]
        faltan = [c for c in cols if c not in lineas[0]]
        assert not faltan, f"{nombre}: faltan encabezados en lo copiado: {faltan}"
    verificadas.append(nombre)
assert len(verificadas) >= 4, f"Solo se pudo probar Copiar en {verificadas}"
print("  Copiar verificado en:", verificadas, "| sin datos (no probadas):", [g for g in GRILLAS if g not in verificadas])
'''

# ------------------------------------------------------------------------------------------------ CP020
CUERPOS["CP020"] = DATOS_PY + '''
context.add_init_script("window.print = function () { window.__printed = true; };")
app, fl = abrir_detalle(page, AUDIENCIA[0], AUDIENCIA[1], paso_excel=1)
ENCABEZADO_GRILLA = {"citaciones": "Cita", "audiencias": "Fecha Audiencia", "tipos": "Meses Registrados", "seguimiento": "Estaci"}
for nombre in ("citaciones", "audiencias", "tipos", "seguimiento"):
    mostrar_grilla(fl, nombre)
    sel, hijo = GRILLAS[nombre]
    assert fl.locator(sel).locator(hijo).count() > 0, f"La grilla {nombre} no tiene filas para probar"
    # Imprimir / Vista previa (abren una ventana nueva con el contenido)
    for accion in ("imprimir", "previsualizar"):
        clic_derecho_grilla(fl, nombre)
        opciones = opciones_menu_visibles(fl)
        print(f"  {nombre}: opciones visibles del menu contextual = {opciones}")
        assert {"copiar", "correo", "excel", "imprimir", "previsualizar"} <= set(opciones), f"{nombre}: el menu contextual no ofrece todas las opciones: {opciones}"
        with context.expect_page(timeout=20000) as np:
            accion_contextual(fl, accion)
        pop = np.value
        pop.wait_for_timeout(2500)
        html = pop.content()
        print(f"  {nombre}: {accion} -> ventana nueva con {len(html)} bytes")
        assert ENCABEZADO_GRILLA[nombre].lower() in html.lower(), f"La ventana de {accion} no muestra el contenido de {nombre}"
        capturar_paso(pop, f"{accion}_{nombre}", paso_excel=2)
        pop.close()
    # Exportar
    clic_derecho_grilla(fl, nombre)
    with app.expect_download(timeout=20000) as di:
        accion_contextual(fl, "excel")
    archivo = di.value.suggested_filename
    print(f"  {nombre}: Exportar -> {archivo}")
    assert archivo.lower().endswith((".xls", ".xlsx")), f"Archivo exportado inesperado: {archivo}"
    capturar_paso(app, f"exportar_{nombre}", paso_excel=2)
    cerrar_menu_contextual(fl)
# Enviar por correo: se prueba al final porque deja el iframe en estado de error si el cliente de correo no esta disponible.
clic_derecho_grilla(fl, "seguimiento")
accion_contextual(fl, "correo")
app.wait_for_timeout(4000)
urls = [f.url for f in app.frames]
capturar_paso(app, "enviar_por_correo_resultado", paso_excel=2)
print("  Enviar por correo -> frames:", urls)
if any(u.startswith("chrome-error") for u in urls):
    print("  OBSERVACION: 'Enviar por correo' deja el iframe en 'Este contenido esta bloqueado' (Edge bloquea el protocolo de correo/Outlook en este ambiente).")
'''

# ------------------------------------------------------------------------------------------------ CP021
CUERPOS["CP021"] = DATOS_PY + '''
app, fl = abrir_detalle(page, CITACION[0], CITACION[1], paso_excel=1)
descargas = []
app.on("download", lambda d: descargas.append(d.suggested_filename))
paginas0 = len(context.pages)
urls0 = [f.url for f in app.frames]
for nombre in ("petitorio", "fundamento", "medios"):
    mostrar_grilla(fl, nombre)
    instalar_espias(fl)
    clic_derecho_grilla(fl, nombre)
    visibles = opciones_menu_visibles(fl)
    capturar_paso(app, f"menu_contextual_{nombre}", paso_excel=3)
    print(f"  {nombre}: opciones visibles del menu contextual = {visibles}; descargas={descargas}; paginas={len(context.pages)}")
    # En las grillas de texto el sistema NO ofrece Enviar por correo / Exportar / Imprimir / Vista previa (las oculta): sin efecto posible.
    assert visibles == ["copiar"], f"{nombre}: el menu debia ofrecer solo Copiar y ofrece {visibles}"
    assert not descargas and len(context.pages) == paginas0 and [f.url for f in app.frames] == urls0, f"{nombre}: hubo algun efecto"
    cerrar_menu_contextual(fl)
print("  Las 4 opciones (correo, exportar, imprimir, vista previa) no se ofrecen en Petitorio/Fundamento/Medios: no producen ninguna accion.")
'''

# ------------------------------------------------------------------------------------------------ CP022
CUERPOS["CP022"] = DATOS_PY + '''
app, fl = abrir_detalle(page, AUDIENCIA[0], AUDIENCIA[1], paso_excel=1)
pestana(fl, "detalle")
COMUNES = ["#rcCuerpoTiposReclamo", "#rcCuerpoSeguimiento", "#rcPetitorio", "#rcFundamento", "#rcMediosProbatorios"]
base = None
for sub in ("primera", "reconsideracion", "apelacion", "citaciones", "audiencias"):
    subpestana(fl, sub)
    capturar_paso(app, f"subpestana_{sub}", paso_excel=3)
    estado = [(s, fl.locator(s).evaluate("e => !!e.offsetParent"), fl.locator(s).locator("tr,li").count()) for s in COMUNES]
    print(f"  {sub}: {estado}")
    assert all(v for _, v, _ in estado), f"Al abrir {sub} alguna seccion comun dejo de verse: {estado}"
    if base is None:
        base = [c for _, _, c in estado]
    assert [c for _, _, c in estado] == base, f"Al abrir {sub} cambiaron los datos de las secciones comunes: {estado}"
assert base[0] > 0 and base[1] > 0, f"Las secciones comunes deben tener datos: {base}"
'''

# ------------------------------------------------------------------------------------------------ CP023
CUERPOS["CP023"] = DATOS_PY + '''
app, fl = abrir_atencion_integral(page, VARIOS[0], paso_excel=1)
presionar_item_reclamos(app, fl)
assert resolver_pantalla(fl) == "listado"
capturar_paso(app, "listado_cargado", paso_excel=1)
fl.locator("body").evaluate("""() => { window.__vio = false; const el = document.querySelector('#cargar-modal');
    const chk = () => { if (getComputedStyle(el).display !== 'none') window.__vio = true; };
    new MutationObserver(chk).observe(el, {attributes: true}); setInterval(chk, 50); }""")
fl.locator("#rcCuerpoListado .rcFilaListado button").first.click()
esperar_detalle(fl)
app.wait_for_timeout(1500)
vio = fl.locator("body").evaluate("() => window.__vio")
oculto = fl.locator("#cargar-modal").evaluate("e => getComputedStyle(e).display === 'none'")
capturar_paso(app, "detalle_cargado_sin_indicador", paso_excel=3)
print(f"  Indicador de carga visto durante la consulta: {vio}; oculto al terminar: {oculto}")
assert vio, "No se llego a mostrar el indicador de carga durante la consulta del reclamo"
assert oculto, "El indicador de carga sigue visible tras terminar la consulta"
'''

# ------------------------------------------------------------------------------------------------ CP024
CUERPOS["CP024"] = DATOS_PY + '''
atenciones, ult = abrir_ultimas_llamadas(page, UNO[0], paso_excel=1)
app = ult
filas0 = filas_llamadas(ult)
peticiones = []
ult.on("request", lambda r: peticiones.append(r.url) if r.resource_type in ("xhr", "fetch") else None)
capturar_paso(ult, "listado_cargado", paso_excel=1)
fl = abrir_ver_reclamo(ult, UNO[1])
capturar_paso(ult, "reclamo_abierto", paso_excel=2)
peticiones.clear()
ult.get_by_role("button", name=re.compile(r"^\\s*x\\s*$", re.I)).first.click()
ult.wait_for_timeout(3000)
capturar_paso(ult, "reclamo_cerrado", paso_excel=3)
filas1 = filas_llamadas(ult)
print(f"  Filas antes: {len(filas0)}, despues de cerrar: {len(filas1)}; peticiones tras cerrar: {peticiones}")
assert ult.locator("iframe[src*='ReclamosComerciales']").count() == 0, "La ventana embebida no se cerro"
assert filas1 == filas0, "Al cerrar el reclamo el listado de Ultimas Llamadas cambio"
assert not peticiones, f"Al cerrar el reclamo se volvio a consultar al servicio: {peticiones}"
'''

# ------------------------------------------------------------------------------------------------ CP025
CUERPOS["CP025"] = DATOS_PY + '''
app, fl = abrir_atencion_integral(page, VARIOS[0], paso_excel=1)
presionar_item_reclamos(app, fl)
assert resolver_pantalla(fl) == "listado"
filas0 = filas_tbody(fl, "#rcCuerpoListado")
capturar_paso(app, "listado_cargado", paso_excel=1)
fl.locator("#rcCuerpoListado .rcFilaListado button").first.click()
esperar_detalle(fl)
capturar_paso(app, "detalle_abierto", paso_excel=2)
volver = fl.get_by_text(re.compile(r"Volver al listado", re.I))
assert volver.count() > 0 and volver.first.is_visible(), "No existe el boton 'Volver al listado' en el detalle (el flujo del CP025 no se puede completar)"
peticiones = []
app.on("request", lambda r: peticiones.append(r.url) if r.resource_type in ("xhr", "fetch") else None)
volver.first.click()
app.wait_for_timeout(2000)
capturar_paso(app, "listado_tras_volver", paso_excel=4)
assert filas_tbody(fl, "#rcCuerpoListado") == filas0, "El listado no se conservo igual al volver"
assert not peticiones, f"Al volver se reconsulto al servicio: {peticiones}"
'''

# ------------------------------------------------------------------------------------------------ CP026
CUERPOS["CP026"] = DATOS_PY + '''
app, fl = abrir_detalle(page, UNO[0], UNO[1], paso_excel=1)
pestana(fl, "detalle")
for nombre, (w, h) in (("escritorio_1920x1080", (1920, 1080)), ("tablet_768x1024", (768, 1024)), ("movil_375x667", (375, 667))):
    app.set_viewport_size({"width": w, "height": h})
    app.wait_for_timeout(1500)
    ancho, inner = fl.locator("body").evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    capturar_paso(app, f"resolucion_{nombre}", paso_excel=3)
    print(f"  {nombre}: scrollWidth={ancho}, innerWidth={inner}")
    assert ancho <= inner + 2, f"{nombre}: hay desbordamiento horizontal (scrollWidth {ancho} > innerWidth {inner})"
    assert fl.locator("#rcCodigo").is_visible(), f"{nombre}: el encabezado del reclamo no es visible"
app.set_viewport_size({"width": 1600, "height": 900})
print("  NOTA: la comparacion de fidelidad visual contra los mockups del EF 10.1.6 es una revision HUMANA sobre las capturas de esta evidencia.")
'''

for cp in MATRIZ:
    if cp in CUERPOS:
        add(cp, CUERPOS[cp])
    else:
        raise SystemExit(f"Falta el cuerpo de {cp}")

if __name__ == "__main__":
    if not CASES:
        raise SystemExit("CASES vacio - no hay nada que generar.")
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
