"""Tests of the vector runner: every check variant, and its ability to detect faulty library code."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from emulator import Calculator, cli
from emulator.vectors import Checker, VectorError, VectorRunner, coverage_problems, parse_tol, report, validate

FUNCTIONS = {
    # name: (parameters, body lines)
    "liste": ("zza", ["Return {zza,zza^2,1/zza}"]),
    "matrix": ("zza", ["Return [[zza,2*zza][3*zza,4*zza]]"]),
    "tabelle": ("zza", ['Return [["Wert",zza,2*zza]["Text","abc",zza=zza]]']),
    "wahr": ("zza", ["Return zza>0"]),
    "meldung": ("zza", ['Return "Wert: "&string(zza)']),
    "symbol": ("zzf,zzv", ["Local zzm", "zzm:=setMode(2,1)", "Return derivative(zzf,zzv)"]),
    "kompl": ("zza", ["Local zzm", "zzm:=setMode(4,2)", "Return sqrt(zza)"]),
    "unend": ("zza", ["Return limit(1/yy1,yy1,0,zza)"]),
    # deliberately faulty library functions
    "winkel": ("zza", ["Return sin(zza)"]),                                    # depends on the angle mode
    "ersteloesung": ("zza", ["Local zzl", "zzl:=zeros(yy1^2-zza,yy1)", "Return zzl[1]"]),   # depends on zeros order
    "bruch": ("zza", ["Return string(zza/3)"]),                                # depends on Auto/Approximate
}


def make_library(tmp_path: Path) -> Path:
    src = tmp_path / "src"
    src.mkdir()
    for name, (params, lines) in FUNCTIONS.items():
        text = "\n".join([f"Define LibPub {name}({params})=Func", f"©{name}: Test"] + lines + ["EndFunc"]) + "\n"
        (src / f"{name}.bas").write_text(text, encoding="utf-8")
    return src


@pytest.fixture(scope="module")
def runner(tmp_path_factory) -> VectorRunner:
    return VectorRunner(make_library(tmp_path_factory.mktemp("lib")), lint=False)


def run(runner: VectorRunner, fn: str, call: str, *checks: dict):
    return runner.run_vector({"fn": fn, "call": call, "checks": list(checks)})


@pytest.mark.parametrize("fn,call,check", [
    ("liste", "liste(2)", {"list": [2, 4, 0.5], "tol": "rel 1e-12"}),
    ("liste", "liste(2)[3]", {"value": 0.5, "tol": "abs 1e-12"}),
    ("matrix", "matrix(1.5)", {"matrix": [[1.5, 3], [4.5, 6]], "tol": "rel 1e-12"}),
    ("matrix", "matrix(1.5)", {"cell": [2, 1], "value": 4.5, "tol": "rel 1e-12"}),
    ("tabelle", "tabelle(7)", {"label": "Wert", "value": 7, "tol": "abs 0"}),
    ("tabelle", "tabelle(7)", {"label": "Wert", "col": 3, "value": 14, "tol": "abs 0"}),
    ("tabelle", "tabelle(7)", {"label": "Text", "string": "abc"}),
    ("tabelle", "tabelle(7)", {"label": "Text", "col": 3, "bool": True}),
    ("tabelle", "tabelle(u)", {"label": "Wert", "equals": "u", "at": {"u": 2.5}}),
    ("wahr", "wahr(3)", {"bool": True}),
    ("wahr", "wahr(-3)", {"bool": False}),
    ("meldung", "meldung(x)", {"string": "Wert: x"}),
    ("meldung", "meldung(5)", {"startswith": "Wert"}),
    ("symbol", "symbol(x^2*sin(x),x)", {"equals": "2*x*sin(x)+x^2*cos(x)", "at": {"x": 1.3}}),
    ("symbol", "symbol(t^3+a*t,t)", {"equals": "3*t^2+a", "at": {"t": 0.7, "a": 2}}),
    ("symbol", "symbol({x^2,x^3},x)", {"equals": "{2*x,3*x^2}", "at": {"x": 2}}),
    ("kompl", "kompl(-4)", {"value": {"re": 0, "im": 2}, "tol": "abs 1e-12"}),
    ("kompl", "kompl(2)", {"equals": "sqrt(2)", "at": {}}),
    ("unend", "unend(1)", {"value": "infinity"}),
    ("unend", "unend(-1)", {"value": "-infinity"}),
    ("unend", "unend(0)", {"value": "undef"}),
])
def test_check_variants_pass(runner, fn, call, check):
    result = run(runner, fn, call, check)
    assert result.ok and result.runs == 12, result.failures


@pytest.mark.parametrize("fn,call,check,fragment", [
    ("liste", "liste(2)", {"list": [2, 4, 0.51], "tol": "rel 1e-9"}, "list element 3"),
    ("liste", "liste(2)", {"list": [2, 4], "tol": "rel 1e-9"}, "expected a list of 2 numbers"),
    ("liste", "liste(2)", {"value": 2, "tol": "rel 1e-9"}, "expected the number"),
    ("matrix", "matrix(1.5)", {"matrix": [[1.5, 3], [4.5, 6.1]], "tol": "rel 1e-9"}, "matrix cell [2,2]"),
    ("matrix", "matrix(1.5)", {"cell": [3, 1], "value": 1, "tol": "abs 0"}, "outside"),
    ("tabelle", "tabelle(7)", {"label": "Wert", "value": 7.001, "tol": "rel 1e-9"}, "expected 7.001"),
    ("tabelle", "tabelle(7)", {"label": "Summe", "value": 7, "tol": "abs 0"}, "no table row labelled"),
    ("tabelle", "tabelle(7)", {"label": "Text", "string": "abd"}, "expected the string"),
    ("wahr", "wahr(3)", {"bool": False}, "expected false"),
    ("wahr", "wahr(u)", {"bool": True}, "expected true"),
    ("meldung", "meldung(5)", {"startswith": "Fehler"}, "starting with"),
    ("symbol", "symbol(x^2*sin(x),x)", {"equals": "2*x*sin(x)+x^2*sin(x)", "at": {"x": 1.3}}, "at the 'at' point"),
    ("symbol", "symbol(x^3,x)", {"equals": "3*x^2", "at": {}}, "not numeric"),
    ("symbol", "symbol(x^2,x)", {"equals": "2*x+(x-1)*(x-2)", "at": {"x": 1}}, "symbolic comparison failed"),
    ("liste", "liste(0)", {"list": [0, 0, 0], "tol": "abs 1e-9"}, "list element 3"),
    ("liste", "liste()", {"list": [0]}, "call raised"),
    ("nichtda", "nichtda(1)", {"value": 1}, "is not defined"),
])
def test_check_variants_fail(runner, fn, call, check, fragment):
    result = run(runner, fn, call, check)
    assert not result.ok
    assert any(fragment in msg for _, msg in result.failures), result.failures


def test_runner_detects_mode_dependent_code(runner):
    result = run(runner, "winkel", "winkel(30)", {"value": 0.5, "tol": "rel 1e-9"})
    failing = {config for config, _ in result.failures}
    assert failing and all(c.startswith("Radian,Auto,Real") for c in failing)       # wrong only without Degree
    assert len(failing) == 4


def test_runner_detects_order_dependent_code(runner):
    result = run(runner, "ersteloesung", "ersteloesung(4)", {"value": -2, "tol": "abs 0"})
    failing = {config for config, _ in result.failures}
    assert len(failing) == 6 and all("zeros desc" in c for c in failing)


def test_runner_detects_auto_approx_dependent_code(runner):
    result = run(runner, "bruch", "bruch(1)", {"string": "1/3"})
    failing = {config for config, _ in result.failures}
    assert len(failing) == 4 and all(c.startswith("Degree,Approximate,Real") for c in failing)


def test_runner_state_is_reset_between_vectors(runner):
    assert run(runner, "liste", "x:=5:liste(x)", {"list": [5, 25, 0.2], "tol": "rel 1e-12"}).ok
    assert run(runner, "symbol", "symbol(x^2,x)", {"equals": "2*x", "at": {"x": 3}}).ok   # x is free again


def test_text_forms_must_agree(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    # the comment hides a statement in the newline form but not ... in the colon form the line is dropped
    (src / "form.bas").write_text("Define LibPub form(zza)=Func\n©form: Test\nLocal zzb\nzzb:=1 ©+zza\n"
                                  "Return zzb\nEndFunc\n", encoding="utf-8")
    runner = VectorRunner(src, lint=False)
    assert runner.run_vector({"fn": "form", "call": "form(5)", "checks": [{"value": 1, "tol": "abs 0"}]}).ok
    with pytest.raises(Exception):
        VectorRunner(src, lint=True)                                 # the linter rejects the extra comment


def test_report_and_cli(tmp_path, capsys):
    src = make_library(tmp_path)
    good = [{"fn": "liste", "call": "liste(2)", "source": "Test 1", "checks": [{"list": [2, 4, 0.5], "tol": "rel 1e-9"}]}]
    bad = good + [{"fn": "winkel", "call": "winkel(30)", "checks": [{"value": 0.5, "tol": "rel 1e-9"}]}]
    (tmp_path / "good.json").write_text(json.dumps(good), encoding="utf-8")
    (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    (tmp_path / "broken.json").write_text('[{"fn": "liste", "call": "liste(2)", "checks": [{"valeu": 1}]}]', encoding="utf-8")
    assert cli.main(["vectors", str(tmp_path / "good.json"), "--src", str(src), "--no-lint"]) == 0
    out = capsys.readouterr().out
    assert "OK   liste: liste(2)   [Test 1]" in out and "1 of 1 vectors passed" in out
    assert cli.main(["vectors", str(tmp_path / "bad.json"), "--src", str(src), "--no-lint"]) == 1
    out = capsys.readouterr().out
    assert "FAIL winkel: winkel(30)" in out and "1 of 2 vectors passed, 1 FAILED" in out
    assert "Radian,Auto,Real; zeros asc; newline form" in out
    assert cli.main(["vectors", str(tmp_path / "broken.json"), "--src", str(src), "--no-lint"]) == 2
    assert "unknown check key" in capsys.readouterr().err
    assert cli.main(["vectors", str(tmp_path / "good.json"), "--src", str(src)]) == 2       # lint errors
    assert "lint errors" in capsys.readouterr().err
    assert cli.main(["vectors", str(tmp_path / "good.json"), "--src", str(src), "--no-lint", "--min-vectors", "3"]) == 1
    assert "coverage: liste: 1 vector(s), at least 3 required" in capsys.readouterr().out


def test_validation_and_tolerances():
    assert parse_tol("rel 1e-9") == (True, 1e-9) and parse_tol("abs 0.005") == (False, 0.005)
    for bad in ("1e-9", "relativ 1e-9", "rel"):
        with pytest.raises(VectorError):
            parse_tol(bad)
    for bad in ({}, [{"fn": "f", "call": "f()"}], [{"fn": "f", "call": "f()", "checks": []}],
                [{"fn": "f", "call": "f()", "checks": [{"value": 1, "string": "a"}]}],
                [{"fn": "f", "call": "f()", "checks": [{"label": "a"}]}],
                [{"fn": "f", "call": "f()", "checks": [{"label": "a", "cell": [1, 1], "value": 1}]}],
                [{"fn": "f", "call": "f()", "checks": [{"value": 1, "tol": "ungefaehr"}]}],
                [{"fn": "f", "call": "f()", "checks": [{"value": 1}], "sorce": "x"}]):
        with pytest.raises(VectorError):
            validate(bad, "test.json")
    validate([{"fn": "f", "call": "f()", "source": "s", "checks": [{"value": 1}]}], "test.json")


def test_checker_numeric_details():
    calc = Calculator()
    check = Checker(calc).check
    assert check(calc.eval("1/3"), {"value": 0.3333333333333333, "tol": "rel 1e-12"}) is None
    assert check(calc.eval("1/3"), {"value": 0.3333, "tol": "rel 1e-6"}) is not None
    assert check(calc.eval("100.004"), {"value": 100, "tol": "abs 0.005"}) is None
    assert check(calc.eval("100.006"), {"value": 100, "tol": "abs 0.005"}) is not None
    assert check(calc.eval("0"), {"value": 0, "tol": "rel 1e-9"}) is None
    assert check(calc.eval("1.@E-12"), {"value": 0, "tol": "rel 1e-9"}) is not None      # rel needs abs for 0
    assert check(calc.eval("x+1"), {"value": 1}) is not None
    assert check(calc.eval("true"), {"value": 1}) is not None
    assert check(calc.eval("2+3*@i"), {"value": {"re": 2, "im": 3}}) is None
    assert check(calc.eval("2+3*@i"), {"value": 2}) is not None
    assert check(calc.eval("sqrt(2)"), {"value": "sqrt(2)"}) is None
    assert check(calc.eval("x^2-1"), {"equals": "(x-1)*(x+1)", "at": {"x": 3}}) is None
    assert check(calc.eval("abs(x)"), {"equals": "sqrt(x^2)", "at": {"x": -2}}) is None
    assert check(calc.eval("ln(x-2)"), {"equals": "ln(x-2)+0", "at": {"x": 5}}) is None  # domain: random points skipped


def test_coverage_helper(runner):
    results = [run(runner, "liste", "liste(2)", {"list": [2, 4, 0.5]})] * 3
    problems = coverage_problems(results, ["liste", "matrix"], 3)
    assert problems == ["matrix: 0 vector(s), at least 3 required"]
    assert "3 of 3 vectors passed" in report(results, verbose=True)
