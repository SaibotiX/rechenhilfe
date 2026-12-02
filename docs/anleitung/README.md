# User guide – source and build

This folder produces the German user guide: `ANLEITUNG.pdf` (written to the repository root; a build
output, not committed) and `ANLEITUNG.md` (here, committed). Only `anleitung.html` (+ `anleitung.css`)
is edited by hand; the PDF and the Markdown are always regenerated.

| File | Purpose |
|---|---|
| `anleitung.html`, `anleitung.css` | source: content and print layout (A4, Chrome) |
| `img/*.png`, `img/shots.json` | screenshots of the app from the PC harness, created by `make_shots.py` |
| `build_pdf.sh` → `build_guide.py` | build: fill in values, PDF with page numbers in the table of contents, Markdown, checks |
| `html2md.py` | HTML → Markdown (knows exactly the building blocks below) |
| `linux-usb-regel.sh` | the same udev commands as in section 2.2 of the guide, as a file in case copying from the PDF fails |
| `ANLEITUNG.md` | generated – do not edit by hand |

## Building

```bash
docs/anleitung/build_pdf.sh               # PDF + Markdown (about 15 s)
docs/anleitung/build_pdf.sh --nur-md      # Markdown only (no Chrome needed)
docs/anleitung/build_pdf.sh --vorschau    # additionally every page as PNG in build/anleitung/seiten/
docs/anleitung/build_pdf.sh --bilder      # regenerate all screenshots first
docs/anleitung/build_pdf.sh --release     # for a release: aborts while anything under "Stand" is missing
python -m pytest -q tests/test_anleitung.py -p no:cacheprovider
```

Needs Google Chrome (or `CHROME=/path/to/chromium`), `pdftotext`/`pdftoppm` (poppler-utils) and
Python 3. `build_pdf.sh` uses `$PYTHON` if set, otherwise the project's `.venv` if present,
otherwise `python3`.

* **Screenshots:** if `build/mathe.lua` (the finished script with the whole library) exists and is newer
  than `img/shots.json`, the build regenerates the screenshots automatically – then with the real
  library, and the box "Zu den Bildern in dieser Ausgabe" (between `<!--probe-->` and `<!--/probe-->`)
  is dropped. Otherwise the screenshots come from the sample file: the harness's five example functions,
  each replaced by its real version from `src/basic` (`REAL` in `make_shots.py`), plus `dreieck`. The two
  screenshots with self-test errors are always staged.
* **State ("Stand"):** `build_guide.py` counts per function (`src/basic/<package>/<name>.bas`) whether it
  has test vectors (`tests/vectors/<package>.json`) and a second check (`<package>.verify.json`), and
  whether `FUNKTIONEN.pdf` exists in the repository root. Blocks `<!--wenn:NAME-->…<!--/wenn:NAME-->`
  (or `<!--wenn:!NAME-->…<!--/wenn:!NAME-->`) with NAME = `sollwerte`, `zweitgeprueft`, `geprueft`
  (both) or `funktionen_pdf` appear only when the state matches (chapter 9, references to
  FUNKTIONEN.pdf). Whatever is missing is reported by the build as "STILL OPEN"; `--release` then aborts.
* **Values:** `data-fill="nfuncs"` = number of functions from `build/catalog.json` (without the generated
  helper functions; if the file is missing: "rund 280"), `stand` = month/year (+ library version),
  `probe_funcs`/`probe_tests` from `img/shots.json`, `vektoren`/`zweitpruefung` = "n von m" functions.
* **Page numbers:** a first Chrome pass with invisible markers (`.tocmark`) in every heading that the
  table of contents lists (`data-for="id"`); `pdftotext` reads the pages; a second pass confirms them;
  the last pass without markers is the PDF.
* After every build, look at the pages (`--vorschau`): no heading alone at the bottom of a page, no cut-off
  code lines, no tables running over the margin.

## Building blocks in anleitung.html

| Block | Meaning | Markdown |
|---|---|---|
| `<kbd>ctrl</kbd>` | key as printed on the calculator (`⌂on`, `doc▾`, `⇧shift`, `Katalog`, `?!▸`, `(−)`, `▴▾◂▸`, `Klick`) | `[ctrl]` |
| `<kbd class="pc">Strg</kbd>+<kbd class="pc">V</kbd>` | key of the PC keyboard (drawn flat); "+" = at the same time | `[Strg]+[V]` |
| `<span class="ui" data-label="zinseszins">Kn</span>` | row name from a function's result table; the test checks that it appears like this in the function's `.bas` file | `**Kn**` |
| `<span class="ui">…</span>` | text exactly as shown on the screen | `**…**` |
| `<code>`, `<pre class="term">` (terminal), `<pre class="calc">` (calculator) | to be typed | code |
| `<ol class="steps">` with `p.do`, `p.see` ("Du siehst"), `p.else` ("Sonst") | one step = one action, then what the user should see and what to do otherwise | numbered list |
| `<aside class="box …">` (tipp, achtung, anders, info) + `<h4>` | boxes "Tipp", "Achtung", "Wenn es anders aussieht", info | block quote |
| `<span class="tag …">` (official, community, untested) | rating of a route: official / community tool / untested | italics |
| `<div class="shots">` + `<figure class="shot">` + `<span class="pc">Darstellung am PC nachgebildet</span>` | screenshot from the harness (only real harness images, never drawn ones) | image + caption |

## Rules for content changes

* **No key, no menu name, no tool behaviour without a source.** Sources are the device's handbooks and
  reference guide, and the documentation and code of the transfer tools. Anything without a source is
  called out as such in the text; where sources disagree, both ways are given.
* **Neutral wording.** No manufacturer, product or model names. The two device generations are named by
  operating-system version: "Rechner der 1. Generation (Betriebssystem bis 4.5)" and "Rechner der
  2. Generation (Betriebssystem 5 oder 6)". The manufacturer's tools are "die Computer-Software des
  Herstellers" and "die Web-Anwendung des Herstellers". Cite sources generically ("laut Handbuch",
  "laut Referenzhandbuch"), never by title. The free Linux tools TiLP (`tilp2`) and WebTILP
  (`https://web.tilp.info`) are named because users have to install or open them.
* App texts (titles, messages) are quoted verbatim from `src/lua/app.lua` (`TXT` table; with
  `ASCII_UI = true` the dash is a `-` and the ellipsis `...`). `tests/test_anleitung.py` checks the most
  important ones.
* Third-party user interfaces:
  * WebTILP: labels from the site's `app.bundle.js` (English) and `i18n/de.json` (German); the site
    follows Chrome's language.
  * TiLP: package `tilp2` 1.19, German texts from `tilp2.mo`, menu entry "TILP" from the `.desktop` file.
  * File manager: "Open in Terminal" / "Im Terminal öffnen".
  * The manufacturer's computer software and web app: labels from their handbooks.
* German umlauts as real characters; address the reader with "du"; numbers with a unit use a
  non-breaking space (`6&nbsp;%`).
* Terms: "Kapitel" are only the chapters of this guide; the groups in the main menu of the file are
  called "Menü-Kapitel". "Projektordner" = the project folder on the user's PC, where the build puts `mathe.tns` (introduced in 1.1).
* Do not retell function results row by row; name the row the user is looking for and describe extra
  rows in general; mark every quoted row name with `data-label`.
* Never maintain HTML and Markdown separately: after every change run `build_pdf.sh` (or
  `build_pdf.sh --nur-md`), otherwise the test `test_markdown_aktuell` fails.
