# rechenhilfe

A German-language library of about 280 maths functions with a menu app, packed into one document file (`mathe.tns`) for a graphing calculator with a computer algebra system. It comes with a PC emulator, a build, tests and a user guide; the functions, menus and guide are in German.

## What it does

- Functions for school mathematics and introductory higher mathematics: sets and units, algebra, plane and solid geometry, trigonometry, complex numbers, vectors, lines, matrices, sequences and series, growth and decay, derivatives and integrals, differential equations, statistics, probability, regression, financial mathematics, investment appraisal, cost theory and basic technical formulas. They are meant for checking results calculated by hand.
- One rule everywhere: the quantity you are looking for is entered as `x`, for example `zinseszins(2000,0.06,6,x)`. Most functions return a small table with labelled results and the formula's other quantities.
- `mathe.tns` runs on [TI-Nspire](https://education.ti.com) CX CAS and CX II CAS handhelds (operating system 4.5, 5.x or 6.x). This is an unofficial project, not affiliated with or endorsed by the manufacturer.
- The document contains a menu app written in Lua. On first opening it installs every function into the document and the calculator's library, runs a self-test on the device and then offers German menus with input forms and result tables. The functions can also be typed on a calculator page or used from any document through the library (`mathe\name(...)`).
- Each function is one Basic source file in `src/basic/<package>/<name>.bas`, written in a small, conservative subset of the calculator's Basic language (`src/CONVENTIONS.md`); `src/CATALOG.md` lists all functions.
- Nothing has run on a real calculator yet. Everything is tested on a PC: a Python emulator of the Basic subset with a linter (`tools/emulator/`), about 7000 test vectors whose expected values are computed independently (`tests/vectors/`), a harness that runs the Lua app against the emulator (`tools/lua_harness/`) and an end-to-end check in the build. The self-test inside the app is the first check on a device.
- The build (`tools/build.py`) checks the library, runs all vectors, generates the help functions `hilfe()`, `kapitel(n)`, `suche("text")` and `ueber()`, packs `mathe.tns` with [Luna](https://github.com/ndless-nspire/Luna) and writes the German function reference `FUNKTIONEN.pdf`. The German user guide `ANLEITUNG.pdf` is built from `docs/anleitung/`; its Markdown version is [docs/anleitung/ANLEITUNG.md](docs/anleitung/ANLEITUNG.md). The document format is described in [docs/FILE_FORMAT.md](docs/FILE_FORMAT.md), the tools in [tools/README.md](tools/README.md).

## Requirements

- A handheld as above and a computer with a transfer program. The guide (chapter 2) describes the manufacturer's computer software for Windows and macOS and the free programs [TiLP](https://github.com/debrouxl/tilp_and_gfm) and [WebTILP](https://web.tilp.info) for Linux.
- To build: Linux, Python 3.12 or later with the packages in `tools/requirements.txt`, and Google Chrome or [Chromium](https://github.com/chromium/chromium) for the PDFs. `pdftotext` (poppler-utils) is optional and adds page numbers to the contents and index of `FUNKTIONEN.pdf`.
- Once, for the toolchain: git, make, a C compiler, tar, sha256sum, curl or wget and network access. `tools/get_tools.sh` downloads Luna (pinned commit), [zlib](https://github.com/madler/zlib) 1.3.1 and Lua 5.1.5, checks their SHA-256 sums and builds `luna`, `luac` and `lua` into `tools/bin/` without root rights.

## Install

```sh
git clone https://github.com/SaibotiX/rechenhilfe.git && cd rechenhilfe
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements.txt
tools/get_tools.sh
```

## Usage

Build the files for the calculator and the PDFs (from the project folder):

```sh
.venv/bin/python tools/build.py          # checks the library, writes mathe.tns and FUNKTIONEN.pdf
docs/anleitung/build_pdf.sh              # writes ANLEITUNG.pdf
```

The release build runs every vector and takes several minutes. It writes `mathe.tns`, `FUNKTIONEN.pdf` and `dist/` (all definitions as text, `dist/mathe_definitionen.txt`, and one file per function in `dist/einzeln/`) only after every step has passed. `tools/README.md` describes development builds (`--only`, `--skip-vectors`, `--no-pdf`).

Then follow `ANLEITUNG.pdf`: copy `mathe.tns` to the handheld (into the `MyLib` folder to use the functions in every document), open it once and let it install and test itself.

A development build skips the vectors and writes `mathe.tns` and `FUNKTIONEN.pdf` (version suffix `-dev`) below `build/dev/` without touching the release files:

```sh
.venv/bin/python tools/build.py --skip-vectors
```

Run the tests:

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider tests tools/lua_harness/tests tools/buildlib/tests
```

Tests that need `luna`, `luac` or Chrome are skipped with a message when the tool is missing.

## Configuration

Environment variables read by the build scripts:

| Variable | Default | Meaning |
| --- | --- | --- |
| `LUNA` | `tools/bin/luna` | Luna binary, used when `tools/bin/luna` does not exist |
| `LUAC` | `tools/bin/luac` | Lua 5.1 compiler for the syntax check, used when `tools/bin/luac` does not exist |
| `CHROME` | the first of `google-chrome`, `google-chrome-stable`, `chromium`, `chromium-browser` that exists | Chrome or Chromium binary for the PDFs |
| `MATHE_TOOLS_WORK` | `tools/bin` | parent folder of the temporary build folder of `tools/get_tools.sh` |

Library version, vector files, output folder and the number of worker processes are options of `tools/build.py` (`--help`).

## Third-party

| Name | Link | License |
| --- | --- | --- |
| Chromium (or Google Chrome), headless, for the PDFs | https://github.com/chromium/chromium | BSD-3-Clause; Google Chrome: Proprietary (terms: https://www.google.com/chrome/terms/) |
| lupa | https://github.com/scoder/lupa | MIT |
| Luna | https://github.com/ndless-nspire/Luna | MPL-1.1 |
| mpmath | https://github.com/mpmath/mpmath | BSD-3-Clause |
| NumPy | https://github.com/numpy/numpy | BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0 |
| Pillow | https://github.com/python-pillow/Pillow | MIT-CMU |
| pytest | https://github.com/pytest-dev/pytest | MIT |
| SciPy | https://github.com/scipy/scipy | BSD-3-Clause |
| SymPy | https://github.com/sympy/sympy | BSD-3-Clause AND MIT |
| TI-Nspire CX CAS and CX II CAS handhelds (operating system, Lua scripting interface, `.tns` document format) | https://education.ti.com | Proprietary (terms: https://education.ti.com/en/product-resources/eula/osapps-nspire) |
| TiLP | https://github.com/debrouxl/tilp_and_gfm | GPL-2.0-or-later |
| WebTILP | https://web.tilp.info | No license published |
| zlib | https://github.com/madler/zlib | Zlib |

## AI-generated

Every line of code in this repository, except the third-party components listed above, was generated by AI.

## Disclaimer

This project is not maintained. Issues, pull requests and questions will not be answered, and no updates are planned.
It is provided as is, without warranty of any kind. You use it entirely at your own risk and are solely responsible for how you use it, including compliance with all laws, terms of service and licenses that apply to you. SaibotiX accepts no liability for any damage, loss or legal consequence arising from its use.
Names of third-party projects, products and services are used only to identify them. This project is not affiliated with or endorsed by any of them.

## License

MIT, see [LICENSE](LICENSE). Third-party components keep their own licenses as listed above.
