# MST-Lernapp auf dem Mac installieren (inoffiziell)

**Noch auf keinem echten Mac getestet** (Issue #21). Rückmeldungen sind willkommen.

Die MST-Lernapp gibt es offiziell nur für Windows und Android. Dieser Installer richtet die
**Android-Version** nativ unter macOS ein. Die App selbst wird nicht verändert und auch nicht
mitgeliefert: Man braucht die eigene Datei `MST-Lernapp … Android.zip` (oder die `.apk` daraus).

## Installation

1. Diese zip entpacken (Safari macht das oft schon beim Laden).
2. Das Programm „Terminal“ öffnen, `bash ` tippen (mit Leerzeichen), die Datei
   `MST-Lernapp_installieren.sh` ins Terminal-Fenster ziehen und Enter drücken.
   - Fragt macOS, ob das Terminal auf Downloads, Schreibtisch oder Dokumente zugreifen darf: erlauben.
     Dort wird die Android-Version gesucht (`MST-Lernapp*Android*.zip` oder `mst*lernapp*.apk`),
     bei mehreren wird die neueste Version genommen (Nummer im Dateinamen).
   - Eine bestimmte Datei kann man angeben: `bash MST-Lernapp_installieren.sh /pfad/zur/app.apk`
   - Ohne gefundene Android-Version bricht der Installer ab.
3. „MST Lernapp“ über Spotlight oder aus dem Ordner `Applications` (Programme) im eigenen Benutzerordner
   starten. Fragt macOS nach Zugriff auf Dokumente: erlauben, dort liegen die Lerndaten.
   Beim ersten Start den Fragenkatalog (xlsx) und die Grafiken (zip) importieren.

Python muss **nicht** installiert sein. Der Installer verwendet `uv`, ein vorhandenes oder das offizielle
uv 0.14.0 von GitHub (mit Prüfsumme), und richtet damit Python 3.11 und die Pakete aus `requirements.txt` ein.
Beim ersten Mal braucht das eine Internetverbindung und einige Minuten. Administratorrechte sind nicht nötig.

Installiert wird nach `~/.local/share/mst-lernapp`, dazu das Programm `~/Applications/MST Lernapp.app` und der
Befehl `~/.local/bin/mst-lernapp`. Ein erneuter Aufruf aktualisiert die Installation.

## Mods

Danach kann man den MSTModloader für Mac installieren (`MSTModloader-…-Mac.zip`, `Mac_installieren.sh`).

## Probleme

Startet die App nicht, steht der Grund meist in `~/Library/Logs/MST-Lernapp.log`.

## Lerndaten und Deinstallation

Die Lerndaten liegen in `~/Documents/MST_Lernapp` und bleiben immer erhalten. Zum Deinstallieren
`~/.local/share/mst-lernapp`, `~/.local/bin/mst-lernapp` und `~/Applications/MST Lernapp.app` löschen.

## Voraussetzungen

macOS 11 oder neuer, Apple Silicon oder Intel.
