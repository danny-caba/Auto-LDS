"""
generar_word_detallado.py - Word de EVIDENCIA DETALLADA por caso (PR000349-SP23, Recupero / CNR).

Arma CP-0XX/CP-0XX_Evidencia-Detallada.docx desde lo que ya esta en la carpeta del caso: capturas (ya ANOTADAS en vivo por
capturar_paso), _capturas.json (paso y estado de pantalla de cada captura) y, si existe, CPxxx/anotadas/ + hallazgo confirmado.
No ejecuta nada contra la aplicacion ni importa CPxxx.py (su rmtree borraria la evidencia).
Uso:  python generar_word_detallado.py [CP-001 ...]
"""
import json, re, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "_framework"))
from word_detallado import Doc, par, run, tabla
sys.path.insert(0, str(Path(__file__).resolve().parent))
from informix_db import query

RAIZ = Path(__file__).resolve().parent
MATRIZ = json.load(open(RAIZ / "matriz_casos.json", encoding="utf-8"))
RFN = json.load(open(RAIZ / "rf_nombres.json", encoding="utf-8"))
FALLIDOS = json.load(open(RAIZ / "casos_fallidos_confirmados.json", encoding="utf-8")) if (RAIZ / "casos_fallidos_confirmados.json").exists() else {}
ETQ = {}
BASE = "select cod_artefacto, descripcion, potencia_watt, uso_diario_hr, horas_uso from artefac where empresa = 7"
CONSULTAS = {
    "CP044": [("Artefacto 024 (existente) y 099 (no debe existir)", BASE + " and cod_artefacto in ('024','099') order by cod_artefacto")],
    "CP061": [("Artefacto 024 después de Cancelar (no debe cambiar)", BASE + " and cod_artefacto = '024'")],
    "CP068": [("Fuente de la matriz: descripciones con STEREO", BASE + " and upper(descripcion) like '%STEREO%' order by descripcion")],
    "CP069": [("Total de artefactos y largo máximo de descripción", "select count(*) as artefactos, max(length(descripcion)) as largo_max from artefac")],
    "CP071": [("Artefactos usados en el caso", BASE + " and cod_artefacto in ('007','024') order by cod_artefacto")],
    "CP078": [("Descripciones con HORNILLAS", BASE + " and upper(descripcion) like '%HORNILLAS%' order by descripcion"),
              ("Descripción en minúsculas", BASE + " and upper(descripcion) like '%EST ES UNA PRUEBA%'")],
    "CP055": [("Total de registros de calificación durante la corrida", "select count(*) as registros from cnr_irregularidad"),
              ("IRR141 e IRR142 (retiradas temporalmente: no deben devolver filas)", "select codigo, indica_hurto from cnr_irregularidad where codigo in ('IRR141','IRR142')")],
    "CP056": [("Indicadores usados en el caso", "select codigo, indica_hurto from cnr_irregularidad where codigo in ('IRR010','IRR022','IRR141') order by codigo")],
}
OBSERVACIONES = {
    "CP097": "La marca SCH está en la 2.ª página del catálogo (ordenado por descripción), por eso el script la busca por código antes de seleccionarla. Para grabar se insertó temporalmente CR_CNR 23520 (retirada al terminar) y medcnr del expediente 2003/142942 se restauró idéntica al respaldo. Defecto H003: cancelar en los catálogos de Color y Estado borra el valor previo, y la grabación lo persiste vacío (ver sección Hallazgo).",
    "CP055": "Al 16/12/2026 las 57 irregularidades tenían calificación. Para probar el caso se retiraron temporalmente IRR141 e IRR142 (con respaldo, restauradas al terminar), por eso el total es 55 y no 31. IRR131 sí tiene calificación en los datos actuales.",
    "CP056": "IRR141 estaba calificada (N); se retiró temporalmente su fila para el paso 2 y se restauró al terminar.",
    "CP061": "El paso 6 (usuario con solo lectura) no se ejecutó: no se dispone de una cuenta sin permisos de escritura y eliminación. El caso queda parcial.",
    "CP069": "La matriz indica 34 artefactos; el 16/12/2026 la BD de Pruebas tiene 32. Se contrasta contra la BD.",
    "CP071": "La matriz indica uso diario 3 para el 007; el 16/12/2026 la BD tiene 2. Se contrasta contra la BD.",
}

# ---- Consultas de expedientes (CP034-CP041) ----
_CNR = "select sucursal, ano_expediente, nro_expediente, numero_cliente, nro_acta, nro_notificacion_char, cod_estado_result from cnr where "
_E1 = ("Expediente de control 0000/1997/30231", _CNR + "sucursal='0000' and ano_expediente=1997 and nro_expediente=30231")
_SUST = "Varios datos de control de la matriz no existen así en Pruebas (16/12/2026); se usaron equivalentes reales. "
CONSULTAS.update({
    "CP034": [_E1, ("Expedientes del cliente 789795", _CNR + "numero_cliente=789795"), ("Expedientes con acta 16563 o 123-456 (matriz)", _CNR + "nro_acta in ('16563','123-456')")],
    "CP035": [_E1, ("Número 50000 en 1997 (no debe devolver filas)", _CNR + "sucursal='0000' and ano_expediente=1997 and nro_expediente=50000")],
    "CP036": [("Acta 16563", _CNR + "nro_acta='16563'"), ("Acta 1743 en la sucursal 0000", _CNR + "sucursal='0000' and nro_acta='1743' order by ano_expediente, nro_expediente"),
              ("Actas de la matriz (no deben existir)", _CNR + "nro_acta in ('123-456','909090')")],
    "CP037": [_E1, ("Número 999999 (no debe devolver filas)", _CNR + "sucursal='0000' and nro_expediente=999999")],
    "CP038": [("Expedientes seleccionados", _CNR + "(sucursal='0000' and ano_expediente=1997 and nro_expediente=30231) or (sucursal='4100' and ano_expediente=1996 and nro_expediente=10657) or (sucursal='0000' and ano_expediente=2005 and nro_expediente=153316)")],
    "CP039": [("Expedientes con acta 1743 en la sucursal 0000 (7 esperados)", _CNR + "sucursal='0000' and nro_acta='1743' order by ano_expediente, nro_expediente")],
    "CP040": [("Expedientes usados", _CNR + "sucursal='0000' and ((ano_expediente=1997 and nro_expediente=30231) or (ano_expediente=2005 and nro_expediente=153316))")],
    "CP041": [("Expedientes del titular 789795", _CNR + "numero_cliente=789795")],
})
OBSERVACIONES.update({
    "CP034": _SUST + "El acta 123-456 no existe: se usó 16563. La consulta por número exige además el año (1997).",
    "CP035": _SUST + "El número 50000 se consultó en el año 1997.",
    "CP036": _SUST + "123-456 se reemplazó por 16563 (notificación ACNR..26) y 909090 por 1743, que corresponde a varios expedientes. El campo N° Acta recorta la notificación y el mensaje habla de 'Nro. Notificación'.",
    "CP037": _SUST + "999999 se consultó con el año 2021.",
    "CP038": _SUST + "El expediente 10657 de la sucursal 4100 es del año 1996 (la matriz dice 2021).",
    "CP039": "La consulta exige un criterio, no permite listar toda la sucursal 0000: la paginación se probó con el acta 1743 (7 expedientes, 2 páginas).",
    "CP040": "La consulta de 'toda la sucursal 0000' se reemplazó por el expediente 1997-30231, porque la pantalla exige un criterio.",
    "CP041": _SUST + "El paso 5 (usuario sin permiso de lectura) no se ejecutó: no se dispone de esa cuenta. El caso queda parcial.",
})
# ---- Calculo del CNR (CP007-CP010, CP067) ----
_DA = "select sucursal, ano_expediente, nro_expediente, cod_irregularidad, inf_disponible, consumo_facturado, dato_registrado, fecha_lec_ini, lectura_ini, fecha_lec_fin, lectura_fin from cnr_dato_anterior where "
_C168 = ("Expediente 0000/2009/168900 (igual antes y después de la corrida)", "select numero_cliente, tarifa, clave_tarifa, cod_irregularidad, inf_disponible, dato_registrado, consumo_no_reg, monto_cal_cnr from cnr where sucursal='0000' and ano_expediente=2009 and nro_expediente=168900")
def _da(s, a, n):
    return (f"Dato anterior {s}/{a}/{n}", _DA + f"sucursal='{s}' and ano_expediente={a} and nro_expediente={n}")
CONSULTAS.update({
    "CP007": [_da("0000", 2002, 127385), _da("0000", 1997, 24444), _da("3100", 1995, 5610)],
    "CP008": [_C168],
    "CP009": [_da("0000", 2002, 127385), _da("0000", 1997, 24444), _da("0000", 1998, 46753), _da("0000", 1997, 30231)],
    "CP010": [_da("0000", 2002, 127385)],
    "CP067": [("Áreas habilitadas para la sucursal 0000 (CR_CNR; 23520 no figura)", "select codigo, fecha_activacion, fecha_desactivac from tabla where nomtabla='CR_CNR' and sucursal='0000' order by codigo"), _C168],
})
OBSERVACIONES.update({
    "CP008": "El paso 3 (archivo retirado de la ruta del servidor) no es observable desde el navegador. El caso queda parcial.",
    "CP009": "La matriz indica dato de cálculo 1,69 para 0000/1997/30231; en Pruebas el dato anterior es 0,00.",
    "CP010": "Los pasos 4 y 5 (usuario sin permiso de lectura) no se ejecutaron: no se dispone de esa cuenta. El caso queda parcial.",
    "CP067": "Se usó DCABA_DW, cuya área 23520 no figura en CR_CNR de la sucursal 0000.",
})
# ---- Calculo del CNR con CR habilitado temporalmente (CP003-CP005, CP093) ----
def _cnr(anio, n):
    return (f"Expediente 0000/{anio}/{n} (igual antes y después de la corrida)", f"select numero_cliente, tarifa, cod_irregularidad, inf_disponible, consumo_facturado, consumo_no_reg, monto_cal_cnr, meses from cnr where sucursal='0000' and ano_expediente={anio} and nro_expediente={n}")
CONSULTAS.update({"CP003": [_cnr(2004, 148876)], "CP004": [_cnr(2009, 168900)], "CP005": [_cnr(2010, 170047), _cnr(1999, 78218)], "CP093": [_cnr(1999, 78218)]})
_CR = "Para calcular se habilitó temporalmente el CR 23520 en CR_CNR (autorizado) y se retiró al terminar. No se grabó ningún expediente. "
OBSERVACIONES.update({
    "CP003": _CR + "Con el catálogo actual la combinación de 148876 con información de lectura no tiene fórmula, así que el consumo calculado con lecturas no se pudo observar y tampoco se grabó. El caso queda parcial.",
    "CP004": _CR.strip(),
    "CP005": _CR + "El expediente 78218 es del año 1999 en Pruebas (la matriz dice 2021).",
    "CP093": _CR + "Se usó 0000/1999/78218 porque su combinación tiene fórmula y deja un resultado en pantalla (la de 168900 no la tiene).",
})
# ---- CP006, CP011, CP012 (17/12) ----
CONSULTAS.update({"CP006": [_cnr(2009, 168900)], "CP011": [("Dato anterior de 0000/2002/127385", "select * from cnr_dato_anterior where sucursal='0000' and ano_expediente=2002 and nro_expediente=127385")],
    "CP012": [("Expediente 0000/2009/168900 (restaurado tras la corrida)", "select cod_calculista, valor_kwh, consumo_no_reg, monto_cal_cnr from cnr where sucursal='0000' and ano_expediente=2009 and nro_expediente=168900"),
              ("Expediente con calculista registrado", "select cod_calculista, numero_cliente from cnr where sucursal='0000' and ano_expediente=2000 and nro_expediente=91153")]})
OBSERVACIONES.update({
    "CP006": "Bloqueado por datos: el catálogo de factores de la sucursal 0000 no tiene filas en Pruebas. No se grabó el expediente.",
    "CP011": "Bloqueado por datos: no hay factor en el catálogo que modificar. No se cambió ningún dato.",
    "CP012": _CR.split("No se grabó")[0] + "Al pulsar Actualizar, con una combinación sin fórmula, el sistema avisó 'Cálculo Actualizado' y grabó CNR 0 y recupero 0 sobre los valores previos (16 kWh, S/ 5,11); la fila se restauró desde su respaldo. El paso 6 (usuarios sin permiso y de otra sucursal) y la revisión de la bitácora no se ejecutaron.",
})
ESTADOS = {"CP006": ("BLOQUEADO - catálogo de factores vacío", "E67E00"), "CP011": ("BLOQUEADO - catálogo de factores vacío", "E67E00"),
           "CP012": ("NO OK por confirmar - sin campo Calculista y el listado incluye la dirección del titular", "C00000")}
PARCIALES = {"CP003": "PARCIAL - campos, obligatoriedad y mensajes OK; consumo con lecturas no observable (sin fórmula)",
             "CP008": "PARCIAL - pasos 1, 2, 4 y 5 OK; paso 3 no observable desde el navegador",
             "CP010": "PARCIAL - pasos 1 a 3 OK; pasos 4 y 5 bloqueados (sin cuenta sin permiso de lectura)",
             "CP061": "PARCIAL - pasos 1 a 5 OK; paso 6 bloqueado (sin cuenta de solo lectura)",
             "CP041": "PARCIAL - pasos 1 a 4 OK; paso 5 bloqueado (sin cuenta sin permiso de lectura)"}


# ---- RF-02 solo consulta (17/12) ----
def _q(t, anio, n, cols="*"):
    return (f"{t} de 0000/{anio}/{n}", f"select {cols} from {t} where sucursal='0000' and ano_expediente={anio} and nro_expediente={n}")
CONSULTAS.update({"CP019": [_q("cnr", 2005, 153316, "numero_cliente, nro_acta, monto_fac, monto_cal_cnr, consumo_no_reg"), _q("cnr", 2009, 168900, "numero_cliente, nro_acta, monto_fac, monto_cal_cnr, consumo_no_reg")],
    "CP021": [_q("medcnr", 2003, 142942, "numero_medidor, marca_medidor, constante, medidor_principal"), ("Medidor del cliente 1041300", "select numero_medidor, marca_medidor, estado from medid where numero_cliente=1041300")],
    "CP025": [_q("medcnr", 2003, 142942, "numero_medidor, marca_medidor, lectura, medidor_principal")],
    "CP026": [_q("artecnr", 1996, 12252, "cod_artefacto, cantidad, potencia, meses"), _q("artecnr", 1998, 47426, "cod_artefacto, cantidad, potencia, meses"), _q("artecnr", 2001, 116685, "cod_artefacto, cantidad, potencia, meses")],
    "CP031": [], "CP096": [_q("cnr", 2005, 153316, "numero_cliente, cod_estado_result")]})
OBSERVACIONES.update({
    "CP019": "El listado imprime los importes sin decimales: 5,00 donde la pantalla y la BD muestran 5,11, y 832,00 donde muestran 832,55. El expediente 4100/2021/10657 de la matriz no existe en Pruebas y se usó 0000/2009/168900. No se probó el usuario sin permiso de lectura.",
    "CP021": "En Pruebas 0000/2005/153316 no tiene medidores grabados (la matriz indica 3): se usó 0000/2003/142942 como expediente con medidores y 153316 como expediente sin medidores.",
    "CP025": "Se usó 0000/2003/142942 porque 153316 no tiene medidores grabados en Pruebas. No se grabó.",
    "CP026": "Se usaron expedientes que sí tienen artefactos en Pruebas. Sin artefactos, la grilla muestra una fila vacía de ingreso y total 0.",
    "CP031": "El catálogo devuelve todos los artefactos en una sola página, por lo que la paginación no se pudo observar. El orden es por código, que no siempre coincide con el alfabético por descripción.",
    "CP096": "Sin expediente leído, Cálculo CNR, Medidores y Artefactos informan y no abren; Consulta de expedientes sí se abre. Falta confirmar si la matriz debe incluir la consulta en esa regla.",
})
ESTADOS.update({"CP019": ("NO OK por confirmar - el listado pierde los decimales de los importes", "C00000"),
    "CP096": ("NO OK por confirmar - Consulta de expedientes se abre sin expediente leído", "C00000")})
PARCIALES_RF02 = {"CP031": "PARCIAL - búsqueda y sin coincidencias OK; paginación no observable"}
PARCIALES.update(PARCIALES_RF02)


# ---- RF-02 CP020, CP023, CP094, CP095 (17/12) ----
_CLI = ("Cliente 1947545 sin alta tras los intentos", "select tiene_cnr, act_cnr, categoria from cliente where numero_cliente=1947545")
_EXPS = ("Expedientes del cliente 1947545 (debe ser 0)", "select count(*) from cnr where numero_cliente=1947545")
CONSULTAS.update({"CP020": [("Indicadores de hurto (sin cambios)", "select count(*) from cnr_irregularidad")],
    "CP023": [_q("medcnr", 2003, 142942, "numero_medidor, marca_medidor, clave_montri, medidor_principal")], "CP094": [_CLI, _EXPS], "CP095": [_CLI, _EXPS]})
OBSERVACIONES.update({
    "CP020": "Para calcular se habilitó temporalmente el CR 23520 en CR_CNR y se retiró al terminar; no se grabó nada. El paso 4 no se ejecutó porque Mantenimiento de Inspectores no carga. Se usó 0000/1999/78218 para el cálculo.",
    "CP023": "Se usó 0000/2003/142942 porque 153316 no tiene medidores grabados. Cada intento inválido informó su mensaje y medcnr quedó igual. El paso 6, grabar la grilla correcta, no se ejecutó.",
    "CP094": "La matriz usa 1947516, que ya tiene expediente y CNR vigente; se usó 1947545. Los cuatro datos faltantes se informan y no se graba. Al faltar la actividad, el foco queda en Categoría y no en Actividad.",
    "CP095": "Se usó 1947545. Cada fecha fuera de rango y la solicitud inexistente se informan y no se graba. Aparte: con 'Citado para el' en una fecha futura (24/12/2026) Actualizar respondió 'Error, Fecha Mayor que la Actual'; para probar la solicitud se puso la fecha de hoy. El campo de solicitud admite solo 7 dígitos.",
})
ESTADOS.update({"CP094": ("NO OK por confirmar - sin actividad, el foco no vuelve a ese campo", "C00000")})
PARCIALES.update({"CP020": "PARCIAL - confirmación y estado inicial OK; Inspectores no probado", "CP023": "PARCIAL - rechazos OK; grabación válida no ejecutada"})


# ---- CP013 (17/12) ----
CONSULTAS.update({"CP013": [("Cliente 1947539 (restaurado tras la prueba)", "select tiene_cnr, act_cnr, categoria from cliente where numero_cliente=1947539"),
    ("Expedientes del cliente 1947539 (restaurado: 0)", "select count(*) from cnr where numero_cliente=1947539")]})
OBSERVACIONES.update({"CP013": "Durante la corrida, en BD: expediente nuevo 0000/2026/220048 en cnr, una fila en hiscnr y el cliente con tiene_cnr N->S y actividad CNR 1->2. Se restauró al terminar (el número de expediente queda consumido). Con 'Citado para el' en fecha futura el alta se rechaza ('Error, Fecha Mayor que la Actual'), así que se usó la fecha de hoy."})

# ---- 19/12/2026: casos de escritura, RF-03/05/06 y NO OK por validar; estado tomado del ultimo reporte ----
_T = lambda nom, codigos, suc="0000": (f"tabla {nom} en la sucursal {suc} ({', '.join(codigos)})",
    f"select codigo, descripcion, valor, valor_alf from tabla where nomtabla='{nom}' and sucursal='{suc}' and codigo in ({', '.join(repr(c) for c in codigos)}) order by codigo")
_ART = lambda cods: ("Artefactos " + ", ".join(cods) + " (estado tras restaurar)", BASE + " and cod_artefacto in (" + ", ".join(repr(c) for c in cods) + ") order by cod_artefacto")
CONSULTAS.update({
    "CP001": [], "CP002": [("Expedientes 30231 y 78217", "select sucursal, ano_expediente, nro_expediente, numero_cliente, tarifa, clave_tarifa from cnr where sucursal='0000' and nro_expediente in (30231, 78217)")],
    "CP014": [_q("medcnr", 2003, 142942, "numero_medidor, marca_medidor, lectura, medidor_principal"),
              ("Medidor 3111359 (existe en el maestro, cliente 580373) y 311135 (el valor cortado, no existe)", "select numero_medidor, marca_medidor, numero_cliente, estado from medid where numero_medidor in (3111359, 311135)"),
              ("Tipo y largo de las columnas del número de medidor (coltype 2 = INTEGER)", "select t.tabname, c.colname, c.coltype, c.collength from syscolumns c, systables t where t.tabid = c.tabid and t.tabname in ('medid','medcnr') and c.colname = 'numero_medidor'"),
              ("Medidores del maestro por cantidad de dígitos", "select length(trim(cast(numero_medidor as varchar(20)))) as digitos, count(*) as medidores from medid group by 1 order by 1"),
              ("Medidores de expedientes (medcnr) por cantidad de dígitos", "select length(trim(cast(numero_medidor as varchar(20)))) as digitos, count(*) as filas from medcnr group by 1 order by 1")],
    "CP017": [("Expedientes de la prueba (restaurados: 3 filas)", "select sucursal, ano_expediente, nro_expediente, numero_cliente from cnr where sucursal='0000' and ((ano_expediente=2005 and nro_expediente=153316) or (ano_expediente=1996 and nro_expediente=3749) or (ano_expediente=1998 and nro_expediente=47426)) order by ano_expediente"),
              ("Clientes de esos expedientes (tiene_cnr restaurado a S)", "select numero_cliente, tiene_cnr from cliente where numero_cliente in (1041300, 972771, 127343)"),
              _q("medcnr", 1998, 47426, "numero_medidor, marca_medidor"), _q("artecnr", 1998, 47426, "cod_artefacto, cantidad, potencia, meses")],
    "CP024": [_q("medcnr", 2005, 153316, "numero_medidor, marca_medidor")],
    "CP027": [_q("artecnr", 2001, 116685, "cod_artefacto, cantidad, potencia, meses")],
    "CP029": [_q("artecnr", 2001, 116685, "cod_artefacto, cantidad, potencia, meses")],
    "CP097": [_q("medcnr", 2003, 142942, "numero_medidor, marca_medidor, medidor_principal")],
    "CP045": [_ART(["024", "032", "034"])], "CP046": [_ART(["002", "003"])], "CP047": [_ART(["002", "015"])],
    "CP057": [("IRR131 (restaurada a N)", "select codigo, indica_hurto from cnr_irregularidad where codigo='IRR131'")],
    "CP058": [_T("INFDIS", ["INF101", "INF116"])], "CP059": [_T("INFDIS", ["INF101"])],
    "CP060": [_T("IRREGU", ["IRR111", "IRR141"])], "CP064": [_T("IRREGU", ["IRR021", "IRR111"]), ("Tipos de irregularidad de la sucursal 0000 (9; la pantalla muestra 5)", "select codigo, descripcion from tabla where nomtabla='TIPIRR' and sucursal='0000' order by codigo"), ("Irregularidades por tipo (columna valor)", "select valor as tipo, count(*) as irregularidades from tabla where nomtabla='IRREGU' and sucursal='0000' group by 1 order by 1")],
    "CP066": [_T("IRREGU", ["IRR141"])], "CP072": [_T("IRREGU", ["IRR098", "IRR111", "IRR143"]), _T("INFDIS", ["INFR1"])],
    "CP073": [_T("IRREGU", ["IRR111", "IRR143"]), _T("INFDIS", ["INF117"]), _T("TIPIRR", ["16"])],
    "CP074": [_T("IRREGU", ["IRR111", "IRR141"])], "CP075": [_T("TIPIRR", ["11", "12", "15"])], "CP077": [_T("INFDIS", ["INF116"])],
})
OBSERVACIONES.update({
    "CP017": "Se agregó temporalmente la fila RL_CNR/DACD en la tabla `tabla` para habilitar Eliminar y se retiró al terminar. 0000/2005/153316 y 0000/1996/3749 no tienen medidores ni artefactos en Pruebas (la matriz indica 3 medidores y 1 artefacto / 2 artefactos): la cascada se comprobó con 0000/1998/47426 (1 medidor y 2 artefactos). Los pasos 8 y siguientes (quitar y devolver LUZGENACT en funcion) no se ejecutaron: la cuenta de BD no tiene permiso UPDATE. Los expedientes y clientes se restauraron al terminar.",
    "CP014": "La matriz usa 0000/2005/153316 con 3 medidores y el medidor 55466882 MET; en Pruebas ese expediente no tiene medidores, por eso se usó 0000/2003/142942 y el medidor 3111359 TEC (existe en el maestro). La grabación fue rechazada: no se modificó medcnr (respaldo y restauración verificados).",
    "CP024": "Los medidores de la matriz (142470, 14645 y 1274706) no existen en Pruebas: la prueba se hizo con una fila vacía. Los pasos 5 a 8 (quitar y devolver LUZGENACT) no se ejecutaron: sin permiso UPDATE sobre funcion.",
})
PARCIALES.update({"CP017": "PARCIAL - baja, confirmación y cascada OK; pasos de rol (LUZGENACT) no ejecutados"})

def _estados_reporte():
    import glob
    out = {}
    try:
        f = sorted(glob.glob(str(RAIZ / "reportes" / "reporte_consolidado_*.json")))[-1]
        for c in json.load(open(f, encoding="utf-8"))["detalle"]:
            out[c["cp"]] = c
    except Exception:
        pass
    return out
REPORTE = _estados_reporte()

def estado_de(cp, fall):
    if cp in ESTADOS:
        return ESTADOS[cp]
    if fall:
        return ("FALLIDO - hallazgo " + fall["hallazgo"], "C00000")
    r = REPORTE.get(cp, {})
    if r.get("resultado") == "NO OK":
        return ("NO OK por confirmar - " + (r.get("detalle") or "")[:300], "C00000")
    if r.get("resultado") == "BLOQUEADO":
        return ("BLOQUEADO - " + (r.get("motivo_confirmado") or r.get("detalle") or "")[:300], "E67E00")
    if cp in PARCIALES:
        return (PARCIALES[cp], "E67E00")
    return ("OK - el comportamiento coincide con lo esperado", "1E7E34")

def cambios_bd(cp):
    f = RAIZ / "reportes" / f"bd_{cp}.txt"
    if not f.exists():
        return []
    lineas = [l.strip() for l in f.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
    return lineas

_PARC_JSON = RAIZ / "casos_parciales.json"
if _PARC_JSON.exists():
    for _k, _v in json.load(open(_PARC_JSON, encoding="utf-8")).items():
        if not _k.startswith("_"):
            PARCIALES.setdefault(_k, "PARCIAL - " + _v["motivo"])
OBSERVACIONES["CP023"] = "Se usó 0000/2003/142942 porque 153316 no tiene medidores grabados. Cada intento inválido informó su mensaje y la grilla correcta se grabó (paso 6); medcnr se restauró al terminar. El paso 5 (medidor no disponible 52986063, de 8 dígitos) no es reproducible por un usuario: el campo Número admite 6 caracteres (hallazgo H002) y el script cargó el valor forzándolo."


def humanizar(d):
    t = d.replace("_", " ").strip()
    return t[:1].upper() + t[1:]


def armar(cp):
    carpeta = RAIZ / cp
    m = MATRIZ[cp]
    fall = FALLIDOS.get(cp)
    pngs = sorted(carpeta.glob(f"{cp}_[0-9][0-9]_*.png"))
    assert pngs, f"{cp}: sin capturas"
    side = json.load(open(carpeta / "_capturas.json", encoding="utf-8")) if (carpeta / "_capturas.json").exists() else {}
    anot = sorted((carpeta / "anotadas").glob("*.png")) if (carpeta / "anotadas").exists() else []
    pasos = {}
    for l in m["pasos"].splitlines():
        mm = re.match(r"^(\d+)\.\s*(.+)$", l.strip())
        if mm:
            pasos[int(mm.group(1))] = l.strip()
    resultado = estado_de(cp, fall)
    corrida = datetime.datetime.fromtimestamp(max(p.stat().st_mtime for p in pngs)).strftime("%d/%m/%Y %H:%M")
    d = Doc()
    d.add(par(f"{cp} - {m['name']}", "Title"))
    d.add(par(runs=run("Evidencia detallada  |  PR000349-SP23 - Recupero (CNR)", i=True, color="595959")))
    d.add(tabla([
        ["RF / CU", f"{m['rf']} - {RFN[m['rf']]['nombre']}  /  {m['cu']}"],
        ["Descripción", m["desc"]],
        ["Precondición", m["precond"]],
        ["Ambiente / usuario", "Web LDS - Pruebas  |  DCABA_DW (LUZGENACT)  |  Aplicaciones > Comercial > " + RFN[m["rf"]]["ventana"]],
        ["Última corrida", corrida],
        ["Resultado", resultado],
    ], [2200, 8000], cabecera=False))

    d.add(par("1. Objetivo y datos de prueba", "Heading1"))
    d.add(par(runs=run("Objetivo: ", b=True) + run(m["desc"])))
    d.add(par(runs=run("Datos de prueba (matriz)", b=True), keep=True))
    for l in m["datos"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Resultado esperado (matriz)", b=True), keep=True))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    d.add(par(runs=run("Nota: ", b=True, color="2E75B6") + run("las capturas se tomaron con anotaciones en vivo: recuadros finos numerados sobre la pantalla (azul = datos ingresados o pantalla; verde = resultado correcto; rojo = resultado distinto del esperado; naranja = origen del dato). Nada se escribe sobre la ventana: la franja blanca debajo de cada imagen explica lo que muestra cada captura.", i=True, size=19)))

    d.add(par("2. Evidencia paso a paso", "Heading1"))
    ultimo, n = object(), 0
    finales = pngs[-1]
    for p in pngs:
        info = side.get(p.name, {})
        paso = info.get("paso")
        if paso != ultimo:
            d.add(par(pasos.get(paso, "Acceso y estado del caso") if paso is not None else "Acceso y estado del caso", "Heading2"))
            ultimo = paso
        n += 1
        desc = info.get("descripcion") or p.stem.split("_", 2)[2]
        d.add(par(runs=run(f"Captura {n}: ", b=True, color="1F4E78") + run(humanizar(desc)), keep=True))
        est = info.get("estado") or {}
        if est:
            d.add(par(runs=run("Estado de la pantalla: ", b=True, color="2E75B6", size=19)
                      + run(" | ".join(f"{ETQ.get(k, k)}: {v}" for k, v in est.items()), i=True, size=19), keep=True))
        d.imagen(p)

    if fall:
        d.add(par("3. Hallazgo " + fall["hallazgo"] + " - capturas anotadas del defecto", "Heading1"))
        d.add(par(runs=run("Motivo: ", b=True, color="C00000") + run(fall["motivo"])))
        d.add(par(runs=run("Verificado: ", b=True) + run(f"{fall['fecha_verificacion']} (QA). Evidencia: {fall['evidencia']}")))
        if fall.get("pasos"):
            d.add(par(runs=run("Pasos para reproducir", b=True, color="C00000"), keep=True))
            for i, t in enumerate(fall["pasos"], 1):
                d.add(par(runs=run(f"{i}. {t}"), ind=360))
        for etq, clave in (("Resultado esperado", "esperado"), ("Resultado obtenido", "obtenido"), ("Impacto", "impacto")):
            if fall.get(clave):
                d.add(par(runs=run(etq + ": ", b=True, color="C00000") + run(fall[clave])))
        for p in anot:
            d.add(par(runs=run(p.stem.replace("_", " "), b=True, color="C00000"), keep=True))
            d.imagen(p)
    k = 4 if fall else 3
    d.add(par(f"{k}. Consultas a la base de datos", "Heading1"))
    cambios = cambios_bd(cp)
    d.add(par(runs=run("Consultas de solo lectura a BD Informix (Pruebas), ejecutadas al armar este documento, después de la corrida. " + ("El caso grabó datos durante la corrida: se respaldaron antes y se restauraron al terminar (ver el detalle abajo); estas consultas muestran el estado ya restaurado." if cambios else "El caso no graba datos desde la aplicación."), i=True, size=19)))
    if cambios:
        d.add(par("Cambios en BD durante la corrida (respaldados y restaurados)", "Heading2"))
        for l in cambios[:12]:
            d.add(par(runs=run(l[:420] + (" ..." if len(l) > 420 else ""), size=16, color="1F4E78"), ind=360))
        if len(cambios) > 12:
            d.add(par(runs=run(f"({len(cambios) - 12} línea(s) más, del mismo tipo, en otras sucursales; ver reportes/bd_{cp}.txt)", i=True, size=16), ind=360))
    if not CONSULTAS.get(cp):
        d.add(par(runs=run("Este caso no requiere consultas adicionales: la validación es sobre lo que muestra la pantalla.", i=True)))
    for i, (titulo, sql) in enumerate(CONSULTAS.get(cp, []), 1):
        filas, cab = query(sql, base="clientes")
        d.add(par(f"Consulta {i}: {titulo}", "Heading2"))
        d.add(par(runs=run(sql, size=17, color="1F4E78"), ind=360, keep=True))
        if filas:
            d.add(tabla([list(cab)] + [[str(v).strip() for v in f] for f in filas], [10200 // len(cab)] * len(cab)))
        else:
            d.add(par(runs=run("La consulta no devuelve filas.", i=True)))
    if cp in OBSERVACIONES:
        d.add(par(runs=run("Observación: ", b=True, color="E67E00") + run(OBSERVACIONES[cp])))
    k = str(k + 1)
    d.add(par(f"{k}. Resultado esperado y conclusión", "Heading1"))
    for l in m["esperado"].splitlines():
        d.add(par(runs=run(l), ind=360))
    est = resultado[0]
    conclusion = (f"el caso NO cumple lo esperado: ver hallazgo {fall['hallazgo']}." if fall else
                  "el caso presenta una diferencia respecto de lo esperado, pendiente de confirmar (ver el estado del caso y las capturas marcadas en rojo)." if est.startswith("NO OK") else
                  "el caso no se pudo ejecutar por completo (ver el estado y la observación)." if est.startswith("BLOQUEADO") else
                  "los pasos ejecutados coinciden con lo esperado; el caso queda PARCIAL (ver observación)." if est.startswith("PARCIAL") else
                  "el comportamiento coincide con lo esperado.")
    d.add(par(runs=run("Conclusión: ", b=True, color=("C00000" if (fall or est.startswith("NO OK")) else "E67E00" if est.startswith(("PARCIAL", "BLOQ")) else "1E7E34")) + run(conclusion)))
    destino = carpeta / f"{cp}_Evidencia-Detallada.docx"
    d.guardar(destino)
    print(f"{destino.name}: {n} capturas" + (f" + {len(anot)} anotadas" if fall else "") + f", {destino.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for cp in (sys.argv[1:] or sorted(d.name for d in RAIZ.glob("CP[0-9][0-9][0-9]") if list(d.glob(d.name + "_[0-9][0-9]_*.png")))):
        armar(cp)
