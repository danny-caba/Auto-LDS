"""
generar_word_detallado.py - Word de EVIDENCIA DETALLADA por caso (PR000349-SP19-IT2, Mantenimiento de conexion).

Arma CPxxx/CPxxx_Evidencia-Detallada.docx desde lo ya existente: capturas de la carpeta del caso (anotadas en vivo),
datos de la matriz y verificaciones/observaciones del log reportes/logs/CPxxx.log. No ejecuta nada contra la aplicacion
ni la BD, ni importa CPxxx.py (su rmtree borraria la evidencia).
Uso:  python generar_word_detallado.py [CP001 ...]   (sin argumentos: todos los casos OK del ultimo consolidado)
"""
import json, re, sys, glob, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_framework"))
from word_detallado import Doc, par, run, tabla

RAIZ = Path(__file__).resolve().parent
try:
    from informix_db import query as _q
except Exception:  # sin BD el Word se arma igual, sin la seccion de consultas
    _q = None
MATRIZ = json.load(open(RAIZ / "matriz_casos.json", encoding="utf-8"))
RFN = json.load(open(RAIZ / "rf_nombres.json", encoding="utf-8"))
ESTADO = {}
_rep = sorted(glob.glob(str(RAIZ / "reportes" / "reporte_consolidado_*.json")))
if _rep:
    ESTADO = {x["cp"]: x["resultado"] for x in json.load(open(_rep[-1], encoding="utf-8"))["detalle"]}
DECLINADOS = json.load(open(RAIZ / "casos_declinados.json", encoding="utf-8")) if (RAIZ / "casos_declinados.json").exists() else {}
FALLIDOS = json.load(open(RAIZ / "casos_fallidos_confirmados.json", encoding="utf-8")) if (RAIZ / "casos_fallidos_confirmados.json").exists() else {}


def humanizar(d):
    t = d.replace("_", " ").strip()
    return t[:1].upper() + t[1:]


def leer_log(cp):
    f = RAIZ / "reportes" / "logs" / f"{cp}.log"
    ver, obs = [], []
    if f.exists():
        for l in f.read_text(encoding="utf-8", errors="replace").splitlines():
            s = l.strip()
            if s.startswith("[OK]") or s.startswith("[NO CUMPLE]"):
                ver.append(s)
            elif s.startswith("OBSERVACION"):
                obs.append(s)
    return ver, obs


def _fmt(v):
    if v is None:
        return ""
    t = str(v).strip()
    return t[:19] if len(t) > 19 and t[:2] == "20" else t[:60]


def traza_log(cp):
    """Todas las lineas del log que no son verificaciones ni traceback: datos usados, requests, responses, contadores."""
    f = RAIZ / "reportes" / "logs" / f"{cp}.log"
    out = []
    if f.exists():
        for l in f.read_text(encoding="utf-8", errors="replace").splitlines():
            s_ = l.rstrip()
            if s_.startswith("Traceback"):
                break
            if not s_.strip() or s_.strip().startswith(("[OK]", "[NO CUMPLE]", "[FALLO]", "(aviso)")):
                continue
            out.append(s_.strip())
    return out


def numeros_del_caso(cp, m):
    txt = " ".join(traza_log(cp)) + " " + m["datos"] + " " + m["pasos"]
    nums = []
    for n in re.findall(r"(?<!\d)(\d{6,7})(?!\d)", txt):
        if n not in nums and not n.startswith("000"):
            nums.append(n)
    return nums[:8]


COLS = ("numero_cliente, nro_solicitud, secuencia, estado, tipo_mant, supervisor, motivo_fin, fecha_asignacion, "
        "aud_ing_rol, aud_ing_fec, aud_mod_rol, aud_mod_fec, aud_asg_rol, aud_asg_fec, aud_ejc_rol, aud_ejc_fec, aud_dev_rol, aud_dev_fec, aud_trf_rol, aud_trf_fec")


def consultas_bd(cp, m):
    """Consultas de SOLO LECTURA: estado actual (con campos de auditoria) de los numeros citados por el caso."""
    if _q is None:
        return []
    nums = numeros_del_caso(cp, m)
    if not nums:
        return []
    lst = ",".join(f"'{n}'" for n in nums)
    res = []
    qs = [
        ("Estado y auditoría de los suministros citados por el caso (como suministro)",
         f"select {COLS} from pr_mant_conexion where nro_empresa = 7 and numero_cliente in ({','.join(nums)}) order by nro_solicitud, numero_cliente, secuencia"),
        ("Cantidad de suministros por estado en las solicitudes citadas",
         f"select nro_solicitud, estado, count(*) as cantidad from pr_mant_conexion where nro_empresa = 7 and nro_solicitud in ({lst}) group by 1, 2 order by 1, 2"),
    ]
    for tit, sql in qs:
        try:
            filas, cab = _q(sql, base="clientes")
            res.append((tit, sql, cab, [[_fmt(v) for v in r] for r in filas], None))
        except Exception as e:
            res.append((tit, sql, [], [], str(e)[:200]))
    return res


def armar(cp):
    carpeta = RAIZ / cp
    m = MATRIZ[cp]
    fall = FALLIDOS.get(cp)
    pngs = sorted(carpeta.glob(f"{cp}_[0-9][0-9]_*.png"))
    assert pngs, f"{cp}: sin capturas"
    ver, obs = leer_log(cp)
    dec = DECLINADOS.get(cp)
    noOK = bool(ESTADO.get(cp) and ESTADO[cp] != "OK") or bool(fall) or bool(dec)
    resultado = (("NO APLICA según desarrollo - hallazgo " + dec["hallazgo"], "2E75B6") if dec else ("FALLIDO - hallazgo " + fall["hallazgo"], "C00000") if fall else
                 ("NO OK - pendiente de validación de QA (FALLIDO / BLOQUEADO / OK)", "C55A11")) if noOK else ("OK - el comportamiento coincide con lo esperado", "1E7E34")
    corrida = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p in pngs)).strftime("%d/%m/%Y %H:%M")
    d = Doc()
    d.add(par(f"{cp} - {m['name']}", "Title"))
    d.add(par(runs=run("Evidencia detallada  |  PR000349-SP19-IT2 - Mantenimiento de conexión (Iteración 2)", i=True, color="595959")))
    d.add(tabla([
        ["RF / CU", f"{m['rf']} - {RFN[m['rf']]['nombre']}  /  {m['cu']}"],
        ["Descripción", m["desc"]],
        ["Precondición", m["precond"]],
        ["Ambiente / usuario", f"Web LDS - Pruebas  |  DCABA_DW  |  {RFN[m['rf']]['ventana']}"],
        ["Última corrida", corrida],
        ["Resultado", resultado],
    ], [2200, 8000], cabecera=False))

    d.add(par("1. Objetivo y datos de prueba", "Heading1"))
    d.add(par(runs=run("Objetivo: ", b=True) + run(m["desc"])))
    d.add(par(runs=run("Datos de prueba (matriz)", b=True), keep=True))
    for l in m["datos"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Pasos de la matriz", b=True), keep=True))
    for l in m["pasos"].splitlines():
        if l.strip():
            d.add(par(runs=run(l.strip()), ind=360))
    d.add(par(runs=run("Resultado esperado (matriz)", b=True), keep=True))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Nota: ", b=True, color="2E75B6") + run("las capturas se tomaron con anotaciones en vivo (recuadros numerados sobre la pantalla y franja inferior con el texto del paso).", i=True, size=19)))

    d.add(par("2. Evidencia paso a paso", "Heading1"))
    err = carpeta / f"{cp}_error.png"
    if err.exists() and err not in pngs:
        pngs = pngs + [err]
    for n, p in enumerate(pngs, 1):
        desc = p.stem.split("_", 2)[2] if p.name != err.name else "error_al_cerrar_el_caso_captura_automatica_del_fallo"
        d.add(par(runs=run(f"Captura {n}: ", b=True, color="1F4E78") + run(humanizar(desc)), keep=True))
        d.imagen(p)

    anot = sorted((carpeta / "anotadas").glob("*.png"))
    if anot:
        d.add(par("Capturas anotadas del hallazgo", "Heading2"))
        d.add(par(runs=run("Recuadro rojo sobre el aviso o elemento con el error; la franja blanca inferior indica lo obtenido y lo esperado según la matriz.", i=True, size=19)))
        for n, p in enumerate(anot, 1):
            d.add(par(runs=run(f"Anotada {n}: ", b=True, color="C00000") + run(humanizar(p.stem.split("_", 2)[2])), keep=True))
            d.imagen(p)

    k = 3
    d.add(par(f"{k}. Verificaciones automáticas del caso", "Heading1"))
    d.add(par(runs=run("Resultado de cada verificación registrada por el script en la última corrida (reportes/logs/%s.log)." % cp, i=True, size=19)))
    if ver:
        d.add(tabla([["Resultado", "Verificación"]] + [[(v.split("]")[0] + "]", "1E7E34" if v.startswith("[OK]") else "C00000"), v.split("]", 1)[1].strip()] for v in ver], [1400, 8800]))
    else:
        d.add(par(runs=run("El log no registra verificaciones individuales.", i=True)))
    if obs:
        d.add(par("Observaciones", "Heading2"))
        for o in obs:
            d.add(par(runs=run(o.replace("OBSERVACION:", "").strip()), ind=360))
    if noOK:
        k += 1
        d.add(par(f"{k}. Diferencias frente a lo esperado", "Heading1"))
        malas = [v for v in ver if not v.startswith("[OK]")]
        if malas:
            d.add(tabla([["Verificación no cumplida", "Lo observado (entre paréntesis en el log)"]] + [
                [v.split("]", 1)[1].strip().split(" (se vio")[0].split(" (HTTP")[0], (v.split("(", 1)[1].rstrip(")") if "(" in v else "ver captura de error y traza")] for v in malas], [5200, 5000]))
        else:
            d.add(par(runs=run("El caso terminó sin verificación explícita fallida (ver traza y captura de error).", i=True)))
        d.add(par("Resultado esperado (matriz)", "Heading2"))
        for l in m["esperado"].splitlines():
            d.add(par(runs=run(l), ind=360))
        traza = traza_log(cp)
        k += 1
        d.add(par(f"{k}. Traza de la corrida (datos enviados, respuestas del servicio, contadores)", "Heading1"))
        d.add(par(runs=run("Texto íntegro del log del caso, sin las verificaciones ya listadas arriba. Incluye las solicitudes enviadas al servidor y sus respuestas HTTP.", i=True, size=19)))
        for l in traza:
            d.add(par(runs=run(l[:1500], size=17, color="1F4E78"), ind=360))
        if not traza:
            d.add(par(runs=run("Sin líneas adicionales en el log.", i=True)))
        k += 1
        d.add(par(f"{k}. Consultas a la base de datos (solo lectura, ejecutadas al armar este documento)", "Heading1"))
        d.add(par(runs=run("Estado actual en BD Informix (Pruebas, base clientes, tabla pr_mant_conexion, empresa 7) de los números que cita el caso, con los campos de auditoría de alta, modificación, asignación, ejecución, devolución y transferencia. Es el estado posterior a todas las corridas de IT2, no el instante de la corrida.", i=True, size=19)))
        cons = consultas_bd(cp, m)
        if not cons:
            d.add(par(runs=run("El caso no cita suministros ni solicitudes concretos, o no hay conexión a la BD.", i=True)))
        for i, (tit, sql, cab, filas, error) in enumerate(cons, 1):
            d.add(par(f"Consulta {i}: {tit}", "Heading2"))
            d.add(par(runs=run(f"{len(filas)} fila(s)", i=True, size=18, color="595959"), keep=True))
            d.add(par(runs=run(sql, size=16, color="1F4E78"), ind=360, keep=True))
            if error:
                d.add(par(runs=run("Error: " + error, color="C00000")))
            elif filas:
                nc = len(cab)
                if nc > 8:  # tabla ancha: una tabla por fila (campo/valor) para que sea legible
                    for fl in filas[:12]:
                        d.add(tabla([["Campo", "Valor"]] + [[c, v] for c, v in zip(cab, fl) if v != ""], [3000, 7200]))
                    if len(filas) > 12:
                        d.add(par(runs=run(f"Se muestran 12 de {len(filas)} filas.", i=True, size=18)))
                else:
                    d.add(tabla([cab] + filas[:40], [10200 // nc] * nc))
            else:
                d.add(par(runs=run("La consulta no devuelve filas.", i=True)))
        cambios = [c for c in json.load(open(RAIZ / "cambios_reales_en_bd.json", encoding="utf-8")) if cp in c["caso"]]
        if cambios:
            d.add(par("Cambios reales hechos por este caso en la BD", "Heading2"))
            for c in cambios:
                d.add(par(runs=run(f"{c['fecha']}: {c['cambio']} (autorizado: {c['autorizado']})"), ind=360))
        k += 1
    k += 1
    d.add(par(f"{k}. Resultado esperado y conclusión", "Heading1"))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    nok = sum(v.startswith('[OK]') for v in ver)
    if dec:
        txt = f"hallazgo {dec['hallazgo']} NO APLICA según desarrollo. {dec['motivo']} Fuente: {dec['referencia']}."
    elif fall:
        txt = f"el caso NO cumple lo esperado: ver hallazgo {fall['hallazgo']}."
    elif noOK:
        txt = f"el caso NO cumple lo esperado en {len(ver) - nok} de {len(ver)} verificaciones; queda como NO OK a la espera de que QA lo clasifique."
    else:
        txt = f"el caso cumple lo esperado: {nok} de {len(ver)} verificaciones OK."
    d.add(par(runs=run("Conclusión: ", b=True, color=("2E75B6" if dec else "C00000" if fall else "C55A11" if noOK else "1E7E34")) + run(txt)))
    destino = carpeta / f"{cp}_Evidencia-Detallada.docx"
    d.guardar(destino)
    print(f"{destino.name}: {len(pngs)} capturas, {len(ver)} verificaciones, {'NO OK' if noOK else 'OK'}, {destino.stat().st_size // 1024} KB")


if __name__ == "__main__":
    if sys.argv[1:] == ["--no-ok"]:
        lista = sorted(c for c, r in ESTADO.items() if r not in ("OK", "SIN CORRER") and (RAIZ / c).exists())
    elif sys.argv[1:]:
        lista = sys.argv[1:]
    else:
        rep = json.load(open(sorted(glob.glob(str(RAIZ / "reportes" / "reporte_consolidado_*.json")))[-1], encoding="utf-8"))
        lista = [x["cp"] for x in rep["detalle"] if x["resultado"] == "OK"]  # --no-ok: los NO OK con todo el detalle
    for cp in lista:
        armar(cp)
