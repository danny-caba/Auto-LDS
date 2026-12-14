"""
generate_scripts.py de MS024706-SP4-IT2 - FUENTE DE VERDAD que genera los CP-0xx.py.

Proyecto: MAC Atencion Integral abierta desde el simulador "Genesys Demo Ivr", Sprint 4.
RF-01 (CP-001..CP-009) motivo de la llamada; RF-02 (CP-010..CP-018) plantilla de Denuncia (Linea Etica).
Helpers/ficha tecnica: _framework/modulos/genesys_mac_atencion.py. Evidencias de desarrollo de referencia:
"Evidencias de Desarrollo/CP-0xx/INDICE.md". Datos de Pruebas (04/12/2026): N-01 = 011000002 (el
011000001 de la matriz no existe en Pruebas), A-03 = 100014. Ningun cuerpo ESCRIBE en BD.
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
import genesys_mac_atencion as modulo_mac  # noqa: E402

PROYECTO = "MS024706-SP4-IT2"  # debe coincidir con el nombre de esta carpeta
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


HELPERS_MODULOS = fuente_modulo(modulo_mac)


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
        opciones_contexto = {{"viewport": {{"width": 1600, "height": 900}}, "permissions": ["clipboard-read", "clipboard-write"]}}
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


CUERPOS = {}

# ================================================================================================ RF-01
CUERPOS["CP-001"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
assert pestana_activa(f) == "Consultas", f"Pestana activa inesperada: {pestana_activa(f)!r}"
assert texto_sel(f, "#motivo-clasificacion") == "C - CONSULTAS", f"Clasificacion preseleccionada: {texto_sel(f, '#motivo-clasificacion')!r}"
capturar_paso(app, "consultas_c_preseleccionada", paso_excel=3)
ops = opciones(f, "#motivo-clasificacion")
print("  Opciones del combo Clasificacion:", ops)
assert ops[0] == "Seleccione la clasificación", f"Primera opcion: {ops[0]!r}"
cat = ops[1:]
abrevs = [o.split(" - ")[0] for o in cat]
assert len(cat) == 12, f"Se esperaban 12 clasificaciones, hay {len(cat)}: {cat}"
assert sorted(abrevs) == sorted(CATALOGO), f"Abreviaturas {abrevs} != catalogo {CATALOGO}"
assert len(set(cat)) == len(cat), f"Opciones repetidas: {cat}"
for o in cat:
    assert re.match(r"^[A-Z]{1,3} - [A-ZÁÉÍÓÚÑ0-9 ,./()-]+$", o), f"Formato de catalogo invalido: {o!r}"
for etq in ("C - CONSULTAS", "T - ATENCIONES TECNICAS", "D - DENUNCIAS", "P - PROYECTOS"):
    assert etq in cat, f"Falta la etiqueta {etq!r}"
f.locator("#motivo-clasificacion").evaluate("s => s.size = 13")
capturar_paso(app, "lista_combo_clasificacion", paso_excel=5)
f.locator("#motivo-clasificacion").evaluate("s => s.size = 0")
for paso, tab in ((8, "Atenciones técnicas"), (9, "Alumbrado público"), (10, "Denuncia"), (10, "Proyectos")):
    pestana(app, f, tab)
    sel = texto_sel(f, "#motivo-clasificacion")
    print(f"  Pestana {tab}: clasificacion={sel!r} tipo={texto_sel(f, '#motivo-tipo')!r} opciones={len(opciones(f, '#motivo-clasificacion')) - 1}")
    assert sel == PESTANA_CLASIF[tab], f"{tab}: clasificacion {sel!r} != {PESTANA_CLASIF[tab]!r}"
    assert len(opciones(f, "#motivo-clasificacion")) == 13, f"{tab}: el combo no ofrece las 12 clasificaciones"
    if tab == "Alumbrado público":
        assert "ALUMBRADO" in texto_sel(f, "#motivo-tipo").upper(), f"Alumbrado publico: tipo {texto_sel(f, '#motivo-tipo')!r}"
    capturar_paso(app, f"pestana_{tab}", paso_excel=paso)
app2, f2 = invocar(ivr, A01, V01, OP_AP, paso_excel=11)
app = app2
assert pestana_activa(f2) == "Alumbrado público", f"2da apertura: pestana {pestana_activa(f2)!r}"
assert texto_sel(f2, "#motivo-clasificacion") == "T - ATENCIONES TECNICAS", f"2da apertura: {texto_sel(f2, '#motivo-clasificacion')!r}"
assert "ALUMBRADO" in texto_sel(f2, "#motivo-tipo").upper(), f"2da apertura: tipo {texto_sel(f2, '#motivo-tipo')!r}"
capturar_paso(app, "segunda_apertura_alumbrado_publico", paso_excel=12)
'''

CUERPOS["CP-002"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
tipos_c = opciones(f, "#motivo-tipo")
print("  Tipos de C - CONSULTAS:", tipos_c)
assert tipos_c[0] == "Seleccione el tipo de pedido" and len(tipos_c) > 1, f"Combo tipo: {tipos_c}"
f.locator("#motivo-tipo").evaluate("s => s.size = Math.min(s.options.length, 15)")
capturar_paso(app, "tipos_de_la_clasificacion", paso_excel=3)
f.locator("#motivo-tipo").evaluate("s => s.size = 0")
elegir(app, f, "#motivo-tipo", index=1)
subs1 = opciones(f, "#motivo-subtipo")
elegir(app, f, "#motivo-tipo", index=2 if len(tipos_c) > 2 else 1)
subs2 = opciones(f, "#motivo-subtipo")
print("  Subtipos tipo1:", subs1, "| tipo2:", subs2)
assert len(subs1) > 1, "El combo subtipo no se lleno con el primer tipo"
if len(tipos_c) > 2:
    assert set(subs1[1:]) != set(subs2[1:]), "Dos tipos distintos ofrecen exactamente los mismos subtipos"
elegir(app, f, "#motivo-tipo", index=1)
f.locator("#motivo-subtipo").evaluate("s => s.size = Math.min(s.options.length, 15)")
capturar_paso(app, "subtipos_del_tipo", paso_excel=4)
f.locator("#motivo-subtipo").evaluate("s => s.size = 0")
elegir(app, f, "#motivo-clasificacion", label="T - ATENCIONES TECNICAS")
tipos_t = opciones(f, "#motivo-tipo")
print("  Tipos de T:", tipos_t)
assert len(tipos_t) > 1, "Combo tipo vacio con la clasificacion T"
assert not (set(tipos_t[1:]) & set(tipos_c[1:])), f"Quedaron tipos de la clasificacion anterior: {set(tipos_t[1:]) & set(tipos_c[1:])}"
assert pestana_activa(f) == "Consultas", f"La pestana cambio a {pestana_activa(f)!r}"
capturar_paso(app, "cambio_de_clasificacion", paso_excel=5)
elegir(app, f, "#motivo-clasificacion", index=0)
assert texto_sel(f, "#motivo-tipo") == "Seleccione el tipo de pedido", f"Tipo: {texto_sel(f, '#motivo-tipo')!r}"
assert len(opciones(f, "#motivo-tipo")) == 1, f"Sin clasificacion el combo tipo ofrece: {opciones(f, '#motivo-tipo')}"
capturar_paso(app, "sin_clasificacion_tipo_vacio", paso_excel=6)
elegir(app, f, "#motivo-clasificacion", label="C - CONSULTAS")
elegir(app, f, "#motivo-tipo", index=1)
elegir(app, f, "#motivo-tipo", index=0)
assert texto_sel(f, "#motivo-subtipo") == "Seleccione el subtipo de pedido", f"Subtipo: {texto_sel(f, '#motivo-subtipo')!r}"
assert len(opciones(f, "#motivo-subtipo")) == 1, f"Sin tipo el combo subtipo ofrece: {opciones(f, '#motivo-subtipo')}"
capturar_paso(app, "sin_tipo_subtipo_vacio", paso_excel=7)
'''

CUERPOS["CP-003"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
def verificar_limpio(etq, paso, tras_tipo=False):
    e = estado_motivo(f)
    print(f"  {etq}: {e}")
    if not tras_tipo:
        assert e["tipo"] == "Seleccione el tipo de pedido", f"{etq}: tipo con seleccion {e['tipo']!r}"
        assert e["n_subtipos"] == 1, f"{etq}: el subtipo conserva opciones"
    assert e["subtipo"] == "Seleccione el subtipo de pedido", f"{etq}: subtipo con seleccion {e['subtipo']!r}"
    assert e["descripcion"] == "", f"{etq}: la descripcion conserva {e['descripcion']!r}"
    assert not e["reiterativo"] and not e["critico"], f"{etq}: casillas marcadas"
    assert not e["poste_visible"], f"{etq}: el campo de poste sigue visible"
    capturar_paso(app, etq, paso_excel=paso)
for ronda in (1, 2):
    cargar_motivo_completo(app, f, N01, f"Descripcion QA ronda {ronda}")
    e = estado_motivo(f)
    assert e["poste"] == N01 and e["reiterativo"] and e["critico"] and e["descripcion"], f"Motivo no quedo cargado: {e}"
    capturar_paso(app, f"motivo_cargado_ronda_{ronda}", paso_excel=4 if ronda == 1 else 9)
    elegir(app, f, "#motivo-clasificacion", label="C - CONSULTAS")
    assert len(opciones(f, "#motivo-tipo")) > 1, "El tipo no se recargo con la nueva clasificacion"
    verificar_limpio(f"limpieza_cambio_clasificacion_ronda_{ronda}", 7 if ronda == 1 else 9)
    motivo_at_ap(app, f, SUBTIPO_CON_POSTE)
    assert visible(f, "#motivo-poste") and f.locator("#motivo-poste").input_value() == "", "El poste no volvio vacio"
    capturar_paso(app, f"vuelta_poste_vacio_ronda_{ronda}", paso_excel=8 if ronda == 1 else 9)
cargar_motivo_completo(app, f, N01, "Descripcion QA antes de cambiar tipo")
capturar_paso(app, "motivo_antes_de_cambiar_tipo", paso_excel=10)
subs_ap = opciones(f, "#motivo-subtipo")
tipo_otro = [o for o in opciones(f, "#motivo-tipo")[1:] if "ALUMBRADO" not in o.upper()][0]
elegir(app, f, "#motivo-tipo", label=tipo_otro)
subs_nuevo = opciones(f, "#motivo-subtipo")
assert not (set(subs_nuevo[1:]) & set(subs_ap[1:])), "Quedaron subtipos del tipo anterior"
verificar_limpio("limpieza_cambio_de_tipo", 12, tras_tipo=True)
elegir_por_texto(app, f, "#motivo-tipo", r"ALUMBRADO")
elegir(app, f, "#motivo-subtipo", value=SUBTIPO_CON_POSTE)
assert visible(f, "#motivo-poste") and f.locator("#motivo-poste").input_value() == "", "El poste no volvio vacio tras el cambio de tipo"
capturar_paso(app, "vuelta_a_ap_poste_vacio", paso_excel=13)
'''

CUERPOS["CP-004"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
def tiene_asterisco():
    return etiqueta_descripcion(f).endswith("*")
def sin_avisos(etq):
    av = textos_visibles(f, "obligatori|requerid|debe ingresar|complete|faltante")
    assert not av, f"{etq}: aparecieron avisos de validacion: {av}"
for paso, tab in ((3, "Consultas"), (4, "Proyectos"), (5, "Denuncia")):
    if pestana_activa(f) != tab:
        pestana(app, f, tab)
    if len(opciones(f, "#motivo-tipo")) > 1:
        elegir(app, f, "#motivo-tipo", index=1)
        if len(opciones(f, "#motivo-subtipo")) > 1:
            elegir(app, f, "#motivo-subtipo", index=1)
    print(f"  {tab}: rotulo={etiqueta_descripcion(f)!r}")
    assert not tiene_asterisco(), f"{tab}: la Descripcion muestra asterisco"
    sin_avisos(tab)
    capturar_paso(app, f"{tab}_sin_asterisco", paso_excel=paso)
pestana(app, f, "Atenciones técnicas")
otro = [o for o in opciones(f, "#motivo-tipo")[1:] if "ALUMBRADO" not in o.upper()][0]
elegir(app, f, "#motivo-tipo", label=otro)
assert not tiene_asterisco(), f"AT con {otro}: muestra asterisco"
capturar_paso(app, "at_otro_tipo_sin_asterisco", paso_excel=6)
elegir_por_texto(app, f, "#motivo-tipo", r"ALUMBRADO")
assert tiene_asterisco(), f"AT + AP: no muestra asterisco (rotulo {etiqueta_descripcion(f)!r})"
capturar_paso(app, "at_ap_con_asterisco", paso_excel=7)
elegir(app, f, "#motivo-tipo", label=otro)
assert not tiene_asterisco(), "El asterisco no desaparecio al cambiar de tipo"
capturar_paso(app, "cambio_de_tipo_sin_asterisco", paso_excel=8)
pestana(app, f, "Alumbrado público")
elegir(app, f, "#motivo-subtipo", index=1)
assert tiene_asterisco(), f"Pestana AP: no muestra asterisco (rotulo {etiqueta_descripcion(f)!r})"
capturar_paso(app, "pestana_ap_con_asterisco", paso_excel=9)
for tab in PESTANAS:
    pestana(app, f, tab)
    f.locator("#motivo-descripcion").click()
    f.locator("#speech-nombre").click()
    sin_avisos(tab)
    assert f.locator("#motivo-reiterativo").is_enabled(), f"{tab}: la atencion quedo bloqueada"
capturar_paso(app, "cinco_pestanas_sin_bloqueo", paso_excel=11)
texto = ("QA" + "0123456789" * 60)[:620]
f.locator("#motivo-descripcion").fill(texto)
n = len(f.locator("#motivo-descripcion").input_value())
print(f"  Descripcion con 620 caracteres escritos -> {n}")
assert n == 500, f"La descripcion no se detuvo en 500 (quedo {n})"
sin_avisos("tope 500")
capturar_paso(app, "descripcion_tope_500", paso_excel=12)
f.locator("#motivo-reiterativo").click()
assert f.locator("#motivo-reiterativo").is_checked(), "Con la descripcion en el tope, la casilla no responde"
elegir(app, f, "#motivo-clasificacion", label="C - CONSULTAS")
capturar_paso(app, "resto_operativo", paso_excel=13)
'''

CUERPOS["CP-005"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
R, C = f.locator("#motivo-reiterativo"), f.locator("#motivo-importante")
assert not R.is_checked() and not C.is_checked() and R.is_enabled() and C.is_enabled(), "Casillas no desmarcadas/habilitadas al abrir"
capturar_paso(app, "casillas_al_abrir", paso_excel=3)
R.click(); app.wait_for_timeout(400)
assert R.is_checked() and not C.is_checked(), "Marcar Reiterativo altero Caso critico"
C.click(); app.wait_for_timeout(400)
assert R.is_checked() and C.is_checked(), "Marcar Caso critico altero Reiterativo"
capturar_paso(app, "independencia_marcando", paso_excel=4)
R.click(); app.wait_for_timeout(400)
assert not R.is_checked() and C.is_checked(), "Desmarcar Reiterativo altero Caso critico"
C.click(); app.wait_for_timeout(400)
assert not R.is_checked() and not C.is_checked(), "Las casillas no quedaron desmarcadas"
capturar_paso(app, "independencia_desmarcando", paso_excel=5)
for tab in PESTANAS:
    pestana(app, f, tab)
    assert not R.is_checked() and not C.is_checked() and R.is_enabled() and C.is_enabled(), f"{tab}: casillas no desmarcadas/habilitadas"
capturar_paso(app, "cinco_pestanas_casillas", paso_excel=6)
pestana(app, f, "Alumbrado público")
marcan, no_marcan = [], []
for val, txt in zip(valores(f, "#motivo-subtipo")[1:], opciones(f, "#motivo-subtipo")[1:]):
    elegir(app, f, "#motivo-subtipo", value=val, espera_ms=1200)
    (marcan if C.is_checked() else no_marcan).append((val, txt))
    assert not R.is_checked(), f"El subtipo {txt} marco Reiterativo"
print("  Subtipos que marcan Caso critico:", marcan)
print("  Subtipos que NO lo marcan:", [t for _, t in no_marcan])
assert marcan, "Ningun subtipo de AP marca Caso critico (registrar en Hallazgo segun paso 12)"
capturar_paso(app, "recorrido_subtipos", paso_excel=7)
elegir(app, f, "#motivo-subtipo", value=marcan[0][0])
assert C.is_checked() and C.is_disabled(), f"Con {marcan[0][1]} Caso critico deberia estar marcada y deshabilitada"
C.click(force=True); app.wait_for_timeout(500)
assert C.is_checked(), "El asesor pudo desmarcar Caso critico con un subtipo que lo informa"
capturar_paso(app, "critico_marcado_y_deshabilitado", paso_excel=8)
elegir(app, f, "#motivo-subtipo", value=no_marcan[0][0])
assert not C.is_checked() and C.is_enabled(), "Con un subtipo que no lo informa la casilla no se desmarco/habilito"
elegir(app, f, "#motivo-subtipo", value=marcan[0][0])
assert C.is_checked() and C.is_disabled(), "La marca no se recalculo al volver al subtipo critico"
capturar_paso(app, "recalculo_de_la_marca", paso_excel=9)
elegir(app, f, "#motivo-subtipo", value=no_marcan[0][0])
C.click(); app.wait_for_timeout(400)
assert C.is_checked(), "No se pudo marcar Caso critico a voluntad"
C.click(); app.wait_for_timeout(400)
assert not C.is_checked(), "No se pudo desmarcar Caso critico a voluntad"
capturar_paso(app, "critico_a_voluntad", paso_excel=10)
pestana(app, f, "Denuncia")
elegir(app, f, "#motivo-tipo", index=1)
elegir(app, f, "#motivo-subtipo", index=1)
habil = boton_plantilla(f).is_enabled()
R.click(); C.click(); app.wait_for_timeout(500)
assert boton_plantilla(f).is_enabled() == habil == True, "Marcar las casillas cambio la habilitacion de Plantilla"
R.click(); C.click(); app.wait_for_timeout(500)
assert boton_plantilla(f).is_enabled(), "Desmarcar las casillas cambio la habilitacion de Plantilla"
capturar_paso(app, "casillas_no_alteran_plantilla", paso_excel=11)
'''

CUERPOS["CP-006"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
def foto():
    return {"pestana": pestana_activa(f), "speech": f.locator(".clasificacion__tab--activa").evaluate("_ => (document.body.innerText.match(/Speech de [^\\\\n]+/)||[''])[0]"),
            "nombre": f.locator("#speech-nombre").input_value(), "celular": f.locator("#speech-celular").input_value(),
            "direccion": f.locator("#speech-direccion").input_value(), "url": f.evaluate("location.href")}
base = foto()
print("  Estado anotado:", base)
capturar_paso(app, "estado_anotado", paso_excel=3)
for paso, clasif in ((5, "O - OBSERVACIONES Y SUGERENCIAS"), (6, "RC - RECLAMOS COMERCIALES")):
    elegir_por_texto(app, f, "#motivo-clasificacion", "^" + re.escape(clasif.split(" - ")[0]) + " - ")
    assert foto() == base, f"Al cambiar la clasificacion cambio la vista: {foto()} != {base}"
    capturar_paso(app, f"cambio_clasificacion_{paso}", paso_excel=paso)
def limpio(etq, clasif_esperada):
    e = estado_motivo(f)
    print(f"  {etq}: {e}")
    assert e["tipo"] == "Seleccione el tipo de pedido" and e["subtipo"] == "Seleccione el subtipo de pedido", f"{etq}: combos con seleccion {e}"
    assert e["descripcion"] == "" and not e["reiterativo"] and not e["critico"] and not e["poste_visible"], f"{etq}: formulario no limpio {e}"
    assert e["clasificacion"] == clasif_esperada, f"{etq}: clasificacion {e['clasificacion']!r} != {clasif_esperada!r}"
for ronda in (1, 2):
    pestana(app, f, "Atenciones técnicas")
    cargar_motivo_completo(app, f, N01, f"Motivo QA ronda {ronda}")
    capturar_paso(app, f"motivo_completo_ronda_{ronda}", paso_excel=7 if ronda == 1 else 11)
    pestana(app, f, "Consultas")
    limpio(f"cambio_de_pestana_ronda_{ronda}", "C - CONSULTAS")
    capturar_paso(app, f"limpieza_cambio_pestana_{ronda}", paso_excel=8 if ronda == 1 else 11)
    pestana(app, f, "Atenciones técnicas")
    elegir_por_texto(app, f, "#motivo-tipo", r"ALUMBRADO")
    elegir(app, f, "#motivo-subtipo", value=SUBTIPO_CON_POSTE)
    assert f.locator("#motivo-poste").input_value() == "", "El poste se conservo tras cambiar de pestana"
    capturar_paso(app, f"vuelta_poste_vacio_{ronda}", paso_excel=10 if ronda == 1 else 11)
cargar_motivo_completo(app, f, N01, "Motivo QA antes de cambiar de cliente")
buscar_cliente(app, f, A03)
nombre2 = f.locator("#speech-nombre").input_value()
print("  Cliente tras buscar A-03:", nombre2)
assert nombre2 and nombre2 != base["nombre"], "La ficha no cambio al cliente A-03"
limpio("cambio_de_cliente", PESTANA_CLASIF[pestana_activa(f)])
capturar_paso(app, "cambio_de_cliente_limpieza", paso_excel=12)
motivo_at_ap(app, f, SUBTIPO_CON_POSTE)
assert f.locator("#motivo-poste").input_value() == "", "Con A-03 el poste arrastra el numero anterior"
capturar_paso(app, "a03_poste_vacio", paso_excel=14)
buscar_cliente(app, f, A01)
motivo_at_ap(app, f, SUBTIPO_CON_POSTE)
assert f.locator("#motivo-poste").input_value() == "", "De vuelta en A-01 el poste no esta vacio"
capturar_paso(app, "vuelta_a01_poste_vacio", paso_excel=15)
'''

CUERPOS["CP-007"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_AT, paso_excel=2)
assert pestana_activa(f) == "Atenciones técnicas", f"Pestana {pestana_activa(f)!r}"
assert not visible(f, "#motivo-poste"), "El poste aparece con la clasificacion preseleccionada"
capturar_paso(app, "at_sin_tipo_sin_poste", paso_excel=3)
elegir_por_texto(app, f, "#motivo-tipo", r"ALUMBRADO")
assert not visible(f, "#motivo-poste"), "El poste aparece sin subtipo"
capturar_paso(app, "ap_sin_subtipo_sin_poste", paso_excel=4)
con, sin = [], []
for val, txt in zip(valores(f, "#motivo-subtipo")[1:], opciones(f, "#motivo-subtipo")[1:]):
    elegir(app, f, "#motivo-subtipo", value=val, espera_ms=1200)
    vp, ve = visible(f, "#motivo-poste"), visible(f, "#motivo-poste-elemento")
    assert vp == ve, f"{txt}: poste={vp} y tipo de elemento={ve} no aparecen juntos"
    (con if vp else sin).append((val, txt))
print("  Subtipos con poste:", [t for _, t in con]); print("  Subtipos sin poste:", [t for _, t in sin])
assert con and sin, "Se necesita al menos un subtipo con poste y uno sin poste"
capturar_paso(app, "recorrido_subtipos", paso_excel=5)
elegir(app, f, "#motivo-subtipo", value=con[0][0])
assert visible(f, "#motivo-poste") and visible(f, "#motivo-poste-elemento"), "No se muestran los dos campos con la pestana AT"
capturar_paso(app, "poste_visible_pestana_at", paso_excel=6)
escribir_poste(app, f, N01)
assert f.locator("#motivo-poste").input_value() == N01 and not textos_visibles(f, "no existe"), "N-01 no fue aceptado"
capturar_paso(app, "n01_aceptado", paso_excel=7)
elegir(app, f, "#motivo-subtipo", value=sin[0][0])
assert not visible(f, "#motivo-poste") and not visible(f, "#motivo-poste-elemento"), "Los campos no se ocultaron"
capturar_paso(app, "subtipo_sin_poste_oculto", paso_excel=8)
elegir(app, f, "#motivo-subtipo", value=con[0][0])
assert f.locator("#motivo-poste").input_value() == "", "El poste no volvio vacio"
capturar_paso(app, "vuelta_poste_vacio", paso_excel=9)
escribir_poste(app, f, N01)
otro = [o for o in opciones(f, "#motivo-tipo")[1:] if "ALUMBRADO" not in o.upper()][0]
elegir(app, f, "#motivo-tipo", label=otro)
assert not visible(f, "#motivo-poste"), "Con otro tipo el poste sigue visible"
elegir_por_texto(app, f, "#motivo-tipo", r"ALUMBRADO"); elegir(app, f, "#motivo-subtipo", value=con[0][0])
assert visible(f, "#motivo-poste") and f.locator("#motivo-poste").input_value() == "", "Tras cambiar tipo el poste no volvio vacio"
capturar_paso(app, "cambio_tipo_poste_vacio", paso_excel=10)
escribir_poste(app, f, N01)
elegir(app, f, "#motivo-clasificacion", label="C - CONSULTAS")
assert not visible(f, "#motivo-poste"), "Con otra clasificacion el poste sigue visible"
motivo_at_ap(app, f, con[0][0])
assert visible(f, "#motivo-poste") and f.locator("#motivo-poste").input_value() == "", "Tras cambiar clasificacion el poste no volvio vacio"
capturar_paso(app, "cambio_clasificacion_poste_vacio", paso_excel=11)
pestana(app, f, "Consultas")
motivo_at_ap(app, f, con[0][0])
assert visible(f, "#motivo-poste"), "En la pestana Consultas la combinacion no muestra el poste"
capturar_paso(app, "pestana_consultas_con_combinacion", paso_excel=12)
elegir(app, f, "#motivo-clasificacion", label="C - CONSULTAS")
assert not visible(f, "#motivo-poste"), "Al volver a C el poste no se oculto"
for tab in ("Alumbrado público", "Denuncia", "Proyectos"):
    pestana(app, f, tab)
    assert not visible(f, "#motivo-poste"), f"{tab}: el poste se muestra sin la combinacion completa"
capturar_paso(app, "demas_pestanas_sin_poste", paso_excel=13)
pestana(app, f, "Alumbrado público"); elegir(app, f, "#motivo-subtipo", value=con[0][0])
f.locator("#motivo-poste").click(); f.locator("#speech-nombre").click(); app.wait_for_timeout(800)
assert not textos_visibles(f, "obligatori|requerid|debe ingresar"), "Aparecio aviso de campo faltante con el poste vacio"
capturar_paso(app, "poste_vacio_sin_aviso", paso_excel=14)
'''

CUERPOS["CP-008"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_AT, paso_excel=3)
motivo_at_ap(app, f, SUBTIPO_CON_POSTE)
assert visible(f, "#motivo-poste") and visible(f, "#motivo-poste-elemento"), "No se muestran poste y tipo de elemento"
capturar_paso(app, "campos_poste_y_elemento", paso_excel=4)
rotulos = f.locator("#motivo-poste, #motivo-poste-elemento").evaluate_all("els => els.map(e => e.labels && e.labels[0] ? e.labels[0].innerText.trim() : '')")
print("  Rotulos de poste y tipo de elemento (EF v2: ambos con asterisco):", rotulos)
ops = opciones(f, "#motivo-poste-elemento")
print("  Tipo de elemento:", ops, "seleccionado:", texto_sel(f, "#motivo-poste-elemento"))
assert ops == ["Exacto", "Referencia"], f"Opciones de tipo de elemento: {ops}"
assert texto_sel(f, "#motivo-poste-elemento") == "Exacto", "Exacto no viene seleccionado"
capturar_paso(app, "tipo_elemento_exacto", paso_excel=5)
p = f.locator("#motivo-poste")
p.fill(""); p.type("01A1-000 01", delay=30)
v1 = p.input_value()
p.fill(""); p.type("0110000019", delay=30)
v2 = p.input_value()
print(f"  '01A1-000 01' -> {v1!r} | '0110000019' -> {v2!r}")
assert v1 == "01100001", f"No descarto los no-digitos (de '01A1-000 01' deben quedar sus digitos 01100001): {v1!r}"
assert v2 == "011000001", f"No se detuvo en 9 digitos: {v2!r}"
capturar_paso(app, "formato_solo_digitos_tope_9", paso_excel=6)
escribir_poste(app, f, N02)
msg = textos_visibles(f, "poste no existe")
print("  Mensaje con N-02:", msg, "valor:", repr(p.input_value()))
assert MSG_POSTE_NO_EXISTE in msg, f"No aparecio el mensaje exacto de poste inexistente: {msg}"
assert p.input_value() == "", "El campo no quedo vacio con N-02"
assert p.is_enabled() and not textos_visibles(f, "obligatori|requerid"), "La atencion quedo bloqueada o con aviso de faltante"
capturar_paso(app, "n02_mensaje_y_campo_vacio", paso_excel=8)
escribir_poste(app, f, N01)
assert p.input_value() == N01 and not textos_visibles(f, "poste no existe"), f"N-01 no aceptado ({p.input_value()!r})"
capturar_paso(app, "n01_aceptado", paso_excel=10)
elegir(app, f, "#motivo-poste-elemento", label="Referencia")
escribir_poste(app, f, N01)
assert p.input_value() == N01, "Con Referencia el valor no se conservo"
capturar_paso(app, "referencia_valor_conservado", paso_excel=11)
def error_500(ruta):
    origen = ruta.request.headers.get("origin", "*")
    ruta.fulfill(status=500, body="error simulado", headers={"Access-Control-Allow-Origin": origen, "Access-Control-Allow-Credentials": "true"})
AVISO = "No se pudo validar el número de poste. Puede continuar con el número informado."
for causa, manejador in (("sin_respuesta", lambda r: r.abort()), ("error_http_500", error_500)):
    app.route("**/ObtenerInformacionPoste**", manejador)
    escribir_poste(app, f, N01)
    aviso = textos_visibles(f, "valid|verific|no se pudo|no pudo")
    print(f"  DEGRADACION {causa} (ObtenerInformacionPoste): aviso=", aviso, "valor=", repr(p.input_value()))
    capturar_paso(app, f"degradacion_informacion_poste_{causa}", paso_excel=13)
    assert p.input_value() == N01, f"{causa}: el numero no se conservo"
    assert MSG_POSTE_NO_EXISTE not in aviso, f"{causa}: se mostro el mensaje de poste inexistente"
    assert AVISO in " ".join(aviso), f"{causa}: no aparecio el aviso literal de la EF: {aviso}"
    app.unroute("**/ObtenerInformacionPoste**")
escribir_poste(app, f, N01)
assert p.input_value() == N01 and not textos_visibles(f, "no pudo validarse|poste no existe"), "Desbloqueado, N-01 no se acepta sin aviso"
capturar_paso(app, "bloqueo_retirado_aceptado", paso_excel=15)
'''

CUERPOS["CP-009"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_AT, paso_excel=3)
motivo_at_ap(app, f, SUBTIPO_CON_POSTE)
p = f.locator("#motivo-poste")
escribir_poste(app, f, N03)
txt, btns = dialogo_abierto(f), botones_dialogo(f)
print("  Dialogo con N-03:", repr(txt)); print("  Botones:", btns)
assert "bloqueo" in txt.lower(), f"No aparecio el dialogo de bloqueo: {txt!r}"
assert "El poste registra un bloqueo:" in txt and "¿Desea continuar con este poste?" in txt, f"El mensaje no sigue el formato de la EF: {txt!r}"
assert sorted(btns) == ["No", "Sí"], f"Botones del dialogo: {btns}"
assert "registr" not in txt.lower().replace("registra un bloqueo", ""), f"El mensaje menciona el registro del pedido: {txt!r}"
capturar_paso(app, "dialogo_bloqueo", paso_excel=5)
pulsar_dialogo(app, f, "Sí")
assert p.input_value() == N03 and not dialogo_abierto(f), "Con Si el poste no se mantuvo"
capturar_paso(app, "respuesta_si_poste_mantenido", paso_excel=7)
escribir_poste(app, f, N03)
assert "bloqueo" in dialogo_abierto(f).lower(), "La segunda vez no aparecio el dialogo"
pulsar_dialogo(app, f, "No")
assert p.input_value() == "" and p.is_enabled(), f"Con No el poste no se descarto ({p.input_value()!r})"
capturar_paso(app, "respuesta_no_poste_descartado", paso_excel=8)
f.locator("#motivo-reiterativo").click()
assert f.locator("#motivo-reiterativo").is_checked() and not textos_visibles(f, "obligatori|requerid"), "La atencion quedo bloqueada"
capturar_paso(app, "atencion_operativa", paso_excel=9)
def error_500(ruta):
    origen = ruta.request.headers.get("origin", "*")
    ruta.fulfill(status=500, body="error simulado", headers={"Access-Control-Allow-Origin": origen, "Access-Control-Allow-Credentials": "true"})
AVISO = "No se pudo verificar el bloqueo del número de poste. Puede continuar con el número informado."
for causa, manejador in (("sin_respuesta", lambda r: r.abort()), ("error_http_500", error_500)):
    app.route("**/VerificarBloqueoDePoste**", manejador)
    escribir_poste(app, f, N03)
    txt_deg = dialogo_abierto(f)
    aviso = textos_visibles(f, "no se pudo|no pudo")
    print(f"  DEGRADACION {causa} (VerificarBloqueoDePoste): dialogo=", repr(txt_deg), "valor=", repr(p.input_value()), "avisos=", aviso)
    capturar_paso(app, f"degradacion_verificacion_bloqueo_{causa}", paso_excel=11)
    assert "bloqueo" not in txt_deg.lower(), f"{causa}: se mostro la pregunta de bloqueo"
    assert p.input_value() == N03, f"{causa}: el poste no se conservo"
    assert AVISO in " ".join(aviso), f"{causa}: no aparecio el aviso literal de la EF: {aviso}"
    app.unroute("**/VerificarBloqueoDePoste**")
escribir_poste(app, f, N03)
assert "bloqueo" in dialogo_abierto(f).lower(), "Retirado el bloqueo, la pregunta no volvio a presentarse"
assert not textos_visibles(f, "no se pudo verificar"), "Retirado el bloqueo de la solicitud, el aviso sigue visible"
capturar_paso(app, "bloqueo_retirado_pregunta_vuelve", paso_excel=12)
pulsar_dialogo(app, f, "No")
'''

# ================================================================================================ RF-02
CUERPOS["CP-010"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
def n_plantilla():
    return f.get_by_role("button", name=re.compile(r"Plantilla", re.I)).count()
assert n_plantilla() == 0, "Con Consultas el boton Plantilla existe"
capturar_paso(app, "consultas_sin_boton", paso_excel=3)
for tab in ("Atenciones técnicas", "Alumbrado público", "Proyectos"):
    pestana(app, f, tab)
    assert n_plantilla() == 0, f"Con {tab} el boton Plantilla existe"
    capturar_paso(app, f"{tab}_sin_boton", paso_excel=4)
pestana(app, f, "Denuncia")
assert n_plantilla() == 1 and boton_plantilla(f).is_disabled(), "En Denuncia el boton no se muestra deshabilitado"
capturar_paso(app, "denuncia_boton_deshabilitado", paso_excel=5)
elegir(app, f, "#motivo-tipo", index=1)
assert boton_plantilla(f).is_disabled(), "Con tipo y sin subtipo el boton se habilito"
capturar_paso(app, "tipo_sin_subtipo_deshabilitado", paso_excel=6)
elegir(app, f, "#motivo-subtipo", index=1)
assert boton_plantilla(f).is_enabled(), "Con los tres datos el boton no se habilito"
capturar_paso(app, "subtipo_habilitado", paso_excel=7)
elegir(app, f, "#motivo-tipo", index=2)
assert boton_plantilla(f).is_disabled(), "Al cambiar el tipo el boton no volvio a deshabilitarse"
capturar_paso(app, "cambio_tipo_deshabilitado", paso_excel=8)
elegir(app, f, "#motivo-subtipo", index=1)
assert boton_plantilla(f).is_enabled() and f.locator("#motivo-descripcion").input_value() == "", "Sin descripcion/casillas el boton no se habilita"
capturar_paso(app, "habilitado_sin_descripcion", paso_excel=9)
url0 = f.evaluate("location.href")
elegir(app, f, "#motivo-clasificacion", label="C - CONSULTAS")
assert n_plantilla() == 1 and boton_plantilla(f).is_disabled(), "Al corregir la clasificacion el boton desaparecio o quedo habilitado"
assert pestana_activa(f) == "Denuncia" and f.evaluate("location.href") == url0, "La pestana o la vista cambiaron"
capturar_paso(app, "clasificacion_corregida", paso_excel=10)
'''

RESPUESTA_DETALLE = '''
respuestas = []

def buscar_contacto(nodo):
    if isinstance(nodo, dict):
        for k, v in nodo.items():
            if k.lower() == "contacto" and isinstance(v, dict):
                return {x.lower(): y for x, y in v.items()}
        nodo = list(nodo.values())
    if isinstance(nodo, list):
        for x in nodo:
            r = buscar_contacto(x)
            if r is not None:
                return r
    return None

def escuchar(contexto):
    contexto.on("response", lambda r: respuestas.append(r) if "ObtenerAtencionDetalle" in r.url and r.request.method != "OPTIONS" else None)

def contacto_del_servicio(ctx, paso):
    assert respuestas, "No se capturo la respuesta de ObtenerAtencionDetalle"
    c = buscar_contacto(respuestas[-1].json())
    assert c is not None, "La respuesta no trae detalle.contacto"
    fijo = str(c.get("telefonofijo1") or "").strip()
    movil = str(c.get("telefonomovil") or "").strip()
    print(f"  Response ObtenerAtencionDetalle: contacto.telefonoFijo1={fijo!r} contacto.telefonoMovil={movil!r}")
    hoja = ctx.new_page()
    hoja.set_content("<html><body style='font-family:Segoe UI;padding:30px'><h2>Response de ObtenerAtencionDetalle</h2>"
                     f"<p style='font-size:13px'>HTTP {respuestas[-1].status} · {respuestas[-1].url.split('?')[0]}</p>"
                     "<table border='1' cellpadding='10' style='border-collapse:collapse;font-size:18px'>"
                     f"<tr><td>detalle.contacto.telefonoFijo1</td><td><b>{fijo or '(vacio)'}</b></td></tr>"
                     f"<tr><td>detalle.contacto.telefonoMovil</td><td><b>{movil or '(vacio)'}</b></td></tr></table></body></html>")
    capturar_paso(hoja, "response_obtener_atencion_detalle", paso_excel=paso)
    hoja.close()
    return fijo, movil
'''

CUERPOS["CP-011"] = RESPUESTA_DETALLE + '''
ivr = abrir_ivr(page)
escuchar(ivr.context)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=3)
abrir_plantilla(app, f)
assert TITULO_PLANTILLA in f.locator("#titulo-plantilla-denuncia").inner_text(), f"Titulo: {f.locator('#titulo-plantilla-denuncia').inner_text()!r}"
for t in ("A) Datos del cliente", "B) Datos del caso", "C) Vista previa del correo"):
    assert f.get_by_text(t, exact=True).count() > 0, f"Falta la seccion {t!r}"
cuerpo = f.locator("body").inner_text()
for t in ("Puedes ingresar tu denuncia por los siguientes medios:", "0800-0-0795", "lineaeticaluzdelsur@kpmg.com.ar", "lineaeticaluzdelsur.lineaseticas.com"):
    assert t in cuerpo, f"Falta en el recuadro de canales: {t!r}"
assert boton_ventana(f, "Cancelar").is_visible() and boton_ventana(f, "Guardar").is_visible(), "Faltan Cancelar/Guardar"
a = campos_a(f)
print("  Seccion A con V-01:", a)
capturar_paso(app, "ventana_con_v01", paso_excel=4)
assert all(a[k] for k in ("suministro", "cliente", "direccion", "distrito")), f"Seccion A incompleta: {a}"
fijo, movil = contacto_del_servicio(ivr.context, 9)
assert a["suministro"] == A01 and a["celular"] == V01, f"Con V-01 el Celular deberia ser {V01}: {a}"
assert a["telefono"] == fijo, f"El campo Telefono ({a['telefono']!r}) no coincide con contacto.telefonoFijo1 del servicio ({fijo!r})"
assert list(a.values()).count(V01) == 1, f"El numero del speech aparece mas de una vez: {a}"
capturar_paso(app, "telefono_coincide_con_el_servicio", paso_excel=9)

def con_numero(numero, nombre, paso):
    boton_ventana(f, "Cancelar").click(); app.wait_for_timeout(1200)
    f.locator("#speech-celular").fill(numero); f.locator("#speech-nombre").click(); app.wait_for_timeout(800)
    boton_plantilla(f).click(); app.wait_for_timeout(2000)
    r = campos_a(f)
    print(f"  Seccion A con speech {numero}:", r)
    capturar_paso(app, nombre, paso_excel=paso)
    assert list(r.values()).count(numero) == 1, f"El numero {numero} no aparece exactamente una vez: {r}"
    return r

a2 = con_numero(V03, "speech_corregido_celular", 10)
assert a2["celular"] == V03 and a2["telefono"] == fijo, f"El numero corregido no prevalece: {a2}"
b = con_numero(V02, "speech_numero_fijo", 11)
assert b["telefono"] == V02, f"Con el fijo {V02} el Telefono deberia mostrarlo: {b}"
assert b["celular"] == movil, f"El campo Celular ({b['celular']!r}) no coincide con contacto.telefonoMovil ({movil!r})"
a = con_numero(V01, "vuelta_a_v01", 13)
assert a["telefono"] == fijo and a["celular"] == V01, f"Al volver a V-01 el reparto cambio: {a}"
for k in a:
    loc = f.locator(f"#plantilla-{k}")
    assert loc.evaluate("e => e.readOnly || e.disabled"), f"El campo {k} admite edicion"
capturar_paso(app, "seccion_a_solo_lectura", paso_excel=14)
f.locator("#plantilla-actividad").fill("QA T-01 4321")
assert campos_a(f) == a, "La seccion A cambio al escribir en B"
capturar_paso(app, "seccion_a_estable_con_b", paso_excel=15)
'''

CUERPOS["CP-012"] = RESPUESTA_DETALLE + '''
from datetime import datetime
ahora = datetime.now()
print("  Fecha y hora del sistema:", ahora.strftime("%Y-%m-%d %H:%M"))
ivr = abrir_ivr(page)
escuchar(ivr.context)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=3)
abrir_plantilla(app, f)
fecha = f.locator("#plantilla-fecha").input_value()
dif = abs((datetime.strptime(fecha, "%Y-%m-%dT%H:%M") - ahora).total_seconds())
print(f"  Fecha propuesta: {fecha} (diferencia {dif:.0f}s)")
assert dif <= 120, f"La fecha propuesta {fecha} difiere mas de 2 minutos del sistema"
capturar_paso(app, "fecha_propuesta", paso_excel=4)
T01 = "QA-T01 prueba 4321"
campos = {"actividad": "Actividad realizada:", "hecho": "Hecho sucedido:", "personal": "Datos del personal involucrado:",
          "empresa": "Datos de la empresa contratista:", "testigos": "Datos de testigos adicionales:"}
for k, etq in campos.items():
    f.locator(f"#plantilla-{k}").fill(f"{T01} {k}")
    app.wait_for_timeout(300)
    assert f.locator(f"#plantilla-{k}").input_value() == f"{T01} {k}", f"{k} no conserva lo escrito"
    assert linea_vp(f, etq) == f"{etq} {T01} {k}", f"Vista previa no actualizada en el acto para {k}: {linea_vp(f, etq)!r}"
f.locator("#plantilla-monto").fill("250.75"); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(500)
assert f.locator("#plantilla-monto").input_value() == "S/ 250.75", f"Monto: {f.locator('#plantilla-monto').input_value()!r}"
capturar_paso(app, "seccion_b_editable_y_vista_previa", paso_excel=5)
f.locator("#plantilla-fecha").fill("2026-01-15T09:30"); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(600)
assert f.locator("#plantilla-fecha").input_value() == "2026-01-15T09:30", "La fecha del pasado no se conservo"
print("  Linea fecha:", linea_vp(f, "Fecha y hora:"))
assert "15/01/2026 09:30" in (linea_vp(f, "Fecha y hora:") or ""), f"La vista previa no refleja la fecha: {linea_vp(f, 'Fecha y hora:')!r}"
capturar_paso(app, "fecha_del_pasado", paso_excel=6)
for r, esp in (("si", "Sí"), ("no", "No")):
    f.locator(f"#plantilla-evidencia-{r}").check(); app.wait_for_timeout(500)
    assert linea_vp(f, "Evidencia presentada:") == f"Evidencia presentada: {esp}", f"Evidencia {esp}: {linea_vp(f, 'Evidencia presentada:')!r}"
capturar_paso(app, "evidencia_si_y_no", paso_excel=7)
vp = vista_previa(f)
lineas = [l for l in vp.splitlines() if l.strip()]
print("  Vista previa:\\n" + vp)
assert lineas[0].startswith("Código de atención de la llamada:"), f"Primera linea: {lineas[0]!r}"
assert "Estimado/a," in vp and "Datos del cliente" in vp and "Datos del caso" in vp, "Faltan bloques del cuerpo"
assert lineas[-2] == "Saludos," and lineas[-1] == "{Nombre asesor}", f"Firma: {lineas[-2:]}"
assert not re.findall(r"\\{(?!Nombre asesor\\})[^}]*\\}", vp), f"Marcas sin resolver: {re.findall(r'[{][^}]*[}]', vp)}"
capturar_paso(app, "seccion_c_armada", paso_excel=8)
antes = vista_previa(f)
f.locator("#plantilla-vista-previa").click()
app.keyboard.type("XYZ")
assert vista_previa(f) == antes, "La vista previa admitio edicion"
capturar_paso(app, "seccion_c_sin_edicion", paso_excel=9)
a = campos_a(f)
fijo, movil = contacto_del_servicio(ivr.context, 11)
assert a["celular"] == V01 and a["telefono"] == fijo, f"Telefono/Celular no coinciden con el speech y el servicio: {a} / fijo={fijo!r}"
for etq, k in (("Suministro:", "suministro"), ("Cliente:", "cliente"), ("Distrito:", "distrito"), ("Referencias:", "referencias"), ("Teléfono:", "telefono"), ("Celular:", "celular")):
    assert linea_vp(f, etq) == f"{etq} {a[k]}".strip(), f"{etq} vista previa {linea_vp(f, etq)!r} != seccion A {a[k]!r}"
capturar_paso(app, "seccion_a_en_vista_previa", paso_excel=11)
f.locator("#plantilla-hecho").fill("X" * 400)
w = f.locator("#plantilla-vista-previa").evaluate("e => [e.scrollWidth, e.clientWidth]")
print("  Vista previa scrollWidth/clientWidth con texto largo sin espacios:", w)
assert w[0] <= w[1] + 2, f"Desplazamiento horizontal en la vista previa: {w}"
capturar_paso(app, "texto_largo_sin_espacios", paso_excel=12)
'''

CUERPOS["CP-013"] = '''
from datetime import datetime, timedelta
ahora = datetime.now()
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=3)
abrir_plantilla(app, f)
fe = f.locator("#plantilla-fecha")
def ajustar(valor):
    fe.fill(valor); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(700)
    return fe.input_value()
manana = (ahora + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
r1 = ajustar(manana)
print(f"  Dia posterior {manana} -> {r1}")
assert datetime.strptime(r1, "%Y-%m-%dT%H:%M") <= datetime.now() + timedelta(minutes=1), f"Acepto un dia futuro: {r1}"
assert not textos_visibles(f, "inválid|invalid|error"), "Aparecio mensaje de error"
capturar_paso(app, "dia_posterior_ajustado", paso_excel=4)
hora_fut = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M") if datetime.now().hour < 23 else None
if hora_fut:
    r2 = ajustar(hora_fut)
    print(f"  Hora posterior {hora_fut} -> {r2}")
    assert datetime.strptime(r2, "%Y-%m-%dT%H:%M") <= datetime.now() + timedelta(minutes=1), f"Acepto una hora futura: {r2}"
capturar_paso(app, "hora_posterior_ajustada", paso_excel=5)
r3 = ajustar("2026-03-10T08:15")
assert r3 == "2026-03-10T08:15" and "10/03/2026 08:15" in (linea_vp(f, "Fecha y hora:") or ""), f"Fecha del pasado: {r3} / {linea_vp(f, 'Fecha y hora:')!r}"
capturar_paso(app, "fecha_pasado_aceptada", paso_excel=7)
topes = {"actividad": (60, 50), "personal": (60, 50), "empresa": (70, 60), "testigos": (101, 100), "hecho": (501, 500)}
for k, (escribe, tope) in topes.items():
    f.locator(f"#plantilla-{k}").fill("")
    f.locator(f"#plantilla-{k}").type(("QA" + "abcdefghij" * 60)[:escribe], delay=0)
    n = len(f.locator(f"#plantilla-{k}").input_value())
    print(f"  {k}: escritos {escribe} -> {n} (tope {tope})")
    assert n == tope, f"{k} no se detuvo en {tope} (quedo {n})"
    if k in ("testigos", "hecho"):
        cont = f.locator(f"#plantilla-{k}-contador").inner_text().strip()
        assert cont == f"{tope} de {tope} caracteres", f"Contador {k}: {cont!r}"
    capturar_paso(app, f"tope_{k}", paso_excel={"actividad": 8, "personal": 9, "empresa": 9, "testigos": 10, "hecho": 11}[k])
assert not textos_visibles(f, "inválid|invalid|error"), "Aparecio mensaje de error con los topes"
toast, clip = copiar(app, f)
assert toast and normalizar(clip) == normalizar(vista_previa(f)), "La copia no coincide con la vista previa"
capturar_paso(app, "copia_con_topes", paso_excel=12)
boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1500)
assert not plantilla_abierta(f), "Guardar no cerro la ventana"
capturar_paso(app, "guardar_cierra", paso_excel=13)
'''

CUERPOS["CP-014"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
abrir_plantilla(app, f)
m = f.locator("#plantilla-monto")
def monto(valor):
    m.fill(""); m.type(valor, delay=20); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(700)
    return m.input_value(), linea_vp(f, "Monto solicitado:")
casos = [("1500.50", "S/ 1,500.50", 3), ("1500", "S/ 1,500.00", 4), ("1500.505", "S/ 1,500.50", 5)]
for valor, esperado, paso in casos:
    campo, linea = monto(valor)
    print(f"  {valor!r} -> campo {campo!r} | vista previa {linea!r}")
    assert campo == esperado, f"{valor}: campo {campo!r} != {esperado!r}"
    assert linea == f"Monto solicitado: {esperado}", f"{valor}: vista previa {linea!r}"
    capturar_paso(app, f"monto_{valor}", paso_excel=paso)
toast, clip = copiar(app, f)
assert "Monto solicitado: S/ 1,500.50" in clip, f"La copia no trae el monto formateado: {[l for l in clip.splitlines() if 'Monto' in l]}"
capturar_paso(app, "copia_monto_formateado", paso_excel=7)
m.fill(""); f.locator("#plantilla-actividad").click(); app.wait_for_timeout(600)
assert m.input_value() == "" and linea_vp(f, "Monto solicitado:") == "Monto solicitado:", f"Vacio: {linea_vp(f, 'Monto solicitado:')!r}"
capturar_paso(app, "monto_vacio", paso_excel=8)
campo, linea = monto("abc")
assert campo == "" and linea == "Monto solicitado:", f"'abc' aceptado: {campo!r} / {linea!r}"
capturar_paso(app, "monto_no_importe", paso_excel=9)
for t03 in ("12345678901", "1234567890.123"):
    campo, linea = monto(t03)
    print(f"  T-03 {t03!r} -> {campo!r} | {linea!r}")
    digitos = re.sub(r"\\D", "", campo)
    assert len(digitos) <= 12 and len(campo.split(".")[0].replace("S/ ", "").replace(",", "")) <= 10, f"Excede el tope: {campo!r}"
    assert linea == f"Monto solicitado: {campo}", "La vista previa no muestra el importe acotado"
capturar_paso(app, "monto_tope", paso_excel=10)
assert boton_ventana(f, "Copiar").is_enabled() and boton_ventana(f, "Guardar").is_enabled(), "Copiar/Guardar bloqueados"
monto("1500.50")
toast, clip = copiar(app, f)
assert [l for l in clip.splitlines() if l.startswith("Monto")] == ["Monto solicitado: S/ 1,500.50"], "Formato distinto en la copia"
capturar_paso(app, "copia_final", paso_excel=12)
m.fill(""); f.locator("#plantilla-actividad").click()
assert boton_ventana(f, "Copiar").is_enabled() and boton_ventana(f, "Guardar").is_enabled(), "Con monto vacio se bloquean las acciones"
capturar_paso(app, "monto_vacio_acciones_disponibles", paso_excel=13)
'''

CUERPOS["CP-015"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
abrir_plantilla(app, f)
si, no = f.locator("#plantilla-evidencia-si"), f.locator("#plantilla-evidencia-no")
assert not si.is_checked() and not no.is_checked(), "La pregunta no se presenta sin respuesta"
assert linea_vp(f, "Evidencia presentada:") == "Evidencia presentada:", f"Linea inicial: {linea_vp(f, 'Evidencia presentada:')!r}"
capturar_paso(app, "evidencia_sin_respuesta", paso_excel=3)
def detalle():
    return textos_visibles(f, "fonoluz@luzdelsur.com.pe")
for r, esp, paso in (("si", "Sí", 4), ("no", "No", 5), ("si", "Sí", 6)):
    f.locator(f"#plantilla-evidencia-{r}").check(); app.wait_for_timeout(600)
    d = detalle()
    print(f"  Respuesta {esp}: linea={linea_vp(f, 'Evidencia presentada:')!r} detalle={d}")
    assert linea_vp(f, "Evidencia presentada:") == f"Evidencia presentada: {esp}", f"Linea con {esp}"
    assert bool(d) == (esp == "Sí"), f"Detalle de evidencia visible={bool(d)} con {esp}"
    if esp == "Sí":
        txt = " ".join(d)
        assert re.search(r"foto", txt, re.I) and re.search(r"video", txt, re.I), f"El detalle no menciona fotos/videos: {txt!r}"
    capturar_paso(app, f"evidencia_{esp}", paso_excel=paso)
assert si.is_checked() != no.is_checked(), "Las dos opciones quedaron marcadas a la vez"
assert not f.get_by_role("button", name=re.compile(r"Enviar", re.I)).count(), "Existe una accion de envio"
capturar_paso(app, "una_sola_respuesta", paso_excel=7)
toast, clip = copiar(app, f)
assert "Evidencia presentada: Sí" in clip, "La copia no trae la evidencia"
capturar_paso(app, "copia_evidencia", paso_excel=9)
lineas = [l for l in vista_previa(f).splitlines() if l.strip()]
print("  Linea del codigo (maqueta, no se verifica su valor):", lineas[0])
assert lineas[0].startswith("Código de atención de la llamada:") and lineas[1] == "Estimado/a,", f"Inicio del cuerpo: {lineas[:2]}"
assert lineas[-2:] == ["Saludos,", "{Nombre asesor}"], f"Firma: {lineas[-2:]}"
capturar_paso(app, "codigo_y_firma", paso_excel=12)
'''

CUERPOS["CP-016"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
abrir_plantilla(app, f)
T01 = "QA-T01 prueba 4321"
f.locator("#plantilla-actividad").fill(T01)
f.locator("#plantilla-monto").fill("1500.50"); f.locator("#plantilla-hecho").click(); app.wait_for_timeout(600)
capturar_paso(app, "datos_cargados", paso_excel=3)
bc = boton_ventana(f, "Copiar").bounding_box(); tc = f.locator("#titulo-vista-previa").bounding_box(); cv = f.locator("#plantilla-vista-previa").bounding_box()
print("  Copiar:", bc, "| titulo C:", tc, "| vista previa:", cv)
assert bc["x"] > tc["x"] + tc["width"] - 5 and abs((bc["y"] + bc["height"] / 2) - (tc["y"] + tc["height"] / 2)) < 25 and bc["y"] < cv["y"], "Copiar no esta a la derecha del titulo de la seccion C"
capturar_paso(app, "boton_copiar_posicion", paso_excel=4)
toast, clip = copiar(app, f)
print("  Portapapeles:\\n" + clip)
assert toast, f"No aparecio el aviso {MSG_COPIADO!r}"
capturar_paso(app, "aviso_copiado", paso_excel=5)
for t in ("Estimado/a,", "Datos del cliente", "Datos del caso", "Saludos,", "{Nombre asesor}"):
    assert t in clip, f"Falta en lo copiado: {t!r}"
assert f"Actividad realizada: {T01}" in clip and "Monto solicitado: S/ 1,500.50" in clip, "Lo copiado no trae T-01 o el monto formateado"
for t in ("0800-0-0795", "lineaeticaluzdelsur", "Puedes ingresar", "Actividad realizada:\\n"):
    assert t not in clip, f"Lo copiado contiene {t!r}"
assert normalizar(clip) == normalizar(vista_previa(f)), "Lo copiado no es igual a la vista previa"
capturar_paso(app, "copia_igual_a_vista_previa", paso_excel=9)
'''

CUERPOS["CP-017"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
abrir_plantilla(app, f)
T01 = "QA-T01 prueba 4321"
f.locator("#plantilla-actividad").fill(T01); f.locator("#plantilla-hecho").fill(T01)
f.locator("#plantilla-fecha").fill("2026-02-20T11:45"); f.locator("#plantilla-actividad").click()
capturar_paso(app, "datos_cargados", paso_excel=3)
motivo0 = estado_motivo(f)
boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1500)
assert not plantilla_abierta(f), "Guardar no cerro la ventana"
assert estado_motivo(f) == motivo0, "El motivo cambio al guardar"
capturar_paso(app, "guardado_vuelve_a_la_atencion", paso_excel=4)
boton_plantilla(f).click(); app.wait_for_timeout(2000)
b = campos_b(f)
assert b["actividad"] == T01 and b["hecho"] == T01 and b["fecha"] == "2026-02-20T11:45", f"No se conservo lo guardado: {b}"
assert campos_a(f)["suministro"] == A01
dlg_botones = f.locator("#plantilla-vista-previa").locator("xpath=ancestor::*[.//button[normalize-space()='Guardar']][1]").locator("button").all_inner_texts()
print("  Botones de la ventana:", [x.strip() for x in dlg_botones if x.strip()])
assert not [x for x in dlg_botones if re.search(r"Enviar|Registrar", x, re.I)], "La ventana ofrece una accion de envio"
capturar_paso(app, "reapertura_con_lo_guardado", paso_excel=6)
T01b = "QA-T01 segundo texto 8765"
f.locator("#plantilla-actividad").fill(T01b)
boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1200)
boton_plantilla(f).click(); app.wait_for_timeout(2000)
assert campos_b(f)["actividad"] == T01b, "El guardado no reemplazo lo conservado"
capturar_paso(app, "guardado_reemplaza", paso_excel=10)
boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1200)
buscar_cliente(app, f, A03)
assert texto_sel(f, "#motivo-tipo") == "Seleccione el tipo de pedido" and boton_plantilla(f).is_disabled(), "Tras cambiar de cliente el motivo no se reinicio / Plantilla habilitada"
capturar_paso(app, "cambio_cliente_plantilla_deshabilitada", paso_excel=11)
abrir_plantilla(app, f)
b = campos_b(f)
assert not any(b[k] for k in ("actividad", "hecho", "personal", "empresa", "testigos", "monto")), f"A-03 muestra datos del cliente anterior: {b}"
capturar_paso(app, "a03_sin_datos_conservados", paso_excel=11)
boton_ventana(f, "Cancelar").click(); app.wait_for_timeout(1000)
buscar_cliente(app, f, A01)
abrir_plantilla(app, f)
assert campos_b(f)["actividad"] == "", "Al volver a A-01 se recupero lo conservado"
capturar_paso(app, "vuelta_a01_sin_conservado", paso_excel=12)
f.locator("#plantilla-hecho").fill("QA texto descartado 1111")
boton_ventana(f, "Cancelar").click(); app.wait_for_timeout(1200)
assert not plantilla_abierta(f), "Cancelar no cerro la ventana"
boton_plantilla(f).click(); app.wait_for_timeout(2000)
assert campos_b(f)["hecho"] == "", "Cancelar no descarto lo editado"
capturar_paso(app, "cancelar_descarta", paso_excel=14)
boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1000)
boton_plantilla(f).click(); app.wait_for_timeout(1500)
f.locator("#plantilla-actividad").fill(T01); boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1000)
app2, f2 = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=16)
app = app2
abrir_plantilla(app, f2)
assert campos_b(f2)["actividad"] == "", "La atencion nueva trae lo conservado de la anterior"
capturar_paso(app, "atencion_nueva_sin_conservado", paso_excel=16)
boton_ventana(f2, "Cancelar").click(); app.wait_for_timeout(1000)
boton_plantilla(f2).click(); app.wait_for_timeout(1500)
assert campos_b(f2)["actividad"] == "", "Tras Cancelar la atencion nueva muestra datos"
capturar_paso(app, "atencion_nueva_vacia", paso_excel=17)
'''

CUERPOS["CP-018"] = '''
ivr = abrir_ivr(page)
app, f = invocar(ivr, A01, V01, OP_CONSULTAS, paso_excel=2)
abrir_plantilla(app, f)
motivo0 = estado_motivo(f)
b = campos_b(f)
assert not any(b[k] for k in ("actividad", "monto", "hecho", "personal", "empresa", "testigos")) and b["fecha"], f"Seccion B no vacia: {b}"
assert not f.locator("#plantilla-evidencia-si").is_checked() and not f.locator("#plantilla-evidencia-no").is_checked()
capturar_paso(app, "seccion_b_vacia", paso_excel=3)
vp = vista_previa(f)
ocho = ["Actividad realizada:", "Monto solicitado:", "Fecha y hora:", "Hecho sucedido:", "Datos del personal involucrado:",
        "Datos de la empresa contratista:", "Datos de testigos adicionales:", "Evidencia presentada:"]
for etq in ocho:
    l = linea_vp(f, etq)
    assert l is not None, f"Falta la linea {etq!r}"
    if etq == "Fecha y hora:":
        assert re.fullmatch(r"Fecha y hora: \\d{2}/\\d{2}/\\d{4} \\d{2}:\\d{2}", l), f"Fecha: {l!r}"
    else:
        assert l == etq, f"{etq} deberia ir sin valor: {l!r}"
assert vp.strip().splitlines()[0].startswith("Código de atención de la llamada:")
capturar_paso(app, "vista_previa_ocho_puntos", paso_excel=4)
toast, clip = copiar(app, f)
assert toast, "No se pudo copiar sin completar campos"
assert not re.search(r"N/A|\\[|\\]|\\{(?!Nombre asesor)| - $", clip, re.M), "Lo copiado trae marcas/guiones/N/A/corchetes"
for etq in ocho:
    assert etq in clip, f"Falta en lo copiado: {etq}"
capturar_paso(app, "copia_sin_completar", paso_excel=6)
boton_ventana(f, "Guardar").click(); app.wait_for_timeout(1500)
assert not plantilla_abierta(f) and not textos_visibles(f, "obligatori|requerid|complete"), "Guardar sin datos mostro avisos o no cerro"
capturar_paso(app, "guardar_sin_completar", paso_excel=7)
assert estado_motivo(f) == motivo0, "El motivo no conservo sus datos"
capturar_paso(app, "motivo_conservado", paso_excel=9)
'''

for cp in MATRIZ:
    if cp not in CUERPOS:
        raise SystemExit(f"Falta el cuerpo de {cp}")
    add(cp, CUERPOS[cp])

if __name__ == "__main__":
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
