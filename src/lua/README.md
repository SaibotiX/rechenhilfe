# MATHE app – the Lua front end of `mathe.tns`

`app.lua` is the only script page of `mathe.tns` (first-generation (OS 4.5) and
second-generation (OS 5.x/6.x) handhelds). The build injects the generated `DATA` block at the line
`--@@DATA@@` (`tools/appdata.py`) and packs the result with Luna.

The script does three things:

1. **Installer** – defines every Basic function of the library in the
   document's problem with `math.eval("Define LibPub …")` and verifies each one.
2. **Self-test** – runs `DATA.tests` on the calculator and shows a report that
   names every function that failed on this device (the only on-device verification).
3. **Guided mode** – German menus → function list → input form → result table.

Nothing here was run on a real calculator. Everything follows the documented
behaviour of the device as described in the Lua scripting API reference ("p."
below is the printed page of that reference) and is tested on the PC against
mocks.

## Rules the code obeys

* Line 1 is `platform.apilevel = '2.0'`; the source is pure ASCII (non-ASCII
  text via decimal escapes or the helper `T("Men{ue}")`), Lua 5.1 only.
* `math.eval` / `math.evalStr` are called from `on.timer` only – never during
  initialisation, in `on.restore` or in `on.paint`. The wrapper `MS` refuses
  calls outside the timer. One exception, a last resort (`Q.ensure`): if no
  tick has arrived for 3 s **after the end of the last tick** although work is
  waiting, and 2 keys were pressed since then, the work is done in key events
  (about 1 s per key press). The start, installation and "Rechne ..." pages
  then say "Bitte enter ... drücken" instead of "Bitte warten"; the first real
  tick ends this mode. A slow tick and the key presses queued during it do not
  trigger it (the time is measured from the end of the tick, paints are not
  counted).
* A running timer is never restarted by events: `timer.start` resets the
  period (guide p.46), so it is called again only when no tick arrived for 1 s,
  and then at most once per second.
* The graphics context is used inside `on.paint` only; nothing is measured
  outside paint, and no layout depends on particular font metrics.
* Every event handler body runs under `pcall`; a Lua error is painted on an
  error page (`esc` returns to the main menu), the page never stays blank.
* Results of the math server are never trusted: return values are checked for
  `nil`, a successful `Define` is verified with `getType`, LibPub is verified
  with one `getVarInfo()` call after the installation (report line
  "LibPub: n von m"), lists/matrices are read as strings and parsed (both
  matrix syntaxes).
* Text that is typed or pasted is filtered (`U.typeable`): only complete UTF-8
  characters reach `gc:drawString`, `gc:getStringWidth` and the math server.
* `ASCII_UI = true` (one switch at the top of `app.lua`): the app's own texts
  use ASCII punctuation (`-`, `...`, `|`, `~`) because the guide says nothing
  about the glyphs of the handheld fonts; typographic dashes in the library
  texts are replaced when drawn. The last line of the report ("Zeichentest")
  shows the four typographic characters. If a real handheld shows them (no
  boxes), build with `appdata.py --unicode-ui` (sets the switch to `false`).

## Structure of `app.lua`

| Section | Content |
|---|---|
| 0 | constants, all German texts (`TXT`), error-number texts (`ERR`), colours, fonts |
| 1 `U` | UTF-8 helpers: `chars`, `len`, `sub`, `char`, `trim`, `fold`, `valid` |
| 2 `P` | parser for math-server result strings: `parse`, `number`, `numeric`, `asTable`, `shorten`, `fmtNum`, `hasIdent` |
| 3 `S` | the whole application state (one table) |
| 4 `MS` | math-server wrapper: `eval`, `evalStr`, `typeOf`, `isFunc`, `number`, `errText` |
| 5 `Q` | work queue driven by `on.timer` (time budget per tick, timer watchdog, last-resort mode) |
| 6 `Inst` | installer: table-form probe, variant probe, variants A–D, per-definition status, LibPub check, quick "already installed" check |
| 7 `Test` | self-test runner |
| 8 `Rep` | report (self-test + installation + device) |
| 9 `Guide` | menu, search, form fields, description page, evaluation, result views |
| 10 `App` | start, navigation, error handling, saved state |
| 11 | drawing helpers with caches (`fit`, `wrap`, `drawList`, `drawLines`, `drawField`) |
| 12 `Paint` | one paint function per screen |
| 13 `Screens` | key tables per screen |
| 14 | `on.*` event handlers, tool palette, error handler |

`app.lua` has about 4300 lines / 152 KB (without the DATA block).

Screens: `boot` → (`install` → `done`) → `menu` → `list` → `form` → `result`
(`xask` when x has a value), plus `tools`, `confirm` (question before a
re-installation), `report`, `help`, `info` (description of one function).

Installer variants (first one that works is remembered):
A `Define LibPub f(p)=Func` CR`:` `©help` CR`:` … `EndFunc` ·
B `Define LibPub f(p)=Func:…:EndFunc` ·
C `Define f(p)=Func` CR`:` … (no comment) ·
D `Define f(p)=Func:…:EndFunc`.
A small probe function is defined *and called* first, so a variant that
defines something unusable is skipped. If the preferred variant fails for a
definition and another variant works three times in a row, that one becomes
the preferred variant. Table form: `["a",1;"b",2]` accepted → matrix;
otherwise the pre-computed list lines (`alt`) are used.

## Behaviour worth knowing

* **Start check.** `ueber()` must return `DATA.version` and five sampled
  functions must exist; otherwise the library is installed. Definitions that
  the saved state lists as "could not be defined on this device" are not
  expected to exist, so one rejected function does not re-install everything at
  every opening; the status page keeps saying "n Funktionen fehlen – siehe
  Bericht". A cancelled or completely failed installation is tried again.
* **Per-definition status** (`S.inst.st`, `S.inst.err`). Counters and the
  failure list are derived from it. A cancelled *re*-installation therefore
  still reports the functions that are untouched, and "enter = jetzt fertig
  installieren" after a cancel installs only what is missing.
* **Self-test in the user's mode.** Numeric tests are evaluated with
  `math.evalStr` (document settings, like the guided mode and the Calculator).
  An exact result (`25*π`) is converted with `approx(<result text>)`;
  `approx(<expression>)` and `math.eval` (always approximate, guide p.35) are
  only fallbacks.
* **Report.** Line 1 is the summary line; installation, variant, table
  form, LibPub and device (hardware, API level, "Gen. 1" / "Gen. 2" for a
  first- or second-generation handheld) follow directly; then at most 40 detailed failures
  (two per function) and the names of all other failed functions. `ctrl + C`
  copies everything; the saved state keeps it.
* **Forms.** A pre-filled or newly focused value is "selected" (highlighted):
  typing replaces it, arrow keys / del edit it. `ctrl + trig` (or menu >
  Beschreibung) in a list or a form opens the full description of the function.
* **Results.** A matrix is never cut silently: all columns are shown (smaller
  font, then fewer digits with a note), or the page is split into column pages
  with "Spalten a-b von n" in the title bar and `<<` / `>>` markers.
* **Click.** The click key is used like enter by beginners. After a key press
  (no pointer move since) a click is "enter" for the highlighted row, wherever
  the pointer rests. When the pointer was moved (`on.mouseMove`), or on a
  device that never reports pointer moves, a click on a row that is not
  highlighted only moves the highlight; on the highlighted row or outside the
  rows it acts like enter. So a click never opens a row that is not
  highlighted. "Neu installieren" always asks first; that question and
  "x löschen?" are answered with the keys only.

## Data format

See `tools/appdata.py` (docstring). Self-test entries:

```lua
{f="zinseszins", c="zinseszins(2000,0.06,6,x)", r=4, k=2, v=2837.038224512, t=1e-9, rel=true}  -- cell of a label table (K = columns, default 2)
{f="geomittel", e="geomittel({1,2,4})", v=2, t=1e-9, rel=true}                                -- numeric expression
{f="gleich", e="gleich(x+x,2*x)", s="RICHTIG: gleichwertig"}                                  -- exact string
{f="kreis", e="kreis(x,x,x)", p="Fehler"}                                                     -- string prefix
```

## Running the harness

Requirements: Python 3.12 with `lupa`, `pillow`, `pytest` (`sympy` for the
sample test list). All commands from the project folder.

```sh
python -m pytest tools/lua_harness/tests -q                  # all tests (about 2.5 min)
PYTHONPATH=tools python -m lua_harness.samples               # build/mathe_sample.lua (+ .tns if luna is found)
PYTHONPATH=tools python -m lua_harness.shots build/shots     # screenshots of every screen (318x212 PNG)
PYTHONPATH=tools python -m lua_harness.shots out --emu       # same, with the Basic emulator behind it
python tools/appdata.py --src src/basic --groups src/meta/groups.json --version 1.0.0 \
       --tests build/selftest.json --app src/lua/app.lua -o build/mathe.lua   # add --unicode-ui after a device test
```

`luac` (Lua 5.1) and `luna` are looked up in `$LUAC` / `$LUNA`, `tools/bin/`
and `PATH`; without them the syntax check and the `.tns` step are skipped.

Harness modules (`tools/lua_harness/`):

* `runtime.py` – Lua 5.1 host (lupa) with strict mocks of `platform`, `gc`,
  `timer`, `clipboard`, `document`, `toolpalette`, `var`, `math.eval/evalStr`.
  Rule violations (math server during init/restore/paint, gc outside paint,
  font sizes that do not exist, negative sizes, non-integer positions,
  `timer.start` inside `on.timer` …) are collected in `Runtime.violations`,
  Lua errors that escape a handler in `Runtime.errors`, text drawn outside the
  window in `Runtime.overflows`.
* `mathserver.py` – `FakeMathServer` (switchable behaviours for every
  installer fallback, `getVarInfo()` in several shapes, exact results that can
  or cannot be sent back as text, canned results) and `EmuMathServer` (adapter
  to `emulator.Calculator`; install → self-test → guided evaluation run
  against the real Basic sources).
* `render.py` – recorded frame → PNG. `shots.py` – walk through all screens.
* `samples.py` – sample data set (5 functions + `ueber()`), synthetic data set
  with 250 functions, small demo functions for layout tests, sample build.
* `tools/lua_harness/tests/test_app.py` – the app's own tests; `tools/lua_harness/tests/test_review_api.py` and
  `tools/lua_harness/tests/test_review_ux.py` – the tests of two independent reviews (their
  findings R1–R10, UX-01 … UX-17, ROB-01 … ROB-04 are fixed; the tests stay
  as regression tests).

## Lua API used by `app.lua`

Only these calls are used; a test (`test_only_documented_api_is_used`) fails
when something else appears in the source.

| API | Guide page | Used for |
|---|---|---|
| `platform.apilevel = '2.0'` | p.40 (14.1) | first line |
| `platform.window:width()`, `:height()` | p.41 (14.7.1) | fallback when `on.resize` has not arrived |
| `platform.window:invalidate()` | p.41–42 (14.7.2) | repaint after every event |
| `platform.hw()` | p.40 (14.2) | report |
| `platform.registerErrorHandler(f)` | p.41 (14.6) | keep the system error dialog away |
| `math.eval(expr)` | p.35–36 (12.1) | Define, DelVar; fallback for numeric self-tests (always approximate mode) |
| `math.evalStr(expr)` | p.36 (12.2) | getType, getVarInfo, results as text, self-tests (document settings) |
| `timer.start(period)`, `timer.stop()` | p.46 (16.2, 16.3) | work queue; `start` is not repeated while ticks arrive (it resets a running timer) |
| `timer.getMilliSecCounter()` | p.46 (16.1) | time budget per tick, watchdog, two-digit group numbers |
| `document.markChanged()` | p.18 (7.1) | after installing |
| `clipboard.addText(s)`, `clipboard.getText()` | p.14 (5.1, 5.2) | ctrl+C / ctrl+V |
| `toolpalette.register(menu)` | p.47 (17.1) | menu key |
| `toolpalette.enableCopy(b)`, `enablePaste(b)` | p.48 (17.4, 17.5) | needed for `on.copy` / `on.paste` |
| `var.list()` | p.49 (18.1) | only if `getType` gives no answer |
| `gc:setFont(family, style, size)` | p.31 (9.14) | "sansserif", sizes 7/9/10/12 |
| `gc:setColorRGB(r, g, b)` | p.31 (9.13) | |
| `gc:getStringWidth(s)`, `gc:getStringHeight(s)` | p.31 (9.12, 9.11) | layout, truncation, wrapping |
| `gc:drawString(s, x, y, "top")` | p.30 (9.7) | always with explicit alignment (p.124) |
| `gc:fillRect`, `gc:drawRect` | p.31 (9.10), p.30 (9.6) | |
| `gc:drawLine(x1, y1, x2, y2)` | p.30 (9.4) | |
| `on.construction()` | p.22 (8.11) | starts the timer only |
| `on.resize(w, h)` | p.26 (8.36) | window size |
| `on.activate()`, `on.getFocus()` | p.20 (8.1), p.23–24 (8.22) | fallback start |
| `on.paint(gc)` | p.26 (8.33) | |
| `on.timer()` | p.28 (8.43) | all math-server work |
| `on.enterKey()`, `on.returnKey()` | p.23 (8.20), p.27 (8.38) | |
| `on.escapeKey()` | p.23 (8.21) | |
| `on.tabKey()`, `on.backtabKey()` | p.28 (8.42), p.21 (8.9) | `on.backTabKey` (heading spelling) is set too |
| `on.arrowUp/Down/Left/Right()` | p.20–21 (8.2, 8.4–8.6) | |
| `on.charIn(ch)` | p.21 (8.7) | may be several characters ("sin(") or multi-byte |
| `on.backspaceKey()`, `on.deleteKey()`, `on.clearKey()` | p.21 (8.8), p.23 (8.18), p.22 (8.10) | del, desktop delete, ctrl+del |
| `on.copy()`, `on.paste()` | p.22 (8.13), p.26 (8.34) | |
| `on.help()` | p.24 (8.26) | ctrl + trig: description of the function (list, form), else the help page |
| `on.mouseDown(x, y)` | p.25 (8.30) | click: moves the highlight, or acts like enter |
| `on.mouseMove(x, y)` | p.25 (8.31) | only remembers that the pointer is in use (no repaint, no work) |
| `on.save()`, `on.restore(state)` | p.27 (8.41), p.26–27 (8.37) | plain-data state; no math server in restore |

Standard Lua 5.1 functions used are all on the guide's list of available
functions (p.1–2): `pcall`, `tostring`, `tonumber`, `type`, `string.format`,
`string.char`, `s:sub/gsub/gmatch/find/match/byte/lower/upper`,
`table.concat/insert/remove/sort`, `math.floor/max/min/abs`.
Not used: `os`, `io`, `debug`, `require`, `print`, `gc:clipRect`,
`platform.withGC`, anything introduced after apiLevel 2.0.

## Open points that only a real handheld can answer

* which install variant (A–D) and table form the OS accepts – the report shows it;
* whether `Define LibPub` through `math.eval` makes public library objects –
  the report shows "LibPub: n von m" (from `getVarInfo()`);
* the real font metrics (the layout adapts, tested with several metric sets)
  and the glyphs of the fonts (report line "Zeichentest", switch `ASCII_UI`);
* whether a call result may be indexed directly (`f(…)[4,2]`) – if not, the
  self-test reads the whole table and picks the cell itself;
* whether the text of an exact result can be sent back (`approx(25*π)`) – if
  not, the self-test uses `approx(<expression>)`;
* whether the click key in the middle of the touchpad sends `on.mouseDown` at
  the (hidden) pointer position, and whether `on.mouseMove` is delivered on
  the handheld – the app behaves sensibly either way (see "Click");
* whether holding a key repeats `on.enterKey` (only matters in the last-resort
  mode without timer ticks; the page asks to press enter again and again).

On-device checklist for the first test: (1) open the document, wait for the
finished page, note line 1 and the "Info" line; (2) open the report
(menu > Installation > Bericht), note "Variante", "Tabellenform", "LibPub",
"Gerät" and the "Zeichentest" line; (3) calculate one function from the menu;
(4) save, close, open again: the main menu must appear without installing;
(5) highlight a menu row with the arrow keys and press the click key: that row
must open (or, at worst, only the highlight moves).
