#!/usr/bin/env python3
"""Build the user guide:  anleitung.html (+ anleitung.css, img/)  ->  ANLEITUNG.pdf  and  ANLEITUNG.md

Run via ``build_pdf.sh`` (or directly with Python):

    docs/anleitung/build_pdf.sh                 # PDF + Markdown
    docs/anleitung/build_pdf.sh --nur-md        # Markdown only (no Chrome needed)
    docs/anleitung/build_pdf.sh --bilder        # regenerate the screenshots first (make_shots.py)
    docs/anleitung/build_pdf.sh --vorschau      # additionally every page as PNG in build/anleitung/seiten/

Steps
 1  Screenshots: ``make_shots.py`` runs when ``--bilder`` is given or when the finished script
    ``build/mathe.lua`` is newer than ``img/shots.json`` (then the screenshots show the whole library).
 2  Fill in values: ``data-fill="nfuncs"`` (number of functions from ``build/catalog.json``, else
    "rund 280"), ``stand`` (month/year, library version), numbers of the sample file from
    ``img/shots.json``, ``vektoren`` / ``zweitpruefung`` (how many functions have test vectors or a
    second check).  Blocks between ``<!--probe-->`` and ``<!--/probe-->`` stay only when the
    screenshots come from the sample file.  Blocks ``<!--wenn:NAME-->...<!--/wenn:NAME-->`` stay only
    when the state NAME holds, ``<!--wenn:!NAME-->...<!--/wenn:!NAME-->`` only when it does not.
    States (``zustand()``): ``sollwerte`` = every function in src/basic has test vectors
    (tests/vectors/<package>.json), ``zweitgeprueft`` = every function has a second check
    (<package>.verify.json), ``geprueft`` = both; ``funktionen_pdf`` = FUNKTIONEN.pdf exists in the
    repository root.  This way the guide never claims more than the project state supports.
    ``--release`` aborts while anything of this is missing.
 3  PDF with Google Chrome (headless).  The first pass has invisible page markers at every target
    of the table of contents, ``pdftotext`` reads the page numbers, a second pass confirms them,
    the last pass without markers gives ``ANLEITUNG.pdf`` in the repository root (a build output,
    not committed).
 4  ``ANLEITUNG.md`` (html2md.py) from the same prepared HTML.
 5  Checks: all images present, all fonts embedded, no markers left in the result.

Intermediate files go to ``build/anleitung/``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = HERE / "anleitung.html"
IMG = HERE / "img"
SHOTS = IMG / "shots.json"
CATALOG = ROOT / "build" / "catalog.json"
BASIC_SRC = ROOT / "src" / "basic"
VECTORS = ROOT / "tests" / "vectors"
FUNKTIONEN_PDF = ROOT / "FUNKTIONEN.pdf"
FULL_LUA = ROOT / "build" / "mathe.lua"
WORK = ROOT / "build" / "anleitung"
OUT_PDF = ROOT / "ANLEITUNG.pdf"
OUT_MD = HERE / "ANLEITUNG.md"
PY = sys.executable

sys.path.insert(0, str(HERE))
import html2md  # noqa: E402

# German month names: the date is inserted into the (German) guide
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember"]
MARK = "@@SEITE:%s@@"
MARK_RE = re.compile(r"@@SEITE:([A-Za-z0-9_-]+)@@")


class Fehler(Exception):
    """Build error (German name kept: the tests import it)."""


def say(text: str) -> None:
    print("  " + text, flush=True)


# ------------------------------------------------------------------ 1  screenshots
def shots_info() -> dict:
    try:
        return json.loads(SHOTS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def need_new_shots() -> bool:
    if not FULL_LUA.exists():
        return False
    if not SHOTS.exists():
        return True
    return shots_info().get("modus") != "voll" or FULL_LUA.stat().st_mtime > SHOTS.stat().st_mtime


def make_shots() -> None:
    say("Screenshots: make_shots.py ...")
    res = subprocess.run([PY, str(HERE / "make_shots.py")], cwd=str(ROOT))
    if res.returncode == 2:
        raise Fehler("make_shots.py could not start the emulator - screenshots unchanged")
    if res.returncode != 0:
        say("WARNING: make_shots.py reports problems (see above); the screenshots were written anyway")


# ------------------------------------------------------------- 2  values
def _vektor_namen(path: Path) -> set[str]:
    """Function names (``fn``) in a vector file; a broken file counts as empty."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    if isinstance(data, dict):
        data = data.get("vectors") or data.get("tests") or []
    return {v.get("fn") for v in data if isinstance(v, dict) and v.get("fn")}


def zustand() -> dict:
    """Project state, as far as the guide makes claims about it (chapter 9, FUNKTIONEN.pdf).

    Counted per function (one .bas file in src/basic/<package>/): does it have test vectors in
    tests/vectors/<package>.json, does it have a second check in <package>.verify.json?
    """
    funcs: dict[str, str] = {}
    if BASIC_SRC.is_dir():
        for bas in sorted(BASIC_SRC.glob("*/*.bas")):
            funcs[bas.stem] = bas.parent.name
    vek: set[str] = set()
    zweit: set[str] = set()
    for paket in sorted(set(funcs.values())):
        vek |= _vektor_namen(VECTORS / (paket + ".json"))
        zweit |= _vektor_namen(VECTORS / (paket + ".verify.json"))
    n = len(funcs)

    def fehlend(have: set[str]) -> list[str]:
        per: dict[str, int] = {}
        for name, paket in funcs.items():
            if name not in have:
                per[paket] = per.get(paket, 0) + 1
        return ["%s (%d)" % kv for kv in sorted(per.items())]

    n_vek = len(set(funcs) & vek)
    n_zweit = len(set(funcs) & zweit)
    return {
        "funktionen": n,
        "ohne_vektoren": fehlend(vek),
        "ohne_zweitpruefung": fehlend(zweit),
        "vektoren": "%d von %d" % (n_vek, n),
        "zweitpruefung": "%d von %d" % (n_zweit, n),
        "sollwerte": n > 0 and n_vek == n,
        "zweitgeprueft": n > 0 and n_zweit == n,
        "geprueft": n > 0 and n_vek == n and n_zweit == n,
        "funktionen_pdf": FUNKTIONEN_PDF.exists(),
        "volle_bilder": shots_info().get("modus") == "voll",
    }


def release_probleme(z: dict) -> list[str]:
    out = []
    if z["ohne_vektoren"]:
        out.append("functions without test vectors, per package: " + ", ".join(z["ohne_vektoren"]))
    if z["ohne_zweitpruefung"]:
        out.append("functions without a second check (.verify.json), per package: " + ", ".join(z["ohne_zweitpruefung"]))
    if not z["funktionen_pdf"]:
        out.append("FUNKTIONEN.pdf is missing in the repository root (tools/build.py)")
    if not z["volle_bilder"]:
        out.append("screenshots come from the sample file (build/mathe.lua is missing)")
    return out


def facts() -> dict:
    info = shots_info()
    z = zustand()
    out = {"probe": info.get("modus", "probe") == "probe",
           "flags": {k: z[k] for k in ("sollwerte", "zweitgeprueft", "geprueft", "funktionen_pdf")},
           "zustand": z}
    today = dt.date.today()
    stand = "%s %d" % (MONATE[today.month - 1], today.year)
    nfuncs = None
    try:
        cat = json.loads(CATALOG.read_text(encoding="utf-8"))
        funcs = [f for f in cat.get("functions", []) if not f.get("generated")]
        if funcs:
            nfuncs = str(len(funcs))
        if cat.get("version"):
            stand += " · Bibliothek Version %s" % cat["version"]
    except (OSError, ValueError):
        pass
    if nfuncs is None and info.get("modus") == "voll" and info.get("funktionen"):
        nfuncs = str(info["funktionen"])
    out["fill"] = {
        "nfuncs": nfuncs or "rund 280",
        "stand": stand,
        "probe_funcs": str(info.get("funktionen", 7)),
        "probe_tests": "%s von %s" % (info.get("selbsttest_ok", 17), info.get("selbsttest_n", 17)),
        "vektoren": z["vektoren"],
        "zweitpruefung": z["zweitpruefung"],
    }
    return out


def toc_targets(html: str) -> list[str]:
    return re.findall(r'<span class="pg" data-for="([\w-]+)">', html)


def prepare(html: str, f: dict, pages: dict | None = None, markers: bool = False, base: bool = True) -> str:
    """The HTML for one pass: values filled in, sample blocks removed, page numbers, markers if wanted."""
    if not f["probe"]:
        html = re.sub(r"<!--probe-->.*?<!--/probe-->", "", html, flags=re.S)
    flags = f.get("flags", {})

    def cond(m: re.Match) -> str:
        want = m.group(1) != "!"
        if m.group(2) not in flags:
            raise Fehler("Unknown state in <!--wenn:%s%s-->" % (m.group(1), m.group(2)))
        return m.group(3) if bool(flags[m.group(2)]) == want else ""

    html = re.sub(r"<!--wenn:(!?)(\w+)-->(.*?)<!--/wenn:\1\2-->", cond, html, flags=re.S)
    if "<!--wenn:" in html or "<!--/wenn:" in html:
        raise Fehler("<!--wenn:...--> without a matching end")

    def fill(m: re.Match) -> str:
        key = m.group(2)
        return m.group(1) + (esc(f["fill"][key]) if key in f["fill"] else m.group(3)) + m.group(4)

    html = re.sub(r'(<span data-fill="(\w+)">)(.*?)(</span>)', fill, html, flags=re.S)
    if pages is not None:
        html = re.sub(r'(<span class="pg" data-for="([\w-]+)">)(.*?)(</span>)',
                      lambda m: m.group(1) + pages.get(m.group(2), "") + m.group(4), html)
    if markers:
        for ident in toc_targets(html):
            html = insert_marker(html, ident)
    if base:
        html = html.replace("<head>", '<head>\n<base href="%s/">' % HERE.as_uri(), 1)
    return html


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def insert_marker(html: str, ident: str) -> str:
    """Put an invisible page marker into the heading of the target ``ident``."""
    m = re.search(r'<(\w+)\b[^>]*\sid="%s"[^>]*>' % re.escape(ident), html)
    if m is None:
        raise Fehler("Table of contents: target #%s is missing in the HTML" % ident)
    pos = m.end()
    if m.group(1) in ("section", "nav", "div"):
        h = re.compile(r"<h[1-3]\b[^>]*>").search(html, pos)
        if h is None:
            raise Fehler("Table of contents: #%s has no heading" % ident)
        pos = h.end()
    return html[:pos] + '<span class="tocmark">%s</span>' % (MARK % ident) + html[pos:]


# ---------------------------------------------------------------- 3  PDF
def find_chrome() -> str:
    for cand in (os.environ.get("CHROME"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if not cand:
            continue
        path = cand if os.path.isabs(cand) else shutil.which(cand)
        if path and os.access(path, os.X_OK):
            return path
    raise Fehler("Google Chrome not found (set the environment variable CHROME)")


def chrome_pdf(chrome: str, html: str, name: str, pdf: Path) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    src = WORK / (name + ".html")
    src.write_text(html, encoding="utf-8")
    if pdf.exists():
        pdf.unlink()
    with tempfile.TemporaryDirectory(prefix="anleitung-chrome-") as profile:
        cmd = [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-extensions", "--no-first-run",
               "--user-data-dir=" + profile, "--no-pdf-header-footer", "--print-to-pdf=" + str(pdf), src.as_uri()]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            raise Fehler("Chrome did not finish within 300 s") from None
    if res.returncode != 0 or not pdf.exists() or pdf.stat().st_size < 10000:
        raise Fehler("Chrome could not create a PDF (exit code %d):\n%s" % (res.returncode, res.stderr[-1500:]))


def page_texts(pdf: Path) -> list[str]:
    tool = shutil.which("pdftotext")
    if not tool:
        raise Fehler("pdftotext is missing (package poppler-utils) - no page numbers without it")
    res = subprocess.run([tool, "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True)
    if res.returncode != 0:
        raise Fehler("pdftotext failed on %s" % pdf)
    pages = res.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def find_pages(texts: list[str]) -> dict[str, str]:
    found: dict[str, str] = {}
    for no, text in enumerate(texts, 1):
        for ident in MARK_RE.findall(re.sub(r"\s+", "", text)):
            found.setdefault(ident, str(no))
    return found


def build_pdf(src_html: str, f: dict) -> int:
    chrome = find_chrome()
    targets = toc_targets(src_html)
    pages: dict[str, str] = {}
    for run in range(1, 4):
        tmp = WORK / "lauf.pdf"
        chrome_pdf(chrome, prepare(src_html, f, pages=pages, markers=True), "lauf%d" % run, tmp)
        found = find_pages(page_texts(tmp))
        missing = [t for t in targets if t not in found]
        if missing:
            raise Fehler("Page markers not found: %s" % ", ".join(missing))
        if found == pages:
            break
        pages = found
    else:
        say("WARNING: page numbers not stable after 3 passes - using the last result")
    say("Page numbers: " + ", ".join("%s=%s" % (t, pages[t]) for t in targets))
    final_html = prepare(src_html, f, pages=pages)
    chrome_pdf(chrome, final_html, "anleitung_final", OUT_PDF)
    texts = page_texts(OUT_PDF)
    if any(MARK_RE.search(t) for t in texts):
        raise Fehler("Page markers are visible in the final PDF")
    if "-->" in "".join(texts) or "<!--" in "".join(texts):
        raise Fehler("An HTML comment is visible as text in the PDF")
    # spot check: every heading of the table of contents is on the stated page
    for ident in targets:
        title = toc_title(src_html, ident)
        page = texts[int(pages[ident]) - 1]
        if title and norm(title)[:18] not in norm(page):
            say("WARNING: \"%s\" not found on page %s" % (title, pages[ident]))
    return len(texts)


def toc_title(html: str, ident: str) -> str:
    m = re.search(r'<a href="#%s">.*?<span class="t">(.*?)</span>' % re.escape(ident), html, flags=re.S)
    return re.sub(r"<.*?>", "", m.group(1)) if m else ""


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("­", "")).strip()


# ------------------------------------------------------------- 5  checks
def check_sources(html: str) -> None:
    missing = [src for src in re.findall(r'<img[^>]*\ssrc="([^"]+)"', html) if not (HERE / src).exists()]
    if missing:
        raise Fehler("Missing images: " + ", ".join(missing))
    ids = set(re.findall(r'\sid="([\w-]+)"', html))
    dead = [h for h in re.findall(r'href="#([\w-]+)"', html) if h not in ids]
    if dead:
        raise Fehler("Dead links: " + ", ".join(dead))


def check_fonts(pdf: Path) -> None:
    tool = shutil.which("pdffonts")
    if not tool:
        return
    out = subprocess.run([tool, str(pdf)], capture_output=True, text=True).stdout.splitlines()[2:]
    bad = [parts[0] for parts in (line.split() for line in out) if len(parts) >= 6 and parts[-5] == "no"]
    if bad:
        say("WARNING: fonts not embedded: " + ", ".join(bad))


def preview(pdf: Path, folder: Path, dpi: int) -> None:
    tool = shutil.which("pdftoppm")
    if not tool:
        say("pdftoppm is missing - no preview")
        return
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    subprocess.run([tool, "-r", str(dpi), "-png", str(pdf), str(folder / "seite")], check=True)
    say("Preview: %s (%d images)" % (folder, len(list(folder.glob("*.png")))))


# ------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build ANLEITUNG.pdf and ANLEITUNG.md from anleitung.html")
    ap.add_argument("--bilder", action="store_true", help="regenerate the screenshots first (make_shots.py)")
    ap.add_argument("--ohne-bilder", action="store_true", help="never regenerate the screenshots, even if build/mathe.lua is newer")
    ap.add_argument("--nur-md", action="store_true", help="write ANLEITUNG.md only (no Chrome needed)")
    ap.add_argument("--vorschau", nargs="?", const=str(WORK / "seiten"), metavar="FOLDER",
                    help="store every PDF page as PNG (default: build/anleitung/seiten)")
    ap.add_argument("--dpi", type=int, default=80, help="resolution of the preview (default 80)")
    ap.add_argument("--release", action="store_true",
                    help="release: abort while test vectors, second checks, FUNKTIONEN.pdf or "
                         "the screenshots of the whole library are missing")
    args = ap.parse_args(argv)
    try:
        if args.bilder or (not args.ohne_bilder and need_new_shots()):
            make_shots()
        src_html = SRC.read_text(encoding="utf-8")
        check_sources(src_html)
        f = facts()
        say("Values: %s; screenshots: %s" % (", ".join("%s=%s" % kv for kv in f["fill"].items()),
                                             "sample file" if f["probe"] else "whole library"))
        probleme = release_probleme(f["zustand"])
        for text in probleme:
            say("STILL OPEN: " + text)
        if probleme:
            say("The guide describes this state as preliminary (chapter 9, FUNKTIONEN.pdf).")
        if args.release and probleme:
            raise Fehler("--release: the guide cannot be released in this state (see STILL OPEN)")
        md = html2md.convert(prepare(src_html, f, base=False))
        OUT_MD.write_text(md, encoding="utf-8")
        say("%s: %d lines" % (OUT_MD.relative_to(ROOT), md.count("\n")))
        if args.nur_md:
            return 0
        n = build_pdf(src_html, f)
        check_fonts(OUT_PDF)
        say("%s: %d pages, %d kB" % (OUT_PDF.relative_to(ROOT), n, OUT_PDF.stat().st_size // 1024))
        if args.vorschau:
            preview(OUT_PDF, Path(args.vorschau), args.dpi)
    except Fehler as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
