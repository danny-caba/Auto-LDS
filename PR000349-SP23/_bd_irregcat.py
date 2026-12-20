"""Respalda / compara / restaura clientes:cnr_irregularidad completa (CP057, autorizado 17/12/2026). Solo se restaura indica_hurto de las filas cambiadas."""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db
BK = Path(__file__).with_name("_bk_irregcat.json")
def leer():
    r, c = db.query("select * from cnr_irregularidad")
    return {str(f[0]).strip(): {str(k): None if v is None else str(v).strip() for k, v in zip(c, f)} for f in r}
def dif(a, d):
    return [f"{k}: {a.get(k)} -> {d.get(k)}" for k in sorted(set(a) | set(d)) if a.get(k) != d.get(k)]
acc = sys.argv[1]
if acc == "respaldar":
    d = leer(); assert len(d) == 57, len(d); BK.write_text(json.dumps(d), encoding="utf-8"); print("respaldadas", len(d), "filas; columnas", list(next(iter(d.values()))))
else:
    a, d = json.loads(BK.read_text(encoding="utf-8")), leer()
    x = dif(a, d); [print("CAMBIO", i) for i in x]
    if not x: print("sin cambios respecto del respaldo")
    if acc == "restaurar" and x:
        for k, f in a.items():
            if d.get(k) != f:
                db.ejecutar(f"update cnr_irregularidad set indica_hurto='{f['indica_hurto']}' where codigo='{k}'")
        print("tras restaurar:", "identico al respaldo" if not dif(a, leer()) else "DIFERENTE " + str(dif(a, leer())))
