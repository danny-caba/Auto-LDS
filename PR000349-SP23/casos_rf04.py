"""RF-04 Inspectores. Bloqueado por HTTP 500 en ObtenerCatalogosInspector (tabla cotrat); solo lectura."""
CUERPOS = {}

CUERPOS["CP062"] = r'''
errores = []
tecnico = []
def _reg(r):
    if "/api/" in r.url and r.status >= 500:
        errores.append((r.status, r.url.split("/api/")[-1], r.text()[:300]))
        tecnico.append({"Solicitud": r.request.method + " " + r.url, "Código HTTP": str(r.status), "Hora": time.strftime("%d/%m/%Y %H:%M:%S"), "Respuesta del servicio": r.text()[:600]})
page.context.on("response", _reg)
app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Inspectores"], "#cmdLeer", timeout_pantalla=60000, paso_excel=1)
app.wait_for_timeout(8000)
detalle = "; ".join(f"HTTP {s} {u}: {t}" for s, u, t in errores)
capturar_anotada(app, frame, "error_al_abrir", 1, "Al abrir: la carga de catálogos falla (HTTP 500, tabla cotrat inexistente).",
                 [("app-aviso .av-ventana", "error", ROJO)], ROJO, dict(tecnico[0] if tecnico else {}, **{"Hallazgo": "H001"}))
b = frame.locator(".av-ventana button.av-aceptar")
if b.count():
    b.click()
    app.wait_for_timeout(1500)
botones = frame.locator("body").evaluate("""b => Object.fromEntries([...b.ownerDocument.querySelectorAll('button[id^=cmd]')].map(e => [e.innerText.trim(), e.disabled ? 'deshabilitado' : 'habilitado']))""")
areas = frame.locator("select").first.locator("option").all_inner_texts()
capturar_anotada(app, frame, "botonera", 2, f"Estado al abrir: {botones}. El combo de Área no trae áreas, por lo que no se puede continuar.",
                 [("select", "sin áreas", ROJO)], ROJO, {"Botones": botones, "Opciones de Area": areas, "Solicitud": tecnico[0]["Solicitud"] if tecnico else "", "Código HTTP": "500", "Hallazgo": "H001"})
assert not errores, "Bloqueado: " + detalle
'''
