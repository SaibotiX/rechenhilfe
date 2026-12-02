"""Step 8: FUNKTIONEN.md, funktionen.html and FUNKTIONEN.pdf (headless Chrome)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from buildlib import catalog, docgen

from .conftest import VERSION, needs_chrome, quiet


@pytest.fixture(scope="module")
def cat(help_lib):
    return catalog.build_catalog(help_lib.lib, VERSION, quiet())


def test_markdown(cat):
    md = docgen.markdown(cat)
    assert md.startswith("# mathe – Funktionsreferenz")
    assert "Version %s" % VERSION in md
    assert "## Inhalt" in md and "## Alphabetisches Verzeichnis" in md
    # grouped by group, in group order
    heads = re.findall(r"^## (\d+) ", md, re.M)
    assert heads == [str(g) for g in sorted({f["group"] for f in cat["functions"]})]
    assert "## 21 Finanzmathematik" in md
    for f in cat["functions"]:
        assert "### `%s`" % f["syntax"] in md
    z = md[md.index("### `zinseszins(K0,i,n,Kn)`"):]
    z = z[:z.index("\n## ")]
    assert "| `K0` | Anfangskapital | `2000` |" in z
    assert "**Beispiel:** `zinseszins(2000,0.06,6,x)`" in z
    assert "| Kn | `2837.038225` |" in z
    index = md[md.index("## Alphabetisches Verzeichnis"):]
    names = re.findall(r"^\| \[`[^`]+`\]\(#([a-z0-9]+)\)", index, re.M)
    assert names == sorted(f["name"] for f in cat["functions"])


def test_html_without_page_numbers(cat, tmp_path):
    report = quiet()
    docgen.build_docs(cat, tmp_path / "docs", tmp_path / "FUNKTIONEN.pdf", report, make_pdf=False)
    html = (tmp_path / "docs" / "funktionen.html").read_text(encoding="utf-8")
    assert '<html lang="de">' in html and "@page" in html and "size: A4" in html
    assert html.count('<article class="fn"') == len(cat["functions"])
    assert 'class="toc"' in html and 'class="index"' in html
    assert "@@" not in html                                         # no page markers
    assert not (tmp_path / "FUNKTIONEN.pdf").exists()
    assert any("--no-pdf" in w for w in report.warnings)
    assert (tmp_path / "docs" / "FUNKTIONEN.md").exists()


@needs_chrome
@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler-utils) not installed")
def test_pdf_page_numbers_point_to_the_right_pages(sample_build):
    assert sample_build.code == 0, sample_build.log
    pdf = sample_build.out / "FUNKTIONEN.pdf"
    html = (sample_build.out / "docs" / "funktionen.html").read_text(encoding="utf-8")
    text = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(pdf), "-"], capture_output=True,
                          check=True).stdout.decode("utf-8")
    pages = text.split("\f")
    assert not any("@@" in p for p in pages)
    cat = json.loads((sample_build.build / "catalog.json").read_text(encoding="utf-8"))
    index = dict(re.findall(r'<a href="#f-([a-z0-9]+)"><code>[^<]+</code></a><span class="dots"></span>'
                            r'<span class="grp">Gr\. \d+</span><span class="pg">(\d+)</span>', html))
    assert sorted(index) == sorted(f["name"] for f in cat["functions"])
    for f in cat["functions"]:
        # the page that shows the heading and the description (the introduction mentions hilfe() too)
        page = next(i for i, p in enumerate(pages, 1) if f["syntax"] in p and f["kurz"][:25] in p)
        assert int(index[f["name"]]) == page, f["name"]
    toc = re.findall(r'<a href="#g(\d+)">[^<]+</a> <span class="cnt">\(\d+\)</span></span><span class="dots"></span>'
                     r'<span class="pg">(\d+)</span>', html)
    assert [int(g) for g, _ in toc] == sorted({f["group"] for f in cat["functions"]})
    assert all(int(p) >= 1 for _, p in toc)
