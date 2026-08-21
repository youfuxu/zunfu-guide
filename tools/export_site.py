"""Assemble the public-only GitHub Pages artifact."""

from __future__ import annotations

import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "_site"
PUBLIC_DIRECTORIES = ("assets", "posts", "survey")
PUBLIC_ROOT_PATTERNS = ("*.html", "*.xml", "*.txt")


def main() -> int:
    # OUTPUT is deliberately fixed to a verified child of this repository so a
    # caller cannot accidentally turn this build cleanup into a broad deletion.
    if OUTPUT.resolve().parent != ROOT.resolve() or OUTPUT.name != "_site":
        raise SystemExit("Refusing to export outside the repository _site directory")
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir()

    for pattern in PUBLIC_ROOT_PATTERNS:
        for source in ROOT.glob(pattern):
            if source.is_file():
                shutil.copy2(source, OUTPUT / source.name)
    for directory in PUBLIC_DIRECTORIES:
        source = ROOT / directory
        if source.is_dir():
            shutil.copytree(source, OUTPUT / directory)
    cname = ROOT / "CNAME"
    if cname.is_file():
        shutil.copy2(cname, OUTPUT / cname.name)
    (OUTPUT / ".nojekyll").write_text("", encoding="utf-8")

    files = sum(1 for path in OUTPUT.rglob("*") if path.is_file())
    print(f"PUBLIC_SITE={OUTPUT}")
    print(f"PUBLIC_FILES={files}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
