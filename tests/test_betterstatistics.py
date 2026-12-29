"""Mod betterstatistics in der App: nachtragen, antworten, Statistikseite, Umschalten, Lernzeit, Zuruecksetzen.
Ergebnis nach $OUT, Bilder daneben.

Nicht direkt starten, sondern ueber tests/alle_tests.sh (Test-HOME mit Datenkopie)."""
import json, os, pathlib, pwd, runpy, sys, traceback
from datetime import date, datetime, timedelta
from kivy.clock import Clock

OUT = pathlib.Path(os.environ["OUT"]); R = {}; INFO = {}


def app():
    from kivymd.app import MDApp
    return MDApp.get_running_app()


def bild(name):
    from kivy.core.window import Window
    Window.screenshot(name=str(OUT.parent / f"{name}.png"))


def ablauf():
    from kivy.core.window import Window
    from filtering import SortType
    Window.size = (900, 900)
    yield 1.5
    a = app(); s = a.betterstatistics; v = s.verlauf; mod = sys.modules["lernapp_mods.betterstatistics"]
    datei = s.pfad
    R["im_test_home"] = str(datei).startswith(os.environ["HOME"])

    # Fortschritt: unabhaengig nachgerechnet, wie der Nutzer ihn beschrieben hat
    def soll():
        w = [a.progress.get_entry(q) for q in a.all_questions_list]
        return sum(e.score[-1] / e.maximum for e in w if e is not None and e.score) / 329
    tage = v.lerntage(); INFO["tage"] = {str(t): w for t, w in v.tage.items()}
    R["fortschritt"] = abs(s.aktuell() - soll()) < 1e-9
    R["nachgetragen"] = bool(tage) and all(v.tage[t]["geschaetzt"] for t in tage)
    R["letzter_tag_stimmt"] = bool(tage) and abs(v.stand(tage[-1]) - soll()) < 1e-9
    R["gespeichert"] = set(json.loads(datei.read_text())["tage"]) >= {str(t) for t in tage}

    # Feste Vorgeschichte und feste Uhrzeit, damit die Zahlen unabhaengig von den Lerndaten sind
    uhr = [datetime(2026, 12, 30, 12)]; mod.jetzt = lambda: uhr[0]
    for q in a.all_questions_list:
        e = a.progress.get_entry(q)
        if e is not None: e.score.clear()
    v.tage.clear(); v.basis = 0.0
    v.tage[date(2026, 12, 28)] = {"fortschritt": 0.0, "sekunden": 1800, "geschaetzt": True}
    v.starte_uhr(uhr[0])
    a.start_learn_session(["all"], [SortType.CATALOG_ASC], [])
    lm = a.current_learn_module
    lm.jump_to_question(next(i for i, q in enumerate(lm.questions) if q.thema_nr == "1.9"))
    a.root.current = "learn"; l = a.root.get_screen("learn"); l.show_module_question()
    yield .8
    # Taste loslassen nach 2 Minuten, dann 20 Minuten Pause (zaehlt 5), auch wenn keyboardonly die Taste verbraucht
    for minuten in (2, 20):
        uhr[0] += timedelta(minutes=minuten)
        Window.dispatch("on_key_down", 274, 0, None, []); Window.dispatch("on_key_up", 274, 0)
    R["lernzeit"] = v.tage[date(2026, 12, 30)]["sekunden"] == 7 * 60
    l.show_module_answer(); q = l.current_question
    for cb in l.answer_checkbox_widgets.values(): cb.active = True
    l.record_module_answer_and_next(True)
    wert = a.progress.get_entry(q).score[-1] / a.progress.get_entry(q).maximum
    INFO["antwort"] = (wert, s.aktuell())
    R["antwort_zaehlt"] = wert > 0 and abs(s.aktuell() - wert / 329) < 1e-9 and v.tage[date(2026, 12, 30)]["fortschritt"] == s.aktuell()
    R["antwort_gespeichert"] = json.loads(datei.read_text())["tage"]["2026-12-30"]["fortschritt"] == s.aktuell()
    v.tage[date(2026, 12, 30)]["fortschritt"] = .18; s.aktuell = lambda: .18      # ab hier: 18 % in 3 Tagen
    v.tage[date(2026, 12, 29)] = {"fortschritt": .11, "sekunden": 5400}

    a.root.current = "progress"
    yield 1
    k = s.karte; box = k.parent
    R["ganz_oben"] = box.children[-1] is k and a.root.get_screen("progress").ids.score_histogram.parent.parent is box
    R["trend_text"] = k.zeile2.text == "Trend: +6,0 % pro Tag  •  100 % am 13.01.2027"
    R["aktuell_text"] = k.zeile.text == "Aktuell: 18,0 %"
    INFO["texte"] = [k.zeile.text, k.zeile2.text, k.effizienz.text]
    # Woche ab 28.12.: 18 % in 30 + 90 + 7 Minuten
    R["effizienz"] = k.effizienz.text == "Effizienz diese Woche: 8,5 % pro Stunde"
    bild("b_fortschritt")
    yield .2
    g = k.graph; y = g.center_y
    g._waehle(g._x(date(2026, 12, 29)), y); R["wert_tag"] = k.zeile.text == "29.12.2026: 11,0 %"
    g._waehle(g._x(date(2027, 1, 1)), y); R["wert_trend"] = k.zeile.text == "01.01.2027: Trend 30,0 %"
    # Mauszeiger kommt ueber api.mauszeiger
    Window.mouse_pos = g.to_window(g._x(date(2026, 12, 28)), y); R["mauszeiger"] = k.zeile.text.startswith("28.12.2026")
    k.knopf.dispatch("on_release")
    yield .5
    R["umgeschaltet"] = g.art == "zeit" and k.titel.text == "Lernzeit pro Tag" and k.knopf_text.text == "Fortschritt"
    R["zeit_text"] = k.zeile.text == "Heute: 7 min  •  Diese Woche: 2 h 07 min"; INFO["texte"].append(k.zeile.text)
    g._waehle(g._x(date(2026, 12, 29)), y); R["wert_zeit"] = k.zeile.text == "29.12.2026: 1 h 30 min"
    bild("b_zeit")
    yield .2
    if hasattr(a, "keyboardonly"):
        n = a.keyboardonly; n.markiere(k.knopf); Window.dispatch("on_key_down", 13, 0, None, []); Window.dispatch("on_key_up", 13, 0)
        yield .5
        R["tastatur"] = g.art == "fortschritt"
    else:
        k.wechsle()

    # Schmal, hell und viele Tage: nichts ragt aus dem Bild
    a.theme_cls.theme_style = "Dark" if a.theme_cls.theme_style == "Light" else "Light"
    for i in range(50): v.tage[date(2026, 11, 8) + timedelta(days=i)] = {"fortschritt": i * .002, "sekunden": 600 * (i % 13)}
    v.einst["klausur"] = date(2027, 1, 8)
    Window.size = (420, 900)
    yield .5
    a.root.get_screen("progress").build_statistics()
    yield .7
    INFO["texte"].append(k.zeile2.text); INFO["breiten"] = (k.x, k.right, k.knopf.right, Window.width)
    R["schmal_passt"] = 0 <= k.x and k.right <= Window.width and k.knopf.right <= k.right and all(
        w.texture_size[0] <= w.width + 1 for w in (k.titel, k.zeile, k.zeile2, k.effizienz))
    R["vor_100"] = "zur Klausur" in k.zeile2.text
    bild("b_schmal")
    yield .2
    k.wechsle()
    yield .5
    bild("b_schmal_zeit")
    yield .2
    # Gleich viele Karten nach erneutem Oeffnen, Zuruecksetzen leert den Verlauf
    n = len(box.children); a.root.current = "main"
    yield .6
    a.root.current = "progress"
    yield .6
    R["nur_eine_karte"] = len(box.children) == n
    del s.aktuell
    a._reset_all_progress_data()
    yield .6
    d = json.loads(datei.read_text()); INFO["nach_reset"] = d
    R["zurueckgesetzt"] = d["tage"] == {} and d["neu_ab"] is not None and s.aktuell() == 0
    a.root.get_screen("progress").build_statistics(); k.wechsle()
    R["leer"] = k.zeile2.text.startswith("Trend: erscheint")
    uhr[0] += timedelta(minutes=1)              # Rest wird beim Beenden gespeichert
    yield .3


def weiter(it):
    try:
        t = next(it)
    except StopIteration:
        t = None
    except Exception:
        R["fehlerfrei"] = False; INFO["fehler"] = traceback.format_exc(); t = None
    if t is None:
        R.setdefault("fehlerfrei", True)
        app().stop()
    else:
        Clock.schedule_once(lambda _dt: weiter(it), t)


# Ohne vorhandenen Verlauf beginnen, damit das Nachtragen geprueft wird - nur in der Datenkopie
HEIM = pathlib.Path(os.environ["HOME"]).resolve()
if HEIM == pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir).resolve(): sys.exit("Nur mit Test-HOME starten")
(HEIM / "Documents/MST_Lernapp/statistics/betterstatistics.json").unlink(missing_ok=True)
Clock.schedule_once(lambda _dt: weiter(ablauf()), 1.5)
sys.argv = [os.environ["LOADER"]]
try:
    runpy.run_path(os.environ["LOADER"], run_name="__main__")
finally:
    try:
        d = json.loads((pathlib.Path(os.environ["HOME"]) / "Documents/MST_Lernapp/statistics/betterstatistics.json").read_text())
        R["beim_beenden_gespeichert"] = d["tage"].get("2026-12-30", {}).get("sekunden") == 60; INFO["ende"] = d
    except Exception as e:
        R["beim_beenden_gespeichert"] = False; INFO["ende"] = repr(e)
    OUT.write_text(json.dumps({"tests": R, "info": INFO}, indent=1, ensure_ascii=False, default=str))
