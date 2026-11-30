#!/usr/bin/env python3
"""Ejecuta la puerta recalc/verify para los tres XLSX definitivos de 4A."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
TOOL = Path("C:/Users/bsilq/AppData/Roaming/kimi-desktop/daimon-share/daimon/runtime/kimi-code/home/plugins/managed/kimi-excel/skills/kimi-excel/scripts/xlsx_tools.py")
FILES = [
    "descargas/clasificador/clasificador_presupuestario.xlsx",
    "descargas/planes/plan_publico_activo_2027.xlsx",
    "descargas/planes/plan_municipal_activo_2027.xlsx",
]


def parse_output(completed):
    text = completed.stdout.strip()
    for candidate in (text, text.splitlines()[-1] if text else ""):
        try:
            return json.loads(candidate)
        except (json.JSONDecodeError, IndexError):
            pass
    return {"salida": text[-4000:], "stderr": completed.stderr[-2000:], "codigo_salida": completed.returncode}


results = []
for relative in FILES:
    import shutil
    path = APP / relative
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    gate_input = path.with_name(path.stem + "_gate_input.xlsx")
    shutil.copy2(path, gate_input)
    recalc = subprocess.run([sys.executable, str(TOOL), "recalc", str(gate_input)], cwd=APP, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    verify = subprocess.run([sys.executable, str(TOOL), "verify", str(path)], cwd=APP, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    after = hashlib.sha256(path.read_bytes()).hexdigest()
    recalc_data = parse_output(recalc)
    verify_data = parse_output(verify)
    recalc_ok = recalc.returncode == 0 and recalc_data.get("status", recalc_data.get("resultado")) in {"success", "superado", "ok"}
    verify_ok = verify.returncode == 0 and verify_data.get("status", verify_data.get("resultado")) in {"pass", "success", "superado", "ok"} and verify_data.get("error_count", 0) == 0
    results.append({
        "ruta": relative,
        "sha256": after,
        "original_sin_modificar": before == after,
        "recalc": recalc_data,
        "verify": verify_data,
        "resultado": "superado" if recalc_ok and verify_ok and before == after else "fallido",
    })
    gate_input.unlink(missing_ok=True)
    gate_input.with_name(gate_input.stem + "_recalc_verify.xlsx").unlink(missing_ok=True)
    path.with_name(path.stem + "_recalc_verify.xlsx").unlink(missing_ok=True)

report = {
    "resultado_general": "superado" if all(item["resultado"] == "superado" for item in results) else "fallido",
    "archivos": results,
    "copias_auxiliares_eliminadas": not list((APP / "descargas").rglob("*_recalc_verify.xlsx")),
}
output = APP / "controles/xlsx_4A.json"
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "archivos": len(results), "copias_auxiliares_eliminadas": report["copias_auxiliares_eliminadas"]}, ensure_ascii=False))
raise SystemExit(0 if report["resultado_general"] == "superado" and report["copias_auxiliares_eliminadas"] else 1)
