# Índice de conocimiento (generado — no editar a mano)

_Actualizado: 2026-11-20T21:28:46.233309_

## Conocimiento general

  _(sin entradas todavia)_

## Conocimiento por módulo


### administrador-solicitudes-manser

- **CONO-0029** [VERIFICADO] — Existen DOS aplicaciones llamadas 'Administrador de Solicitudes de Trabajo' en Web LDS. (1) Angular (Comercial > Adminis... _(fuente: Exploracion en vivo 20/11/2026 (MS024999/_exploracion explore_08 a explore_13))_
- **CONO-0030** [PROVISIONAL] — Datos de prueba MS024999 al 20/11/2026: ordenes MANSER 4125217, 4127194 y 4128459 YA tienen una fila PENDIENTE en MM_CAR... _(fuente: Consulta SQL de solo lectura 20/11/2026 (acl_orden, mm_carga_finaliza, agenda1, sp_simula_ord))_

### atencion-integral-informacion-general

- **CONO-0007** [VERIFICADO] — Cliente de Pruebas reutilizable para la pantalla Informacion General: numero 15 = TOWER AND TOWER S.A. (RUC 20380618797)... _(fuente: Exploracion en vivo 31/10/2026 + corrida real CP001/CP002)_
- **CONO-0008** [VERIFICADO] — La pantalla "Atencion Integral" (Comercial > Atencion Integral Al Cliente > Consulta De Clientes > Atencion Integral) ti... _(fuente: Exploracion en vivo 31/10/2026)_
- **CONO-0009** [VERIFICADO] — La ruta de menu real para Informacion General NO es la que sugiere el texto corto del EF ("Atencion Integral" a secas) -... _(fuente: Exploracion en vivo 31/10/2026 (_exploracion/explore_03 a explore_17))_

### consulta-producto-local

- **CONO-0001** [VERIFICADO] — En la pantalla de consulta de producto (pagina de juguete _exploracion/pagina_local_ejemplo.html), page.fill('#codigo', ... _(fuente: Etapa 4 - validar_intervencion_local.py (casos CPL01/CPL02, ambos APROBADO))_
- **CONO-0002** [INVALIDADO] — [ENTRADA DE PRUEBA - solo para validar el mecanismo de invalidacion de la Etapa 5, no es conocimiento real del proyecto]... _(fuente: validar_memoria_local.py (fixture de prueba))_

### framework-general

- **CONO-0010** [VERIFICADO] — Pantallas LEGACY (jQuery/DataTables, sin Angular) nunca llegan a 'networkidle' - usar wait_for_load_state('load') + un w... _(fuente: Memoria de sesion - gotchas acumulados de automatizacion Web LDS)_
- **CONO-0011** [VERIFICADO] — Las tablas legacy estilo DataTables mantienen TODAS las filas en el DOM sin importar la paginacion visual - 'tbody tr' c... _(fuente: Memoria de sesion - gotchas acumulados de automatizacion Web LDS)_
- **CONO-0012** [VERIFICADO] — Overlays/modales de ng-zorro (nz-modal-container, cdk-overlay-*): puede haber mas de un overlay coexistiendo (incluyendo... _(fuente: Memoria de sesion - gotchas acumulados de automatizacion Web LDS)_
- **CONO-0013** [VERIFICADO] — Selects/nz-select de un formulario pueden nacer con disabled='' hasta que termina de cargar su catalogo via un servicio ... _(fuente: Memoria de sesion - gotchas acumulados de automatizacion Web LDS)_
- **CONO-0014** [VERIFICADO] — Mensajes de exito/error pueden aparecer como toast EFIMERO (no un modal persistente) - hay que sondear activamente (bucl... _(fuente: Memoria de sesion - gotchas acumulados de automatizacion Web LDS)_
- **CONO-0015** [VERIFICADO] — Al automatizar flujos de Ingresar/Eliminar (altas y bajas), el caso debe confirmar la alta/baja REAL de esa misma corrid... _(fuente: Memoria de sesion - convencion establecida tras varios falsos OK)_
- **CONO-0016** [PROVISIONAL] — Validar el status code HTTP real del backend (via app.on('response', ...)) solo en casos de error/validacion o cuando el... _(fuente: Memoria de sesion - feedback de usuario sobre cuando vale la pena)_
- **CONO-0017** [VERIFICADO] — El selector de sucursal de una pantalla se activa cuando el centro_servicio del area asociada al ROL del usuario tiene 2... _(fuente: Memoria de sesion - investigacion en vivo multi-sucursal (varios proyectos))_
- **CONO-0018** [VERIFICADO] — La VM bloquea pip/npm install por un proxy MITM (error SELF_SIGNED_CERT_IN_CHAIN) - para consultas a la BD Informix de W... _(fuente: Memoria de sesion - acceso a BD Informix)_
- **CONO-0021** [PROVISIONAL] — La cuenta SCASTI_DW (clave rotativa, ver generate_scripts.py de cada proyecto para la vigente) es reutilizable entre pro... _(fuente: Memoria de sesion - cuentas de prueba reutilizables)_
- **CONO-0026** [VERIFICADO] — Tecnica para diagnosticar con precision un error 'blocked by CORS policy' en Playwright: NO asumir que el defecto es sol... _(fuente: Diagnostico en vivo 13/11/2026 (PR000349-SP9, _exploracion/explore_81 a explore_83))_
- **CONO-0027** [VERIFICADO] — No alcanza con chequear boton.is_enabled() para confirmar que una pantalla 'restringe' una accion - algunas pantallas de... _(fuente: Correccion en vivo 13/11/2026 (PR000349-SP9 CP006, validado primero a mano por el usuario))_
- **CONO-0028** [VERIFICADO] — CONFIRMADO 13/11/2026 por el usuario contra el maestro de seguridad: el bloqueo de CP039/CP040 (RF-06, PR000349-SP9) NO ... _(fuente: Confirmacion del usuario 13/11/2026 (PR000349-SP9, tras revisar el maestro de seguridad))_

### mac-atencion-integral

- **CONO-0020** [VERIFICADO] — El modulo MAC (Atencion Integral MAC) tuvo un 'Acceso Denegado' real por permiso faltante - quedo corregido del lado de ... _(fuente: Memoria de sesion - PR000335-SP5 cierre RF-04)_

### modificacion-gestioncliente

- **CONO-0022** [VERIFICADO] — Rutas de menu reales (cuenta DCABA_DW, 13/11/2026) de las 7 pantallas de PR000349-SP10 (Gestion de Cliente / Modificacio... _(fuente: Exploracion en vivo 13/11/2026 (_exploracion/explore_03_rutas.py y explore_04_abrir_cada_app.py))_
- **CONO-0023** [INVALIDADO] — RF-01 (Antiguedad de Saldo, rol MODANTI) y RF-05 (Asignacion de Clientes Reincorporados, rol LUZRETIC) de PR000349-SP10 ... _(fuente: Exploracion en vivo 13/11/2026 (_exploracion/explore_01_menu.py y explore_02_scasti.py))_
- **CONO-0024** [PROVISIONAL] — Campos/selectores reales (ids del DOM) de las 7 pantallas de PR000349-SP10 ya mapeados y documentados como modulos reusa... _(fuente: Exploracion en vivo 13/11/2026 (_exploracion/explore_05 a explore_12, ver PR000349-SP10/_exploracion/))_
- **CONO-0025** [VERIFICADO] — RESUELTO 13/11/2026: tras una correccion de configuracion de roles pedida al usuario, RF-01 (Modificacion De Antiguedad ... _(fuente: Exploracion en vivo 13/11/2026 (_exploracion/explore_14 a explore_16))_

### synergia-reclamos

- **CONO-0019** [PROVISIONAL] — Tablas reales de Synergia Reclamos (schema BD): csc_reclamo, csc_rclmo_est_act, csc_rclmo_req_adm, csc_acuerdo, cs_opera... _(fuente: Memoria de sesion - investigacion BD Synergia Reclamos)_

## Datos de prueba

- **CONO-0007** [VERIFICADO] — Cliente de Pruebas reutilizable para la pantalla Informacion General: numero 15 = TOWER AND TOWER S.A. (RUC 20380618797)... _(fuente: Exploracion en vivo 31/10/2026 + corrida real CP001/CP002)_
- **CONO-0019** [PROVISIONAL] — Tablas reales de Synergia Reclamos (schema BD): csc_reclamo, csc_rclmo_est_act, csc_rclmo_req_adm, csc_acuerdo, cs_opera... _(fuente: Memoria de sesion - investigacion BD Synergia Reclamos)_
- **CONO-0021** [PROVISIONAL] — La cuenta SCASTI_DW (clave rotativa, ver generate_scripts.py de cada proyecto para la vigente) es reutilizable entre pro... _(fuente: Memoria de sesion - cuentas de prueba reutilizables)_

## Intervenciones

  _(sin entradas todavia)_

## Dudas pendientes

- **CONO-0023** [INVALIDADO] — RF-01 (Antiguedad de Saldo, rol MODANTI) y RF-05 (Asignacion de Clientes Reincorporados, rol LUZRETIC) de PR000349-SP10 ... _(fuente: Exploracion en vivo 13/11/2026 (_exploracion/explore_01_menu.py y explore_02_scasti.py))_
