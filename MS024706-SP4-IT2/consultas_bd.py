"""
consultas_bd.py - Consultas de SOLO LECTURA a Informix (Pruebas) para el Word detallado de MS024706-SP4-IT2, con el
contraste contra lo que la corrida imprimio en reportes/logs/CP-0XX.log. No escribe en la BD ni ejecuta CPxxx.py.
"""
import ast, re, sys, unicodedata
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent / "_framework"))
from informix_db import query

A01, A03, S01, N01, N02, N03 = "4000462", "100014", "3926791", "011000002", "1234567", "191004223"


def consultar(titulo, sql, base="dbtecnica"):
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
    """Literal de Python (lista/dict) impreso despues de `prefijo`, o None."""
    for l in lineas:
        if l.strip().startswith(prefijo):
            resto = l.strip()[len(prefijo):].split(" | ")[0].strip()
            try:
                return ast.literal_eval(resto)
            except (ValueError, SyntaxError):
                return None
    return None


class Cruce:
    def __init__(self):
        self.filas = []

    def add(self, dato, bd, pantalla, iguales=None):
        if pantalla is None:
            self.filas.append([dato, str(bd), "(no registrado en la corrida)", "Sin dato"])
            return
        ok = norm(bd) == norm(pantalla) if iguales is None else iguales
        self.filas.append([dato, str(bd) or "(vacío)", str(pantalla) or "(vacío)", "Coincide" if ok else "NO COINCIDE"])

    def lista(self, dato, bd, pantalla):
        """Compara dos listas de textos como conjuntos (sin tildes ni mayusculas)."""
        if pantalla is None:
            return self.add(dato, f"{len(bd)} registros", None)
        a, b = {norm(x) for x in bd}, {norm(x) for x in pantalla if not str(x).startswith("Seleccione")}
        dif = "" if a == b else f" | solo en BD: {sorted(a - b)} | solo en pantalla: {sorted(b - a)}"
        self.add(dato, f"{len(a)} opciones", f"{len(b)} opciones{dif}", a == b)


def suministro(numero):
    return [
        consultar(f"Suministro {numero}: datos del cliente", "SELECT numero_cliente, nombre, direccion, comuna, telefono\n  FROM cliente\n"
                  f" WHERE empresa = '7' AND numero_cliente = '{numero}'", "clientes"),
        consultar(f"Suministro {numero}: contactos visibles (los 3 más recientes)",
                  "SELECT FIRST 3 id_contacto, nombre, apellido_paterno, telef_predio, movil, fecha_creacion\n  FROM matf_contactos\n"
                  f" WHERE id_tipo_origen = 1 AND estado_registro <> 3 AND codigo = '{numero}'\n"
                  "   AND fecha_creacion >= CURRENT - 1 UNITS YEAR AND doc_identifica <> 'NO INDICA'\n ORDER BY fecha_creacion DESC"),
    ]


def sst():
    return consultar(f"Solicitud SST {S01} (pestaña Proyectos)", "SELECT nro_solicitud, nro_empresa, estado_solicitud, etapa_proceso\n  FROM pr_solicitudes\n"
                     f" WHERE nro_solicitud = '{S01}' AND nro_empresa = '7'")


def tipos(clasif):
    return consultar(f"Tipos de pedido de la clasificación {clasif}",
                     "SELECT t.nemotecnico, t.descripcion\n  FROM matf_tipo_pedido t, matf_clasif_pedido c\n"
                     f" WHERE t.id_clasif_pedido = c.id_clasif_pedido AND c.nemotecnico = '{clasif}' AND c.id_tipo_origen = 1\n"
                     "   AND c.id_empresa = '7' AND t.estado_registro <> 3 AND c.estado_registro <> 3\n ORDER BY 1")


def subtipos_ap():
    return consultar("Subtipos de Alumbrado Público y sus atributos",
                     "SELECT s.id_subtip_pedido, s.nemotecnico, s.descripcion, s.es_importante, s.ind_riesgo_vida, s.ind_requiere_pos, s.cantidad_postes\n"
                     "  FROM matf_subtip_pedido s, matf_tipo_pedido t, matf_clasif_pedido c\n"
                     " WHERE s.id_tipo_pedido = t.id_tipo_pedido AND t.id_clasif_pedido = c.id_clasif_pedido\n"
                     "   AND c.nemotecnico = 'T' AND c.id_tipo_origen = 1 AND t.nemotecnico = 'AP'\n"
                     "   AND s.id_empresa = '7' AND s.estado_registro <> 3\n ORDER BY 1")


def etiqueta(f, i_nem=0, i_desc=1):
    return f"{f[i_nem]} - {f[i_desc]}"


def para_caso(cp, capturas):
    """(consultas, filas_de_contraste) del caso."""
    log, cr = leer_log(cp), Cruce()
    q = suministro(A01)
    cli, con = q[0]["filas"], q[1]["filas"]
    cr.add(f"Suministro {A01} existe en la base comercial", "1 fila", f"{len(cli)} fila", len(cli) == 1)
    cr.add("Tiene contacto visible (documento informado)", f"{len(con)} contacto(s)", "requerido por la matriz", len(con) > 0)
    if cp in ("CP-006", "CP-017"):
        q += suministro(A03)
    if cp in ("CP-001", "CP-004", "CP-007", "CP-010"):
        q.append(sst())

    if cp == "CP-001":
        c = consultar("Catálogo de clasificaciones de pedido", "SELECT nemotecnico, descripcion\n  FROM matf_clasif_pedido\n"
                      " WHERE id_empresa = '7' AND estado_registro <> 3\n ORDER BY 1")
        q.append(c)
        cr.lista("Combo Clasificación", [etiqueta(f) for f in c["filas"]], valor_log(log, "Opciones del combo Clasificacion:"))
    if cp == "CP-002":
        for clasif, pref in (("C", "Tipos de C - CONSULTAS:"), ("T", "Tipos de T:")):
            c = tipos(clasif)
            q.append(c)
            cr.lista(f"Combo Tipo de pedido (clasificación {clasif})", [etiqueta(f) for f in c["filas"]], valor_log(log, pref))
    if cp in ("CP-005", "CP-007", "CP-008", "CP-009"):
        s = subtipos_ap()
        q.append(s)
        if cp == "CP-005":
            marcan = valor_log(log, "Subtipos que marcan Caso critico:")
            cr.add("Subtipos que marcan Caso crítico (es_importante=1 o riesgo de vida=1)", ", ".join(f[0] for f in s["filas"] if "1" in (f[3], f[4])),
                   None if marcan is None else ", ".join(m[0] for m in marcan))
        if cp == "CP-007":
            for req, pref in (("1", "Subtipos con poste:"), ("0", "Subtipos sin poste:")):
                cr.lista("Subtipos que " + ("requieren" if req == "1" else "no requieren") + " poste",
                         [f"{f[1]} - {f[2]}" for f in s["filas"] if (f[5] == "1") == (req == "1")], valor_log(log, pref))
    if cp == "CP-008":
        a = consultar(f"Poste N-01 {N01}: el servicio lo da por existente",
                      "SELECT FIRST 5 e.idu_poste, e.tipo_material, ml.potencia, p.cod_pastoral\n"
                      "  FROM ele_poste e, outer cap_pastoral p, outer (cap_lampara l, cap_mlampara ml)\n"
                      f" WHERE e.idu_poste = '{N01}' AND p.idu_poste = e.idu_poste AND l.idu_poste = e.idu_poste\n   AND ml.cod_lampara = l.cod_lampara")
        b = consultar(f"Poste N-02 {N02}: no existe", f"SELECT COUNT(*) AS existe FROM ele_poste WHERE idu_poste = '{N02}'")
        q += [a, b]
        cr.add(f"Poste {N01} existe", f"{len(a['filas'])} fila(s)", "aceptado sin aviso en pantalla", len(a["filas"]) > 0)
        cr.add(f"Poste {N02} no existe", f"existe = {b['filas'][0][0]}", "mensaje de poste inexistente", b["filas"][0][0] == "0")
    if cp == "CP-009":
        b = consultar(f"Bloqueo vigente del poste N-03 {N03}",
                      "SELECT b.codigo_elemento, b.fecha_hora_inicio, b.fecha_hora_fin, p.descripcion AS motivo\n  FROM matf_bloqueo_pedid b, matf_parametros p\n"
                      " WHERE b.id_tipo_elemento = 4 AND b.estado_registro != 3\n   AND CURRENT BETWEEN b.fecha_hora_inicio AND b.fecha_hora_fin\n"
                      f"   AND p.codigo = b.id_motivo AND p.tipo = 'MOTIVO_BLOQUEO' AND b.codigo_elemento = '{N03}'")
        q.append(b)
        dialogo = valor_log(log, "Dialogo con N-03:")
        motivo = b["filas"][0][3] if b["filas"] else ""
        cr.add("Motivo del bloqueo dentro del mensaje del diálogo", motivo or "(sin bloqueo vigente)", dialogo,
               bool(motivo) and norm(motivo) in norm(dialogo or ""))
    if cp in ("CP-011", "CP-012") and cli and con:
        tel_cli, fijo, movil = cli[0][4], con[0][3], con[0][4]
        esperado = fijo if fijo not in ("", "0") else tel_cli
        resp = next((re.search(r"telefonoFijo1='(.*?)' contacto.telefonoMovil='(.*?)'", l) for l in log if "telefonoFijo1=" in l), None)
        origen = "telef_predio del contacto" if fijo not in ("", "0") else "respaldo: cliente.telefono, el contacto no tiene fijo"
        cr.add(f"contacto.telefonoFijo1 del servicio ({origen})", esperado, resp.group(1) if resp else None)
        cr.add("contacto.telefonoMovil del servicio (movil del contacto más reciente)", movil, resp.group(2) if resp else None)
        if cp == "CP-011":
            v1 = valor_log(log, "Seccion A con V-01:")
            fx = valor_log(log, "Seccion A con speech 4567890:")
            cr.add("Plantilla, número del speech celular: campo Teléfono", esperado, v1["telefono"] if v1 else None)
            cr.add("Plantilla, número del speech fijo: campo Celular", movil, fx["celular"] if fx else None)
            if v1:
                cr.add("Plantilla: cliente", cli[0][1], v1["cliente"])
    return q, cr.filas
