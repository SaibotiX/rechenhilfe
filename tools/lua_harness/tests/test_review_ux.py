"""Independent UX + robustness review of the MATHE Lua front end (src/lua/app.lua).

Run from the project folder:

    python -m pytest tools/lua_harness/tests/test_review_ux.py -q

Two kinds of tests live here:

* plain tests            behaviour that the review CONFIRMED (edge cases that work)
* "fixed finding" tests  behaviour the review found WRONG or CONFUSING (UX-01 ...,
                         ROB-01 ...).  All of them are fixed in app.lua; the tests
                         stay as regression tests (``finding(...)`` is the marker
                         for a new, still open finding).

The reviewer is the target user: a German-speaking beginner with the 318 x 212
pixel page and the handheld keypad.
"""
from __future__ import annotations

import math
import random
import re

import pytest

import appdata
from lua_harness import Exact, FakeMathServer, Mat, PilMetrics, Runtime, SimpleMetrics, Sym, CalcErr
from lua_harness import samples
from lua_harness.mathserver import EXP, IMAG, MINUS, NOVALUE
from lua_harness.tests import test_app as base

healthy = base.healthy
installed = base.installed
open_function = base.open_function
fields = base.fields
calc = base.calc

RED, GREEN = base.RED, base.GREEN


def finding(ident: str, severity: str, text: str):
    """Marks a test that demonstrates a review finding (expected to fail until fixed)."""
    return pytest.mark.xfail(strict=True, reason="%s [%s] %s" % (ident, severity, text))


# ----------------------------------------------------------------------------
# fixtures and helpers
# ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def data() -> dict:
    return samples.sample_data()


@pytest.fixture(scope="module")
def script(data) -> str:
    return samples.script_for(data)


@pytest.fixture(scope="module")
def big_data() -> dict:
    return samples.synthetic_data(250)


@pytest.fixture(scope="module")
def big_script(big_data) -> str:
    return samples.script_for(big_data)


def result_of(rt: Runtime, value, name: str = "kreis", call: str = "kreis(5,x,x)") -> list[str]:
    """Let the math server answer ``value`` for the example call of ``name``; returns the drawn texts."""
    rt.server.canned[call] = value
    rt.server.canned.pop("approx(%s)" % call, None)
    open_function(rt, name)
    calc(rt)
    assert rt.screen == "result"
    return rt.texts()


def frame_ops(rt: Runtime) -> list[tuple]:
    if rt.invalidated or getattr(rt, "last_frame", None) is None:
        rt.paint()
    return rt.last_frame.text_ops()


def footer(rt: Runtime) -> str:
    """The key-hint line at the lower edge of the page ('' when the page has none)."""
    ops = [op for op in frame_ops(rt) if op[3] >= rt.height - 24]
    return max(ops, key=lambda op: op[3])[1] if ops else ""


def body(rt: Runtime) -> list[str]:
    """Texts between title bar and footer, without the 'Aufruf:' line of the result page."""
    foot_y = max([op[3] for op in frame_ops(rt) if op[3] >= rt.height - 24], default=rt.height)
    return [op[1] for op in frame_ops(rt) if 3 <= op[3] < foot_y and not op[1].startswith("Aufruf:")]


def custom_function(name: str, npar: int, kurz: str = "Testfunktion", hinweis: str | None = None,
                    desc: str = "Gr\u00f6\u00dfe %d"):
    """Basic source of a function with ``npar`` parameters that returns their sum."""
    params = ["zz%s%s" % (chr(97 + k // 26), chr(97 + k % 26)) for k in range(npar)]
    lines = ["## name: %s" % name, "## gruppe: 5",
             "## syntax: %s(%s)" % (name, ",".join("p%d" % (k + 1) for k in range(npar))), "## kurz: " + kurz]
    lines += ["## param: p%d | %s | %d" % (k + 1, desc % (k + 1), k + 1) for k in range(npar)]
    lines += ["## beispiel: %s(%s)" % (name, ",".join(str(k + 1) for k in range(npar)))]
    if hinweis:
        lines.append("## hinweis: " + hinweis)
    lines += ["Define LibPub %s(%s)=Func" % (name, ",".join(params)), "\u00a9%s(...): Test" % name,
              "Return %s" % "+".join(params), "EndFunc"]
    return appdata.parse_bas("\n".join(lines), name)


def custom_app(sources: list, **kw) -> Runtime:
    """An installed app whose library consists of ``sources`` (+ ueber())."""
    sources = list(sources) + [appdata.parse_bas(appdata.ueber_bas("1.0"), "<ueber>")]
    data = appdata.build_data(sources, samples.load_groups(), [], "1.0")
    server = FakeMathServer()
    server.install(data["defs"])
    kw.setdefault("metrics", PilMetrics())
    rt = Runtime(samples.script_for(data), server, **kw)
    rt.boot()
    rt.run()
    assert rt.screen == "menu"
    return rt


def first_install(script: str, server=None, **kw) -> Runtime:
    rt = base.boot(script, server, **kw)
    rt.run()
    return rt


# ----------------------------------------------------------------------------
# 1. first-run experience
# ----------------------------------------------------------------------------
def test_first_run_screens_tell_what_happens_and_what_to_press(script):
    rt = base.boot(script)
    assert rt.shows("Bitte warten"), "first screen must not be blank"
    rt.tick()
    t = rt.screen_text()
    assert "Willkommen!" in t and "Installiere" in t and "esc = abbrechen" in t
    while rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install":
        rt.tick()
    t = rt.screen_text()
    assert "Selbsttest" in t and "esc = überspringen" in t
    rt.run()
    t = rt.screen_text()
    assert rt.screen == "done"
    assert "6 Funktionen sind installiert." in t and "Selbsttest: 17 von 17 OK" in t
    assert "Jetzt speichern: ctrl + S" in t, "the user must be told to save (exact key names)"
    assert "enter = Hauptmenü" in t
    assert rt.changed, "document.markChanged: closing the document offers to save"
    rt.press("enter")
    assert rt.screen == "menu"
    healthy(rt)


def test_every_screen_has_a_footer_with_key_hints(script, data):
    rt = installed(script, data)
    seen = {}

    def note():
        seen[rt.screen] = footer(rt)

    note()                                                 # menu
    rt.press("down"); rt.press("down"); rt.press("down"); rt.press("enter"); note()     # list
    rt.press("enter"); note()                              # form
    calc(rt); note()                                       # result
    rt.server.vars["x"] = 1
    open_function(rt, "kreis"); calc(rt); note()           # xask
    rt.press("esc")
    rt.eval("APP.App.openTools()"); rt.paint(); note()     # tools
    rt.menu(2, 3); note()                                  # report
    rt.press("help"); note()                               # help
    assert set(seen) == {"menu", "list", "form", "result", "xask", "tools", "report", "help"}
    for screen, foot in seen.items():
        assert "=" in foot, "screen %s has no key hint in the footer: %r" % (screen, foot)
        assert re.search(r"\b(enter|esc)\b", foot), (screen, foot)
    healthy(rt)


# fixed finding UX-03 [medium]: done page says 'Danach enter drücken: Hauptmenü' while enter opens the report
def test_done_page_text_agrees_with_what_enter_does(script):
    bad = samples.sample_server()
    bad.canned["zinseszins(2000,0.06,6,x)[4,2]"] = 2836.9
    rt = first_install(script, bad)
    assert rt.screen == "done" and rt.shows("Selbsttest: 16 von 17 OK")
    said_menu = any("enter" in t and "Hauptmenü" in t for t in body(rt))
    assert rt.shows("Danach enter drücken: Bericht ansehen") and not said_menu
    assert footer(rt) == "enter = Bericht | esc = Hauptmenü"
    # with problems the page is short enough for the screen: the 'Info' line is visible without scrolling
    assert rt.eval("APP.S.done.max") == 0 and any(t.startswith("Info: Variante A") for t in rt.texts())
    # ... and whenever a finished page is longer than the window the footer says that it scrolls
    for size in ((318, 212), (318, 150), (318, 106)):
        rt.resize(*size)
        rt.paint()
        rt.paint()
        assert (rt.eval("APP.S.done.max") > 0) == ("| Pfeile" in footer(rt)), size
    assert rt.eval("APP.S.done.max") > 0
    rt.resize(318, 212)
    rt.press("enter")
    assert not (said_menu and rt.screen != "menu"), \
        "the page says enter leads to the main menu, but enter opened %r" % rt.screen
    assert rt.screen == "report"


def test_done_page_without_problems_says_enter_is_the_main_menu(script):
    rt = first_install(script)
    assert rt.shows("Danach enter drücken: Hauptmenü") and footer(rt).startswith("enter = Hauptmenü")
    rt.press("enter")
    assert rt.screen == "menu"


# fixed finding UX-04 [medium]: after a user cancel the page asks to pass on a report instead of saying how to continue
def test_cancelled_installation_tells_how_to_continue(big_script):
    rt = base.boot(big_script, samples.synthetic_server())
    for _ in range(6):
        rt.tick()
    rt.press("esc")
    rt.run()
    assert rt.screen == "done" and rt.shows("Installation abgebrochen")
    t = rt.screen_text()
    assert "Neu installieren" in t, "the user is not told how to finish the installation"
    assert "Bericht ansehen" not in t, "a deliberate cancel is not a problem to report"
    assert rt.texts()[0] == "MATHE - abgebrochen" and "bitte lesen" not in t
    assert "enter = jetzt fertig installieren" in rt.texts()
    assert footer(rt).startswith("enter = fertig installieren | esc = Hauptmenü")
    assert "Jetzt speichern" not in t
    # enter continues: only what is missing is installed, then the self-test runs
    done = rt.eval("APP.S.inst.ok")
    defines = rt.server.count("Define")
    rt.press("enter")
    assert rt.screen == "install"
    rt.run()
    assert rt.screen == "done" and rt.shows("251 Funktionen sind installiert.")
    assert rt.server.count("Define") - defines == 251 - done + 1, "one probe + the missing definitions"
    assert rt.shows("Selbsttest: 500 von 500 OK") and rt.eval("APP.S.inst.cancelled") is False
    healthy(rt)


# fixed finding UX-13 [low]: the full stop of 'Installation abgebrochen (22 von 251).' wraps onto a line of its own
def test_cancel_headline_does_not_leave_an_orphan_full_stop(big_script):
    rt = Runtime(big_script, samples.synthetic_server(), metrics=PilMetrics())
    rt.boot()
    for _ in range(8):
        rt.tick()
    rt.press("esc")
    rt.run()
    assert rt.screen == "done"
    assert "." not in [t.strip() for t in rt.texts()]


# ----------------------------------------------------------------------------
# 2. installation: cancel, re-install, permanent failures
# ----------------------------------------------------------------------------
def test_cancel_in_the_middle_of_install_then_reinstall_completes(big_script, big_data):
    rt = base.boot(big_script, samples.synthetic_server())
    for _ in range(5):
        rt.tick()
    assert 0 < rt.eval("APP.S.inst.i") < 251
    rt.press("esc")
    rt.run()
    done_before = rt.eval("APP.S.inst.ok")
    assert rt.screen == "done" and rt.eval("APP.S.inst.cancelled") is True
    rt.press("esc")
    assert rt.screen == "menu", "the user is never trapped after a cancel"
    # a function that was not reached says so in plain German
    open_function(rt, "fn200")
    calc(rt)
    assert rt.shows("nicht") and any("Neu" in t or "neu" in t for t in rt.texts())
    # re-install from the menu finishes the job
    rt.eval("APP.App.openTools()")
    rt.paint()
    assert rt.shows("Installiert: %d von 251 Funktionen" % done_before)
    rt.press("down")
    rt.press("enter")
    assert rt.screen == "confirm", "a re-installation asks first"
    rt.press("enter")
    rt.run()
    assert rt.screen == "done" and rt.shows("251 Funktionen sind installiert.")
    assert rt.eval("APP.S.inst.present") is True
    healthy(rt)


def test_cancel_in_the_middle_of_selftest_and_run_it_again(big_script, big_data):
    rt = installed(big_script, big_data, samples.synthetic_server())
    rt.eval("APP.App.openTools()")
    rt.paint()
    rt.press("enter")
    for _ in range(4):
        rt.tick()
    rt.press("esc")
    rt.run()
    assert rt.screen == "report"
    assert any(t.startswith("Selbsttest abgebrochen:") for t in rt.texts())
    rt.press("esc")
    rt.press("enter")
    rt.run()
    assert rt.shows("Selbsttest: 500 von 500 OK")
    healthy(rt)


def test_keys_during_install_and_selftest_do_no_harm(big_script):
    """'Bitte warten, nichts dr\u00fccken' - and when the user presses keys anyway nothing breaks."""
    rt = base.boot(big_script, samples.synthetic_server())
    for key in ("enter", "tab", "down", "up", "left", "right", "del", "clear", "copy", "paste", "help"):
        rt.press(key)
        rt.char("7")
        rt.tick()
    assert rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install"
    rt.menu(1, 1); rt.menu(1, 2); rt.menu(1, 3); rt.menu(2, 1); rt.menu(2, 2); rt.menu(2, 3)
    assert rt.screen == "install", "the tool palette (menu key) cannot interrupt the installation"
    while rt.eval("APP.S.prog.mode") == "install" and rt.screen == "install":
        rt.tick()
    for key in ("enter", "tab", "down", "help"):            # now the self-test is running
        rt.press(key)
        rt.tick()
    rt.menu(2, 1); rt.menu(2, 2)
    rt.run()
    assert rt.screen == "done" and rt.shows("251 Funktionen sind installiert.")
    assert rt.shows("Selbsttest: 500 von 500 OK")
    assert rt.server.count("Define") == 252, "one probe + 251 definitions: nothing was started twice"
    healthy(rt)


# fixed finding ROB-01 [medium]: a function that can never be defined makes EVERY start re-install everything
def test_permanent_failure_of_one_function_does_not_reinstall_on_every_start(script, data):
    server = samples.sample_server()
    server.fail_names.add("kreis")                         # the device rejects this one definition
    rt = first_install(script, server)
    assert rt.screen == "done" and rt.shows("Nur 5 von 6 Funktionen installiert!")
    rt.press("esc")
    state = rt.save()                                      # ctrl + S
    defines = server.count("Define")
    rt2 = Runtime(script, server, metrics=SimpleMetrics())  # the saved document is opened again
    rt2.boot(state=state)
    rt2.run()
    assert server.count("Define") == defines, "the whole library was installed again"
    assert rt2.screen == "menu"


# fixed finding ROB-02 [medium]: after a restart the status says everything is installed although a definition failed
def test_install_status_after_restart_still_knows_the_failure(script, data):
    server = samples.sample_server()
    server.fail_names.add("zinseszins")                    # not one of the sampled functions of Inst.present()
    rt = first_install(script, server)
    assert rt.shows("Nur 5 von 6 Funktionen installiert!")
    rt.press("esc")
    state = rt.save()
    rt2 = Runtime(script, server, metrics=SimpleMetrics())
    rt2.boot(state=state)
    rt2.run()
    assert rt2.screen == "menu"
    rt2.eval("APP.App.openTools()")
    rt2.paint()
    assert not rt2.shows("Installiert: 6 von 6 Funktionen"), "zinseszins is still missing"
    assert rt2.shows("Installiert: 5 von 6 Funktionen")


# fixed finding ROB-03 [medium]: a cancelled RE-install reports '16 von 251 installiert' although all functions still exist
def test_cancelled_reinstall_does_not_claim_that_functions_are_missing(big_script, big_data):
    rt = installed(big_script, big_data, samples.synthetic_server())
    rt.eval("APP.App.openTools()")
    rt.paint()
    rt.press("down")
    rt.press("enter")
    assert rt.screen == "confirm" and rt.server.count("Define") == 0, "'Neu installieren' asks first"
    assert rt.shows("Alles neu installieren?") and footer(rt) == "enter = ja | esc = nein"
    rt.press("enter")
    for _ in range(5):
        rt.tick()
    assert 0 < rt.eval("APP.S.inst.i") < 251
    rt.press("esc")
    rt.run()
    assert len(rt.server.funcs) == 251, "nothing was removed: every function is still defined"
    assert rt.screen == "done"
    t = " ".join(rt.texts())
    assert "Neuinstallation abgebrochen - die vorhandenen Funktionen bleiben erhalten." in t
    assert "251 Funktionen sind installiert." in t and "bitte lesen" not in t and "Bericht ansehen" not in t
    assert footer(rt).startswith("enter = Hauptmenü")
    rt.press("esc")
    rt.eval("APP.App.openTools()")
    rt.paint()
    line = next(t for t in rt.texts() if t.startswith("Installiert:"))
    assert line == "Installiert: 251 von 251 Funktionen", line
    assert rt.last_frame.color_of("Installiert:") == GREEN
    # ... and the saved document opens in the main menu without installing again
    state = rt.save()
    defines = rt.server.count("Define")
    rt2 = Runtime(big_script, rt.server, metrics=SimpleMetrics())
    rt2.boot(state=state)
    rt2.run()
    assert rt2.screen == "tools" and rt.server.count("Define") == defines
    assert rt2.shows("Installiert: 251 von 251 Funktionen")
    healthy(rt)


# ----------------------------------------------------------------------------
# 3. self-test report: can the user see exactly what failed?
# ----------------------------------------------------------------------------
def test_report_names_function_expected_got_and_the_expression(script, data):
    bad = samples.sample_server()
    bad.canned["zinseszins(2000,0.06,6,x)[4,2]"] = 2836.9
    for expr in ("kreis(x,50,x)[1,2]", "kreis(x,50,x)[2]", "approx(kreis(x,50,x))", "kreis(x,50,x)"):
        bad.canned[expr] = CalcErr(260)
    bad.canned["kreis(x,x,x)"] = "ok"
    rt = first_install(script, bad)
    assert rt.screen == "done" and rt.shows("Selbsttest: 14 von 17 OK")
    assert rt.last_frame.color_of("Selbsttest: 14 von 17 OK") == RED
    assert footer(rt).startswith("enter = Bericht | esc = Hauptmenü")
    rt.press("enter")
    assert rt.screen == "report"
    report = rt.eval("APP.Rep.text()")
    lines = report.split("\n")
    assert lines[0] == "Selbsttest: 14 von 17 OK", "the first line is the summary"
    assert "zinseszins: erwartet 2837.03822451, erhalten 2836.9" in lines
    assert "   zinseszins(2000,0.06,6,x)[4,2]" in lines, "the failing expression is listed"
    assert "kreis: Fehler 260" in lines
    assert "kreis: erwartet Fehler..., erhalten ok" in lines
    assert any(l.startswith("Variante A") for l in lines) and "Tabellenform: Matrix" in lines
    assert any("hw 3" in l and "API 2.0" in l and "318x212" in l for l in lines), "device line"
    assert "Die genannten Funktionen nicht verwenden; die übrigen sind nutzbar." in lines
    # every line of the report can be reached by scrolling and nothing is cut off
    seen = set()
    for _ in range(60):
        seen.update(rt.texts())
        rt.press("down")
    joined = " ".join(seen)
    for l in lines:
        for word in l.split():
            assert word in joined, "report word %r never appeared on screen" % word
    rt.press("copy")
    assert rt.clipboard == report and rt.shows("Bericht kopiert")
    healthy(rt)


def test_report_with_many_failures_stays_usable(big_script, big_data):
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    orig = server._compute

    def wrong(expr):
        if "[2,2]" in expr and "fn0" in expr:              # 99 functions give a wrong value
            return 12345.678901234
        return orig(expr)

    server._compute = wrong
    rt = Runtime(big_script, server, metrics=PilMetrics())
    rt.boot()
    rt.run()
    rt.eval("APP.App.openTools()")
    rt.paint()
    rt.press("enter")
    for _ in range(3):
        rt.tick()
    assert rt.shows("1 Fehler bisher") or any("Fehler bisher" in t for t in rt.texts()), "failures count up live"
    rt.run()
    assert rt.screen == "report" and rt.shows("Selbsttest: 401 von 500 OK")
    assert rt.shows("fn001: erwartet 6, erhalten 12345.6789012")
    # the short installation / device block comes before the long list of failures
    first_page = rt.texts()
    assert "251 von 251 Funktionen installiert" in first_page and "Tabellenform: Matrix" in first_page
    assert "LibPub: 251 von 251" in first_page and any(t.startswith("Ger\u00e4t: hw 3") for t in first_page)
    seen = set()
    for _ in range(40):
        seen.update(rt.texts())
        rt.press("right")                                  # 8 lines per press
    seen.update(rt.texts())
    assert any(t.startswith("... und 59 weitere: fn041, fn042") for t in seen)
    assert rt.shows("Die genannten Funktionen nicht"), "the end of the report is reachable"
    state = rt.save()
    assert len(state["test"]["fails"]) == 40 and state["test"]["nfails"] == 99
    assert state["test"]["more"] == ["fn%03d" % i for i in range(41, 100)]
    healthy(rt)


# fixed finding UX-10 [medium]: only 40 failures are listed; the names of the other failed functions are lost
def test_report_names_every_failed_function(big_script, big_data):
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    orig = server._compute
    server._compute = lambda expr: 1.5 if ("[2,2]" in expr and "fn0" in expr) else orig(expr)
    rt = base.boot(big_script, server)
    rt.run()
    rt.menu(2, 1)
    rt.run()
    report = rt.eval("APP.Rep.text()")
    assert "Selbsttest: 401 von 500 OK" in report
    missing = [n for n in ("fn%03d" % i for i in range(1, 100)) if n not in report]
    assert missing == [], "failed functions that the report does not mention: %s ..." % missing[:5]
    # ... also in the text that ctrl + C copies and after the saved document is opened again
    rt.press("copy")
    assert rt.clipboard == report
    state = rt.save()
    rt2 = Runtime(big_script, server, metrics=SimpleMetrics())
    rt2.boot(state=state)
    rt2.run()
    assert rt2.screen == "report" and rt2.eval("APP.Rep.text()") == report
    healthy(rt2)


def test_report_groups_several_failures_of_one_function(big_script, big_data):
    """Two detailed entries per function at most, so that 40 entries cover many functions."""
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    orig = server._compute
    server._compute = lambda expr: 1.5 if ("[" in expr and "fn" in expr and "getType" not in expr) else orig(expr)
    rt = base.boot(big_script, server)
    rt.run()
    rt.menu(2, 1)
    rt.run()
    lines = rt.eval("APP.Rep.text()").split("\n")
    assert lines[0] == "Selbsttest: 0 von 500 OK"
    detailed = [l for l in lines if "erwartet" in l]
    assert len(detailed) == 40 and len({l.split(":")[0] for l in detailed}) == 20
    more = next(l for l in lines if l.startswith("... und 460 weitere: "))
    assert "fn021" in more and "fn250" in more and "fn020" not in more
    assert more.count("fn100") == 1, "every function is named once"


# fixed finding UX-16 [low]: the report page does not say that ctrl + C copies the report
def test_report_footer_mentions_copy(script, data):
    rt = installed(script, data)
    rt.menu(2, 3)
    assert rt.screen == "report"
    assert "ctrl + C" in footer(rt)
    assert footer(rt) == "Pfeile = blättern | ctrl + C = kopieren | esc"
    assert "ctrl + C kopiert den ganzen Bericht (einfügen mit ctrl + V, z. B. in Notes)." in rt.eval("APP.Rep.text()")


def test_install_failure_lines_have_a_legend_and_total_failure_a_next_step(script):
    hard = samples.sample_server()
    hard.fail_names.add("geomittel")
    rt = first_install(script, hard)
    lines = rt.eval("APP.Rep.text()").split("\n")
    i = lines.index("geomittel: Fehler A910 B910 C910 D910")
    assert lines[i - 2:i] == ["Fehler bei der Installation", "Buchstabe = Variante, Zahl = Fehlercode"]
    none = first_install(script, samples.sample_server(accept_define=False))
    assert none.screen == "done" and none.shows("Die Installation hat nicht funktioniert.")
    t = " ".join(none.texts())
    assert "Dokument schließen, den Rechner neu starten und das Dokument noch einmal öffnen." in t
    assert "Hilft das nicht: den Bericht ansehen." in t
    assert footer(none).startswith("enter = Bericht | esc = Hauptmenü")
    healthy(none)


# ----------------------------------------------------------------------------
# 4. form input: empty, very long, multi-byte, comma, pre-filled values
# ----------------------------------------------------------------------------
def test_empty_and_blank_fields_are_caught_before_the_math_server(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    calls = len(rt.math_calls)
    rt.press("clear")
    rt.press("enter")
    assert rt.screen == "form" and rt.shows("Feld r ist leer (gesuchte Größe: x)")
    assert rt.last_frame.color_of("Feld r ist leer") == RED
    assert rt.shows("Aufruf: kreis(?,x,x)")
    rt.type_text("   ")
    rt.press("enter")
    assert rt.screen == "form" and rt.shows("Feld r ist leer (gesuchte Größe: x)")
    assert len(rt.math_calls) == calls
    healthy(rt)


def test_multibyte_characters_are_edited_as_whole_characters(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    open_function(rt, "kreis")
    rt.press("clear")
    for ch in ("√(", "2", ")", "*", "π", MINUS, "1"):
        rt.char(ch)
    assert fields(rt)[0] == "√(2)*π" + MINUS + "1"
    assert rt.shows("Aufruf: kreis(√(2)*π" + MINUS + "1,x,x)")
    rt.press("del")                                        # removes "1"
    rt.press("del")                                        # removes the 3-byte minus sign as ONE character
    rt.press("left")                                       # caret before pi
    rt.press("del")                                        # removes "*"
    assert fields(rt)[0] == "√(2)π"
    for t in rt.texts():
        t.encode("utf-8")
        assert "�" not in t
    rt.char("äöüß€" + chr(0x1F600))
    assert fields(rt)[0] == "√(2)äöüß€" + chr(0x1F600) + "π"
    calc(rt)
    assert rt.server.log[-1][1].startswith("kreis(√(2)") or any("kreis(√(2)" in e for _, e in rt.server.log)
    healthy(rt)


def test_very_long_input_is_capped_and_stays_inside_the_field(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    open_function(rt, "kreis")
    rt.press("clear")
    rt.type_text("1234567890" * 30)
    assert len(fields(rt)[0]) == 200, "input is limited to 200 characters"
    assert rt.overflows == []
    call = next(t for t in rt.texts() if t.startswith("Aufruf:"))
    assert call.endswith("..."), "the call line is shortened with an ellipsis"
    for _ in range(250):
        rt.press("left")
    assert rt.eval("APP.S.form.fields[1].caret") == 0
    shown = [t for t in rt.texts() if t.startswith("12345678901234567890")]
    assert shown, "the beginning of the text is visible again"
    calc(rt)
    assert rt.screen == "result"
    rt.clipboard = "9" * 5000
    rt.press("esc")
    rt.press("paste")
    assert len(fields(rt)[0]) == 200
    healthy(rt)


def test_decimal_comma_is_explained(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    rt.press("down")
    rt.press("clear")
    rt.type_text("0,06")
    rt.press("enter")
    assert rt.screen == "form" and rt.shows("Feld i: Punkt statt Komma verwenden (0.5)")
    healthy(rt)


# fixed finding UX-02 [medium]: typing into a pre-filled field appends to the example value (2000 -> 20005000)
def test_typing_into_a_prefilled_field_replaces_the_example(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    assert fields(rt)[0] == "2000"
    rt.type_text("5000")
    assert fields(rt)[0] == "5000", "a beginner types the own value and gets %s" % fields(rt)[0]
    assert "ctrl + del = leeren" in footer(rt)
    # the next field is selected as well; arrow keys and del keep the value and edit it
    rt.press("tab")
    assert rt.eval("APP.S.form.fields[2].sel") is True
    sel_bg = [op for op in rt.last_frame.ops if op[0] == "fillRect" and op[5] == (200, 222, 255)]
    assert sel_bg, "the selected value is drawn highlighted"
    rt.press("del")
    assert fields(rt)[1] == "0.0", "del removes one character, not the whole value"
    rt.type_text("45")
    assert fields(rt)[1] == "0.045"
    rt.press("tab")
    rt.press("right")
    rt.type_text("0")
    assert fields(rt)[2] == "60", "after an arrow key typing appends"
    # pasting replaces a selected value too, and coming back from the result selects again
    rt.press("tab")
    rt.clipboard = "x"
    rt.press("paste")
    assert fields(rt)[3] == "x"
    calc(rt)
    assert rt.screen == "result"
    rt.press("esc")
    assert rt.eval("APP.S.form.focus") == 4 and rt.eval("APP.S.form.fields[4].sel") is True
    healthy(rt)


def test_field_with_a_rejected_value_is_not_selected(script, data):
    """After 'Punkt statt Komma' the value is to be corrected: typing must not wipe it."""
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    rt.press("down")
    rt.type_text("0,06")
    rt.press("up")
    rt.press("enter")
    assert rt.shows("Feld i: Punkt statt Komma verwenden (0.5)") and rt.eval("APP.S.form.focus") == 2
    assert rt.eval("APP.S.form.fields[2].sel") is False
    rt.press("del"); rt.press("del"); rt.press("del")
    rt.type_text(".06")
    assert fields(rt)[1] == "0.06"


def test_form_with_30_parameters_scrolls_and_evaluates():
    """The catalog has at most 6 parameters; 30 must still not break the form."""
    rt = custom_app([custom_function("viele", 30)])
    open_function(rt, "viele")
    assert len(fields(rt)) == 30 and rt.shows("p1") and not rt.shows("p30")
    for _ in range(29):
        rt.press("tab")
    assert rt.eval("APP.S.form.focus") == 30 and rt.shows("p30") and rt.shows("p30: Gr\u00f6\u00dfe 30")
    rt.press("clear")
    rt.type_text("100")
    rt.press("down")
    assert rt.eval("APP.S.form.focus") == 1 and rt.shows("p1"), "wraps to the first field"
    rt.press("up")
    assert rt.eval("APP.S.form.focus") == 30
    calc(rt)
    assert rt.screen == "result" and rt.shows(str(sum(range(1, 30)) + 100))
    call = "viele(" + ",".join(str(k) for k in range(1, 30)) + ",100)"
    assert ("evalStr", call) in rt.server.log
    rt.press("copy")
    assert rt.clipboard == call
    healthy(rt)


def test_form_with_long_labels_never_overflows():
    long_desc = "Eine ausf\u00fchrliche Erkl\u00e4rung der Gr\u00f6\u00dfe Nummer %d, die viel l\u00e4nger ist als die Zeile breit"
    long_kurz = "Eine Funktion mit einer wirklich sehr langen Kurzbeschreibung, die \u00fcber mehr als drei Zeilen reicht, " * 2
    rt = custom_app([custom_function("lang%d" % n, n, long_kurz, None, long_desc) for n in (1, 2, 4, 6)])
    for n in (1, 2, 4, 6):
        open_function(rt, "lang%d" % n)
        for _ in range(n):
            rt.press("tab")
        assert any(t.endswith("...") for t in rt.texts()), "cut texts end with an ellipsis"
    rt.eval("APP.App.goMenu()")
    rt.paint()
    rt.type_text("lang")
    assert rt.overflows == []
    healthy(rt)


# fixed finding UX-05 [medium]: with 5 or 6 parameters the description shrinks to one cut line; the 'hinweis' text is shown nowhere
@pytest.mark.parametrize("npar", [5, 6])
def test_hinweis_and_full_description_are_readable_in_every_form(npar):
    kurz = "Zinseszins Kn=K0\u00b7(1+i)^n \u2013 gesuchte Gr\u00f6\u00dfe als x eingeben"       # 58 characters (limit: 70)
    hinweis = "Winkel immer in Grad eingeben, nicht im Bogenma\u00df!"
    rt = custom_app([custom_function("hin", npar, kurz, hinweis)])
    rt.type_text("hin")
    seen = set(rt.texts())                                 # function list with its description panel
    rt.press("enter")
    assert rt.screen == "form"
    for _ in range(npar + 1):                              # look at the form with every field focused
        seen.update(rt.texts())
        rt.press("tab")
    everything = " ".join(seen)
    assert "Bogenma\u00df" in everything, "the hinweis line of the function is not shown anywhere"
    assert "als x" in " ".join(t for t in seen if "Zinseszins" in t) or "als x eingeben" in everything
    # the form itself shows the hinweis on a line of its own, in the warn colour
    rt.paint()
    hint = [op for op in rt.last_frame.text_ops() if op[1].startswith("Winkel immer in Grad")]
    assert len(hint) == 1 and hint[0][8] == (165, 85, 0)
    assert not any("eingeben Winkel" in t for t in rt.texts()), "kurz and hinweis are not glued together"
    healthy(rt)


@pytest.mark.parametrize("npar", [1, 3, 6])
def test_description_page_shows_everything_in_full(npar):
    """ctrl + trig (or menu > Beschreibung) in a list or a form: syntax, kurz, hinweis, all parameters."""
    kurz = "Zinseszins Kn=K0\u00b7(1+i)^n \u2013 gesuchte Gr\u00f6\u00dfe als x eingeben"
    hinweis = "Winkel immer in Grad eingeben, nicht im Bogenma\u00df!"
    desc = "Eine ausf\u00fchrliche Erkl\u00e4rung der Gr\u00f6\u00dfe Nummer %d, die viel l\u00e4nger ist als die Zeile breit"
    rt = custom_app([custom_function("hin", npar, kurz, hinweis, desc)])

    def read_page() -> str:
        assert rt.screen == "info" and rt.texts()[0] == "hin - Beschreibung"
        assert footer(rt) == "Pfeile = bl\u00e4ttern | esc = zur\u00fcck"
        seen: list[str] = []
        for _ in range(40):
            for t in rt.texts():
                if t not in seen:
                    seen.append(t)
            rt.press("down")
        return " ".join(x.strip() for x in seen)

    rt.type_text("hin")
    rt.press("help")                                       # from the list
    page = read_page()
    assert "hin(" + ",".join("p%d" % k for k in range(1, npar + 1)) + ")" in page
    assert "Zinseszins Kn=K0\u00b7(1+i)^n - gesuchte Gr\u00f6\u00dfe als x eingeben" in page
    assert hinweis in page
    for k in range(1, npar + 1):
        assert ("p%d: " % k + desc % k + " (z. B. %d)" % k) in page, "parameter %d is not explained in full" % k
    assert "Beispiel" in page and "Im Calculator: hin(" in page
    assert rt.overflows == []
    rt.press("esc")
    assert rt.screen == "list"
    rt.press("enter")
    rt.menu(1, 4)                                          # from the form: menu > Beschreibung der Funktion
    assert rt.screen == "info"
    rt.press("help")                                       # ctrl + trig again: the general help
    assert rt.screen == "help"
    rt.press("esc")
    assert rt.screen == "info"
    rt.press("enter")
    assert rt.screen == "form"
    state = rt.save()
    rt.press("help")
    assert rt.save()["screen"] == state["screen"] == "form", "the description page is saved as its form"
    healthy(rt)


def test_list_panel_shows_the_hinweis(script, data):
    rt = custom_app([custom_function("hin", 2, "Kurztext", "Winkel immer in Grad eingeben, nicht im Bogenma\u00df!"),
                     custom_function("ohne", 2, "Kurztext ohne Hinweis")])
    rt.type_text("hin")
    ops = [op for op in rt.last_frame.text_ops() if "Winkel immer" in op[1] or "Bogenma" in op[1]]
    assert ops and all(op[8] == (165, 85, 0) for op in ops), "hinweis in the warn colour"
    assert "Bogenma\u00df!" in " ".join(op[1] for op in ops), "... and in full"
    healthy(rt)


def test_hinweis_is_shown_when_the_form_has_room():
    rt = custom_app([custom_function("hin", 3, "Kurztext", "Winkel immer in Grad eingeben, nicht im Bogenma\u00df!")])
    open_function(rt, "hin")
    assert "Bogenma\u00df!" in " ".join(rt.texts())
    healthy(rt)


# fixed finding UX-07 [low]: '1,2,3' in a list field gives the decimal-comma hint instead of asking for {1,2,3}
def test_comma_hint_in_a_list_field_mentions_braces(script, data):
    rt = installed(script, data)
    open_function(rt, "geomittel")
    rt.press("clear")
    rt.type_text("1,2,3")
    rt.press("enter")
    note = next(t for t in rt.texts() if t.startswith("Feld liste"))
    assert "{" in note, note
    assert note == "Feld liste: Liste in { } schreiben, z. B. {1,2,3}"
    rt.press("clear")
    rt.type_text("{1,2,3}")
    calc(rt)
    assert rt.screen == "result", "commas inside the braces are fine"
    healthy(rt)


def test_comma_hint_in_a_matrix_field_mentions_brackets():
    src = custom_function("mat", 1)
    src.params[0]["e"] = "[1,2;3,4]"
    src.example = "mat([1,2;3,4])"
    rt = custom_app([src])
    open_function(rt, "mat")
    rt.type_text("1,2")
    rt.press("enter")
    assert rt.shows("Feld p1: Matrix in [ ] schreiben, z. B. [1,2;3,4]")


# fixed finding UX-15 [low]: the help page does not tell how to type { } [ ] on the handheld (ctrl + ) / ctrl + ( )
def test_help_explains_how_to_type_braces(script, data):
    rt = installed(script, data)
    rt.press("help")
    seen = set()
    for _ in range(80):
        seen.update(rt.texts())
        rt.press("down")
    assert any("{" in t for t in seen)
    page = " ".join(seen)
    for part in ("Zeichen eingeben", "{ } = ctrl + )", "[ ] = ctrl + (", "Taste ?!", "\\ = shift + \u00f7",
                 "shift + tab", "Ordner MyLib"):
        assert part in page, part


# ----------------------------------------------------------------------------
# 5. results: huge matrix, long values, garbage, error numbers
# ----------------------------------------------------------------------------
def test_huge_matrix_scrolls_in_both_directions(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    big = Mat([[(r * 10 + c) * 1234.56789012 for c in range(10)] for r in range(25)])
    result_of(rt, big)
    assert rt.eval("APP.S.result.view.kind") == "grid"
    assert rt.shows("0") and rt.shows("1234.56789")
    assert footer(rt) == "Pfeile rechts/links = weitere Spalten | esc"
    info = next(t for t in rt.texts() if t.startswith("Spalten "))
    assert re.fullmatch(r"Spalten 1-\d von 10", info), info
    assert rt.shows(">>") and not rt.shows("<<")
    for _ in range(12):
        rt.press("right")
    assert rt.shows("11111.11101"), "last column (row 1: 9 * 1234.56789012)"
    info = next(t for t in rt.texts() if t.startswith("Spalte"))
    assert info.endswith("10 von 10") or re.fullmatch(r"Spalten \d-10 von 10", info), info
    assert rt.shows("<<") and not rt.shows(">>")
    assert "10" in rt.texts(), "column numbers in the head row"
    for _ in range(40):
        rt.press("down")
    assert rt.shows("307407.4046"), "last cell (249 * 1234.56789012)"
    for _ in range(12):
        rt.press("left")
    for _ in range(40):
        rt.press("up")
    assert rt.eval("APP.S.result.view.col") == 1 and rt.eval("APP.S.result.scroll") == 0
    healthy(rt)


# fixed finding UX-01 [high]: a matrix wider than the page is cut off without any sign that columns are hidden
def test_wide_matrix_shows_that_columns_are_hidden(script, data):
    """A matrix must never look complete when it is not: all cells are on the page, or the page says what is hidden."""
    rt = installed(script, data, metrics=PilMetrics())
    m = Mat([[round(math.sin(r * 4 + c + 1) * 1000, 7) for c in range(4)] for r in range(4)])
    texts = result_of(rt, m)
    cells = [t for t in body(rt) if re.match("^[%s\\d]+\\.\\d+$" % MINUS, t)]
    hidden = rt.eval("APP.S.result.view.more")
    if hidden:
        # the reader needs a visible cue: column numbers / 'Spalte 1-2 von 4' / an arrow marker
        cue = [t for t in texts if re.search("Spalte|von 4|►|" + chr(0x25B6) + "|→|>>", t)]
        assert cue, "4x4 matrix is shown as %d numbers, the page gives no hint: %r" % (len(cells), footer(rt))
    else:
        assert len(cells) == 16, "no column is hidden, so all 16 cells must be on the page: %r" % cells
    # here: the small font and 6 digits make all four columns fit, and the page says that it rounded
    assert hidden is False and rt.eval("APP.S.result.view.digits") == 6
    assert "841.471" in texts and MINUS + "958.924" in texts
    note = [op for op in rt.last_frame.text_ops() if op[1] == "Zahlen auf 6 Stellen gerundet."]
    assert note and note[0][8] == (165, 85, 0), "rounding is announced in the warn colour"
    # a plain matrix has column numbers in the head row and row numbers at the left
    head = [op for op in rt.last_frame.text_ops() if op[1] in "1234" and op[6] == "b"]
    rows = [op for op in rt.last_frame.text_ops() if op[1] in "1234" and op[6] == "r" and op[2] == 5]
    assert [op[1] for op in head] == ["1", "2", "3", "4"] and len({op[3] for op in head}) == 1
    assert [op[1] for op in rows] == ["1", "2", "3", "4"]
    assert rt.overflows == []
    healthy(rt)


def test_matrix_too_wide_for_any_font_is_paged_with_markers(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    m = Mat([[round(math.sin(r * 8 + c + 1) * 100000, 4) for c in range(8)] for r in range(3)])
    texts = result_of(rt, m)
    V = lambda key: rt.eval("APP.S.result.view." + key)    # noqa: E731
    assert V("more") is True and V("paged") is True and V("ncol") == 8
    first, last = V("first"), V("last")
    assert first == 1 and 2 <= last < 8
    assert "Spalten 1-%d von 8" % last in texts, "the title bar says which columns are on the page"
    assert ">>" in texts and "<<" not in texts
    assert footer(rt) == "Pfeile rechts/links = weitere Spalten | esc"
    assert "Zahlen auf" not in " ".join(texts), "pages of columns show all digits"
    head = [op[1] for op in rt.last_frame.text_ops() if op[6] == "b" and op[1].isdigit()]
    assert head == [str(c) for c in range(1, last + 1)], "column numbers of the visible columns"
    seen_cols = set(range(first, last + 1))
    for _ in range(10):
        rt.press("right")
        seen_cols.update(range(V("first"), V("last") + 1))
    assert seen_cols == set(range(1, 9)), "every column can be reached"
    assert V("last") == 8 and V("more") is False
    texts = rt.texts()
    assert "<<" in texts and ">>" not in texts
    assert any(t.startswith("Spalte") and t.endswith("von 8") for t in texts)
    for _ in range(10):
        rt.press("left")
    assert V("col") == 1 and "<<" not in rt.texts()
    assert rt.overflows == []
    healthy(rt)


def test_label_table_with_three_columns_gets_column_numbers_only_when_paged(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    small = Mat([["Seite a", 3, 4.5], ["Seite b", 4, 6.25]])
    texts = result_of(rt, small)
    assert rt.eval("APP.S.result.view.labelCol") is True and rt.eval("APP.S.result.view.paged") is False
    assert "Spalte" not in " ".join(texts) and ">>" not in texts
    wide = Mat([["Zeile %d" % r] + [1234567.891 * (r + c) for c in range(9)] for r in range(1, 4)])
    texts = result_of(rt, wide)
    assert rt.eval("APP.S.result.view.paged") is True
    assert any(t.startswith("Spalten 1-") and t.endswith("von 9") for t in texts) and ">>" in texts
    assert "Zeile 1" in texts, "the label column stays on every page"
    rt.press("right")
    assert "Zeile 1" in rt.texts() and "<<" in rt.texts()
    healthy(rt)


def test_long_values_wrap_and_long_labels_are_shortened(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    long = Mat([["Ein sehr langer Beschriftungstext Nummer %d" % i,
                 Exact("(1234567890123456789*√(%d)+987654321*π^%d)/(1234567*x^%d-1)" % (i, i, i),
                       1234567.891234 * i)] for i in range(1, 9)])
    texts = result_of(rt, long)
    assert rt.overflows == []
    assert any(t.startswith("Ein sehr langer") and t.endswith("...") for t in texts)
    assert any(t.startswith("~ 1234567.891") for t in texts), "decimal value on its own line"
    assert rt.eval("APP.S.result.max") > 0 and "Pfeile = blättern" in footer(rt)
    seen = set()
    for _ in range(60):
        seen.update(rt.texts())
        rt.press("down")
    assert any("√(8)" in t for t in seen), "the last row is reachable"
    texts = result_of(rt, Sym("+".join("%d*x^%d*sin(%d*x)" % (i, i, i) for i in range(1, 40))))
    assert rt.overflows == [] and rt.eval("APP.S.result.max") > 0
    healthy(rt)


GARBAGE = [
    Sym("[[1,2"), Sym('"offen'), Sym("{1,2}}"), Sym("]]][["), Sym("a,b;c"), Sym("{{1,2},{3,4}}"), Sym("undef"),
    Sym("f(" * 60), Sym("ä" * 500), True, False, float("nan"), float("inf"), 10 ** 40, 1e-300, [],
    [[1, 2], [3]], Mat([["a"]]), Mat([["a", 1], ["b"]]), Mat([[1, "zwei"], ["drei", 4]]),
    [1, "zwei", Exact("1/3", 1 / 3), Sym("x^2")], Exact("(1+√(5)*%s)/2" % IMAG, complex(0.5, 1.118)),
    Sym("1." + EXP + MINUS + "5"), "Fehler", 'mit "Quotes" und äöü',
]


@pytest.mark.parametrize("value", GARBAGE, ids=lambda v: repr(v)[:24])
def test_result_strings_the_parser_does_not_understand_are_still_shown(script, data, value):
    rt = installed(script, data, metrics=PilMetrics())
    result_of(rt, value)
    assert body(rt), "the result page shows nothing below the call line"
    assert rt.eval("APP.S.err") is None
    for key in ("down", "right", "tab", "left", "up", "copy", "enter"):
        rt.press(key)
    assert rt.screen == "form"
    healthy(rt)


# fixed finding UX-08 [low]: an empty string / an empty matrix as result leaves the result page blank
@pytest.mark.parametrize("value", ["", Mat([[]])], ids=["empty-string", "empty-matrix"])
def test_empty_results_are_not_a_blank_page(script, data, value):
    rt = installed(script, data)
    result_of(rt, value)
    assert body(rt), "nothing is drawn below the call line"


@pytest.mark.parametrize("error, text", [
    (99999, "Fehler 99999 - Eingabe prüfen"),
    (-1, "Fehler -1 - Eingabe prüfen"),
    (0, "Fehler 0 - Eingabe prüfen"),
    (940.0, "Fehler 940: Zu viele Argumente"),
    ("text", "Fehler - Eingabe prüfen (text)"),
    (True, "Fehler - Eingabe prüfen (true)"),
    (None, "Kein Ergebnis erhalten."),
])
def test_unknown_error_numbers_and_garbage_errors(script, data, error, text):
    rt = installed(script, data)
    texts = result_of(rt, CalcErr(error))
    assert text in texts and rt.last_frame.color_of(text) == RED
    assert any(t.startswith("esc = zurück zum Formular") for t in texts), "tells the way back"
    rt.press("esc")
    assert rt.screen == "form"
    healthy(rt)


def test_math_server_returning_nothing_or_raising(script, data):
    rt = installed(script, data)
    texts = result_of(rt, NOVALUE)
    assert "Kein Ergebnis erhalten." in texts

    def boom():
        raise RuntimeError("kaputt")

    texts = result_of(rt, boom)
    assert any(t.startswith("Fehler - Eingabe prüfen") for t in texts)
    assert rt.eval("APP.S.err") is None
    rt.errors.clear()
    rt.press("esc")
    assert rt.screen == "form"


def test_math_server_that_only_returns_nil_never_blanks_the_app(script):
    class Nil(FakeMathServer):
        def eval(self, expr):
            return None, None

        def eval_str(self, expr):
            return None, None

    rt = first_install(script, Nil())
    assert rt.screen == "done" and rt.shows("Die Installation hat nicht funktioniert.")
    rt.press("esc")
    assert rt.screen == "menu"
    open_function(rt, "kreis")
    calc(rt)
    assert rt.shows("Kein Ergebnis erhalten.")
    healthy(rt)


def test_x_has_a_value_prompt(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    rt.server.vars["x"] = 5
    open_function(rt, "kreis")
    calc(rt)
    assert rt.screen == "xask"
    t = rt.screen_text()
    assert "x hat einen Wert" in t and "(DelVar x)" in t
    assert footer(rt) == "enter = x löschen und rechnen | esc = abbrechen"
    rt.press("esc")
    assert rt.screen == "form" and "x" in rt.server.vars, "esc keeps x"
    calc(rt)
    rt.press("enter")
    rt.run()
    assert rt.screen == "result" and "x" not in rt.server.vars and rt.shows("Radius r")
    healthy(rt)


# ----------------------------------------------------------------------------
# 6. navigation details
# ----------------------------------------------------------------------------
# fixed finding UX-09 [medium]: the click key opens the row under the (possibly invisible) pointer, not the highlighted row
def test_click_does_not_open_a_row_other_than_the_highlighted_one(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    rt.press("down")
    rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 3                  # "Hilfe" is highlighted
    row = next(op for op in rt.last_frame.text_ops() if op[1] == "Statistik")
    rt.click(row[2] + 5, row[3] + 5, move=False)           # the pointer happens to rest on another row
    assert rt.screen in ("menu", "help"), "click opened %r (%s)" % (rt.screen, rt.eval("APP.S.list.title"))
    # this device has not sent on.mouseMove so far: the click only moved the highlight (visible),
    # the next click or enter opens that row
    assert rt.screen == "menu" and rt.eval("APP.Guide.menu()[APP.S.menu.sel].text") == "Statistik"
    rt.click(row[2] + 5, row[3] + 5, move=False)
    assert rt.screen == "list" and rt.eval("APP.S.list.title") == "Statistik"
    # the pointer rests on no row: the click key works like enter (the app does not seem dead)
    rt.press("esc")
    rt.click(300, 3, move=False)
    assert rt.screen == "list" and rt.eval("APP.S.list.title") == "Statistik"
    healthy(rt)


def test_click_key_after_arrow_keys_is_enter_for_the_highlighted_row(script, data):
    """The device reports pointer moves (on.mouseMove): after arrow keys the click key means the highlighted row."""
    rt = installed(script, data, metrics=PilMetrics())
    row = next(op for op in rt.last_frame.text_ops() if op[1] == "Statistik")
    rt.move(row[2] + 5, row[3] + 5)                        # the pointer was used once and rests on "Statistik"
    rt.press("down")
    rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 3                  # "Hilfe" is highlighted with the arrow keys
    rt.click(row[2] + 5, row[3] + 5, move=False)           # click key, pointer untouched
    assert rt.screen == "help", "the click key opens the highlighted row, not the one under the resting pointer"
    rt.press("esc")
    rt.move(row[2] + 6, row[3] + 6)                        # a tremble of the finger is not a pointer move
    rt.click(row[2] + 6, row[3] + 6, move=False)
    assert rt.screen == "help"
    rt.press("esc")
    # the pointer is really moved to a row: the click means that row (highlight first, then open)
    rt.click(row[2] + 5, row[3] + 40)
    assert rt.screen == "menu" and rt.eval("APP.S.menu.sel") != 3
    name = rt.eval("APP.Guide.menu()[APP.S.menu.sel].text")
    rt.click(row[2] + 5, row[3] + 40)
    assert rt.screen == "list" and rt.eval("APP.S.list.title") == name
    assert rt.frames > 0 and rt.math_contexts() <= {"timer"}
    healthy(rt)


def test_pointer_moves_cost_nothing(script, data):
    """on.mouseMove arrives very often: no repaint, no timer restart, no math server, never an error."""
    rt = installed(script, data)
    rt.paint()
    frames, starts, calls = rt.frames, rt.timer_starts, len(rt.math_calls)
    for i in range(500):
        rt.move(i % 318, (i * 7) % 212)
    rt.call("mouseMove", None, None)
    rt.call("mouseMove", "a", {})
    assert (rt.frames, rt.timer_starts, len(rt.math_calls)) == (frames, starts, calls)
    assert rt.invalidated is False and rt.errors == [] and rt.violations == []


def test_one_click_never_starts_a_reinstallation(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    rt.eval("APP.App.openTools()")
    row = next(op for op in rt.paint().text_ops() if op[1] == "Neu installieren")
    rt.click(row[2] + 5, row[3] + 5)
    assert rt.screen == "tools" and rt.eval("APP.S.tools.sel") == 2
    rt.click(row[2] + 5, row[3] + 5)
    assert rt.screen == "confirm" and rt.server.count("Define") == 0
    for _ in range(3):                                     # further clicks do not answer the question
        rt.click(row[2] + 5, row[3] + 5)
        rt.click(1, 1)
    assert rt.screen == "confirm" and rt.server.count("Define") == 0 and not rt.timer_on
    rt.press("esc")
    assert rt.screen == "tools"
    rt.menu(2, 2)                                          # the tool palette entry asks as well
    assert rt.screen == "confirm" and rt.server.count("Define") == 0
    state = rt.save()
    assert state["screen"] == "tools"
    healthy(rt)


# fixed finding UX-11 [low]: help opened from a result (ctrl + trig / menu) returns to the main menu, the result is gone
def test_help_returns_to_the_page_it_was_opened_from(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    calc(rt)
    rt.press("help")
    assert rt.screen == "help"
    rt.press("esc")
    assert rt.screen == "result" and rt.shows("Radius r"), "the result is still there"
    # the x prompt and the finished page keep their place too
    rt.server.vars["x"] = 3
    rt.press("esc")
    calc(rt)
    assert rt.screen == "xask"
    rt.menu(1, 3)
    assert rt.screen == "help"
    rt.press("esc")
    assert rt.screen == "xask"
    rt.click(100, 100)                                     # deleting x needs the enter key, not a click
    assert rt.screen == "xask" and "x" in rt.server.vars
    rt.press("esc")
    rt2 = first_install(script)
    assert rt2.screen == "done"
    rt2.press("help")
    rt2.press("esc")
    assert rt2.screen == "done"
    healthy(rt)
    healthy(rt2)


# fixed finding UX-12 [low]: the main menu shows group numbers, but pressing a number starts a search for that digit
def test_group_number_in_the_main_menu_selects_the_group(script, data):
    rt = installed(script, data)
    assert rt.shows("5") and rt.shows("Quadratische Gleichungen")
    rt.type_text("5")
    assert not rt.shows("Keine Funktion gefunden."), "pressing 5 for group 5 ends in an empty search"
    sel = lambda: rt.eval("APP.Guide.menu()[APP.S.menu.sel].text")    # noqa: E731
    assert rt.screen == "menu" and sel() == "Quadratische Gleichungen"
    rt.type_text("1")
    rt.type_text("6")                                      # two digits typed one after the other: group 16
    assert sel() == "Ableitung und Integral"
    rt.clock_ms += 5000
    rt.type_text("6")                                      # later: a new number
    assert sel() == "Ebene Figuren"
    rt.press("enter")
    assert rt.screen == "list" and rt.eval("APP.S.list.title") == "Ebene Figuren"
    rt.press("esc")
    rt.clock_ms += 5000
    rt.type_text("9")                                      # no such group in this data set
    assert rt.screen == "menu" and rt.shows("Kapitel 9 gibt es nicht.")
    rt.type_text("2")                                      # first digit of 21: nothing yet, no complaint
    assert rt.screen == "menu" and not rt.shows("gibt es nicht")
    rt.type_text("1")
    assert sel() == "Finanzmathematik"
    rt.type_text("k")                                      # letters still search
    assert rt.screen == "list" and rt.eval("APP.S.list.search") is True
    healthy(rt)


def test_left_arrow_in_the_search_does_not_leave_it(script, data):
    rt = installed(script, data)
    rt.type_text("zi")
    rt.press("left")
    assert rt.screen == "list" and rt.eval("APP.S.list.filter") == "zi"
    rt.press("esc")
    for k in ("down", "down", "down", "enter"):            # a group list: left goes back
        rt.press(k)
    assert rt.screen == "list"
    rt.press("left")
    assert rt.screen == "menu"


def test_search_finds_by_name_description_and_without_umlauts(script, data):
    rt = installed(script, data)
    rt.type_text("zins")
    assert rt.screen == "list" and rt.shows("zinseszins")
    rt.press("esc")
    rt.type_text("flache")                                 # "Fläche" typed without the umlaut key
    assert rt.screen == "list"
    rt.press("esc")
    rt.type_text("qqqq")
    assert rt.shows("Keine Funktion gefunden.")
    rt.press("enter")                                      # nothing to open: stays, no error
    assert rt.screen == "list"
    for _ in range(6):
        rt.press("del")
    assert rt.eval("APP.S.list.filter") == ""
    healthy(rt)


# ----------------------------------------------------------------------------
# 7. texts against the German key names and menu labels of the device
# ----------------------------------------------------------------------------
def all_texts(rt: Runtime) -> list[str]:
    out = [str(v) for v in rt.eval("APP.TXT").values()]
    out += [str(v) for v in rt.eval("APP.ERR").values()]
    return out


def help_texts(rt: Runtime) -> str:
    rt.eval("APP.App.goMenu()")
    rt.press("help")
    seen: list[str] = []
    for _ in range(80):
        for t in rt.texts():
            if t not in seen:
                seen.append(t)
        rt.press("down")
    rt.press("esc")
    return " ".join(s.strip() for s in seen)


def test_key_names_are_written_as_printed_on_the_keypad(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    texts = all_texts(rt) + [help_texts(rt)]
    joined = "\n".join(texts)
    # keys as printed on the handheld: enter esc tab ctrl doc menu del (lower case)
    for wrong in ("Enter", "ENTER", "Esc", "ESC", "Tab ", "TAB", "Strg", "STRG", "Ctrl", "CTRL", "Entf", "Return",
                  "Eingabetaste", "Menütaste", "Doc", "Del ", "Escape"):
        assert wrong not in joined, "key name %r is not what is printed on the keypad" % wrong
    for key in ("enter", "esc", "tab", "ctrl + S", "ctrl + C", "ctrl + V", "del", "menu", "doc"):
        assert key in joined, key
    assert not re.search(r"ctrl\+|ctrl-[A-Z]", joined), "one spelling for key combinations: 'ctrl + S'"


def test_menu_paths_use_the_german_device_labels(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    h = help_texts(rt)
    assert "doc > Einfügen > Calculator" in h                    # handheld guide (German) p.107
    assert "doc > Datei > Speichern unter" in h                   # handheld guide (German) p.31
    assert "doc > Bibliotheken aktualisieren" in h                # computer software guide (German) p.465, doc menu item 6
    assert "MyLib" in h and "mathe\\" in h                        # folder name is not translated; long name
    assert "ctrl + enter" in h                                    # approximate result, handheld guide (German) p.109
    for wrong in ("Taschenrechner", "Meine Dokumente", "Bibliothek aktualisieren", "Speichern als", "Rechner-Seite"):
        assert wrong not in h
    done = rt.eval("APP.TXT.doneCalc")
    assert "doc > Einfügen > Calculator" in done


def test_no_english_or_placeholder_text_reaches_the_user(script, data):
    rt = installed(script, data)
    for t in all_texts(rt):
        assert not re.search(r"\b(error|failed|cancel|loading|please|TODO|nil|undefined)\b", t, re.I), t
        assert "{" not in t or "}" not in t or not re.search(r"\{[a-zA-Z]+\}", t), "unresolved T{..} escape in %r" % t
        t.encode("utf-8")


# ----------------------------------------------------------------------------
# 8. save / restore / resize on every screen
# ----------------------------------------------------------------------------
WHERE = ["menu", "list", "search", "form", "result", "busy", "xask", "tools", "report", "help", "selftest",
         "install", "error", "confirm", "info"]
RESTORED = {"menu": "menu", "list": "list", "search": "list", "form": "form", "result": "form", "busy": "form",
            "xask": "form", "tools": "tools", "report": "report", "help": "help", "selftest": "menu",
            "install": "menu", "error": "menu", "confirm": "tools", "info": "form"}


def go(rt: Runtime, where: str) -> None:
    rt.eval("APP.App.goMenu()")
    rt.paint()
    if where == "list":
        for k in ("down", "down", "down", "enter"):
            rt.press(k)
    elif where == "search":
        rt.type_text("kr")
    elif where == "form":
        rt.type_text("zins"); rt.press("enter"); rt.press("down"); rt.press("right"); rt.type_text("7")
    elif where == "result":
        rt.type_text("zins"); rt.press("enter"); calc(rt)
    elif where == "busy":
        rt.type_text("zins"); rt.press("enter"); rt.press("enter")
    elif where == "xask":
        rt.server.vars["x"] = 3
        rt.type_text("zins"); rt.press("enter"); calc(rt)
    elif where == "tools":
        rt.eval("APP.App.openTools()")
    elif where == "report":
        rt.menu(2, 3)
    elif where == "help":
        rt.press("help")
    elif where == "selftest":
        rt.menu(2, 1)
    elif where == "install":
        rt.menu(2, 2)
        rt.press("enter")                                  # "Neu installieren?" - yes
    elif where == "confirm":
        rt.menu(2, 2)
    elif where == "info":
        rt.type_text("zins"); rt.press("enter"); rt.press("help")
    elif where == "error":
        rt.execute("APP.S.err = { where = 'test', msg = 'Beispiel' }")
    rt.paint()


@pytest.mark.parametrize("where", WHERE)
def test_save_restore_and_resize_on_every_screen(script, data, where):
    rt = installed(script, data)
    go(rt, where)
    state = rt.save()
    assert isinstance(state, dict) and state["fmt"] == 1
    # the saved document is opened again
    rt2 = installed(script, data, state=state)
    assert rt2.screen == RESTORED[where]
    if where == "form":
        assert fields(rt2) == ["2000", "0.067", "6", "x"], "typed values survive"
    if where == "search":
        assert rt2.eval("APP.S.list.filter") == "kr"
    healthy(rt2)
    # restore arriving in the running app must not disturb it
    rt.call("restore", rt._to_lua(state))
    # resize events (page layout with 2 - 4 applications, and back)
    for w, h in ((159, 212), (318, 106), (159, 106), (100, 80), (30, 20), (0, 0), (318, 212)):
        rt.resize(w, h)
        rt.paint()
    rt.run()
    assert rt.errors == [] and rt.violations == []
    if where != "error":
        assert rt.eval("APP.S.err") is None
    rt.press("esc")
    rt.press("esc")
    rt.eval("APP.App.goMenu()")
    assert rt.screen == "menu"
    assert rt.math_contexts() <= {"timer"}


# ----------------------------------------------------------------------------
# 9. rapid random key input: 20000 events with new seeds
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("seed, chaos", [(2024, 0.0), (777, 0.15)])
def test_fuzz_20000_random_events(script, seed, chaos):
    rt = base.fuzz(script, seed, 20000, chaos, SimpleMetrics())
    assert rt.errors == [], rt.errors[:3]
    assert rt.violations == [], rt.violations[:3]
    assert rt.events == 20000
    assert rt.math_contexts() <= {"timer"}
    assert rt.eval("APP.S.err") is None, rt.eval("APP.S.err")
    assert rt.overflows == [], rt.overflows[:5]
    assert rt.visited >= {"boot", "install", "done", "menu", "list", "form", "result", "tools", "report", "help"}
    # after the storm the app is still usable
    rt.run()
    rt.press("esc")
    rt.eval("APP.App.goMenu()")
    rt.paint()
    assert rt.screen in ("menu", "install", "done", "boot")


def test_fuzz_key_mashing_on_every_screen_with_big_data(big_script, big_data):
    """Only keys a beginner can hit by accident, very fast, with ticks in between (seed 5150)."""
    rng = random.Random(5150)
    rt = Runtime(big_script, samples.synthetic_server(), metrics=SimpleMetrics())
    rt.boot()
    keys = ["enter", "esc", "tab", "up", "down", "left", "right", "del", "clear", "enter", "enter", "down"]
    for n in range(6000):
        r = rng.random()
        if r < 0.70:
            rt.press(rng.choice(keys))
        elif r < 0.85:
            rt.char(rng.choice("0123456789.,x-(){}"))
        elif r < 0.97:
            rt.tick()
        else:
            rt.menu(rng.randrange(1, 3), rng.randrange(1, 4))
    assert rt.errors == [] and rt.violations == [] and rt.overflows == []
    assert rt.eval("APP.S.err") is None
    assert rt.math_contexts() <= {"timer"}
