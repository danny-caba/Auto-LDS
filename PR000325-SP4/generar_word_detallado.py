"""
generar_word_detallado.py - Word de EVIDENCIA DETALLADA por caso (PR000325-SP4).

Arma CP-0XX/CP-0XX_Evidencia-Detallada.docx con las capturas del caso (anotadas en vivo) y _capturas.json (explicacion de
cada captura). No ejecuta nada contra la aplicacion ni importa CPxxx.py (su rmtree borraria la evidencia).
Uso:  python generar_word_detallado.py CP-034 [CP-035 ...]
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_framework"))
from word_detallado import Doc, par, run, tabla

RAIZ = Path(__file__).resolve().parent
MATRIZ = json.load(open(RAIZ / "matriz_casos.json", encoding="utf-8"))
RF = {
    "RF-06": "Listado de Tasas de Interés",
    "RF-07": "Listado de Precios",
    "RF-08": "Consulta de Agenda de Facturación",
}
BASICAS = {"login": "Ingreso a la plataforma", "aplicacion_abierta": "Aplicación abierta",
           "estado_final_del_caso": "Estado final del caso"}


def armar(cp):
    carpeta = RAIZ / cp
    m = MATRIZ[cp]
    pngs = sorted(carpeta.glob(f"{cp}_[0-9][0-9]_*.png"))
    assert pngs, f"{cp}: sin capturas"
    fallo = (carpeta / f"{cp}_error.png").exists()
    notas = json.load(open(carpeta / "_capturas.json", encoding="utf-8")) if (carpeta / "_capturas.json").exists() else {}
    pasos = {int(x.group(1)): l.strip() for l in m["pasos"].splitlines() if (x := re.match(r"^\s*(\d+)\.", l))}
    corrida = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p in pngs)).strftime("%d/%m/%Y %H:%M")

    det = json.load(open(carpeta / "_detalle.json", encoding="utf-8")) if (carpeta / "_detalle.json").exists() else {}
    obs = det.get("observacion", "")
    d = Doc()
    d.add(par(f"{cp} - {m['name'].strip()}", "Title"))
    d.add(par(runs=run(f"Evidencia detallada  |  PR000325-SP4  |  {m['rf']} {RF[m['rf']]}", i=True, color="595959")))
    d.add(tabla([
        ["RF / CU", f"{m['rf']} - {RF[m['rf']]}  /  {m['cu']}"],
        ["Descripción", m["desc"]],
        ["Precondición", m["precond"]],
        ["Ambiente / usuario", "Web LDS - Pruebas  |  DCABA_DW  |  Menú Interno (solo consulta; BD usada en modo lectura)"],
        ["Última corrida", corrida],
        ["Resultado", ("OK", "1E7E34") if det.get("resultado") == "OK" else ("NO CUMPLE (por confirmar)", "C00000") if fallo else ("BLOQUEADO POR DATOS (ver conclusión)", "C55A11") if det.get("estado") == "BLOQUEADO" else ("OK (con observación fuera del alcance del caso, ver conclusión)", "1E7E34") if obs.startswith("Fuera del alcance") else ("OK CON OBSERVACIÓN (ver conclusión)", "C55A11") if obs else ("OK", "1E7E34")],
    ], [2200, 8000], cabecera=False))

    d.add(par("1. Objetivo, datos y resultado esperado", "Heading1"))
    d.add(par(runs=run("Objetivo: ", b=True) + run(m["desc"])))
    d.add(par(runs=run("Resultado esperado (matriz)", b=True), keep=True))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    if det.get("datos"):
        d.add(par(runs=run("Datos usados en la prueba", b=True), keep=True))
        d.add(tabla([["Dato", "Valor"]] + det["datos"], [3200, 7000]))

    d.add(par("2. Resumen de la ejecución paso a paso", "Heading1"))
    d.add(tabla([["#", "Acción", "Esperado", "Observado", "Resultado"]]
                + [[i, a, e, o, (r, "1E7E34" if r == "Conforme" else "C55A11")] for i, (a, e, o, r) in enumerate(det.get("pasos", []), 1)], [500, 2600, 2500, 3300, 1300]))

    d.add(par("3. Consultas a la base de datos", "Heading1"))
    if not det.get("consultas"):
        d.add(par("No aplica: el caso evalúa solo la presentación de la pantalla en distintas resoluciones; no hay datos que contrastar."))
    else:
        d.add(par(runs=run("Bases Informix del ambiente de Pruebas ('clientes'; 'dbtecnica' para los datos de la cuenta). Solo consultas SELECT; no se modificó ningún dato.", i=True)))
    for i, q in enumerate(det.get("consultas", []), 1):
        d.add(par(f"Consulta {i}: {q['titulo']}", "Heading2"))
        for l in q["sql"].splitlines():
            d.add(par(runs=run(l, color="1F4E78", size=17), ind=360))
        filas = q["filas"]
        ver = filas if len(filas) <= 40 else filas[:25] + [["..."] * len(q["cabecera"])] + filas[-10:]
        d.add(par(runs=run(f"Resultado: {len(filas)} fila(s)" + (" (se muestran las primeras 25 y las últimas 10)" if len(filas) > 40 else ""), b=True), keep=True))
        d.add(tabla([q["cabecera"]] + ver, [10200 // len(q["cabecera"])] * len(q["cabecera"])))

    d.add(par("4. Cruces y comprobaciones detalladas", "Heading1"))
    for c in det.get("comparaciones", []):
        d.add(par(c["titulo"], "Heading2"))
        d.add(par(runs=run(c["resumen"], b=True, color="1F4E78")))
        filas = c["filas"]
        if len(filas) > 150:
            por = {}
            for f in filas:
                x = por.setdefault(f[0], [0, 0])
                x[0] += 1
                x[1] += f[-1] != "OK"
            d.add(par(runs=run(f"Resumen por código ({len(filas)} filas; el detalle completo está en {cp}_cruce_BD_*.xlsx, en la carpeta del caso).", i=True)))
            d.add(tabla([["Código", "Filas comparadas", "Diferencias"]] + [[k, v[0], v[1]] for k, v in por.items()], [3400, 3400, 3400]))
        else:
            d.add(tabla([c["cabecera"]] + filas, [10200 // len(c["cabecera"])] * len(c["cabecera"])))

    d.add(par("5. Evidencia visual", "Heading1"))
    ultimo = object()
    for n, p in enumerate(pngs, 1):
        nombre = p.stem.split("_", 2)[2]
        nota = notas.get(p.name, {})
        paso = nota.get("paso")
        titulo = pasos.get(paso) if paso else BASICAS.get(nombre, nombre.replace("_", " ").capitalize())
        titulo = titulo or nombre.replace("_", " ").capitalize()
        if titulo != ultimo:
            d.add(par(titulo, "Heading2"))
            ultimo = titulo
        d.add(par(runs=run(f"Captura {n}: ", b=True, color="1F4E78")
                  + run(nota.get("texto") or BASICAS.get(nombre, nombre.replace("_", " "))), keep=True))
        d.imagen(p)

    for p in sorted((carpeta / "anotadas").glob("*.png")) if (carpeta / "anotadas").exists() else []:
        d.add(par(runs=run("Fotograma extraído del video de la ejecución (sin anotaciones): " + p.stem.replace("_", " "), b=True, color="C00000"), keep=True))
        d.imagen(p)

    d.add(par("6. Conclusión", "Heading1"))
    d.add(par(runs=run(det.get("conclusion", ""), b=True, color="1E7E34" if det.get("resultado") == "OK" else "C00000" if fallo else "C55A11" if det.get("estado") or obs else "1E7E34")))

    if obs:
        d.add(par(runs=run("Observación: ", b=True, color="C55A11") + run(obs)))

    destino = carpeta / f"{cp}_Evidencia-Detallada.docx"
    d.guardar(destino)
    print(f"{destino.name}: {len(pngs)} capturas, {destino.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for cp in sys.argv[1:]:
        armar(cp)
