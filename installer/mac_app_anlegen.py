"""Legt unter macOS ein kleines Programm (.app) an, das einen Starter aus ~/.local/bin aufruft.
Benutzen beide Mac-Installer, mit dem Python der App (braucht Pillow fuer das Symbol):

  python mac_app_anlegen.py ZIEL.app KENNUNG VERSION STARTER ICON.png LOGDATEI

Ein vorhandenes Programm wird nur ersetzt, wenn es dieselbe Kennung hat.
"""
import plistlib
import shlex
import shutil
import sys
from pathlib import Path

START = """#!/bin/bash
# {name}, angelegt vom Installer. Ausgaben und Fehler stehen in der Logdatei.
mkdir -p {logordner}
exec {starter} >{log} 2>&1
"""


def kennung_von(app):
    try:
        return plistlib.loads((app / "Contents" / "Info.plist").read_bytes()).get("CFBundleIdentifier")
    except Exception:
        return None


def anlegen(app, kennung, version, starter, icon, log):
    if app.exists() and kennung_von(app) != kennung:
        sys.exit(f"{app} gibt es schon und stammt nicht von diesem Installer. Bitte umbenennen oder verschieben.")
    neu = app.with_name(app.name + ".neu")
    shutil.rmtree(neu, ignore_errors=True)
    (neu / "Contents" / "MacOS").mkdir(parents=True)
    (neu / "Contents" / "Resources").mkdir()
    zugriff = "Die Lernapp speichert den Lernfortschritt in Dokumente/MST_Lernapp und liest Dateien, die du importierst."
    info = {
        "CFBundleName": app.stem,
        "CFBundleDisplayName": app.stem,
        "CFBundleIdentifier": kennung,
        "CFBundleVersion": version,
        "CFBundleShortVersionString": version,
        "CFBundlePackageType": "APPL",
        "CFBundleExecutable": "start",
        "NSHighResolutionCapable": True,
        # Der Starter ist ein Skript: ohne diese Angabe koennte macOS Rosetta verlangen
        "LSArchitecturePriority": ["arm64", "x86_64"],
        "NSDocumentsFolderUsageDescription": zugriff,
        "NSDownloadsFolderUsageDescription": zugriff,
        "NSDesktopFolderUsageDescription": zugriff,
    }
    try:
        from PIL import Image
        with Image.open(icon) as bild:
            bild.convert("RGBA").resize((1024, 1024)).save(neu / "Contents" / "Resources" / "icon.icns")
        info["CFBundleIconFile"] = "icon"
    except Exception as e:
        print(f"  Hinweis: Symbol nicht erstellt ({e})")
    (neu / "Contents" / "Info.plist").write_bytes(plistlib.dumps(info))
    start = neu / "Contents" / "MacOS" / "start"
    start.write_text(START.format(name=app.stem, starter=shlex.quote(str(starter)), log=shlex.quote(str(log)),
                                  logordner=shlex.quote(str(log.parent))), encoding="utf-8")
    start.chmod(0o755)
    if app.exists():
        shutil.rmtree(app)
    neu.rename(app)


if __name__ == "__main__":
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    ziel, kennung, version, starter, icon, log = sys.argv[1:]
    anlegen(Path(ziel), kennung, version, Path(starter), Path(icon), Path(log))
