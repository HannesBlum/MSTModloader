#!/usr/bin/env bash
# MSTModloader - Installer fuer Linux
#
#   bash Linux_installieren.sh
#
# 1. sucht eine installierte MST-Lernapp (Ordner mit main.pyc und app.kv) und ein dazu
#    passendes Python (gleiche Bytecode-Version, kivy + kivymd installiert);
#    nichts gefunden -> Abbruch. Bei mehreren wird die erste gefundene genommen.
# 2. kopiert den MSTModloader nach ~/.local/share/MSTModloader; ist er schon installiert,
#    wird er aktualisiert (vorhandene Mods und Einstellungen bleiben erhalten)
# 3. traegt App und Python in loader_config.json ein
# 4. legt den Starter "mst-lernapp-mods" und einen Menueeintrag "MST Lernapp (Mods)" an
set -euo pipefail

QUELLE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZIEL="${XDG_DATA_HOME:-$HOME/.local/share}/MSTModloader"
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

abbruch() { echo; echo "ABBRUCH: $*" >&2; exit 1; }

echo "=== MSTModloader - Installation fuer Linux ==="

# ---------------------------------------------------------------- benoetigte Werkzeuge
fehlend=()
for w in find awk sort od head tr; do command -v "$w" >/dev/null 2>&1 || fehlend+=("$w"); done
[ ${#fehlend[@]} -eq 0 ] || abbruch "Benoetigte Programme fehlen: ${fehlend[*]}. Bitte ueber die Paketverwaltung installieren (meist in den Paketen findutils, coreutils, gawk, tar, curl)."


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
    # bekannte Orte zuerst, danach Suche in ueblichen Ordnern
    for d in "$HOME/.local/share/mst-lernapp/app" "/opt/mst-lernapp/app"; do
        [ -f "$d/main.pyc" ] && echo "$d"
    done
    for wurzel in "${XDG_DATA_HOME:-$HOME/.local/share}" "$HOME/Applications" "$HOME/Apps" \
                  "$HOME/.local/opt" "/opt" "$HOME"; do
        [ -d "$wurzel" ] || continue
        find "$wurzel" -maxdepth 4 -name main.pyc -path "*" -not -path "$ZIEL/*" \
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

[ -n "$APP" ] || abbruch "Keine lauffaehige MST-Lernapp gefunden (Ordner mit main.pyc, app.kv und einem Python mit kivy/kivymd in passender Version)."
echo "  App:    $APP"
echo "  Python: $PY"

# ---------------------------------------------------------------- 2. Dateien kopieren
echo "Installiere nach $ZIEL ..."
mkdir -p "$ZIEL/mods" "$ZIEL/installer"
for f in MSTModloader.py README.md DOKUMENTATION.md; do
    [ -f "$QUELLE/$f" ] && cp -f "$QUELLE/$f" "$ZIEL/$f"
done
cp -f "$QUELLE/installer/mst_exe_entpacken.py" "$ZIEL/installer/"
[ -d "$QUELLE/mods/_vorlage" ] && cp -rf "$QUELLE/mods/_vorlage" "$ZIEL/mods/"

# ---------------------------------------------------------------- 3. Konfiguration
"$PY" "$ZIEL/MSTModloader.py" --einrichten --app "$APP" --python "$PY" \
    || abbruch "Einrichten fehlgeschlagen."

# ---------------------------------------------------------------- 4. Starter + Menueeintrag
mkdir -p "$BIN" "$APPS"
cat > "$BIN/mst-lernapp-mods" <<EOF
#!/bin/bash
# MST Lernapp mit MSTModloader ($ZIEL)
exec "$PY" "$ZIEL/MSTModloader.py" "\$@"
EOF
chmod +x "$BIN/mst-lernapp-mods"

ICON="mst-lernapp"
for i in "$APP/icon.png" "$APP/data/icon.png" "$APP/assets/icon.png"; do
    [ -f "$i" ] && ICON="$i" && break
done

cat > "$APPS/mst-lernapp-mods.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=MST Lernapp (Mods)
Comment=MST-Lernapp mit MSTModloader
Exec=$BIN/mst-lernapp-mods
Icon=$ICON
Terminal=false
Categories=Education;
StartupWMClass=MSTLernapp
Actions=OhneMods;LoaderUmschalten;ModOrdner;

[Desktop Action OhneMods]
Name=Ohne Mods starten
Exec=$BIN/mst-lernapp-mods --ohne-mods

[Desktop Action LoaderUmschalten]
Name=MSTModloader ein/aus
Exec=$BIN/mst-lernapp-mods --loader umschalten

[Desktop Action ModOrdner]
Name=Mod-Ordner öffnen
Exec=$BIN/mst-lernapp-mods --ordner
EOF
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true

echo
echo "Fertig."
echo "MSTModloader nach $ZIEL installiert, bitte füge deine Mods in $ZIEL/mods ein."
echo "  Start:   Menue -> 'MST Lernapp (Mods)'  oder  mst-lernapp-mods"
echo "  Status:  mst-lernapp-mods --mods"
case ":$PATH:" in *":$BIN:"*) ;; *) echo "  Hinweis: $BIN ist nicht im PATH; Start dann ueber das Menue.";; esac
