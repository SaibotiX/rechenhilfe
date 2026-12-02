"""Independent reference implementation for package p05 (komplex-vektoren).

Written from the usual textbook formulas for complex numbers and vectors, independently of the
expected-value script tests/vectors/p05_komplex_vektoren_expected.py.  All mathematics is done with
mpmath at 40 digits and converted to float at the end.

Running this file writes tests/vectors/p05_komplex_vektoren.verify.json (fixed random seed).

Formulas:
  complex  j^2 = -1 (or i^2 = -1); z = a + b*j; a = real part, b = imaginary part, r = modulus (r >= 0),
         phi = Argument;  z = r*[cos(phi) + j*sin(phi)] = r*e^(j*phi) = (r; phi) = r/_phi
         a = r*cos(phi), b = r*sin(phi), r = sqrt(a^2 + b^2), tan(phi) = b/a
         (quadrant: phi = atan2(b, a), principal value in (-180 deg, 180 deg]; z = 0 has no argument)
         For kpotenz/kwurzeln (de Moivre, consequence of the polar form):
         z^n = r^n * (cos(n*phi) + j*sin(n*phi));
         n-th roots: r^(1/n) * (cos((phi + k*360 deg)/n) + j*sin((phi + k*360 deg)/n)), k = 0..n-1
  vectors  PQ = (q1 - p1, ..., qn - pn)
         a*b = a1*b1 + ... + an*bn
         |a| = sqrt(a1^2 + ... + an^2)
         n = k*(-a2, a1) for |a| != 0 (catalog: k = 1)
         a*b = 0 <=> a orthogonal b   (|a| != 0, |b| != 0)
         a || b <=> a = k*b           (|a| != 0, |b| != 0, k != 0)
         cos(phi) = a*b / (|a|*|b|)   (|a| != 0, |b| != 0), phi in [0 deg, 180 deg]
         a0 = 1/|a| * a               (|a| != 0)
         a x b = (a2*b3 - a3*b2, a3*b1 - a1*b3, a1*b2 - a2*b1)   (R^3 only)
  Catalog extras: abstand = |PQ|, mittelpunkt = (P + Q)/2, vektoren = summary table, area of the
  parallelogram = |a x b|.
"""
import json
import os
import random
import re

import mpmath as mp

mp.mp.dps = 40
PI = mp.pi
ERR = "ERR"  # the function must answer with a "Fehler: ..." string


class Mat:
    """a calculator matrix literal (rows of numbers)."""

    def __init__(self, rows):
        self.rows = rows


def _f(v):
    return float(v)


def _deg(rad):
    return rad * 180 / PI


def _rad(deg):
    return deg * PI / 180


def _is_int(v):
    v = mp.mpf(v)
    return v == mp.floor(v)


def as_vector(v):
    """list of components, or None if v is not a vector (number, non-vector matrix)."""
    if isinstance(v, list):
        return v
    if isinstance(v, Mat):
        nr, nc = len(v.rows), len(v.rows[0])
        if nr != 1 and nc != 1:
            return None
        return [x for row in v.rows for x in row]
    return None


# ----------------------------------------------------------------------------- complex numbers

def _arg(z):
    """principal argument in (-pi, pi]."""
    z = mp.mpc(z)
    return mp.atan2(z.imag, z.real)


def kpolar(z):
    z = mp.mpc(z)
    if z == 0:
        return ERR
    a, b = z.real, z.imag
    r = mp.sqrt(a ** 2 + b ** 2)
    ph = _arg(z)
    phd = _deg(ph)
    php = phd + 360 if phd < 0 else phd
    return {"a": a, "b": b, "r": r, "phi_deg": phd, "phi_360": php, "phi_rad": ph}


def kausgrad(r, ph):
    r, ph = mp.mpf(r), mp.mpf(ph)
    if r < 0:
        return ERR
    return mp.mpc(r * mp.cos(_rad(ph)), r * mp.sin(_rad(ph)))


def kausrad(r, ph):
    r, ph = mp.mpf(r), mp.mpf(ph)
    if r < 0:
        return ERR
    return mp.mpc(r * mp.cos(ph), r * mp.sin(ph))


def kpotenz(z, n):
    z = mp.mpc(z)
    if not _is_int(n):
        return ERR
    n = int(mp.mpf(n))
    if z == 0:
        if n <= 0:
            return ERR
        return {"w": mp.mpc(0), "r": mp.mpf(0)}
    # Moivre: r^n, n*phi (computed independently of mpmath's complex power)
    r = abs(z)
    ph = _arg(z)
    w = mp.mpc(r ** n * mp.cos(n * ph), r ** n * mp.sin(n * ph))
    rw = r ** n
    phw = _deg(mp.atan2(mp.sin(n * ph), mp.cos(n * ph)))   # principal value of n*phi
    # snap exact multiples (n*phi is an exact multiple of 90 deg when the result is real/imaginary)
    if abs(phw - mp.nint(phw)) < mp.mpf(10) ** -25:
        phw = mp.nint(phw)
    if phw <= -180:
        phw += 360
    php = phw + 360 if phw < 0 else phw
    return {"w": w, "r": rw, "phi_deg": phw, "phi_360": php}


def kwurzeln(z, n):
    z = mp.mpc(z)
    n = mp.mpf(n)
    if n < 1 or not _is_int(n):
        return ERR
    n = int(n)
    if n == 1:
        return [z]
    if z == 0:
        return [mp.mpc(0)] * n
    r = abs(z) ** (mp.mpf(1) / n)
    ph = _arg(z)
    return [mp.mpc(r * mp.cos((ph + 2 * PI * k) / n), r * mp.sin((ph + 2 * PI * k) / n)) for k in range(n)]


# ----------------------------------------------------------------------------- vectors

def vektorpq(p, q):
    p, q = as_vector(p), as_vector(q)
    if p is None or q is None or len(p) != len(q):
        return ERR
    return [qi - pi for pi, qi in zip(p, q)]


def vbetrag(a):
    a = as_vector(a)
    if a is None:
        return ERR
    return mp.sqrt(mp.fsum(x ** 2 for x in a))


def skalarprodukt(a, b):
    a, b = as_vector(a), as_vector(b)
    if a is None or b is None or len(a) != len(b):
        return ERR
    return mp.fsum(x * y for x, y in zip(a, b))


def _angle_deg(a, b):
    s = mp.fsum(x * y for x, y in zip(a, b))
    c = s / (mp.sqrt(mp.fsum(x ** 2 for x in a)) * mp.sqrt(mp.fsum(y ** 2 for y in b)))
    c = max(mp.mpf(-1), min(mp.mpf(1), c))   # clamp (rounding of (anti)parallel vectors)
    return _deg(mp.acos(c))


def _null(a):
    return all(x == 0 for x in a)


def vwinkel(a, b):
    a, b = as_vector(a), as_vector(b)
    if a is None or b is None or len(a) != len(b) or _null(a) or _null(b):
        return ERR
    return _angle_deg(a, b)


def normalvektor(a):
    a = as_vector(a)
    if a is None or len(a) != 2 or _null(a):
        return ERR
    return [-a[1], a[0]]


def einheitsvektor(a):
    a = as_vector(a)
    if a is None or _null(a):
        return ERR
    n = mp.sqrt(mp.fsum(x ** 2 for x in a))
    return [x / n for x in a]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def kreuzprodukt(a, b):
    a, b = as_vector(a), as_vector(b)
    if a is None or b is None or len(a) != 3 or len(b) != 3:
        return ERR
    return _cross(a, b)


def _zero(v, scale):
    """v == 0 for exact input: the inputs are mpmath numbers with 40 digits, so an exact zero such as
    1*2 - sqrt(2)*sqrt(2) shows up as ~1e-40; anything below 1e-30 * scale counts as zero."""
    return abs(v) <= mp.mpf(10) ** -30 * scale


def _norm(a):
    return mp.sqrt(mp.fsum(x ** 2 for x in a))


def _parallel(a, b):
    """a = k*b with k != 0  <=>  all 2x2 minors vanish (both vectors non-zero)."""
    n = len(a)
    sc = _norm(a) * _norm(b)
    return all(_zero(a[i] * b[j] - a[j] * b[i], sc) for i in range(n) for j in range(i + 1, n))


def istorthogonal(a, b):
    a, b = as_vector(a), as_vector(b)
    if a is None or b is None or len(a) != len(b) or _null(a) or _null(b):
        return ERR
    return _zero(mp.fsum(x * y for x, y in zip(a, b)), _norm(a) * _norm(b))


def istparallel(a, b):
    a, b = as_vector(a), as_vector(b)
    if a is None or b is None or len(a) != len(b) or _null(a) or _null(b):
        return ERR
    return _parallel(a, b)


def vektoren(a, b):
    a, b = as_vector(a), as_vector(b)
    if a is None or b is None or len(a) != len(b) or _null(a) or _null(b):
        return ERR
    s = mp.fsum(x * y for x, y in zip(a, b))
    res = {"ba": mp.sqrt(mp.fsum(x ** 2 for x in a)), "bb": mp.sqrt(mp.fsum(y ** 2 for y in b)), "s": s,
           "w": _angle_deg(a, b), "orth": _zero(s, _norm(a) * _norm(b)), "par": _parallel(a, b)}
    if len(a) == 3:
        c = _cross(a, b)
        res["cross"] = c
        res["area"] = mp.sqrt(mp.fsum(x ** 2 for x in c))
    return res


def abstand(p, q):
    p, q = as_vector(p), as_vector(q)
    if p is None or q is None or len(p) != len(q):
        return ERR
    return mp.sqrt(mp.fsum((y - x) ** 2 for x, y in zip(p, q)))


def mittelpunkt(p, q):
    p, q = as_vector(p), as_vector(q)
    if p is None or q is None or len(p) != len(q):
        return ERR
    return [(x + y) / 2 for x, y in zip(p, q)]


FUNCS = {f.__name__: f for f in [kpolar, kausgrad, kausrad, kpotenz, kwurzeln, vektorpq, vbetrag, skalarprodukt,
                                 vwinkel, normalvektor, einheitsvektor, kreuzprodukt, istorthogonal, istparallel,
                                 vektoren, abstand, mittelpunkt]}

# table labels of the implementation (catalog order); keys = semantic names of this reference
LABELS = {
    "kpolar": {"a": "Realteil a", "b": "Imaginärteil b", "r": "Betrag r", "phi_deg": "Argument φ (°)",
               "phi_360": "φ (0° bis 360°)", "phi_rad": "Argument φ (rad)"},
    "kpotenz": {"w": "Ergebnis z^n", "r": "Betrag r", "phi_deg": "Argument φ (°)", "phi_360": "φ (0° bis 360°)"},
    "vektoren": {"ba": "Betrag |a|", "bb": "Betrag |b|", "s": "Skalarprodukt", "w": "Winkel φ (°)",
                 "orth": "orthogonal?", "par": "parallel?", "area": "Parallelogramm A"},
}


# ----------------------------------------------------------------------------- calculator text -> values

def _num_expr(t):
    """numeric calculator expression text -> mpmath value (exact numbers as mpf, @i -> j)."""
    py = re.sub(r"(?<![\w.])(\d+(?:\.\d*)?)", r"mp.mpf('\1')", t)
    py = py.replace("^", "**").replace("@i", "mp.mpc(0,1)").replace("pi", "mp.pi").replace("sqrt(", "mp.sqrt(")
    return eval(py, {"mp": mp})


def argval(text):
    t = text.strip()
    if t.startswith("{"):
        return [_num_expr(s) for s in _split(t[1:-1])]
    if t.startswith("["):
        rows = t[1:-1].split(";")
        return Mat([[_num_expr(s) for s in _split(r)] for r in rows])
    return _num_expr(t)


def _split(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


# ----------------------------------------------------------------------------- vector generation

def _tol(v):
    v = abs(v)
    if v < mp.mpf(10) ** -12:
        return "abs 1e-12"
    return "rel 1e-9"


def _num(v):
    """JSON number (float) or {"re","im"} for complex values."""
    if isinstance(v, mp.mpc):
        re_, im_ = _f(v.real), _f(v.imag)
        if abs(v.imag) < mp.mpf(10) ** -30:
            im_ = 0.0
        if abs(v.real) < mp.mpf(10) ** -30:
            re_ = 0.0
        return {"re": re_, "im": im_}
    return _f(v)


def _list_tol(vals):
    m = min(abs(v) for v in vals)
    return "rel 1e-9" if m > mp.mpf(10) ** -12 else "abs 1e-9"


def make_vector(fn, args, source, equals=None, only=None, call=None, result=None):
    call = call or f"{fn}({','.join(args)})"
    res = result if result is not None else FUNCS[fn](*[argval(a) for a in args])
    checks = []
    if isinstance(res, str) and res == ERR:
        checks.append({"startswith": "Fehler"})
    elif isinstance(res, bool):
        checks.append({"bool": res})
    elif isinstance(res, dict):
        for key, lab in LABELS[fn].items():
            if only and key not in only:
                continue
            if key not in res:
                continue
            v = res[key]
            if isinstance(v, bool):
                checks.append({"label": lab, "bool": v})
            else:
                checks.append({"label": lab, "value": _num(v), "tol": _tol(v)})
    elif isinstance(res, list):
        checks.append({"list": [_num(v) for v in res], "tol": _list_tol(res)})
    else:
        checks.append({"value": _num(res), "tol": _tol(res)})
    for lab, ex in (equals or []):
        if lab is None:
            checks.append({"equals": ex, "at": {}})
        else:
            checks.append({"label": lab, "equals": ex, "at": {}})
    return {"fn": fn, "call": call, "source": "verify: " + source, "checks": checks}


def specs():
    S = []

    def add(fn, args, src, **kw):
        S.append((fn, args, src, kw))

    rnd = random.Random(20261202)

    def rv(lo, hi, nd=3):
        return f"{round(rnd.uniform(lo, hi), nd)}"

    def rc(lo, hi, nd=2):
        a, b = rv(lo, hi, nd), rv(lo, hi, nd)
        return f"{a}+{b}*@i" if not b.startswith("-") else f"{a}{b}*@i"

    def rvec(n, lo=-9, hi=9):
        return "{" + ",".join(str(rnd.randint(lo, hi)) for _ in range(n)) + "}"

    def rvecd(n, lo=-20.0, hi=20.0):
        return "{" + ",".join(rv(lo, hi, 2) for _ in range(n)) + "}"

    # ------------------------------------------------------------------ kpolar
    add("kpolar", ["3+4*@i"], "Lehrbuch: Umrechnung 1. Quadrant; |z1| = 5")
    add("kpolar", ["-3+4*@i"], "Lehrbuch: 2. Quadrant")
    add("kpolar", ["-3-4*@i"], "Lehrbuch: 3. Quadrant (Hauptwert -126.87°, 233.13°)")
    add("kpolar", ["3-4*@i"], "Lehrbuch: 4. Quadrant")
    add("kpolar", ["2*@i"], "Lehrbuch: positive imaginäre Achse a = 0",
        equals=[("Argument φ (rad)", "pi/2")])
    add("kpolar", ["-5"], "Lehrbuch: negative reelle Achse", equals=[("Argument φ (rad)", "pi")])
    add("kpolar", ["-3*@i"], "Lehrbuch: negative imaginäre Achse", equals=[("Argument φ (rad)", "-pi/2")])
    add("kpolar", ["1+@i"], "Lehrbuch: 45°", equals=[("Betrag r", "sqrt(2)"), ("Argument φ (rad)", "pi/4")])
    add("kpolar", ["-1+sqrt(3)*@i"], "Lehrbuch: exakt r = 2, φ = 120°",
        equals=[("Argument φ (rad)", "2*pi/3")])
    add("kpolar", ["2.5-1.2*@i"], "Lehrbuch: Dezimalwerte")
    add("kpolar", ["11-2*@i"], "Lehrbuch: Produkt (3+4j)(1-2j) = 11-2j, |z1·z2| = 5·sqrt(5)",
        equals=[("Betrag r", "5*sqrt(5)")])
    add("kpolar", ["-1+2*@i"], "Lehrbuch: Quotient (3+4j)/(1-2j) = -1+2j")
    add("kpolar", ["7"], "positive reelle Zahl: φ = 0")
    add("kpolar", ["-1-@i"], "3. Quadrant exakt -135° / 225°", equals=[("Argument φ (rad)", "-3*pi/4")])
    add("kpolar", ["0.001+0.002*@i"], "kleine Werte")
    add("kpolar", ["10^6-10^6*@i"], "große Werte, -45°")
    add("kpolar", [rc(-50, 50)], "Zufallswerte (Seed 20261202)")
    add("kpolar", [rc(-5, 5, 3)], "Zufallswerte (Seed 20261202)")
    add("kpolar", ["-4.-0.000001*@i"], "knapp unter der negativen reellen Achse (Hauptwert nahe -180°)")
    add("kpolar", ["0"], "Fehler: z = 0 hat kein Argument")
    add("kpolar", ["0.*@i"], "Fehler: z = 0 (dezimal)")
    # composition with kausgrad: multiplication / division in polar form
    S.append(("kpolar", None, "Lehrbuch: (2;30°)·(3;45°) = (6;75°)",
              {"call": "kpolar(kausgrad(2,30)*kausgrad(3,45))", "result": kpolar(kausgrad(2, 30) * kausgrad(3, 45)),
               "only": ["r", "phi_deg", "phi_360"]}))
    S.append(("kpolar", None, "Lehrbuch: 2;30°:(3;45°) = (2/3;-15°)",
              {"call": "kpolar(kausgrad(2,30)/kausgrad(3,45))", "result": kpolar(kausgrad(2, 30) / kausgrad(3, 45)),
               "only": ["r", "phi_deg", "phi_360"]}))
    # ------------------------------------------------------------------ kausgrad
    add("kausgrad", ["2", "30"], "Lehrbuch: Polarform -> Komponentenform", equals=[(None, "sqrt(3)+@i")])
    add("kausgrad", ["5", "180"], "Lehrbuch", equals=[(None, "-5")])
    add("kausgrad", ["3", "-90"], "Lehrbuch", equals=[(None, "-3*@i")])
    add("kausgrad", ["2", "240"], "Lehrbuch", equals=[(None, "-1-sqrt(3)*@i")])
    add("kausgrad", ["4", "135"], "Lehrbuch", equals=[(None, "-2*sqrt(2)+2*sqrt(2)*@i")])
    add("kausgrad", ["7.5", "36.87"], "Lehrbuch: dezimal")
    add("kausgrad", ["6", "450"], "Lehrbuch: Winkel über 360°")
    add("kausgrad", ["2", "1"], "kein Vielfaches von 30° / 45°")
    add("kausgrad", ["2", "30."], "Winkel als Dezimalzahl")
    add("kausgrad", ["2.5", "-150"], "negativer Winkel, dezimaler Betrag")
    add("kausgrad", ["5", "53.13010235415598"], "Probe zu kpolar(3+4i)")
    add("kausgrad", [rv(0.1, 100), rv(-720, 720)], "Zufallswerte (Seed 20261202)")
    add("kausgrad", ["0", "77"], "Randfall r = 0")
    add("kausgrad", ["10^6", "15"], "großer Betrag, 15°")
    add("kausgrad", ["-2", "30"], "Fehler: negativer Betrag (r ≥ 0 laut Lehrbuch)")
    # ------------------------------------------------------------------ kausrad
    add("kausrad", ["2", "pi/3"], "Lehrbuch: Exponentialform r·e^(jφ)", equals=[(None, "1+sqrt(3)*@i")])
    add("kausrad", ["4", "3*pi/4"], "Lehrbuch: trigonometrische Form",
        equals=[(None, "-2*sqrt(2)+2*sqrt(2)*@i")])
    add("kausrad", ["1", "pi"], "Lehrbuch: Euler e^(jπ) = -1", equals=[(None, "-1")])
    add("kausrad", ["2", "1"], "1 rad (kein Vielfaches von π/12)")
    add("kausrad", ["3", "-pi/2"], "negative imaginäre Achse", equals=[(None, "-3*@i")])
    add("kausrad", ["2.5", "0.5"], "dezimal")
    add("kausrad", ["5", "0.9272952180016122"], "Probe zu kpolar(3+4i) im Bogenmaß")
    add("kausrad", ["2", "-pi/6"], "negativer Winkel exakt", equals=[(None, "sqrt(3)-@i")])
    add("kausrad", ["1", "13*pi/2"], "Winkel über 2π")
    add("kausrad", [rv(0.1, 100), rv(-10, 10)], "Zufallswerte (Seed 20261202)")
    add("kausrad", ["0", "1"], "Randfall r = 0")
    add("kausrad", ["-1", "1"], "Fehler: negativer Betrag")
    # ------------------------------------------------------------------ kpotenz
    add("kpotenz", ["@i", "2"], "Lehrbuch: j^2 = -1", equals=[("Ergebnis z^n", "-1")])
    add("kpotenz", ["@i", "3"], "Lehrbuch: j^3 = -j")
    add("kpotenz", ["@i", "4"], "Lehrbuch: j^4 = 1")
    add("kpotenz", ["@i", "5"], "Lehrbuch: j^5 = j")
    add("kpotenz", ["@i", "10"], "Lehrbuch: j^10 = -1")
    add("kpotenz", ["sqrt(3)+@i", "3"], "Lehrbuch: (2;30°)^3 = (8;90°)", equals=[("Ergebnis z^n", "8*@i")])
    S.append(("kpotenz", None, "Lehrbuch: kausgrad(2,30)^3 über kpotenz",
              {"call": "kpotenz(kausgrad(2,30),3)", "result": kpotenz(kausgrad(2, 30), 3)}))
    add("kpotenz", ["1+@i", "10"], "Moivre: (sqrt2)^10 = 32, 10·45° = 450° -> 90°")
    add("kpotenz", ["3+4*@i", "2"], "(3+4i)^2 = -7+24i", equals=[("Ergebnis z^n", "-7+24*@i")])
    add("kpotenz", ["1-@i", "-2"], "negativer Exponent: (1-i)^-2 = i/2")
    add("kpotenz", ["2", "0"], "n = 0: z^0 = 1")
    add("kpotenz", ["-1", "3"], "(-1)^3 = -1 (Argument 180°)")
    add("kpotenz", ["1.5-2.5*@i", "3"], "dezimal")
    add("kpotenz", ["1+@i", "40"], "großer Exponent: (1+i)^40 = 2^20")
    add("kpotenz", ["-1-@i", "3"], "3. Quadrant, Ergebnis 2-2i (Argument -45°)")
    add("kpotenz", [rc(-3, 3), str(rnd.randint(2, 6))], "Zufallswerte (Seed 20261202)")
    add("kpotenz", ["0", "3"], "Randfall z = 0, n > 0", only=["w", "r"])
    add("kpotenz", ["0", "0"], "Fehler: 0^0")
    add("kpotenz", ["0", "-1"], "Fehler: 0^-1")
    add("kpotenz", ["1+@i", "1.5"], "Fehler: n nicht ganzzahlig")
    # ------------------------------------------------------------------ kwurzeln
    add("kwurzeln", ["-8", "3"], "Moivre: Kubikwurzeln von -8", equals=[(None, "{1+sqrt(3)*@i,-2,1-sqrt(3)*@i}")])
    add("kwurzeln", ["1", "4"], "4. Einheitswurzeln", equals=[(None, "{1,@i,-1,-@i}")])
    add("kwurzeln", ["16", "4"], "4. Wurzeln von 16")
    add("kwurzeln", ["@i", "2"], "Quadratwurzeln von j")
    add("kwurzeln", ["-1", "2"], "Quadratwurzeln von -1 = ±j (Lehrbuch: j^2 = -1)", equals=[(None, "{@i,-@i}")])
    add("kwurzeln", ["3+4*@i", "2"], "Quadratwurzeln von 3+4j = ±(2+j)")
    add("kwurzeln", ["-7+24*@i", "2"], "Probe zu kpotenz(3+4i,2): ±(3+4j)")
    add("kwurzeln", ["8*@i", "3"], "Probe: Kubikwurzeln von 8j, eine davon (2;30°)")
    add("kwurzeln", ["1", "6"], "6. Einheitswurzeln")
    add("kwurzeln", ["2.5-1.2*@i", "3"], "dezimal")
    add("kwurzeln", ["-1-@i", "2"], "3. Quadrant: Startwinkel -67.5°")
    add("kwurzeln", [rc(-20, 20), str(rnd.randint(2, 5))], "Zufallswerte (Seed 20261202)")
    add("kwurzeln", ["5", "1"], "Randfall n = 1")
    add("kwurzeln", ["0", "3"], "Randfall z = 0")
    add("kwurzeln", ["-8", "0"], "Fehler: n = 0")
    add("kwurzeln", ["2", "2.5"], "Fehler: n nicht ganzzahlig")
    add("kwurzeln", ["16", "-2"], "Fehler: n negativ")
    # ------------------------------------------------------------------ vektorpq
    add("vektorpq", ["{1,2}", "{4,6}"], "Lehrbuch: Pfeil von P nach Q im R²")
    add("vektorpq", ["{1,-2,3}", "{4,0,-1}"], "Lehrbuch: R³")
    add("vektorpq", ["{2,0,-1,5}", "{-1,3,3,5}"], "Lehrbuch: R^n (n = 4)")
    add("vektorpq", ["{1.5,-2}", "{-0.5,3.25}"], "Lehrbuch: dezimal")
    add("vektorpq", ["{1,0,1,1,0,0,0,1}", "{2,0,1,3,2,0,1,1}"],
        "Lehrbuch: Münzvektor: s - (1,0,1,1,0,0,0,1) = (1,0,0,2,2,0,1,0)")
    add("vektorpq", ["[1,2,3]", "[3;2;1]"], "Zeilen- und Spaltenvektor als Matrix")
    add("vektorpq", ["{5,5}", "{5,5}"], "Randfall P = Q (Nullvektor)")
    add("vektorpq", [rvecd(3), rvecd(3)], "Zufallswerte (Seed 20261202)")
    add("vektorpq", ["{10^6,-10^6}", "{-10^6,10^6}"], "große Werte")
    add("vektorpq", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    add("vektorpq", ["5", "{1,2}"], "Fehler: P ist eine Zahl")
    add("vektorpq", ["[1,2;3,4]", "{1,2}"], "Fehler: P ist eine 2x2-Matrix")
    # ------------------------------------------------------------------ vbetrag
    add("vbetrag", ["{3,4}"], "Lehrbuch: Betrag R²")
    add("vbetrag", ["{1,2,2}"], "Lehrbuch: R³")
    add("vbetrag", ["{2,-3,6}"], "Lehrbuch: R³")
    add("vbetrag", ["{1,1,1,1}"], "Lehrbuch: R^4")
    add("vbetrag", ["{1,2,3}"], "Lehrbuch: R³", equals=[(None, "sqrt(14)")])
    add("vbetrag", ["{-2.5,6}"], "Lehrbuch: dezimal")
    add("vbetrag", ["{3,2,-4}"], "Lehrbuch: Länge PQ", equals=[(None, "sqrt(29)")])
    add("vbetrag", ["[1;2;2]"], "Spaltenvektor als Matrix")
    add("vbetrag", ["{0,0,0}"], "Randfall Nullvektor: Betrag 0")
    add("vbetrag", ["{10^6,10^6}"], "große Werte")
    add("vbetrag", [rvecd(4)], "Zufallswerte (Seed 20261202)")
    add("vbetrag", ["{-7}"], "eine Komponente")
    add("vbetrag", ["5"], "Fehler: Zahl statt Vektor")
    add("vbetrag", ["[1,2;3,4]"], "Fehler: 2x2-Matrix")
    # ------------------------------------------------------------------ skalarprodukt
    add("skalarprodukt", ["{1,2}", "{3,4}"], "Lehrbuch: Skalarprodukt R²")
    add("skalarprodukt", ["{1,2,3}", "{4,-5,6}"], "Lehrbuch: R³")
    add("skalarprodukt", ["{1,0,-2,3}", "{2,5,1,-1}"], "Lehrbuch: R^n")
    add("skalarprodukt", ["{1.5,-2.5}", "{4,0.8}"], "Lehrbuch: dezimal")
    add("skalarprodukt", ["{1,2,5,10,20,50,100,200}", "{2,0,1,3,2,0,1,1}"],
        "Lehrbuch: Münzvektor: Wert der Geldbörse 377 Cent")
    add("skalarprodukt", ["{2,3}", "{-3,2}"], "Lehrbuch: Orthogonalität")
    add("skalarprodukt", ["{1,2,-1}", "{3,-1,1}"], "Lehrbuch")
    add("skalarprodukt", ["[1,2,3]", "[4;5;6]"], "Zeilen- und Spaltenvektor als Matrix")
    add("skalarprodukt", ["{0,0}", "{3,4}"], "Randfall Nullvektor")
    add("skalarprodukt", [rvecd(3), rvecd(3)], "Zufallswerte (Seed 20261202)")
    add("skalarprodukt", ["{10^6,1}", "{10^6,-1}"], "große Werte")
    add("skalarprodukt", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    add("skalarprodukt", ["{1,2}", "3"], "Fehler: b ist eine Zahl")
    # ------------------------------------------------------------------ vwinkel
    add("vwinkel", ["{1,0}", "{1,1}"], "Lehrbuch: Winkel R²")
    add("vwinkel", ["{1,2,2}", "{3,4,0}"], "Lehrbuch: R³")
    add("vwinkel", ["{3,4}", "{-4,3}"], "Lehrbuch: rechter Winkel")
    add("vwinkel", ["{1,2}", "{-2,-4}"], "Lehrbuch: antiparallel 180°")
    add("vwinkel", ["{1,2,3}", "{4,-5,6}"], "Lehrbuch: R³")
    add("vwinkel", ["{2,-1,2}", "{-1,1,0}"], "Lehrbuch: stumpfer Winkel 135°")
    add("vwinkel", ["{1,2}", "{3,6}"], "Lehrbuch: parallel 0°")
    add("vwinkel", ["{1,0}", "{1,sqrt(3)}"], "exakt 60°")
    add("vwinkel", ["{0.1,0.2,0.3}", "{0.3,0.6,0.9}"], "dezimal parallel")
    add("vwinkel", ["{1.5,-2.5}", "{4,0.8}"], "dezimal")
    add("vwinkel", ["[1;0]", "[1,1]"], "Spalten- und Zeilenvektor als Matrix")
    add("vwinkel", [rvec(3), rvec(3)], "Zufallswerte (Seed 20261202)")
    add("vwinkel", ["{1,0}", "{1000000,1}"], "sehr kleiner Winkel")
    add("vwinkel", ["{0,0}", "{1,2}"], "Fehler: Nullvektor")
    add("vwinkel", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    # ------------------------------------------------------------------ normalvektor
    add("normalvektor", ["{3,4}"], "Lehrbuch: Normalvektor k = 1")
    add("normalvektor", ["{-2,5}"], "Lehrbuch")
    add("normalvektor", ["{0,-3}"], "Lehrbuch")
    add("normalvektor", ["{1.5,-0.25}"], "dezimal")
    add("normalvektor", ["[2;7]"], "Spaltenvektor als Matrix")
    add("normalvektor", [rvec(2, 1, 9)], "Zufallswerte (Seed 20261202)")
    add("normalvektor", ["{1,2,3}"], "Fehler: nur im R²")
    add("normalvektor", ["{0,0}"], "Fehler: Nullvektor (|a| ≠ 0 laut Lehrbuch)")
    # ------------------------------------------------------------------ einheitsvektor
    add("einheitsvektor", ["{3,4}"], "Lehrbuch: Einheitsvektor", equals=[(None, "{3/5,4/5}")])
    add("einheitsvektor", ["{1,2,2}"], "Lehrbuch", equals=[(None, "{1/3,2/3,2/3}")])
    add("einheitsvektor", ["{2,-3,6}"], "Lehrbuch")
    add("einheitsvektor", ["{1,1}"], "Lehrbuch", equals=[(None, "{sqrt(2)/2,sqrt(2)/2}")])
    add("einheitsvektor", ["{1,-2,3}"], "Lehrbuch")
    add("einheitsvektor", ["{-2.5,6}"], "dezimal")
    add("einheitsvektor", ["[0;0;5]"], "Spaltenvektor als Matrix")
    add("einheitsvektor", ["{10^6,0,0}"], "großer Betrag")
    add("einheitsvektor", [rvecd(3)], "Zufallswerte (Seed 20261202)")
    add("einheitsvektor", ["{0,0,0}"], "Fehler: Nullvektor")
    add("einheitsvektor", ["7"], "Fehler: Zahl statt Vektor")
    # ------------------------------------------------------------------ kreuzprodukt
    add("kreuzprodukt", ["{1,2,3}", "{4,5,6}"], "Lehrbuch: Vektorprodukt")
    add("kreuzprodukt", ["{4,5,6}", "{1,2,3}"], "Lehrbuch: b × a = -(a × b)")
    add("kreuzprodukt", ["{1,0,0}", "{0,1,0}"], "Lehrbuch: e1 × e2 = e3")
    add("kreuzprodukt", ["{2,-1,3}", "{0,4,-2}"], "Lehrbuch")
    add("kreuzprodukt", ["{2,-4,6}", "{-1,2,-3}"], "Lehrbuch: parallele Vektoren -> Nullvektor")
    add("kreuzprodukt", ["{1.5,2,-0.5}", "{4,-2.5,1}"], "Lehrbuch: dezimal")
    add("kreuzprodukt", ["[1;2;3]", "[4,5,6]"], "Spalten- und Zeilenvektor als Matrix")
    add("kreuzprodukt", [rvec(3), rvec(3)], "Zufallswerte (Seed 20261202)")
    add("kreuzprodukt", ["{1,2}", "{3,4}"], "Fehler: nur im R³")
    add("kreuzprodukt", ["{1,2,3}", "{1,2}"], "Fehler: b hat 2 Komponenten")
    # ------------------------------------------------------------------ istorthogonal
    add("istorthogonal", ["{2,3}", "{-3,2}"], "Lehrbuch: Orthogonalitätskriterium")
    add("istorthogonal", ["{1,2,3}", "{4,5,6}"], "Lehrbuch")
    add("istorthogonal", ["{1,2,-1}", "{3,-1,1}"], "Lehrbuch")
    add("istorthogonal", ["{2,1}", "{1,2}"], "Lehrbuch")
    add("istorthogonal", ["{3,4}", "{-4,3}"], "Lehrbuch: Normalvektor ist orthogonal")
    add("istorthogonal", ["{0.1,0.2}", "{-0.2,0.1}"], "dezimal orthogonal")
    add("istorthogonal", ["{-3,6,-3}", "{1,2,3}"], "a × b steht normal auf a")
    add("istorthogonal", ["[1;2;3]", "[3,0,-1]"], "Spalten- und Zeilenvektor als Matrix")
    add("istorthogonal", ["{0,0}", "{1,2}"], "Fehler: Nullvektor (|a| ≠ 0 laut Lehrbuch)")
    add("istorthogonal", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    # ------------------------------------------------------------------ istparallel
    add("istparallel", ["{2,-4,6}", "{-1,2,-3}"], "Lehrbuch: Parallelitätskriterium k = -2")
    add("istparallel", ["{1,2}", "{2,5}"], "Lehrbuch")
    add("istparallel", ["{3,6}", "{2,4}"], "Lehrbuch: k = 1.5")
    add("istparallel", ["{1,2,3}", "{2,4,5}"], "Lehrbuch")
    add("istparallel", ["{0,3,0}", "{0,-2,0}"], "Lehrbuch: k = -1.5")
    add("istparallel", ["{0.5,1.5}", "{1,3}"], "dezimal parallel")
    add("istparallel", ["{1,sqrt(2)}", "{sqrt(2),2}"], "exakt irrational parallel")
    add("istparallel", ["{1,0,0}", "{0,0,1}"], "Einheitsvektoren nicht parallel")
    add("istparallel", ["[1,2,3]", "[2;4;6]"], "Zeilen- und Spaltenvektor als Matrix")
    add("istparallel", ["{0,0,0}", "{1,2,3}"], "Fehler: Nullvektor")
    add("istparallel", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    # ------------------------------------------------------------------ vektoren
    add("vektoren", ["{1,2,2}", "{3,4,0}"], "Lehrbuch: Zusammenfassung R³")
    S.append(("vektoren", None, "Lehrbuch: Zeile Vektorprodukt (Text) als Liste gelesen",
              {"call": "expr(vektoren({1,2,2},{3,4,0})[7,2])", "result": vektoren(argval("{1,2,2}"), argval("{3,4,0}"))["cross"]}))
    add("vektoren", ["{3,4}", "{-4,3}"], "Lehrbuch: R² orthogonal")
    add("vektoren", ["{1,2}", "{-2,-4}"], "Lehrbuch: R² antiparallel")
    add("vektoren", ["{2,-4,6}", "{-1,2,-3}"], "Lehrbuch: R³ parallel, Fläche 0")
    add("vektoren", ["{1,2,-1}", "{3,-1,1}"], "Lehrbuch: R³ orthogonal")
    add("vektoren", ["{1.5,2,-0.5}", "{4,-2.5,1}"], "dezimal R³")
    add("vektoren", ["{1,0,-2,3}", "{2,5,1,-1}"], "R^4 (ohne Vektorprodukt)")
    S.append(("vektoren", None, "R² hat 6 Zeilen (kein Vektorprodukt)",
              {"call": "rowDim(vektoren({1,2},{3,4}))", "result": mp.mpf(6)}))
    add("vektoren", [rvec(3), rvec(3)], "Zufallswerte (Seed 20261202)")
    add("vektoren", ["{0,0,0}", "{1,2,3}"], "Fehler: Nullvektor")
    add("vektoren", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    # ------------------------------------------------------------------ abstand
    add("abstand", ["{1,2}", "{4,6}"], "Lehrbuch: Länge PQ")
    add("abstand", ["{1,-2,3}", "{4,0,-1}"], "Lehrbuch", equals=[(None, "sqrt(29)")])
    add("abstand", ["{2,0,-1,5}", "{-1,3,3,5}"], "Lehrbuch: R^4", equals=[(None, "sqrt(34)")])
    add("abstand", ["{1.5,-2}", "{-0.5,3.25}"], "Lehrbuch: dezimal")
    add("abstand", ["{4,6}", "{1,2}"], "vertauschte Punkte: gleicher Abstand")
    add("abstand", ["{3,3,3}", "{3,3,3}"], "Randfall gleicher Punkt")
    add("abstand", ["[1,2]", "[4;6]"], "Zeilen- und Spaltenvektor als Matrix")
    add("abstand", [rvecd(3), rvecd(3)], "Zufallswerte (Seed 20261202)")
    add("abstand", ["{0,0}", "{10^6,10^6}"], "große Werte")
    add("abstand", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    # ------------------------------------------------------------------ mittelpunkt
    add("mittelpunkt", ["{1,2}", "{4,6}"], "Mittelpunkt (P+Q)/2 im R²")
    add("mittelpunkt", ["{1,-2,3}", "{4,0,-1}"], "R³")
    add("mittelpunkt", ["{1.5,-2}", "{-0.5,3.25}"], "dezimal")
    add("mittelpunkt", ["{-3,-5}", "{3,5}"], "Mittelpunkt = Ursprung")
    add("mittelpunkt", ["[2;4]", "[6,8]"], "Spalten- und Zeilenvektor als Matrix")
    add("mittelpunkt", [rvecd(4), rvecd(4)], "Zufallswerte (Seed 20261202)")
    add("mittelpunkt", ["{1,2}", "{1,2,3}"], "Fehler: verschiedene Dimension")
    add("mittelpunkt", ["{1,2}", "7"], "Fehler: Q ist eine Zahl")

    # ------------------------------------------------------------------ further textbook vector cases
    def comp(fn, call, src, result):
        S.append((fn, None, src, {"call": call, "result": result}))

    for a, b in [("{1,2}", "{3,-5}"), ("{1,-2,3}", "{4,0,-1}"), ("{1,2,3,4}", "{0.5,-1,2,-4}")]:
        add("vektorpq", [b, a], "Lehrbuch: Rechenregeln a - b = vektorpq(b,a)")
        comp("mittelpunkt", f"2*mittelpunkt({a},{b})", "Lehrbuch: Rechenregeln a + b = 2·Mittelpunkt",
             [2 * x for x in mittelpunkt(argval(a), argval(b))])
    add("istparallel", ["{6,-3}", "{2,-1}"], "Lehrbuch: k·a mit k = 3 ist parallel zu a")
    add("istparallel", ["{-2,-3,1}", "{4,6,-2}"], "Lehrbuch: k·a mit k = -0.5 ist parallel zu a")
    add("istparallel", ["{0,0,0}", "{7,-3,2}"], "Lehrbuch: k = 0 ergibt den Nullvektor (k ∈ R\\{0})")
    comp("vbetrag", "vbetrag(-0.5*{4,6,-2})", "Lehrbuch: |k·a| = |k|·|a|", vbetrag(argval("{-2,-3,1}")))
    comp("normalvektor", "-1*normalvektor({3,4})", "Lehrbuch: n = k·(-a2,a1) mit k = -1",
         [-x for x in normalvektor(argval("{3,4}"))])
    comp("normalvektor", "2*normalvektor({3,4})", "Lehrbuch: n = k·(-a2,a1) mit k = 2",
         [2 * x for x in normalvektor(argval("{3,4}"))])
    comp("istparallel", "istparallel(normalvektor({3,4}),{4,-3})",
         "Lehrbuch: Normalvektor nur bis auf k eindeutig: (4,-3) parallel zu n", True)
    comp("istorthogonal", "istorthogonal(normalvektor({-2,5}),{-2,5})", "Lehrbuch: n steht normal auf a",
         True)
    # ------------------------------------------------------------------ further edge cases
    add("kpolar", ["-5."], "negative reelle Achse dezimal")
    add("kpolar", ["2.5*@i"], "positive imaginäre Achse dezimal")
    add("kpotenz", ["1+@i", "3."], "n als Dezimalzahl 3.")
    add("kwurzeln", ["16", "4."], "n als Dezimalzahl 4.")
    add("kwurzeln", ["-4", "2"], "Quadratwurzeln von -4 = ±2j")
    add("vwinkel", ["{2}", "{-3}"], "eine Komponente, entgegengesetzt")
    add("istparallel", ["{1,sqrt(2)+sqrt(3)}", "{sqrt(3)-sqrt(2),1}"], "exakt irrational parallel (Wurzelterme)")
    add("istorthogonal", ["{sqrt(3)+sqrt(2),1}", "{sqrt(3)-sqrt(2),-1}"], "exakt irrational orthogonal (Wurzelterme)")
    add("istparallel", ["{1,sqrt(3)}", "{sqrt(3),3}"],
        "parallel mit Wurzelkomponenten (k = sqrt(3)); muss auch im Modus Approximiert true sein")
    add("vektoren", ["{1,sqrt(3)}", "{sqrt(3),3}"],
        "parallel mit Wurzelkomponenten: Winkel 0° und parallel? = true auch im Modus Approximiert")
    comp("istorthogonal", "istorthogonal(einheitsvektor({1,2,2}),{2,-2,1})",
         "Einheitsvektor (1/3,2/3,2/3) steht normal auf (2,-2,1); auch im Modus Approximiert",
         istorthogonal(einheitsvektor(argval("{1,2,2}")), argval("{2,-2,1}")))
    comp("vektoren", "vektoren(einheitsvektor({1,2,2}),{2,-2,1})",
         "Einheitsvektor orthogonal: Winkel 90° und orthogonal? = true auch im Modus Approximiert",
         vektoren(einheitsvektor(argval("{1,2,2}")), argval("{2,-2,1}")))
    comp("vbetrag", "vbetrag(3+4*@i)", "Fehler: komplexe Zahl statt Vektor (Betrag von z mit kpolar)", ERR)
    comp("vbetrag", "vbetrag(sqrt(2))", "Fehler: irrationale Zahl statt Vektor", ERR)
    comp("skalarprodukt", "skalarprodukt(pi,{1,2})", "Fehler: Zahl π statt Vektor", ERR)
    return S


def build():
    vecs = []
    for fn, args, src, kw in specs():
        if args is None:
            vecs.append(make_vector(fn, None, src, call=kw["call"], result=kw["result"], only=kw.get("only")))
        else:
            vecs.append(make_vector(fn, args, src, **kw))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors", "p05_komplex_vektoren.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return vecs


if __name__ == "__main__":
    v = build()
    from collections import Counter
    print(len(v), "vectors", dict(Counter(x["fn"] for x in v)))
