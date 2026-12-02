#!/usr/bin/env python3
"""Independent expected values for package p06b_matrizen (matrices and their applications).

Run this script to (re)write ``p06b_matrizen.json`` next to it:

    python tests/vectors/p06b_matrizen_expected.py

Nothing here calls the Basic emulator.  Every expected value is computed from the usual
textbook definitions (matrix product c_ij = sum_k a_ik*b_kj, inverse, transpose, linear
systems A*x = b, input-output model x = A*x + n, function matrix, requirement matrices,
Leslie model) with exact rational arithmetic (``fractions.Fraction`` / ``sympy.Rational``
from the decimal text of every input), by routes that differ from the Basic code wherever
possible:

* matrix products by an explicit triple loop over Fractions (the Basic code uses the built-in
  product or loops over calculator values);
* inverse and determinant with sympy (``Matrix.inv``, ``Matrix.det``; the Basic code uses
  ``^(0-1)`` / ``det``), and every inverse is checked with A*A^-1 = E;
* linear systems with ``sympy.linsolve`` (the Basic code uses ``rref``); solvability is
  classified by the rank criterion (rank A vs. rank (A|b));
* Leontief: x by solving (E-A)x = n with linsolve and n = (E-A)x by the matrix product;
* function matrix: columns = images f(e_j) of the unit vectors (the Basic code differentiates);
* Leslie / population: L built entry by entry from the definition (first row fertility
  rates, sub-diagonal survival rates), p_k by k single steps of the class equations
  p_(k+1) = L*p_k, cross-checked with L^k * p0.

Sources marked ``Lehrbuch`` are textbook-style worked examples or numeric instances of
these formulas.
"""
from __future__ import annotations

import json
from fractions import Fraction as F
from pathlib import Path

import sympy as sp

OUT = Path(__file__).with_name("p06b_matrizen.json")
VECTORS: list[dict] = []


# ----------------------------------------------------------------------------- helpers
def q(v) -> F:
    """Exact rational value of an input given as int, float (decimal text) or 'a/b' string."""
    if isinstance(v, F):
        return v
    if isinstance(v, float):
        return F(repr(v))
    return F(v)


def fmt(v) -> str:
    """Calculator input text of one number as a user types it."""
    if isinstance(v, str):
        return v
    if isinstance(v, F):
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    if isinstance(v, float):
        s = repr(v)
        assert "e" not in s
        return s[:-2] if s.endswith(".0") else s
    return str(v)


def tm(rows) -> str:
    """Matrix literal [a,b;c,d]."""
    return "[" + ";".join(",".join(fmt(v) for v in r) for r in rows) + "]"


def tl(vals) -> str:
    """List literal {a,b,c}."""
    return "{" + ",".join(fmt(v) for v in vals) + "}"


def Q(rows):
    return [[q(v) for v in r] for r in rows]


def matmul(a, b):
    """Plain triple loop over Fractions."""
    assert len(a[0]) == len(b)
    return [[sum((a[i][k] * b[k][j] for k in range(len(b))), F(0)) for j in range(len(b[0]))]
            for i in range(len(a))]


def matvec(a, v):
    return [sum((a[i][k] * v[k] for k in range(len(v))), F(0)) for i in range(len(a))]


def sym(rows):
    return sp.Matrix([[sp.Rational(x.numerator, x.denominator) for x in r] for r in rows])


def back(m) -> list[list[F]]:
    return [[F(int(sp.fraction(x)[0]), int(sp.fraction(x)[1])) for x in m.row(i)] for i in range(m.rows)]


def num(x: F) -> float:
    return float(x)


def tol_for(values) -> str:
    big = max([1.0] + [abs(float(v)) for v in values])
    return "abs %.1e" % (1e-10 * big)


def c_matrix(m) -> dict:
    flat = [x for r in m for x in r]
    return {"matrix": [[num(x) for x in r] for r in m], "tol": tol_for(flat)}


def c_list(v) -> dict:
    return {"list": [num(x) for x in v], "tol": tol_for(v)}


def c_value(x) -> dict:
    return {"value": num(x), "tol": tol_for([x])}


def add(fn: str, call: str, source: str, *checks: dict, comment: str | None = None) -> None:
    v = {"fn": fn, "call": call, "source": source, "checks": list(checks)}
    if comment:
        v["comment"] = comment
    VECTORS.append(v)


def err(fn, call, source, start="Fehler: "):
    add(fn, call, source, {"startswith": start})


# ----------------------------------------------------------------------------- data
# worked example: four matrices A, B, C, D and all their products
ABCD = {"A": [[-1, 2], [4, 0], [3, 1]], "B": [[1, 2], [0, 1]],
       "C": [[0, 3, 2], [-3, 0, 4]], "D": [[-4, 1, 0, 1], [-1, 0, -2, 0]]}
# reference results of the products that exist -- compared with the triple loop below
ABCD_PRODUCTS = {
    "AB": [[-1, 0], [4, 8], [3, 7]], "AC": [[-6, -3, 6], [0, 12, 8], [-3, 9, 10]],
    "AD": [[2, -1, -4, -1], [-16, 4, 0, 4], [-13, 3, -2, 3]], "BB": [[1, 4], [0, 1]],
    "BC": [[-6, 3, 10], [-3, 0, 4]], "BD": [[-6, 1, -4, 1], [-1, 0, -2, 0]], "CA": [[18, 2], [15, -2]],
}
MF = [[2, 1], [-2, 3], [-1, 0]]                      # function matrix of f(x,y) = (2x+y, -2x+3y, -x)
MG = [[2, -1, 3], [0, 1, -2]]                        # g(x,y,z) = (2x-y+3z, y-2z)
BFV = [[2, 4, 5], [1, 3, 0], [0, 2, 6], [3, 4, 4]]   # feed per bird (B_FV)
BGF = [[12, 4, 5, 2]]
VOEGEL = [1500, 1200, 500]
MZP = [[2, 1], [1, 1], [3, 4]]                       # intermediate products per product (M_ZP)
MRZ = [[1, 0, 0], [0, 1, 2], [0, 5, 1], [1, 1, 1]]   # raw materials per intermediate product (M_RZ)
FIB = [[0, 1], [1, 1]]                               # Fibonacci rabbits (young, adult)
L2 = [[6, 0.025], [4, 0]]                           # Leslie matrix with two classes
LES_F, LES_B = [0, 1.5, 1, 0.5], [0.5, 0.8, 0.25]    # Leslie model with four classes
L3_F, L3_B = [0, 2, 1.5], [0.8, 0.3]             # Leslie model with three classes
LEON2 = [[0.2, 0.3], [0.4, 0.1]]                     # input-output model, 2 sectors
LEON3 = [[0.1, 0.2, 0.1], [0.2, 0.1, 0.2], [0.1, 0.3, 0.1]]   # input-output model, 3 sectors


def leslie_matrix(f, b):
    """Leslie matrix by definition: first row f, b_l at (l+1, l), else 0."""
    n = len(f)
    m = [[F(0)] * n for _ in range(n)]
    for j in range(n):
        m[0][j] = q(f[j])
    for l in range(n - 1):
        m[l + 1][l] = q(b[l])
    return m


def step(lm, p):
    """One time step of the class equations p_(k+1) = L*p_k for a general square matrix."""
    return [sum((lm[i][j] * p[j] for j in range(len(p))), F(0)) for i in range(len(p))]


def p_k(lm, p0, k):
    p = [q(x) for x in p0]
    for _ in range(k):
        p = step(lm, p)
    # cross-check with L^k * p0 (sympy matrix power)
    alt = (sym(lm) ** k) * sp.Matrix([sp.Rational(x.numerator, x.denominator) for x in map(q, p0)])
    assert [sp.Rational(x.numerator, x.denominator) for x in p] == list(alt), "L^k p0 mismatch"
    return p


# ============================================================================ mattyp
def typ_text(m: int, n: int) -> str:
    zeilen = "1 Zeile" if m == 1 else f"{m} Zeilen"
    spalten = "1 Spalte" if n == 1 else f"{n} Spalten"
    quad = ", quadratisch" if m == n else ""
    return f"{m} × {n} ({zeilen}, {spalten}{quad}); Abbildung von R^{n} nach R^{m}"


for key in "ABCD":
    a = ABCD[key]
    add("mattyp", f"mattyp({tm(a)})", f"Lehrbuch: Typ von {key}", {"string": typ_text(len(a), len(a[0]))})
add("mattyp", f"mattyp({tm(MG)})", "Lehrbuch: g bildet R^3 nach R^2 ab",
    {"string": typ_text(2, 3)})
add("mattyp", "mattyp([3,0,-1,2;1,5,2,-4])", "Lehrbuch: Matrix", {"string": typ_text(2, 4)})
add("mattyp", "mattyp([1,4;2,5;3,6])", "Lehrbuch", {"string": typ_text(3, 2)})
add("mattyp", f"mattyp({tm(BGF)})", "Lehrbuch: B_GF (Zeilenvektor)", {"string": typ_text(1, 4)})
add("mattyp", "mattyp([1500;1200;500])", "Lehrbuch: v als Spaltenvektor", {"string": typ_text(3, 1)})
add("mattyp", "mattyp({2,0,1,3,2,0,1,1})", "Lehrbuch: Münzvektor s (Liste = Spaltenvektor)",
    {"string": "8 × 1 (Liste = Spaltenvektor mit 8 Komponenten)"})
add("mattyp", "mattyp([7])", "edge 1×1", {"string": typ_text(1, 1)})
err("mattyp", "mattyp(5)", "edge: Zahl statt Matrix")

# ========================================================================= matprodukt
names = "ABCD"
for x in names:
    for y in names:
        a, b = Q(ABCD[x]), Q(ABCD[y])
        call = f"matprodukt({tm(ABCD[x])},{tm(ABCD[y])})"
        if len(a[0]) == len(b):
            prod = matmul(a, b)
            assert prod == Q(ABCD_PRODUCTS[x + y]), f"product {x}{y} differs from the reference result"
            add("matprodukt", call, f"Lehrbuch {x}·{y}", c_matrix(prod))
        else:
            assert x + y not in ABCD_PRODUCTS
            add("matprodukt", call, f"Lehrbuch: {x}·{y} gibt es nicht",
                {"startswith": "Fehler: A·B gibt es nicht"})
assert len(ABCD_PRODUCTS) == 7
PROD_CASES = [([[0, 2, 4], [-3, 0, 8]], [[-3, 10, 2], [2, -5, 1], [-1, 1, -4]]),
        ([[-1, 3], [-2, 1], [0, -2], [1, -1]], [[4, 0, -2], [-1, -1, 2]])]
for part, (a, b) in zip("ab", PROD_CASES):
    add("matprodukt", f"matprodukt({tm(a)},{tm(b)})", f"Lehrbuch: Matrizenprodukt {len(a)}×{len(b)} · {len(b)}×{len(b[0])}",
        c_matrix(matmul(Q(a), Q(b))))
for tid, a, b in (("", [[1, 2, 3], [4, 5, 6]], [[7, 8], [9, 10], [11, 12]]),
                  ("", [[7, 8], [9, 10], [11, 12]], [[1, 2, 3], [4, 5, 6]]),
                  ("A·B", [[1, 2], [3, 4]], [[5, 6], [7, 8]]),
                  ("B·A", [[5, 6], [7, 8]], [[1, 2], [3, 4]]),
                  ("A^2", [[0.5, 2], [-1.5, 4]], [[0.5, 2], [-1.5, 4]]),
                  ("A·E", [[1, 2, 3], [0, 1, 4], [5, 6, 0]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]]),
                  ("Dezimalzahlen", [[0.5, -1], [2, 1.25]], [[4, 0, -0.2], [1, 8, 2]]),
                  ("Komposition B·A", [[2, 0, 1], [-1, 4, 0]], [[1, 2], [0, -1], [3, 1]]),
                  ("P·Q", [[1, 2], [3, 4]], [[0, 1], [-1, 2]]),
                  ("Q·P", [[0, 1], [-1, 2]], [[1, 2], [3, 4]])):
    add("matprodukt", f"matprodukt({tm(a)},{tm(b)})", f"Lehrbuch: Matrizenprodukt {tid}".rstrip(),
        c_matrix(matmul(Q(a), Q(b))))
err("matprodukt", "matprodukt([1,2,3;4,5,6],[1,2,3;4,5,6])", "Lehrbuch: 2×3 · 2×3 gibt es nicht",
    "Fehler: A·B gibt es nicht")
add("matprodukt", "matprodukt([1,2,3;4,5,6],{1,-1,2})", "Lehrbuch: Matrix mal Spaltenvektor (Liste)",
    c_matrix([[x] for x in matvec(Q([[1, 2, 3], [4, 5, 6]]), [q(1), q(-1), q(2)])]))
add("matprodukt", "matprodukt(3,[1,-2;0,4])", "Lehrbuch: k·A",
    c_matrix([[3 * x for x in r] for r in Q([[1, -2], [0, 4]])]))
add("matprodukt", "matprodukt(-0.5,[1,-2,0.5;3,0,4])", "Lehrbuch: k·A mit Dezimalzahl",
    c_matrix([[q(-0.5) * x for x in r] for r in Q([[1, -2, 0.5], [3, 0, 4]])]))
bgv = matmul(Q(BGF), Q(BFV))
assert bgv == [[34, 78, 98]]
add("matprodukt", f"matprodukt({tm(BGF)},{tm(BFV)})", "Lehrbuch: B_GV = B_GF·B_FV", c_matrix(bgv))
kosten = matmul(bgv, [[q(v)] for v in VOEGEL])
assert kosten == [[193600]]
add("matprodukt", f"matprodukt([34,78,98],{tl(VOEGEL)})", "Lehrbuch: Futterkosten B_GV·v", c_matrix(kosten))
f12 = matvec(Q(BFV), [q(v) for v in VOEGEL])
add("matprodukt", f"matprodukt({tm(BGF)},{tl([int(x) for x in f12])})", "Lehrbuch: Kontrolle B_GF·f",
    c_matrix(matmul(Q(BGF), [[x] for x in f12])))
add("matprodukt", f"matprodukt({tm(MG)},[x;y;z])", "Lehrbuch: symbolisch",
    {"equals": "[2*x-y+3*z;y-2*z]", "at": {"x": 1.3, "y": 0.7, "z": 0.4}})
err("matprodukt", "matprodukt(2,3)", "edge: zwei Zahlen")

# ============================================================================ inverse
for tid, a in (("", [[2, 1], [5, 3]]), ("", [[4, 7], [2, 6]]),
               ("", [[1, 2, 3], [0, 1, 4], [5, 6, 0]]), ("", [[2, 0, 1], [1, 3, 2], [1, 1, 2]]),
               ("von E-A", [[0.8, -0.3], [-0.4, 0.9]])):
    s = sym(Q(a))
    inv = s.inv()
    assert s * inv == sp.eye(s.rows)
    add("inverse", f"inverse({tm(a)})", f"Lehrbuch: Inverse Matrix {tid}".rstrip(), c_matrix(back(inv)))
err("inverse", "inverse([1,2;2,4])", "Lehrbuch: singulär, det = 0", "Fehler: det(A) = 0")
err("inverse", "inverse([1,2,3;4,5,6])", "Lehrbuch: nicht quadratisch")
err("inverse", "inverse({1,2})", "edge: Liste statt Matrix")
err("inverse", "inverse(5)", "edge: Zahl statt Matrix")
add("inverse", "inverse([a,b;c,d])", "Lehrbuch: symbolisch: A^-1 = 1/(ad-bc)·[d,-b;-c,a]",
    {"equals": "[d,-b;-c,a]/(a*d-b*c)", "at": {"a": 1.3, "b": 0.7, "c": 0.4, "d": 1.9}})

# ======================================================================== transponiert
def transpose(m):
    return [[m[i][j] for i in range(len(m))] for j in range(len(m[0]))]


for tid, a in (("", [[1, 2, 3], [4, 5, 6]]), ("", [[1, 2, 3], [0, 1, 4], [5, 6, 0]]),
               ("M_RP", [[2, 1], [7, 9], [8, 9], [6, 6]]),
               ("Dezimalzahlen", [[0.5, -1.25], [2, 0.1]])):
    add("transponiert", f"transponiert({tm(a)})", f"Lehrbuch: Transponierte Matrix {tid}".rstrip(),
        c_matrix(transpose(Q(a))))
add("transponiert", "transponiert(transponiert([1,2,3;0,1,4;5,6,0]))", "Lehrbuch: (A^T)^T = A",
    c_matrix(Q([[1, 2, 3], [0, 1, 4], [5, 6, 0]])))
add("transponiert", "transponiert({1,2,3})", "edge: Liste (Spaltenvektor) wird Zeilenvektor", c_matrix([[1, 2, 3]]))
add("transponiert", "transponiert([1,2,3])", "edge: Zeilenvektor wird Spaltenvektor", c_matrix([[1], [2], [3]]))
add("transponiert", "transponiert([7])", "edge 1×1", c_matrix([[7]]))
add("transponiert", "transponiert([a,b;c,d])", "Lehrbuch: symbolisch", {"equals": "[a,c;b,d]", "at": {"a": 1.3, "b": 0.7, "c": 0.4, "d": 1.9}})
err("transponiert", "transponiert(5)", "edge: Zahl statt Matrix")

# ======================================================================== determinante
for tid, a in (("", [[2, 1], [5, 3]]), ("", [[4, 7], [2, 6]]),
               ("", [[1, 2, 3], [0, 1, 4], [5, 6, 0]]), ("", [[2, 0, 1], [1, 3, 2], [1, 1, 2]]),
               ("", [[0.8, -0.3], [-0.4, 0.9]]), ("singulär", [[1, 2], [2, 4]]),
               ("4×4", [[1, 2, 0, 1], [0, 1, -1, 2], [3, 0, 1, 0], [1, 1, 1, 1]]),
               ("det(E-A)", [[0.9, -0.2, -0.1], [-0.2, 0.9, -0.2], [-0.1, -0.3, 0.9]])):
    d = sym(Q(a)).det()
    add("determinante", f"determinante({tm(a)})", f"Lehrbuch: Determinante {tid}".rstrip(), c_value(F(int(sp.fraction(d)[0]), int(sp.fraction(d)[1]))))
assert sym(Q([[0.9, -0.2, -0.1], [-0.2, 0.9, -0.2], [-0.1, -0.3, 0.9]])).det() == sp.Rational(62, 100)
add("determinante", "determinante([a,b;c,d])", "symbolisch: det = a·d - b·c",
    {"equals": "a*d-b*c", "at": {"a": 1.3, "b": 0.7, "c": 0.4, "d": 1.9}})
err("determinante", "determinante([1,2,3;4,5,6])", "edge: nicht quadratisch")
err("determinante", "determinante({1,2})", "edge: Liste statt Matrix")

# ====================================================================== einheitsmatrix
for n, src in ((3, "Lehrbuch: Einheitsmatrix"), (1, "edge n = 1"), (4, "Lehrbuch: Einheitsbasis e1..e4 im R^4")):
    add("einheitsmatrix", f"einheitsmatrix({n})", src,
        c_matrix([[F(1) if i == j else F(0) for j in range(n)] for i in range(n)]))
err("einheitsmatrix", "einheitsmatrix(0)", "edge: n = 0")
err("einheitsmatrix", "einheitsmatrix(-2)", "edge: n negativ")
err("einheitsmatrix", "einheitsmatrix(2.5)", "edge: n nicht ganz")
err("einheitsmatrix", "einheitsmatrix(n)", "edge: n ohne Wert")

# ================================================================================ lgs
def classify(a, b):
    """rank criterion + sympy.linsolve: ('unique', x) / ('none', None) / ('inf', None)."""
    A, bb = sym(Q(a)), sp.Matrix([sp.Rational(str(q(v))) for v in b])
    ra, rab = A.rank(), A.row_join(bb).rank()
    xs = sp.symbols(f"x1:{A.cols + 1}")
    sol = sp.linsolve((A, bb), *xs)
    if rab > ra:
        assert sol == sp.EmptySet
        return "none", None
    if ra < A.cols:
        assert len(list(sol)[0].free_symbols) > 0
        return "inf", None
    vals = list(list(sol)[0])
    return "unique", [F(int(sp.fraction(v)[0]), int(sp.fraction(v)[1])) for v in vals]


LGS_CASES = [
    ("", [[2, 1], [5, 3]], [5, 13]),
    ("", [[2, 1, -1], [-3, -1, 2], [-2, 1, 2]], [8, -11, -3]),
    ("", [[1, 1, 1], [2, -1, 3], [1, 2, -1]], [6, 9, 2]),
    ("", [[1.5, 2], [0.5, -1]], [9.5, -0.5]),
    ("", [[1, 2, 0, 1], [0, 1, -1, 2], [3, 0, 1, 0], [1, 1, 1, 1]], [7, 6, 5, 10]),
    ("Koeffizienten der Linearkombination", [[1, 0, 2], [2, 1, 0], [0, -1, 1]], [8, 1, 4]),
    ("(E-A)·x = n", [[0.8, -0.3], [-0.4, 0.9]], [60, 120]),
    ("3 Gleichungen, 2 Unbekannte, eindeutig", [[1, 1], [1, -1], [2, 1]], [3, 1, 5]),
]
for tid, a, b in LGS_CASES:
    kind, x = classify(a, b)
    assert kind == "unique"
    add("lgs", f"lgs({tm(a)},{tl(b)})", f"Lehrbuch: LGS {tid}".rstrip(), c_list(x))
kind, x = classify([[2, 1], [5, 3]], [5, 13])
add("lgs", "lgs([2,1;5,3],[5;13])", "Lehrbuch: b als Spaltenvektor", c_list(x))
assert classify([[1, 2], [2, 4]], [3, 6])[0] == "inf"
add("lgs", "lgs([1,2;2,4],{3,6})", "Lehrbuch: det = 0, unendlich viele Lösungen",
    {"startswith": "unendlich viele Lösungen"})
assert classify([[1, 2], [2, 4]], [3, 7])[0] == "none"
add("lgs", "lgs([1,2;2,4],{3,7})", "Lehrbuch: det = 0, keine Lösung", {"startswith": "keine Lösung"})
assert classify([[1, 1, 1], [1, -1, 2]], [3, 1])[0] == "inf"
add("lgs", "lgs([1,1,1;1,-1,2],{3,1})", "2 Gleichungen, 3 Unbekannte", {"startswith": "unendlich viele Lösungen"})
assert classify([[1, 1], [1, -1], [2, 1]], [3, 1, 6])[0] == "none"
add("lgs", "lgs([1,1;1,-1;2,1],{3,1,6})", "3 Gleichungen, 2 Unbekannte, widersprüchlich", {"startswith": "keine Lösung"})
err("lgs", "lgs([1,2;3,4],{1,2,3})", "edge: b hat falsche Länge")
err("lgs", "lgs({1,2},{1,2})", "edge: A ist keine Matrix")
err("lgs", "lgs([a,1;1,1],{1,2})", "edge: Parameter in A")

# =========================================================================== lgsprobe
for tid, a, b in LGS_CASES[:5]:
    kind, x = classify(a, b)
    assert all(10 ** 6 % v.denominator == 0 for v in x)       # terminating decimals
    xs = [str(float(v)) if v.denominator != 1 else str(v.numerator) for v in x]
    add("lgsprobe", f"lgsprobe({tm(a)},{tl(b)},{{{','.join(xs)}}})", "Lehrbuch: Probe, richtige Lösung",
        {"startswith": "RICHTIG: "})
add("lgsprobe", "lgsprobe([2,1;5,3],{5,13},{1,2})", "Lehrbuch: vertauschte Lösung",
    {"startswith": "FALSCH: "})
a, b = [[1, 0, 2], [2, 1, 0], [0, -1, 1]], [8, 1, 4]
kind, x = classify(a, b)
assert x == [F(2, 3), F(-1, 3), F(11, 3)]
# rounded to 3 decimals: every component within one unit of the last digit of the exact solution
r3 = [round(float(v), 3) for v in x]
assert all(abs(F(repr(r)) - v) <= F(1, 1000) for r, v in zip(r3, x))
add("lgsprobe", f"lgsprobe({tm(a)},{tl(b)},{tl(r3)})", "Linearkombination: gerundete Lösung (3 Dezimalen)",
    {"startswith": "RICHTIG (gerundet)"})
bad = [0.5, -0.3, 3.7]
assert abs(F(repr(bad[0])) - x[0]) > F(1, 10)
add("lgsprobe", f"lgsprobe({tm(a)},{tl(b)},{tl(bad)})", "Linearkombination: falsch gerundete Lösung",
    {"startswith": "FALSCH: "})
add("lgsprobe", f"lgsprobe({tm(a)},{tl(b)},{{2/3,-1/3,11/3}})", "Linearkombination: exakte Lösung", {"startswith": "RICHTIG: "})
# A singular. b1 = (3,6): x1 = 3 - 2*x2 (infinitely many), b2 = (3,7): none
add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{1,1})", "Lehrbuch: eine von unendlich vielen Lösungen",
    {"startswith": "RICHTIG: "})
add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{3-2*t,t})", "Lehrbuch: allgemeine Lösung mit Parameter t",
    {"startswith": "RICHTIG: "})
add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{1,2})", "Lehrbuch: keine Lösung des LGS",
    {"startswith": "FALSCH: "})
add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{0.33,1.33})", "Lehrbuch: gerundete Lösung (x1 = 3 - 2·x2)",
    {"startswith": "RICHTIG (gerundet)"})
add("lgsprobe", "lgsprobe([1,2;2,4],{3,7},{1,1})", "Lehrbuch: LGS ohne Lösung", {"startswith": "FALSCH: "})
xe = classify([[0.9, -0.2, -0.1], [-0.2, 0.9, -0.2], [-0.1, -0.3, 0.9]], [50, 100, 80])[1]
r2 = [round(float(v), 2) for v in xe]
assert all(abs(F(repr(r)) - v) <= F(1, 100) for r, v in zip(r2, xe))
add("lgsprobe", f"lgsprobe([0.9,-0.2,-0.1;-0.2,0.9,-0.2;-0.1,-0.3,0.9],{{50,100,80}},{tl(r2)})",
    "Lehrbuch: (E-A)·x = n mit gerundetem x", {"startswith": "RICHTIG (gerundet)"})
add("lgsprobe", "lgsprobe([2,1;5,3],{5,13},{2*t,1})", "edge: symbolische, falsche Lösung", {"startswith": "FALSCH: "})
add("lgsprobe", "lgsprobe([1,1],{1},{t,-t})", "edge: symbolische Lösung, Rest A·x-b = -1 ist eine Zahl",
    {"startswith": "FALSCH: "})

# Regression: rounded answers count only if CORRECTLY rounded, i.e. every component is within
# half a unit of its last given decimal of the exact solution (a whole number must be exact).
# The verdict is decided here from the decimal TEXT of the user's input and the exact solution
# (sympy.linsolve, exact; also irrational right-hand sides), independently of the Basic code.
def probe_verdict(a, b, xtexts):
    A = sp.Matrix([[sp.sympify(str(v)) for v in r] for r in a])
    bb = sp.Matrix([sp.sympify(str(v)) for v in b])
    xs = sp.symbols(f"x1:{A.cols + 1}")
    sol = list(sp.linsolve((A, bb), *xs))
    assert len(sol) == 1 and not sp.Tuple(*sol[0]).free_symbols      # unique solution
    exact = list(sol[0])
    users = [sp.Rational(t) for t in xtexts]
    if all(sp.simplify(u - e) == 0 for u, e in zip(users, exact)):
        return "RICHTIG: "
    for t, u, e in zip(xtexts, users, exact):
        dec = t.split(".")[1].rstrip("0") if "." in t else ""     # 2.0 -> 0 decimals, 1.50 -> 1
        if dec == "":
            if sp.simplify(u - e) != 0:
                return "FALSCH: "                                  # whole number must be exact
            continue
        d = sp.Abs(u - e)
        d = d if d.is_Rational else sp.N(d, 50)                    # exact where rational
        if not d <= sp.Rational(1, 2) * sp.Rational(1, 10 ** len(dec)):
            return "FALSCH: "
    return "RICHTIG (gerundet)"


for a, b, xt, src, want in [
    ([[2, 1], [5, 3]], [5, 13], ["1.9", "1"], "1.9 ist keine Rundung der ganzen Zahl 2", "FALSCH: "),
    ([[2, 1], [5, 3]], [5, 13], ["2.1", "1"], "2.1 ist keine Rundung der ganzen Zahl 2", "FALSCH: "),
    ([[1, 1], [1, -1]], [2, 0], ["1.1", "0.9"], "1.1/0.9 statt 1/1", "FALSCH: "),
    ([[2, 1], [5, 3]], [5, 13], ["2.0", "1.0"], "exakte Lösung als 2.0/1.0 eingegeben", "RICHTIG: "),
    ([[2, 0], [0, 4]], [3, 3], ["1.50", "0.75"], "exakte Lösung 1.50 mit Endnull", "RICHTIG: "),
    ([[1000, 0], [0, 1]], [1497, 1], ["1.50", "1"], "1.50 ist korrekt gerundet für 1.497", "RICHTIG (gerundet)"),
    ([[1000, 0], [0, 1]], [1497, 1], ["1.40", "1"], "1.40 ist keine Rundung von 1.497", "FALSCH: "),
    ([[3, 0], [0, 3]], [1, 8], ["0.333", "2.67"], "0.333 für 1/3 und 2.67 für 8/3 korrekt gerundet",
     "RICHTIG (gerundet)"),
    ([[3, 0], [0, 3]], [1, 8], ["0.334", "2.67"], "0.334 weicht um 1 in der 3. Stelle von 1/3 ab", "FALSCH: "),
    ([[3, 0], [0, 3]], [1, 8], ["0.333", "2.66"], "2.66 ist abgeschnitten statt gerundet (8/3 = 2.666...)",
     "FALSCH: "),
    ([[3, 0], [0, 3]], [-2, 1], ["-0.67", "0.33"], "negative Komponente korrekt gerundet", "RICHTIG (gerundet)"),
    ([[3, 0], [0, 3]], [-2, 1], ["-0.66", "0.33"], "-0.66 ist keine Rundung von -2/3", "FALSCH: "),
    ([[4, 0], [0, 1]], [9, 1], ["2.3", "1"], "Grenzfall: 2.25 auf 2.3 gerundet (genau eine halbe Einheit)",
     "RICHTIG (gerundet)"),
    ([[1, 1], [1, -1]], ["2*sqrt(2)", 0], ["1.41", "1.41"], "Lösung √2 korrekt auf 1.41 gerundet",
     "RICHTIG (gerundet)"),
    ([[1, 1], [1, -1]], ["2*sqrt(2)", 0], ["1.42", "1.41"], "1.42 ist keine Rundung von √2 = 1.41421...",
     "FALSCH: "),
]:
    assert probe_verdict(a, b, xt) == want, (a, b, xt)
    add("lgsprobe", f"lgsprobe({tm(a)},{tl(b)},{{{','.join(xt)}}})", f"Regression Rundung: {src}",
        {"startswith": want})
# infinitely many solutions x1 = 3 - 2*x2: (x1, x2) is correctly rounded iff some x2 in
# [1.25, 1.35] gives 3 - 2*x2 in [0.55, 0.65] -> 3 - 2*x2 lies in [0.3, 0.5]: impossible.
x2lo, x2hi = F(13, 10) - F(1, 20), F(13, 10) + F(1, 20)
assert 3 - 2 * x2lo < F(6, 10) - F(1, 20) and 3 - 2 * x2hi < F(6, 10) - F(1, 20)
add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{0.6,1.3})",
    "Regression Rundung: unendlich viele Lösungen, (0.6, 1.3) ist keine korrekt gerundete Lösung",
    {"startswith": "FALSCH: "})
err("lgsprobe", "lgsprobe([2,1;5,3],{5,13},{2,1,0})", "edge: x hat falsche Länge")
err("lgsprobe", "lgsprobe([2,1;5,3],{5,13,1},{2,1})", "edge: b hat falsche Länge")

# ========================================================================= produktion
def leontief_x(a, n):
    E_A = sp.eye(len(a)) - sym(Q(a))
    xs = sp.symbols(f"x1:{len(a) + 1}")
    sol = list(sp.linsolve((E_A, sp.Matrix([sp.Rational(str(q(v))) for v in n])), *xs))[0]
    return [F(int(sp.fraction(v)[0]), int(sp.fraction(v)[1])) for v in sol]


for _, a, n, known in (("", LEON2, [60, 120], [150, 200]),
                           ("", LEON3, [35, 130, 65], [100, 200, 150]),
                           ("", LEON3, [50, 100, 80], None)):
    x = leontief_x(a, n)
    if known:
        assert x == [F(v) for v in known]
    # input-output model: x = A*x + n
    assert [xi for xi in x] == [ax + q(ni) for ax, ni in zip(matvec(Q(a), x), n)]
    add("produktion", f"produktion({tm(a)},{tl(n)})", "Lehrbuch: Produktionsprozesse", c_list(x))
add("produktion", "produktion([1/5,3/10;2/5,1/10],[60;120])", "Lehrbuch: exakt, n als Spaltenvektor",
    c_list(leontief_x(LEON2, [60, 120])))
err("produktion", "produktion([0.5,0.5;0.5,0.5],{1,1})", "edge: det(E-A) = 0", "Fehler: det(E-A) = 0")
err("produktion", "produktion([0.1,0.2,0.3;0.4,0.5,0.6],{1,2})", "edge: A nicht quadratisch")
err("produktion", "produktion([0.2,0.3;0.4,0.1],{60,120,10})", "edge: n hat falsche Länge")

# ========================================================================== nachfrage
for _, a, x, known in (("", LEON2, [150, 200], [60, 120]),
                           ("", LEON3, [100, 200, 150], [35, 130, 65])):
    E_A = [[(F(1) if i == j else F(0)) - q(a[i][j]) for j in range(len(a))] for i in range(len(a))]
    n = matvec(E_A, [q(v) for v in x])
    assert n == [F(v) for v in known]
    add("nachfrage", f"nachfrage({tm(a)},{tl(x)})", "Lehrbuch: Produktionsprozesse", c_list(n))
x32 = leontief_x(LEON3, [50, 100, 80])
add("nachfrage", "nachfrage([0.2,0.3;0.4,0.1],[150;200])", "Lehrbuch: x als Spaltenvektor",
    c_list([F(60), F(120)]))
add("nachfrage", "nachfrage([1/10,1/5,1/10;1/5,1/10,1/5;1/10,3/10,1/10],{3445/31,5300/31,4905/31})",
    "Lehrbuch: Probe: n = (E-A)·x", c_list([F(50), F(100), F(80)]))
assert x32 == [F(3445, 31), F(5300, 31), F(4905, 31)]
err("nachfrage", "nachfrage([0.1,0.2,0.3;0.4,0.5,0.6],{1,2})", "edge: A nicht quadratisch")
err("nachfrage", "nachfrage([0.2,0.3;0.4,0.1],{150})", "edge: x hat falsche Länge")

# ========================================================================== abbildung
def f_example(x, y):
    """f(x,y) = (2x+y, -2x+3y, -x) evaluated directly (not via the matrix)."""
    return [2 * x + y, -2 * x + 3 * y, -x]


for name, v, known in (("e1", [1, 0], [2, -2, -1]), ("e2", [0, 1], [1, 3, 0]),
                         ("a", [1, 1], [3, 1, -1]), ("b", [2, -1], [3, -7, -2]),
                         ("c", [5, -2], [8, -16, -5]), ("d", [-0.3, -1.5], [-2.1, -3.9, 0.3])):
    img = f_example(*[q(t) for t in v])
    assert img == [q(t) for t in known]
    add("abbildung", f"abbildung({tm(MF)},{tl(v)})", f"Lehrbuch: f({name}) = M_f·{name}", c_list(img))
for part, v in (("b1", [1, 3, -2]), ("b2", ["-1/2", 1, 0]), ("b3", [-2, -5, 1])):
    xv, yv, zv = [q(t) for t in v]
    img = [2 * xv - yv + 3 * zv, yv - 2 * zv]
    add("abbildung", f"abbildung({tm(MG)},{tl(v)})", f"Lehrbuch: g({','.join(fmt(t) for t in v)})",
        c_list(img))
add("abbildung", f"abbildung({tm(MG)},{{x,y,z}})", "Lehrbuch: g komponentenweise",
    {"equals": "{2*x-y+3*z,y-2*z}", "at": {"x": 1.3, "y": 0.7, "z": 0.4}})
for tid, m, v in (("3×3", [[1, -2, 0.5], [0, 3, 4], [-1.5, 2, 1]], [2, -1, 4]),
                  ("2×4", [[3, 0, -1, 2], [1, 5, 2, -4]], [1, 2, 3, 4]),
                  ("Bilder der Einheitsvektoren als Spalten", [[1, 2, 0], [0, -1, 4]], [3, -2, 0.5]),
                  ("Komposition A·x", [[1, 2], [0, -1], [3, 1]], [3, -2]),
                  ("Komposition (B·A)·x", [[5, 5], [-1, -6]], [3, -2]),
                  ("Fibonacci, ein Schritt", FIB, [21, 34])):
    # image by linearity: f(v) = v1 f(e1) + v2 f(e2) + ... (columns of m are the f(e_j))
    cols = [[q(m[i][j]) for i in range(len(m))] for j in range(len(m[0]))]
    img = [sum((q(v[j]) * cols[j][i] for j in range(len(v))), F(0)) for i in range(len(m))]
    add("abbildung", f"abbildung({tm(m)},{tl(v)})", f"Lehrbuch: Matrix mal Vektor ({tid})", c_list(img))
assert matvec(Q([[2, 0, 1], [-1, 4, 0]]), matvec(Q([[1, 2], [0, -1], [3, 1]]), [F(3), F(-2)])) == [5, 9]
err("abbildung", f"abbildung({tm(MF)},{{1,2,3}})", "edge: v hat falsche Länge")
err("abbildung", "abbildung({1,2},{1,2})", "edge: M ist keine Matrix")

# ========================================================================== abbmatrix
def fmatrix(fn, nvars):
    """Function matrix: column j = f(e_j)."""
    cols = []
    for j in range(nvars):
        e = [F(1) if k == j else F(0) for k in range(nvars)]
        cols.append(fn(*e))
    return [[cols[j][i] for j in range(nvars)] for i in range(len(cols[0]))]


mf = fmatrix(f_example, 2)
assert mf == Q(MF)
add("abbmatrix", "abbmatrix({2*x+y,-2*x+3*y,-x},{x,y})", "Lehrbuch: Funktionsmatrix M_f", c_matrix(mf))
mg = fmatrix(lambda x, y, z: [2 * x - y + 3 * z, y - 2 * z], 3)
assert mg == Q(MG)
add("abbmatrix", "abbmatrix({2*x-y+3*z,y-2*z},{x,y,z})", "Lehrbuch: zurück zur Funktionsmatrix", c_matrix(mg))
add("abbmatrix", "abbmatrix({x+2*y,-y+4*z},{x,y,z})", "Funktionsmatrix aus f(e1)=(1,0), f(e2)=(2,-1), f(e3)=(0,4)",
    c_matrix(fmatrix(lambda x, y, z: [x + 2 * y, -y + 4 * z], 3)))
add("abbmatrix", "abbmatrix({a,j+a},{j,a})", "Lehrbuch: v_(k+1) = (a_k, j_k+a_k) mit v = (j,a)",
    c_matrix(fmatrix(lambda j, a: [a, j + a], 2)))
add("abbmatrix", "abbmatrix({3*a-b,a},{a,b})", "andere Variablennamen",
    c_matrix(fmatrix(lambda a, b: [3 * a - b, a], 2)))
add("abbmatrix", "abbmatrix({0.5*x-1.5*y,2*(x+y)},{x,y})", "Dezimalzahlen, Klammer",
    c_matrix(fmatrix(lambda x, y: [q(0.5) * x - q(1.5) * y, 2 * (x + y)], 2)))
add("abbmatrix", "abbmatrix({k*x+y},{x,y})", "symbolischer Koeffizient k", {"equals": "[k,1]", "at": {"k": 1.3}})
err("abbmatrix", "abbmatrix({x^2,y},{x,y})", "edge: nicht linear (Potenz)", "Fehler: Komponente 1 ist nicht linear")
err("abbmatrix", "abbmatrix({x,x*y},{x,y})", "edge: nicht linear (Produkt)", "Fehler: Komponente 2 ist nicht linear")
err("abbmatrix", "abbmatrix({x+1,y},{x,y})", "edge: konstanter Summand", "Fehler: Komponente 1 hat den konstanten")
err("abbmatrix", "abbmatrix({2*x+y+c},{x,y})", "edge: Summand ohne Variable", "Fehler: Komponente 1 hat den Summanden")
err("abbmatrix", "abbmatrix(2*x+y,{x,y})", "edge: f ist keine Liste")
err("abbmatrix", "abbmatrix({2*x+y},x)", "edge: v ist keine Liste")
err("abbmatrix", "x:=5:abbmatrix({2*x+y},{x,y})", "edge: Variable x hat einen Wert")

# ============================================================================= bedarf
f12 = matvec(Q(BFV), [q(v) for v in VOEGEL])
assert f12 == [10300, 5100, 5400, 11300]
add("bedarf", f"bedarf({tm(BFV)},{tl(VOEGEL)})", "Lehrbuch: Futterbedarf f = B_FV·v", c_list(f12))
add("bedarf", f"bedarf([34,78,98],{tl(VOEGEL)})", "Lehrbuch: Futterkosten B_GV·v", c_list([F(193600)]))
add("bedarf", f"bedarf({tm(BGF)},{tl([int(v) for v in f12])})", "Lehrbuch: Kontrolle B_GF·f",
    c_list(matvec(Q(BGF), f12)))
z_ex = matvec(Q(MZP), [F(50), F(30)])
assert z_ex == [130, 80, 270]
add("bedarf", f"bedarf({tm(MZP)},{{50,30}})", "Lehrbuch: z = M_ZP·p", c_list(z_ex))
r_ex = matvec(Q(MRZ), z_ex)
assert r_ex == [130, 620, 670, 480]
add("bedarf", f"bedarf({tm(MRZ)},{tl([int(v) for v in z_ex])})", "Lehrbuch: r = M_RZ·z", c_list(r_ex))
add("bedarf", "bedarf([2,0,1;1,3,0],[10;20;5])", "Verflechtung z = M_ZP·p (p als Spaltenvektor)",
    c_list(matvec(Q([[2, 0, 1], [1, 3, 0]]), [F(10), F(20), F(5)])))
err("bedarf", f"bedarf({tm(MZP)},{{50,30,10}})", "edge: p hat falsche Länge")
err("bedarf", "bedarf(5,{50,30})", "edge: M ist keine Matrix")

# ======================================================================= gesamtbedarf
mrp = matmul(Q(MRZ), Q(MZP))
assert mrp == Q([[2, 1], [7, 9], [8, 9], [6, 6]])
# path sums in the Gozinthograph: sum over Z of weight(R->Z)*weight(Z->P)
assert all(mrp[r][p] == sum(Q(MRZ)[r][z] * Q(MZP)[z][p] for z in range(3)) for r in range(4) for p in range(2))
add("gesamtbedarf", f"gesamtbedarf({tm(MRZ)},{tm(MZP)})", "Lehrbuch: M_RP = M_RZ·M_ZP", c_matrix(mrp))
add("gesamtbedarf", "gesamtbedarf([1,2;0,4;3,1],[2,0,1;1,3,0])", "Verflechtung M_RP",
    c_matrix(matmul(Q([[1, 2], [0, 4], [3, 1]]), Q([[2, 0, 1], [1, 3, 0]]))))
add("gesamtbedarf", f"gesamtbedarf({tm(BGF)},{tm(BFV)})", "Lehrbuch: B_GV = B_GF·B_FV",
    c_matrix(matmul(Q(BGF), Q(BFV))))
err("gesamtbedarf", f"gesamtbedarf({tm(MZP)},{tm(MRZ)})", "edge: Reihenfolge vertauscht (Typen passen nicht)",
    "Fehler: M_RZ hat 2 Spalten, M_ZP hat 4 Zeilen")
err("gesamtbedarf", f"gesamtbedarf({tm(MRZ)},{{2,1,3}})", "edge: M_ZP ist eine Liste")

# ========================================================================== rohstoffe
add("rohstoffe", f"rohstoffe({tm(MRZ)},{tm(MZP)},{{50,30}})", "Lehrbuch: Rohstoffe für 50 A und 30 B",
    c_list(matvec(Q(MRZ), matvec(Q(MZP), [F(50), F(30)]))))
rvf = matvec(Q([[1, 2], [0, 4], [3, 1]]), matvec(Q([[2, 0, 1], [1, 3, 0]]), [F(10), F(20), F(5)]))
assert rvf == [165, 280, 145]
add("rohstoffe", "rohstoffe([1,2;0,4;3,1],[2,0,1;1,3,0],{10,20,5})", "Verflechtung r = M_RZ·M_ZP·p", c_list(rvf))
add("rohstoffe", f"rohstoffe({tm(BGF)},{tm(BFV)},{tl(VOEGEL)})", "Lehrbuch: Futterkosten B_GF·B_FV·v",
    c_list(matvec(Q(BGF), matvec(Q(BFV), [q(v) for v in VOEGEL]))))
err("rohstoffe", f"rohstoffe({tm(MZP)},{tm(MRZ)},{{50,30}})", "edge: M_RZ und M_ZP passen nicht zusammen",
    "Fehler: M_RZ hat 2 Spalten")
err("rohstoffe", f"rohstoffe({tm(MRZ)},{tm(MZP)},{{50,30,10}})", "edge: p hat falsche Länge",
    "Fehler: p braucht")

# ============================================================================= leslie
add("leslie", f"leslie({tl(LES_F)},{tl(LES_B)})", "Lehrbuch: Leslie-Matrix",
    c_matrix(leslie_matrix(LES_F, LES_B)))
assert leslie_matrix([6, 0.025], [4]) == Q(L2)
add("leslie", "leslie({6,0.025},{4})", "Lehrbuch: Leslie-Matrix", c_matrix(Q(L2)))
add("leslie", "leslie({100*10%*60%,10%*25%},{100*10%*40%})", "Lehrbuch: Parameter aus den Prozentangaben "
    "(f2 = 10 %·25 % = 2,5 %, nicht 0,25 %)", c_matrix(Q(L2)))
add("leslie", f"leslie({tl(L3_F)},{tl(L3_B)})", "Lehrbuch: Leslie-Matrix",
    c_matrix(leslie_matrix(L3_F, L3_B)))
add("leslie", "leslie({6,0.025},4)", "Lehrbuch: b als Zahl (n = 2)", c_matrix(Q(L2)))
add("leslie", "leslie([0,2,1.5],[0.8;0.3])", "Lehrbuch: f als Zeile, b als Spalte",
    c_matrix(leslie_matrix(L3_F, L3_B)))
err("leslie", "leslie({0,2,1.5},{0.8})", "edge: b hat nicht n-1 Einträge")
err("leslie", "leslie({0,-2,1.5},{0.8,0.3})", "edge: negative Fruchtbarkeitsrate")
err("leslie", "leslie({0,2,1.5},{0.8,-0.3})", "edge: negative Übertrittsrate")
err("leslie", "leslie({5},{1})", "edge: nur eine Altersklasse")

# ========================================================================= population
# the Leslie matrices typed as a user would (decimal text), checked against the definition
L3 = [[0, 2, 1.5], [0.8, 0, 0], [0, 0.3, 0]]
LES_L = [[0, 1.5, 1, 0.5], [0.5, 0, 0, 0], [0, 0.8, 0, 0], [0, 0, 0.25, 0]]
assert Q(L3) == leslie_matrix(L3_F, L3_B) and Q(LES_L) == leslie_matrix(LES_F, LES_B)
pop_cases = [
    ("Lehrbuch: v5 = (5 junge, 8 alte Paare)", FIB, [0, 1], 5, [5, 8]),
    ("Lehrbuch: Kontrolle: Startvektor (1,0) gibt (3,5)", FIB, [1, 0], 5, [3, 5]),
    ("Fibonacci v10", FIB, [0, 1], 10, [55, 89]),
    ("Fibonacci v12 (ein junges Paar)", FIB, [1, 0], 12, [89, 144]),
    ("Lehrbuch: p3 = (217.2, 144.4)", L2, [1, 0], 3, [217.2, 144.4]),
    ("Lehrbuch: p4", L3, [10, 0, 0], 4, [25.6, 2.88, 3.84]),
    ("Leslie p1", LES_L, [100, 50, 20, 10], 1, [100, 50, 40, 5]),
    ("Leslie p3", LES_L, [100, 50, 20, 10], 3, [120, 58.75, 40, 10]),
    ("edge k = 0", L2, [1, 0], 0, [1, 0]),
]
for src, lm, p0, k, known in pop_cases:
    lq = Q(lm)
    pk = p_k(lq, p0, k)
    assert pk == [q(v) for v in known], src
    add("population", f"population({tm(lm)},{tl(p0)},{k})", src, c_list(pk))
add("population", "population([6,0.025;4,0],[1;0],3)", "Lehrbuch: p0 als Spaltenvektor",
    c_list(p_k(Q(L2), [1, 0], 3)))
err("population", "population([6,0.025;4,0],{1,0},-1)", "edge: k negativ")
err("population", "population([6,0.025;4,0],{1,0},2.5)", "edge: k nicht ganz")
err("population", "population([6,0.025,1;4,0,0],{1,0},3)", "edge: L nicht quadratisch")
err("population", "population([6,0.025;4,0],{1,0,0},3)", "edge: p0 hat falsche Länge")

# ======================================================================= populationen
def table(lm, p0, k):
    rows, p = [], [q(v) for v in p0]
    for j in range(k + 1):
        rows.append([F(j)] + p + [sum(p, F(0))])
        p = step(lm, p)
    return rows


t_fib = table(Q(FIB), [0, 1], 5)
assert t_fib[-1] == [5, 5, 8, 13]           # "insgesamt 13 Hasenpaare, 5 junge und 8 geschlechtsreife"
add("populationen", "populationen([0,1;1,1],{0,1},5)", "Lehrbuch: Perioden 0 bis 5", c_matrix(t_fib))
t_l2 = table(Q(L2), [1, 0], 3)
assert t_l2[-1][1:3] == [q(217.2), q(144.4)]
add("populationen", "populationen([6,0.025;4,0],{1,0},3)", "Lehrbuch: Perioden 0 bis 3", c_matrix(t_l2))
t_l3 = table(leslie_matrix(L3_F, L3_B), [10, 0, 0], 4)
assert t_l3[-1][-1] == q(32.32)
add("populationen", "populationen([0,2,1.5;0.8,0,0;0,0.3,0],{10,0,0},4)", "Lehrbuch: Perioden 0 bis 4",
    c_matrix(t_l3))
add("populationen", "populationen([0,1.5,1,0.5;0.5,0,0,0;0,0.8,0,0;0,0,0.25,0],{100,50,20,10},3)",
    "Leslie Perioden 0 bis 3", c_matrix(table(leslie_matrix(LES_F, LES_B), [100, 50, 20, 10], 3)))
add("populationen", "populationen([6,0.025;4,0],{1,0},0)", "edge k = 0: nur die Anfangspopulation",
    c_matrix(table(Q(L2), [1, 0], 0)))
err("populationen", "populationen([0,1;1,1],{0,1},-2)", "edge: k negativ")
err("populationen", "populationen([0,1;1,1],{0,1,1},5)", "edge: p0 hat falsche Länge")
err("populationen", "populationen({0,1},{0,1},5)", "edge: L ist keine Matrix")


if __name__ == "__main__":
    OUT.write_text("[\n" + ",\n".join("  " + json.dumps(v, ensure_ascii=False) for v in VECTORS) + "\n]\n",
                   encoding="utf-8")
    from collections import Counter
    print(f"{len(VECTORS)} vectors written to {OUT}")
    print(dict(Counter(v["fn"] for v in VECTORS)))
