"""Device-style text output: ``string()``, ``format()`` and result display.

Only ``string(x)="x"`` for a plain symbol is relied on by library code and is
exact.  Everything else follows the documented examples as closely as known:

* ``string(1.2345)`` -> "1.2345", ``string(1+2)`` -> "3",
  ``string(cos(x)+√(3))`` -> "cos(x)+√(3)" (RG p.181);
* negative numbers use the calculator's negation sign U+2212 and powers of
  ten its small capital E U+F000, the imaginary unit is U+F02F (Lua Scripting
  API guide p.35-36); the constant e is printed as U+212F;
* multiplication is printed as ``*`` so that ``expr(string(v))`` parses again
  (the handheld draws a centred dot);  arcsin/arccos/arctan are printed with
  their ASCII names (RG p.255) instead of the superscript -1 glyphs;
* matrices are printed in the ``[[a,b][c,d]]`` form, lists as ``{a,b}``;
* Display Digits "Float n" (default Float 6): at most n significant digits,
  for |x|<1 fixed notation with at most n decimals (0.006886, 0.079181 and
  0.000033 for 0.0000333…, RG p.21), integral floats end with "." ("2."),
  numbers with more than n integer digits and numbers below 1 whose n
  decimals would all be 0 use scientific notation (1.E20, 4.76E-11).
  These rules are inferred from the printed examples of the guide; they are
  NOT a documented algorithm, therefore library code must not depend on
  ``string(float)`` (use ``format`` or ``round``).
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Context, Decimal
from typing import Any

import sympy as sp
from mpmath import libmp
from sympy.core.function import AppliedUndef

from .errors import NotEmulated, CalcError
from .lexer import EULER_SIGN, EXP_SIGN, IMAG_SIGN, NEG_SIGN
from .modes import DISPLAY
from .values import CalcLogic, CalcList, CalcMatrix, CalcRel, VOID

P_ADD, P_MUL, P_NEG, P_POW, P_ATOM = 1, 2, 3, 4, 5
_WIDE = Context(prec=1100)                       # quantize() of decimals up to E999

_FUNC_NAMES = {
    "log": "ln", "Abs": "abs", "asinh": "arcsinh", "acosh": "arccosh", "atanh": "arctanh",
    "re": "real", "im": "imag", "conjugate": "conj", "asin": "arcsin", "acos": "arccos", "atan": "arctan",
    "Max": "max", "Min": "min", "arg": "angle",
}
#: sympy functions that have a device spelling (the mode-neutral sin/cos/... of values.py and the
#: functions of a deSolve solution are undefined functions and always printable)
_PRINTABLE = set(_FUNC_NAMES) | {
    "exp", "sign", "floor", "ceiling", "sinh", "cosh", "tanh", "sin", "cos", "tan", "sec", "csc", "cot",
    "asec", "acsc", "acot", "sech", "csch", "coth",
}
_ASCII = {
    NEG_SIGN: "-", EXP_SIGN: "E", IMAG_SIGN: "@i", EULER_SIGN: "@e", "π": "pi", "√": "sqrt",
    "∞": "infinity", "≠": "/=", "≤": "<=", "≥": ">=",
}


def ascii_form(text: str) -> str:
    """Replace the special device characters of a result string by their ASCII spellings."""
    for k, v in _ASCII.items():
        text = text.replace(k, v)
    return text


# ------------------------------------------------------------------ numbers
def _dec(x: sp.Float | float) -> Decimal:
    """Decimal value of a number; sympy Floats keep exponents beyond the double range (up to E999)."""
    if isinstance(x, sp.Float):
        d = Decimal(libmp.to_str(x._mpf_, 20))
        if d == 0:
            return Decimal(0)
        return d.quantize(Decimal(1).scaleb(d.adjusted() - 13), rounding=ROUND_HALF_UP)   # the 14 stored digits
    return Decimal(repr(float(x)))


def _strip(s: str) -> str:
    if "." in s:
        s = s.rstrip("0")
    return s


def _sci(d: Decimal, digits: int) -> str:
    """Mantissa with at most ``digits`` significant digits + E + exponent."""
    exp = d.adjusted()
    mant = (d.scaleb(-exp)).quantize(Decimal(1).scaleb(-(digits - 1)), rounding=ROUND_HALF_UP)
    if abs(mant) >= 10:
        mant, exp = mant / 10, exp + 1
    m = _strip(format(mant, "f"))
    if "." not in m:
        m += "."
    e = (NEG_SIGN if exp < 0 else "") + str(abs(exp))
    return m + EXP_SIGN + e


def format_float(x: Any, setting: int = 7) -> str:
    """Format a real float according to a Display Digits setting (1..26)."""
    if x is sp.nan or (not isinstance(x, sp.Basic) and x != x):
        return "undef"
    if x in (sp.oo, -sp.oo, float("inf"), float("-inf")):
        return ("" if x > 0 else NEG_SIGN) + "∞"
    d = _dec(x)
    sign = NEG_SIGN if d < 0 else ""
    d = abs(d)
    if setting >= 14:                                   # Fix n
        n = setting - 14
        if d != 0 and d.adjusted() >= 12:
            return sign + _sci(d, 12)
        s = format(d.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP, context=_WIDE), "f")
        return sign + (s if "." in s else s + ".")
    n = 12 if setting == 1 else setting - 1             # Float / Float n
    if d == 0:
        return "0."
    exp = d.adjusted()
    if exp >= n:
        return sign + _sci(d, n)
    if exp < 0:
        q = d.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP)
        if q == 0:                                      # all n decimals would be 0
            return sign + _sci(d, n)
        s = format(q, "f")
    else:
        q = d.quantize(Decimal(1).scaleb(exp - n + 1), rounding=ROUND_HALF_UP)
        if q.adjusted() >= n:                           # rounding produced n+1 integer digits (999999.5)
            return sign + _sci(d, n)
        s = format(q, "f")
    s = _strip(s)
    return sign + (s if "." in s else s + ".")


def format_number(x: Decimal | float, spec: str) -> str:
    """``format(Expr, formatString)`` (RG p.74-75): F[n], S[n], E[n], G[n][c], optional radix flag Rc."""
    s = spec.strip()
    if not s or s[0].lower() not in "fseg":
        raise CalcError(260, f"format string {spec!r} (expected F, S, E or G)")
    kind, rest = s[0].lower(), s[1:]
    digits = ""
    while rest and rest[0].isdigit():
        digits, rest = digits + rest[0], rest[1:]
    if not digits:
        raise NotEmulated(f"format string {spec!r} without a digit count")
    n = int(digits)
    sep, radix = ",", "."
    if kind == "g" and rest and rest[0].lower() != "r":
        sep, rest = rest[0], rest[1:]
        if sep == ".":
            radix = ","
    if rest:
        if rest[0].lower() != "r" or len(rest) != 2:
            raise CalcError(260, f"format string {spec!r}")
        radix = rest[1]
    sign = NEG_SIGN if x < 0 else ""
    d = abs(x if isinstance(x, Decimal) else Decimal(repr(float(x))))
    q = Decimal(1).scaleb(-n)
    if kind in "fg":
        body = format(d.quantize(q, rounding=ROUND_HALF_UP, context=_WIDE), "f")
        ip, _, fp = body.partition(".")
        if kind == "g":
            groups = []
            while len(ip) > 3:
                groups.insert(0, ip[-3:])
                ip = ip[:-3]
            ip = sep.join([ip] + groups)
        return sign + ip + (radix + fp if fp else "")
    exp = d.adjusted() if d != 0 else 0
    if kind == "e":
        shift = exp % 3
        exp -= shift
        mant = d.scaleb(-exp).quantize(Decimal(1).scaleb(-(n - shift)) if n >= shift else Decimal(1),
                                       rounding=ROUND_HALF_UP)
    else:
        mant = d.scaleb(-exp).quantize(q, rounding=ROUND_HALF_UP)
        if mant >= 10:
            mant, exp = (mant / 10).quantize(q, rounding=ROUND_HALF_UP), exp + 1
    body = format(mant, "f").replace(".", radix)
    return sign + body + EXP_SIGN + (NEG_SIGN if exp < 0 else "") + str(abs(exp))


# -------------------------------------------------------------- expressions
class _Printer:
    def __init__(self, setting: int):
        self.setting = setting

    def paren(self, e: sp.Basic, min_prec: int) -> str:
        s, p = self.expr(e)
        return f"({s})" if p < min_prec else s

    def expr(self, e: sp.Basic) -> tuple[str, int]:
        if isinstance(e, sp.Symbol):
            return e.name, P_ATOM
        if isinstance(e, sp.Integer):
            return (str(e), P_ATOM) if e >= 0 else (NEG_SIGN + str(-e), P_NEG)
        if isinstance(e, sp.Rational):
            s = f"{abs(e.p)}/{e.q}"
            return (s, P_MUL) if e > 0 else (NEG_SIGN + s, P_NEG)
        if isinstance(e, sp.Float):
            s = format_float(e, self.setting)
            return s, (P_NEG if s.startswith(NEG_SIGN) else P_ATOM)
        if e is sp.pi:
            return "π", P_ATOM
        if e is sp.E:
            return EULER_SIGN, P_ATOM
        if e is sp.I:
            return IMAG_SIGN, P_ATOM
        if e is sp.oo:
            return "∞", P_ATOM
        if e is -sp.oo:
            return NEG_SIGN + "∞", P_NEG
        if e in (sp.nan, sp.zoo):
            return "undef", P_ATOM
        if e.is_Add:
            return self.add(e), P_ADD
        if e.is_Mul:
            return self.mul(e)
        if e.is_Pow:
            return self.pow(e)
        if isinstance(e, sp.exp):
            return f"{EULER_SIGN}^({self.expr(e.args[0])[0]})", P_POW
        if isinstance(e, sp.factorial):
            return self.paren(e.args[0], P_ATOM) + "!", P_POW
        if isinstance(e, sp.UnevaluatedExpr):
            return self.expr(e.args[0])
        if isinstance(e, sp.Integral):
            parts = [self.expr(e.function)[0]] + [self.expr(x)[0] for lim in e.limits for x in lim]
            return "integral(" + ",".join(parts) + ")", P_ATOM
        if isinstance(e, sp.Derivative):
            parts = [self.expr(e.expr)[0]] + [self.expr(x)[0] for v, n in e.variable_count for x in (v, sp.Integer(n))]
            return "derivative(" + ",".join(parts) + ")", P_ATOM
        if isinstance(e, sp.Sum):
            parts = [self.expr(e.function)[0]] + [self.expr(x)[0] for lim in e.limits for x in lim]
            return "sumSeq(" + ",".join(parts) + ")", P_ATOM
        if isinstance(e, (sp.Function, AppliedUndef)):
            name = e.func.__name__
            if not isinstance(e, AppliedUndef) and name not in _PRINTABLE:
                # RisingFactorial, gamma, zeta, erf, LambertW ...: text with such a name is not Basic text
                raise NotEmulated(f"the result contains {name}(), a function the calculator does not have")
            name = _FUNC_NAMES.get(name, name if isinstance(e, AppliedUndef) else name.lower())
            return name + "(" + ",".join(self.expr(a)[0] for a in e.args) + ")", P_ATOM
        raise NotEmulated(f"cannot print {type(e).__name__}: {e}")

    def add(self, e: sp.Add) -> str:
        terms = list(e.args) if all(a.is_Number for a in e.args) else e.as_ordered_terms()
        out = ""
        for i, t in enumerate(terms):
            neg = t.could_extract_minus_sign()
            body = self.paren(-t if neg else t, P_MUL if neg else P_ADD + 1 if t.is_Add else P_ADD)
            if i == 0:
                out = (NEG_SIGN if neg else "") + body
            else:
                out += ("-" if neg else "+") + body
        return out

    def mul(self, e: sp.Mul) -> tuple[str, int]:
        if all(a.is_Integer or (a.is_Pow and a.base.is_Integer and a.exp.is_Integer) for a in e.args):
            return "*".join(self.paren(a, P_MUL) for a in e.args), P_MUL    # unevaluated prime factorisation
        if e.could_extract_minus_sign():
            return NEG_SIGN + self.paren(-e, P_MUL), P_NEG
        num, den = sp.fraction(e, exact=True)
        if den != 1:
            den_s = self.paren(den, P_POW if (den.is_Mul or den.is_Add or den.is_Rational and not den.is_Integer)
                               else P_MUL)
            return self.paren(num, P_MUL) + "/" + den_s, P_MUL
        return "*".join(self.paren(f, P_MUL + (f.is_Rational and not f.is_Integer)) for f in e.as_ordered_factors()), P_MUL

    def pow(self, e: sp.Pow) -> tuple[str, int]:
        base, exp = e.as_base_exp()
        if exp == sp.Rational(1, 2):
            return f"√({self.expr(base)[0]})", P_ATOM
        if exp.is_Number and exp < 0 and not isinstance(exp, sp.Float):
            return "1/" + self.paren(sp.Pow(base, -exp), P_POW), P_MUL
        if base is sp.E:
            return f"{EULER_SIGN}^({self.expr(exp)[0]})", P_POW
        return self.paren(base, P_ATOM) + "^" + self.paren(exp, P_ATOM), P_POW


def _join_logic(v: CalcLogic, modes: dict, quote: bool) -> str:
    def part(x: Any) -> str:
        s = calc_string(x, modes, quote)
        if isinstance(x, CalcLogic) and x.op != "not" and x.op != v.op and not (v.op == "or" and x.op == "and"):
            return "(" + s + ")"
        return s

    if v.op == "not":
        return "not " + part(v.args[0])
    return f" {v.op} ".join(part(a) for a in v.args)


def calc_string(v: Any, modes: dict, quote: bool = False) -> str:
    """Text of a value as the calculator shows it; ``quote`` adds quotes around strings."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'"{v}"' if quote else v
    if v is VOID:
        return "_"
    if isinstance(v, CalcList):
        return "{" + ",".join(calc_string(x, modes, True) for x in v.items) + "}"
    if isinstance(v, CalcMatrix):
        return "[" + "".join("[" + ",".join(calc_string(x, modes, True) for x in r) + "]" for r in v.rows) + "]"
    if isinstance(v, CalcRel):
        return calc_string(v.lhs, modes, True) + v.op + calc_string(v.rhs, modes, True)
    if isinstance(v, CalcLogic):
        return _join_logic(v, modes, quote)
    if isinstance(v, sp.Basic):
        return _Printer(modes[DISPLAY]).expr(v)[0]
    raise NotEmulated(f"cannot print {type(v).__name__}")
