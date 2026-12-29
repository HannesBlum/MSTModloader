"""Mods duerfen App, Fenster und Datenordner nur ueber die Schnittstelle des MSTModloaders (api) erreichen
(DOKUMENTATION.md 1.7). Prueft den Quelltext aller Mods. Aufruf: python3 tests/test_schnittstelle.py MODS_ORDNER APP_ORDNER
Letzte Zeile "ALLE OK" = bestanden. Eigene Kivy-Widgets und deren bind() sind erlaubt."""
import ast, pathlib, sys

mods, app = map(pathlib.Path, sys.argv[1:3])
APP_MODULE = {p.stem for p in app.glob("*.pyc")}
MODULE = {"kivy.core.window": "api.fenster()", "kivy.app": "api.app()", "kivymd.app": "api.app()", "MSTModloader": "api"}
NAMEN = {"get_running_app": "api.app()", "ret_directory": "api.daten_ordner()", "fsh": "api.daten_ordner()", "getLogger": "api.log"}
EREIGNISSE = {"on_key_down": "api.taste / api.eingabe", "on_key_up": "api.taste / api.eingabe", "on_keyboard": "api.taste",
              "on_textinput": "api.taste", "on_touch_down": "api.eingabe", "on_touch_up": "api.eingabe",
              "on_touch_move": "api.mauszeiger", "mouse_pos": "api.mauszeiger", "on_motion": "api.mauszeiger",
              "on_stop": "api.beim_beenden", "on_start": "api.nach_app_start", "on_request_close": "api.beim_beenden"}


def verstoesse(quelle):
    for n in ast.walk(ast.parse(quelle)):
        if isinstance(n, (ast.Import, ast.ImportFrom)) and not getattr(n, "level", 0):
            for m in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module, *(f"{n.module}.{a.name}" for a in n.names)]:
                if m in MODULE: yield n.lineno, f"import {m}", MODULE[m]
                elif m.split(".")[0] in APP_MODULE and m == m.split(".")[0]: yield n.lineno, f"import {m}", f'api.modul("{m}")'
        elif isinstance(n, ast.Attribute) and n.attr in NAMEN:
            yield n.lineno, f".{n.attr}", NAMEN[n.attr]
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("bind", "fbind"):
            for e in [k.arg for k in n.keywords] + [a.value for a in n.args if isinstance(a, ast.Constant)]:
                if e in EREIGNISSE: yield n.lineno, f"bind({e})", EREIGNISSE[e]


# Gegenprobe: Der Test erkennt jede Art von Verstoss, Erlaubtes nicht
schlecht = ["from kivy.core.window import Window", "from kivy.core import window", "import learnscreen", "from progress import Progress",
            "MDApp.get_running_app()", "app.fsh", "app.bind(on_stop=f)", "w.fbind('mouse_pos', f)", "logging.getLogger('x')"]
gut = ["from . import verlauf", "from kivy.clock import Clock", "knopf.bind(on_release=f)", "api.modul('learnscreen')", "self.bind(pos=f)"]
fehler = [f"Gegenprobe: {q}" for q in schlecht if not list(verstoesse(q))] + [f"Gegenprobe: {q}" for q in gut if list(verstoesse(q))]
if not APP_MODULE: fehler.append(f"keine App-Module in {app}")
for datei in sorted(mods.glob("*/**/*.py")):
    if "quelle" in datei.relative_to(mods).parts: continue          # Werkzeuge, laufen nicht in der App
    fehler += [f"{datei.relative_to(mods)}:{z}: {was} -> {statt}" for z, was, statt in verstoesse(datei.read_text(encoding="utf-8"))]
print("\n".join(fehler))
print("ALLE OK" if not fehler else f"{len(fehler)} direkte Zugriffe an der Schnittstelle vorbei: " + "; ".join(fehler)[:600])
sys.exit(bool(fehler))
