#!/usr/bin/env python3
"""Expected values for tests/vectors/p02_algebra.json (package P02 algebra: powers, logarithms,
quadratic equations + checkers).

Run:  python tests/vectors/p02_algebra_expected.py      -> rewrites p02_algebra.json next to this file.

Every expected value is computed HERE, independently of the Basic sources and of the emulator:
* numbers from the usual textbook formulas with plain Python / fractions / mpmath (30 digits),
* symbolic results with sympy (expand / own products of linear factors),
* verdicts of the checker functions (RICHTIG / FALSCH) with an own numeric identity test (mpmath, random
  positive points) resp. an own substitution into the equation.
Only outcomes that are pure design decisions of the library (German error texts, UNKLAR cases, the rule
"a decimal counts as rounded solution if a solution lies within half a unit of its last digit") are written down
as literals; the rule itself is re-implemented below (rounded_verdict) and not taken from the emulator.

"source" names the textbook topic and formula the vector exercises ("Lehrbuch: ..."), or marks an
edge case ("edge: ...").
"""
from __future__ import annotations

import json
import math
import random
import re
from fractions import Fraction
from pathlib import Path

import mpmath as mp
import sympy as sp

mp.mp.dps = 30
OUT = Path(__file__).with_name("p02_algebra.json")
V: list[dict] = []

REL = "rel 1e-11"
ABS = "abs 1e-11"


# ----------------------------------------------------------------------------------------- helpers
def f(x) -> float:
    """Full-precision float of an mpmath / sympy / Fraction / int value."""
    if isinstance(x, sp.Basic):
        return float(sp.N(x, 30))
    return float(x)


def val(x, label: str | None = None, tol: str | None = None) -> dict:
    v = f(x)
    c: dict = {}
    if label is not None:
        c["label"] = label
    c["value"] = v
    c["tol"] = tol or (ABS if v == 0 else REL)
    return c


def cval(z, label: str | None = None) -> dict:
    """Complex expected value (runner syntax: {"re":..,"im":..})."""
    z = complex(z)
    c: dict = {}
    if label is not None:
        c["label"] = label
    c["value"] = {"re": z.real, "im": z.imag}
    c["tol"] = "abs 1e-11"
    return c


def lst(xs, tol: str = REL) -> dict:
    return {"list": [f(x) for x in xs], "tol": tol}


def eq(expr: str, at: dict, label: str | None = None) -> dict:
    c: dict = {}
    if label is not None:
        c["label"] = label
    c["equals"] = expr
    c["at"] = at
    return c


def starts(prefix: str) -> dict:
    return {"startswith": prefix}


def vec(fn: str, call: str, source: str, *checks: dict, comment: str | None = None) -> None:
    v = {"fn": fn, "call": call, "source": source, "checks": list(checks)}
    if comment:
        v["comment"] = comment
    V.append(v)


def ctext(e: sp.Basic) -> str:
    """sympy expression -> text a user would type on the calculator (PC keyboard spelling)."""
    s = sp.sstr(e)
    s = s.replace("**", "^")
    s = re.sub(r"\bI\b", "@i", s)
    s = re.sub(r"\bE\b", "@e", s)
    return s.replace(" ", "")


# ---- own parser for the calculator terms used in the checker vectors (independent of the emulator) ----------
_SYMS = {c: sp.Symbol(c, positive=True) for c in "abcdfghjklmnopqrstuvwxyz"}
_SYMS["k0"] = sp.Symbol("k0", positive=True)
_LOCALS = dict(_SYMS)
_LOCALS.update({
    "root": lambda radicand, n=2: radicand ** (sp.Integer(1) / n),     # calculator: root(Expr1, Expr2) = Expr2-th root of Expr1
    "log": lambda arg, base=10: sp.log(arg) / sp.log(base),            # calculator: log(Expr1, base), default base 10
    "ln": sp.log, "sqrt": sp.sqrt, "abs": sp.Abs, "exp": sp.exp,
    "sin": sp.sin, "cos": sp.cos,
})


def parse(text: str) -> sp.Basic:
    t = text.replace("^", "**").replace("@e", "E").replace("@i", "I")
    return sp.sympify(t, locals=_LOCALS, rational=True, evaluate=True)      # decimals exactly, as typed


def same_terms(a: str, b: str) -> bool:
    """Numeric identity test: both terms at 6 random points with positive values (30 digits)."""
    ea, eb = parse(a), parse(b)
    names = sorted((ea.free_symbols | eb.free_symbols), key=lambda s: s.name)
    rng = random.Random(20260304)
    for _ in range(6):
        point = {s: sp.Float(rng.uniform(0.4, 3.1), 30) for s in names}
        va, vb = complex(sp.N(ea.subs(point), 30)), complex(sp.N(eb.subs(point), 30))
        if abs(va - vb) > 1e-18 * (abs(va) + abs(vb) + 1e-30):
            return False
    return True


def gleich_vec(a: str, b: str, source: str, expect: str | None = None, prefix: str = "", comment: str | None = None) -> None:
    """Vector for gleich(a,b); the verdict comes from same_terms() unless a design outcome is given."""
    verdict = expect or ("RICHTIG" if same_terms(a, b) else "FALSCH")
    vec("gleich", f"{prefix}gleich({a},{b})", source, starts(verdict), comment=comment)
    return None


def decimals_of(text: str) -> int:
    """Number of digits after the decimal point in the typed number (0 for whole numbers)."""
    m = re.fullmatch(r"-?\d+(?:\.(\d+))?", text)
    if not m:
        return -1                      # not a plain decimal number (exact term)
    return len(m.group(1) or "")


def rounded_verdict(lhs: str, rhs: str, var: str, w: str) -> str:
    """Own implementation of the documented rule of istlsg for real numbers w:
    exact zero residual -> "RICHTIG:"; a real solution within 1e-9*|w| of w (calculator precision) ->
    "RICHTIG:"; else, if w was typed with k >= 1 decimals and the equation has a real solution within
    10^-k/2 (at most 2.5 % of |w|) of w, i.e. w is that solution correctly rounded ->
    "RICHTIG (gerundet)"; else "FALSCH".
    "Within h" means: l-r changes sign between w-h and w+h (simple solution), or - for a solution
    without sign change (double solution) - an exact real solution lies within h of w."""
    x = sp.Symbol(var, real=True)
    loc = dict(_LOCALS)
    loc[var] = x
    conv = lambda t: sp.sympify(t.replace("^", "**").replace("@e", "E"), locals=loc, rational=True)   # noqa: E731
    g = conv(lhs) - conv(rhs)
    wv = conv(w)
    res = sp.simplify(g.subs(x, wv))
    if res == 0:
        return "RICHTIG:"
    resf = sp.N(g.subs(x, wv), 30)
    if not resf.is_real:
        return "FALSCH"
    def root_within(h) -> bool:
        lo, hi = sp.N(g.subs(x, wv - h), 30), sp.N(g.subs(x, wv + h), 30)
        if not (lo.is_real and hi.is_real and lo * hi < 0):
            return False
        root = mp.findroot(sp.lambdify(x, g, "mpmath"), (mp.mpf(str(sp.N(wv - h, 30))), mp.mpf(str(sp.N(wv + h, 30)))),
                           solver="anderson")
        return abs(root - mp.mpf(str(sp.N(wv, 30)))) < mp.mpf(str(sp.N(h, 30)))

    def root_near(h) -> bool:
        """An exact real solution r of l-r=0 with |r-w| <= h (sympy, independent of the sign of l-r)."""
        sols = sp.solveset(g, x, sp.Interval(wv - h, wv + h))
        if sols is sp.S.EmptySet:
            return False
        if not isinstance(sols, sp.FiniteSet):
            raise ValueError(f"cannot decide the solutions of {g} near {w}")
        return len(sols) > 0

    if wv != 0 and (root_within(abs(wv) / 10 ** 9) or root_near(abs(wv) / (2 * 10 ** 9))):
        return "RICHTIG:"                      # w is a solution to calculator precision (relative 1e-9)
    k = decimals_of(w)
    if k >= 1:
        h = min(sp.Rational(1, 10 ** min(k, 12)), sp.Rational(5, 100) * abs(wv))
        if root_within(h / 2) or root_near(h / 2):
            return "RICHTIG (gerundet)"
    return "FALSCH"


def istlsg_vec(lhs: str, rhs: str, var: str, w: str, source: str, expect: str | None = None, comment: str | None = None) -> None:
    verdict = expect or rounded_verdict(lhs, rhs, var, w)
    vec("istlsg", f"istlsg({lhs}={rhs},{var},{w})", source, starts(verdict), comment=comment)


# =================================================================================== powers (Potenzen)
S3 = "Lehrbuch: Potenzen"

# ---- binomisch(a,b,n): (a+b)^n = sum C(n,k) a^(n-k) b^k, (a-b)^n
def binom_sum(a, b, n: int):
    return sum(math.comb(n, k) * a ** (n - k) * b ** k for k in range(n + 1))


X, Y, A, B = sp.symbols("x y a b")
vec("binomisch", "binomisch(2*x,3,2)", S3,
    eq(ctext(sp.expand(binom_sum(2 * X, sp.Integer(3), 2))), {"x": 1.3}),
    eq(ctext(sp.expand(binom_sum(2 * X, sp.Integer(3), 2))), {"x": -0.7}))
vec("binomisch", "binomisch(2*x,-3,2)", S3,
    eq(ctext(sp.expand(binom_sum(2 * X, sp.Integer(-3), 2))), {"x": 1.3}))
vec("binomisch", "binomisch(3,4,2)", S3, val(binom_sum(3, 4, 2)))
vec("binomisch", "binomisch(7,-2,2)", S3, val(binom_sum(7, -2, 2)))
vec("binomisch", "binomisch(2,3,5)", S3, val(binom_sum(2, 3, 5)))
vec("binomisch", "binomisch(5,-2,4)", S3, val(binom_sum(5, -2, 4)))
vec("binomisch", "binomisch(1.5,0.5,3)", S3, val(binom_sum(Fraction(3, 2), Fraction(1, 2), 3)))
vec("binomisch", "binomisch(2,3,0)", f"{S3}, Randfall n = 0", val(binom_sum(2, 3, 0)))
vec("binomisch", "binomisch(x,2,4)", S3,
    eq(ctext(sp.expand(binom_sum(X, sp.Integer(2), 4))), {"x": 1.3}))
vec("binomisch", "binomisch(x,-2,4)", S3,
    eq(ctext(sp.expand(binom_sum(X, sp.Integer(-2), 4))), {"x": 1.3}))
vec("binomisch", "binomisch(2*x,-3,3)", S3,
    eq(ctext(sp.expand(binom_sum(2 * X, sp.Integer(-3), 3))), {"x": 1.3}))
vec("binomisch", "binomisch(x,y,5)", S3,
    eq(ctext(sp.expand(binom_sum(X, Y, 5))), {"x": 1.3, "y": 0.7}))
vec("binomisch", "binomisch(a,b,3)", S3,
    eq(ctext(sp.expand(binom_sum(A, B, 3))), {"a": 1.3, "b": -0.7}))
vec("binomisch", "inString(string(binomisch(a,b,3)),\"(\")", f"{S3} Ergebnis ohne Klammern",
    val(0, tol="abs 0"), comment="structure: an expanded sum contains no bracket")
vec("binomisch", "binomisch(x,1,-1)", "edge: n negativ", starts("Fehler"))
vec("binomisch", "binomisch(x,1,2.5)", "edge: n nicht ganzzahlig", starts("Fehler"))
vec("binomisch", "binomisch(x,1,n)", "edge: n keine Zahl", starts("Fehler"))
vec("binomisch", "binomisch(x,1,31)", "edge: n zu groß", starts("Fehler"))

# ---- nwurzel(a,n): a^(1/n), a^(k/n), a^(-k/n), root laws
vec("nwurzel", "nwurzel(125,3)", S3, val(mp.root(125, 3)))
vec("nwurzel", "nwurzel(125,3)^3", f"{S3} Probe a^n = b", val(125))
vec("nwurzel", "nwurzel(81,4)", S3, val(mp.root(81, 4)))
vec("nwurzel", "nwurzel(32,5)", S3, val(mp.root(32, 5)))
vec("nwurzel", "nwurzel(2,2)", S3, val(mp.sqrt(2)), eq("sqrt(2)", {}))
vec("nwurzel", "nwurzel(10,3)", S3, val(mp.root(10, 3)))
vec("nwurzel", "nwurzel(8^2,3)", f"{S3} a^(k/n)", val(mp.root(8 ** 2, 3)))
vec("nwurzel", "nwurzel(27^4,3)", S3, val(mp.root(27 ** 4, 3)))
vec("nwurzel", "nwurzel(5^3,4)", S3, val(mp.root(5 ** 3, 4)))
vec("nwurzel", "1/nwurzel(8^2,3)", f"{S3} a^(-k/n)", val(1 / mp.root(8 ** 2, 3)))
vec("nwurzel", "1/nwurzel(16^3,4)", S3, val(1 / mp.root(16 ** 3, 4)))
vec("nwurzel", "nwurzel(8*27,3)", S3, val(mp.root(8, 3) * mp.root(27, 3)))
vec("nwurzel", "nwurzel(9/16,2)", S3, val(mp.sqrt(9) / mp.sqrt(16)))
vec("nwurzel", "nwurzel(nwurzel(64,3),2)", S3, val(mp.root(64, 6)))
vec("nwurzel", "nwurzel(nwurzel(10,2),3)", S3, val(mp.root(10, 6)))
vec("nwurzel", "nwurzel(2,2)*nwurzel(8,2)", S3, val(mp.sqrt(2 * 8)))
vec("nwurzel", "nwurzel(2.25,2)", f"{S3} Dezimalzahl", val(mp.sqrt(mp.mpf("2.25"))))
vec("nwurzel", "nwurzel(x^6,3)", f"{S3} Term (x > 0)", eq("x^2", {"x": 1.3}))
vec("nwurzel", "nwurzel(0,3)", "edge: a = 0", val(0))
vec("nwurzel", "nwurzel(5,1)", "edge: n = 1", val(5))
vec("nwurzel", "nwurzel(-8,3)", "edge: ungerade Wurzel aus negativer Zahl (reelle Lösung von x^3 = -8)",
    val(-mp.root(8, 3)))
vec("nwurzel", "nwurzel(-32,5)", "edge: ungerade Wurzel aus negativer Zahl", val(-mp.root(32, 5)))
vec("nwurzel", "nwurzel(-16,4)", "edge: gerade Wurzel aus negativer Zahl", starts("Fehler"))
vec("nwurzel", "nwurzel(8,0)", "edge: n = 0", starts("Fehler"))
vec("nwurzel", "nwurzel(8,2.5)", "edge: n nicht ganzzahlig", starts("Fehler"))
vec("nwurzel", "nwurzel(8,n)", "edge: n keine Zahl", starts("Fehler"))

# ---- ausmultipl(t): expand
vec("ausmultipl", "ausmultipl((2*x+3)^2)", S3,
    eq(ctext(sp.expand((2 * X + 3) ** 2)), {"x": 1.3}))
vec("ausmultipl", "ausmultipl((2*x-3)^2)", S3,
    eq(ctext(sp.expand((2 * X - 3) ** 2)), {"x": 1.3}))
vec("ausmultipl", "ausmultipl((2*x-3)*(2*x+3))", S3,
    eq(ctext(sp.expand((2 * X - 3) * (2 * X + 3))), {"x": 1.3}))
vec("ausmultipl", "ausmultipl((a+b)*(a-b))", S3, eq(ctext(sp.expand((A + B) * (A - B))), {"a": 1.3, "b": 0.7}))
vec("ausmultipl", "ausmultipl((x+2)^4)", S3, eq(ctext(sp.expand((X + 2) ** 4)), {"x": 1.3}))
vec("ausmultipl", "ausmultipl((x-2)^4)", S3, eq(ctext(sp.expand((X - 2) ** 4)), {"x": 1.3}))
vec("ausmultipl", "ausmultipl((2*x-3)^3)", S3, eq(ctext(sp.expand((2 * X - 3) ** 3)), {"x": 1.3}))
vec("ausmultipl", "ausmultipl((x+y)^5)", S3,
    eq(ctext(sp.expand((X + Y) ** 5)), {"x": 1.3, "y": 0.7}))
vec("ausmultipl", "inString(string(ausmultipl((2*x+3)^2)),\"(\")", f"{S3} Ergebnis ohne Klammern",
    val(0, tol="abs 0"), comment="structure: the expanded polynomial contains no bracket")
vec("ausmultipl", "inString(string(ausmultipl((x+y)^5)),\"(\")", f"{S3} Ergebnis ohne Klammern",
    val(0, tol="abs 0"), comment="structure: the expanded polynomial contains no bracket")
vec("ausmultipl", "ausmultipl((3+4)^2)", f"{S3} Zahlen", val((3 + 4) ** 2))
vec("ausmultipl", "ausmultipl(5)", "edge: Zahl ohne Klammern", val(5))
vec("ausmultipl", "ausmultipl(x)", "edge: nichts auszumultiplizieren", eq("x", {"x": 1.3}))

# ---- faktorisiere(t): factor
vec("faktorisiere", "faktorisiere(4*x^2+12*x+9)", f"{S3} rückwärts", eq("(2*x+3)^2", {"x": 1.3}))
vec("faktorisiere", "faktorisiere(4*x^2-12*x+9)", f"{S3} rückwärts", eq("(2*x-3)^2", {"x": 1.3}))
vec("faktorisiere", "faktorisiere(4*x^2-9)", f"{S3} rückwärts", eq("(2*x-3)*(2*x+3)", {"x": 1.3}))
vec("faktorisiere", "faktorisiere(a^2-b^2)", f"{S3} rückwärts", eq("(a+b)*(a-b)", {"a": 1.3, "b": 0.7}))
vec("faktorisiere", "faktorisiere(x^2-x-6)", "Lehrbuch", eq("(x+2)*(x-3)", {"x": 1.3}))
vec("faktorisiere", "inString(string(faktorisiere(x^2-x-6)),\"^\")", "Lehrbuch: Ergebnis ist ein Produkt",
    val(0, tol="abs 0"), comment="structure: two different linear factors, so no power sign may remain")
vec("faktorisiere", "inString(string(faktorisiere(a^2-b^2)),\"^\")", f"{S3} Ergebnis ist ein Produkt",
    val(0, tol="abs 0"), comment="structure: (a+b)*(a-b) contains no power sign")
vec("faktorisiere", "faktorisiere(a*b+a*c)", f"{S3} Herausheben", eq("a*(b+c)", {"a": 1.3, "b": 0.7, "c": -0.4}))
vec("faktorisiere", "faktorisiere(x^2+2*x+5)", "Lehrbuch: über R nicht zerlegbar",
    eq("x^2+2*x+5", {"x": 1.3}))
vec("faktorisiere", "faktorisiere(12)", "edge: ganze Zahl (Primfaktoren 2^2*3)", val(2 ** 2 * 3))
vec("faktorisiere", "faktorisiere(27/64)", "edge: Bruch bleibt unverändert", val(Fraction(27, 64)))
vec("faktorisiere", "faktorisiere(2.5)", "edge: Dezimalzahl bleibt unverändert", val(Fraction(5, 2)))
vec("faktorisiere", "faktorisiere(x)", "edge: nichts zu zerlegen", eq("x", {"x": 1.3}))

# ---- potenzcheck(t): table Ausmultipliziert / Faktorisiert / Auf einen Nenner  (power laws)
L1, L2, L3 = "Ausmultipliziert", "Faktorisiert", "Auf einen Nenner"


def pc(call_term: str, expected: str, at: dict, source: str) -> None:
    vec("potenzcheck", f"potenzcheck({call_term})", source, eq(expected, at, L1), eq(expected, at, L2), eq(expected, at, L3))


pc("a^3*a^4", "a^7", {"a": 1.3}, f"{S3} a^r*a^s = a^(r+s)")
pc("a^7/a^4", "a^3", {"a": 1.3}, f"{S3} a^r/a^s = a^(r-s)")
pc("(a^3)^4", "a^12", {"a": 1.3}, f"{S3} (a^r)^s = a^(r*s)")
pc("(a*b)^4", "a^4*b^4", {"a": 1.3, "b": 0.7}, f"{S3} (a*b)^r = a^r*b^r")
pc("(a/b)^3", "a^3/b^3", {"a": 1.3, "b": 0.7}, f"{S3} (a/b)^r = a^r/b^r")
pc("(a^2*b)^3/(a*b^2)", "a^5*b", {"a": 1.3, "b": 0.7}, f"{S3} kombiniert")
pc("a^(-2)*a^5", "a^3", {"a": 1.3}, S3)
vec("potenzcheck", "potenzcheck(2^3*2^4)", S3, val(2 ** 7, L1), val(2 ** 7, L2), val(2 ** 7, L3))
vec("potenzcheck", "potenzcheck((3/4)^3)", S3,
    val(Fraction(3, 4) ** 3, L1), val(Fraction(3, 4) ** 3, L2), val(Fraction(3, 4) ** 3, L3))
vec("potenzcheck", "potenzcheck((2/5)^(-2))", S3,
    val(Fraction(2, 5) ** -2, L1), val(Fraction(2, 5) ** -2, L2), val(Fraction(2, 5) ** -2, L3))
vec("potenzcheck", "potenzcheck((x+1)^2-1)", f"{S3} drei verschiedene Formen",
    eq(ctext(sp.expand((X + 1) ** 2 - 1)), {"x": 1.3}, L1), eq("x*(x+2)", {"x": 1.3}, L2), eq("x^2+2*x", {"x": 1.3}, L3))
vec("potenzcheck", "potenzcheck(1/x+1/y)", "Lehrbuch: Bruchterme",
    eq("1/x+1/y", {"x": 1.3, "y": 0.7}, L1), eq("(x+y)/(x*y)", {"x": 1.3, "y": 0.7}, L2),
    eq("(x+y)/(x*y)", {"x": 1.3, "y": 0.7}, L3))
vec("potenzcheck", "potenzcheck(5)", "edge: Zahl", val(5, L1), val(5, L2), val(5, L3))
vec("potenzcheck", "potenzcheck(a)", "edge: einzelne Variable", eq("a", {"a": 1.3}, L1), eq("a", {"a": 1.3}, L2),
    eq("a", {"a": 1.3}, L3))

# ============================================================================ logarithms (Logarithmen)
S4 = "Lehrbuch: Logarithmen"


def loga_v(a, b):
    return mp.log(b) / mp.log(a)


vec("loga", "loga(2,8)", S4, val(loga_v(2, 8)))
vec("loga", "loga(3,81)", S4, val(loga_v(3, 81)))
vec("loga", "loga(5,0.04)", S4, val(loga_v(5, mp.mpf("0.04"))))
vec("loga", "loga(2,10)", S4, val(loga_v(2, 10)))
vec("loga", "2^loga(2,10)", f"{S4} Probe a^x = b", val(10))
vec("loga", "loga(1.05,2)", f"{S4} 1.05^x = 2", val(loga_v(mp.mpf("1.05"), 2)))
vec("loga", "loga(2,4*8)", S4, val(loga_v(2, 4) + loga_v(2, 8)))
vec("loga", "loga(2,4)+loga(2,8)", S4, val(loga_v(2, 32)))
vec("loga", "loga(3,5*7)", S4, val(loga_v(3, 5) + loga_v(3, 7)))
vec("loga", "loga(3,5)", S4, val(loga_v(3, 5)))
vec("loga", "loga(3,7)", S4, val(loga_v(3, 7)))
vec("loga", "loga(3,81/3)", S4, val(loga_v(3, 81) - loga_v(3, 3)))
vec("loga", "loga(3,5/7)", S4, val(loga_v(3, 5) - loga_v(3, 7)))
vec("loga", "loga(2,8^5)", S4, val(5 * loga_v(2, 8)))
vec("loga", "loga(10,2^0.5)", S4, val(mp.mpf("0.5") * loga_v(10, 2)))
vec("loga", "loga(7,7^2.5)", S4, val(mp.mpf("2.5")))
vec("loga", "loga(7,7)", S4, val(1))
vec("loga", "loga(7,1)", S4, val(0))
vec("loga", "loga(7,1/7)", S4, val(-1))
vec("loga", "3^loga(3,20)", S4, val(20))
vec("loga", "loga(3,20)", S4, val(loga_v(3, 20)))
vec("loga", "loga(@e,10)", f"{S4} ln(b) = log_e(b)", val(mp.log(10)))
vec("loga", "loga(@e,0.5)", S4, val(mp.log(mp.mpf("0.5"))))
vec("loga", "loga(@e,@e^3)", S4, val(3))
vec("loga", "loga(4,32)", f"{S4} Basiswechsel", val(loga_v(4, 32)))
vec("loga", "loga(0.5,8)", f"{S4} Basis kleiner als 1", val(loga_v(mp.mpf("0.5"), 8)))
vec("loga", "loga(2,x)-ln(x)/ln(2)", f"{S4} Basiswechsel, Term", eq("0", {"x": 1.3}))
vec("loga", "loga(2,0)", f"{S4} Definitionsbereich", starts("Fehler"))
vec("loga", "loga(2,-4)", f"{S4} Definitionsbereich", starts("Fehler"))
vec("loga", "loga(1,5)", f"{S4} Definitionsbereich", starts("Fehler"))
vec("loga", "loga(-2,8)", f"{S4} Definitionsbereich", starts("Fehler"))
vec("loga", "loga(0,5)", "edge: Basis 0", starts("Fehler"))

vec("lg", "lg(1000)", S4, val(mp.log10(1000)))
vec("lg", "lg(2)", S4, val(mp.log10(2)))
vec("lg", "lg(0.001)", S4, val(mp.log10(mp.mpf("0.001"))))
vec("lg", "lg(50)", S4, val(mp.log10(50)))
vec("lg", "lg(2^0.5)", S4, val(mp.mpf("0.5") * mp.log10(2)))
vec("lg", "lg(32)/lg(4)", f"{S4} Basiswechsel lg(b)/lg(a)", val(loga_v(4, 32)))
vec("lg", "10^lg(7)", S4, val(7))
vec("lg", "lg(1)", S4, val(0))
vec("lg", "lg(0)", "edge: b = 0", starts("Fehler"))
vec("lg", "lg(-1)", "edge: b negativ", starts("Fehler"))

vec("ld", "ld(8)", S4, val(mp.log(8, 2)))
vec("ld", "ld(10)", S4, val(mp.log(10, 2)))
vec("ld", "ld(4*8)", S4, val(mp.log(4, 2) + mp.log(8, 2)))
vec("ld", "ld(8^5)", S4, val(5 * mp.log(8, 2)))
vec("ld", "ld(1/4)", S4, val(mp.log(mp.mpf(1) / 4, 2)))
vec("ld", "ld(0.5)", f"{S4} log_a(1/a) = -1", val(-1))
vec("ld", "ld(1)", S4, val(0))
vec("ld", "ld(0)", "edge: b = 0", starts("Fehler"))
vec("ld", "ld(-2)", "edge: b negativ", starts("Fehler"))

# ====================================================== quadratic equations (Quadratische Gleichungen)
S5 = "Lehrbuch: Quadratische Gleichungen"


def quad(a, b, c):
    """Quadratic formula x = (-b -+ sqrt(b^2 - 4ac)) / (2a): discriminant, number of real solutions, x1 <= x2 (complex: Im(x1) < 0), vertex."""
    a, b, c = sp.nsimplify(a), sp.nsimplify(b), sp.nsimplify(c)
    d = b * b - 4 * a * c
    w = sp.sqrt(d)
    r1, r2 = (-b - w) / (2 * a), (-b + w) / (2 * a)
    if d >= 0:
        x1, x2 = sorted((r1, r2), key=lambda r: float(r))
    else:
        x1, x2 = sorted((r1, r2), key=lambda r: float(sp.im(r)))
    n = 2 if d > 0 else 1 if d == 0 else 0
    return d, n, x1, x2, -b / (2 * a), c - b * b / (4 * a)


def quad_vec(a: str, b: str, c: str, source: str) -> None:
    d, n, x1, x2, xs, ys = quad(a, b, c)
    num = cval if d < 0 else val
    vec("quadgl", f"quadgl({a},{b},{c})", source, val(d, "Diskriminante"), val(n, "Reelle Lösungen"),
        num(sp.N(x1, 30), "x1"), num(sp.N(x2, 30), "x2"), val(xs, "Scheitel xs"), val(ys, "Scheitel ys"))


d0 = quad(1, -1, -1)
vec("quadgl", "quadgl(1,-1,-1)", "Lehrbuch", val(d0[0], "Diskriminante"), val(d0[1], "Reelle Lösungen"),
    eq("(1-sqrt(5))/2", {}, "x1"), eq("(1+sqrt(5))/2", {}, "x2"), val(d0[2], "x1"), val(d0[3], "x2"),
    val(d0[4], "Scheitel xs"), val(d0[5], "Scheitel ys"))
quad_vec("2", "-7", "3", S5)
quad_vec("3", "2", "-1", S5)
quad_vec("-1", "4", "-4", f"{S5} a < 0, Doppellösung")
quad_vec("4", "4", "17", f"{S5} komplex")
quad_vec("0.5", "-1.2", "-3.7", f"{S5} Dezimalzahlen")
quad_vec("1", "1", "1", f"{S5} komplex")
quad_vec("5", "0", "-20", f"{S5} b = 0")
quad_vec("2", "-3", "0", f"{S5} c = 0")
quad_vec("-1", "0", "4", f"{S5} a < 0: x1 < x2")
quad_vec("-2", "4", "-10", f"{S5} a < 0, komplex: Im(x1) < 0")
quad_vec("1/2", "-3", "5/2", f"{S5} Brüche")
vec("quadgl", "quadgl(0,2,-6)", f"{S5} a = 0", starts("Fehler"))
vec("quadgl", "quadgl(0,0,1)", "edge: a = 0 und b = 0", starts("Fehler"))
vec("quadgl", "quadgl(a,1,1)", "edge: a keine Zahl", starts("Fehler"))


def pq(p, q):
    """p-q formula: x = -p/2 -+ sqrt((p/2)^2 - q)."""
    p, q = sp.nsimplify(p), sp.nsimplify(q)
    d = (p / 2) ** 2 - q
    w = sp.sqrt(d)
    n = 2 if d > 0 else 1 if d == 0 else 0
    return d, n, -p / 2 - w, -p / 2 + w


def pq_vec(p: str, q: str, source: str) -> None:
    d, n, x1, x2 = pq(p, q)
    num = cval if d < 0 else val
    vec("pqformel", f"pqformel({p},{q})", source, val(d, "Diskriminante"), val(n, "Reelle Lösungen"),
        num(sp.N(x1, 30), "x1"), num(sp.N(x2, 30), "x2"))


pq_vec("-5", "6", S5)
pq_vec("2", "-8", S5)
pq_vec("-6", "9", f"{S5} Doppellösung")
pq_vec("2", "5", f"{S5} komplex")
pq_vec("-4", "1", f"{S5} 2 -+ Wurzel(3)")
vec("pqformel", "pqformel(-4,1)", f"{S5} exakt", eq("2-sqrt(3)", {}, "x1"), eq("2+sqrt(3)", {}, "x2"))
pq_vec("1.5", "-2.5", f"{S5} Dezimalzahlen")
pq_vec("0", "-9", f"{S5} p = 0")
pq_vec("3", "0", f"{S5} q = 0")
pq_vec("0", "0", "edge: p = q = 0")
pq_vec("0", "4", "edge: rein imaginäre Lösungen")
vec("pqformel", "pqformel(p,1)", "edge: p keine Zahl", starts("Fehler"))
vec("pqformel", "pqformel(2,q)", "edge: q keine Zahl", starts("Fehler"))


def vieta_vec(x1: str, x2: str, source: str, a=None, b=None) -> None:
    """Vieta's formulas: p = -(x1+x2), q = x1*x2."""
    u = parse(x1) if a is None else a
    w = parse(x2) if b is None else b
    p, q = sp.simplify(-(u + w)), sp.simplify(sp.expand(u * w))
    vec("vieta", f"vieta({x1},{x2})", source, val(p, "p"), val(q, "q"))


vieta_vec("2", "-5", f"{S5} Vieta")
vieta_vec("1/2", "3", f"{S5} Vieta", sp.Rational(1, 2), sp.Integer(3))
vieta_vec("2-sqrt(3)", "2+sqrt(3)", f"{S5} Vieta")
vieta_vec("2", "3", f"{S5} Vieta zu x^2-5x+6 = 0")
vieta_vec("-1-2*@i", "-1+2*@i", f"{S5} Vieta mit komplexen Lösungen")
vieta_vec("3", "3", "edge: Doppellösung")
vieta_vec("0", "5", "edge: eine Lösung 0")
vieta_vec("0.5", "-2.5", "edge: Dezimalzahlen", sp.Rational(1, 2), sp.Rational(-5, 2))
vec("vieta", "vieta(u,v)", f"{S5} Vieta allgemein",
    eq("-(u+v)", {"u": 1.3, "v": -0.7}, "p"), eq("u*v", {"u": 1.3, "v": -0.7}, "q"))


def linfak(coeffs: list, var: str = "x") -> str:
    """a*(x-x1)*(x-x2)*... from the roots (numpy-free: sympy roots of the polynomial), as calculator text."""
    v = sp.Symbol(var)
    poly = sp.Poly(sum(sp.nsimplify(c) * v ** (len(coeffs) - 1 - i) for i, c in enumerate(coeffs)), v)
    parts = [ctext(poly.LC())]
    for r, mult in sp.roots(poly).items():
        parts += [f"({var}-({ctext(sp.nsimplify(r))}))"] * mult
    assert sum(sp.roots(poly).values()) == poly.degree()
    return "*".join(parts)


vec("linearfaktoren", "linearfaktoren(x^2-x-6,x)", S5, eq(linfak([1, -1, -6]), {"x": 1.3}))
vec("linearfaktoren", "inString(string(linearfaktoren(x^2-x-6,x)),\"^\")", f"{S5} Ergebnis ist ein Produkt",
    val(0, tol="abs 0"), comment="structure: two different linear factors, so no power sign may remain")
vec("linearfaktoren", "linearfaktoren(x^2+6*x+9,x)", f"{S5} Doppellösung",
    eq(linfak([1, 6, 9]), {"x": 1.3}))
vec("linearfaktoren", "linearfaktoren(x^2-2.5*x+1,x)", S5,
    eq(linfak([1, sp.Rational(-5, 2), 1]), {"x": 1.3}))
vec("linearfaktoren", "linearfaktoren(2*x^2-7*x+3,x)", f"{S5} a*(x-x1)*(x-x2)",
    eq(linfak([2, -7, 3]), {"x": 1.3}))
vec("linearfaktoren", "linearfaktoren(x^2+2*x+5,x)", f"{S5} komplexe Linearfaktoren",
    eq(linfak([1, 2, 5]), {"x": 1.3}))
vec("linearfaktoren", "inString(string(linearfaktoren(x^2+2*x+5,x)),\"^\")", f"{S5} komplexe Faktoren: Produkt",
    val(0, tol="abs 0"), comment="structure: complex linear factors, no x^2 may remain")
vec("linearfaktoren", "linearfaktoren(x^2-4*x+1,x)", f"{S5} mit Wurzeln",
    eq(linfak([1, -4, 1]), {"x": 1.3}))
vec("linearfaktoren", "inString(string(linearfaktoren(x^2-4*x+1,x)),\"^\")", f"{S5} Wurzelfaktoren: Produkt",
    val(0, tol="abs 0"), comment="structure: irrational real linear factors (factor() without variable would not split)")
vec("linearfaktoren", "linearfaktoren(x^3-6*x^2+11*x-6,x)", f"{S5} Grad 3", eq(linfak([1, -6, 11, -6]), {"x": 1.3}))
vec("linearfaktoren", "linearfaktoren(t^2-4,t)", f"{S5} andere Variable", eq(linfak([1, 0, -4], "t"), {"t": 1.3}))
vec("linearfaktoren", "linearfaktoren(5,x)", "edge: Konstante", val(5))
vec("linearfaktoren", "x:=3:linearfaktoren(x^2-4,x)", "edge: Variable hat einen Wert", starts("Fehler"))


def real_roots(coeffs: list) -> list:
    v = sp.Symbol("x")
    poly = sp.Poly(sum(sp.nsimplify(c) * v ** (len(coeffs) - 1 - i) for i, c in enumerate(coeffs)), v)
    return sorted({sp.nsimplify(r) for r in sp.roots(poly) if sp.im(r) == 0}, key=float)


vec("loesegl", "loesegl(x^2-5*x+6=0,x)", S5, lst(real_roots([1, -5, 6])))
vec("loesegl", "loesegl(x^2+2*x-8=0,x)", S5, lst(real_roots([1, 2, -8])))
vec("loesegl", "loesegl(x^2-6*x+9=0,x)", f"{S5} Doppellösung", lst(real_roots([1, -6, 9])))
vec("loesegl", "loesegl(x^2+2*x+5=0,x)", f"{S5} keine reelle Lösung", starts("Keine reelle Lösung"))
vec("loesegl", "loesegl(x^2-4*x+1=0,x)", S5, lst(real_roots([1, -4, 1])),
    eq("{2-sqrt(3),2+sqrt(3)}", {}))
vec("loesegl", "loesegl(x^2+1.5*x-2.5=0,x)", f"{S5} Dezimalzahlen", lst(real_roots([1, "3/2", "-5/2"])))
vec("loesegl", "loesegl(x^2=9,x)", f"{S5} p = 0", lst(real_roots([1, 0, -9])))
vec("loesegl", "loesegl(x^2+3*x=0,x)", f"{S5} q = 0", lst(real_roots([1, 3, 0]), tol="abs 1e-11"))
vec("loesegl", "loesegl(2*x^2-7*x+3=0,x)", S5, lst(real_roots([2, -7, 3])))
vec("loesegl", "loesegl(3*x^2+2*x-1=0,x)", S5, lst(real_roots([3, 2, -1])))
vec("loesegl", "loesegl(0-x^2+4*x-4=0,x)", S5, lst(real_roots([-1, 4, -4])))
vec("loesegl", "loesegl(4*x^2+4*x+17=0,x)", f"{S5} keine reelle Lösung", starts("Keine reelle Lösung"))
vec("loesegl", "loesegl(0.5*x^2-1.2*x-3.7=0,x)", S5,
    lst(real_roots(["1/2", "-6/5", "-37/10"])))
vec("loesegl", "loesegl(5*x^2-20=0,x)", S5, lst(real_roots([5, 0, -20])))
vec("loesegl", "loesegl(2*x^2-3*x=0,x)", S5, lst(real_roots([2, -3, 0]), tol="abs 1e-11"))
vec("loesegl", "loesegl(2*x-6=0,x)", f"{S5} a = 0: lineare Gleichung", lst([3]))
vec("loesegl", "loesegl(2*x-6,x)", "Term ohne = wird gleich 0 gesetzt", lst([3]))
vec("loesegl", "loesegl(1.05^x=2,x)", f"{S4} Exponentialgleichung",
    lst([mp.log(2) / mp.log(mp.mpf("1.05"))], tol="rel 1e-9"))
vec("loesegl", "loesegl(2^x=8,x)", S4, lst([3]))
vec("loesegl", "loesegl(x^3-6*x^2+11*x-6=0,x)", "Polynom Grad 3", lst(real_roots([1, -6, 11, -6])))
vec("loesegl", "loesegl(x^4-5*x^2+4=0,x)", "biquadratische Gleichung: vier Lösungen sortiert",
    lst(real_roots([1, 0, -5, 0, 4])))
vec("loesegl", "loesegl(t^2-3*t=0,t)", "andere Variable", lst(real_roots([1, -3, 0]), tol="abs 1e-11"))
vec("loesegl", "loesegl(a*x=b,x)", "Formel umstellen", eq("{b/a}", {"a": 1.3, "b": 0.7}))
vec("loesegl", "loesegl(x^2=a,x)", "Lösungen mit Parameter: sortiert für positive Parameterwerte",
    eq("{-sqrt(a),sqrt(a)}", {"a": 1.7}))
vec("loesegl", "loesegl(x^2-3*a*x+2*a^2=0,x)", "Lösungen mit Parameter: sortiert für positive Parameterwerte",
    eq("{a,2*a}", {"a": 1.7}))
vec("loesegl", "loesegl(2*x+2=2*(x+1),x)", "edge: immer erfüllt", starts("Jede Zahl"))
vec("loesegl", "loesegl(x+1=x+2,x)", "edge: nie erfüllt", starts("Keine Lösung"))
vec("loesegl", "loesegl(x^2<4,x)", "edge: Ungleichung", starts("Fehler"))
vec("loesegl", "x:=3:loesegl(x^2=4,x)", "edge: Variable hat einen Wert", starts("Fehler"))

# ======================================================================================= checkers (30)
G3, G4 = "Lehrbuch: Rechenregeln", "Lehrbuch: Logarithmen"
gleich_vec("(a+b)^2", "a^2+2*a*b+b^2", S3)
gleich_vec("(a-b)^2", "a^2-2*a*b+b^2", S3)
gleich_vec("(a+b)*(a-b)", "a^2-b^2", S3)
gleich_vec("(a+b)^3", "a^3+3*a^2*b+3*a*b^2+b^3", f"{S3} n = 3")
gleich_vec("(a-b)^4", "a^4-4*a^3*b+6*a^2*b^2-4*a*b^3+b^4", f"{S3} n = 4")
gleich_vec("(2*x+3)^2", "4*x^2+12*x+9", S3)
gleich_vec("a^(-n)", "1/a^n", S3)
gleich_vec("a^(-n)", "(1/a)^n", S3)
gleich_vec("a^(-1)", "1/a", S3)
gleich_vec("a^(1/n)", "root(a,n)", S3)
gleich_vec("a^(k/n)", "root(a^k,n)", S3)
gleich_vec("a^(-k/n)", "1/root(a^k,n)", S3)
gleich_vec("a^r*a^s", "a^(r+s)", f"{G3}")
gleich_vec("a^r/a^s", "a^(r-s)", f"{G3}")
gleich_vec("(a^r)^s", "a^(r*s)", f"{G3}")
gleich_vec("(a*b)^r", "a^r*b^r", f"{G3}")
gleich_vec("(a/b)^r", "a^r/b^r", f"{G3}")
gleich_vec("root(a*b,n)", "root(a,n)*root(b,n)", f"{G3}")
gleich_vec("root(a^k,n)", "root(a,n)^k", f"{G3}")
gleich_vec("root(a/b,n)", "root(a,n)/root(b,n)", f"{G3}")
gleich_vec("root(root(a,m),n)", "root(a,n*m)", f"{G3}")
gleich_vec("log(b*c,a)", "log(b,a)+log(c,a)", f"{G4}")
gleich_vec("log(b/c,a)", "log(b,a)-log(c,a)", f"{G4}")
gleich_vec("log(b^r,a)", "r*log(b,a)", f"{G4}")
gleich_vec("log(a^x,a)", "x", f"{G4}")
gleich_vec("log(1/a,a)", "-1", f"{G4}")
gleich_vec("a^log(b,a)", "b", f"{G4}")
gleich_vec("ln(b)", "log(b,@e)", f"{G4}")
gleich_vec("log(b,a)", "ln(b)/ln(a)", f"{G4} Basiswechsel")
gleich_vec("2^3*2^4", "128", f"{G3}")
gleich_vec("1.5^2.5*1.5^(-0.5)", "2.25", f"{G3} Dezimalzahlen")
gleich_vec("5^7/5^4", "125", f"{G3}")
gleich_vec("(2^3)^4", "4096", f"{G3}")
gleich_vec("(2/5)^(-2)", "6.25", f"{G3}")
gleich_vec("sqrt(2)*sqrt(8)", "4", f"{G3}")
gleich_vec("sqrt(8)", "2*sqrt(2)", f"{G3} teilweises Wurzelziehen")
gleich_vec("0.1+0.2", "0.3", "Dezimalzahlen ohne Rundungsfehler")
gleich_vec("1/(x-1)-1/(x+1)", "2/(x^2-1)", "Bruchterme auf gemeinsamen Nenner")
gleich_vec("sqrt(a^2*b)", "a*sqrt(b)", f"{G3} gilt für a, b >= 0 (Zahlenprobe mit positiven Werten)")
# typical mistakes -> FALSCH (verdict computed by same_terms)
gleich_vec("(a+b)^2", "a^2+b^2", f"{S3} typischer Fehler")
gleich_vec("(a-b)^2", "a^2-b^2", f"{S3} typischer Fehler")
gleich_vec("(a+b)^3", "a^3+b^3", f"{S3} typischer Fehler")
gleich_vec("a^r*a^s", "a^(r*s)", f"{G3} typischer Fehler")
gleich_vec("(a^r)^s", "a^(r+s)", f"{G3} typischer Fehler")
gleich_vec("sqrt(a+b)", "sqrt(a)+sqrt(b)", f"{G3} typischer Fehler")
gleich_vec("log(b+c,a)", "log(b,a)+log(c,a)", f"{G4} typischer Fehler")
gleich_vec("log(b*c,a)", "log(b,a)*log(c,a)", f"{G4} typischer Fehler")
gleich_vec("2*x+1", "2*x+2", "Terme mit konstanter Differenz")
gleich_vec("1000000*x", "1000000*x+0.001", "kleine konstante Differenz bei großen Werten")
gleich_vec("1.414", "sqrt(2)", "gerundete Zahl ist nicht gleich dem exakten Wert")
gleich_vec("2837.04", "2000*1.06^6", "gerundetes Ergebnis ist nicht exakt gleich")
gleich_vec("3", "4", "Zahlen")
# stored variables and functions of the document must be skipped by the numeric check
gleich_vec("ln(d*f)", "ln(d)+ln(f)", f"{G4} mit gespeicherter Variable c", prefix="c:=5:")
gleich_vec("ln(h*k)", "ln(h)+ln(k)", f"{G4} mit definierter Funktion g", prefix="Define g(x)=x^2:")
gleich_vec("sqrt(h+k)", "sqrt(h)+sqrt(k)", f"{G3} typischer Fehler, mit gespeicherter Variable a", prefix="a:=2:")
# design outcomes
gleich_vec("k0*q^n", "k0*q^(n+1)", "edge: Variable mit mehr als einem Buchstaben -> keine Zahlenprobe", expect="UNKLAR")
gleich_vec("x^2", "x^2+0.000000000001", "edge: Dezimalzahl, Unterschied unter 10^-11 -> nicht entscheidbar", expect="UNKLAR")
# exact numbers: no tolerance, a difference of 1 in 10 digits is FALSCH (verdict from same_terms, exact parse)
gleich_vec("2^31", "2147483647", f"{G3} große Potenz um 1 falsch (exakte Zahlen, keine Toleranz)")
gleich_vec("2^31", "2147483648", f"{G3} große Potenz richtig")
gleich_vec("3^20", "3486784400", f"{G3} große Potenz um 1 falsch")
gleich_vec("3^20", "3486784401", f"{G3} große Potenz richtig")
gleich_vec("7^12", "13841287200", f"{G3} Tippfehler in der letzten Stelle")
gleich_vec("7^12", "13841287201", f"{G3} große Potenz richtig")
gleich_vec("1000000000", "1000000001", "exakte ganze Zahlen mit 10 Stellen, Differenz 1")
gleich_vec("2147483647.0", "2^31", "ganze Dezimalzahl mit 10 Stellen um 1 falsch")
gleich_vec("1000000000*x", "1000000001*x", "exakte Koeffizienten mit 10 Stellen, Differenz x")
gleich_vec("1000000000*x+1", "1000000000*x+1.0", "Koeffizienten mit 10 Stellen, gleich")
P10 = "x^10+100*x^9+4500*x^8+120000*x^7+2100000*x^6+25200000*x^5+210000000*x^4+1200000000*x^3+4500000000*x^2+10000000000*x"
gleich_vec("(x+10)^10", P10 + "+10000000001", f"{S3} (x+10)^10 mit falschem konstantem Glied")
gleich_vec("(x+10)^10", P10 + "+10000000000", f"{S3} (x+10)^10 richtig ausmultipliziert")
# decimals: the 9-digit tolerance still applies (rounded decimal values of exact numbers)
gleich_vec("1/3", "0.33333333333333", "Dezimalzahl mit 14 Stellen (Rechengenauigkeit)", expect="RICHTIG")
gleich_vec("sqrt(2)", "1.4142135623731", "Dezimalzahl mit 14 Stellen (Rechengenauigkeit)", expect="RICHTIG")
gleich_vec("pi", "3.14159265359", "Dezimalzahl mit 12 Stellen", expect="RICHTIG")
gleich_vec("1/3", "0.3333", "gerundete Dezimalzahl ist nicht gleich")
gleich_vec("x=2", "x=2", "edge: Gleichung statt Term", expect="Fehler")
gleich_vec("{1,2}", "{1,2}", "edge: Liste statt Term", expect="Fehler")

SI = "Probe"
istlsg_vec("x^2-5*x+6", "0", "x", "3", S5)
istlsg_vec("x^2-5*x+6", "0", "x", "2", S5)
istlsg_vec("x^2-5*x+6", "0", "x", "4", f"{S5} falscher Wert")
istlsg_vec("x^2+2*x-8", "0", "x", "-4", S5)
istlsg_vec("x^2-6*x+9", "0", "x", "3", f"{S5} Doppellösung")
istlsg_vec("x^2-4*x+1", "0", "x", "2+sqrt(3)", f"{S5} exakte Lösung mit Wurzel")
istlsg_vec("x^2-4*x+1", "0", "x", "2-sqrt(3)", f"{S5} exakte Lösung mit Wurzel")
istlsg_vec("x^2-4*x+1", "0", "x", "0.26794919243112", f"{S5} Lösung mit allen 14 Stellen")
istlsg_vec("x^2-4*x+1", "0", "x", "3.7320508076", f"{S5} Lösung mit 11 Stellen")
istlsg_vec("x^2-4*x+1", "0", "x", "3.732", f"{S5} gerundete Lösung")
istlsg_vec("x^2-4*x+1", "0", "x", "0.27", f"{S5} gerundete Lösung")
istlsg_vec("x^2-4*x+1", "0", "x", "3.5", f"{S5} falscher Dezimalwert")
istlsg_vec("x^2-4*x+1", "0", "x", "3.75", f"{S5} falsch gerundet")
istlsg_vec("x^2+1.5*x-2.5", "0", "x", "-2.5", f"{S5} Dezimalzahlen")
istlsg_vec("2*x^2-7*x+3", "0", "x", "1/2", S5)
istlsg_vec("3*x^2+2*x-1", "0", "x", "1/3", S5)
istlsg_vec("3*x^2+2*x-1", "0", "x", "0.33", f"{S5} gerundet")
istlsg_vec("0.5*x^2-1.2*x-3.7", "0", "x", "4.1732", f"{S5} gerundet")
istlsg_vec("0.5*x^2-1.2*x-3.7", "0", "x", "-1.77", f"{S5} gerundet")
istlsg_vec("0.5*x^2-1.2*x-3.7", "0", "x", "4.3", f"{S5} falscher Wert")
istlsg_vec("5*x^2-20", "0", "x", "-2", S5)
istlsg_vec("2^x", "8", "x", "3", S4)
istlsg_vec("3^x", "81", "x", "4", S4)
istlsg_vec("5^x", "0.04", "x", "-2", S4)
istlsg_vec("1.05^x", "2", "x", "14.2067", f"{S4} gerundet")
istlsg_vec("1.05^x", "2", "x", "14.21", f"{S4} gerundet")
istlsg_vec("1.05^x", "2", "x", "14", f"{S4} ganze Zahl ist keine Lösung")
istlsg_vec("2^x", "10", "x", "3.32", f"{S4} gerundet")
istlsg_vec("sqrt(x+1)", "x-5", "x", "8", "Wurzelgleichung: echte Lösung")
istlsg_vec("sqrt(x+1)", "x-5", "x", "3", "Wurzelgleichung: Scheinlösung")
istlsg_vec("2*x", "4048", "x", "2023", "ganze Zahl knapp daneben: keine Toleranz")
istlsg_vec("3*x+2", "11", "x", "3", "lineare Gleichung")
istlsg_vec("3*x+2", "11", "x", "2.9", "lineare Gleichung, falscher Dezimalwert")
istlsg_vec("t^2", "2*t", "t", "2", "andere Variable")
# double solutions (no sign change of l-r): a correctly rounded decimal is RICHTIG (gerundet)
istlsg_vec("9*x^2-6*x+1", "0", "x", "0.333", f"{S5} Diskriminante 0: Doppellösung 1/3 gerundet")
istlsg_vec("9*x^2-6*x+1", "0", "x", "0.33", f"{S5} Diskriminante 0: Doppellösung 1/3 gerundet")
istlsg_vec("9*x^2-6*x+1", "0", "x", "-0.333", f"{S5} Diskriminante 0: Vorzeichenfehler")
istlsg_vec("9*x^2-6*x+1", "0", "x", "0.34", f"{S5} Diskriminante 0: Doppellösung 1/3 falsch gerundet")
istlsg_vec("9*x^2-6*x+1", "0", "x", "0.33333333333333", f"{S5} Diskriminante 0: Doppellösung mit 14 Stellen")
istlsg_vec("x^2-2*sqrt(2)*x+2", "0", "x", "1.4142", f"{S5} Diskriminante 0: Doppellösung sqrt(2) gerundet")
istlsg_vec("x^2-2*sqrt(2)*x+2", "0", "x", "1.41", f"{S5} Diskriminante 0: Doppellösung sqrt(2) gerundet")
istlsg_vec("x^2-2*sqrt(2)*x+2", "0", "x", "1.42", f"{S5} Diskriminante 0: Doppellösung sqrt(2) falsch gerundet")
istlsg_vec("4*x^2-4*sqrt(3)*x+3", "0", "x", "0.866", f"{S5} Diskriminante 0: Doppellösung sqrt(3)/2 gerundet")
istlsg_vec("4*x^2-4*sqrt(3)*x+3", "0", "x", "0.867", f"{S5} Diskriminante 0: falsch gerundet")
istlsg_vec("x^2-4*x+4", "0", "x", "1.9", f"{S5} Doppellösung 2: 1.9 ist kein gerundeter Wert von 2")
istlsg_vec("x^2-4*x+4", "0", "x", "1.99999", f"{S5} Doppellösung 2: knapp daneben")
istlsg_vec("x^2-6*x+9", "0", "x", "3.0001", f"{S5} Doppellösung 3: knapp daneben")
istlsg_vec("0.25*x^2-x+1", "0", "x", "2.01", f"{S5} Doppellösung 2 mit Dezimalkoeffizienten: daneben")
istlsg_vec("x^2", "0", "x", "0.001", f"{S5} Doppellösung 0: knapp daneben")
istlsg_vec("x^2-4", "0", "x", "1.9", f"{S5} einfache Lösung 2: 1.9 ist kein gerundeter Wert von 2")
istlsg_vec("(ln(x)-1)^2", "0", "x", "2.718", f"{S4} Doppellösung e gerundet")
istlsg_vec("(ln(x)-1)^2", "0", "x", "2.71", f"{S4} Doppellösung e falsch gerundet")
# design outcomes (not computable by substitution alone)
istlsg_vec("1/(x-2)+1/(x+2)", "4/(x^2-4)", "x", "2", "Bruchgleichung: Scheinlösung (Nenner 0)", expect="FALSCH")
istlsg_vec("sqrt(x-5)", "sqrt(2*x-8)", "x", "3", "Wurzelgleichung: Scheinlösung (Radikand negativ)", expect="FALSCH")
istlsg_vec("ln(x)", "0", "x", "-1", "Logarithmus einer negativen Zahl", expect="FALSCH")
istlsg_vec("ln(x)", "0", "x", "0", "Logarithmus von 0", expect="FALSCH")
istlsg_vec("x/(x-2)", "2/(x-2)", "x", "2", "Bruchgleichung ohne Lösung (Scheinlösung x = 2)", expect="FALSCH")
istlsg_vec("x+1", "x+2", "x", "5", "edge: Gleichung nie erfüllt", expect="FALSCH")
istlsg_vec("x+1", "x+1", "x", "5", "edge: Gleichung immer erfüllt", expect="RICHTIG")
istlsg_vec("a*x", "b", "x", "b/a", "Formel umstellen: allgemeine Lösung", expect="RICHTIG")
istlsg_vec("y", "2*x+1", "x", "(y-1)/2", "Formel umstellen: allgemeine Lösung", expect="RICHTIG")
# a*(a/b) = a^2/b is not b for all a, b (counterexample a = 1, b = 2): not a general solution
assert sp.simplify(A * (A / B) - B) != 0 and (A * (A / B) - B).subs({A: 1, B: 2}) != 0
istlsg_vec("a*x", "b", "x", "a/b", "Formel falsch umgestellt: Gegenbeispiel für die Parameter", expect="FALSCH")
# complex solutions of x^2+2x+5 = 0 are -1 +- 2i: substitution gives exactly 0
assert sp.expand((-1 + 2 * sp.I) ** 2 + 2 * (-1 + 2 * sp.I) + 5) == 0
istlsg_vec("x^2+2*x+5", "0", "x", "-1+2*@i", "edge: komplexe Lösung wird eingesetzt", expect="RICHTIG")
vec("istlsg", "istlsg(x^2-5*x+6,x,3)", "edge: Term statt Gleichung", starts("Fehler"))
vec("istlsg", "x:=3:istlsg(x^2=9,x,3)", "edge: Variable hat einen Wert", starts("Fehler"))

# ------------------------------------------------------------------------------------------- output
if __name__ == "__main__":
    counts: dict[str, int] = {}
    for v in V:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    OUT.write_text("[\n" + ",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in V) + "\n]\n", encoding="utf-8")
    print(f"{len(V)} vectors -> {OUT}")
    for name in sorted(counts):
        print(f"  {name}: {counts[name]}")
