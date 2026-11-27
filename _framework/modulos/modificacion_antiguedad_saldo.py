"""
Modulo: Modificacion de Antiguedad de Saldo (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Modificacion De Antiguedad
  De Saldo
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.Antsald)

Acceso inicialmente bloqueado para DCABA_DW y SCASTI_DW (falta el rol
MODANTI, ver CONO-0023 en la memoria central) - CONFIRMADO RESUELTO
13/11/2026 tras una correccion de configuracion de roles pedida al
usuario (ver CONO-0025).

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente)
- boton "Leer"
- #nombre, #direccion (solo lectura tras Leer)
- #antiguedadSaldo (nace DISABLED - se habilita con "Modificar", es el
  unico dato editable de esta pantalla)
- boton "Cerrar"
- boton "Modificar" (nace DISABLED hasta un Leer exitoso; segun el EF
  tiene doble uso: 1er click habilita edicion de #antiguedadSaldo, 2do
  click confirma el cambio)

Es la pantalla con MENOS campos de las 9 del sprint (solo 1 dato
editable).

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A.,
antiguedadSaldo original 1,00 - restaurado tras cada prueba)
============================================================================
- Leer con cliente valido: carga nombre/direccion/antiguedadSaldo,
  bloquea #numeroCliente (disabled) y deshabilita "Leer"; "Modificar" se
  habilita. "Cerrar" (la matriz lo llama "Cancelar" pero el boton real
  se llama "Cerrar") limpia los 3 campos y re-habilita #numeroCliente y
  "Leer" - es el UNICO camino visible para "soltar" el bloqueo (no hay
  un boton "Cancelar" en la pantalla principal, solo dentro del dialogo
  de confirmacion).
- Leer con campo vacio: el boton "Leer" NO esta deshabilitado (al
  contrario de lo que podria asumirse) - el click dispara una "Ventana
  de Validacion" con "Debe ingresar el Número de Cliente."
- Leer con cliente inexistente: HTTP 404 real del backend
  ({"statusCode":404,"mensaje":"Cliente no existe.","detalle":"Cliente
  no existe."}), Ventana de Validacion con "Cliente no existe.",
  nombre/direccion quedan vacios.
- "Modificar" nace DISABLED hasta un Leer exitoso (confirmado en una
  pantalla recien abierta, sin ningun Leer previo).
- Doble uso confirmado de "Modificar" (RN-6/RN-9): 1er click habilita
  #antiguedadSaldo para edicion; 2do click dispara UNA de dos rutas:
  (a) rechazo inmediato via Ventana de Validacion si el valor no pasa
  la validacion basica (vacio, con letras, o un numero con mas de 2
  decimales - mismo mensaje "Debe ingresar una Antigüedad de Saldo
  válida." en los 3 casos) o si el valor es igual al actual
  ("No hubieron modificaciones.") - en NINGUNO de estos casos pasa por
  el dialogo de confirmacion; (b) si el valor es numerico, distinto del
  actual y con <=2 decimales, aparece el dialogo "Confirmación -
  ¿Está seguro de la modificación a realizar?" con botones
  Cancelar/Aceptar. Aceptar dispara el POST real y muestra
  "Operación realizada." (confirmado persistido con una relectura
  fresca). Cancelar cierra el dialogo sin llamar al backend (el campo
  quedo mostrando el valor tipeado, SIN persistir - confirmado con una
  relectura tras Cerrar que seguia en el valor original).
- #antiguedadSaldo tiene maxlength=6 - un valor como "-100.00"/"100.555"
  se trunca a 6 caracteres ANTES de llegar a la validacion de negocio
  (ej. "100.555" -> "100.55", que es valido) - para probar realmente
  "mas de 2 decimales" hay que usar un valor corto que quepa entero,
  ej. "1,555".
- boton "Manual": descarga directa (Playwright expect_download, sin
  popup) de manual_usuario_antiguedad_saldo.pdf desde
  tk0s-web.luzdelsur.com.pe/comercial/gesclie/modificacion/antsald/web/assets/manuales/.

CONFIRMADO EN VIVO 14/11/2026 (clientes reales de BD, Informix schema
clientes, tabla cliente):
- CP004: cliente **525** (`estado_facturacion='S'`) -> "Cliente en
  facturación. No se puede modificar la antigüedad de deuda.",
  Modificar queda disabled.
- CP005: cliente **1240** (`estado_cliente=8`, unico con ese valor en
  toda la BD) -> "Cliente no pertenece a Luz del Sur. No se puede
  modificar la antigüedad de deuda.", Modificar disabled. OJO:
  `estado_cliente=6` (56218 clientes reales) NO dispara este rechazo
  (probado con cliente 1643, Modificar quedo habilitado) - no es
  cualquier estado "raro", especificamente el 8. **estado_cliente=5**
  (el mismo usado como "estado comercial especial" en MODES5/otros RF
  de este sprint, ej. cliente 3059) **TAMBIEN** dispara este mismo
  mensaje en ESTA pantalla - confirmado sin querer al usar 3059 como
  segundo cliente de CP006 (fallo con el mismo mensaje de CP005). Si se
  necesita un "segundo cliente valido cualquiera" para otro caso de
  este sprint, evitar estado_cliente 5/8, preferir 0 (la mayoria) o 3.
- CP007: no existe en esta BD ningun cliente con `estado_facturacion=
  'S'` Y `estado_cliente=8` simultaneamente (ni con estado=3, probado
  con cliente 2370539 - solo disparo el mensaje de facturacion, no el
  de estado invalido). **CONFIRMADO 14/11/2026 con un UPDATE sintetico
  TEMPORAL** (aprobado explicitamente por el usuario antes de
  aplicarlo): `UPDATE cliente SET estado_cliente = 8 WHERE
  numero_cliente = 525;` sobre el cliente 525 (que ya tenia
  `estado_facturacion='S'` real) - con eso aparecen AMBOS mensajes en
  cadena (primero "Cliente en facturación...", despues "Cliente no
  pertenece a Luz del Sur...") y Modificar queda disabled, exactamente
  como describe la matriz. El UPDATE se revirtio enseguida (`estado_
  cliente` vuelve a 0, su valor real). **IMPORTANTE: a diferencia de
  todos los demas casos de este sprint, CP007 NO se puede correr en
  cualquier momento** - antes de ejecutar `CP007.py` (standalone o via
  `run_all.py`) hay que volver a aplicar el UPDATE de arriba sobre 525,
  y revertirlo (`estado_cliente = 0`) apenas termine. Si se necesita
  una corrida automatica recurrente sin este paso manual, pedirle a
  Desarrollo una combinacion real o un cliente de prueba dedicado.

**CP015 CONFIRMADO 14/11/2026**: el numero de orden que asigna el
sistema al modificar lleva como PREFIJO el codigo del area de trabajo
de la sesion (`23510` para DCABA_DW) + un correlativo que incrementa
de a 1 por cada modificacion real (confirmado en vivo: 2 modificaciones
seguidas dieron `23510436987` y `23510436988`). El historico (pantalla
RF-06, `_framework/modulos/consulta_modificaciones_refacturaciones.py`)
muestra Dato Anterior/Dato Nuevo con formato de PUNTO decimal
("1.75"), distinto del campo de edicion que usa COMA ("1,75") -
convertir con `.replace(",", ".")` al comparar. Caso escrito abriendo
2 pantallas en un mismo script (atipico en este proyecto) - ver gotcha
de navegacion abajo.

**GOTCHA de navegacion (afecta a CUALQUIER caso futuro que abra 2+
pantallas distintas en un mismo script)**: `abrir_aplicacion()` siempre
clickea el link "Aplicaciones" sin condicion; si ya se abrio una
pantalla antes en el mismo script, ese link puede estar actuando como
TOGGLE (el 1er click expande el arbol, un 2do click en el MISMO link
lo vuelve a colapsar) - la 2da pantalla falla con "Comercial"/el item
final no visible, de forma intermitente segun en que estado haya
quedado el arbol. **Fix que SI funciono de forma confiable**:
`page.reload()` + `page.wait_for_load_state("networkidle")` entre
pantallas (resetea el menu a su estado inicial) ANTES de volver a
llamar a `abrir_X(page, ...)` normalmente - mas simple y confiable que
detectar a mano si el link ya esta expandido. **Cuidado real vivido
escribiendo este caso**: cada intento fallido de navegacion sucedia
DESPUES de que la modificacion de Antiguedad de Saldo ya se hubiera
confirmado con exito, dejando a cliente 15 mutado (1,00->1,75) sin
restaurar - hubo que verificar y restaurar el valor a mano varias veces
entre reintentos. Si un caso similar vuelve a fallar en la navegacion
DESPUES de una mutacion real, siempre revisar/restaurar el dato antes
de reintentar, no asumir que el fallo de navegacion implica que nada
se grabo.

PENDIENTE:
- **CP016 BLOQUEADO 17/11/2026 (Desarrollo respondio con el mecanismo
  exacto, pero sin forma practica de reproducirlo)**: la regla real NO
  depende de un "area 1000" generico - el area se deduce del rol de
  sesion (`SELECT a.area FROM area a, rol r WHERE r.rol=<rol> AND
  a.empresa=r.empresa AND a.area=r.area AND r.empresa=7`), y se
  rechaza SOLO si el rol no tiene fila en `area` para empresa=7
  (`rol.area` vacia o inexistente). El area 1000 SI existe en `area`
  (para otras empresas: 10, 2, 24, 25, 26...), por eso el intento viejo
  grabo normal - explica por completo el resultado negativo anterior.
  **Mensaje real del codigo**: "No se encontró el área asignada al rol
  <ROL>." (el texto "Sin área de trabajo válida" del EF no existe en
  el servicio real). Desarrollo identifico 2 usuarios reales que YA
  cumplen la condicion sin tocar DACD - **JCCB** (area=23360) y **SDC**
  (area=6520), ambos con MODANTI vigente y SIN fila en `area` para
  empresa=7 (confirmado por BD) - pero el QA no tiene sus credenciales
  de login. **2 intentos de mutar el area de DACD fallaron**: (1) BD
  directa - `UPDATE rol SET area='' WHERE rol='DACD' AND empresa=7` en
  `dbtecnica` da "No UPDATE permission for rol" (el usuario `userqa`
  solo tiene SELECT sobre esa tabla); (2) pantalla de administracion de
  roles del sistema - el campo Area es un desplegable que NO acepta
  escribir un valor arbitrario ni valida los codigos 23360/6520
  directamente (confirmado por el usuario en vivo). **Queda bloqueado
  por credenciales/permisos, no por falta de entender el mecanismo** -
  destrabable solo si se consiguen las credenciales de JCCB o SDC, o
  permiso de escritura sobre `dbtecnica.rol`. Password de DCABA_DW
  cambio a `Melquisedec_02` el 14/11/2026 (portal forzo el cambio
  durante esta sesion) - actualizar `generate_scripts.py` (funcion
  `add()`) de CUALQUIER proyecto que siga usando la contraseña vieja.
- CP015 (correlativo de orden por area de trabajo + historico): esta
  pantalla NO tiene un panel de historico visible en el DOM (solo
  Nombre/Direccion/Antiguedad de Saldo) - no se puede confirmar solo
  con UI, necesita verificacion en BD.
============================================================================
"""

import re


def abrir_antiguedad_saldo(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Modificacion De Antiguedad De Saldo"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_antiguedad_saldo(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_cerrar = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_cerrar.count() and boton_cerrar.first.is_visible():
            boton_cerrar.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_si_aparece(app, frame)


def cerrar_ventana_validacion_si_aparece(app, frame, intentos=6):
    """Si aparece la 'Ventana de Validacion' (rechazo inmediato, sin pasar
    por el dialogo de confirmacion Si/No; o el aviso final tras confirmar
    con Aceptar, ej. 'Operación realizada.'), la cierra con Aceptar y
    devuelve el mensaje. Hace polling corto porque el aviso final puede
    tardar en aparecer bajo slowmo/video (confirmado en vivo: 1.2s no
    siempre alcanza). Si no aparece tras los reintentos, devuelve None."""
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


def iniciar_modificacion_antiguedad_saldo(app, frame, nuevo_valor):
    """Ejecuta el flujo de 'Modificar' con un nuevo valor (RN-6/RN-9): si
    #antiguedadSaldo ya esta habilitado (quedo asi tras un rechazo previo
    que no lo deshabilita), reusa ese estado en vez de volver a clickear
    Modificar (evita un click extra que el boton interpretaria como el
    2do click = confirmar). Devuelve 'confirmacion' si aparecio el
    dialogo Cancelar/Aceptar (valor numerico valido y distinto del
    actual), o el mensaje de rechazo inmediato (Ventana de Validacion)
    en cualquier otro caso."""
    boton_modificar = frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$"))
    campo = frame.locator("#antiguedadSaldo")
    if campo.is_disabled():
        boton_modificar.click(force=True)
        app.wait_for_timeout(800)
    campo.fill(nuevo_valor)
    app.wait_for_timeout(300)
    boton_modificar.click(force=True)
    app.wait_for_timeout(1200)
    texto = frame.locator("body").inner_text()
    if "está seguro" in texto.lower():
        return "confirmacion"
    return cerrar_ventana_validacion_si_aparece(app, frame)


def confirmar_modificacion_antiguedad_saldo(app, frame, aceptar=True):
    """Responde el dialogo 'Confirmación - ¿Está seguro de la modificación
    a realizar?' con Aceptar (aceptar=True, dispara el POST real) o
    Cancelar (aceptar=False, no llama al backend). Devuelve el mensaje
    final de la Ventana de Validacion si aparece despues (ej. 'Operación
    realizada.')."""
    patron = r"^\s*Aceptar\s*$" if aceptar else r"^\s*Cancelar\s*$"
    frame.get_by_role("button", name=re.compile(patron)).last.click(force=True)
    app.wait_for_timeout(1200)
    return cerrar_ventana_validacion_si_aparece(app, frame)


def cerrar_antiguedad_saldo(app, frame):
    """Click en 'Cerrar' - resetea el formulario completo (limpia los 3
    campos y re-habilita #numeroCliente y 'Leer')."""
    frame.get_by_role("button", name=re.compile(r"^\s*Cerrar\s*$")).click(force=True)
    app.wait_for_timeout(1000)
