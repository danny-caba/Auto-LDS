"""
Registro de Documentos en Alchemy de Cargos de Aviso de Contraste
(PR000349-SP16, RF-04, 7 casos).

Ruta de menu real: Aplicaciones > Comercial > Registro De Documentos
En Alchemy De Cargos De Aviso De Contraste. POPUP
(page.expect_popup()) - verificar si trae wrapper #aplicacion al
escribir el primer caso real (no confirmado todavia, el dump inicial
no lo verifico explicitamente para esta pantalla).

Permiso: recurso SISTEC `MMBLOBS` (R/W, sin D/X). Igual que MMSUPERV,
el listado de permisos de tipo I del negocio NO trae filas para este
recurso - sin dato de quien ya lo tiene en Pruebas. DCABA_DW
confirmado con acceso OK (18/11/2026).

Campos reales (exploracion en vivo 18/11/2026):
- select#semestre, select#semana, select#tipoDocumento,
  select#contrastadora, select#anno
- input#fecInicial, input#fecFinal (texto)
- input#opcAgregar / input#opcEliminar (radio, name='opcionCarga')
- input#rutaDir (texto), input type=file (sin id propio en el dump -
  confirmar selector al escribir el caso), input#filaInicio (number)
- input#nombreArchivo, input#formatoArchivo, input#totalCargados,
  input#estadoRegistro (probablemente de solo lectura, se llenan tras
  cargar el archivo)
- Botones: Ayuda, 'Examinar…' (abre selector de archivo del SO),
  Leer (x2), 'Validar inconsistencias' (x2), 'Grabar …', Limpiar.

**CP046 ("Rechazar la operación sin semestre, semana, tipo de
documento o archivo") es el candidato mas simple para arrancar este
RF**: NO necesita un archivo real, solo dejar un campo obligatorio sin
completar y presionar Leer - mismo patron de validacion que CP046 de
otros proyectos. Confirmar primero el `select#anno` de esta pantalla
(no explorado todavia si tiene el mismo limite 2003-2018 que RF-03,
dado que comparten el mismo dominio de "semestre de contraste").

**PENDIENTE (no se escribio ningun caso real todavia, 18/11/2026)**:
explorar el `select#anno`/`select#semestre` reales de esta pantalla,
y si CP045 (que SI necesita cargar un archivo real) tiene algun
archivo de ejemplo disponible en el proyecto o si hay que generar uno
sintetico con el formato que esta pantalla espera (columnas/formato
desconocidos todavia - revisar el EF/ET para la estructura del
archivo de cargos antes de intentarlo).
"""
import re


def abrir_registro_alchemy(page, paso_excel=None):
    """Abre la pantalla de Registro de Documentos en Alchemy desde
    Aplicaciones > Comercial. POPUP - verificar wrapper #aplicacion al
    primer uso real (no confirmado todavia)."""
    page.get_by_role("link", name=re.compile(r"Aplicaciones")).click()
    page.wait_for_timeout(500)
    page.get_by_text("Comercial", exact=True).first.click()
    page.wait_for_timeout(800)
    with page.expect_popup() as popup_info:
        page.get_by_text("Registro De Documentos En Alchemy De Cargos De Aviso De Contraste", exact=True).first.click()
    app = popup_info.value
    app.wait_for_load_state("networkidle")
    app.wait_for_timeout(2000)
    frame = app.locator("#aplicacion").content_frame if app.locator("#aplicacion").count() else app
    if paso_excel is not None:
        capturar_paso(app, "pantalla_registro_alchemy_abierta", paso_excel=paso_excel)
    return app, frame


def _boton_por_texto_rf04(frame, texto):
    botones = frame.get_by_role("button")
    for i in range(botones.count()):
        b = botones.nth(i)
        try:
            if b.is_visible() and b.inner_text().strip() == texto:
                return b
        except Exception:
            continue
    return None
