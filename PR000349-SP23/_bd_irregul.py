"""Respalda / compara / restaura clientes:tabla (TIPIRR, IRREGU, INFDIS de todas las sucursales) para RF-06. Autorizado 17/12/2026."""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db
BK = Path(__file__).with_name("_bk_irregul.json")
WH = "nomtabla in ('TIPIRR','IRREGU','INFDIS')"
NUM = ("valor", "id")
FEC = ("fecha_activacion", "fecha_modificacion", "fecha_desactivac")
def clave(f): return f"{f['sucursal'].strip()}|{f['nomtabla'].strip()}|{f['codigo'].strip()}"
def leer():
    r, c = db.query(f"select * from tabla where {WH}")
    return {clave(d): d for d in ({str(k): None if v is None else str(v) for k, v in zip(c, f)} for f in r)}
def dif(a, d):
    return [f"{k}: {a.get(k) and [v for v in a[k].values()][3:9]} -> {d.get(k) and [v for v in d[k].values()][3:9]}" for k in sorted(set(a) | set(d)) if a.get(k) != d.get(k)]
def lit(k, v):
    if v is None: return "NULL"
    v = v.strip() if k in NUM or k in FEC else v
    if k in NUM: return v
    if k in FEC: return f"to_date('{v[:10]}','%Y-%m-%d')"
    return "'" + v.replace("'", "''") + "'"
def insertar(f):
    db.ejecutar(f"insert into tabla ({', '.join(f)}) values ({', '.join(lit(k, v) for k, v in f.items())})")
acc = sys.argv[1]
if acc == "respaldar":
    d = leer(); BK.write_text(json.dumps(d), encoding="utf-8"); print("respaldadas", len(d), "filas")
elif acc == "probar":   # prueba de reinsercion con una fila descartable
    d = json.loads(BK.read_text(encoding="utf-8")); f = dict(next(v for v in d.values() if v["nomtabla"].strip() == "INFDIS" and v["fecha_desactivac"] is None))
    f["codigo"] = "ZZ9"; f["id"] = "999999"
    insertar(f); r = leer(); print("insertada:", "0000|INFDIS|ZZ9" in r or any(k.endswith("|INFDIS|ZZ9") for k in r))
    db.ejecutar("delete from tabla where codigo='ZZ9' and nomtabla='INFDIS'"); print("borrada:", not any(k.endswith("|INFDIS|ZZ9") for k in leer()))
else:
    a, d = json.loads(BK.read_text(encoding="utf-8")), leer()
    x = dif(a, d); [print("CAMBIO", i[:230]) for i in x]
    if not x: print("sin cambios respecto del respaldo")
    if acc == "restaurar" and x:
        for k in set(d) - set(a):
            db.ejecutar(f"delete from tabla where sucursal='{d[k]['sucursal'].strip()}' and nomtabla='{d[k]['nomtabla'].strip()}' and codigo='{d[k]['codigo'].strip()}'")
        for k, f in a.items():
            if k not in d: insertar(f)
            elif d[k] != f:
                db.ejecutar(f"delete from tabla where sucursal='{f['sucursal'].strip()}' and nomtabla='{f['nomtabla'].strip()}' and codigo='{f['codigo'].strip()}'"); insertar(f)
        d2 = leer(); print("tras restaurar:", "identico al respaldo" if not dif(a, d2) else "DIFERENTE " + str(dif(a, d2))[:500])
