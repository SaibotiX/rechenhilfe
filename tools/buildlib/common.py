"""Shared pieces of the build pipeline: paths, errors, console report, tool lookup."""
from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:                 # appdata, emulator, lua_harness
    sys.path.insert(0, str(TOOLS))

DEFAULT_SRC = ROOT / "src" / "basic"
DEFAULT_VECTORS = ROOT / "tests" / "vectors"
DEFAULT_GROUPS = ROOT / "src" / "meta" / "groups.json"
DEFAULT_APP = ROOT / "src" / "lua" / "app.lua"
DEFAULT_VERSION = "1.0.0"
BIN_DIR = TOOLS / "bin"


class BuildError(Exception):
    """The build cannot continue.  ``details`` are printed line by line under the message."""

    def __init__(self, message: str, details: list[str] | None = None):
        super().__init__(message)
        self.message = message
        self.details = list(details or [])


# ------------------------------------------------------------------------ report
class Report:
    """Console report (English) of the build; also collects a machine-readable summary."""

    def __init__(self, stream=None, quiet: bool = False):
        self.stream = stream if stream is not None else sys.stdout
        self.quiet = quiet
        self.summary: dict = {"steps": []}
        self.warnings: list[str] = []
        self._t0 = time.monotonic()
        self._step_t0 = self._t0
        self._step: dict | None = None

    def _write(self, text: str) -> None:
        if not self.quiet:
            print(text, file=self.stream, flush=True)

    def step(self, number: str, title: str) -> None:
        self._close_step()
        self._step = {"step": number, "title": title, "lines": []}
        self._step_t0 = time.monotonic()
        self._write("")
        self._write("== Step %s: %s" % (number, title))

    def info(self, text: str) -> None:
        if self._step is not None:
            self._step["lines"].append(text)
        self._write("   " + text)

    def detail(self, text: str) -> None:
        """A line that is printed but not kept in the summary (long lists)."""
        self._write("     " + text)

    def warn(self, text: str) -> None:
        self.warnings.append(text)
        if self._step is not None:
            self._step["lines"].append("WARNING: " + text)
        self._write("   WARNING: " + text)

    def put(self, key: str, value) -> None:
        """Store a value in the machine-readable summary."""
        self.summary[key] = value

    def _close_step(self) -> None:
        if self._step is not None:
            self._step["seconds"] = round(time.monotonic() - self._step_t0, 1)
            self.summary["steps"].append(self._step)
            self._write("   (%.1f s)" % self._step["seconds"])
            self._step = None

    def finish(self) -> float:
        self._close_step()
        return time.monotonic() - self._t0


# ------------------------------------------------------------------------- tools
def find_tool(name: str, env: str) -> str | None:
    """Locate ``luna`` / ``luac``: ``tools/bin/<name>`` first, then the environment variable
    ``env`` (LUNA / LUAC).  PATH is deliberately not searched: a ``luac`` found there is
    usually not Lua 5.1."""
    for cand in (str(BIN_DIR / name), os.environ.get(env)):
        if cand and Path(cand).is_file() and os.access(cand, os.X_OK):
            return cand
    return None


def need_tool(name: str, env: str) -> str:
    tool = find_tool(name, env)
    if tool is None:
        raise BuildError("%s not found" % name, [
            "looked for %s and the environment variable %s" % (BIN_DIR / name, env),
            "run tools/get_tools.sh once (builds zlib, Luna and Lua 5.1 into tools/bin/, no sudo needed)",
        ])
    return tool


def find_chrome() -> str | None:
    """Google Chrome / Chromium for the PDF step ($CHROME, then the usual names)."""
    import shutil
    cands = [os.environ.get("CHROME"), "/usr/bin/google-chrome", "google-chrome", "google-chrome-stable",
             "chromium", "chromium-browser"]
    for cand in cands:
        if not cand:
            continue
        path = cand if os.path.isabs(cand) else shutil.which(cand)
        if path and Path(path).is_file() and os.access(path, os.X_OK):
            return path
    return None


# ------------------------------------------------------------------------- paths
@dataclass
class Outputs:
    """Where a build writes.  A full build stages everything below ``build/stage`` and
    publishes the deliverables at the very end; a development build (``--only``,
    ``--skip-vectors``, ``--skip-e2e``, ``--no-pdf``) writes below ``build/dev`` only and
    never touches the deliverables."""

    out: Path                       # project folder (or a scratch folder in tests)
    dev: bool = False
    build: Path = field(init=False)
    stage: Path = field(init=False)

    def __post_init__(self) -> None:
        self.out = Path(self.out)
        self.build = self.out / "build" / "dev" if self.dev else self.out / "build"
        self.stage = self.build if self.dev else self.build / "stage"

    # intermediate files -------------------------------------------------------
    @property
    def generated(self) -> Path:
        return self.build / "generated"

    @property
    def catalog(self) -> Path:
        return self.build / "catalog.json"

    @property
    def selftest(self) -> Path:
        return self.build / "selftest.json"

    @property
    def lua(self) -> Path:
        return self.build / "mathe.lua"

    @property
    def report(self) -> Path:
        return self.build / "build_report.json"

    # staged deliverables ------------------------------------------------------
    @property
    def stage_tns(self) -> Path:
        return self.stage / "dist" / "mathe.tns"

    @property
    def stage_dist(self) -> Path:
        return self.stage / "dist"

    @property
    def stage_docs(self) -> Path:
        return self.stage / "docs"

    @property
    def stage_pdf(self) -> Path:
        return self.stage / "FUNKTIONEN.pdf"

    # final deliverables (full build only) -------------------------------------
    @property
    def dist(self) -> Path:
        return self.out / "dist"

    @property
    def docs(self) -> Path:
        return self.out / "docs"

    def deliverables(self) -> list[Path]:
        """Every file / folder that a successful full build (re)creates outside ``build/``."""
        return [
            self.dist / "mathe.tns", self.dist / "mathe_definitionen.txt", self.dist / "einzeln",
            self.docs / "FUNKTIONEN.md", self.docs / "funktionen.html",
            self.out / "mathe.tns", self.out / "FUNKTIONEN.pdf",
        ]


def write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding, newline="\n")


def remove(path: Path) -> None:
    import shutil
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


# ------------------------------------------------------------------------ memory
def build_memory_limit() -> int | None:
    """Soft address-space limit of the build process: half of the RAM, at least 3.5 GB.  The
    emulator's CAS can run away on a single vector (seen: several GB for one nullstellen() call);
    with the limit that call fails with a MemoryError inside the emulator - reported as an
    error of that vector - instead of the kernel killing the build or another program."""
    try:
        total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        return None
    return max(int(total * 0.5), int(3.5 * 2 ** 30))


def limit_memory(limit: int | None) -> None:
    """Lower the SOFT address-space limit of this process (and of the worker processes it forks)
    to ``limit`` bytes; external programs get the hard limit back (``unlimited_child``)."""
    if not limit or os.environ.get("MATHE_NO_MEMORY_LIMIT"):
        return
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        if hard != resource.RLIM_INFINITY:
            limit = min(limit, hard)
        if soft == resource.RLIM_INFINITY or soft > limit:
            resource.setrlimit(resource.RLIMIT_AS, (limit, hard))
    except (ImportError, ValueError, OSError):
        pass


def unlimited_child() -> None:
    """``preexec_fn`` for external programs (Chrome reserves far more address space than it uses)."""
    try:
        import resource
        _soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        resource.setrlimit(resource.RLIMIT_AS, (hard, hard))
    except (ImportError, ValueError, OSError):
        pass
