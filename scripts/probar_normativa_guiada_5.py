#!/usr/bin/env python3
"""Pruebas funcionales de Normativa guiada en Edge, por HTTP y file://."""
from __future__ import annotations

import html.parser
import json
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CONTROLS = APP / "controles"
EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
PILOTS = ("errores", "estimaciones-contables", "politicas-contables")


class Inspector(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.text_parts = []
        self.official_parts = []
        self.official_depth = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.tags.append((tag, values))
        classes = (values.get("class") or "").split()
        if self.official_depth:
            self.official_depth += 1
        elif tag == "div" and "ng-official-text" in classes:
            self.official_depth = 1

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_endtag(self, tag):
        if self.official_depth:
            self.official_depth -= 1

    def handle_data(self, data):
        self.text_parts.append(data)
        if self.official_depth:
            self.official_parts.append(data)

    @property
    def text(self):
        return " ".join(" ".join(self.text_parts).split())

    def matching(self, tag=None, class_name=None, attr=None, value=None):
        found = []
        for current_tag, attrs in self.tags:
            if tag and current_tag != tag:
                continue
            if class_name and class_name not in (attrs.get("class") or "").split():
                continue
            if attr and (attr not in attrs or (value is not None and attrs.get(attr) != value)):
                continue
            found.append(attrs)
        return found


normativa = json.loads((APP / "data/normativa.json").read_text(encoding="utf-8"))
guided = json.loads((APP / "data/normativa_guiada.json").read_text(encoding="utf-8"))
downloads = json.loads((APP / "data/descargas.json").read_text(encoding="utf-8"))
units = {unit["id"]: unit for unit in normativa["unidades"]}
topics = {topic["tema_id"]: topic for topic in guided["mapa"]["temas"]}
refs = {ref["id"]: ref for ref in normativa["referencias_internas"]}


def unit_route(topic_id, unit_id):
    return f"normativa/materia/{urllib.parse.quote(topic_id, safe='')}/oficial/{urllib.parse.quote(unit_id, safe='')}"


def section_route(topic_id, section_id):
    return f"normativa/materia/{urllib.parse.quote(topic_id, safe='')}/seccion/{urllib.parse.quote(section_id, safe='')}"


def search_route(query, topic_id="", kind=""):
    values = {"q": query}
    if topic_id:
        values["materia"] = topic_id
    if kind:
        values["tipo"] = kind
    return "normativa/buscar?" + urllib.parse.urlencode(values)


def reference_assertion(ref_id):
    ref = refs[ref_id]
    origin = ref["unidad_origen_id"]
    topic_id = guided["mapa"]["unidad_a_tema"][origin]
    target_topic = guided["mapa"]["unidad_a_tema"][ref["unidad_destino_id"]]
    expected_href = "#/" + unit_route(target_topic, ref["unidad_destino_id"])

    def check(parser):
        links = parser.matching("a", attr="data-reference-id", value=ref_id)
        return len(links) == 1 and links[0].get("href") == expected_href, {
            "origen": origin,
            "destino": ref["unidad_destino_id"],
            "enlaces": len(links),
            "href_esperado": expected_href,
        }

    return unit_route(topic_id, origin), check


scenarios = []


def add(identifier, route, assertion):
    scenarios.append({"id": identifier, "route": route, "assertion": assertion})


def home_check(parser):
    expected = sum(item["modulo"] == "normativa" for item in downloads["descargas"])
    ok = (
        "Normativa guiada y explicativa" in parser.text
        and len(parser.matching("section", "ng-group")) == 6
        and len(parser.matching("form", "ng-search-form")) == 1
        and len(parser.matching("a", "download-link")) == expected
        and len(parser.matching("div", "ng-coverage-item")) == 3
        and "acápites con explicación pendiente" in parser.text
    )
    return ok, {"accesos": len(parser.matching("section", "ng-group")), "descargas": len(parser.matching("a", "download-link")), "indicadores_cobertura": len(parser.matching("div", "ng-coverage-item"))}


add("portada_y_seis_accesos", "normativa", home_check)

for group in guided["mapa"]["grupos"]:
    topic_id = group["tema_principal_id"]

    def group_check(parser, topic_id=topic_id, group_id=group["grupo_id"]):
        topic = topics[topic_id]
        ok = topic["titulo_oficial"] in parser.text and len(parser.matching(class_name="ng-pending-panel")) == 1
        return ok, {"grupo": group_id, "materia": topic_id}

    add(f"acceso_{group['grupo_id']}", f"normativa/materia/{topic_id}", group_check)

for topic_id in PILOTS:
    content = guided["materias"][topic_id]

    def pilot_check(parser, topic_id=topic_id, content=content):
        count = len(parser.matching("a", attr="data-section-id"))
        sources = len(parser.matching("a", "ng-source-link"))
        ok = (
            topics[topic_id]["titulo_oficial"] in parser.text
            and count == 7
            and len(parser.matching("article", "ng-section")) == 1
            and sources > 0
            and "Explicación pedagógica" in parser.text
        )
        return ok, {"secciones_indice": count, "fuentes_visibles": sources}

    add(f"piloto_{topic_id}", f"normativa/materia/{topic_id}", pilot_check)
    example_section = next(section for section in content["secciones"] if any(block["tipo"] == "ejemplo" for block in section["bloques"]))

    def example_check(parser, topic_id=topic_id):
        ok = len(parser.matching("section", "ng-example")) == 1 and "Caso hipotético e ilustrativo" in parser.text and "Regla oficial que ilustra" in parser.text
        return ok, {"materia": topic_id, "ejemplos": len(parser.matching("section", "ng-example"))}

    add(f"ejemplo_{topic_id}", section_route(topic_id, example_section["seccion_id"]), example_check)

error_unit_id = "cgr-resolucion-1-2026:numeral:errores:2"
error_unit = units[error_unit_id]


def official_check(parser):
    options = parser.matching("option")
    pdf_links = parser.matching("a", attr="data-pdf-page")
    exact_text = "".join(parser.official_parts) == error_unit["texto_extraido"]
    ok = (
        len(parser.matching("div", "ng-official-text")) == 1
        and exact_text
        and len(options) == len(topics["errores"]["unidades_oficiales"])
        and len(pdf_links) == len(error_unit["paginas_pdf"])
        and all(link.get("href", "").endswith(f"#page={link.get('data-pdf-page')}") for link in pdf_links)
    )
    return ok, {"texto_literal_exacto": exact_text, "unidades_selector": len(options), "enlaces_pdf": pdf_links}


add("lectura_oficial_literal", unit_route("errores", error_unit_id), official_check)

for ref_id in ("REF-00189", "REF-00190"):
    route, assertion = reference_assertion(ref_id)
    add(f"referencia_{ref_id}", route, assertion)

external_ref = next(ref for ref in normativa["referencias_internas"] if ref["ambito"] == "externo")
external_topic = guided["mapa"]["unidad_a_tema"][external_ref["unidad_origen_id"]]


def external_check(parser):
    spans = parser.matching("span", "ng-reference-external")
    ok = len(spans) >= 1 and not parser.matching("a", attr="data-reference-id", value=external_ref["id"]) and "sin enlace interno" in parser.text
    return ok, {"referencia": external_ref["id"], "origen": external_ref["unidad_origen_id"], "etiquetas_externas": len(spans)}


add("referencia_externa_sin_destino_ficticio", unit_route(external_topic, external_ref["unidad_origen_id"]), external_check)


def glossary_check(parser):
    count = len(parser.matching("a", "ng-glossary-link"))
    return count == 120, {"definiciones_enlazadas": count}


add("glosario_120_definiciones", "normativa/materia/glosario-normativo", glossary_check)


def pending_check(parser):
    ok = len(parser.matching("section", "ng-pending-panel")) == 1 and not parser.matching("article", "ng-section") and "Lectura oficial disponible; explicación pendiente" in parser.text
    return ok, {"explicaciones": len(parser.matching("article", "ng-section"))}


add("materia_no_piloto_pendiente", "normativa/materia/marco-conceptual", pending_check)

search_cases = [
    ("oficial", "nueva información", "estimaciones-contables", "oficial"),
    ("explicacion_filtrada", "nueva información", "estimaciones-contables", "explicacion"),
    ("ejemplo", "100.000", "errores", "ejemplo"),
    ("glosario", "activo", "", "glosario"),
]
for name, query, topic_id, kind in search_cases:
    def search_check(parser, query=query, topic_id=topic_id, kind=kind):
        results = parser.matching("a", "ng-result")
        kind_count = len(parser.matching("span", f"ng-kind-{kind}"))
        expected = 4 if kind == "explicacion" else None
        ok = (
            len(results) > 0
            and (expected is None or len(results) == expected)
            and kind_count >= len(results)
            and (not topic_id or all(topic_id in link.get("href", "") for link in results))
            and f"Consulta: “{query}”" in parser.text
        )
        return ok, {"consulta": query, "tipo": kind, "materia": topic_id or "todas", "resultados": len(results), "distintivos_tipo": kind_count}

    add(f"busqueda_{name}", search_route(query, topic_id, kind), search_check)

for module in ("home", "clasificador", "plan-publico", "plan-municipal", "procedimientos-municipal", "procedimientos-publico"):
    def module_check(parser, module=module):
        expected = sum(item["modulo"] == module for item in downloads["descargas"])
        actual = len(parser.matching("a", "download-link"))
        ok = actual == expected and "Error al cargar los datos" not in parser.text and len(parser.matching("a", "nav-item")) == 7
        procedure_ok = not module.startswith("procedimientos-") or "todavía no ha sido actualizado con el Manual 2026" in parser.text
        return ok and procedure_ok, {"modulo": module, "descargas": actual, "esperadas": expected, "nota_procedimientos": procedure_ok}

    add(f"regresion_{module}", module, module_check)


def run_edge(edge, profile, url):
    shutil.rmtree(profile, ignore_errors=True)
    command = [
        str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
        "--disable-extensions", "--disable-background-networking",
        f"--user-data-dir={profile}", "--virtual-time-budget=5000", "--dump-dom", url,
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        parser = Inspector()
        parser.feed(completed.stdout)
        stderr_lines = [line for line in completed.stderr.splitlines() if any(token in line for token in ("Uncaught", "SyntaxError", "ReferenceError", "TypeError"))]
        return completed, parser, stderr_lines
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def execute_suite(edge, transport, base):
    rows = []
    for index, scenario in enumerate(scenarios, 1):
        url = base + "#/" + scenario["route"]
        profile = CONTROLS / f".perfil_edge_5_{transport}_{index}"
        try:
            completed, parser, js_errors = run_edge(edge, profile, url)
            assertion_ok, detail = scenario["assertion"](parser)
            passed = (
                completed.returncode == 0
                and assertion_ok
                and not js_errors
                and "Error al cargar los datos" not in parser.text
                and len(parser.matching("a", "nav-item")) == 7
            )
            rows.append({
                "id": scenario["id"], "url": url, "resultado": "superado" if passed else "fallido",
                "detalle": detail, "errores_javascript": js_errors,
                "stderr": completed.stderr[-2000:] if not passed else "",
            })
        except Exception as error:
            rows.append({"id": scenario["id"], "url": url, "resultado": "fallido", "error": str(error)})
    return rows


def resolve_node_executable():
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        return None
    return subprocess.check_output([node, "-p", "process.execPath"], text=True, encoding="utf-8").strip()


edge = next((path for path in EDGE_CANDIDATES if path.is_file()), None)
server = None
report = {
    "navegador": str(edge) if edge else None,
    "metodo": "Microsoft Edge headless con DOM renderizado, rutas profundas directas y captura de errores JavaScript en stderr",
    "rutas_por_transporte": len(scenarios),
    "resultado_general": "fallido",
    "http": [],
    "file": [],
    "servidor_prueba_detenido": False,
    "perfiles_temporales_eliminados": False,
}
try:
    if not edge:
        raise RuntimeError("No se encontró Microsoft Edge")
    node_executable = resolve_node_executable()
    if not node_executable:
        raise RuntimeError("No se encontró Node.js")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    report["puerto_http_temporal"] = port
    server = subprocess.Popen(
        [node_executable, str(APP / "servidor.mjs"), "--host", "127.0.0.1", "--port", str(port)],
        cwd=APP, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
    )
    base_http = f"http://127.0.0.1:{port}/"
    for _ in range(60):
        if server.poll() is not None:
            raise RuntimeError("El servidor temporal terminó antes de aceptar conexiones")
        try:
            with urllib.request.urlopen(base_http, timeout=2) as response:
                body = response.read().decode("utf-8", errors="replace")
                if response.status == 200 and "js/modules/normativa.js" in body:
                    break
                raise RuntimeError("El puerto temporal no entrega la Aplicación Normativa Contable")
        except urllib.error.URLError:
            time.sleep(0.25)
    else:
        raise RuntimeError("El servidor temporal no respondió a tiempo")
    report["http"] = execute_suite(edge, "http", base_http)
    report["file"] = execute_suite(edge, "file", (APP / "index.html").as_uri())
    all_rows = report["http"] + report["file"]
    report["resultado_general"] = "superado" if len(all_rows) == len(scenarios) * 2 and all(row["resultado"] == "superado" for row in all_rows) else "fallido"
except Exception as error:
    report["error"] = str(error)
finally:
    if server is not None:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=10)
        report["servidor_prueba_detenido"] = server.poll() is not None
        report["servidor_returncode"] = server.returncode
    report["perfiles_temporales_eliminados"] = not list(CONTROLS.glob(".perfil_edge_5_*"))

report["resumen"] = {
    "http_superadas": sum(row["resultado"] == "superado" for row in report["http"]),
    "http_total": len(report["http"]),
    "file_superadas": sum(row["resultado"] == "superado" for row in report["file"]),
    "file_total": len(report["file"]),
}
if report["resultado_general"] != "superado" or not report["servidor_prueba_detenido"] or not report["perfiles_temporales_eliminados"]:
    report["resultado_general"] = "fallido"
output = CONTROLS / "navegador_normativa_guiada_5.json"
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], **report["resumen"], "servidor_detenido": report["servidor_prueba_detenido"], "perfiles_eliminados": report["perfiles_temporales_eliminados"]}, ensure_ascii=False))
raise SystemExit(0 if report["resultado_general"] == "superado" else 1)
