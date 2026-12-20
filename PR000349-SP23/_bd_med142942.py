"""Respalda / compara / restaura clientes:medcnr 0000/2003/142942 (CP023 intenta grabaciones que deben rechazarse). Autorizado 17/12/2026."""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db

W = "sucursal='0000' and ano_expediente=2003 and nro_expediente=142942"
BK = Path(__file__).with_name("_bk_medcnr_142942.json")

def leer():
    r, c = db.query(f"select * from medcnr where {W}")
    return sorted([{str(k): None if v is None else str(v) for k, v in zip(c, f)} for f in r], key=str)

accion = sys.argv[1]
if accion == "respaldar":
    assert len(leer()) == 3
    BK.write_text(json.dumps(leer()), encoding="utf-8")
    print("respaldadas 3 filas")
else:
    a, d = json.loads(BK.read_text(encoding="utf-8")), leer()
    print("igual al respaldo:", a == d, "| filas", len(d))
    if accion == "restaurar" and a != d:
        db.ejecutar(f"delete from medcnr where {W}")
        for f in a:
            vals = ", ".join("NULL" if v is None else "'" + v.replace("'", "''") + "'" for v in f.values())
            db.ejecutar(f"insert into medcnr ({', '.join(f)}) values ({vals})")
        print("tras restaurar, igual:", leer() == a)
