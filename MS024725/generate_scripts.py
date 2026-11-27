"""
generate_scripts.py de MS024725 - FUENTE DE VERDAD que genera los CPxxx.py.

Proyecto: Control de Protocolos de Calidad (DICLT/DICSET), app MPT.Protocolos. 38 casos, 10 RF + RFN-01.
Pantallas (validadas en vivo 24/11/2026): Tecnico > Proyectos Y Obras > Proyectos De Transmision >
Control De Protocolos / Registro De Protocolos. Helpers en _framework/modulos/control_protocolos.py.
Cuenta: DCABA_DW/Melquisedec_02 (DIGPRO/CONPRO/SUPEXTPRO/SUPOBRPRO, contratistas Arce y Tecsur).

Estado: Fase 1 (solo lectura) CP001, CP002, CP003, CP004, CP010, CP011, CP037, CP038 y Fase 2 (modales sin confirmar) CP005, CP006,
CP012, CP013, CP017, CP022, CP024, CP025, CP026, CP030, CP031, CP032, CP036 y Fase 3 (ESCRIBEN datos, documentos propios con marcador) CP007, CP008,
CP009, CP014, CP015, CP016, CP018, CP019, CP020, CP021, CP023, CP029, CP034, CP035. NO automatizados: CP027 (script SQL), CP028 (otros usuarios), CP033 (BD).
Fases 2 y 3 ver PLAN_EJECUCION.md. NINGUN cuerpo de este archivo hace Guardar/Aprobar/Observar/Anular.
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
import control_protocolos as modulo_protocolos  # noqa: E402

PROYECTO = "MS024725"  # debe coincidir con el nombre de esta carpeta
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


HELPERS_MODULOS = fuente_modulo(modulo_protocolos)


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

# Helpers comunes que se anteponen a cada cuerpo (son codigo del CPxxx.py generado; no dependen del proyecto).
_AUX = '''
import unicodedata
def _n(s):
    return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().upper().strip()
def _cols(frame):
    return [_n(c) for c in columnas_grilla(frame) if c.strip()]
def _idx_col(frame, parte):
    cols = [_n(c) for c in columnas_grilla(frame)]
    for i, c in enumerate(cols):
        if parte in c:
            return i
    raise AssertionError(f"No hay columna que contenga {parte!r}: {cols}")
def _valores(frame, parte):
    i = _idx_col(frame, parte)
    return [f[i].strip() for f in filas_grilla(frame) if len(f) > i]
'''

CUERPOS_REALES["CP001"] = _AUX + '''
# SOLO LEE. Filtros uno a uno sobre DICLT con valores tomados de la propia grilla (los datos reales varian).
app, frame = abrir_control_protocolos(page, paso_excel=1)
n_sin = leer_consulta(app, frame, espera_s=8)
print(f"  Leer sin Departamento -> resultado: {n_sin!r}")
capturar_paso(app, "leer_sin_departamento", paso_excel=3)
assert not n_sin, f"Sin Departamento la consulta no debe listar documentos (devolvio {n_sin})"
elegir_departamento(app, frame, "DICLT")
total = leer_consulta(app, frame)
print(f"  DICLT sin filtros: {total} documentos")
assert total and total > 0, "DICLT sin filtros no devolvio documentos"
capturar_paso(app, "dicl_sin_filtros", paso_excel=4)

def _probar(nombre, columna, aplicar, limpiar, esperado_fn=None):
    antes = [v for v in _valores(frame, columna) if v and v != "-"]
    assert antes, f"No hay valores en {columna} para probar el filtro {nombre}"
    valor = antes[0]
    aplicar(valor)
    n = leer_consulta(app, frame)
    vals = _valores(frame, columna)
    print(f"  Filtro {nombre}={valor!r}: {n} documentos, valores distintos en columna: {sorted(set(vals))[:4]}")
    capturar_paso(app, f"filtro_{nombre.lower()}", paso_excel=5)
    assert n and 0 < n <= total, f"Filtro {nombre}: total inesperado {n} (base {total})"
    assert all(v == valor for v in vals), f"Filtro {nombre}={valor!r} dejo filas que no cumplen: {sorted(set(vals))}"
    limpiar()
    leer_consulta(app, frame)  # restaurar la grilla base para el siguiente filtro
    return valor

_probar("SAP", "SAP", lambda v: frame.locator("#filterCodigoSap").fill(v), lambda: frame.locator("#filterCodigoSap").fill(""))
_probar("PC", "PC", lambda v: frame.locator("#filterPc").fill(v), lambda: frame.locator("#filterPc").fill(""))
try:
    _probar("HES", "HES", lambda v: frame.locator("#filterHes").fill(v), lambda: frame.locator("#filterHes").fill(""))
except AssertionError as e:
    if "No hay valores" not in str(e):
        raise
    print(f"  (aviso) HES: {e}")
act = _probar("Actividad", "ACTIVIDAD", lambda v: frame.locator("#filterActividad").select_option(label=v), lambda: frame.locator("#filterActividad").select_option(label="Todos"))
opciones_prot = [o for o in opciones_select(frame, "#filterProtocolo") if o[1]]
print(f"  Opciones de Protocolo: {opciones_prot}")
frame.locator("#filterProtocolo").select_option(opciones_prot[0][1])
n = leer_consulta(app, frame)
print(f"  Filtro Protocolo={opciones_prot[0][0]!r}: {n}")
capturar_paso(app, "filtro_protocolo", paso_excel=5)
assert n is not None and n <= total, f"Filtro Protocolo: total inesperado {n}"
assert len(set(_valores(frame, "NOMBRE DEL PROTOCOLO"))) <= 1, "Filtro Protocolo dejo mas de un protocolo en la grilla"
frame.locator("#filterProtocolo").select_option(label="Todos")
# Estado (dropdown multiseleccion sin <select>)
frame.locator("#filterEstado").click()
app.wait_for_timeout(600)
capturar_paso(app, "estado_desplegado", paso_excel=5)
opcion = frame.locator("[role=option], .dropdown-item, li, label").filter(has_text=re.compile(r"^\\s*Registrado\\s*$")).first
opcion.click()
app.wait_for_timeout(500)
frame.locator("body").click(position={"x": 5, "y": 5})
n = leer_consulta(app, frame)
estados = set(_valores(frame, "ESTADO"))
print(f"  Filtro Estado=Registrado: {n} documentos, estados en grilla: {estados}")
capturar_paso(app, "filtro_estado", paso_excel=5)
assert n and estados == {"Registrado"}, f"Filtro Estado=Registrado dejo estados {estados}"
'''

CUERPOS_REALES["CP002"] = _AUX + '''
# SOLO LEE. Columnas por departamento. TRAMO/PROGRESIVAS solo DICLT; ELEMENTO solo DICSET; sin N/Estatus/Nombre de la Partida.
app, frame = abrir_control_protocolos(page, paso_excel=1)
elegir_departamento(app, frame, "DICLT")
leer_consulta(app, frame)
cols_lt = _cols(frame)
print(f"  Columnas DICLT: {cols_lt}")
capturar_paso(app, "columnas_dicl", paso_excel=3)
elegir_departamento(app, frame, "DICSET")
leer_consulta(app, frame)
cols_set = _cols(frame)
print(f"  Columnas DICSET: {cols_set}")
capturar_paso(app, "columnas_dicset", paso_excel=4)
comunes = ["CODIGO DE DOCUMENTO", "PC", "CODIGO SAP", "CONTRATISTA", "ACTIVIDAD", "NOMBRE DEL PROTOCOLO", "ESTRUCTURA", "METRADO EJECUTADO", "UNIDAD", "FECHA REALIZADA", "ESTADO"]
for cols, nombre in ((cols_lt, "DICLT"), (cols_set, "DICSET")):
    faltan = [c for c in comunes if not any(c in x for x in cols)]
    assert not faltan, f"{nombre}: faltan columnas comunes {faltan}"
    assert any("COMENTARIOS" in x and "CONTRATISTA" in x for x in cols), f"{nombre}: falta COMENTARIOS DE/DEL CONTRATISTA"
    prohibidas = [x for x in cols if x in ("N", "ESTATUS") or "NOMBRE DE LA PARTIDA" in x]
    assert not prohibidas, f"{nombre}: aparecen columnas que no deben estar: {prohibidas}"
assert {"TRAMO", "PROGRESIVA INICIAL", "PROGRESIVA FINAL"} <= set(cols_lt), f"DICLT sin TRAMO/PROGRESIVAS: {cols_lt}"
assert "ELEMENTO" not in cols_lt, "DICLT no debe mostrar ELEMENTO"
assert "ELEMENTO" in cols_set, f"DICSET sin ELEMENTO: {cols_set}"
assert not ({"TRAMO", "PROGRESIVA INICIAL", "PROGRESIVA FINAL"} & set(cols_set)), "DICSET no debe mostrar TRAMO/PROGRESIVAS"
'''

CUERPOS_REALES["CP003"] = _AUX + '''
# SOLO LEE (no guarda). Catalogos de Actividad y Formato de Protocolo por departamento en Registro De Protocolos.
ESPERADO = {
    "DICLT": {"EXCAVACION Y MOVIMIENTO DE TIERRAS": "DICLT-FR-OC-007", "INSTALACION DE TUBERIAS HDPE": "DICLT-FR-OC-018", "VACIADO DE CONCRETO EN CAMARAS": "DICLT-FR-OC-019"},
    "DICSET": {"ENCOFRADO DE ESTRUCTURAS": "DICSET-FR-OC-008", "EXCAVACION EN SUBESTACION": "DICSET-FR-OC-009", "VACIADO DE CONCRETO EN SUBESTACION": "DICSET-FR-OC-010"},
}
app, frame = abrir_registro_protocolos(page, paso_excel=1)
for dep, paso in (("DICLT", 3), ("DICSET", 5)):
    elegir_departamento(app, frame, dep, selector="#reg_departamento")
    acts = [o for o in opciones_select(frame, "#ig_4") if o[1]]
    print(f"  {dep} actividades: {[a[0] for a in acts]}")
    assert {_n(a[0]) for a in acts} == set(ESPERADO[dep]), f"{dep}: actividades inesperadas {[a[0] for a in acts]}"
    capturar_paso(app, f"actividades_{dep.lower()}", paso_excel=paso)
    for texto, valor in acts:
        frame.locator("#ig_4").select_option(valor)
        app.wait_for_timeout(1000)
        protos = [o for o in opciones_select(frame, "#reg_protocolo") if o[1]]
        print(f"    {texto} -> {[p[0] for p in protos]}")
        assert [p[1] for p in protos] == [ESPERADO[dep][_n(texto)]], f"{dep}/{texto}: protocolos inesperados {protos}"
        assert all(p[1].startswith(dep + "-") for p in protos), f"{dep}: aparece un formato de otro departamento {protos}"
    capturar_paso(app, f"protocolos_{dep.lower()}", paso_excel=paso + 1 if dep == "DICLT" else 5)
'''

CUERPOS_REALES["CP004"] = _AUX + '''
# SOLO LEE. Biblioteca: 3 formatos por departamento en el filtro Protocolo de Control De Protocolos.
ESPERADO = {"DICLT": ["DICLT-FR-OC-007", "DICLT-FR-OC-018", "DICLT-FR-OC-019"], "DICSET": ["DICSET-FR-OC-008", "DICSET-FR-OC-009", "DICSET-FR-OC-010"]}
app, frame = abrir_control_protocolos(page, paso_excel=1)
for dep, paso in (("DICLT", 2), ("DICSET", 5)):
    elegir_departamento(app, frame, dep)
    opciones = [o for o in opciones_select(frame, "#filterProtocolo") if o[1]]
    textos = " | ".join(o[0] + " [" + o[1] + "]" for o in opciones)
    print(f"  {dep}: {textos}")
    for codigo in ESPERADO[dep]:
        assert codigo in textos, f"{dep}: falta el formato {codigo} en {textos}"
    assert len(opciones) == 3, f"{dep}: se esperaban 3 formatos y hay {len(opciones)}: {textos}"
    frame.locator("#filterProtocolo").focus()
    capturar_paso(app, f"protocolos_{dep.lower()}", paso_excel=paso + 1)
'''

CUERPOS_REALES["CP010"] = _AUX + '''
# SOLO LEE (no guarda). El selector de Protocolo depende de la Actividad.
app, frame = abrir_registro_protocolos(page, paso_excel=1)
elegir_departamento(app, frame, "DICLT", selector="#reg_departamento")
assert frame.locator("#reg_protocolo").is_disabled(), "Con Departamento y sin Actividad el Formato de Protocolo deberia estar deshabilitado"
capturar_paso(app, "protocolo_deshabilitado_sin_actividad", paso_excel=3)
acts = {_n(o[0]): o[1] for o in opciones_select(frame, "#ig_4") if o[1]}
frame.locator("#ig_4").select_option(acts["INSTALACION DE TUBERIAS HDPE"])
app.wait_for_timeout(1500)
assert not frame.locator("#reg_protocolo").is_disabled(), "Tras elegir Actividad el Formato de Protocolo deberia habilitarse"
protos = [o for o in opciones_select(frame, "#reg_protocolo") if o[1]]
print(f"  Formatos de la actividad: {protos}")
assert [p[1] for p in protos] == ["DICLT-FR-OC-018"], f"Formatos inesperados: {protos}"
capturar_paso(app, "formato_habilitado_tras_actividad", paso_excel=5)
largo_antes = len(frame.locator("body").inner_text())
frame.locator("#reg_protocolo").select_option("DICLT-FR-OC-018")
app.wait_for_timeout(2000)
largo_despues = len(frame.locator("body").inner_text())
print(f"  Texto de pantalla antes/despues de elegir el formato: {largo_antes} -> {largo_despues}")
capturar_paso(app, "seccion_dinamica_del_protocolo", paso_excel=6)
assert largo_despues > largo_antes, "No aparecio ninguna seccion dinamica al elegir el formato"
'''

CUERPOS_REALES["CP011"] = _AUX + '''
# SOLO LEE (no guarda). Campos de Informacion General segun el departamento.
def _labels(frame):
    return [_n(t) for t in frame.locator("label:visible").all_inner_texts() if t.strip()]
app, frame = abrir_registro_protocolos(page, paso_excel=1)
elegir_departamento(app, frame, "DICLT", selector="#reg_departamento")
lt = _labels(frame)
print(f"  Campos DICLT: {lt}")
capturar_paso(app, "informacion_general_dicl", paso_excel=3)
elegir_departamento(app, frame, "DICSET", selector="#reg_departamento")
st = _labels(frame)
print(f"  Campos DICSET: {st}")
capturar_paso(app, "informacion_general_dicset", paso_excel=4)
for campo in ("TRAMO", "PROGRESIVA INICIAL", "PROGRESIVA FINAL"):
    assert campo in lt, f"DICLT sin {campo}: {lt}"
    assert campo not in st, f"DICSET no debe mostrar {campo}: {st}"
assert "ELEMENTO" in st, f"DICSET sin ELEMENTO: {st}"
assert "ELEMENTO" not in lt, f"DICLT no debe mostrar ELEMENTO: {lt}"
'''

CUERPOS_REALES["CP037"] = _AUX + '''
# SOLO DESCARGA (no escribe). Exporta el Excel de DICLT y DICSET y lo compara con la grilla en pantalla.
import xml.etree.ElementTree as ET
def _leer_xlsx(ruta):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(ruta) as z:
        ss = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
                ss.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
        hoja = sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet"))[0]
        filas = []
        for r in ET.fromstring(z.read(hoja)).iter("{%s}row" % ns["m"]):
            fila = []
            for c in r.findall("m:c", ns):
                v = c.find("m:v", ns)
                t = c.get("t")
                if t == "s" and v is not None:
                    fila.append(ss[int(v.text)])
                elif t == "inlineStr":
                    fila.append("".join(x.text or "" for x in c.iter("{%s}t" % ns["m"])))
                else:
                    fila.append(v.text if v is not None else "")
            filas.append(fila)
        return filas
app, frame = abrir_control_protocolos(page, paso_excel=1)
for dep, p_dep in (("DICLT", 2), ("DICSET", 5)):
    elegir_departamento(app, frame, dep)
    total = leer_consulta(app, frame)
    cols_pantalla = _cols(frame)
    capturar_paso(app, f"grilla_{dep.lower()}", paso_excel=p_dep)
    with app.expect_download(timeout=60000) as d:
        frame.get_by_role("button", name="Exportar Excel").click()
    destino = EVIDENCIA / f"export_{dep}.xlsx"
    d.value.save_as(str(destino))
    print(f"  {dep}: descargado {d.value.suggested_filename!r}")
    capturar_paso(app, f"exportar_{dep.lower()}", paso_excel=p_dep + 1)
    filas = _leer_xlsx(destino)
    assert filas, f"{dep}: el Excel exportado esta vacio"
    encab = [_n(x) for x in filas[0] if x.strip()]
    print(f"  {dep} pantalla: {cols_pantalla}")
    print(f"  {dep} excel   : {encab}")
    print(f"  {dep}: filas de datos en Excel {len(filas) - 1} vs grilla {total}")
    # HIPERVINCULO queda fuera del Excel POR DISENO (confirmado por el desarrollador 26/11/2026): los documentos estan en Laserfiche y solo se ven
    # desde la plataforma web con sus controles de seguridad; un enlace externo en el Excel no daria acceso ni cumpliria funcion operativa.
    SIN_EXCEL_POR_DISENO = {"HIPERVINCULO"}
    print(f"  {dep}: HIPERVINCULO en pantalla={'HIPERVINCULO' in cols_pantalla} | en Excel={'HIPERVINCULO' in encab} (excluida por diseno)")
    faltan = [c for c in cols_pantalla if c not in encab and c not in SIN_EXCEL_POR_DISENO]
    assert not faltan, f"{dep}: columnas de pantalla ausentes en el Excel: {faltan}"
    assert len(filas) - 1 == total, f"{dep}: el Excel trae {len(filas) - 1} filas y la grilla {total}"
'''

CUERPOS_REALES["CP038"] = _AUX + '''
# SOLO LEE. Responsivo: el iframe del portal viene con ancho fijo (1500px); se libera para que la app responda al viewport.
TAMANOS = (("escritorio", 1600, 900), ("tablet", 820, 1180), ("movil", 390, 844))
def _ajustar(app, ancho, alto):
    app.set_viewport_size({"width": ancho, "height": alto})
    app.evaluate("""() => { const f = document.querySelector('#aplicacion'); if (f) { f.removeAttribute('width'); f.removeAttribute('height'); f.style.width = '100%'; f.style.height = '100vh'; } }""")
    app.wait_for_timeout(1500)
def _revisar(app, frame, pantalla, etiqueta, boton, paso):
    desborde = frame.locator("body").evaluate("b => document.documentElement.scrollWidth - window.innerWidth")
    visible = frame.get_by_role("button", name=boton).first
    visible.scroll_into_view_if_needed()
    print(f"  {pantalla}/{etiqueta}: desborde horizontal {desborde}px, boton {boton!r} visible={visible.is_visible()}")
    capturar_paso(app, f"{pantalla}_{etiqueta}", paso_excel=paso)
    assert visible.is_visible() and visible.is_enabled(), f"{pantalla}/{etiqueta}: el boton {boton} no es operable"
    return desborde
resultados = {}
app_reg, frame_reg = abrir_registro_protocolos(page, paso_excel=1)
for etiqueta, w, h in TAMANOS:
    _ajustar(app_reg, w, h)
    resultados[("registro", etiqueta)] = _revisar(app_reg, frame_reg, "registro", etiqueta, "Guardar en Servidor", 3)
    frame_reg.locator("#reg_departamento").select_option("DICLT")
    app_reg.wait_for_timeout(800)
    assert frame_reg.locator("#reg_departamento").is_visible(), f"registro/{etiqueta}: el formulario no es operable"
app_reg.close()
app, frame = abrir_control_protocolos(page, paso_excel=1)
for etiqueta, w, h in TAMANOS:
    _ajustar(app, w, h)
    resultados[("control", etiqueta)] = _revisar(app, frame, "control", etiqueta, "Leer", 3)
    frame.locator("#filterDepartamento").select_option("DICLT")
    n = leer_consulta(app, frame)
    assert n and n > 0, f"control/{etiqueta}: Leer no devolvio documentos"
    capturar_paso(app, f"control_{etiqueta}_con_resultados", paso_excel=3)
print(f"  Desborde horizontal de la pagina por pantalla/tamano: {resultados}")
'''

# ============================ FASE 2: lectura/validacion SIN confirmar acciones ============================
# Ningun cuerpo de esta fase pulsa Guardar con datos completos, Confirmar y Aprobar, Confirmar Observacion ni Anular.
_AUX2 = _AUX + '''
def _seguir_posts(app):
    posts = []
    app.on("request", lambda rq: posts.append(f"{rq.method} {rq.url[-70:]}") if rq.method in ("POST", "PUT", "PATCH", "DELETE") else None)
    return posts
def _abrir_control_dicl(page):
    app, frame = abrir_control_protocolos(page, paso_excel=1)
    elegir_departamento(app, frame, "DICLT")
    leer_consulta(app, frame)
    return app, frame, filas_por_estado(frame)
'''

CUERPOS_REALES["CP005"] = _AUX2 + '''
# NO guarda: SAP existente se valida al salir del campo (sin POST). Cuenta con DCABA_DW; SAP 2000011587 de la matriz.
app, frame = abrir_registro_protocolos(page, paso_excel=1)
posts = _seguir_posts(app)
elegir_departamento(app, frame, "DICLT", selector="#reg_departamento")
frame.locator("#reg_proyecto").select_option(index=1)
capturar_paso(app, "departamento_y_proyecto", paso_excel=3)
frame.locator("#ig_3").fill("2000011587")
frame.locator("#ig_3").press("Tab")
app.wait_for_timeout(4000)
capturar_paso(app, "sap_existente_ingresado", paso_excel=4)
texto = _n(frame.locator("body").inner_text())
assert "CODIGO SAP NO VALIDO" not in texto, "El SAP 2000011587 deberia aceptarse pero la pantalla lo marca no valido"
otros = {i: frame.locator(f"#{i}").input_value() for i in ("ig_1", "ig_2", "ig_5", "ig_6", "ig_7", "ig_8", "ig_9", "ig_10", "ig_11")}
print(f"  Otros campos tras validar SAP: {otros}")
assert not any(otros.values()), f"El SAP no debe pre-completar otros campos: {otros}"
assert frame.locator("#ig_3").input_value() == "2000011587"
assert not posts, f"Se envio una escritura al validar el SAP: {posts}"
capturar_paso(app, "sin_otros_campos_completados", paso_excel=6)
'''

CUERPOS_REALES["CP006"] = _AUX2 + '''
# NO guarda: SAP 999999 inexistente -> mensaje; Guardar queda bloqueado (campos requeridos) y no hay POST.
app, frame = abrir_registro_protocolos(page, paso_excel=1)
posts = _seguir_posts(app)
elegir_departamento(app, frame, "DICLT", selector="#reg_departamento")
frame.locator("#reg_proyecto").select_option(index=1)
capturar_paso(app, "departamento_y_proyecto", paso_excel=3)
frame.locator("#ig_3").fill("999999")
frame.locator("#ig_3").press("Tab")
app.wait_for_timeout(4000)
capturar_paso(app, "sap_inexistente_mensaje", paso_excel=4)
assert "CODIGO SAP NO VALIDO" in _n(frame.locator("body").inner_text()), "No aparecio el mensaje 'Codigo SAP no valido.' para 999999"
frame.get_by_role("button", name="Guardar en Servidor").click()
app.wait_for_timeout(2500)
alerta = texto_alerta(frame)
print(f"  Alerta al intentar guardar: {alerta!r}")
capturar_paso(app, "guardar_bloqueado", paso_excel=5)
assert alerta, "Guardar con SAP inexistente no mostro ninguna alerta"
assert not posts, f"Se envio una escritura con SAP inexistente: {posts}"
cerrar_alerta(app, frame)
assert "CODIGO SAP NO VALIDO" in _n(frame.locator("body").inner_text()), "El mensaje de SAP no valido desaparecio"
'''

CUERPOS_REALES["CP013"] = _AUX2 + '''
# NO guarda: formulario sin Actividad (ni Contratista ni Fecha) -> Guardar bloqueado con la lista de campos pendientes.
app, frame = abrir_registro_protocolos(page, paso_excel=1)
posts = _seguir_posts(app)
elegir_departamento(app, frame, "DICLT", selector="#reg_departamento")
frame.locator("#reg_proyecto").select_option(index=1)
capturar_paso(app, "formulario_sin_actividad", paso_excel=3)
frame.get_by_role("button", name="Guardar en Servidor").click()
app.wait_for_timeout(2500)
alerta = texto_alerta(frame)
print(f"  Alerta: {alerta!r}")
capturar_paso(app, "mensaje_campos_requeridos", paso_excel=5)
assert "ACTIVIDAD" in _n(alerta) and "OBLIGATORIOS" in _n(alerta), f"La alerta no lista Actividad como campo pendiente: {alerta!r}"
assert not posts, f"Se envio una escritura con campos obligatorios incompletos: {posts}"
cerrar_alerta(app, frame)
'''

CUERPOS_REALES["CP012"] = _AUX2 + '''
# NO guarda. (1) Registro: se documenta el campo Contratista. (2) Control: un documento Registrado EXISTENTE abre con
# Departamento/Proyecto/Tipo/Actividad/Contratista deshabilitados. Limite: DCABA_DW tiene 2 contratistas, asi que en Registro
# el combo Contratista queda habilitado (la matriz asume un usuario de un solo contratista).
app_reg, frame_reg = abrir_registro_protocolos(page, paso_excel=1)
contratistas = [o for o in opciones_select(frame_reg, "#reg_contratista") if o[1]]
print(f"  Contratistas en Registro: {contratistas} | combo deshabilitado={frame_reg.locator('#reg_contratista').is_disabled()}")
capturar_paso(app_reg, "campo_contratista_en_registro", paso_excel=2)
app_reg.close()
app, frame, estados = _abrir_control_dicl(page)
fila = estados["Registrado"][0]
modal = abrir_detalle(app, frame, fila)
capturar_paso(app, "detalle_documento_registrado", paso_excel=4)
for campo in ("detalle_departamento", "detalle_proyecto", "detalle_tipo", "detalle_contratista", "detalle_actividad"):
    deshabilitado = modal.locator(f"#{campo}").is_disabled()
    print(f"  #{campo}: deshabilitado={deshabilitado}")
    assert deshabilitado, f"El campo {campo} deberia estar deshabilitado en un documento ya creado"
capturar_paso(app, "campos_basicos_deshabilitados", paso_excel=5)
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP017"] = _AUX2 + '''
# NO guarda. Documentos aprobados abren en solo lectura y sin boton Guardar. Aprobado por Contratista no existe como estado en
# los datos reales (estados: Registrado, Aprobado Por Monitor De Calidad, Aprobado Por Supervisor, Anulado): se verifica el
# Monitor de Calidad y, en lugar del nivel Contratista, el Aprobado Por Supervisor.
app, frame, estados = _abrir_control_dicl(page)
for estado, paso in (("Aprobado Por Monitor De Calidad", 2), ("Aprobado Por Supervisor", 4)):
    fila = estados[estado][0]
    codigo = codigo_de_fila(frame, fila)
    modal = abrir_detalle(app, frame, fila)
    texto = modal.inner_text()
    print(f"  {estado}: {codigo} | solo lectura={'Solo lectura' in texto}")
    capturar_paso(app, f"documento_{estado.lower().replace(' ', '_')}", paso_excel=paso)
    assert "Solo lectura" in texto, f"{estado}: el documento no figura en solo lectura"
    editables = [i for i in ("ig_1", "ig_2", "ig_5", "ig_6", "ig_7", "ig_8", "ig_9", "ig_10", "ig_11") if modal.locator(f"#{i}").count() and not modal.locator(f"#{i}").is_disabled()]
    assert not editables, f"{estado}: campos editables {editables}"
    assert modal.get_by_role("button", name="Guardar").count() == 0, f"{estado}: aparece el boton Guardar"
    capturar_paso(app, f"sin_edicion_ni_guardar_{estado.lower().replace(' ', '_')}", paso_excel=paso + 1)
    cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP030"] = _AUX2 + '''
# NO confirma: abre el modal de aprobacion de un Registrado, revisa las 2 pestanas y Cancela.
app, frame, estados = _abrir_control_dicl(page)
fila = estados["Registrado"][0]
codigo = codigo_de_fila(frame, fila)
marcar_fila(frame, fila)
capturar_paso(app, "documento_seleccionado", paso_excel=2)
modal = abrir_modal_accion(app, frame, "Aprobar")
texto = modal.inner_text()
print(f"  Modal Aprobar para {codigo}")
capturar_paso(app, "pestana_codigo_del_documento", paso_excel=4)
assert "RESUMEN DE APROBACION" in _n(texto) and "PREVISUALIZACION DOCUMENTO" in _n(texto), f"El modal no tiene las 2 pestanas esperadas: {texto[:200]!r}"
assert codigo in texto, f"La pestana de resumen no muestra el codigo {codigo}"
modal.get_by_text(re.compile("Previsualizaci")).first.click()
app.wait_for_timeout(3500)
capturar_paso(app, "pestana_pdf_previsualizacion", paso_excel=5)
texto_pdf = modal.inner_text()
assert modal.locator("iframe, embed, object").count() >= 1, "No hay visor de PDF en la pestana de previsualizacion"
assert codigo in texto_pdf and "REGISTRADO" in texto_pdf.upper(), f"La previsualizacion no corresponde al documento: {texto_pdf[:200]!r}"
cancelar_modal(app, frame)
assert frame.locator(".modal.show").count() == 0, "El modal no se cerro con Cancelar"
'''

CUERPOS_REALES["CP032"] = _AUX2 + '''
# NO confirma: abre la pantalla de Observacion de un Aprobado por Monitor, revisa pestanas codigo/PDF y Cancela.
app, frame, estados = _abrir_control_dicl(page)
fila = estados["Aprobado Por Monitor De Calidad"][0]
codigo = codigo_de_fila(frame, fila)
marcar_fila(frame, fila)
capturar_paso(app, "documento_seleccionado", paso_excel=2)
modal = abrir_modal_accion(app, frame, "Observar")
texto = modal.inner_text()
capturar_paso(app, "pestana_codigo", paso_excel=3)
assert "OBSERVACION Y RESUMEN" in _n(texto) and "PREVISUALIZACION DOCUMENTO" in _n(texto), f"Pestanas inesperadas: {texto[:200]!r}"
assert codigo in texto, f"La pantalla de Observacion no muestra el codigo {codigo}"
modal.get_by_text(re.compile("Previsualizaci")).first.click()
app.wait_for_timeout(3500)
capturar_paso(app, "pestana_pdf_resumen", paso_excel=3)
assert modal.locator("iframe, embed, object").count() >= 1, "No hay visor de PDF en la pantalla de Observacion"
assert codigo in modal.inner_text(), "La previsualizacion no muestra el codigo unico del documento"
cancelar_modal(app, frame)
'''

CUERPOS_REALES["CP031"] = _AUX2 + '''
# SOLO DESCARGA el PDF final de un Aprobado por Supervisor y revisa su contenido (sello, fecha y nombre por nivel).
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
app, frame, estados = _abrir_control_dicl(page)
fila = estados["Aprobado Por Supervisor"][0]
codigo = codigo_de_fila(frame, fila)
capturar_paso(app, "documento_aprobado_por_supervisor", paso_excel=2)
with app.expect_download(timeout=60000) as descarga:
    frame.locator("tbody tr").nth(fila).get_by_role("button", name="Descargar PDF").click()
destino = EVIDENCIA / f"{codigo}.pdf"
descarga.value.save_as(str(destino))
print(f"  PDF final descargado: {descarga.value.suggested_filename}")
capturar_paso(app, "pdf_final_descargado", paso_excel=2)
assert destino.read_bytes()[:5] == b"%PDF-", "El archivo descargado no es un PDF"
if PdfReader is None:
    print("  (aviso) pypdf no esta instalado: solo se valido que el archivo es un PDF")
else:
    texto_pdf = " ".join(" ".join((pg.extract_text() or "").split()) for pg in PdfReader(str(destino)).pages)
    sellos = len(re.findall(r"APROBADO EN SISTEMA", texto_pdf))
    nombres = re.findall(r"APROBADO EN SISTEMA\\s+(\\S+)", texto_pdf)
    bloque = texto_pdf[texto_pdf.upper().rfind("COMENTARIOS Y OBSERVACIONES"):]
    fechas = re.findall(r"\\d{2}/\\d{2}/\\d{4}", bloque)
    print(f"  Sellos 'APROBADO EN SISTEMA': {sellos} | nombres: {nombres} | fechas en el bloque de aprobaciones: {fechas}")
    print(f"  Bloque de aprobaciones del PDF: {bloque[:400]!r}")
    assert sellos >= 3, f"El PDF final no muestra el sello de aprobacion de los 3 niveles ({sellos})"
    assert len(nombres) >= 3 and all(nombres), f"El PDF final no muestra el nombre de quien aprobo en cada nivel: {nombres}"
    assert len(fechas) >= 3, f"El PDF final no muestra la fecha de aprobacion en cada nivel (fechas halladas en el bloque de aprobaciones: {fechas})"
'''

CUERPOS_REALES["CP024"] = _AUX2 + '''
# SOLO DESCARGA. Sin filas marcadas el ZIP esta deshabilitado; con 2 Aprobado Por Supervisor marcados trae solo sus PDF.
app, frame, estados = _abrir_control_dicl(page)
assert not estado_botones_accion(frame)["Descargar ZIP"], "Descargar ZIP deberia estar deshabilitado sin registros marcados"
capturar_paso(app, "zip_deshabilitado_sin_marcar", paso_excel=3)
filas = estados["Aprobado Por Supervisor"][:2]
codigos = [codigo_de_fila(frame, f) for f in filas]
for f in filas:
    marcar_fila(frame, f)
assert estado_botones_accion(frame)["Descargar ZIP"], "Descargar ZIP no se habilito al marcar registros"
capturar_paso(app, "registros_marcados", paso_excel=4)
destino = EVIDENCIA / "zip_aprobados.zip"
nombre = descargar_zip(app, frame, destino)
print(f"  ZIP: {nombre}")
capturar_paso(app, "zip_descargado", paso_excel=5)
assert nombre, "No se descargo el ZIP"
contenido = zipfile.ZipFile(destino).namelist()
print(f"  Contenido del ZIP: {contenido}")
assert sorted(contenido) == sorted(c + ".pdf" for c in codigos), f"El ZIP no contiene exactamente los PDF de los registros marcados: {contenido} vs {codigos}"
cerrar_alerta(app, frame)
'''

CUERPOS_REALES["CP025"] = _AUX2 + '''
# SOLO DESCARGA. Estados mixtos marcados (Registrado + Aprobado por Monitor + 2 Aprobado por Supervisor): el ZIP solo trae los
# PDF de los Aprobado por Supervisor. (Aprobado por Contratista no existe como estado en los datos reales.)
app, frame, estados = _abrir_control_dicl(page)
sup = estados["Aprobado Por Supervisor"][:2]
otros = [estados["Registrado"][0], estados["Aprobado Por Monitor De Calidad"][0]]
for f in otros + sup:
    marcar_fila(frame, f)
capturar_paso(app, "documentos_de_distintos_estados_marcados", paso_excel=3)
destino = EVIDENCIA / "zip_mixto.zip"
nombre = descargar_zip(app, frame, destino)
alerta = texto_alerta(frame)
print(f"  ZIP: {nombre} | alerta: {alerta[:300]!r}")
capturar_paso(app, "zip_con_documentos_omitidos", paso_excel=4)
assert nombre, "No se descargo el ZIP"
contenido = zipfile.ZipFile(destino).namelist()
print(f"  Contenido del ZIP: {contenido}")
assert sorted(contenido) == sorted(codigo_de_fila(frame, f) + ".pdf" for f in sup), f"El ZIP incluye documentos que no estan aprobados por Supervisor: {contenido}"
cerrar_alerta(app, frame)
'''

CUERPOS_REALES["CP026"] = _AUX2 + '''
# SOLO INTENTA DESCARGAR: con solo documentos Registrado marcados no se genera ZIP y se informa al usuario.
app, frame, estados = _abrir_control_dicl(page)
for f in estados["Registrado"][:2]:
    marcar_fila(frame, f)
capturar_paso(app, "documentos_registrados_marcados", paso_excel=3)
nombre = descargar_zip(app, frame, EVIDENCIA / "zip_no_esperado.zip", timeout_ms=15000)
alerta = texto_alerta(frame)
print(f"  Descarga: {nombre!r} | mensaje: {alerta!r}")
capturar_paso(app, "mensaje_zip_no_generado", paso_excel=5)
assert nombre is None, f"Se descargo un ZIP aunque ningun documento esta aprobado por Supervisor: {nombre}"
assert "NO SE PUDO DESCARGAR EL ZIP" in _n(alerta), f"No se informo al usuario: {alerta!r}"
cerrar_alerta(app, frame)
'''

CUERPOS_REALES["CP036"] = _AUX2 + '''
# NO anula: sobre un Aprobado Por Supervisor se verifica que Anular esta deshabilitado (grilla) y no existe en el detalle.
app, frame, estados = _abrir_control_dicl(page)
fila = estados["Aprobado Por Supervisor"][0]
codigo = codigo_de_fila(frame, fila)
marcar_fila(frame, fila)
botones = estado_botones_accion(frame)
titulo = frame.get_by_role("button", name="Anular", exact=True).get_attribute("title")
print(f"  {codigo}: botones habilitados={botones} | title de Anular: {titulo!r}")
capturar_paso(app, "anular_deshabilitado_en_grilla", paso_excel=3)
assert not botones["Anular"], f"Anular esta habilitado sobre un documento Aprobado por Supervisor ({botones})"
desmarcar_fila(frame, fila)
modal = abrir_detalle(app, frame, fila)
capturar_paso(app, "detalle_sin_opcion_anular", paso_excel=2)
assert modal.get_by_role("button", name="Anular").count() == 0, "El detalle del documento aprobado ofrece la opcion Anular"
cerrar_detalle(app, frame)
leer_consulta(app, frame)
estado_actual = filas_grilla(frame)[fila]
assert "Aprobado Por Supervisor" in estado_actual, f"El documento cambio de estado: {estado_actual}"
capturar_paso(app, "documento_conserva_su_estado", paso_excel=4)
'''


# ============================ FASE 3: ESCRIBEN datos reales (autorizada por el usuario el 24/11/2026) ============================
# Cada caso crea SUS PROPIOS documentos (marcador 'AUTO-QA MS024725 <CP> <timestamp>' en Comentarios del contratista) y solo opera
# sobre ellos; nunca toca documentos preexistentes. CP029/CP034 buscan los documentos de CP019/CP023 por ese marcador (correr en orden).
# Aprobar nivel 3 deja un PDF inmutable en Laserfiche (CP008 y CP019). Desviacion declarada respecto de la matriz: cada caso usa un documento
# propio recien creado en vez de los codigos citados (que no existen o son de terceros). CP027/CP028/CP033 no se automatizan (ver pendientes).
_AUX3 = _AUX + '''
SAP_VALIDO_A = "2000011589"
SAP_VALIDO_B = "2000011591"
def _v(fila, parte):
    for k, v in fila.items():
        if parte in _n(k):
            return v
    raise AssertionError(f"No hay columna con {parte!r} en {list(fila)}")
def _crear(caso, paso=3, **kw):
    ar, fr_ = abrir_registro_protocolos(page, paso_excel=1)
    cod, marca = crear_documento(ar, fr_, caso, capturar=lambda n: capturar_paso(ar, f"{caso.lower()}_{n}", paso_excel=paso), **kw)
    print(f"  Documento creado: {cod} | marca: {marca!r}")
    ar.close()
    return cod, marca
def _estado(frame, cod, esperado):
    est = estado_de_codigo(frame, cod)
    print(f"  Estado de {cod}: {est}")
    assert est == esperado, f"{cod}: se esperaba {esperado!r} y esta {est!r}"
def _flujo_hasta_contratista(app, frame, cod, paso, omitir=True):
    v1 = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"nivel1_{n}", paso_excel=paso))
    _estado(frame, cod, "Aprobado Por Monitor De Calidad")
    v2 = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"nivel2_{n}", paso_excel=paso), omitir_sap=omitir)
    _estado(frame, cod, "Aprobado Por Contratista")
    return v1, v2
def _historial(app, frame, cod):
    """(modal, texto_del_historial, texto_de_informacion): el texto de Informacion se toma ANTES de cambiar de pestana
    (la nota 'Edicion habilitada'/'Solo lectura' solo esta en la pestana Informacion)."""
    modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
    info = modal.inner_text()
    texto = historial_de_detalle(app, modal)
    return modal, texto, info
'''

CUERPOS_REALES["CP007"] = _AUX3 + '''
# ESCRIBE: crea un documento Registrado SIN Codigo SAP.
cod, marca = _crear("CP007", paso=4)
app, frame = abrir_control_dicl(page, paso_excel=5)
f = fila_completa(frame, cod)
print(f"  Fila: {f}")
capturar_paso(app, "documento_registrado_sin_sap", paso_excel=5)
assert f["ESTADO"] == "Registrado", f"Estado inesperado: {f['ESTADO']}"
assert _v(f, "SAP") in ("", "-"), f"El documento deberia quedar sin Codigo SAP: {_v(f, 'SAP')!r}"
'''

CUERPOS_REALES["CP009"] = _AUX3 + '''
# ESCRIBE: crea un documento Registrado (DICLT / Canete / Arce / Excavacion / DICLT-FR-OC-007).
cod, marca = _crear("CP009", paso=6)
assert re.match(r"^CAC.25-DICLT-FR-OC-007-N\\d{3}_\\d{2}\\.\\d{2}\\.\\d{2}_20550259321$", cod), f"El codigo unico no tiene el formato esperado: {cod!r}"
app, frame = abrir_control_dicl(page, paso_excel=7)
_estado(frame, cod, "Registrado")
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
capturar_paso(app, "detalle_documento_registrado", paso_excel=7)
assert "Edición habilitada" in modal.inner_text(), "El documento Registrado no esta editable para el Monitor de Calidad"
assert modal.locator("#ig_1").is_enabled(), "El campo PC deberia estar habilitado en un Registrado"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP014"] = _AUX3 + '''
# ESCRIBE: 2 documentos propios (uno con Comentarios del Contratista y una imagen de evidencia; otro sin ambos).
import zlib
def _png(ruta):
    def trozo(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    crudo = b"".join(b"\\x00" + b"\\x20\\x80\\xc0" * 16 for _ in range(16))
    ruta.write_bytes(b"\\x89PNG\\r\\n\\x1a\\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(crudo)) + trozo(b"IEND", b""))
imagen = EVIDENCIA / "evidencia_cp014.png"
_png(imagen)
cod_a, marca_a = _crear("CP014", paso=3, evidencia=imagen)
cod_b, _ = _crear("CP014B", paso=3, comentario="")
app, frame = abrir_control_dicl(page, paso_excel=5)
fa, fb = fila_completa(frame, cod_a), fila_completa(frame, cod_b)
com_a, com_b = _v(fa, "COMENTARIOS DE CONTRATISTA"), _v(fb, "COMENTARIOS DE CONTRATISTA")
print(f"  Comentarios A={com_a!r} | B={com_b!r}")
capturar_paso(app, "columna_comentarios_de_contratista", paso_excel=5)
assert com_a == marca_a, f"El documento con comentarios no conserva su comentario: {com_a!r}"
assert com_b in ("", "-"), f"El documento sin comentarios deberia quedar vacio: {com_b!r}"
textos = {}
for nombre, cod in (("A", cod_a), ("B", cod_b)):
    modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
    modal.get_by_text("Evidencia Multimedia").first.click()
    app.wait_for_timeout(1800)
    textos[nombre] = " ".join(modal.inner_text().split())
    capturar_paso(app, f"evidencia_documento_{nombre.lower()}", paso_excel=4)
    cerrar_detalle(app, frame)
print(f"  Evidencia A: {textos['A'][:260]!r}")
print(f"  Evidencia B: {textos['B'][:260]!r}")
assert "No hay evidencias" not in textos["A"], "El documento A no conserva la evidencia cargada"
assert "No hay evidencias" in textos["B"], "El documento B deberia guardarse sin evidencia"
'''

CUERPOS_REALES["CP015"] = _AUX3 + '''
# ESCRIBE: crea un documento propio y modifica campos de Informacion General y del protocolo, y guarda.
cod, marca = _crear("CP015", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
assert "Edición habilitada" in modal.inner_text(), "El documento Registrado no esta editable"
modal.locator("#ig_1").fill("PC-QA-CP015")
modal.locator("#ig_8").fill("Estructura CP015 editada")
modal.locator("input[name=campo_3]").fill("PLANO-CP015")
capturar_paso(app, "campos_modificados", paso_excel=3)
alertas = guardar_detalle(app, frame, modal, capturar=lambda n: capturar_paso(app, n, paso_excel=4))
print(f"  Alertas al guardar: {alertas}")
assert any("actualizado" in a.lower() for a in alertas), f"No se confirmo la actualizacion: {alertas}"
cerrar_detalle(app, frame)
releer(app, frame)
f = fila_completa(frame, cod)
capturar_paso(app, "cambios_en_la_grilla", paso_excel=5)
assert _v(f, "PC") == "PC-QA-CP015" and f["ESTRUCTURA"] == "Estructura CP015 editada", f"Los cambios no se reflejan en la grilla: {f}"
assert f["ESTADO"] == "Registrado"
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
assert modal.locator("input[name=campo_3]").input_value() == "PLANO-CP015", "El campo dinamico del protocolo no persistio"
capturar_paso(app, "campo_dinamico_persistido", paso_excel=5)
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP016"] = _AUX3 + '''
# ESCRIBE: crea un documento propio y lo envia a aprobacion (nivel 1, Monitor de Calidad).
cod, marca = _crear("CP016", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
_estado(frame, cod, "Registrado")
vistos = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, n, paso_excel=4), previsualizar=True)
print(f"  Mensajes: {[v[:120] for v in vistos]}")
assert any("Se aprobaron con éxito 1" in v for v in vistos), f"No se confirmo el envio a aprobacion: {vistos}"
capturar_paso(app, "documento_aprobado_por_monitor", paso_excel=7)
_estado(frame, cod, "Aprobado Por Monitor De Calidad")
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
texto = modal.inner_text()
assert "Solo lectura" in texto and modal.get_by_role("button", name="Guardar").count() == 0, "El documento no quedo bloqueado para edicion"
aprob = aprobaciones_de_detalle(app, modal)
print(f"  Aprobaciones: {aprob[-260:]!r}")
capturar_paso(app, "bloqueado_y_derivado_al_supervisor_contratista", paso_excel=7)
assert re.search(r"Supervisor Contratista.*Pendiente", aprob), "El documento no quedo pendiente del Supervisor Contratista"
hist = historial_de_detalle(app, modal)
assert re.search(r"Aprobado Monitor de Calidad Aprobado", hist), f"Falta la trazabilidad de la aprobacion: {hist[-300:]!r}"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP018"] = _AUX3 + '''
# ESCRIBE: (1) documento con SAP valido -> aprobacion del Supervisor Contratista sin advertencia; (2) documento SIN SAP -> advertencia y omision.
cod_a, _ = _crear("CP018", paso=2, sap=SAP_VALIDO_A)
cod_b, _ = _crear("CP018B", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
v1, v2 = _flujo_hasta_contratista(app, frame, cod_a, paso=5)
print(f"  Documento con SAP - mensajes nivel 2: {[v[:140] for v in v2]}")
assert "Falta el código SAP" not in v2[0], "Un documento con SAP no deberia mostrar la advertencia de SAP"
assert any("Se aprobaron con éxito 1" in v for v in v2)
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod_a))
hist = historial_de_detalle(app, modal)
print(f"  Historial: {hist[-340:]!r}")
capturar_paso(app, "auditoria_supervisor_contratista", paso_excel=8)
assert re.search(r"Aprobado Supervisor Contratista Aprobado .+ \\d{2}/\\d{2}/\\d{4}|\\d{2}/\\d{2}/\\d{4} \\d{2}:\\d{2}:\\d{2} Aprobado Supervisor Contratista Aprobado", hist), "No se registro la auditoria del Supervisor Contratista"
cerrar_detalle(app, frame)
# Segundo documento: sin SAP
v1b = aprobar_documento(app, frame, cod_b, capturar=lambda n: capturar_paso(app, f"b_nivel1_{n}", paso_excel=9))
_estado(frame, cod_b, "Aprobado Por Monitor De Calidad")
v2b = aprobar_documento(app, frame, cod_b, capturar=lambda n: capturar_paso(app, f"b_nivel2_{n}", paso_excel=10), omitir_sap=True)
print(f"  Documento sin SAP - mensajes nivel 2: {[v[:200] for v in v2b]}")
assert f"Falta el código SAP en {cod_b}" in v2b[0] and "OMITIRLO" in _n(v2b[0]), f"El modal no muestra la advertencia esperada: {v2b[0][:300]!r}"
assert any("omitir y aprobar de todas formas" in v for v in v2b[1:]), f"No se pidio confirmar la omision: {v2b}"
capturar_paso(app, "documento_sin_sap_aprobado_por_contratista", paso_excel=12)
_estado(frame, cod_b, "Aprobado Por Contratista")
'''

CUERPOS_REALES["CP019"] = _AUX3 + '''
# ESCRIBE e INMUTABLE: lleva un documento propio hasta la aprobacion final (PDF en Laserfiche). Registra SAP 2000011591 antes del nivel 3.
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
cod, marca = _crear("CP019", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
_flujo_hasta_contratista(app, frame, cod, paso=3)
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
capturar_paso(app, "detalle_en_modo_lectura", paso_excel=4)
assert "Solo lectura" in modal.inner_text()
texto_sap = registrar_sap_en_detalle(app, frame, modal, SAP_VALIDO_B)
print(f"  Alerta al registrar SAP: {texto_sap!r}")
capturar_paso(app, "sap_registrado_en_detalle", paso_excel=5)
cerrar_detalle(app, frame)
releer(app, frame)
assert SAP_VALIDO_B in _v(fila_completa(frame, cod), "SAP"), "El Codigo SAP no quedo registrado en el documento"
vistos = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"nivel3_{n}", paso_excel=6))
print(f"  Mensajes nivel 3: {[v[:140] for v in vistos]}")
assert "Falta el código SAP" not in vistos[0], f"Con SAP registrado no deberia pedir SAP: {vistos[0][:250]!r}"
assert any("Se aprobaron con éxito 1" in v for v in vistos), f"No se confirmo la aprobacion final: {vistos}"
_estado(frame, cod, "Aprobado Por Supervisor")
capturar_paso(app, "documento_aprobado_por_supervisor", paso_excel=9)
i = fila_por_codigo(frame, cod)
with app.expect_download(timeout=60000) as d:
    frame.locator("tbody tr").nth(i).get_by_role("button", name="Descargar PDF").click()
destino = EVIDENCIA / f"{cod}.pdf"
d.value.save_as(str(destino))
assert destino.read_bytes()[:5] == b"%PDF-", "El PDF final descargado no es un PDF"
if PdfReader is not None:
    texto_pdf = " ".join(" ".join((pg.extract_text() or "").split()) for pg in PdfReader(str(destino)).pages)
    sellos = len(re.findall(r"APROBADO EN SISTEMA", texto_pdf))
    print(f"  Sellos en el PDF final: {sellos}")
    assert sellos >= 3, f"El PDF final no tiene el sello de los 3 niveles ({sellos})"
'''

CUERPOS_REALES["CP008"] = _AUX3 + '''
# ESCRIBE e INMUTABLE: documento propio SIN SAP -> el Supervisor de Obra no puede aprobar hasta registrar el SAP 2000011589; luego aprueba.
cod, marca = _crear("CP008", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
_flujo_hasta_contratista(app, frame, cod, paso=3)
marcar_fila(frame, fila_por_codigo(frame, cod))
modal = abrir_modal_accion(app, frame, "Aprobar")
texto = " ".join(modal.inner_text().split())
print(f"  Modal nivel 3 sin SAP: {texto[:330]!r}")
capturar_paso(app, "validacion_del_codigo_sap", paso_excel=4)
assert "NO SE APROBARA HASTA REGISTRAR" in _n(texto), f"El modal no bloquea la aprobacion sin SAP: {texto[:300]!r}"
cancelar_modal(app, frame)
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
capturar_paso(app, "detalle_del_documento", paso_excel=5)
registrar_sap_en_detalle(app, frame, modal, SAP_VALIDO_A)
capturar_paso(app, "sap_registrado", paso_excel=6)
cerrar_detalle(app, frame)
releer(app, frame)
assert SAP_VALIDO_A in _v(fila_completa(frame, cod), "SAP"), "El Codigo SAP no quedo registrado"
vistos = aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"nivel3_{n}", paso_excel=7))
assert any("Se aprobaron con éxito 1" in v for v in vistos), f"No se confirmo la aprobacion final: {vistos}"
_estado(frame, cod, "Aprobado Por Supervisor")
capturar_paso(app, "documento_aprobado_por_supervisor", paso_excel=8)
'''

CUERPOS_REALES["CP022"] = _AUX3 + '''
# ESCRIBE: documento propio aprobado por el Monitor. Con 10 caracteres CONFIRMAR debe mostrar la validacion "debe tener mas de 10
# caracteres" (el boton esta habilitado, la validacion es al confirmar: ver evidencia de la hoja CP022); con 11 debe registrarse.
cod, marca = _crear("CP022", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
aprobar_documento(app, frame, cod)
_estado(frame, cod, "Aprobado Por Monitor De Calidad")
marcar_fila(frame, fila_por_codigo(frame, cod))
modal = abrir_modal_accion(app, frame, "Observar")
capturar_paso(app, "pantalla_observacion", paso_excel=4)
boton = modal.get_by_role("button", name=re.compile("Confirmar Observaci"))
modal.locator("textarea").fill("abcdefghij")
app.wait_for_timeout(800)
print(f"  10 caracteres | contador: {re.findall(r'\\d+ caracteres', modal.inner_text())}")
capturar_paso(app, "comentario_10_caracteres", paso_excel=4)
boton.click()
msg = _esperar_alerta(app, frame, 20)
print(f"  Mensaje con 10 caracteres: {msg!r}")
capturar_paso(app, "validacion_10_caracteres", paso_excel=4)
assert "MAS DE 10 CARACTERES" in _n(msg), f"Con 10 caracteres no se mostro la validacion esperada: {msg!r}"
cerrar_alerta(app, frame)
_estado(frame, cod, "Aprobado Por Monitor De Calidad")
modal = frame.locator(".modal.show").first
modal.locator("textarea").fill("abcdefghijk")
app.wait_for_timeout(800)
print(f"  11 caracteres | contador: {re.findall(r'\\d+ caracteres', modal.inner_text())}")
capturar_paso(app, "comentario_11_caracteres", paso_excel=5)
modal.get_by_role("button", name=re.compile("Confirmar Observaci")).click()
vistos = []
for k in range(6):
    t = _esperar_alerta(app, frame, 40 if k == 0 else 6)
    if not t.strip():
        break
    vistos.append(t)
    capturar_paso(app, "alerta_observacion_11", paso_excel=5)
    cerrar_alerta(app, frame)
print(f"  Mensajes con 11 caracteres: {vistos}")
app.wait_for_timeout(2000)
releer(app, frame)
assert any("Observación Registrada" in v for v in vistos), f"Con 11 caracteres no se registro la observacion: {vistos}"
_estado(frame, cod, "Observado")
capturar_paso(app, "documento_observado", paso_excel=6)
'''

CUERPOS_REALES["CP033"] = _AUX3 + '''
# ESCRIBE: crea un documento propio, lo modifica y valida en Detalle > Historial (lo unico visible en la aplicacion; las columnas de auditoria de BD
# no son accesibles) que se ve usuario, rol y fecha/hora correctos del registro.
cod, marca = _crear("CP033", paso=2)
hoy = time.strftime("%d/%m/%Y")
app, frame = abrir_control_dicl(page, paso_excel=3)
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
assert "Edición habilitada" in modal.inner_text(), "El documento Registrado no esta editable"
modal.locator("#ig_1").fill("PC-QA-CP033")
modal.locator("#ig_8").fill("Estructura CP033 modificada")
capturar_paso(app, "documento_modificado", paso_excel=3)
alertas = guardar_detalle(app, frame, modal, capturar=lambda n: capturar_paso(app, n, paso_excel=4))
print(f"  Alertas al guardar: {alertas}")
assert any("actualizado" in a.lower() for a in alertas), f"No se confirmo la modificacion: {alertas}"
cerrar_detalle(app, frame)
releer(app, frame)
modal, hist, _info = _historial(app, frame, cod)
capturar_paso(app, "historial_del_documento", paso_excel=5)
print(f"  Historial: {hist[-320:]!r}")
m = re.search(r"Estado: Registrado\s+(\d{2}/\d{2}/\d{4}) (\d{2}:\d{2}:\d{2}) Registrado Monitor de Calidad ([A-ZÁÉÍÓÚÑ]{2,}(?: [A-ZÁÉÍÓÚÑ]{2,})+)", hist)
assert m, f"El Historial no muestra fecha/hora, estado, rol y usuario del registro: {hist[-300:]!r}"
print(f"  Registro: fecha={m.group(1)} hora={m.group(2)} rol=Monitor de Calidad usuario={m.group(3)}")
assert m.group(1) == hoy, f"La fecha del registro ({m.group(1)}) no es la de hoy ({hoy})"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP027"] = _AUX3 + '''
# SOLO LEE/DESCARGA. El documento de la matriz (CHAQUISTEMC-...-OC-018-N001_16.10.26) lo dejo en Aprobado Por Supervisor SIN PDF en Laserfiche un script
# SQL ejecutado por Desarrollo/DBA (antes: estado 1, 0 aprobaciones, 0 PDF). Se marca ese documento junto con 2 aprobados que SI tienen PDF.
X = "CHAQUISTEMC-DICLT-FR-OC-018-N001_16.10.26"
app, frame = abrir_control_dicl(page, paso_excel=1)
_estado(frame, X, "Aprobado Por Supervisor")
aprobados = [codigo_de_fila(frame, i) for i in filas_por_estado(frame)["Aprobado Por Supervisor"]]
con_pdf = [c for c in aprobados if c != X][:2]
assert len(con_pdf) == 2, f"No hay 2 documentos aprobados con PDF para acompañar al caso: {aprobados}"
print(f"  Marcados: {X} (sin PDF) + {con_pdf}")
for c in [X] + con_pdf:
    marcar_fila(frame, fila_por_codigo(frame, c))
capturar_paso(app, "documentos_marcados", paso_excel=2)
ruta_zip = EVIDENCIA / "zip_cp027.zip"
nombre = descargar_zip(app, frame, ruta_zip)
assert nombre, "No se descargo el ZIP"
texto = texto_alerta(frame)
print(f"  ZIP: {nombre} | Mensaje: {texto!r}")
capturar_paso(app, "mensaje_documentos_omitidos", paso_excel=4)
assert "Se incluyeron 2 de 3" in texto, f"El mensaje no informa 2 de 3 incluidos: {texto!r}"
assert X in texto, f"El mensaje no informa el codigo del documento omitido {X}: {texto!r}"
assert "Laserfiche" in texto, f"El mensaje no indica que falta el PDF en Laserfiche: {texto!r}"
z = zipfile.ZipFile(ruta_zip).namelist()
print(f"  Contenido del ZIP: {z}")
assert sorted(z) == sorted(c + ".pdf" for c in con_pdf), f"El ZIP no trae exactamente los 2 PDF disponibles: {z}"
assert not any(X in e for e in z), "El ZIP incluye el documento sin PDF"
cerrar_alerta(app, frame)
'''

OBS20 = "Observacion QA CP020 no conformidad de prueba"
CUERPOS_REALES["CP020"] = _AUX3 + '''
# ESCRIBE: documento propio aprobado por el Monitor y OBSERVADO por el Supervisor Contratista (comentario de mas de 10 caracteres).
COMENTARIO = "Observacion QA CP020 no conformidad de prueba"
cod, marca = _crear("CP020", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
aprobar_documento(app, frame, cod)
_estado(frame, cod, "Aprobado Por Monitor De Calidad")
vistos = observar_documento(app, frame, cod, COMENTARIO, capturar=lambda n: capturar_paso(app, n, paso_excel=4))
print(f"  Mensajes: {vistos}")
assert any("Observación Registrada" in v for v in vistos), f"No se registro la observacion: {vistos}"
_estado(frame, cod, "Observado")
capturar_paso(app, "documento_observado", paso_excel=5)
modal, hist, info = _historial(app, frame, cod)
print(f"  Historial: {hist[-420:]!r}")
capturar_paso(app, "historial_de_observaciones", paso_excel=5)
assert re.search(r"Observado Supervisor Contratista " + re.escape(COMENTARIO), hist), "El historial no conserva la observacion del Supervisor Contratista"
assert "Edición habilitada" in info, "El documento Observado no quedo editable"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP021"] = _AUX3 + '''
# ESCRIBE: documento propio aprobado hasta el nivel Contratista y OBSERVADO por el Supervisor de Obra.
COMENTARIO = "Observacion QA CP021 del Supervisor de Obra"
cod, marca = _crear("CP021", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
_flujo_hasta_contratista(app, frame, cod, paso=3)
vistos = observar_documento(app, frame, cod, COMENTARIO, capturar=lambda n: capturar_paso(app, n, paso_excel=4))
print(f"  Mensajes: {vistos}")
assert any("Observación Registrada" in v for v in vistos), f"No se registro la observacion: {vistos}"
_estado(frame, cod, "Observado")
capturar_paso(app, "documento_observado", paso_excel=5)
modal, hist, info = _historial(app, frame, cod)
print(f"  Historial: {hist[-420:]!r}")
assert re.search(r"Observado Supervisor de Obra " + re.escape(COMENTARIO), hist), "El historial no muestra la observacion del Supervisor de Obra"
assert "Edición habilitada" in info, "El documento Observado no quedo editable"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP023"] = _AUX3 + '''
# ESCRIBE: documento propio observado, corregido (vuelve a Registrado) y reenviado (Aprobado por Monitor, flujo reiniciado). Lo usa CP034.
COMENTARIO = "Observacion QA CP023 corregir metrado"
cod, marca = _crear("CP023", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
aprobar_documento(app, frame, cod)
observar_documento(app, frame, cod, COMENTARIO, capturar=lambda n: capturar_paso(app, n, paso_excel=3))
_estado(frame, cod, "Observado")
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
assert "Edición habilitada" in modal.inner_text(), "El documento Observado deberia estar editable"
capturar_paso(app, "documento_observado_editable", paso_excel=3)
modal.locator("#ig_1").fill("PC-QA-CP023")
capturar_paso(app, "correccion_en_campos", paso_excel=5)
alertas = guardar_detalle(app, frame, modal, capturar=lambda n: capturar_paso(app, n, paso_excel=6))
print(f"  Alertas al guardar: {alertas}")
assert any("volverá a estado Registrado" in a for a in alertas), f"No aviso que vuelve a Registrado: {alertas}"
cerrar_detalle(app, frame)
releer(app, frame)
_estado(frame, cod, "Registrado")
capturar_paso(app, "documento_corregido_registrado", paso_excel=6)
aprobar_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, f"reenvio_{n}", paso_excel=6))
_estado(frame, cod, "Aprobado Por Monitor De Calidad")
modal = abrir_detalle(app, frame, fila_por_codigo(frame, cod))
assert "Solo lectura" in modal.inner_text(), "El documento reenviado no quedo bloqueado"
aprob = aprobaciones_de_detalle(app, modal)
print(f"  Aprobaciones: {aprob[-260:]!r}")
capturar_paso(app, "flujo_reiniciado", paso_excel=7)
assert re.search(r"Monitor de Calidad.*Aprobado.*Supervisor Contratista.*Pendiente", aprob), f"El flujo no se reinicio desde el Supervisor Contratista: {aprob[-300:]!r}"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP034"] = _AUX3 + '''
# SOLO LEE: historial del documento propio de CP023 (observado, corregido y reenviado). Requiere haber corrido CP023.
app, frame = abrir_control_dicl(page, paso_excel=1)
cod = buscar_por_marca(frame, "AUTO-QA MS024725 CP023")
assert cod, "No hay documento propio de CP023 (correr CP023 antes que CP034)"
print(f"  Documento de CP023: {cod}")
modal, hist, _info = _historial(app, frame, cod)
print(f"  Historial: {hist[-700:]!r}")
capturar_paso(app, "registros_de_aprobacion", paso_excel=3)
assert re.search(r"Observado Supervisor Contratista Observacion QA CP023 corregir metrado [A-ZÁÉÍÓÚÑ]{2,}( [A-ZÁÉÍÓÚÑ]{2,})+", hist), "La observacion no muestra nivel, decision, comentario y usuario de origen"
assert re.search(r"Aprobado Monitor de Calidad Aprobado [A-ZÁÉÍÓÚÑ]{2,}( [A-ZÁÉÍÓÚÑ]{2,})+", hist), "La aprobacion no muestra nivel, decision y usuario de origen"
assert hist.count("Aprobado Monitor de Calidad Aprobado") >= 2, "El historial no conserva ambas aprobaciones del Monitor (original y tras la correccion)"
assert "Documento corregido tras la observación" in hist, "El historial no registra la correccion"
modificables = modal.locator("textarea:visible, input[type=text]:visible").count()
botones = [x.strip() for x in modal.locator("button:visible").all_inner_texts()]
print(f"  Controles editables en la pestana Historial: {modificables} | botones: {botones}")
capturar_paso(app, "sin_opcion_de_modificar", paso_excel=5)
assert modificables == 0 and not [b for b in botones if re.search(r"Editar|Modificar|Eliminar|Borrar", b)], f"El historial ofrece opciones de modificar: {botones}"
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP035"] = _AUX3 + '''
# ESCRIBE: crea un documento propio Registrado y lo ANULA.
cod, marca = _crear("CP035", paso=2)
app, frame = abrir_control_dicl(page, paso_excel=3)
_estado(frame, cod, "Registrado")
correlativo = re.search(r"-(N\\d{3})_", cod).group(1)
previo = anular_documento(app, frame, cod, capturar=lambda n: capturar_paso(app, n, paso_excel=3))
print(f"  Confirmacion: {previo[:200]!r}")
assert "Se anularán 1 documento" in previo, f"No pidio confirmar la anulacion: {previo!r}"
frame.locator("app-alert").get_by_role("button", name="Aceptar").first.click()
app.wait_for_timeout(4000)
esperar_sin_carga(app, frame)
texto = texto_alerta(frame)
print(f"  Resultado: {texto!r}")
capturar_paso(app, "anulacion_concluida", paso_excel=4)
assert "Se anularon 1 documento" in texto, f"No se confirmo la anulacion: {texto!r}"
cerrar_alerta(app, frame)
releer(app, frame)
f = fila_completa(frame, cod)
print(f"  Fila: estado={f['ESTADO']} correlativo={f['CORRELATIVO']}")
capturar_paso(app, "documento_anulado_en_consulta_general", paso_excel=5)
assert f["ESTADO"] == "Anulado" and f["CORRELATIVO"] == correlativo, f"Estado/correlativo inesperados: {f['ESTADO']} {f['CORRELATIVO']} (esperado {correlativo})"
modal, hist, _info = _historial(app, frame, cod)
print(f"  Historial: {hist[-300:]!r}")
capturar_paso(app, "auditoria_de_anulacion", paso_excel=5)
hora_anulacion = time.strftime("%H:%M:%S")
fila_hist = re.search(r"Estado: Anulado\s+(\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}) (\w+) (.+?) ([A-ZÁÉÍÓÚÑ]{2,}(?: [A-ZÁÉÍÓÚÑ]{2,})+)", hist)
assert fila_hist, "El historial no muestra el documento Anulado con fecha/hora y usuario"
print(f"  Historial de la anulacion: fecha/hora={fila_hist.group(1)} estado previo={fila_hist.group(2)} usuario={fila_hist.group(4)} (verificado a las {hora_anulacion}; ver nota: el usuario confirmo que esta fila corresponde a la anulacion)")
cerrar_detalle(app, frame)
'''

CUERPOS_REALES["CP029"] = _AUX3 + '''
# SOLO LEE/DESCARGA: documento propio aprobado en CP019. Laserfiche no es accesible desde aqui: se verifica que la descarga individual y el ZIP
# entregan el MISMO PDF final (misma huella). Cobertura parcial: no se intenta modificar el archivo en Laserfiche.
import hashlib
app, frame = abrir_control_dicl(page, paso_excel=1)
cod = buscar_por_marca(frame, "AUTO-QA MS024725 CP019")
assert cod, "No hay documento propio de CP019 (correr CP019 antes que CP029)"
_estado(frame, cod, "Aprobado Por Supervisor")
i = fila_por_codigo(frame, cod)
capturar_paso(app, "documento_aprobado_cp019", paso_excel=2)
with app.expect_download(timeout=60000) as d:
    frame.locator("tbody tr").nth(i).get_by_role("button", name="Descargar PDF").click()
ruta_pdf = EVIDENCIA / f"{cod}_descarga.pdf"
d.value.save_as(str(ruta_pdf))
capturar_paso(app, "pdf_final_descargado", paso_excel=3)
cerrar_alerta(app, frame)
marcar_fila(frame, i)
ruta_zip = EVIDENCIA / "zip_cp019.zip"
nombre = descargar_zip(app, frame, ruta_zip)
capturar_paso(app, "zip_descargado", paso_excel=5)
assert nombre, "No se descargo el ZIP del documento aprobado"
z = zipfile.ZipFile(ruta_zip)
assert z.namelist() == [cod + ".pdf"], f"El ZIP no trae exactamente el PDF del documento: {z.namelist()}"
h_zip = hashlib.sha256(z.read(cod + ".pdf")).hexdigest()
h_pdf = hashlib.sha256(ruta_pdf.read_bytes()).hexdigest()
print(f"  sha256 PDF descargado: {h_pdf[:16]}... | PDF dentro del ZIP: {h_zip[:16]}...")
assert h_zip == h_pdf, "El PDF del ZIP no es identico al PDF final descargado"
cerrar_alerta(app, frame)
'''



_CPS_ESCRITOS = sorted(CUERPOS_REALES, key=lambda c: int(c[2:]))
for _cp in _CPS_ESCRITOS:
    add(_cp, CUERPOS_REALES[_cp])

CP028_BODY = '''
# SOLO LEE. Corrida PARCIAL por rol (un script por rol: CP028-A/B/C/D): con la cuenta de ese rol, la barra de acciones de Control De
# Protocolos NO debe tener 'Descargar ZIP' (solo Jefe de Proyecto / Personal Administrativo lo ve). Cada variante deja su evidencia aparte;
# al final se unifican videos y Word. ROL_ESPERADO_ZIP = True solo para el control positivo (Jefe de Proyecto).
app, frame = abrir_control_dicl(page, paso_excel=1)
botones = [t.strip() for t in frame.locator("button").all_inner_texts() if t.strip()]
print(f"  Cuenta: {USUARIO} | rol: %%ROL%% | botones de la barra: {botones}")
assert any(b.startswith("Leer") for b in botones), f"La barra de acciones no cargo (no hay 'Leer'): {botones}"
capturar_paso(app, "barra_de_acciones_%%ROL_SLUG%%", paso_excel=2)
total = leer_consulta(app, frame)
print(f"  Consulta DICLT leida: {total} documento(s)")
fila = frame.locator("tbody tr")
if fila.count():
    marcar_fila(frame, 0)
    app.wait_for_timeout(800)
botones2 = [t.strip() for t in frame.locator("button").all_inner_texts() if t.strip()]
print(f"  Botones con una fila marcada: {botones2}")
capturar_paso(app, "con_documento_marcado_%%ROL_SLUG%%", paso_excel=3)
con_zip = [b for b in botones + botones2 if re.search("Descargar Z", b, re.I)]
if %%ESPERA_ZIP%%:
    assert con_zip, f"El Jefe de Proyecto deberia ver Descargar ZIP y no aparece: {botones2}"
else:
    assert not con_zip, f"El rol %%ROL%% NO deberia ver Descargar ZIP y aparece: {con_zip}"
capturar_paso(app, "resultado_%%ROL_SLUG%%", paso_excel=4)
'''

# (id de variante, rol, usuario, password, espera ver ZIP). Se agregan de a una a medida que se confirma cada corrida parcial.
CP028_VARIANTES = [
    ("CP028-A", "Monitor de Calidad (MPT.DIG.TEC)", "SCASTI_DW", "Melquisedec_01", False),
    ("CP028-B", "Supervisor Contratista (MPT.SUPEXT.TEC)", "SCASTI_DW", "Melquisedec_01", False),
    ("CP028-C", "Supervisor de Obra (MPT.SUPOBR.LDS)", "SCASTI_DW", "Melquisedec_01", False),
    ("CP028-D", "Jefe de Proyecto (MPT.ADMPROY.LDS) - control positivo", "DCABA_DW", "Melquisedec_02", True),
]
for _id, _rol, _u, _p, _zip in CP028_VARIANTES:
    _body = CP028_BODY.replace("%%ROL_SLUG%%", _id.lower().replace("-", "_")).replace("%%ROL%%", _rol).replace("%%ESPERA_ZIP%%", str(_zip))
    add("CP028", _AUX3 + _body, usuario=_u, password=_p)
    CASES[-1]["cp"] = _id

if __name__ == "__main__":
    if not CASES:
        raise SystemExit("CASES vacio - no hay nada que generar.")
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
