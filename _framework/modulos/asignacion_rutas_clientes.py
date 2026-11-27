"""
Modulo: Asignacion de Rutas a Clientes (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Asignación De Rutas A Clientes
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.Camrut)

No confundir con "Traslado De Clientes" (modulos/traslado_clientes.py,
dominio Retiro y Castigo de Clientes - app distinta) ni con "Relacion
Sucursal - Sector - Zona" (modulos/relacion_sucursal_sector_zona.py,
mantenedor de catalogo, no de clientes).

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente)
- boton "Leer"
- Solo lectura tras Leer: #nombre, #direccion, #distrito, #tarifa
- #sectorActual, #zonaActual, #correlativoActual (solo lectura, ruta
  vigente)
- #sectorNuevo, #zonaNueva, #correlativoNuevo (nacen DISABLED hasta Leer
  exitoso - EDITABLES despues, es la "Ruta Nueva" del EF)
- boton "Descargar PDF" (siempre habilitado, no depende de backend segun
  el EF - exportacion local de la pantalla)
- boton "Cerrar"
- boton "Actualizar" (CORRECCION 14/11/2026: queda HABILITADO apenas
  Leer carga el cliente, con los 3 campos de Ruta Nueva todavia vacios
  - NO nace deshabilitado como se penso al principio. La validacion de
  campos obligatorios ocurre recien al clickear, no antes.)

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A. -
tipo "Antiguo"/historial consolidado, saldoActual=473,70 DISTINTO DE
CERO - util tambien para probar traslado de saldo)
============================================================================
- Cliente 15 es del tipo "Antiguo" (RN-35): #sectorActual=30,
  #zonaActual=340, #correlativoActual=0421, #sucursal=3200,
  #saldoActual=473,70, #interesMes=0,00, #interesAcumulado=0,00,
  #tarifaAntiguo=BT4. #numeroCliente tras Leer muestra "15 - 9"
  (numero + digito verificador) y queda disabled.
- Leer vacio: Ventana de Validacion "Debe ingresar Número de Cliente."
- Cliente inexistente (probado con "1"): Ventana de Validacion
  "Cliente no existe."
- "Descargar PDF" funciona con cliente 15: descarga directa
  "Camrut_15.pdf" (nombre = Camrut_<numeroCliente>.pdf, sin dialogo
  de confirmacion).
- boton "Manual" existe (confirmado en el listado de botones) pero
  el locator `button.filter(has_text=regex)` con anclas ^$ no lo
  encontro en un intento - usar el mismo patron que funciono en RF-01/
  RF-02: `frame.locator("button", has_text=re.compile(r"^\\s*Manual\\s*$"))`.
- GOTCHA real: el click en "Descargar PDF" con `click(force=True)`
  NUNCA dispara el evento `download` de Playwright (timeout de 30s
  confirmado 2 veces, con capturas que muestran la pantalla
  perfectamente normal, sin ningun error visible) - un click NORMAL
  (sin `force=True`) sobre el mismo boton SI funciona al toque. No se
  investigo la causa exacta (posible: el handler real necesita un
  evento de click "de verdad" con hover/focus previos que `force=True`
  se salta). Aplica probablemente a cualquier boton de descarga de
  PDF/Excel en pantallas nuevas de este sprint - probar primero SIN
  `force=True` en botones de descarga, reservar `force=True` para
  casos donde de verdad hay un overlay tapando el elemento.

============================================================================
CONFIRMADO EN VIVO 14/11/2026 (cliente real 3059 - LOMBARDI GALLARDO
GLORIA, estado_cliente=5 en BD "estado comercial especial", sucursal
3200, ruta actual sector=15/zona=345/correlativo=0014)
============================================================================
- Leer carga sin ningun rechazo (Actualizar queda habilitado, igual que
  con cliente 15) - el cargo/puesto de la sesion DCABA_DW esta VACIO en
  la tabla `rol` (BD Informix, verificado en vivo con el usuario), lo
  que significa que NUNCA matchea ningun codigo de MODES5 (1-5) - por
  eso los 9 casos "estado comercial especial SIN autorizacion" del
  sprint (incluyendo CP054 aca) no necesitan NINGUN cambio de BD, solo
  este cliente real.
- Al intentar Actualizar usando la MISMA ruta actual del cliente como
  "ruta nueva" (sector=15, zona=345, correlativo=0014): "Ventana de
  Validacion" -> "Ruta esta asignada a otro cliente." - el backend NO
  distingue "la ruta ya es tuya" de "la ruta es de otro", asi que esto
  sirve igual de bien como la ruta-ya-ocupada que pide CP043, sin
  necesitar encontrar el numero de OTRO cliente real con una ruta
  conocida.
- Con Nueva Ruta parcialmente llena (solo #sectorNuevo, #zonaNueva y
  #correlativoNuevo vacios) y Actualizar: "Ventana de Validacion" ->
  "Ingrese zona." (mensaje especifico por campo faltante, no uno
  generico) - sirve para CP046.
- CP038 (cliente 525, facturacion en curso): "Cliente se encuentra en
  proceso de facturación, sírvase efectuar la modificación al termino
  del proceso."
- CP049 (sector incompatible con la tarifa): cliente 3059 (tarifa
  propia) + sector destino 30/zona 340 (tarifa de cliente 15, BT4) ->
  "Nuevo sector no puede ser asociado a la clave tarifa" - confirma que
  3059 y 15 tienen tarifas incompatibles entre si, util dato para
  futuros casos de este tipo.
- Huecos de ruta confirmados DENTRO del propio sector/zona de cliente
  3059 (sector=15/zona=345/sucursal=3200): correlativo 0016 LIBRE
  (0014=el mismo 3059, 0015=ocupado por otro cliente real).

**HALLAZGO IMPORTANTE (14/11/2026) sobre CP054 (estado comercial
especial sin autorizacion)**: a diferencia de RF-01/RF-02 (donde
`estado_cliente=5` dispara un rechazo generico de "cliente no
activo/no pertenece a LDS" ANTES de llegar a la accion), en ESTA
pantalla el Leer de 3059 carga sin ningun rechazo Y el Actualizar
TAMBIEN se aplica normal ("Operación realizada.", confirmado moviendo
a 3059 al correlativo 0016 libre y restaurando a 0014 despues) - la
autorizacion MODES5 NO bloquea nada aca tampoco (cargo vacio de DACD).
**CP054 EXPLICADO POR DESARROLLO 17/11/2026 - NO ES DEFECTO, es una
diferencia de implementacion entre pantallas, ya trackeada
internamente (D-06 pendiente, D-35)**: en RF-03 (y RF-04) MODES5 se
valida contra los ROLES FUNCIONALES del usuario (tabla `funcion`,
BD XNEAR) ADEMAS del rol personal, y solo en Modificar (el estado 5
deja Leer libre). DACD tiene **JEFEOPCO** y **SUPCVTAS** (ambos
figuran en MODES5), por eso queda autorizado y nunca se bloquea -
explica por completo el "Operación realizada." observado. En
RF-07/08/09 la comparacion es solo contra el ROL/USUARIO de sesion
como string literal (legado `idRol(0)`) - como las descripciones de
MODES5 son nombres de FUNCIONES (EXPLVTAS/JEFEOPCO/SUPCVTAS, no
nombres de usuario), "DACD" nunca coincide ahi y SI se bloquea -
coherente con el patron ya confirmado en RF-07 (CP138/CP143) y
documentado tambien para RF-08/09. **Para ver el rechazo en RF-03
haria falta un usuario SIN esas funciones** (Desarrollo sugirio ACR,
ACR2, AINTE1, AINTE2 o ALAL, con acceso a SRV.CAMRUT, sobre cliente
3059/sucursal 3200) - credenciales que el QA no tiene (mismo patron
que JCCB/SDC de CP016 en RF-01). **Decision del usuario: documentar
como hallazgo explicado, no agregar a la lista de credenciales a
pedir por ahora.** No se escribe caso con assert invertido.

============================================================================
CONFIRMADO EN VIVO 15/11/2026 (CP036, clientes nucli)
============================================================================
- **CP036 CONFIRMADO**: 5 clientes reales de tabla `nucli` (4050375,
  4050364, 4050338, 4050324, 4050309 - `SELECT numero_cliente FROM
  nucli WHERE numero_cliente NOT IN (SELECT numero_cliente FROM
  cliente)`) cargan SIN rechazo. **GOTCHA de verificacion: los campos
  de esta pantalla NO tienen texto de label visible, solo
  `aria-label`** - un dump con `body.inner_text()` NO los detecta (dio
  un falso negativo la primera vez, parecia que la pantalla no tenia
  los campos del EF) - hay que usar `input.evaluate("el =>
  el.getAttribute('aria-label')")` o directamente los ids reales.
  **La pantalla SI renderiza un set de campos DISTINTO segun el tipo de
  cliente** (confirma la logica condicional del EF): cliente "Antiguo"
  (ej. 15) -> `#saldoActual`/`#interesMes`/`#interesAcumulado`/
  `#tarifaAntiguo`/`#sucursal`; cliente "Nuevo"/nucli -> `#distrito`/
  `#entreCalles`/`#cooge`/`#destinoServicio`/`#medidorPrincipal`/
  `#tarifaNuevo` (nombres de ids CASI identicos a los del EF: Cooge,
  Entrecalles, Destino Servicio, Caracteristica del Medidor Principal).
  `#entreCalles`/`#cooge`/`#destinoServicio` vienen VACIOS en los 5
  candidatos (sin dato real cargado en BD para esos 3 campos
  puntuales), pero `#distrito` y `#medidorPrincipal` SI tienen valores
  reales ('A'/'M') - caso escrito con **4050364** (distrito='SAN
  VICENTE DE CAÑETE', medidorPrincipal='A', tarifaNuevo='BT5').
- **CP057 (cambiar ruta de cliente en proceso de habilitacion) -
  INTENTADO, sin exito todavia**: la ruta conocida libre de cliente 15
  (sector 30/zona 340/correlativo 0002) NO sirve para ninguno de los 5
  nucli de arriba (da "Sector no tienen atributos definidos" en 3,
  "Nuevo sector no puede ser asociado a la clave tarifa" en 1, "Ruta no
  corresponde a la sucursal del cliente." en 1) - cada nucli
  probablemente pertenece a una sucursal/tarifa DISTINTA a la de
  cliente 15 y necesita su PROPIA ruta libre real, no identificada
  todavia.
============================================================================
PENDIENTE (necesita datos/precondiciones que el cliente 15/3059 no cubren)
============================================================================
- **CP040 (sin sucursal asignada) - BLOQUEADO POR FALTA DE DATO,
  confirmado 16/11/2026**: no existe NINGUN cliente en toda la BD de
  Pruebas con `sucursal` NULL/'0000'/vacia (confirmado exhaustivamente
  en PR000349-SP10/RF-04 CP064 - `SELECT sucursal, COUNT(*) FROM
  cliente GROUP BY sucursal` solo devuelve las 10 sucursales reales,
  cada una con decenas de miles de filas). Se probo tambien un UPDATE
  sintetico (ver CP064) que dio el mensaje GENERICO de "otra
  sucursal", no el especifico de "intentar mas tarde" - mismo
  enmascaramiento. Documentado como hallazgo, no se escribe caso.
- **CP057 CONFIRMADO 16/11/2026**: cliente real `nucli` **4050338**
  (sucursal 1000, sector=10/zona=064/correlativo=3430 - en proceso de
  habilitacion, sin fila todavia en `cliente`) -> ruta libre real
  dentro del mismo sector/zona: correlativo **0001** (confirmado 0
  ocupado via `cliente`) -> "Operación realizada." -> restaurado a
  3430 al final, verificado con 2 Leer independientes (antes/despues).
  **OJO/CUIDADO para casos futuros con clientes nucli**: a diferencia
  de clientes "Antiguo" normales, estos SI pueden tener una ruta ya
  asignada (no vienen necesariamente vacios) - NO asumir que un
  cliente nucli esta "sin ruta" sin Leerlo primero (un intento inicial
  de solo explorar sin preguntar mutó la ruta real de 4050338 de 3430
  a 0001 antes de notar que tenia una ruta previa real; se revirtio de
  inmediato). La tabla real donde se guarda esta ruta NO es `cliente`
  ni `caruta` (ambas sin fila para este cliente) - sigue sin
  identificar, no bloqueante porque la UI misma confirma el valor.
- **CP041 CONFIRMADO 17/11/2026** (reemplaza el hallazgo viejo de
  abajo, que quedo OBSOLETO): Desarrollo identifico 2 causas reales
  combinadas por las que nunca se reprodujo antes:
  1. El servicio `camrut` (RF-03) tenia un bug real de autorizacion
     PERLIB, corregido en el commit `d26d00e` (26/10/2026) - pero
     Pruebas seguia corriendo la imagen VIEJA `1.0.21-qa` (sin el fix)
     hasta que se redesplego a `1.0.24-qa` el 17/11/2026.
  2. El criterio de "Cliente Libre" en ESTA pantalla es DISTINTO al
     de RF-04/07/08/09: aqui se basa en que el SECTOR del cliente
     tenga la marca Libre (tabla `tabla`/nomtabla='SECTOR',
     `valor_alf[4,4]='S'`, ej. sector 33) - NO en `cliente.tipo_cliente`.
     El sector 33 tiene 1165 clientes en Pruebas: 783 con
     `tipo_cliente='6'` (NO son Libres para efectos de autorizacion,
     el rechazo NO debe aparecer con ellos - comportamiento correcto)
     y 382 con `tipo_cliente='7'` (SI deberian disparar el rechazo).
     4040900 (usado en todos los intentos viejos) es `tipo_cliente='6'`
     - por eso nunca broteo el rechazo, con razon.
  Confirmado en vivo con cliente real **2098234** (`tipo_cliente='7'`,
  sector 33, sucursal 3100 - mismo cliente que desbloquea CP066/132/
  151/171 de otros RF) -> **"Usuario no autorizado para modificar
  Cliente Libre"**.

HALLAZGO VIEJO (14-15/11/2026), QUEDO OBSOLETO - ver arriba:
  se probo con 4040900 (tipo_cliente='6', por eso nunca aplicaba) con
  la excepcion PERLIB vigente y desactivada, sin reproducir el
  rechazo - se penso que el chequeo no estaba implementado en ninguna
  de las 5 pantallas del sprint, pero en realidad era una combinacion
  de version vieja del servicio (RF-03) + cliente con el tipo
  incorrecto (todas las pantallas). Ver tambien
  `cambio_sucursal_clientes.py`/`mantenimiento_empleados_descuento.py`/
  `modificacion_fecha_contrato.py`/`modificacion_direccion_reparto.py`
  para el estado de CP066/132/151/171 con este mismo cliente real.
- **CP048/050/052 - DECLINADOS 17-18/11/2026** (ver
  `casos_declinados.json` del proyecto para el motivo exacto de cada
  uno - CP050/052 necesitan JEFESUCU retirado PERO ADEMAS tienen un
  2do bloqueo estructural -ver CP051/053 abajo-, CP048 imposible para
  cualquier usuario porque MODS41 no tiene filas en Pruebas).
- **CP054 - NO CONFIRMABLE, probado EXHAUSTIVAMENTE 18/11/2026
  quitando las 3 funciones de MODES5 a la vez (ya NO es un problema
  de credenciales)**: JEFEOPCO y SUPCVTAS retirados de DACD via el
  aplicativo de roles (confirmado por BD) - DACD YA NO tiene NINGUNA
  de las 3 funciones que lista MODES5 (EXPLVTAS/JEFEOPCO/SUPCVTAS). 2
  intentos con cliente real **3059** (estado_cliente='5'): (1) mismo
  sector/zona, solo correlativo nuevo (14->16) -> "Operación
  realizada."; (2) cambio de sector REAL con codigo mayor y
  tarifa-compatible (15->16, sucursal 3200) -> "Operación realizada."
  OTRA VEZ. AMBOS mutaron realmente al cliente - revertidos por BD de
  inmediato cada vez. **El chequeo MODES5 de esta pantalla no se
  dispara ni siquiera sin ninguna autorizacion** - mismo patron de
  "chequeo no implementado/no alcanzable" que PERLIB en otras
  pantallas de este sprint (CP041/etc.). La explicacion de Desarrollo
  ("DACD tiene las funciones, por eso no bloquea") resulto incompleta
  - quitando las funciones, SIGUE sin bloquear. Pendiente de reportar
  esto a Desarrollo como nuevo hallazgo (no se resuelve solo con
  roles). JEFEOPCO/SUPCVTAS pendientes de restaurar (ya no hace falta
  mantenerlos retirados, el resultado ya esta confirmado).
- **CP045 CONFIRMADO 18/11/2026**: JEFEGRCL retirado de DACD via el
  aplicativo de roles del usuario (confirmado por BD: la fila
  `funcion`/DACD/JEFEGRCL desaparecio completa, el resto de funciones
  de DACD -SUPEFACT/JEFEOPCO/JEFETARI/JEFECLIE/JEFEMCM- intactas).
  Cliente real **227536** (sucursal 3100, sector 30, zona 100,
  correlativo 5550, estado_cliente="0", clave_tarifa="0042") ->
  Actualizar a sector 33/zona 100 -> **"Usuario no tiene acceso para
  cambiar cliente a sector de clientes libres"** (mensaje real, calza
  casi literal con el esperado del EF). Confirmado `--video`, sin
  mutacion.
- **CP072 CONFIRMADO 18/11/2026 (en este modulo por error la primera
  vez - CP072 es en realidad RF-04/Cambio de Sucursal, NO RF-03; ver
  `cambio_sucursal_clientes.py` para el detalle completo y el error de
  clasificacion que se corrigio en el momento)**.

**CP053 CONFIRMADO / CP051 BLOQUEADO ESTRUCTURALMENTE / CP055
BLOQUEADO POR DATO - 18/11/2026**:
- **CP053 CONFIRMADO**: cliente real **1438165** (sucursal 3100,
  sector 1, estado_cliente="0") -> Actualizar a sector 11/zona 100 ->
  **"Aún no se ha corrido borrado de facturación para el sector
  anterior del cliente. Sector 1"** (reproducido 2 veces con clientes
  distintos - 1438197 y 1438165, ambos sector 1 - y confirmado que NO
  es una condicion de un cliente puntual). Confirmado con `--video`,
  sin mutacion.
- **CP051 BLOQUEADO ESTRUCTURALMENTE (no por credenciales - DACD YA
  tiene JEFESUCU, la precondicion POSITIVA ya se cumple sola)**: el
  MISMO mensaje de "borrado de facturación pendiente" aparecio con 3
  clientes reales distintos con estado_cliente="0" (1438197/sector1,
  1438165/sector1, **867995/sector2** - confirma que no es exclusivo
  del sector 1) - SIEMPRE antes de llegar al chequeo de rango de dias
  que JEFESUCU exceptua. Un 4to cliente con estado_cliente="2"
  (1712997) tuvo exito limpio ("Operación realizada.") pero bypasea
  AMBOS chequeos a la vez (rango de dias Y borrado pendiente), no
  permite aislar el efecto especifico de JEFESUCU - revertido por BD
  de inmediato (`UPDATE cliente SET sector=2, zona=100,
  correlativo_ruta=318 WHERE numero_cliente=1712997`). No se encontro
  ningun cliente real con estado_cliente="0" Y sin el borrado
  pendiente en este ambiente - el chequeo de "borrado pendiente"
  parece aplicarse a TODOS los clientes estado="0" por igual (misma
  familia de hallazgos que "solo sector 11 tiene calendario" de
  RF-04).
- **CP050/052 - inicialmente con DOBLE BLOQUEO, ACTUALIZADO el mismo
  dia tras retirar JEFESUCU de verdad**: ver seccion siguiente.
- **CP055 BLOQUEADO POR DATO, confirmado EXHAUSTIVAMENTE**: se busco
  por BD, en TODA la tabla `cliente` (no solo sucursal 3100 o sector
  1), cualquier combinacion sector/zona real con 0 fila en `zontar` -
  **0 resultados en toda la base**. Ninguna zona real alguna vez
  asignada a un cliente carece de tarifa configurada. El unico
  candidato posible (zona 9999) da "Ruta no corresponde a la sucursal
  del cliente." (ruta invalida de raiz, enmascara el mensaje
  especifico que pide el caso) - mismo patron que CP081/RF-04.

============================================================================
CP050 CONFIRMADO / CP052 BLOQUEADO POR DATO - 18/11/2026 (JEFESUCU
retirado de verdad via el aplicativo de roles del usuario, no solo
intentado)
============================================================================
- **JEFESUCU retirado de DACD**: a diferencia de los intentos de BD
  bloqueados por permisos (CP016/`rol`), el usuario gestiono el retiro
  de la funcion JEFESUCU via el aplicativo de roles que administra
  (distinto de la BD directa) - confirmado por BD en `funcion`: la
  fila `DACD/JEFESUCU` desaparecio COMPLETA (no solo se desactivo por
  fecha). El resto de las funciones de DACD (JEFEGRCL, JEFEOPCO,
  JEFETARI, JEFECLIE, JEFEMCM) quedaron intactas - sin colateral.
- **CP050 CONFIRMADO**: cliente real **1438165** (sucursal 3100,
  sector 1, estado_cliente="0" - el MISMO cliente que confirmo CP053)
  -> Actualizar a sector 11/zona 100 -> esta vez, SIN JEFESUCU, salio
  el mensaje CORRECTO (y distinto del "borrado pendiente" que lo
  enmascaraba antes con JEFESUCU presente): **"No puede cambiar a
  este sector porque el periodo de facturación del suministro
  excedería el rango máximo permitido para facturar (33 Días)"**
  (mismo mensaje real ya confirmado en CP076/RF-04). Esto demuestra
  que el "borrado de facturación pendiente" y el chequeo de rango de
  dias son DOS validaciones INDEPENDIENTES - con JEFESUCU presente, se
  evalua primero el borrado (y lo bloquea ahi); sin JEFESUCU, el
  camino de codigo es distinto y llega directo al chequeo de rango
  (que ya no esta exceptuado). Confirmado con `--video`, sin mutacion
  (rechazo limpio).
- **CP052 - BLOQUEADO ESTRUCTURALMENTE, MISMA CAUSA RAIZ QUE CP051
  (confirmado con un 2do UPDATE sintetico el mismo dia)**: no existe
  en toda la BD ningun cliente real Maximetro+estado_cliente='0'+
  sector<11 (misma limitacion exacta que CP077/RF-04), asi que se
  probo con un **doble UPDATE sintetico temporal** (cliente real
  **1438212**: `tipo_lectura` 'O'->'M' + `hifco.fecha_lectura` movida
  a 2026-11-15 -dentro del rango valido-, ambos aprobados por el
  usuario y revertidos de inmediato despues). Con la fecha FUERA de
  rango dio el rechazo de rango de dias (enmascarando el chequeo de
  tipo de medicion que pide este caso); con la fecha DENTRO del rango
  (necesario para llegar a ese chequeo) dio el MISMO "Aún no se ha
  corrido borrado de facturación para el sector anterior del cliente.
  Sector 1" que bloquea CP051 - **esto confirma que el "borrado
  pendiente" es la causa raiz UNIVERSAL de cualquier intento de
  cambio EXITOSO en RF-03 para un cliente estado_cliente='0'**,
  independiente de JEFESUCU, de Maximetro, o de cualquier condicion
  especifica de un caso puntual. No es un problema de credenciales ni
  de dato especifico de CP052 - es el mismo bloqueo estructural de
  CP051/CP053.
- **Nota sobre JEFESUCU**: el pedido de restauracion via el aplicativo
  externo de roles quedo pendiente por un error de Cloudflare en ese
  sistema (fuera de nuestro control) - JEFESUCU seguia retirado de
  DACD durante esta investigacion de CP052 (confirmado por BD), lo
  cual en los hechos no cambio la conclusion (el bloqueo real es el
  borrado pendiente, no JEFESUCU).

============================================================================
CP051 CONFIRMADO DE VERDAD / CP048 CONFIRMADO / CP052 Y CP055 CON RUTA
CLARA (via INSERT) - 18/11/2026, tarde (2da ronda de respuesta de
Desarrollo, Documentos/Respuestas-Ronda-Cierre-SP10.xlsx)
============================================================================
HALLAZGO VIEJO (18/11, mañana) sobre "borrado de facturación
  pendiente", QUEDO OBSOLETO (incompleto) - la busqueda propia nunca
  encontro la tabla real porque buscaba nombres con "borrado"/
  "proceso"+"sector"; Desarrollo dio la respuesta exacta.

- **MECANISMO REAL de "borrado de facturación pendiente" (Desarrollo)**:
  el cliente TIENE fila en la tabla `lectu` - es un chequeo via SELECT
  directo, NO un proceso batch como se habia asumido. JEFESUCU (ya
  vigente en DACD) salta TANTO el rango de dias COMO el calendario.
- **CP051 CONFIRMADO DE VERDAD**: Desarrollo dio 5 clientes reales SIN
  fila en `lectu` (estado="0", tipo="0", sector 10, sucursal 1000):
  2268038, 2269590, 2268327, 2270586, 2262341. Probado con **2268038**
  -> Actualizar a sector 11/zona 9/correlativo 0001 (libre,
  tarifa-compatible con 0021) -> **"Operación realizada."** limpio -
  exactamente lo que pide el caso (cambio fuera de rango, exceptuado
  por JEFESUCU). Revertido por BD (sector=10/zona=1/correlativo=7786)
  y verificado. Confirmado `--video`+Word. Sacado de
  `casos_declinados.json`.
- **CP048 CONFIRMADO**: Desarrollo precisa que el sector destino debe
  ser NO facturable en sucursal '0000' Y vigente (20/24/42/51/52) - y
  dio el script "INSERT 1" para habilitar MODS41 (que no tenia NINGUNA
  fila en Pruebas) sobre un rol de prueba. **Ejecutado por pedido
  explicito del usuario 18/11/2026**: `INSERT INTO tabla (...)
  VALUES ('MODS41', '1', '0000', 7, 'SUPEFACT', ...)` - se reuso
  `SUPEFACT` (el MISMO rol funcional que ya satisface MODS20/24 para
  DACD) en vez de crear un rol de prueba nuevo, asi DACD queda
  autorizado automaticamente sin tocar nada mas (fila nueva, id=107457,
  reversible con `DELETE FROM tabla WHERE id=107457`). Probado con
  cliente real **2269590** (otro de los 5 sin fila en `lectu`) ->
  Actualizar a sector 20/zona 1/correlativo 0001 (libre,
  tarifa-compatible con 0021) -> **"Operación realizada."** - exacto
  a lo que pide el caso. Confirmado `--video`+Word, cliente revertido.
  Sacado de `casos_declinados.json`.
- **CP052 CONFIRMADO DE VERDAD 18/11/2026 (INSERT 3 ejecutado +
  JEFESUCU retirado otra vez)**: ADEMAS de usar un cliente sin fila en
  `lectu`, un cambio de tipo de medicion (Normal->Maximetro) hacia un
  sector de codigo mayor exige calendario en `agenda1` para ESE sector
  destino - hoy SOLO existia para el 11 (Normal). Desarrollo escribio
  el script "INSERT 3" (calendario futuro del sector 30 -Maximetro-,
  fecha_lectura = ultima lectura real del cliente de prueba + 20 dias,
  bajo el minimo de 28) - **EJECUTADO**. Precondicion NEGATIVA de
  CP052 (JEFESUCU AUSENTE) tambien satisfecha via el aplicativo de
  roles (a diferencia de CP051, que lo necesita PRESENTE - **riesgo de
  regresion**: con JEFESUCU retirado de nuevo, una corrida futura de
  CP051 fallaria hasta que se restaure). Cliente real **232014**
  (sucursal 3300, sector 20 -Normal-, zona 299, correlativo 120,
  tarifa 0026, SIN fila en `lectu`, estado_cliente="0") -> Actualizar a
  sector 30/zona 225/correlativo 0002 -> **"El periodo de facturación
  del suministro NO superará el rango mínimo permitido para facturar
  (28 Días). El cambio de ruta SE EFECTUARA. Para la facturación del
  suministro debe de coordinar con el área de facturación"** - mensaje
  real completo (sin recortar, verificado via `inner_text()` crudo del
  dialogo antes de usar el helper de 1 sola linea) - el cambio SI se
  aplico (correlativo mutado a 0002, revertido y verificado). Confirmado
  `--video`+Word. Sacado de `casos_declinados.json`.
- **CP077 (RF-04) - el INSERT 3 NO alcanza, problema distinto al de
  CP052**: esta pantalla exige que el cliente sea de la MISMA sucursal
  de la sesion (3100) - y NINGUN cliente real de sucursal 3100 tiene
  una tarifa compatible con el sector 30 (ni con ningun otro sector
  genuinamente Maximetro: 28/30/31/33), confirmado por BD DESPUES de
  sembrar el calendario. El INSERT 3 resuelve la mitad del problema
  (calendario) pero no la falta de un cliente candidato en la
  sucursal correcta - sigue bloqueado por dato.
- **CP055 (y CP081/RF-04) - causa raiz real distinta de lo que se
  habia buscado, pero el INSERT 2 de Desarrollo NO alcanzo**:
  Desarrollo aclara que la zona se valida contra `susec`
  (sucursal+sector+zona), NO contra `cliente` - por eso la busqueda
  exhaustiva propia (0 huecos en las 999 zonas de `zontar`) nunca iba
  a encontrar nada, estaba mirando la tabla equivocada. Desarrollo
  escribio el script "INSERT 2" (zona de prueba 9901 en `susec` sin
  fila en `zontar`) - **EJECUTADO 18/11/2026** (fila nueva en `susec`,
  3100/24/9901/7/N) pero **NO llega al mensaje esperado**: zona=9901
  excede el rango real de `zontar` (MAX=999) y dispara el mismo
  generico "Ruta no corresponde a la sucursal del cliente." que ya
  daba zona=9999 antes del insert - hay una validacion de rango
  (<=999) anterior al chequeo de zontar que el insert no evita.
  Probado con cliente real **1095475** (sucursal 3100, sector 24 -ya
  ahi, evita el problema de CP080 de sectores "no autorizados"-, SIN
  fila en `lectu`, `tipo_cliente` mutado temporalmente "0"->"1" para
  pasar `fac_sumin_valido` -que exige tipo_cliente=1 para sector24/
  tarifa0012, combinacion inexistente en TODA la BD real-, revertido).
  Pendiente de reportar a Desarrollo (pedir zona de prueba DENTRO de
  1-999).

**CP055/CP081/CP077 RECLASIFICADOS A "HALLAZGO (DEFECTO)" 18/11/2026
por decision explicita del usuario** (criterio nuevo: si al ejecutar
EXACTAMENTE lo que indico Desarrollo no se obtiene la evidencia
correcta, se registra como hallazgo en vez de quedar "declinado"
silenciosamente): movidos de `casos_declinados.json` a
`casos_fallidos_confirmados.json`, con cuerpo que ejecuta el intento
real (INSERT ya aplicado) y assert-falla mostrando el mensaje real
obtenido en vez del esperado - mismo patron que CP121. Los 4 quedaron
con video (CP055/081 recorridos con `--video` el mismo dia a pedido
del usuario, tras un primer intento sin video). **CP081 tenia un
error de documentacion que se corrigio**: un borrador anterior de su
motivo decia que daba el mismo mensaje generico que CP055 ("Ruta no
corresponde a la sucursal del cliente.") - el mensaje REAL, confirmado
2 veces en corridas independientes con video, es **"No tiene
autorización para cambiar a esta ruta al cliente."** (DISTINTO al de
CP055, pese a compartir el mismo INSERT 2) - vale la pena preguntarle
a Desarrollo si camsuc tiene un chequeo de autorizacion de ruta
independiente del de `zontar`. CP077 corrido con --video completo
(mensaje real: "Nuevo sector no puede ser asociado a la clave
tarifa").

**CP047 CONFIRMADO 18/11/2026 (corrige la nota vieja de abajo, QUEDO
OBSOLETA)**: a diferencia del resto del grupo, CP047 NO necesitaba
ningun rol adicional (DACD ya cumple MODS20/24 via SUPEFACT, y
MODS40/41 no tienen filas para nadie en Pruebas - la precondicion
completa ya se cumplia sola). El bloqueo real era de DATO: el primer
intento (sector 21, desactivado desde 1999) quedo enmascarado por
"Nuevo sector no puede ser asociado a la clave tarifa" (incompatible
con la clave_tarifa=0021 del cliente). Se cruzo por BD que sectores
desactivados en sucursal 3100 (`tabla`/SECTOR, fecha_desactivac NOT
NULL) tambien admiten esa clave tarifa (`fac_sumin_valido`) - unica
interseccion: **sector 31** (desactivado desde 2017-08-01). Cliente
real **1438164** (sucursal 3100, sector 1, clave_tarifa=0021) ->
Actualizar a sector 31/zona 1 (zona real historica de ese sector, no
cualquier zona - zona 100 copiada del cliente dio "Ruta no es
válida." igual, pero por motivo de zona invalida, no de sector)/
correlativo libre -> **"Ruta no es válida."** (mensaje real,
reproducible 2 veces con zonas distintas - distinto del parafraseo
del EF "el sector no es facturable", mismo patron de divergencia
EF/mensaje real ya visto en el resto del proyecto). Sin mutacion
(releido, ruta sin cambios).

HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CP047 arriba: se
  pensaba que CP047/048/050-053/055 necesitaban todos el mismo rol
  GLOBAL de DACD + una ruta libre identica al patron de CP043 - CP047
  en particular no necesitaba ningun rol, solo el sector/zona
  correctos.
============================================================================
"""

import re


def abrir_asignacion_rutas(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Asignación De Rutas A Clientes"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_rutas(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_rutas_si_aparece(app, frame)


def actualizar_ruta(app, frame, sector="", zona="", correlativo="", nombre_captura=None, paso_excel=None):
    """Llena los 3 campos de Ruta Nueva (cualquiera puede quedar vacio,
    para probar validaciones de campo obligatorio) y clickea
    'Actualizar'. Devuelve el mensaje de la 'Ventana de Validacion'
    resultante (via cerrar_ventana_validacion_rutas_si_aparece)."""
    frame.locator("#sectorNuevo").fill(sector)
    frame.locator("#zonaNueva").fill(zona)
    frame.locator("#correlativoNuevo").fill(correlativo)
    frame.get_by_role("button", name=re.compile(r"^\s*Actualizar\s*$")).click()
    return cerrar_ventana_validacion_rutas_si_aparece(app, frame, intentos=25, nombre_captura=nombre_captura, paso_excel=paso_excel)


def cerrar_ventana_validacion_rutas_si_aparece(app, frame, intentos=6, nombre_captura=None, paso_excel=None):
    """Si aparece la 'Ventana de Validacion', la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el dialogo puede
    tardar en renderizar (confirmado en vivo: un solo chequeo tras un
    wait fijo no siempre alcanza). Si no aparece tras los reintentos,
    devuelve None."""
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
    if nombre_captura:
        # 19/11/2026: capturar con el dialogo ABIERTO, antes de cerrarlo
        # (si no, el Word muestra el formulario sin el mensaje de rechazo).
        capturar_paso(app, nombre_captura, paso_excel=paso_excel)
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje
