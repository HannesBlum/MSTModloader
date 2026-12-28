#!/usr/bin/env bash
# Alle Tests des MSTModloaders und der teilpunktemod (Linux, braucht ein grafisches Display).
# Arbeitet nur mit einer KOPIE der Lerndaten in einem temporaeren Test-HOME und prueft am Ende,
# dass die echten Daten unveraendert sind.
#
#   bash tests/alle_tests.sh            # Loader aus diesem Repository
#   LOADER=/pfad/MSTModloader.py bash tests/alle_tests.sh   # z. B. eine installierte Kopie
#
# Voraussetzung: Lernapp eingerichtet (~/.local/share/mst-lernapp, z. B. per App-Installer)
# und Lerndaten mit importiertem Fragenkatalog in ~/Documents/MST_Lernapp.
set -u
HIER="$(cd "$(dirname "$0")" && pwd)"; ML="$(dirname "$HIER")"
APP="${MST_APP:-$HOME/.local/share/mst-lernapp}"; PY="$APP/venv/bin/python"
DATEN="$HOME/Documents/MST_Lernapp"; LOADER="${LOADER:-$ML/MSTModloader.py}"
[ -x "$PY" ] || { echo "Keine Lernapp in $APP (venv fehlt)"; exit 2; }
[ -d "$DATEN" ] || { echo "Keine Lerndaten in $DATEN"; exit 2; }

T="$(mktemp -d)"; trap 'rm -rf "$T"; find "$ML" -name __pycache__ -not -path "*/.git/*" -exec rm -rf {} + 2>/dev/null' EXIT
mkdir -p "$T/home/Documents"; cp -a "$DATEN" "$T/home/Documents/"
VORHER="$(find "$DATEN" -type f -printf '%p %T@ %s\n' | sort | sha256sum)"
lauf() { KIVY_NO_ARGS=1 HOME="$T/home" MST_LERNAPP_DIR="$APP/app" LOADER="$LOADER" timeout 240 "$PY" -I "$@"; }

echo "Loader: $LOADER"
python3 -I "$HIER/test_api.py" "$LOADER" 2>/dev/null | tail -1 > "$T/api.txt"
for t in learn topic review footer; do
  TP_OUT="$T" TEST=$t TAG=t lauf "$HIER/test_app.py" > "$T/$t.log" 2>&1
done
OUT="$T/voll.json" lauf "$HIER/test_vollstaendigkeit.py" > "$T/voll.log" 2>&1
grep -h "Fehler in Huelle\|nicht geladen" "$T"/*.log > "$T/huellenfehler.txt"

python3 -I - "$T" <<'PY'
import json, sys, pathlib
T = pathlib.Path(sys.argv[1]); ok = True
def lade(n):
    p = T / n
    return json.loads(p.read_text()) if p.exists() else {"errors": ["keine Ausgabe, siehe Log"]}
FOOTER = "MSTModloader aktiv • 1 Mod geladen"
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
api = (T / "api.txt").read_text().strip(); print("OK    " if api == "ALLE OK" else "FEHLER", "api", "" if api == "ALLE OK" else api); ok &= api == "ALLE OK"
h = (T / "huellenfehler.txt").read_text().strip(); print("OK    " if not h else "FEHLER", "log", h[:300]); ok &= not h
sys.exit(0 if ok else 1)
PY
ERG=$?
NACHHER="$(find "$DATEN" -type f -printf '%p %T@ %s\n' | sort | sha256sum)"
if [ "$VORHER" = "$NACHHER" ]; then echo "OK     echte Lerndaten unveraendert"; else echo "FEHLER echte Lerndaten haben sich waehrend der Tests geaendert!"; ERG=1; fi
[ $ERG = 0 ] && echo "ALLE TESTS BESTANDEN" || echo "TESTS FEHLGESCHLAGEN"
exit $ERG
