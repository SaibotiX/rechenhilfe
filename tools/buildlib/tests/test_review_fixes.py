"""Tests of the fixes for the build review (findings F1-F13 of tools/buildlib/tests/test_review_build.py).

Everything runs on copies of the sample library, on synthetic data or on the sample build -
never on the project sources.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from buildlib import catalog, docgen, e2e, selftest, sources
from buildlib.appsession import AppSession
from buildlib.common import BuildError
from buildlib.devices import EmuDevice
from buildlib.vectorrun import VectorFile

from .conftest import APP, GROUPS, TOOLS, VERSION, copy_samples, load_samples, needs_chrome, needs_tools, quiet, run_build


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, (path, old)
    path.write_text(text.replace(old, new), encoding="utf-8")


def _empty_list(path: Path) -> Path:
    path.write_text(json.dumps({"functions": {}}), encoding="utf-8")
    return path


# ------------------------------------------------------- F2: release builds test everything
@needs_tools
def test_release_build_fails_for_a_function_without_device_test_that_is_not_on_the_list(tmp_path):
    lib = copy_samples(tmp_path / "src")
    out = tmp_path / "out"
    code, log = run_build("--src", lib, "--vectors", tmp_path / "src" / "samples.json", "--out", out,
                          "--untested-ok", _empty_list(tmp_path / "list.json"))
    assert code == 1, log
    assert "have NO device self-test and are not on the list" in log
    assert re.search(r"ableitung: \d+ check\(s\) cannot be expressed for the device", log), log
    assert not (out / "mathe.tns").exists() and not (out / "dist" / "mathe.tns").exists()


def test_development_build_only_warns_about_functions_without_device_test(tmp_path):
    lib = copy_samples(tmp_path / "src")
    out = tmp_path / "out"
    code, log = run_build("--src", lib, "--vectors", tmp_path / "src" / "samples.json", "--out", out,
                          "--skip-e2e", "--no-pdf", "--untested-ok", _empty_list(tmp_path / "list.json"))
    assert code == 0, log
    assert "1 function(s) have NO device test: ableitung" in log


@needs_tools
def test_release_build_fails_for_a_function_without_vectors(tmp_path):
    lib = copy_samples(tmp_path / "src")
    vec = tmp_path / "src" / "samples.json"
    vectors = [v for v in json.loads(vec.read_text(encoding="utf-8")) if v["fn"] != "geomittel"]
    vec.write_text(json.dumps(vectors, ensure_ascii=False), encoding="utf-8")
    code, log = run_build("--src", lib, "--vectors", vec, "--out", tmp_path / "out")
    assert code == 1 and "fewer than 1 vectors (--min-vectors)" in log and "geomittel (0)" in log


def test_allow_list_in_the_repository_is_valid_and_reasoned():
    entries = selftest.load_untested()
    assert entries and all(len(reason) > 20 for reason in entries.values())


def test_selftest_reports_dropped_candidates_as_warnings_and_stale_list_entries(help_lib):
    vec = VectorFile(Path("x.json"), "x", False, [
        {"fn": "geomittel", "call": "geomittel({1,2,4})", "source": "Lehrbuch Test", "checks": [{"value": 3}]}])
    report = quiet()
    selftest.build_selftest(help_lib.lib, [vec], VERSION, APP, report, untested={"geomittel": "x" * 30, "kreis": "y" * 30})
    assert any(w.startswith("self-test candidate dropped: geomittel  x.json #1 [Lehrbuch Test]: matrix form")
               for w in report.warnings), report.warnings
    assert not any("geomittel" in w and "NO device test" in w for w in report.warnings)


# ---------------------------------------------- F11: checks that depend on the table form
def test_vectors_that_measure_or_index_a_label_table_are_not_expressible():
    lib = load_samples()
    conv = selftest.Converter(lib)
    vectors = [{"fn": "kreis", "call": call, "checks": [{"value": 4}]}
               for call in ("rowDim(kreis(5,x,x))", "colDim(kreis(5,x,x))", "dim(kreis(5,x,x))", "kreis(5,x,x)[2,2]",
                            "expr(string(kreis(5,x,x)[1,2]))")]
    for vec in vectors:
        assert conv.convert(vec, vec["call"]) == [], vec["call"]
    reasons = {s["reason"] for s in conv.skipped}
    assert reasons == {"not expressible (depends on the table form): kreis() returns a label table, a flat list on a "
                       "list-form handheld (rowDim/colDim/dim/[r,c] differ)"}
    # a wrapped call of a function without label tables stays expressible
    cands = conv.convert({"fn": "geomittel", "call": "round(geomittel({1,4}),3)", "checks": [{"value": 2}]}, "g")
    assert [c.test["e"] for c in cands] == ["round(geomittel({1,4}),3)"]


# ------------------------------------------------------ F6: characters of the metadata
def test_invisible_characters_in_metadata_fail_step1_and_odd_ones_are_listed(tmp_path):
    lib = copy_samples(tmp_path)
    _replace(lib / "kreis.bas", "## kurz: Kreis:", "## kurz: Kreis​:")
    with pytest.raises(BuildError) as e:
        sources.load_library(lib, GROUPS, quiet())
    assert any("U+200B" in d for d in e.value.details)
    lib = copy_samples(tmp_path / "b")
    _replace(lib / "kreis.bas", "## kurz: Kreis:", "## kurz: Kreis ≤ ∞:")
    report = quiet()
    sources.load_library(lib, GROUPS, report)
    assert report.summary["odd_characters"] == {"∞": ["kreis"], "≤": ["kreis"]}
    assert any("outside the character set of CONVENTIONS.md" in w and "≤ (U+2264: kreis)" in w for w in report.warnings)


# ------------------------------------------- F12: no follow-up errors after a bad param line
def test_param_with_a_bar_gives_no_follow_up_errors(tmp_path):
    lib = copy_samples(tmp_path)
    _replace(lib / "kreis.bas", "## param: r | Radius | 5", "## param: P(B|A) | Radius | 5")
    with pytest.raises(BuildError) as e:
        sources.load_library(lib, GROUPS, quiet())
    assert len(e.value.details) == 1 and "meta-param" in e.value.details[0], e.value.details


# --------------------------------------------------------------- F13: 1*i in the reference
@pytest.mark.parametrize("text,want", [("1.732050808+1.*i", "1.732050808+i"), ("−1.*i", "−i"), ("1.*i", "i"),
                                       ("0.5-1.*i", "0.5-i"), ("21.*i", "21*i"), ("2^1*i", "2^1*i"),
                                       ("{1.*i,2.}", "{i,2}"), ("2000.", "2000"), ("1.5*i", "1.5*i")])
def test_catalog_text_has_no_factor_one_before_i(text, want):
    assert catalog.no_trailing_point(text) == want


# ------------------------------------------- F9: the gate compares the shown result
def test_compare_result_finds_a_wrongly_reshaped_table():
    want = {"kind": "table", "rows": [{"label": "a", "values": [{"exact": "1", "approx": None}]},
                                      {"label": "b", "values": [{"exact": "2.5", "approx": None}]},
                                      {"label": "c", "values": [{"exact": "x+1", "approx": None}]}]}
    ok = {"kind": "table", "rows": [{"label": "a", "exact": "1"}, {"label": "b", "exact": "2.5000000001"},
                                    {"label": "c", "exact": "x+1"}]}
    assert e2e.compare_result(want, ok) is None
    grid = {"kind": "grid", "labelCol": True, "rows": [["a", "1", "b"], ["2.5", "c", "x+1"]]}
    assert "instead of a table" in e2e.compare_result(want, grid)
    assert "row label" in e2e.compare_result(want, {"kind": "table", "rows": [{"label": "b", "exact": "1"}] * 3})
    bad = {"kind": "table", "rows": [{"label": "a", "exact": "1"}, {"label": "b", "exact": "2.6"},
                                     {"label": "c", "exact": "x+1"}]}
    assert "row b: 2.6 instead of 2.5" in e2e.compare_result(want, bad)
    assert "x+2" in e2e.compare_result(want, {"kind": "table", "rows": ok["rows"][:2] + [{"label": "c", "exact": "x+2"}]})
    three = {"kind": "table", "rows": [{"label": "a", "values": [{"exact": "1"}, {"exact": "−2"}]}]}
    assert e2e.compare_result(three, {"kind": "grid", "labelCol": True, "rows": [["a", "1", "−2"]]}) is None
    assert "2 x [2] cells" in e2e.compare_result(three, {"kind": "grid", "labelCol": True, "rows": [["a", "1"], ["x", "2"]]})


def test_e2e_gate_compares_every_function_with_its_example(sample_build):
    report = json.loads((sample_build.build / "build_report.json").read_text(encoding="utf-8"))
    for r in report["e2e"]:
        assert r["compared"] == report["functions"], r


def test_e2e_gate_fails_when_the_shown_result_differs(sample_build):
    script = (sample_build.build / "mathe.lua").read_text(encoding="ascii")
    cat = json.loads((sample_build.build / "catalog.json").read_text(encoding="utf-8"))
    kreis = next(f for f in cat["functions"] if f["name"] == "kreis")
    wrong = json.loads(json.dumps(kreis["example"]["result"]))
    wrong["rows"][1]["values"][0]["exact"] = "11"
    with pytest.raises(BuildError) as e:
        e2e.run_e2e(script, [("kreis", kreis["example"]["call"], wrong)], 0, quiet(), configs=(("list", "A"),))
    assert any("row Durchmesser d: 10 instead of 11" in d for d in e.value.details), e.value.details


# --------------------------- F7: a handheld that refuses the large help definitions
def test_a_refused_help_function_leaves_the_rest_of_the_library_working(sample_build):
    script = (sample_build.build / "mathe.lua").read_text(encoding="ascii")
    sizes = json.loads((sample_build.build / "build_report.json").read_text(encoding="utf-8"))["help_sizes"]
    assert sizes["suche"] > 1.5 * max(v for k, v in sizes.items() if k != "suche")
    limit = (sizes["suche"] + max(v for k, v in sizes.items() if k != "suche")) // 2   # refuses suche() only
    session = AppSession(script, EmuDevice("list", "A", max_define=limit)).start()
    inst = session.inst
    assert [f["name"] for f in inst["fails"]] == ["suche"] and inst["ok"] == inst["n"] - 1
    assert session.evaluate("zinseszins")["ok"] and session.evaluate("kapitel")["ok"]
    res = session.evaluate("suche")
    assert not res["ok"] and res["why"] == "the function is not installed"
    assert session.problems() == []


# ----------------------------------------------- F8: contents of 30 groups on one page
def _synthetic_catalog(n_functions: int = 282) -> dict:
    groups = json.loads(GROUPS.read_text(encoding="utf-8"))
    functions = []
    for i in range(n_functions):
        g = groups[i % len(groups)]["id"]
        name = "fn%03d" % i
        result = {"kind": "table", "rows": [{"label": "K0", "values": [{"exact": "2000", "approx": None}]},
                                            {"label": "Kn", "values": [{"exact": "%d" % (i + 7), "approx": None}]}]}
        result["text"] = catalog.result_text(result)
        functions.append({"name": name, "group": g, "package": "p", "generated": False, "syntax": name + "(K0,i,n,Kn)",
                          "kurz": "Berechnet eine Größe für Übung %d – Zinsen, Fläche, Kreis" % i,
                          "params": [{"name": "K0", "text": "Anfangskapital", "example": "2000"},
                                     {"name": "Kn", "text": "Endkapital", "example": "x"}],
                          "hinweis": None, "spalten": None, "help": "", "returns": "table",
                          "example": {"call": name + "(2000,x)", "result": result}})
    functions.sort(key=lambda f: (f["group"], f["name"]))
    counts = {}
    for f in functions:
        counts[f["group"]] = counts.get(f["group"], 0) + 1
    return {"version": VERSION, "note": "", "functions": functions,
            "groups": [{"id": g["id"], "title": g["title"], "count": counts.get(g["id"], 0)} for g in groups]}


@needs_chrome
@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler-utils) not installed")
def test_contents_of_30_groups_stand_on_one_page_in_reading_order(tmp_path):
    cat = _synthetic_catalog()
    assert len({f["group"] for f in cat["functions"]}) == 30
    pdf = tmp_path / "FUNKTIONEN.pdf"
    report = quiet()
    docgen.build_docs(cat, tmp_path / "docs", pdf, report)
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True,
                          check=True).stdout.decode("utf-8")
    pages = text.split("\f")
    toc = [i for i, p in enumerate(pages) if re.search(r"^\s*Inhalt\s*$", p, re.M)]
    assert len(toc) == 1, "the contents must be on exactly one page"
    page = pages[toc[0]]
    titles = [g["title"] for g in cat["groups"]]
    positions = [page.find(t[:30]) for t in titles]
    assert all(p >= 0 for p in positions), [t for t, p in zip(titles, positions) if p < 0]
    assert positions == sorted(positions), "groups 1..30 must be listed top to bottom"
    assert "Alphabetisches Verzeichnis" in page
    assert titles[0][:20] not in pages[toc[0] - 1]           # the introduction page does not start the list
    nxt = pages[toc[0] + 1]
    assert nxt.lstrip().startswith("1") and titles[0][:20] in nxt   # group 1 starts on the next page


# ---------------------------------------------------- F10: get_tools.sh work folder
def test_get_tools_never_deletes_an_existing_folder():
    script = (TOOLS / "get_tools.sh").read_text(encoding="utf-8")
    assert 'WORK="$(mktemp -d "$WORK_PARENT/.build.XXXXXX")"' in script
    assert script.index("mktemp -d") < script.index("trap 'rm -rf -- \"$WORK\"' EXIT")
    assert 'rm -rf "$WORK"\n' not in script and "MATHE_TOOLS_WORK:-$BIN}" in script
    assert subprocess.run(["bash", "-n", str(TOOLS / "get_tools.sh")]).returncode == 0


# ------------------------------------------- vector workers: a runaway vector must not OOM the PC
def test_vector_workers_get_a_memory_limit():
    from buildlib import vectorrun
    one, four = vectorrun.worker_memory_limit(1), vectorrun.worker_memory_limit(4)
    assert one is not None and four is not None
    assert one >= four >= 1536 * 2 ** 20
