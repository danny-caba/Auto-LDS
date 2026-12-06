"""
explotacion_odt.py - Explotacion de ODT (Web LDS) + Reporte Regulatorio Anexo 4 (bs_anexo4_osinerg).

Ficha tecnica (validada en vivo 04/12/2026 con DCABA_DW, PR000379):
- Ruta: Aplicaciones > Interno > Plataforma Web > Administracion > Explotacion Odt. Abre una pestana
  nueva (Principal/NuevaPestana) con un iframe .../Interno/PlatafWeb/Admin/ExplotadorODT/Home/Index
  (legacy jQuery/bootstrap, no Angular).
- Principal: #txtNroOrden, #ddlEstadoOrden (Encolado/En Ejecucion/Finalizado), botones Filtrar,
  Preparar Orden, Ver Listados, Limpiar. La grilla se llena via POST home/ObtenerOrdenes (JSON con
  listaOrden[].Estado = BIEN | MAL cuando ya corrio, FechaEjecucion, NroLog).
- Preparar Orden: #ddlSistemaOdt (CLIENTES) -> #ddlOdtAsociada (value BS_ANEXO4_OSI = "REPORTE PARA EL
  ANEXO 4 - OSINERGMIN") -> #ddlRolFuncional (EXPLFACT). Procesos (checkbox .checkSeleccionProceso):
  0 = "REPORTE PARA EL ANEXO 4 - OSINERGMIN" (indicador de emision exclusiva 'N'),
  1 = "... - ALUMBRADO PUBLICO" (indicador 'S': solo BT5CA).
  Tipo: SIEMPRE PROGRAMADA (#rdbTipoProgramada + #txtFechaSugerida dd/mm/yyyy + #txtHoraSugerida HH:MM):
  las NORMAL quedan encoladas hasta que una persona de LDS las ejecuta (decision del usuario 04/12/2026).
  Continuar abre el modal "Parametros" (#SECTOR, #ZONA_INICIAL, #ZONA_FINAL, #ANHO, #MES); el boton
  Generar es un <span> dentro del modal. La orden se ejecuta ~10 s despues de la hora programada.
- Shell: DIROBJ/bs_anexo4_osinerg.exe '7' ORDEN DIRLST &SECTOR &ZONA_INICIAL &ZONA_FINAL &ANHO &MES 'N'.
- Salida: Ver Listados -> #ddlRolFuncionalListado = EXPLFACT -> rep_anexo4_osinerg_<sector>_<orden>.txt
  (latin-1, 23 columnas separadas por TAB, fin de linea CRLF, 1 fila de cabecera). NO pulsar Eliminar.
- Columnas (1-based): 1 Suministro, 5 Codigo de tarifa, 8 Nombre titular, 9 Direccion, 10 Fecha de
  instalacion, 16 Consumo facturado del mes, 17 Consumo promedio historico, 18 Porcentaje de incremento.
- El batch es SOLO LECTURA en BD (ET PR000379). Lanzarlo deja un registro de orden y el archivo.
"""
import html
import json
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

RUTA_EXPLOTACION_ODT = ["Interno", "Plataforma Web", "Administración", "Explotación Odt"]
ODT_ANEXO4 = "BS_ANEXO4_OSI"
PROC_NORMAL, PROC_ALUMBRADO = 0, 1
COL_SUMINISTRO, COL_TARIFA, COL_NOMBRE, COL_DIRECCION, COL_FECHA_INST = 1, 5, 8, 9, 10
COL_CONSUMO_ACT, COL_PROMEDIO, COL_PORCENTAJE = 16, 17, 18
_ORDENES_VISTAS = {}

# ---- Capturas ANOTADAS en vivo (copia de _framework/anotar_evidencia.py; el CPxxx.py debe ser autonomo) ----
ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"
_JS_MARCAR = """([el, texto, color, pos]) => {
  const r = el.getBoundingClientRect();
  const b = document.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'4px solid '+color, borderRadius:'6px', zIndex:2147483646, pointerEvents:'none', boxShadow:'0 0 10px '+color});
  document.body.appendChild(b);
  if (!texto) return;
  const l = document.createElement('div'); l.className = '__qa_marca'; l.innerText = texto;
  const izq = pos === 'izq', arriba = pos === 'arriba', abajo = pos === 'abajo';
  Object.assign(l.style, {position:'fixed', top:(arriba ? r.top - 46 : abajo ? r.bottom + 10 : r.top + r.height/2 - 18) + 'px',
    left:(arriba || abajo) ? r.left + 'px' : (izq ? 'auto' : (r.right + 14) + 'px'), right: izq ? (window.innerWidth - r.left + 14) + 'px' : 'auto',
    background:color, color:'#fff', font:'bold 15px Segoe UI, Arial', padding:'6px 10px', borderRadius:'6px', zIndex:2147483647,
    maxWidth:'520px', whiteSpace:'pre-wrap', pointerEvents:'none'});
  document.body.appendChild(l);
}"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'50%', transform:'translateX(-50%)', bottom:'12px', background:c, color:'#fff',
    font:'bold 17px Segoe UI, Arial', padding:'10px 18px', borderRadius:'8px', zIndex:2147483647, maxWidth:'1400px', textAlign:'center',
    boxShadow:'0 2px 12px rgba(0,0,0,.4)'}); document.body.appendChild(d); }"""
_JS_LIMPIAR = "() => document.querySelectorAll('.__qa_marca').forEach(e => e.remove())"


def capturar_anotada(objetivo, nombre, paso_excel, marcas=(), franja_txt="", franja_color=VERDE, frame=None):
    """Dibuja (en vivo, sobre el DOM) recuadros/etiquetas y una franja explicativa, toma la captura y limpia.
    marcas: [(locator, texto, color, pos)] ubicados en `frame` (por defecto `objetivo`). La anotacion NUNCA rompe el caso."""
    frame = frame or objetivo
    try:
        for loc, texto, color, pos in marcas:
            try:
                if loc.count():
                    frame.evaluate(_JS_MARCAR, [loc.first.element_handle(timeout=3000), texto, color, pos])
            except Exception as e:
                print(f"  (aviso) marca omitida en {nombre}: {str(e)[:80]}")
        if franja_txt:
            objetivo.evaluate(_JS_FRANJA, [franja_txt, franja_color])
    except Exception as e:
        print(f"  (aviso) anotacion omitida en {nombre}: {str(e)[:80]}")
    try:
        capturar_paso(objetivo, nombre, paso_excel=paso_excel)
    finally:
        for o in {id(objetivo): objetivo, id(frame): frame}.values():
            try:
                o.evaluate(_JS_LIMPIAR)
            except Exception:
                pass



def abrir_explotacion_odt(page, paso_excel=None):
    """Abre Explotacion Odt (pestana nueva) y devuelve (app, frame)."""
    page.get_by_role("link", name="  Aplicaciones").click(timeout=30000)
    page.wait_for_timeout(1500)
    with page.context.expect_page(timeout=60000) as pi:
        for t in RUTA_EXPLOTACION_ODT:
            page.locator("a", has_text=re.compile(r"^\s*" + re.escape(t) + r"\s*$")).first.click()
            page.wait_for_timeout(1200)
    app = pi.value
    app.wait_for_load_state()
    f = None
    for _ in range(60):
        f = next((x for x in app.frames if "ExplotadorODT" in x.url), None)
        if f is not None and f.locator("#ddlEstadoOrden").count():
            break
        app.wait_for_timeout(1000)
    app.wait_for_timeout(2000)

    def _registrar(r):
        if "ObtenerOrdenes" in r.url:
            try:
                for o in r.json().get("listaOrden", []):
                    _ORDENES_VISTAS[str(o.get("NroOrden"))] = o
            except Exception:
                pass
    app.on("response", _registrar)
    capturar_anotada(app, "explotacion_odt", paso_excel, [
        (f.locator("#ddlEstadoOrden"), "Pantalla Explotacion Odt (rol EXPLFACT)", AZUL, "der"),
        (_boton(f, "Preparar Orden"), "1) Preparar Orden -> ODT del Anexo 4", NARANJA, "der"),
    ], "Explotacion Odt abierta: desde 'Preparar Orden' se crea la ODT 'REPORTE PARA EL ANEXO 4 - OSINERGMIN'", AZUL, frame=f)
    return app, f


def _boton(f, texto):
    return f.locator("button:visible, a:visible").filter(has_text=re.compile(r"^\s*" + re.escape(texto) + r"\s*$")).first


def lanzar_anexo4(app, f, sector, zona_ini, zona_fin, anho="2026", mes="06", proceso=PROC_NORMAL, etiqueta="", paso_excel=None):
    """Prepara y genera la ODT del Anexo 4 como PROGRAMADA (+2 min). Devuelve el numero de orden."""
    _boton(f, "Preparar Orden").click()
    app.wait_for_timeout(4000)
    f.locator("#ddlSistemaOdt").select_option(label="CLIENTES")
    app.wait_for_timeout(4000)
    f.locator("#ddlOdtAsociada").select_option(value=ODT_ANEXO4)
    app.wait_for_timeout(5000)
    assert f.locator("#ddlOdtAsociada").input_value() == ODT_ANEXO4, "No quedo seleccionada la ODT del Anexo 4"
    assert f.locator("#ddlRolFuncional").input_value() == "EXPLFACT", f"Rol funcional: {f.locator('#ddlRolFuncional').input_value()!r}"
    f.locator(".checkSeleccionProceso").nth(proceso).check()
    prog = datetime.now() + timedelta(minutes=2)
    f.locator("#rdbTipoProgramada").check()
    app.wait_for_timeout(800)
    f.locator("#txtFechaSugerida").evaluate(
        "(e,v)=>{e.removeAttribute('disabled'); e.value=v; e.dispatchEvent(new Event('change',{bubbles:true}))}",
        prog.strftime("%d/%m/%Y"))
    f.locator("#txtHoraSugerida").fill(prog.strftime("%H:%M"))
    _boton(f, "Continuar").click()
    app.wait_for_timeout(4000)
    modal = f.locator(".modal:visible").filter(has_text="Parámetros").last
    for campo, valor in (("SECTOR", sector), ("ZONA_INICIAL", zona_ini), ("ZONA_FINAL", zona_fin), ("ANHO", anho), ("MES", mes)):
        f.locator("#" + campo).fill(str(valor))
    capturar_anotada(app, f"parametros_{etiqueta or sector}", paso_excel, [
        (f.locator("#SECTOR"), f"Sector {sector}", VERDE, "der"),
        (f.locator("#ZONA_INICIAL"), f"Zona inicial {zona_ini}", VERDE, "der"),
        (f.locator("#ZONA_FINAL"), f"Zona final {zona_fin}", VERDE, "der"),
        (f.locator("#ANHO"), f"Anho {anho}", VERDE, "der"),
        (f.locator("#MES"), f"Mes {mes}", VERDE, "der"),
        (modal.get_by_text("Generar", exact=True), "2) Generar", NARANJA, "arriba"),
    ], f"Parametros del batch: sector {sector}, zonas {zona_ini}-{zona_fin}, periodo {anho}-{mes}, "
       + ("ALUMBRADO PUBLICO (indicador S)" if proceso == PROC_ALUMBRADO else "indicador N") + ", tipo PROGRAMADA (+2 min)", VERDE, frame=f)
    modal.get_by_text("Generar", exact=True).first.click()
    nro = ""
    for _ in range(30):
        app.wait_for_timeout(1000)
        nro = f.locator("#txtNroOrdenDetalle").input_value().strip()
        if nro:
            break
    assert nro, "La ODT no devolvio numero de orden"
    print(f"  Orden {nro} PROGRAMADA {prog:%H:%M} | sector={sector} zonas={zona_ini}-{zona_fin} periodo={anho}{mes} proceso={proceso}")
    capturar_anotada(app, f"orden_{nro}_encolada", paso_excel, [
        (f.locator("#txtNroOrdenDetalle"), f"Orden {nro} creada", VERDE, "der"),
    ], f"Orden {nro} PROGRAMADA a las {prog:%H:%M} y ENCOLADA (la cola de Pruebas solo procesa ordenes programadas)", VERDE, frame=f)
    _boton(f, "Regresar").click()
    app.wait_for_timeout(3000)
    return nro


def esperar_orden(app, f, nro, timeout_s=900, paso_excel=None, mal_esperado=False):
    """Filtra la orden como Finalizado hasta que tenga Estado BIEN/MAL. Devuelve el dict de ObtenerOrdenes."""
    fin = time.time() + timeout_s
    while time.time() < fin:
        f.locator("#txtNroOrden").fill(str(nro))
        f.locator("#ddlEstadoOrden").select_option(label="Finalizado")
        _boton(f, "Filtrar").click()
        app.wait_for_timeout(5000)
        o = _ORDENES_VISTAS.get(str(nro))
        if o and o.get("Estado") in ("BIEN", "MAL"):
            print(f"  Orden {nro}: {o.get('Estado')} ejecutada {o.get('FechaEjecucion')}")
            fila_o = f.locator("table:visible tbody tr", has_text=str(nro))
            if o.get("Estado") == "BIEN":
                marcas_o, txt_o, col_o = [(fila_o, f"Orden {nro}: BIEN", VERDE, "arriba")], f"Orden {nro} finalizada con estado BIEN: el batch genero el reporte", VERDE
            elif mal_esperado:
                marcas_o, txt_o, col_o = [(fila_o, f"Orden {nro}: MAL (esperado)", NARANJA, "arriba")], f"Orden {nro} MAL, resultado ESPERADO: este sector no se puede ejecutar de forma individual", NARANJA
            else:
                marcas_o, txt_o, col_o = [(fila_o, f"Orden {nro}: MAL", ROJO, "arriba")], f"Orden {nro} finalizo MAL (no esperado)", ROJO
            capturar_anotada(app, f"orden_{nro}_{o.get('Estado').lower()}", paso_excel, marcas_o, txt_o, col_o, frame=f)
            return o
        # Gotcha 04/12/2026: la orden aparece en "Finalizado" con FechaEjecucion (= INICIO) y Estado "" mientras
        # el batch SIGUE corriendo (sector 0 recorre todos los sectores: >15 min). NO darla por terminada ni descargar
        # el TXT: sale truncado (se corto en 416 KB a mitad de fila). Esperar solo BIEN/MAL.
        app.wait_for_timeout(20000)
    raise AssertionError(f"La orden {nro} no termino en {timeout_s} s")


def descargar_reporte(app, f, nro, destino_dir, paso_excel=None):
    """Ver Listados (rol EXPLFACT) -> descarga rep_anexo4_osinerg_*_<nro>.txt. Devuelve (ruta, filas)."""
    f.locator("#txtNroOrden").fill(str(nro))
    f.locator("#ddlEstadoOrden").select_option(label="Finalizado")
    _boton(f, "Filtrar").click()
    app.wait_for_timeout(5000)
    _boton(f, "Ver Listados").click()
    app.wait_for_timeout(4000)
    f.locator("#ddlRolFuncionalListado").select_option(label="EXPLFACT")
    app.wait_for_timeout(4000)
    modal = f.locator(".modal:visible").filter(has_text="Archivos Asociados").last
    fila = modal.locator("tbody tr", has_text=re.compile(r"_" + str(nro) + r"\.txt"))
    for _ in range(10):
        if fila.count():
            break
        app.wait_for_timeout(3000)
    if not fila.count():
        capturar_anotada(app, f"listado_orden_{nro}_sin_archivo", paso_excel, [
            (modal, f"Sin archivo para la orden {nro}", NARANJA, "arriba"),
        ], f"Ver Listados (EXPLFACT): la orden {nro} no genero archivo rep_anexo4_osinerg_*_{nro}.txt", NARANJA, frame=f)
        modal.get_by_text("Cerrar", exact=True).first.click()
        app.wait_for_timeout(1500)
        raise AssertionError(f"No aparece el archivo de la orden {nro} en Ver Listados (EXPLFACT)")
    capturar_anotada(app, f"listado_orden_{nro}", paso_excel, [
        (fila, f"Reporte de la orden {nro}", VERDE, "arriba"),
        (modal.get_by_text("Descargar", exact=True), "Descargar", NARANJA, "abajo"),
    ], f"Ver Listados (EXPLFACT): archivo rep_anexo4_osinerg_*_{nro}.txt generado; se descarga para validar sus columnas", VERDE, frame=f)
    fila.first.locator("input[type=checkbox]").first.check()
    with app.expect_download(timeout=120000) as di:
        modal.get_by_text("Descargar", exact=True).first.click()
    d = di.value
    ruta = Path(destino_dir) / d.suggested_filename
    d.save_as(ruta)
    modal.get_by_text("Cerrar", exact=True).first.click()
    app.wait_for_timeout(1500)
    return ruta, leer_reporte(ruta)


def leer_reporte(ruta):
    """Lee el TXT del Anexo 4: valida CRLF y 23 columnas; devuelve (cabecera, {suministro: [col1..col23]})."""
    raw = Path(ruta).read_bytes()
    assert raw.count(b"\n") == raw.count(b"\r\n"), "El reporte tiene fines de linea distintos de CRLF"
    lineas = [l for l in raw.decode("latin-1").split("\r\n") if l]
    filas = [l.split("\t") for l in lineas]
    malas = [i for i, x in enumerate(filas) if len(x) != 23]
    assert not malas, f"Filas sin 23 columnas (lineas {malas[:5]}): {[len(filas[i]) for i in malas[:5]]}"
    return filas[0], {x[0].strip(): x for x in filas[1:]}


def col(fila, n):
    return fila[n - 1]


def bd(sql, base="clientes"):
    """SELECT de evidencia (solo lectura) via _framework/informix_db.py de esta maquina."""
    ruta = r"C:\AUTOMATIZACION_LDS\_framework"
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    from informix_db import query
    r = query(sql, base=base)
    rows, cols = (r if isinstance(r, tuple) else (r, None))
    return [list(cols)] + [[("" if v is None else str(v)) for v in x] for x in rows] if cols else [[("" if v is None else str(v)) for v in x] for x in rows]


def mostrar_tabla(context, titulo, cabecera, filas, marcas=None, nota="", sql="", franja_txt="", franja_color=VERDE):
    """Abre una pestana con una tabla HTML (evidencia legible de BD o del reporte). marcas: {(fila_idx, col_idx): 'ok'|'error'|'info'}."""
    marcas = marcas or {}
    colores = {"ok": "#c8f7c5", "error": "#ffb3b3", "info": "#ffe0a3"}

    def celda(v, i, j, tag="td"):
        txt = html.escape(v).replace("\t", "<b style='color:#d00'>&lt;TAB&gt;</b>").replace(" ", "&middot;") if isinstance(v, str) else html.escape(str(v))
        bg = colores.get(marcas.get((i, j)), "")
        return f"<{tag} style='background:{bg}'>{txt}</{tag}>"
    cuerpo = "".join("<tr>" + "".join(celda(v, i, j) for j, v in enumerate(fila)) + "</tr>" for i, fila in enumerate(filas))
    cab = "<tr>" + "".join(f"<th>{html.escape(str(c))}</th>" for c in cabecera) + "</tr>"
    doc = (f"<html><head><meta charset='utf-8'><title>{html.escape(titulo)}</title><style>body{{font:14px Segoe UI,Arial;margin:18px}}"
           "table{border-collapse:collapse}td,th{border:1px solid #999;padding:4px 8px;font-family:Consolas,monospace;font-size:13px}"
           "th{background:#1f4e78;color:#fff}h2{color:#1f4e78}.nota{margin-top:10px;color:#333;white-space:pre-wrap}"
           ".sql{background:#1e1e1e;color:#9cdcfe;font:13px Consolas,monospace;padding:10px 14px;border-radius:6px;white-space:pre-wrap;margin-bottom:12px}</style></head>"
           f"<body><h2>{html.escape(titulo)}</h2>"
           + (f"<div><b>Consulta ejecutada en BD (Informix, solo lectura):</b></div><div class='sql'>{html.escape(sql)}</div>" if sql else "")
           + f"<div><b>Resultado ({len(filas)} fila(s)):</b></div><table>{cab}{cuerpo}</table><div class='nota'>{html.escape(nota)}</div>"
           "<div class='nota'>Espacios mostrados como &middot; ; tabuladores como &lt;TAB&gt;. Verde = coincide con lo esperado, rojo = no coincide, naranja = dato de origen.</div></body></html>")
    pg = context.new_page()
    pg.set_content(doc)
    pg.wait_for_timeout(1500)
    try:  # anotacion en vivo: la captura que se tome a continuacion ya sale marcada (el llamador cierra la pestana)
        if sql:
            pg.evaluate(_JS_MARCAR, [pg.locator(".sql").element_handle(), "Consulta SQL ejecutada en BD", NARANJA, "abajo"])
        pg.evaluate(_JS_MARCAR, [pg.locator("table").element_handle(), "", AZUL, "der"])
        if franja_txt:
            pg.evaluate(_JS_FRANJA, [franja_txt, franja_color])
    except Exception as e:
        print(f"  (aviso) anotacion de tabla omitida: {str(e)[:80]}")
    return pg


def evidencia_bd(context, titulo, sql, nota="", paso_excel=None, nombre="bd", base="clientes"):
    """Consulta (solo lectura) + tabla en pantalla + captura. Devuelve las filas (sin cabecera)."""
    res = bd(sql, base=base)
    cab, filas = res[0], res[1:]
    pg = mostrar_tabla(context, titulo, cab, filas, nota=nota, sql=sql, franja_txt=f"Datos de origen en BD ({len(filas)} fila(s)): referencia contra la que se valida el reporte", franja_color=NARANJA)
    capturar_paso(pg, nombre, paso_excel=paso_excel)
    pg.close()
    return filas


def verificar_columnas(context, titulo, reporte, esperados, paso_excel=None, nombre="validacion", recortar=False, nota=""):
    """esperados: lista de (suministro, columna, valor_esperado | None=no publicado, comentario).
    recortar=True compara sin espacios de relleno (columnas de ancho fijo, ej. col 5 de 2 caracteres: '  ' = vacio).
    Muestra la tabla con verde/rojo, captura y devuelve la lista de diferencias."""
    filas, marcas, difs = [], {}, []
    for i, (sum_, c, esp, coment) in enumerate(esperados):
        fila = reporte.get(str(sum_))
        if esp is None:
            obtenido = "(no publicado)" if fila is None else "(PUBLICADO)"
            ok = fila is None
            esp_txt = "(no publicado)"
        else:
            obtenido = "(no publicado)" if fila is None else col(fila, c)
            ok = fila is not None and (obtenido.strip() == esp.strip() if recortar else obtenido == esp)
            esp_txt = esp
        filas.append([str(sum_), str(c) if c else "-", esp_txt, obtenido, "OK" if ok else "NO OK", coment])
        marcas[(i, 3)] = "ok" if ok else "error"
        marcas[(i, 4)] = "ok" if ok else "error"
        if not ok:
            difs.append(f"{sum_} col {c}: esperado {esp_txt!r}, obtenido {obtenido!r}")
    pg = mostrar_tabla(context, titulo, ["Suministro", "Col", "Esperado", "Publicado en el reporte", "Resultado", "Regla"], filas, marcas, nota=nota,
                       franja_txt=f"Validacion del reporte: {len(esperados) - len(difs)} de {len(esperados)} celdas coinciden con lo esperado" + (" - HAY DIFERENCIAS (rojo)" if difs else ""), franja_color=ROJO if difs else VERDE)
    capturar_paso(pg, nombre, paso_excel=paso_excel)
    pg.close()
    return difs


def correr_anexo4(app, f, corridas, destino_dir, paso_lanzar=None, paso_esperar=None, paso_descargar=None):
    """corridas: lista de dicts {etiqueta, sector, zi, zf, proceso(opc), anho(opc), mes(opc)}.
    Lanza TODAS (PROGRAMADAS) y luego espera/descarga cada una. Devuelve {etiqueta: dict(orden, estado, ruta, reporte)}."""
    res = {}
    for c in corridas:
        nro = lanzar_anexo4(app, f, c["sector"], c["zi"], c["zf"], c.get("anho", "2026"), c.get("mes", "06"),
                            c.get("proceso", PROC_NORMAL), etiqueta=c["etiqueta"], paso_excel=paso_lanzar)
        res[c["etiqueta"]] = dict(orden=nro)
    for c in corridas:
        r = res[c["etiqueta"]]
        o = esperar_orden(app, f, r["orden"], timeout_s=c.get("timeout_s", 900), paso_excel=paso_esperar, mal_esperado=bool(c.get("descargar_siempre")))
        r["estado"] = o.get("Estado")
        r["ruta"], r["reporte"] = None, None
        if r["estado"] == "BIEN" or c.get("descargar_siempre"):
            try:
                r["ruta"], (r["cabecera"], r["reporte"]) = descargar_reporte(app, f, r["orden"], destino_dir, paso_excel=paso_descargar)
            except AssertionError as e:
                print(f"  (sin archivo) {c['etiqueta']}: {e}")
        print(f"  {c['etiqueta']}: orden {r['orden']} {r['estado']} filas={len(r['reporte']) if r['reporte'] is not None else '-'}")
    return res


def sql_historial(nc):
    return ("select f.corr_facturacion, f.fecha_facturacion, f.clave_lectura, f.tarifa, c.consumo_activo, c.consumo_activo_hp "
            f"from hisfac f, outer hisco c where c.numero_cliente = f.numero_cliente and c.corr_facturacion = f.corr_facturacion "
            f"and f.numero_cliente = {nc} order by 1 desc")


def calcular_esperado(filas, anho="2026", mes="06"):
    """Regla EF/ET PR000379 (RN-04..RN-07): hasta 6 facturaciones N anteriores a la del periodo, consumo activo + HP,
    sin prorrateo, corte por cambio de tarifa base (3 primeros caracteres), divisor = cantidad usada, 2 decimales;
    % = (actual - promedio) / promedio * 100, 0.00 si negativo o promedio 0; actual = solo consumo activo (nulo -> 0; -1 -> col 16 vacia).
    filas: resultado de sql_historial (sin cabecera). Devuelve dict con c16, c17, c18 y los indices usados/corte."""
    from decimal import Decimal, ROUND_HALF_UP
    per = f"{anho}-{mes}"
    act = [i for i, x in enumerate(filas) if x[1].startswith(per)]
    assert act, f"Sin facturacion del periodo {per}"
    ia = act[0]
    ca = int(filas[ia][0])
    cact = filas[ia][4]
    usados, corte, base, tot = [], None, None, Decimal(0)
    for i, x in enumerate(filas):
        if int(x[0]) >= ca or x[2].strip() != "N":
            continue
        if base is None:
            base = x[3].strip()[:3]
        if x[3].strip()[:3] != base:
            corte = i
            break
        tot += Decimal(x[4] or "0") + Decimal(x[5] or "0")
        usados.append(i)
        if len(usados) == 6:
            break
    n = len(usados)
    prom = (tot / n).quantize(Decimal("0.01"), ROUND_HALF_UP) if n else Decimal("0.00")
    centinela = cact.strip() in ("-1", "-1.0")
    actual = Decimal("0") if (cact in ("", None) or centinela) else Decimal(cact)
    pct = ((actual - prom) / prom * 100).quantize(Decimal("0.01"), ROUND_HALF_UP) if prom > 0 else Decimal("0.00")
    if pct < 0:
        pct = Decimal("0.00")
    return dict(c16="" if centinela else f"{actual:.2f}", c17=f"{prom:.2f}", c18=f"{pct:.2f}", n=n, usados=usados, corte=corte, actual=ia, total=f"{tot:.2f}")


def evidencia_calculo(context, nc, anho="2026", mes="06", paso_excel=None, nota=""):
    """Muestra el historial de facturacion (SQL real) con las facturaciones usadas en verde, la del periodo en naranja
    y la del corte en rojo; captura y devuelve el calculo esperado."""
    sql = sql_historial(nc)
    res = bd(sql)
    cab, filas = res[0], res[1:]
    e = calcular_esperado(filas, anho, mes)
    marcas = {}
    for j in range(len(cab)):
        marcas[(e["actual"], j)] = "info"
        for i in e["usados"]:
            marcas[(i, j)] = "ok"
        if e["corte"] is not None:
            marcas[(e["corte"], j)] = "error"
    hasta = max([e["actual"]] + e["usados"] + ([e["corte"]] if e["corte"] is not None else [])) + 3
    txt = (f"Suministro {nc}: facturacion del periodo (naranja) consumo activo = {filas[e['actual']][4] or 'NULO'}; "
           f"{e['n']} facturacion(es) normal(es) usadas (verde), suma activo+HP = {e['total']} -> promedio esperado {e['c17']}"
           + (f"; CORTE por cambio de tarifa base en la fila roja" if e["corte"] is not None else "")
           + f"; porcentaje esperado {e['c18']}. {nota}")
    pg = mostrar_tabla(context, f"Historial de facturacion - suministro {nc}", cab, filas[:hasta], marcas, nota=txt, sql=sql,
                       franja_txt=f"Suministro {nc}: verde = facturaciones usadas ({e['n']}), naranja = periodo actual, rojo = corte/exclusion -> promedio esperado {e['c17']}, porcentaje {e['c18']}", franja_color=VERDE)
    capturar_paso(pg, f"historial_{nc}", paso_excel=paso_excel)
    pg.close()
    return e


def ver_log_orden(app, f, nro, paso_excel=None):
    """Abre el detalle de la orden (doble clic), pestana Datos de Resultado; captura y devuelve el texto del log."""
    f.locator("#txtNroOrden").fill(str(nro))
    f.locator("#ddlEstadoOrden").select_option(label="Finalizado")
    _boton(f, "Filtrar").click()
    app.wait_for_timeout(5000)
    f.locator("table:visible tbody tr", has_text=str(nro)).first.dblclick()
    app.wait_for_timeout(5000)
    f.get_by_text("Datos de Resultado").first.click()
    app.wait_for_timeout(3000)
    txt = f.locator("#txtLog").input_value() if f.locator("#txtLog").count() else ""
    capturar_anotada(app, f"log_orden_{nro}", paso_excel, [
        (f.locator("#txtLog"), f"Log de la orden {nro}", NARANJA, "arriba"),
    ], f"Log de la orden {nro}: explica por que no se genero reporte del sector", NARANJA, frame=f)
    _boton(f, "Regresar").click()
    app.wait_for_timeout(3000)
    return txt
