"""
Modulo: Consulta historica de Modificaciones y Refacturaciones (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Consulta De Modificaciones
  Y Refacturaciones
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.Histmodif)

Reutiliza el modal pasivo FOCONSU (ver EF/ET) - esta es la unica
pantalla de este sprint que es de SOLO CONSULTA (no tiene operacion de
escritura propia).

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Pantalla de filtros (es la mas rica en campos de las 7 mapeadas):
- boton "Opciones" y boton "Manual"
- radios "Modificaciones" / "Refacturaciones" (sin id propio, localizar
  por aria-label) - cambia el set de resultados/columnas de la grilla
- #numeroCliente, #tipoOrden, #numeroOrden, #rol, #sector,
  #deudaMeses (filtros)
- #condicionFechaMod (<select>, opciones "Igual"/"Mayor o igual"/"Entre")
- #fechaDesde (siempre editable) y #fechaHasta (nace DISABLED - se
  habilita seguramente solo cuando condicionFechaMod = "Entre", no
  confirmado en vivo todavia)
- #tipoModificacion (<select>, ya trae opciones reales cargadas: "Todos",
  "ANULACION DE PROVISIONA...", "Accion realiz..." truncado en el dump -
  releer completo antes de escribir el cuerpo del caso)
- boton "Leer" (dispara la consulta)
- boton "Sgtes." (nace DISABLED - paginacion "en bloques" que menciona
  el EF para RF-06, se habilita con resultados)
- boton "Cancelar"
- boton "Descargar PDF"

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15 - tiene historico real
de modificaciones, incluyendo las que generaron los propios casos de
RF-01/RF-02 de esta sesion: "Antiguedad De Deuda", "Bloquea Reconexisn
de Cliente")
============================================================================
- "Modificaciones" con SOLO Tipo Orden (sin otro criterio): Ventana de
  Validacion "Adicional al Tipo de Orden, debe ingresar al menos otro
  campo de consulta." y "Total de Registros: 0".
- "Modificaciones" + #numeroCliente=15 + Leer: SIN mensaje de error,
  trae filas reales de la grilla (columnas: Número Cliente, Tipo Orden,
  Número de Orden, Rol, Fecha y Hora de Modificación, Tipo de
  Modificación, Dato Anterior, Dato Nuevo, Deuda en Meses, Sector,
  Sucursal, Tarifa).
- Radio "Refacturaciones" usa OTROS campos (no #numeroCliente):
  #rolRefac, #condicionFechaRef (<select>), #fechaRefac. Con el radio
  en Refacturaciones y sin llenar ningun campo, Leer da Ventana de
  Validacion (ver CP113 - confirmar mensaje exacto al escribir el
  caso).
- "Manual" funciona con click normal: descarga
  "manual_usuario_consulta_historica.pdf".

============================================================================
CONFIRMADO EN VIVO 15/11/2026 (CP106/109/111/112/114/116/117/118/124)
============================================================================
- **GOTCHA CRITICO**: `#rolRefac` y `#fechaRefac` (filtros de
  Refacturaciones) **NO aceptan `fill()`** - el filtro simplemente NO
  se aplica (siempre da 0 resultados pese a que el dato es correcto) -
  hace falta tipeo real (`press_sequentially`), mismo patron ya
  documentado en CP108 para `#numeroCliente`/`#sector` de
  Modificaciones. **Agregar un `app.wait_for_timeout(300)` entre llenar
  el combo `#condicionFechaRef` y tipear `#fechaRefac`** - sin esa
  pausa intermedia el filtro de fecha combinado con rol fallo de forma
  intermitente en la exploracion (dio 0 resultados un par de veces
  pese a usar press_sequentially en ambos campos).
- **GOTCHA del combo `#tipoModificacion`**: tiene **2 opciones con el
  mismo label "Tarifa"** (y tambien 2 "Clave Tarifa") con `value`
  distinto ("16" y "12009") - `select_option(label=...)` toma la
  PRIMERA que encuentra, que puede ser la incorrecta (value="12009" da
  0 resultados siempre). Para Tarifa, usar `select_option(value="16")`
  explicito.
- **CP106 CONFIRMADO**: cliente 4030703 + Tipo Modificacion
  value="16" ("Tarifa") -> exactamente 1 fila, orden 2970000049, Dato
  Anterior="BT5C" Y Dato Nuevo="BT5C" (AMBOS recortados a 4 caracteres,
  mismo valor) mientras la columna "Tarifa" (actual, no historica)
  muestra el valor completo "BT5CA" sin recortar - confirma la regla
  exacta de la matriz.
- **CP109 CONFIRMADO**: cliente 15 tiene **100 registros totales**
  (confirmado contando clicks reales de "Sgtes." hasta deshabilitarse:
  2 clicks exactos, 50+50 registros, el 3er intento ya no trae mas y
  deshabilita el boton).
- **CP111 CONFIRMADO**: cliente real **525** tiene Deuda en Meses=0 en
  TODO su historico (a diferencia de cliente 15 que SIEMPRE tiene 1) -
  confirma que el filtro deudaMeses=0 SI se aplica (no se ignora como
  "vacio").
- **CP112/114/116/117/118 CONFIRMADOS** (Refacturaciones): rol real
  **DACD** tiene exactamente **1 refacturacion** registrada (cliente
  100001/SEGURA RAMOS ALEX JUAN, fecha **23/09/2026**, Tipo CARGO,
  Motivo CONSUMO) - unico dato real de Refacturaciones encontrado en
  toda la BD de Pruebas hasta ahora. CP114 (fecha futura) ->
  "Fecha Refacturación debe ser menor o igual a la de hoy."; CP116 (rol
  inexistente "ZZZZ") -> "El criterio de selección no registra
  refacturaciones."; CP117 (condicion "Igual"=23/09/2026) -> 1 fila, y
  con una fecha distinta (01/01/2026) -> 0 filas/mismo mensaje de
  CP116, confirma el filtro exacto; CP118 (condicion "Mayor o
  igual"=01/01/2026) -> 1 fila (incluye la de 23/09/2026).
- **CP124 CONFIRMADO**: doble-click en la columna Cliente desde
  Refacturaciones (rol DACD) -> "Detalle del Cliente" con Nombre/
  Direccion/Deuda Actual, identico patron a CP119 (Modificaciones) -
  **necesita un wait largo (2.5s+)**, con un wait corto (1.2s, el
  mismo que alcanza para CP119) el dialogo todavia no habia aparecido.
- **CP121 CERRADO 17/11/2026 - NO EJECUTABLE POR UI, confirmado por
  Desarrollo (codigo defensivo inalcanzable)**: Desarrollo reviso el
  codigo fuente real de la grilla y confirmo que el mensaje "Seleccione
  un registro" es IMPOSIBLE de reproducir con mouse: cada fila tiene
  `(click)=seleccionar(i)` y las celdas Cliente/Rol tienen
  `(dblclick)` - un doble-click dispara PRIMERO el evento `click`
  (que burbujea a la fila y la selecciona) ANTES de que el `dblclick`
  se ejecute, asi que para el momento en que el handler de doble-click
  corre, SIEMPRE ya hay una fila seleccionada. No existe otra secuencia
  de UI posible segun el codigo. Coincide exactamente con mis propios
  2 intentos (doble-click en celda de datos y en encabezado, ninguno
  reprodujo el mensaje) - Desarrollo llego a la misma conclusion por
  su lado, de forma independiente. **Recomendacion explicita de
  Desarrollo**: registrar como "no ejecutable por UI (codigo
  defensivo)", no como defecto - el EF describe un mensaje de
  validacion que el codigo SI tiene escrito pero que la UI nunca
  permite alcanzar. No se escribe caso con assert (no hay forma de
  confirmar o refutar algo inalcanzable), queda cerrado como hallazgo
  final.
============================================================================
CONFIRMADO EN VIVO 16/11/2026 (CP104/CP122 via BD - tabla real
`tabla`/nomtabla='MODIF' para el catalogo de Tipo de Modificacion,
tabla `modif` para el historial real, tabla `rol` para usuarios)
============================================================================
- **Catalogo real de "Tipo de Modificacion" identificado**: vive en la
  MISMA tabla `tabla` que MODES5/PERLIB/MODS2x, bajo
  `nomtabla='MODIF'` (`codigo`=id numerico, `descripcion`=texto exacto
  que aparece en el combo, `fecha_desactivac`=vigencia). **Tabla real
  del historial**: `modif` (columnas: numero_cliente, tipo_orden,
  numero_orden, ficha=ROL que hizo el cambio, fecha_modif,
  codigo_modif=FK a tabla.codigo, dato_anterior, dato_nuevo, etc.) - OJO,
  la columna del rol se llama `ficha`, no `rol`.
- **CP103 - BLOQUEADO POR FALTA DE DATO (confirmado, no hay forma de
  armarlo sin BD)**: `SELECT ... FROM tabla WHERE nomtabla='MODIF' AND
  fecha_desactivac IS NOT NULL` no devuelve NINGUNA fila - no existe
  NINGUN tipo de modificacion dado de baja en toda la BD de Pruebas.
- **CP104 - RECLASIFICADO 17/11/2026, YA NO es defecto confirmado**
  (corrige la nota vieja de abajo, QUEDO OBSOLETA). Respuesta oficial
  de Desarrollo: el codigo implementado (DOConsul/BOConsul, igual que
  el legado `consul.frm`) excluye UNICAMENTE el `codigo_modif='56'`
  ("Cliente VIP", alta/baja de Cliente VIP) del listado y del combo -
  los codigos 78/79/602 (Muestra Nombre Vip/Nombre Vip/Tipo Cliente
  Vip) NUNCA estuvieron pensados para excluirse en el codigo real, SI
  aparecen por diseno. Es una discrepancia entre el EF (RN-85, redacta
  "cambios de estado de Cliente VIP" de forma mas amplia) y el
  codigo/legado (que excluye solo el 56) - **pendiente de decision del
  Analista** sobre si ampliar el codigo a 78/79/602 tambien, no un bug
  a corregir por Desarrollo. **CP104 corregido para validar el
  comportamiento REAL implementado**: cliente real **499445**
  (`SELECT numero_cliente FROM modif WHERE codigo_modif=56` - 5
  candidatos: 499445, 2184670, 2046650, 268802, 1084712) tiene una
  modificacion codigo 56 real - se confirma que "Cliente Vip" NO
  aparece en su historico (exclusion correcta). Removido de
  `casos_fallidos_confirmados.json`.

HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver arriba: se penso que
  los codigos 78/79/602 (vigentes, probados con 615130/464519/8582)
  eran un defecto por aparecer en la grilla - en realidad el codigo
  real nunca los excluyo a proposito, solo el 56. No hay defecto que
  reportar a Desarrollo sobre esto.
- **CP122 CONFIRMADO (mitad "Rol")**: rol real **ALJ2** aparece en el
  historico de cliente 4030703 (orden 1294960661, 27/01/2012) pero
  `SELECT rol FROM rol WHERE rol IN (...)` confirma que YA NO existe en
  la tabla `rol` actual (a diferencia de RWR/JOCV/VPBN/MIVG/CCQ/JCCB
  que SI siguen vigentes) - doble-click en esa fila -> "Usuario no
  registrado", confirmado.
============================================================================
PENDIENTE
============================================================================
- CP121: CERRADO (ver arriba) - no ejecutable por UI, confirmado por
  Desarrollo, no cuenta como pendiente real.
- **CP122 (mitad "Cliente ya no registrado") - SIGUE sin confirmarse
  en la UI tras el redespliegue de Desarrollo (17/11/2026)**:
  Desarrollo confirmo que `refac` SI es la tabla real (filtro
  `rol_creador`+`fecha_refacturac`, orden `fecha_refacturac DESC`,
  50 filas/pagina) y explico el "Total de Registros: 0" como causado
  por una version vieja de `histmodif` (1.0.10-qa, previa al fix de
  paginacion lenta commit 8b0ead6 del 26/10) - RWR tiene 25.900
  refacturaciones totales (1996-2024), las de 2002 quedaban en una
  pagina muy lejana con la version vieja. Desarrollo redesplego
  `histmodif` a **1.0.12-qa** el 17/11/2026 y sugirio reintentar con
  Rol="RWR" + Condicion Fecha="Igual" + fecha="12/08/2002" (fecha
  exacta de las 5 filas reales del cliente 999999). **Reintentado en
  vivo tras el redespliegue: SIGUE dando "Total de Registros: 0"**,
  igual que antes. Desarrollo ya anticipo este escenario ("si aun
  muestra 0, abrir incidencia con la hora de la prueba") - PENDIENTE
  reportar de vuelta con hora exacta del reintento, ya que ellos mismos
  no descartaron que la lentitud fuera la UNICA causa.
- **HALLAZGO COLATERAL (posible drift, no bloqueante)**: CP107
  documentaba "cliente real 999999 (existe pero sin modificaciones)"
  - confirmado AHORA (17/11/2026) que 999999 YA NO existe en
  `cliente`. Es un ambiente compartido (ver precedente de
  `cliente 4040900`/numeroContrato en la memoria del proyecto) - si
  CP107 se vuelve a correr y falla, empezar revisando esto antes que
  nada.
- **CP126 CONFIRMADO 16/11/2026**: funciona OK en headless - solo hace
  falta `context.grant_permissions(["clipboard-read",
  "clipboard-write"])` (el `context` ya existe antes del cuerpo del
  caso, no hace falta tocar el header compartido). "Opciones" ->
  "Copiar al Portapapeles" copia la grilla completa (encabezados +
  filas) separada por tabs, verificable con
  `app.evaluate("navigator.clipboard.readText()")`.
============================================================================
"""

import re


def abrir_consulta_modificaciones(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Consulta De Modificaciones Y Refacturaciones"], "#numeroCliente", paso_excel=paso_excel)


def leer_modificaciones(app, frame, numero_cliente):
    frame.locator("#numeroCliente").fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_consulta_si_aparece(app, frame)


def cerrar_ventana_validacion_consulta_si_aparece(app, frame, intentos=6):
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
