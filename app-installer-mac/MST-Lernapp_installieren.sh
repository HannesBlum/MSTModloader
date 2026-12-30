#!/usr/bin/env bash
# MST-Lernapp - Installer fuer macOS (inoffiziell, noch auf keinem echten Mac getestet)
#
#   bash MST-Lernapp_installieren.sh [ANDROID-ZIP ODER APK]
#
# Richtet die Android-Version der Lernapp nativ auf dem Mac ein (Apple Silicon und Intel):
# 1. sucht die eigene Android-Version (zip oder apk)
# 2. holt uv, falls es fehlt (mit Pruefsumme), und richtet damit Python 3.11 und die Pakete ein
# 3. entpackt die App nach ~/.local/share/mst-lernapp/app (wie unter Linux)
# 4. legt "MST Lernapp" in ~/Applications und den Befehl ~/.local/bin/mst-lernapp an
#
# Muss mit dem Bash 3.2 von macOS laufen: kein mapfile, keine assoziativen Arrays.
set -euo pipefail

INSTALLER_VERSION="1.0.0"
UV_VERSION="0.14.0"
UV_SHA256_aarch64="9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1"
UV_SHA256_x86_64="07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45"

QUELLE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZIEL="$HOME/.local/share/mst-lernapp"
BIN="$HOME/.local/bin"
PROGRAMM="$HOME/Applications/MST Lernapp.app"

abbruch() { echo; echo "ABBRUCH: $*" >&2; exit 1; }
schritt() { echo; echo "== $*"; }
# Datei aus dem Paket; beim Start direkt aus dem Repository liegt sie im Ordner $2
beilage() {
    if [ -f "$QUELLE/$1" ]; then echo "$QUELLE/$1"
    elif [ -f "$QUELLE/../$2/$1" ]; then echo "$QUELLE/../$2/$1"
    else return 1; fi
}

echo "=== MST-Lernapp - Installation fuer macOS (Installer $INSTALLER_VERSION) ==="
[ "$(uname -s)" = "Darwin" ] || abbruch "Dieser Installer ist nur fuer macOS."
REQUIREMENTS="$(beilage requirements.txt app-installer-linux)" || abbruch "requirements.txt fehlt. Bitte die zip vollstaendig entpacken."
APP_ANLEGEN="$(beilage mac_app_anlegen.py installer)" || abbruch "mac_app_anlegen.py fehlt. Bitte die zip vollstaendig entpacken."
DATEIDIALOG="$(beilage mac_dateidialog.py app-installer-mac)" || abbruch "mac_dateidialog.py fehlt. Bitte die zip vollstaendig entpacken."

# ---------------------------------------------------------------- 1. Android-Version suchen
schritt "Suche die Android-Version der Lernapp ..."
suche() {   # ORDNER TIEFE
    [ -d "$1" ] || return 0
    find "$1" -maxdepth "$2" -type f \( -iname "MST-Lernapp*Android*.zip" -o -iname "mst*lernapp*.apk" \) 2>/dev/null | sort
}
kandidaten() {
    suche "$QUELLE" 4; suche "$(dirname "$QUELLE")" 2
    suche "$HOME/Downloads" 4; suche "$HOME/Desktop" 4; suche "$HOME/Documents" 4
    suche "$HOME" 1         # nicht tiefer: macOS wuerde nach Zugriff auf Fotos, Kontakte usw. fragen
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
KANDIDATEN=()
if [ $# -gt 0 ]; then
    KANDIDATEN=("$@")
else
    while IFS= read -r k; do KANDIDATEN+=("$k"); done < <(kandidaten | neueste_zuerst)
fi
[ ${#KANDIDATEN[@]} -gt 0 ] || abbruch "Keine Android-Version der MST-Lernapp gefunden (gesucht: 'MST-Lernapp*Android*.zip' oder 'mst*lernapp*.apk' in Downloads, Schreibtisch, Dokumente und im Benutzerordner). Hat macOS nach Zugriff auf diese Ordner gefragt, muss er erlaubt sein. Den Pfad kann man auch angeben: bash $0 /pfad/zur/datei.apk"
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
    # uname meldet in einem Rosetta-Terminal x86_64, sysctl nennt den echten Prozessor
    if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = "1" ]; then
        ARCH="aarch64"; SHA="$UV_SHA256_aarch64"
    else
        ARCH="x86_64"; SHA="$UV_SHA256_x86_64"
    fi
    DATEI="uv-$ARCH-apple-darwin.tar.gz"
    TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
    echo "  lade uv $UV_VERSION fuer $ARCH (ca. 20 MB) ..."
    curl -sSfL "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/$DATEI" -o "$TMP/$DATEI" \
        || abbruch "Download von uv fehlgeschlagen."
    [ "$(shasum -a 256 "$TMP/$DATEI" | awk '{print $1}')" = "$SHA" ] || abbruch "Pruefsumme von uv stimmt nicht."
    tar xzf "$TMP/$DATEI" -C "$TMP"
    mkdir -p "$ZIEL/uv"; cp "$TMP/uv-$ARCH-apple-darwin/uv" "$ZIEL/uv/uv"; chmod +x "$ZIEL/uv/uv"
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
"$UV" pip install --quiet --python "$PY" -r "$REQUIREMENTS" \
    || abbruch "Pakete konnten nicht installiert werden (Internetverbindung pruefen)."
"$PY" -I -c "import kivy, kivymd, openpyxl, plyer, PIL" 2>/dev/null || abbruch "Pakete installiert, aber nicht ladbar."
# Der Datei-Dialog von plyer funktioniert mit der App nicht (Begruendung in mac_dateidialog.py)
PLYER="$("$PY" -I -c 'import plyer; print(plyer.__path__[0])')"
rm -f "$PLYER/platforms/macosx/filechooser.py"      # uv verlinkt Dateien evtl. mit seinem Cache: nie hineinschreiben
cp "$DATEIDIALOG" "$PLYER/platforms/macosx/filechooser.py" || abbruch "Datei-Dialog konnte nicht eingerichtet werden."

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

# ---------------------------------------------------------------- 5. Starter + Programm
schritt "Lege Starter und Programm an ..."
mkdir -p "$BIN" "$HOME/Applications"
if [ -f "$BIN/mst-lernapp" ] && grep -q "MSTModloader" "$BIN/mst-lernapp"; then
    echo "  $BIN/mst-lernapp startet bereits ueber den MSTModloader - bleibt unveraendert"
else
    cat > "$BIN/mst-lernapp" <<EOF
#!/bin/bash
# MST Lernapp (eingerichtet von MST-Lernapp_installieren.sh $INSTALLER_VERSION)
cd "$ZIEL/app" && exec "$PY" main.pyc "\$@"
EOF
    chmod +x "$BIN/mst-lernapp"
fi
"$PY" -I "$APP_ANLEGEN" "$PROGRAMM" "de.mstmodloader.lernapp" "$INSTALLER_VERSION" "$BIN/mst-lernapp" \
    "$ZIEL/app/icon.png" "$HOME/Library/Logs/MST-Lernapp.log" || abbruch "Programm konnte nicht angelegt werden."

echo
echo "Fertig."
echo "MST Lernapp nach $ZIEL installiert."
echo "  Start:   'MST Lernapp' im Ordner Programme des Benutzers ($HOME/Applications) oder ueber Spotlight"
echo "           Fragt macOS nach Zugriff auf Dokumente: erlauben, dort liegen die Lerndaten."
echo "  Beim ersten Start in der App den Fragenkatalog (xlsx) und die Grafiken (zip) importieren."
echo "  Mods:    danach den MSTModloader fuer Mac installieren (findet diese Installation automatisch)."
echo "  Startet die App nicht: $HOME/Library/Logs/MST-Lernapp.log ansehen."
