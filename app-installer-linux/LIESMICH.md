# MST-Lernapp unter Linux installieren (inoffiziell)

Die MST-Lernapp gibt es offiziell nur für Windows und Android. Dieser Installer richtet die
**Android-Version** nativ unter Linux ein. Die App selbst wird nicht verändert und auch nicht
mitgeliefert: Man braucht die eigene Datei `MST-Lernapp … Android.zip` (oder die `.apk` daraus).

## Installation

1. Diese zip entpacken.
2. `bash MST-Lernapp_installieren.sh` ausführen.
   - Gesucht wird `MST-Lernapp*Android*.zip` oder `mst*lernapp*.apk` im Ordner des Installers und
     dessen Elternordner, in Downloads, Desktop/Schreibtisch, Documents/Dokumente und im Benutzerordner
     (bis 4 Ebenen tief). Bei mehreren wird die neueste Version genommen (Nummer im Dateinamen).
   - Eine bestimmte Datei kann man angeben: `bash MST-Lernapp_installieren.sh /pfad/zur/app.apk`
   - Ohne gefundene Android-Version bricht der Installer ab.
3. Die App über das Menü „MST Lernapp“ oder `mst-lernapp` starten und beim ersten Start den
   Fragenkatalog (xlsx) und die Grafiken (zip) importieren.

Python muss **nicht** installiert sein. Der Installer verwendet `uv`, ein vorhandenes oder, falls
keins da ist, das offizielle uv 0.14.0 von GitHub (mit Prüfsumme). Damit richtet er Python 3.11 und
die Pakete in genau den getesteten Versionen ein (`requirements.txt`). Beim ersten Mal braucht das eine
Internetverbindung und einige Minuten. Administratorrechte sind nicht nötig.

Installiert wird nach `~/.local/share/mst-lernapp` (`app/`, `venv/`, `python/`, ggf. `uv/`) mit
dem Starter `~/.local/bin/mst-lernapp` und dem Menüeintrag `mst-lernapp.desktop`. Ein erneuter
Aufruf aktualisiert die Installation, z. B. mit einer neueren APK.

## Mods

Danach kann man den MSTModloader für Linux installieren (`MSTModloader-…-Linux.zip`). Sein
Installer findet diese Installation automatisch.

## Lerndaten und Deinstallation

Die Lerndaten (Fortschritt, Statistik, Klausuren) legt die App in `~/Documents/MST_Lernapp`
bzw. `~/Dokumente/MST_Lernapp` ab. Installer und Deinstallation fassen sie nicht an.

Zum Deinstallieren `~/.local/share/mst-lernapp`, `~/.local/bin/mst-lernapp` und
`~/.local/share/applications/mst-lernapp.desktop` löschen.

## Voraussetzungen

Linux mit glibc auf x86_64. Getestet mit Fedora, Ubuntu 24.04, Debian 12, Arch Linux und
openSUSE Tumbleweed. aarch64 ist vorgesehen, aber ungetestet; Alpine (musl) und NixOS werden nicht
unterstützt. Außerdem nötig: eine grafische Oberfläche mit OpenGL sowie `bash`, `find`, `awk`, `tar`,
`sha256sum` und `curl` oder `wget`. Fehlt etwas davon, nennt der Installer es.
