"""Quita TEMPORALMENTE las filas de IRR141/IRR142 de clientes:cnr_irregularidad (CP055/CP056) y las restaura.
Uso: python _bd_irreghurto.py aplicar|restaurar|ver   (autorizado por el usuario el 16/12/2026)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_framework"))
from informix_db import query, ejecutar
BK = Path(__file__).resolve().parent / "_bk_cnr_irregularidad.json"
SQL = "select codigo, indica_hurto, empresa from cnr_irregularidad where codigo in ('IRR141','IRR142') order by codigo"
filas = lambda: [list(f) for f in query(SQL, base="clientes")[0]]
total = lambda: query("select count(*) from cnr_irregularidad", base="clientes")[0][0][0]
accion = sys.argv[1]
if accion == "aplicar":
    assert not BK.exists(), "ya hay un respaldo sin restaurar"
    f = filas(); assert len(f) == 2 and total() == 57, (f, total())
    BK.write_text(json.dumps(f), encoding="utf-8")
    for c, _, e in f:
        print("borradas", c, ejecutar(f"delete from cnr_irregularidad where codigo = '{c}' and empresa = '{e}'", base="clientes"))
elif accion == "restaurar":
    f = json.loads(BK.read_text(encoding="utf-8"))
    presentes = [x[0] for x in filas()]
    for c, i, e in f:
        if c not in presentes:
            print("insertada", c, ejecutar(f"insert into cnr_irregularidad (codigo, indica_hurto, empresa) values ('{c}', '{i}', '{e}')", base="clientes"))
    ok = filas() == f and total() == 57
    print("igual al respaldo:", ok)
    if ok:
        BK.rename(BK.with_name(f"_bk_cnr_irregularidad_restaurado_{__import__('time').strftime('%Y%m%d_%H%M%S')}.json"))
print("filas:", filas(), "total:", total())
