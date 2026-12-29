"""Prueft ModAPI.wrap (Fehlerverhalten, classmethod/staticmethod, Verschachtelung) und ModAPI.taste. Aufruf: python3 tests/test_api.py MSTModloader.py"""
import importlib.util, logging, sys
logging.basicConfig(level=logging.ERROR, format="LOG %(message)s")
spec = importlib.util.spec_from_file_location("ml", sys.argv[1]); ml = importlib.util.module_from_spec(spec); spec.loader.exec_module(ml)
api = ml.ModAPI("t", ".", ".")
class AppFehler(Exception): pass
class K:
    def ok(self, x): return x * 2
    def kaputt(self, x): raise AppFehler("app")
    @classmethod
    def cm(cls, x): return (cls.__name__, x)
    @staticmethod
    def sm(x): return x + 1
calls = []
def h_vorher_fehler(o, s, x): raise ValueError("huelle vorher")
def h_nachher_fehler(o, s, x): o(s, x); raise ValueError("huelle nachher")
def h_durch(o, *a): calls.append(1); return o(*a)
def h_faengt(o, s, x):
    try: return o(s, x)
    except AppFehler: return "behandelt"
def h_anderer(o, s, x):
    try: return o(s, x)
    except AppFehler: raise KeyError("anders")
R = {}
K.ok2 = K.ok; K.ok3 = K.ok
api.wrap(K, "ok", h_vorher_fehler); R["huelle_vor_original"] = K().ok(2) == 4
api.wrap(K, "ok2", h_nachher_fehler); R["huelle_nach_original"] = K().ok2(3) == 6
K.k1 = K.kaputt; K.k2 = K.kaputt; K.k3 = K.kaputt
api.wrap(K, "kaputt", h_durch)
try: K().kaputt(1); R["app_fehler_weiter"] = False
except AppFehler: R["app_fehler_weiter"] = True
api.wrap(K, "k2", h_faengt); R["huelle_behandelt"] = K().k2(1) == "behandelt"
api.wrap(K, "k3", h_anderer)
try: K().k3(1); R["anderer_fehler"] = False
except AppFehler: R["anderer_fehler"] = True
except KeyError: R["anderer_fehler"] = False
api.wrap(K, "cm", h_durch); R["classmethod"] = K.cm(5) == ("K", 5) and isinstance(K.__dict__["cm"], classmethod)
api.wrap(K, "sm", h_durch); R["staticmethod"] = K.sm(1) == 2 and K().sm(1) == 2
api.wrap(K, "ok3", h_durch); api.wrap(K, "ok3", h_durch); calls.clear(); R["verschachtelt"] = K().ok3(1) == 2 and len(calls) == 2
# api.taste: Namen, Modifikatoren, Wiederholung, Reihenfolge, Verbrauch, Fehler
t = ml._Tastatur(); ml.ModAPI._tastatur = t; log = []
api.taste(lambda *a: log.append(("erste", *a)))
def zweite(taste, mods, gehalten):
    log.append(("zweite", taste, mods, gehalten))
    if taste == "f1": raise ValueError("tastenfehler")
    return taste == "enter"
api.taste(zweite)
R["taste_verbraucht"] = t.key_down(None, 13, 0, None, ["shift", "numlock"]) is True and log == [("zweite", "enter", {"shift"}, False)]
log.clear(); t.key_down(None, 13, 0, None, []); t.key_up(None, 13); t.key_down(None, 13, 0, None, [])
R["taste_gehalten"] = [x[3] for x in log] == [True, False]
log.clear(); R["taste_weiter"] = t.key_down(None, 97, 0, "A", []) is False and [x[:2] for x in log] == [("zweite", "a"), ("erste", "a")]
log.clear(); R["taste_fehler"] = t.key_down(None, 282, 0, chr(282), []) is False and [x[:2] for x in log] == [("zweite", "f1"), ("erste", "f1")]
# api.eingabe, mauszeiger, beim_beenden: nur bei Bedarf gebunden, verbrauchen nichts, Fehler stoeren andere nicht
class Quelle:
    def __init__(self): self.b = {}
    def bind(self, **k): self.b.update(k)
e = ml._Ereignisse(); ml.ModAPI._ereignisse = e; w, a = Quelle(), Quelle()
e.verbinden(a, w); R["ohne_mods_unberuehrt"] = not w.b and not a.b
log.clear(); api.eingabe(lambda art: 1 / 0); api.eingabe(lambda art: log.append(art) or True)
api.mauszeiger(lambda x, y: log.append((x, y))); api.beim_beenden(lambda app: log.append(app))
e.verbinden(a, w)
R["ereignisse_verbrauchen_nichts"] = [w.b["on_key_down"](w, 13), w.b["on_touch_down"](w, None), w.b["mouse_pos"](w, (3, 4)), a.b["on_stop"](a)] == [False] * 4
R["ereignisse"] = log == ["taste", "maus", (3, 4), a]
print(R); print("ALLE OK" if all(R.values()) else "FEHLGESCHLAGEN")
