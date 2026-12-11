"""Vuelca el arbol COMPLETO del menu de Web LDS visible para una cuenta
(Aplicaciones > ...) a _framework/menu_real.json. SOLO LECTURA: hace
login, abre "Aplicaciones" y lee el DOM (el menu completo ya viene anidado
en <ul>/<li class="has-sub">, no hace falta expandir nada ni abrir pantallas).

El menu depende de los roles de la cuenta: queda registrada la cuenta y la
fecha en el JSON. Para ampliar la cobertura se puede correr con otra cuenta
(se guarda un archivo por cuenta: menu_real_<CUENTA>.json).

Uso (python del venv, con playwright):
    C:\\Proyectos\\PlataformaWeb\\.venv\\Scripts\\python.exe _framework\\volcar_menu_real.py [USUARIO] [PASSWORD]
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

URL_PORTAL = "https://pldsweb.luzdelsur.com.pe/Plataforma/PlataformaWeb"
USER = sys.argv[1] if len(sys.argv) > 1 else "DCABA_DW"
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("LDS_PASSWORD", "")
SALIDA = Path(__file__).resolve().parent / f"menu_real_{USER}.json"

JS_ARBOL = """
() => {
  const titulo = (li) => {
    const s = li.querySelector(':scope > a > span.title');
    return s ? s.textContent.trim() : '';
  };
  const recorrer = (ul) => {
    const nodos = [];
    for (const li of ul.querySelectorAll(':scope > li')) {
      const hijo = li.querySelector(':scope > ul');
      const t = titulo(li);
      if (!t) continue;
      if (hijo) nodos.push({nombre: t, hijos: recorrer(hijo)});
      else nodos.push({nombre: t, pantalla: true});
    }
    return nodos;
  };
  // raiz: <li class="has-sub"> de primer nivel (Comercial, Administrativo, ...)
  const raices = [...document.querySelectorAll('li.has-sub')].filter(li => !li.parentElement.closest('li.has-sub'));
  return raices.map(li => ({nombre: titulo(li), hijos: li.querySelector(':scope > ul') ? recorrer(li.querySelector(':scope > ul')) : []}));
}
"""


def aplanar(nodos, ruta=()):
    for n in nodos:
        actual = ruta + (n["nombre"],)
        if n.get("pantalla"):
            yield list(actual)
        for h in n.get("hijos", []):
            yield from aplanar([h], actual)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_context(viewport={"width": 1600, "height": 1000}).new_page()
        page.goto(URL_PORTAL, timeout=45000)
        page.wait_for_timeout(800)
        page.get_by_role("textbox", name="Usuario").fill(USER)
        page.get_by_role("textbox", name="Contraseña").fill(PASSWORD)
        page.get_by_role("button", name=re.compile("Ingresar")).click()
        page.wait_for_load_state("networkidle", timeout=40000)
        page.wait_for_timeout(1000)
        page.get_by_role("link", name=re.compile("Aplicaciones")).click(timeout=20000)
        page.wait_for_timeout(1500)
        arbol = page.evaluate(JS_ARBOL)
        browser.close()
    pantallas = list(aplanar(arbol))
    datos = {
        "cuenta": USER,
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total_pantallas": len(pantallas),
        "arbol": arbol,
    }
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(pantallas)} pantallas, {len(arbol)} menus de primer nivel -> {SALIDA}")


if __name__ == "__main__":
    main()
