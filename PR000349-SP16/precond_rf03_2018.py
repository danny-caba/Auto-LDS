"""Precondicion/reversa Tipo B de RF-03 (CP037/038/039/043/044) para el
año/semestre SUSTITUTO 2018-S2, semana 29 (combo #anno capado a 2018).
Autorizado por el usuario el 19/11/2026. Base `dbtecnica`.

Uso:  python precond_rf03_2018.py setup | estado | reversa
- setup:   inserta 12 medidores reales (mm_base_semestral, tipo P / fase T)
           en mm_base_contraste con aud_ing_rol='QAS16' (marca para la
           reversa exacta) y asegura el folio 1 de 2018-S2 (mm_folio_sup).
- estado:  muestra filas de mm_base_contraste y mm_folio_sup 2018.
- reversa: DELETE de las filas marcadas QAS16 y del folio 1 2018-S2.
- preparar_asociado: deja el 1er medidor asociado al folio 1 (sup_folio=1)
           para los casos que lo necesitan (CP037/CP039/CP044).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_framework"))
import informix_db as db  # noqa: E402

B = "dbtecnica"
CLIENTES = "35237, 45933, 52904, 172303, 262457, 298567, 309453, 336218, 345949, 352045, 450886, 488791"
FILTRO = "nro_empresa='7' AND anno=2018 AND TRIM(sem_anno)='S2' AND nro_semana=29"


def estado():
    f, _ = db.query(f"SELECT COUNT(*), SUM(CASE WHEN sup_folio IS NOT NULL THEN 1 ELSE 0 END) FROM mm_base_contraste WHERE {FILTRO}", base=B)
    print("mm_base_contraste 2018-S2 sem29 (total, con sup_folio):", f)
    f, _ = db.query("SELECT anno, sem_anno, nro_folio, estado, responsable, cant_medidores, aud_ing_rol FROM mm_folio_sup WHERE nro_empresa='7' AND anno=2018", base=B)
    print("mm_folio_sup 2018:", f)


def setup():
    f, _ = db.query(f"SELECT COUNT(*) FROM mm_base_contraste WHERE {FILTRO}", base=B)
    assert f[0][0] == 0, f"Ya hay {f[0][0]} filas, no se inserta de nuevo"
    n = db.ejecutar(f"""INSERT INTO mm_base_contraste (nro_empresa, anno, sem_anno, nro_semana, numero_cliente,
        numero_medidor, marca_medidor, estado, secuencia, tipo_contraste, fase, ruc_contratista, cuadrilla,
        fecha_real_ctr, hora_real_ctr, aud_ing_rol, aud_ing_fec)
        SELECT '7', s.anno, s.sem_anno, s.nro_semana, s.numero_cliente, s.numero_medidor, s.marca_medidor, 'N',
        (SELECT COUNT(*) FROM mm_base_semestral s2 WHERE s2.nro_empresa='7' AND s2.anno=2018 AND TRIM(s2.sem_anno)='S2'
           AND s2.nro_semana=29 AND s2.numero_cliente <= s.numero_cliente AND s2.numero_cliente IN ({CLIENTES})),
        s.tipo_contraste, s.fase, '20388101971', 1, TO_DATE('2018-07-16','%Y-%m-%d'), 800, 'QAS16', CURRENT
        FROM mm_base_semestral s WHERE s.nro_empresa='7' AND s.anno=2018 AND TRIM(s.sem_anno)='S2'
        AND s.nro_semana=29 AND s.numero_cliente IN ({CLIENTES})""", base=B)
    print("INSERT mm_base_contraste filas:", n)
    f, _ = db.query("SELECT COUNT(*) FROM mm_folio_sup WHERE nro_empresa='7' AND anno=2018 AND sem_anno='S2' AND nro_folio=1", base=B)
    if f[0][0] == 0:
        n = db.ejecutar("""INSERT INTO mm_folio_sup (nro_empresa, anno, sem_anno, nro_folio, estado, responsable,
            fecha_inicio, fecha_termino, cant_medidores, aud_ing_rol, aud_ing_fec)
            VALUES ('7', 2018, 'S2', 1, 'A', '100037', TO_DATE('2018-07-16','%Y-%m-%d'), TO_DATE('2018-07-21','%Y-%m-%d'), 12, 'QAS16', CURRENT)""", base=B)
        print("INSERT mm_folio_sup filas:", n)


def preparar_asociado():
    n = db.ejecutar(f"UPDATE mm_base_contraste SET sup_folio=1, sup_rolsel='QAS16', sup_fecsel=CURRENT WHERE {FILTRO} AND aud_ing_rol='QAS16' AND numero_cliente=35237", base=B)
    print("UPDATE medidor asociado al folio 1:", n)


def reset_estado(asociado=True):
    """Deja las 12 filas marcadas QAS16 sin ninguna asociacion al folio
    (sup_*=NULL, estado 'N') y, si asociado=True, con el 1er medidor
    (35237) asociado al folio 1 - estado inicial de CP037/039/044."""
    n = db.ejecutar(f"""UPDATE mm_base_contraste SET sup_folio=NULL, sup_obs=NULL, sup_rolsel=NULL, sup_fecsel=NULL,
        sup_rolsup=NULL, sup_fecsup=NULL, sup_calctr=NULL, sup_calpatron=NULL WHERE {FILTRO} AND aud_ing_rol='QAS16'""", base=B)
    print("reset filas:", n)
    db.ejecutar("""UPDATE mm_folio_sup SET estado='A', responsable='100037', fecha_inicio=TO_DATE('2018-07-16','%Y-%m-%d'),
        fecha_termino=TO_DATE('2018-07-21','%Y-%m-%d'), cant_medidores=12
        WHERE nro_empresa='7' AND anno=2018 AND sem_anno='S2' AND nro_folio=1""", base=B)
    if asociado:
        preparar_asociado()


def reversa():
    n1 = db.ejecutar(f"DELETE FROM mm_base_contraste WHERE {FILTRO} AND aud_ing_rol='QAS16'", base=B)
    n2 = db.ejecutar("DELETE FROM mm_folio_sup WHERE nro_empresa='7' AND anno=2018 AND sem_anno='S2' AND nro_folio=1", base=B)
    print("DELETE mm_base_contraste:", n1, "| DELETE mm_folio_sup:", n2)


if __name__ == "__main__":
    {"setup": setup, "estado": estado, "reversa": reversa, "preparar_asociado": preparar_asociado, "reset": reset_estado}[sys.argv[1]]()
    db.cerrar()
