"""Respalda / compara / restaura lo que tocan CP017 (baja de expediente) y CP024 (filas de medidores). Autorizado 19/12/2026. Uso: python _bd_rf02w.py respaldar|comparar|restaurar"""
import json, sys
from pathlib import Path
sys.path.insert(0, r'C:\AUTOMATIZACION_LDS\_framework')
import informix_db as db

EXPS = [(2005, 153316), (1996, 3749), (1998, 47426)]
BK = Path(__file__).with_name("_bk_rf02x.json")
NUMERICOS = {1, 2, 3, 4, 5, 6, 8, 17, 18, 52, 53}
CLAVES = {"cnr": ("sucursal", "ano_expediente", "nro_expediente"), "cliente": ("numero_cliente",), "medid": ("numero_medidor", "marca_medidor"), "tabla": ("sucursal", "nomtabla", "codigo")}
SOLO_UPDATE = ("cliente", "medid")   # tienen triggers: nunca borrar ni insertar

def texto(v):
    return None if v is None else str(v)

def leer(tabla, donde):
    r, c = db.query(f"select * from {tabla} where {donde}")
    return sorted([{str(k): texto(v) for k, v in zip(c, f)} for f in r], key=lambda f: json.dumps(f, sort_keys=True))

def especificaciones():
    cond = " or ".join(f"(ano_expediente={a} and nro_expediente={n})" for a, n in EXPS)
    clientes = sorted({int(f["numero_cliente"]) for f in leer("cnr", f"sucursal='0000' and ({cond})")} )
    lista = ",".join(map(str, clientes))
    med = ",".join(sorted({f["numero_medidor"] for f in leer("medid", f"numero_cliente in ({lista})")}))
    exp = f"sucursal='0000' and ({cond})"
    return {"cnr": f"({exp}) or numero_cliente in ({lista})", "cliente": f"numero_cliente in ({lista})", "medid": f"numero_medidor in ({med})",
            "medcnr": exp, "artecnr": exp, "cnr_dato_anterior": exp, "hiscnr": f"numero_cliente in ({lista})", "tabla": "nomtabla='RL_CNR'"}

def literal(v, tipo):
    if v is None:
        return "NULL"
    if tipo in NUMERICOS:
        return v
    if tipo == 7:
        a, m, d = v.split("-")
        return f"mdy({int(m)},{int(d)},{a})"
    return "'" + v.replace("'", "''") + "'"

def tipos(tabla):
    r, _ = db.query(f"select c.colname, c.coltype from syscolumns c, systables t where t.tabid=c.tabid and t.tabname='{tabla}'")
    return {str(n): int(str(t)) % 256 for n, t in r}

def clave(tabla, f):
    return tuple(f[k] for k in CLAVES[tabla])

def diferencias(bk):
    return {t: (s["filas"], a) for t, s in bk.items() if (a := leer(t, s["donde"])) != s["filas"]}

def resumen(t, antes, ahora):
    if t not in CLAVES:
        return f"{len(antes)} -> {len(ahora)} filas"
    a, b = {clave(t, f): f for f in antes}, {clave(t, f): f for f in ahora}
    out = [f"nueva {k}" for k in b.keys() - a.keys()] + [f"falta {k}" for k in a.keys() - b.keys()]
    out += [f"{k}: " + ", ".join(f"{c} {a[k][c]!r}->{b[k][c]!r}" for c in a[k] if a[k][c] != b[k][c]) for k in a.keys() & b.keys() if a[k] != b[k]]
    return " | ".join(out)

def restaurar(t, donde, antes, ahora):
    tp = tipos(t)
    def insertar(f):
        db.ejecutar(f"insert into {t} ({', '.join(f)}) values ({', '.join(literal(v, tp[c]) for c, v in f.items())})")
    if t not in CLAVES:
        db.ejecutar(f"delete from {t} where {donde}")
        for f in antes:
            insertar(f)
        return
    a, b = {clave(t, f): f for f in antes}, {clave(t, f): f for f in ahora}
    cond = lambda k: " and ".join(f"{c}={literal(v, tp[c])}" for c, v in zip(CLAVES[t], k))
    if t in SOLO_UPDATE:
        assert a.keys() == b.keys(), f"{t}: cambio el conjunto de filas, revisar a mano"
    for k in b.keys() - a.keys():
        db.ejecutar(f"delete from {t} where {cond(k)}")
    for k in a.keys() - b.keys():
        insertar(a[k])
    for k in a.keys() & b.keys():
        sets = ", ".join(f"{c}={literal(v, tp[c])}" for c, v in a[k].items() if v != b[k][c])
        if sets:
            db.ejecutar(f"update {t} set {sets} where {cond(k)}")

if __name__ == "__main__":
    accion = sys.argv[1]
    if accion == "preparar":   # fila temporal RL_CNR para el rol personal DACD (la pide el precondicion de CP017)
        db.ejecutar("insert into tabla (sucursal, nomtabla, codigo, descripcion, fecha_activacion, empresa) values ('0000', 'RL_CNR', 'DACD', 'DACD', today, '7')")
        print("fila RL_CNR/DACD insertada")
    elif accion == "respaldar":
        assert not BK.exists(), "Ya hay respaldo; no se sobrescribe"
        bk = {t: {"donde": d, "filas": leer(t, d)} for t, d in especificaciones().items()}
        BK.write_text(json.dumps(bk, ensure_ascii=False), encoding="utf-8")
        print("respaldado:", {t: len(s["filas"]) for t, s in bk.items()})
    else:
        bk = json.loads(BK.read_text(encoding="utf-8"))
        dif = diferencias(bk)
        for t, (antes, ahora) in dif.items():
            print(f"CAMBIO {t}: {resumen(t, antes, ahora)[:900]}")
        if not dif:
            print("sin cambios respecto del respaldo")
        elif accion == "restaurar":
            for t, (antes, ahora) in dif.items():
                restaurar(t, bk[t]["donde"], antes, ahora)
            print("tras restaurar:", "idéntico al respaldo" if not diferencias(bk) else f"QUEDAN DIFERENCIAS en {list(diferencias(bk))}")
