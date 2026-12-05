"""
anotar_evidencia.py - capturas ANOTADAS para casos NO OK (Web LDS).

Origen: MS024706-SP4 CP-011 (04/12/2026). A QA le resulto mucho mas rapido validar un NO OK con capturas
que marcan el error sobre la propia pantalla: recuadro rojo en el dato incorrecto, verde en lo que esta
bien, naranja en el ORIGEN del dato, y una franja inferior con la explicacion del paso. Con eso QA pasa
de NO OK a FALLIDO (o decide OK) sin reproducir el caso.

Uso (dentro de un script de _exploracion, con la misma sesion/pantalla del caso):
    from anotar_evidencia import marcar, franja, limpiar, ROJO, VERDE, NARANJA
    marcar(frame, frame.locator("#plantilla-telefono"), "ERROR: muestra X\\nEsperado: Y", ROJO, "der")
    marcar(frame, frame.locator("#plantilla-celular"), "", VERDE)
    franja(frame, "DESPUES (error) 3/3 - explicacion corta citando la regla del EF/ET", ROJO)
    pagina.screenshot(path=r"...\\CPxxx\\anotadas\\03_DESPUES_....png")
    limpiar(frame)

Convencion de la carpeta CPxxx/anotadas/ (numerar en orden de lectura):
    01_ANTES_<origen del dato>.png   -> de donde sale el valor (BD/ficha/otra pantalla), en NARANJA
    02_ANTES_<lo que deberia usarse>.png
    03_DESPUES_<pantalla con el error>.png  -> el error en ROJO, lo correcto en VERDE
    04_CONTRASTE_<camino que funciona>.png  -> opcional, el mismo flujo cuando SI esta bien
Las marcas son elementos DOM temporales (clase __qa_marca, position:fixed): no tocan datos ni la app.
"""

ROJO, VERDE, NARANJA, AZUL = "#d00000", "#1e7e34", "#e67e00", "#1f4e78"

_JS_MARCAR = """([el, texto, color, pos]) => {
  const r = el.getBoundingClientRect();
  const b = document.createElement('div');
  b.className = '__qa_marca';
  Object.assign(b.style, {position:'fixed', left:(r.left-4)+'px', top:(r.top-4)+'px', width:(r.width+8)+'px',
    height:(r.height+8)+'px', border:'4px solid '+color, borderRadius:'6px', zIndex:2147483646,
    pointerEvents:'none', boxShadow:'0 0 10px '+color});
  document.body.appendChild(b);
  if (!texto) return;
  const l = document.createElement('div');
  l.className = '__qa_marca';
  l.innerText = texto;
  const izq = pos === 'izq', arriba = pos === 'arriba', abajo = pos === 'abajo';
  Object.assign(l.style, {position:'fixed',
    top: (arriba ? r.top - 46 : abajo ? r.bottom + 10 : r.top + r.height/2 - 18) + 'px',
    left: (arriba || abajo) ? r.left + 'px' : (izq ? 'auto' : (r.right + 14) + 'px'),
    right: izq ? (window.innerWidth - r.left + 14) + 'px' : 'auto',
    background:color, color:'#fff', font:'bold 15px Segoe UI, Arial', padding:'6px 10px', borderRadius:'6px',
    zIndex:2147483647, maxWidth:'520px', whiteSpace:'pre-wrap', pointerEvents:'none'});
  document.body.appendChild(l);
}"""

_JS_FRANJA = """([t, c]) => { const d = document.createElement('div'); d.className = '__qa_marca'; d.innerText = t;
  Object.assign(d.style, {position:'fixed', left:'50%', transform:'translateX(-50%)', bottom:'12px', background:c,
    color:'#fff', font:'bold 17px Segoe UI, Arial', padding:'10px 18px', borderRadius:'8px', zIndex:2147483647,
    maxWidth:'1400px', textAlign:'center', boxShadow:'0 2px 12px rgba(0,0,0,.4)'});
  document.body.appendChild(d); }"""


def marcar(frame, locator, texto="", color=ROJO, pos="der"):
    """Recuadro alrededor del elemento + etiqueta opcional (pos: der | izq | arriba | abajo).
    `frame` es el Frame/Page donde vive el elemento (las coordenadas son las de ese documento)."""
    frame.evaluate(_JS_MARCAR, [locator.element_handle(), texto, color, pos])


def marcar_todos(frame, locator, texto="", color=ROJO, pos="der"):
    """Marca todos los elementos del locator; la etiqueta solo en el primero."""
    for i in range(locator.count()):
        marcar(frame, locator.nth(i), texto if i == 0 else "", color, pos)


def franja(frame, texto, color=ROJO):
    """Franja inferior con la explicacion del paso (que se ve, que se esperaba, regla EF/ET)."""
    frame.evaluate(_JS_FRANJA, [texto, color])


def limpiar(frame):
    frame.evaluate("() => document.querySelectorAll('.__qa_marca').forEach(e => e.remove())")
