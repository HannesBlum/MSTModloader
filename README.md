# MSTModloader

Erweiterungen (Mods) für die MST-Lernapp, ohne die App selbst zu verändern.

Achtung: Alles hiervon habe ich gevibecoded, um Probleme, die mich gestört haben, zu lösen.

Support für Windows, Ports für Linux und Mac (Mac ungetestet, Issue #21), leider kein Support für Android.

Version 1.0.0 ist die erste öffentliche Version. Unter Linux ist sie getestet. Unter Windows lief eine frühere
Beta, 1.0.0 selbst ist dort noch nicht getestet (Issue #18).

## Downloads

| Paket | Kurz |
|-------|------|
| [MST-Lernapp-Linux-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/MST-Lernapp-Linux-1.0.0.zip) | Richtet die Lernapp aus der eigenen Android-Version nativ unter Linux ein, ohne Mods. |
| [MST-Lernapp-Mac-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/MST-Lernapp-Mac-1.0.0.zip) | Dasselbe für Mac (ungetestet, Issue #21). |
| MSTModloader 1.0.0: 
[Windows](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/MSTModloader-1.0.0-Windows.zip) · [Linux](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/MSTModloader-1.0.0-Linux.zip) · [Mac](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/MSTModloader-1.0.0-Mac.zip) | Lädt Mods aus `mods/` für die Lernapp. |
| [teilpunktemod-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/teilpunktemod-1.0.0.zip) | Mod: Teilpunkte wie „0,5 + 0,5“ einzeln abhaken, beim Lernen und in der Klausur-Bewertung. |
| [keyboardonly-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/keyboardonly-1.0.0.zip) | Mod: die App komplett mit der Tastatur bedienen, ohne Maus. |
| [betterstatistics-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/betterstatistics-1.0.0.zip) | Mod: Lernfortschritt pro Tag mit Trend bis zur Klausur, Lernzeit und Effizienz. |

Reihenfolge: (unter Linux und auf dem Mac zuerst die App einrichten) → MSTModloader installieren → Mods in `mods/` entpacken.
Ausführliche Dokumentation, auch zum Schreiben eigener Mods: [DOKUMENTATION.md](DOKUMENTATION.md).

---

## 0. Installation mit einem KI-Agenten

Statt selbst zu installieren, kann ein KI-Agent mit Zugriff auf deinen Rechner das erledigen, z. B. Claude Code
oder ein anderer Coding-Agent im Terminal. Ein reiner Chat ohne Terminal kann nichts installieren.
Lade vorher die Pakete oben herunter. Unter Linux und auf dem Mac brauchst du außerdem deine Android-Version der Lernapp, unter Windows die entpackte `MSTLernapp….exe`.
Dann kopiere diesen Prompt in deinen Agenten:

```text
Installiere mir bitte die MST-Lernapp mit dem MSTModloader und den Mods, die ich heruntergeladen habe. Du darfst dafür
Befehle auf meinem Rechner ausführen. Sag mir vor jedem Schritt kurz, was du vorhast.

Die Pakete habe ich heruntergeladen, meist liegen sie in Downloads:
- MST-Lernapp-Linux-<Version>.zip (nur für Linux) oder MST-Lernapp-Mac-<Version>.zip (nur für Mac)
- MSTModloader-<Version>-Windows.zip, MSTModloader-<Version>-Linux.zip oder MSTModloader-<Version>-Mac.zip (nicht zwingend, nur für Mods)
- Mods: teilpunktemod-<Version>.zip, keyboardonly-<Version>.zip und/oder betterstatistics-<Version>.zip (benötigen den Modloader)

So gehst du vor:
1. Stelle fest, ob ich Windows, Linux oder einen Mac nutze, und finde die passenden zips. Fehlt eins, frag mich
   (von den Mods reicht eine).
2. Nur Linux und Mac: Gibt es ~/.local/bin/mst-lernapp noch nicht, entpacke MST-Lernapp-Linux bzw. MST-Lernapp-Mac in einen eigenen
   Ordner und führe dort "bash MST-Lernapp_installieren.sh" aus. Der Installer sucht meine
   Android-Version der App (MST-Lernapp…Android.zip oder .apk). Findet er sie nicht, frag mich nach
   dem Pfad und übergib ihn als Argument.
3. Falls vorhanden, Entpacke den MSTModloader in einen eigenen Ordner und führe den Installer aus:
   - Linux: bash Linux_installieren.sh
   - Mac: bash Mac_installieren.sh
   - Windows: powershell -NoProfile -ExecutionPolicy Bypass -File installer\install_windows.ps1
     (nicht die .bat, die wartet am Ende auf einen Tastendruck). Die MSTLernapp-exe muss vorher
     aus ihrer zip entpackt sein; findet der Installer sie nicht, frag mich, wo sie liegt.
4. Falls vorhanden, Entpacke jede Mod-zip in den Ordner mods des installierten Loaders, sodass z. B.
   mods/teilpunktemod/mod.py entsteht:
   - Linux und Mac: ~/.local/share/MSTModloader/mods
   - Windows: %LOCALAPPDATA%\MSTModloader\mods
5. Prüfe, dass Loader und Mods als aktiv gemeldet werden:
   - Linux und Mac: ~/.local/bin/mst-lernapp-mods --mods
   - Windows: "%LOCALAPPDATA%\MSTModloader\python\python.exe" "%LOCALAPPDATA%\MSTModloader\MSTModloader.py" --mods
6. Sag mir am Ende, was installiert wurde und wie ich die App mit Mods starte.

Wichtig: Lösche oder ändere nichts in Dokumente/MST_Lernapp (meine Lerndaten) und nichts an der
originalen App. Verwende keine Administratorrechte. Bricht ein Installer ab, zeig mir die Meldung,
statt sie zu umgehen.
```

## 1. Lernapp unter Linux / Mac

Die Lernapp gibt es offiziell nur für Windows und Android. Dieses Paket richtet die **Android-Version**
nativ unter Linux ein. Die App wird nicht mitgeliefert, man braucht die eigene
`MST-Lernapp … Android.zip` (oder die `.apk`). Mods sind dabei noch nicht aktiv, dafür danach den MSTModloader installieren.

### Lernapp für Linux (MST-Lernapp-Linux)

1. zip entpacken, `bash MST-Lernapp_installieren.sh` ausführen.
   - Gesucht wird die Android-zip/-apk im Paketordner, in Downloads, Desktop, Dokumente und im Benutzerordner.
     Ohne Fund bricht der Installer ab, bei mehreren nimmt er die neueste Version (Nummer im Dateinamen). Man kann den Pfad auch angeben:
     `bash MST-Lernapp_installieren.sh /pfad/zur/app.apk`
   - Python muss nicht installiert sein. Python 3.11 und die Pakete richtet der Installer selbst über `uv` ein (Internet nötig, ohne Administratorrechte).
2. Starten über das Menü „MST Lernapp“ oder `mst-lernapp`. Beim ersten Start den Fragenkatalog (xlsx) und die Grafiken (zip) importieren.

Installiert wird nach `~/.local/share/mst-lernapp`. Ein erneuter Aufruf aktualisiert die Installation.

Getestet wurde mit Fedora, Ubuntu 24.04, Debian 12, Arch Linux und openSUSE Tumbleweed, jeweils x86_64.
Alpine und NixOS werden nicht unterstützt.

### Lernapp für Mac (MST-Lernapp-Mac)

**Noch auf keinem echten Mac getestet (Issue #21).** Funktioniert wie unter Linux, für Apple Silicon und Intel ab macOS 11:

1. zip entpacken. Im Terminal `bash ` tippen, `MST-Lernapp_installieren.sh` ins Fenster ziehen, Enter drücken.
   Die Android-zip/-apk sucht der Installer in Downloads, Schreibtisch und Dokumente (Zugriff erlauben).
2. „MST Lernapp“ über Spotlight oder aus `~/Applications` starten, den Zugriff auf Dokumente erlauben, dann
   Fragenkatalog und Grafiken importieren.

Startet die App nicht, hilft `~/Library/Logs/MST-Lernapp.log`.

## 2. MSTModloader

Startet die vorhandene Lernapp und lädt vorher die Mods aus `mods/`. Ohne Mods läuft die App wie gewohnt.
Unten im Hauptmenü der App steht, ob der Loader aktiv ist und wie viele Mods geladen wurden.

### Installation

Der Installer sucht eine vorhandene Lernapp. Findet er keine, bricht er ab. Bei mehreren nimmt er unter Windows die neueste Version, unter Linux und auf dem Mac die erste eingerichtete App,
welche das ist, steht danach in `loader_config.json`. Ein erneuter Aufruf aktualisiert den Loader,
installierte Mods und Einstellungen bleiben erhalten.

**Windows**
1. zip vollständig entpacken, dann `Windows_installieren.bat` doppelklicken.
   - Gesucht wird `MSTLernapp*.exe` auf dem Desktop, in Downloads, Dokumente, OneDrive, Programme und im Benutzerordner.
     Die exe muss dafür schon aus ihrer zip entpackt sein.
   - Installiert wird nach `%LOCALAPPDATA%\MSTModloader`. Der Installer lädt einmalig das offizielle Python 3.12.10
     von python.org (ca. 11 MB, mit Prüfsumme) und entpackt die exe nach `…\MSTModloader\app`. Die exe selbst bleibt unverändert.
2. Starten über „MST Lernapp (Mods)“ auf dem Desktop oder im Startmenü. Im Startmenüordner „MST Lernapp Mods“ gibt es
   außerdem *ohne Mods*, *MSTModloader ein-aus* und *Mod-Ordner öffnen*.

**Linux**
1. zip entpacken, `bash Linux_installieren.sh` ausführen.
   Er braucht eine eingerichtete Lernapp, z. B. aus Abschnitt 1.
2. Starten über das Menü „MST Lernapp (Mods)“ oder `mst-lernapp-mods`. Der Starter `mst-lernapp` bleibt unverändert und startet die App ohne Mods.

**Mac** (noch auf keinem echten Mac getestet, Issue #21)
1. zip entpacken, im Terminal `bash Mac_installieren.sh` ausführen. Er braucht die Lernapp aus Abschnitt 1.
2. „MST Lernapp (Mods)“ über Spotlight oder aus `~/Applications` starten. Mods kommen nach `~/.local/share/MSTModloader/mods`,
   den Ordner öffnet `~/.local/bin/mst-lernapp-mods --ordner`.

**Android** wird nicht unterstützt: Eine Android-App kann man nicht von außen erweitern.

### Einstellungen

**`loader_config.json`** (von Hand bearbeiten)

| Schlüssel      | Bedeutung |
|----------------|-----------|
| `app_ordner`   | Ordner der Lernapp mit `main.pyc`. Bei mehreren Installationen hier die gewünschte eintragen. |
| `python`       | Python, mit dem diese App läuft. |
| `app_exe`      | Nur Windows: die Original-exe, aus der `app_ordner` entpackt wird. Ändert sie sich, wird beim nächsten Start neu entpackt. |
| `loader_aktiv` | `false`: Die App startet ganz normal, ohne Mods und ohne Hinweis im Hauptmenü. |

**`mod_config.json`** wird bei jedem Start automatisch angepasst: Neue Mod-Ordner werden mit `"laden": true` eingetragen,
entfernte ausgetragen. Mit `"laden": false` wird eine Mod nicht geladen, bleibt aber im Ordner.

### Bedienung im Terminal

`START` steht unter Linux für `mst-lernapp-mods`, auf dem Mac für `~/.local/bin/mst-lernapp-mods`, unter Windows für
`%LOCALAPPDATA%\MSTModloader\python\python.exe %LOCALAPPDATA%\MSTModloader\MSTModloader.py`.

| Befehl | Wirkung |
|--------|---------|
| `START` | App mit Mods starten |
| `START --ohne-mods` | einmalig ohne Mods |
| `START --mods` | Status von Loader und Mods |
| `START --mod NAME an\|aus\|umschalten` | eine Mod ein- oder ausschalten |
| `START --loader an\|aus\|umschalten` | den Loader ein- oder ausschalten |

### Deinstallieren

- Windows: den Ordner `%LOCALAPPDATA%\MSTModloader`, die Desktop-Verknüpfung und den Startmenüordner „MST Lernapp Mods“ löschen.
- Linux: `~/.local/share/MSTModloader`, `~/.local/bin/mst-lernapp-mods` und `~/.local/share/applications/mst-lernapp-mods.desktop` löschen.
- Mac: `~/.local/share/MSTModloader`, `~/.local/bin/mst-lernapp-mods` und `~/Applications/MST Lernapp (Mods).app` löschen.

Die Lerndaten liegen bei der App in „Dokumente/MST_Lernapp“ und bleiben erhalten.

## 3. Teilpunkte-Mod (teilpunktemod)

**Funktiniert nur mit der mitgelieferten xlsx**

Bei Antworten, deren Punkte im Fragenkatalog als Summe angegeben sind (z. B. „0,5 + 0,5“), zeigt die Mod unter der
Antwort eingerückte Checkboxen für jeden Teilpunkt, mit einer kurzen Beschreibung, wofür es ihn gibt. Das betrifft
212 Antworten mit zusammen 569 Teilpunkten (211 davon zeigt die App an, siehe Issue #14).
Die Mod braucht die mitgelieferte xlsx-Kopie, die die Teilpunkte beinhaltet, sie liegt in `daten/` und muss importiert werden.
- Der Haken an der Antwort setzt alle Teilpunkte. Einzelne Teilpunkte zählen nur ihren Anteil.
- Das gilt beim Lernen, beim Themen-Lernen und in der Klausur-Bewertung.
- Statistik und die Erkennung schwieriger Fragen bekommen die genaue Punktzahl.

**Installation:** die zip in den Ordner `mods/` des MSTModloaders entpacken, sodass `mods/teilpunktemod/mod.py` entsteht.
Beim nächsten Start wird die Mod automatisch eingetragen und geladen, dann noch die Daten importieren. Zum Entfernen den Ordner löschen.

## 4. Keyboardonly (keyboardonly)

Mit dieser Mod bedienst du die App komplett ohne Maus. Das ausgewählte Element hat einen breiteren Rand.

| Taste | Wirkung |
|-------|---------|
| Pfeil hoch / runter | zum vorigen / nächsten Button, Kästchen oder Feld springen |
| Pfeil links / rechts | vorige / nächste Frage |
| Enter | Button auslösen, Kästchen abhaken oder Textfeld öffnen |
| Enter im Antwortfeld | Lernen: Lösung anzeigen. Klausur: Antwort speichern und nächste Frage |
| Umschalt+Enter | Absatz in der Antwort |
| Esc | Textfeld verlassen, Dialog schließen oder zurück |

- Bei jeder neuen Frage ist das Antwortfeld schon ausgewählt: Enter, Antwort tippen, Enter für die Lösung,
  Kästchen abhaken, Pfeil rechts für die nächste Frage.
- Beim Schreiben bewegen die Pfeiltasten den Cursor.
- Ist die Lösung sichtbar, speichert Pfeil rechts deine Häkchen als Bewertung und geht weiter, genau wie „Bestätigen“.
- Im Bildzoom verschieben die Pfeile das Bild. Zu den Buttons kommst du dort mit Tab.
- Strg+H zeigt alle Tasten. Die Maus funktioniert weiter.

**Installation:** [keyboardonly-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/keyboardonly-1.0.0.zip) in den Ordner `mods/` des MSTModloaders entpacken, sodass
`mods/keyboardonly/mod.py` entsteht. Beim nächsten Start wird die Mod automatisch geladen. Zum Entfernen den Ordner löschen.
Braucht MSTModloader 1.0.0 oder neuer. Unter Windows noch nicht getestet (Issue #18).

## 5. Betterstatistics (betterstatistics)

Diese Mod ergänzt oben auf der Statistikseite eine Karte mit zwei Graphen. Ein Knopf wechselt zwischen ihnen:

- **Lernfortschritt** pro Tag, mit Trend bis zur Klausur und dem Datum, an dem du bei gleichem Tempo 100 % erreichst.
  Es zählt das letzte Ergebnis jeder Frage, der Trend nutzt die letzten 14 Tage.
- **Lernzeit** pro Tag. Nach 5 Minuten ohne Taste oder Klick pausiert die Uhr, Lernen bis 4 Uhr zählt zum Vortag.

Darunter steht die Effizienz dieser Woche (Fortschritt pro Stunde). Mit der Maus oder per Tippen siehst du den Wert eines Tages.
Tage vor der Installation werden aus dem App-Log geschätzt (blasse Balken).

**Klausurdatum ändern:** `mods/betterstatistics/einstellungen.json` bearbeiten (Format JJJJ-MM-TT) und die App neu starten.

**Installation:** [betterstatistics-1.0.0.zip](https://github.com/HannesBlum/MSTModloader/releases/download/v1.0.0/betterstatistics-1.0.0.zip) in den Ordner `mods/` des MSTModloaders entpacken, sodass
`mods/betterstatistics/mod.py` entsteht. Beim nächsten Start wird die Mod automatisch geladen. Zum Entfernen den Ordner löschen.
Braucht MSTModloader 1.0.0 oder neuer. Unter Windows noch nicht getestet (Issue #18).

---

Bekannte Einschränkungen stehen in den [Issues](https://github.com/HannesBlum/MSTModloader/issues).

## Lizenz

Der Code steht unter der [MIT-Lizenz](LICENSE). Ausgenommen sind die Inhalte des MST-Fragenkatalogs und alles, was daraus
abgeleitet ist: `mods/teilpunktemod/daten/` und die Beschreibungen in `mods/teilpunktemod/quelle/labels.py`
(siehe [LIZENZ.md](mods/teilpunktemod/LIZENZ.md)). Die MST-Lernapp selbst ist nicht Teil dieses Projekts und wird nicht mitgeliefert.

---

MSTModloader, Mods und Dokumentation wurden von **Claude** und **Hannes** erstellt.
