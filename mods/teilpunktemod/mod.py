"""Teilpunkte-Mod fuer die MST-Lernapp (2.3.x) – Mod fuer den MSTModloader.

Antworten, deren Punkte im Fragenkatalog als Summe angegeben sind
(z. B. "0,5 + 0,5"), bekommen unterhalb der Antwort eingerueckte
Checkboxen fuer jeden einzelnen Teilpunkt samt Beschreibung, wofuer es
ihn gibt. Die Punktevergabe (Lernen, Themen-Lernen, Klausur-Bewertung)
rechnet mit den einzeln angehakten Teilpunkten.

Die Original-App wird nicht veraendert: die Mod huellt beim Start einige
Methoden ueber api.wrap ein (Original wird aufgerufen und danach ergaenzt).
Statistik, Fortschritt und Schwierige-Fragen-Erkennung bekommen dadurch
automatisch die korrekte (Teil-)Punktzahl.

Daten: daten/teilpunkte.json (erzeugt von quelle/build_teilpunkte.py)
Gespeicherte Teilpunkt-Haekchen: <App-Datenordner>/statistics/teilpunkte_auswahl.json
"""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
from pathlib import Path

NAME = "Teilpunkte"
VERSION = "1.2"
BESCHREIBUNG = "Teilpunkte einzeln abhaken (Lernen und Klausur-Bewertung)"
SELECTION_FILE = "teilpunkte_auswahl.json"

log = logging.getLogger("learn_module")  # wird in install() durch api.log ersetzt


def _info(msg):
    log.info(msg)


def _norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _fmt(p):
    # gleiche Darstellung wie die App ("0.5P")
    return f"{float(p):.1f}"


# ----------------------------------------------------------------------------
# Daten
# ----------------------------------------------------------------------------
class _Catalog:
    def __init__(self, path):
        raw = json.load(open(path, encoding="utf-8"))
        self.by_pos = {}
        self.by_text = {}
        for e in raw["eintraege"]:
            parts = [(float(t["punkte"]), t["text"]) for t in e["teile"]]
            self.by_pos[(e["thema"], e["antwort_index"], e["antwort"])] = parts
            self.by_text.setdefault(e["antwort"], []).append(parts)
        _info(f"{len(self.by_pos)} Antworten mit Teilpunkten geladen")

    def lookup(self, thema_nr, idx, answer_text, points):
        """Teilpunkte fuer eine Antwort, nur wenn sie exakt zu den Punkten passen."""
        if not isinstance(points, (list, tuple)) or len(points) < 2:
            return None
        key_text = _norm(answer_text)
        parts = self.by_pos.get((str(thema_nr), idx, key_text))
        if parts is None:
            cands = [p for p in self.by_text.get(key_text, [])
                     if [x for x, _ in p] == [float(x) for x in points]]
            parts = cands[0] if len(cands) == 1 else None
        if parts is None or [x for x, _ in parts] != [float(x) for x in points]:
            return None
        return parts


CATALOG = None


# ----------------------------------------------------------------------------
# Gespeicherte Teilpunkt-Auswahl (Lernmodus)
# ----------------------------------------------------------------------------
def _selection_path(app):
    try:
        d = app.fsh.ret_directory
        d = d() if callable(d) else d
        return Path(d) / "statistics" / SELECTION_FILE
    except Exception:
        return None


def _load_selection(app):
    p = _selection_path(app)
    if p and p.exists():
        try:
            return json.load(open(p, encoding="utf-8")).get("auswahl", {})
        except Exception:
            log.exception("Auswahl-Datei unlesbar")
    return {}


def _save_selection(app, qid, sel_by_idx):
    p = _selection_path(app)
    if not p:
        return
    data = _load_selection(app)
    data[str(qid)] = {str(k): list(v) for k, v in sel_by_idx.items()}
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".tp_", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "auswahl": data}, f, ensure_ascii=False)
    os.replace(tmp, p)


# ----------------------------------------------------------------------------
# UI-Bausteine
# ----------------------------------------------------------------------------
def _smaller_role(role):
    return {"large": "medium", "medium": "small"}.get(role, role)


def _make_sub_row(main_row, main_label, main_checkbox, text, last=False):
    """Eine eingerueckte Teilpunkt-Zeile im Stil der Antwortzeile."""
    from kivy.metrics import dp
    from kivy.uix.anchorlayout import AnchorLayout
    from kivymd.app import MDApp
    from kivymd.uix.boxlayout import MDBoxLayout
    from kivymd.uix.label import MDLabel
    from kivymd.uix.selectioncontrol import MDCheckbox

    main_container = main_checkbox.parent
    cont_w = getattr(main_container, "width", None) or dp(40)
    indent = cont_w  # Teilpunkt-Checkbox steht unter dem Anfang des Antworttexts
    gap = dp(6) if last else 0  # etwas Abstand nach dem letzten Teilpunkt einer Antwort

    row = MDBoxLayout(orientation="horizontal", size_hint_y=None,
                      height=main_row.height, spacing=main_row.spacing,
                      padding=[indent, 0, 0, gap])
    row.teilpunkt_zeile = True  # Markierung fuer andere Mods/Tests
    cont = AnchorLayout(size_hint_x=None, width=cont_w, anchor_x="center", anchor_y="center")
    chk = MDCheckbox(size_hint=main_checkbox.size_hint, size=main_checkbox.size)
    lbl = MDLabel(text=text, size_hint=(1, None), halign="left", valign="middle")
    for attr in ("font_style", "theme_font_size", "font_name"):
        if hasattr(main_label, attr):
            try:
                setattr(lbl, attr, getattr(main_label, attr))
            except Exception:
                pass
    if hasattr(main_label, "role"):
        lbl.role = _smaller_role(main_label.role)
    try:
        app = MDApp.get_running_app()
        lbl.theme_text_color = "Custom"
        lbl.text_color = app.theme_cls.onSurfaceVariantColor
    except Exception:
        pass
    # Schrift etwas kleiner als die Antwort, folgt Aenderungen der Antwortschrift
    lbl.font_size = main_label.font_size * 0.92
    main_label.bind(font_size=lambda _w, v: setattr(lbl, "font_size", v * 0.92))

    cont.add_widget(chk)
    row.add_widget(cont)
    row.add_widget(lbl)

    def sync(*_):
        avail = max(row.width - indent - cont.width - dp(24), dp(1))
        lbl.text_size = (avail, None)
        lbl.texture_update()
        lbl.height = lbl.texture_size[1]
        row.height = max(dp(32), lbl.height + dp(2), chk.height + dp(2)) + gap

    row.bind(width=sync)
    lbl.bind(texture_size=sync)
    return row, chk, lbl, sync


class _Guard:
    """Verhindert Rueckkopplung zwischen Haupt- und Teilpunkt-Checkboxen."""
    def __init__(self):
        self.active = False

    def __enter__(self):
        self.active = True

    def __exit__(self, *a):
        self.active = False


# ----------------------------------------------------------------------------
# Lernmodus (LearnScreen)
# ----------------------------------------------------------------------------
def _learn_add_subrows(screen, question):
    from kivy.clock import Clock
    from kivymd.app import MDApp

    layout = getattr(screen, "answer_items_layout", None)
    items = getattr(screen, "current_answer_items", None) or []
    cbs = getattr(screen, "answer_checkbox_widgets", None) or {}
    if layout is None or not items:
        return
    app = MDApp.get_running_app()

    stored = {}
    entry = None
    try:
        entry = app.progress.get_entry(question)
    except Exception:
        pass
    if entry is not None and getattr(entry, "selected_answer_indices", None):
        stored = _load_selection(app).get(str(question.id), {})

    # Hauptzeilen ueber ihre Reihenfolge zuordnen: answer_checkbox_widgets hat AnswerItem
    # (Dataclass, eq=True) als Schluessel, gleiche Antworten fallen dort zusammen (Issue #13).
    from kivymd.uix.selectioncontrol import MDCheckbox
    rows = list(reversed(layout.children))
    nach_reihenfolge = len(rows) == len(items)

    for idx, item in enumerate(items):
        parts = CATALOG.lookup(question.thema_nr, idx, item.text, item.points)
        if not parts:
            continue
        if nach_reihenfolge:
            main_row = rows[idx]
            cb = next((w for w in main_row.walk(restrict=True) if isinstance(w, MDCheckbox)), None)
        else:
            cb = cbs.get(item)
            main_row = cb.parent.parent if cb is not None and cb.parent is not None else None
        if cb is None or main_row is None or main_row not in layout.children:
            continue
        main_cont = cb.parent
        main_label = next((w for w in main_row.children if w is not main_cont), None)
        if main_label is None:
            continue

        n = len(parts)
        sel = [bool(item.is_selected)] * n
        prev = stored.get(str(idx))
        if (isinstance(prev, list) and len(prev) == n
                and idx < len(entry.selected_answer_indices)
                and all(prev) == bool(entry.selected_answer_indices[idx])):
            sel = [bool(x) for x in prev]
        item._tp_sel = sel

        guard = _Guard()
        sub_cbs = []
        pos = layout.children.index(main_row)
        for j, (p, text) in enumerate(parts):
            row, chk, lbl, sync = _make_sub_row(main_row, main_label, cb, f"{text} ({_fmt(p)}P)", last=(j == n - 1))
            chk.active = sel[j]
            layout.add_widget(row, index=pos)
            sub_cbs.append(chk)
            Clock.schedule_once(sync, 0)

            def on_sub(_c, val, j=j, item=item, cb=cb, guard=guard):
                if guard.active:
                    return
                item._tp_sel[j] = bool(val)
                full = all(item._tp_sel)
                with guard:
                    cb.active = full          # loest das Original-Handling aus
                item.is_selected = full
                screen._update_answer_points_label()
                if hasattr(screen, "_update_field_select_button_state"):
                    _refresh_select_all(screen)
            chk.bind(active=on_sub)

        def on_main(_c, val, item=item, sub_cbs=sub_cbs, guard=guard):
            if guard.active:
                return
            item._tp_sel = [bool(val)] * len(sub_cbs)
            with guard:
                for c in sub_cbs:
                    c.active = bool(val)
            screen._update_answer_points_label()
        cb.bind(active=on_main)

    # Punkteanzeige mit evtl. wiederhergestellten Teilpunkten aktualisieren
    screen._update_answer_points_label()


def _refresh_select_all(screen):
    items = getattr(screen, "current_answer_items", None) or []
    all_sel = bool(items) and all(i.is_selected for i in items)
    try:
        screen.select_all_button_state = all_sel
        screen.select_all_button_text = "Keine" if all_sel else "Alle"
        screen._update_field_select_button_state()
    except Exception:
        pass


def _snapshot_learn(screen):
    q = getattr(screen, "current_question", None)
    items = getattr(screen, "current_answer_items", None) or []
    snap = {i: list(it._tp_sel) for i, it in enumerate(items) if getattr(it, "_tp_sel", None) is not None}
    return q, snap


# ----------------------------------------------------------------------------
# Klausur-Bewertung (KlausurReviewScreen)
# ----------------------------------------------------------------------------
def _review_add_subrows(screen, kf):
    from kivy.clock import Clock

    container = screen.ids.get("loesung_items_container")
    if container is None:
        return
    rows = list(reversed(container.children))
    if len(rows) != len(kf.antworten):
        return
    tp = getattr(kf, "_tp_sel", None)
    if tp is None:
        tp = {}
        kf._tp_sel = tp

    for idx, (row, text) in enumerate(zip(rows, kf.antworten)):
        pts = kf.punkte_detail[idx] if idx < len(kf.punkte_detail) else None
        parts = CATALOG.lookup(kf.thema_nr, idx, text, pts)
        if not parts:
            continue
        from kivymd.uix.selectioncontrol import MDCheckbox
        cb = next((w for w in row.children if isinstance(w, MDCheckbox)), None)
        lbl = next((w for w in row.children if w is not cb), None)
        if cb is None or lbl is None:
            continue
        n = len(parts)
        main_sel = bool(kf.selected[idx]) if idx < len(kf.selected) else False
        sel = tp.get(idx)
        if not (isinstance(sel, list) and len(sel) == n and all(sel) == main_sel):
            sel = [main_sel] * n
        tp[idx] = sel

        # Review-Zeilen haben keinen Checkbox-Container: Pseudo-Container mit Checkbox-Breite
        class _C:
            width = cb.width
        fake = type("_FakeCb", (), {"parent": _C, "size_hint": cb.size_hint, "size": cb.size})

        guard = _Guard()
        sub_cbs = []
        pos = container.children.index(row)
        for j, (p, ptext) in enumerate(parts):
            srow, chk, slbl, sync = _make_sub_row(row, lbl, fake, f"{ptext} ({_fmt(p)}P)", last=(j == n - 1))
            chk.active = sel[j]
            container.add_widget(srow, index=pos)
            sub_cbs.append(chk)
            Clock.schedule_once(sync, 0)

            def on_sub(_c, val, j=j, idx=idx, cb=cb, guard=guard):
                if guard.active:
                    return
                kf._tp_sel[idx][j] = bool(val)
                full = all(kf._tp_sel[idx])
                with guard:
                    cb.active = full
                screen._on_item_toggle(idx, full)
            chk.bind(active=on_sub)

        def on_main(_c, val, idx=idx, sub_cbs=sub_cbs, guard=guard):
            if guard.active:
                return
            kf._tp_sel[idx] = [bool(val)] * len(sub_cbs)
            with guard:
                for c in sub_cbs:
                    c.active = bool(val)
            screen._on_item_toggle(idx, bool(val))
        cb.bind(active=on_main)

    container.height = container.minimum_height
    container.bind(minimum_height=container.setter("height"))


def _review_points(kf, orig_value):
    tp = getattr(kf, "_tp_sel", None)
    if not tp:
        return orig_value
    total = 0.0
    for idx in range(len(kf.antworten)):
        if idx >= len(kf.punkte_detail):
            continue
        p = kf.punkte_detail[idx]
        s = tp.get(idx)
        if isinstance(p, list) and isinstance(s, list) and len(s) == len(p):
            total += sum(float(x) for x, on in zip(p, s) if on)
        elif idx < len(kf.selected) and kf.selected[idx]:
            total += sum(p) if isinstance(p, list) else float(p)
    return min(total, kf.punkte_max)


# ----------------------------------------------------------------------------
# Installation
# ----------------------------------------------------------------------------
def install(api):
    global CATALOG, log
    log = api.log
    CATALOG = _Catalog(api.ordner / "daten" / "teilpunkte.json")

    answer_item = api.modul("answer_item")
    klausur = api.modul("klausur")
    klausurscreen = api.modul("klausurscreen")
    learnscreen = api.modul("learnscreen")

    # --- Punkteberechnung -------------------------------------------------
    def get_awarded_points(original, self):
        sel = getattr(self, "_tp_sel", None)
        if sel is not None and isinstance(self.points, list) and len(sel) == len(self.points):
            return float(sum(p for p, s in zip(self.points, sel) if s))
        return original(self)
    api.wrap(answer_item.AnswerItem, "get_awarded_points", get_awarded_points)

    def reset_selection(original, items):
        original(items)
        for it in items:
            if getattr(it, "_tp_sel", None) is not None:
                it._tp_sel = [False] * len(it._tp_sel)
    api.wrap(answer_item, "reset_selection", reset_selection)
    api.wrap(learnscreen, "reset_selection", reset_selection)  # dort per "from ... import" eingebunden

    # --- Lernbildschirm ---------------------------------------------------
    LS = learnscreen.LearnScreen

    def display_answer_items(original, self, question):
        res = original(self, question)
        _learn_add_subrows(self, question)
        return res
    api.wrap(LS, "_display_answer_items", display_answer_items)

    def record(original, self, *a, **kw):
        q, snap = _snapshot_learn(self)
        res = original(self, *a, **kw)
        if q is not None and snap:
            _save_selection(api.app(), q.id, snap)
        return res
    api.wrap(LS, "record_module_answer_and_next", record)
    api.wrap(LS, "record_topic_answer_and_next", record)

    # --- Klausur-Bewertung ------------------------------------------------
    KR = klausurscreen.KlausurReviewScreen

    def show_loesung_items(original, self, kf):
        res = original(self, kf)
        _review_add_subrows(self, kf)
        return res
    api.wrap(KR, "_show_loesung_items", show_loesung_items)

    def berechne_checkbox_punkte(original, self, kf):
        return _review_points(kf, original(self, kf))
    api.wrap(KR, "_berechne_checkbox_punkte", berechne_checkbox_punkte)

    # Teilpunkt-Auswahl in gespeicherten Klausurversuchen mitschreiben
    KV = klausur.KlausurVersuch

    def to_dict(original, self):
        d = original(self)
        for kf, fd in zip(self.fragen, d.get("fragen", [])):
            tp = getattr(kf, "_tp_sel", None)
            if tp:
                fd["teilpunkte_auswahl"] = {str(k): list(v) for k, v in tp.items()}
        return d
    api.wrap(KV, "to_dict", to_dict)

    def from_dict(original, cls, data):
        v = original(cls, data)
        for kf, fd in zip(v.fragen, data.get("fragen", [])):
            tp = fd.get("teilpunkte_auswahl")
            if tp:
                kf._tp_sel = {int(k): [bool(x) for x in val] for k, val in tp.items()}
        return v
    api.wrap(KV, "from_dict", from_dict)

    _info(f"Version {VERSION} aktiv")
