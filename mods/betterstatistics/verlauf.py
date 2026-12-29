"""Verlauf von Lernfortschritt und Lernzeit: Speichern, Nachtragen aus dem App-Log, Auswerten.

Ohne Kivy, damit es sich einzeln testen laesst (tests/test_betterstatistics_logik.py).
Fortschritte sind Anteile von 0 bis 1, Tage sind datetime.date.
"""
import json
import math
import os
import re
from bisect import bisect_right
from collections import defaultdict, namedtuple
from datetime import date, datetime, timedelta

DATEI = "betterstatistics.json"
STANDARD = {"klausur": "2027-02-26", "trend_tage": 14, "pause_minuten": 5, "tagesbeginn_uhr": 4}
LOGZEILE = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) - ")
ANTWORT = re.compile(r"Antwort übernommen \(Kap (.*?), Thema (.*?)\)")

# Eine bewertete Frage: Thema, Punkte aller Versuche, Maximum, Zeitpunkt des letzten Versuchs (Ortszeit)
Frage = namedtuple("Frage", "kap thema punkte maximum zuletzt")
Trend = namedtuple("Trend", "ab wert pro_tag voll_am zur_klausur")


def einstellungen(pfad, melde=lambda text: None):
    """Einstellungen lesen; fehlende oder ungueltige Werte durch Standardwerte ersetzen."""
    werte = dict(STANDARD)
    try:
        gelesen = json.loads(pfad.read_text(encoding="utf-8-sig"))
    except Exception as e:
        melde(f"{pfad.name} nicht lesbar ({e}), Standardwerte gelten")
        gelesen = {}
    pruefen = {"klausur": date.fromisoformat, "trend_tage": lambda v: 1 / (int(v) >= 1),
               "pause_minuten": lambda v: 1 / (float(v) > 0), "tagesbeginn_uhr": lambda v: 1 / (0 <= int(v) < 24)}
    for name, pruefe in pruefen.items():
        if name in gelesen:
            try:
                pruefe(gelesen[name])
                werte[name] = gelesen[name]
            except Exception:
                melde(f"{pfad.name}: {name} = {gelesen[name]!r} ist ungültig, es gilt {werte[name]}")
    return {"klausur": date.fromisoformat(werte["klausur"]), "trend_tage": int(werte["trend_tage"]),
            "pause": float(werte["pause_minuten"]) * 60, "tagesbeginn": int(werte["tagesbeginn_uhr"])}


def anteil(punkte, maximum):
    """Letztes Ergebnis einer Frage als Anteil."""
    return min(1.0, max(0.0, punkte / maximum)) if maximum else 0.0


# ---- Nachtragen aus dem App-Log ------------------------------------------
def lies_log(ordner):
    """(Zeitpunkte aller Logzeilen je Programmlauf, [(Zeitpunkt, Kapitel, Thema)] aller Antworten)."""
    laeufe, antworten = [[]], []
    dateien = [ordner / f"mst_lernapp_current.log{e}" for e in (".3", ".2", ".1", "")]     # aelteste zuerst
    for datei in dateien:
        if not datei.is_file():
            continue
        for zeile in datei.read_text(encoding="utf-8", errors="replace").splitlines():
            m = LOGZEILE.match(zeile)
            if not m:
                continue
            t = datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S")
            if "Logging initialisiert" in zeile:
                laeufe.append([])
            laeufe[-1].append(t)
            a = ANTWORT.search(zeile)
            if a:
                antworten.append((t, a[1], a[2]))
    return laeufe, antworten


def zeiten_aus_laeufen(laeufe, tag_von, pause):
    """Geschaetzte Lernzeit je Tag: Abstaende der Logzeilen, laengere zaehlen nur bis zur Pause."""
    out = defaultdict(float)
    for zeiten in laeufe:
        for a, b in zip(zeiten, zeiten[1:]):
            out[tag_von(b)] += min(max((b - a).total_seconds(), 0), pause)
    return dict(out)


def fortschritt_aus_antworten(antworten, fragen, gesamt, tag_von):
    """(Anteil vor der ersten Antwort im Log, {Tag: Anteil am Tagesende}).

    Das Log nennt nur das Thema, die App speichert nur den Zeitpunkt des letzten Versuchs. Der
    letzte Versuch wird deshalb ueber die Uhrzeit zugeordnet, die frueheren reihum in
    Katalogreihenfolge (so fragt die App ein Thema ab).
    """
    je_thema = defaultdict(list)
    for t, kap, thema in antworten:
        je_thema[str(kap), str(thema)].append(t)
    fragen_je_thema = defaultdict(list)
    for f in fragen:
        if f.punkte and f.maximum:
            fragen_je_thema[str(f.kap), str(f.thema)].append(f)

    basis, schritte = 0.0, []                   # schritte: (Zeitpunkt, Aenderung der Summe)
    for schluessel, gruppe in fragen_je_thema.items():
        frei = sorted(je_thema.get(schluessel, []))
        letzte = {}
        for i, f in sorted(enumerate(gruppe), key=lambda x: x[1].zuletzt or datetime.min):
            nah = [t for t in frei if f.zuletzt and abs((t - f.zuletzt).total_seconds()) <= 5]
            if nah:
                letzte[i] = min(nah, key=lambda t: abs((t - f.zuletzt).total_seconds()))
                frei.remove(letzte[i])
        offen = {i: len(gruppe[i].punkte) - 1 for i in letzte}      # Versuche vor dem letzten
        frei = frei[max(0, len(frei) - sum(offen.values())):]       # mehr im Log: vor einem Zuruecksetzen
        zeiten = {i: [t] for i, t in letzte.items()}
        for t in reversed(frei):                                    # von hinten, Ueberzaehlige lagen vor dem Log
            kandidaten = [i for i in offen if offen[i] and t <= letzte[i]]
            if kandidaten:
                i = min(kandidaten, key=lambda i: (len(zeiten[i]), -i))
                zeiten[i].append(t)
                offen[i] -= 1
        for i, f in enumerate(gruppe):
            z = sorted(zeiten.get(i, []))
            werte = [anteil(p, f.maximum) for p in f.punkte]
            vor = len(werte) - len(z)
            stand = werte[vor - 1] if vor > 0 else 0.0
            basis += stand
            for t, wert in zip(z, werte[vor:]):
                schritte.append((t, wert - stand))
                stand = wert
    summe, tage = basis, {}
    for t, plus in sorted(schritte):
        summe += plus
        tage[tag_von(t)] = min(1.0, max(0.0, summe / gesamt)) if gesamt else 0.0
    return (basis / gesamt if gesamt else 0.0), tage


# ---- Verlauf --------------------------------------------------------------
class Verlauf:
    """Tageswerte in <Datenordner>/statistics/betterstatistics.json.

    tage: {date: {"fortschritt": Anteil am Tagesende (nur wenn geantwortet wurde),
                  "sekunden": Lernzeit, "geschaetzt": True (Zeit aus dem Log)}}
    """

    def __init__(self, pfad, einst, melde=lambda text: None):
        self.pfad, self.einst, self.melde = pfad, einst, melde
        self.basis, self.neu_ab, self.tage = 0.0, None, {}
        self.neu = True
        self._letzte = None                     # Zeitpunkt der letzten Aktivitaet
        if pfad.exists():
            try:
                d = json.loads(pfad.read_text(encoding="utf-8"))
                self.tage = {date.fromisoformat(k): dict(v) for k, v in d["tage"].items()}
                self.basis = float(d.get("basis", 0))
                self.neu_ab = datetime.fromisoformat(d["neu_ab"]) if d.get("neu_ab") else None
                self.neu = False
            except Exception as e:
                # Nicht ueberschreiben, was vielleicht noch zu retten ist
                weg = pfad.with_name(f"{pfad.stem}_defekt_{datetime.now():%Y%m%d_%H%M%S}.json")
                os.replace(pfad, weg)
                self.tage, self.basis, self.neu_ab = {}, 0.0, None
                melde(f"{pfad.name} war nicht lesbar ({e}), gesichert als {weg.name}")

    def tag_von(self, zeit):
        return (zeit - timedelta(hours=self.einst["tagesbeginn"])).date()

    def speichere(self):
        if not self.pfad.parent.is_dir():       # Datenordner weg: nicht heimlich neu anlegen
            return
        d = {"version": 1, "basis": self.basis, "neu_ab": self.neu_ab.isoformat() if self.neu_ab else None,
             "tage": {t.isoformat(): self.tage[t] for t in sorted(self.tage)}}
        tmp = self.pfad.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
        os.replace(tmp, self.pfad)

    def nachtragen(self, laeufe, antworten, fragen, gesamt):
        """Tage ergaenzen, die im App-Log stehen, aber hier fehlen (erster Start, Starts ohne Mod)."""
        if self.neu_ab:
            laeufe = [[t for t in z if t >= self.neu_ab] for z in laeufe]
            antworten = [a for a in antworten if a[0] >= self.neu_ab]
        basis, anteile = fortschritt_aus_antworten(antworten, fragen, gesamt, self.tag_von)
        zeiten = zeiten_aus_laeufen(laeufe, self.tag_von, self.einst["pause"])
        if self.neu:
            self.basis = basis
            self.neu = False
        neue = [t for t in anteile if "fortschritt" not in self.tage.get(t, {})]
        for t in neue:
            sek = max(round(zeiten.get(t, 0)), self.tage.get(t, {}).get("sekunden", 0))
            self.tage[t] = {"fortschritt": anteile[t], "sekunden": sek, "geschaetzt": True}
        return sorted(neue)

    def leere(self, jetzt):
        self.basis, self.neu_ab, self.tage, self.neu = 0.0, jetzt, {}, False

    def _tag(self, zeit):
        return self.tage.setdefault(self.tag_von(zeit), {"sekunden": 0})

    def beantwortet(self, zeit, wert):
        self._tag(zeit)["fortschritt"] = wert

    def starte_uhr(self, zeit):
        self._letzte = zeit

    def aktiv(self, zeit):
        """Taste oder Klick: Zeit seit der letzten Aktivitaet zaehlen, hoechstens bis zur Pause."""
        if self._letzte is not None:
            sek = min(max((zeit - self._letzte).total_seconds(), 0), self.einst["pause"])
            if sek:
                tag = self._tag(zeit)
                tag["sekunden"] = round(tag["sekunden"] + sek, 1)
        self._letzte = zeit

    # ---- Auswerten --------------------------------------------------------
    def lerntage(self):
        return sorted(t for t, w in self.tage.items() if "fortschritt" in w)

    def stand(self, tag):
        """Anteil am Ende dieses Tages."""
        tage = self.lerntage()
        i = bisect_right(tage, tag)
        return self.tage[tage[i - 1]]["fortschritt"] if i else self.basis

    def bezugstag(self, heute):
        """Letzter Tag, der in den Trend zaehlt: heute erst, wenn heute schon geantwortet wurde."""
        return heute if "fortschritt" in self.tage.get(heute, {}) else heute - timedelta(days=1)

    def trend(self, heute, aktuell):
        """Durchschnitt der letzten trend_tage Kalendertage, linear fortgesetzt; None ohne Daten."""
        tage = self.lerntage()
        ab = self.bezugstag(heute)
        if not tage or tage[0] > ab:
            return None
        n = min(self.einst["trend_tage"], (ab - tage[0]).days + 1)
        pro_tag = (aktuell - self.stand(ab - timedelta(days=n))) / n
        voll = None
        if aktuell >= 1 - 1e-9:
            voll = ab
        elif pro_tag > 1e-9:
            rest = math.ceil((1 - aktuell) / pro_tag - 1e-6)
            voll = ab + timedelta(days=rest) if rest < 36500 else None
        dauer = max(0, (self.einst["klausur"] - ab).days)
        return Trend(ab, aktuell, pro_tag, voll, min(1.0, max(0.0, aktuell + pro_tag * dauer)))

    def sekunden(self, von, bis):
        return sum(w.get("sekunden", 0) for t, w in self.tage.items() if von <= t <= bis)

    def effizienz(self, heute, aktuell):
        """Fortschritt dieser Woche (ab Montag) pro Stunde, None unter einer Minute Lernzeit."""
        montag = heute - timedelta(days=heute.weekday())
        sek = self.sekunden(montag, heute)
        return (aktuell - self.stand(montag - timedelta(days=1))) / (sek / 3600) if sek >= 60 else None
