"""Checks of the user guide (docs/anleitung), without Chrome:

* every image exists, every link in the document has a target, every target of the
  table of contents has a page-number slot;
* ANLEITUNG.md is generated from the current anleitung.html (otherwise: run build_pdf.sh --nur-md);
* the udev rule in the text and in linux-usb-regel.sh are identical;
* app screen texts quoted by the guide appear like this in src/lua/app.lua;
* result rows named by the guide (data-label="name") appear like this in the function's .bas file,
  and every function the guide names exists in src/basic;
* state blocks (<!--wenn:...-->) are shown and hidden correctly depending on the project state;
* the HTML->Markdown converter handles the building blocks correctly.
"""
from __future__ import annotations

import html as htmllib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "docs" / "anleitung"
sys.path.insert(0, str(GUIDE))

import build_guide  # noqa: E402
import html2md  # noqa: E402

HTML = (GUIDE / "anleitung.html").read_text(encoding="utf-8")


def test_bilder_und_verweise():
    build_guide.check_sources(HTML)          # raises on a missing image / dead link
    for ident in build_guide.toc_targets(HTML):
        assert re.search(r'\sid="%s"' % ident, HTML), ident


def test_bilder_stammen_aus_dem_harness():
    info = build_guide.shots_info()
    used = set(re.findall(r'<img[^>]*\ssrc="img/([^"]+)"', HTML))
    assert used <= set(info.get("bilder", [])), sorted(used - set(info.get("bilder", [])))


def test_jedes_bild_ist_als_nachbildung_beschriftet():
    for fig in re.findall(r'<figure class="shot">.*?</figure>', HTML, flags=re.S):
        assert "Darstellung am PC nachgebildet" in fig, fig[:120]


def _without_stand(md: str) -> str:
    return re.sub(r"^Stand: .*$", "Stand: …", md, flags=re.M)


def test_markdown_aktuell():
    md_file = GUIDE / "ANLEITUNG.md"
    if not md_file.exists():
        pytest.skip("ANLEITUNG.md not generated yet (docs/anleitung/build_pdf.sh --nur-md)")
    fresh = html2md.convert(build_guide.prepare(HTML, build_guide.facts(), base=False))
    assert _without_stand(fresh) == _without_stand(md_file.read_text(encoding="utf-8")), \
        "ANLEITUNG.md is stale - run docs/anleitung/build_pdf.sh --nur-md"


def _rule_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines()
            if line.strip().startswith(("SUBSYSTEM", "sudo ", "# Rechner"))]


def test_udev_regel_gleich_in_text_und_skript():
    pre = re.search(r'<pre class="term">(sudo tee /etc/udev.*?)</pre>', HTML, flags=re.S)
    assert pre, "udev block missing in the guide"
    in_text = _rule_lines(htmllib.unescape(pre.group(1)))
    in_script = _rule_lines((GUIDE / "linux-usb-regel.sh").read_text(encoding="utf-8"))
    assert in_text == in_script
    assert any("e012" in x for x in in_text) and any("e022" in x for x in in_text)


def _app_texts() -> str:
    lua = (ROOT / "src" / "lua" / "app.lua").read_text(encoding="utf-8")
    umap = {"ae": "ä", "oe": "ö", "ue": "ü", "Ae": "Ä", "Oe": "Ö", "Ue": "Ü", "ss": "ß",
            "dots": "...", "dash": "-", "dot": "|", "approx": "~"}
    return re.sub(r"\{(\w+)\}", lambda m: umap.get(m.group(1), m.group(0)), lua)


@pytest.mark.parametrize("text", [
    "MATHE - Einrichtung", "MATHE - Selbsttest", "MATHE - fertig eingerichtet", "MATHE - bitte lesen",
    "MATHE - Hauptmenü", "MATHE - Programmfehler", "Einen Moment ...", "Willkommen!",
    "Bitte warten, nichts drücken.", "Bitte enter immer wieder drücken, bis der Balken voll ist.",
    "Jetzt speichern: ctrl + S", "Selbsttest / Installation", "Letzten Bericht anzeigen", "Neu installieren",
    "Selbsttest starten", "Alles neu installieren?", "Bericht kopiert", "Aufruf kopiert", "Rechne ...",
    "Die Installation hat nicht funktioniert.", "Fehler bei der Installation", "esc = abbrechen",
    "Feld %s: Punkt statt Komma verwenden (0.5)", "Liste in { } schreiben",
    "Achtung: x hat einen Wert. Erst x löschen (DelVar x), dann den Selbsttest wiederholen.",
    "Hinweis: Auf diesem Gerät sind die Funktionen nur in diesem Dokument nutzbar (kein LibPub).",
    "Achtung: ohne LibPub nur in diesem Dokument nutzbar.",
    "Zu wenige Argumente", "Zu viele Argumente", "Fehler %d: %s", "x hat einen Wert", "Aufruf: ",
])
def test_bildschirmtexte_stehen_in_der_app(text):
    assert text in _app_texts()


BASIC_SRC = ROOT / "src" / "basic"
# names in <code> that are not library functions
NICHT_BIBLIOTHEK = {"cos", "exp", "sin", "sqrt", "x", "mathe", "name", "lsusb", "tilp", "tilp2", "zins",
                    "hilfe", "kapitel", "suche", "ueber"}        # the build generates the last four


def _bas(name: str) -> Path | None:
    hits = sorted(BASIC_SRC.glob("*/%s.bas" % name))
    return hits[0] if hits else None


def test_ergebniszeilen_wie_in_der_bibliothek():
    """Row names that the guide quotes from a result table appear like this in the function."""
    found = re.findall(r'<span class="ui" data-label="(\w+)">(.*?)</span>', HTML)
    assert found, "no result rows with data-label in the guide"
    for name, label in found:
        bas = _bas(name)
        assert bas is not None, "function %s missing in src/basic" % name
        assert '"%s"' % htmllib.unescape(label) in bas.read_text(encoding="utf-8"), \
            "row \"%s\" is not in %s - update section 4 of the guide" % (label, bas.relative_to(ROOT))


def test_genannte_funktionen_gibt_es():
    calls = set(re.findall(r'(?:<code>|<pre class="calc">|\\|m\.)([a-z][a-z0-9]*)\(', HTML))
    bare = set(re.findall(r'<code>([a-z][a-z0-9]{3,})</code>', HTML))
    names = sorted((calls | bare) - NICHT_BIBLIOTHEK)
    assert "zinseszins" in names and "iststammfkt" in names
    missing = [n for n in names if _bas(n) is None]
    assert not missing, "named in the guide but not in src/basic: %s" % ", ".join(missing)


def test_stand_bloecke():
    html = ("<body><p>A<!--wenn:geprueft-->B<!--/wenn:geprueft--><!--wenn:!geprueft-->C<!--/wenn:!geprueft-->"
            "<!--wenn:funktionen_pdf-->D<!--/wenn:funktionen_pdf--></p></body>")
    base = {"probe": True, "fill": {}}
    out = build_guide.prepare(html, {**base, "flags": {"geprueft": True, "funktionen_pdf": False}}, base=False)
    assert ">AB</p>" in out
    out = build_guide.prepare(html, {**base, "flags": {"geprueft": False, "funktionen_pdf": True}}, base=False)
    assert ">ACD</p>" in out
    with pytest.raises(build_guide.Fehler):
        build_guide.prepare("<!--wenn:gibtsnicht-->x<!--/wenn:gibtsnicht-->", {**base, "flags": {}}, base=False)


def test_stand_passt_zum_projekt():
    """What chapter 9 claims as done must be supported by the project state."""
    z = build_guide.zustand()
    out = build_guide.prepare(HTML, build_guide.facts(), base=False)
    if not z["sollwerte"]:
        assert "Für jede Funktion gibt es Prüfaufgaben" not in out
    if not z["zweitgeprueft"]:
        assert "Jede Funktion wurde zusätzlich" not in out
    if not z["funktionen_pdf"]:
        assert "FUNKTIONEN.pdf" not in out


def test_umwandler_bausteine():
    snippet = """<body>
<h2 id="z"><span class="num">4.2</span>Beispiel</h2>
<ol class="steps">
  <li><p class="do">Drücke <kbd>ctrl</kbd> <kbd>S</kbd>.</p>
      <p class="see"><b>Du siehst</b> die Seite <span class="ui">MATHE - Hauptmenü</span>.</p>
      <p class="else"><b>Sonst</b> Nimm <b>nicht</b> den Punkt <code>a*b</code>.</p></li>
</ol>
<aside class="box achtung"><h4>Voraussetzungen</h4><p>Erst speichern.</p></aside>
<table><thead><tr><th>A</th><th>B</th></tr></thead><tbody><tr><td>10<sup>18</sup></td><td>q<sub>1</sub> | B<sub>vor</sub></td></tr></tbody></table>
<p class="tags"><span class="tag official">offiziell</span><span class="tag untested">ungetestet</span></p>
</body>"""
    md = html2md.convert(snippet)
    assert '<a id="z"></a>' in md and "## 4.2 Beispiel" in md
    assert "1. Drücke [ctrl] [S]." in md
    assert "**Du siehst:** die Seite **MATHE - Hauptmenü**." in md
    assert "**Sonst:** Nimm **nicht** den Punkt `a*b`." in md
    assert "> **Achtung – Voraussetzungen**" in md
    assert "| 10¹⁸ | q₁ \\| B\\_vor |" in md
    assert "*Einstufung: offiziell · ungetestet*" in md
