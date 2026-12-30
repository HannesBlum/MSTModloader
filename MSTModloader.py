"""MSTModloader fuer die MST-Lernapp.

Startet die in loader_config.json gewaehlte App-Installation und laedt vorher
alle Mods aus dem Ordner mods/, die in mod_config.json aktiviert sind.

  MSTModloader.py                 App starten (Mods laut Konfiguration)
  MSTModloader.py --ohne-mods     App einmalig ohne Mods starten
  MSTModloader.py --mods          Status aller Mods anzeigen
  MSTModloader.py --mod NAME an|aus|umschalten
  MSTModloader.py --loader an|aus|umschalten
  MSTModloader.py --ordner        MSTModloader-Ordner im Dateimanager oeffnen
  MSTModloader.py --einrichten --app ORDNER --python PYTHON [--app-exe EXE]
                                  Konfiguration setzen (benutzen die Installer)

Laeuft unter Linux, macOS und Windows. Unter Windows wird die App (PyInstaller-exe) vom
Installer in den Ordner app/ entpackt; der Loader entpackt sie automatisch neu,
wenn sich die exe (app_exe in loader_config.json) geaendert hat.

Eine Mod ist ein Ordner in mods/ mit einer Datei mod.py, die eine Funktion
install(api) bereitstellt (siehe README.md und mods/_vorlage).
"""
from __future__ import annotations

import importlib
import importlib.util
import inspect
import json
import logging
import marshal
import os
import runpy
import shutil
import subprocess
import sys
import time
import traceback
import types
from pathlib import Path

LOADER_VERSION = "2.4"
WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
LOADER_DIR = Path(__file__).resolve().parent
MODS_DIR = LOADER_DIR / "mods"
LOADER_CONFIG = LOADER_DIR / "loader_config.json"
MOD_CONFIG = LOADER_DIR / "mod_config.json"
ENTRY_FILE = "mod.py"

HINWEIS = ("app_ordner: Ordner der Lernapp mit main.pyc. python: Python, mit dem diese App laeuft. "
           "app_exe (nur Windows): Original-exe, aus der app_ordner entpackt wird. "
           "loader_aktiv: false startet die App ganz ohne MSTModloader.")
if WINDOWS:
    DEFAULT_LOADER_CONFIG = {
        "_hinweis": HINWEIS,
        "app_ordner": str(LOADER_DIR / "app"),
        "python": str(LOADER_DIR / "python" / "pythonw.exe"),
        "app_exe": "",
        "loader_aktiv": True,
    }
else:
    DEFAULT_LOADER_CONFIG = {
        "_hinweis": HINWEIS,
        "app_ordner": "~/.local/share/mst-lernapp/app",
        "python": "~/.local/share/mst-lernapp/venv/bin/python",
        "loader_aktiv": True,
    }

# PyInstaller-Laufzeit-Hooks, die fuer die entpackte Windows-App gebraucht werden
# (die uebrigen setzen den PyInstaller-Importer voraus und sind hier unnoetig)
RTHOOKS = ("pyi_rth_kivy", "pyi_rth_gstreamer", "pyi_rth_pywintypes", "pyi_rth_pythoncom")


# ----------------------------------------------------------------------------
# Konfiguration
# ----------------------------------------------------------------------------
def _read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except Exception as e:
        _message(f"{path.name} ist fehlerhaft ({e}). Bitte korrigieren oder löschen.", error=True)
        sys.exit(1)


def _write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_loader_config():
    cfg = _read_json(LOADER_CONFIG, None)
    if cfg is None:
        cfg = dict(DEFAULT_LOADER_CONFIG)
        _write_json(LOADER_CONFIG, cfg)
    for k, v in DEFAULT_LOADER_CONFIG.items():
        cfg.setdefault(k, v)
    cfg["_hinweis"] = HINWEIS
    return cfg


def _expand(p):
    return Path(os.path.expandvars(os.path.expanduser(str(p))))


def app_dir(cfg):
    # Umgebungsvariable hat Vorrang (z. B. fuer Tests mit anderer Installation)
    return _expand(os.environ.get("MST_LERNAPP_DIR") or cfg["app_ordner"])


def find_mods():
    """Alle Mod-Ordner in mods/ (Ordner mit '_' oder '.' am Anfang werden ignoriert)."""
    if not MODS_DIR.is_dir():
        MODS_DIR.mkdir(parents=True)
    return {p.name: p for p in sorted(MODS_DIR.iterdir())
            if p.is_dir() and not p.name.startswith(("_", ".")) and (p / ENTRY_FILE).is_file()}


def _read_meta(folder):
    """NAME/VERSION/BESCHREIBUNG aus mod.py lesen, ohne die Mod auszufuehren."""
    import ast
    meta = {}
    try:
        tree = ast.parse((folder / ENTRY_FILE).read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                key = node.targets[0].id
                if key in ("NAME", "VERSION", "BESCHREIBUNG") and isinstance(node.value, ast.Constant):
                    meta[key.lower()] = node.value.value
    except Exception:
        pass
    return meta


def sync_mod_config():
    """mod_config.json an den Inhalt von mods/ anpassen: neue Mods (laden=true)
    eintragen, entfernte Mods austragen. Die Auswahl 'laden' bleibt erhalten."""
    mods = find_mods()
    old = _read_json(MOD_CONFIG, {})
    old_mods = old.get("mods", {}) if isinstance(old, dict) else {}
    new_mods = {}
    for name, folder in mods.items():
        entry = {"laden": bool(old_mods.get(name, {}).get("laden", True))}
        meta = _read_meta(folder)
        if meta.get("version"):
            entry["version"] = meta["version"]
        if meta.get("beschreibung"):
            entry["beschreibung"] = meta["beschreibung"]
        new_mods[name] = entry
    data = {"_hinweis": "Wird bei jedem Start automatisch an den Ordner mods/ angepasst. "
                        "'laden': false = Mod nicht laden.",
            "mods": new_mods}
    if data != old:
        _write_json(MOD_CONFIG, data)
        added = sorted(set(new_mods) - set(old_mods))
        removed = sorted(set(old_mods) - set(new_mods))
        if added:
            print(f"[MSTModloader] Neue Mods eingetragen: {', '.join(added)}")
        if removed:
            print(f"[MSTModloader] Entfernte Mods ausgetragen: {', '.join(removed)}")
    return mods, new_mods


# ----------------------------------------------------------------------------
# Tastatur
# ----------------------------------------------------------------------------
class _Tastatur:
    """Verteilt Tastendruecke des Kivy-Fensters an die mit api.taste angemeldeten Funktionen."""

    # Namen wie in der App (handle_keyboard_shortcut), dazu einige weitere
    NAMEN = {8: "backspace", 9: "tab", 13: "enter", 271: "enter", 27: "escape", 32: "space",
             127: "delete", 273: "up", 274: "down", 275: "right", 276: "left", 278: "home",
             279: "end", 280: "pageup", 281: "pagedown", **{281 + n: f"f{n}" for n in range(1, 13)}}
    # So lange ohne Wiederholung gilt eine Taste auch ohne key_up als losgelassen
    # (z. B. wenn ein Dateidialog das Loslassen verschluckt hat)
    PAUSE = 0.7

    def __init__(self):
        self.funktionen = []        # (Funktion, Logger), zuletzt angemeldete zuerst
        self._gedrueckt = {}        # Tastencode -> Zeitpunkt des letzten key_down

    def verbinden(self, window):
        if self.funktionen:
            # zuletzt gebunden = zuerst gefragt, also vor Textfeldern und Kuerzeln der App
            window.bind(on_key_down=self.key_down, on_key_up=self.key_up)

    def key_down(self, _window, key, _scancode=None, codepoint=None, modifiers=None, *_a):
        jetzt = time.monotonic()
        gehalten = jetzt - self._gedrueckt.get(key, -self.PAUSE) < self.PAUSE
        self._gedrueckt[key] = jetzt
        taste = self.NAMEN.get(key) or (codepoint or "").lower() or str(key)
        mods = frozenset(modifiers or ()) & {"shift", "ctrl", "alt", "meta"}
        for func, log in self.funktionen:
            try:
                if func(taste, mods, gehalten):
                    return True
            except Exception:
                log.exception("Fehler in Tastenfunktion fuer %r", taste)
        return False

    def key_up(self, _window, key, *_a):
        self._gedrueckt.pop(key, None)
        return False


# ----------------------------------------------------------------------------
# Ereignisse von Fenster und App
# ----------------------------------------------------------------------------
class _Ereignisse:
    """Meldet Eingaben, Mauszeiger und das Beenden der App an die Mods. Verbraucht nie etwas."""

    def __init__(self):
        self.eingabe, self.zeiger, self.beenden = [], [], []        # je (Funktion, Logger)

    def verbinden(self, app, window):
        # Nur binden, was gebraucht wird: ohne Mods bleibt die App unberuehrt.
        # Nach der Tastatur verbunden, also auch vor Mods gefragt, die eine Taste verbrauchen.
        if self.eingabe:
            window.bind(on_key_down=lambda *_a: self.melde(self.eingabe, "taste"),
                        on_touch_down=lambda *_a: self.melde(self.eingabe, "maus"))
        if self.zeiger:
            window.bind(mouse_pos=lambda _w, pos: self.melde(self.zeiger, *pos))
        if self.beenden:
            app.bind(on_stop=lambda a: self.melde(self.beenden, a))

    @staticmethod
    def melde(funktionen, *args):
        for func, log in funktionen:
            try:
                func(*args)
            except Exception:
                log.exception("Fehler in Ereignisfunktion %s", getattr(func, "__name__", func))
        return False


# ----------------------------------------------------------------------------
# Schnittstelle fuer Mods
# ----------------------------------------------------------------------------
class ModAPI:
    """Wird jeder Mod als install(api) uebergeben.

    api.name, api.ordner, api.app_ordner, api.loader_version
    api.log                         Logger (landet im Log der App)
    api.modul("learnscreen")        Modul der App importieren
    api.wrap(ziel, "methode", f)    Methode/Funktion umhuellen: f(original, *args, **kw)
    api.nach_app_start(f)           f(app) einmal ausfuehren, sobald die App aufgebaut ist
    api.taste(f)                    f(taste, modifikatoren, gehalten) bei jedem Tastendruck; True = verbraucht
    api.eingabe(f)                  f("taste" oder "maus") bei jeder Eingabe, auch wenn sie jemand verbraucht
    api.mauszeiger(f)               f(x, y) bei jeder Mausbewegung (Fensterkoordinaten)
    api.beim_beenden(f)             f(app) beim Beenden, bevor die App speichert
    api.app()                       laufende App (MDApp) oder None
    api.fenster()                   Fenster der App (Kivy Window), zum Lesen und Zeichnen
    api.daten_ordner()              Datenordner der App (Fortschritt, Statistik ...)
    """

    _start_callbacks = []
    _tastatur = _Tastatur()
    _ereignisse = _Ereignisse()

    def __init__(self, name, folder, app_folder):
        self.name = name
        self.ordner = Path(folder)
        self.app_ordner = Path(app_folder)
        self.loader_version = LOADER_VERSION
        self.log = logging.LoggerAdapter(logging.getLogger("learn_module"), {})
        self.log.process = lambda msg, kw: (f"[Mod {name}] {msg}", kw)
        self.patches = []

    def modul(self, name):
        return importlib.import_module(name)

    def wrap(self, target, attr, wrapper):
        """Ersetzt target.attr durch eine Huelle, die wrapper(original, *args, **kw) aufruft.

        Wirft die Huelle einen Fehler, wird er protokolliert und die App laeuft mit dem
        Original weiter: wurde das Original schon aufgerufen, gilt dessen Ergebnis,
        sonst wird es jetzt aufgerufen. Wirft das Original selbst einen Fehler, wird er
        unveraendert an die App weitergegeben (wie ohne Mod). Funktioniert fuer Methoden, classmethods,
        staticmethods und Modulfunktionen; mehrere Mods duerfen dieselbe Stelle huellen.
        """
        raw = inspect.getattr_static(target, attr)
        kind = type(raw) if isinstance(raw, (classmethod, staticmethod)) else None
        func = raw.__func__ if kind else raw
        log, mod = self.log, self.name
        where = f"{getattr(target, '__name__', target)}.{attr}"

        def patched(*args, **kwargs):
            state = {"called": False, "result": None, "error": None}

            def original(*a, **k):
                state["called"] = True
                try:
                    state["result"] = func(*a, **k)
                except BaseException as e:
                    state["error"] = e
                    raise
                return state["result"]
            try:
                return wrapper(original, *args, **kwargs)
            except Exception as e:
                err = state["error"]
                if err is not None:
                    # Fehler der App selbst: unveraendert weitergeben, wie ohne Mod
                    if e is not err:
                        log.exception("Fehler in Huelle fuer %s nach Fehler im Original", where)
                    raise err
                log.exception("Fehler in Huelle fuer %s – App laeuft mit Original weiter", where)
                return state["result"] if state["called"] else func(*args, **kwargs)

        patched.__name__ = getattr(func, "__name__", attr)
        patched.__doc__ = getattr(func, "__doc__", None)
        patched.__wrapped__ = func
        patched.__mod__ = mod
        setattr(target, attr, kind(patched) if kind else patched)
        self.patches.append(where)
        return func

    def nach_app_start(self, func):
        name, log = self.name, self.log

        def run(app):
            try:
                func(app)
            except Exception:
                log.exception("Fehler in nach_app_start")
        ModAPI._start_callbacks.append(run)

    def taste(self, func):
        """func(taste, modifikatoren, gehalten) bei jedem Tastendruck aufrufen (seit Loader 2.2).

        taste: "enter", "up", "escape", "f1", "a" ... ; modifikatoren: Menge aus shift, ctrl,
        alt, meta; gehalten: True bei automatischer Wiederholung. Gibt func True zurueck, bekommen
        weder Textfelder noch die Kuerzel der App noch andere Mods die Taste. Spaeter
        geladene Mods werden zuerst gefragt. Fehler werden protokolliert, die Taste gilt
        dann als nicht verbraucht.
        """
        ModAPI._tastatur.funktionen.insert(0, (func, self.log))

    # Die folgenden drei beobachten nur (seit Loader 2.3). Anmelden in install(api) oder nach_app_start;
    # Fehler werden protokolliert.
    def eingabe(self, func):
        """func(art) bei jedem Tastendruck ("taste") und jedem Klick, Tippen oder Scrollen ("maus")."""
        ModAPI._ereignisse.eingabe.append((func, self.log))

    def mauszeiger(self, func):
        """func(x, y) bei jeder Bewegung des Mauszeigers, in Fensterkoordinaten."""
        ModAPI._ereignisse.zeiger.append((func, self.log))

    def beim_beenden(self, func):
        """func(app) beim Beenden der App, bevor sie selbst speichert."""
        ModAPI._ereignisse.beenden.append((func, self.log))

    def fenster(self):
        """Fenster der App. Eingaben bitte ueber taste, eingabe und mauszeiger, nicht per bind."""
        from kivy.core.window import Window
        return Window

    def app(self):
        try:
            from kivymd.app import MDApp
            return MDApp.get_running_app()
        except Exception:
            return None

    def daten_ordner(self):
        app = self.app()
        if app is None:
            return None
        d = app.fsh.ret_directory
        return Path(d() if callable(d) else d)


def _load_mod(name, folder, app_folder):
    """mod.py als Paket 'lernapp_mods.<name>' laden (relative Importe in der Mod moeglich)."""
    if "lernapp_mods" not in sys.modules:
        pkg = types.ModuleType("lernapp_mods")
        pkg.__path__ = [str(MODS_DIR)]
        sys.modules["lernapp_mods"] = pkg
    modname = f"lernapp_mods.{name}"
    spec = importlib.util.spec_from_file_location(
        modname, folder / ENTRY_FILE, submodule_search_locations=[str(folder)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[modname] = module
    spec.loader.exec_module(module)
    if not callable(getattr(module, "install", None)):
        raise RuntimeError(f"{ENTRY_FILE} hat keine Funktion install(api)")
    api = ModAPI(name, folder, app_folder)
    if len(inspect.signature(module.install).parameters) == 0:
        module.install()
    else:
        module.install(api)
    return api


# ----------------------------------------------------------------------------
# Start
# ----------------------------------------------------------------------------
def _message(msg, error=False):
    stream = sys.stderr if error else sys.stdout
    if stream is not None:          # unter pythonw.exe gibt es keine Konsole
        print(msg, file=stream)
    try:
        if WINDOWS:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, msg, "MST Lernapp – MSTModloader",
                                             0x10 if error else 0x40)
        elif MAC:
            # Text als Argumente, nicht im Skript. Kein Warten: der Loader beendet sich danach.
            subprocess.Popen(["/usr/bin/osascript", "-e", "on run argv", "-e",
                              "display alert (item 1 of argv) message (item 2 of argv)" + (" as critical" if error else ""),
                              "-e", "end run", "MST Lernapp – MSTModloader", msg],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["notify-send", "-a", "MST Lernapp", "MST Lernapp – MSTModloader", msg])
    except Exception:
        pass


def _arg(argv, name, default=None):
    if name in argv and argv.index(name) + 1 < len(argv):
        return argv[argv.index(name) + 1]
    return default


# ----------------------------------------------------------------------------
# Windows: entpackte PyInstaller-App
# ----------------------------------------------------------------------------
def _exe_kennung(exe):
    st = Path(exe).stat()
    return {"quelle": str(Path(exe).resolve()), "groesse": st.st_size, "geaendert": int(st.st_mtime)}


def _entpackt_info(app_folder):
    try:
        return json.loads((Path(app_folder) / "mst_entpackt.json").read_text(encoding="utf-8"))
    except Exception:
        return None


def entpacke_app(exe, app_folder):
    """exe nach app_folder entpacken (erst in einen Nachbarordner, dann austauschen)."""
    sys.path.insert(0, str(LOADER_DIR / "installer"))
    import mst_exe_entpacken
    app_folder = Path(app_folder)
    neu = app_folder.with_name(app_folder.name + ".neu")
    alt = app_folder.with_name(app_folder.name + ".alt")
    shutil.rmtree(neu, ignore_errors=True)
    info = mst_exe_entpacken.entpacke(Path(exe), neu)
    info.update(_exe_kennung(exe))
    (neu / "mst_entpackt.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(alt, ignore_errors=True)
    if app_folder.exists():
        app_folder.rename(alt)
    neu.rename(app_folder)
    shutil.rmtree(alt, ignore_errors=True)
    return info


def _app_aktualisieren(cfg, app_folder):
    """Windows: neu entpacken, wenn die exe sich geaendert hat oder app/ fehlt."""
    exe = cfg.get("app_exe")
    if not exe:
        return
    exe = _expand(exe)
    if not exe.is_file():
        if not (app_folder / "main.pyc").is_file():
            _message(f"Die Lernapp {exe} wurde nicht gefunden. Bitte den Installer erneut ausführen.", error=True)
            sys.exit(1)
        return                      # exe verschoben, entpackte App ist noch da
    info = _entpackt_info(app_folder) or {}
    kennung = _exe_kennung(exe)
    if all(info.get(k) == v for k, v in kennung.items()) and (app_folder / "main.pyc").is_file():
        return
    print(f"[MSTModloader] Entpacke {exe} ...")
    entpacke_app(exe, app_folder)


def _pyinstaller_umgebung(app_folder):
    """Fuer die entpackte Windows-App nachbilden, was der PyInstaller-Start sonst einrichtet."""
    info = _entpackt_info(app_folder)
    if info is None:
        return
    sys.frozen = True
    sys._MEIPASS = str(app_folder)
    os.environ["PATH"] = str(app_folder) + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(str(app_folder))
    for name in info.get("rthooks", []):
        if name not in RTHOOKS:
            continue
        f = app_folder / "_rthooks" / f"{name}.pyc"
        try:
            exec(marshal.loads(f.read_bytes()[16:]), {"__name__": name, "__builtins__": __builtins__})
        except Exception:
            traceback.print_exc()


def _footer_status(loaded):
    n = len(loaded)
    status = f"MSTModloader aktiv • {n} {'Mod' if n == 1 else 'Mods'} geladen"

    def apply(app):
        # Die App setzt footer_version_text einmalig in build(); eigene Zeile,
        # weil das Label nicht umbricht.
        if status not in app.footer_version_text:
            app.footer_version_text = f"{app.footer_version_text}\n{status}"
    return apply


def _toggle(value, mode):
    return {"an": True, "aus": False, "umschalten": not value}[mode]


def einrichten(cfg, argv):
    """Von den Installern benutzt: App-Ordner, Python und (Windows) exe eintragen."""
    app = _arg(argv, "--app")
    py = _arg(argv, "--python")
    exe = _arg(argv, "--app-exe")
    if not app or not py:
        sys.exit("--einrichten braucht --app ORDNER und --python PYTHON")
    cfg["app_ordner"] = str(Path(app).resolve())
    cfg["python"] = str(Path(py).absolute())
    if exe:
        cfg["app_exe"] = str(Path(exe).resolve())
        print(f"Entpacke {exe} nach {app} ...")
        info = entpacke_app(exe, app)
        print(f"  {info['module']} Module, {info['dateien']} Dateien, Python {info['python']}")
    if not (Path(cfg["app_ordner"]) / "main.pyc").is_file():
        sys.exit(f"In {cfg['app_ordner']} liegt keine main.pyc")
    _write_json(LOADER_CONFIG, cfg)
    sync_mod_config()
    print(f"Konfiguration geschrieben: {LOADER_CONFIG}")


def main(argv):
    cfg = load_loader_config()

    # Mit dem konfigurierten Python neu starten, falls noetig (z. B. zweite Installation)
    py = _expand(cfg.get("python") or sys.executable)
    if "--einrichten" not in argv and py.exists() and Path(sys.executable).resolve() != py.resolve() and not os.environ.get("_MSTMODLOADER_REEXEC"):
        os.environ["_MSTMODLOADER_REEXEC"] = "1"
        if WINDOWS:                 # execv ersetzt unter Windows den Prozess nicht sauber
            sys.exit(subprocess.call([str(py), str(Path(__file__).resolve()), *argv]))
        os.execv(str(py), [str(py), str(Path(__file__).resolve()), *argv])

    if "--einrichten" in argv:
        einrichten(cfg, argv)
        return

    if "--ordner" in argv:
        if WINDOWS:
            os.startfile(str(LOADER_DIR))
        else:
            subprocess.Popen(["/usr/bin/open" if MAC else "xdg-open", str(LOADER_DIR)])
        return

    if "--loader" in argv:
        cfg["loader_aktiv"] = _toggle(bool(cfg["loader_aktiv"]), argv[argv.index("--loader") + 1])
        _write_json(LOADER_CONFIG, cfg)
        _message(f"MSTModloader {'eingeschaltet' if cfg['loader_aktiv'] else 'ausgeschaltet'}")
        return

    mods, mod_cfg = sync_mod_config()

    if "--mods" in argv:
        print(f"MSTModloader {LOADER_VERSION}: {'aktiv' if cfg['loader_aktiv'] else 'AUS'}")
        print(f"App-Ordner: {app_dir(cfg)}")
        for name, e in mod_cfg.items():
            print(f"  {name} {e.get('version', '')}: {'laden' if e['laden'] else 'nicht laden'}"
                  f"{' – ' + e['beschreibung'] if e.get('beschreibung') else ''}")
        if not mod_cfg:
            print("  (keine Mods im Ordner mods/)")
        return

    if "--mod" in argv:
        i = argv.index("--mod")
        name, mode = argv[i + 1], argv[i + 2]
        if name not in mod_cfg:
            sys.exit(f"Unbekannte Mod: {name} (vorhanden: {', '.join(mod_cfg) or 'keine'})")
        data = _read_json(MOD_CONFIG, {})
        data["mods"][name]["laden"] = _toggle(bool(data["mods"][name]["laden"]), mode)
        _write_json(MOD_CONFIG, data)
        _message(f"Mod „{name}“ wird {'geladen' if data['mods'][name]['laden'] else 'nicht geladen'}")
        return

    app_folder = app_dir(cfg)
    if WINDOWS and not os.environ.get("MST_LERNAPP_DIR"):
        _app_aktualisieren(cfg, app_folder)
    main_file = app_folder / "main.pyc"
    if not main_file.is_file():
        _message(f"In {app_folder} wurde keine Lernapp (main.pyc) gefunden. "
                 f"Bitte app_ordner in {LOADER_CONFIG} prüfen.", error=True)
        sys.exit(1)

    # App wie im Original aus ihrem Ordner starten
    os.chdir(app_folder)
    sys.path.insert(0, str(app_folder))
    sys.argv = [str(main_file)]
    _pyinstaller_umgebung(app_folder)

    loaded = []
    if cfg["loader_aktiv"]:
        import logger  # noqa: F401  gleiche Import-Reihenfolge wie main.pyc
        if "--ohne-mods" not in argv:
            for name, folder in mods.items():
                if not mod_cfg[name]["laden"]:
                    continue
                try:
                    _load_mod(name, folder, app_folder)
                    loaded.append(name)
                    print(f"[MSTModloader] {name} geladen")
                except Exception:
                    print(f"[MSTModloader] {name} konnte nicht geladen werden – App startet ohne diese Mod",
                          file=sys.stderr)
                    traceback.print_exc()
                    logging.getLogger("learn_module").exception("[MSTModloader] %s nicht geladen", name)

        callbacks = [_footer_status(loaded)] + ModAPI._start_callbacks
        from kivy.clock import Clock

        def after_build(_dt):
            from kivymd.app import MDApp
            app = MDApp.get_running_app()
            if app is None:
                return
            for cb in callbacks:
                try:
                    cb(app)
                except Exception:
                    traceback.print_exc()
            from kivy.core.window import Window
            ModAPI._tastatur.verbinden(Window)
            ModAPI._ereignisse.verbinden(app, Window)
        Clock.schedule_once(after_build, 0)

    runpy.run_path(str(main_file), run_name="__main__")


if __name__ == "__main__":
    main(sys.argv[1:])
