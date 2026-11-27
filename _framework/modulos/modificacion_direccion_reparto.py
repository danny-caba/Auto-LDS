"""
Modulo: Modificacion de Direccion de Reparto (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Modificacion De Direccion
  De Reparto (OJO: el EF la llama "Modificacion de Direcciones" pero el
  nombre real en el menu es "Modificacion De Direccion De Reparto")
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.DirPostal)

Es la pantalla con MAS campos de direccion estructurada de las 7
mapeadas (via/puerta/manzana/lote/interior/block/grupo/sector/
urbanizacion, todos por separado).

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente)
- boton "Leer"
- #fechaModificacion (EDITABLE desde el inicio, no se desactiva - raro,
  confirmar si es un filtro o un dato que se escribe)
- Solo lectura tras Leer: #nombre (aria "Nombre / Razón Social"),
  #direccionSuministro, #distritoSuministro
- #direccionPostal, #ciudadPostal (EDITABLES desde el inicio)
- un checkbox sin id (probablemente "Tiene dirección postal de Reparto"
  del EF - activa/desactiva los "Cambios Restringidos")
- Direccion estructurada (todos EDITABLES, nacen DISABLED hasta Leer):
  #nombreVia, #puerta, #manzana, #lote, #interiorNro, #blockNro,
  #grupoNro, #sectorNro, #urbanizacion (+ varios inputs SIN id
  intercalados entre estos - probablemente los selects de Tipo de Via/
  Tipo de Urbanizacion que menciona el EF, re-explorar con mas detalle)
- boton "Limpiar" (nace DISABLED)
- #referenciaReparto, #referenciaLectura (EDITABLES, nacen DISABLED)
- boton "Descargar PDF"
- boton "Cerrar"
- boton "Modificar" (nace DISABLED)

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 14/11/2026 (cliente real 15 - SIN direccion postal de
reparto habilitada: checkbox desmarcado, direccionPostal/ciudadPostal
vacios, todo el bloque DIRECCION POSTAL estructurado deshabilitado)
============================================================================
- Leer vacio: Ventana de Validacion "Ingrese Número de Cliente." (mismo
  patron de los otros 8 modulos de este sprint).
- Cliente inexistente (probado con "1"): "Cliente no existe."
- Cliente 15: tras Leer, #numeroCliente queda disabled, el checkbox
  "Tiene dirección postal de Reparto" nace DESMARCADO y el bloque
  DIRECCION POSTAL estructurado (nombreVia/puerta/manzana/lote/
  interiorNro/blockNro/grupoNro/sectorNro/urbanizacion + combos) queda
  deshabilitado - el bloque REFERENCIAS (#referenciaReparto,
  #referenciaLectura) SI queda editable aun sin direccion habilitada
  (confirma CP170/CP182). El boton inferior "Cerrar" cambia a
  "Cancelar" tras un Leer exitoso (mismo patron de otros RF).
- El checkbox visual es un ant-checkbox de ng-zorro: el <input
  type=checkbox> real esta oculto (is_visible()=False); hay que
  clickear el wrapper visible (`label.ant-checkbox-wrapper` o
  `span.ant-checkbox`) con force=True, NO el input directamente (timeout
  de 30s si se intenta click() normal sobre el input).
- FLUJO REAL de "Modificar" (no documentado en el EF/matriz, descubierto
  en vivo): no es un solo dialogo. Son SIEMPRE 2 en cadena:
    1. "Confirmación" / "¿Está seguro de la modificación?" (botones
       Cancelar/Aceptar) - SIEMPRE aparece primero, pase lo que pase.
    2. Solo si se responde "Aceptar" al (1): un segundo dialogo
       "Ventana de Validación" con el resultado real - "Operación
       realizada." si grabo OK, "No se han realizado modificaciones."
       si no habia cambios, o el mensaje de error de validacion
       especifico (ej. "Debe ingresar la dirección postal de Reparto"
       para CP177) si fallo una regla de negocio.
  Si se responde "Cancelar" al dialogo (1), el dialogo (2) NUNCA
  aparece y NINGUN dato cambia (confirmado CP181) - pero la UI del
  checkbox puede quedar visualmente marcada/desmarcada segun el ultimo
  click del usuario aunque el backend no haya grabado nada: SIEMPRE
  re-Leer (no solo mirar el DOM) para verificar el estado real tras
  cualquier intento fallido o cancelado de Modificar.
- Para volver a Leer un cliente cuando #numeroCliente ya esta disabled
  (tras un Leer o un intento de Modificar previo), hay que clickear
  primero el boton inferior "Cancelar"/"Cerrar" (reinicia la pantalla)
  - sino el siguiente fill() sobre #numeroCliente cuelga 30s.
- "Descargar PDF" (cliente 15 consultado, click normal SIN force):
  descarga "ModificacionDirecciones_15.pdf".
- "Manual" (click normal, sin force): descarga
  "manual_usuario_direcciones.pdf".
============================================================================
CONFIRMADO EN VIVO 15/11/2026 (CP174/175/180/183)
============================================================================
- **CP174** (Tipo de Via seleccionado, Nombre de Via vacio): cliente
  real **1413868** (ya tiene "CL - CALLE" cargado de antes) - vaciar
  SOLO `#nombreVia` y Modificar -> pasa la Confirmacion normal (2
  dialogos) y el SEGUNDO dialogo da "Debe de Ingresar el nombre de la
  Via." Nada se graba (confirmado: `#nombreVia` sigue con su valor
  real tras un re-Leer, sin necesidad de restaurar).
- **CP175** (Puerta/Manzana/Lote los 3 vacios): cliente real 1413868,
  vaciar SOLO `#puerta` (manzana/lote ya estaban vacios) y Modificar ->
  "Ingrese <Nro de Puerta> o <Mz/UCV/UVC> o <Lote>" - **UN SOLO
  dialogo, SIN el paso previo de Confirmacion** (contradice lo que
  decia la ficha tecnica vieja de "siempre 2 dialogos sin excepcion" -
  corregido: ver `modificar_direccion_confirmando()`, algunas
  validaciones de campo se disparan ANTES de la Confirmacion, igual
  patron que RF-07/RF-08). Tampoco graba nada.
- **CP180/CP183 - el chequeo de autorizacion MODES5 SI aplica en esta
  pantalla, a diferencia de RF-03/RF-04** (ahi el Leer deja pasar
  normal a un cliente estado_cliente=5, el chequeo de autorizacion NO
  bloquea nada - ver CP054/CP082). En RF-09 el Leer de un cliente
  estado=5 (cliente real **3059**) tambien pasa normal, PERO el click
  en **"Modificar" SI rechaza** con "El rol DACD no está autorizado
  para efectuar esta acción." - confirmado 2 veces: (CP183) editando
  solo `#referenciaReparto` sin tocar el checkbox de direccion postal,
  y (CP180) marcando el checkbox "Tiene dirección postal de Reparto"
  (que SI se puede marcar/editar para este cliente) sin siquiera llenar
  la direccion - el rechazo de autorizacion tiene PRIORIDAD sobre
  cualquier validacion de campos incompletos. Confirmado que nada se
  graba en ambos casos (checkbox vuelve a quedar desmarcado al
  re-Leer).
HALLAZGO VIEJO (15/11/2026), QUEDO OBSOLETO - ver CP171 CONFIRMADO
  mas abajo: a diferencia de CP180/183 (que SI bloquean), el cliente
  real Cliente Libre **4040900** pasaba el Leer Y el Modificar
  COMPLETAMENTE normal (con la fila PERLIB de DACD todavia vigente en
  esa sesion, lo cual en realidad explicaba el pase sin bloqueo - no
  era evidencia de que el chequeo no existiera). Un intento de
  confirmar esto en vivo dejo temporalmente `#referenciaReparto` de
  4040900 con texto de prueba ("PRUEBA CP171 TEMPORAL") tras un
  "Operación realizada." real - restaurado a vacio y verificado en esa
  misma sesion.

**CP171 CONFIRMADO 17/11/2026**: cliente real **2098234** (sector 33
"Clientes Libres", el mismo que confirmo CP066/RF-04) -> Leer ->
"Cliente Libre — sin permisos suficientes." (em-dash real, mismo
mensaje que CP151/RF-08, distinto del de RF-04/RF-07). Excepcion
PERLIB de DACD ya vencida - sin mutar nada, Leer puro.

============================================================================
COMBOS ng-select RESUELTOS 15/11/2026 (tienen id real en el <nz-select>,
no en el <input> de busqueda interno - por eso el dump anterior de
`input:not([id])` no los encontraba)
============================================================================
#tipoVia (Via), #tipoManzana (Mz/Ucv/Uvc), #interiorTipo (Interior),
#blockTipo (Block), #grupoTipo (Bar/Cmte/Grupo), #sectorTipo (Anexo/
Sector), #tipoUrbanizacion (Tipo Urbanizacion), #distritoPostal
(Distrito (Postal)). Abrir con `.click()` normal sobre el `nz-select`,
las opciones salen en `nz-option-item`/`.ant-select-item-option`.
**OJO - combo con virtual scroll** (mismo gotcha ya documentado del
proyecto, "combo cdk-virtual-scroll subcontado"): un dump simple de
`nz-option-item` tras abrir `#distritoPostal` para cliente 1413868 solo
devolvio 26 de los distritos de Lima en orden alfabetico (hasta "SAN
BARTOLO") - la lista real es mas larga, hace falta scrollear el panel
virtual para leerla completa antes de usar esto para CP168/172.

============================================================================
CONFIRMADO EN VIVO 15/11/2026 (CP167/CP172)
============================================================================
- **CP167 CONFIRMADO**: cliente real de tabla `nucli` **4050375**
  (mismo origen que CP148/CP036/CP057) -> "Cliente nuevo — use el
  módulo de Nuevos Clientes." (mismo mensaje exacto de CP148/RF-08).

HALLAZGO VIEJO (15/11/2026), QUEDO OBSOLETO Y REVERTIDO (ver CP168
  CONFIRMADO y CP172 BLOQUEADO mas abajo, 17/11/2026) - evidencia
  vieja borrada (`CP172/` + el CSV que lo marcaba OK): se armo el
  scroll virtual del combo `#distritoPostal` (cliente 1413868) y dio
  "38 distritos, todos dentro de Lima", interpretado como "DACD SIN la
  funcion habilitante especial". **Este analisis estaba mal en 2
  puntos**: (1) el scroll nunca volvia al tope del panel virtual
  (`scrollTop += clientHeight` arrancando desde donde el combo abre,
  nunca hacia atras) - perdio los primeros 4 distritos alfabeticamente
  (Ancon, Ate-Vitarte, Barranco, Breña); (2) el criterio "fuera de
  concesion = provincia de Cañete" (QUILMANA/NUEVO IMPERIAL/SAN
  VICENTE DE CAÑETE) era una hipotesis de otra sesion/caso (RF-03,
  via `nucli`), nunca confirmada por Desarrollo para este catalogo
  especifico.
============================================================================
CP168 CONFIRMADO / CP172 BLOQUEADO 17/11/2026 (Desarrollo respondio)
============================================================================
- **Mecanismo real confirmado por Desarrollo**: la funcion habilitante
  NO es JEFESUCU (ese rol en RF-09 solo da acceso al RECURSO
  SRV.IMODIR, no a la funcion), es **SUPEFACT**
  (`DOImodir.ObtenerFuncionSupefact`: `SELECT FIRST 1 rol_a FROM
  funcion WHERE rol=<rol sesion> AND TRIM(rol_a)='SUPEFACT' AND
  empresa=7 AND DATE(fecha_desde)<=TODAY AND DATE(fecha_hasta)>=TODAY`,
  BD XNEAR/`dbtecnica`, tabla `funcion`). Catalogo real del combo:
  `tabla` (nomtacla="COMUNA", `empresa='7' AND sucursal='0000'`) -
  **42 distritos** con `valor BETWEEN 150100 AND 150199` (fuera de
  concesion) vs **65** con `valor_alf[1,1]='S'` (de concesion) -
  ambos numeros verificados exactos por BD. **DACD SI tiene SUPEFACT
  vigente** (`funcion.fecha_desde=2025-12-03`, `fecha_hasta=2050-12-31`,
  confirmado por BD) - por eso el combo de DACD SIEMPRE muestra los 42
  fuera de concesion, nunca los 65 de concesion.
- **CP168 CONFIRMADO SIN MUTAR NADA**: la precondicion ("usuario CON la
  funcion habilitante") ya se cumple con DACD. Cuerpo corregido para
  scrollear el panel virtual PRIMERO al tope (`scrollTop = 0`) antes de
  empezar a contar - confirma los 42 distritos completos (incluye
  Ancon/Ate-Vitarte/Barranco/Breña, que el intento viejo se perdia).
- **CP172 CONFIRMADO 18/11/2026 (corrige el bloqueo de abajo, QUEDO
  OBSOLETO)**: SUPEFACT retirado de DACD de verdad via el aplicativo
  de roles del usuario (confirmado por BD, sin fila - resto de
  funciones de DACD intactas, restaurado despues de confirmar).
  Cliente real **1413868** (mismo de CP168) -> combo Distrito con
  scroll completo (al tope primero, igual que CP168) -> **65
  distritos exactos, SIN "ANCON"** (el unico de los 3 marcadores
  originales que es realmente EXCLUSIVO de "fuera de concesion" -
  `tabla`.COMUNA, `valor_alf[1,1]`; los otros 2 marcadores viejos,
  Ate-Vitarte/Barranco, resultaron estar en AMBOS conjuntos a la vez,
  no son mutuamente excluyentes - se valida con el COUNT exacto +
  ANCON como marcador unico). Confirmado `--video`, sin mutacion
  (Leer puro).

HALLAZGO VIEJO (17/11/2026), QUEDO OBSOLETO - ver CP172 CONFIRMADO
  arriba: se penso que la unica forma de probarlo era mutar SUPEFACT
  (riesgoso, Desarrollo habia advertido sobre otro proyecto), y se
  decidio no mutar, dejando `CUERPOS_REALES["CP172"]` eliminada a
  proposito (`NotImplementedError`/"sin cuerpo"). El usuario
  consiguio el retiro real de SUPEFACT via su aplicativo de roles
  (mismo mecanismo ya usado para CP045/050/072/079/080), sin
  necesidad de tocar BD directo.
============================================================================
PENDIENTE
============================================================================
- Por que #fechaModificacion aparece editable desde el inicio (sin Leer
  previo) - confirmar si es realmente un campo de la cabecera o un
  filtro de otra naturaleza.
- CP176 (desmarcar casilla elimina el registro completo de direccion
  postal) sigue DELIBERADAMENTE sin intentar sobre 1413868 (unico
  cliente real con direccion postal completa conocido) hasta resolver
  los combos de arriba, para no arriesgar perder la base de datos de
  prueba sin forma de restaurarla.
============================================================================
"""

import re


def abrir_modificacion_direccion(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Modificacion De Direccion De Reparto"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_direccion(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        reiniciar_pantalla_direccion(app, frame)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_direccion_si_aparece(app, frame)


def reiniciar_pantalla_direccion(app, frame):
    """Clickea el boton inferior Cancelar/Cerrar para reactivar
    #numeroCliente antes de un nuevo Leer (ver gotcha en la ficha
    tecnica)."""
    boton = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
    if boton.count() and boton.first.is_visible():
        boton.first.click()
        app.wait_for_timeout(800)


def marcar_tiene_direccion_postal(app, frame):
    """Clickea el checkbox visual 'Tiene direccion postal de Reparto'
    (ant-checkbox de ng-zorro, el <input> real esta oculto - requiere
    force=True sobre el wrapper visible, ver ficha tecnica)."""
    frame.locator("label.ant-checkbox-wrapper, span.ant-checkbox").first.click(force=True)
    app.wait_for_timeout(500)


def cerrar_ventana_validacion_direccion_si_aparece(app, frame, intentos=15):
    """Polling para el dialogo simple 'Ventana de Validacion' con un
    solo boton Aceptar (Leer vacio/inexistente/OK). NO usar para
    Modificar - ese flujo son 2 dialogos en cadena, ver
    modificar_direccion_confirmando()/cancelar_confirmacion_modificar()."""
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            texto = frame.locator("body").inner_text()
            lineas = [l.strip() for l in texto.split("\n") if l.strip()]
            idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
            mensaje = lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None
            aceptar.last.click(force=True)
            app.wait_for_timeout(600)
            return mensaje
        app.wait_for_timeout(500)
    return None


def _dialogo_actual(app, frame, intentos, espera_ms=600):
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    for _ in range(intentos):
        if aceptar.count() and aceptar.last.is_visible():
            return frame.locator("body").inner_text(), aceptar.last
        app.wait_for_timeout(espera_ms)
    return None, None


def _ultimo_mensaje(texto):
    if not texto:
        return None
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def modificar_direccion_confirmando(app, frame):
    """Click 'Modificar' -> normalmente dialogo 'Confirmacion' (responde
    Aceptar) -> segundo dialogo 'Ventana de Validacion' con el resultado
    real (responde Aceptar), devuelve el mensaje del SEGUNDO dialogo
    ('Operación realizada.' / 'No se han realizado modificaciones.' /
    mensaje de error de validacion).

    EXCEPCION confirmada en vivo 15/11/2026 (CP175): algunas
    validaciones de campo (ej. Puerta/Manzana/Lote todos vacios) se
    disparan ANTES de llegar a pedir confirmacion - en ese caso aparece
    UN SOLO dialogo directo con el mensaje de error (sin "¿Está
    seguro"), igual que en RF-07/RF-08. Se detecta mirando si el primer
    dialogo contiene "¿Está seguro" antes de asumir que viene un
    segundo."""
    frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$")).click()
    texto1, aceptar1 = _dialogo_actual(app, frame, intentos=25)
    if aceptar1 is None:
        return None
    if "¿Está seguro" not in (texto1 or ""):
        aceptar1.click(force=True)
        app.wait_for_timeout(600)
        return _ultimo_mensaje(texto1)
    aceptar1.click(force=True)
    texto2 = None
    for _ in range(25):
        app.wait_for_timeout(400)
        actual = frame.locator("body").inner_text()
        if actual != texto1 and "Ventana de Validaci" in actual:
            texto2 = actual
            break
    aceptar2 = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    if texto2 is not None and aceptar2.count() and aceptar2.last.is_visible():
        aceptar2.last.click(force=True)
        app.wait_for_timeout(600)
    return _ultimo_mensaje(texto2)


def cancelar_confirmacion_modificar(app, frame):
    """Click 'Modificar' -> en el dialogo 'Confirmacion' responde
    'Cancelar' (no 'Aceptar') - el segundo dialogo NUNCA aparece y
    ningun dato cambia (confirmado en vivo, CP181)."""
    frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$")).click()
    cancelar = frame.get_by_role("button", name=re.compile(r"^\s*Cancelar\s*$"))
    for _ in range(25):
        if cancelar.count() and cancelar.last.is_visible():
            cancelar.last.click(force=True)
            app.wait_for_timeout(600)
            return
        app.wait_for_timeout(400)
