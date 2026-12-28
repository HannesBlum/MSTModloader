"""Prueft fuer ALLE Fragen im Lernmodus, dass unter jeder Antwort genau ihre Teilpunkte stehen,
und klickt Frage 14.2 (zweimal „Gleichungen“, Issue #13) durch. Ergebnis nach $OUT (json).

Nicht direkt starten, sondern ueber tests/alle_tests.sh (Test-HOME mit Datenkopie)."""
import json, os, runpy, sys, traceback
from kivy.clock import Clock
R = {}


def pruefen(dt):
    try:
        from kivymd.app import MDApp
        from kivymd.uix.label import MDLabel
        from kivymd.uix.selectioncontrol import MDCheckbox
        a = MDApp.get_running_app(); sc = a.root.get_screen("learn")
        tp = sys.modules["lernapp_mods.teilpunktemod"]

        def text(r): return next((w.text for w in r.walk(restrict=True) if isinstance(w, MDLabel) and len(w.text) > 2), "")
        def cb(r): return next(w for w in r.walk(restrict=True) if isinstance(w, MDCheckbox))

        richtig = falsch = teile = 0; fehler = []
        R["fragen"] = len(a.all_questions_list)
        for q in a.all_questions_list:
            sc._display_answer_items(q)
            rows = list(reversed(sc.answer_items_layout.children)); items = sc.current_answer_items
            gruppen = []
            for r in rows:
                if getattr(r, "teilpunkt_zeile", False): gruppen[-1][1].append(text(r))
                else: gruppen.append((r, []))
            for i, (r, subs) in enumerate(gruppen):
                parts = tp.CATALOG.lookup(q.thema_nr, i, items[i].text, items[i].points) or []
                soll = [f"{t} ({tp._fmt(p)}P)" for p, t in parts]
                if subs == soll:
                    if soll: richtig += 1; teile += len(soll)
                else:
                    falsch += 1; fehler.append((str(q.thema_nr), i, len(subs), len(soll)))
        R["antworten_mit_teilpunkten"] = richtig; R["teilpunkte"] = teile
        R["falsch_zugeordnet"] = falsch; R["fehler"] = fehler[:5]

        q = [q for q in a.all_questions_list if str(q.thema_nr) == "14.2"][0]
        sc._display_answer_items(q)
        rows = list(reversed(sc.answer_items_layout.children))
        mains = [r for r in rows if not getattr(r, "teilpunkt_zeile", False)]
        for m in mains: cb(m).active = False
        i1 = rows.index(mains[1]); erste = rows[i1 + 1:i1 + 5]
        for r in erste: cb(r).active = True
        R["14.2_vier_teilpunkte"] = sc.ids.single_points_label.text
        R["14.2_antworten_an"] = [cb(mains[1]).active, cb(mains[2]).active]
        cb(erste[0]).active = False
        R["14.2_einer_ab"] = sc.ids.single_points_label.text
    except Exception:
        R["errors"] = [traceback.format_exc()]
    finally:
        MDApp.get_running_app().stop()


Clock.schedule_once(pruefen, 3)
try:
    sys.argv = [os.environ["LOADER"]]; runpy.run_path(os.environ["LOADER"], run_name="__main__")
finally:
    json.dump(R, open(os.environ["OUT"], "w"), ensure_ascii=False, indent=1)
