"""
generar_reporte_excel.py (GENERICO, copiar tal cual a cada proyecto -
ver NUEVO_PROYECTO_CHECKLIST.md, no hace falta editarlo por proyecto).

Genera un Excel consolidado ("Resumen" por RF + "Detalle por caso") del
ESTADO MAS RECIENTE conocido de cada CP, leyendo:
  - matriz_casos.json (para RF/CU/Nombre de cada caso)
  - todos los reportes/reporte_*.csv que dejo run_all.py (toma, para cada
    CP, el resultado del CSV mas nuevo que lo menciona - asi que corridas
    parciales despues de una corrida completa SI actualizan el estado)
  - casos_fallidos_confirmados.json, SI EXISTE en la carpeta del proyecto
    (opcional - ver metodologia abajo)

No ejecuta ningun caso de prueba - solo lee lo que ya se corrio. Si un CP
nunca aparecio en ningun CSV, queda como "SIN CORRER".

**Metodologia de 3 estados (agregada PR000335-2, 15/09/2026):** un caso
que no dio OK puede ser dos cosas MUY distintas - (a) la automatizacion
todavia no esta bien (selector viejo, falta un dato de prueba, timing) o
(b) se confirmo EN VIVO que es un defecto REAL de la app, listo para
reportar a Desarrollo. Mezclar ambas en un solo "Fallido" rojo hace que
el reporte no sirva para decidir que reportar todavia. Si existe
`casos_fallidos_confirmados.json` junto a este script (formato:
`{"CPxxx": {"motivo": "...", "fecha_verificacion": "...", "evidencia":
"..."}, ...}` - ver PR000335-2 como referencia, incluye tambien como
reproducirlo con `sesion_manual_con_red.py`), los CP que estan ahi se
muestran como "Fallido" (rojo) y el resto de los que no dieron OK se
muestran como "NO OK" (amarillo, pendiente de revisar/confirmar) en vez
de mezclarse. Sin ese archivo (default), TODO lo que no sea OK cae en
"NO OK" - un proyecto que no lo use no pierde nada, solo no tiene esa
distincion todavia.

**4to estado "DECLINADO" (agregado PR000349-SP10, 17/11/2026):** un CP
que nunca se corrio (sigue "SIN CORRER") puede ser, igual, un caso ya
CERRADO con una explicacion solida (ej. Desarrollo sustento por que el
rechazo esperado no es alcanzable con la sesion de prueba actual, o
confirmo que es un comportamiento intencional) - mezclarlo con el resto
de "SIN CORRER" (que en general SI son trabajo pendiente) hace perder
esa distincion en el reporte. Si existe `casos_declinados.json` junto a
este script (mismo formato que `casos_fallidos_confirmados.json`:
`{"CPxxx": {"motivo": "...", "fecha_verificacion": "...",
"referencia": "..."}, ...}`, opcional), los CP que estan ahi y nunca
corrieron se muestran como "DECLINADO" (azul claro) en el Detalle por
caso, con su motivo visible - sin afectar los conteos/porcentajes del
resumen por RF (siguen contando como "sin correr" ahi, solo cambia la
etiqueta+motivo en el detalle).

Uso:
    .venv\\Scripts\\python.exe generar_reporte_excel.py
"""
import csv
import json
import re
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE = Path(__file__).resolve().parent
MATRIZ = json.loads((BASE / "matriz_casos.json").read_text(encoding="utf-8"))
REPORTES_DIR = BASE / "reportes"
CASOS_FALLIDOS_PATH = BASE / "casos_fallidos_confirmados.json"
CASOS_DECLINADOS_PATH = BASE / "casos_declinados.json"
CASOS_BLOQUEADOS_PATH = BASE / "casos_bloqueados.json"
CASOS_PARCIALES_PATH = BASE / "casos_parciales.json"
CASOS_CONSULTA_PATH = BASE / "casos_en_consulta.json"
RF_NOMBRES_PATH = BASE / "rf_nombres.json"

VERDE = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
ROJO = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
AMARILLO = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
GRIS_CLARO = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
AZUL_CLARO = PatternFill(start_color="EAF1F8", end_color="EAF1F8", fill_type="solid")
NARANJA = PatternFill(start_color="F8CBAD", end_color="F8CBAD", fill_type="solid")
AZUL_HEADER = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
GRIS_RF = PatternFill(start_color="D9D9D9", end_color="D9D9D9", fill_type="solid")
FUENTE_HEADER = Font(color="FFFFFF", bold=True)
FUENTE_RF = Font(bold=True)
BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)

_PATRON_TIMESTAMP = re.compile(r"reporte_(\d{8}_\d{6})\.csv$")


def cargar_casos_fallidos_confirmados():
    """CP -> dict(motivo, fecha_verificacion, evidencia) para los casos
    verificados EN VIVO como defecto real (no bug de automatizacion).
    Devuelve {} si el archivo no existe en este proyecto (opcional)."""
    if not CASOS_FALLIDOS_PATH.exists():
        return {}
    datos = json.loads(CASOS_FALLIDOS_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def _hallazgos(info):
    """Hallazgo principal + adicionales de un caso Fallido confirmado, ej. 'H010, H006'."""
    hs = [info.get("hallazgo")] + list(info.get("hallazgos_adicionales", []))
    return ", ".join(h for h in hs if h)


def cargar_casos_declinados():
    """CP -> dict(motivo, fecha_verificacion, referencia) para los casos
    que NUNCA se corrieron pero ya quedaron cerrados con una
    explicacion solida (ej. sustentada por Desarrollo). Devuelve {} si
    el archivo no existe en este proyecto (opcional)."""
    if not CASOS_DECLINADOS_PATH.exists():
        return {}
    datos = json.loads(CASOS_DECLINADOS_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def cargar_casos_bloqueados():
    """CP -> dict(motivo, hallazgo, fecha_verificacion) para los casos que NO se pueden
    correr porque un hallazgo de OTRO caso los bloquea (ej. el alta no graba y el caso
    necesita suministros ingresados). Se muestran como "BLOQUEADO" con su motivo y el
    hallazgo que los bloquea; en el resumen se cuentan en su propia columna "Bloqueado".
    Devuelve {} si casos_bloqueados.json no existe (opcional)."""
    if not CASOS_BLOQUEADOS_PATH.exists():
        return {}
    datos = json.loads(CASOS_BLOQUEADOS_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def cargar_casos_parciales():
    """CP -> dict(motivo) de los casos OK en lo ejecutado pero con pasos de la matriz no ejecutables.
    Se muestran como "OK PARCIAL" y se cuentan en su propia columna (no suman a "OK"). {} si no existe el archivo."""
    if not CASOS_PARCIALES_PATH.exists():
        return {}
    datos = json.loads(CASOS_PARCIALES_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def cargar_casos_en_consulta():
    """CP -> dict(motivo) de los casos NO OK cuya diferencia con la matriz se consulta a Desarrollo/QA antes de decidir si es defecto.
    Se muestran como "EN CONSULTA" y se cuentan en su propia columna. {} si no existe el archivo."""
    if not CASOS_CONSULTA_PATH.exists():
        return {}
    datos = json.loads(CASOS_CONSULTA_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def cargar_rf_nombres():
    """RF -> dict(nombre, ventana) con el nombre descriptivo del RF y el
    titulo real de la ventana/pantalla que implementa (confirmado en
    vivo durante la automatizacion). Devuelve {} si rf_nombres.json no
    existe en este proyecto (opcional, no rompe proyectos que no lo
    tengan)."""
    if not RF_NOMBRES_PATH.exists():
        return {}
    return json.loads(RF_NOMBRES_PATH.read_text(encoding="utf-8"))


def _normalizar_resultado(texto, cp, confirmados):
    t = (texto or "").strip().upper()
    if t == "OK":
        return "OK"
    if t in ("FALLO", "FALLIDO"):
        return "FALLIDO" if cp in confirmados else "NO OK"
    if t == "TIMEOUT":
        return "TIMEOUT"
    return t or "?"


def recolectar_resultados(confirmados):
    """Recorre todos los reporte_*.csv en orden cronologico (por el
    timestamp del nombre de archivo) y se queda con el ULTIMO resultado
    visto de cada CP - asi una corrida parcial mas reciente pisa a una
    corrida completa mas vieja para esos CP puntuales."""
    csvs = sorted(
        REPORTES_DIR.glob("reporte_*.csv"),
        key=lambda p: _PATRON_TIMESTAMP.search(p.name).group(1) if _PATRON_TIMESTAMP.search(p.name) else "",
    )
    resultados = {}  # cp -> (resultado, detalle, archivo_origen, timestamp)
    for ruta in csvs:
        m = _PATRON_TIMESTAMP.search(ruta.name)
        ts = m.group(1) if m else ""
        try:
            with open(ruta, encoding="utf-8-sig", newline="") as f:
                for fila in csv.DictReader(f, delimiter=";"):
                    cp = (fila.get("CP") or "").strip()
                    if not cp:
                        continue
                    resultados[cp] = (
                        _normalizar_resultado(fila.get("Resultado"), cp, confirmados),
                        (fila.get("Detalle") or "").strip(),
                        ruta.name,
                        ts,
                    )
        except Exception as e:
            print(f"  (aviso) no se pudo leer {ruta.name}: {e}")
    return resultados


def construir_datos(resultados, confirmados, rf_nombres=None, declinados=None, bloqueados=None, parciales=None, en_consulta=None):
    """Calcula el resumen por RF + detalle por caso a partir de
    `resultados` (ver recolectar_resultados()) y `confirmados` (ver
    cargar_casos_fallidos_confirmados()), en un dict plano JSON-friendly
    que tanto construir_workbook() como el webapp (server.py) consumen
    sin recalcular nada por su cuenta. `declinados` (ver
    cargar_casos_declinados()) solo afecta la ETIQUETA+motivo que se
    muestra para los CP que nunca corrieron - los conteos/porcentajes
    del resumen siguen tratandolos como "sin correr"."""
    rf_nombres = rf_nombres or {}
    declinados = declinados or {}
    bloqueados = bloqueados or {}
    parciales = parciales or {}
    en_consulta = en_consulta or {}
    conteos = {}
    for cp, v in MATRIZ.items():
        rf = v["rf"]
        estado = resultados.get(cp, ("SIN CORRER", "", "", ""))[0]
        # Un caso DECLINADO por Desarrollo cuyo ultimo resultado es "NO OK" (ej. un
        # assert que falla a proposito) se cuenta como "sin correr": el descarte
        # manda sobre el CSV (19/11/2026, CP121 de PR000349-SP10).
        if cp in declinados and estado == "NO OK":
            estado = "SIN CORRER"
        # Un caso sin correr (o NO OK por revisar) bloqueado por el hallazgo de otro caso
        # (casos_bloqueados.json) se cuenta aparte en el resumen (02/12/2026, PR000349-SP19).
        # Nunca tapa un OK ni un FALLIDO confirmado.
        if estado in ("SIN CORRER", "NO OK") and cp in bloqueados:
            estado = "BLOQUEADO"
        if estado == "OK" and cp in parciales:
            estado = "OK PARCIAL"
        if estado == "NO OK" and cp in en_consulta:
            estado = "EN CONSULTA"
        conteos.setdefault(rf, {"OK": 0, "OK PARCIAL": 0, "NO OK": 0, "FALLIDO": 0, "BLOQUEADO": 0, "EN CONSULTA": 0, "SIN CORRER": 0, "OTRO": 0})
        clave = estado if estado in ("OK", "OK PARCIAL", "NO OK", "FALLIDO", "BLOQUEADO", "EN CONSULTA", "SIN CORRER") else "OTRO"
        conteos[rf][clave] += 1

    resumen = []
    total = {"OK": 0, "OK PARCIAL": 0, "NO OK": 0, "FALLIDO": 0, "BLOQUEADO": 0, "EN CONSULTA": 0, "SIN CORRER": 0, "OTRO": 0}
    for rf in sorted(conteos):
        c = conteos[rf]
        n_total = sum(c.values())
        pct = round(c["OK"] / n_total * 100) if n_total else None
        info_rf = rf_nombres.get(rf, {})
        resumen.append({
            "rf": rf, "nombre": info_rf.get("nombre", ""), "ventana": info_rf.get("ventana", ""),
            "ok": c["OK"], "ok_parcial": c["OK PARCIAL"], "no_ok": c["NO OK"] + c["OTRO"],
            "fallido": c["FALLIDO"], "bloqueado": c["BLOQUEADO"], "en_consulta": c["EN CONSULTA"], "sin_correr": c["SIN CORRER"],
            "total": n_total, "pct_ok": pct,
        })
        for k in total:
            total[k] += c[k]

    n_general = sum(total.values())
    pct_general = round(total["OK"] / n_general * 100) if n_general else None
    total_row = {
        "ok": total["OK"], "ok_parcial": total["OK PARCIAL"], "no_ok": total["NO OK"] + total["OTRO"],
        "fallido": total["FALLIDO"], "bloqueado": total["BLOQUEADO"], "en_consulta": total["EN CONSULTA"], "sin_correr": total["SIN CORRER"],
        "total": n_general, "pct_ok": pct_general,
    }

    detalle = []
    # Agrupado por RF (aunque los CP no sean consecutivos), luego por numero de CP
    def _clave_rf(k):
        rf = str(MATRIZ[k].get("rf", ""))
        return (int(re.sub(r"\D", "", rf) or 0), rf, int(re.sub(r"\D", "", k) or 0))
    for cp in sorted(MATRIZ, key=_clave_rf):
        v = MATRIZ[cp]
        estado, detalle_txt, archivo, ts = resultados.get(cp, ("SIN CORRER", "", "", ""))
        if cp in declinados and estado == "NO OK":
            estado = "SIN CORRER"
        ts_legible = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]} {ts[9:11]}:{ts[11:13]}" if len(ts) >= 13 else ""
        estado_mostrado = "DECLINADO" if (estado == "SIN CORRER" and cp in declinados) else estado
        if estado in ("SIN CORRER", "NO OK") and cp in bloqueados:
            estado_mostrado = "BLOQUEADO"
        if estado == "OK" and cp in parciales:
            estado_mostrado = "OK PARCIAL"
        if estado == "NO OK" and cp in en_consulta:
            estado_mostrado = "EN CONSULTA"
        if estado == "FALLIDO":
            motivo = confirmados.get(cp, {}).get("motivo", "")
        elif estado_mostrado == "DECLINADO":
            motivo = declinados.get(cp, {}).get("motivo", "")
        elif estado_mostrado == "BLOQUEADO":
            motivo = bloqueados.get(cp, {}).get("motivo", "")
        elif estado_mostrado == "OK PARCIAL":
            motivo = parciales.get(cp, {}).get("motivo", "")
        elif estado_mostrado == "EN CONSULTA":
            motivo = en_consulta.get(cp, {}).get("motivo", "")
        else:
            motivo = ""
        # Evidencia estandar (CPxxx/CPxxx_video.webm) o, si el caso se corrio en variantes (ej. CP028-A..D, una por rol) o con videos
        # separados con nombre propio (CPxxx/CPxxx_<rol>.webm), cualquiera de esos archivos cuenta.
        tiene_video = (BASE / cp / f"{cp}_video.webm").exists()             or any(not f.name.startswith("page@") for f in (BASE / cp).glob(f"{cp}_*.webm"))             or any(BASE.glob(f"{cp}-*/{cp}-*_video.webm"))             or any((BASE / cp).glob("*.mp4"))  # video grabado a mano (ej. prueba manual en Postman)
        tiene_word = (BASE / cp / f"{cp}_evidencia.docx").exists()             or any(BASE.glob(f"{cp}-*/{cp}-*_evidencia.docx"))
        detalle.append({
            "cp": cp, "rf": v["rf"], "cu": v.get("cu", "-"), "nombre": v["name"],
            "resultado": estado_mostrado, "ultima_corrida": ts_legible,
            "detalle": detalle_txt, "motivo_confirmado": motivo,
            "hallazgos": (_hallazgos(confirmados.get(cp, {})) if estado == "FALLIDO"
                          else _hallazgos(bloqueados.get(cp, {})) if estado_mostrado == "BLOQUEADO" else ""),
            "tiene_video": tiene_video, "tiene_word": tiene_word,
        })

    sin_correr = [cp for cp in MATRIZ if cp not in resultados]
    return {"resumen": resumen, "total": total_row, "detalle": detalle, "sin_correr": sin_correr}


def construir_workbook(datos):
    wb = Workbook()

    resumen = wb.active
    resumen.title = "Resumen"
    resumen.append(["Reporte consolidado de ejecución", "", "", "", "", ""])
    resumen["A1"].font = Font(bold=True, size=14)
    resumen.append([f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}"])
    resumen.append([])
    resumen.append(["RF", "Nombre", "Ventana", "OK", "OK parcial", "NO OK", "Fallido", "Bloqueado", "En consulta", "Sin correr", "Total", "% OK"])
    for c in resumen[4]:
        c.font = FUENTE_HEADER
        c.fill = AZUL_HEADER

    for fila_rf in datos["resumen"]:
        pct = f"{fila_rf['pct_ok']}%" if fila_rf["pct_ok"] is not None else "-"
        resumen.append([
            fila_rf["rf"], fila_rf.get("nombre", ""), fila_rf.get("ventana", ""),
            fila_rf["ok"], fila_rf.get("ok_parcial", 0), fila_rf["no_ok"], fila_rf["fallido"], fila_rf["bloqueado"], fila_rf.get("en_consulta", 0), fila_rf["sin_correr"], fila_rf["total"], pct,
        ])

    t = datos["total"]
    pct_general = f"{t['pct_ok']}%" if t["pct_ok"] is not None else "-"
    resumen.append(["TOTAL", "", "", t["ok"], t.get("ok_parcial", 0), t["no_ok"], t["fallido"], t["bloqueado"], t.get("en_consulta", 0), t["sin_correr"], t["total"], pct_general])
    for c in resumen[resumen.max_row]:
        c.font = Font(bold=True)
        c.fill = GRIS_RF

    for i, a in enumerate([10, 42, 32, 8, 8, 10, 11, 12, 8, 8], start=1):
        resumen.column_dimensions[get_column_letter(i)].width = a

    detalle = wb.create_sheet("Detalle por caso")
    detalle.append(["CP", "RF", "CU", "Nombre del caso", "Resultado", "Última corrida", "Detalle", "Hallazgos", "Motivo (Fallido/Declinado/Bloqueado)", "Video", "Word"])
    for c in detalle[1]:
        c.font = FUENTE_HEADER
        c.fill = AZUL_HEADER

    info_por_rf = {f["rf"]: f for f in datos["resumen"]}
    fila = 2
    rf_actual = None
    fill_por_estado = {"OK": VERDE, "OK PARCIAL": AMARILLO, "FALLIDO": ROJO, "NO OK": AMARILLO, "SIN CORRER": GRIS_CLARO, "DECLINADO": AZUL_CLARO, "BLOQUEADO": NARANJA, "EN CONSULTA": AZUL_CLARO}
    for d in datos["detalle"]:
        if d["rf"] != rf_actual:
            rf_actual = d["rf"]
            info = info_por_rf.get(rf_actual, {})
            partes = [rf_actual]
            if info.get("nombre"):
                partes.append(info["nombre"])
            if info.get("ventana"):
                partes.append(f"(ventana: {info['ventana']})")
            detalle.append([" - ".join(partes), "", "", "", "", "", "", "", "", "", ""])
            detalle.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=11)
            for c in detalle[fila]:
                c.fill = GRIS_RF
                c.font = FUENTE_RF
            fila += 1

        video_txt = "✓" if d.get("tiene_video") else ""
        word_txt = "✓" if d.get("tiene_word") else ""
        detalle.append([d["cp"], d["rf"], d["cu"], d["nombre"], d["resultado"], d["ultima_corrida"], d["detalle"], d.get("hallazgos", ""), d["motivo_confirmado"], video_txt, word_txt])
        celda_estado = detalle.cell(row=fila, column=5)
        celda_estado.fill = fill_por_estado.get(d["resultado"], AMARILLO)
        celda_estado.font = Font(bold=True)
        celda_estado.alignment = Alignment(horizontal="center")
        # Si el caso dio OK pero le falta video/Word, resaltarlo en amarillo -
        # es la señal de que falta re-correrlo con --video (ver incidente del
        # 15/11/2026: 104 casos OK quedaron sin video por una corrida sin ese flag).
        if d["resultado"] == "OK":
            if not d.get("tiene_video"):
                detalle.cell(row=fila, column=10).fill = AMARILLO
            if not d.get("tiene_word"):
                detalle.cell(row=fila, column=11).fill = AMARILLO
        for col in range(1, 12):
            detalle.cell(row=fila, column=col).border = BORDE
            detalle.cell(row=fila, column=col).alignment = Alignment(vertical="top", wrap_text=(col in (4, 7, 8, 9)), horizontal=("center" if col in (10, 11) else None))
        fila += 1

    for i, a in enumerate([8, 8, 8, 42, 12, 16, 60, 14, 60, 8, 8], start=1):
        detalle.column_dimensions[get_column_letter(i)].width = a
    detalle.freeze_panes = "A2"

    return wb


def main():
    confirmados = cargar_casos_fallidos_confirmados()
    declinados = cargar_casos_declinados()
    bloqueados = cargar_casos_bloqueados()
    parciales = cargar_casos_parciales()
    en_consulta = cargar_casos_en_consulta()
    rf_nombres = cargar_rf_nombres()
    resultados = recolectar_resultados(confirmados)
    datos = construir_datos(resultados, confirmados, rf_nombres, declinados, bloqueados, parciales, en_consulta)
    wb = construir_workbook(datos)

    REPORTES_DIR.mkdir(exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino_xlsx = REPORTES_DIR / f"reporte_consolidado_{marca}.xlsx"
    destino_json = REPORTES_DIR / f"reporte_consolidado_{marca}.json"
    wb.save(destino_xlsx)
    destino_json.write_text(
        json.dumps({"generado": datetime.now().isoformat(), **datos}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Reporte generado: {destino_xlsx}")
    print(f"Reporte JSON generado: {destino_json}")
    if confirmados:
        print(f"  ({len(confirmados)} caso(s) marcados como Fallido confirmado via casos_fallidos_confirmados.json)")
    if declinados:
        marcados_declinado = sum(1 for d in datos["detalle"] if d["resultado"] == "DECLINADO")
        print(f"  ({marcados_declinado} caso(s) marcados como Declinado via casos_declinados.json)")
    if bloqueados:
        n_bloq = sum(1 for d in datos["detalle"] if d["resultado"] == "BLOQUEADO")
        print(f"  ({n_bloq} caso(s) marcados como Bloqueado via casos_bloqueados.json)")
    if datos["sin_correr"]:
        print(f"  ({len(datos['sin_correr'])} caso(s) nunca aparecieron en ningun CSV: {', '.join(datos['sin_correr'])})")


if __name__ == "__main__":
    main()
