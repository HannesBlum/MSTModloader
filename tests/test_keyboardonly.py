"""Bedient die App nur mit Tastendruecken (Mod keyboardonly). Teil per TEIL=lernen|themen|seiten|klausur,
Ergebnis nach $OUT, Bilder daneben.

Nicht direkt starten, sondern ueber tests/alle_tests.sh (Test-HOME mit Datenkopie)."""
import json, os, pathlib, runpy, sys, traceback
from kivy.clock import Clock

OUT = pathlib.Path(os.environ["OUT"]); R = {}; INFO = {}
CODES = {"enter": 13, "escape": 27, "tab": 9, "space": 32, "up": 273, "down": 274, "right": 275, "left": 276, "backspace": 8, "shift": 304}


def druck(taste, *mods, halten=False):
    """Wie kivy/core/window/window_sdl2.py: erst on_key_down, nur unverbraucht on_keyboard, Zeichen getrennt."""
    from kivy.core.window import Window
    code = CODES.get(taste) or ord(taste.lower()); z = taste if len(taste) == 1 else " " if taste == "space" else None
    if not Window.dispatch("on_key_down", code, 0, z, list(mods)):
        Window.dispatch("on_keyboard", code, 0, z, list(mods))
    if len(z or "") == 1 and "ctrl" not in mods:
        Window.dispatch("on_textinput", z)       # kommt immer, auch wenn on_key_down verbraucht ist
    if not halten:
        Window.dispatch("on_key_up", code, 0)


def loslassen(taste):
    from kivy.core.window import Window
    Window.dispatch("on_key_up", CODES[taste], 0)


def app():
    from kivymd.app import MDApp
    return MDApp.get_running_app()


def nav(): return app().keyboardonly
def sc(): return app().root.get_screen(app().root.current)
def seite(): return app().root.current
def txt(): return nav().text(nav().marke()) if nav().marke() else None


def bis(bed, taste="down", hoechstens=80):
    """Taste druecken, bis bed(markiertes Widget) gilt."""
    for _ in range(hoechstens):
        w = nav().marke()
        if w is not None and bed(w):
            return True
        druck(taste)
    INFO.setdefault("nicht_erreicht", []).append(traceback.format_stack(limit=2)[0].strip())
    return False


def bild(name):
    from kivy.core.window import Window
    Window.screenshot(name=str(OUT.parent / f"{name}.png"))


def lernen():
    # Hauptmenue -> Filter -> Lernen
    a = app(); R["start_markiert"] = nav().marke() is not None
    yield .15
    bild("k_main")
    yield .2
    R["menue_lernen"] = bis(lambda w: nav().text(w).strip() == "Lernen"); druck("enter")
    yield 1
    R["filter_seite"] = seite() == "learn_filter"; R["filter_vorauswahl"] = "Bestätigen" in (txt() or "")
    n = len(nav().elemente()); gesehen = set()
    for _ in range(n * 4):
        gesehen.add(id(nav().marke())); druck("down")
    R["filter_alles_erreichbar"] = len(gesehen) == n; INFO["filter_elemente"] = (len(gesehen), n)
    R["kaestchen"] = bis(lambda w: isinstance(w, nav().Haken) and hasattr(w, "chapter_nr"))
    w = nav().marke(); vor = w.active; druck("enter"); R["kaestchen_enter"] = w.active != vor
    druck("enter"); R["kaestchen_zurueck"] = w.active == vor
    yield .15
    bild("k_filter")
    if a.snackbar: druck("escape")          # schliesst zuerst den Hinweisbalken (App-Verhalten)
    druck("escape")
    yield .7
    R["esc_zurueck"] = seite() == "main"; INFO["nach_esc"] = (seite(), str(a.dialog), str(a.snackbar), str(a.screen_history))
    a.start_learn_session(["all"], [__import__("filtering").SortType.CATALOG_ASC], [])
    lm = a.current_learn_module
    lm.jump_to_question(next(i for i, q in enumerate(lm.questions) if q.thema_nr == "1.9"))
    a.root.current = "learn"; sc().show_module_question()
    yield 1
    # Antwortfeld: schreiben, Absatz, Cursor, Enter zeigt die Loesung
    INFO["lernen"] = (seite(), str(nav().dialog()), [nav().text(e)[:30] or type(e).__name__ for e in nav().elemente()], txt())
    yield .15
    bild("k_lernen")
    l = sc(); f = nav().id("note_input_field"); mode = str(l.mode); frage = l.ids.question_label.text
    R["leerer_knopf_uebersprungen"] = nav().id("lern_bb_4") not in nav().elemente()
    R["lernen_vorauswahl"] = nav().marke() is f
    druck("enter"); R["feld_offen"] = f.focus; f.text = ""
    for z in "ab": druck(z)
    druck("left"); druck("c"); druck("right"); druck("enter", "shift"); druck("d")
    R["feld_text"] = f.text == "acb\nd" and l.ids.question_label.text == frage; INFO["feld_text"] = f.text
    # Umschalt bleibt beim Absatz gehalten, danach gleich ein Grossbuchstabe: Cursor muss unten bleiben
    f.text = ""
    for z in "ab": druck(z)
    druck("shift", halten=True); druck("enter", "shift"); druck("S", "shift"); loslassen("shift"); druck("e")
    R["absatz_grossbuchstabe"] = f.text == "ab\nSe"; INFO["absatz_grossbuchstabe"] = f.text
    # Markierter Text wird durch den Absatz ersetzt
    f.text = ""
    for z in "abc": druck(z)
    druck("shift", halten=True); druck("left", "shift"); druck("enter", "shift"); loslassen("shift"); druck("d")
    R["absatz_ersetzt_auswahl"] = f.text == "ab\nd"; INFO["absatz_ersetzt_auswahl"] = f.text
    druck("escape"); R["esc_verlaesst_feld"] = not f.focus and seite() == "learn" and nav().dialog() is None
    druck("enter")
    yield .15
    bild("k_schreiben")
    druck("enter", halten=True); druck("enter")
    yield 1
    R["enter_zeigt_loesung"] = str(l.mode) != mode; R["erster_haken"] = isinstance(nav().marke(), nav().Haken)
    # Teilpunkte mit Enter setzen, rechts uebernimmt und blaettert
    haken = [e for e in nav().elemente() if isinstance(e, nav().Haken)]
    for h in haken:
        if h.active: h.active = False
    druck("down"); R["teilpunkt_markiert"] = nav().marke() is haken[1]
    druck("enter"); R["teilpunkt_enter"] = l.ids.single_points_label.text == "0.5/4"; INFO["punkte"] = l.ids.single_points_label.text
    druck("enter", halten=True); druck("enter", halten=True); druck("enter")
    R["gehalten_einmal"] = not haken[1].active
    druck("enter")
    yield .15
    bild("k_loesung")
    q = l.current_question
    druck("right")
    yield 1
    R["rechts_naechste"] = l.ids.question_label.text != frage and str(l.mode) == mode
    R["rechts_speichert"] = a.progress.get_entry(q).score[-1] == .5
    # Dort ist wieder das Feld gewaehlt: Enter, tippen, Enter, Haken, rechts, Feld
    R["naechste_feld"] = nav().marke() is f and not f.focus
    druck("enter"); f.text = ""; druck("x"); R["naechste_tippen"] = f.focus and f.text == "x"
    druck("enter")
    yield 1
    R["naechste_haken"] = str(l.mode) != mode and isinstance(nav().marke(), nav().Haken)
    druck("right")
    yield 1
    R["uebernaechste_feld"] = nav().marke() is f and str(l.mode) == mode
    druck("left")
    yield 1
    druck("left")
    yield 1
    R["links_vorige"] = l.ids.question_label.text == frage
    # Auch nach dem Blaettern ueber einen Knopf ist das Feld gewaehlt
    druck("enter"); druck("enter")
    yield 1
    bis(lambda w: w is nav().id("lern_bb_3")); druck("enter")          # Bestaetigen
    yield 1
    R["bestaetigen_feld"] = nav().marke() is f and str(l.mode) == mode and l.ids.question_label.text != frage
    bis(lambda w: w is nav().id("lern_bb_1")); druck("enter")          # vorige Frage
    yield 1
    R["knopf_feld"] = nav().marke() is f and str(l.mode) == mode and l.ids.question_label.text == frage
    # Feld ausserhalb des Bilds: Die Frage bleibt von oben lesbar, erst Enter scrollt zum Feld
    from kivy.core.window import Window
    Window.size = (900, 420)
    yield .5
    l.show_module_question()
    yield 1
    sv = nav()._vorfahr(f, nav().Scroll); sv.scroll_y = 1
    yield .2
    unten = nav()._abstand(f, sv, 1); oben = sv.scroll_y
    druck("enter")
    yield .3
    INFO["klein"] = (unten, oben, nav()._abstand(f, sv, 1), nav()._abstand(f, sv, -1), sv.height, f.height)
    R["enter_scrollt_zum_feld"] = unten > 0 and f.focus and nav()._abstand(f, sv, 1) <= 1
    bild("k_klein")
    yield .2
    druck("escape"); Window.size = (900, 900)
    yield .7
    # Dialog: Kategorien, Buchstaben loesen dahinter nichts aus, Esc schliesst
    l.open_category_dialog()
    yield .8
    d = nav().dialog(); R["dialog_erkannt"] = d is not None and nav()._vorfahr(nav().marke(), type(d)) is d
    m = str(l.mode)
    yield .15
    bild("k_dialog")
    druck("enter")
    for z in "la": druck(z)
    R["dialog_tippen"] = getattr(nav().marke(), "text", "") == "la" and str(l.mode) == m and seite() == "learn"
    INFO["dialog_text"] = getattr(nav().marke(), "text", None)
    druck("escape"); druck("space"); R["dialog_schirmt_ab"] = str(l.mode) == m
    druck("escape")
    yield .8
    R["dialog_zu"] = nav().dialog() is None and seite() == "learn"
    druck("escape")
    yield .8
    R["beenden_harmlos"] = nav().dialog() is not None; INFO["beenden_vorauswahl"] = txt()
    druck("escape")
    yield .5


def themen():
    a = app()
    # Themen-Lernen (so startet die Seite "Lernen"): Durchlauf ueber mehrere Themen
    ST = __import__("filtering").SortType
    a.start_topic_learning_session(["all"], [ST.CATALOG_ASC], [2], [])
    yield 1
    l = sc(); weg = []; ok = True
    for n in range(14):
        vor = nav().kontext(); m = nav().marke()
        weg.append((str(l.mode)[8:], l.ids.meta_label.text[-25:], l.ids.question_label.text[:25], (txt() or "")[:25] or type(m).__name__))
        druck("right" if isinstance(m, nav().Haken) else "enter")
        if isinstance(m, nav().Text): druck("enter")        # Feld geoeffnet, nochmal Enter zeigt die Loesung
        yield .6
        if nav().dialog() is not None: weg.append(("dialog", txt())); break
        ok &= nav().kontext() != vor and nav().marke() is not None
    R["themen_durchlauf"] = ok; INFO["themen"] = weg
    vor = l.ids.question_label.text; druck("left")
    yield .7
    R["themen_links"] = l.ids.question_label.text != vor or str(l.mode)[8:] != weg[-1][0]
    # Bildzoom
    a.start_topic_learning_session(["all"], [ST.CATALOG_ASC], [2], [])
    yield .7
    tl = a.current_topic_learner; l = sc()
    for _ in range(40):
        q = tl.get_current_question()
        if q and q.fragenskizze: break
        tl.next_question_across_topics()
    l.show_topic_question()
    yield 1
    INFO["bild"] = [type(e).__name__ for e in nav().elemente()]
    bild("k_bild")
    R["bild_erreicht"] = bis(lambda w: type(w).__name__ == "ImagePreviewCard", "up"); druck("enter")
    yield 1
    R["zoom_offen"] = seite() == "image_zoom"
    s = sc().ids.image_scatter; x, y = s.pos; druck("right"); druck("up")
    R["zoom_pfeile"] = s.x < x and s.y < y
    yield .15
    bild("k_zoom")
    druck("escape")
    yield .7
    R["zoom_zu"] = seite() == "learn"


def seiten():
    a = app()
    # Uebrige Seiten: alles erreichbar
    for name in ("chapters", "search", "settings", "progress", "info", "klausur_config"):
        a.root.current = name
        yield 1
        n = len(nav().elemente()); gesehen = set()
        for _ in range(n * 3 + 60):
            gesehen.add(id(nav().marke())); druck("down")
        R[f"{name}_erreichbar"] = n > 0 and len(gesehen) == n; INFO[name] = (len(gesehen), n)
        yield .15
        bild(f"k_{name}")
        if name == "search":
            bis(lambda w: isinstance(w, nav().Text)); druck("enter")
            for z in "bond": druck(z)
            yield 1.2
            druck("enter"); R["suche_treffer"] = nav()._ist_knopf(nav().marke()); druck("enter")
            yield 1
            R["treffer_offen"] = nav().dialog() is not None or seite() != "search"
            yield .15
            bild("k_treffer")
            druck("escape")
            yield .7
    # Schalter
    a.root.current = "settings"
    yield 1
    stil = a.theme_cls.theme_style; bis(lambda w: isinstance(w, nav().Schalter)); druck("enter")
    yield .5
    R["schalter"] = a.theme_cls.theme_style != stil
    yield .15
    bild("k_dunkel")
    druck("enter")


def klausur():
    a = app()
    # Klausur: Enter im Feld speichert und geht weiter, am Ende auf Abgeben
    a.root.current = "klausur_config"
    yield .8
    R["klausur_leeres_feld"] = nav().marke() is nav().id("punkte_field")
    for zahl in ("60", "45"):                   # Punktzahl, Zeit
        druck("enter")
        for z in zahl: druck(z)
        druck("enter")
    INFO["klausur_eingabe"] = (sc().ids.punkte_field.text, sc().ids.zeit_field.text, txt())
    druck("enter")
    for _ in range(40):                         # wird im Hintergrund zusammengestellt
        yield .5
        if seite() == "klausur": break
    yield 1
    k = sc(); R["klausur_start"] = seite() == "klausur"
    if R["klausur_start"]:
        feld = nav().id("answer_field"); R["klausur_feld"] = nav().marke() is feld
        druck("enter"); druck("x"); druck("enter")
        yield .7
        R["klausur_enter_weiter"] = k.index == 1
        yield .15
        bild("k_klausur")
        druck("left")
        yield .7
        R["klausur_gespeichert"] = k.index == 0 and feld.text == "x"
        bis(lambda w: w is nav().id("klausur_btn_weiter")); druck("enter")
        yield .7
        R["klausur_knopf_feld"] = k.index == 1 and nav().marke() is feld
        k.index = len(k.versuch.fragen) - 1; k.show_frage()
        yield .7
        druck("enter"); druck("y"); druck("enter")
        yield .7
        R["klausur_ende"] = nav().marke() is nav().id("klausur_btn_abgeben")
        druck("enter")
        yield 1
        INFO["abgeben_dialog"] = txt()
        if nav().dialog() is not None:
            bis(lambda w: "Abgeben" in nav().text(w)); druck("enter")
            yield 1
        R["bewertung"] = seite() == "klausur_review"; r = sc()
        if R["bewertung"]:
            i = r.index; druck("right")
            yield .7
            R["bewertung_rechts"] = r.index == i + 1
            yield .15
            bild("k_review")
            w = nav().marke(); vor = getattr(w, "active", None); druck("enter")
            R["bewertung_enter"] = vor is None or w.active != vor
    # Hilfe
    druck("h", "ctrl")
    yield .8
    R["hilfe"] = "Keyboardonly" in nav().text(nav().dialog()) if nav().dialog() else False
    yield .15
    bild("k_hilfe")
    from kivy.uix.scrollview import ScrollView
    sv = next(w for w in nav().dialog().walk() if isinstance(w, ScrollView)) if nav().dialog() else None
    if sv is not None:
        for _ in range(12):
            if isinstance(nav().marke(), ScrollView) and sv.scroll_y < .02: break
            druck("down")
        R["hilfe_scrollt"] = sv.scroll_y < .02


def ablauf():
    from kivy.core.window import Window
    Window.size = (900, 900)
    yield 1.5
    yield from {"lernen": lernen, "themen": themen, "seiten": seiten, "klausur": klausur}[os.environ["TEIL"]]()


def weiter(it):
    try:
        t = next(it)
    except StopIteration:
        t = None
    except Exception:
        R["fehlerfrei"] = False; INFO["fehler"] = traceback.format_exc(); t = None
    if t is None:
        R.setdefault("fehlerfrei", True)
        OUT.write_text(json.dumps({"tests": R, "info": INFO}, indent=1, ensure_ascii=False, default=str))
        app().stop()
    else:
        Clock.schedule_once(lambda _dt: weiter(it), t)


Clock.schedule_once(lambda _dt: weiter(ablauf()), 1.5)
sys.argv = [os.environ["LOADER"]]
runpy.run_path(os.environ["LOADER"], run_name="__main__")
