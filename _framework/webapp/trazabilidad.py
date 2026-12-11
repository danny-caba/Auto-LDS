"""
Trazabilidad Proyecto -> RF -> Ventana (pantalla de menu) -> Ventana asociada -> Rol.

Fuentes (todo solo lectura, libreria estandar + openpyxl opcional):
  * matriz_casos.json de cada proyecto  -> RF, CP y roles funcionales
    (se extraen del texto de la precondicion: "...rol funcional: XXXX...").
  * Opciones_Menu_Principal.xlsx        -> ventana principal (ruta de menu)
    por Proyecto-base + RF (las iteraciones -ITn colapsan a su base, igual
    que el Excel curado por el usuario).
  * generate_scripts.py (RUTA_MENU)     -> respaldo para proyectos que aun no
    estan en el Excel (MS/IP nuevos).
  * trazabilidad_manual.json            -> CURADO A MANO: ventanas asociadas
    (popups, modales, pantallas hijas) y correcciones de rol/ventana. Esta
    es la unica fuente editable; lo automatico nunca la pisa.

Formato de trazabilidad_manual.json:
  {
    "MS024706-SP4": {
      "RF-02": {
        "ventana": "Genesys Demo IVR",            # opcional, pisa lo detectado
        "ventanas_asociadas": ["Plantilla de Denuncia (Linea Etica)"],
        "roles": ["MAC.CONSULTAS"]                 # opcional, se SUMAN a los detectados
      }
    }
  }
"""
from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
EXCEL_MENU = RAIZ / "Opciones_Menu_Principal.xlsx"
MANUAL = Path(__file__).resolve().parent / "trazabilidad_manual.json"

_RE_PROYECTO = re.compile(r"^(PR|IP|MS)\d{6}")
_RE_BASE = re.compile(r"-IT\d+$")
# "rol funcional: LUZENCAR" / "rol funcional MAC.CONSULTAS" / "roles funcionales: A, B y C"
_RE_ROL_BLOQUE = re.compile(
    r"\brol(?:es)?(?:\s+funcional(?:es)?)?\s*[:\-]?\s*[\"“'«]?([A-Z][A-Z0-9_.]{2,}(?:\s*(?:,|y|e|/|\+)\s*[A-Z][A-Z0-9_.]{2,})*)",
)
_RE_ROL_TOKEN = re.compile(r"[A-Z][A-Z0-9_.]{2,}")
_NO_ROL = {"RF", "CP", "CU", "EF", "ET", "BD", "LDS", "QA", "DBA", "WHERE", "SELECT", "NULL"}
_RE_RUTA_MENU = re.compile(r"^RUTA_MENU[A-Z_]*\s*=\s*(\[[^\]]*\])", re.M)


def _base(proyecto: str) -> str:
    """PR000349-SP1-IT3 -> PR000349-SP1 (las iteraciones no cuentan aparte)."""
    return _RE_BASE.sub("", proyecto)


def extraer_roles(texto: str) -> list[str]:
    roles: list[str] = []
    for bloque in _RE_ROL_BLOQUE.findall(texto or ""):
        for tok in _RE_ROL_TOKEN.findall(bloque):
            tok = tok.rstrip(".")
            if tok not in _NO_ROL and tok not in roles:
                roles.append(tok)
    return roles


def _leer_menu_excel() -> dict[tuple[str, str], list[str]]:
    """(proyecto_base, RF) -> lista de rutas 'Primer > Segundo > Opcion'."""
    try:
        import openpyxl
    except ImportError:
        return {}
    if not EXCEL_MENU.exists():
        return {}
    ws = openpyxl.load_workbook(EXCEL_MENU, read_only=True).active
    salida: dict[tuple[str, str], list[str]] = {}
    for primer, segundo, opcion, proyecto, rf in ws.iter_rows(min_row=2, values_only=True):
        if not (primer and opcion and proyecto):
            continue
        ruta = " > ".join(x for x in (primer, segundo, opcion) if x)
        for r in re.split(r"\s*,\s*", str(rf or "")):
            if r:
                salida.setdefault((str(proyecto).strip(), r.strip()), []).append(ruta)
    return salida


def _ruta_desde_generate(pdir: Path) -> str:
    gs = pdir / "generate_scripts.py"
    if not gs.exists():
        return ""
    m = _RE_RUTA_MENU.search(gs.read_text(encoding="utf-8", errors="replace"))
    if not m:
        return ""
    try:
        return " > ".join(json.loads(m.group(1).replace("'", '"').encode().decode("unicode_escape")))
    except Exception:  # noqa: BLE001
        return " > ".join(re.findall(r"[\"']([^\"']+)[\"']", m.group(1)))


def _leer_manual() -> dict:
    if not MANUAL.exists():
        return {}
    try:
        return json.loads(MANUAL.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _rf_nombres(pdir: Path) -> dict[str, str]:
    p = pdir / "rf_nombres.json"
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except json.JSONDecodeError:
        return {}


def construir(raiz: Path = RAIZ) -> dict:
    menu = _leer_menu_excel()
    manual = _leer_manual()
    filas: list[dict] = []
    for pdir in sorted(p for p in raiz.iterdir() if p.is_dir() and (p / "matriz_casos.json").exists()):
        proyecto = pdir.name
        if not _RE_PROYECTO.match(proyecto):
            continue
        try:
            matriz = json.loads((pdir / "matriz_casos.json").read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        nombres = _rf_nombres(pdir)
        ruta_respaldo = _ruta_desde_generate(pdir)
        por_rf: dict[str, dict] = {}
        for cp, info in matriz.items():
            roles_cp = extraer_roles(info.get("precond", ""))
            # un CP puede declarar varios RF (separados por salto de linea): se cuenta en cada uno
            for rf in [x for x in re.split(r"[\s,;]+", str(info.get("rf", "?"))) if x] or ["?"]:
                e = por_rf.setdefault(rf, {"cps": [], "roles": []})
                e["cps"].append(cp)
                for r in roles_cp:
                    if r not in e["roles"]:
                        e["roles"].append(r)
        for rf in sorted(por_rf, key=lambda r: (len(r), r)):
            e = por_rf[rf]
            man = (manual.get(proyecto) or manual.get(_base(proyecto)) or {}).get(rf, {})
            rutas = menu.get((_base(proyecto), rf)) or []
            origen = "excel" if rutas else ("generate_scripts" if ruta_respaldo else "sin_detectar")
            if not rutas and ruta_respaldo:
                rutas = [ruta_respaldo]
            ventana = man.get("ventana") or (rutas[0] if rutas else "")
            if man.get("ventana"):
                origen = "manual"
            roles = list(e["roles"]) + [r for r in man.get("roles", []) if r not in e["roles"]]
            filas.append({
                "proyecto": proyecto,
                "proyecto_base": _base(proyecto),
                "rf": rf,
                "rf_nombre": nombres.get(rf, "") if isinstance(nombres.get(rf, ""), str) else "",
                "ventana": ventana,
                "ventana_origen": origen,
                "ventanas_asociadas": man.get("ventanas_asociadas", []),
                "roles": roles,
                "cps": len(e["cps"]),
            })
    return {"filas": filas}


def guardar_manual(proyecto: str, rf: str, ventana: str, ventanas_asociadas: list[str], roles: list[str]) -> None:
    """Persiste la curacion hecha desde la webapp (pisa solo esa clave proyecto/RF)."""
    datos = _leer_manual()
    entrada = {}
    if ventana.strip():
        entrada["ventana"] = ventana.strip()
    va = [v.strip() for v in ventanas_asociadas if v and v.strip()]
    if va:
        entrada["ventanas_asociadas"] = va
    ro = [r.strip().upper() for r in roles if r and r.strip()]
    if ro:
        entrada["roles"] = ro
    por_proy = datos.setdefault(proyecto, {})
    if entrada:
        por_proy[rf] = entrada
    else:
        por_proy.pop(rf, None)
    if not por_proy:
        datos.pop(proyecto, None)
    MANUAL.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    datos = construir()
    print(len(datos["filas"]), "filas")
    for f in datos["filas"][:5]:
        print(f)
