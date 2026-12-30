"""Baut die Pakete zum Weitergeben in den Ordner dist/ des Repositorys:

  MSTModloader-<version>-Windows.zip   Loader + Windows-Installer (ohne Mods, ohne AGENTS.md)
  MSTModloader-<version>-Linux.zip     Loader + Linux-Installer   (ohne Mods, ohne AGENTS.md)
  MSTModloader-<version>-Mac.zip       Loader + Mac-Installer     (ohne Mods, ohne AGENTS.md)
  MST-Lernapp-Linux-<version>.zip      Installer fuer die App selbst unter Linux (aus der eigenen APK)
  MST-Lernapp-Mac-<version>.zip        Installer fuer die App selbst unter macOS (aus der eigenen APK)
  <mod>-<version>.zip                  je Mod ein Paket (Standard: teilpunktemod, keyboardonly und betterstatistics), zum Entpacken nach mods/

  python3 installer/pakete_bauen.py                 alles bauen
  python3 installer/pakete_bauen.py loader          nur die drei Loader-Pakete
  python3 installer/pakete_bauen.py app-linux       nur den App-Installer fuer Linux
  python3 installer/pakete_bauen.py app-mac         nur den App-Installer fuer macOS
  python3 installer/pakete_bauen.py teilpunktemod   nur bestimmte Mods (mehrere moeglich, kombinierbar)
"""
import ast
import sys
import zipfile
from pathlib import Path

ML = Path(__file__).resolve().parent.parent            # .../MSTModloader
AUSGABE = ML / "dist"

GEMEINSAM = [
    "MSTModloader.py",
    "LICENSE",
    "README.md",
    "DOKUMENTATION.md",
    "installer/mst_exe_entpacken.py",
    "mods/_vorlage/mod.py",
]
PLATTFORMEN = {
    "Windows": GEMEINSAM + ["Windows_installieren.bat", "installer/install_windows.ps1"],
    "Linux": GEMEINSAM + ["Linux_installieren.sh"],
    "Mac": GEMEINSAM + ["Mac_installieren.sh", "installer/mac_app_anlegen.py"],
}
# App-Installer: Ordner mit dem Installer (und INSTALLER_VERSION), Dateien relativ zum Repository
APP_INSTALLER = {
    "Linux": ("app-installer-linux", ["app-installer-linux/MST-Lernapp_installieren.sh",
                                      "app-installer-linux/requirements.txt", "app-installer-linux/LIESMICH.md", "LICENSE"]),
    "Mac": ("app-installer-mac", ["app-installer-mac/MST-Lernapp_installieren.sh", "app-installer-linux/requirements.txt",
                                  "app-installer-mac/LIESMICH.md", "app-installer-mac/mac_dateidialog.py",
                                  "installer/mac_app_anlegen.py", "LICENSE"]),
}
CRLF = {".bat", ".ps1"}                 # Windows-Skripte mit Windows-Zeilenenden
AUSFUEHRBAR = {".sh"}
IGNORIEREN = {"__pycache__", ".DS_Store"}


def _konstante(datei, name):
    for node in ast.parse(datei.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name:
            return node.value.value
    return "0"


def _schreibe(z, pfad: Path, arcname: str):
    info = zipfile.ZipInfo(arcname, date_time=(2026, 12, 28, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    daten = pfad.read_bytes()
    if pfad.suffix in CRLF:
        daten = daten.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    modus = 0o755 if pfad.suffix in AUSFUEHRBAR else 0o644
    info.external_attr = (0o100000 | modus) << 16
    z.writestr(info, daten)


def loader_pakete():
    version = _konstante(ML / "MSTModloader.py", "LOADER_VERSION")
    ziele = []
    for plattform, dateien in PLATTFORMEN.items():
        ziel = AUSGABE / f"MSTModloader-{version}-{plattform}.zip"
        with zipfile.ZipFile(ziel, "w") as z:
            for rel in dateien:
                _schreibe(z, ML / rel, f"MSTModloader/{rel}")
        ziele.append(ziel)
    return ziele


def app_paket(plattform):
    ordner, dateien = APP_INSTALLER[plattform]
    version = _konstante_sh(ML / ordner / "MST-Lernapp_installieren.sh", "INSTALLER_VERSION")
    ziel = AUSGABE / f"MST-Lernapp-{plattform}-{version}.zip"
    with zipfile.ZipFile(ziel, "w") as z:
        for rel in dateien:
            _schreibe(z, ML / rel, f"MST-Lernapp-{plattform}/{Path(rel).name}")
    return ziel


def _konstante_sh(datei, name):
    for zeile in datei.read_text(encoding="utf-8").splitlines():
        if zeile.startswith(f"{name}="):
            return zeile.split("=", 1)[1].strip().strip('"')
    return "0"


def mod_paket(name):
    ordner = ML / "mods" / name
    if not (ordner / "mod.py").is_file():
        sys.exit(f"Mod {name} nicht gefunden: {ordner}")
    version = _konstante(ordner / "mod.py", "VERSION")
    ziel = AUSGABE / f"{name}-{version}.zip"
    with zipfile.ZipFile(ziel, "w") as z:
        _schreibe(z, ML / "LICENSE", f"{name}/LICENSE")
        for p in sorted(ordner.rglob("*")):
            if p.is_file() and not (set(p.relative_to(ordner).parts) & IGNORIEREN):
                _schreibe(z, p, f"{name}/{p.relative_to(ordner).as_posix()}")
    return ziel


if __name__ == "__main__":
    AUSGABE.mkdir(exist_ok=True)
    ziele = sys.argv[1:] or ["loader", "app-linux", "app-mac", "teilpunktemod", "keyboardonly", "betterstatistics"]
    pakete = []
    for z in ziele:
        if z == "loader":
            pakete += loader_pakete()
        elif z == "app-linux":
            pakete.append(app_paket("Linux"))
        elif z == "app-mac":
            pakete.append(app_paket("Mac"))
        else:
            pakete.append(mod_paket(z))
    for p in pakete:
        with zipfile.ZipFile(p) as z:
            print(f"{p}  ({p.stat().st_size // 1024} KB, {len(z.namelist())} Dateien)")
