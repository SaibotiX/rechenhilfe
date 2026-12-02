"""Whitelisted built-ins: numbers, strings, lists, matrices, modes, branching.

Argument order and counts follow the Reference Guide entry of each function
(printed page in the registration).  Anything the guide leaves open raises
:class:`NotEmulated` instead of guessing.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Context, Decimal
from fractions import Fraction
from typing import Any, Callable

import sympy as sp
from mpmath import libmp

from . import parser as P
from .arith import decimal14, exact_form, float_to_rational, is_decimal
from .errors import NotEmulated, CalcError
from .format import format_number, calc_string
from .modes import DEFAULTS, check_setting
from .registry import builtin
from .values import (TACOS, TASIN, TATAN, TCOS, CalcLogic, CalcList, CalcMatrix, CalcRel, TSIN, TTAN, UserFunc, VOID,
                     int_value, is_expr, is_numeric, is_real_number, is_zero, map_value)

UNDOCUMENTED_TYPE = "?UNDOCUMENTED?"


# ----------------------------------------------------------------- helpers
def scalar_call(it, fn: Callable, *args: Any, contagious: bool = True, exact: bool = True) -> Any:
    """Call a scalar function.  A void argument gives a void result (RG p.253); a decimal argument
    makes a constant result decimal (``contagious``; not for functions that return one of their
    arguments unchanged, such as max and min).

    Decimal arithmetic: when the arguments are numbers and one of them is a decimal, the function is
    called with their exact decimal values and its exact result is rounded to 14 digits, so that no
    binary rounding error enters (fPart(100.1) = 0.1).  ``exact=False`` is for functions whose result
    depends on whether an argument is a decimal (gcd, lcm)."""
    if any(a is VOID for a in args):
        return VOID
    it.m.need_expr(*args)
    floaty = contagious and any(is_decimal(a) for a in args)
    operands = it.m.operands(args) if floaty and exact else None
    try:
        value = fn(*args) if operands is None else fn(*operands)
    except ZeroDivisionError:
        value = sp.nan
    if operands is not None:
        value = it.m.number(value)
    return it.m.settle(value, any(a.has(sp.I) for a in args), floaty=floaty)


def elementwise(it, fn: Callable, *args: Any, contagious: bool = True, exact: bool = True) -> Any:
    """Apply a scalar function with list/matrix broadcasting (equal dimensions required)."""
    lists = [a for a in args if isinstance(a, CalcList)]
    mats = [a for a in args if isinstance(a, CalcMatrix)]
    if lists and mats:
        raise CalcError(210, "list and matrix arguments cannot be mixed")
    if lists:
        if len({len(x) for x in lists}) != 1:
            raise CalcError(240, "list arguments")
        return CalcList(scalar_call(it, fn, *[a.items[i] if isinstance(a, CalcList) else a for a in args],
                                  contagious=contagious, exact=exact)
                      for i in range(len(lists[0])))
    if mats:
        if len({(x.nrows, x.ncols) for x in mats}) != 1:
            raise CalcError(240, "matrix arguments")
        m = mats[0]
        return CalcMatrix([scalar_call(it, fn, *[a.rows[r][c] if isinstance(a, CalcMatrix) else a for a in args],
                                     contagious=contagious, exact=exact)
                         for c in range(m.ncols)] for r in range(m.nrows))
    return scalar_call(it, fn, *args, contagious=contagious, exact=exact)


def _floaty(*xs: sp.Basic) -> bool:
    return any(x.has(sp.Float) for x in xs)


def _keep_float(src: tuple, r: sp.Basic) -> sp.Basic:
    return sp.Float(r, 15) if _floaty(*src) and r.is_Rational else r


_WIDE = Context(prec=1100)                       # enough for every decimal up to E999


def _decimal_of(x: sp.Basic) -> Decimal:
    """Decimal value of a real sympy number, for every exponent (no Python float): a decimal number is
    its stored 14-digit value (2.675 is 2.675, not the binary 2.67499999999999982), an exact number is
    taken to 20 digits."""
    if isinstance(x, sp.Float):
        return decimal14(x)
    f = sp.N(x, 20)
    if isinstance(f, sp.Rational):
        return Decimal(int(f.p)) / Decimal(int(f.q))
    return Decimal(libmp.to_str(f._mpf_, 20))


def _numeric_or_fail(name: str, *xs: sp.Basic) -> None:
    for x in xs:
        if not is_numeric(x):
            raise NotEmulated(f"{name}() of a symbolic argument")


def _per_part(fn: Callable[[sp.Basic], sp.Basic], x: sp.Basic) -> sp.Basic:
    """Apply a real rounding function to real and imaginary part ("real or complex number");
    a decimal part stays decimal (RG p.21: ceiling([0,-3.2i;1.3,4]) = [0,-3.*i;2.,4])."""
    if x.is_real:
        return _keep_float((x,), fn(x))
    re, im = x.as_real_imag()
    return _keep_float((re,), fn(re)) + _keep_float((im,), fn(im)) * sp.I


def need_list(v: Any, what: str) -> CalcList:
    if not isinstance(v, CalcList):
        raise CalcError(90, what)
    return v


def need_matrix(v: Any, what: str) -> CalcMatrix:
    if not isinstance(v, CalcMatrix):
        raise CalcError(100, what)
    return v


def need_string(v: Any, what: str) -> str:
    if not isinstance(v, str):
        raise CalcError(130, what)
    return v


# ---------------------------------------------------- elementary functions
def _ln(x):
    return -sp.oo if is_zero(x) else sp.log(x)


def _non_real_calculation(fn: Callable) -> Callable:
    """sqrt() and ln() of a negative number in the Real format: error 1100 "Non-real calculation"
    (RG p.267 names sqrt(-1); RG p.104 shows the message for ln).  Other operations keep 800."""
    def wrapped(*args):
        try:
            return fn(*args)
        except NotEmulated:
            raise
        except CalcError as e:
            if e.code == 800:
                raise CalcError(1100, e.detail) from None
            raise
    return wrapped


def _exp_factory(it):
    def f(x):
        if it.m.k != 1 and x.has(sp.I):
            raise CalcError(260, "e^(complex) is valid in Radian angle mode only (RG p.59)")
        return sp.exp(x)
    return f


_SIMPLE = [
    # name, forms, page, function
    ("abs", ["abs(Expr1)", "abs(List1)", "abs(Matrix1)"], 8, sp.Abs),
    ("sqrt", ["sqrt(Expr1)", "sqrt(List1)"], 177, sp.sqrt),
    ("ln", ["ln(Expr1)", "ln(List1)"], 104, _ln),
    ("sin", ["sin(Expr1)", "sin(List1)"], 168, TSIN),
    ("cos", ["cos(Expr1)", "cos(List1)"], 30, TCOS),
    ("tan", ["tan(Expr1)", "tan(List1)"], 184, TTAN),
    ("arcsin", ["arcsin(Expr1)", "arcsin(List1)"], 169, TASIN),
    ("arccos", ["arccos(Expr1)", "arccos(List1)"], 31, TACOS),
    ("arctan", ["arctan(Expr1)", "arctan(List1)"], 184, TATAN),
    ("sinh", ["sinh(Expr1)", "sinh(List1)"], 169, sp.sinh),
    ("cosh", ["cosh(Expr1)", "cosh(List1)"], 32, sp.cosh),
    ("tanh", ["tanh(Expr1)", "tanh(List1)"], 185, sp.tanh),
    ("real", ["real(Expr1)", "real(List1)", "real(Matrix1)"], 146, sp.re),
    ("imag", ["imag(Expr1)", "imag(List1)", "imag(Matrix1)"], 91, sp.im),
    ("conj", ["conj(Expr1)", "conj(List1)", "conj(Matrix1)"], 28, sp.conjugate),
]


def _register_simple() -> None:
    for name, forms, page, f in _SIMPLE:
        def impl(it, x, f=f, name=name):
            if isinstance(x, CalcMatrix) and not any("Matrix" in s for s in forms_of[name]):
                raise NotEmulated(f"{name}(squareMatrix) is a matrix function (RG p.31), not element-wise")
            return elementwise(it, f, x)
        if name in ("sqrt", "ln"):
            impl = _non_real_calculation(impl)
        impl.__doc__ = "Element-wise on lists; trig functions follow the angle mode."
        builtin(name, forms, 1, page, "math")(impl)


forms_of = {name: forms for name, forms, _, _ in _SIMPLE}
_register_simple()


@builtin("exp", ["exp(Expr1)", "exp(List1)"], 1, 65, "math")
def _exp(it, x):
    """e^x; also reached by typing @e^x (RG p.59).  A complex exponent outside Radian mode is a Domain error;
    in Radian mode e^(a+b*i) of decimals is e^a*(cos(b)+i*sin(b)), exact at multiples of pi/2 (e^(i*pi) = -1.)."""
    if isinstance(x, CalcMatrix):
        raise NotEmulated("exp(squareMatrix) is the matrix exponential")
    return elementwise(it, _exp_factory(it), x)


@builtin("log", ["log(Expr1[,Expr2])", "log(List1[,Expr2])"], (1, 2), 107, "math")
def _log(it, x, base=sp.Integer(10)):
    """Base-Expr2 logarithm of the first argument; base 10 if omitted (RG p.107)."""
    if isinstance(x, CalcMatrix):
        raise NotEmulated("log(squareMatrix) is a matrix function")
    def one(a, b):
        if is_zero(a):
            return -sp.oo                        # like ln(0)
        return sp.log(a) / sp.log(b) if not (a.is_Rational and b.is_Rational) else sp.log(a, b)

    return elementwise(it, one, x, base)


def _floor(x):
    _numeric_or_fail("floor", x)
    return _per_part(sp.floor, x)


def _ceiling(x):
    _numeric_or_fail("ceiling", x)
    return _per_part(sp.ceiling, x)


def _ipart_real(x):
    return sp.floor(x) if x >= 0 else sp.ceiling(x)


def _ipart(x):
    _numeric_or_fail("iPart", x)
    return _per_part(_ipart_real, x)


def _fpart(x):
    _numeric_or_fail("fPart", x)
    return x - _per_part(_ipart_real, x)


for _name, _forms, _page, _f in (
        ("floor", ["floor(Expr1)", "floor(List1)", "floor(Matrix1)"], 72, _floor),
        ("ceiling", ["ceiling(Expr1)", "ceiling(List1)", "ceiling(Matrix1)"], 21, _ceiling),
        ("int", ["int(Expr)", "int(List1)", "int(Matrix1)"], 92, _floor),
        ("iPart", ["iPart(Number)", "iPart(List1)", "iPart(Matrix1)"], 95, _ipart),
        ("fPart", ["fPart(Expr1)", "fPart(List1)", "fPart(Matrix1)"], 75, _fpart)):
    builtin(_name, _forms, 1, _page, "math", note="Numbers only (real or complex); float in, float out.")(
        lambda it, x, _f=_f: elementwise(it, _f, x))


def _round_half_up(x: sp.Basic, digits: int | None) -> sp.Basic:
    d = _decimal_of(x)
    if digits is None:
        if d == 0:
            return sp.Float(0)
        q = Decimal(1).scaleb(d.adjusted() - 11)
    else:
        q = Decimal(1).scaleb(-digits)
        if d != 0 and d.adjusted() - 13 >= -digits:
            return sp.Float(str(d), 15)          # no stored digit lies behind the rounding position
    return sp.Float(str(d.quantize(q, rounding=ROUND_HALF_UP, context=_WIDE)), 15)


@builtin("round", ["round(Expr1[,digits])", "round(List1[,digits])", "round(Matrix1[,digits])"], (1, 2), 156, "math")
def _round(it, x, digits=None):
    """Rounds to ``digits`` (0..12) digits after the decimal point, 12 significant digits if omitted.

    Non-integer exact input gives a float (RG p.156: round({π,√(2),ln(2)},4) = {3.1416,1.4142,0.6931});
    integers are returned unchanged.  Ties are rounded away from zero (not documented).
    """
    n = None
    if digits is not None:
        n = it.m.as_int(digits, "digits")
        if not 0 <= n <= 12:
            raise CalcError(260, "round digits must be 0..12")

    def one(v):
        _numeric_or_fail("round", v)
        if isinstance(v, sp.Integer):
            return v
        if v.is_real:
            return _round_half_up(v, n)
        re, im = v.as_real_imag()
        return _round_half_up(re, n) + _round_half_up(im, n) * sp.I

    return elementwise(it, one, x)


def _sign(x):
    if is_zero(x):
        raise NotEmulated("sign(0) (the calculator returns the unresolved ±1, RG p.166)")
    if is_numeric(x) and x.is_extended_real is False and x.is_finite:
        return sp.expand_complex(x / sp.Abs(x))      # Expr1/abs(Expr1) for complex Expr1 (RG p.166)
    return _keep_float((x,), sp.sign(x))


builtin("sign", ["sign(Expr1)", "sign(List1)", "sign(Matrix1)"], 1, 166, "math",
        note="Expr1/abs(Expr1) for Expr1≠0.")(lambda it, x: elementwise(it, _sign, x))


def _mod(x, y):
    """Decimal operands are taken with their exact 14-digit decimal values (mod(0.3,0.1) = 0.)."""
    _numeric_or_fail("mod", x, y)
    if is_zero(y):
        return x
    xe, ye = exact_form(x), exact_form(y)
    return _keep_float((x, y), xe - ye * sp.floor(xe / ye))


def _remain(x, y):
    _numeric_or_fail("remain", x, y)
    if is_zero(y):
        return x
    xe, ye = exact_form(x), exact_form(y)
    return _keep_float((x, y), xe - ye * _ipart_real(xe / ye))


builtin("mod", ["mod(Expr1,Expr2)", "mod(List1,List2)", "mod(Matrix1,Matrix2)"], 2, 116, "math",
        note="mod(x,0)=x; mod(x,y)=x−y·floor(x/y).")(lambda it, x, y: elementwise(it, _mod, x, y))
builtin("remain", ["remain(Expr1,Expr2)", "remain(List1,List2)", "remain(Matrix1,Matrix2)"], 2, 150, "math",
        note="remain(x,0)=x; remain(x,y)=x−y·iPart(x/y).")(lambda it, x, y: elementwise(it, _remain, x, y))


def _as_fraction(x: sp.Basic, name: str) -> Fraction | None:
    """Exact rational value, or None for a fractional float."""
    if isinstance(x, sp.Rational):
        return Fraction(int(x.p), int(x.q))
    if isinstance(x, sp.Float):
        return Fraction(int_value(x)) if int_value(x) is not None else None
    raise NotEmulated(f"{name}() of a non-rational argument")


def _gcd(a, b):
    """gcd of fractions = gcd of numerators / lcm of denominators; fractional floats give 1.0 (RG p.78)."""
    fa, fb = _as_fraction(a, "gcd"), _as_fraction(b, "gcd")
    if fa is None or fb is None:
        return sp.Float(1)
    r = sp.Rational(sp.igcd(fa.numerator, fb.numerator), sp.ilcm(fa.denominator, fb.denominator))
    return _keep_float((a, b), r)


def _lcm(a, b):
    """lcm of fractions = lcm of numerators / gcd of denominators; fractional floats give their product."""
    fa, fb = _as_fraction(a, "lcm"), _as_fraction(b, "lcm")
    if fa is None or fb is None:
        return a * b
    r = sp.Rational(sp.ilcm(fa.numerator, fb.numerator), sp.igcd(fa.denominator, fb.denominator))
    return _keep_float((a, b), r)


builtin("gcd", ["gcd(Number1,Number2)", "gcd(List1,List2)", "gcd(Matrix1,Matrix2)"], 2, 78, "math",
        note=_gcd.__doc__)(lambda it, a, b: elementwise(it, _gcd, a, b, exact=False))
builtin("lcm", ["lcm(Number1,Number2)", "lcm(List1,List2)", "lcm(Matrix1,Matrix2)"], 2, 97, "math",
        note=_lcm.__doc__)(lambda it, a, b: elementwise(it, _lcm, a, b, exact=False))


def _extreme(it, name: str, pick: int, args: tuple) -> Any:
    def two(a, b):
        c = it.m.cmp(a, b)
        if c is None:
            raise NotEmulated(f"{name}() of values that cannot be ordered")
        return a if c * pick >= 0 else b

    def of_items(items):
        if not items:
            raise CalcError(230, f"{name}() of an empty list")
        out = items[0]
        it.m.need_expr(out)
        for x in items[1:]:
            it.m.need_expr(x)
            out = two(out, x)
        return out

    if len(args) == 2:
        return elementwise(it, two, *args, contagious=False)
    v = args[0]
    if isinstance(v, CalcList):
        return of_items([x for x in v.items if x is not VOID])          # void elements are ignored (RG p.112)
    if isinstance(v, CalcMatrix):
        return CalcMatrix([[of_items([row[c] for row in v.rows if row[c] is not VOID]) for c in range(v.ncols)]])
    raise CalcError(90, f"{name}() with one argument needs a list or matrix")


_MM_FORMS = ["{0}(Expr1,Expr2)", "{0}(List1,List2)", "{0}(Matrix1,Matrix2)", "{0}(List)", "{0}(Matrix1)"]
builtin("max", [f.format("max") for f in _MM_FORMS], (1, 2), 112, "math",
        note="One matrix: row vector of the column maxima.")(lambda it, *a: _extreme(it, "max", 1, a))
builtin("min", [f.format("min") for f in _MM_FORMS], (1, 2), 115, "math",
        note="One matrix: row vector of the column minima.")(lambda it, *a: _extreme(it, "min", -1, a))


@builtin("angle", ["angle(Expr1)", "angle(List1)", "angle(Matrix1)"], 1, 10, "math")
def _angle(it, z):
    """Angle of a complex number, in the unit of the current angle mode (RG p.10)."""
    def one(v):
        _numeric_or_fail("angle", v)
        return sp.arg(v) / it.m.k
    return elementwise(it, one, z)


@builtin("approx", ["approx(Expr1)", "approx(List1)", "approx(Matrix1)"], 1, 13, "math", final=True)
def _approx(it, v):
    """Decimal evaluation regardless of the Auto/Approximate mode (RG p.13).  A constant is calculated like a
    floating-point evaluation (decimal arithmetic, 14 digits and six guard digits inside the evaluation):
    heavy cancellation shows as it does on the handheld (approx(sqrt(10^20+1)-10^10) = 0.) and an exact
    zero is 0. (approx(ln(6)-ln(2)-ln(3)) = 0.)."""
    return it.m.settle_value(v, True, approx=True)


def _simplest_between(lo: Fraction, hi: Fraction) -> Fraction:
    """Fraction with the smallest denominator in [lo, hi] (Stern-Brocot)."""
    if lo <= 0 <= hi:
        return Fraction(0)
    if hi < 0:
        return -_simplest_between(-hi, -lo)
    n = lo.numerator // lo.denominator
    if Fraction(n) == lo:
        return lo
    if Fraction(n + 1) <= hi:
        return Fraction(n + 1)
    return n + 1 / _simplest_between(1 / (hi - n), 1 / (lo - n))


@builtin("exact", ["exact(Expr1[,Tolerance])", "exact(List1[,Tolerance])", "exact(Matrix1[,Tolerance])"],
         (1, 2), 64, "math", final=True)
def _exact(it, v, tol=None):
    """Rational equivalent of the floats in the argument; default tolerance 0 keeps the decimal digits
    literally (exact(0.333333) = 333333/1000000), a tolerance gives the simplest fraction within it.
    The result is exact in Approximate mode too ("uses Exact mode arithmetic", RG p.64)."""
    if isinstance(v, (CalcRel, CalcLogic)):
        raise NotEmulated("exact() of an equation or Boolean result (the calculator re-solves in Exact mode)")
    t = Fraction(repr(it.m.as_real(tol, "Tolerance"))) if tol is not None else Fraction(0)

    def conv(f: sp.Float) -> sp.Rational:
        r = float_to_rational(f)                 # the 14-digit decimal, exactly (exact(0.1+0.2) = 3/10)
        fr = Fraction(int(r.p), int(r.q))
        if t:
            fr = _simplest_between(fr - t, fr + t)
        return sp.Rational(fr.numerator, fr.denominator)

    def one(e):
        if not is_expr(e):
            return e
        return it.m.settle(e.xreplace({f: conv(f) for f in e.atoms(sp.Float)}), True, approx=False)

    return map_value(v, one)


@builtin("root", ["root(Expr)", "root(Expr1,Expr2)"], (1, 2), 154, "math")
def _root(it, x, n=sp.Integer(2)):
    """root(Expr1,Expr2) = Expr2-th root of Expr1 (radicand first); real branch in Real mode."""
    def one(a, b):
        k = int_value(b)
        if k is not None and k != 0:             # an integral index is exact also when typed as 3.
            return it.m.power(a, sp.Rational(1, k))
        return it.m.power(a, 1 / b)

    return elementwise(it, one, x, n)


@builtin("isPrime", ["isPrime(Number)"], 1, 96, "math")
def _isprime(it, n):
    """true for whole numbers ≥ 2 that are prime, false for other numbers (RG p.96)."""
    if not is_expr(n) or not is_numeric(n):
        raise NotEmulated("isPrime() of a non-number")
    if int_value(n) is not None:
        n = sp.Integer(int_value(n))
    return bool(isinstance(n, sp.Integer) and n >= 2 and sp.isprime(n))


def _is_intlike(x: sp.Basic) -> bool:
    return int_value(x) is not None


def _ncr(n, k):
    """nCr(Expr,0)=1; negInteger → 0; posInteger → Expr·(Expr−1)…/posInteger!; else factorial form (RG p.120)."""
    if _is_intlike(k):
        ki = int_value(k)
        if ki == 0:
            return sp.Integer(1)
        if ki < 0:
            return sp.Integer(0)
        if ki > 200:
            raise NotEmulated("nCr with k > 200")
        return sp.Mul(*[n - j for j in range(ki)]) / sp.factorial(ki)
    return sp.factorial(n) / (sp.factorial(n - k) * sp.factorial(k))


def _npr(n, k):
    """nPr(Expr,0)=1; posInteger → Expr·(Expr−1)…; negInteger → 1/((Expr+1)…(Expr−negInteger)) (RG p.126)."""
    if _is_intlike(k):
        ki = int_value(k)
        if abs(ki) > 200:
            raise NotEmulated("nPr with |k| > 200")
        if ki >= 0:
            return sp.Mul(*[n - j for j in range(ki)])
        return 1 / sp.Mul(*[n + j for j in range(1, -ki + 1)])
    return sp.factorial(n) / sp.factorial(n - k)


builtin("nCr", ["nCr(Expr1,Expr2)", "nCr(List1,List2)", "nCr(Matrix1,Matrix2)"], 2, 120, "math",
        note=_ncr.__doc__)(lambda it, n, k: elementwise(it, _ncr, n, k))
builtin("nPr", ["nPr(Expr1,Expr2)", "nPr(List1,List2)", "nPr(Matrix1,Matrix2)"], 2, 126, "math",
        note=_npr.__doc__)(lambda it, n, k: elementwise(it, _npr, n, k))


def factorial_value(it, v: Any) -> Any:
    """Postfix ``!`` (RG p.222): element-wise on lists and matrices."""
    def one(x):
        if x.is_integer and x.is_negative:
            return sp.nan
        if isinstance(x, sp.Float):
            return sp.gamma(x + 1)
        return sp.factorial(x)
    return elementwise(it, one, v)


# ------------------------------------------------------------------ strings
@builtin("string", "string(Expr)", 1, 181, "string")
def _string(it, v):
    """Simplifies Expr and returns the result as text; see format.py for the conventions used."""
    if isinstance(v, str):
        raise NotEmulated("string() of a string")
    return calc_string(v, it.modes, quote=True)


@builtin("expr", "expr(String)", 1, 67, "string")
def _expr(it, s):
    """Parses the text as entry-line input and executes it immediately (RG p.67)."""
    return it.run_text(need_string(s, "expr()"))


@builtin("inString", "inString(srcString,subString[,Start])", (2, 3), 92, "string")
def _instring(it, src, sub, start=sp.Integer(1)):
    """1-based position of the first occurrence at or after Start; 0 if absent or Start > length."""
    src, sub = need_string(src, "srcString"), need_string(sub, "subString")
    st = it.m.as_int(start, "Start")
    if st < 1:
        raise CalcError(260, "inString Start must be ≥ 1")
    return sp.Integer(src.find(sub, st - 1) + 1) if st <= len(src) else sp.Integer(0)


def _count_arg(it, n: Any, what: str) -> int:
    k = it.m.as_int(n, what)
    if k < 0:
        raise CalcError(260, f"{what} must be ≥ 0")
    return k


@builtin("left", ["left(sourceString[,Num])", "left(List1[,Num])", "left(Comparison)"], (1, 2), 97, "string")
def _left(it, v, num=None):
    """Leftmost Num characters/elements, or the left-hand side of an equation or inequality."""
    if isinstance(v, CalcRel):
        if num is not None:
            raise CalcError(940, "left(Comparison)")
        return v.lhs
    k = None if num is None else _count_arg(it, num, "Num")
    if isinstance(v, str):
        return v if k is None else v[:k]
    if isinstance(v, CalcList):
        return CalcList(v.items if k is None else v.items[:k])
    raise CalcError(210, "left() needs a string, a list or a comparison")


@builtin("right", ["right(List1[,Num])", "right(sourceString[,Num])", "right(Comparison)"], (1, 2), 153, "string")
def _right(it, v, num=None):
    """Rightmost Num characters/elements, or the right-hand side of an equation or inequality."""
    if isinstance(v, CalcRel):
        if num is not None:
            raise CalcError(940, "right(Comparison)")
        return v.rhs
    k = None if num is None else _count_arg(it, num, "Num")
    if isinstance(v, str):
        return v if k is None else v[len(v) - min(k, len(v)):]
    if isinstance(v, CalcList):
        return CalcList(v.items if k is None else v.items[len(v) - min(k, len(v)):])
    raise CalcError(210, "right() needs a string, a list or a comparison")


@builtin("mid", ["mid(sourceString,Start[,Count])", "mid(sourceList,Start[,Count])"], (2, 3), 114, "string")
def _mid(it, v, start, count=None):
    """Count characters/elements from position Start (1-based); everything from Start if Count is omitted."""
    st = it.m.as_int(start, "Start")
    if st < 1:
        raise CalcError(260, "mid Start must be ≥ 1")
    end = None if count is None else st - 1 + _count_arg(it, count, "Count")
    if isinstance(v, str):
        return v[st - 1:end]
    if isinstance(v, CalcList):
        return CalcList(v.items[st - 1:end])
    raise CalcError(210, "mid() needs a string or a list")


@builtin("dim", ["dim(List)", "dim(Matrix)", "dim(String)"], 1, 53, "list")
def _dim(it, v):
    """List: number of elements; matrix: {rows, columns}; string: number of characters."""
    if isinstance(v, CalcList):
        return it.m.settle(sp.Integer(len(v)))
    if isinstance(v, CalcMatrix):
        return CalcList([it.m.settle(sp.Integer(v.nrows)), it.m.settle(sp.Integer(v.ncols))])
    if isinstance(v, str):
        return it.m.settle(sp.Integer(len(v)))
    raise CalcError(210, "dim() needs a list, a matrix or a string")


@builtin("char", "char(Integer)", 1, 23, "string")
def _char(it, n):
    """Character with the given code (0..65535)."""
    k = it.m.as_int(n, "char code")
    if not 0 <= k <= 65535:
        raise CalcError(260, "char code must be 0..65535")
    return chr(k)


@builtin("ord", ["ord(String)", "ord(List1)"], 1, 131, "string")
def _ord(it, v):
    """Numeric code of the first character (of each list element)."""
    def one(s):
        s = need_string(s, "ord()")
        if not s:
            raise CalcError(260, "ord of an empty string")
        return sp.Integer(ord(s[0]))
    return CalcList(one(x) for x in v) if isinstance(v, CalcList) else one(v)


@builtin("format", ["format(Expr,formatString)"], (1, 2), 74, "string")
def _format(it, v, spec=None):
    """F[n] fixed, S[n] scientific, E[n] engineering, G[n][c] grouped, optional radix flag Rc (RG p.74).

    The form without a format string is not emulated (its result depends on undocumented defaults).
    """
    if spec is None:
        raise NotEmulated("format(Expr) without a format string (documented as optional, RG p.74; the "
                          "result depends on the display settings)")
    if not (is_expr(v) and not isinstance(v, bool) and is_numeric(v) and v.is_extended_real and v.is_finite):
        raise CalcError(260, f"format value must be a real number, got {v}")
    return format_number(_decimal_of(v), need_string(spec, "formatString"))


# -------------------------------------------------------------------- lists
@builtin("augment", ["augment(List1,List2)", "augment(Matrix1,Matrix2)"], 2, 16, "list")
def _augment(it, a, b):
    """Lists: List2 appended to List1.  Matrices (equal row counts): Matrix2 appended as new columns."""
    if isinstance(a, CalcList) and isinstance(b, CalcList):
        return CalcList(a.items + b.items)
    if isinstance(a, CalcMatrix) and isinstance(b, CalcMatrix):
        if a.nrows != b.nrows:
            raise CalcError(240, "augment needs equal row dimensions")
        return CalcMatrix(r + s for r, s in zip(a.rows, b.rows))
    raise CalcError(50, "augment needs two lists or two matrices")


@builtin("newList", "newList(numElements)", 1, 121, "list")
def _newlist(it, n):
    """List of numElements zeros."""
    return CalcList(it.m.settle(sp.Integer(0)) for _ in range(_count_arg(it, n, "numElements")))


def _range(it, n: int, start: Any, end: Any) -> tuple[int, int]:
    """Start/End "specify a range of elements" (RG p.139/182).  Positions outside the list are a
    Dimension error; an empty or reversed range is not documented and therefore refused."""
    if start is None and end is None:
        return 1, n
    s = 1 if start is None else it.m.as_int(start, "Start")
    e = n if end is None else it.m.as_int(end, "End")
    if not (1 <= s <= n and 1 <= e <= n):
        raise CalcError(230, f"range {s}..{e} outside 1..{n}")
    if s > e:
        raise NotEmulated(f"sum/product with Start {s} > End {e} (not documented)")
    return s, e


def _fold(it, op: str, unit: int, v: Any, start: Any, end: Any) -> Any:
    def of(items):
        items = [x for x in items if x is not VOID]
        it.m.need_expr(*items)
        floaty = it.m.has_decimal(*items)
        out = it.m.fold(op, items)                       # numbers with a decimal: decimal arithmetic
        if out is None and op == "+" and any(x.has(sp.Float) for x in items):
            out = sp.Integer(unit)                       # symbolic terms with decimal coefficients
            for x in items:
                out = it.m.scalar_op("+", out, x)
            return out
        if out is None:
            out = sp.Integer(unit)
            for x in items:
                out = out + x if op == "+" else out * x
        return it.m.settle(out, any(x.has(sp.I) for x in items), floaty=floaty)

    if isinstance(v, CalcList):
        s, e = _range(it, len(v), start, end)
        return of(v.items[s - 1:e])
    if isinstance(v, CalcMatrix):
        s, e = _range(it, v.nrows, start, end)
        return CalcMatrix([[of([row[c] for row in v.rows[s - 1:e]]) for c in range(v.ncols)]])
    raise CalcError(90, "sum/product need a list or matrix")


builtin("sum", ["sum(List[,Start[,End]])", "sum(Matrix1[,Start[,End]])"], (1, 3), 182, "list",
        note="Matrix: row vector of column sums; Start/End select rows.")(
    lambda it, v, s=None, e=None: _fold(it, "+", 0, v, s, e))
builtin("product", ["product(List[,Start[,End]])", "product(Matrix1[,Start[,End]])"], (1, 3), 139, "list",
        note="Matrix: row vector of column products; Start/End select rows.")(
    lambda it, v, s=None, e=None: _fold(it, "*", 1, v, s, e))


@builtin("cumulativeSum", ["cumulativeSum(List1)", "cumulativeSum(Matrix1)"], 1, 42, "list")
def _cumsum(it, v):
    """Cumulative sums (matrix: down each column); a void element stays void and is skipped in the
    running sum (RG p.253: cumulativeSum({1,2,_,4,5}) = {1,3,_,7,12})."""
    def run(items):
        out, seen, acc, floaty = [], [], sp.Integer(0), False
        it.m.need_expr(*[x for x in items if x is not VOID])
        for x in items:
            if x is VOID:
                out.append(VOID)
                continue
            floaty = floaty or is_decimal(x)
            seen.append(x)
            acc = acc + x
            total = it.m.fold("+", seen)                 # numbers with a decimal: decimal arithmetic
            out.append(it.m.settle(acc if total is None else total, acc.has(sp.I), floaty=floaty))
        return out

    if isinstance(v, CalcList):
        return CalcList(run(v.items))
    if isinstance(v, CalcMatrix):
        cols = [run([row[c] for row in v.rows]) for c in range(v.ncols)]
        return CalcMatrix([cols[c][r] for c in range(v.ncols)] for r in range(v.nrows))
    raise CalcError(90, "cumulativeSum")


@builtin("deltaList", "deltaList(List1)", 1, 103, "list", aliases=("Δlist",))
def _deltalist(it, v):
    """Differences between consecutive elements (one element shorter)."""
    items = need_list(v, "deltaList").items
    return CalcList(it.m.scalar_op("-", b, a) for a, b in zip(items, items[1:]))


@builtin("count", "count(Value1orList1[,Value2orList2[,...]])", (1, None), 35, "list")
def _count(it, *args):
    """Number of elements in all arguments that evaluate to numeric values (RG p.35)."""
    n = 0
    for a in args:
        items = a.items if isinstance(a, CalcList) else (
            [x for row in a.rows for x in row] if isinstance(a, CalcMatrix) else [a])
        n += sum(1 for x in items if is_expr(x) and not isinstance(x, bool) and is_numeric(x) and x.is_finite)
    return it.m.settle(sp.Integer(n))


def _weights(it, data: list, freq: list | None) -> list:
    """Frequencies: whole numbers ≥ 0 ("counts the number of consecutive occurrences", RG p.112).
    The German 4.5 guide calls them weights; non-integer frequencies are therefore not emulated."""
    if freq is None:
        return [sp.Integer(1)] * len(data)
    out = []
    for f in freq:
        if it.m.as_real(f, "frequency") < 0:
            raise CalcError(260, "frequencies must be ≥ 0")
        if int_value(f) is None:
            raise NotEmulated("non-integer frequency (the English guide counts occurrences, the German "
                              "guide weights the elements)")
        out.append(f)
    return out


def _mean(it, data, freq):
    w = _weights(it, data, freq)
    n = sp.Add(*w)
    if is_zero(n):
        raise CalcError(260, "mean of an empty data set")
    return sp.Add(*[f * x for f, x in zip(w, data)]) / n


def _variance(it, data, freq, sample: bool):
    if len(data) < 2:
        raise CalcError(260, "the list must have at least two elements (RG p.179/180/199)")
    w = _weights(it, data, freq)
    n = sp.Add(*w)
    if it.m.as_real(n, "number of data points") < 2:
        raise NotEmulated("variance/standard deviation of fewer than two data points (frequency sum < 2)")
    m = sp.Add(*[f * x for f, x in zip(w, data)]) / n
    return sp.Add(*[f * (x - m) ** 2 for f, x in zip(w, data)]) / (n - 1 if sample else n)


def _median(it, data, freq):
    w = _weights(it, data, freq)
    expanded = []
    for x, f in zip(data, w):
        it.m.as_real(x, "median element")
        expanded += [x] * it.m.as_int(f, "frequency")
    if not expanded:
        raise CalcError(260, "median of an empty data set")
    expanded.sort(key=lambda x: it.m.as_real(x))
    h = len(expanded) // 2
    return expanded[h] if len(expanded) % 2 else (expanded[h - 1] + expanded[h]) / 2


def _statistic(it, name: str, fn: Callable, v: Any, freq: Any, matrix_form: bool = True) -> Any:
    def of(items, fitems):
        # void elements are ignored, together with the corresponding element of the other list (RG p.199, p.253)
        if fitems is not None:
            if len(fitems) != len(items):
                raise CalcError(240, "data list and frequency list")
            pairs = [(x, f) for x, f in zip(items, fitems) if x is not VOID and f is not VOID]
            items, fitems = [x for x, _ in pairs], [f for _, f in pairs]
        else:
            items = [x for x in items if x is not VOID]
        it.m.need_expr(*items)
        if fitems is not None:
            it.m.need_expr(*fitems)
        floaty = it.m.has_decimal(*items, *(fitems or []))
        exact = it.m.exact_items(items + (fitems or []))     # decimals: exact arithmetic, rounded once
        items, fitems = exact[:len(items)], (None if fitems is None else exact[len(items):])
        return it.m.settle(fn(it, items, fitems), floaty=floaty)

    if isinstance(v, CalcList):
        if freq is not None and not isinstance(freq, CalcList):
            raise CalcError(90, "freqList")
        return of(v.items, None if freq is None else freq.items)
    if isinstance(v, CalcMatrix):
        if not matrix_form:
            raise NotEmulated(f"{name}(Matrix): only {name}(List[,freqList]) is documented (RG p.199)")
        if freq is not None and not (isinstance(freq, CalcMatrix) and (freq.nrows, freq.ncols) == (v.nrows, v.ncols)):
            raise CalcError(240, "freqMatrix")
        return CalcMatrix([[of([row[c] for row in v.rows], None if freq is None else [row[c] for row in freq.rows])
                          for c in range(v.ncols)]])
    raise CalcError(90, "statistics functions need a list or a matrix")


for _name, _page, _fn, _matrix in (
        ("mean", 112, _mean, True), ("median", 113, _median, True),
        ("varPop", 199, lambda it, d, f: _variance(it, d, f, False), False),
        ("varSamp", 199, lambda it, d, f: _variance(it, d, f, True), True),
        ("stDevPop", 179, lambda it, d, f: sp.sqrt(_variance(it, d, f, False)), True),
        ("stDevSamp", 180, lambda it, d, f: sp.sqrt(_variance(it, d, f, True)), True)):
    builtin(_name, [f"{_name}(List[,freqList])"] + ([f"{_name}(Matrix1[,freqMatrix])"] if _matrix else []),
            (1, 2), _page, "list",
            note="Exact for exact data; void elements are ignored; frequencies must be whole numbers."
                 + (" Matrix form: column-wise, returns a row vector." if _matrix else
                    " Only the list form is documented."))(
        lambda it, v, freq=None, _fn=_fn, _name=_name, _matrix=_matrix: _statistic(it, _name, _fn, v, freq, _matrix))


@builtin("seq", "seq(Expr,Var,Low,High[,Step])", (4, 5), 160, "list", special=True)
def _seq(it, nodes):
    """Evaluates Expr for Var = Low, Low+Step, ... ≤ High; Var keeps its previous contents (RG p.160)."""
    var = it.resolve_var(nodes[1], "seq variable")
    lo, hi = it.ev(nodes[2]), it.ev(nodes[3])
    step = it.ev(nodes[4]) if len(nodes) == 5 else it.m.settle(sp.Integer(1))
    for x, what in ((lo, "Low"), (hi, "High"), (step, "Step")):
        it.m.as_real(x, f"seq {what}")
    direction = it.m.cmp(step, sp.Integer(0))
    if direction == 0:
        raise CalcError(260, "seq Step is 0")
    if direction is None:
        raise NotEmulated("seq with a Step whose sign cannot be decided")
    out, v = [], lo
    while True:
        c = it.m.cmp(v, hi)
        if c is None:
            raise NotEmulated("seq: the variable cannot be compared with High")
        if c * direction > 0:
            break
        with it.bound({var.name: v}):
            x = it.ev(nodes[0])
        if isinstance(x, (CalcList, CalcMatrix)):
            raise CalcError(510, "seq expression must not be a list or matrix")
        out.append(x)
        if len(out) > 100000:
            raise CalcError(None, "emulator: seq produces more than 100000 elements")
        v = it.m.scalar_op("+", v, step)
    return CalcList(out)


# ----------------------------------------------------------------- matrices
builtin("rowDim", "rowDim(Matrix)", 1, 156, "matrix", note="Number of rows.")(
    lambda it, m: it.m.settle(sp.Integer(need_matrix(m, "rowDim").nrows)))
builtin("colDim", "colDim(Matrix)", 1, 26, "matrix", note="Number of columns.")(
    lambda it, m: it.m.settle(sp.Integer(need_matrix(m, "colDim").ncols)))


@builtin("newMat", "newMat(numRows,numColumns)", 2, 121, "matrix")
def _newmat(it, r, c):
    """Matrix of zeros."""
    nr, nc = it.m.as_int(r, "numRows"), it.m.as_int(c, "numColumns")
    if nr < 1 or nc < 1:
        raise CalcError(260, "matrix dimensions must be ≥ 1")
    zero = it.m.settle(sp.Integer(0))
    return CalcMatrix([zero] * nc for _ in range(nr))


@builtin("identity", "identity(Integer)", 1, 89, "matrix")
def _identity(it, n):
    """Identity matrix; Integer must be positive."""
    k = it.m.as_int(n, "identity dimension")
    if k < 1:
        raise CalcError(260, "identity dimension must be a positive integer")
    one, zero = it.m.settle(sp.Integer(1)), it.m.settle(sp.Integer(0))
    return CalcMatrix([one if i == j else zero for j in range(k)] for i in range(k))


@builtin("colAugment", "colAugment(Matrix1,Matrix2)", 2, 26, "matrix")
def _colaugment(it, a, b):
    """Matrix2 appended to Matrix1 as new rows (equal column counts)."""
    a, b = need_matrix(a, "colAugment"), need_matrix(b, "colAugment")
    if a.ncols != b.ncols:
        raise CalcError(240, "colAugment needs equal column dimensions")
    return CalcMatrix(a.rows + b.rows)


@builtin("subMat", "subMat(Matrix1[,startRow][,startCol][,endRow][,endCol])", (1, 5), 181, "matrix")
def _submat(it, m, r1=None, c1=None, r2=None, c2=None):
    """Sub-matrix; defaults startRow=1, startCol=1, endRow=last row, endCol=last column."""
    m = need_matrix(m, "subMat")
    a = 1 if r1 is None else it.m.as_int(r1, "startRow")
    b = 1 if c1 is None else it.m.as_int(c1, "startCol")
    c = m.nrows if r2 is None else it.m.as_int(r2, "endRow")
    d = m.ncols if c2 is None else it.m.as_int(c2, "endCol")
    if not (1 <= a <= c <= m.nrows and 1 <= b <= d <= m.ncols):
        raise CalcError(230, f"subMat range [{a},{b}]..[{c},{d}] outside {m.nrows}x{m.ncols}")
    return CalcMatrix(row[b - 1:d] for row in m.rows[a - 1:c])


def _tolerance(it, m: CalcMatrix, tol: Any) -> float | None:
    """Zero tolerance for float matrices without symbols: Tol or 5E−14·max(dim)·rowNorm (RG p.52)."""
    cells = [x for row in m.rows for x in row]
    it.m.need_expr(*cells)
    if not all(is_numeric(x) for x in cells) or not any(x.has(sp.Float) for x in cells):
        return None
    if tol is not None:
        return it.m.as_real(tol, "Tolerance")
    row_norm = max(sum(abs(complex(sp.N(x))) for x in row) for row in m.rows)
    return 5e-14 * max(m.nrows, m.ncols) * row_norm


def _eliminate(it, m: CalcMatrix, tol: float | None, reduced: bool, unit_pivots: bool = True):
    """Gaussian elimination with partial pivoting on a numeric matrix.

    Returns (rows, number of row swaps, list of pivots).  Partial pivoting (largest
    absolute value first) reproduces the ref() example of RG p.148.  Decimal elements
    are taken with their exact decimal values (the caller settles the result with
    ``floaty``, which rounds it once), so that no binary rounding error enters.
    """
    cells = it.m.exact_items(x for row in m.rows for x in row)
    rows = [cells[i * m.ncols:(i + 1) * m.ncols] for i in range(m.nrows)]
    eps = tol or 0.0
    swaps, pivots, r = 0, [], 0
    for c in range(m.ncols):
        if r == m.nrows:
            break
        p = max(range(r, m.nrows), key=lambda i: abs(complex(sp.N(rows[i][c]))))
        size = abs(complex(sp.N(rows[p][c])))
        if size <= eps or (tol is None and rows[p][c].is_zero is not False and sp.simplify(rows[p][c]) == 0):
            for i in range(r, m.nrows):
                rows[i][c] = sp.Integer(0)
            continue
        if p != r:
            rows[r], rows[p] = rows[p], rows[r]
            swaps += 1
        piv = rows[r][c]
        pivots.append(piv)
        if unit_pivots:
            rows[r] = [sp.Integer(1) if j == c else x / piv for j, x in enumerate(rows[r])]
            piv = sp.Integer(1)
        for i in range(m.nrows):
            if i != r and (reduced or i > r) and rows[i][c] != 0:
                f = rows[i][c] / piv
                rows[i] = [sp.Integer(0) if j == c else sp.expand(x - f * y)
                           for j, (x, y) in enumerate(zip(rows[i], rows[r]))]
        r += 1
    return rows, swaps, pivots


def _numeric_matrix(m: CalcMatrix) -> bool:
    return all(is_expr(x) and is_numeric(x) for row in m.rows for x in row)


def _settle_rows(it, rows, floaty: bool = False) -> CalcMatrix:
    return CalcMatrix([it.m.settle(x, True, floaty=floaty) for x in row] for row in rows)


@builtin("det", "det(squareMatrix[,Tolerance])", (1, 2), 52, "matrix")
def _det(it, m, tol=None):
    """Determinant.  For float matrices elements below the tolerance count as zero (RG p.52)."""
    m = need_matrix(m, "det")
    if m.nrows != m.ncols:
        raise CalcError(230, "det needs a square matrix")
    t = _tolerance(it, m, tol)
    if t is None:
        return it.m.settle(sp.expand(it.m.to_sympy(m).det()), True, floaty=it.m.has_decimal(m))
    _, swaps, pivots = _eliminate(it, m, t, False, unit_pivots=False)
    if len(pivots) < m.nrows:
        return sp.Integer(0)                 # a pivot treated as zero: RG p.52 prints the result as 0
    return it.m.settle(sp.Mul(*pivots) * (-1) ** swaps, True, floaty=True)


@builtin("rref", "rref(Matrix1[,Tol])", (1, 2), 157, "matrix")
def _rref(it, m, tol=None):
    """Reduced row echelon form."""
    m = need_matrix(m, "rref")
    t = _tolerance(it, m, tol)
    if _numeric_matrix(m):
        return _settle_rows(it, _eliminate(it, m, t, True)[0], it.m.has_decimal(m))
    sm = it.m.to_sympy(m).rref(simplify=True)[0]
    return it.m.from_sympy(sm, floaty=it.m.has_decimal(m))


@builtin("ref", "ref(Matrix1[,Tol])", (1, 2), 148, "matrix")
def _ref(it, m, tol=None):
    """Row echelon form with partial pivoting; symbolic matrices are not emulated (pivot choice unknown)."""
    m = need_matrix(m, "ref")
    t = _tolerance(it, m, tol)
    if not _numeric_matrix(m):
        raise NotEmulated("ref() of a matrix with undefined variables (the pivot order is not documented)")
    return _settle_rows(it, _eliminate(it, m, t, False)[0], it.m.has_decimal(m))


@builtin("simult", ["simult(coeffMatrix,constVector[,Tol])", "simult(coeffMatrix,constMatrix[,Tol])"],
         (2, 3), 166, "matrix")
def _simult(it, a, b, tol=None):
    """Solution column(s) of coeffMatrix·X = const; coeffMatrix must be square and non-singular."""
    a, b = need_matrix(a, "coeffMatrix"), need_matrix(b, "constVector")
    if a.nrows != a.ncols:
        raise CalcError(230, "coeffMatrix must be square")
    if b.nrows != a.nrows:
        raise CalcError(240, "constVector must have as many rows as coeffMatrix")
    t = _tolerance(it, a, tol)
    if t is not None and len(_eliminate(it, a, t, False)[2]) < a.nrows:
        raise CalcError(None, "Singular matrix")
    return it.m.from_sympy(it.m.inverse(it.m.to_sympy(a)) * it.m.to_sympy(b), floaty=it.m.has_decimal(a, b))


@builtin("norm", ["norm(Matrix)", "norm(Vector)"], 1, 124, "matrix")
def _norm(it, m):
    """Frobenius norm."""
    sm = it.m.to_sympy(need_matrix(m, "norm"))
    return it.m.settle(sp.sqrt(sp.Add(*[sp.Abs(x) ** 2 for x in sm])), True, floaty=it.m.has_decimal(m))


def _vector_items(v: Any, what: str) -> tuple[list, str]:
    """Elements and shape ('list', 'row', 'col') of a list or vector argument."""
    if isinstance(v, CalcList):
        return v.items, "list"
    if isinstance(v, CalcMatrix) and v.nrows == 1:
        return v.rows[0], "row"
    if isinstance(v, CalcMatrix) and v.ncols == 1:
        return [r[0] for r in v.rows], "col"
    raise CalcError(210, f"{what} needs lists or vectors")


def _shape_back(items: list, shape: str) -> Any:
    if shape == "list":
        return CalcList(items)
    return CalcMatrix([items]) if shape == "row" else CalcMatrix([x] for x in items)


@builtin("dotP", ["dotP(List1,List2)", "dotP(Vector1,Vector2)"], 2, 58, "matrix")
def _dotp(it, a, b):
    """Dot product Σ a_i·b_i (both lists, both row vectors or both column vectors; real data)."""
    (xa, sa), (xb, sb) = _vector_items(a, "dotP"), _vector_items(b, "dotP")
    if sa != sb:
        raise CalcError(50, "dotP arguments must both be lists, row vectors or column vectors")
    if len(xa) != len(xb):
        raise CalcError(240, "dotP")
    it.m.need_expr(*xa, *xb)
    exact = it.m.exact_items(xa + xb)                    # decimals: exact arithmetic, rounded once
    return it.m.settle(sp.expand(sp.Add(*[x * y for x, y in zip(exact[:len(xa)], exact[len(xa):])])), True,
                       floaty=any(is_decimal(x) for x in xa + xb))


@builtin("crossP", ["crossP(List1,List2)", "crossP(Vector1,Vector2)"], 2, 36, "matrix")
def _crossp(it, a, b):
    """Cross product; dimension 2 or 3, two-dimensional input is padded with 0 (RG p.36)."""
    (xa, sa), (xb, sb) = _vector_items(a, "crossP"), _vector_items(b, "crossP")
    if sa != sb:
        raise CalcError(50, "crossP arguments must both be lists, row vectors or column vectors")
    if len(xa) != len(xb):
        raise CalcError(240, "crossP needs equal dimensions")
    if len(xa) not in (2, 3):
        raise CalcError(300, "crossP")             # "Expected 2 or 3-element list or matrix" (RG p.264)
    it.m.need_expr(*xa, *xb)
    (a1, a2, a3), (b1, b2, b3) = (xa + [sp.Integer(0)])[:3], (xb + [sp.Integer(0)])[:3]

    def comp(p, q, r, s):
        """p*q - r*s; decimal when a decimal takes part (RG p.36: {0.1,2.2,-5}×{1,-0.5,0} = {-2.5,-5.,-2.25})."""
        floaty = any(is_decimal(x) for x in (p, q, r, s))
        p, q, r, s = it.m.exact_items([p, q, r, s])      # decimals: exact arithmetic, rounded once
        return it.m.settle(p * q - r * s, True, floaty=floaty)

    return _shape_back([comp(a2, b3, a3, b2), comp(a3, b1, a1, b3), comp(a1, b2, a2, b1)], sa)


@builtin("unitV", "unitV(Vector1)", 1, 198, "matrix")
def _unitv(it, v):
    """Unit vector of a single-row or single-column matrix."""
    items, shape = _vector_items(need_matrix(v, "unitV"), "unitV")
    it.m.need_expr(*items)
    floaty = any(is_decimal(x) for x in items)
    items = it.m.exact_items(items)                      # decimals: exact arithmetic, rounded once
    n = sp.sqrt(sp.Add(*[sp.Abs(x) ** 2 for x in items]))
    if is_zero(n):
        raise CalcError(260, "unitV of the zero vector")
    return _shape_back([it.m.settle(x / n, True, floaty=floaty) for x in items], shape)


@builtin("trace", "trace(squareMatrix)", 1, 192, "matrix")
def _trace(it, m):
    """Sum of the main diagonal."""
    m = need_matrix(m, "trace")
    if m.nrows != m.ncols:
        raise CalcError(230, "trace needs a square matrix")
    return it.m.settle(it.m.to_sympy(m).trace(), True, floaty=it.m.has_decimal(m))


@builtin("mat►list", "mat►list(Matrix)", 1, 111, "matrix")
def _mat2list(it, m):
    """Elements row by row.  ASCII spelling: mat@>list(...)."""
    return CalcList(x for row in need_matrix(m, "mat►list").rows for x in row)


@builtin("list►mat", "list►mat(List[,elementsPerRow])", (1, 2), 104, "matrix")
def _list2mat(it, lst, per_row=None):
    """Matrix filled row by row, padded with zeros.  ASCII spelling: list@>mat(...)."""
    items = list(need_list(lst, "list►mat").items)
    if not items:
        raise CalcError(230, "list►mat of an empty list")
    n = len(items) if per_row is None else it.m.as_int(per_row, "elementsPerRow")
    if n < 1:
        raise CalcError(260, "elementsPerRow must be ≥ 1")
    while len(items) % n:
        items.append(it.m.settle(sp.Integer(0)))
    return CalcMatrix(items[i:i + n] for i in range(0, len(items), n))


# ------------------------------------------------------- modes and data types
@builtin("getMode", ["getMode(ModeNameInteger)", "getMode(0)"], 1, 85, "misc")
def _getmode(it, n):
    """Current setting integer of a mode; getMode(0) returns the list of all {mode, setting} pairs."""
    k = it.m.as_int(n, "ModeNameInteger")
    if k == 0:
        return CalcList(sp.Integer(x) for mode in sorted(DEFAULTS) for x in (mode, it.modes[mode]))
    if k not in DEFAULTS:
        raise CalcError(260, f"getMode: unknown mode integer {k}")
    return sp.Integer(it.modes[k])


@builtin("setMode", ["setMode(modeNameInteger,settingInteger)", "setMode(list)"], (1, 2), 163, "misc")
def _setmode(it, a, b=None):
    """Temporarily sets a mode and returns the previous setting; valid only within a function or
    program, the change ends with it (RG p.163-164)."""
    if it.frame.kind == "global":
        raise CalcError(550, "setMode is valid only within a function or program")
    if b is None:
        pairs = [it.m.as_int(x, "setMode list element") for x in need_list(a, "setMode(list)").items]
        if len(pairs) % 2:
            raise CalcError(260, "setMode(list) needs {mode,setting} pairs")
        todo = list(zip(pairs[::2], pairs[1::2]))
    else:
        todo = [(it.m.as_int(a, "modeNameInteger"), it.m.as_int(b, "settingInteger"))]
    for mode, setting in todo:
        check_setting(mode, setting)
    old = []
    for mode, setting in todo:
        old += [sp.Integer(mode), sp.Integer(it.modes[mode])]
        it.modes[mode] = setting
    return CalcList(old) if b is None else old[1]


def type_name(v: Any) -> str:
    """getType string of a stored value.  Documented: NUM, EXPR, LIST, MAT, FUNC, PRGM, NONE (RG p.87-88,
    p.98) and STR (not shown in the guide, universally used).  A bare undefined symbol, Booleans,
    relations, undef and void have no documented type; they get a marker that matches none of
    the real strings so that only tests against the documented strings work."""
    if isinstance(v, str):
        return "STR"
    if isinstance(v, CalcList):
        return "LIST"
    if isinstance(v, CalcMatrix):
        return "MAT"
    if isinstance(v, bool) or isinstance(v, (CalcRel, CalcLogic)) or v is VOID:
        return UNDOCUMENTED_TYPE
    if is_real_number(v):
        return "NUM"
    if isinstance(v, sp.Symbol) or v is sp.nan:
        return UNDOCUMENTED_TYPE
    return "EXPR"


@builtin("getType", "getType(var)", 1, 87, "misc", special=True)
def _gettype(it, nodes):
    """Data type of the value stored in a variable name ("NONE" if undefined)."""
    node = nodes[0]
    if not isinstance(node, P.Name):
        raise CalcError(140, "getType needs a variable name (assign the value to a Local first)")
    fr = it.frame
    if fr.kind != "global" and node.name in fr.locals:
        if node.name not in fr.vars:
            return "NONE"
        v = fr.vars[node.name]
        if isinstance(v, UserFunc):
            return "PRGM" if v.kind == "prgm" else "FUNC"
        return type_name(v)
    v = it.globals.get(node.name)
    if v is None:
        return "NONE"
    if isinstance(v, UserFunc):
        return "PRGM" if v.kind == "prgm" else "FUNC"
    return type_name(v)


@builtin("isVoid", ["isVoid(Var)", "isVoid(Expr)", "isVoid(List)"], 1, 96, "misc")
def _isvoid(it, v):
    """true for the void element _ ; element-wise on lists."""
    if isinstance(v, CalcList):
        return CalcList(x is VOID for x in v.items)
    return v is VOID


# ------------------------------------------------------------- branching
@builtin("when", "when(Condition,trueResult[,falseResult][,unknownResult])", (2, 4), 201, "cas", special=True)
def _when(it, nodes):
    """Lazy conditional.  A false condition without falseResult gives undef (RG p.201 example); an
    undecidable condition without unknownResult would stay symbolic and is not emulated."""
    c = it.ev(nodes[0])
    if c is True:
        return it.ev(nodes[1])
    if c is False:
        return it.ev(nodes[2]) if len(nodes) > 2 else sp.nan
    if len(nodes) == 4:
        return it.ev(nodes[3])
    raise NotEmulated("when() with an undecidable condition and no unknownResult (stays symbolic)")


@builtin("piecewise", "piecewise(Expr1[,Cond1[,Expr2[,Cond2[,…]]]])", (1, None), 132, "cas", special=True)
def _piecewise(it, nodes):
    """First expression whose condition is true; a trailing expression without condition is the
    "otherwise" branch; undef if nothing applies.  Undecidable conditions are not emulated."""
    i = 0
    while i < len(nodes):
        if i + 1 == len(nodes):
            return it.ev(nodes[i])
        c = it.ev(nodes[i + 1])
        if c is True:
            return it.ev(nodes[i])
        if c is not False:
            raise NotEmulated("piecewise() with an undecidable condition (stays symbolic)")
        i += 2
    return sp.nan


@builtin("ifFn", "ifFn(BooleanExpr,Value_If_true[,Value_If_false[,Value_If_unknown]])", (2, 4), 90, "cas")
def _iffn(it, cond, vt, vf=sp.nan, vu=sp.nan):
    """Element-wise selection; omitted alternatives give undef (RG p.90-91)."""
    def pick(c, a, b, u):
        return a if c is True else (b if c is False else u)

    def at(v, *pos):
        if isinstance(v, CalcList):
            return v.items[pos[0]]
        if isinstance(v, CalcMatrix):
            return v.rows[pos[0]][pos[1]]
        return v

    if isinstance(cond, CalcList):
        for v in (vt, vf, vu):
            if isinstance(v, CalcMatrix) or (isinstance(v, CalcList) and len(v) != len(cond)):
                raise CalcError(240, "ifFn arguments")
        return CalcList(pick(c, at(vt, i), at(vf, i), at(vu, i)) for i, c in enumerate(cond.items))
    if isinstance(cond, CalcMatrix):
        for v in (vt, vf, vu):
            if isinstance(v, CalcList) or (isinstance(v, CalcMatrix) and (v.nrows, v.ncols) != (cond.nrows, cond.ncols)):
                raise CalcError(240, "ifFn arguments")
        return CalcMatrix([pick(c, at(vt, r, k), at(vf, r, k), at(vu, r, k)) for k, c in enumerate(row)]
                        for r, row in enumerate(cond.rows))
    return pick(cond, vt, vf, vu)
