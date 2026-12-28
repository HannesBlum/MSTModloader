"""Vorlage fuer eine neue Mod.

Zum Benutzen: diesen Ordner kopieren und umbenennen (ohne "_" am Anfang,
z. B. "meinemod"). Beim naechsten Start traegt der MSTModloader die Mod
automatisch in mod_config.json ein (standardmaessig "laden": true).
"""

NAME = "Vorlage"
VERSION = "0.1"
BESCHREIBUNG = "Beispiel: schreibt beim Start eine Zeile ins Log"


def install(api):
    # Module der App importieren, z. B. den Lernbildschirm
    learnscreen = api.modul("learnscreen")

    # Eine Methode umhuellen: das Original aufrufen, danach etwas ergaenzen.
    # Fehler hier drin legen die App nicht lahm – der Loader faellt aufs Original zurueck.
    def show_question(original, self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        api.log.info("Frage angezeigt")
        return result
    api.wrap(learnscreen.LearnScreen, "show_module_question", show_question)

    # Code, der die fertig aufgebaute App braucht
    api.nach_app_start(lambda app: api.log.info(f"App gestartet, Daten in {api.daten_ordner()}"))
