"""Step 4 of the build: ``build/catalog.json`` - all metadata of every function plus the
example call with its emulator result as plain text.

The result is shown the way the app shows it: the value of ``beispiel`` with the document
settings (exact where the calculator is exact), and next to it the decimal value of
``approx(beispiel)`` where that says more than the exact text.  Decimals are printed with
10 significant digits (the app's SIG_DIGITS); the Calculator page of a new document shows 6.

These texts come from the PC emulator, not from a calculator: equivalent results can be
printed differently by the real device (order of terms, automatic simplification).
"""
from __future__ import annotations

import json
import re
from typing import Any

from .common import BuildError, Report, write_text
from .helpgen import LIST_TABLE_FUNCTIONS
from .sources import Func, Library, func_entry as data_entry

import appdata                                                        # noqa: E402
from emulator import CalcError, CalcList, CalcMatrix                      # noqa: E402
from emulator.format import calc_string                               # noqa: E402
from emulator.lexer import EULER_SIGN, EXP_SIGN, IMAG_SIGN, NEG_SIGN  # noqa: E402
from emulator.modes import DISPLAY                                  # noqa: E402

FLOAT_10 = 11                               # display-digits setting "Float 10"
_NUMBER = re.compile(r"^[%s-]?(\d+\.?\d*|\.\d+)(E[%s-]?\d+)?$" % (NEG_SIGN, NEG_SIGN))
_NUMERIC = re.compile(r"^[\d.E+\-*%s i()]+$" % NEG_SIGN)


def plain(text: str) -> str:
    """Result text with the calculator's private-use glyphs replaced by ordinary letters."""
    return text.replace(EXP_SIGN, "E").replace(IMAG_SIGN, "i").replace(EULER_SIGN, "e")


def no_trailing_point(text: str) -> str:
    """``2000.`` -> ``2000`` (the calculator marks whole decimals with a point; the app drops it too),
    and ``1.*i`` -> ``i``: ``1.732050808+1.*i`` -> ``1.732050808+i`` (as the exact text is printed)."""
    text = re.sub(r"(\d)\.(?=\D|$)", r"\1", text)
    return _ONE_I.sub("", text)


# a factor 1 in front of the imaginary unit, at the start of a term (not after ^, /, *, a digit or a name)
_ONE_I = re.compile(r"(?:^|(?<=[-+%s(,{\[; =]))1\*(?=i(?!\w))" % NEG_SIGN)


def is_number(text: str) -> bool:
    """A single decimal or whole number such as 2837.04, −5, 1.2E−5."""
    return bool(_NUMBER.match(text))


def is_numeric(text: str) -> bool:
    """A decimal real or complex number such as 0.5+0.866*i."""
    return bool(re.search(r"\d", text)) and bool(_NUMERIC.match(text))


def approx_for(exact: str, approx: str | None) -> str | None:
    """The decimal text worth showing next to ``exact`` (same rule as the app), or None."""
    if not approx or approx == exact or not is_numeric(approx) or is_number(exact):
        return None
    return approx


class Renderer:
    """Turns emulator values into the plain texts of the reference."""

    def __init__(self, calc: Any):
        self.calc = calc
        self.modes = dict(calc.modes)
        self.modes[DISPLAY] = FLOAT_10

    def text(self, value: Any) -> str:
        return no_trailing_point(plain(calc_string(value, self.modes, quote=False)))

    def cell(self, exact: Any, approx: Any = None) -> dict:
        if isinstance(exact, str):
            return {"exact": exact, "approx": None, "string": True}
        e = self.text(exact)
        a = None
        if approx is not None and not isinstance(approx, str):
            a = approx_for(e, self.text(approx))
        return {"exact": e, "approx": a}

    def result(self, func: Func, exact: Any, approx: Any) -> dict:
        """Structured + plain-text description of an example result."""
        k = table_columns(func, exact)
        if isinstance(exact, str):
            out: dict = {"kind": "text", "exact": exact, "approx": None}
        elif k:
            rows_e = table_rows(exact, k)
            rows_a = table_rows(approx, k) if same_shape(exact, approx) else None
            rows = []
            for i, row in enumerate(rows_e):
                values = [self.cell(v, rows_a[i][j + 1] if rows_a else None) for j, v in enumerate(row[1:])]
                rows.append({"label": row[0], "values": values})
            out = {"kind": "table", "rows": rows}
        elif isinstance(exact, CalcList):
            ap = approx.items if same_shape(exact, approx) else [None] * len(exact.items)
            out = {"kind": "list", "items": [self.cell(v, a) for v, a in zip(exact.items, ap)]}
        elif isinstance(exact, CalcMatrix):
            ap = approx.rows if same_shape(exact, approx) else [[None] * len(r) for r in exact.rows]
            out = {"kind": "matrix", "spalten": func.app.spalten,
                   "cells": [[self.cell(v, a) for v, a in zip(r, ra)] for r, ra in zip(exact.rows, ap)]}
        else:
            cell = self.cell(exact, approx)
            out = {"kind": "value", "exact": cell["exact"], "approx": cell["approx"]}
        out["text"] = result_text(out)
        return out


def table_columns(func: Func, value: Any) -> int:
    """Number of columns if ``value`` is a label table (matrix with a string column, or - for the
    functions that return the list form on every device - a flat list), else 0."""
    if isinstance(value, CalcMatrix) and value.ncols >= 2 and all(isinstance(r[0], str) for r in value.rows):
        return value.ncols
    if isinstance(value, CalcList) and func.name in LIST_TABLE_FUNCTIONS and func.generated and len(value.items) % 2 == 0:
        return 2
    return 0


def table_rows(value: Any, k: int) -> list[list]:
    if isinstance(value, CalcMatrix):
        return [list(r) for r in value.rows]
    items = list(value.items)
    return [items[i:i + k] for i in range(0, len(items), k)]


def same_shape(a: Any, b: Any) -> bool:
    if isinstance(a, CalcMatrix) and isinstance(b, CalcMatrix):
        return a.nrows == b.nrows and a.ncols == b.ncols
    if isinstance(a, CalcList) and isinstance(b, CalcList):
        return len(a.items) == len(b.items)
    return False


def cell_text(cell: dict) -> str:
    return cell["exact"] + (" ≈ " + cell["approx"] if cell.get("approx") else "")


def result_text(result: dict) -> str:
    """Plain text of a structured result (one line per table row / matrix row)."""
    kind = result["kind"]
    if kind == "text":
        return result["exact"]
    if kind == "value":
        return cell_text(result)
    if kind == "table":
        return "\n".join("%s: %s" % (r["label"], " | ".join(cell_text(c) for c in r["values"])) for r in result["rows"])
    if kind == "list":
        return "{" + ", ".join(cell_text(c) for c in result["items"]) + "}"
    lines = []
    if result.get("spalten"):
        lines.append(" | ".join(result["spalten"]))
    lines += [" | ".join(cell_text(c) for c in row) for row in result["cells"]]
    return "\n".join(lines)


# -------------------------------------------------------------------------- step
def function_entry(func: Func, renderer: Renderer) -> dict:
    meta = func.meta
    call = func.beispiel
    try:
        approx = renderer.calc.eval("approx(%s)" % call)
    except CalcError:
        approx = None
    result = renderer.result(func, func.example_value, approx)
    entry = data_entry(func.app)
    return {
        "name": func.name,
        "group": func.group,
        "package": func.package,
        "generated": func.generated,
        "syntax": meta["syntax"],
        "kurz": meta["kurz"],
        "params": [{"name": p["display"], "text": p["text"], "example": p["example"]} for p in meta["params"]],
        "hinweis": meta.get("hinweis") or None,
        "spalten": func.app.spalten,
        "help": func.app.cmt[1:].strip(),
        "returns": "table" if (entry["ret"] or func.name in LIST_TABLE_FUNCTIONS and func.generated) else result["kind"],
        "example": {"call": call, "result": result},
    }


def build_catalog(lib: Library, version: str, report: Report) -> dict:
    """The catalog as Python data (``lib`` must already contain the generated functions)."""
    calc = lib.calculator()
    renderer = Renderer(calc)
    snapshot = dict(calc.interp.globals)
    functions, problems = [], []
    for func in lib.funcs:
        calc.interp.globals.clear()
        calc.interp.globals.update(snapshot)
        try:
            functions.append(function_entry(func, renderer))
        except CalcError as e:
            problems.append("%s: the result of %s cannot be printed: %s" % (func.path, func.beispiel, e))
        except appdata.BasError as e:
            problems.append("%s: %s" % (func.path, e))
    if problems:
        raise BuildError("catalog: %d example result(s) cannot be rendered" % len(problems), problems)
    counts: dict[int, int] = {}
    for f in lib.funcs:
        counts[f.group] = counts.get(f.group, 0) + 1
    kinds: dict[str, int] = {}
    for f in functions:
        kinds[f["example"]["result"]["kind"]] = kinds.get(f["example"]["result"]["kind"], 0) + 1
    report.info("%d functions in %d groups; example results: %s" % (
        len(functions), len(counts), ", ".join("%d %s" % (n, k) for k, n in sorted(kinds.items()))))
    return {
        "version": version,
        "note": "Example results come from the PC emulator tools/emulator, not from a calculator.",
        "groups": [{"id": g["id"], "title": g["title"], "count": counts.get(g["id"], 0)} for g in lib.groups],
        "functions": functions,
    }


def write_catalog(catalog: dict, path) -> None:
    write_text(path, json.dumps(catalog, ensure_ascii=False, indent=1) + "\n")
