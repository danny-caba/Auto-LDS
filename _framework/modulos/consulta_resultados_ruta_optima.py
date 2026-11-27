"""
Consulta de Resultados de Proceso de Ruta Optima (PR000349-SP16, RF-02,
9 casos, SOLO LECTURA).

Ruta de menu real: Aplicaciones > Comercial > Consulta De Resultados
De Ruta Optima. Se abre como POPUP (page.expect_popup()).

Permiso: recurso SISTEC `MMCSRUT`, SOLO `R` (ningun caso de este RF
pide W/D/X). DCABA_DW (Melquisedec_02) confirmado con acceso OK
(18/11/2026).

Campos reales (confirmados via exploracion en vivo 18/11/2026):
- input#codProceso (type=number) - OBLIGATORIO, sin el, "Leer" da
  "Ingrese el código del proceso de Ruta Optima." (Ventana de
  Validacion con boton Aceptar) - confirma el mensaje esperado de
  CP026 ("Rechazar consulta de un proceso no realizado" - ojo, hay que
  distinguir el escenario "sin codigo" de "proceso no realizado", ver
  nota abajo).
- input#soloProgramados (checkbox) "Visualizar solo medidores
  anteriormente programados"
- Filtros secundarios: select#prioridad, select#tipoContraste,
  select#zona, select#fase, select#sucursal, select#nroSemanaSug,
  select#distrito; input#rucContratista, input#codSet, input#numAlmd,
  input#tipNod, input#numeroCliente, input#numNod (todos texto libre)
- Botones: Leer, Siguientes, Detalles, A Excel, Cancelar (x2).

**Usar el mismo patron de `_boton_por_texto()` (iterar y comparar
inner_text().strip()) que RF-01** en vez de
`get_by_role("button", name=...)` - no confirmado si esta pantalla
tiene el mismo problema de nombre accesible, pero el patron es
seguro/generico igual.

**Candidatos reales para CP025 (codigo de proceso Realizado="Si")**:
ver la ficha de `procesos_ruta_optima.py` (RF-01) - los procesos 2-18,
20-24, 28-30, 32, 37-42 tienen Realizado="Si" en la grilla de RF-01.
Falta confirmar cual trae RESULTADOS reales (suministros asignados) en
ESTA pantalla - no es automatico que "Realizado=Si" en RF-01 implique
datos en la grilla de RF-02, hay que probarlo en vivo antes de fijar
el candidato final de CP025.

**CP026 ("Rechazar consulta de un proceso no realizado") - CUIDADO**:
el mensaje confirmado en vivo ("Ingrese el código del proceso de Ruta
Optima.") es el de CODIGO VACIO, NO necesariamente el de "proceso no
realizado" que pide el caso - son 2 validaciones DISTINTAS
potencialmente con mensajes distintos. Antes de escribir el cuerpo de
CP026, probar con un codigo de proceso REAL pero con Realizado="No" en
RF-01 (ej. procesos 1, 19, 25, 26, 27, 31, 33-36) para ver si da un
mensaje DIFERENTE al de codigo vacio.

**CP026 CONFIRMADO 18/11/2026**: proceso real **33** (2022-I,
Realizado="No") -> "El Proceso de Cálculo de Ruta Optima aún no ha
sido realizado." - confirma que ese chequeo tiene PRIORIDAD sobre el
de RUC vacio cuando el proceso genuinamente no fue calculado (a
diferencia de procesos Realizado="Si" sin RUC, que piden "Ingrese el
RUC del contratista." primero).

**GOTCHA 1 confirmado en vivo - "calentamiento" del primer Leer**: el
PRIMER click en "Leer" de una sesion nueva en esta pantalla da
"Consulte primero el proceso de Ruta Optima." sin importar el proceso
que se consulte - el backend parece necesitar un primer "toque" antes
de validar en serio. El 2do intento en la MISMA sesion (mismo u otro
codigo) ya da el mensaje real esperado. Hacer SIEMPRE un primer
`leer_resultados_ruta_optima()` de descarte antes del que se evalua.

**GOTCHA 2 confirmado en vivo - grilla "vacia" con 1 fila fantasma en
blanco**: tras un rechazo (ej. "no realizado"), `table tbody tr`
cuenta 1 fila igual, con todas las celdas vacias - NO es la fila de
medida `.ant-table-measure-now` de otros proyectos (esta pantalla no
la usa), es una fila propia distinta. Verificar contenido
(`not filas.first.inner_text().strip()`), no solo `count()==0`. El
campo `#totalCargados` (input de solo lectura) tambien sirve como
chequeo cruzado: queda en "0" cuando no hay resultados reales.

**Filtro "Contratista" (RF-01, `select#rucContratista`) confirmado
DESHABILITADO en Pruebas 18/11/2026**: `class="...ant-select-disabled"`,
`title="Sin soporte en el contrato del servicio (pendiente de
ratificación)"` - sin contratistas reales disponibles via ese combo.
El campo homonimo de RF-02 (`input#rucContratista`, texto libre) SI
esta habilitado.

**CP025 CONFIRMADO/DESBLOQUEADO 19/11/2026**: el RUC real se encontro
por BD, NO por la UI - `SELECT fase, ruc_contratista, cant_sugerida,
cant_real FROM mm_optima_contrat WHERE empresa='7' AND
cod_proceso_ruta='00002'` (base `dbtecnica`, OJO con el codigo
zero-padded a 5 digitos en esta tabla especifica, '00002' no '2') da
RUC **20388101971**, fase 'M', 2002 medidores - coincide exacto con
`mm_ruta_optima_det` (2002 filas). Usar `leer_resultados_con_contratista()`
(ver abajo) - NO fill() simple, necesita Tab tras cada campo y maneja
el dialogo de confirmacion + el polling de espera real (~15s para
2002 medidores)."""
import re


def abrir_consulta_resultados_ruta_optima(page, paso_excel=None):
    """Abre la pantalla de Consulta de Resultados de Proceso de Ruta
    Optima desde Aplicaciones > Comercial. POPUP, sin iframe
    #aplicacion (mismo patron que RF-01)."""
    page.get_by_role("link", name=re.compile(r"Aplicaciones")).click()
    page.wait_for_timeout(500)
    page.get_by_text("Comercial", exact=True).first.click()
    page.wait_for_timeout(800)
    with page.expect_popup() as popup_info:
        page.get_by_text("Consulta De Resultados De Ruta Optima", exact=True).first.click()
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    app.wait_for_timeout(1500)
    if app.locator("#aplicacion").count():
        frame = app.locator("#aplicacion").content_frame
    else:
        frame = app
    if paso_excel is not None:
        capturar_paso(app, "pantalla_consulta_resultados_abierta", paso_excel=paso_excel)
    return app, frame


def _boton_por_texto_rf02(frame, texto):
    botones = frame.get_by_role("button")
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip() == texto:
                return b
        except Exception:
            continue
    return None


def leer_resultados_ruta_optima(app, frame, cod_proceso=None, ruc_contratista=None):
    """Llena codProceso (si se pasa) y presiona 'Leer'. Si aparece una
    'Ventana de Validacion' (ej. codigo vacio, o proceso no
    realizado), la cierra con Aceptar y devuelve su mensaje; si no
    aparece, devuelve None (consulta ejecutada normal)."""
    if cod_proceso is not None:
        frame.locator("#codProceso").fill(str(cod_proceso))
    if ruc_contratista is not None:
        frame.locator("#rucContratista").fill(ruc_contratista)
    boton_leer = _boton_por_texto_rf02(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(2500)
    texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" in texto:
        lineas = [l.strip() for l in texto.split("\n") if l.strip()]
        idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
        mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
        frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).first.click()
        app.wait_for_timeout(600)
        return mensaje
    return None


def leer_resultados_con_contratista(app, frame, cod_proceso, ruc_contratista, max_espera_s=60):
    """Flujo completo de consulta REAL con contratista (CP025):
    llena codProceso+rucContratista CON Tab (blur) despues de cada
    uno - CONFIRMADO EN VIVO 19/11/2026 que sin el Tab el campo
    rucContratista no queda registrado en el modelo Angular pese a
    que `fill()` si cambia el valor visible en pantalla, dando
    "Ingrese el RUC del contratista." como si estuviera vacio.
    Presiona Leer, confirma el dialogo "Este proceso puede demorar
    varios segundos. ¿Desea continuar?" (aparece SIEMPRE con
    contratistas de muchos medidores) y espera en polls de 5s (hasta
    max_espera_s) a que `#totalCargados` deje de ser '0'.

    CONFIRMADO EN VIVO: proceso 2 (2005-II) + RUC 20388101971 tarda
    ~15s en cargar sus 2002 medidores reales (3 polls de 5s). NO
    confundir con el primer "calentamiento" de la sesion (ver
    leer_resultados_ruta_optima) - llamar esa funcion una vez de
    descarte ANTES de esta si es la primera consulta de la sesion."""
    frame.locator("#codProceso").fill(str(cod_proceso))
    frame.locator("#codProceso").press("Tab")
    app.wait_for_timeout(300)
    frame.locator("#rucContratista").fill(ruc_contratista)
    frame.locator("#rucContratista").press("Tab")
    app.wait_for_timeout(500)
    boton_leer = _boton_por_texto_rf02(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(1500)
    confirm = frame.locator("nz-modal-container", has_text="demorar")
    if confirm.count() and confirm.first.is_visible():
        ok_confirm = _boton_por_texto_rf02(confirm.first, "Aceptar")
        if ok_confirm:
            ok_confirm.click()
    for _ in range(max(1, max_espera_s // 5)):
        app.wait_for_timeout(5000)
        total = frame.locator("#totalCargados").input_value() if frame.locator("#totalCargados").count() else "0"
        if total and total != "0":
            break
    return frame.locator("#totalCargados").input_value()


def iniciar_consulta_pesada_y_cancelar(app, frame, cod_proceso, ruc_contratista,
                                       nombre_captura=None, paso_excel=None):
    """CP033: inicia la consulta REAL (proceso de gran volumen +
    contratista) y presiona 'Cancelar' MIENTRAS esta en curso (justo
    tras confirmar el dialogo de demora, sin esperar a que termine la
    carga). Devuelve el mensaje de la Ventana de Validacion resultante.

    CONFIRMADO EN VIVO 19/11/2026 (proceso 2 + RUC 20388101971, 2002
    medidores): el sistema responde "La consulta en curso fue
    cancelada." y #totalCargados queda en '0'.

    Si se pasa `nombre_captura`, captura la Ventana de Validacion
    ABIERTA antes de cerrarla con Aceptar (19/11/2026: la 1ra corrida
    OK de CP033 quedo sin el mensaje en la evidencia porque se
    capturaba despues de cerrar - gotcha conocido)."""
    frame.locator("#codProceso").fill(str(cod_proceso))
    frame.locator("#codProceso").press("Tab")
    app.wait_for_timeout(300)
    frame.locator("#rucContratista").fill(ruc_contratista)
    frame.locator("#rucContratista").press("Tab")
    app.wait_for_timeout(500)
    boton_leer = _boton_por_texto_rf02(frame, "Leer")
    boton_leer.click()
    app.wait_for_timeout(1500)
    confirm = frame.locator("nz-modal-container", has_text="demorar")
    if confirm.count() and confirm.first.is_visible():
        ok_confirm = _boton_por_texto_rf02(confirm.first, "Aceptar")
        if ok_confirm:
            ok_confirm.click()
    app.wait_for_timeout(1500)
    boton_cancelar = _boton_por_texto_rf02(frame, "Cancelar")
    boton_cancelar.click()
    app.wait_for_timeout(1500)
    modales = frame.locator("nz-modal-container")
    for i in range(modales.count()):
        m = modales.nth(i)
        if m.is_visible():
            texto = m.inner_text()
            lineas = [l.strip() for l in texto.split("\n") if l.strip()]
            mensaje = lineas[2] if len(lineas) > 2 else None
            if nombre_captura:
                capturar_paso(app, nombre_captura, paso_excel=paso_excel)
            ok = _boton_por_texto_rf02(m, "Aceptar")
            if ok:
                ok.click()
                app.wait_for_timeout(500)
            return mensaje
    return None
