# Hinweise für KI-Agenten

Vor jeder Arbeit an MSTModloader oder an Mods: **`DOKUMENTATION.md` lesen**, zuerst Abschnitt 1
(Regeln und Vorgehen).

Das Wichtigste:
- Die Lernapp in `~/.local/share/mst-lernapp/app` wird nie verändert. Änderungen nur als Mod in `mods/<name>/mod.py`.
- Nie mit den echten Nutzerdaten in `~/Documents/MST_Lernapp` testen. Immer mit einer Kopie und
  `HOME=<testordner> MST_LERNAPP_DIR=~/.local/share/mst-lernapp/app KIVY_NO_ARGS=1` (Abschnitt 7).
- Python 3.11 aus `~/.local/share/mst-lernapp/venv` verwenden. Das System-Python kann die `.pyc` nicht laden.
- Jeden gefundenen Fehler als GitHub-Issue dokumentieren (Reproduzieren, Auswirkung, Fix). Behobene
  Issues mit Commit und Version kommentieren und schließen (`DOKUMENTATION.md`, Abschnitt 1.5).
