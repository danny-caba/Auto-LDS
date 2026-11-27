"""
Modulo: Bloqueo de Reposicion / "Bloqueo De Reconexion" (Web LDS)
Componente Angular: app-root (shell generico de la plataforma - el
  componente interno real de la pantalla todavia no se identifico, ver
  PENDIENTE abajo)
Ruta de menu confirmada en vivo: Tecnico > Bloqueo De Reconexion (OJO:
  bajo "Tecnico", NO bajo "Comercial" como el resto de pantallas de
  PR000349-SP10 - y el nombre real del menu es "Bloqueo De Reconexion",
  no "Bloqueo de Reposicion" como lo llama el EF; el propio EF aclara
  que "bloqueo de reconexion" es el termino literal del sistema)
Sistema/frente de negocio: Modificacion de datos de Cliente (PR000349-SP10,
  servicio backend Modificacion.Bloqrcnx)

Este archivo es el INSUMO reutilizable para generar casos de prueba de
este modulo en CUALQUIER proyecto/sprint que vuelva a tocarlo - no
depende de ningun proyecto puntual.

============================================================================
FICHA TECNICA (confirmado en vivo, PR000349-SP10, 13/11/2026)
============================================================================

Campos reales del formulario (ids confirmados via dump del DOM):
- #numeroCliente (N.° de Cliente) + #dvNumeroCliente (digito verificador,
  campo separado, NO se digita segun el EF)
- boton "Leer" (sin aria especial, texto exacto "Leer")
- Solo lectura tras Leer: #saldo, #antiguedad, #nombre, #direccion,
  #tipoCliente, #tarifa, #categoria, #sucursal, #rutaLectura,
  #dvRutaLectura, #comuna, #accionCorte, #fechaCorte
- #comentario (textarea, PLACEHOLDER "Obligatorio unicamente al activar
  el bloqueo" - nace DISABLED, se habilita recien al activar el bloqueo)
- boton "Bloquear" (nace DISABLED hasta un Leer exitoso; el EF dice que
  cambia de texto a "Desbloquear" segun el estado vigente del cliente -
  no confirmado en vivo todavia, ver PENDIENTE)
- boton "Cerrar"

selector_pantalla recomendado para abrir_aplicacion(): '#numeroCliente'
(el componente raiz es app-root generico de la plataforma, no sirve
para confirmar que ESTA pantalla en particular cargo).

============================================================================
CONFIRMADO EN VIVO 13/11/2026 (cliente real 15, "No bloqueado" antes y
despues de las pruebas - restaurado)
============================================================================
- Leer sin N.de Cliente: boton "Leer" NO esta deshabilitado (igual que
  RF-01) - el click dispara "Ventana de Validacion" con "Ingrese Número
  del Cliente."
- Cliente inexistente (probado con "1"): Ventana de Validacion con
  "Cliente no existe."
- El boton de accion SI cambia de texto segun el estado vigente:
  "Bloquear" (cliente sin bloqueo) <-> "Desbloquear" (cliente con
  bloqueo vigente) - confirmado RN-26.
- #comentario nace DISABLED tras Leer y tiene `maxlength=50` (truncado
  SILENCIOSO en el navegador - mismo gotcha que RF-01: un valor de 51+
  caracteres nunca llega completo a ninguna validacion de negocio,
  hace falta setear el value via JS para probar ese escenario de
  verdad).
- Click en "Bloquear"/"Desbloquear" con #comentario vacio (incluso
  estando disabled) dispara DE INMEDIATO la Ventana de Validacion "No
  ha escrito ningún comentario, debe ingresar alguno obligatoriamente"
  - NO hay un primer click que solo "habilite" el campo como en RF-01;
  este primer click YA es un intento real de confirmar, simplemente
  rechazado por falta de comentario (que de paso deja el campo
  habilitado para reintentar).
- Con un comentario valido cargado, un click adicional en el mismo
  boton puede responder con la misma Ventana de Validacion mostrando
  "Operación realizada." - PERO esto NO se pudo confirmar como 100%
  persistente todavia (ver PENDIENTE abajo): una corrida mostro el
  mensaje de exito y el #comentario paso a disabled=True, pero una
  relectura posterior en una sesion nueva mostro al cliente
  TODAVIA "No bloqueado" - necesita re-confirmarse con mas cuidado
  (puede ser un problema de timing del script, o un comportamiento
  real asincrono/optimista de la pantalla que vale la pena reportar).

============================================================================
PENDIENTE
============================================================================
- Re-confirmar de forma 100% reproducible el Bloquear exitoso (ver
  nota arriba) antes de escribir CP019/CP025/CP028/CP029/CP031/CP032/
  CP034 con confianza.
- Datos reales para: CP021 (cliente retirado SIN bloqueo vigente),
  CP022 (cliente en estado no valido), CP027 (cliente de sector
  excluido/Alumbrado Publico/suministro totalizador), CP030 (cliente
  en estado comercial especial, + verificar el rol de sesion contra
  SELECT codigo, descripcion, sucursal, fecha_desactivac FROM tabla
  WHERE empresa='7' AND nomtabla='MODES5').
============================================================================
"""

import re


def abrir_bloqueo_reposicion(page, paso_excel=None):
    return abrir_aplicacion(page, ["Tecnico", "Bloqueo De Reconexion"], "#numeroCliente", paso_excel=paso_excel)


def leer_cliente_bloqueo(app, frame, numero_cliente):
    numero_cliente_campo = frame.locator("#numeroCliente")
    if not numero_cliente_campo.is_enabled():
        boton_reset = frame.get_by_role("button", name=re.compile(r"^\s*(Cancelar|Cerrar)\s*$"))
        if boton_reset.count() and boton_reset.first.is_visible():
            boton_reset.first.click()
            app.wait_for_timeout(800)
    numero_cliente_campo.fill(numero_cliente)
    frame.get_by_role("button", name=re.compile(r"^\s*Leer\s*$")).click()
    app.wait_for_timeout(1500)
    return cerrar_ventana_validacion_bloqueo_si_aparece(app, frame)


def accion_bloqueo(app, frame, comentario=None):
    """Clickea el boton de accion (Bloquear/Desbloquear, cambia de texto
    segun RN-26), llenando #comentario antes si se pasa uno (solo tiene
    sentido al bloquear - Desbloquear no lo usa). Devuelve el mensaje de
    la 'Ventana de Validacion' resultante."""
    if comentario is not None:
        frame.locator("#comentario").fill(comentario)
    frame.get_by_role("button", name=re.compile(r"^\s*(Bloquear|Desbloquear)\s*$")).click()
    return cerrar_ventana_validacion_bloqueo_si_aparece(app, frame, intentos=25)


def cerrar_ventana_validacion_bloqueo_si_aparece(app, frame, intentos=6):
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
