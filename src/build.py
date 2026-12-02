#!/usr/bin/env python3
"""Package the icon packs as double-clickable .streamDeckIconPack files.

Usage:  python3 src/build.py            # default (graphite) pack + every colour theme
        python3 src/build.py graphite   # only some themes

Output: dist/Car-Mechanic-Icons-Graphite.streamDeckIconPack (default)
        dist/Car-Mechanic-Icons-Theme-<Name>.streamDeckIconPack

The default theme is named so it sorts first in GitHub release assets
(GitHub always lists them alphabetically).

The default pack is packaged from the repository as it is. Each colour theme
is generated into a temporary folder, with its own pack ID and name so that
several themes can be installed side by side.
Elgato's official packaging tool, Icon Pack Man, produces the same kind of file:
use it instead if Stream Deck refuses one of these.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
sys.path.insert(0, SRC)
import generate  # noqa: E402
import previews  # noqa: E402

FILES = ["manifest.json", "icons.json", "icon.png", "license.txt"]
DIRS = ["icons", "previews"]


def package(pack_dir, pack_id, out_name):
    out_dir = os.path.join(ROOT, "dist")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, out_name)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            z.write(os.path.join(pack_dir, f), f"{pack_id}/{f}")
        for d in DIRS:
            for name in sorted(os.listdir(os.path.join(pack_dir, d))):
                z.write(os.path.join(pack_dir, d, name), f"{pack_id}/{d}/{name}")
    print(f"Built dist/{out_name} ({os.path.getsize(out) // 1024} KB)")


def build_theme(theme):
    if theme == "graphite":
        package(ROOT, "com.tiroxe.carmechanic.sdIconPack", "Car-Mechanic-Icons-Graphite.streamDeckIconPack")
        return
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, os.path.join(SRC, "generate.py"),
                        "--theme", theme, "--out", tmp], check=True)
        shutil.copy(os.path.join(ROOT, "license.txt"), tmp)
        manifest = json.load(open(os.path.join(ROOT, "manifest.json")))
        manifest["Name"] = f"{manifest['Name']} ({theme.capitalize()})"
        with open(os.path.join(tmp, "manifest.json"), "w") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        previews.main(tmp)
        pack_id = f"com.tiroxe.carmechanic.{theme}"
        package(tmp, pack_id + ".sdIconPack",
                f"Car-Mechanic-Icons-Theme-{theme.capitalize()}.streamDeckIconPack")


def main():
    themes = sys.argv[1:] or list(generate.THEMES)
    for theme in themes:
        build_theme(theme)


if __name__ == "__main__":
    main()
