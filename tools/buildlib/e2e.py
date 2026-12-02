"""Step 6 of the build (second half): the END-TO-END check in the PC harness - the final gate.

For each simulated handheld (matrix form / list form x installer variant A / D):

1. a fresh document is opened: the app must install every function automatically
   (count, table form and variant as expected, ``getType`` of every name is FUNC);
2. the app's self-test runs right after the installation: all tests must pass;
3. for every function the guided mode is used: form pre-filled with the example values ->
   enter -> result page.  The composed call must equal ``beispiel`` and the page must show a
   result (no error number, no "Fehler" text, no "not installed"); the result shown must be the
   emulator's example result of ``catalog.json``: same kind and shape (rows, columns), same
   labels and texts, numbers equal up to the digits both sides print (relative 2e-9, or half a
   unit of the last printed digit), exact texts without decimals equal character by character;
4. no Lua error may escape a handler and no rule of the device's Lua API may be broken.

Texts drawn outside the window (``Runtime.overflows``) are reported as warnings.
"""
from __future__ import annotations

import math
import re
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from typing import Any

from .appsession import AppSession
from .common import BuildError, Report
from .devices import EmuDevice, VARIANT_NUMBER
from .sources import strip_spaces

from emulator.lexer import EULER_SIGN, EXP_SIGN, IMAG_SIGN, NEG_SIGN     # noqa: E402

CONFIGS = (("matrix", "A"), ("list", "A"), ("matrix", "D"), ("list", "D"))
REL = 2e-9


# ------------------------------------------------------------- shown result vs catalog
def _seq(x: Any) -> list:
    """A Lua array (converted to a list or to a dict with keys 1..n) as a list."""
    if isinstance(x, (list, tuple)):
        return list(x)
    if isinstance(x, dict):
        keys = sorted(k for k in x if isinstance(k, int))
        return [x[k] for k in keys]
    return []


def _norm(text: Any) -> str:
    return (str(text if text is not None else "").replace(NEG_SIGN, "-").replace(EXP_SIGN, "E")
            .replace(IMAG_SIGN, "i").replace(EULER_SIGN, "e").replace(" ", ""))


def _unit(text: Any) -> float:
    """Value of one unit in the last printed digit of a decimal text (0.0000274156 -> 1e-10)."""
    m = re.fullmatch(r"[-+]?\d*(?:\.(\d*))?(?:[eE]([-+]?\d+))?", _norm(text))
    if not m:
        return 0.0
    return 10.0 ** (int(m.group(2) or 0) - len(m.group(1) or ""))


def _close(a: float, b: float, want_text: Any, shown_text: Any) -> bool:
    """Equal up to the digits both sides print (10 significant digits in the app; the reference
    prints Float 10, i.e. fewer significant digits for small numbers)."""
    tol = max(REL * max(abs(a), abs(b)), 0.5 * max(_unit(want_text), _unit(shown_text)) * (1 + 1e-9))
    return abs(a - b) <= tol


def _number(text: Any) -> float | None:
    try:
        x = float(_norm(text))
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def same_value(want: dict, shown: Any, approx_shown: Any = None) -> str | None:
    """Compare one catalog cell ``{exact, approx, string}`` with the text the app shows."""
    if want.get("string"):
        return None if str(shown) == want["exact"] else "text %r instead of %r" % (shown, want["exact"])
    a, b = _number(want["exact"]), _number(shown)
    if a is not None and b is not None:
        if _close(a, b, want["exact"], shown):
            return None
        return "%s instead of %s" % (shown, want["exact"])
    if a is not None or b is not None:
        return "%r instead of %r" % (shown, want["exact"])
    if "." not in want["exact"] and _norm(shown) != _norm(want["exact"]):
        return "%r instead of %r" % (shown, want["exact"])
    wa, sa = _number(want.get("approx")), _number(approx_shown)
    if wa is not None and sa is not None and not _close(wa, sa, want.get("approx"), approx_shown):
        return "decimal value %s instead of %s" % (approx_shown, want["approx"])
    return None


def compare_result(want: dict, view: dict) -> str | None:
    """None if the app's result view shows the catalog's example result, else what differs."""
    kind, shown = want["kind"], (view or {}).get("kind")
    if kind == "text":
        if shown != "text":
            return "a %s instead of the text %r" % (shown, want["exact"])
        return None if view.get("text") == want["exact"] else "text %r instead of %r" % (view.get("text"), want["exact"])
    if kind == "value":
        if shown != "value":
            return "a %s instead of a value" % shown
        return same_value(want, view.get("exact"), view.get("approx"))
    if kind == "table" and all(len(r["values"]) == 1 for r in want["rows"]):
        rows = _seq(view.get("rows"))
        if shown != "table" or view.get("numbered"):
            return "a %s instead of a table with labels" % shown
        if len(rows) != len(want["rows"]):
            return "%d table rows instead of %d" % (len(rows), len(want["rows"]))
        for w, r in zip(want["rows"], rows):
            if r.get("label") != w["label"]:
                return "row label %r instead of %r" % (r.get("label"), w["label"])
            problem = same_value(w["values"][0], r.get("exact"), r.get("approx"))
            if problem:
                return "row %s: %s" % (w["label"], problem)
        return None
    if kind == "list":
        rows = _seq(view.get("rows"))
        if shown != "table" or not view.get("numbered"):
            return "a %s instead of a list" % shown
        if len(rows) != len(want["items"]):
            return "%d list elements instead of %d" % (len(rows), len(want["items"]))
        for i, (w, r) in enumerate(zip(want["items"], rows), 1):
            problem = same_value(w, r.get("exact"), r.get("approx"))
            if problem:
                return "element %d: %s" % (i, problem)
        return None
    # label table with several value columns, or a matrix: a grid
    if kind == "table":
        cells = [[{"exact": r["label"], "string": True}] + r["values"] for r in want["rows"]]
    else:
        cells = want["cells"]
    rows = [_seq(r) for r in _seq(view.get("rows"))]
    if shown != "grid":
        return "a %s instead of a grid" % shown
    if bool(view.get("labelCol")) != (kind == "table"):
        return "label column %s" % ("missing" if kind == "table" else "where none belongs")
    if [len(r) for r in rows] != [len(r) for r in cells]:
        return "%d x %s cells instead of %d x %s" % (len(rows), sorted({len(r) for r in rows}), len(cells),
                                                    sorted({len(r) for r in cells}))
    for i, (wr, sr) in enumerate(zip(cells, rows), 1):
        for j, (w, s) in enumerate(zip(wr, sr), 1):
            problem = same_value(w, s)
            if problem:
                return "cell [%d,%d]: %s" % (i, j, problem)
    return None


def run_config(script: str, form: str, variant: str, functions: list[tuple], n_tests: int) -> dict:
    """One device.  ``functions``: (name, beispiel[, expected result of catalog.json]) of every
    function.  Returns a plain dict."""
    label = "%s form, variant %s" % (form, variant)
    failures: list[str] = []
    device = EmuDevice(form, variant)
    session = AppSession(script, device)
    try:
        session.start()
    except Exception as e:                                   # noqa: BLE001 - e.g. the timer never stops
        return {"label": label, "failures": ["the app did not come to rest: %s" % e], "overflows": [],
                "installed": 0, "tests_ok": 0, "evaluated": 0, "math_calls": len(device.log)}
    inst, test = session.inst, session.test
    n = len(functions)
    # 1. installation ---------------------------------------------------------
    if inst.get("ok") != n or inst.get("n") != n:
        failures.append("installed %s of %d functions" % (inst.get("ok"), n))
    fails = inst.get("fails") or []
    for f in (fails if isinstance(fails, list) else []):
        failures.append("not installed: %s (%s)" % (f.get("name"), f.get("err")))
    if inst.get("form") != form:
        failures.append("table form %r chosen, expected %r" % (inst.get("form"), form))
    if inst.get("variant") != VARIANT_NUMBER[variant]:
        failures.append("installer variant %r chosen, expected %d (%s)" % (
            inst.get("variant"), VARIANT_NUMBER[variant], variant))
    not_func = [f[0] for f in functions if device.type_of(f[0]) != "FUNC"]
    if not_func:
        failures.append("getType is not FUNC for: %s" % ", ".join(not_func))
    lib_info = inst.get("lib") or {}
    if variant in "AB" and lib_info.get("pub") != n:
        failures.append("LibPub check of the app: %s of %d public" % (lib_info.get("pub"), n))
    # 2. self-test --------------------------------------------------------------
    if n_tests:
        if test.get("phase") != "done" or test.get("cancelled"):
            failures.append("the self-test did not finish (phase %r)" % test.get("phase"))
        elif test.get("n") != n_tests or test.get("ok") != n_tests:
            failures.append("self-test: %s of %s passed (expected %d)" % (test.get("ok"), test.get("n"), n_tests))
            shown = test.get("fails") or []
            for f in (shown if isinstance(shown, list) else []):
                failures.append("  %s: %s expected %s, got %s%s" % (
                    f.get("f"), f.get("x"), f.get("want"), f.get("got"),
                    " (error %s)" % f.get("err") if f.get("err") is not None else ""))
            more = test.get("more") or []
            if more:
                failures.append("  further failed functions: %s" % ", ".join(str(m) for m in more))
    # 3. guided mode ---------------------------------------------------------------
    evaluated = 0
    kinds: dict[str, int] = {}
    compared = 0
    for entry in functions:
        name, beispiel = entry[0], entry[1]
        expected = entry[2] if len(entry) > 2 else None
        try:
            res = session.evaluate(name)
        except Exception as e:                               # noqa: BLE001
            failures.append("guided mode %s: %s" % (name, e))
            continue
        if res.get("ok") and strip_spaces(res.get("call") or "") != strip_spaces(beispiel):
            res.update(ok=False, why="the form composes %r, beispiel is %r" % (res.get("call"), beispiel))
        if res.get("ok") and expected is not None:
            differs = compare_result(expected, res.get("view") or {})
            if differs:
                res.update(ok=False, why="the result page differs from the example result: %s" % differs)
            else:
                compared += 1
        if res.get("ok"):
            evaluated += 1
            kinds[res.get("kind")] = kinds.get(res.get("kind"), 0) + 1
        else:
            failures.append("guided mode %s: %s" % (name, res.get("why")))
    # 4. health ------------------------------------------------------------------------
    failures += session.problems()
    return {"label": label, "failures": failures, "overflows": sorted(set(session.rt.overflows)),
            "installed": inst.get("ok") or 0, "tests_ok": test.get("ok") or 0, "evaluated": evaluated,
            "compared": compared, "kinds": kinds, "math_calls": len(device.log), "libpub": lib_info.get("pub")}


def _run(args: tuple) -> dict:
    return run_config(*args)


def run_e2e(script: str, functions: list[tuple], n_tests: int, report: Report, jobs: int = 1,
            configs: tuple = CONFIGS) -> list[dict]:
    """Run all device configurations; raises BuildError if one of them has a failure."""
    work = [(script, form, variant, functions, n_tests) for form, variant in configs]
    if jobs > 1 and len(work) > 1:
        try:
            with ProcessPoolExecutor(max_workers=min(jobs, len(work))) as pool:
                results = list(pool.map(_run, work))
        except BrokenProcessPool as e:
            raise BuildError("an end-to-end worker process was killed (%s)" % e, [
                "usually the computer ran out of memory: run the build again with fewer workers, e.g. --jobs 2"]) from None
    else:
        results = [_run(w) for w in work]
    problems: list[str] = []
    for res in results:
        ok = not res["failures"]
        report.info("%-22s %s: %d/%d installed, self-test %d/%d, guided mode %d/%d (%d compared with the example "
                    "result), %d math-server calls" % (
                        res["label"], "OK  " if ok else "FAIL", res["installed"], len(functions), res["tests_ok"],
                        n_tests, res["evaluated"], len(functions), res.get("compared", 0), res["math_calls"]))
        for line in res["failures"]:
            problems.append("[%s] %s" % (res["label"], line))
        if res["overflows"]:
            report.warn("[%s] %d text(s) drawn outside the window, e.g. %s" % (
                res["label"], len(res["overflows"]), res["overflows"][0]))
    report.put("e2e", [{k: v for k, v in r.items()} for r in results])
    if problems:
        raise BuildError("end-to-end check FAILED (%d problem(s))" % len(problems), problems)
    return results
