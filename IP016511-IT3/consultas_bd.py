"""
consultas_bd.py - Consultas de SOLO LECTURA a Informix (Pruebas, base sifco) para el Word detallado de IP016511-IT3, con el contraste
contra lo que la corrida imprimio en reportes/logs/CP01.log. No escribe en la BD ni ejecuta CPxxx.py.
Comprobantes de Emision Documentos Venta: sifco.liv_preventa (cabecera, nro_solicitud = campo SST) y sifco.liv_det_preventa (detalle).
Uso:  python consultas_bd.py antes     -> foto previa (guarda bd_antes.json; correr ANTES del caso)
"""
import ast, json, re, sys, unicodedata
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent / "_framework"))
from informix_db import query

SST_ESPERADO = "1234567"
GLOSA = "PRUEBA IP016511-IT3 SST POR PORTAPAPELES"
CAB = ("correlativoventa, lib_codigo, serie, numdocu, nro_solicitud, glosagenerica, estado, rutcliente, nomcliente, operacion_comercial_sap,\n"
       "       valtotal, aud_rol, aud_fecha, fechor_ingreso, fechor_envio, fechor_aprobacion, fechor_rechazo_sap, plataforma")


def consultar(titulo, sql, base="sifco"):
    assert sql.lstrip().lower().startswith("select"), "solo lectura"
    filas, cols = query(sql, base=base)
    filas = [["" if v is None else str(v).strip() for v in f] for f in filas]
    return {"titulo": titulo, "base": base, "sql": sql, "cabecera": [str(c) for c in cols], "filas": filas,
            "hora": datetime.now().strftime("%d/%m/%Y %H:%M")}


def norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode()
    return " ".join(t.upper().split())


def leer_log(cp):
    ruta = RAIZ / "reportes" / "logs" / f"{cp}.log"
    lineas = []
    for l in ruta.read_bytes().splitlines() if ruta.exists() else []:
        try:
            lineas.append(l.decode("utf-8"))
        except UnicodeDecodeError:
            lineas.append(l.decode("cp1252", "replace"))
    return lineas


def valor_log(lineas, prefijo):
    for l in lineas:
        if l.strip().startswith(prefijo):
            completo = l.strip()[len(prefijo):].strip()
            for resto in (completo, completo.split(" | ")[0].strip()):
                try:
                    return ast.literal_eval(resto)
                except (ValueError, SyntaxError):
                    continue
            return None
    return None


class Cruce:
    def __init__(self):
        self.filas = []

    def add(self, dato, bd, pantalla, iguales=None):
        if pantalla is None:
            self.filas.append([dato, str(bd) or "(vacío)", "(no registrado en la corrida)", "Sin dato"])
            return
        ok = norm(bd) == norm(pantalla) if iguales is None else iguales
        self.filas.append([dato, str(bd) or "(vacío)", str(pantalla) or "(vacío)", "Coincide" if ok else "NO COINCIDE"])


SQL_ULTIMOS = f"SELECT FIRST 5 {CAB}\n  FROM liv_preventa\n WHERE lib_codigo = '102'\n ORDER BY correlativoventa DESC"


def antes():
    c = consultar("Foto previa: últimos 5 comprobantes del libro 102 (antes de la corrida)", SQL_ULTIMOS)
    mx = consultar("Foto previa: último correlativo de liv_preventa", "SELECT MAX(correlativoventa) AS max_correlativo\n  FROM liv_preventa")
    (RAIZ / "bd_antes.json").write_text(json.dumps({"ultimos": c, "max": mx}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("bd_antes.json guardado:", mx["filas"], "a las", mx["hora"])


def para_caso(cp, capturas):
    """(consultas, filas_de_contraste) del caso."""
    log, cr, q = leer_log(cp), Cruce(), []
    previa = json.loads((RAIZ / "bd_antes.json").read_text(encoding="utf-8")) if (RAIZ / "bd_antes.json").exists() else None
    if previa:
        q += [previa["ultimos"], previa["max"]]
    res = valor_log(log, "Resultado Grabar:")
    corr = (res or {}).get("correlativo") or ""
    if not corr:
        if previa:
            q.append(consultar("Comprobantes registrados DESPUÉS de la foto previa (libro 102)",
                               f"SELECT {CAB}\n  FROM liv_preventa\n WHERE lib_codigo = '102' AND correlativoventa > {previa['max']['filas'][0][0]}\n ORDER BY correlativoventa"))
        cr.add("Comprobante generado por la corrida", "(consultar la sección anterior)", "la corrida no obtuvo correlativo", False)
        return q, cr.filas
    cab = consultar(f"Comprobante generado: correlativo {corr} (cabecera, SST y auditoría)",
                    f"SELECT {CAB}\n  FROM liv_preventa\n WHERE correlativoventa = {corr}")
    det = consultar(f"Detalle del comprobante {corr} (producto y CR)",
                    "SELECT correlativoventa, lineaventa, cargo, descargo, precio, valorconsumo, ivacargo, cr, nro_solicitud\n"
                    f"  FROM liv_det_preventa\n WHERE correlativoventa = {corr}")
    regla = consultar("Regla del SST: comprobantes de hoy con Nro. Solicitud de más de 7 caracteres o no numérico",
                      "SELECT COUNT(*) AS incumplen\n  FROM liv_preventa\n WHERE DATE(fechor_ingreso) = TODAY AND TRIM(nro_solicitud) <> ''\n"
                      "   AND (LENGTH(TRIM(nro_solicitud)) > 7 OR TRIM(nro_solicitud) MATCHES '*[^0-9]*')")
    q += [cab, det, regla]
    if cab["filas"]:
        c = dict(zip(cab["cabecera"], cab["filas"][0]))
        cr.add("Nro. Solicitud (SST) guardado (valor pegado: 123456789)", c["nro_solicitud"], SST_ESPERADO)
        cr.add("Número del comprobante", f"{c['serie']}-{c['numdocu']}", f"{res.get('serie')}-{res.get('numero')}")
        cr.add("Libro", c["lib_codigo"], "102")
        cr.add("Operación comercial", c["operacion_comercial_sap"], "ZV01")
        cr.add("Glosa genérica", c["glosagenerica"], GLOSA)
        cr.add("RUC del cliente", c["rutcliente"], "20100128056")
        cr.add("Estado del comprobante (A = aprobado por SAP)", c["estado"], "A", c["estado"] == "A" and "OFICIALIZADO" in str(res.get("estado", "")).upper())
        hoy = datetime.now().strftime("%Y-%m-%d")
        cr.add("Fecha de auditoría (aud_fecha) es la de hoy", c["aud_fecha"], hoy)
        cr.add("Auditoría: rol/usuario que grabó (aud_rol)", c["aud_rol"], c["aud_rol"], bool(c["aud_rol"]))
        cr.add("Ingreso y aprobación registrados", f"{c['fechor_ingreso']} / {c['fechor_aprobacion']}", "ambos con fecha", bool(c["fechor_ingreso"]) and bool(c["fechor_aprobacion"]))
    if det["filas"]:
        d = dict(zip(det["cabecera"], det["filas"][0]))
        cr.add("Producto del detalle", d["cargo"], "5103")
        cr.add("CR del detalle", d["cr"], "23510")
    cr.add("Comprobantes de hoy que incumplen la regla del SST", regla["filas"][0][0], "0", regla["filas"][0][0] == "0")
    return q, cr.filas


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "antes":
        antes()
