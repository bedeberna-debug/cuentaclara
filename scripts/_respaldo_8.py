# -*- coding: utf-8 -*-
"""Respaldo pre-8 de aplicacion_local con manifiesto de hashes."""
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aplicacion_local"
DEST = ROOT / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-29_pre_8_instrumentos_financieros"

if DEST.exists():
    shutil.rmtree(DEST)
shutil.copytree(APP, DEST)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


src = {p.relative_to(APP).as_posix(): sha256(p) for p in APP.rglob("*") if p.is_file()}
dst = {p.relative_to(DEST).as_posix(): sha256(p) for p in DEST.rglob("*") if p.is_file()}
diff = [k for k in src if src[k] != dst.get(k)] + [k for k in dst if k not in src]
print("archivos:", len(src), "diferencias:", len(diff), diff[:5])
manifest = {
    "respaldo": str(DEST),
    "archivos": len(src),
    "bytes": sum(p.stat().st_size for p in APP.rglob("*") if p.is_file()),
    "hashes": src,
}
(APP / "controles" / "pre_8_hashes.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print("manifiesto ok")
raise SystemExit(0 if not diff else 1)
