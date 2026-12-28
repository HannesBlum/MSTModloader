# MSTModloader

Startet die MST-Lernapp und lädt vorher Mods aus dem Ordner `mods/`.
Die App selbst wird dabei nicht verändert, und ohne Mods läuft sie wie gewohnt.
Ausführliche Dokumentation (auch für KI-Agenten): `DOKUMENTATION.md`.

## Installation

Voraussetzung: Die MST-Lernapp ist bereits vorhanden. Der Installer sucht sie und bricht ab, wenn er keine findet.
Gibt es mehrere, nimmt er die erste gefundene. Welche das ist, steht danach in `loader_config.json` und lässt sich dort ändern.

**Windows**
1. Die zip-Datei vollständig entpacken (nicht aus der zip heraus starten).
2. `Windows_installieren.bat` doppelklicken.
   - Gesucht wird `MSTLernapp*.exe` in den Ordnern Desktop, Downloads, Dokumente, OneDrive, Programme und im Benutzerordner.
     Die exe muss also schon aus ihrer zip entpackt sein.
   - Installiert wird nach `%LOCALAPPDATA%\MSTModloader`. Der Installer lädt einmalig das offizielle Python 3.12.10 von python.org (ca. 11 MB, mit Prüfsumme)
     und entpackt die exe nach `...\MSTModloader\app`. Die exe selbst bleibt unverändert.
     Ändert sich die exe später, z. B. durch eine neue Version an gleicher Stelle, entpackt der Loader sie beim nächsten Start automatisch neu.
   - Danach gibt es auf dem Desktop und im Startmenü den Eintrag **MST Lernapp (Mods)**. Im Startmenüordner „MST Lernapp Mods“ stehen außerdem
     *ohne Mods*, *MSTModloader ein-aus* und *Mod-Ordner öffnen*.

**Linux**
0. Die Lernapp gibt es offiziell nicht für Linux. Ist sie noch nicht eingerichtet, zuerst das Paket
   `MST-Lernapp-Linux-….zip` verwenden: Es richtet die App aus der eigenen Android-Version
   (`MST-Lernapp … Android.zip`) nativ ein, Python wird dabei automatisch mitinstalliert (siehe dessen `LIESMICH.md`).
1. zip entpacken, dann `bash Linux_installieren.sh` ausführen.
   - Gesucht wird ein App-Ordner mit `main.pyc` und `app.kv` sowie ein passendes Python mit kivy/kivymd.
   - Installiert wird nach `~/.local/share/MSTModloader`, mit dem Starter `mst-lernapp-mods` und dem Menüeintrag **MST Lernapp (Mods)**.

**Android** wird nicht unterstützt: Eine Android-App kann man nicht von außen erweitern.

Ist der MSTModloader schon installiert, aktualisiert ein erneuter Aufruf des Installers ihn. Installierte Mods und Einstellungen bleiben erhalten.

**Deinstallieren:**
- Windows: den Ordner `%LOCALAPPDATA%\MSTModloader`, die Desktop-Verknüpfung und den Startmenüordner „MST Lernapp Mods“ löschen.
- Linux: `~/.local/share/MSTModloader`, `~/.local/bin/mst-lernapp-mods` und `~/.local/share/applications/mst-lernapp-mods.desktop` löschen.

Die Lerndaten liegen bei der App in „Dokumente/MST_Lernapp“ und bleiben erhalten.

## Mods installieren

Die zip einer Mod, z. B. `teilpunktemod-1.1.zip`, in den Ordner `mods/` der Installation entpacken. Es muss `mods/teilpunktemod/mod.py` entstehen.
Beim nächsten Start wird die Mod automatisch eingetragen und geladen. Zum Entfernen löscht man ihren Ordner.

## Einstellungen

**`loader_config.json`** (von Hand bearbeiten)

| Schlüssel      | Bedeutung |
|----------------|-----------|
| `app_ordner`   | Ordner der Lernapp mit `main.pyc`. Bei mehreren Installationen hier die gewünschte eintragen. |
| `python`       | Python, mit dem diese App läuft. |
| `app_exe`      | nur Windows: die Original-exe, aus der `app_ordner` entpackt wird. Für eine andere exe einfach den Pfad ändern. |
| `loader_aktiv` | `false`: App startet ganz normal, ohne Mods und ohne Hinweis im Hauptmenü. |

**`mod_config.json`** (wird bei jedem Start automatisch angepasst)

Neue Mod-Ordner in `mods/` werden eingetragen (`"laden": true`), entfernte ausgetragen.
Mit `"laden": false` wird eine Mod nicht geladen, bleibt aber im Ordner.

Unten im Hauptmenü der App steht, ob der Loader aktiv ist und wie viele Mods geladen wurden.

## Bedienung im Terminal

`START` steht unter Linux für `mst-lernapp-mods`, unter Windows für
`%LOCALAPPDATA%\MSTModloader\python\python.exe %LOCALAPPDATA%\MSTModloader\MSTModloader.py`.

- `START`: App starten
- `START --ohne-mods`: einmalig ohne Mods
- `START --mods`: Status
- `START --mod NAME an|aus|umschalten`
- `START --loader an|aus|umschalten`

## Eine Mod schreiben

Eine Mod ist ein Ordner in `mods/` mit einer Datei `mod.py`.
Ordner, deren Name mit `_` oder `.` beginnt, werden ignoriert (z. B. `_vorlage`).

```python
NAME = "Meine Mod"          # optional, erscheint in mod_config.json
VERSION = "1.0"             # optional
BESCHREIBUNG = "..."        # optional

def install(api):
    ...
```

`mod.py` wird als Paket geladen. Weitere Dateien im Mod-Ordner kann man deshalb relativ importieren (`from .hilfen import x`).

### Die Schnittstelle `api`

| Aufruf | Zweck |
|--------|-------|
| `api.name`, `api.ordner` | Name und Ordner der Mod (für eigene Daten: `api.ordner / "daten"`) |
| `api.app_ordner` | Ordner der gestarteten App |
| `api.log` | Logger. Meldungen landen mit `[Mod name]` im Log der App |
| `api.modul("learnscreen")` | Modul der App importieren |
| `api.wrap(ziel, "methode", f)` | Methode oder Funktion umhüllen. `f(original, *args, **kwargs)` ruft `original(...)` selbst auf. Wirft `f` einen Fehler, wird er protokolliert und die App läuft mit dem Original weiter. Funktioniert auch für `classmethod`/`staticmethod`. Mehrere Mods dürfen dieselbe Stelle umhüllen. |
| `api.nach_app_start(f)` | `f(app)` einmal ausführen, sobald die App aufgebaut ist |
| `api.app()` | laufende App oder `None` |
| `api.daten_ordner()` | Datenordner der App (Fortschritt, Statistik) |

Wichtig: Funktionen, die ein App-Modul mit `from x import f` übernommen hat, muss man in beiden Modulen umhüllen (siehe `reset_selection` in `mods/teilpunktemod/mod.py`).
