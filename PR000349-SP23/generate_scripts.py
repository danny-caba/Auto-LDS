"""
generate_scripts.py de PR000349-SP23 (Recupero / CNR) - FUENTE DE VERDAD que genera los CPxxx.py.
Tanda 1 (16/12/2026): RF-03 Mantenimiento de Artefactos, casos que NO graban (CP044, 061, 068, 069, 071, 078).
Los valores esperados de BD (tabla clientes:artefac) se consultaron el 16/12/2026. Cuenta DCABA_DW.
"""
import json
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT_DIR.parent / "_framework"))
import web_lds_core as core  # noqa: E402

PROYECTO = "PR000349-SP23"
MATRIZ = json.loads((OUT_DIR / "matriz_casos.json").read_text(encoding="utf-8"))
ENV_TOGGLES = core.ENV_TOGGLES_CODE.replace("__PROYECTO__", PROYECTO)

HELPERS = r'''
# ---- Mantenimiento de Artefactos (app Angular recupero.artefacto.web) ----
def abrir_artefactos(page):
    app, frame = abrir_aplicacion(page, ["Comercial", "Mantenimiento De Artefactos"], "app-mantar", timeout_pantalla=60000, paso_excel=1)
    frame.locator("#txtCodigo").wait_for(timeout=30000)
    app.wait_for_timeout(1500)
    return app, frame


def estado(frame):
    return frame.locator("app-mantar").evaluate("""r => { const o = {};
      for (const [k, id] of [['Código','txtCodigo'],['Descripción','txtDescripcion'],['Uso diario','txtUsoDiario'],['Potencia','txtPotencia'],['Total H','txtTotalH'],
        ['Leer','cmdLeer'],['Grabar','cmdModificar'],['Eliminar','cmdEliminar']]) { const e = r.querySelector('#' + id); if (!e) continue;
        const v = e.tagName === 'BUTTON' ? e.innerText.trim() : e.value; o[k] = (v || '(vacío)') + (e.disabled ? ' [deshabilitado]' : ''); }
      return o; }""")


def leer(app, frame, codigo):
    frame.locator("#txtCodigo").fill(codigo)
    expect(frame.locator("#cmdLeer")).to_be_enabled()
    frame.locator("#cmdLeer").click()


def abrir_buscador(app, frame):
    frame.locator("#cmdBuscarCodigo").click()
    md = frame.locator(".xq-overlay")
    md.wait_for(timeout=20000)
    expect(md.locator("button.sm-btn", has_text="Buscar")).to_be_enabled(timeout=45000)
    return md


def filas(md):
    return [[c.strip() for c in t.split("\t")][:4] for t in md.locator("tr.sm-fila").all_inner_texts()]


def buscar(app, frame, md, texto):
    """Busca y devuelve (filas, mensaje_del_aviso_o_None). El aviso queda abierto para capturarlo."""
    md.locator("input.sm-input").fill(texto)
    md.locator("button.sm-btn", has_text="Buscar").click()
    app.wait_for_timeout(1500)
    md.locator(".sm-tabla-loading").wait_for(state="hidden", timeout=45000)
    app.wait_for_timeout(1500)
    aviso = frame.locator(".av-ventana")
    return filas(md), (aviso.locator(".av-mensaje").inner_text().strip() if aviso.count() else None)


def cerrar_aviso(app, frame):
    b = frame.locator(".av-ventana button.av-aceptar")
    if b.count():
        b.click()
        app.wait_for_timeout(800)
'''

ANOTADAS = r'''
# ---- Capturas ANOTADAS en vivo (patron de _framework/anotar_evidencia.py; el CPxxx.py es autonomo) ----
ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"
_JS_MARCAR = """(el, [n, color]) => { const d = el.ownerDocument, r = el.getBoundingClientRect();
  const b = d.createElement('div'); b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px', height:(r.height+8)+'px',
    border:'3px solid '+color, borderRadius:'5px', zIndex:2147483646, pointerEvents:'none', boxSizing:'border-box'});
  d.body.appendChild(b);
  if (!n) return;
  const l = d.createElement('div'); l.className = '__qa_marca'; l.innerText = String(n);
  const arriba = r.top - 4 >= 24;
  Object.assign(l.style, {position:'fixed', left:Math.max(2, r.left-4)+'px', top:(arriba ? r.top-4-21 : r.bottom+5)+'px',
    width:'19px', height:'19px', lineHeight:'19px', textAlign:'center', borderRadius:'50%', background:color, color:'#fff',
    font:'bold 13px Segoe UI, Arial', zIndex:2147483647, pointerEvents:'none'});
  d.body.appendChild(l); }"""
_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'8px', right:'8px', bottom:'10px', background:c, color:'#fff',
    font:'bold 16px Segoe UI, Arial', padding:'10px 16px', borderRadius:'8px', zIndex:2147483647, textAlign:'center'});
  document.body.appendChild(d); }"""


def _componer_franja(ruta, texto, color, leyenda):
    """Agrega BAJO la captura una franja en blanco con la explicacion del paso y la leyenda numerada de los recuadros:
    la imagen original no recibe ningun texto encima (no tapa datos). Devuelve False si no hay Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False
    im = Image.open(ruta).convert("RGB")
    W, H = im.size
    tam = max(15, min(24, W // 70))
    def fuente(t):
        for f in ("segoeuib.ttf", "arialbd.ttf", "segoeui.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(r"C:\Windows\Fonts" + "\\" + f, t)
            except Exception:
                continue
        return ImageFont.load_default()
    fb, fn = fuente(tam), fuente(max(13, tam - 2))
    medir = ImageDraw.Draw(im)
    def envolver(t, f, ancho):
        out, linea = [], ""
        for pal in str(t).split():
            prueba = (linea + " " + pal).strip()
            if medir.textlength(prueba, font=f) <= ancho or not linea:
                linea = prueba
            else:
                out.append(linea)
                linea = pal
        return out + ([linea] if linea else [])
    margen = 18
    lineas = envolver(texto, fb, W - 2 * margen - 14)
    items = [(n, col, envolver(et, fn, W - 2 * margen - 46)) for n, et, col in leyenda]
    alto_l = int(tam * 1.45)
    alto = margen * 2 + alto_l * len(lineas) + sum(max(1, len(l)) * int(tam * 1.3) + 6 for _, _, l in items) + (8 if items else 0)
    nuevo = Image.new("RGB", (W, H + alto), "white")
    nuevo.paste(im, (0, 0))
    d = ImageDraw.Draw(nuevo)
    d.line([(0, H), (W, H)], fill="#888888", width=2)
    d.rectangle([0, H + 2, 9, H + alto], fill=color)
    y = H + margen
    for l in lineas:
        d.text((margen + 6, y), l, font=fb, fill=color)
        y += alto_l
    y += 8 if items else 0
    for n, col, l in items:
        d.ellipse([margen + 6, y, margen + 6 + int(tam * 1.2), y + int(tam * 1.2)], fill=col)
        d.text((margen + 6 + int(tam * 0.38), y + 1), str(n), font=fn, fill="white")
        for k, t in enumerate(l or [""]):
            d.text((margen + 6 + int(tam * 1.2) + 12, y + k * int(tam * 1.3)), t, font=fn, fill="#222222")
        y += max(1, len(l)) * int(tam * 1.3) + 6
    nuevo.save(ruta)
    return True


_CAPTURAS = {}


def registrar_captura(nombre, paso_excel, texto, estado=None):
    """Guarda en CPxxx/_capturas.json el paso, la explicacion y el estado de cada captura (lo usa el Word detallado)."""
    import json as _json
    _CAPTURAS[ULTIMA_CAPTURA["nombre"]] = {"paso": paso_excel, "descripcion": texto, "estado": estado or {}}
    (EVIDENCIA / "_capturas.json").write_text(_json.dumps(_CAPTURAS, ensure_ascii=False, indent=1), encoding="utf-8")


def capturar_anotada(app, frame, nombre, paso_excel, texto, marcas=(), color=VERDE, estado=None):
    """Marca en vivo [(selector, etiqueta, color)] con un recuadro fino (+ numero pequeno) dentro del iframe, captura y agrega
    BAJO la imagen una franja en blanco con el texto del paso y la leyenda de los recuadros (nada se escribe sobre la pantalla).
    La anotacion nunca rompe el caso (si un elemento no existe, solo avisa)."""
    try:
        import PIL  # noqa: F401
        con_franja = True
    except Exception:
        con_franja = False
    leyenda = []
    for selector, etiqueta, col in marcas:
        try:
            el = frame.locator(selector).first
            el.scroll_into_view_if_needed(timeout=3000)
            n = (len(leyenda) + 1) if (etiqueta and con_franja) else 0
            el.element_handle(timeout=3000).evaluate(_JS_MARCAR, [n, col] if con_franja else [0, col])
            if n:
                leyenda.append((n, etiqueta, col))
        except Exception as e:
            print(f"  (aviso) no se pudo marcar {selector}: {str(e)[:80]}")
    if not con_franja:
        try:
            app.evaluate(_JS_FRANJA, [texto, color])
        except Exception as e:
            print(f"  (aviso) sin franja: {str(e)[:80]}")
    capturar_paso(app, nombre, paso_excel=paso_excel)
    if con_franja:
        try:
            _componer_franja(EVIDENCIA / ULTIMA_CAPTURA["nombre"], texto, color, leyenda)
        except Exception as e:
            print(f"  (aviso) no se pudo agregar la franja inferior: {str(e)[:80]}")
    registrar_captura(nombre, paso_excel, texto, estado)
    try:
        app.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
        frame.locator("body").evaluate("e => e.ownerDocument.querySelectorAll('.__qa_marca').forEach(x => x.remove())")
    except Exception as e:
        print(f"  (aviso) no se pudieron limpiar las marcas: {str(e)[:80]}")
'''


HELPERS = HELPERS.replace("{", "{{").replace("}", "}}")


HEADER_TEMPLATE = '''"""
{docstring}
"""
import os, re, shutil, struct, subprocess, time, zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as _escape_xml
from playwright.sync_api import sync_playwright, expect, TimeoutError as PWTimeoutError

''' + ENV_TOGGLES + '''

URL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USUARIO = {usuario_repr}
PASSWORD = {password_repr}

CASO = "{cp}"
EVIDENCIA = Path(__file__).resolve().parent / CASO
if EVIDENCIA.exists():
    shutil.rmtree(EVIDENCIA, ignore_errors=True)
EVIDENCIA.mkdir(parents=True, exist_ok=True)

NOMBRE_CASO = {name_repr}
RF_CASO = {rf_repr}
CU_CASO = {cu_repr}
DESCRIPCION_CASO = {desc_repr}
RESULTADO_ESPERADO_CASO = {esperado_repr}
PASOS_CASO = {pasos_repr}

%%CAPTURAR_PASO%%

%%LOGIN%%

%%NAV%%

%%HELPERS_ESPERA%%

%%VIDEO_HELPERS%%

%%ANOTADAS%%

''' + HELPERS + '''


%%WORD_HELPERS%%


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=HEADLESS, slow_mo=SLOWMO)
        opciones_contexto = {{"viewport": {{"width": 1600, "height": 900}}}}
        if GRABAR_VIDEO:
            opciones_contexto["record_video_dir"] = str(EVIDENCIA)
            opciones_contexto["record_video_size"] = {{"width": 1600, "height": 900}}
        context = browser.new_context(**opciones_contexto)
        if GRABAR_VIDEO:
            context.add_init_script(%%CURSOR_OVERLAY_JS%%)
        page = context.new_page()
        app = None
        _CASO_OK = False
        try:
            login(page, paso_excel=1)
{body}

            capturar_paso(app, "estado_final_del_caso", paso_excel=max(_parsear_pasos_excel(PASOS_CASO), default=None))
            _CASO_OK = True

        except (PWTimeoutError, AssertionError) as e:
            print(f"[FALLO] {{CASO}} FALLO: {{e}}")
            (app if app else page).screenshot(path=str(EVIDENCIA / f"{{CASO}}_error.png"), full_page=True)
            raise
        finally:
            if GRABAR_VIDEO:
                (app if app else page).wait_for_timeout(3000)
            video_portal = page.video
            video_app = app.video if app else None
            browser.close()
            # Video se arma SIEMPRE que GRABAR_VIDEO, sin importar
            # _CASO_OK (ver PR000349-SP10, 18/11/2026: descartar el
            # video en un caso NO OK dejaba el .webm truncado a medio
            # flushear en vez de completo - confirmado con ffmpeg).
            # Word sigue siendo exclusivo de los casos OK.
            if GRABAR_VIDEO:
                ruta_portal = _renombrar_video(video_portal, EVIDENCIA / f"{{CASO}}-1.webm") if video_portal is not None else None
                ruta_app = _renombrar_video(video_app, EVIDENCIA / f"{{CASO}}-2.webm") if video_app is not None else None
                rutas_videos = [r for r in (ruta_portal, ruta_app) if r is not None]
                rutas_videos.extend(p for p in sorted(EVIDENCIA.glob("page@*.webm")) if p not in rutas_videos)
                if len(rutas_videos) > 1:
                    _unir_videos(EVIDENCIA / f"{{CASO}}_video.webm", *rutas_videos)
                elif len(rutas_videos) == 1:
                    try:
                        rutas_videos[0].replace(EVIDENCIA / f"{{CASO}}_video.webm")
                    except (PermissionError, OSError) as e:
                        print(f"  (aviso) no se pudo renombrar el video final: {{e}}")
            if _CASO_OK and GRABAR_WORD:
                generar_word_evidencia()


if __name__ == "__main__":
    main()
'''


def _indentar(texto: str, espacios: int = 12) -> str:
    prefijo = " " * espacios
    return "\n".join((prefijo + linea if linea.strip() else "") for linea in texto.strip("\n").splitlines())


def render(caso: dict) -> str:
    docstring = (
        f"{caso['cp']} - {caso['name']}\n\n"
        f"RF: {caso['rf']}  |  CU: {caso['cu']}\n"
        f"Descripcion: {caso['desc']}\n"
        f"Precondiciones: {caso['precond']}\n"
        f"Datos: {caso['datos']}\n"
        f"Resultado esperado: {caso['esperado']}\n\n"
        f"Pasos a seguir:\n{caso['pasos']}"
    )
    body = _indentar(caso["body"])
    return HEADER_TEMPLATE.format(
        docstring=docstring.replace('"""', "'''"),
        cp=caso["cp"], name_repr=repr(caso["name"]), rf_repr=repr(caso["rf"]),
        cu_repr=repr(caso["cu"]), desc_repr=repr(caso["desc"]),
        esperado_repr=repr(caso["esperado"]), pasos_repr=repr(caso["pasos"]),
        usuario_repr=repr(caso["usuario"]), password_repr=repr(caso["password"]),
        body=body,
    ).replace("%%CAPTURAR_PASO%%", core.CAPTURAR_PASO_CODE) \
     .replace("%%ANOTADAS%%", ANOTADAS.strip("\n")) \
     .replace("%%LOGIN%%", core.LOGIN_BLOCK) \
     .replace("%%NAV%%", core.CLICK_VISIBLE_BLOCK + "\n\n\n" + core.ABRIR_APLICACION_BLOCK) \
     .replace("%%HELPERS_ESPERA%%", core.ESPERAR_FIN_CARGA_BLOCK + "\n\n\n" + core.ESPERAR_ANIMACION_BLOCK + "\n\n\n" + core.SELECCIONAR_PRIMERA_OPCION_BLOCK + "\n\n\n" + core.SELECCIONAR_OPCION_POR_TEXTO_BLOCK) \
     .replace("%%VIDEO_HELPERS%%", core.RENOMBRAR_VIDEO_BLOCK) \
     .replace("%%CURSOR_OVERLAY_JS%%", repr(core.CURSOR_JS_FULL.strip("\n"))) \
     .replace("%%WORD_HELPERS%%", core.WORD_HELPERS_FULL.strip("\n"))


CASES = []


def add(cp, body, usuario="DCABA_DW", password="Melquisedec_02"):
    m = MATRIZ[cp]
    CASES.append(dict(
        cp=cp, rf=m["rf"], cu=m.get("cu") or "CU1", name=m["name"], desc=m["desc"],
        precond=m["precond"], datos=m["datos"], esperado=m["esperado"],
        pasos=m["pasos"], body=body, usuario=usuario, password=password,
    ))


def _body_pendiente(cp, rf, name):
    mensaje = f"{cp} ({rf} - {name}): falta escribir el body real - falta exploracion en vivo o dato real."
    return f"raise NotImplementedError({mensaje!r})"

CASES = []


def add(cp, body):
    m = MATRIZ[cp]
    CASES.append(dict(cp=cp, rf=m["rf"], cu=m["cu"], name=m["name"], desc=m["desc"], precond=m["precond"], datos=m["datos"],
                      esperado=m["esperado"], pasos=m["pasos"], body=body, usuario="DCABA_DW", password="Melquisedec_02"))


from casos_artefactos import CUERPOS  # noqa: E402
from casos_irreghurto import CUERPOS as _IRR  # noqa: E402

CUERPOS.update(_IRR)
from casos_expedientes import CUERPOS as _EXP  # noqa: E402
CUERPOS.update(_EXP)
from casos_calculo import CUERPOS as _CAL  # noqa: E402
CUERPOS.update(_CAL)
from casos_rf02b import CUERPOS as _RF2B
CUERPOS.update(_RF2B)
from casos_rf02c import CUERPOS as _RF2C
CUERPOS.update(_RF2C)
from casos_rf02d import CUERPOS as _RF2D
CUERPOS.update(_RF2D)
from casos_rf04 import CUERPOS as _RF4
CUERPOS.update(_RF4)
from casos_rf03w import CUERPOS as _RF3W
CUERPOS.update(_RF3W)
from casos_rf06 import CUERPOS as _RF6
CUERPOS.update(_RF6)
from casos_rf06w import CUERPOS as _RF6W
CUERPOS.update(_RF6W)
from casos_rf02x import CUERPOS as _RF2X
CUERPOS.update(_RF2X)

for _cp in sorted(CUERPOS):
    add(_cp, CUERPOS[_cp])

if __name__ == "__main__":
    for c in CASES:
        (OUT_DIR / f"{c['cp']}.py").write_text(render(c), encoding="utf-8")
    print(f"Generados {len(CASES)} scripts en {OUT_DIR}")
