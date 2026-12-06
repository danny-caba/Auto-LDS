"""
generate_scripts.py de PR000379 - FUENTE DE VERDAD que genera los CP-0x.py.

Proyecto: Reporte Regulatorio Anexo 4 (Res. 115-2017-OS-CD) - batch bs_anexo4_osinerg lanzado por la ODT
"REPORTE PARA EL ANEXO 4 - OSINERGMIN" (Explotacion Odt, rol EXPLFACT), SIEMPRE como PROGRAMADA.
Cada caso: (1) muestra en pantalla las consultas a BD (SQL + resultado) de los datos de prueba, (2-4) lanza
la(s) ODT, espera y descarga el TXT, (5) valida las columnas contra la regla del EF/ET con una tabla verde/rojo.
Helpers/ficha tecnica: _framework/modulos/explotacion_odt.py. Datos de prueba: suministros reales de Pruebas
(periodo 2026-06) + 14 UPDATE autorizados por el usuario (04/12/2026) en cambios_reales_en_bd.json, que se
REVIERTEN con _exploracion/preparar_datos.py revertir al terminar. El batch es solo lectura.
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
import explotacion_odt as modulo_odt  # noqa: E402

PROYECTO = "PR000379"  # debe coincidir con el nombre de esta carpeta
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


HELPERS_MODULOS = fuente_modulo(modulo_odt)


HEADER_TEMPLATE = '''"""
{docstring}
"""
import html, json, os, re, shutil, struct, subprocess, sys, time, zipfile
from datetime import datetime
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
        opciones_contexto = {{"viewport": {{"width": 1600, "height": 900}}, "accept_downloads": True}}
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
            login(page, paso_excel=2)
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
CUERPOS["CP-01"] = r'''
ctx = page.context
SUMS = "105712, 399054, 604965, 666017, 594963, 1121583, 1479301, 1294465, 1150906"
datos = evidencia_bd(ctx, "Datos de origen: cliente (nombre del titular y direccion del suministro)",
    f"select numero_cliente, sector, zona, nombre, direccion from cliente where numero_cliente in ({SUMS}) order by 1",
    nota="Los 9 primeros datos corresponden a la matriz (preparados con UPDATE autorizado); 1121583, 1479301, 1294465 y 1150906 son datos reales de Pruebas.",
    paso_excel=1, nombre="bd_cliente_nombre_direccion")
evidencia_bd(ctx, "Cambios registrados en modif para el periodo (restitucion de VerficarCambiosDatosCliente)",
    f"select numero_cliente, fecha_modif, codigo_modif, dato_anterior, dato_nuevo from modif where numero_cliente in ({SUMS}) and fecha_modif >= mdy(6,1,2026) order by 1, 2",
    nota="Ninguno de los cambios del periodo es de nombre o direccion: el reporte debe partir de lo registrado en cliente.", paso_excel=1, nombre="bd_modif")
dir_1150906 = [x for x in datos if x[0] == "1150906"][0][4].rstrip()
app, f = abrir_explotacion_odt(page, paso_excel=2)
r = correr_anexo4(app, f, [dict(etiqueta="sector30_zona165", sector=30, zi=165, zf=165)], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)["sector30_zona165"]
assert r["estado"] == "BIEN" and r["reporte"], f"La ODT termino {r['estado']} sin reporte"
rep = r["reporte"]
esperados = [
    ("105712", COL_NOMBRE, "JUAN PEREZ SAC", "@ # . eliminados sin reemplazo"),
    ("399054", COL_DIRECCION, "AV LOS SAUCES 123 - SAN JUAN  2DO PISO", ". ( ) / ; eliminados; el espacio que rodeaba la / se conserva (doble)"),
    ("604965", COL_NOMBRE, "MUÑOZ ÁVILA OHIGGINS", "' eliminado; tildes y eñe se conservan"),
    ("666017", COL_NOMBRE, "LUIS HERRERA RAMOS", "´ ¨ ° sueltos eliminados"),
    ("594963", COL_NOMBRE, "PEREZGOMEZ", "tabulador suprimido sin reemplazo"),
    ("604965", COL_DIRECCION, "AVLIMA", "tabulador suprimido sin reemplazo"),
    ("399054", COL_NOMBRE, "JUAN  PEREZ", "espacios de los extremos recortados, el doble interno se conserva"),
    ("105712", COL_DIRECCION, "AV LOS OLIVOS 456", "espacios de los extremos recortados"),
    ("594963", COL_DIRECCION, "", "solo espacios -> campo vacio"),
    ("1121583", COL_NOMBRE, "URBE BIENES  RAICES SAC", "dato real: & y . eliminados, el espacio que rodeaba el & se conserva"),
    ("1479301", COL_DIRECCION, "PRIMAVERA 1153 ESQ CRISTOBAL DE PERALTA SN U", "dato real: / eliminado"),
    ("1294465", COL_DIRECCION, "MANUEL OLGUIN 1047 SECTOR N1-SOTANO URB EL D", "dato real: ° eliminado, el guion no integra el inventario"),
    ("1150906", COL_DIRECCION, dir_1150906, "dato real: espacios internos consecutivos se conservan"),
]
difs = verificar_columnas(ctx, "CP-01 - Columnas 8 (titular) y 9 (direccion) del reporte", rep, esperados, paso_excel=5, nombre="validacion_col8_col9")
assert not difs, "Limpieza incorrecta: " + " | ".join(difs)
'''

# ================================================================================================ RF-02
CUERPOS["CP-02"] = r'''
ctx = page.context
bt6 = bd("select first 1 numero_cliente from cliente where sector = 15 and zona = 20 and tarifa = 'BT6' and estado_cliente = '0' and fecha_ultima_fact >= mdy(6,1,2026) order by 1")[1][0]
SUMS = f"67155, 4027945, 4027959, 1069820, 4010772, 5367, {bt6}"
evidencia_bd(ctx, "Datos de origen: tarifa, fecha de instalacion del medidor activo (cascada) y F2 (tecni.fecha_conexion)",
    f"select c.numero_cliente, c.sector, c.zona, c.tarifa, m.fecha_prim_insta, t.fecha_conexion from cliente c, outer medid m, outer tecni t where m.numero_cliente = c.numero_cliente and m.estado = 'I' and t.numero_cliente = c.numero_cliente and c.numero_cliente in ({SUMS}) order by 1",
    nota="4027959: F2 preparada en 30/12/1949 y 5367: tarifa preparada en BT8 en cliente y en la facturacion de junio (hisfac) (UPDATE autorizado). El resto son datos reales. 01/01/2100 en F2 = sin dato.",
    paso_excel=1, nombre="bd_fechas_instalacion_f2")
app, f = abrir_explotacion_odt(page, paso_excel=2)
corr = correr_anexo4(app, f, [
    dict(etiqueta="sector7_zona30", sector=7, zi=30, zf=30),
    dict(etiqueta="sector7_zona934", sector=7, zi=934, zf=934),
    dict(etiqueta="sector18_zona36", sector=18, zi=36, zf=36),
    dict(etiqueta="sector6_zona302", sector=6, zi=302, zf=302),
    dict(etiqueta="sector15_zona20", sector=15, zi=20, zf=20),
], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)
for k, v in corr.items():
    assert v["estado"] == "BIEN" and v["reporte"], f"{k}: la ODT termino {v['estado']} sin reporte"
rep = {}
for v in corr.values():
    rep.update(v["reporte"])
esperados = [
    ("67155", COL_FECHA_INST, "16/08/1950", "fecha registrada 1950 (>= 1950): se publica tal cual, sin F2"),
    ("4027945", COL_FECHA_INST, "16/04/2005", "fecha registrada < 1950: se publica F2"),
    ("4027959", COL_FECHA_INST, "30/12/1949", "fecha < 1950 y F2 tambien < 1950: F2 se publica sin importar su anio"),
    ("1069820", COL_FECHA_INST, "14/03/1994", "fecha registrada anio 0205 (< 1950): se publica F2"),
    ("4010772", COL_FECHA_INST, "", "fecha < 1950 y F2 nula: campo vacio, suministro se mantiene"),
    ("5367", COL_FECHA_INST, "", "BT8: siempre vacia, sin consultar F2"),
    (bt6, COL_FECHA_INST, "", "BT6: siempre vacia, sin consultar F2"),
]
difs = verificar_columnas(ctx, "CP-02 - Columna 10 (fecha de instalacion)", rep, esperados, paso_excel=5, nombre="validacion_col10")
bt6_mal = [k for k, v in corr["sector15_zona20"]["reporte"].items() if col(v, COL_FECHA_INST).strip()]
print(f"  BT6 de la zona 15/20 con fecha publicada: {len(bt6_mal)} de {len(corr['sector15_zona20']['reporte'])}")
assert not difs, "Fecha de instalacion incorrecta: " + " | ".join(difs)
'''

CUERPOS["CP-03"] = r'''
ctx = page.context
evidencia_bd(ctx, "Datos de origen: tarifa y clave de tarifa de la facturacion del periodo (hisfac 2026-06)",
    "select numero_cliente, corr_facturacion, fecha_facturacion, tarifa, categoria, clave_tarifa from hisfac where numero_cliente in (1437500, 4000462, 105712, 720255) and fecha_facturacion >= mdy(6,1,2026) and fecha_facturacion < mdy(7,1,2026) order by 1",
    nota="4000462 y 720255: clave preparada en 0000 (UPDATE autorizado) para el escenario sin codigo vigente.", paso_excel=1, nombre="bd_hisfac_claves")
evidencia_bd(ctx, "Catalogo vigente fac_numero_tarifa (BT5F y BT5A)",
    "select numero_tarifa, tarifa, categoria, clave_tarifa, valor_minimo, valor_maximo, ind_activo, fecha_activacion, fecha_desactivac from fac_numero_tarifa where tarifa in ('BT5F', 'BT5A') order by tarifa, clave_tarifa, numero_tarifa",
    nota="BT5F clave 0027 -> 87 (categoria T, rango completo); BT5F clave 0000 sin codigo; BT5A clave 0023 -> 28; BT5A clave 0000 (13) desactivada desde 2023.",
    paso_excel=1, nombre="bd_catalogo_tarifas")
app, f = abrir_explotacion_odt(page, paso_excel=2)
corr = correr_anexo4(app, f, [
    dict(etiqueta="sector30_zona150", sector=30, zi=150, zf=150),
    dict(etiqueta="sector30_zona99", sector=30, zi=99, zf=99),
    dict(etiqueta="sector30_zona165", sector=30, zi=165, zf=165),
], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)
rep = {}
for k, v in corr.items():
    assert v["estado"] == "BIEN" and v["reporte"], f"{k}: la ODT termino {v['estado']} sin reporte"
    rep.update(v["reporte"])
esperados = [
    ("1437500", COL_TARIFA, "87", "BT5F clave 0027: codigo del catalogo vigente"),
    ("4000462", COL_TARIFA, "", "BT5F clave 0000: sin codigo -> vacio, sin asignar 87 fijo"),
    ("105712", COL_TARIFA, "28", "BT5A clave 0023: comportamiento habitual"),
    ("720255", COL_TARIFA, "", "BT5A clave 0000: sin codigo -> vacio"),
]
difs = verificar_columnas(ctx, "CP-03 - Columna 5 (codigo de tarifa)", rep, esperados, paso_excel=5, nombre="validacion_col5", recortar=True,
    nota="La columna 5 conserva su longitud fija de 2 caracteres (ET 4.3.1): el campo vacio se publica como 2 espacios, igual que los demas campos vacios del layout (col 21 y 22).")
assert not difs, "Codigo de tarifa incorrecto: " + " | ".join(difs)
'''

# ================================================================================================ RF-04
CUERPOS["CP-04"] = r'''
ctx = page.context
casos = [(741235, "seis facturaciones N mas recientes; las mas antiguas no se consideran"),
         (538455, "facturaciones con clave distinta de N excluidas"),
         (1606212, "corte por cambio de tarifa base: solo las anteriores a la interrupcion"),
         (2335215, "menos de seis facturaciones N: divisor = cantidad usada")]
esp = {}
for nc, regla in casos:
    esp[nc] = evidencia_calculo(ctx, nc, paso_excel=1, nota=regla)
app, f = abrir_explotacion_odt(page, paso_excel=2)
corr = correr_anexo4(app, f, [
    dict(etiqueta="sector30_zona165", sector=30, zi=165, zf=165),
    dict(etiqueta="sector7_zona733", sector=7, zi=733, zf=733),
], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)
rep = {}
for k, v in corr.items():
    assert v["estado"] == "BIEN" and v["reporte"], f"{k}: la ODT termino {v['estado']} sin reporte"
    rep.update(v["reporte"])
esperados = [(str(nc), COL_PROMEDIO, esp[nc]["c17"], f"{regla} (n={esp[nc]['n']}, suma {esp[nc]['total']})") for nc, regla in casos]
difs = verificar_columnas(ctx, "CP-04 - Columna 17 (consumo promedio historico) vs calculo manual", rep, esperados, paso_excel=5, nombre="validacion_col17")
assert esp[1606212]["corte"] is not None and esp[1606212]["n"] < 6, "1606212 ya no presenta el corte por tarifa base"
assert esp[2335215]["n"] < 6, "2335215 ya no tiene menos de seis facturaciones N"
assert not difs, "Promedio historico incorrecto: " + " | ".join(difs)
'''

CUERPOS["CP-05"] = r'''
ctx = page.context
evidencia_bd(ctx, "Datos de origen: sector, zona, tarifa e indicador de remarcadores",
    "select numero_cliente, sector, zona, tarifa, tiene_remarcadores, estado_cliente, fecha_ultima_fact from cliente where numero_cliente in (1271921, 4024986, 1992819, 1992820) order by 1",
    paso_excel=1, nombre="bd_sectores_remarcadores")
otros = bd("select first 1 numero_cliente from cliente where sector = 3 and zona = 13 and tarifa <> 'BT5CA' and tiene_remarcadores = 'N' and estado_cliente = '0' and fecha_ultima_fact >= mdy(6,1,2026) order by 1")[1][0]
app, f = abrir_explotacion_odt(page, paso_excel=2)
corr = correr_anexo4(app, f, [
    dict(etiqueta="sector20_zona225", sector=20, zi=225, zf=225, descargar_siempre=True),
    dict(etiqueta="sector33_zona25", sector=33, zi=25, zf=25, descargar_siempre=True),
    dict(etiqueta="sector0_zona25", sector=0, zi=25, zf=25, timeout_s=3000),
    dict(etiqueta="sector0_zona225", sector=0, zi=225, zf=225, timeout_s=3000),
    dict(etiqueta="sector3_zona13_N", sector=3, zi=13, zf=13),
    dict(etiqueta="sector3_zona13_S_alumbrado", sector=3, zi=13, zf=13, proceso=PROC_ALUMBRADO),
], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)
for k in ("sector20_zona225", "sector33_zona25"):
    log = ver_log_orden(app, f, corr[k]["orden"], paso_excel=4)
    print(f"  {k}: estado={corr[k]['estado']} filas={len(corr[k]['reporte']) if corr[k]['reporte'] is not None else 'sin archivo'} log={log[-300:]!r}")
for k in ("sector0_zona25", "sector0_zona225", "sector3_zona13_N", "sector3_zona13_S_alumbrado"):
    assert corr[k]["estado"] == "BIEN" and corr[k]["reporte"] is not None, f"{k}: la ODT termino {corr[k]['estado']} sin reporte"
r20, r33 = corr["sector20_zona225"]["reporte"] or {}, corr["sector33_zona25"]["reporte"] or {}
rN, rS = corr["sector3_zona13_N"]["reporte"], corr["sector3_zona13_S_alumbrado"]["reporte"]
filas, marcas = [], {}
def fila(desc, ok, obtenido):
    marcas[(len(filas), 2)] = marcas[(len(filas), 3)] = "ok" if ok else "error"
    filas.append([desc, "", obtenido, "OK" if ok else "NO OK"])
fila("Ejecucion individual sector 20: no genera reporte del sector", len(r20) == 0, f"{corr['sector20_zona225']['estado']} / {len(r20)} fila(s)")
fila("Ejecucion individual sector 33: no genera reporte del sector", len(r33) == 0, f"{corr['sector33_zona25']['estado']} / {len(r33)} fila(s)")
fila("Sector 0 zona 25: 4024986 (sector 33) no aparece", "4024986" not in corr["sector0_zona25"]["reporte"], f"{len(corr['sector0_zona25']['reporte'])} fila(s)")
fila("Sector 0 zona 225: 1271921 (sector 20) no aparece", "1271921" not in corr["sector0_zona225"]["reporte"], f"{len(corr['sector0_zona225']['reporte'])} fila(s)")
fila("Indicador N: 1992819 con remarcadores S no se publica", "1992819" not in rN, "no publicado" if "1992819" not in rN else "PUBLICADO")
fila("Indicador N: 1992820 BT5CA no se publica", "1992820" not in rN, "no publicado" if "1992820" not in rN else "PUBLICADO")
fila(f"Indicador N: {otros} (no BT5CA, sin remarcadores) se publica", otros in rN, "publicado" if otros in rN else "NO publicado")
fila("Indicador S: 1992820 BT5CA se publica con col 17 = 0.00 y col 18 = 0.00", "1992820" in rS and col(rS["1992820"], COL_PROMEDIO) == "0.00" and col(rS["1992820"], COL_PORCENTAJE) == "0.00",
     f"col17={col(rS['1992820'], COL_PROMEDIO)!r} col18={col(rS['1992820'], COL_PORCENTAJE)!r}" if "1992820" in rS else "NO publicado")
fila("Indicador S: 1992819 con remarcadores S no se publica", "1992819" not in rS, "no publicado" if "1992819" not in rS else "PUBLICADO")
fila(f"Indicador S: {otros} (no BT5CA) no se publica", otros not in rS, "no publicado" if otros not in rS else "PUBLICADO")
tarifas_S = [x[1].strip() for x in bd("select numero_cliente, tarifa from cliente where numero_cliente in (" + ", ".join(rS) + ")")[1:]] if rS else []
fila("Indicador S: todos los publicados son BT5CA (tarifa consultada en cliente)", bool(rS) and set(tarifas_S) == {"BT5CA"}, f"{len(rS)} fila(s): {sorted(set(tarifas_S))}")
pg = mostrar_tabla(ctx, "CP-05 - Exclusiones del reporte y del calculo historico", ["Verificacion", "", "Obtenido", "Resultado"], filas, marcas,
    franja_txt=f"Exclusiones: {sum(1 for x in filas if x[3] == 'OK')} de {len(filas)} verificaciones cumplen lo esperado" + ("" if all(x[3] == "OK" for x in filas) else " - HAY DIFERENCIAS"),
    franja_color=VERDE if all(x[3] == "OK" for x in filas) else ROJO)
capturar_paso(pg, "validacion_exclusiones", paso_excel=5)
pg.close()
malos = [x[0] for x in filas if x[3] != "OK"]
assert not malos, "Exclusiones incorrectas: " + " | ".join(malos)
'''

CUERPOS["CP-06"] = r'''
ctx = page.context
casos = [(2367188, "primera facturacion (correlativo 1), sin historial previo"),
         (2367209, "facturacion previa solo con clave distinta de N")]
esp = {nc: evidencia_calculo(ctx, nc, paso_excel=1, nota=regla) for nc, regla in casos}
app, f = abrir_explotacion_odt(page, paso_excel=2)
r = correr_anexo4(app, f, [dict(etiqueta="sector11_zona730", sector=11, zi=730, zf=730)], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)["sector11_zona730"]
assert r["estado"] == "BIEN" and r["reporte"], f"La ODT termino {r['estado']} sin reporte"
esperados = []
for nc, regla in casos:
    assert esp[nc]["n"] == 0, f"{nc} ya tiene facturaciones normales previas"
    esperados += [(str(nc), COL_PROMEDIO, "0.00", regla), (str(nc), COL_PORCENTAJE, "0.00", regla)]
difs = verificar_columnas(ctx, "CP-06 - Columnas 17 y 18 sin facturaciones normales previas", r["reporte"], esperados, paso_excel=5, nombre="validacion_col17_col18")
assert not difs, "Ausencia de consumos normales mal tratada: " + " | ".join(difs)
'''

# ================================================================================================ RF-05
CUERPOS["CP-07"] = r'''
ctx = page.context
casos = [(922890, "consumo actual mayor al promedio: porcentaje positivo con dos decimales"),
         (741537, "el consumo HP actual no interviene en el consumo actual (col 16)"),
         (741235, "variacion negativa -> 0.00"),
         (2367188, "promedio historico 0 -> 0.00"),
         (922539, "consumo actual = -1 (centinela, preparado con UPDATE) -> col 16 vacia, col 18 0.00")]
esp = {nc: evidencia_calculo(ctx, nc, paso_excel=1, nota=regla) for nc, regla in casos}
evidencia_bd(ctx, "Consumo del periodo actual en hisco (activo y HP) para el calculo del porcentaje",
    "select f.numero_cliente, f.corr_facturacion, f.fecha_facturacion, h.consumo_activo, h.consumo_activo_hp from hisfac f, hisco h where h.numero_cliente = f.numero_cliente and h.corr_facturacion = f.corr_facturacion and f.numero_cliente in (922890, 741537, 741235, 2367188, 922539) and f.fecha_facturacion >= mdy(6,1,2026) and f.fecha_facturacion < mdy(7,1,2026) order by 1",
    nota="hisco.consumo_activo es NOT NULL en la BD: el escenario 'consumo nulo' no puede existir; 'sin registro en hisco' no se preparo (requiere DELETE).",
    paso_excel=1, nombre="bd_consumo_actual")
app, f = abrir_explotacion_odt(page, paso_excel=2)
corr = correr_anexo4(app, f, [
    dict(etiqueta="sector30_zona165", sector=30, zi=165, zf=165),
    dict(etiqueta="sector11_zona730", sector=11, zi=730, zf=730),
], EVIDENCIA, paso_lanzar=3, paso_esperar=4, paso_descargar=4)
rep = {}
for k, v in corr.items():
    assert v["estado"] == "BIEN" and v["reporte"], f"{k}: la ODT termino {v['estado']} sin reporte"
    rep.update(v["reporte"])
esperados = []
for nc, regla in casos:
    esperados += [(str(nc), COL_CONSUMO_ACT, esp[nc]["c16"], regla), (str(nc), COL_PROMEDIO, esp[nc]["c17"], regla), (str(nc), COL_PORCENTAJE, esp[nc]["c18"], regla)]
difs = verificar_columnas(ctx, "CP-07 - Columnas 16, 17 y 18 (consumo actual, promedio y porcentaje)", rep, esperados, paso_excel=5, nombre="validacion_col16_col18")
sin_simbolo = [k for k, v in rep.items() if "%" in col(v, COL_PORCENTAJE) or "," in col(v, COL_PORCENTAJE)]
assert not sin_simbolo, f"Porcentaje con simbolo o separador de miles: {sin_simbolo[:5]}"
assert esp[922890]["c18"] != "0.00", "922890 ya no tiene porcentaje positivo"
assert not difs, "Porcentaje de incremento incorrecto: " + " | ".join(difs)
'''

for _cp in ("CP-01", "CP-02", "CP-03", "CP-04", "CP-05", "CP-06", "CP-07"):
    add(_cp, CUERPOS[_cp])


if __name__ == "__main__":
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
        print("generado", c["cp"])
