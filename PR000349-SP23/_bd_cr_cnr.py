"""Habilita TEMPORALMENTE el CR 23520 en clientes:tabla (CR_CNR, sucursal 0000). Autorizado el 17/12/2026.
Uso: python _bd_cr_cnr.py ver|aplicar|restaurar"""
import sys
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db

FILTRO = "sucursal='0000' and nomtabla='CR_CNR' and codigo='23520'"

def filas():
    r, c = db.query(f"select * from tabla where {FILTRO}")
    return [{str(k): str(v) for k, v in zip(c, f)} for f in r]

def total():
    r, _ = db.query("select count(*) from tabla where nomtabla='CR_CNR'")
    return int(str(r[0][0]))

accion = sys.argv[1]
if accion == "aplicar":
    assert not filas(), "La fila ya existe; no se toca"
    db.ejecutar("insert into tabla (sucursal, nomtabla, codigo, descripcion, valor_alf, fecha_activacion, empresa) "
                "select sucursal, nomtabla, '23520', descripcion, valor_alf, today, empresa from tabla "
                "where sucursal='0000' and nomtabla='CR_CNR' and codigo='23512'")
elif accion == "restaurar":
    db.ejecutar(f"delete from tabla where {FILTRO}")
    assert not filas(), "La fila sigue presente"
print(accion, "| filas 23520:", filas(), "| total CR_CNR:", total())
