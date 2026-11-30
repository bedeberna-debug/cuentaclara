#!/usr/bin/env python3
"""Genera descargas locales del Anexo 4A y su manifiesto con hashes."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
DATA = APP / "data"
OUT = APP / "descargas"
MANUAL_NAME = "Manual de Procedimientos Contables Para el Sector Público 2026.pdf"
WARNING_MANUAL = "El contenido interactivo de Procedimientos todavía no ha sido actualizado con este Manual."


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def scalar_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def all_columns(rows: list[dict]) -> list[str]:
    columns = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    return columns


def is_code_column(column: str) -> bool:
    lowered = column.lower()
    return any(token in lowered for token in ("codigo", "código", "ruta", "segmentos")) or column in {"SUB.", "ITEM", "ASIG."}


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = all_columns(rows)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=",", lineterminator="\r\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([scalar_text(row.get(column)) for column in columns])


def write_xlsx(path: Path, rows: list[dict], sheet_name: str) -> None:
    from datetime import datetime
    from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

    path.parent.mkdir(parents=True, exist_ok=True)
    columns = all_columns(rows)
    workbook = Workbook()
    workbook.properties.created = datetime(2000, 1, 1)
    workbook.properties.modified = datetime(2000, 1, 1)
    sheet = workbook.active
    sheet.title = sheet_name
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "A2"
    header_fill = PatternFill("solid", fgColor="7F1D3F")
    for column_index, column in enumerate(columns, 1):
        cell = sheet.cell(row=1, column=column_index, value=column)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center")
    for row_index, row in enumerate(rows, 2):
        for column_index, column in enumerate(columns, 1):
            value = row.get(column)
            if isinstance(value, (dict, list)):
                value = scalar_text(value)
            cell = sheet.cell(row=row_index, column=column_index)
            if is_code_column(column):
                cell.value = scalar_text(value)
                cell.number_format = "@"
            elif value is None:
                cell.value = None
            else:
                cell.value = value
                if isinstance(value, str) and value.startswith("="):
                    cell.data_type = "s"
            cell.alignment = Alignment(vertical="top", wrap_text=False)
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{len(rows) + 1}"
    for index, column in enumerate(columns, 1):
        sampled = [len(str(column))] + [min(len(scalar_text(row.get(column))), 50) for row in rows[:100]]
        sheet.column_dimensions[get_column_letter(index)].width = min(max(max(sampled) + 2, 10), 52)
    workbook.save(path)

    # Normaliza las fechas ZIP y el metadato "modified" para repetición exacta.
    import re
    temporary = path.with_suffix(".normalizando.xlsx")
    with ZipFile(path, "r") as source, ZipFile(temporary, "w", compression=ZIP_DEFLATED) as target:
        for info in source.infolist():
            normalized = ZipInfo(info.filename, date_time=(1980, 1, 1, 0, 0, 0))
            normalized.compress_type = info.compress_type
            normalized.comment = info.comment
            normalized.extra = info.extra
            normalized.internal_attr = info.internal_attr
            normalized.external_attr = info.external_attr
            normalized.create_system = info.create_system
            content = source.read(info.filename)
            if info.filename == "docProps/core.xml":
                content = re.sub(
                    rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)",
                    rb"\g<1>2000-01-01T00:00:00Z\g<2>", content,
                )
            target.writestr(normalized, content)
    temporary.replace(path)


def make_clasificador_pdf(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    page_size = landscape(A4)
    document = SimpleDocTemplate(
        str(path), pagesize=page_size, invariant=1,
        leftMargin=1.1 * cm, rightMargin=1.1 * cm,
        topMargin=1.5 * cm, bottomMargin=1.3 * cm,
        title="Clasificador Presupuestario — Exportación de consulta",
        author="Aplicación Normativa Contable — prototipo local",
        subject="Exportación generada desde datos integrados; no es documento oficial",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Titulo", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.HexColor("#7F1D3F"), alignment=TA_CENTER, spaceAfter=6)
    warning_style = ParagraphStyle("Advertencia", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=colors.HexColor("#7F1D3F"), alignment=TA_CENTER, spaceAfter=8)
    body_style = ParagraphStyle("Celda", parent=styles["Normal"], fontName="Helvetica", fontSize=6.8, leading=8.4, textColor=colors.HexColor("#222222"))
    header_style = ParagraphStyle("Encabezado", parent=body_style, fontName="Helvetica-Bold", textColor=colors.HexColor("#FFFFFF"), alignment=TA_CENTER)

    def paragraph(value, style=body_style):
        return Paragraph(escape(scalar_text(value)).replace("\n", "<br/>"), style)

    story = [
        Paragraph("Clasificador Presupuestario", title_style),
        Paragraph("Exportación de consulta — no sustituye el documento oficial", warning_style),
        Paragraph(f"Conjunto: data/clasificador.json · {len(rows)} registros. Generado desde los datos de la aplicación; no tiene atribución de oficialidad.", warning_style),
        Spacer(1, 4),
    ]
    columns = ["RUTA_JERARQUICA", "SUB.", "ITEM", "ASIG.", "DENOMINACIÓN", "DETALLE", "VALIDACION"]
    table_data = [[paragraph(column, header_style) for column in columns]]
    for row in rows:
        table_data.append([paragraph(row.get(column)) for column in columns])
    table = Table(table_data, colWidths=[2.3 * cm, 1.0 * cm, 1.0 * cm, 1.0 * cm, 6.0 * cm, 12.2 * cm, 1.8 * cm], repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7F1D3F")),
        ("LINEABOVE", (0, 0), (-1, 0), 1, colors.HexColor("#7F1D3F")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#7F1D3F")),
        ("LINEBELOW", (0, -1), (-1, -1), 0.7, colors.HexColor("#7F1D3F")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F3F0")]),
    ]))
    story.append(table)

    def page_notice(canvas, doc):
        canvas.saveState()
        width, _ = page_size
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawCentredString(width / 2, 0.65 * cm, f"Exportación de consulta — no sustituye el documento oficial · Página {doc.page}")
        canvas.restoreState()

    from functools import partial
    from reportlab.pdfgen.canvas import Canvas
    document.build(story, onFirstPage=page_notice, onLaterPages=page_notice, canvasmaker=partial(Canvas, invariant=1))


def entry(module: str, label: str, relative: str, fmt: str, provenance: str, dataset: str, temporality: str, warnings: list[str] | None = None) -> dict:
    path = APP / relative
    return {
        "modulo": module,
        "etiqueta": label,
        "ruta": relative.replace("\\", "/"),
        "formato": fmt,
        "procedencia": provenance,
        "conjunto": dataset,
        "temporalidad": temporality,
        "tamano_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "advertencias": warnings or [],
    }


def generate_downloads() -> dict:
    OUT.mkdir(exist_ok=True)
    downloads = []

    canonical_target = OUT / "normativa" / "base_normativa_canonica.json"
    canonical_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos" / "base_estructurada.json", canonical_target)
    downloads.append(entry("normativa", "Documento oficial NICSP 2026", "data_sources/NICSP 2026.pdf", "PDF", "oficial", "Resolución N° 1 de 2026", "Aplicación obligatoria desde 2027-01-01"))
    downloads.append(entry("normativa", "Base canónica completa", "descargas/normativa/base_normativa_canonica.json", "JSON", "copia_canonica", "3.005 unidades, 186 referencias y temporalidad", "Aplicación obligatoria desde 2027-01-01", ["Conserva el estado corregido_acotado_sin_revalidacion_adicional"]))

    clasificador = read_json(DATA / "clasificador.json")
    class_xlsx = OUT / "clasificador" / "clasificador_presupuestario.xlsx"
    class_csv = OUT / "clasificador" / "clasificador_presupuestario.csv"
    class_pdf = OUT / "clasificador" / "clasificador_presupuestario_consulta.pdf"
    write_xlsx(class_xlsx, clasificador, "Clasificador")
    write_csv(class_csv, clasificador)
    make_clasificador_pdf(class_pdf, clasificador)
    class_warning = "Exportación generada desde data/clasificador.json; no es un documento oficial."
    downloads.extend([
        entry("clasificador", "Clasificador — datos estructurados", "descargas/clasificador/clasificador_presupuestario.xlsx", "XLSX", "exportacion_consulta", f"{len(clasificador)} registros de Clasificador", "Datos no actualizados por el Encargo 4", [class_warning]),
        entry("clasificador", "Clasificador — CSV UTF-8", "descargas/clasificador/clasificador_presupuestario.csv", "CSV", "exportacion_consulta", f"{len(clasificador)} registros de Clasificador", "Datos no actualizados por el Encargo 4", [class_warning]),
        entry("clasificador", "Clasificador — PDF de consulta (no oficial)", "descargas/clasificador/clasificador_presupuestario_consulta.pdf", "PDF", "exportacion_consulta", f"{len(clasificador)} registros de Clasificador", "Datos no actualizados por el Encargo 4", ["Exportación de consulta — no sustituye el documento oficial", "No se identificó un PDF oficial del Clasificador en las fuentes aportadas"]),
    ])

    for sector, expected in (("publico", 1354), ("municipal", 1294)):
        module = f"plan-{sector}"
        rows = read_json(DATA / f"plan_{sector}.json")
        if len(rows) != expected:
            raise RuntimeError(f"Conteo activo discrepante en {sector}: {len(rows)}")
        xlsx = OUT / "planes" / f"plan_{sector}_activo_2027.xlsx"
        csv_path = OUT / "planes" / f"plan_{sector}_activo_2027.csv"
        write_xlsx(xlsx, rows, "Plan activo 2027")
        write_csv(csv_path, rows)
        downloads.extend([
            entry(module, "Oficio N° 17.461 — documento oficial base", "data_sources/Oficio N° 17.461.pdf", "PDF", "oficial", "Fuente base de planes", "Aplicación obligatoria desde 2027-01-01"),
            entry(module, "Oficio CGR N° OF213259 — modificaciones oficiales", "data_sources/Oficio CGR N° OF213259.pdf", "PDF", "oficial", "Modificaciones de planes", "Aplicación obligatoria desde 2027-01-01"),
            entry(module, f"Plan {sector} activo 2027 — XLSX", f"descargas/planes/plan_{sector}_activo_2027.xlsx", "XLSX", "exportacion_consulta", f"{expected} cuentas activas; no incluye resultado total", "Aplicación obligatoria desde 2027-01-01", ["Exportación estructurada; no es un documento oficial"]),
            entry(module, f"Plan {sector} activo 2027 — CSV UTF-8", f"descargas/planes/plan_{sector}_activo_2027.csv", "CSV", "exportacion_consulta", f"{expected} cuentas activas; no incluye resultado total", "Aplicación obligatoria desde 2027-01-01", ["Exportación estructurada; no es un documento oficial"]),
        ])

    for sector in ("municipal", "publico"):
        collections = {
            "procedimientos": read_json(DATA / f"procedimientos_{sector}.json"),
            "asientos_modelo": read_json(DATA / f"proc_{sector}_asientos_modelo.json"),
            "notas_explicativas": read_json(DATA / f"proc_{sector}_notas_explicativas.json"),
            "documentos_respaldo": read_json(DATA / f"proc_{sector}_documentos_respaldo.json"),
            "variantes_condicionales": read_json(DATA / f"proc_{sector}_variantes_condicionales.json"),
        }
        source_hashes = {}
        for name in collections:
            source_name = f"procedimientos_{sector}.json" if name == "procedimientos" else f"proc_{sector}_{name}.json"
            source_hashes[f"data/{source_name}"] = sha256(DATA / source_name)
        package = {
            "sector": sector,
            "procedencia": "Datos efectivamente utilizados por el módulo; no actualizados con el Manual 2026",
            "advertencia": "El contenido interactivo de Procedimientos todavía no ha sido actualizado con el Manual de Procedimientos Contables Para el Sector Público 2026.",
            "manifiesto": {
                "colecciones": {name: len(rows) for name, rows in collections.items()},
                "fuentes_sha256": source_hashes,
                "estructura": "Colecciones separadas; relaciones y campos anidados conservados en JSON",
            },
            "colecciones": collections,
        }
        package_path = OUT / "procedimientos" / f"procedimientos_{sector}.json"
        write_json(package_path, package)
        downloads.append(entry(
            f"procedimientos-{sector}", f"Procedimientos {sector} — paquete JSON de cinco colecciones",
            f"descargas/procedimientos/procedimientos_{sector}.json", "JSON", "copia_canonica",
            ", ".join(f"{name}: {len(rows)}" for name, rows in collections.items()),
            "Contenido interactivo no actualizado con el Manual 2026",
            [package["advertencia"], "No se generó XLSX: las fichas principales contienen colecciones relacionales anidadas; el JSON evita aplanarlas o perder estructura"],
        ))

    manual_candidates = [WORKSPACE / MANUAL_NAME, WORKSPACE / "fuentes_oficiales_2026" / MANUAL_NAME]
    manual_source = next((path for path in manual_candidates if path.is_file()), None)
    if manual_source:
        manual_target = APP / "data_sources" / MANUAL_NAME
        shutil.copy2(manual_source, manual_target)
        for sector in ("municipal", "publico"):
            downloads.append(entry(
                f"procedimientos-{sector}", MANUAL_NAME.replace(".pdf", "") + " — documento de referencia 2026",
                f"data_sources/{MANUAL_NAME}", "PDF", "oficial", "Documento de referencia aportado por el usuario", "2026",
                [WARNING_MANUAL],
            ))

    manifest = {
        "anexo": "4A",
        "estado": "descargas_generadas",
        "manual_2026_disponible": manual_source is not None,
        "advertencias_generales": [
            "Las exportaciones XLSX, CSV, JSON y PDF de consulta no son documentos oficiales.",
            "No se identificó un PDF oficial del Clasificador en las fuentes aportadas.",
            "El contenido interactivo de Procedimientos no ha sido actualizado con el Manual 2026.",
        ],
        "descargas": downloads,
    }
    write_json(DATA / "descargas.json", manifest)
    return manifest


def update_embedded_manifest() -> None:
    """Actualiza data.js cuando este generador se ejecuta de forma independiente."""
    data_js = APP / "js" / "data.js"
    manifest = read_json(DATA / "descargas.json")
    assignment = "window.DATA_descargas = " + json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + ";"
    lines = [line for line in data_js.read_text(encoding="utf-8").splitlines() if not line.startswith("window.DATA_descargas = ")]
    insert_at = next((index + 1 for index, line in enumerate(lines) if line.startswith("window.DATA_normativa_search = ")), 1)
    lines.insert(insert_at, assignment)
    data_js.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    result = generate_downloads()
    update_embedded_manifest()
    print(json.dumps({
        "resultado": "descargas_generadas",
        "archivos": len(result["descargas"]),
        "manual_2026_disponible": result["manual_2026_disponible"],
    }, ensure_ascii=False, indent=2))
