"""Betterstatistics: Lernfortschritt pro Tag mit Trend bis zur Klausur, Lernzeit und Effizienz.

Eine Karte oben auf der Statistikseite. Einstellungen (Klausurdatum usw.): einstellungen.json.
Rechnen und Speichern: verlauf.py, Anzeige: karte.py. Beschreibung: DOKUMENTATION.md, Abschnitt 2.3.
"""
from datetime import datetime, timezone

from . import verlauf

NAME = "Betterstatistics"
VERSION = "1.0"
BESCHREIBUNG = "Statistik: Lernfortschritt pro Tag mit Trend bis zur Klausur, Lernzeit, Effizienz"

SPEICHERN_ALLE = 60                             # Sekunden, solange nur Lernzeit dazukommt


def jetzt():
    return datetime.now()


class Statistik:
    def __init__(self, app, api, einst):
        self.app, self.log = app, api.log
        self.pfad = api.daten_ordner() / "statistics" / verlauf.DATEI
        self.verlauf = verlauf.Verlauf(self.pfad, einst, api.log.warning)
        self.karte = None
        self._gespeichert = jetzt()
        try:
            neue = self.verlauf.nachtragen(*verlauf.lies_log(self.pfad.parent), self.fragen(), self.gesamt())
            if neue:
                api.log.info(f"Aus dem App-Log nachgetragen: {', '.join(map(str, neue))}")
        except Exception:                       # ohne Rueckblick geht es trotzdem
            api.log.exception("App-Log konnte nicht ausgewertet werden")
            if self.verlauf.neu:
                self.verlauf.basis, self.verlauf.neu = self.aktuell(), False
        self.verlauf.starte_uhr(jetzt())
        self.speichere()

    # ---- Stand der App ----------------------------------------------------
    def gesamt(self):
        return len(self.app.all_questions_list or [])

    def eintraege(self):
        for q in self.app.all_questions_list or []:
            e = self.app.progress.get_entry(q)
            if e is not None and e.score:
                yield q, e

    def fragen(self):
        out = []
        for q, e in self.eintraege():
            z = e.last_marked_time
            if z is not None:                   # die App speichert UTC, das Log Ortszeit
                z = (z if z.tzinfo else z.replace(tzinfo=timezone.utc)).astimezone().replace(tzinfo=None)
            out.append(verlauf.Frage(q.kap_nr, q.thema_nr, list(e.score), e.maximum, z))
        return out

    def aktuell(self):
        """Summe der letzten Ergebnisse aller Fragen in Prozent, geteilt durch die Anzahl aller Fragen."""
        n = self.gesamt()
        return sum(verlauf.anteil(e.score[-1], e.maximum) for _q, e in self.eintraege()) / n if n else 0.0

    # ---- Ereignisse -------------------------------------------------------
    def aktiv(self, *_a):
        try:
            t = jetzt()
            self.verlauf.aktiv(t)
            if abs((t - self._gespeichert).total_seconds()) >= SPEICHERN_ALLE:
                self.speichere()
        except Exception:
            self.log.exception("Lernzeit konnte nicht gezaehlt werden")
        return False                            # Taste oder Klick nie verbrauchen

    def beantwortet(self):
        self.verlauf.beantwortet(jetzt(), self.aktuell())
        self.speichere()

    def zurueckgesetzt(self):
        self.verlauf.leere(jetzt())
        self.speichere()

    def speichere(self):
        self._gespeichert = jetzt()
        self.verlauf.speichere()

    def beende(self, *_a):
        self.aktiv()
        try:
            self.speichere()
        except Exception:
            self.log.exception("Verlauf konnte nicht gespeichert werden")

    # ---- Anzeige ----------------------------------------------------------
    def stand(self):
        return self.verlauf, self.verlauf.tag_von(jetzt()), self.aktuell()

    def zeige(self, seite):
        if self.karte is None:
            from .karte import Karte
            erste = seite.ids.score_histogram.parent        # Karte "Verteilung der erreichten Punktquote"
            karte = Karte(self.stand)
            erste.parent.add_widget(karte, index=len(erste.parent.children))        # ganz oben
            self.karte = karte
        self.verlauf.aktiv(jetzt())
        self.karte.aktualisiere()


def install(api):
    einst = verlauf.einstellungen(api.ordner / "einstellungen.json", api.log.warning)
    progress, progresscreen = api.modul("progress"), api.modul("progresscreen")
    laufend = {}                                # "s": Statistik, sobald die App laeuft

    def record_attempt(original, self, *args, **kwargs):
        ergebnis = original(self, *args, **kwargs)
        if "s" in laufend and self is laufend["s"].app.progress:
            laufend["s"].beantwortet()
        return ergebnis

    def build_statistics(original, self, *args, **kwargs):
        ergebnis = original(self, *args, **kwargs)
        if "s" in laufend:
            laufend["s"].zeige(self)
        return ergebnis

    def start(app):
        from kivy.core.window import Window
        s = laufend["s"] = Statistik(app, api, einst)
        app.betterstatistics = s                # fuer Tests und andere Mods
        # on_key_up: das Druecken verbrauchen andere Mods, das Loslassen niemand
        Window.bind(on_touch_down=s.aktiv, on_key_up=s.aktiv)
        app.bind(on_stop=s.beende)

        def zuruecksetzen(original, self, *args, **kwargs):
            ergebnis = original(self, *args, **kwargs)
            s.zurueckgesetzt()
            return ergebnis
        api.wrap(type(app), "_reset_all_progress_data", zuruecksetzen)

    api.wrap(progress.Progress, "record_attempt", record_attempt)
    api.wrap(progresscreen.ProgressScreen, "build_statistics", build_statistics)
    api.nach_app_start(start)
