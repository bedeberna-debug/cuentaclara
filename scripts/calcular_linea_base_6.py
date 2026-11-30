#!/usr/bin/env python3
"""Recalcula la línea base de vínculos de cuentas citadas en Procedimientos.

Clasifica cada cita (instancia Cuenta_Debe/Cuenta_Haber por línea de asiento):
  - exacta            : la cita coincide literalmente con una clave del lookup activo
  - normalizada       : sin coincidencia exacta; la clave normalizada (sin separadores
                        de presentación: espacios y puntos) conduce a una única cuenta activa
  - ambigua           : la clave normalizada conduce a más de una cuenta activa
  - inactiva/no_encontrada: sin cuenta activa; se distingue contra el resultado total

No modifica datos; solo lee y reporta.
"""
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DATA = APP / "data"

SEP_RE = re.compile(r"[.\s]+")


def normalizar(codigo):
    """Elimina separadores de presentación (espacios y puntos). Cadenas como texto."""
    return SEP_RE.sub("", str(codigo).strip())


def es_numerica_normalizable(codigo):
    limpio = str(codigo).strip()
    return bool(limpio) and re.fullmatch(r"[0-9.\s]+", limpio) is not None


def citas_por_sector(archivo_proc):
    proc = json.loads((DATA / archivo_proc).read_text(encoding="utf-8"))
    citas = []
    for p in proc:
        for a in p.get("asientos_modelo") or []:
            for campo in ("Cuenta_Debe", "Cuenta_Haber"):
                valor = a.get(campo) or ""
                for cita in str(valor).split(";"):
                    for sub in cita.split(","):
                        sub = sub.strip()
                        if sub:
                            citas.append(sub)
    return citas


def indice_normalizado(lookup):
    idx = {}
    for clave in lookup.keys():
        idx.setdefault(normalizar(clave), []).append(clave)
    return idx


def codigos_resultado_total(archivo_plan, niveles):
    plan = json.loads((DATA / archivo_plan).read_text(encoding="utf-8"))
    codigos = set()
    for fila in plan:
        for nivel in niveles:
            v = fila.get(f"{nivel}_COD")
            if v is not None and str(v).strip():
                codigos.add(normalizar(v))
        ruta = fila.get("RUTA_JERARQUICA") or fila.get("ruta_jerarquica") or ""
        for parte in str(ruta).split("."):
            if parte.strip():
                codigos.add(normalizar(parte))
    return codigos


SECTORES = {
    "municipal": {
        "proc": "procedimientos_municipal.json",
        "lookup": "lookup_municipal.json",
        "plan": "plan_municipal.json",
        "niveles": ["TITULO", "GRUPO", "SUBGRUPO", "N1", "N2", "N3", "N4", "N5"],
    },
    "publico": {
        "proc": "procedimientos_publico.json",
        "lookup": "lookup_publico.json",
        "plan": "plan_publico.json",
        "niveles": ["TITULO", "GRUPO", "SUBGRUPO", "N1", "N2", "N3"],
    },
}

TABLA_REFERENCIA = {  # línea base declarada en el encargo, para contraste
    "municipal": {"total": 2116, "exactas": 168, "normalizadas": 1938, "sin_activa": 10, "ambiguas": 0},
    "publico": {"total": 1710, "exactas": 127, "normalizadas": 1553, "sin_activa": 30, "ambiguas": 0},
}


def main():
    resultado = {"algoritmo": "linea_base_vinculos", "sectores": {}}
    for sector, cfg in SECTORES.items():
        lookup = json.loads((DATA / cfg["lookup"]).read_text(encoding="utf-8"))
        idx = indice_normalizado(lookup)
        total_plan = codigos_resultado_total(cfg["plan"], cfg["niveles"])
        citas = citas_por_sector(cfg["proc"])

        conteo = {"exactas": 0, "normalizadas": 0, "ambiguas": 0,
                  "inactiva_en_plan_2027": 0, "no_encontrada": 0}
        pendientes = {}
        ambiguedades = {}
        unicas_norm = set()

        for cita in citas:
            if cita in lookup:
                conteo["exactas"] += 1
                continue
            if not es_numerica_normalizable(cita):
                conteo["no_encontrada"] += 1
                pendientes.setdefault(cita, "no_numerica_sin_validacion")
                continue
            norm = normalizar(cita)
            destinos = idx.get(norm, [])
            if len(destinos) == 1:
                conteo["normalizadas"] += 1
                unicas_norm.add(cita)
            elif len(destinos) > 1:
                conteo["ambiguas"] += 1
                ambiguedades[cita] = destinos
            else:
                if norm in total_plan:
                    conteo["inactiva_en_plan_2027"] += 1
                    pendientes.setdefault(cita, "inactiva_en_plan_2027")
                else:
                    conteo["no_encontrada"] += 1
                    pendientes.setdefault(cita, "no_encontrada")

        referencia = TABLA_REFERENCIA[sector]
        sin_activa = conteo["inactiva_en_plan_2027"] + conteo["no_encontrada"]
        resultado["sectores"][sector] = {
            "citas_totales": len(citas),
            "exactas": conteo["exactas"],
            "normalizadas_unicas_instancias": conteo["normalizadas"],
            "normalizadas_unicas_codigos_distintos": len(unicas_norm),
            "ambiguas": conteo["ambiguas"],
            "sin_cuenta_activa": sin_activa,
            "inactiva_en_plan_2027": conteo["inactiva_en_plan_2027"],
            "no_encontrada": conteo["no_encontrada"],
            "referencia_encargo": referencia,
            "coincide_con_referencia": (
                len(citas) == referencia["total"]
                and conteo["exactas"] == referencia["exactas"]
                and conteo["normalizadas"] == referencia["normalizadas"]
                and sin_activa == referencia["sin_activa"]
                and conteo["ambiguas"] == referencia["ambiguas"]
            ),
            "pendientes_detalle": pendientes,
            "ambiguedades_detalle": ambiguedades,
        }
        print(f"[{sector}] total={len(citas)} exactas={conteo['exactas']} "
              f"normalizadas={conteo['normalizadas']} ambiguas={conteo['ambiguas']} "
              f"inactiva={conteo['inactiva_en_plan_2027']} no_encontrada={conteo['no_encontrada']}")

    out = APP / "controles" / "linea_base_vinculos_6.json"
    out.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print("escrito:", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
