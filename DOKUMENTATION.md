# MSTModloader – Dokumentation

Loader-Version 1.0.0 · getestet mit MST-Lernapp 2.3.2: Linux (Python 3.11 aus dem APK, Kivy 2.3.2, KivyMD 2.0.1.dev0); Windows (Python 3.12.10 aus der exe) mit einer Beta (Loader 2.1), siehe [3.4](#34-teststand-windows); macOS nur nachgebildet, siehe [3.5](#35-macos) · Stand 30.12.2026, Projektstand in [Abschnitt 11](#11-projektstand-und-nächste-schritte)

Diese Datei ist für **Menschen und KI-Agenten** geschrieben. Wer eine Mod schreiben will, beginnt mit
[Abschnitt 1](#1-eine-mod-schreiben).

**Agenten:** zuerst [Abschnitt 12](#12-für-agenten-regeln-und-vorgehen) (Regeln und Vorgehen) vollständig
lesen, bevor irgendetwas geändert oder gestartet wird – auch wenn die Aufgabe „nur“ eine neue Mod ist.
Abschnitt 1 erklärt, wie eine Mod aufgebaut ist; die Regeln und der Ablauf (12.2) stehen **am Ende**
der Datei, das Testen in Abschnitt 9. Projektstand: [Abschnitt 11](#11-projektstand-und-nächste-schritte).

## Inhalt

- [0. Kurzüberblick](#0-kurzüberblick)
- [1. Eine Mod schreiben](#1-eine-mod-schreiben)
   - [1.1 Grundgerüst](#11-grundgerüst)
   - [1.2 Mehrere Dateien, eigene Daten](#12-mehrere-dateien-eigene-daten)
   - [1.3 Schnittstelle api (Klasse ModAPI)](#13-schnittstelle-api-klasse-modapi)
   - [1.4 api.wrap im Detail](#14-apiwrap-im-detail)
   - [1.5 Muster](#15-muster)
   - [1.6 Tasten mit api.taste](#16-tasten-mit-apitaste)
   - [1.7 Nur über die Schnittstelle](#17-nur-über-die-schnittstelle)
- [2. Bestehende Mods](#2-bestehende-mods)
   - [2.1 teilpunktemod](#21-teilpunktemod)
   - [2.2 keyboardonly](#22-keyboardonly)
   - [2.3 betterstatistics](#23-betterstatistics)
- [3. Installation und Verteilung](#3-installation-und-verteilung)
   - [3.1 Was verteilt wird](#31-was-verteilt-wird)
   - [3.2 Was die Installer tun](#32-was-die-installer-tun)
   - [3.3 Pakete bauen](#33-pakete-bauen)
   - [3.4 Teststand Windows](#34-teststand-windows)
   - [3.5 macOS](#35-macos)
- [4. Bedienung](#4-bedienung)
- [5. Dateien und Pfade](#5-dateien-und-pfade)
- [6. Ablauf beim Start (main() in MSTModloader.py)](#6-ablauf-beim-start-main-in-mstmodloaderpy)
- [7. Konfiguration](#7-konfiguration)
   - [7.1 loader_config.json](#71-loader_configjson)
   - [7.2 mod_config.json](#72-mod_configjson)
- [8. Die App verstehen](#8-die-app-verstehen)
   - [8.1 Module (App 2.3.2)](#81-module-app-232)
   - [8.2 Wichtige Stellen (verifiziert für 2.3.2)](#82-wichtige-stellen-verifiziert-für-232)
- [9. Testen](#9-testen)
   - [9.1 Testumgebung (Pflicht)](#91-testumgebung-pflicht)
   - [9.2 Automatisierte Tests](#92-automatisierte-tests)
   - [9.3 Checkliste](#93-checkliste)
   - [9.4 Echte Daten prüfen](#94-echte-daten-prüfen)
- [10. Fehlersuche](#10-fehlersuche)
- [11. Projektstand und nächste Schritte](#11-projektstand-und-nächste-schritte)
- [12. Für Agenten: Regeln und Vorgehen](#12-für-agenten-regeln-und-vorgehen)
   - [12.1 Harte Regeln](#121-harte-regeln)
   - [12.2 Vorgehen bei einer neuen Mod](#122-vorgehen-bei-einer-neuen-mod)
   - [12.3 Vorgehen bei Änderungen am Loader](#123-vorgehen-bei-änderungen-am-loader)
   - [12.4 Wenn die App aktualisiert wurde](#124-wenn-die-app-aktualisiert-wurde)
   - [12.5 Repository und Issues](#125-repository-und-issues)

---

## 0. Kurzüberblick

Der **MSTModloader** startet die MST-Lernapp (Kivy/KivyMD-App, nur als kompilierter
Python-3.11-Bytecode `.pyc` vorhanden) und lädt vorher **Mods** aus `mods/`.
Mods verändern die App **nicht auf der Festplatte**, sondern ersetzen zur Laufzeit einzelne
Methoden durch Hüllen (Monkeypatching), die das Original aufrufen und ergänzen.

Läuft unter **Linux** und **Windows**, vorgesehen auch für **macOS** (ungetestet, [3.5](#35-macos)), nicht unter Android (eine installierte Android-App lässt sich
nicht von außen erweitern; dafür müsste das APK umgebaut und neu signiert werden, was der Nutzer
ausdrücklich nicht möchte). Installation und Verteilung: [Abschnitt 3](#3-installation-und-verteilung).

Im Hauptmenü der App steht unter der Versionszeile zusätzlich z. B.
`MSTModloader aktiv • 1 Mod geladen` (Plural korrekt: `0 Mods`, `1 Mod`, `2 Mods`).

---

## 1. Eine Mod schreiben

> **Agenten:** Vor dem Schreiben einer Mod [Abschnitt 12](#12-für-agenten-regeln-und-vorgehen) lesen
> (harte Regeln, Ablauf in 12.2, Testen in [Abschnitt 9](#9-testen)).

### 1.1 Grundgerüst

```python
NAME = "Meine Mod"               # optional
VERSION = "1.0"                  # optional, erscheint in mod_config.json
BESCHREIBUNG = "Was sie tut"     # optional, erscheint in mod_config.json


def install(api):
    learnscreen = api.modul("learnscreen")

    def show_question(original, self, *args, **kwargs):
        result = original(self, *args, **kwargs)   # Original zuerst
        api.log.info("Frage angezeigt")            # dann ergänzen
        return result

    api.wrap(learnscreen.LearnScreen, "show_module_question", show_question)
    api.nach_app_start(lambda app: api.log.info("App läuft"))
```

- `NAME`/`VERSION`/`BESCHREIBUNG` müssen **einfache Zeichenketten-Literale** auf oberster Ebene sein:
  der Loader liest sie per `ast`, ohne die Mod auszuführen.
- `install` wird **einmal vor dem App-Start** aufgerufen. Zu diesem Zeitpunkt gibt es noch keine
  App-Instanz und keine Widgets: nur Hüllen anmelden. Alles, was die laufende App braucht, gehört in
  `api.nach_app_start` oder in die Hüllen selbst.
- `install()` ohne Parameter ist auch erlaubt (dann ohne `api`).

### 1.2 Mehrere Dateien, eigene Daten

`mod.py` wird als Paket `lernapp_mods.<ordnername>` geladen; relative Importe funktionieren:

```python
from .hilfen import formatiere          # mods/meinemod/hilfen.py
DATEN = api.ordner / "daten" / "werte.json"
```

Statische Daten der Mod gehören in den Mod-Ordner (`api.ordner`). Laufzeitdaten (z. B. gespeicherte
Auswahlen des Nutzers) gehören in den Datenordner der App (`api.daten_ordner() / "statistics" / ...`),
damit sie beim Testen mit umgeleitetem `HOME` ebenfalls umgeleitet werden.

### 1.3 Schnittstelle `api` (Klasse `ModAPI`)

| Aufruf | Zweck |
|--------|-------|
| `api.name` | Ordnername der Mod |
| `api.ordner` | Ordner der Mod (`pathlib.Path`) |
| `api.app_ordner` | Ordner der gestarteten App |
| `api.loader_version` | z. B. `"1.0.0"` |
| `api.log` | Logger (`logging.LoggerAdapter` auf den App-Logger `learn_module`); Meldungen erscheinen mit `[Mod <name>]` im App- und Kivy-Log |
| `api.modul(name)` | `importlib.import_module(name)` – Modul der App holen |
| `api.wrap(ziel, attr, huelle)` | Methode/Funktion umhüllen (1.4); gibt das bisherige Original zurück |
| `api.nach_app_start(f)` | `f(app)` einmal nach `build()` ausführen; Fehler werden protokolliert |
| `api.taste(f)` | `f(taste, modifikatoren, gehalten)` bei jedem Tastendruck; `True` = verbraucht (1.6) |
| `api.eingabe(f)` | `f("taste")` bzw. `f("maus")` bei jedem Tastendruck, Klick, Tippen oder Scrollen, auch wenn eine Mod die Taste verbraucht |
| `api.mauszeiger(f)` | `f(x, y)` bei jeder Mausbewegung, in Fensterkoordinaten |
| `api.beim_beenden(f)` | `f(app)` beim Beenden, bevor die App selbst speichert |
| `api.fenster()` | Fenster der App (Kivy `Window`), zum Lesen und Zeichnen |
| `api.app()` | laufende `MDApp` oder `None` |
| `api.daten_ordner()` | Datenordner der App (`app.fsh.ret_directory`), vor dem App-Start `None` |
| `api.patches` | Liste der umhüllten Stellen dieser Mod, z. B. `"LearnScreen._display_answer_items"` |

### 1.4 `api.wrap` im Detail

```python
def huelle(original, *args, **kwargs):
    ...                                # vorher
    ergebnis = original(*args, **kwargs)
    ...                                # nachher
    return ergebnis

api.wrap(ziel, "name", huelle)
```

- `ziel`: Klasse oder Modul. `"name"`: Attribut darin.
- Methoden: `args[0]` ist `self`. `classmethod`: `args[0]` ist die Klasse (wird erkannt und
  beibehalten). `staticmethod` und Modulfunktionen ebenfalls unterstützt.
- **Mehrere Mods an derselben Stelle** werden verschachtelt; die alphabetisch spätere Mod liegt außen.
  Ruft eine Hülle `original` nicht auf, werden die inneren Hüllen (anderer Mods) übersprungen.

#### Fehlerverhalten

- Wirft die Hülle eine Exception, wird sie mit Traceback protokolliert. Dann: Wurde `original`
  schon aufgerufen, wird dessen Ergebnis zurückgegeben, sonst wird `original` jetzt aufgerufen.
  Wirft das **Original** einen Fehler, wird er unverändert an die App weitergegeben, genau wie ohne
  Mod (die App reagiert also wie gewohnt darauf). Fängt die Hülle den Fehler des Originals selbst ab
  und behandelt ihn, gilt das Ergebnis der Hülle. Wirft sie danach einen *anderen* Fehler, wird dieser
  protokolliert und der ursprüngliche Fehler des Originals weitergegeben.
- Wirft `install` eine Exception, wird die Mod nicht gezählt – **aber bereits angemeldete Hüllen
  und `nach_app_start`-Funktionen bleiben aktiv.** Darum in `install` erst alles Fehleranfällige,
  dann die `api.wrap`-Aufrufe.
- Halb ausgeführte Hüllen können Zustand hinterlassen. Hüllen so schreiben, dass ein Fehler nach
  `original(...)` keinen inkonsistenten Zustand erzeugt.

#### Falle: `from modul import funktion`

Übernimmt ein App-Modul eine Funktion per `from x import f`, hat es eine eigene Referenz. Dann
**beide** Stellen umhüllen. Bekannter Fall: `learnscreen` importiert `reset_selection` aus `answer_item`.

```python
api.wrap(answer_item, "reset_selection", huelle)
api.wrap(learnscreen, "reset_selection", huelle)
```

Prüfen: `learnscreen.reset_selection is answer_item.reset_selection` (vor dem Umhüllen) → `True`
bedeutet, dass es eine zweite Referenz gibt.

### 1.5 Muster

- **Punkte ändern:** `AnswerItem.get_awarded_points` ist die zentrale Stelle; `calculate_total_points`,
  Fortschritt, Statistik und „schwierige Fragen“ bauen darauf auf. Wer dort ansetzt, bekommt alle
  Auswertungen automatisch richtig.
- **Widgets ergänzen:** Methode umhüllen, die die Widgets baut (z. B. `LearnScreen._display_answer_items`),
  zuerst `original` aufrufen, danach eigene Widgets in den Container einfügen. KivyMD-Widgets und
  `app.theme_cls`-Farben verwenden, damit es zum Stil passt; Breiten an die Containerbreite binden,
  damit nichts aus dem Bild ragt.
- **Gespeicherte Objekte erweitern:** `to_dict`/`from_dict` umhüllen und eigene Schlüssel ergänzen.
  Die App liest Schlüssel mit `.get` und ignoriert unbekannte (genutzt für `KlausurVersuch`).
- **Text im Hauptmenü:** `app.footer_version_text` wird nur einmal in `build()` gesetzt; das Label bricht
  nicht um → neue Zeile mit `\n` anhängen (so macht es der Loader).

### 1.6 Tasten mit `api.taste`

```python
def taste(taste, modifikatoren, gehalten):
    if taste == "f2" and not gehalten:
        api.log.info("F2 gedrückt")
        return True                    # verbraucht: App, Textfelder und andere Mods sehen sie nicht
    return False

api.taste(taste)                       # in install(api) oder nach dem App-Start
```

- `taste`: Namen wie in der App: `enter` (auch Ziffernblock), `escape`, `space`, `backspace`, `tab`, `delete`, `up`,
  `down`, `left`, `right`, `home`, `end`, `pageup`, `pagedown`, `f1`–`f12`, sonst das Zeichen klein geschrieben.
- `modifikatoren`: Menge aus `shift`, `ctrl`, `alt`, `meta` (Feststell- und Num-Taste zählen nicht).
- `gehalten`: `True` bei automatischer Wiederholung einer gehaltenen Taste.
- Der Loader fragt die Mods **vor** Textfeldern und App-Kürzeln, alphabetisch spätere Mods zuerst. Fehler werden
  protokolliert, die Taste gilt dann als nicht verbraucht.
- Geschriebene Zeichen liefert Kivy getrennt (`on_textinput`). Sie landen auch dann im Textfeld, wenn die Taste
  verbraucht ist. Enter, Pfeile, Rücktaste usw. dagegen nicht.
- Die Tastenverteilung wird nur an das Fenster gebunden, wenn beim Aufbau der App eine Funktion angemeldet ist.

### 1.7 Nur über die Schnittstelle

**Alles, was App, Fenster oder Datenordner betrifft, läuft über `api`** (Regel des Nutzers vom 29.12.2026). Eine Mod greift nicht
selbst an der Schnittstelle vorbei:

| Nicht | Sondern |
|-------|---------|
| `import learnscreen` | `api.modul("learnscreen")` |
| `LearnScreen.methode = ...` | `api.wrap(...)` |
| `MDApp.get_running_app()` | `api.app()` |
| `app.fsh.ret_directory` | `api.daten_ordner()` |
| `from kivy.core.window import Window` | `api.fenster()` |
| `Window.bind(on_key_down=...)`, `on_touch_down`, `mouse_pos` | `api.taste`, `api.eingabe`, `api.mauszeiger` |
| `app.bind(on_stop=...)`, `on_start` | `api.beim_beenden`, `api.nach_app_start` |
| `logging.getLogger(...)` | `api.log` |

Fehlt eine Schnittstelle, wird sie im Loader ergänzt (`LOADER_VERSION` erhöhen, 12.3), nicht in der Mod umgangen. Die Mod prüft in
`install` mit `hasattr(api, "...")`, ob der Loader neu genug ist. Erlaubt bleiben eigene Kivy- und KivyMD-Widgets samt deren `bind`,
`Clock` und `metrics`. `tests/test_schnittstelle.py` prüft den Quelltext aller Mods darauf. Direktes Überschreiben von
Methoden (zweite Zeile) erkennt der Test nicht.

`api.eingabe`, `api.mauszeiger` und `api.beim_beenden` beobachten nur: Sie verbrauchen nichts, Rückgabewerte sind egal, Fehler
werden protokolliert. Anmelden in `install(api)` oder `nach_app_start`; ohne Anmeldung bindet der Loader nichts.

---

## 2. Bestehende Mods

### 2.1 teilpunktemod

Bei Antworten, deren Punkte im Fragenkatalog als Summe notiert sind (z. B. „0,5 + 0,5“), zeigt die Mod
unter der Antwort eingerückte Checkboxen je Teilpunkt mit Beschreibung (212 Antworten, 569 Teilpunkte in
den Daten; die App zeigt davon 211 Antworten mit 566 Teilpunkten, weil sie eine Frage in 15.9 gar nicht
lädt, Issue #14).

**Funktioniert nur mit der mitgelieferten xlsx:** Die Mod braucht die xlsx-Kopie aus `daten/`, die die
Teilpunkte beinhaltet. Sie muss in die App importiert werden.

**Installation:** die zip in den Ordner `mods/` des MSTModloaders entpacken, sodass
`mods/teilpunktemod/mod.py` entsteht. Beim nächsten Start wird die Mod automatisch eingetragen und
geladen, danach die xlsx aus `daten/` in der App importieren. Zum Entfernen den Ordner löschen.

- Haken an der Antwort setzt alle Teilpunkte; alle Teilpunkte gesetzt ⇔ Antwort-Haken gesetzt.
- Umhüllt: `AnswerItem.get_awarded_points`, `reset_selection` (in `answer_item` **und** `learnscreen`),
  `LearnScreen._display_answer_items`, `record_module_answer_and_next`, `record_topic_answer_and_next`,
  `KlausurReviewScreen._show_loesung_items`, `_berechne_checkbox_punkte`,
  `KlausurVersuch.to_dict`/`from_dict`.
- Teilpunktzeilen haben das Attribut `row.teilpunkt_zeile = True` (zum Erkennen in Tests/anderen Mods).
- Speichert Auswahlen in `<Datenordner>/statistics/teilpunkte_auswahl.json`, bei Klausuren im Versuch
  unter `teilpunkte_auswahl`.
- Dateien: `daten/teilpunkte.json` (Beschreibungen), `daten/... - mit Teilpunkten.xlsx` (Katalog-Kopie
  mit Spalte „Teilpunkte (Mod)“, wird in die App importiert), `quelle/labels.py` (Beschreibungen zum Bearbeiten),
  `quelle/build_teilpunkte.py` (erzeugt `daten/` neu).
- xlsx nur per XML-Patch schreiben, **nicht mit openpyxl speichern** (verwirft EMF/WMF-Grafiken).
- Begriffe stammen, wo vorhanden, aus den Unterstreichungen im Fragenkatalog-PDF; die übrigen wurden
  aus den Musterlösungen abgeleitet. Ändert sich der Fragenkatalog, müssen `labels.py` und `daten/`
  angepasst werden.

Eine andere Mod, die Punkte oder Antwortzeilen verändert, muss mit dieser Mod zusammen getestet werden.

### 2.2 keyboardonly

App vollständig mit der Tastatur bedienen (Version 1.0.1, braucht Loader 1.0.0). Das aktuelle
Element bekommt einen breiteren Rand.

| Taste | Wirkung |
|-------|---------|
| Pfeil hoch / runter | voriges / nächstes Element (Button, Kästchen, Feld, Bild, Listeneintrag); scrollt mit |
| Enter | markiertes Element auslösen bzw. Textfeld öffnen. Im Notizfeld beim Lernen: Lösung anzeigen. In der Klausur: Antwort speichern und nächste Frage. In anderen Feldern: übernehmen und weiter |
| Umschalt+Enter | Absatz im Antwortfeld, ersetzt markierten Text |
| Pfeil links / rechts | beim Lernen, in der Klausur und in der Bewertung: vorige / nächste Frage; auf anderen Seiten voriges / nächstes Element; im Textfeld: Cursor |
| Esc | Textfeld verlassen, sonst Dialog schließen oder zurück |
| Tab / Umschalt+Tab | nächstes / voriges Element, auch aus einem Textfeld heraus |
| Bildzoom | Pfeile verschieben das Bild, Plus/Minus zoomen, Q/E drehen, 0 zurücksetzen, Tab wechselt zwischen den Buttons |

Entscheidungen des Nutzers (28.12.2026): Enter im Notizfeld zeigt die Lösung bzw. geht in der Klausur weiter; Pfeile
im Textfeld bewegen den Cursor; Pfeil rechts bei sichtbarer Lösung speichert wie bisher die Häkchen.
Seit 29.12.2026: Bei jeder Frage ist zuerst das Antwortfeld ausgewählt. Ablauf beim Lernen: Enter, tippen, Enter
(Lösung), Kästchen mit Enter setzen, Pfeil rechts (nächste Frage, wieder Antwortfeld).

- **Elemente** kommen bei jedem Tastendruck aus dem Widget-Baum (`Navigator.elemente`), es gibt keine Listen je
  Seite. Bedienbar ist ein sichtbares, aktives Widget, das Kästchen, Schalter oder Textfeld ist oder eine Aktion auf
  `on_release`/`on_press` hat. Neue Widgets anderer Mods werden so automatisch erreicht. Scrollbarer Text ohne
  Bedienelemente ist selbst ein Halt.
- **Vorauswahl** (`vorauswahl`): beim Lernen und in der Klausur das Antwortfeld (auch nach dem Blättern über einen Knopf),
  nach der Lösung das erste Kästchen. Sie scrollt nicht, damit die Frage von oben lesbar bleibt; erst Enter scrollt zum Feld. In Dialogen nie eine Aktion wie „Löschen“, wenn es „Abbrechen“ o. Ä. gibt.
- **Rand** (`rand`): liegt auf dem vorhandenen Rand des Widgets, mit dessen Radius und Farbe (`line_color`, bei Kästchen
  und Symbolen deren Farbe). Elemente ohne eigenen Rand bekommen ihn in der Primärfarbe, Gefülltes (Buttons,
  gesetzte Haken, eingeschaltete Schalter) mit etwas Abstand. So passt er auch zu hellem Design und anderen Farben (Wunsch des Nutzers).
- **Dialoge** schirmen ab: Kürzel der App wirken nicht auf die Seite dahinter (App-Fehler #17).
- Gehaltenes Enter oder links/rechts löst nur einmal aus.
- Umschalt+Enter ruft vor dem Absatz `delete_selection()` auf: Kivy beginnt schon beim Drücken von Umschalt eine leere
  Auswahl, sonst springt der Cursor beim nächsten Großbuchstaben in die Zeile darüber (#24).
- Umhüllt: `MSTLernapp.show_dialog` (ergänzt die Übersicht von Strg+H). Tasten über `api.taste`, Mausklicks über `api.eingabe`.
- `app.keyboardonly` ist der `Navigator` (für Tests und andere Mods).
- Datei-Auswahldialoge gehören zum System und haben ihre eigene Tastaturbedienung.

### 2.3 betterstatistics

Karte oben auf der Statistikseite (Version 1.0.0, braucht Loader 1.0.0). Ein Knopf wechselt zwischen Lernfortschritt (mit Trend bis zur
Klausur) und Lernzeit pro Tag; darunter steht die Effizienz dieser Woche. Maus oder Tippen zeigt den Wert eines Tages.

Festlegungen des Nutzers (29.12.2026):

- **Fortschritt** = Summe über alle Fragen von (letztes Ergebnis ÷ Maximum) ÷ Anzahl aller Fragen (329). Nie beantwortete
  Fragen zählen 0. Der Wert kann sinken.
- **Trend** = Durchschnitt der letzten 14 Kalendertage, freie Tage eingerechnet, bei kürzerer Historie ab dem ersten
  Lerntag; linear bis zur Klausur (26.02.2027), höchstens 100 %. Heute zählt erst mit, wenn heute schon geantwortet wurde.
- **Lernzeit** = Zeit zwischen Tasten und Klicks in der App (alle Seiten), je Pause höchstens 5 Minuten.
- **Tag**: bis 4 Uhr zählt Lernen zum Vortag. **Woche**: ab Montag.
- **Effizienz** = Zuwachs seit Montag ÷ Lernzeit seit Montag (Prozentpunkte pro Stunde).

Technik:

- `einstellungen.json` (Mod-Ordner): `klausur`, `trend_tage`, `pause_minuten`, `tagesbeginn_uhr`. Ungültige Werte werden
  protokolliert und durch Standardwerte ersetzt. Ein Update der Mod überschreibt die Datei.
- `verlauf.py` rechnet und speichert (ohne Kivy), `karte.py` zeichnet mit den Farben aus `theme_cls`, `mod.py` verbindet beides mit der App.
- Tageswerte: `<Datenordner>/statistics/betterstatistics.json`. Geschrieben wird nach jeder Antwort, bei Aktivität höchstens
  einmal pro Minute und beim Beenden. Eine unlesbare Datei wird umbenannt, nicht überschrieben.
- **Nachtragen:** Die App speichert je Frage alle Ergebnisse, aber nur den letzten Zeitpunkt. Beim Start ergänzt die Mod fehlende
  Tage aus dem App-Log („Antwort übernommen“, nur mit Thema). Der letzte Versuch wird über die Uhrzeit zugeordnet, frühere
  reihum in Katalogreihenfolge. Frühere Tageswerte und Zeiten sind deshalb Schätzungen (`"geschaetzt": true`, blasse Balken).
  Zeiten aus dem Log gibt es nur für Tage mit Antworten.
- Umhüllt: `Progress.record_attempt`, `ProgressScreen.build_statistics`, `MSTLernapp._reset_all_progress_data`
  („Fortschritt zurücksetzen“ leert auch diesen Verlauf). Aktivität kommt über `api.eingabe`, der Wert unter der Maus über
  `api.mauszeiger`, gespeichert wird zuletzt in `api.beim_beenden`.
- Klausurversuche zählen zur Lernzeit, nicht zum Fortschritt: Die App trägt sie dort nicht ein.
- `app.betterstatistics` ist das `Statistik`-Objekt (für Tests und andere Mods).

---

## 3. Installation und Verteilung

### 3.1 Was verteilt wird

| Paket | Inhalt |
|-------|--------|
| `MSTModloader-<version>-Windows.zip` | `MSTModloader.py`, `README.md`, `DOKUMENTATION.md`, `Windows_installieren.bat`, `installer/install_windows.ps1`, `installer/mst_exe_entpacken.py`, `mods/_vorlage`. **Nicht** enthalten: `AGENTS.md`, Konfigurationsdateien, Mods |
| `MSTModloader-<version>-Linux.zip` | wie Windows, aber mit `Linux_installieren.sh` statt der Windows-Skripte |
| `MSTModloader-<version>-Mac.zip` | wie Linux, aber mit `Mac_installieren.sh` und `installer/mac_app_anlegen.py` |
| `MST-Lernapp-Mac-<version>.zip` | Installer für die App unter macOS (`app-installer-mac/`), mit `requirements.txt` aus `app-installer-linux/` und `mac_app_anlegen.py` ([3.5](#35-macos)) |
| `MST-Lernapp-Linux-<version>.zip` | Installer für die **App selbst** unter Linux (`app-installer-linux/`): `MST-Lernapp_installieren.sh`, `requirements.txt`, `LIESMICH.md`. Enthält die App nicht, sondern richtet sie aus der eigenen Android-Version ein |
| `teilpunktemod-<version>.zip` | Ordner `teilpunktemod/` zum Entpacken nach `mods/` |
| `keyboardonly-<version>.zip` | Ordner `keyboardonly/` zum Entpacken nach `mods/` (braucht Loader 1.0.0) |
| `betterstatistics-<version>.zip` | Ordner `betterstatistics/` zum Entpacken nach `mods/` (braucht Loader 1.0.0) |

### 3.2 Was die Installer tun

Beide Installer suchen eine vorhandene App, brechen ohne Fund ab, nehmen bei mehreren eine (Windows: die
höchste Versionsnummer im Dateinamen der exe, Linux/Mac: den ersten eingerichteten App-Ordner) und tragen sie mit `MSTModloader.py --einrichten` in `loader_config.json` ein. Ist der
MSTModloader schon installiert, wird er **aktualisiert**: Programmdateien werden ersetzt, installierte
Mods und `mod_config.json` bleiben, in `loader_config.json` werden nur `app_ordner`, `python` und
`app_exe` neu gesetzt (`loader_aktiv` bleibt). Unter Windows wird Python nicht erneut geladen.

**Windows** (`Windows_installieren.bat` → `installer/install_windows.ps1`, Ziel `%LOCALAPPDATA%\MSTModloader`):
1. Suche nach `MSTLernapp*.exe` (Tiefe 3) in: Paketordner und dessen Elternordner, Desktop, Downloads,
   Dokumente, OneDrive, `%LOCALAPPDATA%\Programs`, Programme, Programme (x86), Benutzerordner.
   Die höchste Versionsnummer im Dateinamen gewinnt, bei gleicher der erste Ort in dieser Reihenfolge.
2. Dateien kopieren.
3. Python 3.12.10 embeddable von python.org laden (SHA-256 fest im Skript) nach `python\`, falls nicht vorhanden.
4. `python\python.exe MSTModloader.py --einrichten --app app --python python\pythonw.exe --app-exe <exe>`:
   entpackt die exe nach `app\`.
5. Verknüpfungen: Desktop + Startmenüordner „MST Lernapp Mods“ (mit Mods, ohne Mods, Loader ein-aus,
   Mod-Ordner öffnen); Symbol aus der exe.

Warum Entpacken? Die Windows-App ist eine PyInstaller-onefile-exe (Python 3.12.10, Kivy, KivyMD, SDL2
usw. eingebaut). In eine laufende exe kann man keinen Code einschleusen. `mst_exe_entpacken.py` liest
das CArchive der exe: Binärdateien und Daten werden kopiert, Module aus dem PYZ-Archiv als `.pyc`
geschrieben (ohne Standardbibliothek, die liefert das Python von python.org in identischer Version),
das Hauptskript wird `main.pyc`, die Laufzeit-Hooks landen in `_rthooks/`. Die exe wird nur gelesen.

**Linux** (`Linux_installieren.sh`, Ziel `~/.local/share/MSTModloader`):
1. Kandidaten: `~/.local/share/mst-lernapp/app`, `/opt/mst-lernapp/app`, dann Ordner mit `main.pyc`
   (Tiefe 4) in `~/.local/share`, `~/Applications`, `~/Apps`, `~/.local/opt`, `/opt`, `~`.
   Gültig nur mit `app.kv` und `learnscreen.pyc` **und** einem Python, dessen Bytecode-Magic zu
   `main.pyc` passt und das `kivy` + `kivymd` importieren kann (`../venv`, `venv`, `../.venv`,
   `python3.11`–`python3.13`, `python3`).
2. Dateien kopieren, `--einrichten`, Starter `~/.local/bin/mst-lernapp-mods`, Menüeintrag
   `mst-lernapp-mods.desktop` (Aktionen wie beim Original). Ein bestehender Starter `mst-lernapp`
   wird nicht angefasst.

Eine offizielle Linux-Version der App gibt es nicht. Dafür gibt es den App-Installer:

**App-Installer Linux** (`app-installer-linux/MST-Lernapp_installieren.sh`, Version in `INSTALLER_VERSION`,
Ziel `~/.local/share/mst-lernapp`, also genau dort, wo der Loader-Installer zuerst sucht):
1. Sucht `MST-Lernapp*Android*.zip` oder `mst*lernapp*.apk` (Tiefe 4) im Paketordner und dessen
   Elternordner, `~/Downloads`, `~/Desktop`, `~/Schreibtisch`, `~/Documents`, `~/Dokumente`, `~`; oder den
   als Argument übergebenen Pfad. Ohne Fund: Abbruch, noch vor jedem Download.
2. `uv`: vorhandenes aus dem PATH, sonst eines aus einer früheren Installation (`uv/`), sonst uv 0.14.0
   von GitHub (x86_64/aarch64, SHA-256 fest im Skript).
3. Python 3.11 (`UV_PYTHON_INSTALL_DIR=…/python`) und venv `…/venv`; Pakete exakt nach
   `requirements.txt` (KivyMD als Commit-Archiv, kein git nötig). Systemweites Python wird nicht gebraucht.
4. Mit dem venv-Python: die gültige Datei mit der höchsten Versionsnummer im Dateinamen nehmen (APK direkt oder erste `.apk` in der zip),
   `assets/private.tar` prüfen (`main.pyc`, `app.kv`, Magic von Python 3.11) und nach `app/` entpacken
   (über `app.neu`, dann Austausch).
5. Starter `~/.local/bin/mst-lernapp` und `mst-lernapp.desktop` (Symbol `app/icon.png`). Startet ein
   vorhandener `mst-lernapp` schon über den MSTModloader, bleibt er unverändert.

Ein erneuter Aufruf aktualisiert (z. B. neuere APK), Lerndaten werden nicht angefasst.

Beide Linux-Installer prüfen zuerst, ob die benötigten Programme vorhanden sind (`find`, `awk`, `sort`,
`tar`, `sha256sum`, `curl` oder `wget` bzw. `od`, `head`, `tr`), und nennen fehlende ausdrücklich.

**Getestete Distributionen** (x86_64; App-Installer → Loader-Installer → teilpunktemod → App-Test
„Lernen“ unter Xvfb, jeweils bestanden):

| Distribution | glibc | Testart |
|--------------|-------|---------|
| Fedora (Entwicklerrechner) | – | echte Oberfläche, leeres Test-HOME ohne uv |
| Ubuntu 24.04 LTS | 2.39 | podman-Container + Xvfb |
| Debian 12 | 2.36 | podman-Container + Xvfb |
| Arch Linux | 2.44 | podman-Container + Xvfb |
| openSUSE Tumbleweed | 2.44 | podman-Container + Xvfb |

Voraussetzung ist glibc ≥ 2.17 (Kivy-Wheel `manylinux2014`) sowie OpenGL (Mesa), auf Desktops
vorhanden. Harmlose Warnungen im Log: `libmtdev` (Touch-Geräte), `xclip`/`xsel` (Zwischenablage).
**Nicht unterstützt/getestet:** Distributionen mit musl statt glibc (Alpine), NixOS, aarch64.

Test-Skript für die Container (zum Wiederholen): jeweils Desktop-Grundpakete (curl, Mesa, Xvfb)
installieren, `MST-Lernapp_installieren.sh` mit einer Android-zip in `~/Downloads`, dann
`Linux_installieren.sh`, teilpunktemod entpacken und `tests/test_app.py` (Abschnitt 9.2) unter `xvfb-run` starten.

### 3.3 Pakete bauen

```bash
cd MSTModloader && python3 installer/pakete_bauen.py            # alles
python3 installer/pakete_bauen.py loader                         # nur die drei Loader-Pakete
python3 installer/pakete_bauen.py app-linux                      # nur den App-Installer Linux
python3 installer/pakete_bauen.py app-mac                        # nur den App-Installer Mac
python3 installer/pakete_bauen.py teilpunktemod andere_mod       # bestimmte Mods (kombinierbar)
```

Ausgabe nach `dist/` (wird mit eingecheckt), Dateinamen mit `LOADER_VERSION`, `INSTALLER_VERSION`
bzw. `VERSION` der Mod. `.bat`/`.ps1` erhalten Windows-Zeilenenden, `.sh` das Ausführrecht. Neue
Dateien, die mit dem Loader verteilt werden sollen, in `GEMEINSAM` bzw. `PLATTFORMEN` eintragen.

Nach dem Bauen:
- Ändert sich ein Dateiname (neue Version): Download-Links oben in `README.md` anpassen und das alte
  Paket aus `dist/` mit `git rm` entfernen.
- Ändern sich Installationspfade, Installer-Namen oder Befehle: auch den Agenten-Prompt in
  Abschnitt 0 der `README.md` anpassen.
- Die README steckt in den Loader-Paketen: nach README-Änderungen die Loader-Pakete **zuletzt** bauen.
- Inhalt prüfen (`unzip -p <zip> <pfad> | cmp - <datei>`) und unter Linux einmal aus den zips in ein
  Test-HOME installieren, dann `LOADER=<testhome>/.local/share/MSTModloader/MSTModloader.py bash tests/alle_tests.sh`.

**Release veröffentlichen** (nur auf Anweisung des Nutzers): Die Download-Links der README zeigen auf das GitHub-Release
(`releases/download/v<version>/…`), nicht auf `dist/`. Nach dem Push also
`gh release create v<version> dist/*.zip --title "..." --notes-file text.md` ausführen und die Links ohne Anmeldung prüfen.

### 3.4 Teststand Windows

Auf dem Entwicklerrechner (Linux, ohne Wine) geprüft: Entpacken der echten exe, automatisches
Neu-Entpacken, nachgebildete PyInstaller-Umgebung (`frozen`, `_MEIPASS`, Kivy-Pfade, Hooks), Import
von App-Modulen aus dem entpackten Ordner unter Python 3.12, dass alle weggelassenen
Standardbibliotheks-Module im embeddable Python enthalten sind, die Prüfsumme des Python-Downloads.

Auf echtem Windows hat der Nutzer getestet (Rückmeldung vom 28.12.2026): Es funktioniert alles wie
gewollt (Issue #4, geschlossen). Treten doch Fehler auf: `python\python.exe MSTModloader.py` in einer
Eingabeaufforderung starten, damit sie sichtbar sind.

Dieser Test betraf die Beta mit Loader 2.1. Version 1.0.0, die neue Suche und Schlussmeldung des Installers, keyboardonly und betterstatistics sind unter Windows noch nicht getestet (Issue #18).

### 3.5 macOS

**Auf keinem echten Mac getestet (#21)**, nur unter Linux nachgebildet (`tests/test_mac.py`, 9.2). Aufbau wie unter Linux,
gleiche Ordner (`~/.local/share/mst-lernapp`, `~/.local/share/MSTModloader`), gleiches `requirements.txt`: Alle
Pakete gibt es fertig für Apple Silicon und Intel (Pillow für Apple Silicon ab macOS 11). Unterschiede:

- **Installer** laufen mit dem Bash 3.2 von macOS: kein `mapfile`, keine assoziativen Arrays, `shasum` statt `sha256sum`.
  Sie durchsuchen nicht den ganzen Benutzerordner, sonst fragt macOS nach Zugriff auf Fotos, Kontakte usw.
- **Programme:** `installer/mac_app_anlegen.py` legt `~/Applications/MST Lernapp.app` bzw. `MST Lernapp (Mods).app` an. Sie rufen
  den Starter in `~/.local/bin` auf und schreiben die Ausgabe nach `~/Library/Logs/MST-Lernapp.log` bzw. `MSTModloader.log`.
  Sie entstehen auf dem Mac selbst, sind also nicht als „aus dem Internet geladen“ markiert.
- **Datei-Dialog:** Für die App ist der Mac ein Desktop mit Datei-Dialog (nur unter Linux nimmt sie den Import über Dateipfad).
  Der Mac-Dialog von plyer 2.1.0 taugt nicht: Er braucht `pyobjus`, und das liefert Pfade als `bytes`, womit `Path(...)` in der App
  abbricht. Der App-Installer ersetzt ihn im eigenen venv durch `mac_dateidialog.py` (über `osascript`). Die App bleibt unverändert.
- **Loader** (`MAC` in `MSTModloader.py`): Meldungen über `osascript`, `--ordner` über `open`.

iOS wird nicht unterstützt: kein Installer möglich, Mac mit Xcode und Apple-Konto nötig, der Datei-Dialog von plyer kann dort nur Fotos öffnen.

---

## 4. Bedienung

- Menüeintrag „MST Lernapp“, Rechtsklick: *Ohne Mods starten*, *MSTModloader ein/aus*, *Mod-Ordner öffnen*
- Terminal (`mst-lernapp` = `MSTModloader.py` mit venv-Python):

| Befehl | Wirkung |
|--------|---------|
| `mst-lernapp` | App mit Mods starten |
| `mst-lernapp --ohne-mods` | einmalig ohne Mods (Statuszeile: `0 Mods geladen`) |
| `mst-lernapp --mods` | Status von Loader und Mods |
| `mst-lernapp --mod NAME an\|aus\|umschalten` | `laden` einer Mod setzen |
| `mst-lernapp --loader an\|aus\|umschalten` | `loader_aktiv` setzen |
| `mst-lernapp --ordner` | Loader-Ordner im Dateimanager öffnen |
| `MSTModloader.py --einrichten --app ORDNER --python PY [--app-exe EXE]` | Konfiguration setzen, unter Windows mit Entpacken (benutzen die Installer) |

Auf dem Rechner des Entwicklers heißt der Starter `mst-lernapp` (Loader im Uni-Ordner). Über die
Installer eingerichtete Systeme haben `mst-lernapp-mods` (Linux) bzw. Verknüpfungen (Windows).

---

## 5. Dateien und Pfade

```
Lernapp/MSTModloader/
├── MSTModloader.py       Loader + Schnittstelle ModAPI (einzige Code-Datei des Loaders)
├── loader_config.json    welche App, welches Python, Loader an/aus   (von Hand bearbeiten)
├── mod_config.json       welche Mods geladen werden                  (automatisch gepflegt)
├── DOKUMENTATION.md      diese Datei
├── AGENTS.md             Verweis auf diese Datei (für Agenten; nur lokal, nicht im Repository, nicht verteilt)
├── .github/ISSUE_TEMPLATE/  Vorlage für Issues (12.5)
├── .gitignore            schließt persönliche Configs, app/, python/ aus
├── README.md             für Menschen: Download-Links, Installation, Bedienung
├── Windows_installieren.bat   Installer Windows (ruft installer/install_windows.ps1)
├── Linux_installieren.sh      Installer Linux
├── Mac_installieren.sh        Installer macOS
├── installer/
│   ├── install_windows.ps1    eigentlicher Windows-Installer (PowerShell 5.1, nur ASCII-Text)
│   ├── mac_app_anlegen.py     legt unter macOS die .app zum Starten an
│   ├── mst_exe_entpacken.py   entpackt die PyInstaller-exe der Windows-App
│   └── pakete_bauen.py        baut die zip-Pakete nach dist/
├── app-installer-linux/       Installer für die App selbst unter Linux (aus der eigenen APK)
├── app-installer-mac/         Installer für die App selbst unter macOS (3.5)
├── tests/                 alle_tests.sh + Testskripte (9.2), werden nicht verteilt
├── dist/                  fertige Pakete (Windows, Linux, Mac, Mods), mit eingecheckt
└── mods/
    ├── _vorlage/mod.py   Beispiel-Mod, wird wegen "_" ignoriert
    ├── teilpunktemod/    Teilpunkte-Mod (2.1)
    ├── keyboardonly/     Bedienung ohne Maus (2.2)
    └── betterstatistics/ Lernfortschritt, Trend und Lernzeit (2.3)
```

| Was | Pfad |
|-----|------|
| App (Bytecode, `main.pyc`, `app.kv`) | `~/.local/share/mst-lernapp/app` |
| Python der App (venv, Python 3.11) | `~/.local/share/mst-lernapp/venv/bin/python` |
| Pakete zum Weitergeben | `dist/` im Repository |
| Starter | `~/.local/bin/mst-lernapp` → ruft `MSTModloader.py` mit dem venv-Python auf |
| Menüeintrag | `~/.local/share/applications/mst-lernapp.desktop` |
| Nutzerdaten (**nicht für Tests!**) | `~/Documents/MST_Lernapp` (`statistics/progress.json` u. a.) |
| Sicherung (**nie verändern**) | `~/Documents/MST_Lernapp_Backup_2026-12-27/` |
| Kivy-Logs | `~/.kivy/logs/` |
| App-Log | `<Datenordner>/statistics/mst_lernapp_current.log` |

Das System-Python (Fedora) ist **nicht** 3.11 und kann die `.pyc`-Dateien nicht laden.
Immer das venv-Python verwenden.

---

## 6. Ablauf beim Start (`main()` in `MSTModloader.py`)

1. `loader_config.json` lesen; fehlt sie, mit Standardwerten anlegen. Fehlerhaftes JSON → Meldung, Abbruch.
2. Ist das laufende Python nicht das in `python` eingetragene, startet sich der Loader einmal damit neu
   (`os.execv`, Schutz gegen Schleifen über die Umgebungsvariable `_MSTMODLOADER_REEXEC`).
3. Kommandozeilen-Optionen `--ordner`, `--loader` werden behandelt (danach Ende).
4. `sync_mod_config()`: `mod_config.json` mit `mods/` abgleichen.
5. `--mods`, `--mod` werden behandelt (danach Ende).
6. Nur Windows: Ist `app_exe` gesetzt und hat sich die exe geändert (Pfad, Größe, Änderungszeit
   gegenüber `app/mst_entpackt.json`) oder fehlt `app/main.pyc`, wird die exe neu entpackt
   (erst nach `app.neu`, dann ausgetauscht).
7. Prüfen, dass `<app_ordner>/main.pyc` existiert; sonst Meldung (Linux `notify-send`, macOS `osascript`, Windows
   Meldungsfenster) und Abbruch.
8. `chdir` in den App-Ordner, App-Ordner vorne in `sys.path`, `sys.argv = [main.pyc]`. Ist der
   App-Ordner eine entpackte Windows-App (`mst_entpackt.json` vorhanden), wird die PyInstaller-Umgebung
   nachgebildet: `sys.frozen = True`, `sys._MEIPASS = app_ordner`, DLL-Suchpfad, und die Laufzeit-Hooks
   `pyi_rth_kivy`, `pyi_rth_gstreamer`, `pyi_rth_pywintypes`, `pyi_rth_pythoncom` aus `app/_rthooks/`.
9. Wenn `loader_aktiv`: `import logger` (gleiche Import-Reihenfolge wie `main.pyc`), dann jede Mod mit
   `"laden": true` **alphabetisch nach Ordnername** laden und `install(api)` aufrufen
   (bei `--ohne-mods` keine). Fehler → protokollieren, Mod nicht zählen, weitermachen.
10. `Clock.schedule_once(..., 0)` meldet eine Funktion an, die direkt nach `MSTLernapp.build()` läuft:
   Fußzeile ergänzen, dann alle `api.nach_app_start`-Funktionen.
11. `runpy.run_path(main.pyc, run_name="__main__")` – die App läuft wie im Original.

---

## 7. Konfiguration

Beide Dateien sind JSON. Der Schlüssel `_hinweis` ist nur ein Kommentar.

### 7.1 `loader_config.json`

```json
{
  "_hinweis": "...",
  "app_ordner": "~/.local/share/mst-lernapp/app",
  "python": "~/.local/share/mst-lernapp/venv/bin/python",
  "loader_aktiv": true
}
```

| Schlüssel | Bedeutung |
|-----------|-----------|
| `app_ordner` | Ordner mit `main.pyc`. Bei mehreren installierten Versionen wird hier die gewünschte gewählt. `~` und `$VAR` erlaubt. |
| `python` | Interpreter für diese App. Linux: Python 3.11 mit kivy, kivymd, openpyxl, plyer, pillow. Windows: `python\pythonw.exe` der Installation (Python 3.12.10, ohne Konsole). |
| `app_exe` | nur Windows: Original-exe, aus der `app_ordner` entpackt wird (siehe Startablauf, Schritt 6). |
| `loader_aktiv` | `true`: Mods laden + Statuszeile. `false`: App startet völlig normal, ohne Mods und ohne Statuszeile. |

Die Umgebungsvariable **`MST_LERNAPP_DIR`** hat Vorrang vor `app_ordner` (für Tests unverzichtbar,
weil ein umgeleitetes `HOME` sonst auch den App-Pfad `~/...` umleitet).

### 7.2 `mod_config.json`

```json
{
  "_hinweis": "...",
  "mods": {
    "teilpunktemod": {
      "laden": true,
      "version": "1.0.0",
      "beschreibung": "Teilpunkte einzeln abhaken (Lernen und Klausur-Bewertung)"
    }
  }
}
```

Bei **jedem** Start (auch bei `--mods`, `--mod`) wird die Datei an `mods/` angepasst:

- neue Mod-Ordner → eingetragen mit `"laden": true`
- Ordner entfernt → Eintrag gelöscht
- `laden` bestehender Mods bleibt erhalten
- `version`/`beschreibung` werden aus `mod.py` übernommen (nur Information)

Als Mod gilt jeder Ordner in `mods/` mit einer Datei `mod.py`, dessen Name nicht mit `_` oder `.` beginnt.

---

## 8. Die App verstehen

Es gibt keinen Quelltext, nur `.pyc` (Python 3.11, Magic `a70d`). Untersuchen mit dem venv-Python,
im App-Ordner, mit umgeleitetem `HOME`:

```bash
APP=~/.local/share/mst-lernapp; cd $APP/app
HOME=/tmp/testhome KIVY_NO_ARGS=1 $APP/venv/bin/python -c "
import sys, inspect; sys.path.insert(0, '.')
import learnscreen
for n, f in vars(learnscreen.LearnScreen).items():
    if callable(f): print(n, inspect.signature(f))"
```

Ablauf einer Methode: `import dis; dis.dis(learnscreen.LearnScreen._display_answer_items)`.
`main.pyc` lässt sich nicht importieren (startet die App); Klassen darin per
`marshal.loads(open('main.pyc','rb').read()[16:])` + `dis` untersuchen. Das System-`dis` (andere
Python-Version) scheitert an 3.11-Bytecode – immer das venv-Python nehmen.

### 8.1 Module (App 2.3.2)

`main` (App-Klasse `MSTLernapp`), `learnscreen`, `klausurscreen`, `answer_item`, `question`,
`questionpool`, `progress`, `filtering`, `klausur`, `learn_module`, `topic_learner`, `session`,
`settings`, `app_config`, `file_system_handler`, `excel_to_json`, `chapterscreen`, `progresscreen`,
`searchscreen`, `learnfilterscreen`, `widget_utils`, `logger`. Layout: `app.kv`.

### 8.2 Wichtige Stellen (verifiziert für 2.3.2)

| Stelle | Inhalt |
|--------|--------|
| `answer_item.AnswerItem` | Dataclass `text`, `points` (float oder Liste), `is_selected`; Methoden `toggle`, `get_awarded_points` |
| `answer_item.calculate_total_points(items)` | Summe von `get_awarded_points` |
| `answer_item.reset_selection(items)` | auch als `learnscreen.reset_selection` importiert |
| `question.Question` | Dataclass `kap_nr`, `kap_titel`, `thema_nr`, `thema_titel`, `frage`, `antworten`, `punkte_max`, `punkte_detail`, `id`, `fragenskizze`, `musterskizze` |
| `progress.Progress.record_attempt(question, is_correct, points_awarded, selected_indices=None)` | speichert einen Versuch; `selected_indices` ist eine Liste von bool |
| `progress.Progress.get_entry(question)` | `ProgressEntry` (`maximum`, `score` (Liste), `last_marked`, `last_marked_time`, `selected_answer_indices`, `user_notes`) |
| `LearnScreen._display_answer_items(question)` | baut die Antwortzeilen in `answer_items_layout`; Checkboxen in `answer_checkbox_widgets`. **Falle:** Dieses Verzeichnis hat `AnswerItem` (Dataclass, `eq=True`) als Schlüssel, gleiche Antworten (z. B. 14.2 zweimal „Gleichungen“) fallen darin zusammen. Zeilen deshalb über ihre Reihenfolge in `answer_items_layout` zuordnen (Issue #13) |
| Fragen-ID (`question.QuestionID`) | aus Thema und Fragetext gebildet; gleiche Fragetexte im selben Thema überschreiben sich, die App zeigt 329 von 331 Fragen (Issue #14, upstream) |
| `LearnScreen._sync_answer_item_row` | Labelbreite = Zeilenbreite − Checkbox − dp(24) |
| `LearnScreen.record_module_answer_and_next` / `record_topic_answer_and_next` | übernehmen die Antwort in den Fortschritt (Lernen / Themen-Lernen) |
| `LearnScreen.show_module_question` / `show_module_answer` (bzw. `show_topic_*`) | Frage/Antwort anzeigen |
| `klausur.KlausurFrage` | Dataclass u. a. `frage_id`, `antworten`, `punkte_detail`, `punkte_max`, `selected` (bool-Liste), `awarded` |
| `klausur.KlausurVersuch.to_dict` / `from_dict` (classmethod) | Speichern/Laden eines Klausurversuchs |
| `KlausurReviewScreen._show_loesung_items(kf)` | baut die Bewertungszeilen in `ids.loesung_items_container` |
| `KlausurReviewScreen._berechne_checkbox_punkte(kf)` | Punkte aus den Häkchen |
| `MSTLernapp` (in `main.pyc`) | u. a. `progress`, `qpool`, `all_questions_list`, `fsh` (`fsh.ret_directory` = Datenordner), `footer_version_text`, `current_learn_module`, `current_topic_learner`, `start_learn_session(...)`, `start_topic_learning_session(...)`, `root` (ScreenManager: `learn`, `klausur_review`, …) |

---

## 9. Testen

### 9.1 Testumgebung (Pflicht)

```bash
S=/tmp/mst-test                                   # Agenten: eigenes Scratchpad verwenden
APP=~/.local/share/mst-lernapp
ML="$HOME/Documents/Uni Hannes Blum/WS 2026/MST: Prozesse & Bauelemente/Lernapp/MSTModloader"
rm -rf $S/home && mkdir -p $S/home/Documents
cp -a ~/Documents/MST_Lernapp $S/home/Documents/   # Kopie der Nutzerdaten

KIVY_NO_ARGS=1 HOME=$S/home MST_LERNAPP_DIR=$APP/app \
  $APP/venv/bin/python "$ML/MSTModloader.py"
```

- `HOME` umleiten → App liest und schreibt nur die Kopie.
- `MST_LERNAPP_DIR` setzen, weil `app_ordner` mit `~` sonst ins Test-HOME zeigt.
- `KIVY_NO_ARGS=1`, weil Kivy beim Import `sys.argv` auswertet.
- Ein grafisches Display wird gebraucht (die App öffnet ein Fenster).

### 9.2 Automatisierte Tests

**Fertige Testsuite:** `bash tests/alle_tests.sh` (ca. 1 Minute). Mit `mutter` (GNOME) läuft sie auf einem
eigenen, unsichtbaren Bildschirm und stört nicht; sonst oder mit `SICHTBAR=1` öffnen sich Fenster, dann währenddessen
nicht tippen oder klicken (Issue #15). Sie startet die App mehrmals (bis zu 5-mal gleichzeitig) über den Loader, jeweils mit
eigenem Test-HOME und einer Kopie von `~/Documents/MST_Lernapp`, und vergleicht mit festen Sollwerten. Am Ende prüft sie, dass die echten Lerndaten
unverändert sind. Exit 0 = alles bestanden. Mit `LOADER=/pfad/MSTModloader.py` lässt sich eine
installierte Kopie testen (z. B. nach Installation aus den zips in einem Test-HOME).

| Datei | prüft |
|-------|-------|
| `tests/test_api.py` | `ModAPI.wrap`: Fehler in Hülle → Original läuft weiter, App-Fehler werden weitergegeben, classmethod/staticmethod, Verschachtelung; `ModAPI.taste`: Namen, Wiederholung, Reihenfolge, Verbrauch, Fehler; `eingabe`/`mauszeiger`/`beim_beenden` (ohne App, System-Python reicht) |
| `tests/test_schnittstelle.py` | Quelltext aller Mods: keine Zugriffe an `api` vorbei (1.7), mit Gegenprobe |
| `tests/test_app.py` | `TEST=learn`: Frage 1.9, Teilpunkte 0.5/4 → 1/4, Hauptcheckbox → 2/4, Statistik [2.0, 4.0], Wiederherstellen 2/4; `topic`: 0.5/3, Statistik [1.0, 3.0]; `review`: Klausur-Bewertung 0.5 / 1.5, Ergebnis 1.5 von 5; `footer`: „MSTModloader aktiv • N Mods geladen“ (N = Ordner in `mods/`) |
| `tests/test_vollstaendigkeit.py` | alle 329 Fragen: unter jeder Antwort genau ihre Teilpunkte (211 Antworten, 566 Teilpunkte, 0 falsch); 14.2 per Klick 4/8 bzw. 3/8 (#13) |
| `tests/test_keyboardonly.py` | keyboardonly, nur mit Tastendrücken. `TEIL=lernen` (37 Prüfungen: Menü, Filter, Antwortfeld bei jeder Frage, Notiz, Absatz mit gehaltener Umschalttaste, Teilpunkte, Dialoge), `themen` (7: Themenwechsel, Bildzoom), `seiten` (10: auf jeder Seite alles erreichbar, Suche, Schalter), `klausur` (13: Start bis Bewertung, Strg+H) |
| `tests/test_betterstatistics_logik.py` | Rechenlogik ohne App: Tagesgrenze, Pausen, Trend, Effizienz, Nachtragen aus dem Log, Speichern, Einstellungen |
| `tests/test_betterstatistics.py` | Mod betterstatistics in der App (26 Prüfungen, ohne keyboardonly 25): Fortschritt nachgerechnet, Antwort, Lernzeit, Texte, Umschalten, schmales Fenster, Zurücksetzen, Beenden |
| `tests/test_mac.py` | Mac-Port ohne Mac (3.5): baut die Mac-Pakete, installiert sie mit nachgebildeten Mac-Befehlen in ein Test-HOME, aktualisiert, startet die App mit allen Mods und importiert den Katalog über den Mac-Dialog. Braucht die Android-zip im Ordner über dem Repository oder `MST_APK`, sonst übersprungen. `MAC_BASH` für ein Bash 3.2 |

Ändert sich absichtlich ein Sollwert (z. B. neuer Katalog), die Tabelle `soll` in
`tests/alle_tests.sh` und diese Beschreibung anpassen und im Commit begründen. Neue Funktionen
bekommen einen neuen Test im selben Stil. Gegenprobe, dass die Suite Fehler erkennt: mit der alten
`mod.py` aus Commit `d7299c0~1` schlägt `voll` fehl.

**Eigene Testskripte** nach diesem Muster: Ein Testskript startet den Loader per `runpy` und steuert die App mit zeitversetzten `Clock`-Aufrufen.
Ergebnisse als JSON schreiben, Screenshots mit `Window.screenshot`:

```python
import json, os, runpy, sys, traceback
from kivy.clock import Clock
R = {}

def at(t):
    def deco(fn):
        def run(dt):
            try: fn()
            except Exception: R.setdefault("errors", []).append(traceback.format_exc())
        Clock.schedule_once(run, t); return fn
    return deco

def app():
    from kivymd.app import MDApp
    return MDApp.get_running_app()

@at(2)
def pruefen():
    a = app()
    R["footer"] = a.footer_version_text
    from filtering import SortType
    a.start_learn_session(["all"], [SortType.CATALOG_ASC], [])   # Kategorien leer lassen!
    sc = a.root.get_screen("learn"); sc.show_module_question(); sc.show_module_answer()
    R["punkte"] = sc.ids.single_points_label.text

@at(4)
def ende():
    from kivy.core.window import Window
    Window.screenshot(name=os.environ["OUT"] + "/bild.png"); app().stop()

try:
    sys.argv = [os.environ["LOADER"]]
    runpy.run_path(os.environ["LOADER"], run_name="__main__")
finally:
    json.dump(R, open(os.environ["OUT"] + "/ergebnis.json", "w"), ensure_ascii=False, indent=1, default=str)
```

Aufruf wie in 9.1 plus `OUT=$S LOADER="$ML/MSTModloader.py"`, Skript mit `python -I` starten.

Hinweise:
- Der Kategorienfilter der App ist ein **UND-Filter** – mit mehreren Kategorien findet sie oft keine Fragen.
- Checkboxen per `cb.active = True/False` setzen; das löst dieselben Ereignisse aus wie ein Klick.
- `Window.screenshot(name="x/bild.png")` speichert als `x/bild0001.png` (Kivy hängt eine Nummer an).
- Screenshots direkt nach einem Bildschirmwechsel können Animationen zeigen (z. B. fehlende Checkboxen) – etwas später aufnehmen.
- Die Snackbar kann die Fußzeile verdecken.

### 9.3 Checkliste

- [ ] Funktion der Mod in Lernen, Themen-Lernen und ggf. Klausur-Bewertung
- [ ] Fortschritt/Statistik: `a.progress.get_entry(q).score[-1]` stimmt nach `record_*_answer_and_next`
- [ ] Fußzeile zählt richtig (`0 Mods`, `1 Mod`, `2 Mods`), kaputte Mods werden nicht gezählt
- [ ] `--ohne-mods` und `loader_aktiv: false` liefern die unveränderte App
- [ ] Zusammenspiel mit `teilpunktemod` (beide aktiv)
- [ ] Log ohne `Fehler in Huelle` (`grep -r "Fehler in Huelle\|nicht geladen" ~/.kivy/logs/`)
- [ ] schmales Fenster (z. B. 420 px Breite): nichts ragt aus dem Bild, Texte umbrechen

### 9.4 Echte Daten prüfen

```bash
python3 -c "
import json
B='$HOME/Documents/MST_Lernapp_Backup_2026-12-27/MST_Lernapp_Daten/statistics/progress.json'
a=json.load(open(B)); b=json.load(open('$HOME/Documents/MST_Lernapp/statistics/progress.json'))
[d.pop('updated_at',None) for d in (a,b)]; print('gleich wie Sicherung:', a==b)"
```

`False` ist nicht automatisch ein Fehler: Der Nutzer lernt mit der App, Änderungen können von ihm
stammen. Zeitstempel der Datei und das App-Log (`Antwort übernommen`) zeigen, wann geschrieben wurde.
Wichtig ist, dass **während der Tests** nichts an den echten Daten passiert ist (Dateizeiten vorher/nachher vergleichen).

---

## 10. Fehlersuche

| Symptom | Ursache / Lösung |
|---------|------------------|
| Meldung „keine Lernapp (main.pyc) gefunden“ | `app_ordner` in `loader_config.json` prüfen (bzw. `MST_LERNAPP_DIR`) |
| „… ist fehlerhaft“ beim Start | JSON-Syntaxfehler in einer Config; korrigieren oder löschen (wird neu angelegt) |
| Mod fehlt in der Zählung | Log: `[MSTModloader] <name> nicht geladen` mit Traceback |
| Mod wirkt nicht, App läuft | Log: `Fehler in Huelle fuer …`; oder Methode in neuer App-Version geändert |
| `bad magic number` / Importfehler bei `.pyc` | falsches Python; venv-Python 3.11 verwenden |
| „Keine Fragen gefunden“ | Kategorienfilter (UND-Verknüpfung) – Kategorien leer lassen |
| Test schreibt in echte Daten | `HOME` nicht umgeleitet – sofort abbrechen, mit Sicherung vergleichen |
| Installer: „Keine MST-Lernapp gefunden“ | Windows: exe noch in ihrer zip oder in einem nicht durchsuchten Ordner (Suchtiefe 3). Linux: kein Ordner mit `main.pyc` + `app.kv` oder kein passendes Python mit kivy/kivymd |
| Mac: App startet nicht | `~/Library/Logs/MSTModloader.log` bzw. `MST-Lernapp.log` ansehen; Zugriff auf Dokumente erlaubt? (Systemeinstellungen → Datenschutz) |
| Windows: App startet nicht, kein Fenster | `pythonw.exe` zeigt keine Fehler. Zum Ansehen mit `python\python.exe MSTModloader.py` aus einer Eingabeaufforderung starten |

---

## 11. Projektstand und nächste Schritte

Stand 30.12.2026, Commit siehe `git log -1`. Hier steht, wo ein neuer Agent weitermacht.

**Versionen:** alles 1.0.0 (Loader, teilpunktemod, betterstatistics, App-Installer Linux und Mac), erste öffentliche Version vom 30.12.2026; keyboardonly 1.0.1 (31.12.2026, #24) · MST-Lernapp 2.3.2 ·
Fragenkatalog vom 05.11.2026. `dist/` ist auf dem Stand 1.0.0, ohne keyboardonly 1.0.1 (alle acht Pakete, gebaut am 30.12.;
App-Installer, Loader und Mods unter Linux aus den zips installiert und getestet).

**Alte Nummern gehören zur Beta:** Loader 2.4 = v0.2.4, 2.3 = v0.2.3 usw.; ebenso die alten Nummern der Mods und App-Installer.
Alte Commits und Issues nennen noch diese Nummern. 1.0.0 ist also neuer als 2.4.

**Fertig und getestet:**
- Loader mit Mod-Ordner, `loader_config.json` / `mod_config.json`, Fußzeile, Terminal-Befehle;
  `wrap` gibt App-Fehler weiter (#1)
- teilpunktemod: Lernen, Themen-Lernen, Klausur-Bewertung, Statistik, Wiederherstellen;
  identische Antworten (#13)
- Schnittstelle vollständig über den Loader (Abschnitt 1.7): alle Mods ohne direkte Zugriffe, per Test geprüft
- keyboardonly und `api.taste`, getestet unter Linux; unter Windows noch nicht (#18)
- betterstatistics (2.3), getestet unter Linux; unter Windows noch nicht (#18)
- Installer Linux (Loader und App), getestet auf Fedora, Ubuntu 24.04, Debian 12, Arch, openSUSE
  Tumbleweed (x86_64) in Containern (3.2)
- Windows: vom Nutzer auf echtem Windows getestet, funktioniert wie gewollt (#4, 3.4)
- Mac-Port (Loader und App-Installer Mac): nur unter Linux nachgebildet getestet, auf keinem echten Mac (#21, 3.5)
- README mit Download-Links und Agenten-Prompt (Abschnitt 0 der README); Testsuite `tests/`

**Offene Issues** (aktueller Stand immer mit `gh issue list`):

| # | Thema | Was zu tun ist |
|---|-------|----------------|
| 5 | fehlschlagendes `install()` lässt Hüllen aktiv | Loader: Hüllen einer Mod sammeln und bei Fehler in `install()` zurücknehmen; Fix-Vorschlag im Issue |
| 9 | neuer Katalog: geänderte Antworten verlieren Teilpunkte | erst bei neuem Katalog relevant: `quelle/build_teilpunkte.py` erneut ausführen |
| 14 | App: gleiche Fragetexte überschreiben sich (15.9) | upstream; nur im Katalog oder per Mod lösbar, Vorschläge im Issue; nicht ohne Rückfrage angehen (ändert Fragen-IDs) |
| 6, 7 | Katalog-Inhalt (14.1, 14.2 Gleichungen als Bild) | inhaltlich, nur auf Wunsch |
| 10 | App: Kategorienfilter UND-verknüpft | upstream, nur als Hinweis dokumentiert |
| 11 | aarch64 / Alpine / NixOS | aarch64 ungetestet; Alpine/NixOS bewusst nicht unterstützt |
| 16 | teilpunktemod: tief-/hochgestellte Zeichen erscheinen als Kästchen | Schrift der App hat sie nicht; Vorschläge im Issue |
| 17 | App: Kürzel wirken hinter offenen Dialogen | upstream; mit keyboardonly abgefangen |
| 18 | Windows: Loader 1.0.0, keyboardonly und betterstatistics ungetestet | **Der Nutzer testet selbst**; auf seine Rückmeldung warten |
| 19 | betterstatistics: nachgetragene Tage sind geschätzt | nicht vollständig behebbar (Daten fehlen); geschätzte Zeiten sind im Graph blass dargestellt |
| 21 | macOS: Mac-Port ungetestet | kein Mac vorhanden; auf Rückmeldungen warten |
| 23 | Installer auf Python und Pakete von 2.3.2 festgelegt | erst relevant, wenn eine neue App-Version Python oder Pakete wechselt (12.4) |

**Bewusste Entscheidungen des Nutzers** (nicht ohne Rückfrage ändern):
- Android wird nicht unterstützt (kein Umbau des APK).
- Für macOS gibt es einen Port, auch ohne Testgerät; iOS wird nicht unterstützt (30.12.2026).
- Installer brechen ab, wenn keine App gefunden wird; ist der Loader schon installiert, wird
  **aktualisiert** (kein Abbruch). Bei mehreren App-Versionen wird die neueste genommen (seit 30.12.2026, #22).
- `AGENTS.md` wird nie committet (nur lokal). In den ersten Commits der Historie bleibt sie
  bestehen – **die Historie wird nicht umgeschrieben** (Entscheidung vom 28.12.2026).
- Teilweise abgeleitete Teilpunkt-Beschreibungen bleiben, wie sie sind (#8, am 30.12.2026 ohne Änderung geschlossen).
- Das Repository ist seit 30.12.2026 öffentlich, auch der Fragenkatalog darin (der Nutzer darf ihn weitergeben). Windows wird
  veröffentlicht, obwohl 1.0.0 dort noch ungetestet ist.
- Lizenz: MIT für den Code, der Fragenkatalog und Abgeleitetes sind ausgenommen (`mods/teilpunktemod/LIZENZ.md`).
- Die xlsx-Kopie bleibt in der teilpunktemod-zip (die Mod braucht sie, sie muss in die App importiert werden).

---

## 12. Für Agenten: Regeln und Vorgehen

### 12.1 Harte Regeln

1. **Die App nie verändern.** Nichts in `~/.local/share/mst-lernapp/app` bearbeiten, ersetzen oder
   neu kompilieren. Jede Änderung am Verhalten wird als Mod umgesetzt.
2. **Nie mit den echten Nutzerdaten testen.** Die echten Lerndaten liegen in `~/Documents/MST_Lernapp`
   (Fortschritt, Statistik, Klausuren – der Nutzer lernt damit aktiv). Tests laufen immer mit einer
   Kopie und umgeleitetem `HOME` (siehe [Abschnitt 9](#9-testen)). Auch ein kurzer Start der echten App
   schreibt Daten (mindestens `updated_at` in `progress.json`).
3. **Originale nicht überschreiben.** Der Nutzer möchte, dass nur auf Kopien gearbeitet wird.
   Eine Sicherung liegt in `~/Documents/MST_Lernapp_Backup_2026-12-27/` – nie verändern.
4. **Bestehende Mods nicht umbenennen.** Der Ordnername ist der Schlüssel in `mod_config.json`.
5. **Keine Dateien löschen oder verschieben, die der Nutzer angelegt oder verschoben hat**, ohne zu fragen.
6. **Ergebnisse belegen.** Eine Änderung gilt erst als fertig, wenn sie in der echten App (mit Testdaten)
   nachweislich funktioniert und `--ohne-mods` die unveränderte App liefert. Vor jedem Commit
   `bash tests/alle_tests.sh` laufen lassen ([9.2](#92-automatisierte-tests)).
7. **Änderungen des Nutzers nicht „korrigieren“.** Was der Nutzer selbst ändert (z. B. direkt auf
   GitHub), wird nicht ungefragt zurückgebaut, auch wenn es nach einem Fehler aussieht – nur melden
   und fragen. Beispiel: Der Zeilenumbruch in der MSTModloader-Zeile der README-Downloadtabelle ist
   absichtlich.
8. **Pakete in `dist/` nur auf ausdrückliche Anweisung neu bauen** ([3.3](#33-pakete-bauen)).
9. **Mods erreichen App, Fenster und Datenordner nur über `api`** ([1.7](#17-nur-über-die-schnittstelle)). Fehlt etwas, den
   Loader erweitern.

Wo das Projekt gerade steht und was als Nächstes ansteht: [Abschnitt 11](#11-projektstand-und-nächste-schritte).

### 12.2 Vorgehen bei einer neuen Mod

1. `mods/_vorlage` nach `mods/<neuer_name>` kopieren (Name ohne `_`/`.` am Anfang, keine Leerzeichen).
2. `NAME`, `VERSION`, `BESCHREIBUNG` in `mod.py` setzen.
3. Die betroffene Stelle in der App finden ([Abschnitt 8](#8-die-app-verstehen)): Klasse, Methode,
   Signatur, Aufrufer. Prüfen, ob die Funktion per `from x import f` in weitere Module übernommen wurde.
4. In `install(api)` erst alles vorbereiten, was fehlschlagen kann (Daten laden, Module holen),
   **danach** die Hüllen mit `api.wrap` anmelden (Begründung in [1.4, Fehlerverhalten](#fehlerverhalten)).
5. In jeder Hülle `original(...)` aufrufen und dessen Ergebnis zurückgeben, wenn nichts geändert werden soll.
6. Testen nach [Abschnitt 9](#9-testen): Funktion, Statistik/Fortschritt, `--ohne-mods`, Zusammenspiel
   mit den anderen Mods (vor allem `teilpunktemod`), Fußzeilen-Zähler.
7. Prüfen, dass die echten Nutzerdaten unverändert sind ([9.4](#94-echte-daten-prüfen)).
8. Testreste entfernen (`__pycache__` in `mods/`, temporäre Test-Mods). Danach einmal
   `mst-lernapp --mods` ausführen, damit `mod_config.json` wieder sauber ist.

### 12.3 Vorgehen bei Änderungen am Loader

`MSTModloader.py` wird von allen Mods benutzt. Bestehende API-Namen und -Verhalten nicht ändern,
nur ergänzen. Bei Änderungen `LOADER_VERSION` erhöhen und danach mindestens testen:
Start mit Mods, `--ohne-mods`, `loader_aktiv: false`, Fußzeile mit 0/1/2 Mods, Auto-Eintragen und
-Austragen in `mod_config.json`, eine absichtlich kaputte Mod (App muss trotzdem starten).
Danach den Linux-Installer (direkt aus dem Repository) in einem Test-HOME ausprobieren: einmal
frisch, einmal bei schon vorhandener Installation (muss aktualisieren, Mods und Einstellungen bleiben). Pakete nur auf Anweisung bauen (12.5).

### 12.4 Wenn die App aktualisiert wurde

Neue App-Versionen können umhüllte Methoden umbenennen oder anders aufrufen. Dann:
für jede Mod die umhüllten Stellen (`api.patches`, bzw. die `api.wrap`-Aufrufe in `mod.py`) gegen die
neue App prüfen ([Abschnitt 8](#8-die-app-verstehen)), alle Tests aus [Abschnitt 9](#9-testen) wiederholen.
`api.wrap` wirft bei einer nicht mehr vorhandenen Methode einen Fehler → die Mod wird beim Start als
„nicht geladen“ protokolliert und nicht mitgezählt.

### 12.5 Repository und Issues

Das Projekt ist ein Git-Repository (Ordner `MSTModloader`, Zweige `indev` und `main`) mit einem **öffentlichen**
GitHub-Repository als `origin` (`HannesBlum/MSTModloader`). Zugriff über die GitHub-CLI `gh`
(`gh auth status`). **Vor Arbeitsbeginn `git pull --rebase`**: Der Nutzer bearbeitet Dateien auch
direkt auf GitHub.

**Zweige:** Gearbeitet wird nur auf `indev`; nach jedem Commit `git push` (nach `origin/indev`). **`main` ist der
veröffentlichte Stand und wird nur auf ausdrückliche Anweisung des Nutzers aktualisiert** (Entscheidung vom 30.12.2026).
Vorher Änderungen holen, die der Nutzer direkt auf `main` gemacht hat (`git fetch && git merge origin/main`), dann `indev`
nach `main` übernehmen, ohne Force-Push. Auch `indev` ist öffentlich sichtbar. „fixes #12“ schließt ein Issue erst, wenn der
Commit auf `main` ist; bis dahin im Issue kommentieren, dass der Fix auf `indev` liegt.

**Jeder gefundene Fehler und jede bekannte Einschränkung wird als GitHub-Issue dokumentiert**, auch
wenn er sofort behoben wird. Vorlage: `.github/ISSUE_TEMPLATE/fehler.md`. Pflichtinhalt:

1. **Reproduzieren:** konkrete Schritte, Erwartet/Tatsächlich
2. **Auswirkung:** was der Fehler für Nutzer bewirkt
3. **Ursache** (falls bekannt, mit Datei/Funktion)
4. **Fix:** wie man ihn behebt (Vorschlag, solange offen)

Labels: Typ `bug` oder `einschraenkung`; Bereich `loader`, `teilpunktemod`, `installer-windows`,
`installer-linux`, `installer-mac`, `inhalt` (Fragenkatalog) oder `app-upstream` (Fehler der Lernapp selbst, nicht
von uns behebbar).

Ablauf:

```bash
gh issue create --title "..." --label bug,loader --body-file text.md   # Fehler gefunden
git commit -m "Kurzbeschreibung (fixes #12)"                         # Fix mit Issue-Nummer
git push                                                             # nach indev; schließt #12 erst auf main
gh issue comment 12 --body "Behoben in <commit>, Version X.Y: ..."   # Fix beschreiben
gh issue close 12 --reason completed                                 # falls nicht automatisch
```

Ein Issue gilt erst als behoben, wenn der Fix getestet ist ([Abschnitt 9](#9-testen)). Im
Schließ-Kommentar stehen Commit, Version und wie getestet wurde.

**Commits:** Jede Code- oder Doku-Änderung wird committet, mit einer lesbaren Nachricht auf Deutsch:

```
Bereich: kurz, was geändert wurde (z. B. „Loader: Fehler der App werden weitergegeben (fixes #1)“)

Warum:        Anlass / Problem
Was geändert: Dateien und Änderungen in Stichpunkten
Getestet:     wie geprüft wurde
```

Bereiche: `Loader`, `Teilpunktemod`, `Windows`, `Linux`, `Mac`, `Installer`, `Doku`, `Pakete`. **Die Pakete in `dist/` werden nur auf
ausdrückliche Anweisung des Nutzers neu gebaut** ([3.3](#33-pakete-bauen)); sie können also älter
sein als der Code.

---

MSTModloader, Teilpunkte-Mod und Dokumentation wurden von **Claude** und **Hannes** erstellt.
