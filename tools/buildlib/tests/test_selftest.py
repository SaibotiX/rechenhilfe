"""Step 5: the device self-test set (DATA.tests), every test verified through the Lua app on a
matrix-form and on a list-form device."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from buildlib import selftest, sources, vectorrun
from buildlib.vectorrun import VectorFile

from .conftest import APP, SAMPLE_VECTORS, SAMPLES, VERSION, load_samples, quiet, with_help

COMPLEX_BAS = """## name: testkomplex
## gruppe: 9
## syntax: testkomplex(a)
## kurz: Test: a mal i
## param: a | Zahl | 2
## beispiel: testkomplex(2)
Define LibPub testkomplex(zza)=Func
©testkomplex(a): a mal i
Local zzmo
zzmo:=setMode(4,2)
Return zza*sqrt(0-1)+1
EndFunc
"""

LIST_BAS = """## name: testliste
## gruppe: 2
## syntax: testliste(a)
## kurz: Test: Liste
## param: a | Zahl | 1
## beispiel: testliste(1)
Define LibPub testliste(zza)=Func
©testliste(a): Liste
Return {zza/2,sqrt(zza+3)}
EndFunc
"""

EXTRA_VECTORS = [
    # symbolic result in ONE variable -> limit(<call>,x,2), never "|"
    {"fn": "ableitung", "call": "ableitung(x^3,x)", "source": "Lehrbuch Test", "checks": [{"equals": "3*x^2", "at": {"x": 2}}]},
    # a wrong expectation: must be dropped (and logged), never written
    {"fn": "geomittel", "call": "geomittel({1,2,4})", "source": "Lehrbuch Test", "checks": [{"value": 3}]},
    # complex result -> real(...) and imag(...)
    {"fn": "testkomplex", "call": "testkomplex(2)", "source": "Lehrbuch Test", "checks": [{"value": {"re": 1, "im": 2}, "tol": "rel 1e-9"}]},
    {"fn": "testkomplex", "call": "testkomplex(3)", "source": "Lehrbuch Test", "checks": [{"equals": "1+3*@i", "at": {}}]},
    # exact list without variables -> first and last element
    {"fn": "testliste", "call": "testliste(1)", "source": "Lehrbuch Test", "checks": [{"equals": "{1/2,2}", "at": {}}]},
]


@pytest.fixture(scope="module")
def sample_result(help_lib):
    vfiles = vectorrun.run_vectors(SAMPLES, [SAMPLE_VECTORS], [f.name for f in help_lib.lib.funcs], quiet(), skip=True)
    report = quiet()
    result = selftest.build_selftest(help_lib.lib, vfiles + [help_lib.vfile], VERSION, APP, report)
    return {"result": result, "report": report, "vfiles": vfiles}


@pytest.fixture(scope="module")
def extra_result(tmp_path_factory):
    src = tmp_path_factory.mktemp("extra")
    (src / "testkomplex.bas").write_text(COMPLEX_BAS, encoding="utf-8")
    (src / "testliste.bas").write_text(LIST_BAS, encoding="utf-8")
    lib = load_samples()
    extra, problems = sources.read_funcs(src)
    assert problems == []
    lib.funcs = sources.sort_funcs(lib.funcs + extra, lib.catalog)
    vfile = VectorFile(Path("extra.json"), "extra", False, EXTRA_VECTORS)
    report = quiet()
    result = selftest.build_selftest(lib, [vfile], VERSION, APP, report)
    return {"result": result, "report": report}


def _shape_ok(t):
    keys = set(t)
    if "c" in t:
        return keys <= {"f", "c", "r", "k", "v", "t", "rel", "K"} and {"r", "k", "v", "t", "rel"} <= keys
    if "s" in t or "p" in t:
        return keys in ({"f", "e", "s"}, {"f", "e", "p"})
    return keys == {"f", "e", "v", "t", "rel"}


def test_tests_have_the_app_format(sample_result):
    tests = sample_result["result"]["tests"]
    assert tests
    for t in tests:
        assert _shape_ok(t), t
        assert "|" not in t.get("e", "") + t.get("c", "")
        if "v" in t:
            assert math.isfinite(t["v"]) and t["t"] > 0


def test_at_most_two_per_function_and_textbook_vectors_first(sample_result, help_lib):
    tests = sample_result["result"]["tests"]
    count = {}
    for t in tests:
        count[t["f"]] = count.get(t["f"], 0) + 1
    assert max(count.values()) <= 2
    # zinseszins has 4 textbook vectors and one edge case: the edge case is not used
    z = [t for t in tests if t["f"] == "zinseszins"]
    assert [t["c"] for t in z] == ["zinseszins(2000,0.06,6,x)", "zinseszins(4000,x,3,5125)"]
    assert z[0]["r"] == 4 and z[0]["k"] == 2                 # row of "Kn" found by running the emulator
    # the order of the tests follows the order of the functions (install order)
    order = [f.name for f in help_lib.lib.funcs]
    assert [order.index(t["f"]) for t in tests] == sorted(order.index(t["f"]) for t in tests)


def test_tolerances_never_tighter_than_rel_1e6_or_the_vector(sample_result):
    vectors = json.loads(SAMPLE_VECTORS.read_text(encoding="utf-8"))
    for t in sample_result["result"]["tests"]:
        if "v" not in t:
            continue
        if t["rel"]:
            assert t["t"] >= 1e-6
        else:
            assert t["t"] >= 1e-6 * abs(t["v"]) * (1 - 1e-12)
        call = t.get("c") or t["e"]
        for vec in vectors:
            if vec["call"] == call:
                for chk in vec["checks"]:
                    if "tol" in chk and chk.get("value") == t["v"]:
                        rel, tol = chk["tol"].split()
                        if (rel == "rel") == t["rel"]:
                            assert t["t"] >= float(tol)


def test_functions_without_device_test_are_reported(sample_result):
    result, report = sample_result["result"], sample_result["report"]
    # ableitung's only vector is a symbolic result that depends on the angle mode (sin at 1.3)
    assert result["without_test"] == ["ableitung"]
    assert any("NO device test: ableitung" in w for w in report.warnings)
    assert any(s["f"] == "ableitung" and "angle mode" in s["reason"] for s in result["skipped"])
    assert report.summary["device_tests"]["without_test"] == ["ableitung"]


def test_every_test_passes_on_both_table_forms(sample_result, help_lib):
    verifier = selftest.Verifier(help_lib.lib, VERSION, APP)
    for t in sample_result["result"]["tests"]:
        assert verifier.check(t) is None, t


def test_symbolic_check_becomes_a_limit(extra_result):
    tests = [t for t in extra_result["result"]["tests"] if t["f"] == "ableitung"]
    assert tests == [{"f": "ableitung", "e": "limit(ableitung(x^3,x),x,2)", "v": 12.0, "t": 1e-6, "rel": True}]


def test_wrong_candidate_is_dropped_and_logged(extra_result):
    result, report = extra_result["result"], extra_result["report"]
    assert not any(t["f"] == "geomittel" for t in result["tests"])
    dropped = [d for d in result["dropped"] if d["f"] == "geomittel"]
    assert len(dropped) == 1 and "matrix form: expected 3" in dropped[0]["reason"]
    assert any("dropped" in w for w in report.warnings)


def test_complex_result_becomes_real_and_imag(extra_result):
    tests = [t for t in extra_result["result"]["tests"] if t["f"] == "testkomplex"]
    assert [t["e"] for t in tests] == ["real(testkomplex(2))", "real(testkomplex(3))"]
    assert [t["v"] for t in tests] == [1.0, 1.0]
    assert all(t["rel"] is False and t["t"] >= 1e-6 for t in tests)


def test_exact_list_becomes_element_tests(extra_result):
    tests = [t for t in extra_result["result"]["tests"] if t["f"] == "testliste"]
    assert [(t["e"], t["v"]) for t in tests] == [("testliste(1)[1]", 0.5), ("testliste(1)[2]", 2.0)]


def test_device_tolerance_rules():
    assert selftest.device_tolerance("rel 1e-9", 5.0, 1e-6) == (1e-6, True)
    assert selftest.device_tolerance("rel 1e-3", 5.0, 1e-6) == (1e-3, True)
    assert selftest.device_tolerance("rel 1e-9", 5.0, 1e-5) == (1e-5, True)        # distribution functions
    t, rel = selftest.device_tolerance("abs 1e-12", 2837.038, 1e-6)
    assert rel is False and t >= 2837.038e-6 and t < 2.9e-3
    assert selftest.device_tolerance("abs 0.5", 2837.038, 1e-6) == (0.5, False)
    assert selftest.device_tolerance("abs 0", 0.0, 1e-6) == (1e-6, False)
    for x in (1.234567e-7, 0.0028370381, 3.0, 12345.678):
        assert selftest.round_up(x) >= x
    assert selftest.complex_tolerance("rel 1e-9", 3 + 4j, 1e-6) == pytest.approx(5e-6)
    assert selftest.complex_tolerance("abs 0.01", 3 + 4j, 1e-6) == 0.01


def test_distribution_functions_get_the_wider_floor():
    class Fake:
        def __init__(self, code):
            self.code = code

        def newline_form(self):
            return self.code

    assert selftest.uses_distribution(Fake("Define f(zza)=Func\nReturn normCdf(0,zza)\nEndFunc"))
    assert not selftest.uses_distribution(Fake("Define f(zza)=Func\nReturn zza^2\nEndFunc"))


def test_number_text_has_no_exponent():
    assert selftest.number_text(2) == "2" and selftest.number_text(1.3) == "1.3"
    assert "e" not in selftest.number_text(1e-7).lower()
