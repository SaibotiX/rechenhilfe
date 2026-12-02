#!/usr/bin/env python3
"""Create the screenshots of the user guide:  docs/anleitung/img/*.png

The images are real drawings of the app (src/lua/app.lua) in the PC harness
(tools/lua_harness): the app runs in Lua 5.1, keys are pressed as on the
calculator, and every page is saved as PNG (318 x 212 pixels like the page on
the handheld, scaled up here).  None of it comes from a real calculator, which
is why every image is captioned "Darstellung am PC nachgebildet".

Two modes:

* ``voll``   - ``build/mathe.lua`` (the finished script with all functions)
               exists: installation, self-test and all examples run with the
               whole library against the Basic emulator.
* ``probe``  - otherwise: a small sample file made of the harness's five
               example functions - each replaced by its real version from
               ``src/basic`` as soon as it exists (REAL) - plus a few more real
               functions (EXTRA), also run against the emulator.

The two images "this is what a report with errors looks like" are always
produced with the sample file and a calculator model that deliberately returns
wrong values (a real run on the PC has no errors to show).

    python docs/anleitung/make_shots.py                # into docs/anleitung/img
    python docs/anleitung/make_shots.py --zoom 3 --lua build/mathe.lua

Next to the images, ``img/shots.json`` is written (mode, version, number of
functions, missing images); build_guide.py reads this file.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import appdata  # noqa: E402
from lua_harness import samples  # noqa: E402
from lua_harness.mathserver import EmuMathServer, CalcErr  # noqa: E402
from lua_harness.render import render  # noqa: E402
from lua_harness.runtime import PilMetrics, Runtime  # noqa: E402

# real functions that the sample file gets in addition, if they already exist
EXTRA = ["dreieck"]
# The harness's example functions are replaced by their real version from src/basic as soon
# as it exists: the guide describes forms and result rows (section 4), and the images should
# show the same rows as the shipped file.
REAL = ["zinseszins", "kreis", "quadgl", "ableitung", "geomittel"]

# inputs of the worked examples (order = fields of the form)
ZINS_C = ["4000", "0.05", "x", "5500"]            # compound interest, part (c): solve for the term
STAMM_F = "-2/3*cos(3*x)-exp(-x)"                 # antiderivative, checked by differentiating


class Shooter:
    def __init__(self, out: Path, zoom: int):
        self.out, self.zoom = out, zoom
        self.metrics = PilMetrics()
        self.files: list[str] = []
        self.missing: list[str] = []
        self.problems: list[str] = []
        out.mkdir(parents=True, exist_ok=True)

    def runtime(self, source: str, server: Any) -> Runtime:
        return Runtime(source, server, metrics=self.metrics)

    def shot(self, rt: Runtime, name: str) -> None:
        frame = rt.paint()
        render(frame, self.out / (name + ".png"), self.zoom, self.metrics)
        self.files.append(name + ".png")
        for p in rt.problems():
            text = "%s: %s" % (name, p)
            if text not in self.problems:
                self.problems.append(text)

    def skip(self, *names: str) -> None:
        for n in names:
            self.missing.append(n + ".png")
            old = self.out / (n + ".png")
            if old.exists():
                old.unlink()                     # do not leave a stale image behind


def find_bas(name: str) -> Path | None:
    hits = sorted((ROOT / "src" / "basic").glob("*/%s.bas" % name))
    return hits[0] if hits else None


def probe_script() -> tuple[str, dict]:
    """Sample file: the harness's example functions + EXTRA from src/basic."""
    sources = samples.sample_sources()
    for i, s in enumerate(sources):
        path = find_bas(s.name) if s.name in REAL else None
        if path is None:
            continue
        try:
            sources[i] = appdata.parse_bas(path.read_text(encoding="utf-8"), str(path))
        except Exception as exc:                  # noqa: BLE001 - the sources are in flux
            print("  %s: real version skipped: %s" % (s.name, exc), file=sys.stderr)
    have = {s.name for s in sources}
    for name in EXTRA:
        path = find_bas(name)
        if name in have or path is None:
            continue
        try:
            src = appdata.parse_bas(path.read_text(encoding="utf-8"), str(path))
        except Exception as exc:                  # noqa: BLE001 - the sources are in flux
            print("  %s skipped: %s" % (name, exc), file=sys.stderr)
            continue
        sources.insert(len(sources) - 1, src)     # ueber() stays the last function
    tests = appdata.tests_from_vectors(samples.sample_vectors(), sources)
    tests.append({"f": "ueber", "e": "ueber()", "s": samples.SAMPLE_VERSION})
    data = appdata.build_data(sources, samples.load_groups(), tests, samples.SAMPLE_VERSION)
    return samples.script_for(data), data


def has(rt: Runtime, name: str) -> bool:
    return rt.eval("APP.Guide.funcIndex('%s')" % name) is not None


def open_form(rt: Runtime, name: str) -> bool:
    """Main menu -> type the name (= search) -> enter, as the guide describes it."""
    if not has(rt, name):
        return False
    rt.eval("APP.App.goMenu()")
    rt.type_text(name)
    rt.press("enter")
    if rt.screen != "form" or rt.eval("APP.S.form.fn.name") != name:
        rt.eval("APP.Guide.openForm(APP.Guide.funcIndex('%s'))" % name)
    return rt.screen == "form"


def fill(rt: Runtime, values: list[str]) -> None:
    """Fill the fields in order (a newly selected field is replaced when typing)."""
    for i, v in enumerate(values):
        if i:
            rt.press("down")
        rt.type_text(v)


def focus(rt: Runtime, field: int) -> None:
    """Move to field number ``field`` with the arrow key."""
    for _ in range(12):
        if int(rt.eval("APP.S.form.focus") or 0) == field:
            return
        rt.press("down")


def group_of(rt: Runtime, name: str) -> int | None:
    g = rt.eval("APP.Guide.funcIndex('%s') and DATA.funcs[APP.Guide.funcIndex('%s')].group" % (name, name))
    return int(g) if g is not None else None


def walk(out: Path, zoom: int, lua: Path | None) -> dict:
    sh = Shooter(out, zoom)
    if lua is not None and lua.exists():
        mode, source = "voll", lua.read_text(encoding="ascii")
    else:
        mode = "probe"
        source, _ = probe_script()

    # ---- 1. first start: check, installation, self-test, done ------------------------
    rt = sh.runtime(source, EmuMathServer())
    rt.boot()
    sh.shot(rt, "start")
    rt.tick()
    n = int(rt.eval("#DATA.defs") or 0)
    while (rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install"
           and int(rt.eval("APP.S.inst.i") or 0) < max(1, n * 2 // 5)):
        rt.tick()
    sh.shot(rt, "installation")
    while rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install":
        rt.tick()
    nt = int(rt.eval("#DATA.tests") or 0)
    while (rt.screen == "install" and rt.eval("APP.S.prog.mode") == "test"
           and int(rt.eval("APP.S.test.i") or 0) < max(1, nt * 3 // 5)):
        rt.tick()
    sh.shot(rt, "selbsttest")
    rt.run()
    sh.shot(rt, "fertig")
    info = {
        "modus": mode,
        "version": str(rt.eval("DATA.version")),
        "funktionen": int(rt.eval("#DATA.funcs") or 0),
        "installiert": int(rt.eval("APP.S.inst.ok") or 0),
        "selbsttest_ok": int(rt.eval("APP.S.test.ok") or 0),
        "selbsttest_n": int(rt.eval("APP.S.test.n") or 0),
    }

    # ---- 2. main menu, chapter, function list ----------------------------------------
    rt.press("enter")
    sh.shot(rt, "hauptmenue")
    grp = group_of(rt, "zinseszins")
    if grp is not None:
        rt.type_text(str(grp))                    # typing a number = chapter with that number
        sh.shot(rt, "hauptmenue_kapitel")
        rt.press("enter")
        for _ in range(60):                       # move down the list to zinseszins
            if rt.eval("APP.Guide.current() and APP.Guide.current().name") == "zinseszins":
                break
            rt.press("down")
        sh.shot(rt, "liste")
        rt.press("enter")
    # ---- 3. example 1: compound interest ----------------------------------------------
    if grp is not None and rt.screen == "form":
        sh.shot(rt, "formular")                   # prefilled with part (a)
        rt.press("enter")
        sh.shot(rt, "rechne")
        rt.run()
        sh.shot(rt, "ergebnis_zins_a")
        rt.press("esc")
        focus(rt, 1)
        fill(rt, ZINS_C)
        sh.shot(rt, "formular_zins_c")
        rt.press("enter")
        rt.run()
        for _ in range(12):                       # scroll to the end: the extra rows are there
            rt.press("down")
        sh.shot(rt, "ergebnis_zins_c")
        # comma instead of point (field i), then x twice
        rt.press("esc")
        focus(rt, 2)
        rt.type_text("0,05")
        rt.press("enter")
        sh.shot(rt, "komma")
        rt.press("clear")
        rt.type_text("x")
        rt.press("enter")
        rt.run()
        sh.shot(rt, "fehlertext")
        rt.press("esc")
        rt.press("help")                          # ctrl + trig: description of the function
        sh.shot(rt, "beschreibung")
        rt.press("esc")
    else:
        sh.skip("hauptmenue_kapitel", "liste", "formular", "rechne", "ergebnis_zins_a", "formular_zins_c",
                "ergebnis_zins_c", "komma", "fehlertext", "beschreibung")

    # ---- 4. example 2: triangle ----------------------------------------------------------
    if open_form(rt, "dreieck"):
        sh.shot(rt, "formular_dreieck")
        rt.press("enter")
        rt.run()
        sh.shot(rt, "ergebnis_dreieck")
        for _ in range(7):
            rt.press("down")
        sh.shot(rt, "ergebnis_dreieck_unten")
    else:
        sh.skip("formular_dreieck", "ergebnis_dreieck", "ergebnis_dreieck_unten")

    # ---- 5. example 3: check an antiderivative by differentiating -----------------------
    if open_form(rt, "ableitung"):
        rt.type_text(STAMM_F)
        sh.shot(rt, "formular_ableitung")
        rt.press("enter")
        rt.run()
        sh.shot(rt, "ergebnis_ableitung")
    else:
        sh.skip("formular_ableitung", "ergebnis_ableitung")

    # ---- 6. exact and decimal; x has a value -------------------------------------------
    if open_form(rt, "kreis"):
        rt.press("enter")
        rt.run()
        sh.shot(rt, "ergebnis_exakt")
        rt.server.calc.eval("x:=5")
        rt.press("esc")
        rt.press("enter")
        rt.run()
        sh.shot(rt, "x_wert")
        rt.press("enter")                         # enter deletes x and computes
        rt.run()
    else:
        sh.skip("ergebnis_exakt", "x_wert")

    # ---- 7. search, help, self-test / installation, report ------------------------------
    rt.eval("APP.App.goMenu()")
    rt.type_text("zins")
    sh.shot(rt, "suche")
    rt.eval("APP.App.goMenu()")
    rt.press("help")
    sh.shot(rt, "hilfe")
    rt.press("esc")
    rt.eval("APP.App.openTools()")
    sh.shot(rt, "werkzeug")
    rt.press("down")
    rt.press("enter")
    sh.shot(rt, "neu_installieren")
    rt.press("esc")
    rt.menu(2, 3)                                 # menu > installation > report
    sh.shot(rt, "bericht_ok")

    # ---- 8. what it looks like when the self-test finds errors (staged) ---------------
    bad = samples.sample_server()
    bad.canned["zinseszins(2000,0.06,6,x)[4,2]"] = 2836.9
    for expr in ("kreis(x,50,x)[1,2]", "kreis(x,50,x)[2]", "approx(kreis(x,50,x))", "kreis(x,50,x)"):
        bad.canned[expr] = CalcErr(260)
    bad.canned["kreis(x,x,x)"] = "ok"
    rt2 = sh.runtime(samples.sample_script(), bad)
    rt2.boot()
    rt2.run()
    sh.shot(rt2, "fertig_fehler")
    rt2.press("enter")
    sh.shot(rt2, "bericht_fehler")

    info["bilder"] = sh.files
    info["fehlen"] = sh.missing
    info["probleme"] = sh.problems
    (out / "shots.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Create the screenshots of the user guide")
    ap.add_argument("--out", default=str(HERE / "img"))
    ap.add_argument("--lua", default=str(ROOT / "build" / "mathe.lua"),
                    help="finished script (default: build/mathe.lua; if missing, the sample file is used)")
    ap.add_argument("--zoom", type=int, default=3, help="scale factor (default 3 = 954 x 636 pixels)")
    args = ap.parse_args(argv)
    if not EmuMathServer.available():
        print("The emulator tools/emulator cannot be started - no images created.", file=sys.stderr)
        return 2
    info = walk(Path(args.out), args.zoom, Path(args.lua) if args.lua else None)
    print("Mode %s, version %s, %d functions, %d images" % (
        info["modus"], info["version"], info["funktionen"], len(info["bilder"])))
    if info["fehlen"]:
        print("not created (function missing): " + ", ".join(info["fehlen"]))
    if info["probleme"]:
        print("PROBLEMS:", file=sys.stderr)
        for p in info["probleme"]:
            print("  " + p, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
