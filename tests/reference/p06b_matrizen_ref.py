"""Independent reference implementation for package p06b (matrizen).

Written from the textbook definitions listed below (matrix algebra, linear systems and the
usual applications), independently of tests/vectors/p06b_matrizen_expected.py.

All arithmetic is exact (fractions.Fraction; a decimal typed by the user is taken with its exact
decimal value, as the calculator does); symbolic cases use sympy.  Floats are produced only at the end.

Running this file writes tests/vectors/p06b_matrizen.verify.json (fixed random seed).

Formulas:
  algebra (a_ij) +- (b_ij) = (a_ij +- b_ij);  k*(a_ij) = (k*a_ij)
          A (m x p) * B (p x n) = C (m x n),  c_ij = a_i1*b_1j + ... + a_ip*b_pj
          E = identity;  A^T: rows and columns swapped;  A*A^-1 = A^-1*A = E (A square)
          A*x = b  (n equations, n unknowns);  x = A^-1*b if A^-1 exists
          Produktionsprozesse: x = A*x + n;  x = (E - A)^-1 * n;  n = (E - A)*x
  maps    m x n matrix = m rows (Zeilen), n columns (Spalten); f_A: R^n -> R^m, v -> A*v
          Funktionsmatrix A_f = [f(e1) ... f(en)] (column j = image of e_j)
          A2*A1 exists iff columns(A2) = rows(A1); result rows(A2) x columns(A1)
  apps    z = M_ZP*p;  r = M_RZ*z;  M_RP = M_RZ*M_ZP;  r = M_RP*p
          Leslie: first row f1..fn, sub-diagonal b1..b(n-1), else 0;  p_(k+1) = L*p_k;  p_k = L^k*p_0
  Checker lgsprobe (definition used here): exact x -> RICHTIG iff A*x = b exactly.  A decimal x_j with
          k decimals counts as a correctly rounded value iff |x_j - x*_j| <= 0.5*10^-k for a solution
          x* (unique solution, or SOME member of the solution set when there are infinitely many);
          whole-number components are taken as exact.  Vectors are only generated where this rule
          and the looser "1 unit in the last digit" rule agree, except for a few deliberate cases
          (an exact whole-number solution answered one unit off, e.g. 1.9 for 2), which a checker
          must call FALSCH.
"""
import json
import os
import random
from fractions import Fraction as F

import sympy as sp

ERR = "ERR"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "vectors", "p06b_matrizen.verify.json")


# ----------------------------------------------------------------------------- value model
class Mat:
    """A calculator matrix literal; elements are number texts ("3", "-0.5", "1/3") or symbol texts."""

    def __init__(self, rows):
        self.rows = [[str(x) for x in r] for r in rows]
        assert self.rows and all(len(r) == len(self.rows[0]) for r in self.rows)

    @property
    def m(self):
        return len(self.rows)

    @property
    def n(self):
        return len(self.rows[0])


class Lst:
    """A calculator list literal {a,b,c}."""

    def __init__(self, items):
        self.items = [str(x) for x in items]


def ctext(v):
    """Calculator text of an argument, typed as a user would (prefix minus allowed)."""
    if isinstance(v, Mat):
        return "[" + ";".join(",".join(r) for r in v.rows) + "]"
    if isinstance(v, Lst):
        return "{" + ",".join(v.items) + "}"
    return str(v)


def num(t):
    """Exact value of a calculator number text."""
    return F(str(t))


def is_dec(t):
    return "." in str(t)


def as_vector(v):
    """components of a vector argument (list, row or column matrix) or None."""
    if isinstance(v, Lst):
        return list(v.items)
    if isinstance(v, Mat):
        if v.m == 1 or v.n == 1:
            return [x for r in v.rows for x in r]
    return None


def fmat(v):
    return [[num(x) for x in r] for r in v.rows]


def fvec(v):
    return [num(x) for x in v]


# ----------------------------------------------------------------------------- exact linear algebra
def mmul(a, b):
    assert len(a[0]) == len(b)
    return [[sum((a[i][k] * b[k][j] for k in range(len(b))), F(0)) for j in range(len(b[0]))]
            for i in range(len(a))]


def mvec(a, v):
    assert len(a[0]) == len(v)
    return [sum((a[i][j] * v[j] for j in range(len(v))), F(0)) for i in range(len(a))]


def transpose(a):
    return [[a[i][j] for i in range(len(a))] for j in range(len(a[0]))]


def ident(n):
    return [[F(1) if i == j else F(0) for j in range(n)] for i in range(n)]


def det(a):
    """Laplace expansion along the first row (independent of elimination code), exact."""
    n = len(a)
    if n == 1:
        return a[0][0]
    total = F(0)
    for j in range(n):
        if a[0][j] == 0:
            continue
        minor = [row[:j] + row[j + 1:] for row in a[1:]]
        total += (-1) ** j * a[0][j] * det(minor)
    return total


def inverse(a):
    """Adjugate formula A^-1 = adj(A)/det(A) (exact); None if singular."""
    n = len(a)
    d = det(a)
    if d == 0:
        return None
    if n == 1:
        return [[1 / a[0][0]]]
    cof = [[(-1) ** (i + j) * det([r[:j] + r[j + 1:] for k, r in enumerate(a) if k != i])
            for j in range(n)] for i in range(n)]
    return [[cof[j][i] / d for j in range(n)] for i in range(n)]


def rref(a):
    """Reduced row echelon form, exact; returns (matrix, pivot columns)."""
    m = [row[:] for row in a]
    rows, cols = len(m), len(m[0])
    piv = []
    r = 0
    for c in range(cols):
        p = next((i for i in range(r, rows) if m[i][c] != 0), None)
        if p is None:
            continue
        m[r], m[p] = m[p], m[r]
        pv = m[r][c]
        m[r] = [x / pv for x in m[r]]
        for i in range(rows):
            if i != r and m[i][c] != 0:
                f = m[i][c]
                m[i] = [x - f * y for x, y in zip(m[i], m[r])]
        piv.append(c)
        r += 1
        if r == rows:
            break
    return m, piv


def matpow(a, k):
    r = ident(len(a))
    for _ in range(k):
        r = mmul(r, a)
    return r


# ----------------------------------------------------------------------------- the functions
def ref_mattyp(a):
    if isinstance(a, Lst):
        n = len(a.items)
        return f"{n} × 1 (Liste = Spaltenvektor mit {n} Komponenten)"
    if not isinstance(a, Mat):
        return ERR
    m, n = a.m, a.n
    zs = "1 Zeile" if m == 1 else f"{m} Zeilen"
    sp_ = "1 Spalte" if n == 1 else f"{n} Spalten"
    q = ", quadratisch" if m == n else ""
    return f"{m} × {n} ({zs}, {sp_}{q}); Abbildung von R^{n} nach R^{m}"


def _as_matrix_operand(v):
    """matrix rows for a matrix / list (column vector), the number for a scalar."""
    if isinstance(v, Mat):
        return fmat(v)
    if isinstance(v, Lst):
        return [[num(x)] for x in v.items]
    return None


def ref_matprodukt(a, b):
    A, B = _as_matrix_operand(a), _as_matrix_operand(b)
    if A is None and B is None:
        return ERR
    if A is None:
        k = num(a)
        return [[k * x for x in r] for r in B]
    if B is None:
        k = num(b)
        return [[k * x for x in r] for r in A]
    if len(A[0]) != len(B):
        return ERR
    return mmul(A, B)


def ref_inverse(a):
    if not isinstance(a, Mat) or a.m != a.n:
        return ERR
    inv = inverse(fmat(a))
    return ERR if inv is None else inv


def ref_transponiert(a):
    if isinstance(a, Lst):
        return [fvec(a.items)]
    if not isinstance(a, Mat):
        return ERR
    return transpose(fmat(a))


def ref_determinante(a):
    if not isinstance(a, Mat) or a.m != a.n:
        return ERR
    return det(fmat(a))


def ref_einheitsmatrix(n):
    v = num(n)
    if v < 1 or v.denominator != 1:
        return ERR
    return ident(int(v))


def _vec_or_none(v):
    c = as_vector(v)
    return None if c is None else c


def ref_lgs(a, b):
    """("list", values) | ("keine", None) | ("unendlich", free) | ERR"""
    if not isinstance(a, Mat):
        return ERR
    bv = _vec_or_none(b)
    if bv is None or len(bv) != a.m:
        return ERR
    A = fmat(a)
    aug = [A[i] + [num(bv[i])] for i in range(a.m)]
    R, piv = rref(aug)
    if a.n in piv:                    # pivot in the right-hand-side column: 0 = 1
        return ("keine", None)
    if len(piv) < a.n:
        return ("unendlich", a.n - len(piv))
    x = [F(0)] * a.n
    for r, c in enumerate(piv):
        x[c] = R[r][a.n]
    return ("list", x)


def _decimals(t):
    """number of decimals of the VALUE of a typed decimal (the calculator cannot see trailing zeros)."""
    v = num(t)
    k = 0
    while (v * 10 ** k).denominator != 1:
        k += 1
        if k > 20:
            raise ValueError(t)
    return k


def ref_lgsprobe(a, b, x):
    """'RICHTIG' / 'FALSCH' / ERR (the rule in the module doc)."""
    if not isinstance(a, Mat):
        return ERR
    bv, xv = _vec_or_none(b), _vec_or_none(x)
    if bv is None or xv is None or len(bv) != a.m or len(xv) != a.n:
        return ERR
    symbolic = any(any(ch.isalpha() for ch in t) for t in xv)
    if symbolic:
        X = [sp.sympify(t.replace("^", "**")) for t in xv]
        A = [[sp.Rational(str(num(e))) for e in r] for r in a.rows]
        res = [sp.simplify(sum(A[i][j] * X[j] for j in range(a.n)) - sp.Rational(str(num(bv[i]))))
               for i in range(a.m)]
        return "RICHTIG" if all(r == 0 for r in res) else "FALSCH"
    A = fmat(a)
    X = fvec(xv)
    B = fvec(bv)
    if mvec(A, X) == B:
        return "RICHTIG"
    kind = ref_lgs(a, b)
    if kind[0] == "keine":
        return "FALSCH"
    # half a unit of the last decimal of each decimal component; whole numbers exact
    delta = []
    for t in xv:
        v = num(t)
        if v.denominator == 1:
            delta.append(F(0))
        else:
            delta.append(F(1, 2) / 10 ** _decimals(t))
    if kind[0] == "list":
        sol = kind[1]
        return "RICHTIG" if all(abs(X[j] - sol[j]) <= delta[j] for j in range(a.n)) else "FALSCH"
    return "RICHTIG" if _member_in_box(A, B, X, delta) else "FALSCH"


def _member_in_box(A, B, X, delta):
    """Is there x* with A x* = B and |x*_j - X_j| <= delta_j?  Exact: parametrise the solution set
    by the free variables (rref) and test the box with a small exact Fourier-Motzkin elimination."""
    m, n = len(A), len(A[0])
    aug = [A[i] + [B[i]] for i in range(m)]
    R, piv = rref(aug)
    free = [c for c in range(n) if c not in piv]
    # x_piv(r) = R[r][n] - sum_f R[r][f] * t_f ; x_f = t_f
    # constraints: X_j - d_j <= x_j <= X_j + d_j  -> linear inequalities in t: g.t <= h
    ineq = []
    for j in range(n):
        if j in free:
            g = [F(1) if f == j else F(0) for f in free]
            c0 = F(0)
        else:
            r = piv.index(j)
            g = [-R[r][f] for f in free]
            c0 = R[r][n]
        # c0 + g.t <= X_j + d_j  and  -(c0 + g.t) <= -(X_j - d_j)
        ineq.append((g, X[j] + delta[j] - c0))
        ineq.append(([-x for x in g], -(X[j] - delta[j]) + c0))
    # Fourier-Motzkin over the free parameters
    for idx in range(len(free)):
        pos = [(g, h) for g, h in ineq if g[idx] > 0]
        neg = [(g, h) for g, h in ineq if g[idx] < 0]
        zer = [(g, h) for g, h in ineq if g[idx] == 0]
        new = list(zer)
        for gp, hp in pos:
            for gn, hn in neg:
                cp, cn = gp[idx], -gn[idx]
                g = [cn * u + cp * w for u, w in zip(gp, gn)]
                h = cn * hp + cp * hn
                new.append((g, h))
        ineq = new
    return all(h >= 0 for g, h in ineq)


def ref_produktion(a, n):
    if not isinstance(a, Mat) or a.m != a.n:
        return ERR
    nv = _vec_or_none(n)
    if nv is None or len(nv) != a.m:
        return ERR
    A = fmat(a)
    EA = [[(F(1) if i == j else F(0)) - A[i][j] for j in range(a.n)] for i in range(a.m)]
    inv = inverse(EA)
    if inv is None:
        return ERR
    return mvec(inv, fvec(nv))


def ref_nachfrage(a, x):
    if not isinstance(a, Mat) or a.m != a.n:
        return ERR
    xv = _vec_or_none(x)
    if xv is None or len(xv) != a.m:
        return ERR
    A = fmat(a)
    X = fvec(xv)
    EA = [[(F(1) if i == j else F(0)) - A[i][j] for j in range(a.n)] for i in range(a.m)]
    return mvec(EA, X)


def ref_abbildung(m, v):
    if not isinstance(m, Mat):
        return ERR
    vv = _vec_or_none(v)
    if vv is None or len(vv) != m.n:
        return ERR
    return mvec(fmat(m), fvec(vv))


def ref_abbildung_sym(m, names):
    """symbolic image M*(x,y,z...) as calculator text list."""
    M = fmat(m)
    syms = sp.symbols(names)
    out = []
    for i in range(m.m):
        e = sum(sp.Rational(str(M[i][j])) * syms[j] for j in range(m.n))
        out.append(str(sp.expand(e)).replace("**", "^"))
    return "{" + ",".join(out) + "}"


def ref_abbmatrix(fl, vl):
    """fl, vl: lists of calculator expression texts.  Returns rows of sympy coefficients, or ERR."""
    if not isinstance(fl, Lst) or not isinstance(vl, Lst):
        return ERR
    vars_ = []
    for t in vl.items:
        e = sp.sympify(t)
        if not e.is_Symbol:
            return ERR
        vars_.append(e)
    rows = []
    for t in fl.items:
        e = sp.expand(sp.sympify(t.replace("^", "**")))
        try:
            poly = sp.Poly(e, *vars_)
        except sp.PolynomialError:
            return ERR
        if poly.total_degree() > 1:
            return ERR
        coeffs = [poly.coeff_monomial(v) for v in vars_]
        const = sp.expand(e - sum(c * v for c, v in zip(coeffs, vars_)))
        if const != 0:
            return ERR
        rows.append(coeffs)
    return rows


def ref_bedarf(mm, p):
    return ref_abbildung(mm, p)


def ref_gesamtbedarf(mrz, mzp):
    if not isinstance(mrz, Mat) or not isinstance(mzp, Mat):
        return ERR
    if mrz.n != mzp.m:
        return ERR
    return mmul(fmat(mrz), fmat(mzp))


def ref_rohstoffe(mrz, mzp, p):
    if not isinstance(mrz, Mat) or not isinstance(mzp, Mat):
        return ERR
    if mrz.n != mzp.m:
        return ERR
    pv = _vec_or_none(p)
    if pv is None or len(pv) != mzp.n:
        return ERR
    z = mvec(fmat(mzp), fvec(pv))          # first stage z = M_ZP*p
    return mvec(fmat(mrz), z)              # second stage r = M_RZ*z


def ref_leslie(f, b):
    fv = _vec_or_none(f)
    if fv is None:
        return ERR
    n = len(fv)
    if isinstance(b, (Lst, Mat)):
        bv = _vec_or_none(b)
        if bv is None:
            return ERR
    else:
        bv = [b]                           # single number allowed for n = 2 (documented extension)
    if n < 2 or len(bv) != n - 1:
        return ERR
    F_ = fvec(fv)
    B_ = fvec(bv)
    if any(x < 0 for x in F_ + B_):
        return ERR
    L = [[F(0)] * n for _ in range(n)]
    L[0] = F_[:]
    for i in range(1, n):
        L[i][i - 1] = B_[i - 1]
    return L


def _pop_args(l, p0, k):
    if not isinstance(l, Mat) or l.m != l.n:
        return None
    pv = _vec_or_none(p0)
    if pv is None or len(pv) != l.m:
        return None
    kv = num(k)
    if kv < 0 or kv.denominator != 1:
        return None
    return fmat(l), fvec(pv), int(kv)


def ref_population(l, p0, k):
    a = _pop_args(l, p0, k)
    if a is None:
        return ERR
    L, P, K = a
    return mvec(matpow(L, K), P)          # p_k = L^k * p_0 (matrix power)


def ref_populationen(l, p0, k):
    a = _pop_args(l, p0, k)
    if a is None:
        return ERR
    L, P, K = a
    rows = []
    for t in range(K + 1):
        pt = mvec(matpow(L, t), P)
        rows.append([F(t)] + pt + [sum(pt, F(0))])
    return rows


# ----------------------------------------------------------------------------- vector builders
VECTORS = []
RNG = random.Random(20261202)


def _tol(values):
    mx = max([abs(float(v)) for v in values] + [1.0])
    return f"abs {1e-9 * mx:.3g}"


def add(fn, call, source, checks):
    if not source.startswith("verify: "):
        source = "verify: " + source
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def chk_err():
    return [{"startswith": "Fehler"}]


def chk_list(vals):
    return [{"list": [float(v) for v in vals], "tol": _tol(vals)}]


def chk_matrix(rows):
    flat = [v for r in rows for v in r]
    return [{"matrix": [[float(v) for v in r] for r in rows], "tol": _tol(flat)}]


def chk_value(v):
    return [{"value": float(v), "tol": _tol([v])}]


def emit(fn, args, source, result=None):
    call = f"{fn}(" + ",".join(ctext(a) for a in args) + ")"
    if result is None:
        result = REF[fn](*args)
    if result == ERR:
        add(fn, call, source, chk_err())
    elif fn == "mattyp":
        add(fn, call, source, [{"string": result}])
    elif fn == "determinante":
        add(fn, call, source, chk_value(result))
    elif fn == "lgs":
        if result[0] == "list":
            add(fn, call, source, chk_list(result[1]))
        elif result[0] == "keine":
            add(fn, call, source, [{"startswith": "keine Lösung"}])
        else:
            add(fn, call, source, [{"startswith": "unendlich viele Lösungen"}])
    elif fn == "lgsprobe":
        add(fn, call, source, [{"startswith": result}])
    elif isinstance(result, list) and result and isinstance(result[0], list):
        add(fn, call, source, chk_matrix(result))
    else:
        add(fn, call, source, chk_list(result))


REF = {
    "mattyp": ref_mattyp, "matprodukt": ref_matprodukt, "inverse": ref_inverse,
    "transponiert": ref_transponiert, "determinante": ref_determinante,
    "einheitsmatrix": ref_einheitsmatrix, "lgs": ref_lgs, "lgsprobe": ref_lgsprobe,
    "produktion": ref_produktion, "nachfrage": ref_nachfrage, "abbildung": ref_abbildung,
    "bedarf": ref_bedarf, "gesamtbedarf": ref_gesamtbedarf, "rohstoffe": ref_rohstoffe,
    "leslie": ref_leslie, "population": ref_population, "populationen": ref_populationen,
}

# matrices of the worked examples
MA = Mat([[-1, 2], [4, 0], [3, 1]])
MB = Mat([[1, 2], [0, 1]])
MC = Mat([[0, 3, 2], [-3, 0, 4]])
MD = Mat([[-4, 1, 0, 1], [-1, 0, -2, 0]])
MF = Mat([[2, 1], [-2, 3], [-1, 0]])                      # function matrix of f(x,y) = (2x+y, -2x+3y, -x)
MG = Mat([[2, -1, 3], [0, 1, -2]])                        # g(x,y,z) = (2x-y+3z, y-2z)
BFV = Mat([[2, 4, 5], [1, 3, 0], [0, 2, 6], [3, 4, 4]])   # feed per bird (B_FV)
BGF = Mat([[12, 4, 5, 2]])
MZP = Mat([[2, 1], [1, 1], [3, 4]])                       # intermediate products per product (M_ZP)
MRZ = Mat([[1, 0, 0], [0, 1, 2], [0, 5, 1], [1, 1, 1]])
FIB = Mat([[0, 1], [1, 1]])                               # Fibonacci rabbits
L2 = Mat([[6, "0.025"], [4, 0]])                         # Leslie matrix, two classes
L3 = Mat([[0, 2, "1.5"], ["0.8", 0, 0], [0, "0.3", 0]])  # Leslie matrix, three classes
LES = Mat([[0, "1.5", 1, "0.5"], ["0.5", 0, 0, 0], [0, "0.8", 0, 0], [0, 0, "0.25", 0]])


def rand_int_mat(m, n, lo=-9, hi=9):
    return Mat([[RNG.randint(lo, hi) for _ in range(n)] for _ in range(m)])


def rand_dec(lo=-9, hi=9, places=1):
    v = RNG.randint(lo * 10 ** places, hi * 10 ** places)
    s = f"{v / 10 ** places:.{places}f}"
    return s


def rand_dec_mat(m, n, places=1):
    return Mat([[rand_dec(places=places) for _ in range(n)] for _ in range(m)])


def build():
    # ------------------------------------------------------------------ mattyp
    for name, M in (("A", MA), ("B", MB), ("C", MC), ("D", MD)):
        emit("mattyp", [M], f"Typ von {name}")
    emit("mattyp", [MG], "g bildet R^3 nach R^2 ab")
    emit("mattyp", [Mat([[3, 0, -1, 2], [1, 5, 2, -4]])], "Formeltest 2 × 4")
    emit("mattyp", [Mat([[1, 2, 3]])], "Zeilenvektor 1 × 3")
    emit("mattyp", [Mat([[1], [2], [3]])], "Spaltenvektor 3 × 1 (Matrix)")
    emit("mattyp", [Lst([1, 2, 3])], "Liste = Spaltenvektor")
    emit("mattyp", [Mat([[5]])], "1 × 1-Matrix (quadratisch)")
    emit("mattyp", [Mat([["0.5", "-1.5"], ["2.5", "3.5"]])], "Dezimalmatrix 2 × 2")
    emit("mattyp", [rand_int_mat(1, 12)], "zufällig 1 × 12 (groß)")
    emit("mattyp", [rand_int_mat(7, 2, -1000, 1000)], "zufällig 7 × 2 mit großen/negativen Einträgen")
    emit("mattyp", ["5"], "Fehler: Zahl statt Matrix")
    emit("mattyp", ["-3.5"], "Fehler: negative Dezimalzahl statt Matrix")
    add("mattyp", 'mattyp("abc")', "verify: Fehler: Text statt Matrix (darf nicht als Liste gelten)", chk_err())

    # ------------------------------------------------------------------ matprodukt
    mats = {"A": MA, "B": MB, "C": MC, "D": MD}
    for x in "ABCD":
        for y in "ABCD":
            emit("matprodukt", [mats[x], mats[y]], f"Produkt {x}·{y}"
                 + (" existiert" if mats[x].n == mats[y].m else " existiert nicht"))
    emit("matprodukt", [Mat([[0, 2, 4], [-3, 0, 8]]), Mat([[-3, 10, 2], [2, -5, 1], [-1, 1, -4]])],
         "Produkt 2 × 3 · 3 × 3")
    emit("matprodukt", [Mat([[-1, 3], [-2, 1], [0, -2], [1, -1]]), Mat([[4, 0, -2], [-1, -1, 2]])],
         "Produkt 4 × 2 · 2 × 3")
    emit("matprodukt", [BGF, BFV], "B_GV = B_GF·B_FV")
    emit("matprodukt", [Mat([[34, 78, 98]]), Lst([1500, 1200, 500])],
         "Futterkosten B_GV·v = 193600 (1 × 1)")
    emit("matprodukt", [BFV, Lst([1500, 1200, 500])], "f = B_FV·v (Spalte)")
    emit("matprodukt", [Mat([[2, 0, 1], [-1, 4, 0]]), Mat([[1, 2], [0, -1], [3, 1]])],
         "Komposition: B·A")
    emit("matprodukt", [Mat([[1, 2], [3, 4]]), Mat([[0, 1], [-1, 2]])], "nicht kommutativ P·Q")
    emit("matprodukt", [Mat([[0, 1], [-1, 2]]), Mat([[1, 2], [3, 4]])], "nicht kommutativ Q·P")
    emit("matprodukt", [Mat([["0.5", -1], [2, "1.25"]]), Mat([[4, 0, "-0.2"], [1, 8, 2]])],
         "Rechenschema mit Dezimalzahlen")
    emit("matprodukt", ["3", Mat([[1, -2], [0, 4]])], "k·A")
    emit("matprodukt", ["-0.5", Mat([[1, -2, "0.5"], [3, 0, 4]])], "k·A dezimal")
    emit("matprodukt", [Mat([[1, -2], [0, 4]]), "3"], "A·k (Zahl rechts)")
    emit("matprodukt", [Mat([[1, 2, 3], [4, 5, 6]]), Mat([[7, 8], [9, 10], [11, 12]])], "Produkt 2 × 3 · 3 × 2")
    emit("matprodukt", [Mat([[7, 8], [9, 10], [11, 12]]), Mat([[1, 2, 3], [4, 5, 6]])], "Produkt 3 × 2 · 2 × 3")
    emit("matprodukt", [Mat([[1, 2, 3], [4, 5, 6]]), Mat([[1, 2, 3], [4, 5, 6]])],
         "nicht definiert")
    emit("matprodukt", [Mat([[1, 2, 3], [4, 5, 6]]), Lst([1, -1, 2])], "Matrix·Spaltenvektor")
    emit("matprodukt", [Mat([["0.5", 2], ["-1.5", 4]]), Mat([["0.5", 2], ["-1.5", 4]])],
         "A^2 dezimal")
    emit("matprodukt", [Mat([[1, 2, 3], [0, 1, 4], [5, 6, 0]]), Mat([[1, 0, 0], [0, 1, 0], [0, 0, 1]])],
         "A·E = A")
    emit("matprodukt", [Lst([1, 2]), Mat([[3, 4]])], "Liste (Spalte) · Zeile = 2 × 2")
    emit("matprodukt", [Lst([1, 2]), Lst([3, 4])], "Fehler: zwei Spaltenvektoren")
    emit("matprodukt", ["2", "3"], "Fehler: zwei Zahlen")
    for i in range(4):
        m, p, n = RNG.randint(1, 4), RNG.randint(1, 4), RNG.randint(1, 4)
        emit("matprodukt", [rand_int_mat(m, p), rand_int_mat(p, n)], f"zufällig {m}×{p} · {p}×{n}")
    emit("matprodukt", [rand_dec_mat(2, 3, 2), rand_dec_mat(3, 2, 2)], "zufällig dezimal 2×3 · 3×2")
    emit("matprodukt", [rand_int_mat(2, 2, -100000, 100000), rand_int_mat(2, 2, -100000, 100000)],
         "zufällig große Einträge")
    add("matprodukt", "matprodukt(k,[1,2;3,4])", "verify: k·A mit symbolischem k",
        [{"equals": "[k,2*k;3*k,4*k]", "at": {"k": 1.3}}])

    # ------------------------------------------------------------------ inverse
    for M, s in ((Mat([[2, 1], [5, 3]]), ""), (Mat([[4, 7], [2, 6]]), ""),
                 (Mat([[1, 2, 3], [0, 1, 4], [5, 6, 0]]), ""),
                 (Mat([[2, 0, 1], [1, 3, 2], [1, 1, 2]]), ""),
                 (Mat([["0.8", "-0.3"], ["-0.4", "0.9"]]), "(E-A)"),
                 (Mat([[1, 2], [2, 4]]), "singulär"),
                 (Mat([[1, 2, 3], [4, 5, 6]]), "nicht quadratisch"),
                 (Mat([[4]]), "1 × 1"), (Mat([[0, 1], [1, 0]]), "Vertauschungsmatrix"),
                 (Mat([[1000000, 2], [3, 4]]), "große Einträge"),
                 (Mat([["0.1", "0.2"], ["0.3", "0.6"]]), "singulär mit Dezimalzahlen")):
        emit("inverse", [M], ("Inverse " + s).rstrip())
    for i in range(3):
        while True:
            M = rand_int_mat(3, 3, -5, 5)
            if det(fmat(M)) != 0:
                break
        emit("inverse", [M], "zufällig 3 × 3 ganzzahlig")
    emit("inverse", [Lst([1, 2])], "Fehler: Liste")
    emit("inverse", ["7"], "Fehler: Zahl")
    add("inverse", "inverse([a,b;c,d])", "verify: symbolische 2 × 2-Inverse (adj/det)",
        [{"equals": "[d/(a*d-b*c),-b/(a*d-b*c);-c/(a*d-b*c),a/(a*d-b*c)]",
          "at": {"a": 2, "b": 1, "c": 5, "d": 4}}])

    # ------------------------------------------------------------------ transponiert
    for M, s in ((Mat([[1, 2, 3], [4, 5, 6]]), ""), (Mat([[1, 2, 3], [0, 1, 4], [5, 6, 0]]), ""),
                 (BFV, "B_FV^T"), (Mat([[1, 2, 3]]), "Zeile -> Spalte"),
                 (Mat([[1], [2], [3]]), "Spalte -> Zeile"), (Mat([[5]]), "1 × 1"),
                 (Mat([["-0.5", "1.25"], ["3.75", "-2"]]), "dezimal"),
                 (rand_int_mat(3, 4, -1000, 1000), "zufällig 3 × 4")):
        emit("transponiert", [M], ("Transponierte " + s).rstrip())
    emit("transponiert", [Lst([1, 2, 3])], "Liste (Spaltenvektor) -> Zeilenvektor")
    emit("transponiert", ["5"], "Fehler: Zahl")

    # ------------------------------------------------------------------ determinante
    for M, s in ((Mat([[2, 1], [5, 3]]), "det = 1"), (Mat([[4, 7], [2, 6]]), "det = 10"),
                 (Mat([[1, 2, 3], [0, 1, 4], [5, 6, 0]]), "det = 1"),
                 (Mat([[2, 0, 1], [1, 3, 2], [1, 1, 2]]), "det = 6"),
                 (Mat([["0.8", "-0.3"], ["-0.4", "0.9"]]), "det = 0.6"),
                 (Mat([[1, 2], [2, 4]]), "det = 0"),
                 (Mat([["0.9", "-0.2", "-0.1"], ["-0.2", "0.9", "-0.2"], ["-0.1", "-0.3", "0.9"]]),
                  "det(E-A) = 0.62"),
                 (Mat([[-7]]), "1 × 1 negativ"), (rand_int_mat(4, 4, -20, 20), "zufällig 4 × 4"),
                 (rand_int_mat(3, 3, -100000, 100000), "zufällig 3 × 3 groß")):
        emit("determinante", [M], s)
    emit("determinante", [Mat([[1, 2, 3]])], "Fehler: nicht quadratisch")
    emit("determinante", [Lst([1, 2])], "Fehler: Liste")
    add("determinante", "determinante([a,b;c,d])", "verify: symbolisch a·d − b·c",
        [{"equals": "a*d-b*c", "at": {"a": 1.5, "b": 2, "c": 3, "d": 0.7}}])

    # ------------------------------------------------------------------ einheitsmatrix
    for n in ("1", "2", "3", "4", str(RNG.randint(5, 8)), "3."):
        emit("einheitsmatrix", [n], f"Einheitsmatrix n = {n}")
    for n in ("0", "-2", "2.5"):
        emit("einheitsmatrix", [n], f"Fehler: n = {n}")
    add("einheitsmatrix", "einheitsmatrix(x)", "verify: Fehler: n = x (Symbol)", chk_err())

    # ------------------------------------------------------------------ lgs
    cases = [
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), ""),
        (Mat([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]]), Lst([8, -11, -3]), ""),
        (Mat([[1, 1, 1], [2, -1, 3], [1, 2, -1]]), Lst([6, 9, 2]), ""),
        (Mat([["1.5", 2], ["0.5", -1]]), Lst(["9.5", "-0.5"]), "dezimal"),
        (Mat([[1, 2, 0, 1], [0, 1, -1, 2], [3, 0, 1, 0], [1, 1, 1, 1]]), Lst([7, 6, 5, 10]), "4 × 4"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 6]), "unendlich viele"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 7]), "keine Lösung"),
        (Mat([[1, 0, 2], [2, 1, 0], [0, -1, 1]]), Lst([8, 1, 4]),
         "Linearkombination: Koeffizienten (2/3, −1/3, 11/3)"),
        (Mat([["0.8", "-0.3"], ["-0.4", "0.9"]]), Lst([60, 120]), "(E−A)·x = n"),
        (Mat([[0, 1], [1, 0]]), Lst([3, 4]), "Pivot 0 in der ersten Zeile"),
        (Mat([[1, 1], [1, -1], [2, 0]]), Lst([2, 0, 2]), "überbestimmt, lösbar"),
        (Mat([[1, 1], [1, -1], [2, 0]]), Lst([2, 0, 3]), "überbestimmt, widersprüchlich"),
        (Mat([[1, 1, 1], [1, 2, 3]]), Lst([6, 14]), "unterbestimmt"),
        (Mat([[0, 0], [0, 0]]), Lst([0, 0]), "Nullmatrix, b = 0"),
        (Mat([[0, 0], [0, 0]]), Lst([0, 1]), "Nullmatrix, b ≠ 0"),
        (Mat([[2]]), Lst([4]), "1 × 1"),
        (Mat([[2, 1], [5, 3]]), Mat([[5], [13]]), "b als Spaltenmatrix"),
        (Mat([[2, 1], [5, 3]]), Mat([[5, 13]]), "b als Zeilenmatrix"),
        (Mat([[1, 2, 3], [2, 4, 6], [1, 1, 1]]), Lst([6, 12, 3]), "Rang 2, unendlich viele"),
        (Mat([[1, 2, 3], [2, 4, 6], [1, 1, 1]]), Lst([6, 13, 3]), "Rang 2, keine Lösung"),
        (Mat([[1000000, 1], [1, 1]]), Lst([1000001, 2]), "große Einträge"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13, 1]), "Fehler: b zu lang"),
        (Mat([[1, 2], [3, 4]]), "5", "Fehler: b ist eine Zahl"),
    ]
    for A, b, s in cases:
        emit("lgs", [A, b], ("LGS " + s).rstrip())
    add("lgs", "lgs({1,2},{3,4})", "verify: Fehler: A ist eine Liste", chk_err())
    add("lgs", "lgs([a,1;5,3],{5,13})", "verify: Fehler: Parameter in A", chk_err())
    for i in range(4):
        n = RNG.randint(2, 4)
        while True:
            A = rand_int_mat(n, n, -6, 6)
            if det(fmat(A)) != 0:
                break
        xs = [F(RNG.randint(-9, 9), RNG.choice([1, 1, 2, 3])) for _ in range(n)]
        b = Lst([str(v) for v in mvec(fmat(A), xs)])
        emit("lgs", [A, b], f"zufällig {n} × {n}, Lösung mit Brüchen")
    A = rand_dec_mat(3, 3, 1)
    while det(fmat(A)) == 0:
        A = rand_dec_mat(3, 3, 1)
    emit("lgs", [A, Lst([rand_dec(), rand_dec(), rand_dec()])], "zufällig 3 × 3 dezimal")

    # ------------------------------------------------------------------ lgsprobe
    P = [
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), Lst([2, 1]), "richtige Lösung"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), Lst([1, 3]), "falsche Lösung"),
        (Mat([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]]), Lst([8, -11, -3]), Lst([2, 3, -1]), "richtig"),
        (Mat([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]]), Lst([8, -11, -3]), Lst([2, 3, 1]), "falsch"),
        (Mat([["1.5", 2], ["0.5", -1]]), Lst(["9.5", "-0.5"]), Lst(["3.4", "2.2"]), "dezimal richtig"),
        (Mat([[1, 2, 0, 1], [0, 1, -1, 2], [3, 0, 1, 0], [1, 1, 1, 1]]), Lst([7, 6, 5, 10]),
         Lst(["0.3", "1.1", "4.1", "4.5"]), "richtig"),
        (Mat([[1, 0, 2], [2, 1, 0], [0, -1, 1]]), Lst([8, 1, 4]), Lst(["2/3", "-1/3", "11/3"]),
         "Linearkombination exakt"),
        (Mat([[1, 0, 2], [2, 1, 0], [0, -1, 1]]), Lst([8, 1, 4]), Lst(["0.667", "-0.333", "3.667"]),
         "Linearkombination richtig gerundet"),
        (Mat([[1, 0, 2], [2, 1, 0], [0, -1, 1]]), Lst([8, 1, 4]), Lst(["0.67", "-0.33", "3.6"]),
         "Linearkombination: 3.6 ist falsch gerundet (3.67)"),
        (Mat([[3, 0], [0, 3]]), Lst([1, 2]), Lst(["0.33", "0.67"]), "Brüche richtig gerundet"),
        (Mat([[3, 0], [0, 3]]), Lst([1, 2]), Lst(["0.35", "0.67"]), "0.35 ist keine Rundung von 1/3"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 6]), Lst([1, 1]), "eine von unendlich vielen"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 6]), Lst([1, 2]), "keine Lösung des LGS"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 7]), Lst([1, 1]), "LGS ohne Lösung"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 6]), Lst(["0.34", "1.33"]),
         "unendlich viele: gerundetes Element (t = 1.33)"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), Lst([2, "1.5"]), "deutlich falsch (Dezimalzahl)"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), Mat([[2], [1]]), "x als Spaltenmatrix"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), Lst([2, 1, 0]), "Fehler: x zu lang"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13, 0]), Lst([2, 1]), "Fehler: b zu lang"),
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), "2", "Fehler: x ist eine Zahl"),
        # deliberate: a whole-number exact solution answered one unit off is NOT a rounding of it
        (Mat([[2, 1], [5, 3]]), Lst([5, 13]), Lst(["1.9", 1]),
         "1.9 ist keine Rundung der exakten Lösung 2 (istlsg sagt hier ebenfalls FALSCH)"),
        (Mat([[1, 1], [1, -1]]), Lst([2, 0]), Lst(["1.1", "0.9"]),
         "1.1/0.9 statt der exakten Lösung 1/1 (Probe: 1.1−0.9 = 0.2 ≠ 0)"),
        (Mat([[1, 2], [2, 4]]), Lst([3, 6]), Lst(["0.6", "1.3"]),
         "unendlich viele: (0.6, 1.3) ist kein gerundetes Element (x1 = 3−2·x2 ∈ (0.3, 0.5])"),
    ]
    for A, b, x, s in P:
        emit("lgsprobe", [A, b, x], "Probe " + s)
    add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{3-2*t,t})", "verify: allgemeine Lösung mit Parameter t",
        [{"startswith": ref_lgsprobe(Mat([[1, 2], [2, 4]]), Lst([3, 6]), Lst(["3-2*t", "t"]))}])
    add("lgsprobe", "lgsprobe([1,2;2,4],{3,6},{3-t,t})", "verify: falsche allgemeine Lösung",
        [{"startswith": ref_lgsprobe(Mat([[1, 2], [2, 4]]), Lst([3, 6]), Lst(["3-t", "t"]))}])
    for i in range(3):
        n = 3
        while True:
            A = rand_int_mat(n, n, -6, 6)
            if det(fmat(A)) != 0:
                break
        xs = [F(RNG.randint(-30, 30), RNG.choice([3, 7, 9])) for _ in range(n)]
        b = Lst([str(v) for v in mvec(fmat(A), xs)])
        good = Lst([f"{float(v):.3f}" for v in xs])          # correct rounding to 3 decimals
        emit("lgsprobe", [A, b, good], "zufällig: richtig auf 3 Stellen gerundet")
        bad = Lst([f"{float(v) + (0.004 if j == 0 else 0):.3f}" for j, v in enumerate(xs)])
        emit("lgsprobe", [A, b, bad], "zufällig: x1 um 4 Einheiten der 3. Stelle falsch")

    # ------------------------------------------------------------------ produktion / nachfrage
    A2 = Mat([["0.2", "0.3"], ["0.4", "0.1"]])
    A3 = Mat([["0.1", "0.2", "0.1"], ["0.2", "0.1", "0.2"], ["0.1", "0.3", "0.1"]])
    emit("produktion", [A2, Lst([60, 120])], "x = (E−A)^-1·n")
    emit("produktion", [A3, Lst([35, 130, 65])], "3 Sektoren, x = (E−A)^-1·n")
    emit("produktion", [A3, Lst([50, 100, 80])], "nicht ganzzahlig")
    emit("produktion", [Mat([["1/5", "3/10"], ["2/5", "1/10"]]), Lst([60, 120])], "exakte Brüche")
    emit("produktion", [Mat([[0, 0], [0, 0]]), Lst([7, -3])], "A = 0: x = n")
    emit("produktion", [A2, Mat([[60], [120]])], "n als Spaltenmatrix")
    emit("produktion", [Mat([["0.5", "0.5"], ["0.5", "0.5"]]), Lst([1, 1])], "Fehler: det(E−A) = 0")
    emit("produktion", [Mat([["0.2", "0.3", "0.1"], ["0.4", "0.1", "0.2"]]), Lst([1, 2])], "Fehler: nicht quadratisch")
    emit("produktion", [A2, Lst([60, 120, 1])], "Fehler: n zu lang")
    emit("produktion", [A2, "60"], "Fehler: n ist eine Zahl")
    for i in range(2):
        A = Mat([[f"{RNG.randint(0, 3000) / 10000:.4f}" for _ in range(3)] for _ in range(3)])
        n_ = Lst([RNG.randint(10, 500) for _ in range(3)])
        emit("produktion", [A, n_], "zufällig 3 Sektoren")
    emit("nachfrage", [A2, Lst([150, 200])], "n = (E−A)·x")
    emit("nachfrage", [A3, Lst([100, 200, 150])], "3 Sektoren, n = (E−A)·x")
    emit("nachfrage", [A3, Lst(["111.129", "170.968", "158.226"])], "rückwärts (gerundetes x)")
    emit("nachfrage", [Mat([["1/5", "3/10"], ["2/5", "1/10"]]), Lst([150, 200])], "exakte Brüche")
    emit("nachfrage", [Mat([[0, 0], [0, 0]]), Lst([7, -3])], "A = 0: n = x")
    emit("nachfrage", [Mat([["0.9", "0.5"], ["0.6", "0.8"]]), Lst([100, 100])], "Eigenverbrauch > Produktion: n negativ")
    emit("nachfrage", [A2, Lst([150])], "Fehler: x zu kurz")
    emit("nachfrage", [Mat([[1, 2, 3]]), Lst([1, 2, 3])], "Fehler: nicht quadratisch")
    emit("nachfrage", [Lst([1, 2]), Lst([1, 2])], "Fehler: A ist eine Liste")
    for i in range(2):
        A = Mat([[f"{RNG.randint(0, 30) / 100:.2f}" for _ in range(3)] for _ in range(3)])
        x_ = Lst([RNG.randint(100, 100000) for _ in range(3)])
        emit("nachfrage", [A, x_], "zufällig 3 Sektoren (große Produktion)")

    # ------------------------------------------------------------------ abbildung / bedarf
    for v, s in (([1, 0], "f(e1)"), ([0, 1], "f(e2)"), ([1, 1], "f(a)"),
                 ([2, -1], "f(b)"), ([5, -2], "f(c)"),
                 (["-0.3", "-1.5"], "f(d) dezimal")):
        emit("abbildung", [MF, Lst(v)], s)
    for v, s in (([1, 3, -2], "g(1,3,−2)"), (["-1/2", 1, 0], "g(−1/2,1,0)"),
                 (["-0.5", 1, 0], "g(−0.5,1,0) dezimal"), ([-2, -5, 1], "g(−2,−5,1)")):
        emit("abbildung", [MG, Lst(v)], s)
    add("abbildung", "abbildung([2,-1,3;0,1,-2],{x,y,z})", "verify: g komponentenweise",
        [{"equals": ref_abbildung_sym(MG, "x y z"), "at": {"x": 1.3, "y": -0.7, "z": 2.1}}])
    emit("abbildung", [Mat([[1, -2, "0.5"], [0, 3, 4], ["-1.5", 2, 1]]), Lst([2, -1, 4])], "Formeltest A·v")
    emit("abbildung", [Mat([[3, 0, -1, 2], [1, 5, 2, -4]]), Lst([1, 2, 3, 4])], "Formeltest 2 × 4")
    emit("abbildung", [Mat([[1, 2, 0], [0, -1, 4]]), Lst([3, -2, "0.5"])], "f(v) aus f(e1),f(e2),f(e3)")
    emit("abbildung", [Mat([[1, 0, 2], [2, 1, 0], [0, -1, 1]]), Lst([2, -1, 3])], "Linearkombination 2·b1−b2+3·b3")
    emit("abbildung", [Mat([["0.5", 2], [-3, "1.5"], [4, 0], [1, -2]]), Lst(["1.5", "-1.25"])],
         "Linearkombination dezimal")
    emit("abbildung", [Mat([[1, 2, 5, 10, 20, 50, 100, 200]]), Lst([2, 0, 1, 3, 2, 0, 1, 1])],
         "Münzvektor: Wert 377 Cent")
    emit("abbildung", [MF, Mat([[5], [-2]])], "v als Spaltenmatrix")
    emit("abbildung", [MF, Lst([1, 2, 3])], "Fehler: v hat 3 statt 2 Komponenten")
    emit("abbildung", [Lst([1, 2]), Lst([1, 2])], "Fehler: M ist eine Liste")
    emit("abbildung", [MF, "5"], "Fehler: v ist eine Zahl")
    emit("bedarf", [BFV, Lst([1500, 1200, 500])], "Futterbedarf")
    emit("bedarf", [Mat([[34, 78, 98]]), Lst([1500, 1200, 500])], "Futterkosten 193600")
    emit("bedarf", [BGF, Lst([10300, 5100, 5400, 11300])], "Probe B_GF·f = 193600")
    emit("bedarf", [MZP, Lst([50, 30])], "z = M_ZP·p")
    emit("bedarf", [MRZ, Lst([130, 80, 270])], "r = M_RZ·z")
    emit("bedarf", [Mat([[2, 0, 1], [1, 3, 0]]), Lst([10, 20, 5])], "Formeltest z")
    emit("bedarf", [MZP, Lst(["2.5", "0.5"])], "dezimale Stückzahlen")
    emit("bedarf", [MZP, Lst([50])], "Fehler: p zu kurz")
    emit("bedarf", ["3", Lst([50, 30])], "Fehler: M ist eine Zahl")
    emit("bedarf", [rand_int_mat(4, 3, 0, 20), Lst([RNG.randint(0, 5000) for _ in range(3)])], "zufällig")

    # ------------------------------------------------------------------ gesamtbedarf / rohstoffe
    emit("gesamtbedarf", [MRZ, MZP], "M_RP = M_RZ·M_ZP")
    emit("gesamtbedarf", [Mat([[1, 2], [0, 4], [3, 1]]), Mat([[2, 0, 1], [1, 3, 0]])], "Formeltest M_RP")
    emit("gesamtbedarf", [BGF, BFV], "B_GV = B_GF·B_FV")
    emit("gesamtbedarf", [Mat([["0.5", "1.5"], [2, "0.25"]]), Mat([[4, 0, 2], [1, "0.5", 3]])], "dezimal")
    emit("gesamtbedarf", [MZP, MRZ], "Fehler: falsche Reihenfolge M_ZP·M_RZ (3×2 · 4×3)")
    emit("gesamtbedarf", [Mat([[1, 2]]), Mat([[1, 2]])], "Fehler: 1×2 · 1×2")
    emit("gesamtbedarf", [Lst([1, 2]), MZP], "Fehler: M_RZ ist eine Liste")
    emit("gesamtbedarf", [rand_int_mat(3, 4, 0, 9), rand_int_mat(4, 2, 0, 9)], "zufällig 3×4 · 4×2")
    emit("rohstoffe", [MRZ, MZP, Lst([50, 30])], "r = M_RZ·M_ZP·p")
    emit("rohstoffe", [Mat([[1, 2], [0, 4], [3, 1]]), Mat([[2, 0, 1], [1, 3, 0]]), Lst([10, 20, 5])],
         "Formeltest r = (165, 280, 145)")
    emit("rohstoffe", [BGF, BFV, Lst([1500, 1200, 500])], "Kostenkette 193600")
    emit("rohstoffe", [MRZ, MZP, Mat([[50, 30]])], "p als Zeilenmatrix")
    emit("rohstoffe", [MRZ, MZP, Lst(["12.5", "0.5"])], "dezimale Stückzahlen")
    emit("rohstoffe", [MRZ, MZP, Lst([50, 30, 1])], "Fehler: p zu lang")
    emit("rohstoffe", [MZP, MRZ, Lst([50, 30])], "Fehler: Reihenfolge vertauscht")
    emit("rohstoffe", [rand_int_mat(2, 3, 0, 9), rand_int_mat(3, 3, 0, 9), Lst([RNG.randint(0, 99) for _ in range(3)])],
         "zufällig")

    # ------------------------------------------------------------------ leslie
    emit("leslie", [Lst([0, 2, "1.5"]), Lst(["0.8", "0.3"])], "Leslie-Matrix")
    emit("leslie", [Lst([6, "0.025"]), Lst([4])], "L (b1 = 4 Samen)")
    emit("leslie", [Lst([6, "0.025"]), "4"], "L, b als Zahl")
    add("leslie", "leslie({100*0.1*0.6,0.1*0.25},{100*0.1*0.4})",
        "verify: aus den Prozentangaben (f2 = 2.5 %, nicht 0.25 %)",
        chk_matrix(ref_leslie(Lst(["6", "0.025"]), Lst(["4"]))))
    emit("leslie", [Lst([0, "1.5", 1, "0.5"]), Lst(["0.5", "0.8", "0.25"])], "Formeltest 4 Klassen")
    emit("leslie", [Mat([[0, 2, "1.5"]]), Mat([["0.8", "0.3"]])], "f und b als Zeilenmatrizen")
    emit("leslie", [Lst([RNG.randint(0, 5) for _ in range(5)]),
                    Lst([f"{RNG.randint(1, 99) / 100:.2f}" for _ in range(4)])], "zufällig 5 Klassen")
    emit("leslie", [Lst([0, 0]), Lst([0])], "Nullraten")
    emit("leslie", [Lst([1, 2, 3]), Lst(["0.5"])], "Fehler: b zu kurz")
    emit("leslie", [Lst([1, 2]), Lst(["0.5", "0.4"])], "Fehler: b zu lang")
    emit("leslie", [Lst([1]), Lst(["0.5"])], "Fehler: nur 1 Klasse")
    emit("leslie", [Lst([1, -2]), Lst(["0.5"])], "Fehler: negative Fruchtbarkeit")
    emit("leslie", [Lst([1, 2]), Lst(["-0.5"])], "Fehler: negative Übertrittsrate")
    emit("leslie", ["5", Lst([1])], "Fehler: f ist eine Zahl")

    # ------------------------------------------------------------------ population(en)
    emit("population", [FIB, Lst([0, 1]), "5"], "v5 = (5, 8)")
    emit("population", [FIB, Lst([1, 0]), "5"], "Startvektor (1;0): (3, 5)")
    emit("population", [FIB, Lst([0, 1]), "10"], "Formeltest v10 = (55, 89)")
    emit("population", [FIB, Lst([1, 0]), "12"], "Formeltest M^12·(1,0)")
    emit("population", [FIB, Lst([21, 34]), "1"], "ein Schritt (21,34) -> (34,55)")
    emit("population", [FIB, Lst([0, 1]), "30"], "Fibonacci k = 30 (große Werte)")
    emit("population", [L2, Lst([1, 0]), "3"], "p3 = (217.2, 144.4)")
    emit("population", [Mat([[6, "0.0025"], [4, 0]]), Lst([1, 0]), "3"],
         "f2 = 0,25 % statt 2,5 %: (216.12, 144.04)")
    for k in ("1", "2", "3", "4"):
        emit("population", [L3, Lst([10, 0, 0]), k], f"p{k}")
    emit("population", [LES, Lst([100, 50, 20, 10]), "1"], "Formeltest p1")
    emit("population", [LES, Lst([100, 50, 20, 10]), "3"], "Formeltest p3")
    emit("population", [L2, Lst([1, 0]), "0"], "k = 0: p0")
    emit("population", [L2, Mat([[1], [0]]), "3"], "p0 als Spaltenmatrix")
    emit("population", [L2, Lst([1, 0]), "3."], "k als Dezimalzahl 3.")
    emit("population", [L2, Lst([1, 0]), "-1"], "Fehler: k negativ")
    emit("population", [L2, Lst([1, 0]), "2.5"], "Fehler: k nicht ganz")
    emit("population", [Mat([[6, "0.025", 1], [4, 0, 0]]), Lst([1, 0]), "3"], "Fehler: L nicht quadratisch")
    emit("population", [L2, Lst([1, 0, 0]), "3"], "Fehler: p0 zu lang")
    emit("populationen", [FIB, Lst([0, 1]), "5"], "Monate 0 bis 5")
    emit("populationen", [L2, Lst([1, 0]), "3"], "Jahre 0 bis 3")
    emit("populationen", [L3, Lst([10, 0, 0]), "4"], "Perioden 0 bis 4")
    emit("populationen", [LES, Lst([100, 50, 20, 10]), "3"], "Formeltest 0 bis 3")
    emit("populationen", [FIB, Lst([0, 1]), "0"], "k = 0: nur p0")
    emit("populationen", [Mat([["0.5", 2], ["0.25", "0.75"]]), Lst([40, 60]), "6"], "dezimal 2 Klassen")
    emit("populationen", [FIB, Lst([0, 1]), "-2"], "Fehler: k negativ")
    emit("populationen", [FIB, Lst([0, 1, 1]), "5"], "Fehler: p0 zu lang")
    emit("populationen", [Lst([0, 1]), Lst([0, 1]), "5"], "Fehler: L ist eine Liste")

    # ------------------------------------------------------------------ abbmatrix
    def amx(fl, vl, src):
        res = ref_abbmatrix(Lst(fl), Lst(vl))
        call = f"abbmatrix({ctext(Lst(fl))},{ctext(Lst(vl))})"
        if res == ERR:
            add("abbmatrix", call, "verify: " + src, chk_err())
            return
        syms = set()
        for r in res:
            for c in r:
                syms |= {s.name for s in c.free_symbols}
        if syms:
            txt = "[" + ";".join(",".join(str(c).replace("**", "^") for c in r) for r in res) + "]"
            add("abbmatrix", call, "verify: " + src, [{"equals": txt, "at": {s: 1.7 for s in sorted(syms)}}])
        else:
            rows = [[F(str(c)) for c in r] for r in res]
            add("abbmatrix", call, "verify: " + src, chk_matrix(rows))

    amx(["2*x+y", "-2*x+3*y", "-x"], ["x", "y"], "Funktionsmatrix M_f")
    amx(["2*x-y+3*z", "y-2*z"], ["x", "y", "z"], "rückwärts: M_g")
    amx(["a", "j+a"], ["j", "a"], "Fibonacci-Matrix aus j_(k+1) = a_k, a_(k+1) = j_k + a_k")
    amx(["2*x2+1.5*x3", "0.8*x1", "0.3*x2"], ["x1", "x2", "x3"], "Klassengleichungen -> Leslie-Matrix")
    amx(["x/2-y/3", "0.25*y"], ["x", "y"], "Brüche und Dezimalzahlen")
    amx(["2*x+y", "-2*x+3*y", "-x"], ["y", "x"], "Variablen in anderer Reihenfolge (Spalten vertauscht)")
    amx(["x+y"], ["x", "y", "z"], "Variable z kommt nicht vor (Spalte 0)")
    amx(["k*x+y"], ["x", "y"], "symbolischer Koeffizient k")
    amx(["x^2", "y"], ["x", "y"], "Fehler: x^2 nicht linear")
    amx(["x*y", "y"], ["x", "y"], "Fehler: x·y nicht linear")
    amx(["x+1", "y"], ["x", "y"], "Fehler: konstanter Summand")
    add("abbmatrix", "abbmatrix({sin(x)},{x})", "verify: Fehler: sin(x) nicht linear", chk_err())
    add("abbmatrix", "abbmatrix(2*x+y,{x,y})", "verify: Fehler: f keine Liste", chk_err())
    add("abbmatrix", "abbmatrix({x+y},{x,5})", "verify: Fehler: Zahl in der Variablenliste", chk_err())


if __name__ == "__main__":
    build()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(VECTORS, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    counts = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(len(VECTORS), "vectors written to", os.path.normpath(OUT))
    for k in sorted(counts):
        print(f"  {k:15s} {counts[k]}")
