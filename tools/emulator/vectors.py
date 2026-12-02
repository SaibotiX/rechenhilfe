"""Test-vector runner (CONVENTIONS.md §8).

Every vector is evaluated under all combinations of

* global modes: (Radian, Auto, Real), (Degree, Approximate, Real),
  (Degree, Auto, Rectangular) — a library function must set the modes it needs;
* order of zeros()/solve() solutions: ascending and descending — the
  calculator documents no order, so results must not depend on it;
* text form of the library: multi-line text and the one-line ':' form.

All twelve runs must satisfy every check of the vector.

Check objects: an optional selector (``"label": L`` = row of a result table,
optionally ``"col": n`` for tables with more than two columns; ``"cell":
[r,c]``) plus exactly one comparison: ``value`` (+``tol``), ``list``,
``matrix``, ``string``, ``startswith``, ``bool`` or ``equals`` (+``at``).
Numbers may be given as JSON numbers, as ``{"re": a, "im": b}`` or as a Basic
expression string such as ``"infinity"`` or ``"undef"``.

Validation (a vector that cannot fail proves nothing):

* ``call`` must be valid Basic and must call the function named in ``fn``
  (it may be wrapped: ``geomittel({...})-1``, ``x:=5:liste(x)``) - coverage is
  counted per ``fn``;
* a tolerance is a finite number >= 0; a relative tolerance above 1 % is
  accepted only in a check that says ``"loose": true``.
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import sympy as sp

from . import parser as P
from .errors import CalcError
from .evaluator import Calculator
from .format import ascii_form
from .library import load_sources
from .values import CalcList, CalcMatrix, is_expr, is_numeric, sym, to_float

MODE_COMBOS = (
    ("Radian,Auto,Real", {"angle": "rad", "calc": "auto", "cplx": "real"}),
    ("Degree,Approximate,Real", {"angle": "deg", "calc": "approx", "cplx": "real"}),
    ("Degree,Auto,Rectangular", {"angle": "deg", "calc": "auto", "cplx": "rect"}),
)
ORDERS = ("asc", "desc")
FORMS = ("newline", "colon")
_COMPARISONS = ("value", "list", "matrix", "string", "startswith", "bool", "equals")
_CHECK_KEYS = set(_COMPARISONS) | {"label", "col", "cell", "tol", "at", "loose"}
_VECTOR_KEYS = {"fn", "call", "source", "checks", "comment"}
DEFAULT_TOL = "rel 1e-9"
MAX_REL_TOL = 1e-2          # a larger relative tolerance needs "loose": true in the check


class VectorError(ValueError):
    """Malformed vector file."""


@dataclass
class VectorResult:
    file: str
    index: int
    fn: str
    call: str
    source: str
    failures: list[tuple[str, str]] = field(default_factory=list)    # (configuration, message)
    runs: int = 0

    @property
    def ok(self) -> bool:
        return not self.failures


def parse_tol(text: str) -> tuple[bool, float]:
    """``"rel 1e-9"`` / ``"abs 0.005"`` -> (relative?, tolerance)."""
    parts = str(text).split()
    if len(parts) != 2 or parts[0] not in ("rel", "abs"):
        raise VectorError(f"tolerance must be 'rel <number>' or 'abs <number>', got {text!r}")
    try:
        value = float(parts[1])
    except ValueError:
        raise VectorError(f"tolerance must be 'rel <number>' or 'abs <number>', got {text!r}") from None
    if not math.isfinite(value) or value < 0:
        raise VectorError(f"a tolerance must be a finite number >= 0, got {text!r}")
    return parts[0] == "rel", value


def calls_function(call: str, fn: str) -> bool:
    """True if the Basic text ``call`` calls the function ``fn`` somewhere (directly, wrapped in
    an expression or after other statements).  Raises CalcError if the text does not parse."""
    name = str(fn).lower()
    return any(isinstance(node, P.Call) and node.name.rpartition("\\")[2] == name
               for node in P.walk(P.parse_program(call)))


def _close(got: complex, exp: complex, tol: str) -> bool:
    relative, t = parse_tol(tol)
    if got == exp:
        return True
    return abs(got - exp) <= (t * abs(exp) if relative else t)


def validate(vectors: Any, file: str) -> None:
    """Structural validation of a vector file (unknown keys are errors, to catch typos)."""
    if not isinstance(vectors, list):
        raise VectorError(f"{file}: the file must contain a JSON array")
    for i, v in enumerate(vectors, 1):
        where = f"{file}: vector {i}"
        if not isinstance(v, dict) or not {"fn", "call", "checks"} <= set(v):
            raise VectorError(f"{where}: needs the keys fn, call, checks")
        if set(v) - _VECTOR_KEYS:
            raise VectorError(f"{where}: unknown key(s) {sorted(set(v) - _VECTOR_KEYS)}")
        if not isinstance(v["fn"], str) or not isinstance(v["call"], str):
            raise VectorError(f"{where}: fn and call must be strings")
        try:
            used = calls_function(v["call"], v["fn"])
        except CalcError as e:
            raise VectorError(f"{where}: the call {v['call']!r} is not valid Basic ({e})") from None
        if not used:
            raise VectorError(f"{where}: the call {v['call']!r} does not call the function '{v['fn']}' named "
                              "in fn (coverage is counted per fn)")
        if not isinstance(v["checks"], list) or not v["checks"]:
            raise VectorError(f"{where}: checks must be a non-empty list")
        for c in v["checks"]:
            if not isinstance(c, dict) or set(c) - _CHECK_KEYS:
                raise VectorError(f"{where}: unknown check key(s) in {c!r}")
            kinds = [k for k in _COMPARISONS if k in c]
            if len(kinds) != 1:
                raise VectorError(f"{where}: a check needs exactly one of {', '.join(_COMPARISONS)}: {c!r}")
            if "label" in c and "cell" in c:
                raise VectorError(f"{where}: a check cannot have both label and cell: {c!r}")
            if "loose" in c and c["loose"] is not True:
                raise VectorError(f"{where}: \"loose\" must be true if it is given: {c!r}")
            if "tol" in c:
                relative, tol = parse_tol(c["tol"])
                if relative and tol > MAX_REL_TOL and "loose" not in c:
                    raise VectorError(f"{where}: relative tolerance {c['tol']!r} is above {MAX_REL_TOL:g}; a check "
                                      "that loose proves little (add \"loose\": true if it is intended)")


class Checker:
    """Evaluates the checks of one vector against a result inside one calculator."""

    def __init__(self, calc: Calculator):
        self.calc = calc

    def show(self, v: Any) -> str:
        try:
            return ascii_form(self.calc.string(v))
        except CalcError:
            return repr(v)

    def to_number(self, v: Any) -> complex:
        """Numeric value of a result.  Exact results such as arctan(2) or sin(1) are stored mode-neutral
        (as on the calculator, where the angle mode in force decides their meaning); they are evaluated
        under the modes of the document, so a result that depends on the document's angle mode shows up
        as a mismatch in one of the mode combinations.  Raises ValueError for non-numeric results."""
        try:
            return complex(to_float(v))
        except ValueError:
            if not is_expr(v) or isinstance(v, bool) or v.free_symbols:
                raise
            try:
                return complex(to_float(self.calc.interp.m.settle(v, True, approx=True)))
            except CalcError as e:
                raise ValueError(str(e)) from None

    # ---------------------------------------------------------------- numbers
    def expected_number(self, x: Any) -> Any:
        """Python complex, or the sympy objects oo / -oo / nan for special expectations."""
        if isinstance(x, bool):
            raise VectorError("a Boolean is not a number (use the 'bool' check)")
        if isinstance(x, (int, float)):
            return complex(x)
        if isinstance(x, dict) and set(x) == {"re", "im"}:
            return complex(x["re"], x["im"])
        if isinstance(x, str):
            v = self.calc.eval(x)
            if v in (sp.oo, -sp.oo) or v is sp.nan:
                return v
            return self.to_number(v)
        raise VectorError(f"unsupported expected number {x!r}")

    def number(self, got: Any, exp: Any, tol: str) -> str | None:
        e = self.expected_number(exp)
        if isinstance(got, bool) or not is_expr(got):
            return f"expected the number {exp}, got {self.show(got)}"
        if not isinstance(e, complex):
            return None if got == e or (e is sp.nan and got is sp.nan) else f"expected {exp}, got {self.show(got)}"
        try:
            g = self.to_number(got)
        except ValueError:
            return f"expected the number {exp}, got the non-numeric result {self.show(got)}"
        if not _close(g, e, tol):
            return f"expected {exp} ({tol}), got {self.show(got)} = {g.real if g.imag == 0 else g!r}"
        return None

    # -------------------------------------------------------------- selectors
    def select(self, result: Any, check: dict) -> tuple[Any, str | None]:
        if "label" in check:
            if not isinstance(result, CalcMatrix):
                return None, f"expected a result table, got {self.show(result)}"
            col = int(check.get("col", 2))
            for row in result.rows:
                if row[0] == check["label"]:
                    if not 2 <= col <= len(row):
                        return None, f"table has no column {col}"
                    return row[col - 1], None
            labels = [r[0] for r in result.rows if isinstance(r[0], str)]
            return None, f"no table row labelled {check['label']!r}; labels: {labels}"
        if "cell" in check:
            r, c = check["cell"]
            if not isinstance(result, CalcMatrix):
                return None, f"expected a matrix, got {self.show(result)}"
            if not (1 <= r <= result.nrows and 1 <= c <= result.ncols):
                return None, f"cell [{r},{c}] is outside the {result.nrows}x{result.ncols} result"
            return result.rows[r - 1][c - 1], None
        return result, None

    # ------------------------------------------------------------ comparisons
    def check(self, result: Any, check: dict) -> str | None:
        """Return None if the check passes, else a failure description."""
        got, problem = self.select(result, check)
        if problem:
            return problem
        tol = check.get("tol", DEFAULT_TOL)
        if "value" in check:
            return self.number(got, check["value"], tol)
        if "list" in check:
            exp = check["list"]
            if not isinstance(got, CalcList) or len(got) != len(exp):
                return f"expected a list of {len(exp)} numbers, got {self.show(got)}"
            for i, (g, e) in enumerate(zip(got.items, exp), 1):
                msg = self.number(g, e, tol)
                if msg:
                    return f"list element {i}: {msg}"
            return None
        if "matrix" in check:
            exp = check["matrix"]
            if (not isinstance(got, CalcMatrix) or got.nrows != len(exp)
                    or any(len(r) != got.ncols for r in exp)):
                return f"expected a {len(exp)}x{len(exp[0]) if exp else 0} matrix, got {self.show(got)}"
            for r, (grow, erow) in enumerate(zip(got.rows, exp), 1):
                for c, (g, e) in enumerate(zip(grow, erow), 1):
                    msg = self.number(g, e, tol)
                    if msg:
                        return f"matrix cell [{r},{c}]: {msg}"
            return None
        if "string" in check:
            return None if isinstance(got, str) and got == check["string"] else (
                f"expected the string {check['string']!r}, got {self.show(got)}")
        if "startswith" in check:
            return None if isinstance(got, str) and got.startswith(check["startswith"]) else (
                f"expected a string starting with {check['startswith']!r}, got {self.show(got)}")
        if "bool" in check:
            return None if isinstance(got, bool) and got is check["bool"] else (
                f"expected {str(check['bool']).lower()}, got {self.show(got)}")
        return self.equals(got, check["equals"], check.get("at", {}), tol)

    def equals(self, got: Any, text: str, at: dict, tol: str) -> str | None:
        """Symbolic result: numeric comparison at the ``at`` point AND symbolic comparison."""
        exp = self.calc.eval(text)
        if isinstance(exp, (CalcList, CalcMatrix)) or isinstance(got, (CalcList, CalcMatrix)):
            if type(exp) is not type(got):
                return f"expected {self.show(exp)}, got {self.show(got)}"
            a = got.items if isinstance(got, CalcList) else [x for r in got.rows for x in r]
            b = exp.items if isinstance(exp, CalcList) else [x for r in exp.rows for x in r]
            shape_differs = isinstance(got, CalcMatrix) and (got.nrows, got.ncols) != (exp.nrows, exp.ncols)
            if len(a) != len(b) or shape_differs:
                return f"expected {self.show(exp)}, got {self.show(got)}"
            for i, (g, e) in enumerate(zip(a, b), 1):
                msg = self.equals_scalar(g, e, at, tol)
                if msg:
                    return f"element {i}: {msg}"
            return None
        return self.equals_scalar(got, exp, at, tol)

    def equals_scalar(self, got: Any, exp: Any, at: dict, tol: str) -> str | None:
        if not (is_expr(got) and is_expr(exp)) or isinstance(got, bool) or isinstance(exp, bool):
            return None if got == exp else f"expected {self.show(exp)}, got {self.show(got)}"
        m = self.calc.interp.m
        point = {sym(k): (sp.Integer(v) if isinstance(v, int) else sp.Float(v, 15)) for k, v in at.items()}
        msg = self._numeric_at(got, exp, point, tol, "the 'at' point")
        if msg:
            return msg
        try:
            diff = m.inn(got) - m.inn(exp)
        except CalcError as e:
            return f"cannot compare symbolically: {e}"
        if diff.has(sp.Float):
            proven = False
        else:
            try:
                proven = sp.simplify(diff) == 0 or diff.equals(0) is True
            except (TypeError, ValueError, NotImplementedError, RecursionError):
                proven = False
        if proven:
            return None
        # Not proven symbolically (floats involved, or sympy cannot simplify): the two expressions
        # must at least agree numerically at several further points.
        names = sorted(s.name for s in (got.free_symbols | exp.free_symbols))
        if not names:
            return None
        rng = random.Random(len(names) * 7919 + 17)
        loose = tol if parse_tol(tol)[1] >= 1e-9 else DEFAULT_TOL
        for _ in range(4):
            sample = {sym(n): sp.Float(rng.uniform(0.35, 1.9), 15) for n in names}
            msg = self._numeric_at(got, exp, sample, loose, "a random test point", skip_undefined=True)
            if msg:
                return "symbolic comparison failed: " + msg
        return None

    def _numeric_at(self, got: sp.Basic, exp: sp.Basic, point: dict, tol: str, where: str,
                    skip_undefined: bool = False) -> str | None:
        """Compare both expressions after substituting ``point`` (under the calculator's modes).

        With ``skip_undefined`` a point outside the domain of the expressions is ignored."""
        m = self.calc.interp.m
        try:
            g, e = m.subst(got, point), m.subst(exp, point)
            g, e = (m.settle(v, True, approx=True) if is_expr(v) and not v.free_symbols else v for v in (g, e))
        except CalcError as err:
            return None if skip_undefined else f"cannot evaluate at {where}: {err}"
        if not (is_numeric(g) and is_numeric(e)):
            if skip_undefined:
                return None
            left = sorted(s.name for s in (g.free_symbols | e.free_symbols))
            return (f"not numeric at {where} (free symbols {left}): expected {self.show(exp)}, "
                    f"got {self.show(got)}")
        gz, ez = complex(to_float(g)), complex(to_float(e))
        relative, t = parse_tol(tol)
        bound = max(t * abs(ez), 1e-12) if relative else t      # 1e-12: expressions that are 0 at the point
        if abs(gz - ez) > bound:
            return f"at {where} expected {self.show(exp)} = {ez!r}, got {self.show(got)} = {gz!r} ({tol})"
        return None


class VectorRunner:
    """Loads a library folder once per text form and runs vectors in all configurations."""

    def __init__(self, src_dir: str | Path, lint: bool = True, combos=MODE_COMBOS, orders=ORDERS, forms=FORMS):
        self.sources = load_sources(src_dir, lint=lint)
        self.names = [s.name for s in self.sources]
        self.configs: list[tuple[str, Calculator, dict]] = []
        for form in forms:
            texts = [s.text(form) for s in self.sources]
            for label, kw in combos:
                for order in orders:
                    calc = Calculator(zeros_order=order, **kw)
                    for s, text in zip(self.sources, texts):
                        calc.eval(text)
                        calc.interp.libraries.setdefault("mathe", set()).add(s.name)
                    snapshot = dict(calc.interp.globals)
                    self.configs.append((f"{label}; zeros {order}; {form} form", calc, snapshot))

    def run_vector(self, vector: dict, file: str = "", index: int = 0) -> VectorResult:
        res = VectorResult(file, index, vector["fn"], vector["call"], vector.get("source", ""))
        if vector["fn"] not in self.names:
            res.failures.append(("all", f"function '{vector['fn']}' is not defined in the source folder"))
            return res
        try:
            used = calls_function(vector["call"], vector["fn"])
        except CalcError as e:
            res.failures.append(("all", f"the call is not valid Basic ({e})"))
            return res
        if not used:
            res.failures.append(("all", f"the call does not call the function '{vector['fn']}' named in fn"))
            return res
        for label, calc, snapshot in self.configs:
            res.runs += 1
            calc.interp.globals.clear()
            calc.interp.globals.update(snapshot)
            calc.interp.output.clear()
            try:
                result = calc.eval(vector["call"])
            except CalcError as e:
                res.failures.append((label, f"call raised {e}"))
                continue
            checker = Checker(calc)
            for check in vector["checks"]:
                try:
                    msg = checker.check(result, check)
                except CalcError as e:
                    msg = f"check raised {e}"
                except VectorError:
                    raise                   # a malformed check is an error of the vector file
                except Exception as e:      # a failure inside sympy must be a failed vector, not a traceback
                    msg = f"check raised an internal emulator error ({type(e).__name__}: {e})"
                if msg:
                    res.failures.append((label, f"check {json.dumps(check, ensure_ascii=False)}: {msg}"))
        return res

    def run_file(self, path: str | Path) -> list[VectorResult]:
        try:
            vectors = json.loads(Path(path).read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise VectorError(f"{path}: invalid JSON ({e})") from None
        validate(vectors, str(path))
        return [self.run_vector(v, str(path), i) for i, v in enumerate(vectors, 1)]


def report(results: list[VectorResult], verbose: bool = False) -> str:
    """Per-vector report; failures list every failing configuration."""
    lines = []
    for r in results:
        head = f"{'OK  ' if r.ok else 'FAIL'} {r.fn}: {r.call}" + (f"   [{r.source}]" if r.source else "")
        lines.append(head + (f"   ({r.runs} runs)" if verbose and r.ok else ""))
        if not r.ok:
            seen: dict[str, list[str]] = {}
            for config, msg in r.failures:
                seen.setdefault(msg, []).append(config)
            for msg, configs in seen.items():
                where = "all configurations" if len(configs) == r.runs and r.runs else "; ".join(
                    configs[:3]) + (f" (+{len(configs) - 3} more)" if len(configs) > 3 else "")
                lines.append(f"       {msg}")
                lines.append(f"         in: {where}")
    failed = sum(1 for r in results if not r.ok)
    lines.append(f"{len(results) - failed} of {len(results)} vectors passed" + (f", {failed} FAILED" if failed else ""))
    return "\n".join(lines)


def coverage_problems(results: list[VectorResult], names: list[str], minimum: int) -> list[str]:
    """Functions with fewer than ``minimum`` vectors (CONVENTIONS §8 asks for at least 3)."""
    counts = {n: 0 for n in names}
    for r in results:
        if r.fn in counts:
            counts[r.fn] += 1
    return [f"{n}: {c} vector(s), at least {minimum} required" for n, c in sorted(counts.items()) if c < minimum]
