"""Respalda / compara / restaura clientes:artefac (completa) y vigila artecnr (conteo por codigo). RF-03 CP045/046/047, autorizado 17/12/2026."""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db
BK = Path(__file__).with_name("_bk_artefac.json")

def leer():
    r, c = db.query("select * from artefac")
    art = {str(f[0]).strip(): {str(k): None if v is None else str(v) for k, v in zip(c, f)} for f in r}
    uso = {str(f[0]).strip(): str(f[1]) for f in db.query("select cod_artefacto, count(*) from artecnr group by 1")[0]}
    return {"artefac": art, "artecnr": uso}

def diff(a, d):
    out = []
    for k in sorted(set(a["artefac"]) | set(d["artefac"])):
        if a["artefac"].get(k) != d["artefac"].get(k):
            out.append(f"artefac {k}: {a['artefac'].get(k) and list(a['artefac'][k].values())} -> {d['artefac'].get(k) and list(d['artefac'][k].values())}")
    if a["artecnr"] != d["artecnr"]:
        out.append("artecnr: usos por codigo cambiaron")
    return out

acc = sys.argv[1]
if acc == "respaldar":
    d = leer(); assert len(d["artefac"]) == 32, len(d["artefac"])
    BK.write_text(json.dumps(d), encoding="utf-8"); print("respaldadas", len(d["artefac"]), "filas de artefac")
else:
    a, d = json.loads(BK.read_text(encoding="utf-8")), leer()
    for x in diff(a, d): print("CAMBIO", x)
    if not diff(a, d): print("sin cambios respecto del respaldo")
    if acc == "restaurar" and diff(a, d):
        for k in set(d["artefac"]) - set(a["artefac"]):
            db.ejecutar(f"delete from artefac where cod_artefacto='{k}' and empresa=7")
        for k, f in a["artefac"].items():
            if d["artefac"].get(k) != f:
                db.ejecutar(f"delete from artefac where cod_artefacto='{k}' and empresa=7")
                NUM = ("potencia_watt", "uso_diario_hr", "horas_uso", "empresa")
                vals = ", ".join("NULL" if v is None else (v.strip() if k in NUM else "'" + v.strip().replace("'", "''") + "'") for k, v in f.items())
                db.ejecutar(f"insert into artefac ({', '.join(f)}) values ({vals})")
        print("tras restaurar:", "identico al respaldo" if not diff(a, leer()) else "DIFERENTE " + str(diff(a, leer())))
