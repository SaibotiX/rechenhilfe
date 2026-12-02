"""Mode-aware arithmetic core.

Every value produced by the evaluator goes through :meth:`Math.settle`, which
applies the current mode settings exactly once per operation:

* Auto mode: exact rationals/radicals/pi stay exact; a decimal number in an
  operation turns the numeric parts into decimals ("decimal contagion",
  desktop software guide (SS) p.82: "including a decimal in the expression"), e.g.
  ``2.*pi -> 6.28319`` while ``0.5*x`` stays ``0.5*x``.  A result of decimal
  arithmetic stays decimal even when it is a whole number or zero
  (``2.5-2.5 -> 0.``, ``1.3*0 -> 0.``; RG p.36 crossP example, p.131).
* Approximate mode: everything numeric becomes a decimal.
* Decimal numbers: the handheld calculates in decimal floating point.  A
  decimal is a number with 14 significant decimal digits and an exponent up
  to E999 (the well-known format of the device's CAS engine; it is not stated in the
  Reference Guide, and the guard digits of the device are not reproduced).
  The emulator stores it as the nearest binary float, but never calculates
  with the binary value:

  - ``+ - * /`` and ``^`` on numbers take the exact decimal values of their
    operands and round the exact result once to 14 digits
    (``0.1+0.2-0.3 -> 0.``, ``1.001-1 -> 0.001``, ``floor(0.29*100) -> 29.``);
  - a function of a decimal is evaluated at the exact decimal argument and
    rounded to 14 digits (``fPart(100.1) -> 0.1``);
  - the decimal value of an exact constant (``approx()``, Approximate mode,
    an exact operand next to a decimal) is calculated bottom-up like a
    floating-point evaluation (:meth:`Math.decimal`): constants and function
    values are calculated from the values of their operands and combined in
    decimal arithmetic.  Inside ONE such evaluation the values carry six
    guard digits (20 digits), so that a well-conditioned expression gets its
    correctly rounded value; cancellation beyond the guard digits shows as
    on the handheld (``approx(sqrt(10^20+1)-10^10) -> 0.``), and a sum that
    is smaller than the 14th digit of its largest term is 0
    (``approx(ln(6)-ln(2)-ln(3)) -> 0.``, never noise such as 4.7E-125).
    Stored decimals always have 14 digits; there are no guard digits between
    operations (``1/3.*3`` is 0.99999999999999).

  In symbolic expressions the like terms of a sum or difference are
  collected in decimal arithmetic as well (``x+1.001-1 -> x+0.001``).  Only
  the arithmetic that sympy performs inside symbolic products and CAS
  functions (``(1.1*x)*(1.1*x)``, coefficients collected by expand()/factor())
  still uses the binary values; there is no cancellation in a product, and the
  result is rounded to 14 digits.
* Angle mode: neutral ``sin(u)`` is evaluated as ``sin(k*u)`` with
  k = 1, pi/180 or pi/200; inverse functions are divided by k (RG p.168/169).
  This also holds symbolically (derivative of sin(x) in Degree mode is
  pi/180*cos(x)).  Decimal arguments are evaluated from the exact angle, so
  that ``cos(90.)`` in Degree mode and ``cos(90°)`` in an approximate
  evaluation are exactly ``0.`` (RG p.230 example) and tan there is undef.
  ``e^(a+b*i)`` of decimals is ``e^a*(cos(b)+i*sin(b))`` with the same rule.
* Real complex format: a non-real result of an operation whose operands
  contain no ``i`` raises error 800 "Non-real result" (RG p.266; sqrt() and
  ln() raise 1100 "Non-real calculation", RG p.267 and p.104); fractional
  powers with odd denominators use the real branch, even denominators of a
  negative base are non-real (RG p.214).  Rectangular format: principal branch.
* 1/0, tan(90 degrees) etc. give ``undef`` (CAS behaviour shown RG p.184).

Comparisons (RG p.217-220): decimals are compared by their 14 digits.  Exact
constants are compared numerically; a difference that is numerically zero
counts as zero only if it can be proved to be zero, otherwise the relation
stays undecided (never a guessed true/false).
"""
from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Context, Decimal
from fractions import Fraction
from functools import lru_cache
from typing import Any

import mpmath
import sympy as sp
from mpmath import libmp
from sympy.core.function import AppliedUndef
from sympy.functions.elementary.trigonometric import InverseTrigonometricFunction, TrigonometricFunction

from .errors import NotEmulated, CalcError
from .modes import ANGLE, CALC, COMPLEX
from .values import (NEUTRAL_TRIG, REL_NEGATE, TACOS, TASIN, TATAN, TCOS, CalcLogic, CalcList, CalcMatrix, CalcRel,
                     TSIN, TTAN, VOID, int_value, is_expr, is_numeric, is_zero, map_value)

_ANGLE_FACTOR = {1: sp.Integer(1), 2: sp.pi / 180, 3: sp.pi / 200}
_TO_SYMPY = {TSIN: sp.sin, TCOS: sp.cos, TTAN: sp.tan}
_TO_SYMPY_INV = {TASIN: sp.asin, TACOS: sp.acos, TATAN: sp.atan}
_TO_NEUTRAL = {sp.sin: TSIN, sp.cos: TCOS, sp.tan: TTAN}
_TO_NEUTRAL_INV = {sp.asin: TASIN, sp.acos: TACOS, sp.atan: TATAN}
_RECIPROCAL = {sp.sec: sp.cos, sp.csc: sp.sin, sp.cot: sp.tan}
_RECIPROCAL_INV = {sp.asec: sp.acos, sp.acsc: sp.asin, sp.acot: sp.atan}

DIGITS = 14              # significant decimal digits of a stored decimal number
WORK_DIGITS = DIGITS + 6 # digits carried inside ONE evaluation of an exact constant (guard digits)
MAX_EXPONENT = 999       # largest decimal exponent
_QUARTER = {             # values at n quarter turns (n mod 4)
    TSIN: (0, 1, 0, -1), TCOS: (1, 0, -1, 0), TTAN: (0, None, 0, None),
}


class _Undef(Exception):
    """Internal: the decimal value is undef (division by zero, tan at a pole)."""


class _NoDecimal(Exception):
    """Internal: the bottom-up decimal evaluation does not cover the expression (the caller falls back)."""


def _is_const(e: sp.Basic) -> bool:
    return not e.free_symbols and not e.has(AppliedUndef)


def is_decimal(v: Any) -> bool:
    """A number (no free symbols) that contains a decimal: the operand that makes a result decimal."""
    return is_expr(v) and not isinstance(v, bool) and v.has(sp.Float) and not v.free_symbols


def is_constant(v: Any) -> bool:
    """A finite constant: no free symbols, no undef/infinity; exact trigonometric constants such as the
    mode-neutral sin(1) count (unlike :func:`values.is_numeric`)."""
    if not is_expr(v) or isinstance(v, bool) or v.free_symbols or v.has(sp.nan, sp.oo, sp.zoo):
        return False
    return all(f.func in NEUTRAL_TRIG for f in v.atoms(AppliedUndef))


# ------------------------------------------------------------ decimal numbers
_OVERFLOW = ("decimal overflow beyond 9.9999999999999E999 (the calculator reports error 830 'Overflow' or "
             "replaces the value by infinity, warning 10017)")
_ZERO = Fraction(0)
_ONE = Fraction(1)
_LOG10_2 = math.log10(2)
_WORK = 40               # working digits of the high-precision function evaluations
_WIDE_CTX = Context(prec=60)


def decimal14(f: sp.Basic) -> Decimal:
    """Public name of :func:`_decimal`: the 14-digit decimal value of a real number."""
    return _decimal(f)


def _decimal(f: sp.Basic) -> Decimal:
    """Decimal value of a real sympy number (any exponent), rounded to 14 significant digits."""
    if isinstance(f, sp.Rational):
        d = Decimal(int(f.p)) / Decimal(int(f.q))
    else:
        if not isinstance(f, sp.Float):
            f = sp.Float(f, 20)
        d = Decimal(libmp.to_str(f._mpf_, 20))
    if d == 0:
        return Decimal(0)
    return d.quantize(Decimal(1).scaleb(d.adjusted() - (DIGITS - 1)), rounding=ROUND_HALF_UP)


@lru_cache(maxsize=8192)
def _round_mpf(mpf: tuple) -> sp.Float:
    d = Decimal(libmp.to_str(mpf, 20))
    if d == 0:
        return sp.Float(0)
    d = d.quantize(Decimal(1).scaleb(d.adjusted() - (DIGITS - 1)), rounding=ROUND_HALF_UP)
    if d.adjusted() > MAX_EXPONENT:
        raise NotEmulated(_OVERFLOW)
    if d.adjusted() < -MAX_EXPONENT:
        return sp.Float(0)
    return sp.Float(str(d), 15)


def round_float(f: sp.Float) -> sp.Float:
    """A decimal as the calculator stores it: 14 significant decimal digits, exponent up to E999."""
    if f.is_finite is False or f._mpf_ == libmp.fzero or f is sp.nan:
        return f
    return _round_mpf(f._mpf_)


def round_floats(e: sp.Basic) -> sp.Basic:
    """Round every decimal inside an expression to 14 significant digits."""
    if isinstance(e, sp.Float):
        return round_float(e)
    floats = e.atoms(sp.Float)
    if not floats:
        return e
    mapping = {}
    for f in floats:
        r = round_float(f)
        if r != f:
            mapping[f] = r
    return e.xreplace(mapping) if mapping else e


@lru_cache(maxsize=8192)
def _mpf_decimal(mpf: tuple) -> Fraction:
    d = Decimal(libmp.to_str(mpf, 20))
    if d == 0:
        return _ZERO
    return Fraction(d.quantize(Decimal(1).scaleb(d.adjusted() - (DIGITS - 1)), rounding=ROUND_HALF_UP))


def float_fraction(f: sp.Float) -> Fraction:
    """The exact value of the 14-digit decimal that a Float stands for."""
    return _mpf_decimal(f._mpf_)


def float_to_rational(f: sp.Float) -> sp.Rational:
    """The exact value of the 14-digit decimal that a Float stands for (as a sympy Rational)."""
    fr = float_fraction(f)
    return sp.Rational(fr.numerator, fr.denominator)


def exact_form(e: sp.Basic) -> sp.Basic:
    """Replace the decimals of an expression by their exact 14-digit decimal values."""
    floats = e.atoms(sp.Float)
    return e.xreplace({f: float_to_rational(f) for f in floats}) if floats else e


def _at_least_power_of_ten(p: int, q: int, e: int) -> bool:
    """p/q >= 10^e for positive integers p, q."""
    return p >= q * 10 ** e if e >= 0 else p * 10 ** (-e) >= q


def round_fraction(x: Fraction, digits: int = DIGITS) -> Fraction:
    """An exact number rounded to the 14 significant digits of a decimal (or to ``digits``), with the
    range of the calculator: an overflow beyond E999 is refused, an underflow below E-999 is 0.  A tie
    is rounded away from zero, as round() and the display do (the rounding rule of the device is not
    documented)."""
    if not x:
        return _ZERO
    p, q = abs(x.numerator), x.denominator
    e = int((p.bit_length() - q.bit_length()) * _LOG10_2)       # estimate of floor(log10(p/q))
    while _at_least_power_of_ten(p, q, e + 1):
        e += 1
    while not _at_least_power_of_ten(p, q, e):
        e -= 1
    shift = digits - 1 - e
    num, den = (p * 10 ** shift, q) if shift >= 0 else (p, q * 10 ** (-shift))
    m, rem = divmod(num, den)
    if 2 * rem >= den:
        m += 1
        if m == 10 ** digits:
            e += 1
    if e > MAX_EXPONENT:
        raise NotEmulated(_OVERFLOW)
    if e < -MAX_EXPONENT:
        return _ZERO
    value = Fraction(m, 10 ** shift) if shift >= 0 else Fraction(m * 10 ** (-shift))
    return -value if x < 0 else value


@lru_cache(maxsize=8192)
def fraction_float(x: Fraction) -> sp.Float:
    """The stored form (nearest binary float) of a decimal with at most 14 significant digits."""
    if not x:
        return sp.Float(0)
    d = _WIDE_CTX.divide(Decimal(x.numerator), Decimal(x.denominator))
    return sp.Float(str(d), 15)


def _mpf_fraction(mpf: tuple) -> Fraction:
    """Exact value of an mpmath number; magnitudes far outside the decimal range are cut off (overflow is
    refused, underflow is 0) before they are expanded into huge integers."""
    sign, man, exp, bc = mpf
    if not man:
        if exp:                                              # mpmath encodes inf/nan with man == 0
            raise _NoDecimal
        return _ZERO
    magnitude = (exp + bc) * _LOG10_2
    if magnitude > MAX_EXPONENT + 3:
        raise NotEmulated(_OVERFLOW)
    if magnitude < -(MAX_EXPONENT + 3):
        return _ZERO
    value = Fraction(int(man) * 2 ** exp) if exp >= 0 else Fraction(int(man), 2 ** (-exp))
    return -value if sign else value


def _to_mpf(x: Fraction):
    return mpmath.mpf(x.numerator) / x.denominator


def _log10(x: Fraction) -> float:
    """log10 of a positive fraction (also for integers far beyond the float range, and without
    cancellation for values close to 1)."""
    if Fraction(1, 2) < x < 2:
        return math.log1p(float(x - 1)) / math.log(10)
    return math.log10(x.numerator) - math.log10(x.denominator)


def _fraction_exponent(x: Fraction) -> Fraction:
    """The fraction a decimal exponent stands for: the decimal itself, or the fraction with a denominator
    up to 1000 whose 14-digit decimal it is (0.33333333333333 is 1/3)."""
    cand = x.limit_denominator(1000)
    if cand != x and round_fraction(cand) == x:
        return cand
    return x


def exponent_fraction(b: sp.Basic) -> sp.Rational | None:
    """Reduced fraction p/q of a real exponent: a Rational itself, a terminating decimal exactly, or the
    fraction with a denominator up to 1000 whose 14-digit decimal is the given decimal (0.33333333333333
    is 1/3: Approximate mode turns the typed 1/3 into that decimal before the power is evaluated)."""
    if isinstance(b, sp.Rational):
        return b
    if isinstance(b, sp.Float) and b.is_finite:
        fr = _fraction_exponent(float_fraction(b))
        return sp.Rational(fr.numerator, fr.denominator)
    return None


def _rational(x: Fraction) -> sp.Rational:
    return sp.Rational(x.numerator, x.denominator)


def _pair_number(pair: tuple) -> sp.Basic:
    """Exact sympy number re + im*i of a pair of fractions."""
    re, im = pair
    return _rational(re) + _rational(im) * sp.I if im else _rational(re)


def _pair_value(pair: tuple) -> sp.Basic:
    """Stored decimal value of a pair (real part, imaginary part) of 14-digit decimals."""
    re, im = pair
    if not im:
        return fraction_float(re)
    if not re:
        return fraction_float(im) * sp.I
    return fraction_float(re) + fraction_float(im) * sp.I


def _cmul(a: tuple, b: tuple) -> tuple:
    if not a[1] and not b[1]:
        return a[0] * b[0], _ZERO
    return a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]


def _cdiv(a: tuple, b: tuple) -> tuple:
    if not b[0] and not b[1]:
        raise _Undef
    if not a[1] and not b[1]:
        return a[0] / b[0], _ZERO
    d = b[0] * b[0] + b[1] * b[1]
    return (a[0] * b[0] + a[1] * b[1]) / d, (a[1] * b[0] - a[0] * b[1]) / d


def _rounded(pair: tuple) -> tuple:
    """A value as a stored decimal: 14 significant digits."""
    return round_fraction(pair[0]), round_fraction(pair[1])


def _work(x: Fraction) -> Fraction:
    """An intermediate value of an evaluation: 14 digits plus guard digits."""
    return round_fraction(x, WORK_DIGITS)


def _worked(pair: tuple) -> tuple:
    return round_fraction(pair[0], WORK_DIGITS), round_fraction(pair[1], WORK_DIGITS)


_NOISE = Fraction(1, 10 ** DIGITS)


def decimal_sum(pairs: list, digits: int = DIGITS) -> tuple:
    """Sum of several values: the exact sum, rounded once.  A sum that is smaller than the 14th digit of
    its largest term is 0: no order of adding 14-digit numbers can be trusted below that digit, and
    what the guard digits of an evaluation leave of an exact zero is noise (the exact difference of
    TWO decimals is never that small, so x-y stays exact)."""
    out = []
    for i in (0, 1):
        terms = [p[i] for p in pairs]
        total = sum(terms, _ZERO)
        if total and abs(total) < _NOISE * max(abs(t) for t in terms):
            total = _ZERO
        out.append(round_fraction(total, digits))
    return out[0], out[1]


def _evalf(e: sp.Basic) -> sp.Basic:
    """sympy's own numeric evaluation (binary); used for the structure of symbolic expressions and as
    the fallback for expressions the decimal evaluation does not cover."""
    try:
        r = sp.N(e, 15)
    except (TypeError, ValueError):
        return e
    return r


def round14(x: float) -> float:
    """Round a Python float to the 14 significant digits kept by the calculator."""
    return float(f"{x:.13e}")


class Math:
    """Arithmetic, comparison and substitution under the modes of the running frame."""

    def __init__(self, interp):
        self.it = interp

    # ------------------------------------------------------------------ modes
    @property
    def k(self) -> sp.Basic:
        return _ANGLE_FACTOR[self.it.modes[ANGLE]]

    @property
    def approx(self) -> bool:
        return self.it.modes[CALC] == 2

    @property
    def real(self) -> bool:
        return self.it.modes[COMPLEX] == 1

    # ------------------------------------------------------- decimal evaluation
    # A value of the evaluation is a pair (real part, imaginary part) of fractions: 14-digit decimals,
    # or exact rational numbers that have not been rounded yet (integers, typed fractions).
    def decimal(self, e: sp.Basic, env: dict | None = None) -> sp.Basic:
        """Decimal value of a constant (neutral or sympy-form) expression, calculated bottom-up as a
        floating-point evaluation would: every constant and function value is calculated from the values
        of its operands, every arithmetic node exactly from the values of its operands and rounded once.
        Inside the evaluation the values carry guard digits (WORK_DIGITS), the result has 14 digits; a
        sum that is smaller than the 14th digit of its largest term is 0 (:func:`decimal_sum`).

        ``env`` maps symbols to their values (pairs of fractions).  Returns a decimal (or a complex
        number of two decimals), undef for a division by zero or a pole.  Raises :class:`_NoDecimal`
        for expressions this evaluation does not cover (infinities, unevaluated integrals ...)."""
        try:
            return _pair_value(_rounded(self._dec(e, env)))
        except _Undef:
            return sp.nan

    def _dec(self, e: sp.Basic, env: dict | None) -> tuple:
        if isinstance(e, sp.Float):
            if not e.is_finite:
                raise _NoDecimal
            return float_fraction(e), _ZERO
        if isinstance(e, sp.Rational):
            return Fraction(int(e.p), int(e.q)), _ZERO
        if e is sp.I:
            return _ZERO, _ONE
        if isinstance(e, sp.Symbol):
            if env is None or e not in env:
                raise _NoDecimal
            return env[e]
        if e is sp.nan:
            raise _Undef
        if e.is_Atom:
            if isinstance(e, sp.NumberSymbol):               # pi, e, ...
                return self._numeric(e)
            raise _NoDecimal                                 # infinities
        if e.is_Add:
            return decimal_sum([self._dec(a, env) for a in e.args], WORK_DIGITS)
        if e.is_Mul:
            num = den = (_ONE, _ZERO)
            for a in e.args:
                if a.is_Pow and a.exp.is_Integer and a.exp.is_negative and a.base is not sp.E:
                    den = _cmul(den, self._power_int(self._dec(a.base, env), -int(a.exp), rounded=False))
                else:
                    num = _cmul(num, self._dec(a, env))
            return _worked(_cdiv(num, den))
        if e.is_Pow:
            base, ex = e.args
            if base is sp.E:
                return self._dec_exp(self._dec(ex, env))
            b = self._dec(base, env)
            if ex.is_Integer:
                return self._power_int(b, int(ex))
            if isinstance(ex, sp.Rational):
                fraction = Fraction(int(ex.p), int(ex.q))
            elif ex.has(sp.Float) or ex.free_symbols:
                fraction = True                              # a decimal: the fraction it stands for
            else:
                fraction = None                              # exact and irrational
            return self._power(b, self._dec(ex, env), fraction)
        if isinstance(e, sp.exp):
            return self._dec_exp(self._dec(e.args[0], env))
        if isinstance(e, sp.UnevaluatedExpr):
            return self._dec(e.args[0], env)
        if isinstance(e, AppliedUndef):
            if e.func not in NEUTRAL_TRIG:
                raise _NoDecimal
            return self._dec_trig(e.func, self._dec(e.args[0], env), self.k)
        if e.func in _TO_NEUTRAL or e.func in _TO_NEUTRAL_INV:      # sympy form: radians
            f = _TO_NEUTRAL.get(e.func) or _TO_NEUTRAL_INV[e.func]
            return self._dec_trig(f, self._dec(e.args[0], env), sp.Integer(1))
        if isinstance(e, sp.sign):
            re, im = self._dec(e.args[0], env)
            if not re and not im:
                raise NotEmulated("sign(0) inside an expression (the calculator returns the unresolved "
                                  "±1, RG p.166)")
            if not im:
                return (_ONE if re > 0 else -_ONE), _ZERO
            return self._numeric(sp.sign(_pair_number((re, im))))
        if isinstance(e, sp.Function):
            args = [_pair_number(self._dec(a, env)) for a in e.args]
            try:
                value = e.func(*args)
            except (TypeError, ValueError, ZeroDivisionError, NotImplementedError):
                raise _NoDecimal from None
            return self._numeric(value)
        raise _NoDecimal

    @staticmethod
    def _numeric(value: sp.Basic) -> tuple:
        """Value (with guard digits) of an exact constant that is the result of one operation: a number
        exactly, anything else from its true value (calculated with 40 digits)."""
        if isinstance(value, sp.Rational):
            return Fraction(int(value.p), int(value.q)), _ZERO
        if value is sp.nan or value is sp.zoo:
            raise _Undef
        if value.free_symbols or value.has(sp.oo, sp.zoo, sp.nan, AppliedUndef):
            raise _NoDecimal
        try:
            v = sp.N(value, _WORK)
        except (TypeError, ValueError, ZeroDivisionError, NotImplementedError):
            raise _NoDecimal from None
        if v is sp.nan or v.has(sp.zoo):
            raise _Undef
        parts = []
        for x in v.as_real_imag():
            if isinstance(x, sp.Rational):
                parts.append(Fraction(int(x.p), int(x.q)))
            elif isinstance(x, sp.Float) and x.is_finite:
                # sympy returns a part without any significant digit (an exact zero that it cannot
                # simplify) with precision 1: that part is 0, not the rounding noise
                parts.append(_ZERO if x._prec < 20 else _mpf_fraction(x._mpf_))
            else:
                raise _NoDecimal
        re, im = parts
        if im and abs(im) < abs(re) * Fraction(1, 10 ** 25):         # rounding noise of the evaluation
            im = _ZERO
        if re and abs(re) < abs(im) * Fraction(1, 10 ** 25):
            re = _ZERO
        return _work(re), _work(im)

    @staticmethod
    def _mp_pair(z: Any) -> tuple:
        re, im = _mpf_fraction(mpmath.re(z)._mpf_), _mpf_fraction(mpmath.im(z)._mpf_)
        if im and abs(im) < abs(re) * Fraction(1, 10 ** 25):
            im = _ZERO
        if re and abs(re) < abs(im) * Fraction(1, 10 ** 25):
            re = _ZERO
        return _work(re), _work(im)

    @staticmethod
    def _real_power(base: Fraction, x: Fraction) -> Fraction:
        """base^x for a positive base (with guard digits)."""
        lg = _log10(base)
        if lg == 0:                                          # base 1
            return _ONE
        try:
            size = float(x) * lg                             # decimal exponent of the result
        except OverflowError:
            size = math.inf if (x > 0) == (lg > 0) else -math.inf
        if size > MAX_EXPONENT + 2:
            raise NotEmulated(_OVERFLOW)
        if size < -(MAX_EXPONENT + 2):
            return _ZERO
        with mpmath.workdps(_WORK):
            return _work(_mpf_fraction(mpmath.power(_to_mpf(base), _to_mpf(x))._mpf_))

    def _power_int(self, b: tuple, n: int, rounded: bool = True) -> tuple:
        """b^n for an integer n: exactly from the value of b (rounded once), numerically for exponents
        whose exact power would be too long."""
        re, im = b
        if n == 0:
            return _ONE, _ZERO
        if not re and not im:
            if n < 0:
                raise _Undef
            return _ZERO, _ZERO
        bits = max(re.numerator.bit_length(), re.denominator.bit_length(),
                   im.numerator.bit_length(), im.denominator.bit_length())
        if bits * abs(n) > 20000:
            if not im:
                mag = self._real_power(abs(re), Fraction(n))
                return (-mag if re < 0 and n % 2 else mag), _ZERO
            with mpmath.workdps(_WORK):
                return self._mp_pair(mpmath.power(mpmath.mpc(_to_mpf(re), _to_mpf(im)), n))
        if not im:
            out = (re ** abs(n), _ZERO)
        else:
            out, sq, k = (_ONE, _ZERO), b, abs(n)
            while k:
                if k & 1:
                    out = _cmul(out, sq)
                sq = _cmul(sq, sq)
                k >>= 1
        if n < 0:
            out = _cdiv((_ONE, _ZERO), out)
        return _worked(out) if rounded else out

    def _power(self, b: tuple, x: tuple, fraction: Any) -> tuple:
        """b^x of two values.  ``fraction``: the exact exponent (a Fraction), True for a decimal exponent
        (it stands for the fraction given by :func:`_fraction_exponent`) or None for an exact irrational
        exponent.  Real format: negative bases follow RG p.214 (real branch for odd denominators, error
        800 otherwise); Rectangular format: principal value."""
        (br, bi), (xr, xi) = b, x
        if not bi and not xi:
            if xr.denominator == 1 and fraction is not None:
                return self._power_int(b, int(xr))
            if not br:
                if xr > 0:
                    return _ZERO, _ZERO
                raise _Undef
            if br > 0:
                return self._real_power(br, fraction if isinstance(fraction, Fraction) else xr), _ZERO
            if self.real:
                if fraction is True:
                    fraction = _fraction_exponent(xr)
                if fraction is None or fraction.denominator % 2 == 0:
                    raise CalcError(800, f"({_pair_value(b)})^({_pair_value(x)}) is not real (complex format "
                                       "is Real)")
                mag = self._real_power(-br, fraction)
                return (mag if fraction.numerator % 2 == 0 else -mag), _ZERO
        if not br and not bi:
            if xr > 0:
                return _ZERO, _ZERO
            raise _Undef
        with mpmath.workdps(_WORK):
            base = mpmath.mpc(_to_mpf(br), _to_mpf(bi))
            return self._mp_pair(mpmath.power(base, mpmath.mpc(_to_mpf(xr), _to_mpf(xi))))

    def _dec_exp(self, z: tuple) -> tuple:
        """e^z.  A complex exponent is the polar form e^a*(cos(b)+i*sin(b)) with the radian functions of
        the decimal b (so that e^(i*pi) is -1. like sin(pi) is 0.); it is a Domain error outside Radian
        mode (RG p.59, p.65)."""
        zr, zi = z
        if zi:
            if self.k != 1:
                raise CalcError(260, "e^(complex) is valid in Radian angle mode only (RG p.59)")
            n = self._quarter_turns(_rational(zi), sp.Integer(1))
            if n is not None:                                # cos(b), sin(b) are exactly 0 or ±1
                mag = self._dec_exp((zr, _ZERO))[0]
                return mag * _QUARTER[TCOS][n % 4], mag * _QUARTER[TSIN][n % 4]
            if abs(zr) > 2400:
                raise _NoDecimal
            with mpmath.workdps(_WORK):
                return self._mp_pair(mpmath.exp(mpmath.mpc(_to_mpf(zr), _to_mpf(zi))))
        if zr > 2400:
            raise NotEmulated(_OVERFLOW)
        if zr < -2400:
            return _ZERO, _ZERO
        with mpmath.workdps(_WORK):
            return _work(_mpf_fraction(mpmath.exp(_to_mpf(zr))._mpf_)), _ZERO

    def _dec_trig(self, f: Any, a: tuple, k: sp.Basic) -> tuple:
        """Value of a neutral trig function (angle factor k) at a decimal or exact rational argument.

        The angle is taken from the exact value of the argument: Degree/Gradian arguments that are whole
        quarter turns give exactly 0, 1, -1 or undef; in Radian mode an argument that equals a multiple
        of pi/2 to the 14 digits of a decimal does the same (RG p.230: cos(90°) = 0. in an approximate
        evaluation in Radian mode; RG p.184: tan(90) = undef in Degree mode)."""
        ar, ai = a
        if ai:
            z = _pair_number(a)
            return self._numeric(_TO_SYMPY[f](z * k) if f in _TO_SYMPY else _TO_SYMPY_INV[f](z) / k)
        ax = _rational(ar)
        if f in _TO_SYMPY:
            n = self._quarter_turns(ax, k)
            if n is not None:
                v = _QUARTER[f][n % 4]
                if v is None:
                    raise _Undef
                return Fraction(v), _ZERO
            value = _TO_SYMPY[f](ax * k)
        else:
            if self.real and f in (TASIN, TACOS) and abs(ar) > 1:
                raise CalcError(800, f"{f.__name__}({fraction_float(round_fraction(ar))})")
            value = _TO_SYMPY_INV[f](ax) / k
        return self._numeric(value)

    @staticmethod
    def _quarter_turns(ax: sp.Rational, k: sp.Basic) -> int | None:
        """n if the angle ax (angle factor k) is n quarter turns, else None.  Degree/Gradian: exactly;
        Radian: to the 14 digits of a decimal (3.1415926535898 is pi)."""
        t = ax * k * 2 / sp.pi
        if k == 1:
            tf = sp.N(t, 30)
            if abs(tf) >= 10 ** 13:
                return None
            n = int(sp.floor(tf + sp.Rational(1, 2)))        # nearest multiple of pi/2 ...
            return n if _decimal(sp.N(n * sp.pi / 2, 30)) == _decimal(ax) else None    # ... to 14 digits
        return int(t) if t.is_Rational and t.is_Integer else None

    def number(self, value: Any) -> Any:
        """Decimal value of the exact result of ONE operation on decimal operands (a function called
        with the exact values of its decimal arguments): the true value, rounded to 14 digits."""
        if not is_constant(value):
            return value
        try:
            if value.has(AppliedUndef, sp.exp):
                return _pair_value(_rounded(self._dec(value, None)))
            return _pair_value(_rounded(self._numeric(value)))
        except _Undef:
            return sp.nan
        except _NoDecimal:
            return value

    def operand(self, v: sp.Basic) -> sp.Basic:
        """Exact number that a constant operand of a decimal calculation stands for: a decimal is its
        14-digit value, an exact rational (or Gaussian rational) number itself, any other exact constant
        its decimal value.  Raises :class:`_NoDecimal` / :class:`_Undef` like :meth:`_dec`."""
        if isinstance(v, sp.Rational):
            return v
        if not v.has(sp.Float):
            re, im = v.as_real_imag() if v.has(sp.I) else (v, sp.Integer(0))
            if isinstance(re, sp.Rational) and isinstance(im, sp.Rational):
                return v
        return _pair_number(_rounded(self._dec(v, None)))

    def operands(self, values: Any) -> list | None:
        """The operands of a decimal calculation as exact numbers (see :meth:`operand`), or None if one
        of them is not a finite constant or the decimal evaluation does not cover it."""
        values = list(values)
        if not all(is_constant(v) for v in values):
            return None
        try:
            return [self.operand(v) for v in values]
        except (_Undef, _NoDecimal):
            return None

    def fold(self, op: str, items: list) -> sp.Basic | None:
        """Sum ("+") or product ("*") of numbers in decimal arithmetic (:func:`decimal_sum`; a product is
        the exact product rounded once).  None if no decimal takes part or an item is not a constant."""
        if not (any(is_decimal(x) for x in items) and all(is_constant(x) for x in items)):
            return None
        try:
            pairs = [self._dec(x, None) for x in items]
            if op == "+":
                return _pair_value(decimal_sum(pairs))
            out = (_ONE, _ZERO)
            for pair in pairs:
                out = _cmul(out, pair)
            return _pair_value(_rounded(out))
        except _Undef:
            return sp.nan
        except _NoDecimal:
            return None

    def exact_items(self, items: Any) -> list:
        """For sums, products and matrix arithmetic over numbers: the items with every decimal replaced
        by its exact 14-digit value, so that sympy calculates exactly; the caller settles the result
        with ``floaty=True``, which rounds it once.  Items that are not all constants are returned
        unchanged (symbolic arithmetic keeps its decimals)."""
        items = list(items)
        if any(is_decimal(x) for x in items) and all(is_constant(x) for x in items):
            return [exact_form(x) for x in items]
        return items

    # ------------------------------------------------- neutral <-> sympy trig
    def trig_value(self, f: Any, a: sp.Basic) -> sp.Basic:
        """Decimal value of a neutral trig function at a constant argument (see :meth:`_dec_trig`)."""
        try:
            return _pair_value(_rounded(self._dec_trig(f, self._dec(a, None), self.k)))
        except _Undef:
            return sp.nan
        except _NoDecimal:
            return self._trig_value_binary(f, a)

    def _trig_value_binary(self, f: Any, a: sp.Basic) -> sp.Basic:
        """Fallback of :meth:`trig_value` for arguments the decimal evaluation does not cover (∞ ...)."""
        k = self.k
        ax = exact_form(a)
        if f in _TO_SYMPY:
            if ax.has(sp.oo):
                return sp.nan                    # sin(∞) has no value
            val = sp.N(_TO_SYMPY[f](ax * k), 20)
        else:
            if self.real and f in (TASIN, TACOS) and ax.is_extended_real and abs(sp.N(ax)) > 1:
                raise CalcError(800, f"{f.__name__}({a})")
            val = sp.N(_TO_SYMPY_INV[f](ax) / k, 20)
        if val.has(sp.zoo) or val is sp.nan:
            return sp.nan
        re, im = val.as_real_imag()
        if im == 0 or abs(im) < sp.Float(10) ** -18 * max(1, abs(re)):
            return sp.Float(re, 15)
        return sp.Float(re, 15) + sp.Float(im, 15) * sp.I

    def inn(self, e: sp.Basic) -> sp.Basic:
        """Neutral expression -> sympy expression (trig in radians, scaled by the angle mode)."""
        if not e.has(AppliedUndef):
            return e
        k = self.k

        def rep(node):
            f, a = node.func, node.args[0]
            if _is_const(a) and a.has(sp.Float) and not a.has(sp.nan, sp.zoo):
                return self.trig_value(f, a)
            if f in _TO_SYMPY:
                return _TO_SYMPY[f](self.contagion(k * a))
            if self.real and f in (TASIN, TACOS) and a.is_real and is_numeric(a) and abs(sp.N(a)) > 1:
                raise CalcError(800, f"{f.__name__}({a})")
            return _TO_SYMPY_INV[f](a) / k

        return e.replace(lambda n: isinstance(n, AppliedUndef) and n.func in NEUTRAL_TRIG, rep)

    def ext(self, e: sp.Basic) -> sp.Basic:
        """sympy expression -> neutral expression (inverse of :meth:`inn`)."""
        if not e.has(TrigonometricFunction, InverseTrigonometricFunction):
            return e
        k = self.k
        for f, g in _RECIPROCAL.items():
            e = e.replace(f, lambda a, g=g: 1 / g(a))
        for f, g in _RECIPROCAL_INV.items():
            e = e.replace(f, lambda a, g=g: g(1 / a))

        def rep(node):
            f, a = node.func, node.args[0]
            if f in _TO_NEUTRAL:
                return _TO_NEUTRAL[f](round_floats(self.contagion(a / k)))
            return k * _TO_NEUTRAL_INV[f](a)

        known = tuple(_TO_NEUTRAL) + tuple(_TO_NEUTRAL_INV)
        return e.replace(lambda n: n.func in known, rep)

    def constant(self, e: sp.Basic) -> sp.Basic:
        """Decimal value of a constant expression: :meth:`decimal`, or sympy's numeric evaluation for the
        expressions that it does not cover."""
        try:
            return self.decimal(e)
        except _NoDecimal:
            pass
        if e.has(AppliedUndef):
            def const_trig(n):
                return (isinstance(n, AppliedUndef) and n.func in NEUTRAL_TRIG and _is_const(n.args[0])
                        and not n.args[0].has(sp.nan, sp.zoo))
            e = e.replace(const_trig, lambda n: self.trig_value(n.func, n.args[0]))
        e = _evalf(e)
        return sp.Float(e) if isinstance(e, sp.Integer) else e

    def contagion(self, e: sp.Basic) -> sp.Basic:
        """Evaluate every numeric sub-expression that contains a decimal."""
        if not e.has(sp.Float) or e.is_Atom:
            return e
        if _is_const(e):
            return self.constant(e)
        args = [self.contagion(a) for a in e.args]
        if e.is_Add or e.is_Mul:
            const = [a for a in args if _is_const(a)]
            if len(const) > 1 and any(a.has(sp.Float) for a in const):
                rest = [a for a in args if not _is_const(a)]
                return e.func(self.constant(e.func(*const, evaluate=False)), *rest)
        return e.func(*args) if any(x is not y for x, y in zip(args, e.args)) else e

    def approximate(self, e: sp.Basic) -> sp.Basic:
        """Decimal evaluation of a neutral expression: a constant becomes its decimal value
        (:meth:`decimal`); in a symbolic expression the numeric parts become decimals and the symbolic
        parts stay (sin(x) stays sin(x), x^2 keeps its exponent, as in sympy's evalf)."""
        if e is sp.nan:
            return e
        if not e.free_symbols:
            return self.constant(e)
        if e.has(AppliedUndef):
            def const_trig(n):
                return (isinstance(n, AppliedUndef) and n.func in NEUTRAL_TRIG and _is_const(n.args[0])
                        and not n.args[0].has(sp.nan, sp.zoo))
            e = e.replace(const_trig, lambda n: self.trig_value(n.func, n.args[0]))
        e = _evalf(self._decimal_constants(e))
        if isinstance(e, sp.Integer):               # sympy keeps an exact 0; the calculator shows 0.
            e = sp.Float(e)
        return e

    def _decimal_constants(self, e: sp.Basic) -> sp.Basic:
        """Replace the constants that sympy's evalf would evaluate inside a symbolic expression (numeric
        coefficients and terms, bases, non-integer exponents) by their decimal values."""
        if not e.free_symbols:
            return self.constant(e) if is_constant(e) else e
        if e.is_Add or e.is_Mul:
            const = [a for a in e.args if not a.free_symbols]
            rest = [self._decimal_constants(a) for a in e.args if a.free_symbols]
            if not const:
                return e.func(*rest)
            c = const[0] if len(const) == 1 else e.func(*const, evaluate=False)
            keep = c in (sp.I, -sp.I) or (e.is_Mul and c is sp.S.NegativeOne)
            if not keep and is_constant(c):                  # evalf keeps the factor -1 and a plain ±i
                c = self.constant(c)
            return e.func(c, *rest)
        if e.is_Pow:
            base, ex = e.as_base_exp()                       # (1/3)^x is 3^(-x), as in sympy's evalf
            if base is sp.E:
                return e
            return sp.Pow(self._decimal_constants(base), ex if ex.is_Integer else self._decimal_constants(ex))
        return e

    # ----------------------------------------------------------------- settle
    def settle(self, e: Any, had_i: bool = False, approx: bool | None = None, floaty: bool = False) -> Any:
        """Normalise a (neutral) scalar under the current modes; see module docstring.

        ``floaty``: a decimal number took part in the operation, so a constant result is decimal."""
        if not is_expr(e):
            return e
        approx = self.approx if approx is None else approx
        if isinstance(e, sp.Float):
            return round_float(e)
        if floaty and not approx and not e.free_symbols and not e.has(sp.Float):
            approx = True
        if isinstance(e, sp.Integer) and not approx:
            return e
        if isinstance(e, sp.UnevaluatedExpr):
            if not approx:
                return e                    # display forms of factor(integer) / propFrac(number)
            e = e.doit()
        elif e.has(sp.UnevaluatedExpr):
            e = e.doit()
        if approx:
            e = self.approximate(e)
        e = self._clean(self.contagion(self.inn(e)))
        if e is sp.nan:
            return e
        e = self._branches(e, had_i)
        if not approx and not e.is_Number and _is_const(e) and not e.has(sp.Float) and e.is_finite:
            e = self._tidy_constant(e)
        if self.real and not had_i and (e.has(sp.I) or self._non_real_constant(e)):
            raise CalcError(800, "the result is not real (complex format is Real)")
        e = self.ext(e)
        if approx and e.has(AppliedUndef):
            e = self.contagion(_evalf(self._decimal_constants(e)))
        return round_floats(e)

    @staticmethod
    def _non_real_constant(e: sp.Basic) -> bool:
        """Exact constants that are not real although they contain no explicit i (arccosh(1/2) ...)."""
        if e.is_Number or e.free_symbols or e.has(sp.Float) or e.has(AppliedUndef):
            return False
        return e.is_extended_real is False and e.is_finite is not False

    def _branches(self, e: sp.Basic, had_i: bool) -> sp.Basic:
        """Fractional powers of negative numbers that sympy left unevaluated ((-1)^(1/3), (-2)^(3/4)):
        Real format - odd denominator: real branch, even denominator: non-real (error 800);
        Rectangular format - principal value in rectangular form (RG p.214)."""
        pows = [p for p in e.atoms(sp.Pow)
                if p.base.is_number and p.base.is_negative and p.exp.is_Rational and not p.exp.is_Integer]
        if not pows:
            return e
        mapping = {}
        for p in pows:
            if self.real and p.exp.q % 2 == 1:
                mapping[p] = sp.Integer(-1) ** p.exp.p * sp.Pow(-p.base, p.exp)
            elif self.real and not had_i:
                raise CalcError(800, f"{p.base}^({p.exp}) is not real (complex format is Real)")
            else:
                mapping[p] = sp.expand_complex(p)
        return e.xreplace(mapping)

    @staticmethod
    def _tidy_constant(e: sp.Basic) -> sp.Basic:
        """Exact constants: (1+√2)^2-3-2√2 -> 0 and complex constants in rectangular form a+b·i."""
        x = sp.expand(e)
        if x.is_Number or (not e.has(sp.I) and sp.count_ops(x) <= 3 * sp.count_ops(e) + 6):
            return x
        if e.has(sp.I):
            x = sp.expand_complex(e)
            if not x.has(sp.re, sp.im, sp.arg, sp.atan2, sp.Abs):
                return x
        return e

    @staticmethod
    def _clean(e: sp.Basic) -> sp.Basic:
        if e.has(sp.zoo) or e.has(sp.AccumBounds) or e.has(sp.nan):
            return sp.nan
        return e

    def settle_value(self, v: Any, had_i: bool = False, approx: bool | None = None) -> Any:
        """:meth:`settle` for every scalar of a list/matrix; relations are re-decided."""
        if is_expr(v):
            return self.settle(v, had_i, approx)
        if isinstance(v, (CalcList, CalcMatrix)):
            return map_value(v, lambda x: self.settle_value(x, had_i, approx))
        if isinstance(v, CalcRel):
            return self.compare(v.op, self.settle_value(v.lhs, had_i, approx), self.settle_value(v.rhs, had_i, approx))
        if isinstance(v, CalcLogic):
            args = [self.settle_value(a, had_i, approx) for a in v.args]
            if v.op == "not":
                return self.lnot(args[0])
            out = args[0]
            for a in args[1:]:
                out = self.logic(v.op, out, a)
            return out
        return v

    # ------------------------------------------------------------- arithmetic
    @staticmethod
    def need_expr(*vals: Any) -> None:
        for v in vals:
            if isinstance(v, (CalcRel, CalcLogic)):
                raise NotEmulated("arithmetic or a function applied to an equation/Boolean expression (the "
                                  "calculator works on both sides; not emulated)")
            if v is VOID:
                raise NotEmulated("this operation with a void element _ (RG p.253)")
            if isinstance(v, bool) or not is_expr(v):
                kind = "a string" if isinstance(v, str) else type(v).__name__
                raise CalcError(210, f"arithmetic needs numbers or expressions, got {kind}")

    def scalar_op(self, op: str, a: Any, b: Any) -> Any:
        if a is VOID or b is VOID:
            return VOID                          # "a void input will produce a void result" (RG p.253)
        self.need_expr(a, b)
        had_i = a.has(sp.I) or b.has(sp.I)
        floaty = is_decimal(a) or is_decimal(b)
        if floaty or self.approx:
            r = self.decimal_op(op, a, b)
            if r is not None:
                return self.settle(r, had_i, floaty=True)
        r = self.symbolic_sum(op, a, b) if op in "+-" and (a.has(sp.Float) or b.has(sp.Float)) else None
        if r is not None:
            pass
        elif op == "+":
            r = a + b
        elif op == "-":
            r = a - b
        elif op == "*":
            r = a * b
        elif op == "/":
            r = sp.nan if is_zero(b) else a / b      # x/0 is undef (sympy raises for float/float)
        else:
            r = self.power(a, b)
        return self.settle(r, had_i, floaty=floaty)

    @staticmethod
    def symbolic_sum(op: str, a: sp.Basic, b: sp.Basic) -> sp.Basic | None:
        """a + b / a - b for symbolic operands with decimal coefficients: like terms are collected with
        decimal arithmetic (x+1.001-1 -> x+0.001, 1.001*x-x -> 0.001*x) instead of sympy's binary
        floats.  None if the operands have another shape (the caller lets sympy add)."""
        if a.has(sp.nan, sp.oo, sp.zoo) or b.has(sp.nan, sp.oo, sp.zoo):
            return None
        da, db = a.as_coefficients_dict(), b.as_coefficients_dict()
        terms = []
        for m in list(da) + [m for m in db if m not in da]:
            x, y = da.get(m, sp.S.Zero), db.get(m, sp.S.Zero)
            if not all(isinstance(c, (sp.Rational, sp.Float)) and c.is_finite for c in (x, y)):
                return None
            if op == "-":
                y = -y
            if isinstance(x, sp.Float) or isinstance(y, sp.Float):
                fx, fy = (float_fraction(c) if isinstance(c, sp.Float) else Fraction(int(c.p), int(c.q))
                          for c in (x, y))
                c = fraction_float(round_fraction(fx + fy))
            else:
                c = x + y
            terms.append(c * m)
        return sp.Add(*terms)

    @staticmethod
    def _plain_number(v: sp.Basic) -> tuple | None:
        """Value of a decimal, a rational number or a complex number made of them; None for anything else
        (an exact irrational constant such as pi/180)."""
        if isinstance(v, sp.Float):
            return (float_fraction(v), _ZERO) if v.is_finite else None
        if isinstance(v, sp.Rational):
            return Fraction(int(v.p), int(v.q)), _ZERO
        if v.has(sp.I) and v.is_number and not v.has(AppliedUndef):
            parts = []
            for x in v.as_real_imag():
                if isinstance(x, sp.Float) and x.is_finite:
                    parts.append(float_fraction(x))
                elif isinstance(x, sp.Rational):
                    parts.append(Fraction(int(x.p), int(x.q)))
                else:
                    return None
            return parts[0], parts[1]
        return None

    def decimal_op(self, op: str, a: sp.Basic, b: sp.Basic) -> sp.Basic | None:
        """a op b in decimal arithmetic.  Two numbers: the exact result of their decimal values, rounded
        once to 14 digits.  With an exact irrational operand the numeric factors are first combined exactly,
        as the CAS does ((pi/180)*180. is 1.*pi, so that 180° is pi to all 14 digits), then the constant is
        evaluated bottom-up (:meth:`decimal`).  None if an operand is not a finite constant (symbolic
        arithmetic, infinities) - the caller then lets sympy calculate."""
        if not (is_constant(a) and is_constant(b)):
            return None
        try:
            if op == "^":
                if a is sp.E:                                # e^x is the exponential function (RG p.59)
                    return _pair_value(_rounded(self._dec_exp(self._dec(b, None))))
                x, y = self._dec(a, None), self._dec(b, None)
                if not x[0] and not x[1] and not y[0] and not y[1]:
                    return sp.nan                            # 0^0
                if isinstance(b, sp.Rational):
                    fraction = Fraction(int(b.p), int(b.q))
                else:
                    fraction = True if b.has(sp.Float) else None
                return _pair_value(_rounded(self._power(x, y, fraction)))
            x, y = self._plain_number(a), self._plain_number(b)
            if x is None or y is None:
                a, b = exact_form(a), exact_form(b)
                if op == "/" and b.is_zero:
                    return sp.nan
                r = a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b
                return _pair_value(_rounded(self._dec(r, None)))
            if op == "+":
                r = (x[0] + y[0], x[1] + y[1])
            elif op == "-":
                r = (x[0] - y[0], x[1] - y[1])
            elif op == "*":
                r = _cmul(x, y)
            else:
                r = _cdiv(x, y)
            return _pair_value(_rounded(r))
        except _Undef:
            return sp.nan
        except _NoDecimal:
            return None

    def power(self, a: sp.Basic, b: sp.Basic) -> sp.Basic:
        """a^b: real branch for odd roots of negative numbers in Real format, non-real result for even
        roots (RG p.214); 1^∞ and 1^undef are 1 (warning 10015, RG p.271); e^(complex) is a Domain
        error outside Radian mode (RG p.59)."""
        if a is sp.S.One and (b is sp.nan or b in (sp.oo, -sp.oo)):
            return sp.S.One
        if a is sp.E and self.it.modes[ANGLE] != 1 and b.has(sp.I):
            raise CalcError(260, "e^(complex) is valid in Radian angle mode only (RG p.59)")
        if is_numeric(a) and is_numeric(b):
            if a.is_zero and b.is_zero:
                return sp.nan
            if self.real and a.is_extended_real and a.is_negative and a.is_finite and int_value(b) is None:
                fr = exponent_fraction(b)
                if fr is None and b.is_extended_real:        # irrational exponent: no real value
                    raise CalcError(800, f"({a})^({b}) is not real (complex format is Real)")
                if fr is not None and not fr.is_Integer:
                    if fr.q % 2 == 0:
                        raise CalcError(800, f"({a})^({b}) is not real (complex format is Real)")
                    r = sp.Integer(-1) ** fr.p * sp.Pow(-a, fr)
                    return self.constant(r) if isinstance(b, sp.Float) else r
        if isinstance(b, sp.Float) and int_value(b) is not None and not is_numeric(a):
            b = sp.Integer(int_value(b))
        return sp.Pow(a, b)

    def neg(self, a: Any) -> Any:
        if isinstance(a, (CalcList, CalcMatrix)):
            return map_value(a, self.neg)
        if a is VOID:
            return VOID
        self.need_expr(a)
        return self.settle(-a, a.has(sp.I))

    def binary(self, op: str, a: Any, b: Any) -> Any:
        """Arithmetic operator on scalars, lists (element-wise) and matrices (RG p.211-216)."""
        la, lb = isinstance(a, CalcList), isinstance(b, CalcList)
        ma, mb = isinstance(a, CalcMatrix), isinstance(b, CalcMatrix)
        if (la or lb) and (ma or mb):
            raise CalcError(210, "a list cannot be combined with a matrix")
        if la or lb:
            if op.startswith("."):
                raise NotEmulated("dot operators are documented for matrices only")
            if la and lb:
                if len(a) != len(b):
                    raise CalcError(240, f"lists of dimension {len(a)} and {len(b)}")
                return CalcList(self.scalar_op(op, x, y) for x, y in zip(a, b))
            if la:
                return CalcList(self.scalar_op(op, x, b) for x in a)
            return CalcList(self.scalar_op(op, a, y) for y in b)
        if ma or mb:
            return self.matrix_op(op, a, b)
        if op.startswith("."):
            raise CalcError(100, f"operator {op}")
        return self.scalar_op(op, a, b)

    def matrix_op(self, op: str, a: Any, b: Any) -> CalcMatrix:
        ma, mb = isinstance(a, CalcMatrix), isinstance(b, CalcMatrix)
        base = op[-1]
        if op.startswith("."):
            if ma and mb:
                self._same_dims(a, b)
                return CalcMatrix([self.scalar_op(base, x, y) for x, y in zip(r, s)] for r, s in zip(a.rows, b.rows))
            if ma:
                return CalcMatrix([self.scalar_op(base, x, b) for x in r] for r in a.rows)
            return CalcMatrix([self.scalar_op(base, a, y) for y in r] for r in b.rows)
        if base in "+-":
            if ma and mb:
                self._same_dims(a, b)
                return CalcMatrix([self.scalar_op(base, x, y) for x, y in zip(r, s)] for r, s in zip(a.rows, b.rows))
            m, s = (a, b) if ma else (b, a)
            if m.nrows != m.ncols:
                raise CalcError(230, "scalar +/- matrix needs a square matrix (the scalar acts on the diagonal)")
            rows = []
            for i, row in enumerate(m.rows):
                new = []
                for j, x in enumerate(row):
                    if i == j:
                        new.append(self.scalar_op(base, x, s) if ma else self.scalar_op(base, s, x))
                    else:
                        new.append(x if ma or base == "+" else self.neg(x))
                rows.append(new)
            return CalcMatrix(rows)
        if base == "*":
            if ma and mb:
                if a.ncols != b.nrows:
                    raise CalcError(240, f"matrix product {a.nrows}x{a.ncols} * {b.nrows}x{b.ncols}")
                return self.matrix_product(a, b)
            m, s = (a, b) if ma else (b, a)
            return CalcMatrix([self.scalar_op("*", x, s) for x in r] for r in m.rows)
        if base == "/":
            if ma and not mb:
                return CalcMatrix([self.scalar_op("/", x, b) for x in r] for r in a.rows)
            raise CalcError(210, "division by a matrix is not defined (use ^(-1))")
        if ma and not mb:
            return self.matrix_power(a, b)
        raise CalcError(210, "the exponent of ^ cannot be a matrix (use .^)")

    def matrix_product(self, a: CalcMatrix, b: CalcMatrix) -> CalcMatrix:
        """Row-by-column product; an element is decimal when a decimal took part in its sum."""
        for m in (a, b):
            for row in m.rows:
                self.need_expr(*row)
        cols = [[row[j] for row in b.rows] for j in range(b.ncols)]
        out = []
        for row in a.rows:
            new = []
            for col in cols:
                exact = self.exact_items(row + col)      # decimals: exact products, rounded once
                value = sp.Add(*[x * y for x, y in zip(exact[:len(row)], exact[len(row):])])
                if value.free_symbols and value.is_rational_function():
                    value = sp.cancel(value)
                new.append(self.settle(value, any(x.has(sp.I) for x in row + col),
                                       floaty=any(is_decimal(x) for x in row + col)))
            out.append(new)
        return CalcMatrix(out)

    def matrix_power(self, m: CalcMatrix, n: Any) -> CalcMatrix:
        """squareMatrix ^ integer; negative powers use the inverse (RG p.214)."""
        if m.nrows != m.ncols:
            raise CalcError(230, "matrix power needs a square matrix")
        p = self.as_int(n, "matrix exponent")
        sm = self.to_sympy(m)
        if p < 0:
            sm = self.inverse(sm)
            p = -p
        return self.from_sympy(sm ** p, floaty=self.has_decimal(m))

    def inverse(self, sm: sp.Matrix) -> sp.Matrix:
        det = sm.det()
        if is_zero(det) or (det.free_symbols and sp.simplify(det) == 0):
            raise CalcError(None, "Singular matrix")
        return sm.inv()

    @staticmethod
    def has_decimal(*values: Any) -> bool:
        """True if a decimal number is among the elements of the given lists/matrices/scalars."""
        for v in values:
            items = v.items if isinstance(v, CalcList) else (
                [x for row in v.rows for x in row] if isinstance(v, CalcMatrix) else [v])
            if any(is_decimal(x) for x in items):
                return True
        return False

    @staticmethod
    def _same_dims(a: CalcMatrix, b: CalcMatrix) -> None:
        if (a.nrows, a.ncols) != (b.nrows, b.ncols):
            raise CalcError(240, f"matrices {a.nrows}x{a.ncols} and {b.nrows}x{b.ncols}")

    def to_sympy(self, m: CalcMatrix) -> sp.Matrix:
        """sympy matrix for exact matrix arithmetic.  The decimals of a numeric matrix are replaced by
        their exact values (the caller settles the result with ``floaty``, which rounds it once)."""
        for row in m.rows:
            self.need_expr(*row)
        cells = self.exact_items(x for row in m.rows for x in row)
        return sp.Matrix(m.nrows, m.ncols, cells)

    def from_sympy(self, sm: sp.Matrix, floaty: bool = False) -> CalcMatrix:
        had_i = sm.has(sp.I)
        return CalcMatrix([self.settle(sp.cancel(x) if x.free_symbols and x.is_rational_function() else x, had_i,
                                     floaty=floaty)
                         for x in sm.row(i)] for i in range(sm.rows))

    # ------------------------------------------------------------- numerics
    def as_int(self, v: Any, what: str = "argument") -> int:
        """Integer value of an Integer or an integral Float (Approximate mode turns 3 into 3.)."""
        k = int_value(v)
        if k is None:
            raise CalcError(260, f"{what} must be an integer, got {v}")
        return k

    def as_real(self, v: Any, what: str = "argument") -> float:
        if is_expr(v) and not isinstance(v, bool):
            if v in (sp.oo, -sp.oo):
                return float(v)
            if is_numeric(v):
                z = complex(sp.N(v, 17))
                if z.imag == 0:
                    return z.real
        raise CalcError(260, f"{what} must be a real number, got {v}")

    def decide(self, d: sp.Basic) -> int | None:
        """Sign of an exact constant d (sympy form): 0, 1, -1, 2 for a non-zero number that is not real,
        or None if it cannot be decided.  A value that is numerically zero counts as zero only if it
        can be proved to be zero; "returns false if Expr1 is determined to not be equal to Expr2 ...
        anything else returns a simplified form of the equation" (RG p.217)."""
        if d.is_zero:
            return 0
        if d.is_positive:
            return 1
        if d.is_negative:
            return -1
        try:
            f = sp.N(d, 40)
            re, im = f.as_real_imag()
            if not (re.is_Number and im.is_Number and re.is_finite and im.is_finite):
                return None
            # a part without significant digits is numerically zero (sympy returns it with precision 1)
            scale = max([1] + [abs(sp.N(t, 15)) for t in sp.Add.make_args(d) if is_numeric(t)])
            tiny = sp.Float(10) ** -90 * scale

            def no_digits(x: sp.Basic) -> bool:
                return (isinstance(x, sp.Float) and x._prec < 20) or abs(x) <= tiny
            re_zero, im_zero = no_digits(re), no_digits(im)
        except (TypeError, ValueError, AttributeError, NotImplementedError, ZeroDivisionError):
            return None
        if not im_zero:
            return 2
        if not re_zero:
            return 1 if re > 0 else -1
        for prove in (sp.simplify, lambda x: 0 if x.equals(0) is True else x):
            try:
                if prove(d) == 0:
                    return 0
            except (TypeError, ValueError, AttributeError, NotImplementedError, RecursionError,
                    ZeroDivisionError, sp.PolynomialError):
                continue
        return None

    def cmp(self, a: sp.Basic, b: sp.Basic) -> int | None:
        """-1/0/1 for two real constants, None if they cannot be ordered."""
        inf = (sp.oo, -sp.oo)
        if a in inf or b in inf:
            if not (is_numeric(a) and is_numeric(b)):
                return None
            if a == b:
                return 0
            other = b if a in inf else a
            if other not in inf and (other.is_extended_real is not True or other.has(sp.oo)):
                return None
            hi = a == sp.oo or b == -sp.oo
            return 1 if hi else -1
        if not (is_constant(a) and is_constant(b)):
            return None
        if a == b:
            return 0
        if a.is_real is False or b.is_real is False or a.has(sp.I) or b.has(sp.I):
            return None
        if a.has(sp.Float) or b.has(sp.Float):               # decimals are compared by their 14 digits
            try:
                x, y = _rounded(self._dec(a, None)), _rounded(self._dec(b, None))
            except (_Undef, _NoDecimal):
                return None
            if x[1] or y[1]:
                return None
            return (x[0] > y[0]) - (x[0] < y[0])
        c = self.decide(self.inn(a - b))
        return c if c in (-1, 0, 1) else None

    def equal(self, a: sp.Basic, b: sp.Basic) -> bool | None:
        """Decide a = b for two scalars: True, False or None (cannot be decided)."""
        if a is sp.nan or b is sp.nan:
            return None
        if a == b:
            return True
        if is_numeric(a) and is_numeric(b) and (a.has(sp.oo) or b.has(sp.oo)):
            c = self.cmp(a, b)
            return c == 0 if c is not None else False
        if is_constant(a) and is_constant(b):
            if a.has(sp.Float) or b.has(sp.Float):           # decimals are compared by their 14 digits
                try:
                    return _rounded(self._dec(a, None)) == _rounded(self._dec(b, None))
                except _Undef:
                    return None
                except _NoDecimal:
                    pass
            else:
                c = self.decide(self.inn(a - b))
                return None if c is None else c == 0
        try:
            d = sp.expand(self.inn(a - b))
            if d != 0 and d.free_symbols:
                d = sp.simplify(d)
        except (TypeError, ValueError, NotImplementedError, RecursionError):
            return None
        if d == 0:
            return True
        if is_numeric(d) and d.is_finite:
            if d.has(sp.Float):
                return abs(complex(sp.N(d))) < 1e-13
            c = self.decide(d)
            return None if c is None else c == 0
        return None

    # ------------------------------------------------------------ comparison
    def compare(self, op: str, a: Any, b: Any) -> Any:
        """Relational operator; lists/matrices compare element by element (RG p.217-220)."""
        la, lb = isinstance(a, CalcList), isinstance(b, CalcList)
        ma, mb = isinstance(a, CalcMatrix), isinstance(b, CalcMatrix)
        if (la or lb) and (ma or mb):
            raise CalcError(210, "a list cannot be compared with a matrix")
        if la and lb:
            if len(a) != len(b):
                raise CalcError(240, f"lists of dimension {len(a)} and {len(b)}")
            return CalcList(self.compare(op, x, y) for x, y in zip(a, b))
        if la:
            return CalcList(self.compare(op, x, b) for x in a)
        if lb:
            return CalcList(self.compare(op, a, y) for y in b)
        if ma and mb:
            self._same_dims(a, b)
            return CalcMatrix([self.compare(op, x, y) for x, y in zip(r, s)] for r, s in zip(a.rows, b.rows))
        if ma:
            return CalcMatrix([self.compare(op, x, b) for x in r] for r in a.rows)
        if mb:
            return CalcMatrix([self.compare(op, a, y) for y in r] for r in b.rows)
        return self._compare_scalar(op, a, b)

    def _compare_scalar(self, op: str, a: Any, b: Any) -> Any:
        if a is VOID or b is VOID:
            return VOID                          # void input, void result (RG p.253)
        if isinstance(a, str) and isinstance(b, str):
            if op in ("=", "≠"):
                return (a == b) == (op == "=")
            raise NotEmulated("ordering comparison of strings")
        if isinstance(a, bool) and isinstance(b, bool):
            if op in ("=", "≠"):
                return (a == b) == (op == "=")
            raise NotEmulated("ordering comparison of Boolean values")
        if isinstance(a, bool) or isinstance(b, bool) or not (is_expr(a) and is_expr(b)):
            return CalcRel(op, a, b)          # different data types: neither true nor false (RG p.91 ifFn example)
        if op in ("=", "≠"):
            eq = self.equal(a, b)
            return CalcRel(op, a, b) if eq is None else (eq == (op == "="))
        c = self.cmp(a, b)
        if c is None and (a.free_symbols or b.free_symbols) and a is not sp.nan and b is not sp.nan:
            try:
                d = sp.simplify(self.inn(a - b))
            except (TypeError, ValueError, NotImplementedError, RecursionError):
                d = None
            if d is not None and is_numeric(d) and d.is_real:
                c = self.cmp(d, sp.Integer(0))
        if c is None:
            return CalcRel(op, a, b)
        return {"<": c < 0, "≤": c <= 0, ">": c > 0, "≥": c >= 0}[op]

    # ----------------------------------------------------------------- logic
    def lnot(self, a: Any) -> Any:
        if isinstance(a, (CalcList, CalcMatrix)):
            return map_value(a, self.lnot)
        if isinstance(a, bool):
            return not a
        if isinstance(a, CalcRel):
            return CalcRel(REL_NEGATE[a.op], a.lhs, a.rhs)
        if isinstance(a, CalcLogic):
            if a.op == "not":
                return a.args[0]
            if a.op in ("and", "or"):
                out = None
                for x in a.args:
                    nx = self.lnot(x)
                    out = nx if out is None else self.logic("or" if a.op == "and" else "and", out, nx)
                return out
            return CalcLogic("not", [a])
        if isinstance(a, sp.Integer):
            raise NotEmulated("bitwise not on integers")
        raise CalcError(60, "not")

    def logic(self, op: str, a: Any, b: Any) -> Any:
        """and / or / xor / nor / nand / => / <=> on Boolean values (RG p.9, 119, 123, 129, 202, 221)."""
        if isinstance(a, CalcList) or isinstance(b, CalcList):
            if isinstance(a, CalcList) and isinstance(b, CalcList):
                if len(a) != len(b):
                    raise CalcError(240, "Boolean lists of different dimension")
                return CalcList(self.logic(op, x, y) for x, y in zip(a, b))
            raise CalcError(50, f"{op} needs two lists or two Boolean values")
        for v in (a, b):
            if isinstance(v, sp.Integer):
                raise NotEmulated(f"bitwise '{op}' on integers")
            if not isinstance(v, (bool, CalcRel, CalcLogic)):
                raise CalcError(60, f"operand of {op}")
        if op == "nor":
            return self.lnot(self.logic("or", a, b))
        if op == "nand":
            return self.lnot(self.logic("and", a, b))
        if op == "=>":
            return self.logic("or", self.lnot(a), b)
        if op == "<=>":
            return self.lnot(self.logic("xor", a, b))
        if op == "xor":
            if isinstance(a, bool) and isinstance(b, bool):
                return a != b
            return CalcLogic("xor", [a, b])
        neutral = op == "and"                  # True is neutral for and, False for or
        if a is (not neutral) or b is (not neutral):
            return not neutral
        if a is neutral:
            return b
        if b is neutral:
            return a
        args = (a.args if isinstance(a, CalcLogic) and a.op == op else [a]) + (
            b.args if isinstance(b, CalcLogic) and b.op == op else [b])
        return CalcLogic(op, args)

    # ---------------------------------------------------------- substitution
    def subst(self, v: Any, mapping: dict) -> Any:
        """Replace symbols by values and re-evaluate under the current modes."""
        def one(e: Any) -> Any:
            if not is_expr(e) or not (e.free_symbols & mapping.keys()):
                return e
            used = {s: mapping[s] for s in e.free_symbols & mapping.keys()}
            for s, val in used.items():
                if not is_expr(val) or isinstance(val, bool):
                    raise CalcError(210, f"symbol '{s}' in an expression is replaced by a non-scalar value "
                                       f"(variable capture by a variable named '{s}'?)")
            had_i = e.has(sp.I) or any(x.has(sp.I) for x in used.values())
            return self.settle(self.rebuild(e, used), had_i, floaty=any(is_decimal(x) for x in used.values()))

        if isinstance(v, (CalcRel, CalcLogic)):
            # every side was settled by one(); a side that contains i is complex input (RG p.38)
            return self.settle_value(map_value(v, one), True)
        return map_value(v, one)

    def rebuild(self, e: sp.Basic, mapping: dict) -> sp.Basic:
        """xreplace that routes powers through :meth:`power` (real branch in Real mode) and never lets
        sympy evaluate sign(0) (the calculator answers ±1, RG p.166)."""
        if e.has(sp.sign):
            for node in e.atoms(sp.sign):
                inner = node.args[0].xreplace(mapping)
                if inner.is_zero or (isinstance(inner, sp.Float) and inner == 0):
                    raise NotEmulated("sign(0) inside an expression (the calculator returns the unresolved "
                                      "±1, RG p.166)")
        if (e.free_symbols <= mapping.keys() and any(is_decimal(v) for v in mapping.values())
                and all(is_constant(v) for v in mapping.values())):
            # every variable gets a number and one of them is a decimal: the value is calculated in
            # decimal arithmetic from the exact decimal values (never with sympy's binary floats)
            try:
                env = {s: self._dec(v, None) for s, v in mapping.items() if s in e.free_symbols}
                value = self.decimal(e, env)
                if value is not sp.nan:
                    return value
            except (_Undef, _NoDecimal):
                pass
        if not (self.real and any(not p.exp.is_Integer and (p.exp.is_Rational or p.exp.is_Float)
                                  for p in e.atoms(sp.Pow))):
            return e.xreplace(mapping)

        def rec(n: sp.Basic) -> sp.Basic:
            if n in mapping:
                return mapping[n]
            if n.is_Atom:
                return n
            args = [rec(a) for a in n.args]
            return self.power(*args) if n.is_Pow else n.func(*args)

        return rec(e)

    _rebuild = rebuild
