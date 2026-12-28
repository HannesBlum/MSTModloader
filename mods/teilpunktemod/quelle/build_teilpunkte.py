"""Erzeugt teilpunkte.json (Daten der Teilpunkte-Mod) und eine Kopie des
Fragenkatalogs mit zusaetzlicher Spalte "Teilpunkte (Mod)".

Aufruf (mit der Python-Umgebung der App):
  venv/bin/python -I quelle/build_teilpunkte.py <questions.json> <katalog.xlsx> daten
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from labels import LABELS  # noqa: E402


def norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def fmt(p):
    return f"{p:g}".replace(".", ",")


def main(qjson, xlsx, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    data = json.load(open(qjson, encoding="utf-8"))

    entries = []
    for kap in data.values():
        for thema_nr, th in kap["Unterkapitel"].items():
            for f in th["Fragen"]:
                for ai, (ant, pts) in enumerate(zip(f["Antworten"], f["Punkte_detail"])):
                    if isinstance(pts, list) and len(pts) > 1:
                        entries.append((thema_nr, f["Frage"], ai, ant, pts))

    if len(entries) != len(LABELS):
        sys.exit(f"FEHLER: {len(entries)} Antworten mit Teilpunkten, aber {len(LABELS)} Beschreibungen")

    out = []
    for n, ((thema_nr, frage, ai, ant, pts), labels) in enumerate(zip(entries, LABELS), 1):
        if len(labels) != len(pts):
            sys.exit(f"FEHLER #{n} [{thema_nr}] {ant[:60]!r}: {len(pts)} Teilpunkte, {len(labels)} Beschreibungen")
        out.append({
            "thema": thema_nr,
            "frage": norm(frage),
            "antwort_index": ai,
            "antwort": norm(ant),
            "teile": [{"punkte": p, "text": t} for p, t in zip(pts, labels)],
        })

    json.dump({"version": 1, "quelle": Path(xlsx).name, "eintraege": out},
              open(outdir / "teilpunkte.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"teilpunkte.json: {len(out)} Antworten, {sum(len(e['teile']) for e in out)} Teilpunkte")

    # Kopie des Fragenkatalogs mit Beschreibungsspalte. Die neue Spalte wird
    # direkt in das Tabellen-XML geschrieben, damit Grafiken (auch EMF/WMF),
    # Formatierung usw. unveraendert erhalten bleiben (openpyxl wuerde sie verwerfen).
    import openpyxl
    import zipfile
    from openpyxl.utils import get_column_letter
    from xml.sax.saxutils import escape
    ws = openpyxl.load_workbook(xlsx, read_only=True).worksheets[0]
    col = get_column_letter(ws.max_column + 2)  # eine Spalte Abstand: der App-Import sieht sie nicht
    by_answer = {}
    for e in out:
        by_answer.setdefault(e["antwort"], []).append(e)
    used, texts = set(), {1: "Teilpunkte (Mod)"}
    for r, row in enumerate(ws.iter_rows(values_only=True), 1):
        if r == 1 or len(row) < 5:
            continue
        c_text, c_det = row[2], row[4]
        if not (isinstance(c_det, str) and "+" in c_det):
            continue
        for e in by_answer.get(norm(str(c_text)) if c_text is not None else "", []):
            if id(e) not in used:
                used.add(id(e))
                texts[r] = "  |  ".join(f"{fmt(t['punkte'])} P: {t['text']}" for t in e["teile"])
                break

    zin = zipfile.ZipFile(xlsx)
    sheet = "xl/worksheets/sheet1.xml"
    xml = zin.read(sheet).decode("utf-8")

    def add_cell(m):
        r = int(m.group(1))
        if r not in texts:
            return m.group(0)
        cell = (f'<c r="{col}{r}" t="inlineStr"><is><t xml:space="preserve">'
                f'{escape(texts[r])}</t></is></c>')
        if m.group(0).endswith("/>"):
            return m.group(0)[:-2] + ">" + cell + "</row>"
        return m.group(0)[:-len("</row>")] + cell + "</row>"
    xml, n = re.subn(r'<row r="(\d+)"[^>]*?(?:/>|>.*?</row>)', add_cell, xml, flags=re.S)
    xml = re.sub(r'<dimension ref="A1:[A-Z]+(\d+)"/>', rf'<dimension ref="A1:{col}\1"/>', xml, count=1)

    target = outdir / (Path(xlsx).stem + " - mit Teilpunkten.xlsx")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = xml.encode("utf-8") if item.filename == sheet else zin.read(item.filename)
            zout.writestr(item, data)
    print(f"{target.name}: {len(texts) - 1} Zeilen beschrieben (Spalte {col})")

if __name__ == "__main__":
    main(*sys.argv[1:4])
