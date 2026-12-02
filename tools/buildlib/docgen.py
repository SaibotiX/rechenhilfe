"""Step 8 of the build: the German function reference.

``docs/FUNKTIONEN.md``     Markdown (for reading in an editor / on a code host)
``docs/funktionen.html``   the same content, styled for A4 print
``FUNKTIONEN.pdf``         ``funktionen.html`` printed by headless Chrome

Everything is generated from ``build/catalog.json`` (step 4): grouped by the groups of
``groups.json``; per function syntax, short description, parameters, hint, example call with
its result; a table of contents in front and an alphabetical index at the end.

Page numbers: Chrome cannot fill in the page numbers of link targets itself.  The PDF is
therefore made twice: the first run contains invisible markers, ``pdftotext`` tells on which
page each marker landed, the second run prints the numbers into the contents and the index
(the markers do not take part in the layout, the number cells have a fixed width, so the page
breaks stay where they were - the page count of both runs is compared).  Without
``pdftotext`` or with ``--no-pdf`` the lists show the group number instead of a page.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .common import BuildError, Report, find_chrome, unlimited_child, write_text

TITLE = "mathe – Funktionsreferenz"
MARK = "@@%s@@"
_MARK_RE = re.compile(r"@@([GFI])([a-z0-9]*)@@")


# ------------------------------------------------------------------ shared text
def intro_points() -> list[tuple[str, str]]:
    """(heading, text) of the introduction; plain text with `code` in backquotes."""
    return [
        ("Aufruf", "Im Dokument mathe auf einer Calculator-Seite: `name(werte)`, zum Beispiel "
                   "`zinseszins(2000,0.06,6,x)`. In jedem anderen Dokument, sobald mathe.tns im Ordner MyLib liegt "
                   "und die Bibliotheken aktualisiert wurden: `mathe\\name(werte)` – oder die Funktion im Katalog "
                   "auswählen (Taste mit dem Buch, Registerkarte 6)."),
        ("x = gesuchte Größe", "Viele Funktionen nehmen alle Größen einer Formel entgegen. Für die Größe, die "
                               "berechnet werden soll, wird der Buchstabe `x` eingegeben. Dazu darf in x kein Wert "
                               "gespeichert sein."),
        ("Zahlen", "Dezimalpunkt statt Komma (`0.06`, nicht 0,06). Zinssätze und Anteile als Dezimalzahl: "
                   "`0.06` bedeutet 6 %. Listen stehen in geschweiften Klammern: `{1,2,3}`."),
        ("Beispiel und Ergebnis", "Zu jeder Funktion steht ein Aufruf mit seinem Ergebnis. Nach dem Zeichen ≈ "
                                  "folgt der Dezimalwert eines exakten Ergebnisses. Tabellen zeigen links die "
                                  "Bezeichnung und rechts den Wert."),
        ("Hilfe am Rechner", "`hilfe()` zeigt diese Übersicht in Kurzform, `kapitel(n)` die Funktionen der "
                             "Gruppe n, `suche(\"text\")` sucht in Namen und Beschreibungen (Suchtext klein "
                             "schreiben)."),
    ]


EMULATOR_NOTE = (
    "Die Ergebnisse der Beispiele wurden mit einem Nachbau des Taschenrechners auf dem PC berechnet, nicht auf einem "
    "echten Gerät. Der Taschenrechner kann ein gleichwertiges Ergebnis anders schreiben (andere Reihenfolge der "
    "Summanden, 0.5 statt 1/2) und zeigt Dezimalzahlen auf einer Calculator-Seite mit weniger Stellen."
)


def by_group(catalog: dict) -> list[tuple[dict, list[dict]]]:
    """(group, its functions) for every group that has functions, in group order."""
    out = []
    for g in catalog["groups"]:
        funcs = [f for f in catalog["functions"] if f["group"] == g["id"]]
        if funcs:
            out.append((g, funcs))
    return out


def cell_text(cell: dict) -> str:
    return cell["exact"] + (" ≈ " + cell["approx"] if cell.get("approx") else "")


# --------------------------------------------------------------------- Markdown
def md_code(text: str) -> str:
    """Inline code for Markdown (also inside table cells)."""
    fence = "``" if "`" in text else "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return fence + pad + text.replace("|", "\\|") + pad + fence


def md_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("*", "\\*").replace("_", "\\_").replace("<", "&lt;")


def md_inline(text: str) -> str:
    """Intro text: `code` stays code, the rest is escaped."""
    parts = text.split("`")
    return "".join(md_code(p) if i % 2 else md_text(p) for i, p in enumerate(parts))


def md_result(result: dict) -> list[str]:
    kind = result["kind"]
    if kind == "text":
        return ["Ergebnis: „%s“" % md_text(result["exact"])]
    if kind == "value":
        return ["Ergebnis: " + md_code(result["exact"]) + (" ≈ " + md_code(result["approx"]) if result.get("approx") else "")]
    if kind == "list":
        return ["Ergebnis: " + md_code("{" + ", ".join(cell_text(c) for c in result["items"]) + "}")]
    if kind == "table":
        n = max(len(r["values"]) for r in result["rows"])
        lines = ["| Ergebnis |" + " Wert |" * n, "|---|" + "---|" * n]
        for r in result["rows"]:
            cells = [md_text(c["exact"]) if c.get("string") else md_code(c["exact"]) + (
                " ≈ " + md_code(c["approx"]) if c.get("approx") else "") for c in r["values"]]
            lines.append("| %s | %s |" % (md_text(r["label"]), " | ".join(cells)))
        return lines
    width = max(len(row) for row in result["cells"])
    titles = result.get("spalten") or ["Spalte %d" % (i + 1) for i in range(width)]
    titles = (titles + [""] * width)[:width]
    lines = ["Ergebnis:", "", "| " + " | ".join(md_text(t) for t in titles) + " |", "|" + "---|" * width]
    for row in result["cells"]:
        lines.append("| " + " | ".join(md_text(c["exact"]) if c.get("string") else md_code(cell_text(c)) for c in row) + " |")
    return lines


def markdown(catalog: dict) -> str:
    groups = by_group(catalog)
    n = len(catalog["functions"])
    out = ["# " + TITLE, "",
           "Bibliothek **mathe** für Grafikrechner mit CAS · Version %s · %d Funktionen in %d Gruppen"
           % (catalog["version"], n, len(groups)), "", "> " + EMULATOR_NOTE, "", "## So lesen Sie diese Referenz", ""]
    out += ["- **%s:** %s" % (h, md_inline(t)) for h, t in intro_points()]
    out += ["", "## Inhalt", "", "| Nr. | Gruppe | Funktionen |", "|---:|---|---:|"]
    out += ["| %d | [%s](#gruppe-%d) | %d |" % (g["id"], md_text(g["title"]), g["id"], len(fs)) for g, fs in groups]
    out += ["", "[Alphabetisches Verzeichnis](#alphabetisches-verzeichnis)", ""]
    for g, funcs in groups:
        out += ['<a id="gruppe-%d"></a>' % g["id"], "", "## %d %s" % (g["id"], g["title"]), ""]
        for f in funcs:
            out += ['<a id="%s"></a>' % f["name"], "", "### " + md_code(f["syntax"]), "", md_text(f["kurz"]), ""]
            if f["params"]:
                out += ["| Parameter | Bedeutung | Beispielwert |", "|---|---|---|"]
                out += ["| %s | %s | %s |" % (md_code(p["name"]), md_text(p["text"]), md_code(p["example"]))
                        for p in f["params"]]
                out.append("")
            if f.get("hinweis"):
                out += ["**Hinweis:** " + md_text(f["hinweis"]), ""]
            out += ["**Beispiel:** " + md_code(f["example"]["call"]), ""]
            out += md_result(f["example"]["result"]) + [""]
    out += ["## Alphabetisches Verzeichnis", "", "| Funktion | Gruppe | Beschreibung |", "|---|---:|---|"]
    out += ["| [%s](#%s) | %d | %s |" % (md_code(f["syntax"]), f["name"], f["group"], md_text(f["kurz"]))
            for f in sorted(catalog["functions"], key=lambda f: f["name"])]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------- HTML
CSS = """
@page {
  size: A4;
  margin: 17mm 16mm 19mm 16mm;
  @bottom-left { content: "mathe %(version)s · Funktionsreferenz"; font: 7.5pt "Noto Sans", "DejaVu Sans", Arial, sans-serif; color: #6b7280; }
  @bottom-right { content: counter(page); font: 8.5pt "Noto Sans", "DejaVu Sans", Arial, sans-serif; color: #374151; }
}
@page :first { @bottom-left { content: ""; } @bottom-right { content: ""; } }
:root { --ink: #1c2330; --soft: #5b6472; --line: #cfd5dd; --accent: #1d4f7c; --tint: #eef3f8; --warn: #8a5a00; }
* { box-sizing: border-box; }
html { font: 9.4pt/1.42 "Noto Sans", "DejaVu Sans", "Liberation Sans", Arial, sans-serif; color: var(--ink); }
body { margin: 0; }
code, .mono { font-family: "DejaVu Sans Mono", "Noto Sans Mono", "Liberation Mono", Consolas, monospace; font-size: 0.93em; }
a { color: inherit; text-decoration: none; }
.mk { position: absolute; left: 0; top: 0; font-size: 1px; line-height: 1px; color: #fff; white-space: nowrap; }

/* title ------------------------------------------------------------------ */
.title { border-bottom: 2.2pt solid var(--accent); padding: 8mm 0 5mm; margin-bottom: 6mm; }
.title .kicker { font-size: 8.5pt; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent); font-weight: 600; }
.title h1 { font-size: 27pt; line-height: 1.1; margin: 2mm 0 2.5mm; font-weight: 700; letter-spacing: -0.01em; }
.title .sub { font-size: 10.5pt; color: var(--soft); }
.note { border-left: 2.2pt solid var(--warn); background: #fbf6ea; padding: 2.4mm 3.5mm; margin: 0 0 6mm; font-size: 8.8pt; color: #4a3a12; break-inside: avoid; }
h2.plain { font-size: 13pt; margin: 6mm 0 2.5mm; color: var(--accent); break-after: avoid; }
.howto { display: grid; grid-template-columns: 34mm 1fr; gap: 1.3mm 4mm; margin: 0; }
.howto dt { font-weight: 600; }
.howto dd { margin: 0; }

/* contents and index ------------------------------------------------------ */
/* the contents get a page of their own, in one column: with 30 groups two columns no longer fit
   below the introduction, and a list continued on the next page reads in a confusing order */
.toc-wrap { break-before: page; break-after: page; }
.toc-wrap h2.plain { margin-top: 0; }
.toc { margin: 0; padding: 0; list-style: none; max-width: 150mm; break-inside: avoid; }
.toc li, .index li { display: flex; align-items: baseline; gap: 1.2mm; break-inside: avoid; padding: 0.45mm 0; }
.toc .nr { width: 6mm; text-align: right; color: var(--accent); font-weight: 700; flex: none; }
.toc .cnt { color: var(--soft); font-size: 8pt; white-space: nowrap; }
.toc .t { flex: 0 1 auto; }
.dots { flex: 1 1 auto; border-bottom: 0.6pt dotted #9aa3af; transform: translateY(-1.1mm); min-width: 4mm; }
.pg { width: 7mm; text-align: right; flex: none; font-variant-numeric: tabular-nums; }
.index { columns: 3; column-gap: 7mm; margin: 0; padding: 0; list-style: none; font-size: 8.6pt; }
.index .grp { color: var(--soft); font-size: 7.6pt; flex: none; }
.index-wrap { break-before: page; position: relative; }

/* groups ------------------------------------------------------------------ */
.group { position: relative; }
.group > h2 { display: flex; align-items: baseline; gap: 3.5mm; font-size: 15.5pt; line-height: 1.2; margin: 9mm 0 1mm;
  padding-bottom: 1.6mm; border-bottom: 1.1pt solid var(--accent); break-after: avoid; }
.group > h2 .nr { color: #fff; background: var(--accent); border-radius: 1.2mm; padding: 0.2mm 2.4mm; font-size: 12.5pt; min-width: 9mm; text-align: center; }
.group > .count { color: var(--soft); font-size: 8.2pt; margin: 0 0 3mm; break-after: avoid; }

/* one function ------------------------------------------------------------- */
.fn { position: relative; break-inside: avoid; padding: 3.2mm 0 3.4mm; border-bottom: 0.5pt solid var(--line); }
.fn:last-child { border-bottom: 0; }
.fn .head { display: flex; align-items: baseline; justify-content: space-between; gap: 5mm; }
.fn h3 { margin: 0; font-size: 10.6pt; font-weight: 700; overflow-wrap: anywhere; }
.fn h3 code { font-size: 1em; }
.fn .kurz { margin: 0.8mm 0 1.6mm; }
.params { border-collapse: collapse; margin: 0 0 1.6mm; width: 100%%; }
.params td, .params th { padding: 0.35mm 3mm 0.35mm 0; vertical-align: baseline; text-align: left; font-weight: 400; }
.params th { white-space: nowrap; width: 1%%; color: var(--accent); font-weight: 600; }
.params .eg { color: var(--soft); text-align: right; padding-right: 0; overflow-wrap: anywhere; max-width: 70mm; }
.hinweis { margin: 0 0 1.6mm; padding-left: 2.5mm; border-left: 1.6pt solid var(--line); color: #3b4350; font-size: 8.9pt; }
.example { background: var(--tint); border-radius: 1.2mm; padding: 1.8mm 2.6mm 2mm; }
.example .lbl { font-size: 7.4pt; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); font-weight: 700; margin-right: 2.5mm; }
.example .call code { font-weight: 600; overflow-wrap: anywhere; }
.result { border-collapse: collapse; margin: 1.3mm 0 0; }
.result td, .result th { padding: 0.25mm 4.5mm 0.25mm 0; vertical-align: baseline; text-align: left; overflow-wrap: anywhere; }
.result th { font-weight: 400; color: #36404d; white-space: nowrap; }
.result thead th { font-weight: 600; font-size: 8.2pt; color: var(--soft); border-bottom: 0.5pt solid var(--line); }
.result .ap, .value .ap { color: var(--soft); }
.value { margin: 1.1mm 0 0; overflow-wrap: anywhere; }
.arrow { color: var(--accent); margin-right: 1.5mm; }
.txt { font-style: italic; }
footer.colophon { margin-top: 8mm; color: var(--soft); font-size: 7.8pt; }

@media screen {
  body { max-width: 190mm; margin: 0 auto; padding: 8mm 10mm 16mm; }
  .mk { display: none; }
}
"""


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def code(text: str) -> str:
    return "<code>%s</code>" % esc(text)


def inline(text: str) -> str:
    parts = text.split("`")
    return "".join(code(p) if i % 2 else esc(p) for i, p in enumerate(parts))


def mark(kind: str, key: str, on: bool) -> str:
    return '<span class="mk">%s</span>' % (MARK % (kind + key)) if on else ""


def html_cell(c: dict) -> str:
    if c.get("string"):
        return '<span class="txt">%s</span>' % esc(c["exact"])
    return code(c["exact"]) + (' <span class="ap">≈ %s</span>' % code(c["approx"]) if c.get("approx") else "")


def html_result(result: dict) -> str:
    kind = result["kind"]
    arrow = '<span class="arrow">→</span>'
    if kind == "text":
        return '<div class="value">%s<span class="txt">%s</span></div>' % (arrow, esc(result["exact"]))
    if kind == "value":
        return '<div class="value">%s%s</div>' % (arrow, html_cell(result))
    if kind == "list":
        items = ", ".join(html_cell(c) for c in result["items"])
        return '<div class="value">%s<code>{</code>%s<code>}</code></div>' % (arrow, items)
    if kind == "table":
        rows = "".join("<tr><th>%s</th>%s</tr>" % (esc(r["label"]), "".join("<td>%s</td>" % html_cell(c) for c in r["values"]))
                       for r in result["rows"])
        return '<table class="result"><tbody>%s</tbody></table>' % rows
    head = ""
    if result.get("spalten"):
        head = "<thead><tr>%s</tr></thead>" % "".join("<th>%s</th>" % esc(t) for t in result["spalten"])
    rows = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % html_cell(c) for c in row) for row in result["cells"])
    return '<table class="result">%s<tbody>%s</tbody></table>' % (head, rows)


def html_function(f: dict, markers: bool) -> str:
    parts = ['<article class="fn" id="f-%s">%s' % (esc(f["name"]), mark("F", f["name"], markers)),
             '<div class="head"><h3>%s</h3></div>' % code(f["syntax"]),
             '<p class="kurz">%s</p>' % esc(f["kurz"])]
    if f["params"]:
        rows = "".join('<tr><th>%s</th><td>%s</td><td class="eg">z. B. %s</td></tr>' % (
            code(p["name"]), esc(p["text"]), code(p["example"])) for p in f["params"])
        parts.append('<table class="params"><tbody>%s</tbody></table>' % rows)
    if f.get("hinweis"):
        parts.append('<p class="hinweis">%s</p>' % esc(f["hinweis"]))
    parts.append('<div class="example"><div class="call"><span class="lbl">Beispiel</span>%s</div>%s</div>' % (
        code(f["example"]["call"]), html_result(f["example"]["result"])))
    parts.append("</article>")
    return "".join(parts)


def page_cell(pages: dict | None, key: str, fallback: str) -> str:
    if pages is None:
        return '<span class="pg">%s</span>' % esc(fallback)
    return '<span class="pg">%s</span>' % esc(pages.get(key, ""))


def html_document(catalog: dict, pages: dict | None = None, markers: bool = False) -> str:
    """The reference as one HTML page.  ``pages``: marker key -> page number (None: show group
    numbers instead); ``markers``: add the invisible page markers (first PDF run)."""
    groups = by_group(catalog)
    n = len(catalog["functions"])
    version = catalog["version"]
    out = ["<!DOCTYPE html>", '<html lang="de">', "<head>", '<meta charset="utf-8">',
           "<title>%s (Version %s)</title>" % (esc(TITLE), esc(version)),
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           "<style>%s</style>" % (CSS % {"version": esc(version).replace('"', "")}), "</head>", "<body>"]
    out.append('<header class="title"><div class="kicker">Funktionsbibliothek für Grafikrechner mit CAS</div>'
               "<h1>%s</h1>" % esc(TITLE) +
               '<div class="sub">Bibliothek mathe · Version %s · %d Funktionen in %d Gruppen</div></header>' % (
                   esc(version), n, len(groups)))
    out.append('<p class="note">%s</p>' % esc(EMULATOR_NOTE))
    out.append('<h2 class="plain">So lesen Sie diese Referenz</h2><dl class="howto">%s</dl>' % "".join(
        "<dt>%s</dt><dd>%s</dd>" % (esc(h), inline(t)) for h, t in intro_points()))
    index_head = "Funktion · Gruppe · Seite" if pages is not None else "Funktion · Gruppe"
    out.append('<section class="toc-wrap"><h2 class="plain">Inhalt</h2><ol class="toc">')
    for g, funcs in groups:
        out.append('<li><span class="nr">%d</span><span class="t"><a href="#g%d">%s</a> <span class="cnt">(%d)</span></span>'
                   '<span class="dots"></span>%s</li>' % (
                       g["id"], g["id"], esc(g["title"]), len(funcs), page_cell(pages, "G%d" % g["id"], "")))
    out.append('<li><span class="nr"></span><a href="#index">Alphabetisches Verzeichnis</a><span class="dots"></span>%s</li>'
               % page_cell(pages, "I", ""))
    out.append("</ol></section>")
    for g, funcs in groups:
        out.append('<section class="group" id="g%d">%s<h2><span class="nr">%d</span><span>%s</span></h2>' % (
            g["id"], mark("G", str(g["id"]), markers), g["id"], esc(g["title"])))
        out.append('<p class="count">%d Funktion%s · am Rechner: <code>kapitel(%d)</code></p>' % (
            len(funcs), "" if len(funcs) == 1 else "en", g["id"]))
        out += [html_function(f, markers) for f in funcs]
        out.append("</section>")
    out.append('<section class="index-wrap" id="index">%s<h2 class="plain">Alphabetisches Verzeichnis</h2>' % mark("I", "", markers))
    out.append('<p class="count">%s</p><ul class="index">' % index_head)
    for f in sorted(catalog["functions"], key=lambda f: f["name"]):
        out.append('<li><a href="#f-%s"><code>%s</code></a><span class="dots"></span><span class="grp">Gr. %d</span>%s</li>' % (
            esc(f["name"]), esc(f["name"]), f["group"], page_cell(pages, "F" + f["name"], "")))
    out.append("</ul>")
    out.append('<footer class="colophon">Erzeugt aus den Quelltexten der Bibliothek (tools/build.py).</footer></section>')
    out += ["</body>", "</html>"]
    return "\n".join(out) + "\n"


# -------------------------------------------------------------------------- PDF
def chrome_pdf(chrome: str, html_file: Path, pdf_file: Path, timeout: int = 300) -> None:
    pdf_file.parent.mkdir(parents=True, exist_ok=True)
    if pdf_file.exists():
        pdf_file.unlink()
    with tempfile.TemporaryDirectory(prefix="mathe-chrome-") as profile:
        cmd = [chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-extensions", "--no-first-run",
               "--user-data-dir=" + profile, "--print-to-pdf=" + str(pdf_file), "--no-pdf-header-footer",
               html_file.resolve().as_uri()]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, preexec_fn=unlimited_child)
        except subprocess.TimeoutExpired:
            raise BuildError("Chrome did not finish printing %s within %d s" % (html_file, timeout)) from None
    if res.returncode != 0 or not pdf_file.exists() or pdf_file.stat().st_size < 1000:
        raise BuildError("Chrome could not print %s to PDF (exit code %d)" % (html_file, res.returncode),
                         (res.stderr or res.stdout).strip().split("\n")[-8:])


def pdf_pages(pdf_file: Path) -> list[str] | None:
    """Text of every page (``pdftotext -raw``), or None when the tool is missing."""
    tool = shutil.which("pdftotext")
    if not tool:
        return None
    res = subprocess.run([tool, "-raw", "-enc", "UTF-8", str(pdf_file), "-"], capture_output=True)
    if res.returncode != 0:
        return None
    pages = res.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def marker_pages(pages: list[str]) -> dict[str, str]:
    """marker key ("G21", "Fzinseszins", "I") -> page number as text (first occurrence)."""
    found: dict[str, str] = {}
    for no, text in enumerate(pages, 1):
        for kind, key in _MARK_RE.findall(text):
            found.setdefault(kind + key, str(no))
    return found


def expected_markers(catalog: dict) -> list[str]:
    return (["G%d" % g["id"] for g, _ in by_group(catalog)] + ["F" + f["name"] for f in catalog["functions"]] + ["I"])


def build_docs(catalog: dict, docs_dir: Path, pdf_file: Path, report: Report, make_pdf: bool = True) -> None:
    """Step 8.  Writes FUNKTIONEN.md and funktionen.html into ``docs_dir`` and the PDF to ``pdf_file``."""
    md_file, html_file = docs_dir / "FUNKTIONEN.md", docs_dir / "funktionen.html"
    write_text(md_file, markdown(catalog))
    report.info("%s: %d bytes" % (md_file, md_file.stat().st_size))
    if not make_pdf:
        write_text(html_file, html_document(catalog))
        report.warn("--no-pdf: %s written without page numbers, no PDF" % html_file)
        return
    chrome = find_chrome()
    if chrome is None:
        raise BuildError("Google Chrome / Chromium not found for the PDF step",
                         ["set the environment variable CHROME to the browser binary, or use --no-pdf (development)"])
    pages = None
    with tempfile.TemporaryDirectory(prefix="mathe-doc-") as tmp:
        probe_html, probe_pdf = Path(tmp) / "probe.html", Path(tmp) / "probe.pdf"
        write_text(probe_html, html_document(catalog, pages={}, markers=True))
        chrome_pdf(chrome, probe_html, probe_pdf)
        texts = pdf_pages(probe_pdf)
        if texts is None:
            report.warn("pdftotext not found: the contents and the index show group numbers instead of page numbers")
        else:
            found = marker_pages(texts)
            missing = [m for m in expected_markers(catalog) if m not in found]
            if missing:
                report.warn("page numbers: %d marker(s) not found in the first PDF run (e.g. %s); "
                            "the lists show group numbers instead" % (len(missing), missing[0]))
            else:
                pages = found
                first_run = len(texts)
    write_text(html_file, html_document(catalog, pages=pages))
    chrome_pdf(chrome, html_file, pdf_file)
    final = pdf_pages(pdf_file)
    n_pages = len(final) if final is not None else None
    if pages is not None and n_pages is not None and n_pages != first_run:
        raise BuildError("the page breaks moved between the two PDF runs (%d and %d pages); the page numbers in "
                         "the contents would be wrong" % (first_run, n_pages))
    if final is not None and any(_MARK_RE.search(t) for t in final):
        raise BuildError("page markers are visible in the final PDF")
    report.info("%s: %d bytes" % (html_file, html_file.stat().st_size))
    report.info("%s: %s, %d bytes (%s)" % (
        pdf_file, "%d pages" % n_pages if n_pages is not None else "page count unknown", pdf_file.stat().st_size,
        "contents and index with page numbers" if pages is not None else "without page numbers"))
    report.put("pdf_pages", n_pages)
