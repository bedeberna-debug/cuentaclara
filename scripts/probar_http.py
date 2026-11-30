#!/usr/bin/env python3
"""Pruebas HTTP del servidor local temporal en 127.0.0.1:7100."""
import json
import urllib.error
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:7100"
CASES = [
    ("/", 200, "text/html"),
    ("/index.html", 200, "text/html"),
    ("/js/data.js", 200, "text/javascript"),
    ("/js/app.js", 200, "text/javascript"),
    ("/js/modules/normativa.js", 200, "text/javascript"),
    ("/js/modules/plan_publico.js", 200, "text/javascript"),
    ("/js/modules/plan_municipal.js", 200, "text/javascript"),
    ("/css/style.css", 200, "text/css"),
    ("/data/normativa.json", 200, "application/json"),
    ("/data/plan_publico.json", 200, "application/json"),
    ("/data/plan_municipal.json", 200, "application/json"),
    ("/data_sources/NICSP%202026.pdf", 200, "application/pdf"),
]
results = []
for route, expected_status, expected_mime in CASES:
    try:
        with urllib.request.urlopen(BASE + route, timeout=30) as response:
            body = response.read()
            status = response.status
            content_type = response.headers.get("Content-Type", "")
        passed = status == expected_status and expected_mime in content_type and len(body) > 0
        if route.endswith(".pdf"):
            passed = passed and body.startswith(b"%PDF")
        results.append({
            "ruta": route,
            "estado_http": status,
            "content_type": content_type,
            "bytes": len(body),
            "resultado": "superado" if passed else "fallido",
        })
    except Exception as error:
        results.append({"ruta": route, "resultado": "fallido", "error": str(error)})

for route, expected_status in (("/archivo-inexistente", 404), ("/..%2F..%2Ffuera.txt", 403), ("/..%5C..%5Cfuera.txt", 400)):
    try:
        with urllib.request.urlopen(BASE + route, timeout=10) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except Exception:
        status = None
    results.append({
        "ruta": route,
        "estado_http": status,
        "estado_esperado": expected_status,
        "resultado": "superado" if status == expected_status else "fallido",
    })

report = {
    "base": BASE,
    "resultado_general": "superado" if all(item["resultado"] == "superado" for item in results) else "fallido",
    "controles": results,
}
output = APP / "controles" / "http.json"
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "controles": len(results)}, ensure_ascii=False))
raise SystemExit(0 if report["resultado_general"] == "superado" else 1)
