#!/usr/bin/env bash
# Alle Tests des MSTModloaders und der Mods (Linux).
# Mit mutter (GNOME) laufen sie auf einem eigenen, unsichtbaren Bildschirm: Sie stoeren nicht, und
# Tastendruecke des Nutzers koennen sie nicht verfaelschen (Issue #15). Sonst auf dem normalen Display.
# Arbeitet nur mit einer KOPIE der Lerndaten in einem temporaeren Test-HOME und prueft am Ende,
# dass die echten Daten unveraendert sind.
#
#   bash tests/alle_tests.sh            # Loader aus diesem Repository
#   LOADER=/pfad/MSTModloader.py bash tests/alle_tests.sh   # z. B. eine installierte Kopie
#   SICHTBAR=1 bash tests/alle_tests.sh   # Fenster anzeigen (dabei nicht tippen oder klicken)
#
# Voraussetzung: Lernapp eingerichtet (~/.local/share/mst-lernapp, z. B. per App-Installer)
# und Lerndaten mit importiertem Fragenkatalog in ~/Documents/MST_Lernapp.
set -u
if [ -z "${SICHTBAR:-}" ] && command -v mutter >/dev/null && command -v dbus-run-session >/dev/null; then
  ERGEBNIS="$(mktemp)"
  SICHTBAR=1 dbus-run-session -- mutter --headless --wayland --wayland-display "mst-test-$$" \
    --virtual-monitor 1280x1000 -- bash -c 'bash "$0"; echo $? > "$1"' "$0" "$ERGEBNIS" 2>/dev/null
  ERG="$(cat "$ERGEBNIS")"; rm -f "$ERGEBNIS"
  [ -n "$ERG" ] && exit "$ERG"
  echo "Unsichtbarer Bildschirm nicht verfuegbar, Tests laufen sichtbar (bitte nicht tippen oder klicken)"
fi
HIER="$(cd "$(dirname "$0")" && pwd)"; ML="$(dirname "$HIER")"
APP="${MST_APP:-$HOME/.local/share/mst-lernapp}"; PY="$APP/venv/bin/python"
DATEN="$HOME/Documents/MST_Lernapp"; LOADER="${LOADER:-$ML/MSTModloader.py}"
[ -x "$PY" ] || { echo "Keine Lernapp in $APP (venv fehlt)"; exit 2; }
[ -d "$DATEN" ] || { echo "Keine Lerndaten in $DATEN"; exit 2; }

T="$(mktemp -d)"; trap 'rm -rf "$T"; find "$ML" -name __pycache__ -not -path "*/.git/*" -exec rm -rf {} + 2>/dev/null' EXIT
MODS="$(dirname "$LOADER")/mods"
VORHER="$(find "$DATEN" -type f -printf '%p %T@ %s\n' | sort | sha256sum)"
# lauf NAME SKRIPT: im Hintergrund, mit eigener Datenkopie, hoechstens 5 gleichzeitig
lauf() {
  while [ "$(jobs -rp | wc -l)" -ge 5 ]; do wait -n; done
  mkdir -p "$T/home_$1/Documents"; cp -a "$DATEN" "$T/home_$1/Documents/"
  app_test "$1" "$2" > "$T/$1.log" 2>&1 &
}
app_test() { KIVY_NO_ARGS=1 HOME="$T/home_$1" MST_LERNAPP_DIR="$APP/app" LOADER="$LOADER" timeout 240 "$PY" -I "$2"; }

echo "Loader: $LOADER"
python3 -I "$HIER/test_api.py" "$LOADER" 2>/dev/null | tail -1 > "$T/api.txt"
python3 -I "$HIER/test_schnittstelle.py" "$MODS" "$APP/app" 2>&1 | tail -1 > "$T/schnittstelle.txt"
for t in learn topic review footer; do
  TP_OUT="$T" TEST=$t TAG=t lauf $t "$HIER/test_app.py"
done
OUT="$T/voll.json" lauf voll "$HIER/test_vollstaendigkeit.py"
if [ -d "$MODS/betterstatistics" ]; then
  python3 -I "$HIER/test_betterstatistics_logik.py" "$MODS/betterstatistics" 2>&1 | tail -1 > "$T/bs_logik.txt"
  OUT="$T/bs.json" lauf bs "$HIER/test_betterstatistics.py"
fi
if [ -d "$MODS/keyboardonly" ]; then
  for t in lernen themen seiten klausur; do
    TEIL=$t OUT="$T/tasten_$t.json" lauf "tasten_$t" "$HIER/test_keyboardonly.py"
  done
fi
# Mac-Port ohne Mac (test_mac.py richtet sich ein eigenes Test-HOME ein); braucht die Android-Version der App
MST_APK="${MST_APK:-$(find "$ML/.." -maxdepth 1 -name 'MST-Lernapp*Android*.zip' 2>/dev/null | sort | head -1)}"
if [ -f "$MST_APK" ] && [ -f "$ML/mods/teilpunktemod/mod.py" ]; then
  while [ "$(jobs -rp | wc -l)" -ge 5 ]; do wait -n; done
  mkdir "$T/mac"
  MST_APP="$APP" MST_APK="$MST_APK" timeout 240 python3 -I "$HIER/test_mac.py" "$T/mac" > "$T/mac.txt" 2>&1 &
fi
wait
grep -h "Fehler in Huelle\|Fehler in Tastenfunktion\|Fehler in Ereignisfunktion\|Fehler in nach_app_start\|Markierung konnte nicht\|nicht geladen" "$T"/*.log > "$T/huellenfehler.txt"

python3 -I - "$T" "$MODS" <<'PY'
import json, sys, pathlib
T = pathlib.Path(sys.argv[1]); ok = True
def lade(n):
    p = T / n
    return json.loads(p.read_text()) if p.exists() else {"errors": ["keine Ausgabe, siehe Log"]}
mods = [p for p in pathlib.Path(sys.argv[2]).glob("*/mod.py") if p.parent.name[0] not in "_."]
FOOTER = f"MSTModloader aktiv • {len(mods)} {'Mod' if len(mods) == 1 else 'Mods'} geladen"
soll = {
  "learn_t.json":  {"nach_teilpunkt": ["0.5/4", False], "nach_beiden": ["1/4", True], "haupt_2": ["2/4", [True, True]],
                    "statistik": [2.0, 4.0], "wiederhergestellt": "2/4"},
  "topic_t.json":  {"nach_teilpunkt": ["0.5/3", False], "nach_beiden": ["1/3", True], "statistik": [1.0, 3.0]},
  "review_t.json": {"teilpunkt": [0.5, "0.5"], "haupt": [1.5, "1.5"], "ergebnis": [1.5, 5.0]},
  "footer_t.json": {},
  "voll.json":     {"fragen": 329, "antworten_mit_teilpunkten": 211, "teilpunkte": 566, "falsch_zugeordnet": 0,
                    "14.2_vier_teilpunkte": "4/8", "14.2_antworten_an": [True, False], "14.2_einer_ab": "3/8"},
}
for datei, werte in soll.items():
    d = lade(datei)
    if datei != "voll.json":
        werte = dict(werte, footer=FOOTER); d["footer"] = (d.get("footer") or "").split("\n")[-1]
    fehl = {k: (d.get(k), v) for k, v in werte.items() if d.get(k) != v}
    if d.get("errors"): fehl["errors"] = d["errors"][0][-300:]
    print(("OK    " if not fehl else "FEHLER"), datei.split("_t")[0].replace(".json", ""), "" if not fehl else fehl)
    ok &= not fehl
if any(p.parent.name == "keyboardonly" for p in mods):
    anzahl = {"lernen": 37, "themen": 7, "seiten": 10, "klausur": 13}
    for teil, n in anzahl.items():
        d = lade(f"tasten_{teil}.json"); t = d.get("tests", {})
        fehl = [k for k, v in t.items() if not v] + ([] if len(t) == n else [f"{len(t)} statt {n} Pruefungen"])
        print(("OK    " if not fehl else "FEHLER"), f"tasten {teil}", "" if not fehl else (fehl, str(d.get("info", d))[-600:]))
        ok &= not fehl
if any(p.parent.name == "betterstatistics" for p in mods):
    logik = (T / "bs_logik.txt").read_text().strip()
    d = lade("bs.json"); t = d.get("tests", {}); n = 25 + any(p.parent.name == "keyboardonly" for p in mods)
    fehl = [k for k, v in t.items() if not v] + ([] if len(t) == n else [f"{len(t)} statt {n} Pruefungen"])
    print(("OK    " if logik == "ALLE OK" else "FEHLER"), "betterstatistics logik", "" if logik == "ALLE OK" else logik)
    print(("OK    " if not fehl else "FEHLER"), "betterstatistics", "" if not fehl else (fehl, str(d.get("info", d))[-600:]))
    ok &= not fehl and logik == "ALLE OK"
s = (T / "schnittstelle.txt").read_text().strip(); print("OK    " if s == "ALLE OK" else "FEHLER", "schnittstelle", "" if s == "ALLE OK" else s); ok &= s == "ALLE OK"
api = (T / "api.txt").read_text().strip(); print("OK    " if api == "ALLE OK" else "FEHLER", "api", "" if api == "ALLE OK" else api); ok &= api == "ALLE OK"
if (T / "mac.txt").exists():
    mac = (T / "mac.txt").read_text().strip().splitlines() or ["keine Ausgabe"]; gut = mac[-1] == "ALLE OK"
    print("OK    " if gut else "FEHLER", "mac (nachgebildet)", "" if gut else "\n".join(z for z in mac if not z.startswith("OK"))[-1500:]); ok &= gut
else:
    print("-      mac (nachgebildet) uebersprungen: keine Android-Version der App gefunden (MST_APK setzen)")
h = (T / "huellenfehler.txt").read_text().strip(); print("OK    " if not h else "FEHLER", "log", h[:300]); ok &= not h
sys.exit(0 if ok else 1)
PY
ERG=$?
NACHHER="$(find "$DATEN" -type f -printf '%p %T@ %s\n' | sort | sha256sum)"
if [ "$VORHER" = "$NACHHER" ]; then echo "OK     echte Lerndaten unveraendert"; else echo "FEHLER echte Lerndaten haben sich waehrend der Tests geaendert!"; ERG=1; fi
[ $ERG = 0 ] && echo "ALLE TESTS BESTANDEN" || echo "TESTS FEHLGESCHLAGEN"
exit $ERG
