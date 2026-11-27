"""
Modulo: Mantenimiento de Empleados con Descuento (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Mantenimiento De Empleados
  Con Descuento
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.Empleado - unico RF de
  este sprint que orquesta Plataforma.Sqlgui para busqueda)

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente)
- boton "?" (aria-label "Buscar cliente") - abre un modal propio, titulo
  real confirmado: "Búsqueda de Clientes Registrados como Empleados"
  (SOLO busca entre clientes YA registrados como empleado con
  descuento, NO es un buscador generico de cualquier cliente - util
  para RF-07 puntual, no sirve como fuente de un cliente cualquiera
  para las otras 6 pantallas de este sprint).
- boton "Leer"
- Solo lectura tras Leer: #nombre, #direccion, #distrito, #tarifa
- #descuentoPlanilla (checkbox, nace DISABLED), #planilla, #codigo
  (nacen DISABLED - datos de la condicion de Empleado con Descuento)
- boton "Descargar PDF"
- boton "Cerrar"
- boton "Eliminar" (nace DISABLED)
- boton "Ingresar" (nace DISABLED)

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, sin registro de
empleado con descuento)
============================================================================
- Leer vacio: Ventana de Validacion "Ingrese Número de Cliente del
  Empleado".
- Cliente inexistente (probado con "1"): Ventana de Validacion
  "Cliente no existe."
- Cliente SIN registro de empleado (cliente 15): tras Leer aparece de
  INMEDIATO (no al clickear "Ingresar") un dialogo de Confirmacion
  "Cliente no está registrado como empleado. Desea ingresarlo?" con
  Cancelar/Aceptar. "Cancelar" RESETEA TODA LA PANTALLA (limpia
  #numeroCliente/#nombre/etc, no solo rechaza la oferta - confirma
  CP134 "la consulta se cancela"); "Aceptar" entra a modo Ingresar
  (habilita #planilla/#codigo para completar el alta, MANTENIENDO los
  datos del cliente en pantalla - util si se necesita el cliente
  consultado visible sin aplicar ningun cambio real todavia, ej. para
  CP145 Descargar PDF).
- "Manual" (click normal, sin force): descarga
  "manual_usuario_empleados_descuento.pdf".
- "Descargar PDF" (click normal, sin force): descarga "Emple_15.pdf"
  (nombre = Emple_<numeroCliente>.pdf).
- Campos de cliente 15: #distrito="LA VICTORIA", #tarifa="BT4".

============================================================================
CONFIRMADO EN VIVO 14-15/11/2026 (ciclo completo Ingresar->Modificar->
Eliminar sobre cliente 15, restaurado a "sin registro" al final)
============================================================================
- **CP133**: cliente 525 (facturacion en curso) -> "El suministro se
  encuentra en proceso de facturación. Solo podrá consultar los datos"
  (Leer da esto directo, sin ni siquiera ofrecer el alta).
- Tras aceptar la oferta de alta, #planilla (maxlength=2) y #codigo
  (maxlength=4) quedan editables - escribir mas digitos de los que
  entran se trunca solo (gotcha de navegador, no hace falta JS) y las
  letras se descartan automaticamente con tipeo real
  (`press_sequentially`, NO `fill()` que no dispara el filtro).
- **"Ingresar" vacio** -> "Ingrese Planilla del Empleado" (CP136).
- **"Ingresar" con datos validos** (planilla=12, codigo=3456): dialogo
  "Confirmación" / "¿Está seguro de ingresar empleado?" -> "Empleado
  ingresado." (CP135). Tras esto los botones pasan de
  "Ingresar" a "Modificar"+"Eliminar" (confirma CP130 de paso).
- **"Modificar"**: el 1er click SOLO habilita #planilla/#codigo (igual
  patron que RF-01); hay que rellenar y clickear una 2da vez para que
  dispare el mismo flujo de 2 dialogos -> "Empleado actualizado."
- **"Eliminar"**: dialogo "¿Está seguro de eliminar empleado?" ->
  "Empleado eliminado." - vuelve al estado "sin registro" (boton
  vuelve a "Ingresar").
============================================================================
CONFIRMADO EN VIVO 15/11/2026 (CP138/CP144, reusando el hallazgo de
autorizacion MODES5 recien confirmado en RF-09)
============================================================================
- **CP138 - a diferencia de RF-03/RF-04 (donde el chequeo MODES5 no
  bloquea nada), en RF-07 "Ingresar" SI rechaza con el mismo mensaje
  generico ya visto en RF-09**: cliente real **3059** (estado=5, sin
  registro de empleado), aceptar la oferta de alta -> llenar
  Planilla=12/Codigo=3456 -> "Ingresar" -> Confirmacion (Aceptar) ->
  "El rol DACD no está autorizado para efectuar esta acción." Nada se
  graba (releer sigue ofreciendo el alta, confirma que NO quedo
  registrado). **OJO de timing**: el 2do dialogo puede tardar mas de
  800ms+400ms*pocos intentos en aparecer (confirmado en vivo necesito
  ~2-3s reales) - `_resolver_dialogos_empleado()` ya tiene margen
  suficiente (hasta 10s de polling), no hace falta tocarlo.
HALLAZGO VIEJO, QUEDO OBSOLETO - ver CP132 CONFIRMADO mas abajo:
  cliente real Cliente Libre 4040900 pasaba el Leer normal en esta
  pantalla (sin rechazo) - 4040900 simplemente no sirve para esto.

**CP132 CONFIRMADO 17/11/2026**: cliente real **2098234** (sector 33
"Clientes Libres", el mismo que confirmo CP066/RF-04) -> Leer ->
"Cliente Libre. Sólo puede ser modificado por el Area de Grandes
Clientes" (MISMO mensaje literal que CP066/RF-04). El chequeo tiene
PRIORIDAD sobre la oferta "Desea ingresarlo?" (confirmado: la oferta
no llega a aparecer). Excepcion PERLIB de DACD ya vencida - sin mutar
nada. RF-07 queda 18/18 (100%).
- **CP144 (buscador auxiliar) CONFIRMADO**: el elemento "?" es un
  `<span>` plano (NO tiene role=button ni aria-label - la ficha vieja
  decia lo contrario, corregido), ubicado justo despues del texto "N.°
  de Cliente". Click (force=True) abre el modal "Búsqueda de Clientes
  Registrados como Empleados"; su boton "Buscar" (con la grilla de
  busqueda vacia) devuelve LA LISTA COMPLETA de clientes ya registrados
  como empleado (**27 filas reales** confirmadas: 54516, 277627,
  429422, 580284, 621937, 716592, 742187, 982037, 1079500, 1087744,
  1206199, 1243061, 1277616, 1279269, 1279823, 1291549, 1385145,
  1410218, 1466503, 1498808, 1572491, 1674925, 1721259, 1829042,
  1873192, 1917161, 2082047 - columnas CLIENTE/PLANILLA/CODIGO/
  DESCUENTO/ROWID). Doble-click en una fila + "Seleccionar" cierra el
  modal, completa `#numeroCliente` y ejecuta el Leer automaticamente
  (confirmado con cliente 54516: nombre y planilla quedaron poblados
  sin un click adicional en "Leer"). **Util tambien como fuente de
  datos reales para CP142** (cualquiera de estos 27 YA tiene un
  registro de empleado vigente, sin necesitar armar el alta primero).
============================================================================
- **CP142 CONFIRMADO**: escaneando los 27 clientes de arriba (solo
  Leer, sin mutar nada), 3 tienen ADEMAS facturacion en curso -
  **54516, 716592, 1279823** - los 3 muestran "El suministro se
  encuentra en proceso de facturación. Solo podrá consultar los datos"
  Y mantienen `Eliminar` deshabilitado pese a ya tener un registro de
  empleado vigente (`Modificar` SI existe en el DOM, confirma que el
  cliente esta registrado). Caso escrito con cliente **54516**.
- **GOTCHA de esta pantalla**: "Eliminar" (e "Ingresar") SIEMPRE existen
  en el DOM, nunca desaparecen - lo que cambia segun el estado real es
  si quedan `is_enabled()` o no (mientras el dialogo de oferta de alta
  sigue abierto, AMBOS quedan deshabilitados por el overlay del modal).
  **NO usar `.count()==0` para verificar "no deberia estar registrado"
  - usar `is_enabled()`**, igual criterio que CP130.
- **CP143 CONFIRMADO 16/11/2026** con un INSERT sintetico temporal
  aprobado por el usuario. Se confirmo primero por BD (no solo
  escaneando los 27 ya conocidos por UI) que NINGUN cliente real tiene
  a la vez fila en `emple` Y `estado_cliente=5`
  (`SELECT e.* FROM emple e, cliente c WHERE e.numero_cliente =
  c.numero_cliente AND c.estado_cliente=5` -> 0 filas). Tabla real
  `emple` (numero_cliente, ficha, consumo_acum, limite_jubilado, rol,
  filial, tipo_empleado, tiene_descuento, empresa) - ejemplo real:
  filial='03', tipo_empleado='A', tiene_descuento='S'. Insertado para
  cliente **3059** con ficha='999999' (libre, confirmado antes),
  revertido con DELETE apenas termino la corrida. Con el registro
  sintetico, "Eliminar" SI queda habilitado (a diferencia de
  "Ingresar" en CP138, que arranca deshabilitado hasta aceptar la
  oferta de alta) - al clickearlo + confirmar "¿Está seguro de
  eliminar empleado?" -> MISMO mensaje de CP138: "El rol DACD no está
  autorizado para efectuar esta acción." - confirma que el rechazo
  MODES5 aplica tanto a Ingresar como a Eliminar en esta pantalla. El
  registro NO se elimino tras el rechazo (verificado releyendo,
  "Eliminar" sigue habilitado).
============================================================================
CORREGIDO EN VIVO 16/11/2026 (CP129/CP134/CP145 - bug real de carrera
contra leer_cliente_empleado())
============================================================================
**`leer_cliente_empleado()` ACEPTA la oferta de alta ("Desea
ingresarlo?") automaticamente de forma interna** (util para el resto de
los casos que necesitan pasar el tramite sin interactuar con ella). Los
3 casos que necesitan OBSERVAR la oferta antes de que se resuelva
(CP129, verificarla y luego Cancelar; CP134, lo mismo; CP145, verla y
Aceptar manualmente para mantener el cliente en pantalla) estaban
escritos usando este helper igual, generando una carrera de timing:
a veces el helper capturaba y resolvia la oferta ANTES de que el cuerpo
del caso pudiera verificarla/actuar sobre ella (fallo intermitente -
"no se vio el ofrecimiento" o timeout esperando un boton "Aceptar" que
el helper ya habia clickeado). **Confirmado en vivo reproduciendo el
fallo 2 veces en cada uno de los 3 casos durante un backfill de video
masivo.** Fix: estos 3 casos ahora hacen el Leer MANUAL (sin pasar por
`leer_cliente_empleado()`) y pollean ellos mismos el boton "Aceptar" de
la oferta antes de decidir que hacer con ella - `leer_cliente_empleado()`
sigue siendo la opcion correcta para CUALQUIER otro caso que solo
necesite pasar el tramite sin inspeccionar el dialogo en si.
============================================================================
PENDIENTE: ninguno - RF-07 queda 18/18 (100%), CP132 CONFIRMADO
17/11/2026 (ver arriba)
============================================================================
============================================================================
"""

import re


def abrir_mantenimiento_empleados(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Mantenimiento De Empleados Con Descuento"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_empleado(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    # Si el Cliente no esta registrado como empleado, aparece de
    # INMEDIATO (no al clickear "Ingresar") una "Confirmación" generica
    # ("Desea ingresarlo?", Cancelar/Aceptar) - DISTINTA de la "Ventana
    # de Validacion" que maneja cerrar_ventana_validacion_empleado_si_aparece()
    # de abajo. Hay que aceptarla (entra a modo Ingresar, sin aplicar
    # ningun cambio real todavia) ANTES de poder usar #planilla/#codigo.
    aceptar_oferta = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(10):
        if aceptar_oferta.count() and aceptar_oferta.last.is_visible():
            texto_oferta = frame.locator("body").inner_text()
            if "Desea ingresarlo" in texto_oferta:
                aceptar_oferta.last.click(force=True)
                app.wait_for_timeout(800)
            break
        app.wait_for_timeout(300)
    return cerrar_ventana_validacion_empleado_si_aparece(app, frame)


def cerrar_ventana_validacion_empleado_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar. Si no aparece tras los reintentos, devuelve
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


def _dialogo_actual_empleado(app, frame, intentos=25, espera_ms=400):
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            return frame.locator("body").inner_text(), aceptar.last
        app.wait_for_timeout(espera_ms)
    return None, None


def _ultimo_mensaje_empleado(texto):
    if not texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def _resolver_dialogos_empleado(app, frame):
    """Tras un click en Ingresar/Modificar/Eliminar puede aparecer UN
    SOLO dialogo (si la validacion de campos obligatorios falla ANTES
    de llegar a pedir confirmacion, ej. Planilla vacia) o DOS en
    cadena: 'Confirmación' / '¿Está seguro...?' (Aceptar) -> 'Ventana
    de Validación' con el resultado real. Detecta cual es cual por el
    texto y devuelve siempre el mensaje FINAL (el de la Ventana de
    Validación si hubo 2, o el del dialogo unico si solo hubo 1)."""
    texto1, aceptar1 = _dialogo_actual_empleado(app, frame)
    if aceptar1 is None:
        return None
    if "¿Está seguro" in (texto1 or ""):
        aceptar1.click()
        app.wait_for_timeout(800)
        texto2, aceptar2 = _dialogo_actual_empleado(app, frame)
        if aceptar2 is not None:
            aceptar2.click()
            app.wait_for_timeout(600)
        return _ultimo_mensaje_empleado(texto2)
    aceptar1.click()
    app.wait_for_timeout(600)
    return _ultimo_mensaje_empleado(texto1)


def ingresar_empleado(app, frame, planilla, codigo):
    """Llena Planilla/Codigo y clickea 'Ingresar'. Devuelve el mensaje
    final (ver _resolver_dialogos_empleado)."""
    frame.locator("#planilla").fill(planilla)
    frame.locator("#codigo").fill(codigo)
    frame.get_by_role("button", name=re.compile(r"^\s*Ingresar\s*$")).click()
    return _resolver_dialogos_empleado(app, frame)


def modificar_empleado(app, frame, planilla=None, codigo=None):
    """Primer click en 'Modificar' solo habilita los campos (si vienen
    disabled); si se pasan planilla/codigo, los llena y hace el 2do
    click real. Devuelve el mensaje final."""
    boton = frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$"))
    if frame.locator("#planilla").is_disabled():
        boton.click()
        app.wait_for_timeout(600)
    if planilla is not None:
        frame.locator("#planilla").fill(planilla)
    if codigo is not None:
        frame.locator("#codigo").fill(codigo)
    boton.click()
    return _resolver_dialogos_empleado(app, frame)


def eliminar_empleado(app, frame):
    """Clickea 'Eliminar', confirma, y devuelve el mensaje final
    ('Empleado eliminado.')."""
    frame.get_by_role("button", name=re.compile(r"^\s*Eliminar\s*$")).click()
    return _resolver_dialogos_empleado(app, frame)
