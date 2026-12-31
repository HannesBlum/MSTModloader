"""Keyboardonly: die Lernapp vollstaendig ohne Maus bedienen.

Das aktuelle Element (Button, Kaestchen, Schalter, Listeneintrag, Bild,
Textfeld) bekommt einen breiteren Rand in Form und Farbe der App. Die Elemente werden auf jeder Seite und in jedem Dialog aus dem Widget-Baum
gelesen, es gibt keine festen Listen. Tastenbelegung: DOKUMENTATION.md, Abschnitt 2.2.
"""
import re
import time
import weakref

NAME = "Keyboardonly"
VERSION = "1.0.1"
BESCHREIBUNG = "App vollständig mit der Tastatur bedienen (Pfeiltasten, Enter, Esc)"

HILFE = ("Keyboardonly (Mod, hat Vorrang vor den Kürzeln unten):\n"
         "Pfeil hoch / runter = voriges / nächstes Element (scrollt mit)\n"
         "Enter = markiertes Element auslösen, Feld öffnen, Antwort bestätigen\n"
         "Bei jeder neuen Frage ist das Antwortfeld ausgewählt: Enter und lostippen\n"
         "Umschalt+Enter = Absatz im Antwortfeld\n"
         "Pfeil links / rechts = vorige / nächste Frage, sonst voriges / nächstes Element\n"
         "Esc = Textfeld verlassen, sonst zurück\n"
         "Tab / Umschalt+Tab = nächstes / voriges Element (auch aus Textfeldern)\n"
         "Bildzoom: Pfeile verschieben das Bild, Plus / Minus zoomen\n\n")

FRAGEN_SEITEN = ("learn", "klausur", "klausur_review")     # links/rechts wechselt die Frage
# Buttons, auf denen die Markierung beim Fragenwechsel stehen bleibt (nur in der Bewertung:
# beim Lernen und in der Klausur ist bei jeder Frage das Antwortfeld ausgewaehlt)
BLAETTERN = ("review_btn_zurueck", "review_btn_weiter")
# Seiten, auf denen die Markierung beim Zurueckkommen dort steht, wo sie war
MERKEN = ("main", "chapters", "search", "settings", "progress", "info")
HARMLOS = re.compile(r"abbr|nein|zurück|schließen|weiter|ok\b", re.I)


class Navigator:
    def __init__(self, app, api):
        from kivy.clock import Clock
        from kivy.graphics import Color, Line
        from kivy.metrics import dp
        from kivy.uix.behaviors import ButtonBehavior
        from kivy.uix.label import Label
        from kivy.uix.modalview import ModalView
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.textinput import TextInput
        from kivymd.uix.appbar import MDTopAppBar
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.label import MDIcon
        from kivymd.uix.selectioncontrol import MDCheckbox, MDSwitch
        self.app, self.log, self.dp, self.window = app, api.log, dp, api.fenster()
        self.Button, self.Label, self.Scroll, self.Text = ButtonBehavior, Label, ScrollView, TextInput
        self.Leiste, self.Haken, self.Schalter = MDTopAppBar, MDCheckbox, MDSwitch
        self.Dialoge, self.Icon = (MDDialog, ModalView), MDIcon
        self._marke = None              # weakref auf das markierte Widget
        self._index = 0                 # letzte Position, falls das Widget verschwindet
        self._kontext = None
        self._merker = {}               # Kontext -> zuletzt markiertes Widget
        self._behalten = None
        self._auto_bis = 0              # so lange wird die Vorauswahl nachgefuehrt
        self._maus = False
        self._fehler = False
        self._letztes = None
        with self.window.canvas.after:
            self._farbe = Color(1, 1, 1, 0)
            self._linie = Line(width=dp(1.5), rounded_rectangle=(0, 0, 1, 1, 1))
        api.eingabe(self._eingabe)
        Clock.schedule_interval(self.tick, 1 / 30)

    # ---- Umgebung ---------------------------------------------------------
    def dialog(self):
        for w in self.window.children:          # vorderstes zuerst
            if isinstance(w, self.Dialoge) and getattr(w, "_is_open", True):
                return w
        return None

    @property
    def seite(self):
        return self.app.root.current

    def screen(self):
        return self.app.root.get_screen(self.seite)

    def id(self, name):
        """Widget mit dieser kv-id (ids liefert nur Proxys, die nicht "is"-gleich sind) oder None."""
        w = self.screen().ids.get(name)
        return w.__self__ if w is not None else None

    def wurzel(self):
        return self.dialog() or self.screen()

    def kontext(self):
        d = self.dialog()
        if d is not None:
            return ("dialog", id(d))
        sc = self.screen()
        if self.seite == "learn":
            return ("learn", str(getattr(sc, "mode", "")), sc.ids.meta_label.text, sc.ids.question_label.text)
        if self.seite in FRAGEN_SEITEN:
            return (self.seite, id(getattr(sc, "versuch", None)), getattr(sc, "index", 0))
        return (self.seite,)

    # ---- Elemente ---------------------------------------------------------
    def _bedienbar(self, w):
        if isinstance(w, (self.Haken, self.Schalter, self.Text)):
            return True
        # Die App bindet Aktionen per kv/bind oder weist sie direkt zu (btn.on_release = ...).
        # Karten und Listeneintraege ohne Aktion sind keine Bedienelemente.
        if not isinstance(w, self.Button):
            return False
        # Unbenutzte Knoepfe der Lernseite: nur Text und Symbol sind deaktiviert, nicht der Knopf
        beschriftung = [x for x in w.walk(restrict=True) if x is not w and isinstance(x, self.Label)]
        if beschriftung and all(x.disabled for x in beschriftung):
            return False
        return any(
            w.get_property_observers(e) or e in vars(w) for e in ("on_release", "on_press"))

    def elemente(self, wurzel=None):
        """Bedienbare, sichtbare Widgets in Lesereihenfolge."""
        out = []

        def lauf(w):
            for c in reversed(w.children):
                if c.disabled or c.opacity == 0 or c.width <= 1 or c.height <= 1:
                    continue
                if self._bedienbar(c):
                    out.append(c)
                    continue
                vorher = len(out)
                lauf(c)
                # Scrollbarer Text ohne Bedienelemente ist selbst ein Halt, sonst nicht lesbar
                if isinstance(c, self.Scroll) and len(out) == vorher and self._rest(c, 1) + self._rest(c, -1) > 0:
                    out.append(c)
        lauf(wurzel or self.wurzel())
        return out

    def marke(self):
        w = self._marke() if self._marke else None
        return w if w is not None and w.get_root_window() and not w.disabled else None

    def markiere(self, w, scrollen=True):
        self._marke = weakref.ref(w) if w is not None else None
        self._maus = False
        if w is not None:
            if self._kontext and self._kontext[0] in MERKEN:
                self._merker[self._kontext] = self._marke
            if scrollen:
                self.zeige(w)

    def text(self, w):
        return " ".join(x.text for x in w.walk(restrict=True)
                        if isinstance(x, self.Label) and not isinstance(x, self.Icon) and x.text)

    def vorauswahl(self, els):
        if not els:
            return None
        inhalt = [e for e in els if not self._in_leiste(e)] or els
        haken = [e for e in inhalt if isinstance(e, self.Haken)]
        knoepfe = [e for e in inhalt if self._ist_knopf(e)]
        felder = [e for e in inhalt if isinstance(e, self.Text)]
        if self.dialog():
            if felder:
                return felder[0]
            # Nie eine Aktion wie "Loeschen" vorauswaehlen, wenn es einen harmlosen Knopf gibt
            return next((k for k in reversed(knoepfe) if HARMLOS.search(self.text(k))), (knoepfe or inhalt)[-1])
        if self.seite == "learn":
            # Loesung: erstes Kaestchen. Frage: Antwortfeld. Sonst der Hauptknopf
            knopf = [self.id("lern_bb_3")] if self.id("lern_bb_3") in els else []
            return (haken or felder or knopf or inhalt)[0]
        if self.seite == "klausur_review":
            return (haken or felder or inhalt)[0]
        if self.seite in ("klausur", "search"):
            return (felder or inhalt)[0]
        leer = [f for f in felder if not f.text.strip()]
        if self.seite == "klausur_config" and leer:
            return leer[0]                      # Punktzahl und Zeit sind Pflicht
        if self.seite in ("learn_filter", "klausur_config", "klausur_ergebnis"):
            return (knoepfe or inhalt)[-1]
        return next((e for e in inhalt if not isinstance(e, self.Text)), inhalt[0])

    def _ist_knopf(self, w):
        return self._bedienbar(w) and not isinstance(w, (self.Text, self.Haken, self.Schalter))

    def _vorfahr(self, w, typ):
        p = w.parent
        while p is not None and p is not self.window and p.parent is not p:
            if isinstance(p, typ):
                return p
            p = p.parent
        return None

    def _in_leiste(self, w):
        return self._vorfahr(w, self.Leiste) is not None

    # ---- Scrollen ---------------------------------------------------------
    def _rest(self, sv, richtung):
        """Wie viele Pixel sv noch nach unten (1) bzw. oben (-1) scrollen kann."""
        if not sv.children or not sv.do_scroll_y:
            return 0
        platz = max(0, sv.children[0].height - sv.height)
        y = min(1, max(0, sv.scroll_y))
        return platz * (y if richtung > 0 else 1 - y)

    def _scrolle(self, sv, richtung, pixel):
        platz = max(1, sv.children[0].height - sv.height)
        sv.scroll_y = min(1, max(0, sv.scroll_y - richtung * pixel / platz))
        sv.update_from_scroll()                 # Positionen sofort nachziehen, nicht erst im naechsten Bild

    def _abstand(self, w, sv, richtung):
        """Pixel, die w in dieser Richtung ausserhalb des sichtbaren Bereichs liegt (<= 0: sichtbar)."""
        _x, y, _r, o = self.rechteck(w)
        _x, su, _r, so = self.rechteck(sv)
        if o - y > sv.height:                   # hoeher als der Bereich: Anfang genuegt
            return su - o if richtung > 0 else y - so
        return su - y if richtung > 0 else o - so

    def zeige(self, w):
        sv = self._vorfahr(w, self.Scroll)
        if sv is None:
            return
        for r in (1, -1):
            a = self._abstand(w, sv, r)
            if a > 0:
                self._scrolle(sv, r, min(a + self.dp(12), self._rest(sv, r)))
                return

    def bewege(self, richtung):
        els = self.elemente()
        if not els:
            return
        cur = self.marke()
        if cur not in els:
            self.markiere(els[min(self._index, len(els) - 1)])
            return
        i = els.index(cur)
        ziel = els[(i + richtung) % len(els)]
        if isinstance(cur, self.Scroll):
            if self._rest(cur, richtung) > 1:
                self._scrolle(cur, richtung, cur.height * 0.6)
                return
        else:
            sv = self._vorfahr(cur, self.Scroll)
            if sv is not None:
                weg = self._abstand(cur, sv, richtung)
                if weg > 0 or self._abstand(cur, sv, -richtung) > 0:
                    # Markierung liegt ausserhalb: erst dorthin, in lesbaren Schritten
                    if weg > sv.height * 0.75:
                        self._scrolle(sv, richtung, sv.height * 0.6)
                    else:
                        self.zeige(cur)
                    return
            ziel_sv = self._vorfahr(ziel, self.Scroll)
            if ziel_sv is not None and self._abstand(ziel, ziel_sv, richtung) > ziel_sv.height * 0.75:
                self._scrolle(ziel_sv, richtung, ziel_sv.height * 0.6)      # langer Text dazwischen
                return
            if sv is not None and ziel_sv is not sv and self._rest(sv, richtung) > self.dp(48):
                self._scrolle(sv, richtung, sv.height * 0.6)                # Rest unter/ueber dem letzten
                return
        self._index = els.index(ziel)
        self.markiere(ziel)

    # ---- Rahmen -----------------------------------------------------------
    def rechteck(self, w):
        """x, y, rechts, oben in Fensterkoordinaten."""
        x, y = w.to_window(w.x, w.y)
        r, o = w.to_window(w.right, w.top)
        return x, y, r, o

    def rand(self, w):
        """(Rechteck, Radius, Farbe, Breite) des breiteren Rands: moeglichst der eigene Rand des Widgets."""
        dp, primaer = self.dp, self.app.theme_cls.primaryColor
        x, y, r, o = self.rechteck(w)
        if isinstance(w, self.Haken):               # das gezeichnete Kaestchen im 24er-Icon
            mx, my, h = (x + r) / 2, (y + o) / 2, w.font_size * 0.36 + (dp(4) if w.active else 0)
            return (mx - h, my - h, mx + h, my + h), dp(5 if w.active else 2), w.color, dp(3)
        radius = getattr(w, "radius", None) or 0
        radius = radius if isinstance(radius, (int, float)) else max(radius)
        linie = getattr(w, "line_color", None)
        voll = getattr(w, "style", None) == "filled" or isinstance(w, self.Schalter) and w.active
        if linie and linie[3] > 0 and not voll:     # hat einen Rand: genau dort, gleiche Farbe
            return (x, y, r, o), radius, linie, dp(5)       # oft grau, deshalb am breitesten
        if isinstance(w, self.Text):
            return (x, y, r, o), radius, primaer, dp(4)
        if voll:                                    # Rand in Fuellfarbe braucht Abstand
            a = dp(5)
            return (x - a, y - a, r + a, o + a), radius + a, primaer, dp(4)
        if isinstance(w, self.Icon):                # Symbolknopf: Farbe des Symbols
            return (x, y, r, o), radius, w.color, dp(4)
        return (x, y, r, o), radius or dp(8), primaer, dp(4)

    def tick(self, _dt=0):
        try:
            self._tick()
            self._fehler = False
        except Exception:
            self._farbe.a = 0
            if not self._fehler:                # nicht 30-mal pro Sekunde protokollieren
                self.log.exception("Markierung konnte nicht aktualisiert werden")
            self._fehler = True

    def _tick(self):
        if self.app.root is None:
            return
        k = self.kontext()
        jetzt = time.monotonic()
        if k != self._kontext:
            self._kontext, self._auto_bis = k, jetzt + 0.5
        if jetzt < self._auto_bis:
            els = self.elemente()
            alt = self._merker.get(k) if k[0] in MERKEN else self._behalten if k[0] in FRAGEN_SEITEN else None
            alt = alt() if alt else None
            w = alt if alt in els else self.vorauswahl(els)
            self._marke = weakref.ref(w) if w is not None else None
            if w is not None:
                self._index = els.index(w)
        elif self.marke() is None:
            els = self.elemente()
            if els:
                self.markiere(els[min(self._index, len(els) - 1)])
        self._zeichne()

    def _zeichne(self):
        w = self.marke()
        if w is None or self._maus:
            self._farbe.a = 0
            return
        (x, y, r, o), radius, farbe, breite = self.rand(w)
        sv = self._vorfahr(w, self.Scroll)
        if sv is not None:
            _x, su, _r, so = self.rechteck(sv)
            y, o = max(y, su), min(o, so)
            if o - y < 2:
                self._farbe.a = 0
                return
        a = breite / 2                        # halbe Strichbreite, am Fensterrand nichts abschneiden
        x, y = max(x, a), max(y, a)
        r, o = min(r, self.window.width - a), min(o, self.window.height - a)
        b, h = max(r - x, 1), max(o - y, 1)
        neu = (x, y, b, h, max(min(radius, b / 2, h / 2), 1))
        if neu != self._letztes:
            self._letztes = neu
            self._linie.rounded_rectangle = neu
        if self._linie.width != a:              # Kivy zaehlt die halbe Breite
            self._linie.width = a
        self._farbe.rgba = farbe

    def _eingabe(self, art):
        if art == "maus":
            self._maus = True                   # Maus benutzt: Rahmen bis zur naechsten Taste weg

    # ---- Ausloesen --------------------------------------------------------
    def ausloesen(self, w):
        if isinstance(w, self.Text):
            self.zeige(w)                       # die Vorauswahl scrollt nicht, das Feld kann verdeckt sein
            w.focus = True
            w.do_cursor_movement("cursor_end", control=True)
        elif isinstance(w, self.Schalter):
            w.active = not w.active
        elif isinstance(w, self.Scroll):
            pass
        else:
            self._behalten = weakref.ref(w) if w in [self.id(n) for n in BLAETTERN] else None
            w.trigger_action(0)

    def feld_bestaetigen(self, feld):
        sc, d = self.screen(), self.dialog()
        feld.focus = False
        self._behalten = None
        if d is None and self.seite == "learn" and feld is self.id("note_input_field"):
            sc.on_button_3()                    # Antwort anzeigen
        elif d is None and self.seite == "klausur" and feld is self.id("answer_field"):
            vorher = sc.index
            sc.naechste_frage()                 # speichert die Antwort
            if sc.index == vorher:              # letzte Frage
                self.markiere(self.id("klausur_btn_abgeben"))
        elif d is not None and callable(getattr(d, "_on_confirm", None)):
            d._on_confirm()
        else:
            if not feld.multiline:
                feld.dispatch("on_text_validate")
            self._nach_feld(feld, 1)

    def _nach_feld(self, feld, richtung):
        self._auto_bis = 0
        els = self.elemente()
        if feld in els:
            self._index = els.index(feld)
            self.markiere(els[(self._index + richtung) % len(els)])

    # ---- Tasten -----------------------------------------------------------
    def taste(self, taste, mods, gehalten):
        if self.app.root is None or mods & {"ctrl", "alt", "meta"}:
            return False
        self._tick()
        els = self.elemente()
        feld = next((e for e in els if isinstance(e, self.Text) and e.focus), None)
        if feld is not None:
            return self._taste_im_feld(feld, taste, mods, gehalten)
        self._maus = False
        if self.seite == "image_zoom" and not self.dialog() and taste in ("up", "down", "left", "right"):
            s = self.dp(60)
            dx, dy = {"left": (s, 0), "right": (-s, 0), "up": (0, -s), "down": (0, s)}[taste]
            bild = self.screen().ids.image_scatter
            bild.pos = (bild.x + dx, bild.y + dy)
            return True
        if taste in ("left", "right") and self.seite in FRAGEN_SEITEN and not self.dialog():
            self._behalten = None
            return gehalten                     # die App wechselt die Frage, aber nur einmal pro Druck
        if taste in ("up", "down", "left", "right", "tab"):
            self._auto_bis = 0
            zurueck = taste in ("up", "left") or (taste == "tab" and "shift" in mods)
            self.bewege(-1 if zurueck else 1)
            return True
        if taste == "enter":
            w = self.marke()
            if w is None and els:
                w = els[0]
            if w is not None and not gehalten:
                self.ausloesen(w)
            return True
        # Hinter einem offenen Dialog sollen keine Kuerzel der App ausgeloest werden
        return self.dialog() is not None and taste not in ("escape", "backspace")

    def _taste_im_feld(self, feld, taste, mods, gehalten):
        self.markiere(feld, scrollen=False)
        self._auto_bis = 0
        if taste == "enter":
            if "shift" in mods and feld.multiline:
                # Wie Kivys eigenes Enter: Schon das Druecken von Umschalt beginnt eine (leere) Auswahl. Bliebe
                # sie, wuerde ein Grossbuchstabe danach sie "ersetzen" und der Cursor nach oben springen.
                feld.delete_selection()
                feld.insert_text("\n")
            elif not gehalten:
                self.feld_bestaetigen(feld)
            return True
        if taste == "escape":
            feld.focus = False
            return True
        if taste == "tab":
            feld.focus = False
            self._nach_feld(feld, -1 if "shift" in mods else 1)
            return True
        # Die App kennt nur Felder auf Seiten: In Dialogen wuerde z. B. "l" dahinter weiterblaettern.
        # Das Zeichen selbst kommt getrennt (on_textinput) und wird trotzdem geschrieben.
        return self.dialog() is not None and (len(taste) == 1 or taste == "space")


def install(api):
    if not hasattr(api, "eingabe"):
        raise RuntimeError("Keyboardonly braucht MSTModloader 1.0.0 oder neuer")

    def start(app):
        nav = Navigator(app, api)
        app.keyboardonly = nav                  # fuer Tests und andere Mods
        api.taste(nav.taste)

        def show_dialog(original, self, *args, **kwargs):
            args = list(args)
            if "Tastenkombinationen" in (kwargs.get("headline"), *args[1:2]):
                if "text" in kwargs:
                    kwargs["text"] = HILFE + kwargs["text"]
                elif len(args) > 2:
                    args[2] = HILFE + args[2]
            return original(self, *args, **kwargs)
        api.wrap(type(app), "show_dialog", show_dialog)
    api.nach_app_start(start)
