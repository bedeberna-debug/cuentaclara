#!/usr/bin/env python3
"""Controles reproducibles de archivos, enlaces y evidencias del Anexo 4A."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
DATA = APP / "data"
CONTROLES = APP / "controles"
MANUAL_NAME = "Manual de Procedimientos Contables Para el Sector Público 2026.pdf"
EXPECTED_COUNTS = {"clasificador": 451, "publico": 1354, "municipal": 1294}
EXPECTED_SHEETS = {"clasificador": "Clasificador", "publico": "Plan activo 2027", "municipal": "Plan activo 2027"}
COLLECTIONS = ("procedimientos", "asientos_modelo", "notas_explicativas", "documentos_respaldo", "variantes_condicionales")
SPECIAL_930 = {
    "codigo_padre": "93",
    "codigo_padre_calculado": "93",
    "codigo_padre_publicado_verificado": "",
    "contenedor_documental_codigo": "9",
    "estado_jerarquia": "padre_calculado_no_publicado",
    "RUTA_JERARQUICA": "9.930",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def scalar_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def all_columns(rows: list[dict]) -> list[str]:
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    return columns


def is_code_column(column: str) -> bool:
    lowered = column.lower()
    return any(token in lowered for token in ("codigo", "código", "ruta", "segmentos")) or column in {"SUB.", "ITEM", "ASIG."}


def source_for_download(entry: dict) -> tuple[str, list[dict]] | None:
    module = entry["modulo"]
    if module == "clasificador" and entry["formato"] in {"XLSX", "CSV"}:
        return "clasificador", read_json(DATA / "clasificador.json")
    if module in {"plan-publico", "plan-municipal"} and entry["formato"] in {"XLSX", "CSV"}:
        sector = module.removeprefix("plan-")
        return sector, read_json(DATA / f"plan_{sector}.json")
    return None


def embedded_downloads() -> dict:
    prefix = "window.DATA_descargas = "
    with (APP / "js" / "data.js").open("r", encoding="utf-8") as stream:
        for line in stream:
            if line.startswith(prefix):
                return json.loads(line[len(prefix):].rstrip("\n")[:-1])
    raise RuntimeError("No se encontró DATA_descargas en js/data.js")


def main() -> int:
    CONTROLES.mkdir(exist_ok=True)
    checks: list[dict] = []
    details: dict = {}

    def check(identifier: str, condition: bool, detail: str) -> None:
        checks.append({"id": identifier, "resultado": "superado" if condition else "fallido", "detalle": detail})

    manifest = read_json(DATA / "descargas.json")
    entries = manifest.get("descargas", [])
    check("manifiesto_15_enlaces", len(entries) == 15 and manifest.get("anexo") == "4A", f"{len(entries)} enlaces declarados")

    file_results = []
    for entry in entries:
        relative = entry["ruta"]
        pure = PurePosixPath(relative)
        path = APP / pure
        expected_extension = "." + entry["formato"].lower()
        exists = path.is_file()
        raw = path.read_bytes() if exists else b""
        signature_ok = False
        if raw and path.suffix.lower() == expected_extension:
            if entry["formato"] == "PDF":
                signature_ok = raw.startswith(b"%PDF-")
            elif entry["formato"] == "XLSX":
                signature_ok = raw.startswith(b"PK\x03\x04")
                if signature_ok:
                    with ZipFile(path) as archive:
                        signature_ok = archive.testzip() is None and "[Content_Types].xml" in archive.namelist()
            elif entry["formato"] == "CSV":
                signature_ok = raw.startswith(b"\xef\xbb\xbf")
            elif entry["formato"] == "JSON":
                try:
                    json.loads(raw.decode("utf-8"))
                    signature_ok = True
                except (UnicodeDecodeError, json.JSONDecodeError):
                    signature_ok = False
        size = len(raw)
        digest = hashlib.sha256(raw).hexdigest() if raw else ""
        passed = (
            exists and not pure.is_absolute() and ".." not in pure.parts and size > 0 and signature_ok
            and size == entry["tamano_bytes"] and digest == entry["sha256"]
        )
        file_results.append({"modulo": entry["modulo"], "ruta": relative, "bytes": size, "sha256": digest, "firma_y_extension": signature_ok, "resultado": "superado" if passed else "fallido"})
    details["archivos"] = file_results
    check("archivos_existencia_firma_tamano_hash", all(item["resultado"] == "superado" for item in file_results), "15 enlaces resueltos; 13 rutas únicas; extensiones, firmas, tamaños y SHA-256 verificados")

    official_results = []
    for entry in entries:
        if entry["procedencia"] != "oficial":
            continue
        name = PurePosixPath(entry["ruta"]).name
        source = WORKSPACE / "fuentes_oficiales_2026" / name
        match = source.is_file() and sha256(source) == entry["sha256"]
        official_results.append({"ruta": entry["ruta"], "fuente": str(source), "coincide": match})
    canonical = APP / "descargas/normativa/base_normativa_canonica.json"
    canonical_source = WORKSPACE / "trabajo_reconstruccion/01_normativa/datos/base_estructurada.json"
    canonical_ok = canonical.read_bytes() == canonical_source.read_bytes()
    details["oficiales"] = official_results
    check("copias_oficiales_y_canonica", all(item["coincide"] for item in official_results) and len(official_results) == 5 and canonical_ok, "Cinco enlaces oficiales coinciden con las tres fuentes; la base de Normativa es copia byte por byte de base_estructurada.json")

    tabular_results = []
    for entry in entries:
        source_info = source_for_download(entry)
        if not source_info:
            continue
        dataset, source_rows = source_info
        path = APP / entry["ruta"]
        columns = all_columns(source_rows)
        expected_count = EXPECTED_COUNTS[dataset]
        row930_expected = next((row for row in source_rows if row.get("codigo") == "930"), None)
        if entry["formato"] == "XLSX":
            workbook = load_workbook(path, read_only=True, data_only=False)
            sheet_ok = workbook.sheetnames == [EXPECTED_SHEETS[dataset]]
            sheet = workbook[workbook.sheetnames[0]]
            matrix = list(sheet.iter_rows())
            headers = [cell.value for cell in matrix[0]]
            values_ok = len(matrix) == expected_count + 1 and headers == columns
            codes_ok = True
            formulas = 0
            special_ok = dataset == "clasificador"
            observed_930 = None
            for row_index, cells in enumerate(matrix[1:]):
                source_row = source_rows[row_index]
                for column_index, cell in enumerate(cells):
                    column = columns[column_index]
                    expected = source_row.get(column)
                    actual = cell.value
                    if cell.data_type == "f":
                        formulas += 1
                    if is_code_column(column):
                        if scalar_text(expected) != "" and (not isinstance(actual, str) or cell.number_format != "@"):
                            codes_ok = False
                        expected_value = scalar_text(expected)
                        actual_value = "" if actual is None else actual
                    else:
                        expected_value = expected
                        actual_value = "" if actual is None and expected == "" else actual
                    if isinstance(expected, (dict, list)):
                        expected_value = scalar_text(expected)
                    if actual_value != expected_value:
                        values_ok = False
                if source_row.get("codigo") == "930":
                    observed_930 = {column: cells[index].value for index, column in enumerate(columns)}
            if observed_930 is not None:
                normalized_930 = {key: ("" if value is None else value) for key, value in observed_930.items()}
                special_ok = all(normalized_930.get(key) == value for key, value in SPECIAL_930.items())
            passed = sheet_ok and values_ok and codes_ok and formulas == 0 and special_ok
            tabular_results.append({"ruta": entry["ruta"], "registros": len(matrix) - 1, "hojas": workbook.sheetnames, "encabezados_y_valores": values_ok, "codigos_como_texto": codes_ok, "formulas": formulas, "cuenta_930": special_ok, "resultado": "superado" if passed else "fallido"})
            workbook.close()
        else:
            raw = path.read_bytes()
            # Los textos fuente pueden contener LF/CR internos entre comillas;
            # solo los saltos que delimitan registros deben ser CRLF.
            in_quotes = False
            record_newlines_ok = True
            index = 3 if raw.startswith(b"\xef\xbb\xbf") else 0
            while index < len(raw):
                byte = raw[index]
                if byte == 34:
                    if in_quotes and index + 1 < len(raw) and raw[index + 1] == 34:
                        index += 2
                        continue
                    in_quotes = not in_quotes
                elif byte in (10, 13) and not in_quotes:
                    if raw[index:index + 2] != b"\r\n":
                        record_newlines_ok = False
                        break
                    index += 2
                    continue
                index += 1
            newline_ok = raw.startswith(b"\xef\xbb\xbf") and raw.endswith(b"\r\n") and record_newlines_ok and not in_quotes
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream, delimiter=",")
                rows = list(reader)
            headers = rows[0]
            values_ok = len(rows) == expected_count + 1 and headers == columns
            observed_930 = None
            for row_index, actual_row in enumerate(rows[1:]):
                source_row = source_rows[row_index]
                expected_row = [scalar_text(source_row.get(column)) for column in columns]
                if actual_row != expected_row:
                    values_ok = False
                if source_row.get("codigo") == "930":
                    observed_930 = dict(zip(headers, actual_row))
            special_ok = dataset == "clasificador" or (observed_930 is not None and all(observed_930.get(key) == value for key, value in SPECIAL_930.items()))
            passed = newline_ok and values_ok and special_ok
            tabular_results.append({"ruta": entry["ruta"], "registros": len(rows) - 1, "utf8_bom_crlf_coma": newline_ok, "encabezados_y_valores": values_ok, "cuenta_930": special_ok, "resultado": "superado" if passed else "fallido"})
    details["tabulares"] = tabular_results
    check("xlsx_conciliacion_completa", all(item["resultado"] == "superado" for item in tabular_results if item["ruta"].endswith(".xlsx")) and sum(item["ruta"].endswith(".xlsx") for item in tabular_results) == 3, "Tres XLSX: hoja única, encabezados, 451/1.354/1.294 filas, todos los valores, códigos de texto, cero fórmulas y excepción 930")
    check("csv_conciliacion_completa", all(item["resultado"] == "superado" for item in tabular_results if item["ruta"].endswith(".csv")) and sum(item["ruta"].endswith(".csv") for item in tabular_results) == 3, "Tres CSV: UTF-8 con BOM, CRLF, coma, encabezados y conciliación íntegra; excepción 930 conservada")

    procedure_results = []
    for sector in ("municipal", "publico"):
        package = read_json(APP / f"descargas/procedimientos/procedimientos_{sector}.json")
        expected_collections = {}
        expected_hashes = {}
        for name in COLLECTIONS:
            filename = f"procedimientos_{sector}.json" if name == "procedimientos" else f"proc_{sector}_{name}.json"
            expected_collections[name] = read_json(DATA / filename)
            expected_hashes[f"data/{filename}"] = sha256(DATA / filename)
        exact = package.get("colecciones") == expected_collections
        counts = package.get("manifiesto", {}).get("colecciones") == {name: len(rows) for name, rows in expected_collections.items()}
        hashes_ok = package.get("manifiesto", {}).get("fuentes_sha256") == expected_hashes
        procedure_results.append({"sector": sector, "conteos": {name: len(rows) for name, rows in expected_collections.items()}, "colecciones_exactas": exact, "conteos_manifiesto": counts, "hashes_fuente": hashes_ok})
    no_proc_xlsx = not list((APP / "descargas/procedimientos").glob("*.xlsx")) and not any(item["modulo"].startswith("procedimientos-") and item["formato"] == "XLSX" for item in entries)
    no_manual_link = manifest.get("manual_2026_disponible") is False and not any(MANUAL_NAME in item["ruta"] for item in entries)
    details["procedimientos"] = procedure_results
    check("procedimientos_cinco_colecciones", all(item["colecciones_exactas"] and item["conteos_manifiesto"] and item["hashes_fuente"] for item in procedure_results), "Municipal y Público reproducen exactamente las cinco colecciones y sus hashes fuente")
    check("formatos_no_generados_delimitados", no_proc_xlsx and no_manual_link, "Sin XLSX de Procedimientos para no aplanar relaciones anidadas; sin enlace al Manual 2026 ausente")

    embedded_ok = embedded_downloads() == manifest
    check("manifiesto_embebido", embedded_ok, "DATA_descargas reproduce exactamente data/descargas.json")
    before = read_json(CONTROLES / "pre_4A_hashes.json")
    preserved = {relative: path_hash == sha256(APP / relative) for relative, path_hash in before["fuentes_utilizadas"].items()}
    details["fuentes_preservadas"] = preserved
    check("fuentes_previas_sin_cambios", all(preserved.values()) and len(preserved) == 17, "Las 17 fuentes de datos y PDF registradas antes de 4A conservan sus hashes")

    syntax_results = []
    js_files = [APP / "js/app.js", APP / "js/data.js", *sorted((APP / "js/modules").glob("*.js"))]
    for path in js_files:
        completed = subprocess.run(["cmd.exe", "/d", "/c", "node.cmd", "--check", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        syntax_results.append({"archivo": str(path.relative_to(APP)).replace("\\", "/"), "codigo_salida": completed.returncode})
    check("sintaxis_javascript", all(item["codigo_salida"] == 0 for item in syntax_results), f"{len(syntax_results)} archivos JavaScript superaron node --check")

    integration = read_json(CONTROLES / "integracion_local.json") if (CONTROLES / "integracion_local.json").exists() else {}
    integration_ok = integration.get("resultado_controles_datos") == "superado" and len(integration.get("controles", [])) == 19 and all(item["resultado"] == "superado" for item in integration.get("controles", []))
    check("integracion_anterior_19_controles", integration_ok, "Los 19 controles anteriores de integración permanecen superados")

    evidence_specs = {
        "puerta_xlsx_4A": ("xlsx_4A.json", 3),
        "inspeccion_pdf_4A": ("pdf_4A.json", 1),
        "http_descargas_4A": ("http_4A.json", 15),
        "navegador_4A": ("navegador_4A.json", 7),
        "offline_4A": ("offline_4A.json", 7),
    }
    evidence_results = {}
    for identifier, (filename, expected_items) in evidence_specs.items():
        path = CONTROLES / filename
        evidence = read_json(path) if path.exists() else {}
        items = evidence.get("archivos", evidence.get("modulos", evidence.get("rutas", [])))
        hash_current = True
        if identifier in {"puerta_xlsx_4A", "inspeccion_pdf_4A"}:
            for item in items if isinstance(items, list) else []:
                relative = item.get("ruta")
                observed = item.get("sha256")
                if relative and observed:
                    hash_current = hash_current and (APP / relative).is_file() and sha256(APP / relative) == observed
        passed = evidence.get("resultado_general") == "superado" and len(items) >= expected_items and hash_current
        if identifier == "http_descargas_4A":
            passed = passed and evidence.get("servidor_prueba_detenido") is True
        evidence_results[identifier] = {"archivo": filename, "elementos": len(items), "hash_vigente": hash_current, "resultado": "superado" if passed else "fallido"}
        check(identifier, passed, f"Evidencia {filename}: resultado general superado, cobertura y vigencia comprobadas")
    details["evidencias"] = evidence_results

    all_ok = all(item["resultado"] == "superado" for item in checks)
    report = {
        "anexo": "4A",
        "estado": "descargas_4A_operativas_sin_actualizacion_documental_adicional" if all_ok else "descargas_4A_validacion_pendiente_o_fallida",
        "resultado_general": "superado" if all_ok else "fallido",
        "controles": checks,
        "detalles": details,
        "formatos_no_generados": {
            "procedimientos_xlsx": "No se generó: las fichas principales contienen colecciones relacionales anidadas; JSON evita aplanarlas o perder estructura.",
            "manual_2026_pdf": "No se generó ni enlazó: el archivo no existe en las fuentes disponibles del espacio.",
            "clasificador_pdf_oficial": "No se generó como oficial: no hay PDF oficial aportado; solo se ofrece una exportación de consulta rotulada como no oficial.",
            "planes_resultado_total": "No se ofrecen como descargas adicionales; solo se exportan los conjuntos activos."
        },
        "alcance": "Validación técnica local del Anexo 4A; no implica actualización documental, validación jurídica ni publicación externa."
    }
    output = CONTROLES / "descargas_4A.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"estado": report["estado"], "controles": len(checks), "fallidos": [item["id"] for item in checks if item["resultado"] == "fallido"]}, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
