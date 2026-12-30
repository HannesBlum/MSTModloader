"""Datei-Dialoge fuer die MST-Lernapp unter macOS.

Der App-Installer legt diese Datei als plyer/platforms/macosx/filechooser.py in das venv der App.
Das Original aus plyer 2.1.0 taugt hier nicht: Es braucht pyobjus, und das liefert Pfade als bytes,
mit denen die App abbricht (Path(bytes)). Ausserdem ignoriert es den vorgeschlagenen Dateinamen.
osascript gehoert zu macOS. Wie unter Linux wartet die App, bis der Dialog geschlossen ist.
"""
import os
import subprocess

from plyer.facades import FileChooser

OSASCRIPT = "/usr/bin/osascript"
ABGEBROCHEN = "-128"            # AppleScript-Fehlernummer, wenn der Nutzer abbricht

# Texte werden als Argumente uebergeben, nie in das Skript eingesetzt.
OEFFNEN = """on run argv
    tell current application to activate
    if (count of argv) > 1 then
        return POSIX path of (choose file with prompt (item 1 of argv) of type (items 2 thru -1 of argv))
    end if
    return POSIX path of (choose file with prompt (item 1 of argv))
end run"""
SPEICHERN = """on run argv
    tell current application to activate
    return POSIX path of (choose file name with prompt (item 1 of argv) default name (item 2 of argv))
end run"""
ORDNER = """on run argv
    tell current application to activate
    return POSIX path of (choose folder with prompt (item 1 of argv))
end run"""


def _endungen(filters):
    """["*.xlsx"] oder [("ZIP Backup", "*.zip")] -> ["xlsx"] bzw. ["zip"]; leer = alle Dateien."""
    endungen = []
    for f in filters or []:
        for muster in ([f] if isinstance(f, str) else list(f)[1:]):
            endung = os.path.splitext(muster.strip())[1].lstrip(".")
            if not endung or "*" in endung:
                return []
            endungen.append(endung)
    return endungen


class MacOSXFileChooser(FileChooser):
    def _file_selection_dialog(self, mode="open", title=None, filename=None, path=None, filters=None,
                               on_selection=None, **_kwargs):
        if mode == "save":
            name = os.path.basename(filename or path or "") or "Unbenannt"
            befehl = [SPEICHERN, title or "Datei speichern", name]
        elif mode == "dir":
            befehl = [ORDNER, title or "Ordner auswählen"]
        else:
            befehl = [OEFFNEN, title or "Datei öffnen", *_endungen(filters)]
        p = subprocess.run([OSASCRIPT, "-e", *befehl], capture_output=True)
        auswahl = None
        if p.returncode == 0:
            pfad = p.stdout.decode("utf-8")
            auswahl = [pfad[:-1] if pfad.endswith("\n") else pfad]
        else:
            fehler = p.stderr.decode("utf-8", "replace").strip()
            if ABGEBROCHEN not in fehler:
                raise RuntimeError(f"Datei-Dialog fehlgeschlagen: {fehler}")
        if on_selection:
            on_selection(auswahl)
        return auswahl


def instance():
    return MacOSXFileChooser()
