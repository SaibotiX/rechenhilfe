"""Independent reference implementation of package p02 (algebra: powers, logarithms,
quadratic equations; checkers gleich/istlsg) and generator of
tests/vectors/p02_algebra.verify.json.

Written from the usual textbook formulas, textbook examples that use them (golden ratio, zeros of
x^2-x-1, compound interest, logarithmic scales) and the semantics in CATALOG.md, independently of
the expected-value script tests/vectors/p02_algebra_expected.py.

Mathematics used:
  a^(1/n) = n-th root of a            a >= 0, n >= 2 (negative radicand: odd n -> real root)
  (a+b)^n = sum_{k=0}^{n} C(n,k) a^(n-k) b^k          (written out here, not sympy.expand)
  x = log_a(b)  <=>  a^x = b            a, b > 0, a != 1   -> x = ln(b)/ln(a)
  lg(b) = log_10(b);  ld(b) = log_2(b)
  x^2+p*x+q = 0:   x_1,2 = -p/2 -+ sqrt((p/2)^2 - q)
  a*x^2+b*x+c = 0: x_1,2 = (-b -+ sqrt(b^2-4ac)) / (2a),  a != 0
  Vieta: x1+x2 = -p, x1*x2 = q
  x^2+p*x+q = (x-x1)*(x-x2)
Conventions chosen here (the textbook formulas leave them open):
  * x1 <= x2 for real solutions; for complex solutions x1 is the one with negative imaginary part
    (the usual textbook convention);
  * Scheitel (xs, ys) = (-b/(2a), f(xs)) evaluated directly as a*xs^2+b*xs+c;
  * checkers: gleich -> RICHTIG iff a-b is identically 0 (letters a..z: for positive values,
    as the catalog prescribes positive test values), FALSCH iff a-b is not 0 (exact numbers are
    compared exactly, no relative tolerance for exact input), UNKLAR iff it cannot be decided
    with single-letter test values; istlsg -> RICHTIG iff v=w satisfies the equation exactly
    (complex w included, both sides must be defined), or - for a decimal w with k decimals - a
    real solution (also a double solution, D = 0) lies within half a unit of the k-th decimal
    (= w is the correctly rounded solution; trailing zeros do not count because a calculator decimal
    does not keep them: 14.20 is 14.2); FALSCH otherwise; a symbolic w (Formel umstellen) is
    RICHTIG iff the equation is satisfied identically, else FALSCH;
  * potenzcheck: the catalog's third row "Gemeinsamer Nenner" has 18 characters, CONVENTIONS §4
    allows 16 -> the shortened label "Auf einen Nenner" is expected;
  * the numbers of the textbook examples are re-computed here and checked against hand-calculated
    values (self-check below).

Run:  .venv/bin/python tests/reference/p02_algebra_ref.py
      (writes tests/vectors/p02_algebra.verify.json; fixed random seed)
"""
from __future__ import annotations

import json
import math
import random
import re
from pathlib import Path

import mpmath as mp
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, rationalize, standard_transformations

mp.mp.dps = 60
SEED = 20261202
ERR = "Fehler"
OUT = Path(__file__).resolve().parents[1] / "vectors" / "p02_algebra.verify.json"

# =====================================================================================
# Parsing of calculator keyboard text into exact sympy objects (decimals -> exact rationals of the
# typed digits, as the calculator's decimal model stores them).
# =====================================================================================
_TRANS = standard_transformations + (rationalize,)


def _log(x, base=10):
    return sp.log(x) / sp.log(base)


def P(text: str, positive: bool = False):
    """calculator text -> sympy (equations -> sp.Eq, lists -> python list)."""
    t = text.strip()
    t = t.replace("@i", "I").replace("@e", "E").replace("^", "**")
    names = set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", t)) - {"I", "E", "sqrt", "ln", "log", "pi",
                                                              "exp", "abs", "sin", "cos", "tan"}
    loc = {n: sp.Symbol(n, positive=True) if positive else sp.Symbol(n) for n in names}
    loc.update({"ln": sp.log, "log": _log, "sqrt": sp.sqrt, "pi": sp.pi, "exp": sp.exp,
                "abs": sp.Abs, "I": sp.I, "E": sp.E})
    if t.startswith("{"):
        return [P(p, positive) for p in t[1:-1].split(",")]
    # equation: split on a single '=' that is not part of <=, >=
    m = re.split(r"(?<![<>/])=(?!=)", t)
    if len(m) == 2:
        return sp.Eq(parse_expr(m[0], local_dict=loc, transformations=_TRANS, evaluate=True),
                     parse_expr(m[1], local_dict=loc, transformations=_TRANS, evaluate=True),
                     evaluate=False)
    return parse_expr(t, local_dict=loc, transformations=_TRANS)


def ctext(e) -> str:
    """sympy -> calculator keyboard text (for 'equals' checks)."""
    s = sp.sstr(sp.sympify(e), order="lex")
    s = s.replace("**", "^")
    s = re.sub(r"\bI\b", "@i", s)
    s = re.sub(r"\bE\b", "@e", s)
    s = s.replace("log(", "ln(")
    return s


def num(e) -> complex:
    """high-precision numeric value of an exact sympy number"""
    v = sp.N(sp.sympify(e), 40)
    return complex(v)


def jnum(e):
    """JSON number / complex for a 'value' check"""
    z = num(e)
    if abs(z.imag) <= 1e-30 * max(1.0, abs(z.real)):
        return float(z.real)
    return {"re": float(z.real), "im": float(z.imag)}


# =====================================================================================
# Powers (Potenzen)
# =====================================================================================


def binomisch(a, b, n):
    """(a+b)^n = sum C(n,k) a^(n-k) b^k, n in N (the catalog's n; no closed sympy expand)"""
    if not (isinstance(n, int) and n >= 0):
        return ERR
    return sp.expand(sum(math.comb(n, k) * sp.sympify(a) ** (n - k) * sp.sympify(b) ** k
                         for k in range(n + 1)))


def nwurzel(a, n):
    """n-th root, n in N\\{0}; a >= 0 principal root; a < 0 only for odd n (real root)"""
    if not (isinstance(n, int) and n >= 1):
        return ERR
    a = sp.sympify(a)
    if a.is_number and a.is_real and a < 0:
        if n % 2 == 0:
            return ERR
        return -sp.root(-a, n)
    return sp.root(a, n)


def ausmultipl(t):
    return sp.expand(t)


def faktorisiere(t):
    return sp.factor(t)


def potenzcheck(t):
    # CATALOG.md names the third row "Gemeinsamer Nenner" (= comDenom); that text has 18 characters
    # and CONVENTIONS.md §4 limits labels to 16, so the shortened label "Auf einen Nenner" is used.
    return {"Ausmultipliziert": sp.expand(t), "Faktorisiert": sp.factor(t),
            "Auf einen Nenner": sp.cancel(sp.together(t))}


# =====================================================================================
# Logarithms (Logarithmen)  (a, b > 0, a != 1)
# =====================================================================================


def loga(a, b):
    a, b = sp.sympify(a), sp.sympify(b)
    if a <= 0 or a == 1:
        return ERR
    if b <= 0:
        return ERR
    return sp.log(b) / sp.log(a)


def lg(b):
    return loga(10, b)


def ld(b):
    return loga(2, b)


# =====================================================================================
# Quadratic equations (Quadratische Gleichungen)
# =====================================================================================


def _order(r1, r2):
    """x1 <= x2 (real) / x1 = the one with negative imaginary part (complex)"""
    z1, z2 = num(r1), num(r2)
    if abs(z1.imag) > 1e-30 or abs(z2.imag) > 1e-30:
        return (r1, r2) if z1.imag < z2.imag else (r2, r1)
    return (r1, r2) if z1.real <= z2.real else (r2, r1)


def _count(D):
    v = num(D).real
    return 2 if v > 0 else (1 if v == 0 else 0)


def quadgl(a, b, c):
    """a*x^2+b*x+c=0, a != 0"""
    a, b, c = map(sp.sympify, (a, b, c))
    if a == 0:
        return ERR
    D = b ** 2 - 4 * a * c
    r1 = (-b + sp.sqrt(D)) / (2 * a)
    r2 = (-b - sp.sqrt(D)) / (2 * a)
    x1, x2 = _order(r1, r2)
    xs = -b / (2 * a)
    ys = a * xs ** 2 + b * xs + c
    return {"Diskriminante": D, "Reelle Lösungen": _count(D), "x1": x1, "x2": x2,
            "Scheitel xs": xs, "Scheitel ys": ys}


def pqformel(p, q):
    """x^2+p*x+q=0"""
    p, q = sp.sympify(p), sp.sympify(q)
    D = (p / 2) ** 2 - q
    x1, x2 = _order(-p / 2 - sp.sqrt(D), -p / 2 + sp.sqrt(D))
    return {"Diskriminante": D, "Reelle Lösungen": _count(D), "x1": x1, "x2": x2}


def vieta(x1, x2):
    """Vieta: p = -(x1+x2), q = x1*x2"""
    x1, x2 = sp.sympify(x1), sp.sympify(x2)
    return {"p": sp.expand(-(x1 + x2)), "q": sp.expand(x1 * x2)}


def linearfaktoren(t, v):
    """leading coefficient * prod (v - x_i) over C (the product equals t)"""
    poly = sp.Poly(t, v)
    roots = sp.roots(poly, multiple=True)
    if len(roots) != poly.degree():
        roots = [sp.nsimplify(r) for r in sp.Poly(t, v).nroots(n=30)]
    out = poly.LC()
    for r in roots:
        out *= (v - r)
    return out


def loesegl(gl, v):
    """sorted list of the real solutions; 'Keine' / 'Jede' strings for no / every solution"""
    if isinstance(gl, sp.Eq) or isinstance(gl, sp.Equality):
        f = gl.lhs - gl.rhs
    else:
        f = gl
    if sp.simplify(f) == 0:
        return "Jede"
    sol = sp.solveset(sp.Eq(f, 0), v, domain=sp.S.Reals)
    if sol == sp.S.EmptySet:
        return "Keine"
    sols = sorted(list(sol), key=lambda r: float(sp.N(r, 30)))
    return sols


# =====================================================================================
# Checkers
# =====================================================================================


def gleich(a_text: str, b_text: str, rng: random.Random) -> str:
    """RICHTIG / FALSCH / UNKLAR (see module doc)"""
    if "=" in a_text or "=" in b_text or "{" in a_text + b_text or "[" in a_text + b_text:
        return ERR
    ar, br = P(a_text), P(b_text)                      # plain symbols (no assumptions)
    syms = (ar - br).free_symbols
    if not syms:
        return "RICHTIG" if sp.simplify(ar - br) == 0 else "FALSCH"
    if any(len(s.name) > 1 for s in syms):             # only a..z get test values (catalog)
        return "RICHTIG" if sp.simplify(ar - br) == 0 else "UNKLAR"
    a, b = P(a_text, positive=True), P(b_text, positive=True)
    d = a - b
    if sp.simplify(d) == 0:
        return "RICHTIG"
    for _ in range(4):
        pt = {s: sp.Rational(rng.randint(30, 300), 97) for s in d.free_symbols}
        if abs(sp.N(d.subs(pt), 40)) > sp.Float(10) ** -25:
            return "FALSCH"
    return "RICHTIG"


def _decimals(text: str):
    """number of decimals of a typed decimal number as the calculator stores it: a calculator decimal keeps
    no trailing zeros (14.20 is the number 14.2), so they cannot count"""
    m = re.fullmatch(r"-?\d+\.(\d*)", text.strip())
    if not m:
        return None
    d = m.group(1).rstrip("0")
    return len(d) if d else None


def istlsg(gl_text: str, v: str, w_text: str) -> str:
    """RICHTIG / FALSCH (see module doc)"""
    gl = P(gl_text)
    if not isinstance(gl, sp.Equality):
        return ERR
    var = sp.Symbol(v)
    f = gl.lhs - gl.rhs
    w = P(w_text)
    if w.free_symbols:
        val = sp.simplify(f.subs(var, w))
        return "RICHTIG" if val == 0 else "FALSCH"
    val = f.subs(var, w)
    if val.has(sp.zoo, sp.nan, sp.oo) or any(
            (not sp.sympify(s).subs(var, w).is_finite) for s in (gl.lhs, gl.rhs)):
        return "FALSCH"
    for side in (gl.lhs, gl.rhs):              # both sides must be defined (real or complex w)
        sv = side.subs(var, w)
        if w.is_real and not sp.N(sv, 30).is_real:
            return "FALSCH"
    if sp.simplify(sp.expand_complex(val)) == 0 or abs(sp.N(val, 50)) < sp.Float(10) ** -45:
        return "RICHTIG"
    k = _decimals(w_text)
    if k is None:
        return "FALSCH"
    half = sp.Rational(1, 2) * sp.Rational(1, 10 ** k)
    if f.is_polynomial(var):                   # also roots of even multiplicity (Doppellösung)
        poly = sp.Poly(sp.expand(f), var)
        ex = sp.roots(poly)                    # exact roots where sympy finds them
        if sum(ex.values()) == poly.degree():
            cand = [complex(sp.N(r, 40)) for r in ex]
            cand = [z.real for z in cand if abs(z.imag) < 1e-25]
        else:
            cand = [complex(r) for r in poly.nroots(n=50, maxsteps=200)]
            cand = [z.real for z in cand if abs(z.imag) < float(half) / 10]
        return "RICHTIG" if any(abs(sp.Float(r, 40) - w) <= half for r in cand) else "FALSCH"
    fl = sp.lambdify(var, f, "mpmath")
    lo, hi = mp.mpf(sp.N(w - half, 50)), mp.mpf(sp.N(w + half, 50))
    # sign change (or zero) of f inside [w - half, w + half] on a fine grid
    xs = [lo + (hi - lo) * i / 200 for i in range(201)]
    vals = [fl(x) for x in xs]
    for u, wv in zip(vals, vals[1:]):
        if mp.im(u) != 0 or mp.im(wv) != 0:
            continue
        if u == 0 or u * wv < 0:
            return "RICHTIG"
    return "FALSCH"


# =====================================================================================
# Vector generation
# =====================================================================================
VECS: list[dict] = []


def add(fn, call, source, checks):
    VECS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def val_check(e, tol="rel 1e-9", label=None):
    c = {"value": jnum(e), "tol": tol}
    if label:
        c = {"label": label, **c}
    z = num(e)
    if abs(z) < 1e-12 and tol.startswith("rel"):
        c["tol"] = "abs 1e-12"
    return c


def eq_check(e, at, label=None):
    c = {"equals": ctext(e), "at": at}
    if label:
        c = {"label": label, **c}
    return c


def startswith(s, label=None):
    c = {"startswith": s}
    if label:
        c = {"label": label, **c}
    return c


def table_checks(tab: dict, labels=None, tol="rel 1e-9"):
    out = []
    for k, v in tab.items():
        if labels and k not in labels:
            continue
        out.append(val_check(v, tol, k))
    return out


def sym_table_checks(tab: dict, at, labels=None):
    out = []
    for k, v in tab.items():
        if labels and k not in labels:
            continue
        if sp.sympify(v).free_symbols:
            out.append(eq_check(v, at, k))
        else:
            out.append(val_check(v, "rel 1e-9", k))
    return out


X, Y, A, B, T = sp.symbols("x y a b t")


# ------------------------------------------------------------------------------- gleich
def gen_gleich(rng):
    fn = "gleich"
    cases = [
        ("(a+b)^2", "a^2+2*a*b+b^2", "Lehrbuch: Binomische Formeln"),
        ("(a-b)^2", "a^2-2*a*b+b^2", "Lehrbuch: Binomische Formeln"),
        ("(a+b)*(a-b)", "a^2-b^2", "Lehrbuch: Binomische Formeln"),
        ("(a-b)^2", "a^2-b^2", "Lehrbuch: typischer Fehler: (a-b)^2 ist nicht a^2-b^2"),
        ("(a+b)^2", "a^2+b^2", "Lehrbuch: typischer Fehler: binomische Formel ohne 2ab"),
        ("(a-b)^3", "a^3-3*a^2*b+3*a*b^2-b^3", "Lehrbuch: (a-b)^n mit n=3"),
        ("a^r*a^s", "a^(r+s)", "Lehrbuch: Rechenregeln"),
        ("a^r/a^s", "a^(r-s)", "Lehrbuch: Rechenregeln"),
        ("(a^r)^s", "a^(r*s)", "Lehrbuch: Rechenregeln (a > 0)"),
        ("(a*b)^r", "a^r*b^r", "Lehrbuch: Rechenregeln"),
        ("(a/b)^r", "a^r/b^r", "Lehrbuch: Rechenregeln"),
        ("a^(-n)", "(1/a)^n", "Lehrbuch: Potenzen"),
        ("a^(-3)", "1/a^3", "Lehrbuch: Potenzen n=3"),
        ("sqrt(a*b)", "sqrt(a)*sqrt(b)", "Lehrbuch: Wurzelregeln n=2"),
        ("sqrt(a/b)", "sqrt(a)/sqrt(b)", "Lehrbuch: Wurzelregeln n=2"),
        ("(a^(1/3))^(1/2)", "a^(1/6)", "Lehrbuch: Wurzelregeln m=3, n=2"),
        ("(a^(1/3))^2", "a^(2/3)", "Lehrbuch: Wurzelregeln /"),
        ("a^(-2/3)", "1/a^(2/3)", "Lehrbuch: Potenzen"),
        ("ln(b*c)", "ln(b)+ln(c)", "Lehrbuch: Logarithmen (Basis e)"),
        ("log(b/c,a)", "log(b,a)-log(c,a)", "Lehrbuch: Logarithmen"),
        ("log(b^r,a)", "r*log(b,a)", "Lehrbuch: Logarithmen"),
        ("a^(log(b,a))", "b", "Lehrbuch: Logarithmen"),
        ("log(b,a)", "ln(b)/ln(a)", "Lehrbuch: Basiswechsel (abgeleitet,)"),
        ("log(b*c,a)", "log(b,a)*log(c,a)", "Lehrbuch: typischer Fehler: log(b*c) ist nicht log(b)*log(c)"),
        ("2^10", "1024", "Lehrbuch: Zahl: 2^10"),
        ("2^31", "2147483648", "Lehrbuch: Zahl: große Potenz richtig"),
        ("2^31", "2147483647", "Lehrbuch: Zahl: große Potenz um 1 falsch (exakte Zahlen, keine Toleranz)"),
        ("3^20", "3486784400", "Lehrbuch: Zahl: große Potenz um 1 falsch (exakte Zahlen, keine Toleranz)"),
        ("1000000000", "1000000001", "edge: exakte ganze Zahlen mit 10 Stellen, Differenz 1"),
        ("7^12", "13841287200", "Lehrbuch: Zahl: 7^12 = 13841287201, Tippfehler in der letzten Stelle"),
        ("(x+10)^10", ctext(binomisch(X, 10, 10) + 1), "Lehrbuch: (x+10)^10 mit falschem konstantem Glied"),
        ("(x+10)^10", ctext(binomisch(X, 10, 10)), "Lehrbuch: (x+10)^10 richtig ausmultipliziert"),
        ("8^(2/3)", "4", "Lehrbuch"),
        ("27^(4/3)", "81", "Lehrbuch"),
        ("16^(-3/4)", "1/8", "Lehrbuch"),
        ("sqrt(2)*sqrt(8)", "4", "Lehrbuch"),
        ("sqrt(8)", "2*sqrt(2)", "Lehrbuch: Wurzel teilweise ziehen"),
        ("log(8,2)", "3", "Lehrbuch"),
        ("1/3", "0.3333", "Dezimalzahl gerundet ist nicht gleich"),
        ("0.1+0.2", "0.3", "Dezimalzahlen exakt gleich"),
        ("1.5*x+0.5*x", "2*x", "Dezimalkoeffizienten"),
        ("1000000000*x", "1000000001*x", "edge: exakte Koeffizienten mit 10 Stellen, Differenz x"),
        ("(x-1)*(x+1)/(x-1)", "x+1", "Bruchterm gekürzt"),
        ("1/x+1/y", "(x+y)/(x*y)", "Bruchterme auf gemeinsamen Nenner"),
        ("sqrt(ab^2)", "ab", "edge: Variable mit zwei Buchstaben, CAS kann nicht entscheiden"),
    ]
    for a, b, src in cases:
        exp = gleich(a, b, rng)
        add(fn, f"gleich({a},{b})", src, [startswith(exp)])
    # random binomial identities (typical values)
    for i in range(6):
        c1, c2 = rng.choice([1, 2, 3, 4, 5, -2, -3]), rng.choice([1, 2, 3, 5, 7, -1, -4])
        n = rng.randint(2, 4)
        lhs = f"({c1}*x{c2:+d})^{n}"
        rhs_e = binomisch(c1 * X, c2, n)
        if i % 2:
            rhs_e = rhs_e + rng.choice([1, -1, 2])
        rhs = ctext(rhs_e)
        exp = gleich(lhs, rhs, rng)
        add(fn, f"gleich({lhs},{rhs})", f"zufällig (seed {SEED}, Binom #{i + 1})", [startswith(exp)])
    # angle mode: sin(30)+sin(pi/6) = 1 holds in neither mode (degree: sin(pi/6 deg) != 1/2, radian:
    # sin(30 rad) != 1/2), so the verdict is FALSCH in every document mode; a trig term must carry the
    # angle-mode note of the function (hinweis / zzwm), also on the purely numeric path
    deg = math.sin(math.radians(30)) + math.sin(math.radians(math.pi / 6))
    rad = math.sin(30) + math.sin(math.pi / 6)
    assert abs(deg - 1) > 1e-3 and abs(rad - 1) > 1e-3
    add(fn, "gleich(sin(30)+sin(pi/6),1)", "Lehrbuch: Winkel: Grad und Bogenmaß gemischt", [startswith("FALSCH")])
    # in Approximate mode the arguments are decimals without sin before the call: no note possible
    add(fn, "when(getMode(5)=2,true,inString(gleich(sin(30)+sin(pi/6),1),\"Winkel\")>0)",
        "Winkelmodus-Hinweis auch bei reinen Zahlen (im Approximate-Modus sind die Argumente schon vor dem Aufruf "
        "Dezimalzahlen ohne sin)",
        [{"bool": True}])
    add(fn, "gleich(x=1,x)", "edge: Gleichung statt Term", [startswith(ERR)])
    add(fn, "gleich({1,2},{1,2})", "edge: Liste statt Term", [startswith(ERR)])


# ------------------------------------------------------------------------------- istlsg
def gen_istlsg(rng):
    fn = "istlsg"
    cases = [
        ("x^2-5*x+6=0", "x", "3", "Lehrbuch"),
        ("x^2-5*x+6=0", "x", "2", "Lehrbuch"),
        ("x^2-5*x+6=0", "x", "1", "Lehrbuch: falscher Wert"),
        ("x^2-x-1=0", "x", "(1+sqrt(5))/2", "Lehrbuch: Nullstellen von x^2-x-1 (exakt)"),
        ("x^2-x-1=0", "x", "(1-sqrt(5))/2", "Lehrbuch: Nullstellen von x^2-x-1 (exakt)"),
        ("x^2-x-1=0", "x", "1.618", "Lehrbuch: gerundet auf 3 Dezimalen"),
        ("x^2-x-1=0", "x", "-0.618", "Lehrbuch: gerundet auf 3 Dezimalen"),
        ("x^2-x-1=0", "x", "1.62", "Lehrbuch: gerundet auf 2 Dezimalen"),
        ("t^2=t+1", "t", "1.618034", "Lehrbuch: goldener Schnitt t = 1.618034"),
        ("x^2-x-1=0", "x", "-1.618", "Lehrbuch: Vorzeichenfehler"),
        ("2*x^2-7*x+3=0", "x", "1/2", "Lehrbuch"),
        ("2*x^2-7*x+3=0", "x", "0.5", "Lehrbuch: als Dezimalzahl"),
        ("0.5*x^2-1.2*x-3.7=0", "x", "4.17", "Lehrbuch: gerundet"),
        ("0.5*x^2-1.2*x-3.7=0", "x", "-1.773", "Lehrbuch: gerundet"),
        ("0.5*x^2-1.2*x-3.7=0", "x", "-1.78", "Lehrbuch: falsch gerundet"),
        ("-x^2+4*x-4=0", "x", "2", "Lehrbuch: Doppellösung"),
        ("9*x^2-6*x+1=0", "x", "0.333", "Lehrbuch: Diskriminante 0: Doppellösung 1/3 gerundet"),
        ("9*x^2-6*x+1=0", "x", "0.33", "Lehrbuch: Diskriminante 0: Doppellösung 1/3 gerundet"),
        ("9*x^2-6*x+1=0", "x", "0.34", "Lehrbuch: Diskriminante 0: Doppellösung 1/3 falsch gerundet"),
        ("x^2-2*sqrt(2)*x+2=0", "x", "1.4142", "Lehrbuch: Diskriminante 0: Doppellösung sqrt(2) gerundet"),
        ("x^2-6*x+9=0", "x", "3.0001", "Lehrbuch: knapp neben der Doppellösung 3"),
        ("x^2+2*x+5=0", "x", "-1+2*@i", "Lehrbuch: komplexe Lösung (aus pqformel/quadgl)"),
        ("x^2+2*x+5=0", "x", "-1-2*@i", "Lehrbuch: komplexe Lösung (aus pqformel/quadgl)"),
        ("x^2+2*x+5=0", "x", "-1+@i", "Lehrbuch: falsche komplexe Zahl"),
        ("2^x=8", "x", "3", "Lehrbuch"),
        ("5^x=0.04", "x", "-2", "Lehrbuch"),
        ("2^x=10", "x", "3.3219", "Lehrbuch: gerundet"),
        ("1.05^x=2", "x", "14.21", "Lehrbuch: gerundet"),
        ("1.05^x=2", "x", "14.2", "Lehrbuch: gerundet auf 1 Dezimale"),
        ("1.05^x=2", "x", "14.3", "Lehrbuch: 14.2067 ist auf 1 Dezimale 14.2, nicht 14.3"),
        ("1.05^x=2", "x", "14.20", "Lehrbuch: 14.20 ist für den Rechner die Zahl 14.2 (richtig auf 1 Dezimale)"),
        ("1.05^x=2", "x", "14.22", "Lehrbuch: auf 2 Dezimalen ist es 14.21, nicht 14.22"),
        ("x^3=-8", "x", "-2", "Lehrbuch: negative Zahl"),
        ("x^2=0", "x", "0", "edge: Null"),
        ("x^2=0", "x", "0.001", "edge: knapp neben der Doppellösung 0"),
        ("x^2=2", "x", "sqrt(2)", "Lehrbuch: exakte Wurzel"),
        ("x^2=2", "x", "1.41", "Lehrbuch: gerundet"),
        ("x+1=10^10", "x", "10^10", "edge: große ganze Zahl um 1 falsch"),
        ("2*x=2000000001", "x", "1000000000", "edge: große ganze Zahl falsch (Lösung 1000000000.5)"),
        ("x=10^13+1", "x", "10^13", "edge: sehr große ganze Zahl um 1 falsch"),
        ("1/x=4", "x", "0.25", "Bruchgleichung"),
        ("x/(x-2)=2/(x-2)", "x", "2", "Bruchgleichung: Scheinlösung (Nenner 0)"),
        ("sqrt(x+1)=x-5", "x", "8", "Wurzelgleichung: echte Lösung"),
        ("sqrt(x+1)=x-5", "x", "3", "Wurzelgleichung: Scheinlösung"),
        ("a*x=b", "x", "b/a", "Formel umstellen: richtig"),
        ("y=2*x+1", "x", "(y-1)/2", "Formel umstellen: richtig"),
        ("a*x=b", "x", "a/b", "Formel umstellen: falsch umgestellt"),
        ("y=2*x+1", "x", "(y+1)/2", "Formel umstellen: falsch umgestellt"),
    ]
    for gl, v, w, src in cases:
        exp = istlsg(gl, v, w)
        add(fn, f"istlsg({gl},{v},{w})", src, [startswith(exp)])
    # random linear equations c1*x+c2=c3 with integer solution (typical values)
    for i in range(5):
        sol = rng.randint(-20, 20)
        c1 = rng.choice([2, 3, 4, 5, 7, -3, -6])
        c2 = rng.randint(-30, 30)
        c3 = c1 * sol + c2
        w = sol if i % 2 == 0 else sol + rng.choice([1, -1])
        gl = f"{c1}*x+{c2}={c3}".replace("+-", "-")
        exp = istlsg(gl, "x", str(w))
        add(fn, f"istlsg({gl},x,{w})", f"zufällig (seed {SEED}, lineare Gleichung #{i + 1})", [startswith(exp)])
    add(fn, "istlsg(x^2-5*x+6,x,3)", "edge: Term statt Gleichung", [startswith(ERR)])
    add(fn, "x:=3:istlsg(x^2=9,x,3)", "edge: Variable hat einen Wert", [startswith(ERR)])


# ------------------------------------------------------------------------------- binomisch
def gen_binomisch(rng):
    fn = "binomisch"
    sym_cases = [
        ("2*x", "3", 2, "Lehrbuch"),
        ("2*x", "-3", 2, "Lehrbuch"),
        ("x", "2", 4, "Lehrbuch"),
        ("x", "-2", 4, "Lehrbuch"),
        ("2*x", "-3", 3, "Lehrbuch"),
        ("x", "y", 5, "Lehrbuch"),
        ("a", "b", 2, "Lehrbuch: allgemein"),
        ("a", "-b", 2, "Lehrbuch: allgemein"),
        ("a", "-b", 7, "Lehrbuch: allgemein, n=7"),
        ("0.5*x", "2", 3, "Dezimalkoeffizient"),
        ("x", "1", 30, "edge: größtes erlaubtes n"),
        ("x^2", "-1/x", 3, "Potenzen mit negativen Exponenten"),
    ]
    for a, b, n, src in sym_cases:
        e = binomisch(P(a), P(b), n)
        at = {s.name: [1.3, 0.7, 1.1][i] for i, s in enumerate(sorted(sp.sympify(e).free_symbols, key=str))}
        add(fn, f"binomisch({a},{b},{n})", src, [eq_check(e, at)])
    num_cases = [
        ("2", "3", 5, "Lehrbuch"),
        ("5", "-2", 4, "Lehrbuch"),
        ("1.5", "0.5", 3, "Lehrbuch"),
        ("2", "3", 0, "Lehrbuch: n=0"),
        ("3", "4", 2, "Lehrbuch"),
        ("7", "-2", 2, "Lehrbuch"),
        ("1", "1", 30, "edge: 2^30"),
        ("-3", "1", 3, "negative Basis"),
    ]
    for a, b, n, src in num_cases:
        e = binomisch(P(a), P(b), n)
        add(fn, f"binomisch({a},{b},{n})", src, [val_check(e)])
    for i in range(5):
        c1 = rng.choice([1, 2, 3, -1, -2, 4])
        c2 = rng.choice([1, 2, 3, 5, -1, -3, -5])
        n = rng.randint(0, 6)
        e = binomisch(c1 * X, c2, n)
        call = f"binomisch({c1}*x,{c2},{n})"
        chk = eq_check(e, {"x": 1.3}) if sp.sympify(e).free_symbols else val_check(e)
        add(fn, call, f"zufällig (seed {SEED}, #{i + 1})", [chk])
    for call, src in [("binomisch(x,2,-1)", "edge: n negativ"), ("binomisch(x,2,2.5)", "edge: n keine ganze Zahl"),
                      ("binomisch(x,2,n)", "edge: n ist keine Zahl")]:
        add(fn, call, src, [startswith(ERR)])


# ------------------------------------------------------------------------------- nwurzel
def gen_nwurzel(rng):
    fn = "nwurzel"
    cases = [
        ("81", 4, "Lehrbuch"),
        ("32", 5, "Lehrbuch"),
        ("125", 3, "Lehrbuch"),
        ("2", 2, "Lehrbuch"),
        ("10", 3, "Lehrbuch"),
        ("8^2", 3, "Lehrbuch"),
        ("27^4", 3, "Lehrbuch"),
        ("5^3", 4, "Lehrbuch"),
        ("64", 6, "Lehrbuch"),
        ("10", 6, "Lehrbuch"),
        ("9/16", 2, "Lehrbuch"),
        ("2397.61/1398.98", 7, "Lehrbuch: q = (2397.61/1398.98)^(1/7)"),
        ("-8", 3, "negative Zahl, ungerade Wurzel (dokumentiert: reelle Lösung)"),
        ("-32", 5, "negative Zahl, ungerade Wurzel"),
        ("0", 3, "edge: Null"),
        ("2.25", 2, "Dezimalzahl"),
        ("0.001", 3, "Dezimalzahl < 1"),
        ("10^30", 3, "große Zahl"),
        ("2^100", 10, "große Zahl"),
        ("7", 1, "edge: n = 1"),
    ]
    for a, n, src in cases:
        e = nwurzel(P(a), n)
        add(fn, f"nwurzel({a},{n})", src, [val_check(e)])
    for i in range(5):
        r = rng.randint(2, 9)
        n = rng.randint(2, 5)
        add(fn, f"nwurzel({r ** n},{n})", f"zufällig (seed {SEED}, Potenz #{i + 1})", [val_check(nwurzel(r ** n, n))])
    for i in range(4):
        a = rng.randint(2, 500)
        n = rng.randint(2, 7)
        add(fn, f"nwurzel({a},{n})", f"zufällig (seed {SEED}, #{i + 1})", [val_check(nwurzel(a, n))])
    add(fn, "nwurzel(x^6,3)", "Term unter der Wurzel", [eq_check(sp.Symbol("x", positive=True) ** 2, {"x": 1.3})])
    for call, src in [("nwurzel(-16,4)", "edge: gerade Wurzel aus negativer Zahl"), ("nwurzel(8,0)", "edge: n = 0"),
                      ("nwurzel(8,-3)", "edge: n negativ"), ("nwurzel(8,2.5)", "edge: n keine ganze Zahl")]:
        add(fn, call, src, [startswith(ERR)])


# ------------------------------------------------------------------------------- ausmultipl
def gen_ausmultipl(rng):
    fn = "ausmultipl"
    cases = [
        ("(2*x+3)^2", "Lehrbuch"), ("(2*x-3)^2", "Lehrbuch"),
        ("(2*x-3)*(2*x+3)", "Lehrbuch"), ("(x+2)^4", "Lehrbuch"),
        ("(x-2)^4", "Lehrbuch"), ("(2*x-3)^3", "Lehrbuch"),
        ("(x+y)^5", "Lehrbuch"), ("(a+b)*(a-b)", "Lehrbuch: allgemein"),
        ("(x-2)*(x-3)", "Lehrbuch: Linearfaktoren ausmultiplizieren"),
        ("2*(x-1/2)*(x-3)", "Lehrbuch: mit Leitkoeffizient"),
        ("(0.5*x+1)^2", "Dezimalkoeffizient"), ("(x^2+1)*(x^2-1)", "Polynom 4. Grades"),
    ]
    for t, src in cases:
        e = ausmultipl(P(t))
        at = {s.name: [1.3, 0.7][i] for i, s in enumerate(sorted(e.free_symbols, key=str))}
        add(fn, f"ausmultipl({t})", src, [eq_check(e, at)])
    add(fn, "ausmultipl(3*(4+5))", "edge: Zahl", [val_check(27)])
    add(fn, "ausmultipl(-2*(x-4))", "edge: negatives Vorzeichen", [eq_check(ausmultipl(P("-2*(x-4)")), {"x": 1.3})])
    for i in range(4):
        r1, r2, r3 = rng.randint(-6, 6), rng.randint(-6, 6), rng.randint(1, 4)
        t = f"({r3}*x-({r1}))*(x-({r2}))"
        add(fn, f"ausmultipl({t})", f"zufällig (seed {SEED}, #{i + 1})", [eq_check(ausmultipl(P(t)), {"x": 1.3})])


# ------------------------------------------------------------------------------- faktorisiere
def gen_faktorisiere(rng):
    fn = "faktorisiere"
    cases = [
        ("x^2-5*x+6", "Lehrbuch"), ("4*x^2+12*x+9", "Lehrbuch: rückwärts"),
        ("4*x^2-9", "Lehrbuch: rückwärts"), ("a^2-2*a*b+b^2", "Lehrbuch: rückwärts"),
        ("x^2-x-6", "Lehrbuch"), ("x^2+6*x+9", "Lehrbuch"),
        ("2*x^2-7*x+3", "Lehrbuch"), ("x^3-x", "Herausheben und binomische Formel"),
        ("x^4-16", "zweimal binomische Formel"),
    ]
    for t, src in cases:
        e = faktorisiere(P(t))
        at = {s.name: [1.3, 0.7][i] for i, s in enumerate(sorted(e.free_symbols, key=str))}
        add(fn, f"faktorisiere({t})", src, [eq_check(e, at)])
    for t, src in [("12", "Primfaktoren"), ("360", "Primfaktoren"), ("-12", "negative Zahl"),
                   ("3/4", "edge: Bruch"), ("0", "edge: Null"), ("2^10*3^5", "große Zahl")]:
        add(fn, f"faktorisiere({t})", src, [val_check(P(t))])
    for i in range(4):
        r1, r2 = rng.randint(-7, 7), rng.randint(-7, 7)
        t = ctext(sp.expand((X - r1) * (X - r2)))
        add(fn, f"faktorisiere({t})", f"zufällig (seed {SEED}, #{i + 1})", [eq_check(faktorisiere(P(t)), {"x": 1.3})])


# ------------------------------------------------------------------------------- potenzcheck
def gen_potenzcheck(rng):
    fn = "potenzcheck"
    L2 = ["Ausmultipliziert", "Faktorisiert"]
    cases = [
        ("(a^2*b)^3/(a*b^2)", "Lehrbuch: kombiniert", None),
        ("a^3*a^4", "Lehrbuch", L2), ("a^7/a^4", "Lehrbuch", L2),
        ("(a^3)^4", "Lehrbuch", L2), ("(a*b)^4", "Lehrbuch", L2),
        ("(a/b)^3", "Lehrbuch", L2), ("a^(-2)*a^5", "Lehrbuch", L2),
        ("1/x+1/y", "Bruchterme auf gemeinsamen Nenner", None),
        ("(x+1)^2-1", "Lehrbuch", L2),
    ]
    for t, src, labels in cases:
        tab = potenzcheck(P(t))
        syms = sorted(set().union(*[sp.sympify(v).free_symbols for v in tab.values()]), key=str)
        at = {s.name: [1.3, 0.7][i] for i, s in enumerate(syms)}
        add(fn, f"potenzcheck({t})", src, sym_table_checks(tab, at, labels))
    for t, src in [("2^(-3)", "Lehrbuch"), ("2.5^(-2)", "Lehrbuch"),
                   ("8^(2/3)", "Lehrbuch"), ("(3/4)^3", "Lehrbuch"),
                   ("(2/5)^(-2)", "Lehrbuch"), ("5", "edge: Zahl")]:
        add(fn, f"potenzcheck({t})", src, table_checks(potenzcheck(P(t)), L2))
    for i in range(3):
        p, q, r, s = rng.randint(1, 4), rng.randint(1, 3), rng.randint(2, 3), rng.randint(1, 3)
        t = f"(a^{p}*b^{q})^{r}/(a^{s}*b)"
        tab = potenzcheck(P(t))
        add(fn, f"potenzcheck({t})", f"zufällig (seed {SEED}, #{i + 1})",
            sym_table_checks(tab, {"a": 1.3, "b": 0.7}, L2))


# ------------------------------------------------------------------------------- logarithms
def gen_logs(rng):
    cases = [
        ("2", "8", "Lehrbuch"), ("3", "81", "Lehrbuch"),
        ("5", "0.04", "Lehrbuch"), ("2", "10", "Lehrbuch"),
        ("1.05", "2", "Lehrbuch: Exponentialgleichung 1.05^x = 2"),
        ("3", "35", "Lehrbuch: log3(5*7)"), ("3", "5/7", "Lehrbuch"),
        ("2", "8^5", "Lehrbuch"), ("10", "2^0.5", "Lehrbuch"),
        ("7", "7^2.5", "Lehrbuch"), ("7", "7", "Lehrbuch"),
        ("7", "1", "Lehrbuch"), ("7", "1/7", "Lehrbuch"),
        ("3", "20", "Lehrbuch"), ("4", "32", "Lehrbuch: Basiswechsel"),
        ("192/12", "8/2", "edge: Reihenfolge vertauscht (Basis 16)"),
        ("8/2", "192/12", "Lehrbuch: A4: b = lg(192/12)/lg(8/2) = log_4(16)"),
        ("2", "1.135", "Lehrbuch: λ = log2(1.135)"),
        ("0.5", "8", "Basis zwischen 0 und 1"), ("10", "10^100", "große Zahl"),
    ]
    for a, b, src in cases:
        add("loga", f"loga({a},{b})", src, [val_check(loga(P(a), P(b)))])
    for i in range(4):
        a = rng.choice(["2", "3", "1.5", "0.25", "12"])
        b = rng.choice(["7", "0.3", "100", "2.75", "1/9"])
        add("loga", f"loga({a},{b})", f"zufällig (seed {SEED}, #{i + 1})", [val_check(loga(P(a), P(b)))])
    for a, b, src in [("2", "0", "Lehrbuch: log2(0)"), ("2", "-4", "Lehrbuch: log2(-4)"),
                      ("1", "5", "Lehrbuch: Basis 1"), ("-2", "8", "Lehrbuch: negative Basis"),
                      ("0", "5", "edge: Basis 0"), ("1.0", "5", "edge: Basis 1.0")]:
        add("loga", f"loga({a},{b})", src, [startswith(ERR)])

    lg_cases = [
        ("1000", "Lehrbuch"), ("2", "Lehrbuch"),
        ("0.001", "Lehrbuch"), ("50", "Lehrbuch"),
        ("1.135", "Lehrbuch: ζ = lg(1.135)"), ("4", "Lehrbuch: logarithmische Skala, Abstand 1..4 = lg(4)"),
        ("75", "Lehrbuch: doppeltlogarithmisch: lg(75)"), ("3*10^8", "Lehrbuch: lg(3·10^8)"),
        ("10^(-7)", "kleine Zahl"), ("10^50", "große Zahl"), ("1", "edge: lg(1) = 0"),
        ("sqrt(10)", "exakte Wurzel"),
    ]
    for b, src in lg_cases:
        add("lg", f"lg({b})", src, [val_check(lg(P(b)))])
    for i in range(3):
        b = rng.choice(["7", "0.3", "123.45", "2/3", "99999"])
        add("lg", f"lg({b})", f"zufällig (seed {SEED}, #{i + 1})", [val_check(lg(P(b)))])
    for b, src in [("0", "Lehrbuch: lg(0) nicht definiert"), ("-5", "Lehrbuch: lg(-5) nicht definiert"),
                   ("-0.1", "edge: negative Dezimalzahl")]:
        add("lg", f"lg({b})", src, [startswith(ERR)])

    ld_cases = [
        ("8", "Zweierpotenz"), ("1024", "Zweierpotenz"), ("0.25", "negative Hochzahl"),
        ("10", "Lehrbuch: log2(10)"), ("1.135", "Lehrbuch: λ = log2(1.135)"),
        ("1", "edge: ld(1) = 0"), ("2^(-30)", "kleine Zahl"), ("3*2^60", "große Zahl"),
        ("sqrt(2)", "exakte Wurzel"),
    ]
    for b, src in ld_cases:
        add("ld", f"ld({b})", src, [val_check(ld(P(b)))])
    for i in range(3):
        b = rng.choice(["7", "0.3", "1000", "2/3", "5.5"])
        add("ld", f"ld({b})", f"zufällig (seed {SEED}, #{i + 1})", [val_check(ld(P(b)))])
    for b, src in [("0", "edge: ld(0)"), ("-8", "edge: negative Zahl")]:
        add("ld", f"ld({b})", src, [startswith(ERR)])


# ------------------------------------------------------------------------------- quadratic equations
def gen_quadratic(rng):
    q_cases = [
        ("1", "-1", "-1", "Lehrbuch: Nullstellen von f(x) = x^2-x-1 / goldener Schnitt"),
        ("2", "-7", "3", "Lehrbuch"), ("3", "2", "-1", "Lehrbuch"),
        ("-1", "4", "-4", "Lehrbuch: a < 0, Doppellösung"),
        ("4", "4", "17", "Lehrbuch: komplex"),
        ("0.5", "-1.2", "-3.7", "Lehrbuch: Dezimalzahlen"),
        ("1", "1", "1", "Lehrbuch: komplex"), ("5", "0", "-20", "Lehrbuch: b = 0"),
        ("2", "-3", "0", "Lehrbuch: c = 0"), ("-2", "2", "12", "a < 0, zwei Lösungen"),
        ("-1", "2", "-5", "a < 0, komplex"), ("1", "0", "1", "komplex rein imaginär"),
        ("1", "-1000", "1", "große Koeffizienten"), ("-0.25", "0", "0", "Doppellösung 0"),
    ]
    for a, b, c, src in q_cases:
        tab = quadgl(P(a), P(b), P(c))
        add("quadgl", f"quadgl({a},{b},{c})", src, table_checks(tab))
    for i in range(6):
        a = rng.choice([1, 2, -1, -3, 4, 0.5])
        b = rng.randint(-9, 9)
        c = rng.randint(-9, 9)
        tab = quadgl(sp.Rational(str(a)), b, c)
        add("quadgl", f"quadgl({a},{b},{c})", f"zufällig (seed {SEED}, #{i + 1})", table_checks(tab))
    for call, src in [("quadgl(0,2,-6)", "Lehrbuch: a = 0 (linear)"), ("quadgl(0,0,1)", "edge: a = b = 0"),
                      ("quadgl(a,2,1)", "edge: Koeffizient keine Zahl")]:
        add("quadgl", call, src, [startswith(ERR)])

    pq_cases = [
        ("-5", "6", "Lehrbuch"), ("2", "-8", "Lehrbuch"),
        ("-6", "9", "Lehrbuch: Doppellösung"), ("2", "5", "Lehrbuch: komplex"),
        ("-4", "1", "Lehrbuch: 21"), ("1.5", "-2.5", "Lehrbuch"),
        ("0", "-9", "Lehrbuch: p = 0"), ("3", "0", "Lehrbuch: q = 0"),
        ("-1", "-1", "Lehrbuch: x^2-x-1 = 0 / goldener Schnitt t^2 = t+1"),
        ("-1", "-6", "Lehrbuch"), ("6", "9", "Lehrbuch"), ("-2.5", "1", "Lehrbuch"),
        ("0", "4", "komplex rein imaginär"), ("-2000", "1", "große Koeffizienten"),
    ]
    for p, q, src in pq_cases:
        # |p| >> |q|: the printed formula -p/2 - sqrt(D) loses digits by cancellation in 14-digit
        # decimal arithmetic (Approximate mode); 8 correct digits are all the textbook formula can give there
        tol = "rel 1e-7" if p == "-2000" else "rel 1e-9"
        add("pqformel", f"pqformel({p},{q})", src, table_checks(pqformel(P(p), P(q)), tol=tol))
    for i in range(5):
        p = rng.randint(-12, 12)
        q = rng.randint(-20, 20)
        add("pqformel", f"pqformel({p},{q})", f"zufällig (seed {SEED}, #{i + 1})", table_checks(pqformel(p, q)))
    add("pqformel", "pqformel(p,1)", "edge: p keine Zahl", [startswith(ERR)])

    v_cases = [
        ("2", "-5", "Lehrbuch"), ("1/2", "3", "Lehrbuch"),
        ("0.5", "3", "Lehrbuch: dezimal"),
        ("2-sqrt(3)", "2+sqrt(3)", "Lehrbuch"), ("3", "3", "Doppellösung"),
        ("-1+2*@i", "-1-2*@i", "Lehrbuch: komplexe Lösungen"), ("0", "0", "edge: Null"),
        ("(1-sqrt(5))/2", "(1+sqrt(5))/2", "Lehrbuch: x^2-x-1"), ("-1000", "0.001", "große/kleine Werte"),
    ]
    for x1, x2, src in v_cases:
        add("vieta", f"vieta({x1},{x2})", src, table_checks(vieta(P(x1), P(x2))))
    add("vieta", "vieta(a,b)", "allgemein", sym_table_checks(vieta(A, B), {"a": 1.3, "b": 0.7}))
    for i in range(4):
        x1 = sp.Rational(rng.randint(-20, 20), rng.choice([1, 2, 4]))
        x2 = sp.Rational(rng.randint(-20, 20), rng.choice([1, 3]))
        add("vieta", f"vieta({x1},{x2})", f"zufällig (seed {SEED}, #{i + 1})", table_checks(vieta(x1, x2)))


# ------------------------------------------------------------------------------- linearfaktoren
def gen_linearfaktoren(rng):
    fn = "linearfaktoren"
    cases = [
        ("x^2-x-6", "x", "Lehrbuch"), ("x^2+6*x+9", "x", "Lehrbuch"),
        ("x^2-2.5*x+1", "x", "Lehrbuch"), ("2*x^2-7*x+3", "x", "Lehrbuch: mit Leitkoeffizient"),
        ("x^2+2*x+5", "x", "Lehrbuch: komplex"), ("x^2-x-1", "x", "Lehrbuch: x^2-x-1"),
        ("x^2-2", "x", "irrationale Nullstellen"), ("t^2-4", "t", "andere Variable"),
        ("x^3-6*x^2+11*x-6", "x", "Polynom 3. Grades"), ("x^3-1", "x", "Polynom 3. Grades, komplex"),
        ("-x^2+4*x-4", "x", "Lehrbuch: a < 0"),
    ]
    for t, v, src in cases:
        e = linearfaktoren(P(t), sp.Symbol(v))
        add(fn, f"linearfaktoren({t},{v})", src, [eq_check(sp.expand(e), {v: 1.3})])
    for i in range(3):
        r1, r2, lc = rng.randint(-6, 6), rng.randint(-6, 6), rng.choice([1, 2, -1, 3])
        t = ctext(sp.expand(lc * (X - r1) * (X - r2)))
        add(fn, f"linearfaktoren({t},x)", f"zufällig (seed {SEED}, #{i + 1})", [eq_check(sp.expand(P(t)), {"x": 1.3})])
    add(fn, "linearfaktoren(x^2-1,5)", "edge: v ist keine Variable", [startswith(ERR)])
    add(fn, "x:=3:linearfaktoren(x^2-1,x)", "edge: Variable hat einen Wert", [startswith(ERR)])


# ------------------------------------------------------------------------------- loesegl
def gen_loesegl(rng):
    fn = "loesegl"
    cases = [
        ("x^2-5*x+6=0", "x", "Lehrbuch"), ("x^2-x-1=0", "x", "Lehrbuch: Nullstellen von x^2-x-1"),
        ("t^2=t+1", "t", "Lehrbuch: goldener Schnitt"), ("2*x^2-7*x+3=0", "x", "Lehrbuch"),
        ("3*x^2+2*x-1=0", "x", "Lehrbuch"), ("-x^2+4*x-4=0", "x", "Lehrbuch: Doppellösung"),
        ("0.5*x^2-1.2*x-3.7=0", "x", "Lehrbuch: Dezimalzahlen"), ("5*x^2-20=0", "x", "Lehrbuch"),
        ("2^x=10", "x", "Lehrbuch"), ("1.05^x=2", "x", "Lehrbuch"),
        ("3^x=81", "x", "Lehrbuch"), ("x^3=-8", "x", "Lehrbuch: negative Zahl"),
        ("x^4-5*x^2+4=0", "x", "biquadratisch"), ("x^2-5*x+6", "x", "Term ohne = (wird = 0 gesetzt)"),
        ("sqrt(x+1)=x-5", "x", "Wurzelgleichung mit Scheinlösung 3"), ("x^2=2", "x", "irrationale Lösungen"),
    ]
    for gl, v, src in cases:
        sols = loesegl(P(gl), sp.Symbol(v))
        assert isinstance(sols, list), (gl, sols)
        add(fn, f"loesegl({gl},{v})", src, [{"list": [jnum(s) for s in sols], "tol": "rel 1e-9"}])
    for i in range(5):
        r1, r2 = rng.randint(-9, 9), rng.randint(-9, 9)
        while r2 == r1:
            r2 = rng.randint(-9, 9)
        lc = rng.choice([1, 2, -1, -3])
        gl = ctext(sp.expand(lc * (X - r1) * (X - r2))) + "=0"
        sols = loesegl(P(gl), X)
        add(fn, f"loesegl({gl},x)", f"zufällig (seed {SEED}, #{i + 1})", [{"list": [jnum(s) for s in sols], "tol": "rel 1e-9"}])
    for gl, exp, src in [("x^2+2*x+5=0", "Keine", "Lehrbuch: keine reelle Lösung"),
                         ("x+1=x+2", "Keine", "edge: nie erfüllt"), ("x+1=x+1", "Jede", "edge: immer erfüllt"),
                         ("2*(x+1)=2*x+2", "Jede", "edge: immer erfüllt (nach Ausmultiplizieren)")]:
        r = loesegl(P(gl), X)
        assert r == exp, (gl, r)
        add(fn, f"loesegl({gl},x)", src, [startswith(exp)])
    add(fn, "loesegl(x^2<4,x)", "edge: Ungleichung", [startswith(ERR)])
    add(fn, "x:=3:loesegl(x^2=9,x)", "edge: Variable hat einen Wert", [startswith(ERR)])


def main():
    rng = random.Random(SEED)
    gen_gleich(rng)
    gen_istlsg(rng)
    gen_binomisch(rng)
    gen_nwurzel(rng)
    gen_ausmultipl(rng)
    gen_faktorisiere(rng)
    gen_potenzcheck(rng)
    gen_logs(rng)
    gen_quadratic(rng)
    gen_linearfaktoren(rng)
    gen_loesegl(rng)
    text = "[\n" + ",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VECS) + "\n]\n"
    OUT.write_text(text, encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"wrote {len(VECS)} vectors to {OUT}")
    print(counts)


# --------------------------------------------------------------------------- self-checks
def _selfcheck():
    """cross-checks of the reference against independently hand-calculated textbook numbers"""
    assert binomisch(2, 3, 5) == 3125 and binomisch(5, -2, 4) == 81
    assert binomisch(X, Y, 5).coeff(X, 2) == 10 * Y ** 3
    assert nwurzel(81, 4) == 3 and nwurzel(-8, 3) == -2 and nwurzel(-16, 4) == ERR
    assert abs(num(nwurzel(sp.Rational("2397.61") / sp.Rational("1398.98"), 7)).real - 1.0800002654086023) < 1e-15
    assert abs(num(loga(sp.Rational("1.05"), 2)).real - 14.206699082890474) < 1e-12
    assert abs(num(ld(sp.Rational("1.135"))).real - 0.1826922975161903) < 1e-15
    assert abs(num(lg(sp.Rational("1.135"))).real - 0.05499586152914153) < 1e-16
    assert abs(num(lg(4)).real - 0.6020599913) < 1e-10 and abs(num(lg(75)).real - 1.875061263) < 1e-9
    assert sp.simplify(loga(sp.Rational(8, 2), sp.Rational(192, 12)) - 2) == 0
    assert abs(num(lg(3 * 10 ** 8)).real * 90.15151104 - 764.2252904) < 1e-6
    t = quadgl(1, -1, -1)
    assert abs(num(t["x2"]).real - 1.618033988749895) < 1e-15 and t["Scheitel ys"] == sp.Rational(-5, 4)
    t = quadgl(sp.Rational("0.5"), sp.Rational("-1.2"), sp.Rational("-3.7"))
    assert abs(num(t["x1"]).real + 1.773213749463701) < 1e-13 and abs(num(t["Diskriminante"]).real - 8.84) < 1e-13
    t = quadgl(4, 4, 17)
    assert num(t["x1"]) == complex(-0.5, -2) and t["Reelle Lösungen"] == 0
    t = pqformel(2, 5)
    assert num(t["x1"]) == complex(-1, -2) and num(t["x2"]) == complex(-1, 2)
    assert vieta(2, -5) == {"p": 3, "q": -10}
    assert loesegl(P("x^2-x-1=0"), X) == [(1 - sp.sqrt(5)) / 2, (1 + sp.sqrt(5)) / 2]
    assert istlsg("1.05^x=2", "x", "14.21") == "RICHTIG" and istlsg("1.05^x=2", "x", "14.3") == "FALSCH"
    assert istlsg("x^2+2*x+5=0", "x", "-1+2*@i") == "RICHTIG"
    assert istlsg("9*x^2-6*x+1=0", "x", "0.333") == "RICHTIG" and istlsg("x^2-6*x+9=0", "x", "3.0001") == "FALSCH"
    assert istlsg("1.05^x=2", "x", "14.20") == "RICHTIG" and istlsg("x^2=0", "x", "0.001") == "FALSCH"
    assert istlsg("sqrt(x+1)=x-5", "x", "3") == "FALSCH" and istlsg("x/(x-2)=2/(x-2)", "x", "2") == "FALSCH"
    r = random.Random(1)
    assert gleich("2^31", "2147483647", r) == "FALSCH" and gleich("(a+b)^2", "a^2+2*a*b+b^2", r) == "RICHTIG"


if __name__ == "__main__":
    _selfcheck()
    main()
