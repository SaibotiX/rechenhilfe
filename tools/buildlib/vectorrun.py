"""Step 2 of the build: every vector file through the emulator's vector runner.

``emulator.vectors.VectorRunner`` evaluates each vector twelve times (three global mode
combinations x two orders of zeros()/solve() x both text forms of the library).  All runs
of all vectors must pass; one failing vector fails the build.

A vector file ``<package>.json`` (and ``<package>.verify.json`` written by the independent
verifiers) belongs to the package ``<package>``.  Files are distributed over worker
processes (``--jobs``); the result does not depend on the number of workers.
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, field
from pathlib import Path

from .common import BuildError, Report, limit_memory

from emulator.errors import CalcError                                  # noqa: E402
from emulator.library import LibraryError                            # noqa: E402
from emulator.vectors import VectorError, VectorRunner, report as vector_report, validate  # noqa: E402

VERIFY_SUFFIX = ".verify.json"


@dataclass
class VectorFile:
    path: Path
    package: str
    verify: bool
    vectors: list[dict]
    results: list = field(default_factory=list)          # emulator.vectors.VectorResult

    @property
    def failed(self) -> list:
        return [r for r in self.results if not r.ok]


def package_of(path: Path) -> tuple[str, bool]:
    """(package, is a verifier file) of a vector file name."""
    name = path.name
    if name.endswith(VERIFY_SUFFIX):
        return name[:-len(VERIFY_SUFFIX)], True
    return path.stem, False


def find_files(paths: list[Path], only: str | None = None) -> list[Path]:
    """Vector files of the given files / folders (folders: ``*.json``, not recursive), sorted
    with the main file of a package before its verifier file."""
    files: list[Path] = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(p.glob("*.json"))
        elif p.is_file():
            files.append(p)
        else:
            raise BuildError("vector file or folder %s does not exist" % p)
    if only is not None:
        files = [f for f in files if package_of(f)[0] == only]
    unique = {f.resolve(): f for f in files}
    return sorted(unique.values(), key=lambda f: (package_of(f)[0], package_of(f)[1], f.name))


def load_files(files: list[Path]) -> list[VectorFile]:
    """Read and validate the vector files (structure, tolerances, the call must call ``fn``)."""
    out, problems = [], []
    for f in files:
        try:
            vectors = json.loads(f.read_text(encoding="utf-8"))
            validate(vectors, str(f))
        except (OSError, json.JSONDecodeError) as e:
            problems.append("%s: cannot be read as JSON (%s)" % (f, e))
            continue
        except (VectorError, CalcError) as e:
            problems.append(str(e))
            continue
        package, verify = package_of(f)
        out.append(VectorFile(f, package, verify, vectors))
    if problems:
        raise BuildError("%d vector file(s) are malformed" % len(problems), problems)
    return out


# --------------------------------------------------------------------- execution
_RUNNER: VectorRunner | None = None


def _init_worker(src_dir: str, memory_limit: int | None = None) -> None:
    global _RUNNER
    if memory_limit:
        _limit_memory(memory_limit)
    _RUNNER = VectorRunner(src_dir, lint=False)


def worker_memory_limit(workers: int) -> int | None:
    """Address-space limit of one worker process: 3/4 of the RAM shared by the workers, at least
    1.5 GB.  A vector that makes the emulator's CAS run away then fails as that vector (a
    MemoryError inside the emulator) instead of the kernel killing some process of the machine."""
    try:
        total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        return None
    return max(int(total * 0.75 / max(workers, 1)), 1536 * 2 ** 20)


def _limit_memory(limit: int) -> None:
    limit_memory(limit)


def _run_file(path: str) -> tuple[str, list, str | None]:
    assert _RUNNER is not None
    try:
        return path, _RUNNER.run_file(path), None
    except (VectorError, CalcError, LibraryError) as e:
        return path, [], str(e)


def execute(src_dir: Path, vfiles: list[VectorFile], jobs: int = 1) -> None:
    """Run the vectors of ``vfiles`` against the library in ``src_dir`` (fills ``results``)."""
    if not vfiles:
        return
    paths = [str(v.path) for v in vfiles]
    workers = max(1, min(jobs, len(paths)))
    try:
        if workers == 1:
            _init_worker(str(src_dir))
            done = [_run_file(p) for p in paths]
        else:
            with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                                     initargs=(str(src_dir), worker_memory_limit(workers))) as pool:
                done = list(pool.map(_run_file, paths))
    except (LibraryError, CalcError) as e:
        raise BuildError("the vector runner could not load the library in %s" % src_dir, [str(e)]) from None
    except BrokenProcessPool as e:
        raise BuildError("a vector worker process was killed (%s)" % e, [
            "usually the computer ran out of memory: run the build again with fewer workers, e.g. --jobs 2"]) from None
    errors = []
    for v, (_path, results, error) in zip(vfiles, done):
        if error:
            errors.append(error)
        v.results = results
    if errors:
        raise BuildError("%d vector file(s) could not be run" % len(errors), errors)


def coverage(vfiles: list[VectorFile], names: list[str]) -> dict[str, int]:
    """Number of vectors per function name (functions without vectors included with 0)."""
    counts = {n: 0 for n in names}
    for v in vfiles:
        for vec in v.vectors:
            if vec["fn"] in counts:
                counts[vec["fn"]] += 1
    return counts


def summarise(vfiles: list[VectorFile], report: Report, ran: bool) -> list[str]:
    """Per-package table on the console; returns the failure lines."""
    packages: dict[str, dict] = {}
    for v in vfiles:
        p = packages.setdefault(v.package, {"files": 0, "vectors": 0, "failed": 0, "runs": 0, "functions": set()})
        p["files"] += 1
        p["vectors"] += len(v.vectors)
        p["failed"] += len(v.failed)
        p["runs"] += sum(r.runs for r in v.results)
        p["functions"].update(vec["fn"] for vec in v.vectors)
    width = max([len(p) for p in packages] + [7])
    report.info("%-*s  files  functions  vectors  %s" % (width, "package", "runs    failed" if ran else "(not run)"))
    for name in sorted(packages):
        p = packages[name]
        tail = "%-6d  %d" % (p["runs"], p["failed"]) if ran else ""
        report.info("%-*s  %-5d  %-9d  %-7d  %s" % (width, name, p["files"], len(p["functions"]), p["vectors"], tail))
    report.put("vectors", {name: {"files": p["files"], "functions": len(p["functions"]), "vectors": p["vectors"],
                                  "runs": p["runs"], "failed": p["failed"], "ran": ran}
                           for name, p in sorted(packages.items())})
    lines: list[str] = []
    for v in vfiles:
        if v.failed:
            lines.append("%s:" % v.path)
            lines += ["  " + ln for ln in vector_report(v.failed).split("\n")[:-1]]
    return lines


# -------------------------------------------------------------------------- step
CONVENTIONS_VECTORS = 3                 # vectors per function that CONVENTIONS.md asks for


def run_vectors(src_dir: Path, vector_paths: list[Path], names: list[str], report: Report, *, only: str | None = None,
                skip: bool = False, jobs: int = 1, min_vectors: int = 0) -> list[VectorFile]:
    """Step 2.  ``names``: the functions of the library (for the coverage report).
    Returns the loaded vector files (needed again for the device self-test set)."""
    files = find_files(vector_paths, only)
    if not files:
        if skip or only is not None:
            report.warn("no vector files found in %s" % ", ".join(str(p) for p in vector_paths))
            return []
        raise BuildError("no vector files found in %s" % ", ".join(str(p) for p in vector_paths),
                         ["the library cannot be released untested; use --skip-vectors only for development"])
    vfiles = load_files(files)
    total = sum(len(v.vectors) for v in vfiles)
    if skip:
        report.warn("--skip-vectors: %d vector(s) in %d file(s) were validated but NOT run" % (total, len(vfiles)))
    else:
        run_dir = Path(src_dir)
        if only is not None and (run_dir / only).is_dir():
            run_dir = run_dir / only
        execute(run_dir, vfiles, jobs)
    failures = summarise(vfiles, report, ran=not skip)
    counts = coverage(vfiles, names)
    without = sorted(n for n, c in counts.items() if c == 0)
    report.put("functions_without_vectors", without)
    if without:
        report.warn("%d function(s) have no vector at all: %s" % (len(without), ", ".join(without)))
    few = sorted("%s (%d)" % (n, c) for n, c in counts.items() if c < min_vectors)
    if few:
        raise BuildError("%d function(s) have fewer than %d vectors (--min-vectors)" % (len(few), min_vectors), few)
    thin = sorted("%s (%d)" % (n, c) for n, c in counts.items() if 0 < c < CONVENTIONS_VECTORS)
    report.put("functions_with_few_vectors", thin)
    if thin:
        report.warn("%d function(s) have fewer than the %d vectors CONVENTIONS.md asks for: %s" % (
            len(thin), CONVENTIONS_VECTORS, ", ".join(thin)))
    if failures:
        failed = sum(len(v.failed) for v in vfiles)
        raise BuildError("%d of %d vectors FAILED" % (failed, total), failures)
    if not skip:
        report.info("all %d vectors passed in all %d runs" % (total, sum(r.runs for v in vfiles for r in v.results)))
    return vfiles
