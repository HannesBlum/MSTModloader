"""Karte fuer die Statistikseite: Graph mit Fortschritt und Trend oder mit der Lernzeit pro Tag."""
from datetime import timedelta

from kivy.core.text import Label as Schrift
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonIcon, MDButtonText
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel

ZEITSTUFEN = (5, 10, 15, 30, 60, 120, 180, 240, 360, 480)      # Minuten zwischen zwei Gitterlinien


def prozent(anteil):
    return f"{anteil * 100:.1f}".replace(".", ",") + " %"


def dauer(sekunden):
    minuten = round(sekunden / 60)
    return f"{minuten // 60} h {minuten % 60:02d} min" if minuten >= 60 else f"{minuten} min"


def kurz(tag):
    return f"{tag:%d.%m.}"


class Graph(Widget):
    """Zeichnet selbst; daten setzt die Karte. Maus oder Tippen zeigt den Wert eines Tages."""

    def __init__(self, bei_auswahl, **kwargs):
        super().__init__(**kwargs)
        self.bei_auswahl = bei_auswahl          # f(Tag oder None)
        self.art, self.verlauf, self.heute, self.aktuell = "fortschritt", None, None, 0
        self._tag = None
        self.bind(pos=self.zeichne, size=self.zeichne)
        Window.bind(mouse_pos=self._maus)

    def setze(self, art, verlauf, heute, aktuell):
        self.art, self.verlauf, self.heute, self.aktuell = art, verlauf, heute, aktuell
        self._tag = None
        self.zeichne()

    # ---- Achsen -----------------------------------------------------------
    def _bereich(self):
        v, tage = self.verlauf, self.verlauf.lerntage()
        if self.art == "fortschritt":
            von = (tage[0] if tage else self.heute) - timedelta(days=1)     # Ausgangswert vor dem ersten Tag
            return von, max(v.einst["klausur"], self.heute, von + timedelta(days=1))
        mit_zeit = [t for t, w in v.tage.items() if w.get("sekunden")]
        return min([*mit_zeit, self.heute - timedelta(days=13)]), self.heute

    def _x(self, tag):
        n = (tag - self.von).days
        if self.art == "fortschritt":
            return self.px + self.pw * n / (self.bis - self.von).days
        return self.px + self.pw * (n + .5) / ((self.bis - self.von).days + 1)

    def _y(self, wert):
        return self.py + self.ph * wert / self.oben

    def _text(self, text, x, y, anker="mitte", farbe=None):
        """Text mittig (oder links-/rechtsbuendig) an x, senkrecht mittig an y; gibt (links, rechts) zurueck."""
        s = Schrift(text=text, font_size=sp(12), font_name="Roboto")
        s.refresh()
        b, h = s.texture.size
        links = {"mitte": x - b / 2, "links": x, "rechts": x - b}[anker]
        links = min(max(links, self.x), self.right - b)
        Color(*(farbe or self.schrift))
        Rectangle(texture=s.texture, pos=(round(links), round(y - h / 2)), size=(b, h))
        return links, links + b

    def zeichne(self, *_a):
        self.canvas.clear()
        if self.verlauf is None or self.width < dp(120):
            return
        farben = MDApp.get_running_app().theme_cls
        self.linie, self.schrift = farben.primaryColor, farben.onPrimaryContainerColor
        self.von, self.bis = self._bereich()
        self.px, self.py = self.x + dp(48), self.y + dp(24)
        self.pw, self.ph = self.width - dp(48) - dp(12), self.height - dp(24) - dp(22)
        with self.canvas:
            if self.art == "fortschritt":
                self.oben, stufen = 1, [(i / 4, f"{i * 25} %") for i in range(5)]
            else:
                hoechste = max([w.get("sekunden", 0) for t, w in self.verlauf.tage.items() if t >= self.von] + [0]) / 60
                schritt = next((s for s in ZEITSTUFEN if s * 4 >= hoechste), ZEITSTUFEN[-1])
                n = max(2, -int(-hoechste // schritt))
                self.oben = n * schritt * 60
                stufen = [(i * schritt * 60, self._stufe(i * schritt, schritt)) for i in range(n + 1)]
            for wert, text in stufen:
                Color(*self.schrift[:3], .35 if wert == 0 else .15)
                Rectangle(pos=(self.px, round(self._y(wert))), size=(self.pw, dp(1)))
                self._text(text, self.px - dp(8), self._y(wert), "rechts")
            if self.art == "fortschritt":
                self._fortschritt()
            else:
                self._zeiten()
            self._auswahl()

    @staticmethod
    def _stufe(minuten, schritt):
        return f"{minuten // 60} h" if schritt >= 60 else f"{minuten} min"

    def _datumsachse(self, belegt=()):
        """Datumsangaben in gleichmaessigem Abstand, ohne Ueberschneidung mit belegten Stellen."""
        tage = (self.bis - self.von).days
        breite = dp(52)
        je_tag = self.pw / max(tage, 1)
        schritt = next((s for s in (1, 2, 7, 14, 28, 56, 112) if s * je_tag >= breite), 224)
        zeitachse = self.art == "zeit"
        start = 0 if zeitachse else 1
        for n in range(start, tage + 1, schritt):
            tag = (self.bis - timedelta(days=n - start)) if zeitachse else self.von + timedelta(days=n)
            x = self._x(tag)
            if all(abs(x - b) >= breite for b in belegt):
                self._text(kurz(tag), x, self.y + dp(9))

    # ---- Fortschritt und Trend -------------------------------------------
    def _fortschritt(self):
        v, klausur = self.verlauf, self.verlauf.einst["klausur"]
        self._datumsachse([self._x(klausur)] if klausur >= self.von else [])
        frei = self.right                       # linkes Ende der Beschriftung "Klausur"
        if klausur >= self.von:
            x = self._x(klausur)
            Color(*self.schrift[:3], .6)
            Rectangle(pos=(x - dp(.5), self.py), size=(dp(1), self.ph + dp(4)))
            self._text(kurz(klausur), x, self.y + dp(9))
            frei, _r = self._text("Klausur", x, self._y(1) + dp(14))
        trend = v.trend(self.heute, self.aktuell)
        ende = trend.ab if trend else self.heute
        weg = []
        for tag in [self.von + timedelta(days=i) for i in range((ende - self.von).days + 1)]:
            wert = self.aktuell if tag == ende else v.stand(tag)
            weg += [self._x(tag), self._y(wert)]
        if trend and trend.ab < klausur and trend.pro_tag > 1e-9:
            x1, y1 = self._x(trend.ab), self._y(trend.wert)
            Color(*self.linie)
            if trend.voll_am and trend.voll_am < klausur:
                # genauer Schnittpunkt mit 100 %, das Datum ist der naechste volle Tag
                xv = x1 + (1 - trend.wert) / trend.pro_tag * self.pw / (self.bis - self.von).days
                self._gestrichelt([(x1, y1), (xv, self._y(1)), (self._x(klausur), self._y(1))])
                if trend.wert < 1:
                    self._punkt(xv, self._y(1))
                    if xv + dp(48) < frei:
                        self._text(f"100 % am {kurz(trend.voll_am)}", xv, self._y(1) + dp(14))
            else:
                self._gestrichelt([(x1, y1), (self._x(klausur), self._y(trend.zur_klausur))])
        if len(weg) >= 4:
            Color(*self.linie)
            Line(points=weg, width=dp(1.25), joint="round", cap="round")
        self._punkt(weg[-2], weg[-1])

    def _punkt(self, x, y):
        for farbe, r in ((MDApp.get_running_app().theme_cls.primaryContainerColor, dp(6)), (self.linie, dp(4))):
            Color(*farbe)
            Ellipse(pos=(x - r, y - r), size=(2 * r, 2 * r))

    def _gestrichelt(self, ecken):
        """Kivy strichelt nur Linien der Breite 1, deshalb einzelne Striche."""
        strich, luecke = dp(7), dp(5)
        rest, malen = strich, True
        for (x1, y1), (x2, y2) in zip(ecken, ecken[1:]):
            lang = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
            pos = 0
            while lang - pos > 1e-6:
                stueck = min(rest, lang - pos)
                if malen:
                    a, b = pos / lang, (pos + stueck) / lang
                    Line(points=[x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b],
                         width=dp(1.25), cap="none")
                pos += stueck
                rest -= stueck
                if rest <= 1e-6:
                    malen = not malen
                    rest = strich if malen else luecke

    # ---- Lernzeit ---------------------------------------------------------
    def _zeiten(self):
        self._datumsachse()
        platz = self.pw / ((self.bis - self.von).days + 1)
        breite = min(dp(24), max(dp(2), platz - dp(2)))
        for tag, w in sorted(self.verlauf.tage.items()):
            hoehe = self._y(w.get("sekunden", 0)) - self.py
            if not self.von <= tag <= self.bis or hoehe < 1:
                continue
            Color(*self.linie[:3], .5 if w.get("geschaetzt") else 1)
            r = min(dp(4), hoehe, breite / 2)
            RoundedRectangle(pos=(self._x(tag) - breite / 2, self.py), size=(breite, hoehe), radius=[r, r, 0, 0])

    # ---- Wert eines Tages -------------------------------------------------
    def _auswahl(self):
        if self._tag is None or not self.von <= self._tag <= self.bis:
            return
        Color(*self.schrift[:3], .5)
        Rectangle(pos=(self._x(self._tag) - dp(.5), self.py), size=(dp(1), self.ph))

    def _waehle(self, x, y):
        if self.verlauf is None or not hasattr(self, "von"):
            return
        tag = None
        if self.px <= x <= self.px + self.pw and self.y <= y <= self.top:
            tage = [self.von + timedelta(days=i) for i in range((self.bis - self.von).days + 1)]
            tag = min(tage, key=lambda t: abs(self._x(t) - x))
        if tag != self._tag:
            self._tag = tag
            self.zeichne()
            self.bei_auswahl(tag)

    def _maus(self, _window, pos):
        if self.get_root_window() and MDApp.get_running_app().root.current == "progress":
            self._waehle(*self.to_widget(*pos))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and not touch.is_mouse_scrolling:
            self._waehle(*touch.pos)
        return super().on_touch_down(touch)


class Karte(MDCard):
    """Titel mit Umschaltknopf, Graph und darunter die Kennzahlen."""

    def __init__(self, stand, **kwargs):
        super().__init__(orientation="vertical", padding=dp(16), spacing=dp(8), radius=dp(16), elevation=1,
                         theme_bg_color="Custom", size_hint_y=None, **kwargs)
        self.stand = stand                      # f() -> (Verlauf, heute, aktueller Anteil)
        self.art = "fortschritt"
        self.bind(minimum_height=self.setter("height"))
        kopf = MDBoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.titel = MDLabel(font_style="Title", role="medium", adaptive_height=False)
        self.knopf_text = MDButtonText(text="Fortschritt")
        self.knopf_icon = MDButtonIcon(icon="clock-outline")
        self.knopf = MDButton(self.knopf_icon, self.knopf_text, style="outlined", pos_hint={"center_y": .5})
        self.knopf.bind(on_release=lambda *_a: self.wechsle())
        kopf.add_widget(self.titel)
        kopf.add_widget(self.knopf)
        self.zeile = self._label("Body", "medium")      # aktueller Stand oder Wert des gewaehlten Tages
        self.graph = Graph(self._zeige_tag, size_hint_y=None, height=dp(230))
        self.zeile2 = self._label("Body", "medium")
        self.effizienz = self._label("Title", "small")
        for w in (kopf, self.zeile, self.graph, self.zeile2, self.effizienz):
            self.add_widget(w)

    @staticmethod
    def _label(stil, rolle):
        return MDLabel(font_style=stil, role=rolle, adaptive_height=True)

    def wechsle(self):
        self.art = "zeit" if self.art == "fortschritt" else "fortschritt"
        self.aktualisiere()

    def aktualisiere(self):
        v, heute, aktuell = self.stand()
        self.md_bg_color = MDApp.get_running_app().theme_cls.primaryContainerColor
        fortschritt = self.art == "fortschritt"
        self.titel.text = "Lernfortschritt" if fortschritt else "Lernzeit pro Tag"
        self.knopf_text.text = "Lernzeit" if fortschritt else "Fortschritt"
        self.knopf_icon.icon = "clock-outline" if fortschritt else "chart-line"
        if fortschritt:
            self.zeile2.text = self._trend_text(v, heute, aktuell)
        else:
            self.zeile2.text = ("Blasse Balken: aus dem App-Log geschätzt"
                                if any(w.get("geschaetzt") for w in v.tage.values()) else "")
        e = v.effizienz(heute, aktuell)
        self.effizienz.text = "Effizienz diese Woche: " + (
            f"{prozent(e)} pro Stunde" if e is not None else "noch keine Lernzeit")
        self.graph.setze(self.art, v, heute, aktuell)
        self._zeige_tag(None)

    def _trend_text(self, v, heute, aktuell):
        klausur, t = v.einst["klausur"], v.trend(heute, aktuell)
        if aktuell >= 1 - 1e-9:
            return "100 % erreicht"
        if t is None:
            return "Trend: erscheint nach der ersten beantworteten Frage"
        if t.pro_tag <= 1e-9:
            return "Trend: zuletzt kein Zuwachs, 100 % werden so nicht erreicht"
        tempo = f"Trend: +{prozent(t.pro_tag)} pro Tag"
        voll = f"100 % am {t.voll_am:%d.%m.%Y}" if t.voll_am else "100 % nicht absehbar"
        if t.voll_am and t.voll_am <= klausur or klausur <= t.ab:
            return f"{tempo}  •  {voll}"
        return f"{tempo}  •  zur Klausur {prozent(t.zur_klausur)}  •  {voll}"

    def _zeige_tag(self, tag):
        v, heute, aktuell = self.stand()
        if tag is None:
            montag = heute - timedelta(days=heute.weekday())
            self.zeile.text = f"Aktuell: {prozent(aktuell)}" if self.art == "fortschritt" else (
                f"Heute: {dauer(v.sekunden(heute, heute))}  •  Diese Woche: {dauer(v.sekunden(montag, heute))}")
            return
        if self.art == "zeit":
            text = dauer(v.sekunden(tag, tag))
        else:
            t = v.trend(heute, aktuell)
            if tag <= (t.ab if t else heute):
                text = prozent(aktuell if t and tag == t.ab else v.stand(tag))
            elif t:
                text = "Trend " + prozent(min(1, max(0, t.wert + t.pro_tag * (tag - t.ab).days)))
            else:
                text = "–"
        self.zeile.text = f"{tag:%d.%m.%Y}: {text}"
