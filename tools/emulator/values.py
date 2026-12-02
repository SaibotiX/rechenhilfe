"""Value model of the emulator.

* numbers / symbolic expressions: sympy objects (Integer, Rational, Float,
  Symbol, pi, E, I, oo, ...).  ``undef`` is ``sympy.nan``.
* Booleans: Python ``bool``; unresolved comparisons: :class:`CalcRel`;
  unresolved and/or/not/xor combinations: :class:`CalcLogic`.
* strings: Python ``str``; lists: :class:`CalcList`; matrices: :class:`CalcMatrix`
  (rows of arbitrary values, strings allowed); void element: :data:`VOID`.

Mode-neutral trigonometry
-------------------------
On the calculator the expression ``sin(x)`` has no fixed meaning: the angle
mode in force when it is *evaluated* decides (a function that sets Radian mode
differentiates the caller's ``sin(x)`` as a radian sine, RG p.163/164).  Stored
values therefore use the undefined function classes below (``TSIN`` ...), which
sympy never evaluates; `arith.Math` converts them to real sympy trigonometry
with the current angle factor whenever something is computed.
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

import sympy as sp
from sympy.core.function import AppliedUndef

UNDEF = sp.nan

TSIN = sp.Function("sin", real=True)
TCOS = sp.Function("cos", real=True)
TTAN = sp.Function("tan", real=True)
TASIN = sp.Function("arcsin", real=True)
TACOS = sp.Function("arccos", real=True)
TATAN = sp.Function("arctan", real=True)
NEUTRAL_TRIG = (TSIN, TCOS, TTAN, TASIN, TACOS, TATAN)


class _Void:
    """The empty (void) element ``_`` (RG p.253)."""

    def __repr__(self) -> str:
        return "_"


VOID = _Void()


class CalcList:
    """A calculator list ``{a,b,c}``; elements are scalar values or strings."""

    __slots__ = ("items",)

    def __init__(self, items: Iterable[Any] = ()):
        self.items = list(items)

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self):
        return iter(self.items)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CalcList) and self.items == other.items

    def __repr__(self) -> str:
        return "CalcList(%r)" % (self.items,)


class CalcMatrix:
    """A calculator matrix; ``rows`` is a list of equally long lists of values."""

    __slots__ = ("rows",)

    def __init__(self, rows: Iterable[Iterable[Any]]):
        self.rows = [list(r) for r in rows]

    @property
    def nrows(self) -> int:
        return len(self.rows)

    @property
    def ncols(self) -> int:
        return len(self.rows[0]) if self.rows else 0

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CalcMatrix) and self.rows == other.rows

    def __repr__(self) -> str:
        return "CalcMatrix(%r)" % (self.rows,)


REL_OPS = ("=", "≠", "<", "≤", ">", "≥")
REL_NEGATE = {"=": "≠", "≠": "=", "<": "≥", "≥": "<", ">": "≤", "≤": ">"}


class CalcRel:
    """An unresolved relation ``lhs op rhs`` (equation or inequality)."""

    __slots__ = ("op", "lhs", "rhs")

    def __init__(self, op: str, lhs: Any, rhs: Any):
        self.op, self.lhs, self.rhs = op, lhs, rhs

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CalcRel) and (self.op, self.lhs, self.rhs) == (other.op, other.lhs, other.rhs)

    def __repr__(self) -> str:
        return f"CalcRel({self.op!r}, {self.lhs!r}, {self.rhs!r})"


class CalcLogic:
    """An unresolved Boolean combination; ``op`` is and / or / xor / not."""

    __slots__ = ("op", "args")

    def __init__(self, op: str, args: Iterable[Any]):
        self.op, self.args = op, list(args)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, CalcLogic) and (self.op, self.args) == (other.op, other.args)

    def __repr__(self) -> str:
        return f"CalcLogic({self.op!r}, {self.args!r})"


class UserFunc:
    """A user-defined function or program (``kind``: func | prgm | expr)."""

    def __init__(self, name: str, params: list[str], kind: str, body: Any, lib: str | None):
        self.name, self.params, self.kind, self.body, self.lib = name, params, kind, body, lib

    def __repr__(self) -> str:
        return f"<{self.kind} {self.name}({','.join(self.params)})>"


def sym(name: str) -> sp.Symbol:
    """Symbol for an undefined variable: real, or complex if the name ends in '_' (RG p.232)."""
    if name.endswith("_"):
        return sp.Symbol(name)
    return sp.Symbol(name, real=True)


def is_expr(v: Any) -> bool:
    """True for scalar sympy values (numbers and symbolic expressions)."""
    return isinstance(v, sp.Basic)


def is_real_number(v: Any) -> bool:
    """Integer, rational or float (what getType calls "NUM")."""
    return isinstance(v, (sp.Integer, sp.Rational, sp.Float)) and v.is_finite is not False


def is_numeric(v: Any) -> bool:
    """A scalar without free symbols that evaluates to a (possibly complex/infinite) number."""
    return (is_expr(v) and not v.free_symbols and v is not sp.nan and not v.has(sp.nan)
            and not v.has(AppliedUndef) and not v.has(sp.zoo))


def int_value(v: Any) -> int | None:
    """Python int of an Integer or an integral Float, else None.

    (sympy >= 1.13 no longer treats Float(5.0) and Integer(5) as equal, so this must be explicit.)
    """
    if isinstance(v, sp.Integer):
        return int(v)
    if isinstance(v, sp.Float) and v.is_finite and float(v).is_integer():
        return int(float(v))
    return None


def is_zero(v: Any) -> bool:
    """True for exact and floating-point zero."""
    return is_expr(v) and (v.is_zero is True or (isinstance(v, sp.Float) and float(v) == 0.0))


def map_value(v: Any, f: Callable[[Any], Any]) -> Any:
    """Apply ``f`` to every scalar inside lists, matrices, relations and logic values."""
    if isinstance(v, CalcList):
        return CalcList(map_value(x, f) for x in v.items)
    if isinstance(v, CalcMatrix):
        return CalcMatrix([map_value(x, f) for x in row] for row in v.rows)
    if isinstance(v, CalcRel):
        return CalcRel(v.op, map_value(v.lhs, f), map_value(v.rhs, f))
    if isinstance(v, CalcLogic):
        return CalcLogic(v.op, [map_value(x, f) for x in v.args])
    return f(v)


def scalars(v: Any) -> Iterable[Any]:
    """All scalar leaves of a value."""
    if isinstance(v, CalcList):
        for x in v.items:
            yield from scalars(x)
    elif isinstance(v, CalcMatrix):
        for row in v.rows:
            for x in row:
                yield from scalars(x)
    elif isinstance(v, CalcRel):
        yield from scalars(v.lhs)
        yield from scalars(v.rhs)
    elif isinstance(v, CalcLogic):
        for x in v.args:
            yield from scalars(x)
    else:
        yield v


def free_symbols(v: Any) -> set:
    out: set = set()
    for s in scalars(v):
        if is_expr(s):
            out |= s.free_symbols
    return out


def to_float(value: Any) -> float | complex:
    """Convert a numeric emulator value to a Python float (or complex).

    Raises ``ValueError`` for anything that is not a number (symbolic
    expressions, strings, lists, undef ...).  Exact trigonometric constants
    such as ``sin(1)`` or ``arctan(2)`` are mode-neutral values (their meaning
    depends on the angle mode) and are not numbers here: evaluate ``approx(...)``
    in the calculator first.
    """
    if isinstance(value, bool) or not is_expr(value):
        raise ValueError(f"not a number: {value!r}")
    if value in (sp.oo, -sp.oo):
        return float(value)
    if not is_numeric(value):
        raise ValueError(f"not a number: {value!r}")
    if value.has(sp.UnevaluatedExpr):
        value = value.doit()
    try:
        z = complex(sp.N(value, 17))
    except OverflowError:
        raise ValueError(f"outside the range of a Python float: {value!r}") from None
    if z.imag == 0 or (not value.has(sp.I) and abs(z.imag) <= 1e-15 * max(1.0, abs(z.real))):
        return z.real
    return z


def _close(a: complex, b: complex, tol: float, relative: bool) -> bool:
    if a == b:
        return True
    if any(isinstance(z, float) and z in (float("inf"), float("-inf")) for z in (a, b)):
        return False
    bound = tol * abs(b) if relative else tol
    return abs(a - b) <= bound


def calc_equal(a: Any, b: Any, tol: float = 1e-9, relative: bool = True) -> bool:
    """Numeric equality of two emulator values (scalars, lists or matrices).

    ``b`` is the reference value for a relative tolerance.  Python numbers are
    accepted on either side.  Non-numeric values compare with ``==``.
    """
    def norm(v: Any) -> Any:
        if isinstance(v, (int, float, complex)) and not isinstance(v, bool):
            return complex(v)
        if is_expr(v):
            try:
                return complex(to_float(v))
            except ValueError:
                return v
        return v

    if isinstance(a, CalcList) or isinstance(b, CalcList):
        la = a.items if isinstance(a, CalcList) else a
        lb = b.items if isinstance(b, CalcList) else b
        if not isinstance(la, (list, tuple)) or not isinstance(lb, (list, tuple)) or len(la) != len(lb):
            return False
        return all(calc_equal(x, y, tol, relative) for x, y in zip(la, lb))
    if isinstance(a, CalcMatrix) or isinstance(b, CalcMatrix):
        ra = a.rows if isinstance(a, CalcMatrix) else a
        rb = b.rows if isinstance(b, CalcMatrix) else b
        if not isinstance(ra, (list, tuple)) or not isinstance(rb, (list, tuple)) or len(ra) != len(rb):
            return False
        return all(calc_equal(CalcList(x), CalcList(y), tol, relative) for x, y in zip(ra, rb))
    na, nb = norm(a), norm(b)
    if isinstance(na, complex) and isinstance(nb, complex):
        return _close(na, nb, tol, relative)
    return na == nb
