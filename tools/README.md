# tools/ – emulator, app harness and build pipeline of `mathe.tns`

Everything here runs on a Linux PC. **Nothing here has run on a real device**: "passed"
always means "passed in the PC emulator / the PC harness". How `mathe.tns` is put together
and what is inside it is described in `docs/FILE_FORMAT.md`.

| Folder / file | What it is |
|---|---|
| `emulator/` | strict emulator of the calculator's Basic language, linter, vector runner (`emulator/README.md`) |
| `lua_harness/` | runs `src/lua/app.lua` on the PC (lupa) against the emulator, renders screenshots |
| `appdata.py` | generator of the app's Lua `DATA` block |
| `build.py`, `buildlib/` | the build pipeline (described below), tests in `buildlib/tests/` |
| `get_tools.sh` | fetches and builds Luna, zlib and Lua 5.1 into `tools/bin/` |

## Setup (once)

Python 3.12 in a virtual environment, which may live anywhere, e.g. `python3 -m venv .venv`
in the project folder (`.venv/` is git-ignored). Below, `$PY` stands for that environment's
Python (`PY=.venv/bin/python`).

```sh
python3 -m venv .venv
PY=.venv/bin/python
$PY -m pip install -r tools/requirements.txt
#   no pip in the system Python?  python3 -m venv --without-pip .venv, then bootstrap pip
#   with https://bootstrap.pypa.io/get-pip.py and install the requirements
tools/get_tools.sh                          # needs git, make, gcc, tar, curl or wget; no sudo
```

`get_tools.sh` clones Luna (pinned commit, repository in `LUNA_REPO`), downloads
zlib 1.3.1 (zlib.net/fossils) and lua-5.1.5 (lua.org), checks their SHA-256 sums and
builds `tools/bin/luna`, `tools/bin/luac` and `tools/bin/lua` (`--force` rebuilds), together
with the upstream license files (`LICENSE.luna`, `LICENSE.zlib`, `COPYRIGHT.lua`), in a fresh
temporary folder `tools/bin/.build.XXXXXX` (or below the folder named by `MATHE_TOOLS_WORK`)
that is deleted again afterwards – an existing folder is never emptied. The build
looks for `luna`/`luac` in `tools/bin/` first, then in the environment variables `LUNA` /
`LUAC`. The PDF step needs Google Chrome or Chromium (`/usr/bin/google-chrome`, or set
`CHROME`); `pdftotext` (poppler-utils) is optional and only puts page numbers into the
contents and the index of `FUNKTIONEN.pdf`.

Run pip and pytest as `$PY -m pip` / `$PY -m pytest`, not through the scripts in the
environment's `bin/` folder (a copied environment keeps stale shebangs there).

## Tests

```sh
$PY -m pytest -q -p no:cacheprovider tests                       # emulator + linter
$PY -m pytest -q -p no:cacheprovider tools/lua_harness/tests     # Lua app
$PY -m pytest -q -p no:cacheprovider tools/buildlib/tests        # build pipeline (~1 min)
```

The build tests use the stable sample library `tests/samples/` (5 functions). Tests that
need Luna/luac or Chrome are skipped with a message when the tool is missing.

## Build

```sh
$PY tools/build.py                                   # release: src/basic + tests/vectors
$PY tools/build.py --src tests/samples --vectors tests/samples/samples.json --out <output-folder>
$PY tools/build.py --only p05_komplex_vektoren --skip-vectors   # development build
```

`--out` names the folder that receives `build/`, `dist/`, `docs/` and the final files
(default: the project folder); for a trial build choose a folder outside the repository.

Steps (console report in English; any problem ends the build with exit code 1):

1. load + lint every `.bas` (`src/CONVENTIONS.md`): unique names, file name = function name, name in
   `emulator/catalog_names.txt`, group id (ASCII digits) in `src/meta/groups.json`,
   `beispiel` = the call built from the example values, and `beispiel` evaluates without
   error; every label table is written exactly as `Return ["label",value;…]` (the only form
   the list-form rewrite recognises – `return [`, `Return[` are refused here, not in step 5);
   characters of metadata texts and table labels outside the CONVENTIONS character set are
   listed as a warning (control / invisible characters are an error);
2. every vector file through the vector runner (3 mode sets × 2 orders of zeros × 2 text
   forms = 12 runs per vector), summary per package (each worker process is limited to 3/4 of
   the RAM divided by `--jobs`, at least 1.5 GB, so that a vector on which the emulator's CAS
   runs away fails as that vector instead of the kernel killing a process); a release build fails for a function
   without any vector (`--min-vectors`, default 1 for a release, 0 for a development build),
   fewer than the 3 vectors CONVENTIONS.md asks for are a warning;
3. generated help functions `ueber()`, `hilfe()`, `kapitel(n)`, `suche(text)` →
   `build/generated/*.bas` (+ their own vectors, linted and executed like the library);
4. `build/catalog.json` – metadata + the example call and its emulator result as text;
5. device self-test set (`build/selftest.json`, becomes `DATA.tests`); a release build fails
   for a function without a device test unless it is on the reviewed list
   `tools/buildlib/no_device_test.json` (name → reason; `--untested-ok FILE`);
6. `build/mathe.lua` (app.lua + DATA) → `luac -p` → Luna → `mathe.tns` → structural check of
   the container (`buildlib/tnscheck.py`: signatures, entries, CRC-32, directory, end record;
   the entries are not decoded); then the END-TO-END gate in the PC harness: fresh document →
   automatic installation → full self-test → guided mode for every function's `beispiel`, on
   four simulated handhelds (matrix / list table form × installer variant A / D); the result
   page must show the example result of `catalog.json` (kind, rows/columns, labels, texts,
   numbers within 2e-9 relative);
7. `dist/mathe_definitionen.txt` + `dist/einzeln/<name>.txt` (UTF-8 with BOM, CR LF);
8. `docs/FUNKTIONEN.md`, `docs/funktionen.html` → `FUNKTIONEN.pdf` (headless Chrome, two runs
   so that the contents and the index carry page numbers);
9. publish: `dist/mathe.tns`, `<project>/mathe.tns`, `<project>/FUNKTIONEN.pdf`, `docs/…`.

A release build first deletes the deliverables of the previous build and publishes new ones
only after every step has passed, so a failed build never leaves a stale `mathe.tns`
behind. `--only`, `--skip-vectors`, `--skip-e2e` and `--no-pdf` make a DEVELOPMENT build:
version suffix `-dev`, output below `build/dev/`, the deliverables are not touched. The
build is deterministic: the same input gives a byte-identical `mathe.lua` and `mathe.tns`
(the PDF contains Chrome's time stamp). `build/build_report.json` holds a machine-readable
summary of the last run.

### Help functions: why flat lists

`hilfe()`, `kapitel(n)` and `suche(text)` return the LIST FORM of a label table,
`{"label","text","label","text",…}`, on every device, built from short statements
`zzl:=augment(zzl,{…})` (≤ 250 characters per line). CONVENTIONS.md allows a label table only
as a literal inside one `Return` line, which holds two or three rows of this kind of text;
`hilfe()` has up to 34 rows and `suche` a number of rows that is only known at run time, and
building a string matrix row by row (`colAugment`) would need variables holding label tables,
which the conventions forbid. A list never contains a matrix with strings, so the same code
works on handhelds that refuse strings in matrices – no `alt` lines and no rewriting at install
time. The build marks the three functions with `ret="table"`, `K=2` in `DATA.funcs`, so the app
shows the list as a two-column table; on a Calculator page it appears as a list of text
pairs. Basic has no lower-case function: `suche` compares the search text with lower-cased
copies of "name + description" made by the build, so the user types the search text in lower
case (the function's `hinweis` and the "not found" message say so). With the complete library
`kapitel()` and `suche()` become large definitions (tens of KB); the build reports their sizes –
no limit is documented, but nothing that large has been tried on a handheld. They cannot be
split into smaller definitions: every library function must be self-contained and carry a name
of `src/CATALOG.md`. The build tests simulate a handheld that refuses them
(`EmuDevice(max_define=…)`): only that help function is missing, the installation report names
it, everything else (menus, search of the app, all other functions) works.
`suche(zins)` without quotes stops with a device error ("Datentyp"): no documented test tells a
text from a symbol (`getType(…)="STR"` is not in the reference guide; a wrong guess would turn
every correct `suche("zins")` into an error message), so the guide has to stress the quotes.

### Label tables of 2 and 3 columns in one function

CONVENTIONS.md allows both widths; some functions return a 3-column table in one branch and a
2-column table in another. `DATA.funcs` holds one `K` per function: the build gives such a
function `K = 3`, and the app reads a list-form result with `K` columns and falls back to 2
(`P.asTable`). A 2-column table is misread only if its length is a multiple of 3 and every
third element is a text; step 1 refuses such a literal and steps 1 and 5 check every computed
example and vector result of these functions.

### Device self-test set

Up to 2 checks per function (`--tests-per-function`), textbook examples first: vectors whose
`source` starts with `Lehrbuch` (`selftest.TEXTBOOK_SOURCE`). Formats as in
`docs/FILE_FORMAT.md`: label-table cell `{c,r,k[,K],v,t,rel}`
(row found by running the emulator), number `{e,v,t,rel}`, text `{e,s}` / `{e,p}`. A symbolic
result in one variable is tested as `limit(<call>,x,<value>)` (never with `|`, which substitutes
before the call); a complex result as `real(…)` and `imag(…)`; an exact list without variables
by its first and last element. Expectations that depend on the angle mode are skipped (the
self-test runs with the handheld's document settings). Tolerances: at least rel 1e-6
(1e-5 for functions that use a distribution built-in), never tighter than the vector's.
Every candidate runs through the app's own `Test.runOne` against the emulator on a
matrix-form and on a list-form device and is only written when it passes on both; the
others are dropped and listed in the warnings. A vector that measures or indexes a label
table (`rowDim(f())`, `colDim(f())`, `dim(f())`, `f()[r,c]`) cannot be a device test: the
result differs between the table forms. Functions without any device test must be on
`tools/buildlib/no_device_test.json` with a reason (release builds fail otherwise).
