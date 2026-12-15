"""
generar_word_detallado.py - Word de EVIDENCIA DETALLADA por caso (IP016511-IT3, Emision Documentos Venta: SST por portapapeles).

Arma CP-0XX/CP-0XX_Evidencia-Detallada.docx desde lo que ya esta en la carpeta del caso: capturas (ya ANOTADAS en vivo por
capturar_paso), _capturas.json (paso y estado de pantalla de cada captura) y, si existe, CPxxx/anotadas/ + hallazgo confirmado.
No ejecuta nada contra la aplicacion ni importa CPxxx.py (su rmtree borraria la evidencia).
Uso:  python generar_word_detallado.py [CP-001 ...]
"""
import json, re, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_framework"))
from word_detallado import Doc, par, run, tabla
sys.path.insert(0, str(Path(__file__).resolve().parent))
from consultas_bd import para_caso

RAIZ = Path(__file__).resolve().parent
MATRIZ = json.load(open(RAIZ / "matriz_casos.json", encoding="utf-8"))
RFN = json.load(open(RAIZ / "rf_nombres.json", encoding="utf-8"))
FALLIDOS = json.load(open(RAIZ / "casos_fallidos_confirmados.json", encoding="utf-8")) if (RAIZ / "casos_fallidos_confirmados.json").exists() else {}
ETQ = {"Texto pegado": "Texto pegado", "pestana": "Pestaña", "clasificacion": "Clasificación", "tipo": "Tipo", "subtipo": "Subtipo", "descripcion": "Descripción",
       "poste": "Poste", "reiterativo": "Reiterativo", "critico": "Caso crítico", "plantilla": "Plantilla", "telefono": "Teléfono (plantilla)",
       "celular": "Celular (plantilla)", "dialogo": "Diálogo", "mensaje": "Mensaje en pantalla"}


def humanizar(d):
    t = d.replace("_", " ").strip()
    return t[:1].upper() + t[1:]


def armar(cp):
    carpeta = RAIZ / cp
    m = MATRIZ[cp]
    fall = FALLIDOS.get(cp)
    pngs = sorted(carpeta.glob(f"{cp}_[0-9][0-9]_*.png"))
    assert pngs, f"{cp}: sin capturas"
    side = json.load(open(carpeta / "_capturas.json", encoding="utf-8")) if (carpeta / "_capturas.json").exists() else {}
    anot = sorted((carpeta / "anotadas").glob("*.png")) if (carpeta / "anotadas").exists() else []
    pasos = {}
    for l in m["pasos"].splitlines():
        mm = re.match(r"^(\d+)\.\s*(.+)$", l.strip())
        if mm:
            pasos[int(mm.group(1))] = l.strip()
    resultado = ("FALLIDO - hallazgo " + fall["hallazgo"], "C00000") if fall else ("OK - el comportamiento coincide con lo esperado", "1E7E34")
    corrida = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p in pngs)).strftime("%d/%m/%Y %H:%M")
    d = Doc()
    d.add(par(f"{cp} - {m['name']}", "Title"))
    d.add(par(runs=run("Evidencia detallada  |  IP016511-IT3 - Emisión Documentos Venta: campo Nro. Solicitud (SST) por portapapeles", i=True, color="595959")))
    d.add(tabla([
        ["RF / CU", f"{m['rf']} - {RFN[m['rf']]['nombre']}  /  {m['cu']}"],
        ["Descripción", m["desc"]],
        ["Precondición", m["precond"]],
        ["Ambiente / usuario", "Web LDS - Pruebas  |  DCABA_DW (EMI.DIGITACION)  |  Aplicaciones > Administrativo > Libro De Ventas > Ventas Manuales > Emisión Documentos Venta. Grabar genera un comprobante real"],
        ["Última corrida", corrida],
        ["Resultado", resultado],
    ], [2200, 8000], cabecera=False))

    d.add(par("1. Objetivo y datos de prueba", "Heading1"))
    d.add(par(runs=run("Objetivo: ", b=True) + run(m["desc"])))
    d.add(par(runs=run("Datos de prueba (matriz)", b=True), keep=True))
    for l in m["datos"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Resultado esperado (matriz)", b=True), keep=True))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Nota: ", b=True, color="2E75B6") + run("las capturas se tomaron con anotaciones en vivo: azul = datos ingresados o pantalla; verde = resultado correcto; rojo = resultado distinto del esperado; la franja inferior explica lo que muestra cada captura.", i=True, size=19)))

    d.add(par("2. Evidencia paso a paso", "Heading1"))
    ultimo, n = object(), 0
    finales = pngs[-1]
    for p in pngs:
        info = side.get(p.name, {})
        paso = info.get("paso")
        if paso != ultimo:
            d.add(par(pasos.get(paso, "Acceso y estado del caso") if paso is not None else "Acceso y estado del caso", "Heading2"))
            ultimo = paso
        n += 1
        desc = info.get("descripcion") or p.stem.split("_", 2)[2]
        d.add(par(runs=run(f"Captura {n}: ", b=True, color="1F4E78") + run(humanizar(desc)), keep=True))
        est = info.get("estado") or {}
        if est:
            d.add(par(runs=run("Estado de la pantalla: ", b=True, color="2E75B6", size=19)
                      + run(" | ".join(f"{ETQ.get(k, k)}: {v}" for k, v in est.items()), i=True, size=19), keep=True))
        d.imagen(p)

    if fall:
        d.add(par("3. Hallazgo " + fall["hallazgo"] + " - capturas anotadas del defecto", "Heading1"))
        d.add(par(runs=run("Motivo: ", b=True, color="C00000") + run(fall["motivo"])))
        d.add(par(runs=run("Verificado: ", b=True) + run(f"{fall['fecha_verificacion']} (QA). Evidencia: {fall['evidencia']}")))
        for p in anot:
            d.add(par(runs=run(p.stem.replace("_", " "), b=True, color="C00000"), keep=True))
            d.imagen(p)
    consultas, cruce = para_caso(cp, side)
    k = 4 if fall else 3
    d.add(par(f"{k}. Consultas a la base de datos", "Heading1"))
    d.add(par(runs=run("Consultas de solo lectura a BD Informix (Pruebas, base sifco). La foto previa se tomó antes de la corrida; el resto se ejecutó al armar este documento, después de la corrida.", i=True, size=19)))
    for i, c in enumerate(consultas, 1):
        d.add(par(f"Consulta {i}: {c['titulo']}", "Heading2"))
        d.add(par(runs=run(f"Base {c['base']} · {c['hora']} · {len(c['filas'])} fila(s)", i=True, size=18, color="595959"), keep=True))
        for l in c["sql"].splitlines():
            d.add(par(runs=run(l, size=17, color="1F4E78"), ind=360, keep=True))
        if c["filas"]:
            n_col = len(c["cabecera"])
            d.add(tabla([c["cabecera"]] + c["filas"][:40], [10200 // n_col] * n_col))
            if len(c["filas"]) > 40:
                d.add(par(runs=run(f"Se muestran 40 de {len(c['filas'])} filas.", i=True, size=18)))
        else:
            d.add(par(runs=run("La consulta no devuelve filas.", i=True)))
    d.add(par("Contraste entre la base de datos y la pantalla", "Heading2"))
    d.add(tabla([["Dato", "Base de datos", "Pantalla / servicio", "Resultado"]] + cruce, [3200, 2800, 2800, 1400]))
    for f in cruce:
        if f[3] != "Coincide":
            print(f"  REVISAR {cp}: {f}")
    k = str(k + 1)
    d.add(par(f"{k}. Resultado esperado y conclusión", "Heading1"))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Conclusión: ", b=True, color=("C00000" if fall else "1E7E34")) + run(
        (f"el caso NO cumple lo esperado: ver hallazgo {fall['hallazgo']}." if fall else
         "el campo Nro. Solicitud (SST) conserva solo los caracteres numéricos (máximo 7) al pegar desde el portapapeles, y el comprobante se grabó con ese valor (ver el contraste con la base de datos)."))))
    destino = carpeta / f"{cp}_Evidencia-Detallada.docx"
    d.guardar(destino)
    print(f"{destino.name}: {n} capturas" + (f" + {len(anot)} anotadas" if fall else "") + f", {destino.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for cp in (sys.argv[1:] or sorted(MATRIZ)):
        armar(cp)
