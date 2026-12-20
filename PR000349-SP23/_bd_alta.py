"""Respalda / compara / restaura los datos del cliente 1947545 (CP094, CP095 intentan altas que deben rechazarse). Autorizado 17/12/2026.
Uso: python _bd_alta.py respaldar|comparar|restaurar"""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db

W = "numero_cliente=1947545"
BK = Path(__file__).with_name("_bk_alta_1947545.json")

def leer(t):
    r, c = db.query(f"select * from {t} where {W}")
    return [{str(k): None if v is None else str(v) for k, v in zip(c, f)} for f in r]

def estado():
    return {t: leer(t) for t in ("cliente", "cnr", "hiscnr")}

def difs(a, d):
    x = {k: (v, d["cliente"][0][k]) for k, v in a["cliente"][0].items() if v != d["cliente"][0][k]}
    return {"cliente": x, "cnr": d["cnr"], "hiscnr": len(d["hiscnr"]) - len(a["hiscnr"])}

accion = sys.argv[1]
if accion == "respaldar":
    e = estado()
    assert not e["cnr"] and not e["hiscnr"] and len(e["cliente"]) == 1, "El cliente ya tiene expedientes"
    BK.write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
    print("respaldado cliente 1947545 sin expedientes")
else:
    a, d = json.loads(BK.read_text(encoding="utf-8")), estado()
    x = difs(a, d)
    print("cambios:", x)
    if accion == "restaurar" and (x["cliente"] or x["cnr"] or x["hiscnr"]):
        for t in ("cnr", "hiscnr"):
            db.ejecutar(f"delete from {t} where {W}")
        if x["cliente"]:
            sets = ", ".join(f"{k}=NULL" if v is None else f"{k}='{v.replace(chr(39), chr(39) * 2)}'" for k, (v, _) in x["cliente"].items())
            db.ejecutar(f"update cliente set {sets} where {W}")
        print("tras restaurar:", difs(a, estado()))
