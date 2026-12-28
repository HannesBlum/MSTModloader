"""Entpackt die Windows-Version der MST-Lernapp (PyInstaller-onefile-exe) in einen Ordner,
damit der MSTModloader sie mit einem eigenen Python starten kann. Die exe wird nur gelesen.

  python mst_exe_entpacken.py "MSTLernapp 2.3.2.exe" ZIELORDNER

Ergebnis im Zielordner:
  main.pyc              Hauptskript der App
  *.pyc, pakete/...     Module aus dem PYZ-Archiv (ohne Standardbibliothek, die bringt das Python mit)
  *.dll, *.pyd, ...     Binaerdateien und Daten wie in der exe
  _rthooks/*.pyc        PyInstaller-Laufzeit-Hooks (fuehrt der Loader vor der App aus)
  mst_entpackt.json     Beschreibung (Python-Version, Hooks, Quelle)

Laeuft mit jeder Python-3-Version: Code-Objekte werden nicht geladen, nur kopiert.
"""
from __future__ import annotations

import json
import marshal
import os
import struct
import sys
import zlib
from pathlib import Path

COOKIE_MAGIC = b"MEI\014\013\012\013\016"
COOKIE_FMT = "!8sIIII64s"          # magic, pkg_len, toc_off, toc_len, pyvers, pylib
TOC_ENTRY_FMT = "!IIIIBc"          # entry_len, data_off, cmpr_len, ucmpr_len, cmpr_flag, typecode

# pyc-Magic je Python-Version (fuer den Header der geschriebenen .pyc)
PYC_MAGIC = {311: b"\xa7\x0d\x0d\x0a", 312: b"\xcb\x0d\x0d\x0a", 313: b"\xf3\x0d\x0d\x0a"}

# Standardbibliothek von Python 3.12 (oberste Ebene). Diese Module bringt das Python selbst mit.
try:
    STDLIB = set(sys.stdlib_module_names)
except AttributeError:          # Python < 3.10
    STDLIB = set()


class Fehler(Exception):
    pass


def _pyc_header(magic: bytes) -> bytes:
    return magic + b"\0" * 12      # flags=0, mtime=0, size=0


def _safe_path(root: Path, name: str) -> Path:
    p = (root / name.replace("\\", "/")).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise Fehler(f"Ungueltiger Pfad im Archiv: {name}")
    return p


def lies_carchive(data: bytes):
    pos = data.rfind(COOKIE_MAGIC)
    if pos < 0:
        raise Fehler("Keine PyInstaller-Datei (Kennung MEI fehlt)")
    magic, pkg_len, toc_off, toc_len, pyvers, pylib = struct.unpack_from(COOKIE_FMT, data, pos)
    cookie_end = pos + struct.calcsize(COOKIE_FMT)
    pkg_start = cookie_end - pkg_len
    entries = []
    p = pkg_start + toc_off
    end = p + toc_len
    while p < end:
        elen, off, clen, ulen, cflag, tc = struct.unpack_from(TOC_ENTRY_FMT, data, p)
        name_raw = data[p + struct.calcsize(TOC_ENTRY_FMT): p + elen]
        name = name_raw.rstrip(b"\0").decode("utf-8")
        entries.append((name, pkg_start + off, clen, ulen, cflag, tc.decode()))
        p += elen
    return pyvers, pylib.rstrip(b"\0").decode(), entries


def _blob(data, off, clen, cflag):
    raw = data[off:off + clen]
    return zlib.decompress(raw) if cflag else raw


def entpacke_pyz(pyz: bytes, ziel: Path, magic: bytes, stats):
    if pyz[:4] != b"PYZ\0":
        raise Fehler("PYZ-Archiv nicht erkannt")
    pyz_magic = pyz[4:8]
    (toc_off,) = struct.unpack_from("!i", pyz, 8)
    toc = marshal.loads(pyz[toc_off:])
    items = toc.items() if isinstance(toc, dict) else toc
    for name, info in items:
        typ, off, length = info[0], info[1], info[2]
        top = name.split(".")[0]
        if top in STDLIB:
            stats["stdlib_uebersprungen"] += 1
            continue
        teile = name.split(".")
        if typ == 3:                # Namespace-Paket: nur Ordner, kein Code
            ziel.joinpath(*teile).mkdir(parents=True, exist_ok=True)
            continue
        code = zlib.decompress(pyz[off:off + length])
        if typ == 1:                # Paket
            pfad = ziel.joinpath(*teile) / "__init__.pyc"
        elif typ == 0:
            pfad = ziel.joinpath(*teile[:-1], teile[-1] + ".pyc")
        else:                        # Daten im PYZ (selten)
            continue
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_bytes(_pyc_header(pyz_magic or magic) + code)
        stats["module"] += 1
    return pyz_magic


def entpacke(exe: Path, ziel: Path):
    data = exe.read_bytes()
    pyvers, pylib, entries = lies_carchive(data)
    if pyvers not in PYC_MAGIC:
        raise Fehler(f"Nicht unterstuetzte Python-Version {pyvers}")
    magic = PYC_MAGIC[pyvers]
    ziel.mkdir(parents=True, exist_ok=True)
    stats = {"module": 0, "stdlib_uebersprungen": 0, "dateien": 0}
    rthooks, main_name, optionen = [], None, []
    skripte = [e for e in entries if e[5] == "s"]
    for name, off, clen, ulen, cflag, tc in entries:
        if tc == "z":
            magic = entpacke_pyz(_blob(data, off, clen, cflag), ziel, magic, stats) or magic
        elif tc in ("b", "x", "d", "Z"):
            if tc == "d":
                continue
            p = _safe_path(ziel, name)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(_blob(data, off, clen, cflag))
            stats["dateien"] += 1
        elif tc == "o":
            optionen.append(name)
        elif tc == "n":             # Symlink (nur Linux/macOS-Builds)
            continue
    # Skripte: PyInstaller-Bootstrap (pyiboot*, pyi_rth_*) und zuletzt das Hauptskript
    for name, off, clen, ulen, cflag, tc in skripte:
        code = _blob(data, off, clen, cflag)
        if name.startswith("pyiboot") or name.startswith("pyimod"):
            continue
        if name.startswith("pyi_rth_"):
            d = ziel / "_rthooks"
            d.mkdir(exist_ok=True)
            (d / f"{name}.pyc").write_bytes(_pyc_header(magic) + code)
            rthooks.append(name)
        else:
            main_name = name
    if main_name is None:
        raise Fehler("Hauptskript nicht gefunden")
    code = next(_blob(data, o, c, f) for n, o, c, u, f, t in skripte if n == main_name)
    (ziel / "main.pyc").write_bytes(_pyc_header(magic) + code)
    info = {
        "quelle": str(exe),
        "python": f"{pyvers // 100}.{pyvers % 100}",
        "python_dll": pylib,
        "hauptskript": main_name,
        "rthooks": rthooks,
        "optionen": optionen,
        **stats,
    }
    (ziel / "mst_entpackt.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    return info


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        info = entpacke(Path(sys.argv[1]), Path(sys.argv[2]))
    except Fehler as e:
        sys.exit(f"FEHLER: {e}")
    print(json.dumps(info, indent=2, ensure_ascii=False))
