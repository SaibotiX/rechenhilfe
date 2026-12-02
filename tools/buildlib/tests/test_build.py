"""The whole pipeline (tools/build.py) on the sample library: release build, determinism,
failed builds leave nothing behind, development builds, step 9 (publishing)."""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from buildlib import common, docgen, e2e

from .conftest import SAMPLE_VECTORS, SAMPLES, TOOLS, VERSION, copy_samples, needs_tools, run_build

DELIVERABLES = ["mathe.tns", "FUNKTIONEN.pdf", "dist/mathe.tns", "dist/mathe_definitionen.txt", "dist/einzeln",
                "docs/FUNKTIONEN.md", "docs/funktionen.html"]
SAME_BYTES = ["build/mathe.lua", "build/catalog.json", "build/selftest.json", "build/generated/hilfe.bas",
              "build/generated/kapitel.bas", "build/generated/suche.bas", "build/generated/ueber.bas",
              "build/generated/generated.json", "dist/mathe.tns", "dist/mathe_definitionen.txt", "docs/FUNKTIONEN.md",
              "docs/funktionen.html"]


def _stale(out):
    """Fake deliverables of an older build."""
    for rel in DELIVERABLES:
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith("einzeln"):
            path.mkdir(exist_ok=True)
            (path / "alt.txt").write_text("alt")
        else:
            path.write_bytes(b"stale")


def _none_left(out):
    return [rel for rel in DELIVERABLES if (out / rel).exists()]


def test_release_build_of_the_samples(sample_build):
    assert sample_build.code == 0, sample_build.log
    out, log = sample_build.out, sample_build.log
    for step in ("1", "2", "3", "4", "5", "6", "6b", "7", "8", "9"):
        assert "== Step %s:" % step in log
    assert "BUILD OK: version %s, 9 functions" % VERSION in log
    assert "Not verified on a real calculator" in log
    assert "gate passed on all four simulated handhelds" in log
    for rel in DELIVERABLES:
        assert (out / rel).exists(), rel
    assert (out / "mathe.tns").read_bytes() == (out / "dist" / "mathe.tns").read_bytes()
    assert (out / "FUNKTIONEN.pdf").read_bytes().startswith(b"%PDF")
    assert len(list((out / "dist" / "einzeln").iterdir())) == 9
    summary = json.loads((out / "build" / "build_report.json").read_text(encoding="utf-8"))
    assert summary["ok"] is True and summary["functions"] == 9 and summary["development_build"] is False
    assert [r["failures"] for r in summary["e2e"]] == [[], [], [], []]
    assert summary["device_tests"]["without_test"] == ["ableitung"]


@needs_tools
def test_build_is_deterministic(sample_build, tmp_path):
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", tmp_path, "--version", VERSION,
                          "--jobs", "1")
    assert code == 0, log
    for rel in SAME_BYTES:
        assert (tmp_path / rel).read_bytes() == (sample_build.out / rel).read_bytes(), rel
    for f in (sample_build.out / "dist" / "einzeln").iterdir():
        assert (tmp_path / "dist" / "einzeln" / f.name).read_bytes() == f.read_bytes()


def test_failing_vector_removes_every_old_deliverable(tmp_path):
    src = copy_samples(tmp_path / "in")
    data = json.loads(SAMPLE_VECTORS.read_text(encoding="utf-8"))
    data[0]["checks"][0]["value"] = 1.0
    bad = tmp_path / "in" / "samples.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    out = tmp_path / "out"
    _stale(out)
    code, log = run_build("--src", src, "--vectors", bad, "--out", out)
    assert code == 1
    assert "BUILD FAILED: 1 of 12 vectors FAILED" in log
    assert _none_left(out) == []
    summary = json.loads((out / "build" / "build_report.json").read_text(encoding="utf-8"))
    assert summary["ok"] is False and "FAILED" in summary["error"]


def test_lint_error_fails_the_build(tmp_path):
    src = copy_samples(tmp_path / "in")
    kreis = src / "kreis.bas"
    kreis.write_text(kreis.read_text(encoding="utf-8").replace("Local zzk,zzrr", "Local zzk,zzrr,rr"), encoding="utf-8")
    code, log = run_build("--src", src, "--vectors", tmp_path / "in" / "samples.json", "--out", tmp_path / "out")
    assert code == 1 and "BUILD FAILED: step 1 found" in log and "kreis.bas" in log


@needs_tools
def test_failed_gate_leaves_no_document(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise common.BuildError("end-to-end check FAILED (1 problem(s))", ["[simulated] guided mode kreis: error"])

    monkeypatch.setattr(e2e, "run_e2e", fail)
    out = tmp_path / "out"
    _stale(out)
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", out, "--no-pdf", "--skip-vectors")
    assert code == 1 and "end-to-end check FAILED" in log
    assert not (out / "build" / "dev" / "dist" / "mathe.tns").exists()
    # a development build never touches the release files ...
    assert _none_left(out) == DELIVERABLES
    # ... a release build removes them
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", out)
    assert code == 1 and _none_left(out) == []
    assert not (out / "build" / "stage" / "dist" / "mathe.tns").exists()


@needs_tools
def test_internal_error_fails_loudly(tmp_path, monkeypatch):
    def crash(*args, **kwargs):
        raise RuntimeError("simulated bug")

    monkeypatch.setattr(docgen, "build_docs", crash)
    out = tmp_path / "out"
    _stale(out)
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", out)
    assert code == 1
    assert "BUILD FAILED: internal error in the build tools (RuntimeError: simulated bug)" in log
    assert "Traceback" in log
    assert _none_left(out) == []
    assert not (out / "build" / "stage" / "dist" / "mathe.tns").exists()


def test_missing_luna_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "BIN_DIR", tmp_path / "nobin")
    monkeypatch.delenv("LUNA", raising=False)
    monkeypatch.delenv("LUAC", raising=False)
    out = tmp_path / "out"
    _stale(out)
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", out)
    assert code == 1 and "BUILD FAILED: luac not found" in log and "get_tools.sh" in log
    assert _none_left(out) == []


@needs_tools
def test_development_build(tmp_path):
    out = tmp_path / "out"
    _stale(out)
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", out, "--only", "samples",
                          "--no-pdf", "--version", "2.0.0")
    assert code == 0, log
    assert "DEVELOPMENT BUILD finished - NOT a release" in log and "version 2.0.0-dev" in log
    dev = out / "build" / "dev"
    assert (dev / "dist" / "mathe.tns").exists() and (dev / "mathe.lua").exists()
    assert 'Return "2.0.0-dev"' in (dev / "generated" / "ueber.bas").read_text(encoding="utf-8")
    assert not (dev / "FUNKTIONEN.pdf").exists()
    assert _none_left(out) == DELIVERABLES                        # untouched
    assert (out / "mathe.tns").read_bytes() == b"stale"


def test_unknown_package_for_only(tmp_path):
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", tmp_path, "--only", "p99")
    assert code == 1 and "no such package" in log


def test_bad_arguments():
    for args in (["--jobs", "0"], ["--version", 'a"b']):
        with pytest.raises(SystemExit):
            run_build(*args)


def test_command_line_help():
    res = subprocess.run([sys.executable, str(TOOLS / "build.py"), "--help"], capture_output=True, text=True)
    assert res.returncode == 0 and "--skip-vectors" in res.stdout and "--only" in res.stdout


def test_get_tools_script_is_valid_and_idempotent():
    script = TOOLS / "get_tools.sh"
    assert subprocess.run(["bash", "-n", str(script)]).returncode == 0
    if common.find_tool("luna", "LUNA") == str(common.BIN_DIR / "luna") and (common.BIN_DIR / "luac").exists():
        res = subprocess.run(["bash", str(script)], capture_output=True, text=True, timeout=60)
        assert res.returncode == 0 and "already there" in res.stdout
