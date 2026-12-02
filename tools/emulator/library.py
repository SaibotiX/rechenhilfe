"""Loading ``.bas`` library sources and producing their installation text forms.

A ``.bas`` file (CONVENTIONS.md §1) consists of ``## key: value`` metadata
lines followed by the Basic text of exactly one function.  Two text forms
are derived from it:

* newline form: the code lines joined by line breaks, including the ``©``
  Catalog-help line;
* colon form: all statements joined by ``:`` on one line, without the comment
  line (a ``©`` comment would swallow the rest of a one-line text, RG p.236).

Both forms must define the same function; the vector runner executes both.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
COMMENT = "©"
REQUIRED_KEYS = ("name", "gruppe", "syntax", "kurz", "beispiel")


class LibraryError(ValueError):
    """A source file is not fit for loading (lint errors, unreadable, ...)."""


@dataclass
class Source:
    """One parsed ``.bas`` file."""

    path: Path
    meta_lines: list[tuple[int, str, str]] = field(default_factory=list)   # (line no, key, value)
    code_lines: list[tuple[int, str]] = field(default_factory=list)        # (line no, text)
    raw: str = ""

    @property
    def meta(self) -> dict:
        """Metadata as a dict; ``params`` is a list of {display, text, example}."""
        out: dict = {"params": []}
        for _, key, value in self.meta_lines:
            if key == "param":
                parts = [p.strip() for p in value.split("|")]
                parts += [""] * (3 - len(parts))
                out["params"].append({"display": parts[0], "text": parts[1], "example": "|".join(parts[2:])})
            else:
                out[key] = value
        return out

    @property
    def name(self) -> str:
        for _, key, value in self.meta_lines:
            if key == "name":
                return value
        m = re.match(r"\s*Define\s+(?:Lib(?:Pub|Priv)\s+)?([^\s(=]+)", self.code_lines[0][1], re.I) if self.code_lines else None
        return m.group(1).lower() if m else self.path.stem

    def newline_form(self) -> str:
        return "\n".join(text for _, text in self.code_lines)

    def colon_form(self) -> str:
        parts = []
        for _, text in self.code_lines:
            cut = _strip_comment(text).strip()
            if cut:
                parts.append(cut)
        return ":".join(parts)

    def text(self, form: str = "newline") -> str:
        if form == "newline":
            return self.newline_form()
        if form == "colon":
            return self.colon_form()
        raise ValueError(f"unknown text form {form!r} (use 'newline' or 'colon')")


def _strip_comment(line: str) -> str:
    """Remove a ``©`` comment (outside string literals) from one line."""
    in_string = False
    for i, c in enumerate(line):
        if c == '"':
            in_string = not in_string
        elif c == COMMENT and not in_string:
            return line[:i]
    return line


def read_source(path: str | Path) -> Source:
    """Read one ``.bas`` file (UTF-8) into metadata and code lines."""
    path = Path(path)
    try:
        raw = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LibraryError(f"{path}: not valid UTF-8 ({exc})") from None
    src = Source(path, raw=raw)
    for no, line in enumerate(raw.split("\n"), 1):
        if no == len(raw.split("\n")) and line == "":
            break                                  # final line break
        if line.startswith("##"):
            key, sep, value = line[2:].partition(":")
            src.meta_lines.append((no, key.strip().lower() if sep else "", value.strip() if sep else line[2:].strip()))
        else:
            src.code_lines.append((no, line))
    return src


def source_files(path: str | Path) -> list[Path]:
    """The ``.bas`` files of a file or folder argument (folders recursively, sorted)."""
    p = Path(path)
    if p.is_dir():
        return sorted(p.rglob("*.bas"))
    if not p.exists():
        raise LibraryError(f"{p}: no such file or folder")
    return [p]


def load_sources(path: str | Path, lint: bool = True) -> list[Source]:
    """Read all sources below ``path``; with ``lint`` every file must pass the linter."""
    sources = [read_source(f) for f in source_files(path)]
    if lint:
        from .linter import lint_source
        problems = [str(msg) for src in sources for msg in lint_source(src)]
        if problems:
            raise LibraryError("lint errors:\n" + "\n".join(problems))
    return sources


def to_newline_form(path: str | Path) -> str:
    """Multi-line installation text of a ``.bas`` file (with the © help line)."""
    return read_source(path).newline_form()


def to_colon_form(path: str | Path) -> str:
    """One-line installation text: statements joined by ':' and the comment line dropped."""
    return read_source(path).colon_form()


def _name_file(filename: str) -> set[str]:
    f = PACKAGE_DIR / filename
    if not f.exists():
        return set()
    return {ln.strip().lower() for ln in f.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")}


@lru_cache(maxsize=1)
def calc_builtin_names() -> frozenset[str]:
    """Names of all built-in commands/functions of the device (``builtin_names.txt``, taken from the guides)."""
    return frozenset(_name_file("builtin_names.txt"))


@lru_cache(maxsize=1)
def catalog_names() -> frozenset[str]:
    """Function names fixed in CATALOG.md (``catalog_names.txt``)."""
    return frozenset(_name_file("catalog_names.txt"))


def parse_catalog(text: str) -> list[str]:
    """Extract the function names from the tables of a CATALOG.md."""
    names = re.findall(r"^\|\s*([a-z][a-z0-9]*)\([^)|]*\)\s*\|", text, re.M)
    generated = re.search(r"^## Generated[^\n]*:(.*)$", text, re.M)
    if generated:
        names += re.findall(r"([a-z][a-z0-9]*)\(", generated.group(1))
    return [n for n in dict.fromkeys(names) if n != "name"]        # "name(params)" is the table header
