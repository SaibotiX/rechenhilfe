"""Shared fixtures of the build tests.

Everything runs against the stable sample library ``tests/samples`` (5 functions + its
vector file).  The complete sample build (all nine steps, including Luna, the harness and
the PDF) runs once per test session into a temporary folder; the tests of the single
steps inspect its output or call the step functions directly on copies of the samples.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

TOOLS = Path(__file__).resolve().parents[2]
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from buildlib import common, helpgen, sources  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
SAMPLE_VECTORS = SAMPLES / "samples.json"
GROUPS = common.DEFAULT_GROUPS
APP = common.DEFAULT_APP
VERSION = "9.8.7"


def load_build_module():
    """tools/build.py as a module (``import build`` would find the project's build/ folder)."""
    spec = importlib.util.spec_from_file_location("mathe_build_py", TOOLS / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_build(*args) -> tuple[int, str]:
    """Run ``build.py`` in-process; returns (exit code, console output)."""
    build = load_build_module()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = build.main([str(a) for a in args])
    return code, buf.getvalue()


def quiet() -> common.Report:
    return common.Report(quiet=True)


def load_samples(src: Path = SAMPLES) -> sources.Library:
    return sources.load_library(src, GROUPS, quiet())


def with_help(lib: sources.Library, out_dir: Path, version: str = VERSION):
    """``lib`` plus the generated help functions (as step 3 of the build does it)."""
    funcs, vfile = helpgen.build_help(lib, version, out_dir, quiet())
    lib.funcs = sources.sort_funcs(lib.funcs + funcs, lib.catalog)
    return lib, vfile


def copy_samples(dest: Path) -> Path:
    """A writable copy of the sample library: ``dest/samples/*.bas`` + ``dest/samples.json``."""
    lib = dest / "samples"
    lib.mkdir(parents=True)
    for f in SAMPLES.glob("*.bas"):
        shutil.copyfile(f, lib / f.name)
    shutil.copyfile(SAMPLE_VECTORS, dest / "samples.json")
    return lib


def tools_ready() -> bool:
    return bool(common.find_tool("luna", "LUNA") and common.find_tool("luac", "LUAC"))


needs_tools = pytest.mark.skipif(not tools_ready(), reason="luna/luac missing: run tools/get_tools.sh once")
needs_chrome = pytest.mark.skipif(common.find_chrome() is None, reason="Google Chrome / Chromium not installed")


@pytest.fixture(scope="session")
def sample_build(tmp_path_factory):
    """The complete release build of the sample library (all nine steps)."""
    if not tools_ready():
        pytest.skip("luna/luac missing: run tools/get_tools.sh once")
    if common.find_chrome() is None:
        pytest.skip("Google Chrome / Chromium not installed (needed for FUNKTIONEN.pdf)")
    out = tmp_path_factory.mktemp("sample_build")
    code, log = run_build("--src", SAMPLES, "--vectors", SAMPLE_VECTORS, "--out", out, "--version", VERSION)
    return SimpleNamespace(code=code, log=log, out=out, build=out / "build")


@pytest.fixture(scope="session")
def help_lib(tmp_path_factory):
    """Sample library + generated help functions (do not modify)."""
    lib = load_samples()
    lib, vfile = with_help(lib, tmp_path_factory.mktemp("generated"))
    return SimpleNamespace(lib=lib, vfile=vfile)
