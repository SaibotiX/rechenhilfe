"""Independent reference implementation for package p03 ebene-figuren (plane figures, triangle
solving with the sine and cosine laws) and generator of tests/vectors/p03_ebene_figuren.verify.json.

Written from the usual textbook formulas and CATALOG.md, independently of the expected-value script
tests/vectors/p03_ebene_figuren_expected.py.

Mathematics (usual textbook symbols):
  allgemeines Dreieck   A = a*ha/2 = b*hb/2 = c*hc/2, u = a+b+c
  Heron                 A = sqrt(s(s-a)(s-b)(s-c)), s = (a+b+c)/2
  rechtw. Dreieck       A = a*b/2 = c*hc/2, hc^2 = p*q, a^2 = c*p, b^2 = c*q, a^2+b^2 = c^2
  gleichs. Dreieck      A = a^2/4*sqrt(3) = a*h/2, h = a/2*sqrt(3)
  Quadrat A = a^2, u = 4a; Rechteck A = ab, u = 2a+2b; Raute A = a*ha = e*f/2, u = 4a;
  Parallelogramm A = a*ha = b*hb, u = 2a+2b; Trapez A = (a+c)*h/2; Deltoid A = e*f/2
  Kreis A = pi r^2, u = 2 pi r; Sektor b = pi r alpha/180, A = pi r^2 alpha/360 = b r/2 (alpha in degrees)
  Sinussatz a/sin(alpha) = b/sin(beta) = c/sin(gamma) = 2R; Cosinussatz; A = 1/2 b c sin(alpha)
  Inkreisradius r = A/s = 2A/u.

Independence notes: the SSW case of the triangle solver is solved here through the quadratic equation of the
Cosinussatz in the unknown side (s_k^2 - 2 s_o cos(theta) s_k + s_o^2 - s_m^2 = 0), not with arcsin;
all remaining angles always come from the Cosinussatz of the three final sides (mpmath, 40 digits).

Run:  .venv/bin/python tests/reference/p03_ebene_figuren_ref.py   (writes the verify file)
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import mpmath as mp

mp.mp.dps = 40
PI = mp.pi
ERR = "ERR"          # marker for "the function must return a string that starts with Fehler"
X = None             # marker for the unknown x

OUT = Path(__file__).resolve().parents[1] / "vectors" / "p03_ebene_figuren.verify.json"


def M(v):
    """mpmath number from an int/float/str (str is parsed exactly, e.g. '2.5')."""
    return mp.mpf(v) if not isinstance(v, mp.mpf) else v


def deg(rad):
    return rad * 180 / PI


def rad(d):
    return d * PI / 180


def acos_deg(c):
    c = max(min(c, mp.mpf(1)), mp.mpf(-1))
    return deg(mp.acos(c))


def count_x(*args):
    return sum(1 for a in args if a is X)


def f(v):
    return float(v)


# ----------------------------------------------------------------------------------------------- triangle
def tri_full(a, b, c):
    """All quantities of the triangle with sides a, b, c (degrees)."""
    al = acos_deg((b * b + c * c - a * a) / (2 * b * c))
    be = acos_deg((a * a + c * c - b * b) / (2 * a * c))
    ga = 180 - al - be
    s = (a + b + c) / 2
    A = mp.sqrt(s * (s - a) * (s - b) * (s - c))
    return {"a": a, "b": b, "c": c, "Winkel α (°)": al, "Winkel β (°)": be, "Winkel γ (°)": ga,
            "Fläche A": A, "Umfang u": a + b + c, "Umkreis R": a * b * c / (4 * A),
            "Inkreis r": A / s, "ha": 2 * A / a, "hb": 2 * A / b, "hc": 2 * A / c}


def dreieck(a, b, c, wa, wb, wc):
    """Returns ERR or a list of 1 or 2 solution dicts."""
    S = [a, b, c]
    W = [wa, wb, wc]
    ks = [i for i in range(3) if S[i] is not X]
    kw = [i for i in range(3) if W[i] is not X]
    if len(ks) + len(kw) != 3 or len(ks) == 0:
        return ERR
    S = [M(s) if s is not X else None for s in S]
    W = [M(w) if w is not X else None for w in W]
    for i in ks:
        if S[i] <= 0:
            return ERR
    for i in kw:
        if W[i] <= 0 or W[i] >= 180:
            return ERR
    if len(ks) == 3:
        a, b, c = S
        if a >= b + c or b >= a + c or c >= a + b:
            return ERR
        return [tri_full(a, b, c)]
    if len(ks) == 1:                       # WSW / SWW: third angle, then Sinussatz
        i = ks[0]
        (k,) = [j for j in range(3) if W[j] is None]
        W[k] = 180 - sum(W[j] for j in range(3) if j != k)
        if W[k] <= 0:
            return ERR
        d = S[i] / mp.sin(rad(W[i]))      # = 2R
        sides = [d * mp.sin(rad(W[j])) for j in range(3)]
        return [tri_full(*sides)]
    # two sides, one angle
    (k,) = [j for j in range(3) if S[j] is None]      # unknown side
    (m,) = kw                                          # known angle
    others = [j for j in range(3) if j != k]
    if m == k:                                         # SWS: Cosinussatz
        o1, o2 = others
        sk2 = S[o1] ** 2 + S[o2] ** 2 - 2 * S[o1] * S[o2] * mp.cos(rad(W[m]))
        S[k] = mp.sqrt(sk2)
        return [tri_full(*S)]
    # SSW: quadratic in the unknown side s_k (angle m opposite known side m, o = other known side)
    (o,) = [j for j in others if j != m]
    th = rad(W[m])
    D = S[m] ** 2 - (S[o] * mp.sin(th)) ** 2
    if D < -mp.mpf(10) ** -30 * S[m] ** 2:
        return ERR
    if abs(D) <= mp.mpf(10) ** -30 * S[m] ** 2:        # sin = 1 exactly (40-digit noise): one solution
        D = mp.mpf(0)
    roots = []
    base = S[o] * mp.cos(th)
    for sgn in (1, -1):
        r = base + sgn * mp.sqrt(D)
        if r > mp.mpf(10) ** -25 * (S[m] + S[o]) and all(r != q for q in roots):
            roots.append(r)
    if not roots:
        return ERR
    sols = []
    for r in roots:                                   # + root first = acute angle at o (Loesung 1)
        T = list(S)
        T[k] = r
        sols.append(tri_full(*T))
    return sols


# ----------------------------------------------------------------------------------------------- other figures
def heron(a, b, c):
    if X in (a, b, c):
        return ERR
    a, b, c = M(a), M(b), M(c)
    if min(a, b, c) <= 0 or a >= b + c or b >= a + c or c >= a + b:
        return ERR
    s = (a + b + c) / 2
    return mp.sqrt(s * (s - a) * (s - b) * (s - c))


def dreieckgh(g, h, A):
    if count_x(g, h, A) != 1:
        return ERR
    vals = [M(v) for v in (g, h, A) if v is not X]
    if min(vals) <= 0:
        return ERR
    if A is X:
        g, h = M(g), M(h)
        A = g * h / 2
    elif g is X:
        h, A = M(h), M(A)
        g = 2 * A / h
    else:
        g, A = M(g), M(A)
        h = 2 * A / g
    return {"Grundlinie g": g, "Höhe h": h, "Fläche A": A}


def rechtwdreieck(a, b, c):
    if count_x(a, b, c) != 1:
        return ERR
    if min(M(v) for v in (a, b, c) if v is not X) <= 0:
        return ERR
    if c is X:
        a, b = M(a), M(b)
        c = mp.sqrt(a * a + b * b)
    elif b is X:
        a, c = M(a), M(c)
        if a >= c:
            return ERR
        b = mp.sqrt(c * c - a * a)
    else:
        b, c = M(b), M(c)
        if b >= c:
            return ERR
        a = mp.sqrt(c * c - b * b)
    al = deg(mp.asin(a / c))           # sin(alpha) = opposite side / hypotenuse
    return {"Kathete a": a, "Kathete b": b, "Hypotenuse c": c, "Winkel α (°)": al, "Winkel β (°)": 90 - al,
            "Fläche A": a * b / 2, "Umfang u": a + b + c, "Höhe hc": a * b / c,
            "Abschnitt p": a * a / c, "Abschnitt q": b * b / c}


def hoehensatz(p, q, h):
    if count_x(p, q, h) != 1:
        return ERR
    if min(M(v) for v in (p, q, h) if v is not X) <= 0:
        return ERR
    if h is X:
        p, q = M(p), M(q)
        h = mp.sqrt(p * q)
    elif p is X:
        q, h = M(q), M(h)
        p = h * h / q
    else:
        p, h = M(p), M(h)
        q = h * h / p
    c = p + q
    return {"Abschnitt p": p, "Abschnitt q": q, "Höhe hc": h, "Hypotenuse c": c,
            "Kathete a": mp.sqrt(c * p), "Kathete b": mp.sqrt(c * q), "Fläche A": c * h / 2}


def kathetensatz(a, c, p):
    if count_x(a, c, p) != 1:
        return ERR
    if min(M(v) for v in (a, c, p) if v is not X) <= 0:
        return ERR
    if p is X:
        a, c = M(a), M(c)
        if a >= c:
            return ERR
        p = a * a / c
    elif a is X:
        c, p = M(c), M(p)
        if p >= c:
            return ERR
        a = mp.sqrt(c * p)
    else:
        a, p = M(a), M(p)
        if p >= a:
            return ERR
        c = a * a / p
    q = c - p
    b = mp.sqrt(c * c - a * a)        # Pythagoras (independent of b^2 = c*q)
    return {"Kathete a": a, "Hypotenuse c": c, "Abschnitt p": p, "Abschnitt q": q, "Kathete b": b,
            "Höhe hc": a * b / c, "Fläche A": a * b / 2}


def istrechtwinklig(a, b, c):
    """('Ja', hyp) / ('Nein', None) / ERR.  Exact test on the given (decimal) values."""
    if X in (a, b, c):
        return ERR
    v = [M(a), M(b), M(c)]
    if min(v) <= 0:
        return ERR
    hi = max(range(3), key=lambda i: (v[i], i))
    o = [v[j] for j in range(3) if j != hi]
    if v[hi] >= o[0] + o[1]:
        return ERR
    # right angle <=> cos(largest angle) = (p^2+q^2-h^2)/(2pq) = 0; tolerance only for 14-digit decimals
    if abs(o[0] ** 2 + o[1] ** 2 - v[hi] ** 2) / (2 * o[0] * o[1]) <= mp.mpf(10) ** -12:
        return ("Ja", "abc"[hi])
    return ("Nein", None)


def gleichsdreieck(a, h, A):
    if count_x(a, h, A) != 2:
        return ERR
    if a is not X:
        s = M(a)
        g = s
    elif h is not X:
        g = M(h)
        s = 2 * g / mp.sqrt(3)
    else:
        g = M(A)
        s = mp.sqrt(4 * g / mp.sqrt(3))
    if g <= 0:
        return ERR
    return {"Seite a": s, "Höhe h": s / 2 * mp.sqrt(3), "Fläche A": s * s / 4 * mp.sqrt(3), "Umfang u": 3 * s}


def quadrat(a, A, u):
    if count_x(a, A, u) != 2:
        return ERR
    if a is not X:
        g = M(a)
        s = g
    elif A is not X:
        g = M(A)
        s = mp.sqrt(g) if g > 0 else 0
    else:
        g = M(u)
        s = g / 4
    if g <= 0:
        return ERR
    return {"Seite a": s, "Fläche A": s * s, "Umfang u": 4 * s, "Diagonale": mp.sqrt(2 * s * s)}


def rechteck(a, b, A, u):
    if count_x(a, b, A, u) != 2:
        return ERR
    if min(M(v) for v in (a, b, A, u) if v is not X) <= 0:
        return ERR
    if a is not X and b is not X:
        a, b = M(a), M(b)
    elif a is not X and A is not X:
        a = M(a)
        b = M(A) / a
    elif a is not X:
        a = M(a)
        b = M(u) / 2 - a
    elif b is not X and A is not X:
        b = M(b)
        a = M(A) / b
    elif b is not X:
        b = M(b)
        a = M(u) / 2 - b
    else:                             # A and u: a + b = u/2, a*b = A  ->  t^2 - (u/2) t + A = 0, a >= b
        A_, u_ = M(A), M(u)
        D = (u_ / 2) ** 2 - 4 * A_
        if D < 0:
            return ERR
        a = (u_ / 2 + mp.sqrt(D)) / 2
        b = (u_ / 2 - mp.sqrt(D)) / 2
    if a <= 0 or b <= 0:
        return ERR
    return {"Seite a": a, "Seite b": b, "Fläche A": a * b, "Umfang u": 2 * a + 2 * b,
            "Diagonale": mp.sqrt(a * a + b * b)}


def raute(e, f_):
    if X in (e, f_):
        return ERR
    e, f_ = M(e), M(f_)
    if e <= 0 or f_ <= 0:
        return ERR
    a = mp.sqrt((e / 2) ** 2 + (f_ / 2) ** 2)    # half diagonals are the legs of a right triangle
    A = e * f_ / 2
    return {"Fläche A": A, "Seite a": a, "Umfang u": 4 * a, "Höhe ha": A / a}


def parallelogramm(a, b, ha):
    if X in (a, b, ha):
        return ERR
    a, b, ha = M(a), M(b), M(ha)
    if min(a, b, ha) <= 0 or ha > b:
        return ERR
    A = a * ha
    return {"Fläche A": A, "Umfang u": 2 * a + 2 * b, "Höhe hb": A / b}


def trapez(a, c, h, A):
    if count_x(a, c, h, A) != 1:
        return ERR
    if min(M(v) for v in (a, c, h, A) if v is not X) <= 0:
        return ERR
    if A is X:
        a, c, h = M(a), M(c), M(h)
        A = (a + c) * h / 2
    elif h is X:
        a, c, A = M(a), M(c), M(A)
        h = 2 * A / (a + c)
    elif a is X:
        c, h, A = M(c), M(h), M(A)
        a = 2 * A / h - c
    else:
        a, h, A = M(a), M(h), M(A)
        c = 2 * A / h - a
    if a <= 0 or c <= 0:
        return ERR
    return {"Seite a": a, "Seite c": c, "Höhe h": h, "Fläche A": A, "Mittellinie m": (a + c) / 2}


def deltoid(e, f_, A):
    if count_x(e, f_, A) != 1:
        return ERR
    if min(M(v) for v in (e, f_, A) if v is not X) <= 0:
        return ERR
    if A is X:
        e, f_ = M(e), M(f_)
        A = e * f_ / 2
    elif e is X:
        f_, A = M(f_), M(A)
        e = 2 * A / f_
    else:
        e, A = M(e), M(A)
        f_ = 2 * A / e
    return {"Diagonale e": e, "Diagonale f": f_, "Fläche A": A}


def kreis(r, A, u):
    if count_x(r, A, u) != 2:
        return ERR
    g = M([v for v in (r, A, u) if v is not X][0])
    if g <= 0:
        return ERR
    if r is not X:
        rr = g
    elif A is not X:
        rr = mp.sqrt(g / PI)
    else:
        rr = g / (2 * PI)
    return {"Radius r": rr, "Durchmesser d": 2 * rr, "Fläche A": PI * rr ** 2, "Umfang u": 2 * PI * rr}


def kreissektor(r, al, b, A):
    if count_x(r, al, b, A) != 2:
        return ERR
    if min(M(v) for v in (r, al, b, A) if v is not X) <= 0:
        return ERR
    if al is not X and M(al) > 360:
        return ERR
    if r is not X and al is not X:
        r, al = M(r), M(al)
    elif r is not X and b is not X:
        r = M(r)
        al = M(b) * 180 / (PI * r)
    elif r is not X:
        r = M(r)
        al = M(A) * 360 / (PI * r * r)
    elif b is not X and al is not X:
        al = M(al)
        r = M(b) * 180 / (PI * al)
    elif al is not X:
        al = M(al)
        r = mp.sqrt(M(A) * 360 / (PI * al))
    else:                     # b and A: A = b*r/2 -> r = 2A/b
        r = 2 * M(A) / M(b)
        al = M(b) * 180 / (PI * r)
    if al > 360:
        return ERR
    return {"Radius r": r, "Winkel α (°)": al, "Bogen b": PI * r * al / 180, "Fläche A": PI * r * r * al / 360}


# ----------------------------------------------------------------------------------------------- vector output
VECTORS: list[dict] = []
TOL = "rel 1e-10"
TOL_TRI = "rel 1e-9"


def arg(v):
    if v is X:
        return "x"
    if isinstance(v, str):
        return v
    return repr(v) if isinstance(v, float) else str(v)


def numval(v):
    """Python value used by the reference for an argument (strings are calculator expressions)."""
    if v is X:
        return X
    if isinstance(v, str):
        return mp.mpf(eval(v.replace("^", "**"), {"sqrt": mp.sqrt, "pi": PI}))
    return M(str(v)) if isinstance(v, float) else M(v)


def add(fn, call, source, checks):
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def table_vec(fn, args, source, ref, tol=TOL, extra=None, labels=None):
    call = f"{fn}({','.join(arg(a) for a in args)})"
    res = ref(*[numval(a) for a in args])
    if res is ERR:
        add(fn, call, source, [{"startswith": "Fehler"}])
        return
    checks = []
    for lab, val in res.items():
        if labels is None or lab in labels:
            checks.append({"label": lab, "value": f(val), "tol": tol})
    if extra:
        checks += extra
    add(fn, call, source, checks)


def tri_vec(args, source, extra=None):
    call = f"dreieck({','.join(arg(a) for a in args)})"
    res = dreieck(*[numval(a) for a in args])
    if res is ERR:
        add("dreieck", call, source, [{"startswith": "Fehler"}])
        return
    checks = []
    for col, sol in zip((2, 3), res):
        for lab, val in sol.items():
            c = {"label": lab, "value": f(val), "tol": TOL_TRI}
            if col == 3:
                c["col"] = 3
            checks.append(c)
    if len(res) == 2:
        checks.append({"label": "Lösung", "string": "1 von 2"})
        checks.append({"label": "Lösung", "col": 3, "string": "2 von 2"})
    if extra:
        checks += extra
    add("dreieck", call, source, checks)
    return res


def build():
    rnd = random.Random(20261202)

    # ---------------------------------------------------------------- heron
    def heron_vec(args, source, equals=None):
        call = f"heron({','.join(arg(a) for a in args)})"
        res = heron(*[numval(a) for a in args])
        if res is ERR:
            add("heron", call, source, [{"startswith": "Fehler"}])
            return
        ch = [{"value": f(res), "tol": TOL}]
        if equals:
            ch.append({"equals": equals, "at": {}})
        add("heron", call, source, ch)

    heron_vec((13, 14, 15), "Lehrbuch: Heron", "84")
    heron_vec((7, 8, 9), "Lehrbuch: Heron, exakt 12·√5", "12*sqrt(5)")
    heron_vec((4.5, 6.2, 3.1), "Lehrbuch: Heron, Dezimalseiten")
    heron_vec((70, 94, 46), "Lehrbuch: Fläche")
    heron_vec((3, 4, 5), "rechtwinkelig 3-4-5: A = 6", "6")
    heron_vec(("sqrt(2)", "sqrt(3)", 1), "exakte Wurzel-Seiten: A = √2/2", "sqrt(2)/2")
    heron_vec(("10^6", "10^6", "10^6"), "groß: gleichseitig a = 10^6", "sqrt(3)/4*10^12")
    heron_vec((0.001, 0.001, 0.001), "klein: gleichseitig a = 0.001")
    heron_vec((1, 1000, 1000), "spitzes Nadeldreieck (exakt)")
    for _ in range(3):
        a, b = round(rnd.uniform(1, 50), 2), round(rnd.uniform(1, 50), 2)
        c = round(rnd.uniform(abs(a - b) + 0.5, a + b - 0.5), 2)
        heron_vec((a, b, c), "Zufallsdreieck (Seed 20261202)")
    heron_vec((1, 2, 5), "Fehler: Dreiecksungleichung verletzt")
    heron_vec((1, 2, 3), "Fehler: entartet a+b=c")
    heron_vec((0, 4, 5), "Fehler: Seite 0")
    heron_vec((-3, 4, 5), "Fehler: negative Seite")
    heron_vec((X, 4, 5), "Fehler: x statt Zahl")

    # ---------------------------------------------------------------- dreieckgh
    G = dreieckgh
    table_vec("dreieckgh", (6, 4, X), "Lehrbuch: A = a·ha/2", G, extra=[{"label": "Fläche A", "equals": "12", "at": {}}])
    table_vec("dreieckgh", (X, 4, 12), "Lehrbuch: Umkehrung: Grundlinie", G)
    table_vec("dreieckgh", (6, X, 12), "Lehrbuch: Umkehrung: Höhe", G)
    table_vec("dreieckgh", (13, X, 84), "Lehrbuch: ha aus A = 84 (13-14-15)", G)
    table_vec("dreieckgh", (14, X, 84), "Lehrbuch: hb aus A = 84", G)
    table_vec("dreieckgh", (15, X, 84), "Lehrbuch: hc aus A = 84", G)
    table_vec("dreieckgh", (2.5, X, 7.3), "Dezimalwerte", G)
    table_vec("dreieckgh", ("sqrt(2)", "sqrt(8)", X), "exakte Eingabe: A = 2", G, extra=[{"label": "Fläche A", "equals": "2", "at": {}}])
    table_vec("dreieckgh", ("10^5", "3*10^4", X), "groß", G)
    table_vec("dreieckgh", (6, 4, 12), "Fehler: kein x", G)
    table_vec("dreieckgh", (X, X, 12), "Fehler: zwei x", G)
    table_vec("dreieckgh", (0, 4, X), "Fehler: Grundlinie 0", G)
    table_vec("dreieckgh", (-6, 4, X), "Fehler: negative Grundlinie", G)
    table_vec("dreieckgh", (X, 0, 12), "Fehler: Höhe 0 (Division durch 0)", G)
    table_vec("dreieckgh", (6, X, -12), "Fehler: negative Fläche", G)

    # ---------------------------------------------------------------- rechtwdreieck
    R = rechtwdreieck
    table_vec("rechtwdreieck", (3, 4, X), "Lehrbuch: Katheten 3, 4", R)
    table_vec("rechtwdreieck", (5, 12, X), "Lehrbuch", R)
    table_vec("rechtwdreieck", (1, 1, X), "Lehrbuch", R, extra=[{"label": "Hypotenuse c", "equals": "sqrt(2)", "at": {}}])
    table_vec("rechtwdreieck", (2.5, 6, X), "Lehrbuch: Dezimal", R)
    table_vec("rechtwdreieck", (6, X, 10), "Lehrbuch: Pythagoras: Kathete b", R)
    table_vec("rechtwdreieck", (3, X, 7), "Lehrbuch: Kathete irrational", R, extra=[{"label": "Kathete b", "equals": "2*sqrt(10)", "at": {}}])
    table_vec("rechtwdreieck", (5, X, 13), "Lehrbuch: Gegenkathete 5, Hypotenuse 13", R)
    table_vec("rechtwdreieck", (X, 4, 5), "Kathete a gesucht", R)
    table_vec("rechtwdreieck", (17, 100, X), "Lehrbuch: 17 % Steigung → δ = α ≈ 9.648°", R)
    table_vec("rechtwdreieck", (X, "5*sqrt(3)", 10), "Lehrbuch: α=30°, Hypotenuse 10", R)
    table_vec("rechtwdreieck", (1, "sqrt(3)", X), "exakt: 30°-60°-90°", R)
    table_vec("rechtwdreieck", ("3*10^6", "4*10^6", X), "groß", R)
    table_vec("rechtwdreieck", (0.03, 0.04, X), "klein, dezimal", R)
    for _ in range(2):
        a, c = round(rnd.uniform(1, 20), 3), round(rnd.uniform(21, 40), 3)
        table_vec("rechtwdreieck", (a, X, c), "Zufall (Seed)", R)
    table_vec("rechtwdreieck", (5, X, 5), "Fehler: Kathete = Hypotenuse", R)
    table_vec("rechtwdreieck", (X, 6, 5), "Fehler: Kathete > Hypotenuse", R)
    table_vec("rechtwdreieck", (3, 4, 5), "Fehler: kein x", R)
    table_vec("rechtwdreieck", (X, X, 5), "Fehler: zwei x", R)
    table_vec("rechtwdreieck", (-3, 4, X), "Fehler: negative Seite", R)
    table_vec("rechtwdreieck", (0, 4, X), "Fehler: Seite 0", R)

    # ---------------------------------------------------------------- hoehensatz
    H = hoehensatz
    table_vec("hoehensatz", (4, 9, X), "Lehrbuch: Höhensatz p=4, q=9", H, extra=[{"label": "Höhe hc", "equals": "6", "at": {}}])
    table_vec("hoehensatz", (X, 9, 6), "Umkehrung: p", H)
    table_vec("hoehensatz", (4, X, 6), "Umkehrung: q", H)
    table_vec("hoehensatz", (1.8, 3.2, X), "3-4-5-Dreieck", H)
    table_vec("hoehensatz", (X, 3.2, 2.4), "3-4-5-Dreieck: p aus q, hc", H)
    table_vec("hoehensatz", (2, 8, X), "exakt", H)
    table_vec("hoehensatz", ("10^6", "4*10^6", X), "groß", H)
    table_vec("hoehensatz", (4, 9, 6), "Fehler: kein x", H)
    table_vec("hoehensatz", (0, 9, X), "Fehler: p = 0", H)
    table_vec("hoehensatz", (X, 0, 6), "Fehler: q = 0 (Division durch 0)", H)
    table_vec("hoehensatz", (-4, 9, X), "Fehler: negativ", H)
    table_vec("hoehensatz", (X, X, 6), "Fehler: zwei x", H)

    # ---------------------------------------------------------------- kathetensatz
    K = kathetensatz
    table_vec("kathetensatz", (3, 5, X), "Lehrbuch: a²=c·p (3-4-5)", K)
    table_vec("kathetensatz", (X, 5, 1.8), "Umkehrung: a", K)
    table_vec("kathetensatz", (3, X, 1.8), "Umkehrung: c", K)
    table_vec("kathetensatz", ("sqrt(52)", 13, X), "Lehrbuch: p=4, q=9", K, extra=[{"label": "Abschnitt p", "equals": "4", "at": {}}])
    table_vec("kathetensatz", (4, 5, X), "b²=c·q (b statt a eingeben)", K)
    table_vec("kathetensatz", (12, 13, X), "5-12-13", K)
    table_vec("kathetensatz", ("3*10^5", "5*10^5", X), "groß", K)
    table_vec("kathetensatz", (5, 5, X), "Fehler: a = c", K)
    table_vec("kathetensatz", (X, 5, 5), "Fehler: p = c", K)
    table_vec("kathetensatz", (3, X, 3), "Fehler: p = a", K)
    table_vec("kathetensatz", (3, 5, 1.8), "Fehler: kein x", K)
    table_vec("kathetensatz", (0, 5, X), "Fehler: a = 0", K)
    table_vec("kathetensatz", (3, -5, X), "Fehler: negativ", K)

    # ---------------------------------------------------------------- istrechtwinklig
    def rw_vec(args, source):
        call = f"istrechtwinklig({','.join(arg(a) for a in args)})"
        res = istrechtwinklig(*[numval(a) for a in args])
        if res is ERR:
            add("istrechtwinklig", call, source, [{"startswith": "Fehler"}])
            return
        add("istrechtwinklig", call, source, [{"startswith": res[0]}])
        if res[0] == "Ja":
            add("istrechtwinklig", f'inString({call},"Hypotenuse {res[1]}")>0', source + " (Hypotenuse erkannt)",
                [{"bool": True}])

    rw_vec((8, 15, 17), "Lehrbuch: Pythagoras-Probe")
    rw_vec((4, 5, 6), "Lehrbuch: Pythagoras-Probe, nicht rechtwinkelig")
    rw_vec((17, 8, 15), "Hypotenuse an Position a")
    rw_vec((8, 17, 15), "Hypotenuse an Position b")
    rw_vec((0.3, 0.4, 0.5), "dezimal")
    rw_vec((1, 1, "sqrt(2)"), "exakt mit Wurzel")
    rw_vec(("3*10^7", "4*10^7", "5*10^7"), "groß")
    rw_vec((5, 5, 5), "gleichseitig")
    rw_vec((5, 5, 7.07), "gerundete Hypotenuse (fast rechtwinkelig)")
    rw_vec((70, 94, 46), "Lehrbuch: stumpfwinkelig")
    rw_vec((1, 1, 1.4142135623731), "Hypotenuse als 14-stellige Dezimalzahl √2")
    rw_vec((5, 12, 13.0), "Dezimalpunkt 13.0")
    rw_vec((1, 100000, 100000), "Nadeldreieck gleichschenkelig: NICHT rechtwinkelig (γ ≈ 89.9997°)")
    rw_vec((100000, 1, 100000), "Nadeldreieck, kurze Seite an Position b: NICHT rechtwinkelig")
    rw_vec((1, "10^6", "10^6"), "Nadeldreieck 1, 10^6, 10^6: NICHT rechtwinkelig")
    rw_vec((1, 2, 5), "Fehler: kein Dreieck")
    rw_vec((0, 4, 5), "Fehler: Seite 0")
    rw_vec((-3, 4, 5), "Fehler: negative Seite")
    rw_vec((X, 4, 5), "Fehler: x")

    # ---------------------------------------------------------------- gleichsdreieck
    GD = gleichsdreieck
    table_vec("gleichsdreieck", (6, X, X), "Lehrbuch: gleichseitig a=6", GD, extra=[{"label": "Fläche A", "equals": "9*sqrt(3)", "at": {}}])
    table_vec("gleichsdreieck", (1, X, X), "Lehrbuch", GD)
    table_vec("gleichsdreieck", (2.4, X, X), "Lehrbuch: Dezimal", GD)
    table_vec("gleichsdreieck", (X, 5, X), "Lehrbuch: aus der Höhe h=5", GD)
    table_vec("gleichsdreieck", (X, X, "9*sqrt(3)"), "aus der Fläche (exakt) → a = 6", GD, extra=[{"label": "Seite a", "equals": "6", "at": {}}])
    table_vec("gleichsdreieck", (X, X, 15.588457268119896), "aus der Fläche (dezimal)", GD)
    table_vec("gleichsdreieck", (X, "3*sqrt(3)", X), "aus h = 3√3 → a = 6", GD)
    table_vec("gleichsdreieck", ("10^6", X, X), "groß", GD)
    table_vec("gleichsdreieck", (X, X, X), "Fehler: nichts gegeben", GD)
    table_vec("gleichsdreieck", (6, X, 5), "Fehler: zwei gegeben", GD)
    table_vec("gleichsdreieck", (-6, X, X), "Fehler: negativ", GD)
    table_vec("gleichsdreieck", (X, 0, X), "Fehler: Höhe 0", GD)

    # ---------------------------------------------------------------- quadrat
    Q = quadrat
    table_vec("quadrat", (5, X, X), "Lehrbuch: Quadrat", Q)
    table_vec("quadrat", (2.5, X, X), "Lehrbuch: Dezimal", Q)
    table_vec("quadrat", (X, 50, X), "Lehrbuch: Seite aus A = 50", Q, extra=[{"label": "Seite a", "equals": "5*sqrt(2)", "at": {}}])
    table_vec("quadrat", (X, X, 20), "Seite aus u = 20", Q)
    table_vec("quadrat", (X, X, 10), "aus u (Dezimal-Ergebnis 2.5)", Q)
    table_vec("quadrat", ("10^4", X, X), "groß", Q)
    table_vec("quadrat", (X, X, X), "Fehler: nichts gegeben", Q)
    table_vec("quadrat", (5, 25, X), "Fehler: zwei gegeben", Q)
    table_vec("quadrat", (0, X, X), "Fehler: Seite 0", Q)
    table_vec("quadrat", (X, -4, X), "Fehler: negative Fläche", Q)

    # ---------------------------------------------------------------- rechteck (each pair of known quantities)
    RE = rechteck
    table_vec("rechteck", (8, 3, X, X), "Lehrbuch: Rechteck", RE)
    table_vec("rechteck", (4.2, 1.5, X, X), "Lehrbuch: Dezimal", RE)
    table_vec("rechteck", (8, X, 24, X), "a, A gegeben", RE)
    table_vec("rechteck", (8, X, X, 22), "a, u gegeben", RE)
    table_vec("rechteck", (X, 3, 24, X), "b, A gegeben", RE)
    table_vec("rechteck", (X, 3, X, 22), "b, u gegeben", RE)
    table_vec("rechteck", (X, X, 24, 22), "A, u gegeben (quadratische Gleichung)", RE)
    table_vec("rechteck", (X, X, 6.3, 11.4), "A, u dezimal", RE)
    table_vec("rechteck", (X, X, 25, 20), "A, u: Grenzfall Quadrat", RE)
    table_vec("rechteck", (X, X, 1, 10), "A, u: irrationale Seiten", RE)
    table_vec("rechteck", (X, X, 30, 20), "Fehler: u² < 16·A", RE)
    table_vec("rechteck", (8, X, X, 16), "Fehler: u = 2a (b = 0)", RE)
    table_vec("rechteck", (X, 3, X, 4), "Fehler: u < 2b", RE)
    table_vec("rechteck", (8, 3, 24, X), "Fehler: drei gegeben", RE)
    table_vec("rechteck", (X, X, X, 22), "Fehler: nur eine gegeben", RE)
    table_vec("rechteck", (-8, 3, X, X), "Fehler: negativ", RE)
    table_vec("rechteck", (8, X, 0, X), "Fehler: A = 0", RE)

    # ---------------------------------------------------------------- raute
    RA = raute
    table_vec("raute", (8, 6), "Lehrbuch: Raute e=8, f=6", RA)
    table_vec("raute", (6, 8), "Diagonalen vertauscht", RA)
    table_vec("raute", (2, 2), "Quadrat als Raute: a = √2", RA, extra=[{"label": "Seite a", "equals": "sqrt(2)", "at": {}}])
    table_vec("raute", (2.5, 6), "Dezimal", RA)
    table_vec("raute", ("sqrt(2)", "sqrt(2)"), "exakt: a = 1", RA)
    table_vec("raute", ("10^6", "10^3", ), "groß, sehr flach", RA)
    table_vec("raute", (0, 6), "Fehler: Diagonale 0", RA)
    table_vec("raute", (-8, 6), "Fehler: negativ", RA)
    table_vec("raute", (X, 6), "Fehler: x", RA)

    # ---------------------------------------------------------------- parallelogramm
    P = parallelogramm
    table_vec("parallelogramm", (7, 5, 3), "Lehrbuch: Parallelogramm", P)
    table_vec("parallelogramm", (5, 5, 4.8), "Lehrbuch: Raute A = a·ha", P)
    table_vec("parallelogramm", (8, 3, 3), "Grenzfall Rechteck (ha = b)", P)
    table_vec("parallelogramm", (4.5, 2.5, 1.2), "Dezimal", P)
    table_vec("parallelogramm", ("sqrt(2)", 2, "sqrt(2)"), "exakt", P)
    table_vec("parallelogramm", (7, 5, 6), "Fehler: ha > b", P)
    table_vec("parallelogramm", (0, 5, 3), "Fehler: a = 0", P)
    table_vec("parallelogramm", (7, -5, 3), "Fehler: negativ", P)
    table_vec("parallelogramm", (X, 5, 3), "Fehler: x", P)

    # ---------------------------------------------------------------- trapez (each x position)
    T = trapez
    table_vec("trapez", (10, 6, 4, X), "Lehrbuch: Trapez", T)
    table_vec("trapez", (7.5, 3.5, 2.4, X), "Lehrbuch: Dezimal", T)
    table_vec("trapez", (7, 4, X, 33), "Lehrbuch: Höhe aus Fläche", T)
    table_vec("trapez", (X, 6, 4, 32), "a gesucht", T)
    table_vec("trapez", (10, X, 4, 32), "c gesucht", T)
    table_vec("trapez", ("sqrt(2)", "sqrt(8)", "sqrt(2)", X), "exakt: A = 3", T)
    table_vec("trapez", ("10^5", "2*10^5", 3, X), "groß", T)
    table_vec("trapez", (X, 6, 4, 10), "Fehler: a wäre negativ", T)
    table_vec("trapez", (10, X, 4, 20), "Fehler: c wäre 0", T)
    table_vec("trapez", (10, 6, 4, 32), "Fehler: kein x", T)
    table_vec("trapez", (X, X, 4, 32), "Fehler: zwei x", T)
    table_vec("trapez", (0, 6, 4, X), "Fehler: a = 0", T)
    table_vec("trapez", (10, 6, X, -3), "Fehler: negative Fläche", T)

    # ---------------------------------------------------------------- deltoid
    D_ = deltoid
    table_vec("deltoid", (14, 24, X), "Lehrbuch: Deltoid", D_)
    table_vec("deltoid", (X, 24, 168), "e gesucht", D_)
    table_vec("deltoid", (14, X, 168), "f gesucht", D_)
    table_vec("deltoid", (8, 6, X), "Raute als Deltoid", D_)
    table_vec("deltoid", (2.5, 4.2, X), "Dezimal", D_)
    table_vec("deltoid", ("sqrt(3)", "sqrt(12)", X), "exakt: A = 3", D_)
    table_vec("deltoid", (14, 24, 168), "Fehler: kein x", D_)
    table_vec("deltoid", (X, 0, 168), "Fehler: f = 0 (Division durch 0)", D_)
    table_vec("deltoid", (-14, 24, X), "Fehler: negativ", D_)
    table_vec("deltoid", (X, X, 168), "Fehler: zwei x", D_)

    # ---------------------------------------------------------------- kreis
    KR = kreis
    table_vec("kreis", (3, X, X), "Lehrbuch: Kreis r=3", KR, extra=[{"label": "Fläche A", "equals": "9*pi", "at": {}}])
    table_vec("kreis", (2.5, X, X), "Lehrbuch: Dezimal", KR)
    table_vec("kreis", (5, X, X), "Lehrbuch: d = 10", KR, extra=[{"label": "Umfang u", "equals": "10*pi", "at": {}}])
    table_vec("kreis", (X, 50, X), "Lehrbuch: r aus A", KR)
    table_vec("kreis", (X, X, 20), "Lehrbuch: r aus u", KR, extra=[{"label": "Radius r", "equals": "10/pi", "at": {}}])
    table_vec("kreis", (X, "25*pi", X), "exakt: A = 25π → r = 5", KR, extra=[{"label": "Radius r", "equals": "5", "at": {}}])
    table_vec("kreis", (X, X, "10*pi"), "exakt: u = 10π → r = 5", KR)
    table_vec("kreis", ("10^6", X, X), "groß", KR)
    table_vec("kreis", (X, X, X), "Fehler: nichts gegeben", KR)
    table_vec("kreis", (5, X, 10), "Fehler: zwei gegeben", KR)
    table_vec("kreis", (-5, X, X), "Fehler: negativ", KR)
    table_vec("kreis", (X, X, 0), "Fehler: u = 0", KR)

    # ---------------------------------------------------------------- kreissektor (all six pairs)
    KS = kreissektor
    table_vec("kreissektor", (6, 60, X, X), "Lehrbuch: r, α", KS, extra=[{"label": "Bogen b", "equals": "2*pi", "at": {}}, {"label": "Fläche A", "equals": "6*pi", "at": {}}])
    table_vec("kreissektor", (2.5, 135, X, X), "Lehrbuch", KS)
    table_vec("kreissektor", (4, 360, X, X), "Lehrbuch: ganzer Kreis", KS)
    table_vec("kreissektor", (10, 22.5, X, X), "Lehrbuch", KS)
    table_vec("kreissektor", (4, X, 5, X), "Lehrbuch: α aus b, r", KS)
    table_vec("kreissektor", (6, X, X, "6*pi"), "r, A gegeben", KS)
    table_vec("kreissektor", (5, X, X, 10), "r, A gegeben (dezimales α)", KS)
    table_vec("kreissektor", (X, 72, X, 20), "Lehrbuch: r aus A, α", KS)
    table_vec("kreissektor", (X, 60, "2*pi", X), "α, b gegeben", KS)
    table_vec("kreissektor", (X, 135, 5.8904862254808625, X), "α, b dezimal", KS)
    table_vec("kreissektor", (X, X, 5, 10), "b, A gegeben", KS)
    table_vec("kreissektor", (1, 60, X, X), "Lehrbuch: Bogen am Einheitskreis", KS, extra=[{"label": "Bogen b", "equals": "pi/3", "at": {}}])
    table_vec("kreissektor", (1, 0.5, X, X), "sehr kleiner Winkel", KS)
    table_vec("kreissektor", ("10^3", 1, X, X), "groß", KS)
    table_vec("kreissektor", (6, 400, X, X), "Fehler: α > 360°", KS)
    table_vec("kreissektor", (6, 0, X, X), "Fehler: α = 0", KS)
    table_vec("kreissektor", (6, -30, X, X), "Fehler: α negativ", KS)
    table_vec("kreissektor", (1, X, 10, X), "Fehler: Bogen > Umfang (α > 360°)", KS)
    table_vec("kreissektor", (X, X, 1, 10), "Fehler: b, A ergeben α > 360°", KS)
    table_vec("kreissektor", (6, 60, X, 5), "Fehler: drei gegeben", KS)
    table_vec("kreissektor", (X, X, X, 5), "Fehler: nur eine gegeben", KS)
    table_vec("kreissektor", (X, X, 0, 10), "Fehler: b = 0", KS)

    # ---------------------------------------------------------------- dreieck
    tri_vec((13, 14, 15, X, X, X), "Lehrbuch: Cosinussatz SSS; Höhen")
    tri_vec((7, 8, 9, X, X, X), "Lehrbuch: SSS")
    tri_vec((4, 5, 8, X, X, X), "Lehrbuch: SSS stumpf")
    tri_vec((4.5, 6.2, 3.1, X, X, X), "Lehrbuch: Höhen, Dezimal")
    tri_vec((3, 4, 5, X, X, X), "Lehrbuch: Kosinussatz 3-4-5, R = 2.5")
    tri_vec((70, 94, 46, X, X, X), "Lehrbuch")
    tri_vec(("sqrt(2)", "sqrt(3)/2", "sqrt(3)/2", X, X, X), "Lehrbuch: Methan: α ≈ 109.47°")
    tri_vec((X, 5, 7, 60, X, X), "Lehrbuch: SWS")
    tri_vec((6.5, 4.2, X, X, X, 112), "Lehrbuch: SWS stumpf")
    tri_vec((4, X, 9, X, 150, X), "Lehrbuch: Flächenformel A = 9")
    tri_vec((3.2, 5.5, X, X, X, 73), "Lehrbuch: Flächenformel")
    tri_vec((X, X, 10, 40, 60, X), "Lehrbuch: WSW")
    tri_vec((8, X, X, 35, 100, X), "Lehrbuch: SWW")
    tri_vec((X, X, 10, 30, X, 90), "Lehrbuch: rechtwinkelig: α=30°, Hypotenuse 10")
    tri_vec((X, 8, X, 52.5, X, 90), "Lehrbuch: rechtwinkelig: α=52.5°, Ankathete 8")
    tri_vec((7, 10, X, 30, X, X), "Lehrbuch: SSW zwei Lösungen")
    tri_vec((12, 10, X, 30, X, X), "Lehrbuch: SSW eine Lösung")
    tri_vec((4, 10, X, 30, X, X), "Lehrbuch: SSW keine Lösung")
    tri_vec((5, 10, X, 30, X, X), "Lehrbuch: SSW Grenzfall β = 90°")
    tri_vec((133, 109, X, 47.4, X, X), "Lehrbuch: SSW eindeutig")
    tri_vec(("5*sqrt(3)", 10, X, 60, X, X), "SSW Grenzfall β = 90° mit exakter Eingabe a = 5√3")
    tri_vec((X, 10, X, 30, X, 90), "rechtwinkelig: α = 30°, γ = 90°, b gegeben")
    tri_vec((5, 5, X, 40, X, X), "SSW gleichschenkelig")
    tri_vec(("sqrt(3)", 1, 2, X, X, X), "exakt: 60°-30°-90°")
    tri_vec(("3*10^6", "4*10^6", "5*10^6", X, X, X), "groß")
    tri_vec((0.003, 0.004, 0.005, X, X, X), "klein")
    tri_vec((10, X, X, 120, 20, X), "SWW stumpf")
    # every index configuration, generated from random triangles (Seed 20261202)
    for _ in range(2):
        while True:
            al, be = round(rnd.uniform(15, 100), 1), round(rnd.uniform(15, 60), 1)
            if al + be < 165:
                break
        ga = round(180 - al - be, 1)
        d = rnd.uniform(5, 30)
        sides = [round(d * float(mp.sin(rad(M(str(w))))), 3) for w in (al, be, ga)]
        angles = [al, be, ga]
        tri_vec((sides[0], sides[1], sides[2], X, X, X), "Zufall SSS (Seed)")
        for k in range(3):                       # SWS: angle k between the two other sides
            args = [X] * 6
            for j in range(3):
                if j != k:
                    args[j] = sides[j]
            args[3 + k] = angles[k]
            tri_vec(tuple(args), f"Zufall SWS, Winkel an Position {k + 1} (Seed)")
        for i in range(3):                       # one side i, two angles (unknown angle k)
            for k in range(3):
                args = [X] * 6
                args[i] = sides[i]
                for j in range(3):
                    if j != k:
                        args[3 + j] = angles[j]
                tri_vec(tuple(args), f"Zufall 1 Seite ({'abc'[i]}) + 2 Winkel, Winkel {k + 1} gesucht (Seed)")
    # SSW in all 6 configurations with two solutions: angle m, side m shorter than side o
    for m in range(3):
        for o in range(3):
            if o == m:
                continue
            args = [X] * 6
            args[m] = 7
            args[o] = 10
            args[3 + m] = 30
            tri_vec(tuple(args), f"SSW zwei Lösungen, Winkel an Position {m + 1}, längere Seite {'abc'[o]}")
            args2 = list(args)
            args2[m], args2[o] = 12, 10
            tri_vec(tuple(args2), f"SSW eine Lösung, Winkel an Position {m + 1}")
    # catalog: one solution -> ordinary 2-column table, two solutions -> 3 columns
    add("dreieck", "colDim(dreieck(70,94,46,x,x,x))", "CATALOG: eine Lösung → 2-spaltige Tabelle",
        [{"value": 2, "tol": "abs 0"}])
    add("dreieck", "colDim(dreieck(7,10,x,30,x,x))", "CATALOG: zwei Lösungen → 3-spaltige Tabelle",
        [{"value": 3, "tol": "abs 0"}])
    # errors
    tri_vec((2, 3, 6, X, X, X), "Fehler: SSS Dreiecksungleichung")
    tri_vec((1, 2, 3, X, X, X), "Fehler: SSS entartet")
    tri_vec((X, X, X, 60, 60, 60), "Fehler: drei Winkel")
    tri_vec((3, 4, 5, 90, X, X), "Fehler: vier Größen")
    tri_vec((3, 4, X, X, X, X), "Fehler: zwei Größen")
    tri_vec((-3, 4, 5, X, X, X), "Fehler: negative Seite")
    tri_vec((0, 4, 5, X, X, X), "Fehler: Seite 0")
    tri_vec((3, 4, X, X, X, 180), "Fehler: Winkel 180°")
    tri_vec((3, 4, X, X, X, 0), "Fehler: Winkel 0°")
    tri_vec((5, X, X, 100, 80, X), "Fehler: Winkelsumme 180°")
    tri_vec((5, 5, X, 100, X, X), "Fehler: SSW gleichschenkelig mit stumpfem Basiswinkel")
    tri_vec((5, 10, X, 120, X, X), "Fehler: SSW stumpfer Winkel an der kürzeren Seite")


def main():
    build()
    OUT.write_text("[\n" + ",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VECTORS) + "\n]\n",
                   encoding="utf-8")
    per = {}
    for v in VECTORS:
        per[v["fn"]] = per.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors -> {OUT}")
    print(per)


if __name__ == "__main__":
    main()
