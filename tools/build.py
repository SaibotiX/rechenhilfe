#!/usr/bin/env python3
"""build.py - turns the MATHE sources into the deliverables (usage: tools/README.md,
file format: docs/FILE_FORMAT.md).

    python tools/build.py                       full build of src/basic + tests/vectors
    python tools/build.py --src tests/samples --vectors tests/samples/samples.json
    python tools/build.py --only p05 --skip-vectors       development build of one package

Steps (each one a function below; the console report is in English):

 1  load + lint every .bas, consistency checks, every beispiel in the emulator
 2  all vector files through the vector runner (12 runs per vector)
 3  generate the help functions ueber(), hilfe(), kapitel(n), suche(text) -> build/generated/
 4  build/catalog.json (metadata + example call and its emulator result)
 5  device self-test set (DATA.tests), every test verified through the Lua app in the emulator
 6  build/mathe.lua -> luac -p -> Luna -> mathe.tns -> container check;
    END-TO-END check in the PC harness on four simulated handhelds (the final gate)
 7  dist/mathe_definitionen.txt and dist/einzeln/<name>.txt
 8  docs/FUNKTIONEN.md, docs/funktionen.html, FUNKTIONEN.pdf (headless Chrome)
 9  publish: dist/mathe.tns, <project>/mathe.tns, <project>/FUNKTIONEN.pdf

The build tolerates nothing: a lint message, a failing vector, a failing end-to-end check or a
missing tool ends it with exit code 1.  A release build also fails for a function without any
vector (--min-vectors, default 1) and for a function without a device self-test that is not on
the reviewed list tools/buildlib/no_device_test.json (development builds only warn).  The deliverables of an older build are removed at
the start and new ones are published only after every step has passed, so a failed build
never leaves a stale mathe.tns behind.

Development switches (--only, --skip-vectors, --skip-e2e, --no-pdf) make a DEVELOPMENT
build: its version gets the suffix "-dev", everything is written below build/dev/ and the
deliverables are not touched.

Nothing here runs on a real calculator; "passed" always means "passed in the PC emulator".
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import traceback
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from buildlib import catalog as catalog_mod            # noqa: E402
from buildlib import docgen, e2e, helpgen, luabuild, selftest, sources, textout, vectorrun  # noqa: E402
from buildlib.common import (DEFAULT_APP, DEFAULT_GROUPS, DEFAULT_SRC, DEFAULT_VECTORS, DEFAULT_VERSION, ROOT,  # noqa: E402
                             BuildError, Outputs, Report, build_memory_limit, limit_memory, remove)

DEV_SUFFIX = "-dev"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Build mathe.tns, the text definitions and the function reference.")
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="library sources: <src>/<package>/<name>.bas "
                    "(default: src/basic)")
    ap.add_argument("--vectors", type=Path, nargs="+", default=[DEFAULT_VECTORS],
                    help="vector files or folders with *.json (default: tests/vectors)")
    ap.add_argument("--groups", type=Path, default=DEFAULT_GROUPS, help="group list (default: src/meta/groups.json)")
    ap.add_argument("--app", type=Path, default=DEFAULT_APP, help="Lua front end (default: src/lua/app.lua)")
    ap.add_argument("--version", default=DEFAULT_VERSION, help="library version, returned by ueber() (default: %(default)s)")
    ap.add_argument("--out", type=Path, default=ROOT, help="project folder that receives build/, dist/, docs/ and the "
                    "final files (default: the project)")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1), help="worker processes for the vector "
                    "runs and the end-to-end check (default: %(default)s)")
    ap.add_argument("--min-vectors", type=int, default=None, metavar="N", help="fail if a function has fewer than N "
                    "vectors (CONVENTIONS.md asks for 3, fewer are reported; default: 1 for a release build, 0 for a "
                    "development build)")
    ap.add_argument("--untested-ok", type=Path, default=selftest.UNTESTED_FILE, metavar="FILE",
                    help="reviewed list of functions that may go without a device self-test (default: "
                    "tools/buildlib/no_device_test.json); a release build fails for any other such function")
    ap.add_argument("--tests-per-function", type=int, default=2, metavar="N", help="device self-tests per function "
                    "(default: %(default)s)")
    ap.add_argument("--unicode-ui", action="store_true", help="set ASCII_UI = false in the app (only after the report "
                    "line 'Zeichentest' showed the characters on a real handheld)")
    dev = ap.add_argument_group("development builds (output below build/dev/, nothing is published)")
    dev.add_argument("--only", metavar="PACKAGE", help="build only this package (folder below --src) and its vectors")
    dev.add_argument("--skip-vectors", action="store_true", help="validate the vector files but do not run them")
    dev.add_argument("--skip-e2e", action="store_true", help="skip the end-to-end check in the PC harness")
    dev.add_argument("--no-pdf", action="store_true", help="do not call Chrome (no FUNKTIONEN.pdf)")
    args = ap.parse_args(argv)
    if args.jobs < 1 or args.tests_per_function < 0 or (args.min_vectors is not None and args.min_vectors < 0):
        ap.error("--jobs must be >= 1, --tests-per-function and --min-vectors >= 0")
    if not args.version.strip() or '"' in args.version or any(ord(c) < 32 or ord(c) > 126 for c in args.version):
        ap.error("--version must be printable ASCII without quotes")
    args.dev = bool(args.only or args.skip_vectors or args.skip_e2e or args.no_pdf)
    if args.min_vectors is None:
        args.min_vectors = 0 if args.dev else 1
    if args.dev and not args.version.endswith(DEV_SUFFIX):
        args.version += DEV_SUFFIX
    return args


# ------------------------------------------------------------------------- steps
def step1_load(args, report: Report) -> sources.Library:
    report.step("1", "load and lint the library sources")
    return sources.load_library(args.src, args.groups, report, only=args.only)


def step2_vectors(args, lib: sources.Library, report: Report) -> list[vectorrun.VectorFile]:
    report.step("2", "run all test vectors (3 mode combinations x 2 orders of zeros x 2 text forms)")
    return vectorrun.run_vectors(args.src, args.vectors, [f.name for f in lib.funcs], report, only=args.only,
                                 skip=args.skip_vectors, jobs=args.jobs, min_vectors=args.min_vectors)


def step3_help(args, lib: sources.Library, out: Outputs, report: Report) -> vectorrun.VectorFile:
    report.step("3", "generate the help functions ueber(), hilfe(), kapitel(n), suche(text)")
    funcs, vfile = helpgen.build_help(lib, args.version, out.generated, report)
    lib.funcs = sources.sort_funcs(lib.funcs + funcs, lib.catalog)
    report.info("written to %s" % out.generated)
    return vfile


def step4_catalog(args, lib: sources.Library, out: Outputs, report: Report) -> dict:
    report.step("4", "catalog.json: metadata and example results")
    cat = catalog_mod.build_catalog(lib, args.version, report)
    catalog_mod.write_catalog(cat, out.catalog)
    report.info("written to %s" % out.catalog)
    return cat


def step5_selftest(args, lib: sources.Library, vfiles: list[vectorrun.VectorFile], out: Outputs, report: Report) -> list[dict]:
    report.step("5", "device self-test set (verified through the Lua app on a matrix-form and a list-form device)")
    result = selftest.build_selftest(lib, vfiles, args.version, args.app, report, per_function=args.tests_per_function,
                                     untested=selftest.load_untested(args.untested_ok), strict=not args.dev)
    selftest.write_selftest(result, out.selftest)
    report.info("written to %s (tests, dropped candidates, checks that cannot be expressed)" % out.selftest)
    return result["tests"]


def step6_lua(args, lib: sources.Library, tests: list[dict], out: Outputs, report: Report) -> str:
    report.step("6", "mathe.lua, luac, Luna, .tns container check")
    _data, script = luabuild.build_lua(lib, tests, args.version, args.app, out.lua, report, unicode_ui=args.unicode_ui)
    luabuild.luac_check(out.lua, report)
    luabuild.luna_pack(out.lua, out.stage_tns, report)
    luabuild.verify_tns(out.stage_tns, report)
    return script


def step6_e2e(args, lib: sources.Library, tests: list[dict], script: str, cat: dict, out: Outputs,
              report: Report) -> None:
    report.step("6b", "END-TO-END check in the PC harness: install -> self-test -> guided mode for every function")
    if args.skip_e2e:
        report.warn("--skip-e2e: the final gate was NOT run")
        return
    try:
        expected = {f["name"]: f["example"]["result"] for f in cat["functions"]}
        e2e.run_e2e(script, [(f.name, f.beispiel, expected.get(f.name)) for f in lib.funcs], len(tests), report,
                    jobs=args.jobs)
    except BuildError:
        remove(out.stage_tns)                      # a .tns that failed the gate must not survive anywhere
        raise
    report.info("gate passed on all four simulated handhelds")


def step7_text(args, lib: sources.Library, out: Outputs, report: Report) -> None:
    report.step("7", "text deliverables")
    textout.write_definitions(lib, args.version, out.stage_dist, report)


def step8_docs(args, cat: dict, out: Outputs, report: Report) -> None:
    report.step("8", "function reference (Markdown, HTML, PDF)")
    docgen.build_docs(cat, out.stage_docs, out.stage_pdf, report, make_pdf=not args.no_pdf)


def step9_publish(args, out: Outputs, report: Report) -> None:
    report.step("9", "publish the deliverables")
    if out.dev:
        report.warn("DEVELOPMENT build: nothing is published; the files stay in %s" % out.stage)
        return
    copies = [
        (out.stage_tns, out.dist / "mathe.tns"),
        (out.stage_dist / "mathe_definitionen.txt", out.dist / "mathe_definitionen.txt"),
        (out.stage_dist / "einzeln", out.dist / "einzeln"),
        (out.stage_docs / "FUNKTIONEN.md", out.docs / "FUNKTIONEN.md"),
        (out.stage_docs / "funktionen.html", out.docs / "funktionen.html"),
        (out.stage_tns, out.out / "mathe.tns"),
        (out.stage_pdf, out.out / "FUNKTIONEN.pdf"),
    ]
    missing = [str(src) for src, _ in copies if not src.exists()]
    if missing:
        raise BuildError("staged files are missing", missing)
    if Path(args.src).resolve() != DEFAULT_SRC.resolve() and out.out.resolve() == ROOT.resolve():
        report.warn("the files published into the project were built from %s, not from the library %s"
                    % (args.src, DEFAULT_SRC))
    for src, dst in copies:
        remove(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copyfile(src, dst)
        report.info("%s%s" % (dst, "/ (%d files)" % len(list(dst.iterdir())) if dst.is_dir() else "  (%d bytes)" % dst.stat().st_size))


# -------------------------------------------------------------------------- main
def clean(out: Outputs) -> None:
    """Remove what an earlier build left: the staging area and - for a full build - every
    deliverable, so that a failed build cannot leave stale files behind."""
    remove(out.stage if not out.dev else out.build)
    for path in (out.generated, out.catalog, out.selftest, out.lua, out.report):
        remove(path)
    if not out.dev:
        for path in out.deliverables():
            remove(path)


def build(args: argparse.Namespace, report: Report) -> None:
    out = Outputs(args.out, dev=args.dev)
    clean(out)
    out.build.mkdir(parents=True, exist_ok=True)
    report.put("version", args.version)
    report.put("development_build", args.dev)
    if args.dev:
        report._write("DEVELOPMENT BUILD (version %s): output in %s, deliverables untouched" % (args.version, out.build))
    lib = step1_load(args, report)
    vfiles = step2_vectors(args, lib, report)
    help_vectors = step3_help(args, lib, out, report)
    cat = step4_catalog(args, lib, out, report)
    tests = step5_selftest(args, lib, vfiles + [help_vectors], out, report)
    script = step6_lua(args, lib, tests, out, report)
    step6_e2e(args, lib, tests, script, cat, out, report)
    step7_text(args, lib, out, report)
    step8_docs(args, cat, out, report)
    step9_publish(args, out, report)
    report.put("functions", len(lib.funcs))
    report.put("warnings", list(report.warnings))


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    limit_memory(build_memory_limit())               # a runaway CAS call fails instead of exhausting the RAM
    report = Report()
    out = Outputs(args.out, dev=args.dev)
    try:
        build(args, report)
    except BuildError as e:
        return _failed(out, report, e.message, e.details)
    except KeyboardInterrupt:
        return _failed(out, report, "interrupted", [])
    except Exception as e:                       # noqa: BLE001 - a bug must fail the build loudly, too
        trace = traceback.format_exc().rstrip().split("\n")
        return _failed(out, report, "internal error in the build tools (%s: %s)" % (type(e).__name__, e), trace)
    seconds = report.finish()
    report.summary.update(ok=True)
    _write_summary(out, report)
    print("", flush=True)
    if report.warnings:
        print("%d warning(s):" % len(report.warnings), flush=True)
        for w in report.warnings:
            print("   " + w, flush=True)
    kind = "DEVELOPMENT BUILD finished - NOT a release" if args.dev else "BUILD OK"
    print("%s: version %s, %d functions, %.1f s" % (kind, args.version, report.summary.get("functions", 0), seconds),
          flush=True)
    print("Not verified on a real calculator: every check above ran in the PC emulator.", flush=True)
    return 0


def _failed(out: Outputs, report: Report, message: str, details: list[str]) -> int:
    """Report a failed build and make sure that no document of this build survives anywhere."""
    seconds = report.finish()
    print("", flush=True)
    print("BUILD FAILED: %s" % message, flush=True)
    for line in details:
        print("   " + line, flush=True)
    remove(out.stage_tns)
    if not out.dev:
        for path in out.deliverables():          # nothing half-made may be mistaken for a release
            remove(path)
        print("   (no deliverables were published; %.1f s)" % seconds, flush=True)
    report.summary.update(ok=False, error=message, details=details)
    _write_summary(out, report)
    return 1


def _write_summary(out: Outputs, report: Report) -> None:
    try:
        out.build.mkdir(parents=True, exist_ok=True)
        out.report.write_text(json.dumps(report.summary, ensure_ascii=False, indent=1, default=str) + "\n",
                              encoding="utf-8")
    except OSError:
        pass


if __name__ == "__main__":
    sys.exit(main())
