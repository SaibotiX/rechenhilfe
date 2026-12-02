"""Independent reference implementation for package p04 (koerper-trig).

Written from the usual textbook formulas for solids, angles, trigonometric functions,
oscillation and rotation, independently of the expected-value script
tests/vectors/p04_koerper_trig_expected.py.  All mathematics is done with mpmath at 40 digits
and converted to float at the end.

Running this file writes tests/vectors/p04_koerper_trig.verify.json (fixed random seed).

Formulas:
  solids    Prisma     V = G*h, M = uG*h, O = 2*G + M
            Zylinder   V = pi*r^2*h, M = 2*pi*r*h, O = 2*pi*r^2 + 2*pi*r*h
            Quader     V = a*b*c, O = 2*(a*b + a*c + b*c)          (Raumdiagonale sqrt(a^2+b^2+c^2))
            Wuerfel    V = a^3, O = 6*a^2                           (Raumdiagonale a*sqrt(3))
            Pyramide   V = G*h/3, O = G + M
            Kegel      V = 1/3*pi*r^2*h, M = pi*r*s, O = pi*r^2 + pi*r*s, s = sqrt(h^2 + r^2)
            Kugel      V = 4/3*pi*r^3, O = 4*pi*r^2
  angles    rad -> deg: * 180/pi ; deg -> rad: * pi/180
            y(t) = A*sin(omega*t + phi), T = 2*pi/omega = 1/f, t0 = -phi/omega
            360 deg = 2 pi; GRAD mode: full angle = 400 gon
  oscillation  y(x) = A*sin(omega*(x + phi0)); omega = 2 pi f, f = 1/T, T = 2 pi/omega;
               phi0 = shift to the LEFT (graph shows -phi0 at the rising zero)
  superposition  C1 = A*cos(omega*phi0), C2 = A*sin(omega*phi0), A^2 = C1^2 + C2^2, tan(omega*phi0) = C2/C1
  rotation  v = r*omega, a = r*omega^2, 1 U/s = 2 pi s^-1, 1 UpM = pi/30 s^-1,
            v = (Delta rho * d^2)/(18 eta) * r * omega^2, RZB = a/g = omega^2*r/g
  inclined plane  slope 17 % -> tan(delta) = 0.17; F = m*g*sin(delta), g ~ 9.81
  polar coordinates  x = r cos(phi), y = r sin(phi); r = sqrt(x^2+y^2), phi with correct quadrant
"""
import json
import os
import random
import re

import mpmath as mp

mp.mp.dps = 40
PI = mp.pi
G_ERDE = mp.mpf("9.81")

ERR = "ERR"  # marker: the function must answer with a "Fehler: ..." string


def _f(v):
    return float(v)


# ----------------------------------------------------------------------------- solids (Koerper)

def prisma(G, uG, h):
    G, uG, h = mp.mpf(G), mp.mpf(uG), mp.mpf(h)
    if G <= 0 or uG <= 0 or h <= 0:
        return ERR
    V = G * h
    M = uG * h
    O = 2 * G + M
    return {"V": V, "M": M, "O": O}


def zylinder(r=None, h=None, V=None):
    """exactly one of r, h, V is None (unknown)."""
    if [r, h, V].count(None) != 1:
        return ERR
    vals = [mp.mpf(z) for z in (r, h, V) if z is not None]
    if any(z <= 0 for z in vals):
        return ERR
    if V is None:
        r, h = mp.mpf(r), mp.mpf(h)
        V = PI * r ** 2 * h
    elif h is None:
        r, V = mp.mpf(r), mp.mpf(V)
        h = V / (PI * r ** 2)
    else:
        h, V = mp.mpf(h), mp.mpf(V)
        r = mp.sqrt(V / (PI * h))
    M = 2 * PI * r * h
    O = 2 * PI * r ** 2 + 2 * PI * r * h
    return {"r": r, "h": h, "V": V, "M": M, "O": O}


def quader(a=None, b=None, c=None, V=None):
    if [a, b, c, V].count(None) != 1:
        return ERR
    vals = [mp.mpf(z) for z in (a, b, c, V) if z is not None]
    if any(z <= 0 for z in vals):
        return ERR
    if V is None:
        a, b, c = mp.mpf(a), mp.mpf(b), mp.mpf(c)
        V = a * b * c
    elif a is None:
        b, c, V = mp.mpf(b), mp.mpf(c), mp.mpf(V)
        a = V / (b * c)
    elif b is None:
        a, c, V = mp.mpf(a), mp.mpf(c), mp.mpf(V)
        b = V / (a * c)
    else:
        a, b, V = mp.mpf(a), mp.mpf(b), mp.mpf(V)
        c = V / (a * b)
    O = 2 * (a * b + a * c + b * c)
    D = mp.sqrt(a ** 2 + b ** 2 + c ** 2)
    return {"a": a, "b": b, "c": c, "V": V, "O": O, "D": D}


def wuerfel(a=None, V=None, O=None):
    """exactly one known."""
    if [a, V, O].count(None) != 2:
        return ERR
    if a is not None:
        a = mp.mpf(a)
        if a <= 0:
            return ERR
    elif V is not None:
        V = mp.mpf(V)
        if V <= 0:
            return ERR
        a = mp.cbrt(V)
    else:
        O = mp.mpf(O)
        if O <= 0:
            return ERR
        a = mp.sqrt(O / 6)
    return {"a": a, "V": a ** 3, "O": 6 * a ** 2, "D": a * mp.sqrt(3)}


def pyramide(G=None, h=None, V=None):
    if [G, h, V].count(None) != 1:
        return ERR
    vals = [mp.mpf(z) for z in (G, h, V) if z is not None]
    if any(z <= 0 for z in vals):
        return ERR
    if V is None:
        G, h = mp.mpf(G), mp.mpf(h)
        V = G * h / 3
    elif h is None:
        G, V = mp.mpf(G), mp.mpf(V)
        h = 3 * V / G
    else:
        h, V = mp.mpf(h), mp.mpf(V)
        G = 3 * V / h
    return {"G": G, "h": h, "V": V}


def quadpyramide(a, h):
    """regular square pyramid, base edge a, height h."""
    a, h = mp.mpf(a), mp.mpf(h)
    if a <= 0 or h <= 0:
        return ERR
    G = a ** 2
    V = G * h / 3
    hs = mp.sqrt(h ** 2 + (a / 2) ** 2)          # Seitenhoehe (Hoehe der Seitendreiecke)
    M = 4 * (a * hs / 2)                         # vier Seitendreiecke
    O = G + M                                    # O = G + M
    s = mp.sqrt(h ** 2 + a ** 2 / 2)             # Seitenkante (halbe Diagonale a/sqrt2)
    return {"G": G, "V": V, "hs": hs, "M": M, "O": O, "s": s}


def kegel(r=None, h=None, V=None):
    if [r, h, V].count(None) != 1:
        return ERR
    vals = [mp.mpf(z) for z in (r, h, V) if z is not None]
    if any(z <= 0 for z in vals):
        return ERR
    if V is None:
        r, h = mp.mpf(r), mp.mpf(h)
        V = PI * r ** 2 * h / 3
    elif h is None:
        r, V = mp.mpf(r), mp.mpf(V)
        h = 3 * V / (PI * r ** 2)
    else:
        h, V = mp.mpf(h), mp.mpf(V)
        r = mp.sqrt(3 * V / (PI * h))
    s = mp.sqrt(h ** 2 + r ** 2)
    M = PI * r * s
    O = PI * r ** 2 + PI * r * s
    return {"r": r, "h": h, "s": s, "V": V, "M": M, "O": O}


def kugel(r=None, V=None, O=None):
    if [r, V, O].count(None) != 2:
        return ERR
    if r is not None:
        r = mp.mpf(r)
        if r <= 0:
            return ERR
    elif V is not None:
        V = mp.mpf(V)
        if V <= 0:
            return ERR
        r = mp.cbrt(3 * V / (4 * PI))
    else:
        O = mp.mpf(O)
        if O <= 0:
            return ERR
        r = mp.sqrt(O / (4 * PI))
    return {"r": r, "d": 2 * r, "V": 4 * PI * r ** 3 / 3, "O": 4 * PI * r ** 2}


# ----------------------------------------------------------------------------- angle conversion

def gradzurad(w):
    return mp.mpf(w) * PI / 180


def radzugrad(w):
    return mp.mpf(w) * 180 / PI


_UNIT_FULL = {"grad": mp.mpf(360), "rad": 2 * PI, "gon": mp.mpf(400)}


def winkelumr(w, von, nach):
    if von not in _UNIT_FULL or nach not in _UNIT_FULL:
        return ERR
    return mp.mpf(w) * _UNIT_FULL[nach] / _UNIT_FULL[von]


def sinwinkel(s):
    """both angles in [0 deg, 180 deg] with sin = s.  Only 0 <= s <= 1 has such angles."""
    s = mp.mpf(s)
    if s < 0 or s > 1:
        return ERR
    b1 = mp.degrees(mp.asin(s))
    if s == 1:
        return [b1]            # both angles coincide (90 deg)
    return [b1, 180 - b1]


# ----------------------------------------------------------------------------- sine function

def sinusfkt(A, om, ph):
    """form y = A sin(omega t + phi)."""
    A, om, ph = mp.mpf(A), mp.mpf(om), mp.mpf(ph)
    if A <= 0 or om <= 0:
        return ERR
    T = 2 * PI / om
    return {"A": A, "om": om, "ph": ph, "T": T, "f": 1 / T, "t0": -ph / om}


def schwingung(A, om, p0):
    """shifted form y = A sin(omega (x + phi0))."""
    A, om, p0 = mp.mpf(A), mp.mpf(om), mp.mpf(p0)
    if A <= 0 or om <= 0:
        return ERR
    T = 2 * PI / om
    return {"A": A, "om": om, "p0": p0, "T": T, "f": om / (2 * PI), "shift": -p0, "ph": om * p0}


def kreisfrequenz(om=None, T=None, f=None):
    if [om, T, f].count(None) != 2:
        return ERR
    if om is not None:
        om = mp.mpf(om)
        if om <= 0:
            return ERR
        f = om / (2 * PI)
    elif T is not None:
        T = mp.mpf(T)
        if T <= 0:
            return ERR
        f = 1 / T
    else:
        f = mp.mpf(f)
        if f <= 0:
            return ERR
    return {"om": 2 * PI * f, "T": 1 / f, "f": f}


def sincos(C1, C2, om):
    C1, C2, om = mp.mpf(C1), mp.mpf(C2), mp.mpf(om)
    if om <= 0:
        return ERR
    if C1 == 0 and C2 == 0:
        return ERR
    A = mp.sqrt(C1 ** 2 + C2 ** 2)
    wp = mp.atan2(C2, C1)          # in (-pi, pi]
    return {"A": A, "wp": wp, "p0": wp / om}


def sincosrueck(A, om, p0):
    A, om, p0 = mp.mpf(A), mp.mpf(om), mp.mpf(p0)
    return {"C1": A * mp.cos(om * p0), "C2": A * mp.sin(om * p0)}


# ----------------------------------------------------------------------------- rotation

def rotation(r, om):
    r, om = mp.mpf(r), mp.mpf(om)
    if r < 0 or om < 0:
        return ERR
    return {"v": r * om, "a": r * om ** 2}


def upmzuomega(n):
    return mp.mpf(n) * PI / 30


def omegazuupm(om):
    return mp.mpf(om) * 30 / PI


def rzb(r=None, om=None, z=None):
    if [r, om, z].count(None) != 1:
        return ERR
    if z is None:
        r, om = mp.mpf(r), mp.mpf(om)
        if r <= 0 or om <= 0:
            return ERR
        z = om ** 2 * r / G_ERDE
    elif om is None:
        r, z = mp.mpf(r), mp.mpf(z)
        if r <= 0 or z <= 0:
            return ERR
        om = mp.sqrt(z * G_ERDE / r)
    else:
        om, z = mp.mpf(om), mp.mpf(z)
        if om <= 0 or z <= 0:
            return ERR
        r = z * G_ERDE / om ** 2
    return {"r": r, "om": om, "RZB": z}


def zentrifuge(dr, d, eta, r, om):
    dr, d, eta, r, om = (mp.mpf(z) for z in (dr, d, eta, r, om))
    if eta <= 0 or d <= 0 or r < 0 or om < 0:
        return ERR
    a = r * om ** 2
    v = dr * d ** 2 / (18 * eta) * a
    vg = dr * d ** 2 / (18 * eta) * G_ERDE
    return {"v": v, "a": a, "RZB": a / G_ERDE, "vg": vg}


# ----------------------------------------------------------------------------- polar coordinates

def polarzukart(r, ph):
    r, ph = mp.mpf(r), mp.mpf(ph)
    if r < 0:
        return ERR
    return {"x": r * mp.cos(ph), "y": r * mp.sin(ph)}


def kartzupolar(xk, yk):
    xk, yk = mp.mpf(xk), mp.mpf(yk)
    if xk == 0 and yk == 0:
        return ERR
    r = mp.sqrt(xk ** 2 + yk ** 2)
    ph = mp.atan2(yk, xk)            # (-pi, pi]
    return {"r": r, "ph": ph, "phdeg": mp.degrees(ph)}


# ----------------------------------------------------------------------------- inclined plane

def schiefeebene(m, st):
    m, st = mp.mpf(m), mp.mpf(st)
    if m <= 0 or st < 0:
        return ERR
    delta = mp.atan(st / 100)
    Fg = m * G_ERDE
    return {"delta": mp.degrees(delta), "Fg": Fg, "FH": Fg * mp.sin(delta), "FN": Fg * mp.cos(delta)}


# =============================================================================== vector generation
#
# Each spec: (fn, [calculator argument texts; "x" = unknown], source, extra).  The argument texts are
# evaluated with mpmath (numbers exact, pi, sqrt, ^) and passed to the reference function above.
# The expected values come ONLY from the reference functions.

LABELS = {
    "prisma": {"V": "Volumen V", "M": "Mantel M", "O": "Oberfläche O"},
    "zylinder": {"r": "Radius r", "h": "Höhe h", "V": "Volumen V", "M": "Mantel M", "O": "Oberfläche O"},
    "quader": {"a": "Kante a", "b": "Kante b", "c": "Kante c", "V": "Volumen V", "O": "Oberfläche O",
               "D": "Raumdiagonale"},
    "wuerfel": {"a": "Kante a", "V": "Volumen V", "O": "Oberfläche O", "D": "Raumdiagonale"},
    "pyramide": {"G": "Grundfläche G", "h": "Höhe h", "V": "Volumen V"},
    "quadpyramide": {"G": "Grundfläche G", "V": "Volumen V", "hs": "Seitenhöhe ha", "M": "Mantel M",
                     "O": "Oberfläche O", "s": "Seitenkante s"},
    "kegel": {"r": "Radius r", "h": "Höhe h", "s": "Mantellinie s", "V": "Volumen V", "M": "Mantel M",
              "O": "Oberfläche O"},
    "kugel": {"r": "Radius r", "d": "Durchmesser d", "V": "Volumen V", "O": "Oberfläche O"},
    "sinusfkt": {"A": "Amplitude A", "om": "Kreisfrequenz ω", "ph": "Nullphase φ", "T": "Periodendauer T",
                 "f": "Frequenz f", "t0": "Nullstelle t0"},
    "schwingung": {"A": "Amplitude A", "om": "Kreisfrequenz ω", "p0": "Nullphase φ0", "T": "Periodendauer T",
                   "f": "Frequenz f", "shift": "Verschiebung -φ0", "ph": "Phase φ=ω·φ0"},
    "kreisfrequenz": {"om": "Kreisfrequenz ω", "T": "Periodendauer T", "f": "Frequenz f"},
    "sincos": {"A": "Amplitude A", "wp": "Phase φ=ω·φ0", "p0": "Nullphase φ0"},
    "sincosrueck": {"C1": "C1", "C2": "C2"},
    "rotation": {"v": "Geschw. v (m/s)", "a": "Beschl. a (m/s²)"},
    "rzb": {"r": "r (m)", "om": "ω (1/s)", "RZB": "RZB"},
    "zentrifuge": {"v": "v Zentrifuge", "a": "Beschl. a (m/s²)", "RZB": "RZB", "vg": "v Schwerefeld"},
    "polarzukart": {"x": "x", "y": "y"},
    "kartzupolar": {"r": "r", "ph": "φ (rad)", "phdeg": "φ (°)"},
    "schiefeebene": {"delta": "Winkel δ (°)", "Fg": "Gewichtskraft Fg", "FH": "Hangabtrieb F",
                     "FN": "Normalkraft FN"},
}

FUNCS = {name: globals()[name] for name in [
    "prisma", "zylinder", "quader", "wuerfel", "pyramide", "quadpyramide", "kegel", "kugel",
    "gradzurad", "radzugrad", "winkelumr", "sinwinkel", "sinusfkt", "schwingung", "kreisfrequenz",
    "sincos", "sincosrueck", "rotation", "upmzuomega", "omegazuupm", "rzb", "zentrifuge",
    "polarzukart", "kartzupolar", "schiefeebene"]}




def argval(text):
    """value of a calculator argument text (numbers exact) with mpmath; 'x' -> None; '"..."' -> str."""
    t = text.strip()
    if t == "x":
        return None
    if t.startswith('"'):
        return t.strip('"')
    py = re.sub(r"(?<![\w.])(\d+(?:\.\d*)?)", r"mp.mpf('\1')", t)
    py = py.replace("^", "**").replace("pi", "mp.pi").replace("sqrt(", "mp.sqrt(")
    py = py.replace("sin(", "mp.sin(").replace("°", "*mp.pi/180")   # degree sign = deg -> rad
    return eval(py, {"mp": mp})


def _tol(v):
    v = abs(_f(v))
    if v < 1e-12:
        return "abs 1e-12"
    return "rel 1e-9"


def make_vector(fn, args, source, unit_labels=True, equals=None, only=None, prefix="", xval=None):
    """prefix: entry-line text before the call (e.g. "x:=5:"); xval: the value x then holds."""
    call = f"{prefix}{fn}({','.join(args)})"
    vals = [(mp.mpf(xval) if (a.strip() == "x" and xval is not None) else argval(a)) for a in args]
    res = FUNCS[fn](*vals)
    checks = []
    if res == ERR:
        checks.append({"startswith": "Fehler"})
    elif isinstance(res, dict):
        for key, lab in LABELS[fn].items():
            if only and key not in only:
                continue
            checks.append({"label": lab, "value": _f(res[key]), "tol": _tol(res[key])})
    elif isinstance(res, list):
        checks.append({"list": [_f(v) for v in res], "tol": "rel 1e-9" if min(abs(_f(v)) for v in res) > 0
                       else "abs 1e-9"})
    else:
        checks.append({"value": _f(res), "tol": _tol(res)})
    if equals:
        for lab, ex in equals:
            if lab is None:
                checks.append({"equals": ex, "at": {}})
            else:
                checks.append({"label": lab, "equals": ex, "at": {}})
    return {"fn": fn, "call": call, "source": "verify: " + source, "checks": checks}


def specs():
    S = []
    add = lambda fn, args, src, **kw: S.append((fn, args, src, kw))
    rnd = random.Random(20261202)

    def rv(lo, hi, nd=3):
        return f"{round(rnd.uniform(lo, hi), nd)}"

    # ------------------------------------------------------------------ prisma
    add("prisma", ["12", "16", "5"], "Lehrbuch: Prisma")
    add("prisma", ["6", "12", "10"], "Lehrbuch: Prisma mit 3-4-5-Dreieck als Grundfläche")
    add("prisma", ["9*pi", "6*pi", "5"], "Lehrbuch: Prisma = Zylinder r=3 h=5 (exakt)",
        equals=[("Oberfläche O", "48*pi")])
    add("prisma", ["25*sqrt(3)/4", "15", "2.5"], "Lehrbuch: regelmäßiges Dreiecksprisma a=5 (gemischt exakt/dezimal)")
    for _ in range(2):
        add("prisma", [rv(0.5, 500), rv(2, 100), rv(0.1, 50)], "Zufallswerte (Seed 20261202)")
    add("prisma", ["10^6", "4000", "1000"], "große Werte")
    add("prisma", ["12", "16", "0"], "Fehler: h = 0")
    add("prisma", ["-12", "16", "5"], "Fehler: G negativ")
    # ------------------------------------------------------------------ zylinder (every x-position)
    add("zylinder", ["3", "5", "x"], "Lehrbuch: Drehzylinder", equals=[("Volumen V", "45*pi"),
                                                                            ("Oberfläche O", "48*pi")])
    add("zylinder", ["2.5", "8", "x"], "Lehrbuch: Drehzylinder dezimal")
    add("zylinder", ["5", "x", "1000"], "Lehrbuch: Umkehrung h aus V")
    add("zylinder", ["x", "5", "45*pi"], "Lehrbuch: Umkehrung r aus V")
    add("zylinder", ["x", "12.5", "500"], "Lehrbuch: Umkehrung r aus V dezimal")
    add("zylinder", [rv(0.1, 20), rv(0.1, 20), "x"], "Zufallswerte (Seed 20261202)")
    add("zylinder", ["x", "x", "10"], "Fehler: zwei x")
    add("zylinder", ["3", "5", "7"], "Fehler: kein x")
    add("zylinder", ["3", "-5", "x"], "Fehler: negative Höhe")
    add("zylinder", ["0", "5", "x"], "Fehler: r = 0")
    # ------------------------------------------------------------------ quader
    add("quader", ["2", "3", "4", "x"], "Lehrbuch: Quader", equals=[("Raumdiagonale", "sqrt(29)")])
    add("quader", ["1.5", "2.5", "4", "x"], "Lehrbuch: Quader dezimal")
    add("quader", ["x", "3", "4", "24"], "Lehrbuch: Quader: a aus V")
    add("quader", ["2", "x", "4", "24"], "Lehrbuch: Quader: b aus V")
    add("quader", ["2", "3", "x", "24"], "Lehrbuch: Quader: c aus V")
    add("quader", ["1", "1", "1", "x"], "Einheitswürfel als Quader (Raumdiagonale sqrt(3), Lehrbuch)")
    add("quader", [rv(0.1, 30), rv(0.1, 30), "x", rv(1, 1000)], "Zufallswerte (Seed 20261202)")
    add("quader", ["2", "3", "4", "24"], "Fehler: kein x")
    add("quader", ["x", "x", "4", "24"], "Fehler: zwei x")
    add("quader", ["2", "3", "x", "-24"], "Fehler: negatives Volumen")
    # ------------------------------------------------------------------ wuerfel (each known position)
    add("wuerfel", ["3", "x", "x"], "Lehrbuch: Würfel", equals=[("Raumdiagonale", "3*sqrt(3)")])
    add("wuerfel", ["2.5", "x", "x"], "Lehrbuch: Würfel dezimal")
    add("wuerfel", ["x", "200", "x"], "Lehrbuch: Würfel: Kante aus Volumen")
    add("wuerfel", ["x", "x", "54"], "Lehrbuch: Würfel: Kante aus Oberfläche")
    add("wuerfel", ["1", "x", "x"], "Lehrbuch: Würfel Kante 1, Raumdiagonale sqrt(3)",
        equals=[("Raumdiagonale", "sqrt(3)")])
    add("wuerfel", ["x", "0.001", "x"], "kleines Volumen 1 cm³ = 0.001 dm³")
    add("wuerfel", ["x", "x", "x"], "Fehler: nichts gegeben")
    add("wuerfel", ["3", "27", "x"], "Fehler: zwei Größen gegeben")
    add("wuerfel", ["x", "-8", "x"], "Fehler: negatives Volumen")
    # ------------------------------------------------------------------ pyramide
    add("pyramide", ["36", "4", "x"], "Lehrbuch: Pyramide")
    add("pyramide", ["x", "4", "48"], "Lehrbuch: Pyramide: G aus V")
    add("pyramide", ["36", "x", "48"], "Lehrbuch: Pyramide: h aus V")
    add("pyramide", ["12.5", "7.2", "x"], "Lehrbuch: Pyramide dezimal")
    add("pyramide", [rv(1, 100), "x", rv(1, 500)], "Zufallswerte (Seed 20261202)")
    add("pyramide", ["36", "4", "48"], "Fehler: kein x")
    add("pyramide", ["0", "4", "x"], "Fehler: G = 0")
    # ------------------------------------------------------------------ quadpyramide
    add("quadpyramide", ["6", "4"], "Lehrbuch: quadratische Pyramide",
        equals=[("Seitenkante s", "sqrt(34)")])
    add("quadpyramide", ["2.5", "3"], "dezimal")
    add("quadpyramide", ["230", "146"], "Cheops-Pyramide (gerundete Maße)")
    add("quadpyramide", ["1", "sqrt(2)/2"], "halbes Oktaeder (Seitenkante = a = 1)", equals=[("Seitenkante s", "1")])
    add("quadpyramide", ["0", "3"], "Fehler: a = 0")
    add("quadpyramide", ["6", "-4"], "Fehler: h negativ")
    # ------------------------------------------------------------------ kegel
    add("kegel", ["3", "4", "x"], "Lehrbuch: Drehkegel", equals=[("Oberfläche O", "24*pi")])
    add("kegel", ["5", "12", "x"], "Lehrbuch: Drehkegel")
    add("kegel", ["2", "7", "x"], "Lehrbuch: Drehkegel")
    add("kegel", ["6", "8", "x"], "Lehrbuch: Drehkegel r=6, s=10 -> h=8")
    add("kegel", ["x", "4", "12*pi"], "Lehrbuch: Drehkegel: r aus V")
    add("kegel", ["3", "x", "12*pi"], "Lehrbuch: Drehkegel: h aus V")
    add("kegel", ["x", "2.4", "50"], "dezimal: r aus V")
    add("kegel", ["x", "x", "50"], "Fehler: zwei x")
    add("kegel", ["-3", "4", "x"], "Fehler: negativer Radius")
    # ------------------------------------------------------------------ kugel
    add("kugel", ["3", "x", "x"], "Lehrbuch: Kugel", equals=[("Volumen V", "36*pi")])
    add("kugel", ["1", "x", "x"], "Lehrbuch: Kugel")
    add("kugel", ["6.371", "x", "x"], "Lehrbuch: Kugel")
    add("kugel", ["x", "1000", "x"], "Lehrbuch: Kugel: r aus V")
    add("kugel", ["x", "x", "100"], "Lehrbuch: Kugel: r aus O")
    add("kugel", ["x", "x", "36*pi"], "Lehrbuch: Kugel: r aus O exakt", equals=[("Radius r", "3")])
    add("kugel", ["x", "x", "x"], "Fehler: nichts gegeben")
    add("kugel", ["0", "x", "x"], "Fehler: r = 0")
    # ------------------------------------------------------------------ gradzurad / radzugrad
    for w in ["180", "45", "30", "270", "1", "22.5", "-90", "400"]:
        add("gradzurad", [w], "Lehrbuch: Gradmaß -> Bogenmaß")
    add("gradzurad", ["60"], "Lehrbuch: 60° -> Bogenlänge pi/3", equals=[(None, "pi/3")])
    add("gradzurad", ["0"], "Randfall 0")
    for w in ["pi/3", "1", "2.5", "2*pi", "5*pi/6", "-pi/4"]:
        add("radzugrad", [w], "Lehrbuch: Bogenmaß -> Gradmaß; (1 rad = 57.2958°)")
    add("radzugrad", ["0"], "Randfall 0")
    add("radzugrad", ["100*pi"], "großer Winkel")
    # ------------------------------------------------------------------ winkelumr
    add("winkelumr", ["100", '"gon"', '"grad"'], "Lehrbuch: 100 gon = 90°")
    add("winkelumr", ["100", '"gon"', '"rad"'], "Lehrbuch: 100 gon = pi/2", equals=[(None, "pi/2")])
    add("winkelumr", ["45", '"grad"', '"gon"'], "Lehrbuch: 45° = 50 gon")
    add("winkelumr", ["1", '"grad"', '"rad"'], "Lehrbuch: 1° = pi/180")
    add("winkelumr", ["1", '"rad"', '"grad"'], "Lehrbuch: 1 rad = 57.2958°")
    add("winkelumr", ["1.5", '"rad"', '"gon"'], "rad -> gon dezimal")
    add("winkelumr", ["-30", '"grad"', '"grad"'], "gleiche Einheit, negativ")
    add("winkelumr", ["45", '"grad"', '"bogen"'], "Fehler: unbekannte Einheit")
    # ------------------------------------------------------------------ sinwinkel
    add("sinwinkel", ["1/2"], "Lehrbuch: sin = 1/2 -> 30°, 150°")
    add("sinwinkel", ["0.6"], "sin(alpha) = 0.6 -> 36.87°, 143.13°")
    add("sinwinkel", ["5/7"], "/ a=7, b=10, alpha=30° -> sin(beta) = 5/7 (zwei Lösungen)")
    add("sinwinkel", ["5/12"], "a=12, b=10, alpha=30° -> sin(beta) = 5/12")
    sb = mp.mpf(109) * mp.sin(mp.radians(mp.mpf("47.4"))) / 133
    add("sinwinkel", [mp.nstr(sb, 15)], "Lehrbuch: sin(beta) = 109*sin(47.4°)/133 -> beta = 37.10°")
    add("sinwinkel", ["1"], "Grenzfall sin = 1 -> 90°")
    add("sinwinkel", ["0"], "Randfall sin = 0")
    add("sinwinkel", ["sqrt(3)/2"], "exakt 60°, 120°")
    add("sinwinkel", ["-0.5"], "Fehler: negativer Sinus (kein Winkel in [0°,180°])")
    add("sinwinkel", ["1.25"], "Fehler: sin(beta) = 1.25 > 1")
    # ------------------------------------------------------------------ sinusfkt
    add("sinusfkt", ["3", "2", "pi/4"], "Lehrbuch: allgemeine Sinusfunktion",
        equals=[("Nullstelle t0", "-pi/8")])
    add("sinusfkt", ["230*sqrt(2)", "100*pi", "-pi/3"], "Lehrbuch: Netzspannung 50 Hz",
        equals=[("Nullstelle t0", "1/300")])
    add("sinusfkt", ["1", "4*pi", "pi/5"], "Lehrbuch: T = 0.5, t0 = -0.05")
    add("sinusfkt", ["2.5", "0.8", "-1.2"], "dezimal")
    add("sinusfkt", ["5", "1", "0"], "Randfall phi = 0 (t0 = 0)")
    add("sinusfkt", ["3", "0", "1"], "Fehler: omega = 0")
    add("sinusfkt", ["0", "2", "1"], "Fehler: A = 0")
    # ------------------------------------------------------------------ schwingung
    add("schwingung", ["1.5", "1", "3*pi/4"], "Lehrbuch: y = 1.5 sin(x + 3pi/4)")
    add("schwingung", ["4", "1/4", "pi"], "Lehrbuch: A=4, omega=1/4, phi0=pi",
        equals=[("Periodendauer T", "8*pi"), ("Phase φ=ω·φ0", "pi/4")])
    add("schwingung", ["2", "3", "pi/6"], "Lehrbuch: A=2, omega=3, phi0=pi/6",
        equals=[("Phase φ=ω·φ0", "pi/2")])
    add("schwingung", ["1.5", "2", "0.25"], "Lehrbuch: eigener Fall")
    add("schwingung", ["0.75", "100*pi", "-0.001"], "dezimal, negative Verschiebung")
    add("schwingung", ["1", "-2", "0"], "Fehler: omega negativ")
    add("schwingung", ["-1", "2", "0"], "Fehler: A negativ")
    # ------------------------------------------------------------------ kreisfrequenz (each known)
    add("kreisfrequenz", ["x", "x", "50"], "Lehrbuch: f = 50 Hz -> omega = 100 pi, T = 0.02",
        equals=[("Kreisfrequenz ω", "100*pi")])
    add("kreisfrequenz", ["1/4", "x", "x"], "Lehrbuch: omega = 1/4 -> T = 8 pi", equals=[("Periodendauer T", "8*pi")])
    add("kreisfrequenz", ["x", "8*pi", "x"], "Lehrbuch: T = 8 pi -> omega = 1/4")
    add("kreisfrequenz", ["x", "2*pi/3", "x"], "Lehrbuch: T = 2pi/3 -> omega = 3")
    add("kreisfrequenz", ["x", "0.5", "x"], "Lehrbuch: T = 0.5 -> omega = 4 pi, f = 2")
    add("kreisfrequenz", ["2.5", "x", "x"], "dezimal")
    add("kreisfrequenz", ["x", "x", "0"], "Fehler: f = 0")
    add("kreisfrequenz", ["1", "2", "x"], "Fehler: zwei Größen gegeben")
    add("kreisfrequenz", ["x", "-0.02", "x"], "Fehler: negative Periodendauer")
    # ------------------------------------------------------------------ sincos
    add("sincos", ["3", "4", "2"], "Lehrbuch: eigener Fall")
    add("sincos", ["-1", "1", "1"], "Lehrbuch: Quadrant: omega phi0 = 3 pi/4",
        equals=[("Phase φ=ω·φ0", "3*pi/4")])
    add("sincos", ["0", "2", "3"], "Lehrbuch: Rückweg zu sincosrueck(2,3,pi/6): phi0 = pi/6",
        equals=[("Nullphase φ0", "pi/6")])
    add("sincos", ["-3", "-4", "2"], "3. Quadrant: Phase zwischen -pi und -pi/2")
    add("sincos", ["-3", "0", "2"], "Randfall Phase = pi")
    add("sincos", ["0", "-2", "1"], "Randfall Phase = -pi/2")
    add("sincos", ["2.5", "-1.5", "0.5"], "dezimal, 4. Quadrant")
    add("sincos", ["1", "sqrt(3)", "2"], "exakt pi/3", equals=[("Phase φ=ω·φ0", "pi/3")])
    add("sincos", ["0", "0", "1"], "Fehler: C1 = C2 = 0")
    add("sincos", ["3", "4", "0"], "Fehler: omega = 0")
    # ------------------------------------------------------------------ sincosrueck
    add("sincosrueck", ["2", "3", "pi/6"], "Lehrbuch: C1 = 0, C2 = 2")
    add("sincosrueck", ["5", "2", "0.4636476090008061"], "Lehrbuch: Rückweg von sincos(3,4,2)")
    add("sincosrueck", ["4", "1/4", "pi"], "Lehrbuch: als C1 sin + C2 cos",
        equals=[("C1", "2*sqrt(2)")])
    add("sincosrueck", ["2", "3", "pi/6"], "Lehrbuch: 2 sin(3(x+pi/6)) = 2 cos(3x)")
    add("sincosrueck", ["1.5", "1", "3*pi/4"], "Lehrbuch")
    add("sincosrueck", ["2", "1", "-pi/12"], "negativer Winkel")
    add("sincosrueck", ["2", "3", "0.5"], "dezimal")
    add("sincosrueck", ["3", "1", "0"], "Randfall phi0 = 0")
    # ------------------------------------------------------------------ rotation
    add("rotation", ["0.1", "100*pi"], "Lehrbuch: r = 0.1 m, 3000 UpM")
    add("rotation", ["2", "3"], "exakt")
    add("rotation", ["0.25", "50"], "dezimal")
    add("rotation", ["0", "5"], "Randfall r = 0")
    add("rotation", ["-1", "2"], "Fehler: r negativ")
    # ------------------------------------------------------------------ upmzuomega / omegazuupm
    add("upmzuomega", ["3000"], "Lehrbuch: 3000 UpM = 100 pi 1/s", equals=[(None, "100*pi")])
    add("upmzuomega", ["1"], "Lehrbuch: 1 UpM = pi/30")
    add("upmzuomega", ["60"], "Lehrbuch: 1 U/s = 60 UpM = 2 pi")
    add("upmzuomega", ["10574.525582610077"], "Lehrbuch: Umkehr RZB")
    add("upmzuomega", ["0"], "Randfall 0")
    add("omegazuupm", ["100*pi"], "Lehrbuch: 100 pi 1/s = 3000 UpM")
    add("omegazuupm", ["1107.361729517505"], "Lehrbuch: omega -> UpM")
    add("omegazuupm", ["2*pi"], "1 U/s")
    add("omegazuupm", ["2.5"], "dezimal")
    add("omegazuupm", ["0"], "Randfall 0")
    # ------------------------------------------------------------------ rzb (every x-position)
    add("rzb", ["0.1", "100*pi", "x"], "Lehrbuch: RZB: r = 0.1 m, 3000 UpM")
    add("rzb", ["0.08", "x", "10000"], "Lehrbuch: Umkehr: omega für RZB 10000")
    add("rzb", ["x", "100*pi", "1006.0758818643587"], "Lehrbuch: r aus RZB")
    add("rzb", ["x", "500", "2000"], "r aus RZB, eigener Fall")
    add("rzb", ["0.15", "x", "5000"], "omega aus RZB, eigener Fall")
    add("rzb", ["0.1", "x", "x"], "Fehler: zwei x")
    add("rzb", ["0", "100", "x"], "Fehler: r = 0")
    # ------------------------------------------------------------------ zentrifuge
    add("zentrifuge", ["50", "10^(-6)", "10^(-3)", "0.1", "100*pi"], "Lehrbuch")
    add("zentrifuge", ["50", "0.000001", "0.001", "0.1", "100*pi"], "Lehrbuch: dezimal eingegeben")
    add("zentrifuge", ["1050", "2*10^(-5)", "0.0018", "0.12", "4000*pi/30"], "eigener Fall, 4000 UpM")
    add("zentrifuge", ["-30", "10^(-6)", "10^(-3)", "0.1", "200"], "negatives Δρ (Teilchen steigen auf)")
    add("zentrifuge", ["50", "10^(-6)", "0", "0.1", "100"], "Fehler: eta = 0")
    add("zentrifuge", ["50", "10^(-6)", "10^(-3)", "-0.1", "100"], "Fehler: r negativ")
    # ------------------------------------------------------------------ polarzukart
    add("polarzukart", ["2", "-pi/6"], "Lehrbuch: A(2, -pi/6) -> (sqrt3, -1)",
        equals=[("x", "sqrt(3)")])
    add("polarzukart", ["sqrt(18)", "3*pi/4"], "Lehrbuch: B(sqrt18, 3pi/4) -> (-3, 3)",
        equals=[("x", "-3")])
    add("polarzukart", ["3", "pi/2"], "Lehrbuch: C(3, pi/2) -> (0, 3)")
    add("polarzukart", ["5", "0.9272952180016122"], "Probe: (5, arctan(4/3)) -> (3, 4)")
    add("polarzukart", ["2", "1"], "1 rad (kein Vielfaches von pi)")
    add("polarzukart", ["2.5", "-2.0344439357957027"], "Probe: skaliert")
    add("polarzukart", ["4", "7*pi/6"], "3. Quadrant exakt")
    add("polarzukart", ["0", "1"], "Randfall r = 0")
    add("polarzukart", ["-2", "1"], "Fehler: r negativ")
    # ------------------------------------------------------------------ kartzupolar
    add("kartzupolar", ["3", "4"], "Lehrbuch: U(3,4) -> r = 5, phi = 53.13°")
    add("kartzupolar", ["-4", "-8"], "Lehrbuch: V(-4,-8) -> r = 4 sqrt5, phi = -116.57°",
        equals=[("r", "4*sqrt(5)")])
    add("kartzupolar", ["-3.2", "0"], "Lehrbuch: T(-3.2|0) -> r = 3.2, phi = pi")
    add("kartzupolar", ["sqrt(3)", "-1"], "Probe", equals=[("φ (rad)", "-pi/6")])
    add("kartzupolar", ["-3", "3"], "Probe", equals=[("φ (rad)", "3*pi/4")])
    add("kartzupolar", ["0", "3"], "Probe")
    add("kartzupolar", ["0", "-2"], "x = 0, y < 0")
    add("kartzupolar", ["-1", "-1"], "3. Quadrant exakt")
    add("kartzupolar", ["-2.5", "0.001"], "knapp über der negativen x-Achse")
    add("kartzupolar", ["-2.5", "-0.001"], "knapp unter der negativen x-Achse")
    add("kartzupolar", ["0", "0"], "Fehler: Ursprung")
    # ------------------------------------------------------------------ schiefeebene
    add("schiefeebene", ["800", "17"], "Lehrbuch: m = 800 kg, 17 %")
    add("schiefeebene", ["1200", "100"], "Steigung 100 % = 45°")
    add("schiefeebene", ["50", "0"], "Randfall Steigung 0")
    add("schiefeebene", ["2.5", "8.5"], "dezimal")
    add("schiefeebene", ["1000", "300"], "sehr steil (300 %)")
    add("schiefeebene", ["0", "17"], "Fehler: Masse 0")
    add("schiefeebene", ["800", "-5"], "Fehler: Steigung negativ")
    # ------------------------------------------------------------------ extra regression cases
    for fn, args in [("quader", ["2", "3", "4", "x"]), ("kegel", ["3", "4", "x"]), ("pyramide", ["36", "4", "x"]),
                     ("wuerfel", ["3", "x", "x"]), ("kreisfrequenz", ["x", "x", "50"]),
                     ("rzb", ["0.1", "100*pi", "x"])]:
        add(fn, args, "Fehler: x hat schon einen Wert (x:=5)", prefix="x:=5:", xval=5)
    add("sinwinkel", ["109*sin(47.4°)/133"], "Lehrbuch: mit °-Zeichen (modusunabhängig)")
    add("polarzukart", ["2", "25*pi/6"], "Winkel über 2 pi (exakt)")
    add("sincosrueck", ["2", "1", "25*pi/6"], "Winkel über 2 pi (exakt)")
    add("kartzupolar", ["10^6", "-10^6"], "große Koordinaten")
    add("kreisfrequenz", ["x", "x", "50."], "dezimal eingegeben (Punkt)")
    add("gradzurad", ["10^6"], "großer Winkel")
    return S


def build():
    vecs = [make_vector(fn, args, src, **kw) for fn, args, src, kw in specs()]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors", "p04_koerper_trig.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return vecs


def crosscheck():
    """Compare the reference with independently hand-calculated textbook results."""
    def close(a, b, rel=1e-12):
        return abs(_f(a) - b) <= rel * max(1.0, abs(b))
    assert close(kegel(6, 8, None)["O"], 301.59289474462014)                      # cone r=6, h=8
    assert close(kugel(None, 1000, None)["r"], 6.203504908994)                    # sphere with V = 1000
    assert close(wuerfel(None, 200, None)["O"], 205.19711360120363)               # cube with V = 200
    assert close(quadpyramide(6, 4)["M"], 60) and close(quadpyramide(6, 4)["O"], 96)   # square pyramid a=6, h=4
    assert close(sinusfkt(1, 4 * PI, PI / 5)["t0"], -0.05)                         # T = 0.5, t0 = -0.05
    assert close(sinwinkel(mp.mpf(5) / 7)[1], 134.41530859719296)                  # ambiguous SSW case
    assert close(degrees_of_methan(), 109.47122063449069)                          # bond angle of methane (109.47°)
    assert close(zentrifuge(50, mp.mpf("1e-6"), mp.mpf("1e-3"), mp.mpf("0.1"), upmzuomega(3000))["v"],
                 2.7415567780803772e-05)                                         # sedimentation speed
    assert close(rzb(mp.mpf("0.08"), None, 10000)["om"], 1107.361729517505)        # inverse RCF
    assert close(omegazuupm(rzb(mp.mpf("0.08"), None, 10000)["om"]), 10574.525582610077)
    assert close(schiefeebene(800, 17)["FH"], 1315.2894363930036)                  # inclined plane, force
    assert close(schiefeebene(800, 17)["delta"], 9.648045316098157)                # inclined plane, angle
    assert close(kartzupolar(-4, -8)["ph"], -2.0344439357957027)                   # 3rd quadrant
    assert close(kartzupolar(-4, -8)["phdeg"], -116.56505117707799)
    assert close(polarzukart(mp.sqrt(18), 3 * PI / 4)["x"], -3)                    # 2nd quadrant
    assert close(sincos(-1, 1, 1)["wp"], 2.356194490192345)                        # 2nd quadrant
    assert close(schwingung(4, mp.mpf(1) / 4, PI)["T"], 25.132741228718345)        # T = 2 pi / omega


def degrees_of_methan():
    return mp.degrees(mp.acos(mp.mpf(-1) / 3))


if __name__ == "__main__":
    crosscheck()
    v = build()
    from collections import Counter
    print(len(v), "vectors", dict(Counter(x["fn"] for x in v)))
