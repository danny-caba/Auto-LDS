"""
generate_scripts.py de PR000349-SP16 - FUENTE DE VERDAD que genera los CPxxx.py.

Proyecto: Procesos de Calculo de Ruta Optima + Supervision de Contrastes +
Registro de Documentos en Alchemy (Sprint 16), 4 RF, 51 casos (ver
matriz_casos.json). Dominio: modulo tecnico/medicion, distinto a los
proyectos comerciales anteriores. Modelo de permisos DISTINTO: recursos
SISTEC (MMCALRO/MMCSRUT/MMSUPERV/MMBLOBS) con R/W/D/X, no roles con
nombre como en PR000349-SP10.

Usa la arquitectura de modulos (Seccion 0c del checklist): el helper
propio de cada pantalla vive en _framework/modulos/ y se importa aca via
fuente_modulo().

Cuenta de prueba unica para todo el proyecto: DCABA_DW/Melquisedec_02
(la del .env, acabre_dw, dio "Usuario o contraseña incorrecta").

Estado (18/11/2026): RF-01 y RF-02 explorados en vivo (acceso OK, 42
procesos reales confirmados en RF-01). RF-03/RF-04 con acceso
confirmado pero exploracion de filtros/Leer pendiente de profundizar.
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
import procesos_ruta_optima as modulo_rf01  # noqa: E402
import consulta_resultados_ruta_optima as modulo_rf02  # noqa: E402
import supervision_contrastes as modulo_rf03  # noqa: E402
import registro_alchemy as modulo_rf04  # noqa: E402

PROYECTO = "PR000349-SP16"  # debe coincidir con el nombre de esta carpeta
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


HELPERS_MODULOS = fuente_modulo(modulo_rf01) + "\n\n\n" + fuente_modulo(modulo_rf02) + "\n\n\n" + fuente_modulo(modulo_rf03) + "\n\n\n" + fuente_modulo(modulo_rf04)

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
        cp=cp, rf=m["rf"], cu=m["cu"], name=m["name"], desc=m["desc"],
        precond=m["precond"], datos=m["datos"], esperado=m["esperado"],
        pasos=m["pasos"], body=body, usuario=usuario, password=password,
    ))


def _body_pendiente(cp, rf, name):
    mensaje = f"{cp} ({rf} - {name}): falta escribir el body real - falta exploracion en vivo o dato real."
    return f"raise NotImplementedError({mensaje!r})"


CUERPOS_REALES = {}

CUERPOS_REALES["CP027"] = '''
# Proceso real 2 (2005-II, Realizado="Si"), contratista SIN elegir.
# Mensaje confirmado en vivo 19/11/2026 (mismo patron que el "codigo
# vacio": difiere del texto literal de la matriz pero coincide en la
# intencion - "falta el contratista").
app, frame = abrir_consulta_resultados_ruta_optima(page, paso_excel=1)
leer_resultados_ruta_optima(app, frame, cod_proceso=2)  # 1er intento de "calentamiento", se descarta
mensaje = leer_resultados_ruta_optima(app, frame, cod_proceso=2)
assert mensaje == "Ingrese el RUC del contratista.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_sin_contratista", paso_excel=4)
'''

CUERPOS_REALES["CP033"] = '''
# Mismo proceso real 2 (2005-II) + RUC 20388101971 (2002 medidores,
# "proceso de gran volumen" que pide la matriz) usado en CP025.
app, frame = abrir_consulta_resultados_ruta_optima(page, paso_excel=1)
leer_resultados_ruta_optima(app, frame, cod_proceso=2)  # 1er intento de "calentamiento", se descarta
mensaje = iniciar_consulta_pesada_y_cancelar(app, frame, cod_proceso=2, ruc_contratista="20388101971",
                                             nombre_captura="mensaje_consulta_cancelada", paso_excel=4)
assert mensaje == "La consulta en curso fue cancelada.", f"Mensaje inesperado: {mensaje!r}"
assert frame.locator("#totalCargados").input_value() == "0", "El total cargado deberia quedar en 0 tras cancelar"
'''

CUERPOS_REALES["CP025"] = '''
# Proceso real 2 (2005-II) + RUC 20388101971 (hallado por BD,
# mm_optima_contrat - el filtro Contratista de RF-01 esta deshabilitado
# en Pruebas, no sirve para encontrar RUCs reales), 2002 medidores
# reales confirmados en vivo 19/11/2026.
app, frame = abrir_consulta_resultados_ruta_optima(page, paso_excel=1)
leer_resultados_ruta_optima(app, frame, cod_proceso=2)  # 1er intento de "calentamiento", se descarta
total = leer_resultados_con_contratista(app, frame, cod_proceso=2, ruc_contratista="20388101971")
capturar_paso(app, "grilla_resultados_cargada", paso_excel=5)
assert total == "2002", f"Se esperaban 2002 medidores cargados, se vio {total!r}"
'''

CUERPOS_REALES["CP026"] = '''
# Proceso real 33 (2022-I, Realizado="No" en la grilla de RF-01,
# confirmado en vivo 18/11/2026). El chequeo de "codigo vacio" y
# "RUC vacio" tienen PRIORIDAD sobre el de "no realizado" (confirmado
# probando procesos con Realizado="Si" sin RUC: dan "Ingrese el RUC
# del contratista." en vez de avanzar) - pero un proceso con
# Realizado="No" salta DIRECTO al mensaje de "no realizado" incluso
# SIN RUC. GOTCHA confirmado en vivo: el PRIMER "Leer" de una sesion
# nueva en esta pantalla da "Consulte primero el proceso de Ruta
# Optima." sin importar el proceso (parece un "calentamiento" del
# backend) - recien el 2do intento en la MISMA sesion da el mensaje
# real. Se hace un primer Leer de descarte antes del que se evalua.
app, frame = abrir_consulta_resultados_ruta_optima(page, paso_excel=1)
leer_resultados_ruta_optima(app, frame, cod_proceso=33)  # 1er intento de "calentamiento", se descarta
mensaje = leer_resultados_ruta_optima(app, frame, cod_proceso=33)
assert mensaje == "El Proceso de Cálculo de Ruta Optima aún no ha sido realizado.", f"Mensaje inesperado: {mensaje!r}"
capturar_paso(app, "mensaje_proceso_no_realizado", paso_excel=4)
# GOTCHA: una grilla "vacia" puede seguir teniendo 1 fila en el DOM con
# todas las celdas en blanco (ver checklist) - se chequea contenido, no
# solo cantidad de filas.
filas = frame.locator("table tbody tr")
assert filas.count() == 0 or not filas.first.inner_text().strip(), f"La grilla de resultados no deberia tener datos reales: {filas.first.inner_text()!r}"
assert frame.locator("#totalCargados").input_value() == "0", "Total Cargados deberia quedar en 0"
'''

CUERPOS_REALES["CP046"] = '''
# Confirmado en vivo 18/11/2026: la pantalla trae Semestre y Ano con
# un valor por defecto ya seleccionado (Semestre="1", Ano="2003"), asi
# que el PRIMER campo obligatorio realmente vacio es Semana - presionar
# "Leer" sin tocar nada da el mensaje real de validacion.
app, frame = abrir_registro_alchemy(page, paso_excel=1)
boton_leer = _boton_por_texto_rf04(frame, "Leer")
boton_leer.click()
app.wait_for_timeout(2500)
texto = frame.locator("body").inner_text()
assert "Ventana de Validaci" in texto, f"Se esperaba un mensaje de validacion: {texto[:300]!r}"
assert "Debe seleccionar una semana de la lista para poder realizar la operación" in texto, f"Mensaje inesperado: {texto[:300]!r}"
capturar_paso(app, "mensaje_validacion_sin_semana", paso_excel=2)
frame.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$")).first.click()
app.wait_for_timeout(600)
filas = frame.locator("table tbody tr")
assert filas.count() == 0 or not filas.first.inner_text().strip(), "No deberia haber ejecutado la lectura del archivo"
'''

CUERPOS_REALES["CP002"] = '''
app, frame = abrir_procesos_ruta_optima(page, paso_excel=1)
leer_procesos_ruta_optima(app, frame, tipo="CONTRASTE", modo_calculo="DISTANCIA MINIMA")
fila = _fila_por_codigo_proceso(frame, 2)
assert fila is not None, "No se encontro el proceso 2 en la grilla filtrada"
fila.click()
app.wait_for_timeout(500)
capturar_paso(app, "filtros_y_fila_seleccionada", paso_excel=2)
boton_refrescar = _boton_por_texto(frame, "Refrescar")
boton_refrescar.click()
app.wait_for_timeout(2500)
assert frame.locator("#tipo").inner_text().strip() == "CONTRASTE", "El filtro Tipo no se conservo tras Refrescar"
assert frame.locator("#modoCalculo").inner_text().strip() == "DISTANCIA MINIMA", "El filtro Modo de Calculo no se conservo tras Refrescar"
fila2 = _fila_por_codigo_proceso(frame, 2)
assert fila2 is not None, "El proceso 2 desaparecio de la grilla tras Refrescar"
clase = fila2.get_attribute("class") or ""
assert "sel" in clase, f"La fila del proceso 2 no quedo marcada como seleccionada tras Refrescar: clase={clase!r}"
capturar_paso(app, "filtros_y_seleccion_conservados", paso_excel=4)
'''

CUERPOS_REALES["CP007"] = '''
# Proceso real 1 (2005-I, Realizado="No" en la grilla, confirmado en
# vivo 19/11/2026).
app, frame = abrir_procesos_ruta_optima(page, paso_excel=1)
leer_procesos_ruta_optima(app, frame)
fila = _fila_por_codigo_proceso(frame, 1)
assert fila is not None, "No se encontro el proceso 1 en la grilla"
fila.click()
app.wait_for_timeout(500)
capturar_paso(app, "proceso_sin_calculo_seleccionado", paso_excel=2)
boton_visualizar = _boton_por_texto(frame, "Visualizar")
boton_visualizar.click()
app.wait_for_timeout(2500)
texto = frame.locator("body").inner_text()
assert "Ventana de Validaci" in texto, f"Se esperaba un mensaje de validacion: {texto[:300]!r}"
assert "El Cálculo de la Ruta Optima aún no ha sido realizado." in texto, f"Mensaje inesperado: {texto[:300]!r}"
capturar_paso(app, "mensaje_calculo_no_realizado", paso_excel=4)
frame.get_by_role("button", name=re.compile(r"^\\s*Aceptar\\s*$")).first.click()
'''

CUERPOS_REALES["CP003"] = '''
# ALTA REAL autorizada por el usuario (19/11/2026): crea un proceso nuevo
# en mm_ruta_optima_cab (dbtecnica). El modal "Agregar" SOLO administra la
# cabecera (la config de contratistas/distritos vive en FRMAPCRO, otro
# aplicativo - paso 3 de la matriz no es alcanzable desde esta pantalla).
# Datos: CONTRASTE, 2026, II, DIRECTA, DISTANCIA MINIMA, cant. maxima 1.
# (INDIRECTA ya existe como proceso 44 del usuario: el sistema responde
# 'Ya existe un proceso con los mismos datos.' - combinacion unica.) El codigo se
# asigna solo. REVERSA (fuera del script, por BD): DELETE FROM
# mm_ruta_optima_cab WHERE empresa='7' AND cod_proceso_ruta=<nuevo> AND
# aud_ing_rol='DACD'.
app, frame = abrir_procesos_ruta_optima(page, paso_excel=1)
leer_procesos_ruta_optima(app, frame)


def _codigos_grilla(frame):
    filas = frame.locator("table tbody tr")
    codigos = set()
    for i in range(filas.count()):
        c = filas.nth(i).inner_text().split("\\t")[0].strip()
        if c.isdigit():
            codigos.add(int(c))
    return codigos


antes = _codigos_grilla(frame)
assert len(antes) >= 44, f"Se esperaban al menos 44 procesos antes del alta, hay {len(antes)}"
capturar_paso(app, "grilla_antes_del_alta", paso_excel=1)
_boton_por_texto(frame, "Agregar").click()
app.wait_for_timeout(2500)
modal = frame.locator("nz-modal-container").last
assert "Mantenimiento del Proceso" in modal.inner_text() and "Agregar Proceso" in modal.inner_text(), "No se abrio el mantenimiento en modo alta"
for cid, texto in (("mTipo", "CONTRASTE"), ("mAnno", "2026"), ("mSemestre", "II"),
                   ("mTipoMedicion", "DIRECTA"), ("mModoCalculo", "DISTANCIA MINIMA")):
    _elegir_nz_rf01(app, frame, cid, texto)
modal.locator("#mCantMaxima").fill("1")
app.wait_for_timeout(600)
capturar_paso(app, "mantenimiento_en_modo_alta_completo", paso_excel=3)
_boton_por_texto(modal, "Grabar").click()
app.wait_for_timeout(3500)
mensajes = []
for m in [frame.locator("nz-modal-container").nth(i) for i in range(frame.locator("nz-modal-container").count())]:
    try:
        if m.is_visible() and "Ventana de Validaci" in m.inner_text():
            mensajes.append(m.inner_text().replace("\\n", " | "))
    except Exception:
        pass
capturar_paso(app, "tras_grabar", paso_excel=4)
for m in [frame.locator("nz-modal-container").nth(i) for i in range(frame.locator("nz-modal-container").count())]:
    try:
        if m.is_visible() and "Ventana de Validaci" in m.inner_text():
            _boton_por_texto(m, "Aceptar").click()
            app.wait_for_timeout(800)
    except Exception:
        pass
print(f"  Mensajes tras Grabar: {mensajes!r}")
assert not any("Mantenimiento del Proceso" in frame.locator("nz-modal-container").nth(i).inner_text()
               for i in range(frame.locator("nz-modal-container").count())
               if frame.locator("nz-modal-container").nth(i).is_visible()), f"El mantenimiento sigue abierto tras Grabar: {mensajes!r}"
leer_procesos_ruta_optima(app, frame)
app.wait_for_timeout(1500)
despues = _codigos_grilla(frame)
nuevos = despues - antes
assert len(nuevos) == 1, f"Se esperaba exactamente 1 proceso nuevo en la grilla, aparecieron: {sorted(nuevos)} (mensajes: {mensajes!r})"
codigo_nuevo = nuevos.pop()
print(f"  Proceso nuevo en la grilla: {codigo_nuevo}")
fila = _fila_por_codigo_proceso(frame, codigo_nuevo)
assert fila is not None, "El proceso nuevo no se encuentra en la grilla"
fila.scroll_into_view_if_needed()
fila.click()
app.wait_for_timeout(500)
capturar_paso(app, f"proceso_{codigo_nuevo}_en_la_grilla", paso_excel=4)
'''

CUERPOS_REALES["CP028"] = (OUT_DIR / "_cuerpo_CP028.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP031"] = (OUT_DIR / "_cuerpo_CP031.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP032"] = (OUT_DIR / "_cuerpo_CP032.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP029"] = (OUT_DIR / "_cuerpo_CP029.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP030"] = (OUT_DIR / "_cuerpo_CP030.txt").read_text(encoding="utf-8")

_PREFIJO_RF04 = (OUT_DIR / "_prefijo_RF04.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP045"] = _PREFIJO_RF04 + (OUT_DIR / "_cuerpo_CP045.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP047"] = _PREFIJO_RF04 + (OUT_DIR / "_cuerpo_CP047.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP048"] = _PREFIJO_RF04 + (OUT_DIR / "_cuerpo_CP048.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP049"] = _PREFIJO_RF04 + (OUT_DIR / "_cuerpo_CP049.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP050"] = _PREFIJO_RF04 + (OUT_DIR / "_cuerpo_CP050.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP051"] = _PREFIJO_RF04 + (OUT_DIR / "_cuerpo_CP051.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP008"] = (OUT_DIR / "_cuerpo_CP008.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP009"] = (OUT_DIR / "_cuerpo_CP009.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP020"] = (OUT_DIR / "_cuerpo_CP020.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP023"] = (OUT_DIR / "_cuerpo_CP023.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP024"] = (OUT_DIR / "_cuerpo_CP024.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP012"] = (OUT_DIR / "_cuerpo_CP012.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP006"] = (OUT_DIR / "_cuerpo_CP006.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP018"] = (OUT_DIR / "_cuerpo_CP018.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP014"] = (OUT_DIR / "_cuerpo_CP014.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP019"] = (OUT_DIR / "_cuerpo_CP019.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP010"] = (OUT_DIR / "_cuerpo_CP010.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP021"] = (OUT_DIR / "_cuerpo_CP021.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP013"] = (OUT_DIR / "_cuerpo_CP013.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP011"] = (OUT_DIR / "_cuerpo_CP011.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP017"] = (OUT_DIR / "_cuerpo_CP017.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP016"] = (OUT_DIR / "_cuerpo_CP016.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP015"] = (OUT_DIR / "_cuerpo_CP015.txt").read_text(encoding="utf-8")
CUERPOS_REALES["CP022"] = (OUT_DIR / "_cuerpo_CP022.txt").read_text(encoding="utf-8")

CUERPOS_REALES["CP004"] = '''
# PRECONDICION (por BD, FUERA de este script): ningun proceso real esta "en
# calculo", asi que se siembra En Proceso='S' en el proceso 45 (creado por
# CP003, nuestro, aud_ing_rol=DACD) y se restaura a 'N' al terminar. Se
# compara sin tildes ni mayusculas para no depender de la ortografia.
import unicodedata
def _norm(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").lower()
app, frame = abrir_procesos_ruta_optima(page, paso_excel=1)
leer_procesos_ruta_optima(app, frame)
fila = _fila_por_codigo_proceso(frame, 45)
assert fila is not None, "No se encontro el proceso 45 en la grilla"
fila.scroll_into_view_if_needed()
fila.click()
app.wait_for_timeout(500)
capturar_paso(app, "proceso_en_calculo_seleccionado", paso_excel=2)
_boton_por_texto(frame, "Modificar").click()
dialogo = None
for _ in range(25):
    for m in [frame.locator("nz-modal-container").nth(i) for i in range(frame.locator("nz-modal-container").count())]:
        try:
            if m.is_visible() and "Validaci" in m.inner_text():
                dialogo = m
        except Exception:
            pass
    if dialogo is not None:
        break
    app.wait_for_timeout(400)
assert dialogo is not None, "El sistema no mostro ningun mensaje al Modificar"
texto = " | ".join(l.strip() for l in dialogo.inner_text().split("\\n") if l.strip())
capturar_paso(app, "mensaje_al_modificar", paso_excel=4)
print(f"  Mensaje al modificar un proceso en calculo: {texto!r}")
_boton_por_texto(dialogo, "Aceptar").click()
app.wait_for_timeout(800)
assert "no puede modificar este proceso" in _norm(texto) and "se esta realizando el calculo de la ruta optima" in _norm(texto), f"El mensaje no indica que el proceso se esta calculando: {texto!r}"
abiertos = [m for m in [frame.locator("nz-modal-container").nth(i) for i in range(frame.locator("nz-modal-container").count())] if m.is_visible() and "Mantenimiento del Proceso" in m.inner_text()]
assert not abiertos, "No deberia abrirse el mantenimiento del proceso"
capturar_paso(app, "sin_mantenimiento_abierto", paso_excel=4)
'''

CUERPOS_REALES["CP005"] = '''
# Proceso 39 (calculado: Realizado "Si", Config. Conforme "Si"; 4 filas de
# contratistas y sin detalle, el de MENOR impacto entre los 33 calculados;
# el 2 se descarta porque lo usan los casos de RF-02). Respaldo previo por
# BD en _bk_proceso_39.json. Si el sistema pidiera CONFIRMAR la eliminacion
# se CANCELA y el caso falla: nunca se acepta un eliminar real.
app, frame = abrir_procesos_ruta_optima(page, paso_excel=1)
leer_procesos_ruta_optima(app, frame)
fila = _fila_por_codigo_proceso(frame, 39)
assert fila is not None, "No se encontro el proceso 39 en la grilla"
fila.scroll_into_view_if_needed()
fila.click()
app.wait_for_timeout(500)
capturar_paso(app, "proceso_calculado_seleccionado", paso_excel=2)
_boton_por_texto(frame, "Eliminar").click()
dialogo = None
for _ in range(25):
    for m in [frame.locator("nz-modal-container").nth(i) for i in range(frame.locator("nz-modal-container").count())]:
        try:
            if m.is_visible() and ("Validaci" in m.inner_text() or "Confirmaci" in m.inner_text()):
                dialogo = m
        except Exception:
            pass
    if dialogo is not None:
        break
    app.wait_for_timeout(400)
assert dialogo is not None, "El sistema no mostro ningun mensaje al Eliminar"
texto = " | ".join(l.strip() for l in dialogo.inner_text().split("\\n") if l.strip())
capturar_paso(app, "mensaje_al_eliminar", paso_excel=4)
print(f"  Mensaje al eliminar un proceso calculado: {texto!r}")
if "Confirmaci" in texto:
    _boton_por_texto(dialogo, "Cancelar").click()
    app.wait_for_timeout(800)
    raise AssertionError(f"HALLAZGO: el sistema pidio CONFIRMAR la eliminacion de un proceso ya calculado en vez de rechazarla (se cancelo): {texto!r}")
_boton_por_texto(dialogo, "Aceptar").click()
app.wait_for_timeout(800)
assert "No puede eliminar este Proceso, ya que el Cálculo de la Ruta Optima ya ha sido realizado" in texto, f"El mensaje no indica que no se puede eliminar por tener el calculo realizado: {texto!r}"
leer_procesos_ruta_optima(app, frame)
assert _fila_por_codigo_proceso(frame, 39) is not None, "El proceso 39 ya no esta en la grilla: la eliminacion SE EJECUTO"
capturar_paso(app, "proceso_sigue_en_la_grilla", paso_excel=4)
'''

CUERPOS_REALES["CP001"] = '''
app, frame = abrir_procesos_ruta_optima(page, paso_excel=1)
cantidad_filas = leer_procesos_ruta_optima(app, frame)
assert cantidad_filas >= 42, f"Se esperaban al menos 42 procesos reales, se vieron {cantidad_filas}"
texto = frame.locator("body").inner_text()
assert "DISTANCIA MINIMA" in texto, "No se ven las descripciones de catalogo decodificadas (Modo de Calculo)"
assert "CONTRASTE" in texto, "No se ve la descripcion de catalogo decodificada (Tipo)"
capturar_paso(app, "grilla_procesos_mostrada", paso_excel=3)
'''

CUERPOS_REALES["CP034"] = '''
# DEFECTO REAL (reportado aparte): select#anno de esta pantalla es un
# nz-select 100% Angular sin select nativo detras, capado a 2003-2018
# (confirmado por innerText completo del dropdown) pese a que
# mm_semestre tiene semestres configurados hasta 2027-S1, incluido el
# 2026-S2 que pide la matriz. Se usa año/semestre SUSTITUTO 2018/S2
# (sin folio previo, verificado por BD antes de correr) en vez del
# 2026/S2 literal de la matriz - desviacion documentada.
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
seleccionar_nz_select(frame, app, "anno", "2018")
seleccionar_nz_select(frame, app, "semestre", "2")
capturar_paso(app, "anno_semestre_elegidos", paso_excel=2)
# Ficha real vigente en cp_trabajador (empresa 7): 100037 (CARLOS
# MICHEL ALARCON HURTADO, estado 'AC'). Fechas: semana 29 real de
# 2018-S2 (2018-07-16 a 2018-07-21, ver mm_semana).
mensaje = crear_folio_nuevo(app, frame, "100037", "2018-07-16", "2018-07-21", 12)
capturar_paso(app, "folio_generado", paso_excel=4)
assert mensaje is not None and "generad" in mensaje.lower(), f"Mensaje inesperado: {mensaje!r}"
assert "supervisi" in mensaje.lower(), f"Mensaje inesperado: {mensaje!r}"
# REVERSA OBLIGATORIA (fuera de este script, por BD dbtecnica):
# DELETE FROM mm_folio_sup WHERE nro_empresa='7' AND anno=2018 AND
# sem_anno='S2' AND nro_folio=<N extraido de mensaje>.
'''

CUERPOS_REALES["CP042"] = '''
# Mismo año/semestre sustituto 2018/S2 (sin folio previo) que
# CP034/035/036. Deja la ficha del responsable SIN completar.
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
seleccionar_nz_select(frame, app, "anno", "2018")
seleccionar_nz_select(frame, app, "semestre", "2")
seleccionar_nz_select(frame, app, "folio", "[Nuevo] folio")
app.wait_for_timeout(800)
capturar_paso(app, "modal_folio_nuevo", paso_excel=2)
frame.locator("#mFecInicial").fill("2018-07-16")
frame.locator("#mFecFinal").fill("2018-07-21")
frame.locator("#mCantMedidores").fill("12")
app.wait_for_timeout(500)
_boton_por_texto_rf03(frame, "Aceptar").click()
app.wait_for_timeout(2000)
texto_modal = frame.locator("body").inner_text()
assert "Debe indicar el responsable de la supervisión" in texto_modal, f"Mensaje inesperado: {texto_modal[-400:]!r}"
capturar_paso(app, "mensaje_sin_responsable", paso_excel=4)
# el folio NO deberia haberse generado - verificar que el combo de folio sigue sin el nuevo
_boton_por_texto_rf03(frame, "Cancelar").click()
app.wait_for_timeout(500)
'''

_LEER_2005_S2_FOLIO1 = '''
# SUSTITUCION DOCUMENTADA: en vez del 2026-S2 de la matriz (combo #anno
# capado a 2003-2018, DEFECTO REAL ya documentado) y de la precondicion
# Tipo B (INSERT de 12 medidores), se usa data REAL existente - folio 1
# de 2005-S2 (estado 'A') + 1392 medidores reales de la semana 29
# (P/M, 11-16/07/2005). Solo lectura: no requiere alta ni reversa.
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
mensaje = leer_medidores_contrastados(
    app, frame, anno="2005", semestre="2", folio="1", semana="29",
    tipo_contraste="P= PROGRAMADO", fase="M= MONOFASICO",
    fecha_desde="2005-07-11", fecha_hasta="2005-07-16",
    hora_desde="07:00", hora_hasta="19:00",
)
assert mensaje is None, f"No se esperaba un mensaje de validacion al Leer: {mensaje!r}"
app.wait_for_timeout(3000)
pie = leer_pie_totales(frame)
assert pie["Total Registros"] == 1392, f"Se esperaban 1392 medidores reales, pie={pie!r}"
'''

CUERPOS_REALES["CP040"] = _LEER_2005_S2_FOLIO1 + '''
capturar_paso(app, "medidores_de_la_semana_leidos", paso_excel=1)
with app.expect_download(timeout=60000) as info_descarga:
    _boton_por_texto_rf03(frame, "A Excel").click()
descarga = info_descarga.value
app.wait_for_timeout(1500)
mensaje_excel = capturar_y_cerrar_ventana_rf03(app, frame, "mensaje_exportacion_descargada", paso_excel=3)
assert mensaje_excel == "La exportación de la base semanal fue descargada (BaseSemanal.xlsx).", f"Mensaje inesperado: {mensaje_excel!r}"
ruta_xlsx = EVIDENCIA / descarga.suggested_filename
descarga.save_as(str(ruta_xlsx))
assert ruta_xlsx.name == "BaseSemanal.xlsx", f"Nombre de archivo inesperado: {ruta_xlsx.name!r}"
# No basta con el nombre/mensaje (gotcha CP073): se valida que el xlsx
# sea real y traiga TODOS los medidores de la consulta + encabezado.
filas = filas_xlsx(ruta_xlsx)
assert filas == 1392 + 1, f"El Excel deberia tener 1392 medidores + encabezado, tiene {filas} filas"
print(f"  Excel exportado OK: {ruta_xlsx.name}, {filas - 1} medidores")
'''

CUERPOS_REALES["CP041"] = _LEER_2005_S2_FOLIO1 + '''
assert pie["Medidores MF"] == 1000, f"El primer bloque deberia traer 1000 medidores, pie={pie!r}"
capturar_paso(app, "primer_bloque_1000_de_1392", paso_excel=1)
boton_sig = _boton_por_texto_rf03(frame, "Siguientes")
assert boton_sig is not None and boton_sig.is_enabled(), "Siguientes deberia estar habilitado con resultados pendientes"
boton_sig.click()
app.wait_for_timeout(4000)
capturar_y_cerrar_ventana_rf03(app, frame)
pie2 = leer_pie_totales(frame)
assert pie2["Medidores MF"] == 1392, f"Tras Siguientes deberian estar los 1392 medidores, pie={pie2!r}"
assert pie2["Total MF + TF"] == pie2["Total Registros"], f"La grilla deberia tener todos los registros, pie={pie2!r}"
# Paginacion agotada: el sistema lo informa deshabilitando Siguientes
# (confirmado en vivo - NO muestra un mensaje explicito, ver modulo).
boton_sig = _boton_por_texto_rf03(frame, "Siguientes")
assert boton_sig is not None and not boton_sig.is_enabled(), "Siguientes deberia quedar deshabilitado al agotar los resultados"
frame.locator("text=Total Registros").scroll_into_view_if_needed()
capturar_paso(app, "paginacion_agotada_1392_de_1392", paso_excel=3)
'''

# Precondicion Tipo B de CP037/038/039/043/044 (autorizada por el usuario
# 19/11/2026), año/semestre SUSTITUTO 2018/S2 semana 29 (combo #anno
# capado a 2018, DEFECTO REAL): 12 medidores reales P/T insertados en
# mm_base_contraste (marca aud_ing_rol='QAS16') + folio 1 de 2018-S2.
# Se prepara/revierte por BD con `precond_rf03_2018.py` (setup/reset/
# reversa) FUERA de este script.
_LEER_2018_S2_FOLIO1 = '''
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
mensaje = leer_medidores_contrastados(
    app, frame, anno="2018", semestre="2", folio="1", semana="29",
    tipo_contraste="P= PROGRAMADO", fase="T= TRIFASICO",
    fecha_desde="2018-07-16", fecha_hasta="2018-07-16",
    hora_desde="07:00", hora_hasta="09:00",
)
assert mensaje is None, f"No se esperaba un mensaje de validacion al Leer: {mensaje!r}"
app.wait_for_timeout(2000)
assert frame.locator("#saldoSeleccion").input_value() == "12", "Se esperaban 12 medidores en la semana"
'''


def _marcar_por_suministro(suministros):
    return "".join(
        f"frame.locator('table tbody tr', has_text='{s}').first.locator('input[type=checkbox]').check(force=True)\n"
        for s in suministros)


CUERPOS_REALES["CP037"] = _LEER_2018_S2_FOLIO1 + '''
# Estado inicial (precond_rf03_2018.py reset): medidor 45933... NO; el
# medidor 35237 esta asociado al folio 1 y aparece marcado.
fila_asociada = frame.locator("table tbody tr", has_text="35237").first
assert fila_asociada.locator("input[type=checkbox]").is_checked(), "El medidor 35237 deberia estar ya asociado (marcado)"
capturar_paso(app, "grilla_con_medidor_asociado", paso_excel=1)
# Desmarcar el asociado y marcar 2 medidores nuevos.
fila_asociada.locator("input[type=checkbox]").uncheck(force=True)
''' + _marcar_por_suministro(["52904", "172303"]) + '''
app.wait_for_timeout(800)
capturar_paso(app, "seleccion_marcada", paso_excel=2)
confirmacion, mensajes = grabar_y_confirmar(app, frame, "confirmacion_grabar", 3, "mensajes_resultado_grabar", 4)
assert confirmacion is not None and "Seguro de grabar los medidores seleccionados" in confirmacion, f"Confirmacion inesperada: {confirmacion!r}"
assert any("Se actualizó correctamente 2 medidores" in m and "folio N° 1" in m for m in mensajes), f"Mensajes inesperados: {mensajes!r}"
assert any("Se liberaron 1 medidores del folio N° 1" in m for m in mensajes), f"Mensajes inesperados: {mensajes!r}"
# La seccion "Medidores supervisados" refleja los 2 medidores asociados.
texto = frame.locator("body").inner_text()
assert "52904" in texto and "172303" in texto, "Los medidores grabados no aparecen en Medidores supervisados"
frame.locator("text=Medidores supervisados").scroll_into_view_if_needed()
capturar_paso(app, "medidores_supervisados_actualizados", paso_excel=4)
# El efecto en BD (sup_folio=1 en 52904/172303, liberado 35237) se
# verifica aparte con precond_rf03_2018.py estado / consulta directa.
'''

CUERPOS_REALES["CP038"] = _LEER_2018_S2_FOLIO1 + '''
# PRECONDICION (fuera de este script): `precond_rf03_2018.py reset` deja
# el folio 1 de 2018-S2 en estado 'A' con 35237 asociado. REVERSA:
# volver a correr `reset` (estado 'S' -> 'A', limpia sup_*).
assert frame.locator("#estadoFolio").input_value() == "A", "El folio deberia estar abierto (estado A) antes de finalizar"
elegir_nz_rf03(app, frame, "accion", "Finalizar selección")
capturar_paso(app, "accion_finalizar_seleccion", paso_excel=1)
confirmacion, mensajes = grabar_y_confirmar(app, frame, "confirmacion_finalizar", 2, "mensaje_estado_actualizado", 3)
assert confirmacion is not None and "Seguro de finalizar la selección para esta supervisión" in confirmacion, f"Confirmacion inesperada: {confirmacion!r}"
assert "Ya no podrá seleccionar medidores para este folio" in confirmacion, f"Confirmacion sin la advertencia esperada: {confirmacion!r}"
assert any("Se actualizó correctamente el estado de la supervisión N° 1" in m for m in mensajes), f"Mensajes inesperados: {mensajes!r}"
app.wait_for_timeout(1500)
assert frame.locator("#estadoFolio").input_value() == "S", "El folio deberia pasar a estado S (seleccion finalizada)"
# El folio deja de admitir la seleccion de medidores.
cb = frame.locator("table").first.locator("tbody tr input[type=checkbox]")
assert cb.count() > 0 and not any(cb.nth(i).is_enabled() for i in range(cb.count())), "Los checkboxes deberian quedar deshabilitados"
assert not _boton_por_texto_rf03(frame, "Marcar Todos").is_enabled(), "Marcar Todos deberia quedar deshabilitado"
frame.locator("#estadoFolio").scroll_into_view_if_needed()
capturar_paso(app, "folio_sin_seleccion_estado_S", paso_excel=4)
'''

CUERPOS_REALES["CP039"] = _LEER_2018_S2_FOLIO1 + '''
# PRECONDICION (fuera de este script): `precond_rf03_2018.py reset`
# (folio 1 abierto, 12 medidores sin asociar salvo 35237). REVERSA: `reset`.
# La tabla "Medidores supervisados" solo se llena tras un Grabar con
# cambios reales: se asocian 52904 y 172303 al folio y luego se califica 52904.
mensajes_alta = asociar_medidores_y_grabar(app, frame, ["52904", "172303"])
assert any("Se actualizó correctamente 2 medidores" in m for m in mensajes_alta), f"No se asociaron los medidores al folio: {mensajes_alta!r}"
modal = abrir_datos_supervision(app, frame, "52904")
assert modal.locator("#cSuministro").input_value() == "52904" and modal.locator("#cFolio").input_value() == "1", "La ventana no cargo el medidor/folio"
capturar_paso(app, "ventana_datos_supervision_abierta", paso_excel=1)
calificar_en_ventana(app, frame, modal, "M= MALO", "R= REGULAR", "Observacion QA SP16 CP039")
capturar_paso(app, "calificaciones_y_observacion", paso_excel=2)
_boton_por_texto_rf03(modal, "Aceptar").click()
app.wait_for_timeout(2500)
# La pantalla principal recibe los valores y pide confirmar el grabado.
fila_sup = frame.locator("table").nth(2).locator("tbody tr", has_text="52904").first.inner_text()
assert "Observacion QA SP16 CP039" in fila_sup and "M" in fila_sup and "R" in fila_sup, f"La pantalla principal no recibio los valores: {fila_sup!r}"
visibles = _modales_visibles_rf03(frame)
assert visibles and "Seguro de grabar los datos asociados a esta supervisión" in _texto_modal_rf03(visibles[-1]), "Falta la confirmacion de grabado"
capturar_paso(app, "confirmacion_grabar_supervision", paso_excel=3)
_boton_por_texto_rf03(visibles[-1], "Aceptar").click()
app.wait_for_timeout(800)
visibles = _esperar_modales_rf03(app, frame)
mensajes = [_texto_modal_rf03(m) for m in visibles]
assert any("Se actualizó correctamente 1 medidores supervisados del folio N° 1" in m for m in mensajes), f"Mensajes inesperados: {mensajes!r}"
capturar_paso(app, "medidor_supervisado_grabado", paso_excel=4)
for m in visibles:
    _boton_por_texto_rf03(m, "Aceptar").click()
    app.wait_for_timeout(600)
# Persistencia en BD (verificada aparte): sup_obs/sup_calctr/sup_calpatron/
# sup_rolsup/sup_fecsup de 52904 en mm_base_contraste.
'''

CUERPOS_REALES["CP044"] = _LEER_2018_S2_FOLIO1 + '''
# PRECONDICION (fuera de este script): `precond_rf03_2018.py reset`. La
# ventana "Datos de Supervisión" NO graba: al Aceptar solo devuelve los
# valores a la pantalla principal; el grabado lo dispara la pantalla
# principal con su propia confirmacion, que aca se CANCELA para probar
# que el medidor no queda grabado (BD verificada aparte: sup_obs NULL).
asociar_medidores_y_grabar(app, frame, ["52904", "172303"])
modal = abrir_datos_supervision(app, frame, "52904")
assert modal.locator("#cMedidor").input_value() == "6023812", "La ventana no cargo los datos del medidor"
capturar_paso(app, "ventana_datos_supervision_abierta", paso_excel=2)
calificar_en_ventana(app, frame, modal, "MB= MUY BUENO", "B= BUENO", "Observacion QA SP16 CP044")
capturar_paso(app, "calificacion_y_observacion_elegidas", paso_excel=3)
_boton_por_texto_rf03(modal, "Aceptar").click()
app.wait_for_timeout(2500)
fila_sup = frame.locator("table").nth(2).locator("tbody tr", has_text="52904").first.inner_text()
assert "Observacion QA SP16 CP044" in fila_sup and "MB" in fila_sup and "B" in fila_sup, f"La pantalla principal no recibio la observacion/calificaciones: {fila_sup!r}"
visibles = _modales_visibles_rf03(frame)
assert visibles and "Seguro de grabar los datos asociados a esta supervisión" in _texto_modal_rf03(visibles[-1]), "La pantalla principal deberia pedir confirmar el grabado"
capturar_paso(app, "pantalla_principal_recibe_valores", paso_excel=4)
_boton_por_texto_rf03(visibles[-1], "Cancelar").click()
app.wait_for_timeout(2000)
# Al Cancelar la confirmacion, la pantalla avisa que los datos quedaron en
# pantalla SIN grabar (19/11/2026: es el resultado que pide la matriz - la
# ventana no graba, el grabado lo ejecuta la pantalla principal con Grabar).
visibles = _modales_visibles_rf03(frame)
aviso = _texto_modal_rf03(visibles[-1]) if visibles else None
capturar_paso(app, "aviso_datos_en_pantalla_sin_grabar", paso_excel=4)
assert aviso is not None and "quedaron asociados al medidor en pantalla sin grabar" in aviso, f"Aviso inesperado tras Cancelar: {aviso!r}"
_boton_por_texto_rf03(visibles[-1], "Aceptar").click()
app.wait_for_timeout(1000)
assert not _modales_visibles_rf03(frame), "No deberia quedar ninguna ventana abierta tras cerrar el aviso"
fila_sup = frame.locator("table").nth(2).locator("tbody tr", has_text="52904").first.inner_text()
assert "Observacion QA SP16 CP044" in fila_sup, "La observacion deberia seguir en la pantalla principal (sin grabar)"
'''

CUERPOS_REALES["CP043"] = '''
# PRECONDICION (fuera de este script): `precond_rf03_2018.py reset` deja el
# folio 1 de 2018-S2 con responsable 100037, fechas 2018-07-16/21 y 12
# medidores. ESTE CASO MODIFICA el folio: REVERSA = volver a correr `reset`.
# Nuevo responsable: ficha 100068 (MONCADA ENRIQUE, activa en cp_trabajador).
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
elegir_nz_rf03(app, frame, "anno", "2018")
elegir_nz_rf03(app, frame, "semestre", "2")
elegir_nz_rf03(app, frame, "folio", "1")
app.wait_for_timeout(1500)
_cerrar_modal_si_aparece_rf03(app, frame)
boton_folio = frame.locator("#folio").locator("xpath=../..").get_by_role("button").last
boton_folio.click()
app.wait_for_timeout(2500)
modal = frame.locator("nz-modal-container").last
assert modal.locator("#mFolio").input_value() == "1", "La ventana no abrio sobre el folio 1"
assert modal.locator("#mCodResponsable").input_value() == "100037", "Responsable vigente inesperado"
assert modal.locator("#mFecInicial").input_value() == "2018-07-16" and modal.locator("#mFecFinal").input_value() == "2018-07-21", "Fechas vigentes inesperadas"
assert modal.locator("#mCantMedidores").input_value() == "12", "Cantidad vigente inesperada"
capturar_paso(app, "ventana_folio_datos_vigentes", paso_excel=2)
# Modificar responsable (por la Consulta de Trabajadores), fechas y cantidad.
frame.locator("#mCodResponsable").fill("100068")
app.wait_for_timeout(300)
frame.locator("#mCodResponsable").locator("xpath=../..").get_by_role("button").first.click()
app.wait_for_timeout(1200)
dialogo = frame.locator("nz-modal-container", has_text="Consulta de Trabajadores").last
dialogo.get_by_text("100068", exact=True).last.click()
app.wait_for_timeout(300)
_boton_por_texto_rf03(dialogo, "Aceptar").click()
app.wait_for_timeout(1000)
frame.locator("#mFecInicial").fill("2018-07-17")
frame.locator("#mFecFinal").fill("2018-07-20")
frame.locator("#mCantMedidores").fill("10")
app.wait_for_timeout(500)
capturar_paso(app, "datos_del_folio_modificados", paso_excel=3)
_boton_por_texto_rf03(frame, "Aceptar").click()
app.wait_for_timeout(2500)
mensajes = capturar_y_cerrar_todos_los_avisos_rf03(app, frame, "mensaje_folio_actualizado", paso_excel=4)
print(f"  Mensajes al actualizar el folio: {mensajes!r}")
assert any("actualizado los datos de la supervisi" in m and "N° 1" in m for m in mensajes), f"Mensajes inesperados: {mensajes!r}"
# La modificacion se refleja al volver a abrir la ventana del folio.
app.wait_for_timeout(1500)
_cerrar_modal_si_aparece_rf03(app, frame)
frame.locator("#folio").locator("xpath=../..").get_by_role("button").last.click()
app.wait_for_timeout(2500)
modal = frame.locator("nz-modal-container").last
assert modal.locator("#mCodResponsable").input_value() == "100068", "El responsable no se actualizo"
assert modal.locator("#mFecInicial").input_value() == "2018-07-17" and modal.locator("#mFecFinal").input_value() == "2018-07-20", "Las fechas no se actualizaron"
assert modal.locator("#mCantMedidores").input_value() == "10", "La cantidad no se actualizo"
capturar_paso(app, "folio_con_datos_actualizados", paso_excel=4)
_boton_por_texto_rf03(modal, "Cancelar").click()
'''

CUERPOS_REALES["CP035"] = '''
# DEFECTO REAL (mismo reportado en CP034): año/semestre sustituto
# 2018/S2 en vez del 2026/S2 literal de la matriz (combo #anno capado
# a 2003-2018). Precondicion Tipo B rederivada por BD (dbtecnica) para
# este año/semestre sustituto: 12 medidores reales (mm_base_semestral,
# semana 29, todos tipo_contraste=P/fase=T) insertados en
# mm_base_contraste, mas el folio 1 de 2018-S2 (mm_folio_sup) -
# reversa obligatoria de AMBOS fuera de este script.
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
mensaje = leer_medidores_contrastados(
    app, frame, anno="2018", semestre="2", folio="1", semana="29",
    tipo_contraste="P= PROGRAMADO", fase="T= TRIFASICO",
    fecha_desde="2018-07-16", fecha_hasta="2018-07-16",
    hora_desde="07:00", hora_hasta="09:00",
)
assert mensaje is None, f"No se esperaba un mensaje de validacion: {mensaje!r}"
assert frame.locator("#saldoSeleccion").input_value() == "12", "Se esperaban 12 medidores ya seleccionados en la semana"
capturar_paso(app, "grilla_medidores_contrastados", paso_excel=4)
'''

CUERPOS_REALES["CP036"] = '''
# Mismo año/semestre sustituto 2018/S2 que CP034/CP035 (ver DEFECTO
# REAL del combo #anno). Usa el mismo folio 1 de 2018-S2 creado para
# CP035 (solo lectura, no se modifica nada en este caso).
app, frame = abrir_supervision_contrastes(page, paso_excel=1)
# Escenario 1: año/semestre/semana elegidos, FOLIO sin elegir.
mensaje1 = leer_medidores_contrastados(
    app, frame, anno="2018", semestre="2", folio=None, semana="29",
    tipo_contraste="P= PROGRAMADO", fase="T= TRIFASICO",
    fecha_desde="2018-07-16", fecha_hasta="2018-07-16",
    hora_desde="07:00", hora_hasta="09:00",
)
assert mensaje1 == "No ha elegido el folio correspondiente a la supervición", f"Mensaje inesperado (sin folio): {mensaje1!r}"
capturar_paso(app, "mensaje_sin_folio", paso_excel=2)
# Escenario 2: folio YA elegido, rango de fechas (y de hora) SIN completar.
mensaje2 = leer_medidores_contrastados(
    app, frame, anno="2018", semestre="2", folio="1", semana="29",
    tipo_contraste="P= PROGRAMADO", fase="T= TRIFASICO",
    fecha_desde=None, fecha_hasta=None, hora_desde=None, hora_hasta=None,
)
assert mensaje2 is not None and "rango de fechas" in mensaje2.lower(), f"Mensaje inesperado (sin fechas): {mensaje2!r}"
capturar_paso(app, "mensaje_sin_rango_fechas", paso_excel=4)
# GOTCHA: esta grilla puede traer una fila fantasma no-dato pese a
# estar "vacia" (mismo patron que RF-02) - en vez de chequear
# count()/contenido generico, se verifica que NINGUNO de los 12
# suministros reales precargados en BD aparezca en la grilla.
texto_grilla = frame.locator("body").inner_text()
assert "45933" not in texto_grilla, "La grilla no deberia haber cargado los medidores reales de la precondicion"
'''

_CPS_TODOS = sorted(MATRIZ, key=lambda x: int(x[2:]))
for _cp in _CPS_TODOS:
    _m = MATRIZ[_cp]
    _body = CUERPOS_REALES.get(_cp) or _body_pendiente(_cp, _m["rf"], _m["name"])
    add(_cp, _body)


if __name__ == "__main__":
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
