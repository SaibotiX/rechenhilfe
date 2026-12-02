"""Step 1: load + lint the library, consistency checks, example calls."""
from __future__ import annotations

import json
import shutil

import pytest

from buildlib import sources
from buildlib.common import BuildError

from .conftest import GROUPS, SAMPLES, copy_samples, load_samples, quiet


def test_samples_load_clean():
    lib = load_samples()
    names = [f.name for f in lib.funcs]
    assert sorted(names) == ["ableitung", "geomittel", "kreis", "quadgl", "zinseszins"]
    # final order: by group, then catalog order
    assert [f.group for f in lib.funcs] == sorted(f.group for f in lib.funcs)
    assert all(f.example_ok for f in lib.funcs)
    assert {f.package for f in lib.funcs} == {"samples"}
    kreis = lib.by_name()["kreis"]
    assert kreis.example_value.nrows == 4                     # the label table of kreis(5,x,x)


def test_missing_catalog_functions_are_reported_not_fatal():
    report = quiet()
    sources.load_library(SAMPLES, GROUPS, report)
    assert any("catalog functions are not in the source tree" in w for w in report.warnings)
    assert "zinseszins" not in report.summary["catalog_missing"]


def _broken(tmp_path, name, old, new):
    src = copy_samples(tmp_path)
    path = src / (name + ".bas")
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new), encoding="utf-8")
    return src


def _fails(src, *needles):
    with pytest.raises(BuildError) as exc:
        sources.load_library(src, GROUPS, quiet())
    text = "\n".join([exc.value.message] + exc.value.details)
    for needle in needles:
        assert needle in text, text
    return text


def test_lint_error_fails(tmp_path):
    # prefix minus is outside the safe subset (CONVENTIONS.md)
    src = _broken(tmp_path, "kreis", "zzk:=0\n", "zzk:=-1+1\n")
    _fails(src, "kreis.bas")


def test_unknown_group_fails(tmp_path):
    src = _broken(tmp_path, "kreis", "## gruppe: 6", "## gruppe: 99")
    _fails(src, "gruppe '99' is not a group id")


def test_beispiel_must_be_the_call_of_the_example_values(tmp_path):
    src = _broken(tmp_path, "kreis", "## beispiel: kreis(5,x,x)", "## beispiel: kreis(6,x,x)")
    _fails(src, "is not the call built from the example values", "kreis(5,x,x)")


def test_beispiel_with_error_text_fails(tmp_path):
    src = _broken(tmp_path, "kreis", "## param: r | Radius | 5", "## param: r | Radius | x")
    text = (src / "kreis.bas").read_text(encoding="utf-8").replace("## beispiel: kreis(5,x,x)", "## beispiel: kreis(x,x,x)")
    (src / "kreis.bas").write_text(text, encoding="utf-8")
    _fails(src, "kreis")


def test_file_name_must_be_function_name(tmp_path):
    src = copy_samples(tmp_path)
    (src / "kreis.bas").rename(src / "kreis2.bas")
    _fails(src, "kreis2.bas")


def test_duplicate_names_fail(tmp_path):
    src = copy_samples(tmp_path)
    (src / "zweites").mkdir()
    shutil.copyfile(src / "kreis.bas", src / "zweites" / "kreis.bas")
    _fails(src, "already defined")


def test_name_must_be_in_catalog(tmp_path):
    src = copy_samples(tmp_path)
    text = (src / "kreis.bas").read_text(encoding="utf-8").replace("kreis(", "kreisneu(").replace(
        "## name: kreis", "## name: kreisneu")
    (src / "kreis.bas").unlink()
    (src / "kreisneu.bas").write_text(text, encoding="utf-8")
    _fails(src, "kreisneu")


def test_example_value_with_top_level_comma_fails(tmp_path):
    src = copy_samples(tmp_path)
    p = src / "geomittel.bas"
    text = p.read_text(encoding="utf-8")
    text = text.replace("| {1.03,1.03,1.0325,1.035,1.06}\n", "| 1.03,1.06\n").replace(
        "## beispiel: geomittel({1.03,1.03,1.0325,1.035,1.06})", "## beispiel: geomittel(1.03,1.06)")
    p.write_text(text, encoding="utf-8")
    _fails(src, "comma outside brackets")


def test_only_selects_one_package(tmp_path):
    src = tmp_path / "lib"
    for pkg, names in (("p1", ["kreis", "quadgl"]), ("p2", ["zinseszins"])):
        (src / pkg).mkdir(parents=True)
        for n in names:
            shutil.copyfile(SAMPLES / (n + ".bas"), src / pkg / (n + ".bas"))
    lib = sources.load_library(src, GROUPS, quiet(), only="p1")
    assert sorted(f.name for f in lib.funcs) == ["kreis", "quadgl"]
    assert {f.package for f in lib.funcs} == {"p1"}
    with pytest.raises(BuildError, match="no such package"):
        sources.load_library(src, GROUPS, quiet(), only="p9")


def test_bad_group_list(tmp_path):
    bad = tmp_path / "groups.json"
    bad.write_text(json.dumps([{"id": 1, "title": "A"}, {"id": 1, "title": "B"}]), encoding="utf-8")
    with pytest.raises(BuildError) as exc:
        sources.load_groups(bad)
    assert any("appears twice" in d for d in exc.value.details)
    bad.write_text("{", encoding="utf-8")
    with pytest.raises(BuildError):
        sources.load_groups(bad)


def test_empty_source_folder(tmp_path):
    with pytest.raises(BuildError, match="no .bas files"):
        sources.load_library(tmp_path, GROUPS, quiet())
    with pytest.raises(BuildError, match="does not exist"):
        sources.load_library(tmp_path / "missing", GROUPS, quiet())


def test_strip_spaces_keeps_strings():
    assert sources.strip_spaces('f( 1, "a b" ,x )') == 'f(1,"a b",x)'
