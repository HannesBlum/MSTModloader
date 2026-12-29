"""Rechenlogik der Mod betterstatistics (ohne App, System-Python reicht). Letzte Zeile "ALLE OK" = bestanden."""
import importlib.util, json, pathlib, sys, tempfile
from datetime import date, datetime, timedelta

spec = importlib.util.spec_from_file_location("verlauf", pathlib.Path(sys.argv[1]) / "verlauf.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
T = pathlib.Path(tempfile.mkdtemp()); fehler = []
E = {"klausur": date(2027, 2, 26), "trend_tage": 14, "pause": 300, "tagesbeginn": 4}
D = lambda t, m=12: date(2026, m, t)
Z = lambda t, h=12, mi=0, s=0: datetime(2026, 12, t, h, mi, s)


def pruefe(name, ist, soll):
    ok = abs(ist - soll) < 1e-6 if isinstance(soll, float) and ist is not None else ist == soll
    print("ok    " if ok else "FEHLER", name, "" if ok else f"ist {ist!r}, soll {soll!r}")
    if not ok: fehler.append(name)


def neu(tage=None, basis=0.0, **einst):
    x = v.Verlauf(T / f"n{len(list(T.iterdir()))}.json", dict(E, **einst))
    x.basis = basis
    for t, (f, s) in (tage or {}).items():
        x.tage[t] = {"sekunden": s} if f is None else {"fortschritt": f, "sekunden": s}
    return x


# Tagesgrenze 4 Uhr
x = neu()
pruefe("02:46 zaehlt zum Vortag", x.tag_von(Z(29, 2, 46)), D(28))
pruefe("04:00 ist der neue Tag", x.tag_von(Z(29, 4)), D(29))

# Uhr: Pause gekappt, Rueckwaertssprung zaehlt nicht
x.starte_uhr(Z(28, 12)); x.aktiv(Z(28, 12, 2)); pruefe("2 Minuten", x.tage[D(28)]["sekunden"], 120.0)
x.aktiv(Z(28, 13)); pruefe("Pause zaehlt 5 Minuten", x.tage[D(28)]["sekunden"], 420.0)
x.aktiv(Z(28, 12)); pruefe("Uhr zurueckgestellt", x.tage[D(28)]["sekunden"], 420.0)
pruefe("nur Zeit ist kein Lerntag", x.lerntage(), [])

# Trend
x = neu({D(27): (.06, 3600), D(29): (.18, 3600)})
t = x.trend(D(29), .18)
pruefe("kurze Historie ab erstem Lerntag, freier Tag zaehlt", t.pro_tag, .06)
pruefe("100 % am", t.voll_am, date(2027, 1, 12))
pruefe("zur Klausur hoechstens 100 %", t.zur_klausur, 1.0)
pruefe("heute noch nicht gelernt: Tempo unveraendert", x.trend(D(30), .18).pro_tag, .06)
pruefe("ein ganzer freier Tag senkt das Tempo", x.trend(D(31), .18).pro_tag, .045)
x = neu({D(1): (.5, 0), D(10): (.5, 0), D(29): (.64, 0)})
pruefe("nur die letzten 14 Tage", x.trend(D(29), .64).pro_tag, .01)
pruefe("Klausur vor 100 %", neu({D(29): (.01, 0)}, klausur=date(2027, 1, 8)).trend(D(29), .01).zur_klausur, .11)
pruefe("Basis zaehlt nicht als Leistung", neu({D(29): (.6, 0)}, basis=.5).trend(D(29), .6).pro_tag, .1)
pruefe("kein Fortschritt: kein Datum", neu({D(29): (0.0, 0)}).trend(D(29), 0.0).voll_am, None)
pruefe("Rueckschritt: nicht unter 0", neu({D(29): (.1, 0)}, basis=.5).trend(D(29), .1).zur_klausur, 0.0)
pruefe("ohne Daten kein Trend", neu().trend(D(29), .3), None)
pruefe("erreicht", neu({D(29): (1.0, 0)}).trend(D(29), 1.0).voll_am, D(29))

# Effizienz: Woche ab Montag, 28.12.2026
x = neu({D(27): (.05, 7200), D(28): (.15, 7200), D(29): (.17, 3600)})
pruefe("Effizienz nur diese Woche", x.effizienz(D(29), .17), .04)
pruefe("Effizienz am Sonntag davor", x.effizienz(D(27), .05), .025)
pruefe("ohne Zeit keine Effizienz", neu().effizienz(D(29), .1), None)

# Nachtragen: zwei Fragen im selben Thema, zweimal durchgegangen
f = [v.Frage(1, "1.1", [0, 2], 2, Z(28, 12, 0)), v.Frage(1, "1.1", [1, 0], 2, Z(28, 12, 1))]
a = [(Z(27, 12, 0), "1", "1.1"), (Z(27, 12, 1), "1", "1.1"), (Z(28, 12, 0), "1", "1.1"), (Z(28, 12, 1), "1", "1.1")]
pruefe("Rekonstruktion", v.fortschritt_aus_antworten(a, f, 4, x.tag_von), (0.0, {D(27): .125, D(28): .25}))
pruefe("Log beginnt spaeter: Rest ist Basis", v.fortschritt_aus_antworten(a[2:], f, 4, x.tag_von), (.125, {D(28): .25}))
alt = [(Z(20), "1", "1.1")] * 3
pruefe("Log von vor dem Zuruecksetzen", v.fortschritt_aus_antworten(alt + a, f, 4, x.tag_von), (0.0, {D(27): .125, D(28): .25}))
pruefe("ohne Log alles Basis", v.fortschritt_aus_antworten([], f, 4, x.tag_von), (.25, {}))

# Speichern, Nachtragen nur fehlender Tage, Zuruecksetzen, defekte Datei
x = neu({D(28): (.2, 50)}); x.neu = False
lauf = [[Z(27, 12), Z(27, 12, 1), Z(27, 13)]]
pruefe("fehlender Tag nachgetragen", x.nachtragen(lauf, a, f, 4), [D(27)])
pruefe("Zeit geschaetzt", x.tage[D(27)], {"fortschritt": .125, "sekunden": 360, "geschaetzt": True})
pruefe("vorhandener Tag unveraendert", x.tage[D(28)], {"fortschritt": .2, "sekunden": 50})
x.speichere(); y = v.Verlauf(x.pfad, E); pruefe("Speichern und Laden", y.tage, x.tage)
x.leere(Z(28, 11)); pruefe("nach dem Zuruecksetzen kein altes Log", x.nachtragen(lauf, a[:2], [], 4), [])
x.speichere(); pruefe("leer bleibt leer", v.Verlauf(x.pfad, E).tage, {})
x.pfad.write_text("{kaputt"); y = v.Verlauf(x.pfad, E)
pruefe("defekte Datei gesichert", (y.tage, len(list(T.glob("*_defekt_*")))), ({}, 1))

# Einstellungen
p = T / "einstellungen.json"; m = []
p.write_text(json.dumps({"klausur": "26.02.2027", "trend_tage": 7, "pause_minuten": 0}))
e = v.einstellungen(p, m.append); pruefe("ungueltige Einstellungen", (e["klausur"], e["trend_tage"], e["pause"], len(m)), (date(2027, 2, 26), 7, 300.0, 2))
pruefe("mitgelieferte Einstellungen", v.einstellungen(pathlib.Path(sys.argv[1]) / "einstellungen.json", m.append), E); pruefe("ohne Meldung", len(m), 2)

print("ALLE OK" if not fehler else f"{len(fehler)} FEHLER: {fehler}")
sys.exit(bool(fehler))
