#!/usr/bin/env python3
"""Comprueba index.html mediante file:// en Edge headless, sin servidor."""
import json
import shutil
import subprocess
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
edge = next((path for path in CANDIDATES if path.is_file()), None)
if not edge:
    report = {"resultado_general": "no_ejecutado", "detalle": "No se encontró Microsoft Edge"}
else:
    profile = APP / "controles" / ".perfil_edge_temporal"
    profile.parent.mkdir(exist_ok=True)
    shutil.rmtree(profile, ignore_errors=True)
    command = [
        str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
        "--disable-extensions", "--disable-background-networking",
        f"--user-data-dir={profile}", "--virtual-time-budget=5000", "--dump-dom",
        (APP / "index.html").as_uri(),
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        dom = completed.stdout
        checks = {
            "proceso_exitoso": completed.returncode == 0,
            "inicio_visible": "Herramienta de consulta de la normativa contable" in dom,
            "aplicacion_desplegada": 'id="app-layout" style="display: flex;"' in dom or 'id="app-layout" style="display:flex"' in dom,
            "sin_error_carga": "Error al cargar los datos" not in dom,
            "aviso_temporal": "aplicación obligatoria desde el 1 de enero de 2027" in dom,
            "datos_embebidos_referenciados": 'src="js/data.js?v=3"' in dom,
        }
        report = {
            "resultado_general": "superado" if all(checks.values()) else "fallido",
            "navegador": str(edge),
            "url": (APP / "index.html").as_uri(),
            "servidor_requerido": False,
            "controles": checks,
            "stderr": completed.stderr[-1000:] if completed.returncode != 0 else "",
        }
    except Exception as error:
        report = {"resultado_general": "fallido", "error": str(error)}
    finally:
        shutil.rmtree(profile, ignore_errors=True)

output = APP / "controles" / "offline.json"
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
raise SystemExit(0 if report["resultado_general"] == "superado" else 1)
