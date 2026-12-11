"""
Cobertura de pantallas: menu REAL de Web LDS (volcado por
_framework/volcar_menu_real.py, uno por cuenta) vs. pantallas YA automatizadas
(Opciones_Menu_Principal.xlsx, que solo refleja lo automatizado).

Estados por pantalla del menu real:
  cubierta  - mismo nombre de pantalla bajo el mismo primer nivel en el Excel
  posible   - el nombre coincide pero bajo otro primer nivel (revisar a mano)
  sin_probar- no aparece en el Excel
Ademas: 'huerfanas' = filas del Excel que no estan en el menu volcado (la
cuenta usada no las ve, o se renombraron).
El menu depende de los roles de la cuenta; se une el de todas las cuentas volcadas.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import openpyxl

FRAMEWORK = Path(__file__).resolve().parent.parent
EXCEL = FRAMEWORK.parent / "Opciones_Menu_Principal.xlsx"


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def _hojas(nodos, ruta=()):
    for n in nodos:
        actual = ruta + (n["nombre"],)
        if n.get("pantalla"):
            yield list(actual)
        yield from _hojas(n.get("hijos", []), actual)


def _menu_real():
    pantallas: dict[tuple, dict] = {}
    cuentas = []
    for f in sorted(FRAMEWORK.glob("menu_real_*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        cuentas.append({"cuenta": d["cuenta"], "fecha": d["fecha"], "total": d["total_pantallas"]})
        for ruta in _hojas(d["arbol"]):
            if ruta and norm(ruta[0]) == "aplicaciones":
                ruta = ruta[1:]
            if len(ruta) < 2:
                continue
            e = pantallas.setdefault(tuple(ruta), {"ruta": ruta, "cuentas": []})
            e["cuentas"].append(d["cuenta"])
    return list(pantallas.values()), cuentas


def _excel():
    filas = []
    if not EXCEL.exists():
        return filas
    ws = openpyxl.load_workbook(EXCEL, read_only=True).active
    for primer, segundo, opcion, proyecto, rf in ws.iter_rows(min_row=2, values_only=True):
        if primer and opcion:
            hoja = opcion.split(">")[-1].strip()
            filas.append({"primer": primer, "hoja": hoja, "proyecto": proyecto or "", "rf": rf or ""})
    return filas


def construir() -> dict:
    real, cuentas = _menu_real()
    excel = _excel()
    por_exacto: dict[tuple, list] = {}
    por_hoja: dict[str, list] = {}
    for f in excel:
        por_exacto.setdefault((norm(f["primer"]), norm(f["hoja"])), []).append(f)
        por_hoja.setdefault(norm(f["hoja"]), []).append(f)
    usados = set()
    filas = []
    for p in real:
        primer, hoja = p["ruta"][0], p["ruta"][-1]
        k = (norm(primer), norm(hoja))
        if k in por_exacto:
            estado, cubre = "cubierta", por_exacto[k]
            usados.add(k)
        elif norm(hoja) in por_hoja:
            estado, cubre = "posible", por_hoja[norm(hoja)]
            usados.update((norm(f["primer"]), norm(f["hoja"])) for f in cubre)
        else:
            estado, cubre = "sin_probar", []
        filas.append({
            "primer_nivel": primer,
            "ruta": " > ".join(p["ruta"]),
            "pantalla": hoja,
            "estado": estado,
            "cuentas": sorted(set(p["cuentas"])),
            "proyectos": sorted({f"{f['proyecto']} ({f['rf']})" if f["rf"] else f["proyecto"] for f in cubre}),
        })
    huerfanas = [
        {"primer_nivel": f["primer"], "pantalla": f["hoja"], "proyecto": f["proyecto"], "rf": f["rf"]}
        for f in excel if (norm(f["primer"]), norm(f["hoja"])) not in usados
    ]
    resumen = {e: sum(1 for f in filas if f["estado"] == e) for e in ("cubierta", "posible", "sin_probar")}
    resumen["total"] = len(filas)
    return {"cuentas": cuentas, "resumen": resumen, "filas": filas, "huerfanas": huerfanas}


if __name__ == "__main__":
    d = construir()
    print(d["resumen"], len(d["huerfanas"]), "huerfanas")
