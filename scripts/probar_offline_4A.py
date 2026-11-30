#!/usr/bin/env python3
"""Comprueba los siete menús y sus archivos mediante file:// en Edge headless."""
import html.parser
import json
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CONTROLES = APP / "controles"
CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
MODULES = ["normativa", "clasificador", "plan-publico", "plan-municipal", "procedimientos-municipal", "procedimientos-publico"]


class DownloadParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.details = 0
        self.summaries = 0
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        if tag == "details" and "downloads-menu" in classes:
            self.details += 1
        elif tag == "summary" and "downloads-summary" in classes:
            self.summaries += 1
        elif tag == "a" and values.get("data-download-path"):
            self.links.append(values)


manifest = json.loads((APP / "data/descargas.json").read_text(encoding="utf-8"))
edge = next((path for path in CANDIDATES if path.is_file()), None)
module_results = []
if not edge:
    report = {"resultado_general": "fallido", "error": "No se encontró Microsoft Edge", "modulos": []}
else:
    for index, module in enumerate(MODULES, 1):
        profile = CONTROLES / f".perfil_edge_4A_{index}"
        shutil.rmtree(profile, ignore_errors=True)
        url = (APP / "index.html").as_uri() + f"#/{module}"
        command = [
            str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
            "--disable-extensions", "--disable-background-networking",
            f"--user-data-dir={profile}", "--virtual-time-budget=7000", "--dump-dom", url,
        ]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            parser = DownloadParser()
            parser.feed(completed.stdout)
            expected = [item for item in manifest["descargas"] if item["modulo"] == module]
            link_results = []
            for item in expected:
                link = next((values for values in parser.links if values.get("data-download-path") == item["ruta"]), None)
                local_ok = False
                resolved = None
                if link:
                    resolved = urllib.parse.urljoin(url, link.get("href", ""))
                    try:
                        with urllib.request.urlopen(resolved, timeout=15) as response:
                            prefix = response.read(16)
                        local_ok = resolved.startswith("file:") and bool(prefix)
                    except Exception:
                        local_ok = False
                passed = bool(link and link.get("download") is not None and local_ok)
                link_results.append({"ruta": item["ruta"], "resuelve_a": resolved, "archivo_local_legible": local_ok, "atributo_download": bool(link and link.get("download") is not None), "resultado": "superado" if passed else "fallido"})
            labels_ok = all(label in completed.stdout for item in expected for label in [item["etiqueta"]])
            procedure_note = not module.startswith("procedimientos-") or (
                "todavía no ha sido actualizado con el Manual 2026" in completed.stdout
                and "El archivo del Manual no está disponible" in completed.stdout
            )
            passed = (
                completed.returncode == 0 and parser.details == 1 and parser.summaries == 1
                and len(parser.links) == len(expected) and all(item["resultado"] == "superado" for item in link_results)
                and labels_ok and procedure_note and "Error al cargar los datos" not in completed.stdout
            )
            module_results.append({"ruta": module, "url": url, "menu_details_summary": parser.details == 1 and parser.summaries == 1, "enlaces": len(parser.links), "esperados": len(expected), "etiquetas": labels_ok, "nota_procedimientos": procedure_note, "archivos": link_results, "resultado": "superado" if passed else "fallido"})
        except Exception as error:
            module_results.append({"ruta": module, "url": url, "resultado": "fallido", "error": str(error), "archivos": []})
        finally:
            shutil.rmtree(profile, ignore_errors=True)
    report = {
        "resultado_general": "superado" if len(module_results) == 6 and all(item["resultado"] == "superado" for item in module_results) else "fallido",
        "navegador": str(edge),
        "metodo": "Edge headless; index.html por file://; seis módulos con descargas más Inicio",
        "servidor_requerido": False,
        "modulos": module_results,
        "perfiles_temporales_eliminados": not list(CONTROLES.glob(".perfil_edge_4A_*")),
    }
    # Inicio se comprueba también, sin descargas, para cubrir las siete rutas.
    home_profile = CONTROLES / ".perfil_edge_4A_home"
    shutil.rmtree(home_profile, ignore_errors=True)
    home_url = (APP / "index.html").as_uri() + "#/home"
    try:
        completed = subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-background-networking", f"--user-data-dir={home_profile}", "--virtual-time-budget=5000", "--dump-dom", home_url], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        home_ok = completed.returncode == 0 and "Herramienta de consulta de la normativa contable" in completed.stdout and "Error al cargar los datos" not in completed.stdout
        report["modulos"].append({"ruta": "home", "url": home_url, "archivos": [], "resultado": "superado" if home_ok else "fallido"})
    except Exception as error:
        report["modulos"].append({"ruta": "home", "url": home_url, "archivos": [], "resultado": "fallido", "error": str(error)})
    finally:
        shutil.rmtree(home_profile, ignore_errors=True)
    report["resultado_general"] = "superado" if len(report["modulos"]) == 7 and all(item["resultado"] == "superado" for item in report["modulos"]) else "fallido"
    report["perfiles_temporales_eliminados"] = not list(CONTROLES.glob(".perfil_edge_4A_*"))

output = CONTROLES / "offline_4A.json"
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "rutas": len(report.get("modulos", [])), "perfiles_eliminados": report.get("perfiles_temporales_eliminados")}, ensure_ascii=False))
raise SystemExit(0 if report["resultado_general"] == "superado" and report.get("perfiles_temporales_eliminados") else 1)
