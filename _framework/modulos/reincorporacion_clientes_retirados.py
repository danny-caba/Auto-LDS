"""
Modulo: Reincorporacion de Clientes Retirados (Web LDS)
Componente Angular: app-root (shell generico, ver nota en PENDIENTE)
Ruta de menu confirmada en vivo: Comercial > Reincorporacion De
  Clientes Retirados (OJO: el EF la llama "Asignacion de Clientes
  Reincorporados" pero el nombre real del menu es "Reincorporacion De
  Clientes Retirados")
Sistema/frente de negocio: Modificacion de datos de Cliente
  (PR000349-SP10, servicio backend Modificacion.CliRein)

Acceso inicialmente bloqueado para DCABA_DW y SCASTI_DW (falta el rol
LUZRETIC, ver CONO-0023) - CONFIRMADO RESUELTO 13/11/2026 tras una
correccion de configuracion de roles pedida al usuario (ver CONO-0025).

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales (ids confirmados via dump del DOM) - es la unica de las 9
pantallas del sprint con DOS clientes en pantalla a la vez (el
reincorporado que se consulta y el retirado que se asocia/desasocia):
- #numeroCliente (N.° de Cliente - el cliente REINCORPORADO/actual)
- boton "Leer"
- #nombre, #direccion (del cliente reincorporado, solo lectura)
- #numeroClienteRetirado (nace DISABLED - dato del Cliente Retirado a
  asociar)
- #nombreRetirado, #direccionRetirado (EDITABLES desde el inicio, no se
  desactivan - revisar si son realmente de entrada o deberian ser solo
  lectura tras buscar el retirado)
- #saldoActual (EDITABLE desde el inicio - raro para un dato que
  debería ser de solo lectura, re-explorar)
- boton "Cerrar"
- boton "Desasociar" (nace DISABLED)
- boton "Modificar" (nace DISABLED)

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'.

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, TOWER AND TOWER S.A.)
============================================================================
- Leer vacio: Ventana de Validacion "Ingrese Número del Cliente."
- Cliente inexistente (probado con "1"): Ventana de Validacion
  "Cliente no existe.", campos #nombre/#direccion quedan vacios.
- Cliente 15 confirma CP087 (no candidato): Ventana de Validacion
  "Cliente no es candidato a reincorporación." - cliente 15 NO sirve
  para los casos que necesitan un candidato real (CP085, CP088, CP091,
  CP093-098), necesitan otro N.de Cliente.
- "Manual" funciona con click NORMAL (sin force): descarga
  "manual_usuario_clientes_reincorporados.pdf".

============================================================================
CONFIRMADO EN VIVO 14/11/2026 (par real de BD, tabla `clire`:
numero_cliente=209 con cliente_traspaso=1399472 ya asociado desde
2002-03-08)
============================================================================
- El INSUMO de abajo (hipotesis del manual) se confirmo CORRECTO en
  vivo: Leer el cliente activo (1399472) trae automaticamente los
  datos del Retirado YA asociado (#numeroClienteRetirado="209",
  #nombreRetirado="EL PALOMINO JOSE") sin ninguna accion extra -
  resuelve CP088.
- **"Modificar" NO se habilita con un `fill()` normal de
  #numeroClienteRetirado** - hace falta un evento adicional (`.press
  ("Tab")` tras el fill, o cualquier blur) para que Angular detecte el
  cambio y habilite el boton. Sin esto, "Modificar" queda disabled
  indefinidamente (timeout de 30s al clickearlo).
- Flujo real de "Desasociar" (boton siempre visible si hay un retirado
  asociado): dialogo "Confirmación" / "¿Está seguro de la
  desasociación?" (Cancelar/Aceptar) -> si Aceptar, segundo dialogo
  "Ventana de Validación" / "Operación realizada." - mismo patron de 2
  dialogos en cadena que RF-09. Cancelar NO dispara el segundo dialogo
  y no cambia nada (confirmado: el retirado asociado permanece igual).
- Flujo real de "Modificar" (asociar un retirado via
  #numeroClienteRetirado): mismo patron de 2 dialogos - "¿Está seguro
  de las modificaciones?" -> "Operación realizada." si se confirma; si
  se cancela, el campo #numeroClienteRetirado vuelve a quedar vacio al
  releer (no se aplico nada).
- Ciclo completo confirmado reversible: Desasociar (209 se
  desvincula) -> Asociar de nuevo escribiendo "209" en
  #numeroClienteRetirado + Modificar -> vuelve a quedar 209 asociado,
  identico al estado original real.

============================================================================
PENDIENTE
============================================================================
- CP085 (candidato valido - cliente ACTIVO sin retirado asociado
  todavia pero que SI matchea un candidato real), CP086 (en
  facturacion), CP091 (asociacion inconsistente CLIRE/NUCLI), CP093
  (retirado ya traspasado A OTRO cliente - necesita un TERCER cliente
  activo distinto de 1399472 que intente asociarse al mismo retirado
  209), CP094 (retirado inexistente) - todos necesitan un segundo/
  tercer candidato real de BD, el par 209/1399472 ya esta "consumido"
  como activo-retirado 1:1 para las demas pruebas.

**CP090 CONFIRMADO 18/11/2026 (corrige la conclusion vieja "NO
CONFIRMABLE" de abajo, QUEDO OBSOLETA)**: Desarrollo aclaro que el
CP090 del MCP VIGENTE es "Consultar cliente no activo" (cualquier
estado_cliente distinto de 0/3) - ya coincide con la matriz actual de
este proyecto (`matriz_casos.json`), que YA dice "Consultar cliente no
activo" (no "estado comercial especial en reincorporacion" como se
investigo originalmente). El rechazo real observado ("Cliente no es
candidato a reincorporación.") **ES el resultado esperado** - el
texto difiere del literal viejo de la matriz ("no está activo") pero
el COMPORTAMIENTO (bloquear la operacion) es exactamente el correcto,
mismo patron que otros casos del proyecto donde el EF/MCP usa una
paráfrasis distinta del mensaje real de la UI. Confirmado con
`--video` usando el cliente real **1228469** (estado_cliente=5, CON
`cliente_anterior` autentico en `nucli` - descarta "falta de dato").

HALLAZGO VIEJO (16/11/2026), QUEDO OBSOLETO - ver CONFIRMADO arriba:
se concluyo "NO CONFIRMABLE" porque el chequeo de "candidato" tiene
prioridad sobre el de estado - probado primero con 1240/estado=8 y
3059/estado=5 (sin `cliente_anterior`, ambos dieron "no candidato").
Para descartar que fuera solo "falta de dato" se busco la
INTERSECCION real por BD (`SELECT n.numero_cliente, n.cliente_anterior,
c.estado_cliente FROM nucli n, cliente c WHERE n.cliente_anterior IS
NOT NULL AND n.numero_cliente=c.numero_cliente AND c.estado_cliente IN
(5,8)`) - dio 36 candidatos reales con cliente_anterior autentico Y
estado_cliente=5 a la vez. Se probaron 3 (1228469, 1557217, 1644590) -
los 3 dieron "Cliente no es candidato a reincorporación." - en su
momento se interpreto como "mutuamente excluyente, no confirmable",
sin saber todavia que ESE es el resultado correcto del MCP vigente.
============================================================================
"""

import re


def abrir_reincorporacion_clientes(page, paso_excel=None):
    return abrir_aplicacion(page, ["Comercial", "Reincorporacion De Clientes Retirados"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_reincorporacion(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame)


def cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame, intentos=6):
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


def _confirmar_o_cancelar(app, frame, aceptar, intentos=25):
    boton_texto = r"^\s*Aceptar\s*$" if aceptar else r"^\s*Cancelar\s*$"
    boton = frame.get_by_role("button", name=re.compile(boton_texto))
    for _ in range(intentos):
        if boton.count() and boton.last.is_visible():
            boton.last.click()
            app.wait_for_timeout(800)
            return True
        app.wait_for_timeout(500)
    return False


def desasociar_retirado(app, frame, aceptar=True):
    """Clickea 'Desasociar'. Si aceptar=True, confirma y devuelve el
    mensaje final ('Operación realizada.'). Si aceptar=False, cancela
    la confirmacion y devuelve None (no hay dialogo final en ese
    caso)."""
    frame.get_by_role("button", name=re.compile(r"^\s*Desasociar\s*$")).click()
    if not _confirmar_o_cancelar(app, frame, aceptar):
        return None
    if not aceptar:
        return None
    return cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame, intentos=20)


def asociar_retirado(app, frame, numero_retirado, aceptar=True):
    """Llena #numeroClienteRetirado (con Tab para que Angular detecte el
    cambio y habilite 'Modificar') y clickea 'Modificar'. Si aceptar=True,
    confirma y devuelve el mensaje final. Si aceptar=False, cancela la
    confirmacion y devuelve None."""
    campo = frame.locator("#numeroClienteRetirado")
    campo.fill(numero_retirado)
    campo.press("Tab")
    app.wait_for_timeout(500)
    frame.get_by_role("button", name=re.compile(r"^\s*Modificar\s*$")).click()
    if not _confirmar_o_cancelar(app, frame, aceptar):
        return None
    if not aceptar:
        return None
    return cerrar_ventana_validacion_reincorporacion_si_aparece(app, frame, intentos=20)
