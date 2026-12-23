"""
llevar_a_hallazgos.py - copia a <proyecto>/Hallazgos/<Hxxx>_<CP>/ la evidencia completa de un caso que QA confirmo de NO OK a FALLIDO.

Regla del usuario (06/12/2026; los BLOQUEADO ya NO se llevan, 23/12/2026): SIEMPRE que se confirme un NO OK -> Fallido, llevar el caso a la carpeta Hallazgos con su video,
su Word de evidencia, su Word detallado (CPxxx_Evidencia-Detallada.docx), las capturas anotadas, la captura de error y el log.
Lee <proyecto>/casos_fallidos_confirmados.json ({cp: {motivo, fecha_verificacion, evidencia, hallazgo}}).
Es una COPIA (la evidencia original queda en la carpeta del caso). Si no existe el Word detallado, avisa (generarlo con el
generar_word_detallado.py del proyecto antes de llevarlo).

Uso:  python llevar_a_hallazgos.py <carpeta_proyecto> [CP ...]      (sin CP: todos los confirmados del json)
"""
import json, shutil, sys
from pathlib import Path


def llevar(proyecto, cp):
    proyecto = Path(proyecto)
    fall = json.loads((proyecto / "casos_fallidos_confirmados.json").read_text(encoding="utf-8"))
    estado = "FALLIDO"
    if cp in fall:
        datos = fall[cp]
    else:  # regla 23/12/2026: los BLOQUEADO NO llevan evidencia en Hallazgos/; solo se indican en el HALLAZGO.md del caso de origen
        print(f"{cp}: BLOQUEADO - no se lleva a Hallazgos/ (se indica en el HALLAZGO.md del hallazgo de origen)")
        return
    origen = proyecto / cp
    h = datos.get("hallazgo") or "SIN-ID"
    destino = proyecto / "Hallazgos" / f"{h}_{cp}"
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    copiados, faltan = [], []
    patrones = [f"{cp}_video.webm", f"{cp}_evidencia.docx", f"{cp}_Evidencia-Detallada.docx", f"{cp}_error.png"]
    for n in patrones:
        if (origen / n).exists():
            shutil.copy2(origen / n, destino / n)
            copiados.append(n)
        else:
            faltan.append(n)
    if (origen / "anotadas").exists():
        shutil.copytree(origen / "anotadas", destino / "anotadas")
        copiados.append("anotadas/")
    log = proyecto / "reportes" / "logs" / f"{cp}.log"
    if log.exists():
        shutil.copy2(log, destino / f"{cp}.log")
        copiados.append(f"{cp}.log")
    bloq = {}
    bp = proyecto / "casos_bloqueados.json"
    if bp.exists():
        bloq = {k: v for k, v in json.loads(bp.read_text(encoding="utf-8")).items() if isinstance(v, dict) and v.get("hallazgo") == h}
    seccion = ""
    if bloq:
        seccion = f"\n## Casos bloqueados por este hallazgo\nNo tienen evidencia propia (no se pudieron ejecutar): " + ", ".join(sorted(bloq)) + ".\n"
    (destino / "HALLAZGO.md").write_text(
        f"# {h} - {cp}\n\n**Estado:** {estado} (verificado el {datos.get('fecha_verificacion', '?')})\n\n"
        f"## Motivo\n{datos.get('motivo', '')}\n\n## Evidencia\n{datos.get('evidencia', '')}\n\n"
        f"## Contenido de esta carpeta\n" + "\n".join(f"- {c}" for c in copiados) + "\n" + seccion, encoding="utf-8")
    print(f"{destino}: {', '.join(copiados)}" + (f"  | FALTAN: {', '.join(faltan)}" if faltan else ""))


if __name__ == "__main__":
    pr = Path(sys.argv[1])
    cps = sys.argv[2:] or list(json.loads((pr / "casos_fallidos_confirmados.json").read_text(encoding="utf-8")))
    for c in cps:
        llevar(pr, c)
