"""Respalda / compara / restaura la fila de clientes:cnr 0000/2009/168900 (CP012 pulsa Actualizar). Autorizado 17/12/2026.
Uso: python _bd_exp168900.py respaldar|comparar|restaurar"""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db

W = "sucursal='0000' and ano_expediente=2009 and nro_expediente=168900"
BK = Path(__file__).with_name("_bk_cnr_168900.json")

def leer(tabla):
    r, c = db.query(f"select * from {tabla} where {W}")
    return [{str(k): None if v is None else str(v) for k, v in zip(c, f)} for f in r]

def estado():
    r, _ = db.query("select count(*) from hiscnr where ano_expediente=2009 and nro_expediente=168900")
    return {"cnr": leer("cnr"), "cnr_dato_anterior": leer("cnr_dato_anterior"), "hiscnr": int(str(r[0][0]))}

def difs():
    a, d = json.loads(BK.read_text(encoding="utf-8")), estado()
    x = {k: (a["cnr"][0][k], d["cnr"][0][k]) for k in a["cnr"][0] if a["cnr"][0][k] != d["cnr"][0][k]}
    return x, {k: (a[k], d[k]) for k in ("cnr_dato_anterior", "hiscnr") if a[k] != d[k]}

accion = sys.argv[1]
if accion == "respaldar":
    assert not BK.exists(), "Ya hay respaldo; no se sobrescribe"
    e = estado()
    assert len(e["cnr"]) == 1
    BK.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    print("respaldado", len(e["cnr"][0]), "columnas | dato_anterior", len(e["cnr_dato_anterior"]), "| hiscnr", e["hiscnr"])
else:
    x, otros = difs()
    print("cambios cnr (antes, ahora):", x, "| otras tablas:", otros)
    if accion == "restaurar" and x:
        NUM = {"valor_kwh", "consumo_no_reg", "monto_cal_cnr", "monto_fac", "valor_kw", "consumo_estimado", "consumo_facturado", "meses"}
        sets = ", ".join(f"{k}=NULL" if a is None else f"{k}={a}" if k in NUM else f"{k}='{a.replace(chr(39), chr(39) * 2)}'" for k, (a, _) in x.items())
        db.ejecutar(f"update cnr set {sets} where {W}")
        print("tras restaurar:", difs())
