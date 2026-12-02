"""Step 1 of the build: load and lint the ``.bas`` library and check its consistency.

Checked here (each problem is one line ``file: text``; any problem fails the build):

* every file passes ``emulator.linter`` (CONVENTIONS.md), which includes: file name =
  function name, name listed in ``catalog_names.txt``, ``beispiel`` runs in the emulator
  with only this one function defined (self-contained);
* function names are unique in the whole tree;
* the group id exists in ``groups.json``;
* ``beispiel`` is exactly ``name(example values of the param lines)`` - the app pre-fills its
  input form with the example values and composes the call from them;
* an example value can be typed into one form field of the app (no top-level comma);
* ``gruppe`` is written with the ASCII digits 0-9 (``²`` or ``６`` are refused);
* every ``Return`` of a label table is written exactly as ``Return ["label",value;...]``, so
  that the list-form rewrite (``appdata.label_table``) recognises it, and the DATA entries of
  the app can be built (``appdata.func_entry`` / ``def_entry``);
* a function may return label tables of different widths (2 and 3 columns, CONVENTIONS.md
  allows both): DATA.funcs then carries the larger width as ``K``, and the app, which reads a
  list-form result with ``K`` columns and falls back to 2 columns, must never misread one of
  the narrower tables (checked here for the literals and for every computed result in step 1
  and step 5);
* the parameter checks are skipped for a function whose ``param`` lines do not split into
  exactly three fields (the linter reports the line; follow-up errors would only confuse);
* ``beispiel`` evaluates in an emulator document that holds the COMPLETE library, and the
  result is a value (not an error message).  The value is kept for catalog.json.

Characters of the metadata texts and table labels outside the character set of CONVENTIONS.md
are reported as a warning (whether the handheld's font has them is unknown); control,
invisible and private-use characters are a problem.
"""
from __future__ import annotations

import dataclasses
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .common import BuildError, Report

import appdata                                            # noqa: E402  (tools/ is on sys.path via common)
from emulator import Calculator, CalcError, CalcMatrix      # noqa: E402
from emulator import library as emu_library             # noqa: E402
from emulator import parser as P                        # noqa: E402
from emulator.linter import lint_source                 # noqa: E402

GENERATED_PACKAGE = "generated"
HELP_NAMES = frozenset({"ueber", "hilfe", "kapitel", "suche"})     # written by helpgen (step 3)
# CATALOG.md also lists selbsttest() as "generated"; the self-test is part of the Lua app
# (DATA.tests, step 5), there is no Basic function of that name.
NOT_BASIC = frozenset({"selbsttest"})

_GRUPPE = re.compile(r"[0-9]{1,2}")
# CONVENTIONS.md "Label style": German letters, these Greek letters and these symbols; the dashes,
# the ellipsis and the approximately-equal sign are replaced by ASCII in the app (dsp()).
ALLOWED_CHARACTERS = frozenset("äöüÄÖÜß" "αβγδλμσφωπρΔΣ" "²³·°" "–—…≈")


def gruppe_number(value: str | None) -> int | None:
    """The group number of a ``gruppe`` value written with ASCII digits, else None."""
    value = (value or "").strip()
    return int(value) if _GRUPPE.fullmatch(value) else None


@dataclass
class Func:
    """One library function: both parsed views of its ``.bas`` file."""

    name: str
    package: str
    path: Path
    emu: Any                           # emulator.library.Source
    app: Any = None                    # appdata.Source (None if the file could not be parsed)
    generated: bool = False
    example_value: Any = None          # emulator result of the beispiel call
    example_ok: bool = False

    @property
    def meta(self) -> dict:
        return self.emu.meta

    @property
    def group(self) -> int:
        return gruppe_number(self.meta.get("gruppe")) or 0

    @property
    def beispiel(self) -> str:
        return self.meta.get("beispiel", "")

    def newline_form(self) -> str:
        return self.emu.newline_form()


@dataclass
class Library:
    funcs: list[Func]
    groups: list[dict]
    src_dir: Path
    catalog: list[str]

    def by_name(self) -> dict[str, Func]:
        return {f.name: f for f in self.funcs}

    def in_group(self, gid: int) -> list[Func]:
        return [f for f in self.funcs if f.group == gid]

    def used_groups(self) -> list[dict]:
        used = {f.group for f in self.funcs}
        return [g for g in self.groups if g["id"] in used]

    def calculator(self, **modes: Any) -> Calculator:
        """A fresh emulator document with every function of the library defined."""
        return calculator_for(self.funcs, **modes)


# ------------------------------------------------------------------------ inputs
def load_groups(path: Path) -> list[dict]:
    try:
        groups = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise BuildError("cannot read the group list %s" % path, [str(e)]) from None
    problems = []
    if not isinstance(groups, list) or not groups:
        raise BuildError("%s must contain a non-empty JSON array of {id, title}" % path)
    seen = set()
    for g in groups:
        if not (isinstance(g, dict) and isinstance(g.get("id"), int) and not isinstance(g.get("id"), bool)
                and isinstance(g.get("title"), str) and g["title"].strip()):
            problems.append("bad group entry %r (needs an integer id and a title)" % (g,))
            continue
        if g["id"] in seen:
            problems.append("group id %d appears twice" % g["id"])
        seen.add(g["id"])
    if problems:
        raise BuildError("%s is not a valid group list" % path, problems)
    return [{"id": g["id"], "title": g["title"].strip()} for g in groups]


def catalog_order() -> list[str]:
    """Function names fixed in CATALOG.md, in catalog order (``catalog_names.txt``)."""
    f = emu_library.PACKAGE_DIR / "catalog_names.txt"
    if not f.exists():
        return []
    return [ln.strip().lower() for ln in f.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]


def package_of(path: Path, src_dir: Path) -> str:
    """Package = first folder below ``src_dir``; files directly in ``src_dir`` belong to the
    package named like that folder (``tests/samples`` -> ``samples``)."""
    rel = path.resolve().relative_to(src_dir.resolve())
    return rel.parts[0] if len(rel.parts) > 1 else src_dir.resolve().name


def read_funcs(src_dir: Path, only: str | None = None, generated: bool = False) -> tuple[list[Func], list[str]]:
    """Read every ``.bas`` below ``src_dir``.  Returns (functions, problems)."""
    src_dir = Path(src_dir)
    if not src_dir.is_dir():
        raise BuildError("source folder %s does not exist" % src_dir)
    funcs: list[Func] = []
    problems: list[str] = []
    files = emu_library.source_files(src_dir)
    packages = sorted({package_of(f, src_dir) for f in files})
    for path in files:
        package = GENERATED_PACKAGE if generated else package_of(path, src_dir)
        if only is not None and package != only:
            continue
        try:
            emu = emu_library.read_source(path)
        except emu_library.LibraryError as e:
            problems.append(str(e))
            continue
        func = Func(name=emu.name, package=package, path=path, emu=emu, generated=generated)
        try:
            func.app = appdata.parse_bas(emu.raw, str(path))
        except appdata.BasError as e:
            msg = str(e)
            problems.append(msg if msg.startswith(str(path)) else "%s: %s" % (path, msg))
        funcs.append(func)
    if only is not None and not funcs:
        raise BuildError("--only %s: no such package in %s" % (only, src_dir),
                         ["packages: " + (", ".join(packages) or "(none)")])
    return funcs, problems


# ------------------------------------------------------------------------ checks
def strip_spaces(text: str) -> str:
    """``text`` without the blanks outside string literals (blanks do not matter to Basic)."""
    out, in_string = [], False
    for c in text:
        if c == '"':
            in_string = not in_string
        if in_string or c not in " \t":
            out.append(c)
    return "".join(out)


def composed_call(func: Func) -> str:
    """The call the app composes from the pre-filled form: ``name(example 1,example 2,...)``."""
    return "%s(%s)" % (func.name, ",".join(p["example"].strip() for p in func.meta["params"]))


def lint_funcs(funcs: list[Func], catalog: list[str] | None) -> list[str]:
    problems = []
    for f in funcs:
        gruppe = f.meta.get("gruppe", "")
        if gruppe and gruppe_number(gruppe) is None:
            # the linter's own test (str.isdigit + int) stops on "²" with a ValueError
            problems.append("%s: gruppe '%s' must be a group number written with the digits 0-9 "
                            "(the linter was not run on this file)" % (f.path, gruppe))
            continue
        try:
            problems += [str(m) for m in lint_source(f.emu, catalog=catalog)]
        except Exception as e:                                # noqa: BLE001 - one file, one message
            problems.append("%s: the linter stopped with %s: %s (a bug of tools/emulator/linter.py; "
                            "the file was not checked)" % (f.path, type(e).__name__, e))
    return problems


# ------------------------------------------------------------------ label tables
def table_widths(src: Any) -> list[int]:
    """Column counts of the label-table Return lines of an ``appdata.Source``, in code order."""
    widths = []
    for line in src.lines:
        alt = appdata.label_table(line)
        if alt:
            widths.append(alt[1])
    return widths


def func_entry(src: Any) -> dict:
    """``appdata.func_entry`` - also for a function whose label tables have different widths:
    DATA.funcs keeps one ``K`` per function, the larger width.  The app reshapes a list-form
    result with ``K`` columns and falls back to 2 columns (``P.asTable``); ``list_form_misread``
    makes sure that the narrower tables are never taken for wider ones."""
    widths = set(table_widths(src))
    if len(widths) <= 1:
        return appdata.func_entry(src)
    entry = appdata.func_entry(dataclasses.replace(src, lines=[]))
    entry.update(ret="table", K=max(widths))
    return entry


def list_form_misread(cells: list, k: int, is_text: Any = None) -> bool:
    """True if the app would read the flat list ``cells`` (list form of a label table with
    fewer than ``k`` columns) as a table with ``k`` columns: its rule is "``k`` columns if the
    length is a multiple of ``k`` and every ``k``-th element is a text, else 2 columns"."""
    is_text = is_text or (lambda c: isinstance(c, str))
    return bool(cells) and len(cells) % k == 0 and all(is_text(cells[i]) for i in range(0, len(cells), k))


def table_value_misread(func: Func, value: Any) -> bool:
    """True if ``value`` (a result of ``func`` in the matrix form) is a label table that the app
    would show with the wrong number of columns on a list-form device."""
    k = func_entry(func.app)["K"] if func.app is not None else None
    if not k or not isinstance(value, CalcMatrix) or value.ncols >= k:
        return False
    if not all(isinstance(r[0], str) for r in value.rows):
        return False
    return list_form_misread([c for r in value.rows for c in r], k)


def label_table_returns(f: Func) -> list[tuple[int, str, Any]]:
    """(file line, code text, MatLit) of every ``Return`` of a label-table literal (by the AST)."""
    try:
        tree = P.parse_program(f.newline_form())
    except CalcError:
        return []                                  # the linter reports the syntax error
    out = []
    for node in P.walk(tree):
        if isinstance(node, P.Return) and isinstance(node.expr, P.MatLit) and any(
                row and isinstance(row[0], P.Str) for row in node.expr.rows):
            idx = min(max(node.line, 1), len(f.emu.code_lines)) - 1
            no, text = f.emu.code_lines[idx]
            out.append((no, text, node.expr))
    return out


def check_tables(f: Func) -> list[str]:
    """Label tables: written so that the list-form rewrite finds them; DATA entries buildable;
    tables of different widths that the app cannot tell apart in the list form."""
    problems = []
    found = []
    for no, text, mat in label_table_returns(f):
        try:
            alt = appdata.label_table(text)
        except appdata.BasError as e:
            problems.append("%s:%d: %s" % (f.path, no, e))
            continue
        if alt is None:
            problems.append('%s:%d: write the label table exactly as Return ["label",value;...] (the word Return, '
                            "one blank, the matrix literal and nothing after it): the build rewrites only this "
                            "form for handhelds without strings in matrices" % (f.path, no))
            continue
        found.append((no, alt[1], mat))
    if f.app is None:
        return problems
    try:
        appdata.def_entry(f.app)
        entry = func_entry(f.app)
    except appdata.BasError as e:
        return problems + ["%s: %s" % (f.path, e)]
    k = entry["K"]
    for no, width, mat in found:
        if k and width < k:
            cells = [c for row in mat.rows for c in row]
            if list_form_misread(cells, k, lambda c: isinstance(c, P.Str)):
                problems.append("%s:%d: this %d-column label table would be shown as a %d-column table on a "
                                "handheld that returns label tables as lists (the function also returns %d-column "
                                "tables); add or remove a row, or give every table of the function the same width"
                                % (f.path, no, width, k, k))
    return problems


# ------------------------------------------------------------------- characters
def bad_character(c: str) -> bool:
    """Control, invisible, private-use or unassigned characters: never in a text of the library."""
    return unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs", "Cn") or c == "\ufffd"


def odd_character(c: str) -> bool:
    """Outside printable ASCII and the character set of CONVENTIONS.md."""
    return not (" " <= c <= "~") and c not in ALLOWED_CHARACTERS


def meta_texts(f: Func) -> list[tuple[str, str]]:
    """(field, text) of everything the app, the help functions and the reference show."""
    meta = f.meta
    out = [(key, meta.get(key) or "") for key in ("syntax", "kurz", "hinweis", "spalten")]
    for p in meta["params"]:
        out += [("param", p["display"]), ("param", p["text"])]
    for _no, _text, mat in label_table_returns(f):
        out += [("label", row[0].value) for row in mat.rows if row and isinstance(row[0], P.Str)]
    return out


def check_characters(funcs: list[Func]) -> tuple[list[str], dict[str, list[str]]]:
    """Returns (problems, {odd character: [function names]})."""
    problems: list[str] = []
    odd: dict[str, list[str]] = {}
    for f in funcs:
        for field_name, text in meta_texts(f):
            for c in sorted(set(text)):
                if bad_character(c):
                    problems.append("%s: %s contains the invisible or control character U+%04X (%s)" % (
                        f.path, field_name, ord(c), unicodedata.name(c, "unnamed")))
                elif odd_character(c):
                    names = odd.setdefault(c, [])
                    if f.name not in names:
                        names.append(f.name)
    return problems, odd


def character_warning(odd: dict[str, list[str]]) -> str:
    parts = ["%s (U+%04X: %s)" % (c, ord(c), ", ".join(names[:4]) + (" …" if len(names) > 4 else ""))
             for c, names in sorted(odd.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
    return ("%d character(s) in metadata texts or table labels are outside the character set of CONVENTIONS.md; "
            "whether the handheld's font shows them is unknown (the app passes them on unchanged): %s"
            % (len(odd), "; ".join(parts)))


def param_line_problems(f: Func) -> list[int]:
    """Line numbers of ``param`` lines that do not split into exactly three fields."""
    return [no for no, key, value in f.emu.meta_lines if key == "param" and len(value.split("|")) != 3]


def check_consistency(funcs: list[Func], groups: list[dict]) -> list[str]:
    """Checks across files (names, groups, example call).  Returns problem lines."""
    problems: list[str] = []
    ids = {g["id"] for g in groups}
    seen: dict[str, Path] = {}
    for f in funcs:
        if f.name in seen:
            problems.append("%s: function name '%s' is already defined in %s" % (f.path, f.name, seen[f.name]))
        else:
            seen[f.name] = f.path
        if f.path.stem != f.name:
            problems.append("%s: file name must be '%s.bas'" % (f.path, f.name))
        gruppe = f.meta.get("gruppe", "")
        if gruppe_number(gruppe) is not None and gruppe_number(gruppe) not in ids:
            # (a group not written with the digits 0-9 is reported by lint_funcs)
            problems.append("%s: gruppe '%s' is not a group id of groups.json" % (f.path, gruppe))
        problems += check_tables(f)
        if param_line_problems(f):
            continue                    # the linter names the param line; the checks below would only echo it
        beispiel = f.beispiel
        if beispiel:
            expected = composed_call(f)
            if strip_spaces(beispiel) != strip_spaces(expected):
                problems.append("%s: beispiel '%s' is not the call built from the example values of the "
                                "param lines: '%s'" % (f.path, beispiel, expected))
        for p in f.meta["params"]:
            value = p["example"].strip()
            try:
                parts = appdata.split_top(value, ",")
            except appdata.BasError:
                problems.append("%s: example value '%s' of parameter %s has unbalanced brackets or quotes"
                                % (f.path, value, p["display"]))
                continue
            if len(parts) > 1:
                problems.append("%s: example value '%s' of parameter %s contains a comma outside brackets "
                                "(the app's form refuses it)" % (f.path, value, p["display"]))
    return problems


def calculator_for(funcs: list[Func], form: str = "newline", **modes: Any) -> Calculator:
    """Emulator document with all ``funcs`` defined (errors propagate as CalcError)."""
    calc = Calculator(**modes)
    for f in funcs:
        calc.eval(f.emu.text(form))
        calc.interp.libraries.setdefault("mathe", set()).add(f.name)
    return calc


def evaluate_examples(funcs: list[Func]) -> list[str]:
    """Run every beispiel with the complete library loaded; store the values.  Returns problems."""
    problems: list[str] = []
    calc = Calculator()
    for f in funcs:
        try:
            calc.eval(f.emu.text("newline"))
            calc.interp.libraries.setdefault("mathe", set()).add(f.name)
        except CalcError as e:
            problems.append("%s: the definition is not accepted by the emulator: %s" % (f.path, e))
    snapshot = dict(calc.interp.globals)
    for f in funcs:
        f.example_ok = False
        if not f.beispiel:
            continue
        calc.interp.globals.clear()
        calc.interp.globals.update(snapshot)
        try:
            value = calc.eval(f.beispiel)
        except CalcError as e:
            problems.append("%s: beispiel %s fails in the emulator: %s" % (f.path, f.beispiel, e))
            continue
        if value is None or (isinstance(value, str) and value.startswith("Fehler")):
            problems.append("%s: beispiel %s does not produce a result: %r" % (f.path, f.beispiel, value))
            continue
        if table_value_misread(f, value):
            problems.append("%s: the result of beispiel %s is a label table that the app would show with the "
                            "wrong number of columns on a handheld that returns label tables as lists" % (f.path, f.beispiel))
            continue
        f.example_value = value
        f.example_ok = True
    return problems


def sort_funcs(funcs: list[Func], catalog: list[str]) -> list[Func]:
    """Final order: by group, inside a group in catalog order (names unknown to the catalog last)."""
    index = {name: i for i, name in enumerate(catalog)}
    return sorted(funcs, key=lambda f: (f.group, index.get(f.name, len(index)), f.name))


# -------------------------------------------------------------------------- step
def load_library(src_dir: Path, groups_file: Path, report: Report, only: str | None = None) -> Library:
    """Step 1: read, lint and check the hand-written library.  Raises BuildError on any problem."""
    groups = load_groups(groups_file)
    catalog = catalog_order()
    if not catalog:
        raise BuildError("tools/emulator/catalog_names.txt is missing or empty",
                         ["regenerate it: python -m emulator.cli catalog src/CATALOG.md --write"])
    funcs, problems = read_funcs(Path(src_dir), only)
    if not funcs:
        raise BuildError("no .bas files found in %s" % src_dir)
    report.info("%d function file(s) in %d package(s) below %s" % (
        len(funcs), len({f.package for f in funcs}), src_dir))
    lint = lint_funcs(funcs, catalog)
    report.info("lint: %s" % ("OK" if not lint else "%d problem(s)" % len(lint)))
    problems += lint
    cross = check_consistency(funcs, groups)
    report.info("names unique, groups known, label tables, beispiel = name(example values): %s" % (
        "OK" if not cross else "%d problem(s)" % len(cross)))
    problems += cross
    chars, odd = check_characters(funcs)
    problems += chars
    report.put("odd_characters", {c: names for c, names in sorted(odd.items())})
    if odd:
        report.warn(character_warning(odd))
    mixed = [f.name for f in funcs if f.app is not None and len(set(table_widths(f.app))) > 1]
    if mixed:
        report.info("label tables of 2 and 3 columns in one function (DATA K = 3, the app falls back to 2): %s"
                    % ", ".join(sorted(mixed)))
    if not problems:
        examples = evaluate_examples(funcs)
        report.info("beispiel calls with the complete library loaded: %s" % (
            "OK" if not examples else "%d problem(s)" % len(examples)))
        problems += examples
    if problems:
        raise BuildError("step 1 found %d problem(s) in the library sources" % len(problems), problems)
    funcs = sort_funcs(funcs, catalog)
    have = {f.name for f in funcs}
    wanted = [n for n in catalog if n not in HELP_NAMES and n not in NOT_BASIC]
    missing = [n for n in wanted if n not in have]
    report.put("catalog_missing", missing)
    if missing and only is None:
        report.warn("%d of %d catalog functions are not in the source tree (first: %s)" % (
            len(missing), len(wanted), ", ".join(missing[:8])))
    return Library(funcs=funcs, groups=groups, src_dir=Path(src_dir), catalog=catalog)

