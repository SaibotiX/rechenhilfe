"""Independent review tests of the build pipeline (tools/build.py + tools/buildlib).

Written by the build review.  Tests marked ``xfail(strict=True)`` pin defects that the review
found; they start to XPASS (and therefore fail the suite) once the defect is fixed, so the
marker must then be removed.  Everything runs on copies of the sample library or on a
synthetic library in a temporary folder - never on the project sources.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from buildlib import helpgen, sources, tnscheck
from buildlib.appsession import AppSession
from buildlib.common import BuildError
from buildlib.devices import EmuDevice, _ListFormCalculator

from emulator import Calculator, CalcError, CalcList, CalcMatrix
from emulator.linter import lint_source

from .conftest import GROUPS, copy_samples, load_samples, needs_tools, quiet, run_build

DELIVERABLE_NAMES = ("mathe.tns", "FUNKTIONEN.pdf", "mathe_definitionen.txt")


# ----------------------------------------------------------------------------- helpers
def _stale_release(out: Path) -> None:
    """Pretend an older successful release build left its deliverables in ``out``."""
    for rel in ("dist/mathe.tns", "mathe.tns", "FUNKTIONEN.pdf", "dist/mathe_definitionen.txt",
                "docs/FUNKTIONEN.md", "docs/funktionen.html", "dist/einzeln/alt.txt"):
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"stale")


def _left_deliverables(out: Path) -> list[str]:
    return sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.name in DELIVERABLE_NAMES)


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, (path, old)
    path.write_text(text.replace(old, new), encoding="utf-8")


def _pairs(value):
    assert isinstance(value, CalcList) and len(value.items) % 2 == 0, value
    return [(value.items[i], value.items[i + 1]) for i in range(0, len(value.items), 2)]


# ------------------------------------------------------------------ (2) failure handling
@needs_tools
@pytest.mark.parametrize("case", ["duplicate", "beispiel_error", "beispiel_fehler_text", "lowercase_return"])
def test_broken_library_fails_and_leaves_no_deliverable(tmp_path, case):
    lib = copy_samples(tmp_path / "src")
    if case == "duplicate":
        (lib / "p2").mkdir()
        shutil.copyfile(lib / "kreis.bas", lib / "p2" / "kreis.bas")
    elif case == "beispiel_error":            # dim(5) stops with a device error
        f = lib / "geomittel.bas"
        _replace(f, "| {1.03,1.03,1.0325,1.035,1.06}\n", "| 5\n")
        _replace(f, "## beispiel: geomittel({1.03,1.03,1.0325,1.035,1.06})", "## beispiel: geomittel(5)")
    elif case == "beispiel_fehler_text":      # the beispiel answers with a "Fehler: ..." text
        f = lib / "geomittel.bas"
        _replace(f, "| {1.03,1.03,1.0325,1.035,1.06}\n", "| {1,-2}\n")
        _replace(f, "## beispiel: geomittel({1.03,1.03,1.0325,1.035,1.06})", "## beispiel: geomittel({1,-2})")
    elif case == "lowercase_return":          # the list-form rewrite only knows "Return ["
        _replace(lib / "kreis.bas", 'Return ["Radius r"', 'return ["Radius r"')
    out = tmp_path / "out"
    _stale_release(out)
    code, log = run_build("--src", lib, "--vectors", tmp_path / "src" / "samples.json", "--out", out)
    assert code == 1, log
    assert "BUILD FAILED" in log
    assert _left_deliverables(out) == [], log
    assert not (out / "dist" / "einzeln").exists()


@pytest.mark.parametrize("spelling", ['return ["Radius r"', 'RETURN ["Radius r"', 'Return["Radius r"'])
def test_lowercase_return_label_table_is_reported_in_step1(tmp_path, spelling):
    """FIXED (review F4): the linter accepts these spellings, the list-form rewrite does not."""
    lib = copy_samples(tmp_path)
    _replace(lib / "kreis.bas", 'Return ["Radius r"', spelling)
    with pytest.raises(BuildError) as e:
        sources.load_library(lib, GROUPS, quiet())
    assert any("kreis.bas:32: write the label table exactly as Return" in d for d in e.value.details), e.value.details


def _mixed_columns(lib: Path) -> None:
    """kreis() gets a second Return with a 3-column label table (CONVENTIONS allow 2 or 3
    columns; nothing says that all tables of one function must have the same width).
    The real tree has four such functions (p07a: arireihe, geofolge, geofolge2, georeihe)."""
    _replace(lib / "kreis.bas", 'Return ["Radius r"',
             'If zzrr=1 Then\nReturn ["Radius r",1,1;"Fläche A",pi,pi]\nEndIf\nReturn ["Radius r"')


def test_mixed_label_table_widths_are_accepted_in_step1(tmp_path):
    """FIXED (review F1), decided as: mixed widths are allowed (CONVENTIONS.md allows both widths and
    the four p07a functions use both).  DATA.funcs carries K = 3; the app reads a list-form result
    with K columns and falls back to 2 (P.asTable), so step 1 only refuses a narrower table that
    the app would take for a wider one."""
    lib_dir = copy_samples(tmp_path)
    _mixed_columns(lib_dir)
    lib = sources.load_library(lib_dir, GROUPS, quiet())
    kreis = lib.by_name()["kreis"]
    assert sources.table_widths(kreis.app) == [3, 2]
    entry = sources.func_entry(kreis.app)
    assert entry["ret"] == "table" and entry["K"] == 3


def test_mixed_label_table_widths_that_the_list_form_cannot_tell_apart_are_reported(tmp_path):
    """A 2-column table of 3 rows whose second value is a text is 6 list elements with a text at
    positions 1 and 4: the app would show it as 2 rows of 3 columns."""
    lib_dir = copy_samples(tmp_path)
    _replace(lib_dir / "kreis.bas", 'Return ["Radius r"',
             'If zzrr=1 Then\nReturn ["Radius r",1,1;"Fläche A",pi,pi]\nEndIf\nIf zzrr=2 Then\n'
             'Return ["a",1;"b","zwei";"c",3]\nEndIf\nReturn ["Radius r"')
    with pytest.raises(BuildError) as e:
        sources.load_library(lib_dir, GROUPS, quiet())
    assert any("would be shown as a 3-column table" in d for d in e.value.details), e.value.details


@needs_tools
def test_mixed_label_table_widths_build_and_show_correctly_on_both_table_forms(tmp_path):
    """The whole build passes; the end-to-end gate compares the result page of kreis() with the
    example result on the matrix-form and the list-form handhelds (2-column table, K = 3)."""
    lib = copy_samples(tmp_path / "src")
    _mixed_columns(lib)
    out = tmp_path / "out"
    code, log = run_build("--src", lib, "--vectors", tmp_path / "src" / "samples.json", "--out", out)
    assert code == 0, log
    assert "label tables of 2 and 3 columns in one function (DATA K = 3, the app falls back to 2): kreis" in log
    report = json.loads((out / "build" / "build_report.json").read_text(encoding="utf-8"))
    for r in report["e2e"]:
        assert r["failures"] == [] and r["compared"] == report["functions"], r


@pytest.mark.parametrize("digit", ["²", "６"])
def test_superscript_digit_in_gruppe_is_a_lint_problem_not_a_crash(tmp_path, digit):
    """FIXED (review F5): '²' crashed the linter, the full-width '６' passed as group 6."""
    lib = copy_samples(tmp_path)
    _replace(lib / "kreis.bas", "## gruppe: 6\n", "## gruppe: %s\n" % digit)
    with pytest.raises(BuildError) as e:
        sources.load_library(lib, GROUPS, quiet())
    assert any("must be a group number written with the digits 0-9" in d for d in e.value.details)


@needs_tools
def test_non_ascii_in_every_metadata_field(tmp_path):
    """Umlauts, typographic quotes, a straight quote, the comment sign and symbols in kurz,
    param texts, hinweis and spalten: the build passes, mathe.lua stays pure ASCII and
    the help functions contain no raw quote or comment sign inside a string literal."""
    lib = copy_samples(tmp_path / "src")
    f = lib / "kreis.bas"
    _replace(f, "## kurz: Kreis: eine Größe angeben, die anderen beiden als x",
             '## kurz: Kreis – Größe ≥ 0, Fläche in m² („Ä“ ß €) "zitat" © α')
    _replace(f, "## param: r | Radius | 5", "## param: r | Radius in m², π·r² – „Ü“ | 5")
    _replace(f, "## param: A | Flächeninhalt | x", "## param: Aₒ | Flächeninhalt Δ | x")
    _replace(f, "## beispiel: kreis(5,x,x)", "## beispiel: kreis(5,x,x)\n## hinweis: Größen ≥ 0 – „Ö“ „ß“ ©\n"
                                             "## spalten: Größe Δ | Wert")
    out = tmp_path / "out"
    code, log = run_build("--src", lib, "--vectors", tmp_path / "src" / "samples.json", "--out", out, "--no-pdf")
    assert code == 0, log
    dev = out / "build" / "dev"
    (dev / "mathe.lua").read_bytes().decode("ascii")
    for name in ("kapitel", "suche"):
        text = (dev / "generated" / ("%s.bas" % name)).read_text(encoding="utf-8")
        line = next(ln for ln in text.splitlines() if '"kreis"' in ln)
        assert "zitat" in line and '"zitat"' not in line and "©" not in line
    html = (dev / "docs" / "funktionen.html").read_text(encoding="utf-8")
    assert "&quot;zitat&quot;" in html


# ------------------------------------------------- (3) help functions at full library size
def _synthetic_library(root: Path) -> sources.Library:
    """Every catalog name as a tiny function, spread over the 30 groups (about 280 functions)."""
    names = [n for n in sources.catalog_order() if n not in sources.HELP_NAMES | sources.NOT_BASIC]
    assert len(names) > 250
    for i, name in enumerate(names):
        group = i % 30 + 1
        pkg = root / ("g%02d" % group)
        pkg.mkdir(parents=True, exist_ok=True)
        kurz = ("Berechnet Größe für Übung %d – Zinsen, Fläche, Kreis, Mittelwert ÄÖÜß" % i)[:70]
        (pkg / (name + ".bas")).write_text("\n".join([
            "## name: " + name, "## gruppe: %d" % group, "## syntax: %s(Kapital,Größe)" % name,
            "## kurz: " + kurz, "## param: Kapital | erster Wert | 2", "## param: Größe | zweiter Wert | 3",
            "## beispiel: %s(2,3)" % name,
            "Define LibPub %s(zza,zzb)=Func" % name, "©%s(Kapital,Größe): Testfunktion" % name,
            "Return zza*zzb+%d" % i, "EndFunc"]) + "\n", encoding="utf-8")
    funcs, problems = sources.read_funcs(root)
    assert not problems
    groups = sources.load_groups(GROUPS)
    return sources.Library(funcs=sources.sort_funcs(funcs, sources.catalog_order()), groups=groups,
                           src_dir=root, catalog=sources.catalog_order())


@pytest.fixture(scope="module")
def synthetic_help(tmp_path_factory):
    root = tmp_path_factory.mktemp("synthetic")
    lib = _synthetic_library(root / "src")
    out = root / "generated"
    texts, _vectors, entries = helpgen.generate(lib, "1.0.0", out)
    for name, text in texts.items():
        (out / (name + ".bas")).parent.mkdir(parents=True, exist_ok=True)
        (out / (name + ".bas")).write_text(text, encoding="utf-8")
    funcs, problems = sources.read_funcs(out, generated=True)
    assert not problems
    return {"lib": lib, "texts": texts, "entries": entries, "funcs": {f.name: f for f in funcs}}


def test_synthetic_280_help_functions_lint_clean_and_short_lines(synthetic_help):
    lib = synthetic_help["lib"]
    for f in synthetic_help["funcs"].values():
        assert [str(m) for m in lint_source(f.emu, catalog=lib.catalog)] == []
        assert max(len(t) for _, t in f.emu.code_lines) <= helpgen.MAX_LINE
    hilfe = synthetic_help["texts"]["hilfe"]
    assert "%d Funktionen in 30 Gruppen" % (len(lib.funcs) + 4) in hilfe


@pytest.mark.parametrize("form", ["matrix", "list"])
def test_synthetic_280_help_functions_in_the_emulator(synthetic_help, form):
    """kapitel(n) lists exactly the functions of group n, suche() agrees with an independent
    model, on a matrix-form and on a list-form document."""
    lib = synthetic_help["lib"]
    calc = Calculator() if form == "matrix" else _ListFormCalculator()
    for f in synthetic_help["funcs"].values():
        calc.eval(f.emu.text("newline"))
    for g in range(1, 31):
        names = [n for n, _ in _pairs(calc.eval("kapitel(%d)" % g))]
        want = [f.name for f in lib.funcs if f.group == g]
        if g == 30:
            want = sorted(set(want) | {"hilfe", "kapitel", "suche", "ueber"})
            names = sorted(names)
        assert names == want, g
    meta = {f.name: (f.name + " " + f.meta["kurz"]).lower() for f in lib.funcs}
    for query in ("übung 21", "größe", "abb", "zinsen, fl"):
        got = calc.eval('suche("%s")' % query)
        hits = {n for n, _ in _pairs(got)[1:]}
        assert {n for n in hits if n in meta} == {n for n, text in meta.items() if query in text}, query
    assert calc.eval('suche("ZINS")').startswith("Keine Funktion gefunden")
    for bad in ("kapitel(31)", "kapitel(x)", 'kapitel("5")', "kapitel(2.5)"):
        assert calc.eval(bad) == helpgen.ERR_GROUP


@pytest.mark.xfail(strict=True, reason="REVIEW F3, NOT FIXED ON PURPOSE: suche(zins) - search text typed WITHOUT "
                   "quotes - stops with device error 210 in dim().  No documented test tells a string from a symbol: "
                   "getType(...)=\"STR\" is only evidenced by a third-party source (another one says \"STRING\"), "
                   "CONVENTIONS.md and the linter allow only \"NUM\", and the emulator refuses getType of a symbol "
                   "and string() of a string as undocumented.  A wrong guess would turn EVERY correct "
                   "suche(\"zins\") into the error hint, which is worse than the device error for the wrong input")
def test_suche_without_quotes_answers_with_the_hint(synthetic_help):
    calc = Calculator()
    for f in synthetic_help["funcs"].values():
        calc.eval(f.emu.text("newline"))
    assert calc.eval("suche(zins)") == helpgen.ERR_NOT_TEXT


# ---------------------------------------------------------- (4)-(6) on the sample build
def test_selftest_set_rules(sample_build):
    data = json.loads((sample_build.build / "selftest.json").read_text(encoding="utf-8"))
    tests = data["tests"]
    assert tests
    for t in tests:
        expr = t.get("e") or t.get("c")
        assert "|" not in expr, t
        if "v" in t:
            assert t["t"] > 0
            if t["rel"]:
                assert t["t"] >= 1e-6
            else:
                assert t["t"] >= 1e-6 * abs(t["v"]) - 1e-18, t
    report = json.loads((sample_build.build / "build_report.json").read_text(encoding="utf-8"))
    count = {}
    for t in tests:
        count[t["f"]] = count.get(t["f"], 0) + 1
    assert report["device_tests"]["tests"] == len(tests)
    assert report["device_tests"]["functions"] == len(count)
    assert max(count.values()) <= 2
    catalog = json.loads((sample_build.build / "catalog.json").read_text(encoding="utf-8"))
    names = {f["name"] for f in catalog["functions"]}
    assert set(report["device_tests"]["without_test"]) == names - set(count)


@needs_tools
@pytest.mark.parametrize("form,variant", [("matrix", "D"), ("list", "D")])
def test_selftest_set_passes_with_installer_variant_d(sample_build, form, variant):
    """Step 5 verifies with variant A only; the tests must also pass after a plain-one-line install."""
    script = (sample_build.build / "mathe.lua").read_text(encoding="ascii")
    tests = json.loads((sample_build.build / "selftest.json").read_text(encoding="utf-8"))["tests"]
    session = AppSession(script, EmuDevice(form, variant)).start()
    for t in tests:
        passed, fail = session.run_test(t)
        assert passed, (t, fail)


def test_e2e_gate_covered_all_four_handhelds(sample_build):
    report = json.loads((sample_build.build / "build_report.json").read_text(encoding="utf-8"))
    n = report["functions"]
    labels = sorted(r["label"] for r in report["e2e"])
    assert labels == sorted(["matrix form, variant A", "list form, variant A",
                             "matrix form, variant D", "list form, variant D"])
    for r in report["e2e"]:
        assert r["failures"] == []
        assert r["installed"] == n and r["evaluated"] == n
        assert r["tests_ok"] == report["device_tests"]["tests"]


def test_published_tns_is_a_well_formed_document(sample_build):
    lua = (sample_build.build / "mathe.lua").read_bytes()
    for tns in (sample_build.out / "dist" / "mathe.tns", sample_build.out / "mathe.tns"):
        tnscheck.check_container(tns.read_bytes())
    assert (sample_build.out / "dist" / "mathe.tns").read_bytes() == (sample_build.out / "mathe.tns").read_bytes()
    assert lua.isascii() and b"]]>" not in lua


def test_pdf_index_lists_every_function(sample_build):
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("pdftotext not installed")
    import subprocess
    text = subprocess.run([pdftotext, "-layout", str(sample_build.out / "FUNKTIONEN.pdf"), "-"],
                          capture_output=True, text=True, check=True).stdout
    catalog = json.loads((sample_build.build / "catalog.json").read_text(encoding="utf-8"))
    index = text[text.rindex("Alphabetisches Verzeichnis"):]
    for f in catalog["functions"]:
        assert re.search(r"\b%s\b.*Gr\. %d\s+\d+" % (f["name"], f["group"]), index), f["name"]
    assert "x = gesuchte Größe" in text
