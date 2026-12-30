#!/usr/bin/env bash
# MST-Lernapp - Installer fuer Linux (inoffiziell)
#
#   bash MST-Lernapp_installieren.sh [PFAD-ZUR-APK-ODER-ANDROID-ZIP]
#
# Die Lernapp gibt es offiziell nur fuer Windows und Android. Die Android-Version enthaelt die
# App als Python-3.11-Bytecode; dieser Installer richtet sie damit nativ unter Linux ein:
#
# 1. sucht die Android-Version ("MST-Lernapp ... Android.zip" oder die .apk); keine -> Abbruch.
#    Bei mehreren wird die neueste Version genommen (oder der als Argument angegebene Pfad).
# 2. besorgt uv (vorhandenes uv im PATH, sonst uv 0.14.0 von GitHub mit Pruefsumme)
# 3. richtet Python 3.11 und die noetigen Pakete (requirements.txt) in einer eigenen Umgebung ein
# 4. entpackt die App aus der APK nach ~/.local/share/mst-lernapp/app (die APK bleibt unveraendert)
# 5. legt den Starter "mst-lernapp" und den Menueeintrag "MST Lernapp" an
#
# Ein erneuter Aufruf aktualisiert die Installation (z. B. mit einer neueren APK). Die Lerndaten
# liegen in ~/Documents/MST_Lernapp bzw. ~/Dokumente/MST_Lernapp und werden nicht angefasst.
# Alles wird im Benutzerordner installiert, ohne Administratorrechte.
set -euo pipefail

INSTALLER_VERSION="1.0.0"
UV_VERSION="0.14.0"
declare -A UV_SHA256=(
    [x86_64]="5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9"
    [aarch64]="8c02faed8eca1fba99194a9ee56c4795ff78d894bb28559cc2898257d7a88fef"
)

QUELLE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
ZIEL="$DATA/mst-lernapp"
BIN="$HOME/.local/bin"
APPS="$DATA/applications"

abbruch() { echo; echo "ABBRUCH: $*" >&2; exit 1; }
schritt() { echo; echo "== $*"; }

echo "=== MST-Lernapp - Installation fuer Linux (Installer $INSTALLER_VERSION) ==="

# ---------------------------------------------------------------- benoetigte Werkzeuge
fehlend=()
for w in find awk sort cut tar sha256sum mktemp uname; do command -v "$w" >/dev/null 2>&1 || fehlend+=("$w"); done
command -v curl >/dev/null 2>&1 || command -v wget >/dev/null 2>&1 || fehlend+=("curl oder wget")
[ ${#fehlend[@]} -eq 0 ] || abbruch "Benoetigte Programme fehlen: ${fehlend[*]}. Bitte ueber die Paketverwaltung installieren (meist in den Paketen findutils, coreutils, gawk, tar, curl)."

# ---------------------------------------------------------------- 1. Android-Version suchen
schritt "Suche die Android-Version der Lernapp ..."
kandidaten() {
    local ort
    for ort in "$QUELLE" "$(dirname "$QUELLE")" "$HOME/Downloads" "$HOME/Desktop" "$HOME/Schreibtisch" \
               "$HOME/Documents" "$HOME/Dokumente" "$HOME"; do
        [ -d "$ort" ] || continue
        find "$ort" -maxdepth 4 -type f \( -iname "MST-Lernapp*Android*.zip" -o -iname "mst*lernapp*.apk" \) \
             -not -path "$ZIEL/*" 2>/dev/null | sort
    done
}
# Hoechste Versionsnummer im Dateinamen zuerst (2.10 vor 2.9), ohne Nummer zuletzt; bei gleicher bleibt die Reihenfolge
neueste_zuerst() {
    awk 'NF && !seen[$0]++ {
        name = $0; sub(/.*\//, "", name); v = ""
        if (match(name, /[0-9]+(\.[0-9]+)+/)) v = substr(name, RSTART, RLENGTH)
        split(v, t, ".")
        printf "%05d%05d%05d%05d%06d\t%s\n", t[1], t[2], t[3], t[4], 999999 - NR, $0
    }' | LC_ALL=C sort -r | cut -f2-
}
if [ $# -gt 0 ]; then KANDIDATEN=("$@"); else mapfile -t KANDIDATEN < <(kandidaten | neueste_zuerst); fi
[ ${#KANDIDATEN[@]} -gt 0 ] || abbruch "Keine Android-Version der MST-Lernapp gefunden (gesucht: 'MST-Lernapp*Android*.zip' oder 'mst*lernapp*.apk' in Downloads, Desktop, Dokumente und im Benutzerordner). Den Pfad kann man auch angeben: bash $0 /pfad/zur/datei.apk"
for k in "${KANDIDATEN[@]}"; do [ -f "$k" ] || abbruch "Datei nicht gefunden: $k"; done
echo "  Kandidaten: ${#KANDIDATEN[@]} (die neueste gueltige Version wird verwendet)"

# ---------------------------------------------------------------- 2. uv
schritt "Bereite uv vor ..."
mkdir -p "$ZIEL"
if command -v uv >/dev/null 2>&1; then
    UV="$(command -v uv)"
    echo "  vorhandenes uv: $UV ($("$UV" --version))"
elif [ -x "$ZIEL/uv/uv" ]; then
    UV="$ZIEL/uv/uv"
    echo "  uv aus frueherer Installation: $UV"
else
    ARCH="$(uname -m)"
    [ -n "${UV_SHA256[$ARCH]:-}" ] || abbruch "Prozessor-Architektur $ARCH wird nicht unterstuetzt (nur x86_64 und aarch64)."
    DATEI="uv-$ARCH-unknown-linux-gnu.tar.gz"
    URL="https://github.com/astral-sh/uv/releases/download/$UV_VERSION/$DATEI"
    TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
    echo "  lade uv $UV_VERSION (ca. 20 MB) ..."
    if command -v curl >/dev/null 2>&1; then curl -sSfL "$URL" -o "$TMP/$DATEI" || abbruch "Download von uv fehlgeschlagen."
    elif command -v wget >/dev/null 2>&1; then wget -q "$URL" -O "$TMP/$DATEI" || abbruch "Download von uv fehlgeschlagen."
    else abbruch "Weder curl noch wget gefunden."; fi
    echo "${UV_SHA256[$ARCH]}  $TMP/$DATEI" | sha256sum -c --quiet - || abbruch "Pruefsumme von uv stimmt nicht."
    tar xzf "$TMP/$DATEI" -C "$TMP"
    mkdir -p "$ZIEL/uv"; cp "$TMP/uv-$ARCH-unknown-linux-gnu/uv" "$ZIEL/uv/uv"; chmod +x "$ZIEL/uv/uv"
    UV="$ZIEL/uv/uv"
fi

# ---------------------------------------------------------------- 3. Python 3.11 + Pakete
schritt "Richte Python 3.11 und die Pakete ein (beim ersten Mal einige Minuten) ..."
export UV_PYTHON_INSTALL_DIR="$ZIEL/python"
PY="$ZIEL/venv/bin/python"
if ! { [ -x "$PY" ] && "$PY" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 11))' 2>/dev/null; }; then
    rm -rf "$ZIEL/venv"
    "$UV" venv --quiet --python 3.11 "$ZIEL/venv" || abbruch "Python 3.11 konnte nicht eingerichtet werden."
fi
"$UV" pip install --quiet --python "$PY" -r "$QUELLE/requirements.txt" \
    || abbruch "Pakete konnten nicht installiert werden (Internetverbindung pruefen)."
"$PY" -I -c "import kivy, kivymd, openpyxl, plyer, PIL" 2>/dev/null || abbruch "Pakete installiert, aber nicht ladbar."

# ---------------------------------------------------------------- 4. App aus der APK entpacken
schritt "Entpacke die App ..."
"$PY" -I - "$ZIEL/app" "${KANDIDATEN[@]}" <<'PYEOF' || abbruch "Keine der gefundenen Dateien enthaelt eine gueltige MST-Lernapp."
import io, shutil, sys, tarfile, zipfile
from pathlib import Path

ziel = Path(sys.argv[1])
MAGIC_311 = b"\xa7\x0d\x0d\x0a"

def apk_bytes(pfad):
    """Inhalt der APK; bei einer zip (z. B. 'MST-Lernapp 2.3.2 Android.zip') die erste .apk darin."""
    with zipfile.ZipFile(pfad) as z:
        if "assets/private.tar" in z.namelist():
            return Path(pfad).read_bytes(), Path(pfad).name
        apks = sorted(n for n in z.namelist() if n.lower().endswith(".apk"))
        if not apks:
            raise ValueError("keine .apk enthalten")
        return z.read(apks[0]), apks[0]

for kandidat in sys.argv[2:]:
    try:
        daten, name = apk_bytes(kandidat)
        with zipfile.ZipFile(io.BytesIO(daten)) as apk:
            tar_daten = apk.read("assets/private.tar")
        with tarfile.open(fileobj=io.BytesIO(tar_daten)) as tar:
            namen = tar.getnames()
            if "main.pyc" not in namen or "app.kv" not in namen:
                raise ValueError("main.pyc/app.kv fehlen")
            if tar.extractfile("main.pyc").read(4) != MAGIC_311:
                raise ValueError("App ist nicht fuer Python 3.11 gebaut")
            neu = ziel.with_name(ziel.name + ".neu")
            shutil.rmtree(neu, ignore_errors=True)
            neu.mkdir(parents=True)
            tar.extractall(neu, filter="data")
        alt = ziel.with_name(ziel.name + ".alt")
        shutil.rmtree(alt, ignore_errors=True)
        if ziel.exists():
            ziel.rename(alt)
        neu.rename(ziel)
        shutil.rmtree(alt, ignore_errors=True)
        print(f"  App aus {kandidat} ({name}) nach {ziel} entpackt")
        sys.exit(0)
    except Exception as e:
        print(f"  {kandidat}: uebersprungen ({e})")
sys.exit(1)
PYEOF

# ---------------------------------------------------------------- 5. Starter + Menueeintrag
schritt "Lege Starter und Menueeintrag an ..."
mkdir -p "$BIN" "$APPS"
if [ -f "$BIN/mst-lernapp" ] && grep -q "MSTModloader" "$BIN/mst-lernapp"; then
    echo "  $BIN/mst-lernapp startet bereits ueber den MSTModloader - bleibt unveraendert"
else
    cat > "$BIN/mst-lernapp" <<EOF
#!/bin/bash
# MST Lernapp (eingerichtet von MST-Lernapp_installieren.sh $INSTALLER_VERSION)
cd "$ZIEL/app" && exec "$PY" main.pyc "\$@"
EOF
    chmod +x "$BIN/mst-lernapp"
    cat > "$APPS/mst-lernapp.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=MST Lernapp
Comment=Lernapp MST: Prozesse & Bauelemente
Exec=$BIN/mst-lernapp
Icon=$ZIEL/app/icon.png
Terminal=false
Categories=Education;
StartupWMClass=MSTLernapp
EOF
    command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true
fi

echo
echo "Fertig."
echo "MST Lernapp nach $ZIEL installiert."
echo "  Start:   Menue -> 'MST Lernapp'  oder  mst-lernapp"
echo "  Beim ersten Start in der App den Fragenkatalog (xlsx) und die Grafiken (zip) importieren."
echo "  Mods:    danach den MSTModloader fuer Linux installieren (findet diese Installation automatisch)."
case ":$PATH:" in *":$BIN:"*) ;; *) echo "  Hinweis: $BIN ist nicht im PATH; Start dann ueber das Menue.";; esac
