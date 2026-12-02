"""Screenshots of every screen of the app:  ``python -m lua_harness.shots <outdir>``

The walk-through uses the sample data set and the fake math server (or the
Basic emulator with ``--emu``), presses the keys a user would press and
writes one PNG (318 x 212, like the handheld page) per screen.

    PYTHONPATH=tools python -m lua_harness.shots build/shots
    PYTHONPATH=tools python -m lua_harness.shots build/shots --lua build/mathe_sample.lua --zoom 2
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import math

from .mathserver import EmuMathServer, FakeMathServer, Mat, CalcErr
from .render import render
from .runtime import PilMetrics, Runtime
from .samples import (SAMPLE_VERSION, demo_data, demo_source, sample_data, sample_script, sample_server, script_for,
                      synthetic_data, synthetic_server)


class Shooter:
    def __init__(self, out: Path, zoom: int = 1):
        self.out, self.zoom = out, zoom
        self.metrics = PilMetrics()
        self.files: list[str] = []
        self.problems: list[str] = []
        out.mkdir(parents=True, exist_ok=True)

    def runtime(self, source: str, server: Any, **kw: Any) -> Runtime:
        return Runtime(source, server, metrics=self.metrics, **kw)

    def shot(self, rt: Runtime, name: str) -> None:
        frame = rt.paint()
        path = self.out / (name + ".png")
        render(frame, path, self.zoom, self.metrics)
        self.files.append(str(path))
        for p in rt.problems():
            if p not in self.problems:
                self.problems.append("%s: %s" % (name, p))


def go_to_function(rt: Runtime, name: str) -> None:
    """Main menu -> search -> open the form of ``name``."""
    rt.eval("APP.App.goMenu()")
    rt.type_text(name)
    rt.press("enter")


def walk(out: Path, source: str | None = None, emu: bool = False, zoom: int = 1) -> Shooter:
    sh = Shooter(out, zoom)
    source = source or sample_script()

    def server() -> Any:
        return EmuMathServer() if emu else sample_server()

    # 1. first start: check, installation, self-test, finished ------------------
    rt = sh.runtime(source, server())
    rt.boot()
    sh.shot(rt, "01_start_pruefung")
    rt.tick()
    sh.shot(rt, "02_installation")
    while rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install":
        rt.tick()
    sh.shot(rt, "03_selbsttest_laeuft")
    rt.run()
    sh.shot(rt, "04_fertig")

    # 2. guided mode ------------------------------------------------------------
    rt.press("enter")
    sh.shot(rt, "05_hauptmenue")
    rt.press("down"); rt.press("down"); rt.press("down"); rt.press("down")
    sh.shot(rt, "06_hauptmenue_gruppe")
    rt.press("enter")
    sh.shot(rt, "07_funktionsliste")
    rt.press("esc")
    rt.type_text("zi")
    sh.shot(rt, "08_suche")
    rt.press("enter")
    sh.shot(rt, "09_formular")                             # the example value is selected: typing replaces it
    rt.press("down")
    rt.type_text("0.045")
    rt.press("left"); rt.press("left")
    sh.shot(rt, "10_formular_eingabe")
    rt.press("enter")
    sh.shot(rt, "11_rechne")
    rt.run()
    sh.shot(rt, "12_ergebnis_tabelle")
    rt.press("esc")
    rt.type_text("0,045")
    rt.press("enter")
    sh.shot(rt, "13_formular_komma_hinweis")
    rt.press("clear")
    rt.type_text("0.045")
    rt.press("tab"); rt.press("tab")
    rt.type_text("5")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "14_ergebnis_fehlertext")

    go_to_function(rt, "kreis")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "15_ergebnis_exakt_und_dezimal")

    go_to_function(rt, "quadgl")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "16_ergebnis_quadgl")

    go_to_function(rt, "ableitung")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "17_ergebnis_term")

    go_to_function(rt, "geomittel")
    sh.shot(rt, "18_formular_lange_eingabe")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "19_ergebnis_zahl")

    # 3. x has a value ------------------------------------------------------------
    if not emu:
        rt.server.vars["x"] = 5
    else:
        rt.server.calc.eval("x:=5")
    go_to_function(rt, "kreis")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "20_x_hat_einen_wert")
    rt.press("enter")
    rt.run()
    sh.shot(rt, "21_nach_delvar_x")

    # 4. math server error number ---------------------------------------------------
    if not emu:
        rt.server.canned["kreis(7,x,x)"] = CalcErr(940)
        rt.press("esc")
        rt.type_text("7")
        rt.press("enter")
        rt.run()
        sh.shot(rt, "22_fehlernummer")

    # 5. help, tools, report ----------------------------------------------------------
    rt.eval("APP.App.goMenu()")
    rt.press("help")
    sh.shot(rt, "23_hilfe")
    for _ in range(9):
        rt.press("down")
    sh.shot(rt, "24_hilfe_geblaettert")
    for _ in range(8):
        rt.press("down")
    sh.shot(rt, "24b_hilfe_zeichen_eingeben")
    for _ in range(40):
        rt.press("down")
    sh.shot(rt, "24c_hilfe_ende")
    rt.press("esc")
    rt.menu(2, 3)
    sh.shot(rt, "25_bericht_ok")
    rt.press("esc")
    rt.eval("APP.App.openTools()")
    sh.shot(rt, "26_selbsttest_installation")
    rt.press("down")
    rt.press("enter")
    sh.shot(rt, "38_neu_installieren_frage")
    rt.press("esc")

    # 5b. description page, list with hinweis, list field without braces -------------
    go_to_function(rt, "zinseszins")
    rt.press("help")                                       # ctrl + trig in a form
    sh.shot(rt, "41_beschreibung")
    rt.press("esc")
    if not emu:
        go_to_function(rt, "geomittel")
        rt.type_text("1,2,3")
        rt.press("enter")
        sh.shot(rt, "47_komma_in_listenfeld")

    # 6. self-test with failures (fake server only) ------------------------------------
    if not emu:
        bad = sample_server()
        bad.canned["zinseszins(2000,0.06,6,x)[4,2]"] = 2836.9
        for expr in ("kreis(x,50,x)[1,2]", "kreis(x,50,x)[2]", "approx(kreis(x,50,x))", "kreis(x,50,x)"):
            bad.canned[expr] = CalcErr(260)
        bad.canned["kreis(x,x,x)"] = "ok"
        rt2 = sh.runtime(source, bad)
        rt2.boot()
        rt2.run()
        sh.shot(rt2, "27_fertig_mit_fehlern")
        rt2.press("enter")
        sh.shot(rt2, "28_bericht_mit_fehlern")

        # 7. device that only accepts the simplest form + one broken function -------
        hard = sample_server(accept_cr=False, accept_libpub=False, accept_string_matrix=False)
        hard.fail_names.add("geomittel")
        rt3 = sh.runtime(source, hard)
        rt3.boot()
        rt3.run()
        sh.shot(rt3, "29_fertig_installation_unvollstaendig")
        rt3.press("enter")
        sh.shot(rt3, "30_bericht_variante_d_liste")
        for _ in range(8):
            rt3.press("down")
        sh.shot(rt3, "31_bericht_variante_d_liste_unten")
        # the saved document is opened again: straight to the menu, the status still tells the truth
        state = rt3.save()
        rt3b = sh.runtime(source, hard)
        rt3b.boot(state=state)
        rt3b.run()
        rt3b.eval("APP.App.openTools()")
        sh.shot(rt3b, "51_status_nach_neustart")

        # 8. nothing can be installed
        none = sample_server(accept_define=False)
        rt4 = sh.runtime(source, none)
        rt4.boot()
        rt4.run()
        sh.shot(rt4, "32_installation_unmoeglich")

        # 9. a Lua error is shown instead of a blank page
        rt5 = sh.runtime(source, sample_server())
        rt5.boot()
        rt5.run()
        rt5.press("enter")
        rt5.execute("APP.Guide.menu = function() error('Beispiel: Tabelle fehlt') end")
        rt5.press("down")
        sh.shot(rt5, "33_programmfehler")
        rt5.errors.clear()

    # 10. full size: 250 functions in 30 groups ----------------------------------------
    data = synthetic_data(250)
    big = sh.runtime(script_for(data), synthetic_server(data))
    big.boot()
    for _ in range(12):
        big.tick()
    sh.shot(big, "34_installation_250")
    big.run()
    big.press("enter")
    for _ in range(14):
        big.press("down")
    sh.shot(big, "35_hauptmenue_30_gruppen")
    big.type_text("fn12")
    sh.shot(big, "36_suche_250")
    big.press("down")
    big.press("enter")
    sh.shot(big, "37_formular_6_felder")
    sh.problems += [p for p in big.problems() if p not in sh.problems]
    if emu:
        return sh

    # 11. cancelled installation / cancelled re-installation ------------------------------
    can = sh.runtime(script_for(data), synthetic_server(data))
    can.boot()
    for _ in range(8):
        can.tick()
    can.press("esc")
    can.run()
    sh.shot(can, "39_installation_abgebrochen")
    can.press("enter")                                     # "jetzt fertig installieren"
    can.run()
    can.press("enter")
    can.menu(2, 2)
    can.press("enter")
    for _ in range(6):
        can.tick()
    can.press("esc")
    can.run()
    sh.shot(can, "40_neuinstallation_abgebrochen")
    sh.problems += [p for p in can.problems() if p not in sh.problems]

    # 12. self-test with many failures: every failed function is named -----------------
    many_server = synthetic_server(data)
    many_server.install(data["defs"])
    orig = many_server._compute
    many_server._compute = lambda expr: 1.5 if ("[2,2]" in expr and "fn0" in expr) else orig(expr)
    many = sh.runtime(script_for(data), many_server)
    many.boot()
    many.run()
    many.menu(2, 1)
    many.run()
    sh.shot(many, "50_bericht_viele_fehler")
    for _ in range(11):
        many.press("right")
    sh.shot(many, "50b_bericht_viele_fehler_namen")
    sh.problems += [p for p in many.problems() if p not in sh.problems]

    # 13. hinweis: list panel, form with 5 fields; matrices ------------------------------
    kurz = "Zinseszins Kn=K0·(1+i)^n – gesuchte Größe als x eingeben"
    hinweis = "Winkel immer in Grad eingeben, nicht im Bogenmaß!"
    demo = demo_data([demo_source("hin5", 5, kurz, hinweis), demo_source("hin2", 2, kurz, hinweis),
                      demo_source("ohne", 2, "Summe von zwei Zahlen")])
    demo_server = FakeMathServer()
    demo_server.install(demo["defs"])
    dm = sh.runtime(script_for(demo), demo_server)
    dm.boot()
    dm.run()
    dm.type_text("hin")
    sh.shot(dm, "42_liste_mit_hinweis")
    dm.press("down")
    dm.press("enter")
    sh.shot(dm, "43_formular_mit_hinweis")
    dm.eval("APP.App.goMenu()")
    dm.type_text("hin2")
    dm.press("enter")
    sh.shot(dm, "43b_formular_2_felder_hinweis")
    demo_server.canned["hin2(1,2)"] = Mat([[round(math.sin(r * 4 + c + 1) * 1000, 7) for c in range(4)] for r in range(4)])
    dm.press("enter")
    dm.run()
    sh.shot(dm, "44_matrix_4x4_gerundet")
    dm.press("esc")
    demo_server.canned["hin2(1,2)"] = Mat([[(r * 10 + c) * 1234.56789012 for c in range(10)] for r in range(25)])
    dm.press("enter")
    dm.run()
    sh.shot(dm, "45_matrix_breit_seite_1")
    dm.press("right"); dm.press("right")
    sh.shot(dm, "46_matrix_breit_seite_2")
    dm.press("esc")
    demo_server.canned["hin2(1,2)"] = ""
    dm.press("enter")
    dm.run()
    sh.shot(dm, "53_leerer_text")
    sh.problems += [p for p in dm.problems() if p not in sh.problems]

    # 14. the timer never ticks: the pages say that key presses are needed ---------------
    dead = sh.runtime(script_for(data), synthetic_server(data))
    dead.boot()
    dead.clock_ms += 5000
    dead.press("enter")
    sh.shot(dead, "48_start_ohne_timer")
    dead.press("enter")
    sh.shot(dead, "49_installation_ohne_timer")
    sh.problems += [p for p in dead.problems() if p not in sh.problems]
    return sh


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write screenshots of all screens of the MATHE app")
    ap.add_argument("outdir")
    ap.add_argument("--lua", help="complete script (default: app.lua + sample data)")
    ap.add_argument("--emu", action="store_true", help="use the Basic emulator instead of the fake math server")
    ap.add_argument("--zoom", type=int, default=1, help="enlargement factor of the pictures (default 1 = 318x212)")
    args = ap.parse_args(argv)
    source = Path(args.lua).read_text(encoding="ascii") if args.lua else None
    sh = walk(Path(args.outdir), source, args.emu, args.zoom)
    for f in sh.files:
        print(f)
    if sh.problems:
        print("PROBLEMS:", file=sys.stderr)
        for p in sh.problems:
            print("  " + p, file=sys.stderr)
        return 1
    print("%d screenshots, no problems" % len(sh.files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
