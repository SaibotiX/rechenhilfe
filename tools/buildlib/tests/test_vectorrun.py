"""Step 2: every vector file through the vector runner; nothing may fail."""
from __future__ import annotations

import json

import pytest

from buildlib import vectorrun
from buildlib.common import BuildError

from .conftest import SAMPLE_VECTORS, SAMPLES, copy_samples, quiet

NAMES = ["ableitung", "geomittel", "kreis", "quadgl", "zinseszins"]


def _vectors():
    return json.loads(SAMPLE_VECTORS.read_text(encoding="utf-8"))


def test_sample_vectors_pass_in_all_twelve_runs():
    report = quiet()
    vfiles = vectorrun.run_vectors(SAMPLES, [SAMPLE_VECTORS], NAMES, report)
    assert len(vfiles) == 1 and vfiles[0].package == "samples"
    results = vfiles[0].results
    assert len(results) == len(_vectors())
    assert all(r.ok for r in results)
    assert all(r.runs == 12 for r in results)              # 3 mode sets x 2 zeros orders x 2 text forms
    summary = report.summary["vectors"]["samples"]
    assert summary == {"files": 1, "functions": 5, "vectors": len(results), "runs": 12 * len(results),
                       "failed": 0, "ran": True}


def test_parallel_and_serial_runs_agree(tmp_path):
    lib = copy_samples(tmp_path)
    data = _vectors()
    half = len(data) // 2
    (tmp_path / "a.json").write_text(json.dumps(data[:half]), encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps(data[half:]), encoding="utf-8")
    paths = [tmp_path / "a.json", tmp_path / "b.json"]
    serial = vectorrun.run_vectors(lib, paths, NAMES, quiet(), jobs=1)
    parallel = vectorrun.run_vectors(lib, paths, NAMES, quiet(), jobs=2)
    key = [(r.file, r.index, r.ok, r.runs) for v in serial for r in v.results]
    assert key == [(r.file, r.index, r.ok, r.runs) for v in parallel for r in v.results]


def test_a_failing_vector_fails_the_build(tmp_path):
    lib = copy_samples(tmp_path)
    data = _vectors()
    data[0]["checks"][0]["value"] = 2837.0                 # zinseszins: wrong by 0.04
    bad = tmp_path / "samples.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(BuildError) as exc:
        vectorrun.run_vectors(lib, [bad], NAMES, quiet())
    assert "1 of %d vectors FAILED" % len(data) in exc.value.message
    assert any("zinseszins" in d for d in exc.value.details)


def test_malformed_vector_files_fail(tmp_path):
    lib = copy_samples(tmp_path)
    broken = tmp_path / "broken.json"
    broken.write_text("[{", encoding="utf-8")
    with pytest.raises(BuildError, match="malformed"):
        vectorrun.run_vectors(lib, [broken], NAMES, quiet())
    wrong_fn = tmp_path / "wrong.json"
    wrong_fn.write_text(json.dumps([{"fn": "kreis", "call": "quadgl(1,2,3)", "checks": [{"value": 1}]}]),
                        encoding="utf-8")
    with pytest.raises(BuildError, match="malformed"):
        vectorrun.run_vectors(lib, [wrong_fn], NAMES, quiet())


def test_no_vectors_is_an_error_unless_skipped(tmp_path):
    with pytest.raises(BuildError, match="no vector files"):
        vectorrun.run_vectors(SAMPLES, [tmp_path], NAMES, quiet())
    report = quiet()
    assert vectorrun.run_vectors(SAMPLES, [tmp_path], NAMES, report, skip=True) == []
    assert report.warnings


def test_skip_validates_but_does_not_run(tmp_path):
    report = quiet()
    vfiles = vectorrun.run_vectors(SAMPLES, [SAMPLE_VECTORS], NAMES, report, skip=True)
    assert vfiles[0].results == []
    assert any("NOT run" in w for w in report.warnings)


def test_coverage_and_min_vectors():
    report = quiet()
    vectorrun.run_vectors(SAMPLES, [SAMPLE_VECTORS], NAMES + ["ohnevektor"], report, skip=True)
    assert report.summary["functions_without_vectors"] == ["ohnevektor"]
    with pytest.raises(BuildError, match="fewer than 3 vectors"):
        vectorrun.run_vectors(SAMPLES, [SAMPLE_VECTORS], NAMES, quiet(), skip=True, min_vectors=3)


def test_find_files_order_and_only(tmp_path):
    for name in ("p02.json", "p01.verify.json", "p01.json", "notes.txt"):
        (tmp_path / name).write_text("[]", encoding="utf-8")
    files = vectorrun.find_files([tmp_path])
    assert [f.name for f in files] == ["p01.json", "p01.verify.json", "p02.json"]
    assert [f.name for f in vectorrun.find_files([tmp_path], only="p01")] == ["p01.json", "p01.verify.json"]
    assert vectorrun.package_of(tmp_path / "p01.verify.json") == ("p01", True)
    with pytest.raises(BuildError, match="does not exist"):
        vectorrun.find_files([tmp_path / "missing.json"])
