"""
Modulo: Cambio de Sucursal de Clientes (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Cambio De Sucursal De Clientes
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.Camsuc)

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente)
- boton "Leer"
- Solo lectura tras Leer: #direccion, #tarifa, #sucursalActual,
  #sectorActual, #zonaActual, #correlativoActual
- Un <select> de Sucursal Nueva SIN id propio en el dump (apareció como
  input disabled sin id entre #correlativoActual y #sectorNuevo - hace
  falta re-explorar con foco en ese combo especifico antes de escribir
  el cuerpo real del caso)
- #sectorNuevo, #zonaNuevo, #correlativoNuevo (nacen DISABLED hasta Leer
  exitoso)
- boton "Cerrar"
- boton "Actualizar" (nace DISABLED)

A diferencia de RF-03 (Asignacion de Rutas), esta pantalla NO tiene
"Descargar PDF" - el ET aclara que la opcion de emision del formulario
original (CAMSUC.FRM) nunca tuvo implementacion real (mostraba
"Impresion terminada" sin generar nada), por eso no se migra.

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A. -
sucursal "La República", DISTINTA de la del usuario DCABA_DW)
============================================================================
- Leer vacio: Ventana de Validacion "Debe ingresar nro. cliente." (OJO:
  texto distinto al de RF-01/02/03, en minuscula "nro.").
- Cliente inexistente (probado con "1"): Ventana de Validacion
  "Cliente no existe."
- Cliente 15 confirma RN "SoloConsulta": al ser de otra sucursal
  ("La República", distinta de la sesion), la Ventana de Validacion
  muestra "Cliente no pertenece a esta Sucursal, no podrá efectuar
  modificaciones." y el boton "Actualizar" queda DESHABILITADO (modo
  solo consulta real, confirmado con `is_enabled()` False) - esto
  resuelve CP062 completo.
- "Manual" funciona con click NORMAL (sin force): descarga
  "manual_usuario_cambio_sucursal.pdf".
- Campos de cliente 15: #tarifa=BT4, #sucursalActual="La República",
  #sectorActual=30, #zonaActual=340, #correlativoActual=0421.

============================================================================
CONFIRMADO EN VIVO 14/11/2026
============================================================================
- **CP067** (cliente 525, facturacion en curso): "Cliente se encuentra
  en proceso de facturación, sírvase efectuar la modificación al
  termino del proceso." - este chequeo tiene PRIORIDAD sobre el de
  "otra sucursal" de abajo (525 da este mensaje, no el de sucursal).
- Selector real del combo "Sucursal Nueva" identificado: `#sucursalNueva`
  (ng-zorro `nz-select` con `nzshowsearch`). El boton "Actualizar" nace
  DISABLED (a diferencia de RF-03) y solo se habilita cuando este combo
  tiene una seleccion valida.

============================================================================
**HALLAZGO VIEJO (14/11/2026), QUEDO OBSOLETO el 16/11/2026 - ver
seccion siguiente.** Se habia documentado que el Leer de esta pantalla
rechaza con "Cliente no pertenece a esta Sucursal..." a CUALQUIER
cliente real que no este en la sucursal de la sesion, y que DCABA_DW
nunca resolvia a una sucursal real (solo 0000/0022/9100 sinteticas).
Eso sigue siendo cierto EN SI MISMO (es el comportamiento real de la
pantalla, confirma CP062), pero la premisa de que "DCABA_DW nunca
resuelve a sucursal real" era una conclusion vieja que una consulta
BD fresca demostro FALSA - ver abajo. Leccion: no aceptar un "bloqueo
estructural permanente" de la memoria sin re-verificarlo con una
consulta nueva primero.
============================================================================
RUPTURA DEL BLOQUEO - CONFIRMADO EN VIVO 16/11/2026
============================================================================
El area de DCABA_DW (23510) SI resuelve a una sucursal real via el
join `rol.area -> sucar.area -> sucur.sucursal`:
```sql
SELECT r.area, sc.sucursal, su.descripcion
  FROM rol r
  LEFT JOIN sucar sc ON sc.area = r.area
  LEFT JOIN sucur su ON su.sucursal = sc.sucursal
 WHERE r.rol = 'DACD'
```
-> **area=23510, sucursal=3100, descripcion="Chacarilla"** (sucursal
REAL, no sintetica). Clientes reales confirmados en sucursal 3100:
**400198, 1280938, 807980, 574822, 1438211**. Probado con **400198**
(tarifa=BT5, sectorActual=01, zonaActual=100, correlativoActual=3310):
Leer carga limpio, SIN el rechazo de "otra sucursal", y el combo
`#sucursalNueva` SI se habilita.

Nuevos helpers reusables: `actualizar_sucursal(app, frame, sucursal=,
sector=, zona=, correlativo=)` (selecciona el combo nz-select
`#sucursalNueva` por texto EXACTO, llena Sector/Zona/Correlativo
Nuevo, clickea Actualizar, resuelve 1 o 2 dialogos en cadena) y
`_ultimo_mensaje_sucursal()`. El boton "Actualizar" SI esta habilitado
tras un Leer exitoso (la validacion ocurre al clickear, no antes -
corrige lo documentado antes).

Combo real `#sucursalNueva` (10 sucursales reales + 2 entradas
sinteticas de pruebas viejas): Cañete, Chacarilla, Chorrillos, Chosica,
La República, Miraflores, Pedro Miotta, San Bartolo, San Juan, Santa
Anita.

**CP060/070/073/084/075 CONFIRMADOS** (cliente 400198):
- CP060: Leer limpio, datos Actuales correctos.
- CP070: sucursal nueva = misma que la actual -> "Seleccione sucursal
  distinta a la Actual."
- CP073: Actualizar sin elegir sucursal -> "Seleccione sucursal."
- CP084: mismo rechazo de CP070 + releer confirma CERO cambios
  parciales (Sucursal/Sector/Zona/Correlativo Actual intactos).
- CP075: destino sector=2/zona=300 ("La República") -> "NO se ha
  ingresado calendario de facturación del siguiente periodo de
  facturación para nuevo sector" - este sector NO tiene calendario de
  facturacion del siguiente periodo configurado.

**CP069/CP071 CONFIRMADOS 17/11/2026** (reemplaza la conclusion vieja
de abajo, QUEDO OBSOLETA). Desarrollo dio la query real del backend
(`DOCamsuc.ObtenerCalendarioFacturacion`):
```sql
SELECT FIRST 1 c.estado_cliente, a.fecha_lectura, h.fecha_lectura, a.fecha_proceso
  FROM agenda1 a, cliente c, hifco h
 WHERE c.numero_cliente = <cliente> AND a.sector = <sector nuevo>
   AND a.fecha_proceso > TODAY AND a.sucursal = '0000'
   AND h.numero_cliente = c.numero_cliente AND h.corr_facturacion = c.corr_facturacion
```
Solo se evalua cuando el sector nuevo es MAYOR que el sector actual.
El mensaje de "sin calendario" sale si no hay fila: o `agenda1` no
tiene ese sector con fecha futura en sucursal='0000', o el cliente no
tiene fila en `hifco` para su `corr_facturacion` actual (asi se
explica por que 400198 -sin fila en hifco- seguia fallando pese a
elegir un sector con calendario). **En Pruebas (17/11/2026) SOLO el
sector 11 tiene `fecha_proceso` futura** (17/12/2026) - sucursal real
de ese sector/zona 721 es **Santa Anita** (sucursal 5100, confirmado
via `sucur.descripcion`). Clientes reales con sector<11 Y fila en
`hifco`: **574822** (usado en CP069: cambio exitoso a Santa Anita/
sector 11/zona 721/correlativo 0001 -> "Operación realizada."; el
cliente dejo de pertenecer a la sesion tras el cambio -release en modo
solo-consulta- asi que la restauracion se hizo con un **UPDATE directo
por BD** en vez de por la UI, aprobado explicitamente por el usuario)
y **1438211** (usado en CP071: mismo sector/zona pero correlativo 4,
YA OCUPADO por otro cliente real -> "Ruta esta asignada a otro
cliente.", sin mutacion).

HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver arriba: se probo
  sector 2/zona 300 con cliente 400198 (sin fila en hifco) y un
  INSERT sintetico en `fac_rt_proceso`/`fac_rt_proceso_det` que
  resulto ser la tabla EQUIVOCADA - la real es `agenda1`+`hifco`.

**CP076/CP083 CONFIRMADOS 17/11/2026 - mecanismo del rango de dias
RESUELTO** (reemplaza la nota vieja de "AUN PENDIENTES"). El rango
real es `insta.per_min_factu`/`per_max_factu` (28-33 dias, mismo tipo
de medicion) contra `agenda1.fecha_lectura - hifco.fecha_lectura`,
PERO el backend solo lo aplica si `cliente.estado_cliente='0'`
(mayoria real, 1.4M filas) - con `estado_cliente='2'` (574822,
1438211 entre otros, 107K filas) el chequeo NO se evalua, lo que
explica por que CP069/CP071 (con esos 2 clientes) nunca lo dispararon
pese a brechas de 23/11 anos:
- **CP076**: cliente real **1438197** (`estado_cliente='0'`,
  `hifco.fecha_lectura`=2026-07-02, `corr_facturacion`=271, SIN
  mutacion) -> cambio a Santa Anita/sector 11/zona 721 -> "No puede
  cambiar a este sector porque el periodo de facturación del
  suministro excedería el rango máximo permitido para facturar (33
  Días)" (brecha real de 167 dias contra el calendario de sector 11,
  2026-12-16).
- **CP083**: cliente real **1219724** (`estado_cliente='2'`,
  saldo_actual=3029.96, sucursal 3100/sector 1/zona 105/correlativo
  3395) -> cambio a Santa Anita/sector 11/zona 721/correlativo 0003 ->
  "Operación realizada." (bypasa el chequeo por su `estado_cliente`) ->
  BD confirma `saldo_actual`=3029.96 intacto (traslado de saldo
  verificado). Mismo patron irreversible-por-UI de CP069 - revertido
  por UPDATE directo de BD, 2 veces (exploracion + corrida final).
- **CP078 CONFIRMADO** con UPDATE sintetico temporal sobre
  `hifco.fecha_lectura`: cliente real **1438229** (`estado_cliente='0'`,
  `tipo_lectura='O'`, sucursal 3100/sector 1/zona 100/correlativo 3554)
  -> fecha movida de 2026-07-02 a 2026-11-15 (31 dias, dentro de
  28-33) -> "Operación realizada." SIN advertencias. Revertidas ambas
  mutaciones (ubicacion + fecha) por BD, correlativo original 3554
  recuperado del historico real `modif` (codigo_modif=2,
  `011003554`->`117210014`, formato sector(2)+zona(3)+correlativo(4)).
HALLAZGO VIEJO (16/11/2026) sobre CP077, QUEDO OBSOLETO - ver CP077
  CONFIRMADO mas abajo: se creia que faltaba un cliente real con
  `tipo_lectura='M'` AND `estado_cliente='0'` AND `sector<11` a la vez;
  la causa real resulto ser otra (incompatibilidad de TARIFA, no de
  estado_cliente).

**CP077 CONFIRMADO COMO BLOQUEADO ESTRUCTURALMENTE 18/11/2026 (sin
necesidad de mutar nada)**: pide un cliente con suministro Normal
cambiando a un sector destino "tipo Maximetro". Los sectores
genuinamente Maximetro en Pruebas (33, 34, 28 - 100% de sus clientes
reales son `tipo_lectura='M'`) solo aceptan, segun `fac_sumin_valido`,
las tarifas 0033/0034/0038/0042/0054 - y se confirmo por BD que **en
TODA la plataforma**, el 100% de los clientes con esas tarifas son
TAMBIEN `tipo_lectura='M'`. Ningun cliente Normal puede tener una
tarifa compatible con un sector genuinamente Maximetro - el chequeo de
tarifa rechaza ANTES de llegar al chequeo de tipo de medicion que pide
este caso, para cualquier cliente real de este ambiente. Un intento
adicional con cliente real **98** (Normal, sector 10) moviendose al
sector 11 (el unico con calendario real, pero NO genuinamente
Maximetro: 85971 'O' vs solo 4 'M') con `hifco.fecha_lectura` movido
temporalmente (UPDATE sintetico, aprobado y revertido) a 11 dias del
calendario (por debajo del minimo de 28) dio **bloqueo DURO** ("el
periodo de facturación del suministro no superaría el rango mínimo
permitido para facturar (28 Días)"), no la advertencia que pide el
caso - confirma que sector 11 tampoco es un destino valido para este
escenario. Movido a `casos_declinados.json`.

**CP079 (documento de venta) - 3 intentos reales SIN CONFIRMAR, LUEGO
RECLASIFICADO A "NO ES DEFECTO" 17/11/2026 (corrige un ERROR PROPIO,
ver abajo)**: `tabla` (nomtabla='SECTOR') tiene un campo `valor_alf`
(string empaquetado de 14 posiciones S/N por sucursal+sector) - el
indicador real, confirmado por Desarrollo en **posicion 6** (no las
posiciones 14/1 que se probaron a ciegas antes de tener la respuesta).
Sectores reales con 'N' (identico en toda sucursal): 20, 24, 42, 51,
52. Cliente real 1443297 (sucursal 3100, sector 20, ya "N") -> intento
de cambio -> "Operación realizada." sin rechazo.

**ERROR PROPIO IDENTIFICADO Y CORREGIDO**: se habia concluido "DACD
NO figura en `tabla` nomtabla IN ('MODS20','MODS24')" tratando esto
como la precondicion de rol ya cumplida para ver el RECHAZO - este
razonamiento esta MAL. El mecanismo real (confirmado por Desarrollo
para CP045/CP054, y explicitamente para CP079 - "exige la funcion
MODS20 o MODS24, ver la respuesta de catalogos MODS") compara la
descripcion del catalogo ("SUPEFACT") contra los roles FUNCIONALES
del usuario (tabla `funcion`, BD XNEAR/dbtecnica) - NO contra si el
nombre de usuario aparece literal en `tabla`. **DACD SI tiene la
funcion SUPEFACT** (confirmado por BD:
`SELECT rol, rol_a, fecha_desde, fecha_hasta FROM funcion WHERE
rol='DACD' AND TRIM(rol_a)='SUPEFACT'` -> vigente desde 2025-12-03
hasta 2050), por lo que DACD SI esta autorizado - el "Operación
realizada." observado es el comportamiento CORRECTO, no un defecto.
**Se habia registrado por error en `casos_fallidos_confirmados.json`
como "defecto real confirmado"** (con un assert escrito para fallar a
proposito) - revertido: registro eliminado de ese archivo, movido a
`casos_declinados.json` (mismo patron que CP045/CP054 - sustentado por
Desarrollo, necesitaria un usuario sin la funcion SUPEFACT como ACR,
ACR2, BAOC, BRLB o CAVI3 para ver el rechazo, credenciales que el QA
no tiene), evidencia vieja borrada (`CP079/` + el CSV que lo marcaba
FALLO). **Leccion para la proxima vez**: antes de concluir "el rol de
la sesion no figura en el catalogo" para CUALQUIER mecanismo de
autorizacion de este tipo (MODS2x, MODES5, etc.), verificar
`funcion.rol_a` del usuario de sesion directamente por BD - NUNCA
asumir a partir de si el NOMBRE DE USUARIO aparece como valor literal
en `tabla` (ese es el mecanismo de RF-07/08/09, no el de RF-03/04).

**CP079 CONFIRMADO DE VERDAD 18/11/2026 (prueba NEGATIVA real, cierra
el ciclo completo)**: SUPEFACT retirado de DACD via el aplicativo de
roles del usuario (confirmado por BD, sin fila - resto de funciones
intactas). Mismo cliente real **1443297** (sucursal 3100, sector 20,
ya "N" en documento de venta) -> intento de cambio -> esta vez SI dio
**"Usuario no tiene autorización para cambiar cliente desde sector
20"** (mensaje real, calza con lo que predijo Desarrollo). Confirmado
`--video`, sin mutacion (releido, Sucursal/Correlativo Actual
intactos). Esto CIERRA el ciclo: la reclasificacion del 17/11 (DACD
CON SUPEFACT = autorizado = comportamiento correcto) y esta
confirmacion del 18/11 (DACD SIN SUPEFACT = no autorizado = rechazo
correcto) son consistentes entre si y con la explicacion de
Desarrollo - el mecanismo esta 100% validado en ambos sentidos.
Eliminado de `casos_declinados.json`.

**CP066 CONFIRMADO 17/11/2026 (hallazgo colateral de investigar
CP079)**: el intento 3 de arriba revelo un cliente real (**2098234**,
sucursal 3100, sector 33 "Clientes Libres") que SI dispara "Cliente
Libre. Sólo puede ser modificado por el Area de Grandes Clientes" -
contradice la conclusion vieja ("ningun cliente Libre real en
sucursal 3100"). Precondicion de PERLIB para DACD ya estaba vencida
(`fecha_desactivac` en el pasado) - sin mutar nada, solo Leer.
CP082 ya esta cerrado por otra razon (interseccion de datos, ver
abajo).

HALLAZGO VIEJO (17/11/2026) sobre CP082, QUEDO OBSOLETO - ver CP082
  CONFIRMADO mas abajo: se habia concluido "bloqueado por interseccion
  de datos (0 clientes con estado_cliente=5 AND sucursal=3100)" y se
  dejo ahi, sin buscar una alternativa reversible.

HALLAZGO VIEJO (18/11/2026, tarde) sobre CP082, QUEDO OBSOLETO (ERROR
  PROPIO) - ver CP082 RETRACTADO mas abajo: se habia marcado CP082
  como "CONFIRMADO" con un A/B (cliente 98, sector 11/zona 100/
  correlativo 0001, estado_cliente "0" vs "5") que parecia mostrar un
  rechazo real ligado al estado - result FALSO POSITIVO, ver abajo.

**CP082 RETRACTADO 18/11/2026 (respuesta nueva de Desarrollo
contradijo la confirmacion de arriba - correctamente)**: Desarrollo
dijo "mismo chequeo MODES5 que CP054 (BOCamsuc.cs:338), se espera el
mismo resultado [no bloquea]; no se probó en la aplicación". Se
repitio el A/B con un cliente totalmente NUEVO (**1430923**, sucursal
3100, sector 5, zona 105, correlativo 4130, tarifa 0021) y un destino
DISTINTO (sector 1/zona 100/correlativo 0020, sector MENOR para evitar
el chequeo de calendario) - el MISMO mensaje generico ("Ruta no
corresponde a la nueva sucursal del cliente.") aparecio con
`estado_cliente="0"` Y con `"5"` - **prueba que ese mensaje NO depende
del estado del cliente**, el A/B original (cliente 98) tenia algun
otro problema no identificado con esa ruta especifica que coincidio
por casualidad con el cambio de estado. Desarrollo tenia razon: CP082
comparte el MISMO problema de credenciales que CP054 (MODES5 tiene 5
funciones, DACD conserva JEFECLIE/SUPEFACT de baja pero no filtradas),
no es un chequeo faltante ni un defecto. **LECCION**: un A/B con UNA
sola ruta/cliente no alcanza para aislar una variable - repetir con un
segundo cliente/destino independiente antes de dar una confirmacion
por buena, sobre todo si el mensaje obtenido es generico (no menciona
el concepto especifico que pide el caso, como "autorizacion").

**GOTCHA de testing confirmado en el camino (aplica a CUALQUIER caso
de esta pantalla)**: intentar un cambio de ruta dentro del MISMO
sector de origen (solo correlativo distinto, sin cambiar de sector)
SIEMPRE da el mensaje generico "Ruta no corresponde a la nueva
sucursal", independiente del estado del cliente - esta pantalla exige
un cambio de SECTOR real para completar la operacion, no solo de
correlativo. Pero el mismo mensaje generico TAMBIEN puede aparecer por
otras razones no identificadas (ver CP082 arriba) incluso con un
cambio de sector genuino - probarlo SIEMPRE con al menos 2 clientes/
destinos independientes antes de atribuirle un significado especifico
a este mensaje en particular.

HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CP072 CONFIRMADO mas
  abajo: se creia que sector 33 (Clientes Libres) solo admitia
  tarifas "TD1/MT1" (nombres de tarifa, no la clave real que valida
  el sistema) - Desarrollo aclaro despues que la clave real es
  0033/0034/0038/0042/0054 (via `fac_sumin_valido`), con clientes
  reales compatibles en sucursal 3100 (227536, 1903059, 1677475,
  685858, 404406).

**CP072 CONFIRMADO 18/11/2026 (RF-04 - CU-09, NO RF-03; se habia
confundido con CP045/RF-03 por compartir el mismo mecanismo MODS33/
JEFEGRCL, y un 1er intento uso por error las funciones de RF-03
-abrir_asignacion_rutas/actualizar_ruta- en vez de las de esta
pantalla; ese intento erroneo se descarto, evidencia borrada)**:
JEFEGRCL retirado de DACD via el aplicativo de roles del usuario
(confirmado por BD, resto de funciones de DACD intactas). Cliente
real **685858** (sucursal 3100, sector 30, zona 108, correlativo
1045, estado_cliente="0", clave_tarifa="0042") -> Actualizar a
Santa Anita (sucursal real que admite sector 33)/sector 33/zona 700
(zona real de ese sector ahi) -> **"Rol no tiene acceso para
modificar a sector 33"** (mensaje real, distinto del de CP045/RF-03
que usa otra redaccion para el mismo concepto - cada pantalla tiene
su propio texto). Confirmado `--video`, sin mutacion (Sucursal/
Correlativo Actual intactos tras el rechazo).
============================================================================
PENDIENTE
============================================================================
- CP069/071/076/078/083/066: CONFIRMADOS (ver seccion de arriba y
  CP066 mas abajo, reclasificado 17/11/2026), no cuentan como
  pendientes. CP077/080/081/082: siguen bloqueados por dato (ver
  arriba) - no cuentan como pendientes reales, ya investigados a
  fondo. **CP080 ademas probado con una mutacion GLOBAL temporal**
  (desactivar `tabla` id=4693, sector 11/sucursal 3100,
  `fecha_desactivac` en el pasado) - no tuvo efecto, revertido de
  inmediato.
- **CP079 CONFIRMADO DE VERDAD 18/11/2026** (ver detalle completo
  arriba, prueba negativa real con SUPEFACT retirado) - no cuenta
  como pendiente, eliminado de `casos_declinados.json`.
HALLAZGO VIEJO (18/11/2026, mañana) sobre CP080, QUEDO OBSOLETO - ver
  CP080 CONFIRMADO DE VERDAD mas abajo: se habia concluido "100%
  estructural, sin forma de aislar el mensaje sin mutar `agenda1`" -
  en realidad SI se pudo aislar, sembrando una fila NUEVA (no
  modificando ninguna existente) en esa misma tabla, tal como
  sugirio Desarrollo.

**CP080 CONFIRMADO DE VERDAD 18/11/2026 (reemplaza el hallazgo
"100% estructural" de la mañana)**: se identifico que el sector **34**
NO tiene fila en `tabla`/SECTOR para la sucursal 3100 (si para
0000/1000/0022) - candidato real a "sector no autorizado para la
sucursal". Se sembro a mano por BD (fuera del script, aprobado por el
usuario) una fila NUEVA y TEMPORAL en `agenda1` (sucursal='0000',
sector=34, fecha_proceso futura 2026-12-17, copiando el patron real de
las filas historicas de ese mismo sector) para satisfacer el chequeo
de calendario - exactamente la sugerencia textual de Desarrollo ("es
dato nuevo, no modifica configuracion compartida"). Con esa fila
presente, cliente real **13834** (sucursal 3100, sector 5, zona 193,
correlativo 21, clave_tarifa=0082, `estado_cliente='2'`) -> Actualizar
a sector 34/zona 100/correlativo 0001 -> **"No tiene autorización para
cambiar a esta ruta al cliente."** (mensaje real, rechazo genuino, NO
"Operación realizada." como en los 2 intentos previos). Confirmado
`--video` + Word, sin mutacion real del cliente (correlativo intacto:
21). La fila de `agenda1` se borro apenas termino la corrida - **OJO:
sin esa fila, una corrida futura de este caso vuelve a enmascarar con
el mensaje generico de "calendario no ingresado para nuevo sector"**;
si se necesita reproducir el mensaje especifico otra vez, hay que
repetir el INSERT/DELETE manual por BD (NUNCA automatizarlo dentro del
.py: `agenda1` es tabla compartida, no un dato propio del cliente).
Eliminado de `casos_declinados.json`.
- CP065: SUSTENTADO (ver seccion siguiente) - no cuenta como pendiente
  real. CP064 CONFIRMADO, ver abajo.
============================================================================
CP064 CONFIRMADO 17/11/2026 (corrige la nota vieja de abajo, QUEDO
OBSOLETA) / CP065 CERRADO (declinado)
============================================================================
- **CP064 CONFIRMADO**: Desarrollo aclaro la causa real del intento
  fallido de 16/11 - la condicion real es sucursal **vacia/en
  blanco**, NO `'0000'` (esa SI es una sucursal valida real, la
  "central" - por eso el UPDATE viejo a '0000' nunca disparaba el
  mensaje especifico, caia en el generico de "otra sucursal").
  `cliente.sucursal` es NOT NULL en Pruebas (ninguna fila en blanco de
  forma natural), asi que hace falta un UPDATE sintetico a blanco
  (`sucursal=''`, Informix la pad-ea a 4 espacios) - probado con
  cliente real **807980** (sucursal 3100, sin uso en otro caso de este
  sprint), aprobado por el usuario, revertido a `'3100'` de inmediato
  despues -> **"Cliente momentáneamente no tiene sucursal asignada.
  Intente posteriormente."** (confirma tambien el mensaje exacto para
  CP040 de RF-03, mismo texto).

HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver arriba: se probo
  UPDATE a sucursal='0000' (cliente 1280938) pensando que ese era el
  valor "sin sucursal", dio el rechazo generico de "otra sucursal" en
  vez del especifico - la causa real era que '0000' es una sucursal
  VALIDA, no el valor correcto a usar.
- **CP065 SUSTENTADO POR DESARROLLO 18/11/2026 (no es defecto, no
  hace falta mutar DACD)**: la matriz exige un usuario de sesion cuya
  sucursal configurada sea "0000" - Desarrollo confirmo que la
  sucursal de sesion sale de `rol.area` + `sucar.sucursal` (BD
  `clientes`), y que SI existen usuarios reales con `sucar.sucursal`
  ='0000' SIN tocar DACD: areas 1100, 20010, 20030, 20900, 20910
  (192 areas en total, empresa 7). Usuarios vigentes con acceso a
  SRV.CAMSUC en el area 20900 (sucursal 0000): **EBGV y WCG2** - con
  ellos "Leer no queda en 'solo consulta'" (confirma el escenario
  POSITIVO exacto que pide CP065). Credenciales que el QA no tiene
  (mismo patron que JCCB/SDC de CP016, ACR/ACR2/etc. de CP045/054) -
  movido a `casos_declinados.json`, no se mutara el area de DACD (la
  vieja preocupacion de "tabla GLOBAL, riesgo de romper otro
  proyecto" sigue vigente como motivo para NO tocar DACD, pero ya no
  es necesaria porque Desarrollo dio una alternativa sin tocarlo).
HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CP066 CONFIRMADO
  mas arriba: se creia que de los 5 clientes reales conocidos en
  sucursal 3100 (400198, 1280938, 807980, 574822, 1438211) NINGUNO era
  sector 33, por lo que no habia forma de aislar el mensaje. La
  investigacion de CP079 (17/11/2026) encontro un 6to cliente real en
  sucursal 3100 (2098234, sector 33) que SI confirma el caso.
- **CP074 CONFIRMADO**: cliente 400198 (tarifa BT5) -> destino sector
  33 (Clientes Libres, solo admite TD1/MT1) -> "Nuevo sector no puede
  ser asociado a la clave tarifa", sin cambios tras releer.
**CP072 CONFIRMADO**: ver seccion dedicada mas arriba (reemplaza esta
  nota vieja, que se basaba en la tarifa equivocada "TD1/MT1" -
  Desarrollo aclaro que la clave real es 0033/0034/0038/0042/0054, con
  clientes compatibles reales en sucursal 3100 que no estan en sector
  33, lo que si permitio aislar el rechazo).
============================================================================
"""

import re


def abrir_cambio_sucursal(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Cambio De Sucursal De Clientes"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_sucursal(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_sucursal_si_aparece(app, frame)


def actualizar_sucursal(app, frame, sucursal=None, sector="", zona="", correlativo="", nombre_captura=None, paso_excel=None):
    """Selecciona la Sucursal Nueva (combo nz-select, click + texto
    exacto) y llena Sector/Zona/Correlativo Nuevo, luego clickea
    'Actualizar'. Puede aparecer UN SOLO dialogo (validacion de campos
    antes de confirmar) o DOS en cadena (Confirmacion -> Ventana de
    Validacion) - mismo patron que el resto de los modulos de este
    sprint. Devuelve el mensaje final."""
    if sucursal:
        frame.locator("#sucursalNueva").click()
        app.wait_for_timeout(500)
        frame.get_by_text(sucursal, exact=True).click()
        app.wait_for_timeout(300)
    if sector:
        frame.locator("#sectorNuevo").fill(sector)
    if zona:
        frame.locator("#zonaNuevo").fill(zona)
    if correlativo:
        frame.locator("#correlativoNuevo").fill(correlativo)
    frame.get_by_role("button", name=re.compile(r"^\s*Actualizar\s*$")).click()
    aceptar = frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$"))
    texto1 = None
    for _ in range(25):
        if aceptar.count() and aceptar.last.is_visible():
            texto1 = frame.locator("body").inner_text()
            break
        app.wait_for_timeout(400)
    if texto1 is None:
        return None
    if "¿Está seguro" in texto1:
        aceptar.last.click(force=True)
        texto2 = None
        for _ in range(30):
            app.wait_for_timeout(400)
            actual = frame.locator("body").inner_text()
            if actual != texto1 and "Ventana de Validaci" in actual:
                texto2 = actual
                break
        if texto2 is None:
            return None
        if nombre_captura:
            capturar_paso(app, nombre_captura, paso_excel=paso_excel)
        aceptar.last.click(force=True)
        app.wait_for_timeout(600)
        return _ultimo_mensaje_sucursal(texto2)
    if nombre_captura:
        # 19/11/2026: capturar con el dialogo ABIERTO, antes de cerrarlo.
        capturar_paso(app, nombre_captura, paso_excel=paso_excel)
    aceptar.last.click(force=True)
    app.wait_for_timeout(600)
    return _ultimo_mensaje_sucursal(texto1)


def _ultimo_mensaje_sucursal(texto):
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    idx = next((i for i, l in enumerate(lineas) if l.startswith("Ventana de Validaci")), None)
    return lineas[idx + 2] if idx is not None and idx + 2 < len(lineas) else None


def cerrar_ventana_validacion_sucursal_si_aparece(app, frame, intentos=6):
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
    frame.get_by_role("button", name=re.compile(r"^\s*Aceptar\s*$")).last.click(force=True)
    app.wait_for_timeout(600)
    return mensaje
