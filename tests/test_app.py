"""App-Test ueber den MSTModloader. Szenario per TEST=learn|review|topic|footer, Ergebnis nach $TP_OUT/<TEST>_<TAG>.json.

Nicht direkt starten, sondern ueber tests/alle_tests.sh (Test-HOME mit Datenkopie)."""
import json, os, runpy, sys, traceback
from kivy.clock import Clock

OUT = os.environ["TP_OUT"]; TEST = os.environ["TEST"]; R = {}; V = {}


def step(t):
    def deco(fn):
        def run(dt):
            try:
                fn()
            except Exception:
                R.setdefault("errors", []).append(traceback.format_exc())
        Clock.schedule_once(run, t)
        return fn
    return deco


def app():
    from kivymd.app import MDApp
    return MDApp.get_running_app()


def cbs_of(row):
    from kivymd.uix.selectioncontrol import MDCheckbox
    return [w for w in row.walk(restrict=True) if isinstance(w, MDCheckbox)]


def finish(shot=None):
    from kivy.core.window import Window
    if shot:
        Window.screenshot(name=f"{OUT}/{shot}.png")
    app().stop()


@step(1)
def size():
    from kivy.core.window import Window
    Window.size = (int(os.environ.get("TP_W", 800)), 900)


@step(2)
def s1():
    a = app()

    if TEST == "footer":
        return
    from filtering import SortType
    if TEST in ("learn",):
        a.start_learn_session(["all"], [SortType.CATALOG_ASC], [])
        lm = a.current_learn_module
        lm.jump_to_question(next(i for i, q in enumerate(lm.questions) if q.thema_nr == "1.9"))
        sc = a.root.get_screen("learn"); sc.show_module_question(); sc.show_module_answer()
    elif TEST == "topic":
        a.start_topic_learning_session(["all"], [SortType.CATALOG_ASC], [1], [])
        tl = a.current_topic_learner; sc = a.root.get_screen("learn"); sc.show_topic_question()
        for _ in range(10):
            q = tl.get_current_question()
            if q and any(isinstance(p, list) and len(p) > 1 for p in q.punkte_detail):
                break
            tl.next_question(); sc.show_topic_question()
        sc.show_topic_answer()
    elif TEST == "review":
        import klausur
        qs = [q for q in a.all_questions_list if q.thema_nr in ("1.9", "2.5")]
        fr = [klausur.KlausurFrage.aus_question(q) for q in qs]
        v = klausur.KlausurVersuch(id="t", erstellt_at="2026-12-28T10:00:00", dauer_minuten=60,
                                   fragen=fr, gesamt_punkte=sum(f.punkte_max for f in fr))
        V["v"] = v; a.root.current = "klausur_review"
        sc = a.root.get_screen("klausur_review"); sc.start_review(v, 0)


@step(3.5)
def s2():
    a = app()
    if TEST == "footer":
        from kivy.core.window import Window
        for c in list(Window.children):
            for w in list(c.walk()):
                if "Snackbar" in type(w).__name__ and w.parent:
                    w.parent.remove_widget(w)
        return
    if TEST in ("learn", "topic"):
        sc = a.root.get_screen("learn"); rows = list(reversed(sc.answer_items_layout.children))
        R["n_rows"] = len(rows); R["sub_rows"] = sum(1 for r in rows if getattr(r, "teilpunkt_zeile", False))
        # Zustand herstellen: alles aus, dann gezielt anklicken
        for r in rows:
            if not getattr(r, "teilpunkt_zeile", False):
                cbs_of(r)[0].active = False
        R["start"] = sc.ids.single_points_label.text
        subs = [r for r in rows if getattr(r, "teilpunkt_zeile", False)]
        mains = [r for r in rows if not getattr(r, "teilpunkt_zeile", False)]
        cbs_of(subs[0])[0].active = True                      # ein Teilpunkt
        R["nach_teilpunkt"] = (sc.ids.single_points_label.text, cbs_of(mains[0])[0].active)
        cbs_of(subs[1])[0].active = True                      # zweiter -> Antwort voll
        R["nach_beiden"] = (sc.ids.single_points_label.text, cbs_of(mains[0])[0].active)
        if len(subs) >= 4:
            cbs_of(mains[1])[0].active = True                 # Hauptcheckbox -> alle Teilpunkte
            R["haupt_2"] = (sc.ids.single_points_label.text, [cbs_of(subs[2])[0].active, cbs_of(subs[3])[0].active])
        q = sc.current_question; V["q"] = q
        (sc.record_module_answer_and_next if TEST == "learn" else sc.record_topic_answer_and_next)()
        e = a.progress.get_entry(q); R["statistik"] = (e.score[-1], e.maximum)
        if TEST == "learn":
            a.current_learn_module.previous_question(); sc.show_module_question(); sc.show_module_answer()
    if TEST == "review":
        sc = a.root.get_screen("klausur_review"); kf = sc.versuch.fragen[sc.index]
        rows = list(reversed(sc.ids.loesung_items_container.children))
        R["sub_rows"] = sum(1 for r in rows if getattr(r, "teilpunkt_zeile", False))
        cbs_of(rows[1])[0].active = True
        R["teilpunkt"] = (kf.awarded, sc.ids.punkte_field.text)
        cbs_of(rows[6])[0].active = True
        R["haupt"] = (kf.awarded, sc.ids.punkte_field.text)
        sc._save_current()
        import klausur
        d = V["v"].to_dict(); v2 = klausur.KlausurVersuch.from_dict(json.loads(json.dumps(d)))
        R["gespeichert"] = d["fragen"][sc.index].get("teilpunkte_auswahl")
        R["geladen"] = {str(k): v for k, v in getattr(v2.fragen[sc.index], "_tp_sel", {}).items()}
        V["v"].abschliessen(); R["ergebnis"] = (V["v"].erreicht, V["v"].note)


@step(5)
def s3():
    R["footer"] = app().footer_version_text
    if TEST == "learn":
        sc = app().root.get_screen("learn")
        R["wiederhergestellt"] = sc.ids.single_points_label.text
    finish(f"{TEST}_{os.environ.get('TAG', '')}")


try:
    sys.argv = [os.environ["LOADER"]] + sys.argv[1:]
    runpy.run_path(os.environ["LOADER"], run_name="__main__")
finally:
    json.dump(R, open(f"{OUT}/{TEST}_{os.environ.get('TAG', '')}.json", "w"), ensure_ascii=False, indent=1, default=str)
