#!/usr/bin/env python3
"""Prueba por HTTP las 15 descargas 4A y las rutas principales existentes."""
import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:7100"
MIME = {
    "PDF": "application/pdf",
    "JSON": "application/json",
    "XLSX": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "CSV": "text/csv",
}
manifest = json.loads((APP / "data/descargas.json").read_text(encoding="utf-8"))
results = []
for entry in manifest["descargas"]:
    route = "/" + urllib.parse.quote(entry["ruta"], safe="/")
    try:
        with urllib.request.urlopen(BASE + route, timeout=60) as response:
            body = response.read()
            status = response.status
            content_type = response.headers.get("Content-Type", "")
        digest = hashlib.sha256(body).hexdigest()
        passed = (
            status == 200 and MIME[entry["formato"]] in content_type
            and len(body) == entry["tamano_bytes"] and digest == entry["sha256"]
        )
        results.append({
            "modulo": entry["modulo"], "ruta": entry["ruta"], "url": BASE + route,
            "estado_http": status, "content_type": content_type, "bytes": len(body),
            "sha256": digest, "resultado": "superado" if passed else "fallido",
        })
    except Exception as error:
        results.append({"modulo": entry["modulo"], "ruta": entry["ruta"], "url": BASE + route, "resultado": "fallido", "error": str(error)})

main_routes = [
    ("/", "text/html"), ("/index.html", "text/html"),
    ("/js/data.js", "text/javascript"), ("/js/app.js", "text/javascript"),
    ("/js/modules/normativa.js", "text/javascript"),
    ("/js/modules/clasificador.js", "text/javascript"),
    ("/js/modules/plan_publico.js", "text/javascript"),
    ("/js/modules/plan_municipal.js", "text/javascript"),
    ("/js/modules/procedimientos_municipal.js", "text/javascript"),
    ("/js/modules/procedimientos_publico.js", "text/javascript"),
    ("/css/style.css", "text/css"),
    ("/data/descargas.json", "application/json"),
    ("/data/normativa.json", "application/json"),
    ("/data/clasificador.json", "application/json"),
    ("/data/plan_publico.json", "application/json"),
    ("/data/plan_municipal.json", "application/json"),
    ("/data/procedimientos_municipal.json", "application/json"),
    ("/data/procedimientos_publico.json", "application/json"),
]
route_results = []
for route, expected_mime in main_routes:
    try:
        with urllib.request.urlopen(BASE + route, timeout=60) as response:
            body = response.read()
            status = response.status
            content_type = response.headers.get("Content-Type", "")
        passed = status == 200 and expected_mime in content_type and len(body) > 0
        route_results.append({"ruta": route, "estado_http": status, "content_type": content_type, "bytes": len(body), "resultado": "superado" if passed else "fallido"})
    except Exception as error:
        route_results.append({"ruta": route, "resultado": "fallido", "error": str(error)})

for route, expected_status in (("/archivo-inexistente", 404), ("/..%2F..%2Ffuera.txt", 403), ("/..%5C..%5Cfuera.txt", 400)):
    try:
        with urllib.request.urlopen(BASE + route, timeout=10) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except Exception:
        status = None
    route_results.append({"ruta": route, "estado_http": status, "estado_esperado": expected_status, "resultado": "superado" if status == expected_status else "fallido"})

all_results = results + route_results
report = {
    "base": BASE,
    "resultado_general": "superado" if all(item["resultado"] == "superado" for item in all_results) else "fallido",
    "archivos": results,
    "rutas_principales": route_results,
    "servidor_iniciado_por_este_script": False,
    "servidor_prueba_detenido": False,
}
output = APP / "controles/http_4A.json"
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "descargas": len(results), "rutas_principales": len(route_results)}, ensure_ascii=False))
raise SystemExit(0 if report["resultado_general"] == "superado" else 1)
