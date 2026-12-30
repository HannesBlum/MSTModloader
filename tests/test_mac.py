"""Prueft den Mac-Port ohne Mac: baut die Mac-Pakete in einen Testordner, installiert sie mit nachgebildeten
Mac-Befehlen (uname, sysctl, osascript, uv) in ein Test-HOME und laesst die echte App den Weg gehen, den sie
auf dem Mac nimmt (Import ueber den Datei-Dialog). Ersetzt keinen Test auf einem echten Mac.

  python3 -I tests/test_mac.py TESTORDNER        braucht ein Display; letzte Zeile "ALLE OK" = bestanden

Umgebung: MST_APP (eingerichtete Lernapp), MST_APK (Android-zip; sonst im Ordner ueber dem Repository),
MAC_BASH (z. B. ein Bash 3.2 wie auf dem Mac; sonst das normale bash)
"""
import importlib.util
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ML = Path(__file__).resolve().parent.parent
T = Path(sys.argv[1]).resolve() / "mac test"            # Leerzeichen im Pfad mit Absicht
APP = Path(os.environ.get("MST_APP") or Path.home() / ".local/share/mst-lernapp")
BASH = os.environ.get("MAC_BASH", "bash")
fehler = []


def pruefe(name, ok, info=""):
    print("OK  " if ok else "FEHLER", name, "" if ok else str(info)[-1500:])
    if not ok:
        fehler.append(name)


def modul(pfad):
    spec = importlib.util.spec_from_file_location(pfad.stem, pfad)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def skript(pfad, text):
    pfad.write_text(text, encoding="utf-8")
    pfad.chmod(0o755)


# ------------------------------------------------------------------ Quelltext
mac_sh = (ML / "app-installer-mac/MST-Lernapp_installieren.sh").read_text(encoding="utf-8")
lin_sh = (ML / "app-installer-linux/MST-Lernapp_installieren.sh").read_text(encoding="utf-8")
teil = [s.split("<<'PYEOF'", 1)[1].split("\nPYEOF\n", 1)[0] for s in (mac_sh, lin_sh)]
pruefe("APK-Entpacken wie im Linux-Installer", teil[0] == teil[1])
for sh in (mac_sh, (ML / "Mac_installieren.sh").read_text(encoding="utf-8")):
    code = "\n".join(z for z in sh.splitlines() if not z.lstrip().startswith("#"))
    neu = re.findall(r"mapfile|readarray|declare -A|\$\{\w+(?:,,|\^\^)|sha256sum|readlink -f|sed -i|xdg-|/proc/", code)
    pruefe("nur Befehle, die macOS kennt", not neu, neu)

funktion = [s[s.index("neueste_zuerst() {"):].split("\n}\n", 1)[0] + "\n}\n" for s in (mac_sh, lin_sh)]
liste = ["/a 9.9/MST-Lernapp 2.3.2 Android.zip", "/b/mst_lernapp-2.10.0-arm64-v8a-debug.apk", "/b/MST-Lernapp Android.zip",
         "/c/MST-Lernapp 2.9 Android.zip", "/d/MST-Lernapp 2.10.0 Android.zip", "/a 9.9/MST-Lernapp 2.3.2 Android.zip"]
aus = subprocess.run([BASH, "-c", funktion[0] + "neueste_zuerst"], input="\n".join(liste), capture_output=True, text=True).stdout
pruefe("neueste App-Version zuerst (Mac und Linux)", funktion[0] == funktion[1]
       and aus.splitlines() == [liste[1], liste[4], liste[3], liste[0], liste[2]], aus)

# ------------------------------------------------------------------ Pakete, Test-HOME, Mac-Befehle
home, werkzeug, pakete = T / "home", T / "bin", T / "pakete"
for d in (home / "Downloads", home / "Documents", werkzeug, pakete):
    d.mkdir(parents=True)
bauen = modul(ML / "installer/pakete_bauen.py")
bauen.AUSGABE = pakete
for z in [bauen.app_paket("Mac"), *bauen.loader_pakete()]:
    if "-Mac-" in z.name or z.name.endswith("-Mac.zip"):
        with zipfile.ZipFile(z) as f:
            f.extractall(pakete)
apk = Path(os.environ.get("MST_APK") or next(iter(sorted(ML.parent.glob("MST-Lernapp*Android*.zip"))), "fehlt"))
if not apk.is_file():
    print("FEHLER Android-Version der Lernapp fehlt (MST_APK setzen)")
    sys.exit(1)
subprocess.run(["cp", "--reflink=auto", str(apk), str(home / "Downloads" / "MST-Lernapp Android.zip")], check=True)
skript(werkzeug / "uname", '#!/bin/sh\n[ "$1" = "-m" ] && echo arm64 || echo Darwin\n')
skript(werkzeug / "sysctl", "#!/bin/sh\necho 1\n")
skript(werkzeug / "osascript", f"""#!/usr/bin/python3 -I
import json, os, sys
with open({str(T / 'osascript.log')!r}, "a") as f: f.write(json.dumps(sys.argv[1:]) + "\\n")
antwort = open({str(T / 'antwort')!r}).read()
if antwort == "abbruch":
    sys.exit("execution error: Vom Benutzer abgebrochen. (-128)")
print(antwort)
""")
# uv: venv mit einer Kopie der vorhandenen Pakete statt Download
skript(werkzeug / "uv", f"""#!/bin/sh
case "$1" in
  --version) echo "uv nachgebildet";;
  venv) for z; do :; done
        "{APP}/venv/bin/python" -m venv --without-pip "$z" &&
        cp -a --reflink=auto "{APP}"/venv/lib/python3.11/site-packages/. "$z/lib/python3.11/site-packages/";;
  pip) [ -f "$7" ] && [ "$6" = "-r" ] || {{ echo "uv pip: $*" >&2; exit 1; }};;
esac
""")
env = {"HOME": str(home), "PATH": f"{werkzeug}:/usr/bin:/bin", "LANG": "C.UTF-8", "KIVY_NO_ARGS": "1"}
for k in ("WAYLAND_DISPLAY", "DISPLAY", "XDG_RUNTIME_DIR", "XAUTHORITY"):
    if k in os.environ:
        env[k] = os.environ[k]


def lauf(*befehl, **extra):
    p = subprocess.run([str(b) for b in befehl], env={**env, **extra}, capture_output=True, text=True, timeout=200)
    return p.returncode, p.stdout + p.stderr


# ------------------------------------------------------------------ Installer
app_inst, mod_inst = pakete / "MST-Lernapp-Mac/MST-Lernapp_installieren.sh", pakete / "MSTModloader/Mac_installieren.sh"
rc, aus = lauf(BASH, mod_inst)
pruefe("Loader-Installer bricht ohne App ab", rc == 1 and "Keine lauffaehige MST-Lernapp" in aus, aus)
rc, aus = lauf(BASH, app_inst)
pruefe("App-Installer", rc == 0 and f"MST Lernapp nach {home}/.local/share/mst-lernapp installiert." in aus, aus)
if rc:
    sys.exit(1)
ziel, loader = home / ".local/share/mst-lernapp", home / ".local/share/MSTModloader"
pruefe("App entpackt", (ziel / "app/main.pyc").is_file() and (ziel / "app/app.kv").is_file())
dialog = ziel / "venv/lib/python3.11/site-packages/plyer/platforms/macosx/filechooser.py"
pruefe("Datei-Dialog eingerichtet", dialog.read_bytes() == (ML / "app-installer-mac/mac_dateidialog.py").read_bytes())
rc, aus = lauf(BASH, mod_inst)
pruefe("Loader-Installer", rc == 0 and f"MSTModloader nach {loader} installiert, bitte füge deine Mods in {loader}/mods ein." in aus, aus)
for name, kennung in (("MST Lernapp", "de.mstmodloader.lernapp"), ("MST Lernapp (Mods)", "de.mstmodloader.mods")):
    inhalt = home / "Applications" / f"{name}.app" / "Contents"
    info = plistlib.loads((inhalt / "Info.plist").read_bytes())
    pruefe(f"{name}.app", info["CFBundleIdentifier"] == kennung and os.access(inhalt / "MacOS" / info["CFBundleExecutable"], os.X_OK)
           and (inhalt / "Resources/icon.icns").read_bytes()[:4] == b"icns", info)

# Aktualisieren: Mods und Einstellungen bleiben, fremde Programme werden nicht ersetzt
(loader / "mods/probe").mkdir()
(loader / "mods/probe/mod.py").write_text("NAME = 'probe'\nVERSION = '1'\ndef install(api): pass\n")
lauf(home / ".local/bin/mst-lernapp-mods", "--mod", "probe", "aus")
rc, aus = lauf(BASH, mod_inst)
cfg = json.loads((loader / "mod_config.json").read_text())
pruefe("Aktualisieren behaelt Mods und Einstellungen", rc == 0 and cfg["mods"]["probe"]["laden"] is False, aus)
rc, aus = lauf(BASH, app_inst)
pruefe("App-Installer ein zweites Mal", rc == 0, aus)
rc, aus = lauf(home / ".local/bin/mst-lernapp-mods", "--mods")
pruefe("Status im Terminal", rc == 0 and "probe 1: nicht laden" in aus, aus)
plist = home / "Applications/MST Lernapp.app/Contents/Info.plist"
gut = plist.read_bytes()
plist.write_bytes(plistlib.dumps({"CFBundleIdentifier": "fremd"}))
rc, aus = lauf(BASH, app_inst)
pruefe("fremdes Programm bleibt", rc == 1 and plistlib.loads(plist.read_bytes())["CFBundleIdentifier"] == "fremd", aus)
plist.write_bytes(gut)

# ------------------------------------------------------------------ Loader: Meldung und Ordner unter macOS
befehle = []
ml = modul(ML / "MSTModloader.py")
ml.MAC, ml.subprocess = True, type("S", (), {"Popen": lambda b, **k: befehle.append(b), "DEVNULL": None})
ml._message('Text mit "Anführung"', error=True)
pruefe("Meldung ueber osascript", befehle and befehle[0][0] == "/usr/bin/osascript" and befehle[0][-1] == 'Text mit "Anführung"', befehle)

# Alle Mods des Repositorys dazu, wie ein Nutzer sie entpackt
mods = [p.parent for p in sorted((ML / "mods").glob("*/mod.py")) if p.parent.name[0] not in "_."]
for m in mods:
    shutil.copytree(m, loader / "mods" / m.name, ignore=shutil.ignore_patterns("__pycache__"))

# ------------------------------------------------------------------ App auf dem Mac-Weg: Import, Abbruch, Export
xlsx = next((ML / "mods/teilpunktemod/daten").glob("*.xlsx"))
katalog = home / "Downloads" / "Katalog für Mac.xlsx"
katalog.write_bytes(xlsx.read_bytes())
(T / "antwort").write_text(str(katalog))
skript(T / "app_mac.py", '''
import json, os, runpy, sys, traceback
from pathlib import Path
T = Path(os.environ["T"]); R = {}
import kivy.core.window, kivy.utils                 # Fenster noch als Linux oeffnen ...
import plyer.utils
kivy.utils.platform = plyer.utils.platform = "macosx"   # ... ab hier haelt sich die App fuer einen Mac
from plyer.platforms.macosx import filechooser as fc
fc.OSASCRIPT = str(T / "bin" / "osascript")
from kivy.clock import Clock

def app():
    from kivymd.app import MDApp
    return MDApp.get_running_app()

def schritt(t, fn):
    def run(dt):
        try: fn()
        except Exception: R.setdefault("fehler", []).append(traceback.format_exc())
    Clock.schedule_once(run, t)

def antwort(text): (T / "antwort").write_text(text)
def importieren():
    R["fusszeile"] = app().footer_version_text
    R["vorher"] = len(app().all_questions_list or [])
    app().import_excel_questions()
def fertig():
    a = app(); fsh = a.fsh
    R["nachher"] = len(a.all_questions_list or [])
    R["ordner"] = str(fsh.ret_directory())
    antwort("abbruch")
    fsh.import_file("*.xlsx", "x", lambda *x: R.update(abbruch="erfolg"), on_cancel=lambda *x: R.update(abbruch="abgebrochen"))
    antwort(str(T / "Sicherung"))
    fsh.export_backup_zip(on_success=lambda *x: R.update(export="ok"), on_error=lambda e: R.update(export=repr(e)))
schritt(2, importieren); schritt(14, fertig); schritt(17, lambda: app().stop())
try:
    sys.argv = [os.environ["LOADER"]]
    runpy.run_path(os.environ["LOADER"], run_name="__main__")
except SystemExit: pass
finally: (T / "ergebnis.json").write_text(json.dumps(R, ensure_ascii=False, indent=1))
''')
rc, aus = lauf(ziel / "venv/bin/python", "-I", T / "app_mac.py", T=str(T), LOADER=str(loader / "MSTModloader.py"))
try:
    r = json.loads((T / "ergebnis.json").read_text())
except Exception:
    r = {}
pruefe("App startet mit allen Mods", f"MSTModloader aktiv • {len(mods)} Mods geladen" in r.get("fusszeile", ""), (r, aus))
pruefe("keine Fehler der Mods", "Fehler in" not in aus and "nicht geladen" not in aus, aus)
pruefe("Katalog ueber den Datei-Dialog importiert", r.get("vorher") == 0 and r.get("nachher") == 329, (r, aus))
pruefe("Lerndaten in Documents/MST_Lernapp", r.get("ordner") == str(home / "Documents/MST_Lernapp"), r)
pruefe("Abbrechen im Dialog", r.get("abbruch") == "abgebrochen", r)
pruefe("Backup exportiert", r.get("export") == "ok" and (T / "Sicherung.zip").is_file(), (r, aus))
pruefe("keine Fehler in der App", not r.get("fehler"), r.get("fehler"))
aufrufe = [json.loads(z) for z in (T / "osascript.log").read_text().splitlines()]
pruefe("Dialog: Filter und Dateiname", aufrufe and aufrufe[0][-1] == "xlsx" and aufrufe[-1][-1].endswith(".zip"), aufrufe)
print("ALLE OK" if not fehler else "FEHLER: " + ", ".join(fehler))
sys.exit(bool(fehler))
