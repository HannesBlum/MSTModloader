#!/usr/bin/env bash
# MSTModloader - Installer fuer macOS (noch auf keinem echten Mac getestet)
#
#   bash Mac_installieren.sh
#
# 1. sucht eine installierte MST-Lernapp (Ordner mit main.pyc und app.kv) und ein dazu
#    passendes Python; nichts gefunden -> Abbruch. Bei mehreren wird die erste gefundene genommen.
# 2. kopiert den MSTModloader nach ~/.local/share/MSTModloader; ist er schon installiert,
#    wird er aktualisiert (vorhandene Mods und Einstellungen bleiben erhalten)
# 3. traegt App und Python in loader_config.json ein
# 4. legt "MST Lernapp (Mods)" in ~/Applications und den Befehl ~/.local/bin/mst-lernapp-mods an
#
# Muss mit dem Bash 3.2 von macOS laufen: kein mapfile, keine assoziativen Arrays.
set -euo pipefail

QUELLE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZIEL="$HOME/.local/share/MSTModloader"
BIN="$HOME/.local/bin"
PROGRAMM="$HOME/Applications/MST Lernapp (Mods).app"

abbruch() { echo; echo "ABBRUCH: $*" >&2; exit 1; }

echo "=== MSTModloader - Installation fuer macOS ==="
[ "$(uname -s)" = "Darwin" ] || abbruch "Dieser Installer ist nur fuer macOS."

# ---------------------------------------------------------------- 1. App + Python suchen
# Gibt das Python aus, das main.pyc im Ordner $1 ausfuehren kann (oder nichts).
passendes_python() {
    local app="$1" magic kandidat
    magic="$(head -c 4 "$app/main.pyc" | od -An -tx1 | tr -d ' \n')"
    for kandidat in "$app/../venv/bin/python" "$app/venv/bin/python" "$app/../.venv/bin/python" \
                    python3.11 python3.12 python3.13 python3; do
        command -v "$kandidat" >/dev/null 2>&1 || [ -x "$kandidat" ] || continue
        if "$kandidat" -I -c "
import importlib.util, sys
sys.exit(0 if importlib.util.MAGIC_NUMBER.hex() == '$magic' else 1)" 2>/dev/null \
           && "$kandidat" -I -c "import kivy, kivymd" >/dev/null 2>&1; then
            if [ -x "$kandidat" ]; then
                (cd "$(dirname "$kandidat")" && echo "$(pwd -P)/$(basename "$kandidat")")
            else
                command -v "$kandidat"
            fi
            return 0
        fi
    done
    return 1
}

echo "Suche die MST-Lernapp ..."
APP=""; PY=""
kandidaten() {
    # bekannter Ort zuerst; der Benutzerordner wird nicht durchsucht (macOS wuerde nach Zugriffen fragen)
    echo "$HOME/.local/share/mst-lernapp/app"
    for wurzel in "$HOME/.local/share" "$HOME/Applications" "/opt"; do
        [ -d "$wurzel" ] || continue
        find "$wurzel" -maxdepth 4 -name main.pyc -not -path "$ZIEL/*" \
             -not -path "*/MSTModloader/*" 2>/dev/null | sort | while read -r f; do
            dirname "$f"
        done
    done
}
while read -r d; do
    [ -f "$d/main.pyc" ] && [ -f "$d/app.kv" ] && [ -f "$d/learnscreen.pyc" ] || continue
    if p="$(passendes_python "$d")"; then
        APP="$(cd "$d" && pwd -P)"; PY="$p"; break
    else
        echo "  $d: gefunden, aber kein passendes Python (mit kivy/kivymd) - uebersprungen"
    fi
done < <(kandidaten | awk '!seen[$0]++')

[ -n "$APP" ] || abbruch "Keine lauffaehige MST-Lernapp gefunden (Ordner mit main.pyc, app.kv und einem Python mit kivy/kivymd in passender Version). Zuerst MST-Lernapp-Mac installieren."
echo "  App:    $APP"
echo "  Python: $PY"

# ---------------------------------------------------------------- 2. Dateien kopieren
echo "Installiere nach $ZIEL ..."
mkdir -p "$ZIEL/mods" "$ZIEL/installer"
for f in MSTModloader.py README.md DOKUMENTATION.md; do
    [ -f "$QUELLE/$f" ] && cp -f "$QUELLE/$f" "$ZIEL/$f"
done
cp -f "$QUELLE/installer/mst_exe_entpacken.py" "$QUELLE/installer/mac_app_anlegen.py" "$ZIEL/installer/"
[ -d "$QUELLE/mods/_vorlage" ] && cp -rf "$QUELLE/mods/_vorlage" "$ZIEL/mods/"

# ---------------------------------------------------------------- 3. Konfiguration
"$PY" "$ZIEL/MSTModloader.py" --einrichten --app "$APP" --python "$PY" \
    || abbruch "Einrichten fehlgeschlagen."

# ---------------------------------------------------------------- 4. Starter + Programm
mkdir -p "$BIN" "$HOME/Applications"
cat > "$BIN/mst-lernapp-mods" <<EOF
#!/bin/bash
# MST Lernapp mit MSTModloader ($ZIEL)
exec "$PY" "$ZIEL/MSTModloader.py" "\$@"
EOF
chmod +x "$BIN/mst-lernapp-mods"
VERSION="$(sed -n 's/^LOADER_VERSION = "\(.*\)"$/\1/p' "$ZIEL/MSTModloader.py")"
"$PY" -I "$ZIEL/installer/mac_app_anlegen.py" "$PROGRAMM" "de.mstmodloader.mods" "$VERSION" "$BIN/mst-lernapp-mods" \
    "$APP/icon.png" "$HOME/Library/Logs/MSTModloader.log" || abbruch "Programm konnte nicht angelegt werden."

echo
echo "Fertig."
echo "MSTModloader nach $ZIEL installiert, bitte füge deine Mods in $ZIEL/mods ein."
echo "  Start:   'MST Lernapp (Mods)' im Ordner Programme des Benutzers ($HOME/Applications) oder ueber Spotlight"
echo "           Fragt macOS nach Zugriff auf Dokumente: erlauben, dort liegen die Lerndaten."
echo "  Mods:    Ordner im Finder oeffnen: $BIN/mst-lernapp-mods --ordner"
echo "  Status:  $BIN/mst-lernapp-mods --mods"
echo "  Startet die App nicht: $HOME/Library/Logs/MSTModloader.log ansehen."
