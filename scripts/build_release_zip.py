#!/usr/bin/env python3
"""Build maison3d.zip for a GitHub release.

The archive contains the files of custom_components/maison3d at its root
(not a custom_components/maison3d/ prefix). That is the layout HACS expects
when zip_release is enabled: it extracts the zip directly into
custom_components/maison3d/. __pycache__/ and *.pyc / *.pyo are excluded.

Usage:
    python3 scripts/build_release_zip.py
    python3 scripts/build_release_zip.py --output /tmp/maison3d.zip
    python3 scripts/build_release_zip.py --src custom_components/maison3d \\
        --output maison3d.zip --expect-version 2.16.3
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / "custom_components" / "maison3d"
DEFAULT_OUTPUT = ROOT / "maison3d.zip"


def should_skip(path: Path, rel: Path) -> bool:
    if not path.is_file():
        return True
    if "__pycache__" in rel.parts:
        return True
    if path.suffix in {".pyc", ".pyo"}:
        return True
    return False


def build_zip(src: Path, output: Path) -> list[str]:
    if not (src / "manifest.json").is_file() or not (src / "__init__.py").is_file():
        raise SystemExit(f"Source incomplète (manifest.json / __init__.py absents) : {src}")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    names: list[str] = []
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(src.rglob("*")):
            rel = path.relative_to(src)
            if should_skip(path, rel):
                continue
            arcname = rel.as_posix()
            zf.write(path, arcname)
            names.append(arcname)
    return names


def validate(output: Path, names: list[str], expect_version: str | None) -> None:
    required = ("manifest.json", "__init__.py")
    missing = [name for name in required if name not in names]
    if missing:
        raise SystemExit(f"Fichiers absents de la racine du zip : {', '.join(missing)}")
    prefixed = [name for name in names if name.startswith("custom_components/")]
    if prefixed:
        raise SystemExit(
            "Le zip ne doit pas contenir custom_components/… : HACS extrait "
            "directement dans custom_components/maison3d/."
        )
    compiled = [
        name
        for name in names
        if name.endswith((".pyc", ".pyo")) or "/__pycache__/" in f"/{name}/"
    ]
    if compiled:
        raise SystemExit(f"Le zip contient des fichiers compilés : {compiled[:5]}")
    with zipfile.ZipFile(output) as zf:
        manifest = json.loads(zf.read("manifest.json"))
    version = manifest.get("version")
    if not version:
        raise SystemExit("manifest.json du zip sans version")
    if expect_version and version != expect_version:
        raise SystemExit(
            f"manifest.json du zip ({version}) ne correspond pas à {expect_version}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--src",
        type=Path,
        default=DEFAULT_SRC,
        help="Dossier de l'intégration (défaut : custom_components/maison3d)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Chemin du zip (défaut : maison3d.zip à la racine du dépôt)",
    )
    parser.add_argument(
        "--expect-version",
        help="Si fourni, doit correspondre à manifest.json (ex. 2.16.3, sans le v)",
    )
    args = parser.parse_args(argv)
    src = args.src.resolve()
    output = args.output.resolve()
    names = build_zip(src, output)
    validate(output, names, args.expect_version)
    size = output.stat().st_size
    print(f"Archive : {output} — {len(names)} fichiers, {size} octets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
