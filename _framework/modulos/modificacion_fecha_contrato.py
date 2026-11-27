"""
Modulo: Modificacion de Fecha de Contrato (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Modificacion De Fecha De
  Contrato
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.FecContrat)

Es la pantalla con MENOS campos de las 7 mapeadas - formulario simple.

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente)
- boton "Leer"
- #numeroContrato (nace DISABLED)
- #fechaContrato (nace DISABLED)
- un checkbox sin id (probablemente "Generar Nuevo Contrato", nace
  DISABLED - el EF aclara que esta opcion NO crea un contrato desde
  cero: cierra el vigente y genera una nueva version)
- boton "Cerrar"
- boton "Grabar" (nace DISABLED)

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 14/11/2026 (cliente real 15 - contrato vigente
N.de Contrato=0, Fecha=10/06/2026)
============================================================================
- Leer vacio: Ventana de Validacion "Ingrese Número de Cliente."
- Cliente inexistente (probado con "1"): Ventana de Validacion
  "Cliente no existe."
- Cliente 15 con contrato vigente (CP147): tras Leer, sin mensaje de
  error, #numeroContrato="0" y #fechaContrato="10/06/2026" visibles -
  #numeroCliente queda disabled ("15 - 9"); el boton "Cerrar" cambia
  a "Cerrar"->"Cancelar" tras un Leer exitoso (mismo patron de otros
  RF de este sprint).
- "Manual" (click normal, sin force): descarga
  "manual_usuario_fecha_contrato.pdf".
- El dialogo de este cliente 15 tardo >6s en renderizar en un intento
  (mismo gotcha sistemico de delay ya documentado en otros modulos de
  este sprint) - usar SIEMPRE polling largo (8-10s), nunca un wait fijo
  corto.

============================================================================
CONFIRMADO EN VIVO 15/11/2026 (ciclo de Grabar sobre cliente 15)
============================================================================
- **CP149**: cliente 3 (retirado) -> "Cliente retirado, no se pueden
  hacer modificaciones."
- **CP156** (Grabar sin cambios reales): "No ha modificado los datos"
  (un SOLO dialogo, sin paso de Confirmacion - el sistema detecta la
  ausencia de cambio ANTES de pedir confirmar, comparando el string
  tal cual se ve en pantalla contra lo recibido).
- **CP155** (fecha futura): "Fecha de Contrato debe ser menor o igual
  a la de hoy." (un solo dialogo, sin mutacion).
- **CP160** (fecha vacia): "Debe ingresar la Fecha de Contrato."
- **CP161** (formato invalido, probado con "31/13/2026"): "Fecha de
  Contrato no es válida."
- **CP158** (cancelar confirmacion): el flujo real con un cambio SI
  valido pasa por "Confirmación"/"¿Está seguro de la modificación?"
  (Cancelar/Aceptar) - clickeando "Cancelar" NO se aplica nada
  (confirmado: el dato vuelve exactamente al original al releer).
- **CP154/CP157** (Grabar con un cambio real valido): "Operación
  realizada." - PERO ver el HALLAZGO critico de abajo antes de asumir
  que el valor grabado es el que se escribio.

**HALLAZGO CRITICO - posible defecto real (15/11/2026): #fechaContrato
INVIERTE dia y mes al grabar**, pese a que el placeholder del campo
dice literalmente "dd/mm/aaaa". Confirmado de forma reproducible
(varias veces, con `fill()` Y con tipeo real via `press_sequentially`,
y verificado en sesiones de browser COMPLETAMENTE NUEVAS para
descartar cache): escribir "10/06/2026" y grabar hace que la
RELECTURA posterior muestre "06/10/2026" (dia y mes intercambiados,
mismo año). La comparacion de "sin cambios" (CP156) SI usa el string
tal cual se ve en pantalla (sin invertir) - esto genera un
comportamiento contraintuitivo: para que la pantalla vuelva a mostrar
un valor especifico "DD/MM/AAAA" hay que escribir "MM/DD/AAAA"
(invertido) en el campo. Si el valor actual en pantalla coincide
exactamente con lo que se quiere escribir invertido, hace falta un
paso intermedio con una fecha distinta primero (sino "no change" lo
bloquea sin aplicar el cambio real). **Esto afecta a CUALQUIER caso
que dependa de verificar el valor EXACTO de #fechaContrato tras un
Grabar exitoso (CP154, CP157, CP162) - usar SIEMPRE el valor
invertido al armar el assert, y restaurar con el mismo cuidado (puede
necesitar el paso intermedio).** Vale la pena reportarlo como hallazgo
a validar con el usuario/Desarrollo (no confirmado si es un bug real
del frontend o una conversion de formato de fecha intencional pero mal
documentada).

============================================================================
CONFIRMADO EN VIVO 15/11/2026 (CP151/CP159/CP164 - intentos)
============================================================================
HALLAZGO VIEJO (15/11/2026), QUEDO OBSOLETO - ver CP151 CONFIRMADO
  mas abajo: cliente real 4040900 pasaba el Leer normal en esta
  pantalla, concluyendo "no confirmable". 4040900 simplemente no
  sirve para esto (motivo no determinado) - no significa que el
  chequeo no exista.

**CP151 CONFIRMADO 17/11/2026**: cliente real **2098234** (sector 33
"Clientes Libres", el mismo que confirmo CP066/RF-04) -> Leer ->
"Cliente Libre — sin permisos suficientes." (em-dash real,
confirmado evitando la perdida de datos de capturar el mensaje crudo
via subprocess - ver GOTCHA de encoding en la memoria del proyecto).
Excepcion PERLIB de DACD ya vencida (`fecha_desactivac`=2026-11-15,
anterior a hoy) - sin mutar nada, Leer puro. OJO: mensaje literal
DISTINTO del de RF-04/RF-07 ("Cliente Libre. Sólo puede ser
modificado por el Area de Grandes Clientes") - cada pantalla tiene su
propia redaccion para el mismo chequeo conceptual.
- **CP159/CP164 CERRADO 17/11/2026 - NO EJECUTABLE POR UI (para NINGUN
  usuario), confirmado por codigo real de Desarrollo**: se probaron
  los 5 clientes reales con `estado_cliente=5` conocidos en toda la BD
  de Pruebas (3059, 2526, 2535, 2669, 3225) y **los 5, sin excepcion,
  dan "Cliente retirado, no se pueden hacer modificaciones."** en esta
  pantalla, con #numeroContrato/#fechaContrato vacios - pese a que
  `tecni` SI tiene una fila de contrato para todos ellos
  (`numero_contrato='0'`). **Desarrollo confirmo por codigo (no es el
  mismo mecanismo que CP054 - ver nota aparte, aqui NO es cuestion de
  credenciales/roles)**: el `Leer` de esta pantalla rechaza PRIMERO
  cualquier estado distinto de '0'/'3' con ese mismo mensaje
  (`BOFeccont`, `ESTADOS_VIGENTES = 0 y 3`, coherente con el legado
  `feccont.frm:432` que rechaza ANTES que el `:283` de MODES5) - un
  cliente en estado 5 NUNCA llega a Modificar, para NINGUN usuario
  (ni siquiera uno sin las funciones MODES5 llegaria mas lejos, porque
  el bloqueo de "retirado" es anterior e independiente del usuario).
  La validacion MODES5 de Modificar solo seria alcanzable llamando al
  endpoint directamente (prueba de servicio), no por interfaz.
  **Recomendacion explicita de Desarrollo**: marcar como no ejecutable
  por UI - mismo criterio que CP121 (RF-06). Documentado como
  hallazgo, no se escribe caso (no cuenta como pendiente real).
  **OJO: esto es DISTINTO de CP054 (RF-03)** - ahi SI haria falta otro
  usuario (credenciales), aca NINGUN usuario llega a ver el chequeo.
  **ACTUALIZACION 18/11/2026 (PR000349-SP10): por instruccion explicita
  del usuario, CP159/CP164 quedaron RETIRADOS de la MCP (Matriz de
  Casos de Prueba) en vez de solo "declinados" dentro de ella** - al
  estar confirmado que son no ejecutables por UI para ningun usuario,
  se eliminaron del Excel fuente, de `matriz_casos.json` y de los
  `.py` generados. Si otro proyecto encuentra este mismo mecanismo
  (estado_cliente especial bloqueado por un chequeo de prioridad mas
  alta antes de MODES5), considerar el mismo criterio de retiro en vez
  de dejarlo como "declinado".
============================================================================
PENDIENTE
============================================================================
- Confirmar el id/selector real del checkbox "Generar Nuevo Contrato"
  (no vino con id en el dump, value="on" pero no se confirmo is_checked()).
- CP148 (en proceso de habilitacion - necesita cliente de tabla
  `nucli`, mismo bloqueo de RF-03 CP036/057 y RF-07 CP144 fuente).
- CP159/164: CERRADO (ver arriba) - no ejecutable por UI para ningun
  usuario, confirmado por codigo, no cuenta como pendiente real.
- **CP162/163 CONFIRMADOS 15/11/2026, decision del usuario: usar
  clientes reales DESCARTABLES, no el cliente 15** (mutacion
  irreversible - numero correlativo propio, nunca vuelve al valor
  anterior):
  - **CP162**: cliente real **277627** (de los 27 ya registrados como
    empleado en RF-07, sin otro uso que choque) - original
    numeroContrato='0'/fechaContrato='02/05/2026' -> marcar "Generar
    Nuevo Contrato" + fecha "01/01/2026" (elegida porque dia==mes, su
    propio swap - evita la ambiguedad del HALLAZGO de inversion de
    arriba) + Grabar (2 dialogos, Confirmacion->Validacion) ->
    "Operación realizada." -> nuevo numeroContrato='1855547'
    (correlativo GLOBAL de toda la plataforma, no por cliente).
  - **CP163**: cliente real **4040900** (sector 33, Clientes Libres, ya
    usado en RF-04/RF-09) - original numeroContrato='21747' -> mismo
    flujo -> nuevo numeroContrato='1855548' (correlativo consecutivo al
    de CP162, confirma que es un contador global compartido entre
    todos los clientes). **"Cliente queda marcado como pendiente de
    proceso" (que exige la matriz) NO tiene ningun indicador visible en
    ESTA pantalla tras el Grabar** - no se pudo confirmar visualmente,
    el caso se escribio solo con lo que SI es verificable en esta UI
    (nuevo numero de contrato + fecha).
  - Nuevo helper reusable: `marcar_generar_nuevo_contrato()` (mismo
    patron de ant-checkbox que RF-09).
============================================================================
"""

import re


def abrir_modificacion_fecha_contrato(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Modificacion De Fecha De Contrato"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_fecha_contrato(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_contrato_si_aparece(app, frame)


def marcar_generar_nuevo_contrato(app, frame):
    """Clickea el checkbox visual 'Generar Nuevo Contrato' (ant-checkbox
    de ng-zorro, el <input> real esta oculto - requiere force=True sobre
    el wrapper visible, mismo patron que RF-09)."""
    frame.locator("label.ant-checkbox-wrapper, span.ant-checkbox").first.click(force=True)
    app.wait_for_timeout(600)


def _invertir_dia_mes(fecha):
    """'10/06/2026' -> '06/10/2026' (ver HALLAZGO CRITICO en la ficha
    tecnica: el campo #fechaContrato invierte dia/mes al grabar)."""
    dia, mes, anio = fecha.split("/")
    return f"{mes}/{dia}/{anio}"


def grabar_contrato(app, frame, aceptar_confirmacion=True):
    """Clickea 'Grabar'. Puede aparecer UN SOLO dialogo (si la
    validacion falla antes de pedir confirmacion, ej. sin cambios o
    fecha invalida) o DOS en cadena ('Confirmación' -> 'Ventana de
    Validación', solo cuando el cambio es real y valido). Devuelve el
    mensaje final, o 'CANCELADO' si se cancelo la confirmacion."""
    frame.get_by_role("button", name=re.compile(r"^\s*Grabar\s*$")).click()
    texto1, aceptar1 = _dialogo_contrato(app, frame)
    if aceptar1 is None:
        return None
    if "¿Está seguro" in (texto1 or ""):
        if not aceptar_confirmacion:
            cancelar1 = frame.get_by_role("button", name=re.compile(r"^\s*Cancelar\s*$"))
            if cancelar1.count() and cancelar1.last.is_visible():
                cancelar1.last.click()
                app.wait_for_timeout(600)
            return "CANCELADO"
        aceptar1.click()
        app.wait_for_timeout(800)
        texto2, aceptar2 = _dialogo_contrato(app, frame)
        if aceptar2 is not None:
            aceptar2.click()
            app.wait_for_timeout(600)
        return _ultimo_mensaje_contrato(texto2)
    aceptar1.click()
    app.wait_for_timeout(600)
    return _ultimo_mensaje_contrato(texto1)


def _dialogo_contrato(app, frame, intentos=25, espera_ms=400):
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            return frame.locator("body").inner_text(), aceptar.last
        app.wait_for_timeout(espera_ms)
    return None, None


def _ultimo_mensaje_contrato(texto):
    if not texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def cerrar_ventana_validacion_contrato_si_aparece(app, frame, intentos=12):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling largo (hasta 6s) porque el
    dialogo de esta pantalla puede tardar bastante en renderizar
    (confirmado en vivo). Si no aparece tras los reintentos, devuelve
    None."""
    texto = frame.locator("body").inner_text()
    for _ in range(intentos):
        if "Ventana de Validaci" in texto:
            break
        app.wait_for_timeout(500)
        texto = frame.locator("body").inner_text()
    if "Ventana de Validaci" not in texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = lineas.index(next(l for l in lineas if l.startswith("Ventana de Validaci")))
    mensaje = lineas[idx + 2] if idx + 2 < len(lineas) else None
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje
