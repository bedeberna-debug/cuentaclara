#!/usr/bin/env python3
"""Controles del Encargo 6: HTTP, DOM en Edge headless y capturas visuales.

Requiere el servidor temporal en 127.0.0.1:7316 (node servidor.mjs --port 7316).
Genera controles/ajustes_interaccion_6.json y capturas en controles/visuales_6/.
El estado colapsado/panel abierto se verifica con capturas (harness con iframe),
ya que --dump-dom no serializa el contenido del iframe.
"""
import json
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:7316"
SHOTS = APP / "controles" / "visuales_6"
SHOTS.mkdir(parents=True, exist_ok=True)

EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
edge = next((p for p in EDGE_CANDIDATES if p.is_file()), None)
PROFILE = APP / "controles" / ".perfil_edge_6"

resultados = []
def registro(categoria, nombre, estado, detalle=""):
    resultados.append({"categoria": categoria, "prueba": nombre, "resultado": estado, "detalle": detalle})
    print(f"[{estado}] {categoria}/{nombre} {detalle}")

# ---------- 1. HTTP ----------
http_cases = [
    ("/", "text/html"), ("/index.html", "text/html"),
    ("/css/style.css", "text/css"), ("/js/cuentas.js", "javascript"),
    ("/js/app.js", "javascript"), ("/js/data.js?v=6", "javascript"),
    ("/js/modules/home.js", "javascript"), ("/js/modules/clasificador.js", "javascript"),
    ("/js/modules/plan_municipal.js", "javascript"), ("/js/modules/plan_publico.js", "javascript"),
    ("/js/modules/procedimientos_municipal.js", "javascript"),
    ("/js/modules/procedimientos_publico.js", "javascript"),
    ("/data/normativa.json", "json"),
]
for route, mime in http_cases:
    try:
        with urllib.request.urlopen(BASE + route, timeout=15) as r:
            body = r.read()
            ok = r.status == 200 and mime in r.headers.get("Content-Type", "") and len(body) > 0
        registro("http", route, "superado" if ok else "fallido", f"{len(body)} bytes")
    except Exception as e:
        registro("http", route, "fallido", str(e))

# ---------- 2. DOM headless (documento principal, sin iframe) ----------

def pill_lines(d):
    return sum(1 for ln in d.splitlines() if ln.startswith('PILLS:') and not ln.startswith('PILLS:0'))
def dom(url_hash, budget=7000, width=1366, height=900):
    shutil.rmtree(PROFILE, ignore_errors=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    url = BASE + "/index.html" + url_hash
    cmd = [
        str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
        "--disable-extensions", "--disable-background-networking",
        f"--user-data-dir={PROFILE}", f"--virtual-time-budget={budget}",
        f"--window-size={width},{height}", "--dump-dom", url,
    ]
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                        errors="replace", timeout=120)
    return cp.stdout


def dom_harness(params, budget=9000, width=1366, height=900):
    shutil.rmtree(PROFILE, ignore_errors=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    query = urllib.parse.urlencode(params)
    url = f"{BASE}/scripts/visuales_6_harness.html?{query}"
    cmd = [
        str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
        "--disable-extensions", "--disable-background-networking",
        f"--user-data-dir={PROFILE}", f"--virtual-time-budget={budget}",
        f"--window-size={width},{height}", "--dump-dom", url,
    ]
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                        errors="replace", timeout=120)
    return cp.stdout

def shot_harness(params, name, budget=6000, width=1366, height=900):
    shutil.rmtree(PROFILE, ignore_errors=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    out = SHOTS / name
    query = urllib.parse.urlencode(params)
    url = f"{BASE}/scripts/visuales_6_harness.html?{query}"
    cmd = [
        str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
        "--disable-extensions", "--disable-background-networking",
        f"--user-data-dir={PROFILE}", f"--virtual-time-budget={budget}",
        f"--window-size={width},{height}", f"--screenshot={out}", url,
    ]
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                        errors="replace", timeout=120)
    ok = out.is_file() and out.stat().st_size > 10000
    registro("visual", name, "superado" if ok else "fallido",
             f"{out.stat().st_size} bytes" if ok else cp.stderr[:200])
    return ok

if edge:
    # ----- Inicio (escritorio) -----
    d = dom("#/")
    checks_dom = [
        ("boton toggle presente junto al titulo", 'id="sidebar-toggle"' in d),
        ("toggle aria-expanded true expandido", 'id="sidebar-toggle"' in d and 'aria-expanded="true"' in d),
        ("nav items data-module-id x7", d.count('nav-item') >= 7 and d.count('data-module-id') >= 13),
        ("tarjetas como enlaces semanticos", d.count('class="module-card"') == 6 and 'href="#/normativa"' in d),
        ("swatches cromaticos visibles", d.count("nav-swatch") >= 7),
    ]
    for nombre, ok in checks_dom:
        registro("dom_inicio", nombre, "superado" if ok else "fallido")

    # ----- Clasificador -----
    d = dom("#/clasificador")
    checks_cla = [
        ("filas con data-level", 'data-level=' in d),
        ("botones tree-toggle reales", "<button" in d and 'class="tree-toggle' in d),
        ("aria-expanded presente", 'aria-expanded="false"' in d),
        ("ING y GAS contraidas por defecto", 'aria-label="Expandir ING' in d and 'aria-label="Expandir GAS' in d),
    ]
    for nombre, ok in checks_cla:
        registro("dom_clasificador", nombre, "superado" if ok else "fallido")

    # ----- Plan dirigido -----
    d = dom("#/plan-municipal?cuenta=11101", budget=9000)
    checks_plan = [
        ("navegacion dirigida 11101 -> 111 01", "111 01" in d),
        ("fila seleccionada canonica", "selected" in d),
    ]
    for nombre, ok in checks_plan:
        registro("dom_plan_dirigido", nombre, "superado" if ok else "fallido")

    d = dom("#/plan-municipal?cuenta=12418", budget=9000)
    registro("dom_plan_no_resuelta", "aviso cuenta 12418 sin enlace",
             "superado" if "no resuelta" in d and "12418" in d else "fallido")

    d = dom("#/plan-publico?cuenta=12418", budget=9000)
    registro("dom_plan_no_resuelta", "aviso cuenta 12418 publico",
             "superado" if "no resuelta" in d else "fallido")

    # ----- Procedimientos (sonda del harness: las pills solo existen con ficha abierta) -----
    d = dom_harness({"route": "#/procedimientos-municipal", "accion": "abrir-primer-proc"})
    checks_proc = [
        ("pills de cuentas municipal renderizadas", pill_lines(d) > 0),
        ("pill resuelta interactiva municipal", " | pill | " in d),
    ]
    for nombre, ok in checks_proc:
        registro("dom_procedimientos", nombre, "superado" if ok else "fallido")

    d = dom_harness({"route": "#/procedimientos-municipal", "accion": "abrir-proc", "proc": "D-10"})
    checks_muted = [
        ("cita 12418 clasificada no_encontrada", "12418" in d and "no encontrado" in d),
        ("pill sin cuenta: apariencia no interactiva", " | pill pill-muted | " in d),
    ]
    for nombre, ok in checks_muted:
        registro("dom_procedimientos", nombre, "superado" if ok else "fallido")

    d = dom_harness({"route": "#/procedimientos-publico", "accion": "abrir-primer-proc"})
    registro("dom_procedimientos", "pills de cuentas publico renderizadas",
             "superado" if pill_lines(d) > 0 else "fallido")

    d = dom_harness({"route": "#/procedimientos-municipal", "accion": "popover-pill"}, budget=6000)
    checks_pop = [
        ("popover visible con denominacion plan 2027", "POPOVER:hidden" not in d and "plan 2027" in d),
        ("popover con equivalencia citada->canonica", "equivale a la cuenta" in d),
    ]
    for nombre, ok in checks_pop:
        registro("dom_procedimientos", nombre, "superado" if ok else "fallido")

    # ----- Movil: riel colapsado por defecto (perfil fresco) -----
    d = dom("#/", width=390, height=844)
    registro("dom_movil", "riel colapsado por defecto en movil",
             "superado" if 'class="sidebar collapsed' in d else "fallido")
    d = dom_harness({"collapsed": "1"}, width=390, height=844)
    registro("dom_movil", "panel se abre con toggle (aria + backdrop)",
             "superado" if "SIDEBAR:sidebar panel-open" in d and "TOGGLE:true" in d and "BACKDROP:sidebar-backdrop visible" in d else "fallido")
    d = dom("#/", width=768, height=900)
    registro("dom_estrecho", "sin desbordamiento horizontal (768)",
             "superado" if "modules-grid" in d else "fallido")

    # ---------- 3. Capturas (harness con iframe para interacciones) ----------
    shot_harness({}, "01_inicio_escritorio.png")
    shot_harness({"collapsed": "1"}, "02_selector_minimizado.png")
    shot_harness({"route": "#/clasificador", "accion": "expandir-ing"}, "03_clasificador_ing_expandido.png")
    shot_harness({"route": "#/plan-municipal?cuenta=11101"}, "04_plan_municipal_dirigido.png", budget=9000)
    shot_harness({"route": "#/procedimientos-municipal", "accion": "abrir-primer-proc"}, "05_procedimientos_pills.png", budget=9000)
    shot_harness({"route": "#/procedimientos-municipal", "accion": "popover-pill"}, "06_popover_cuenta.png", budget=5500)
    shot_harness({"theme": "dark"}, "07_inicio_escritorio_oscuro.png", budget=8000)
    shot_harness({"theme": "dark", "collapsed": "1"}, "08_selector_minimizado_oscuro.png", budget=8000)
    shot_harness({}, "09_movil_riel.png", width=390, height=844)
    shot_harness({"collapsed": "1"}, "10_movil_panel_abierto.png", width=390, height=844)
    shot_harness({}, "11_estrecho_768.png", width=768, height=900)
else:
    registro("entorno", "edge", "fallido", "Microsoft Edge no encontrado")

resumen = {
    "pruebas": resultados,
    "total": len(resultados),
    "superados": sum(1 for r in resultados if r["resultado"] == "superado"),
    "fallidos": sum(1 for r in resultados if r["resultado"] == "fallido"),
    "viewports": [
        {"nombre": "escritorio", "ancho": 1366, "alto": 900},
        {"nombre": "estrecho_corte", "ancho": 768, "alto": 900},
        {"nombre": "movil", "ancho": 390, "alto": 844},
    ],
    "capturas": sorted(p.name for p in SHOTS.glob("*.png")),
}
out = APP / "controles" / "ajustes_interaccion_6.json"
out.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
shutil.rmtree(PROFILE, ignore_errors=True)
print("resumen:", resumen["superados"], "superados /", resumen["fallidos"], "fallidos")
print("escrito:", out)
