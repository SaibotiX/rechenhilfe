"""Independent reference implementation for package p10 (statistik).

Written from the textbook formulas (descriptive statistics, linear regression, method of least
squares, logarithmic scales with exponential and power regression), independently of
p10_statistik_expected.py.  All mathematics is done with mpmath at 50 digits (inputs are parsed
exactly with sympy) and converted to float at the end.

Running this file writes tests/vectors/p10_statistik.verify.json (fixed random seed).

Formulas:
  statistics  h_i = H_i/n ;  xq = 1/n * Sum x_i  (= 1/n * Sum x_i*H_i) ;  x_geo = n-th root(x_1*...*x_n), x_i > 0
              Median: x_((n+1)/2) for n odd, (x_(n/2) + x_(n/2+1))/2 for n even (sorted list)
              Quartile q1 (q3), school definition: at least 25 % (75 %) of the values <= q, at the same time at least 75 % (25 %) >= q.
                => admissible set [x_(ceil(p*n)) ; x_(n - ceil((1-p)*n) + 1)]:
                   p*n not whole -> unique value x_(ceil(p*n)); p*n whole -> interval [x_(pn) ; x_(pn+1)]
                   (the library shows the midpoint; any value of the interval is correct)
              Spannweite x_max - x_min ; Quartilsabstand q3 - q1
              s^2 = 1/n * Sum (x_i - xq)^2 ; s = sqrt(s^2) ; s_(n-1)^2 = 1/(n-1) * Sum (x_i - xq)^2 ; s_(n-1) = sqrt
              (frequency forms: the same with weights H_i, n = Sum H_i)
  regression  f(x) = k*x + d ; k = Sum (x_i - xq)(y_i - yq) / Sum (x_i - xq)^2 ; d = yq - k*xq
              r = Sum (x_i - xq)(y_i - yq) / sqrt( Sum (x_i - xq)^2 * Sum (y_i - yq)^2 )
  least squares  F(k,d) = Sum_j (k*x_j + d - y_j)^2 ;
              k = (n*Z - X*Y)/(n*Q - X^2), d = (Q*Y - X*Z)/(n*Q - X^2), X = Sum x, Y = Sum y, Q = Sum x^2, Z = Sum x*y
  log scales  y = a*e^(mu*x)  <=>  ln y = ln a + mu*x   (semi-log: lg y = lg a + lg(e)*mu*x) -> regression of ln y on x
              y = a*x^b       <=>  lg y = lg a + b*lg x  (log-log) -> regression of lg y on lg x
              Verdopplungszeit ln2/mu (mu > 0), Halbwertszeit ln2/|mu| (mu < 0)

Second quartile method (catalog: "median of halves"): lower half = the floor(n/2) smallest values,
upper half = the floor(n/2) largest values (the median itself is excluded for odd n); q1/q3 = median of
the halves.
"""
import json
import math
import os
import random

import mpmath as mp
import sympy as sp

mp.mp.dps = 50

ERR = "ERR"  # marker: the function must answer with a "Fehler: ..." string


# ----------------------------------------------------------------------------- input parsing

def _num(s):
    """number text as typed on the calculator -> mpf (exact parse with sympy, evaluated at 50 digits)."""
    if isinstance(s, (int, float)):
        s = repr(s)
    e = sp.sympify(str(s).replace("^", "**"), rational=True)
    if e.free_symbols or not e.is_real:
        raise NonNumeric(str(s))
    return mp.mpf(str(sp.N(e, 60)))


class NonNumeric(ValueError):
    """a list element that is not a real number (a letter): the function must answer 'Fehler: ...'"""


def L(lst):
    return [_num(v) for v in lst]


def _f(v):
    return float(v)


# ----------------------------------------------------------------------------- statistics helpers

def median_sorted(xs):
    n = len(xs)
    if n % 2 == 1:
        return xs[(n + 1) // 2 - 1]
    return (xs[n // 2 - 1] + xs[n // 2]) / 2


def quartile_school(xs, p):
    """School definition of the quartile; returns (value shown = midpoint, admissible from, admissible to)."""
    n = len(xs)
    pn = mp.mpf(p[0]) * n / p[1]        # p = (num, den)
    lo_idx = int(mp.ceil(pn))
    hi_idx = n - int(mp.ceil(mp.mpf(p[1] - p[0]) * n / p[1])) + 1
    lo = xs[lo_idx - 1]
    hi = xs[hi_idx - 1]
    return (lo + hi) / 2, lo, hi


def satisfies_school(xs, q, p):
    """brute-force check of the verbal school definition (used in the self test)."""
    n = len(xs)
    le = sum(1 for v in xs if v <= q)
    ge = sum(1 for v in xs if v >= q)
    return le * p[1] >= p[0] * n and ge * p[1] >= (p[1] - p[0]) * n


def halves(xs):
    n = len(xs)
    h = n // 2
    return median_sorted(xs[:h]), median_sorted(xs[n - h:])


def _stats_from_expanded(raw):
    """raw: list of mpf (the 'Urliste'). Returns dict of all descriptive statistics."""
    n = len(raw)
    if n < 2:
        return ERR
    xs = sorted(raw)
    mean = sum(raw) / n
    ss = sum((v - mean) ** 2 for v in raw)
    if all(v > 0 for v in raw):
        geo = mp.exp(sum(mp.log(v) for v in raw) / n)
    else:
        geo = None                                    # only defined for x_i > 0
    q1, q1lo, q1hi = quartile_school(xs, (1, 4))
    q3, q3lo, q3hi = quartile_school(xs, (3, 4))
    h1, h3 = halves(xs)
    return {
        "n": n, "mean": mean, "geo": geo, "median": median_sorted(xs),
        "q1": q1, "q3": q3, "q1lo": q1lo, "q1hi": q1hi, "q3lo": q3lo, "q3hi": q3hi,
        "h1": h1, "h3": h3,
        "min": xs[0], "max": xs[-1], "range": xs[-1] - xs[0], "iqr": q3 - q1,
        "var": ss / n, "sd": mp.sqrt(ss / n), "var1": ss / (n - 1), "sd1": mp.sqrt(ss / (n - 1)),
    }


def statistik(lst):
    return _stats_from_expanded(L(lst))


def statistikh(w, h):
    w, h = L(w), L(h)
    if len(w) != len(h):
        return ERR
    raw = []
    for wi, hi in zip(w, h):
        if hi < 0 or hi != mp.floor(hi):
            return ERR
        raw += [wi] * int(hi)
    return _stats_from_expanded(raw)


def relhaeufigkeit(h):
    h = L(h)
    n = sum(h)
    if any(v < 0 for v in h) or n <= 0:
        return ERR
    return [v / n for v in h]


def geomittel(lst):
    xs = L(lst)
    if any(v <= 0 for v in xs):
        return ERR
    return mp.exp(sum(mp.log(v) for v in xs) / len(xs))


def quartile(lst):
    return statistik(lst)


def boxplot(lst):
    return statistik(lst)


# ----------------------------------------------------------------------------- linear regression

def _linreg(xs, ys):
    """Deviation form (centred sums); returns dict or ERR."""
    n = len(xs)
    if n != len(ys) or n < 2:
        return ERR
    xq = sum(xs) / n
    yq = sum(ys) / n
    sxy = sum((a - xq) * (b - yq) for a, b in zip(xs, ys))
    sxx = sum((a - xq) ** 2 for a in xs)
    syy = sum((b - yq) ** 2 for b in ys)
    if sxx == 0:
        return ERR
    k = sxy / sxx
    d = yq - k * xq
    r = sxy / mp.sqrt(sxx * syy) if syy != 0 else None
    # normal-equation form as a cross-check
    X, Y, Q, Z = sum(xs), sum(ys), sum(a * a for a in xs), sum(a * b for a, b in zip(xs, ys))
    k2 = (n * Z - X * Y) / (n * Q - X ** 2)
    d2 = (Q * Y - X * Z) / (n * Q - X ** 2)
    assert abs(k2 - k) <= mp.mpf(10) ** -30 * max(1, abs(k)), (k, k2)
    assert abs(d2 - d) <= mp.mpf(10) ** -30 * max(1, abs(d), abs(Y), abs(Z)), (d, d2)
    return {"k": k, "d": d, "r": r, "r2": (r * r if r is not None else None), "n": n,
            "X": X, "Y": Y, "Q": Q, "Z": Z, "xq": xq, "yq": yq, "syy": syy}


def linregression(xl, yl):
    return _linreg(L(xl), L(yl))


def regrprognose(xl, yl, x0):
    R = linregression(xl, yl)
    if R == ERR:
        return ERR
    if isinstance(x0, (list, tuple)):
        return [R["k"] * _num(v) + R["d"] for v in x0]
    return R["k"] * _num(x0) + R["d"]


def korrelation(xl, yl):
    R = linregression(xl, yl)
    if R == ERR or R["r"] is None:
        return ERR
    return R["r"]


def fehlerquadrate(xl, yl, k, d):
    xs, ys = L(xl), L(yl)
    if len(xs) != len(ys):
        return ERR
    k, d = _num(k), _num(d)
    return sum((k * a + d - b) ** 2 for a, b in zip(xs, ys))


def fehlerquadrate_poly(xl, yl):
    """F(k,d) as a polynomial: Q*k^2 + 2*X*k*d + n*d^2 - 2*Z*k - 2*Y*d + Sum y^2 (expanded)."""
    xs, ys = L(xl), L(yl)
    n = len(xs)
    X, Y, Q, Z = sum(xs), sum(ys), sum(a * a for a in xs), sum(a * b for a, b in zip(xs, ys))
    W = sum(b * b for b in ys)
    return {"k2": Q, "kd": 2 * X, "d2": n, "k": -2 * Z, "d": -2 * Y, "c": W}


# ----------------------------------------------------------------------------- exponential and power regression

def expregression(xl, yl):
    xs, ys = L(xl), L(yl)
    if len(xs) != len(ys) or len(xs) < 2:
        return ERR
    if any(v <= 0 for v in ys):
        return ERR
    R = _linreg(xs, [mp.log(v) for v in ys])
    if R == ERR:
        return ERR
    mu = R["k"]
    out = {"a": mp.exp(R["d"]), "mu": mu, "q": mp.exp(mu), "r": R["r"], "n": len(xs)}
    if mu > 0:
        out["vd"] = mp.log(2) / mu
    elif mu < 0:
        out["hwz"] = mp.log(2) / (-mu)
    return out


def potregression(xl, yl):
    xs, ys = L(xl), L(yl)
    if len(xs) != len(ys) or len(xs) < 2:
        return ERR
    if any(v <= 0 for v in xs) or any(v <= 0 for v in ys):
        return ERR
    R = _linreg([mp.log10(v) for v in xs], [mp.log10(v) for v in ys])
    if R == ERR:
        return ERR
    return {"a": mp.power(10, R["d"]), "b": R["k"], "r": R["r"], "n": len(xs)}


# ============================================================================= vector generation

STAT_LABELS = [("n", "n"), ("mean", "arithm. Mittel"), ("geo", "geom. Mittel"), ("median", "Median"),
               ("q1", "Quartil q1"), ("q3", "Quartil q3"), ("min", "Minimum"), ("max", "Maximum"),
               ("range", "Spannweite"), ("iqr", "Quartilsabstand"), ("var", "Varianz s²"),
               ("sd", "Std.abw. s"), ("var1", "Varianz s²(n-1)"), ("sd1", "Std.abw. s(n-1)")]
QUART_LABELS = [("q1", "Quartil q1"), ("median", "Median q2"), ("q3", "Quartil q3"),
                ("h1", "q1 (Hälften)"), ("h3", "q3 (Hälften)"), ("q1lo", "q1 erlaubt ab"),
                ("q1hi", "q1 erlaubt bis"), ("q3lo", "q3 erlaubt ab"), ("q3hi", "q3 erlaubt bis")]
BOX_LABELS = [("min", "Minimum"), ("q1", "Quartil q1"), ("median", "Median"), ("q3", "Quartil q3"),
              ("max", "Maximum")]
LIN_LABELS = [("k", "Steigung k"), ("d", "Abschnitt d"), ("r", "Korrelation r"), ("r2", "Bestimmtheit r²"),
              ("n", "n"), ("X", "X = Σx"), ("Y", "Y = Σy"), ("Q", "Q = Σx²"), ("Z", "Z = Σx·y"),
              ("xq", "Mittelwert x"), ("yq", "Mittelwert y")]
EXP_LABELS = [("a", "a = y(0)"), ("mu", "μ"), ("q", "q = e^μ"), ("r", "r (x und ln y)"),
              ("vd", "Verdopplungszeit"), ("hwz", "Halbwertszeit")]
POT_LABELS = [("a", "a"), ("b", "b (Exponent)"), ("r", "r (lg x u. lg y)")]
NOT_DEF_Y = "nicht definiert (alle y gleich)"
GEO_TEXT = "nur wenn alle Werte > 0"


def _tol(v, scale):
    """rel 1e-9, but an absolute tolerance for values that are (nearly) zero relative to the data."""
    v = abs(_f(v))
    scale = max(_f(scale), 1e-300)
    if v < 1e-6 * scale:
        return "abs %.3g" % max(1e-9 * scale, 1e-12)
    return "rel 1e-9"


def _scale(*lists):
    m = 0.0
    for lst in lists:
        for v in lst:
            try:
                m = max(m, abs(_f(_num(v))))
            except NonNumeric:
                pass
    return max(m, 1.0)


def _calclist(lst):
    return "{" + ",".join(str(v) for v in lst) + "}"


def _num_check(label, v, scale):
    c = {"value": _f(v), "tol": _tol(v, scale)}
    if label is not None:
        c = {"label": label, **c}
    return c


def make_vector(fn, args, src, **kw):
    call = kw.get("call") or "%s(%s)" % (fn, ",".join(args))
    lists = [a for a in args if a.startswith("{")]
    scale = _scale(*[_split(a) for a in lists]) if lists else 1.0
    checks = []
    if fn in ("statistik", "quartile", "boxplot", "statistikh"):
        if fn == "statistikh":
            R = statistikh(_split(args[0]), _split(args[1])) if _is_list(args[0]) and _is_list(args[1]) else ERR
        else:
            R = statistik(_split(args[0])) if _is_list(args[0]) else ERR
        if R == ERR:
            checks.append({"startswith": "Fehler"})
        else:
            labs = {"statistik": STAT_LABELS, "statistikh": STAT_LABELS, "quartile": QUART_LABELS,
                    "boxplot": BOX_LABELS}[fn]
            for key, lab in labs:
                v = R[key]
                if v is None:
                    checks.append({"label": lab, "string": GEO_TEXT})
                else:
                    checks.append(_num_check(lab, v, scale))
    elif fn == "relhaeufigkeit":
        R = relhaeufigkeit(_split(args[0])) if _is_list(args[0]) else ERR
        if R == ERR:
            checks.append({"startswith": "Fehler"})
        else:
            checks.append({"list": [_f(v) for v in R], "tol": "abs 1e-12"})
    elif fn == "geomittel":
        R = geomittel(_split(args[0])) if _is_list(args[0]) and args[0] != "{}" else ERR
        if R == ERR:
            checks.append({"startswith": "Fehler"})
        else:
            off = kw.get("offset", 0)
            checks.append({"value": _f(R - off), "tol": "rel 1e-9"})
    elif fn in ("linregression", "korrelation", "regrprognose"):
        R = linregression(_split(args[0]), _split(args[1])) if _is_list(args[0]) and _is_list(args[1]) else ERR
        if R == ERR or (fn == "korrelation" and R["r"] is None):
            checks.append({"startswith": "Fehler"})
        elif fn == "linregression":
            yscale = max(_scale(_split(args[1])), 1.0)
            for key, lab in LIN_LABELS:
                v = R[key]
                if v is None:
                    checks.append({"label": lab, "string": NOT_DEF_Y})
                elif key in ("r", "r2"):
                    checks.append({"label": lab, "value": _f(v), "tol": "abs 1e-10"})
                elif key in ("d", "yq"):
                    checks.append(_num_check(lab, v, max(yscale, abs(_f(R["k"] * R["xq"])))))
                elif key == "k":
                    checks.append(_num_check(lab, v, max(yscale, 1.0) / max(abs(_f(mp.sqrt(R["Q"] / R["n"]))), 1e-300)))
                else:
                    checks.append(_num_check(lab, v, max(scale, abs(_f(v)))))
        elif fn == "korrelation":
            checks.append({"value": _f(R["r"]), "tol": "abs 1e-10"})
        else:
            x0 = kw.get("x0val", args[2])
            yscale = max(_scale(_split(args[1])), abs(_f(R["k"] * R["xq"])), 1.0)
            if x0 == "x" or x0 == "t":
                checks.append({"equals": "%s*%s+%s" % (_ctext(R["k"]), x0, _ctext(R["d"])), "at": {x0: 1.7},
                               "tol": "rel 1e-9"})
            elif _is_list(x0):
                vals = [R["k"] * _num(v) + R["d"] for v in _split(x0)]
                checks.append({"list": [_f(v) for v in vals], "tol": "abs %.3g" % (1e-9 * yscale)})
            else:
                v = R["k"] * _num(x0) + R["d"]
                checks.append(_num_check(None, v, max(yscale, abs(_f(R["k"] * _num(x0))))))
    elif fn == "fehlerquadrate":
        if not (_is_list(args[0]) and _is_list(args[1])) or len(_split(args[0])) != len(_split(args[1])) \
                or args[0] == "{}":
            checks.append({"startswith": "Fehler"})
        elif kw.get("symbolic"):
            P = fehlerquadrate_poly(_split(args[0]), _split(args[1]))
            k, d = args[2], args[3]
            expr = "%s*%s^2+%s*%s*%s+%s*%s^2+%s*%s+%s*%s+%s" % (
                _ctext(P["k2"]), k, _ctext(P["kd"]), k, d, _ctext(P["d2"]), d, _ctext(P["k"]), k, _ctext(P["d"]), d, _ctext(P["c"]))
            for pt in kw["points"]:
                pass
            checks.append({"equals": expr, "at": kw["points"][0], "tol": "rel 1e-9"})
        else:
            v = fehlerquadrate(_split(args[0]), _split(args[1]), args[2], args[3])
            ys = _scale(_split(args[1]))
            checks.append(_num_check(None, v, ys * ys * len(_split(args[0]))))
    elif fn in ("expregression", "potregression"):
        f = expregression if fn == "expregression" else potregression
        R = f(_split(args[0]), _split(args[1])) if _is_list(args[0]) and _is_list(args[1]) else ERR
        if R == ERR:
            checks.append({"startswith": "Fehler"})
        else:
            labs = EXP_LABELS if fn == "expregression" else POT_LABELS
            loose = kw.get("loose")
            for key, lab in labs:
                if key not in R:
                    continue
                v = R[key]
                if v is None:
                    checks.append({"label": lab, "string": NOT_DEF_Y})
                elif key == "r":
                    checks.append({"label": lab, "value": _f(v), "tol": "abs 1e-10"})
                elif key in ("mu", "b"):
                    checks.append({"label": lab, "value": _f(v), "tol": "abs 1e-11" if abs(v) < 1e-6 else "rel 1e-9"})
                else:
                    checks.append({"label": lab, "value": _f(v), "tol": "rel 1e-9"})
            if loose:
                # value printed in the textbook or read off a graph -> additional loose check against the printed number
                for lab, val, tol in loose:
                    checks.append({"label": lab, "value": val, "tol": tol, "loose": True} if tol.startswith("rel")
                                  and float(tol.split()[1]) > 1e-2 else {"label": lab, "value": val, "tol": tol})
    else:
        raise ValueError(fn)
    if not checks:
        raise ValueError("no checks for %s" % call)
    return {"fn": fn, "call": call, "source": src, "checks": checks}


def _is_list(a):
    return a.startswith("{") and a.endswith("}")


def _split(a):
    a = a.strip()[1:-1]
    if not a:
        return []
    out, depth, cur = [], 0, ""
    for ch in a:
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            depth -= 1
        cur += ch
    out.append(cur)
    return out


def _ctext(v):
    """mpf -> calculator number text (prefix minus allowed in vector expressions)."""
    s = mp.nstr(v, 17, min_fixed=-30, max_fixed=30)
    if "e" in s or "E" in s:
        m, e = s.lower().split("e")
        return "(%s*10^(%d))" % (m, int(e))
    return "(%s)" % s


def _rand_list(rng, n, kind):
    if kind == "int":
        return [str(rng.randint(-20, 60)) for _ in range(n)]
    if kind == "pos":
        return [str(rng.randint(1, 99)) for _ in range(n)]
    if kind == "dec":
        return [repr(round(rng.uniform(-30, 80), 2)) for _ in range(n)]
    if kind == "frac":
        return ["%d/%d" % (rng.randint(-9, 30), rng.randint(1, 9)) for _ in range(n)]
    raise ValueError(kind)


def specs():
    rng = random.Random(20261202)
    S = []

    def add(fn, args, src, **kw):
        S.append((fn, args, src, kw))

    A9 = "{4,8,15,16,23,42,7,9,12}"
    B10 = "{2,4,4,5,7,7,7,9,10,12}"
    D7 = "{3,5,6,8,10,13,20}"
    E8 = "{12,15,11,18,14,16,19,13}"
    # ------------------------------------------------------------------ statistik
    add("statistik", [A9], "Lehrbuch: Liste A n=9")
    add("statistik", [B10], "Lehrbuch: Liste B n=10")
    add("statistik", [D7], "Lehrbuch: Liste D n=7")
    add("statistik", [E8], "Lehrbuch: Liste E n=8: q1 Mitte von [12;13]")
    add("statistik", ["{1,1,1,2,2,2,2,2,2,2,3,3,3,3,3,3,3,3,3,3,4,4,4,4,4,4,5,5,5,5}"],
        "Lehrbuch: Häufigkeitstabelle als Urliste")
    add("statistik", ["{2,4,8}"], "Lehrbuch: geometrisches Mittel")
    add("statistik", ["{2,-4,8}"], "Lehrbuch: Wert < 0: geometrisches Mittel nicht definiert")
    add("statistik", ["{0,3,3,9}"], "Randfall Wert 0: geometrisches Mittel nicht definiert, n=4")
    add("statistik", ["{sqrt(2),pi,1.4,3}"], "exakte Konstanten gemischt mit Dezimalzahlen, n=4")
    add("statistik", ["{1000001,1000002,1000003,1000007,999999}"], "große Werte mit kleiner Streuung, n=5")
    add("statistik", ["{-7.5,-2.25,-10,-0.5,-3}"], "nur negative Dezimalzahlen, n=5")
    add("statistik", ["{3,1}"], "Randfall n=2")
    add("statistik", ["{6,6,6}"], "Randfall alle gleich, n=3")
    for n in (6, 11, 12, 13):
        add("statistik", [_calclist(_rand_list(rng, n, "int"))], "Zufallsliste ganzzahlig n=%d (Seed)" % n)
    add("statistik", [_calclist(_rand_list(rng, 10, "dec"))], "Zufallsliste dezimal n=10 (Seed)")
    add("statistik", [_calclist(_rand_list(rng, 7, "frac"))], "Zufallsliste Brüche n=7 (Seed)")
    add("statistik", ["{5}"], "Fehler: nur 1 Wert")
    add("statistik", ["{1,2,t}"], "Fehler: Buchstabe in der Liste")
    add("statistik", ["7"], "Fehler: Zahl statt Liste")
    # ------------------------------------------------------------------ statistikh
    add("statistikh", ["{1,2,3,4,5}", "{3,7,10,6,4}"], "Lehrbuch: Häufigkeitstabelle")
    add("statistikh", ["{4,3,2,1,5}", "{6,10,7,3,4}"], "Lehrbuch: gleiche Tabelle, Werte unsortiert")
    add("statistikh", ["{2,1,2,3}", "{3,4,1,2}"], "Wert 2 doppelt in der Tabelle, n=10")
    add("statistikh", ["{10,20,30,40}", "{1,1,1,1}"], "n=4 (Quartile als Mitte)")
    add("statistikh", ["{-3,0,4.5}", "{2,1,5}"], "Werte <= 0 mit H > 0: geom. Mittel nicht definiert, n=8")
    add("statistikh", ["{-3,0.5,4.5}", "{0,3,2}"], "negativer Wert mit H = 0 zählt nicht (auch nicht für Minimum)")
    add("statistikh", ["{1.5,2.5,9}", "{2,3,0}"], "größter Wert mit H = 0 zählt nicht (Maximum 2.5)")
    add("statistikh", ["{7}", "{2}"], "Randfall ein Wert zweimal (n=2)")
    add("statistikh", ["{3,2,1}", "{2,0,2}"], "n=4, Wert mit H = 0 zwischen den Quartilsstellen (Median 2)")
    add("statistikh", ["{2.5,-1.25,0.75}", "{3,2,3}"], "Dezimalzahlen, n=8")
    add("statistikh", ["{1/2,1/3,1/4}", "{5,1,3}"], "exakte Brüche als Werte, n=9")
    add("statistikh", ["{0.1,0.2,0.3,0.4}", "{100,250,400,250}"], "große Häufigkeiten, n=1000")
    ws = _rand_list(rng, 6, "int")
    hs = [str(rng.randint(0, 7)) for _ in ws]
    add("statistikh", [_calclist(ws), _calclist(hs)], "Zufallstabelle (Seed)")
    add("statistikh", ["{1,2,3}", "{1,0,0}"], "Fehler: n = 1")
    add("statistikh", ["{1,2,3}", "{1,1.5,3}"], "Fehler: H nicht ganzzahlig")
    add("statistikh", ["{1,2,3}", "{1,-1,3}"], "Fehler: H negativ")
    add("statistikh", ["{1,2,3}", "{1,2,3,4}"], "Fehler: verschieden lange Listen")
    add("statistikh", ["{1,2,3}", "{1,a,3}"], "Fehler: Buchstabe in H")
    # ------------------------------------------------------------------ relhaeufigkeit
    add("relhaeufigkeit", ["{3,7,10,6,4}"], "Lehrbuch: h = H/n")
    add("relhaeufigkeit", ["{1,0,3}"], "H = 0 kommt vor")
    add("relhaeufigkeit", ["{5}"], "Randfall eine Klasse: h = 1")
    add("relhaeufigkeit", ["{250,500,250}"], "große Häufigkeiten")
    add("relhaeufigkeit", ["{2.5,7.5}"], "Dezimalzahlen")
    add("relhaeufigkeit", [_calclist([str(rng.randint(0, 40)) for _ in range(8)])], "Zufallsliste (Seed)")
    add("relhaeufigkeit", ["{0,0,0}"], "Fehler: Summe 0")
    add("relhaeufigkeit", ["{4,-1}"], "Fehler: negative Häufigkeit")
    add("relhaeufigkeit", ["3"], "Fehler: Zahl statt Liste")
    # ------------------------------------------------------------------ geomittel
    add("geomittel", ["{2,4,8}"], "Lehrbuch: geometrisches Mittel")
    add("geomittel", ["{1,3,9,27}"], "Lehrbuch: geometrisches Mittel der Folge 1, 3, 9, 27")
    add("geomittel", ["{1.05,1.1,0.95,1.2}"], "Lehrbuch: Wachstumsfaktoren")
    add("geomittel", ["{1.03,1.03,1.0325,1.035,1.06}"], "Lehrbuch: Klettersparbuch: p = Ergebnis - 1",
        call="geomittel({1.03,1.03,1.0325,1.035,1.06})-1", offset=1)
    add("geomittel", ["{1.02,1.03,1.04}"], "Lehrbuch: wechselnde Zinssätze",
        call="geomittel({1.02,1.03,1.04})-1", offset=1)
    add("geomittel", ["{1,100}"], "Lehrbuch: Mitte zwischen 1 und 100 auf der log. Skala")
    add("geomittel", ["{1,4}"], "Lehrbuch: Mitte zwischen 1 und 4 auf der log. Skala (= 2)")
    add("geomittel", ["{5,20}"], "Lehrbuch: Mitte zwischen 5 und 20 (= 10)")
    add("geomittel", ["{1/2,9/2}"], "exakte Brüche")
    add("geomittel", ["{10^(-8),10^8,3}"], "sehr kleine und sehr große Werte")
    add("geomittel", ["{7}"], "Randfall ein Wert")
    add("geomittel", [_calclist(_rand_list(rng, 9, "pos"))], "Zufallsliste (Seed)")
    add("geomittel", ["{2,-4,8}"], "Fehler: negativer Wert")
    add("geomittel", ["{3,0}"], "Fehler: Wert 0")
    add("geomittel", ["{}"], "Fehler: leere Liste")
    # ------------------------------------------------------------------ quartile (every n mod 4)
    add("quartile", [A9], "Lehrbuch: Liste A n=9: 8/16, Hälften 7.5/19.5")
    add("quartile", [B10], "Lehrbuch: Liste B n=10")
    add("quartile", [D7], "Lehrbuch: Liste D n=7")
    add("quartile", [E8], "Lehrbuch: Liste E n=8: q1 erlaubt 12 bis 13, q3 16 bis 18")
    add("quartile", ["{9,2}"], "n=2 (n mod 4 = 2)")
    add("quartile", ["{9,2,5}"], "n=3 (n mod 4 = 3)")
    add("quartile", ["{4,1,3,2}"], "n=4 (n mod 4 = 0): Intervalle [1;2] und [3;4]")
    add("quartile", ["{10,50,20,40,30}"], "n=5 (n mod 4 = 1): 20/40, Hälften 15/45")
    add("quartile", ["{1,1,1,5,5,5,5,9}"], "n=8 mit gleichen Werten")
    add("quartile", ["{-2.5,0,1.25,-7,3.5,2,-1}"], "negative Dezimalzahlen n=7")
    for n in (12, 17):
        add("quartile", [_calclist(_rand_list(rng, n, "int"))], "Zufallsliste n=%d (Seed)" % n)
    add("quartile", ["{3}"], "Fehler: nur 1 Wert")
    add("quartile", ["{1,b,3}"], "Fehler: Buchstabe in der Liste")
    # ------------------------------------------------------------------ boxplot
    add("boxplot", [E8], "Lehrbuch: Liste E n=8")
    add("boxplot", [A9], "Lehrbuch: Liste A n=9")
    add("boxplot", ["{3,1}"], "Randfall n=2")
    add("boxplot", ["{0.5,-1.5,2.5,1,4,4}"], "Dezimalzahlen mit gleichen Werten n=6")
    add("boxplot", [_calclist(_rand_list(rng, 15, "dec"))], "Zufallsliste n=15 (Seed)")
    add("boxplot", ["{4}"], "Fehler: nur 1 Wert")
    add("boxplot", ["4"], "Fehler: Zahl statt Liste")
    # ------------------------------------------------------------------ linregression / korrelation / regrprognose
    R1 = ("{1,2,3,4,5}", "{2.1,3.9,6.2,7.8,10.1}")
    data = [
        (R1, "Lehrbuch: Ausgleichsgerade", "6"),
        (("{10,20,30,40,50,60}", "{25,31,48,51,62,78}"), "Lehrbuch: positive Steigung", "70"),
        (("{1,2,3,4,5,6}", "{12,10,9,7,4,3}"), "Lehrbuch: negative Steigung", "7"),
        (("{0,1,2,3}", "{1,3,5,7}"), "Lehrbuch: Punkte auf y = 2x+1", "4"),
        (("{2,4,4,6,9,11,12}", "{14.5,11.0,12.5,9.0,8.5,4.0,3.5}"), "Lehrbuch: gleiche x-Werte", "14"),
        (("{0,1,2,4,8,16}", "{10,10.3,10.62,11.27,12.71,16.16}"),
         "Lehrbuch: mit Messwerten eines Wachstumsvorgangs", "10"),
        (("{2015,2016,2017,2018,2019,2020}", "{12.1,12.9,14.2,14.8,16.1,16.9}"), "Jahreszahlen als x", "2025"),
        (("{1,2,3}", "{1,3,1}"), "kein linearer Zusammenhang: k = 0, r = 0", "5"),
        (("{5,1,4,2,3}", "{-3,5,-1,3,1}"), "unsortierte x, Punkte auf y = -2x+7, r = -1", "0"),
        (("{1/3,2/3,1}", "{1/7,2/7,4/7}"), "exakte Brüche", "2"),
        (("{-4.5,-1.5,0,2.5}", "{-0.25,0.5,-1.75,3}"), "negative Dezimalzahlen", "-3"),
        (("{1,2}", "{3,5}"), "Randfall 2 Punkte", "3"),
        (("{0.001,0.002,0.003,0.004}", "{1000,1010,1030,1020}"), "sehr kleine x, große y", "0.005"),
    ]
    xs = _rand_list(rng, 8, "int")
    while len(set(xs)) < 3:
        xs = _rand_list(rng, 8, "int")
    ys = [repr(round(0.7 * int(v) - 3 + rng.uniform(-4, 4), 2)) for v in xs]
    data.append(((_calclist(xs), _calclist(ys)), "Zufallsdaten (Seed)", "11"))
    for (xl, yl), src, x0 in data:
        add("linregression", [xl, yl], src)
        add("korrelation", [xl, yl], src)
        add("regrprognose", [xl, yl, x0], src + ", Prognose an x0 = " + x0)
    add("linregression", ["{1,2,3}", "{4,4,4}"], "alle y gleich: k = 0, r nicht definiert")
    add("linregression", ["{2,2,2}", "{1,2,3}"], "Fehler: alle x gleich")
    add("linregression", ["{1,2,3}", "{1,2}"], "Fehler: verschieden lange Listen")
    add("linregression", ["{1}", "{2}"], "Fehler: nur ein Wertepaar")
    add("linregression", ["{1,2,3}", "{1,y,3}"], "Fehler: Buchstabe in der y-Liste")
    add("korrelation", ["{1,2,3}", "{4,4,4}"], "Fehler: alle y gleich, r nicht definiert")
    add("korrelation", ["{2,2}", "{1,3}"], "Fehler: alle x gleich")
    add("korrelation", ["{1,2,3}", "{1,2}"], "Fehler: verschieden lange Listen")
    add("regrprognose", [R1[0], R1[1], "x"], "Regressionsfunktion als Term (x0 = x)")
    add("regrprognose", [R1[0], R1[1], "t"], "Regressionsfunktion als Term in t")
    add("regrprognose", [R1[0], R1[1], "{0,6,-1}"], "Prognose für eine Liste von Stellen")
    add("regrprognose", ["{1,2,3}", "{4,4,4}", "100"], "alle y gleich: waagrechte Gerade")
    add("regrprognose", [R1[0], R1[1], "x"], "x hat schon einen Wert (x:=5): Prognose an 5",
        call="x:=5:regrprognose(%s,%s,x)" % R1, x0val="5")
    add("regrprognose", ["{1000000,2000000,3000000}", "{2,4.5,6}", "4000000"], "sehr große x-Werte")
    add("regrprognose", ["{3,3}", "{1,2}", "1"], "Fehler: alle x gleich")
    add("regrprognose", ["{1,2,3}", "{1,2}", "1"], "Fehler: verschieden lange Listen")
    # ------------------------------------------------------------------ fehlerquadrate
    add("fehlerquadrate", [R1[0], R1[1], "2", "0"], "Lehrbuch: Gerade y = 2x")
    add("fehlerquadrate", [R1[0], R1[1], "1.99", "0.05"], "Lehrbuch: Minimum")
    add("fehlerquadrate", ["{0,1,2,4,8,16}", "{10,10.3,10.62,11.27,12.71,16.16}", "4183/10850", "1724/175"],
        "Lehrbuch: Daten, Minimum")
    add("fehlerquadrate", ["{0,1,2,4,8,16}", "{10,10.3,10.62,11.27,12.71,16.16}", "0.4", "9.8"],
        "Lehrbuch: Daten, andere Gerade ergibt größeres F")
    add("fehlerquadrate", ["{0,1,2,3}", "{1,3,5,7}", "2", "1"], "Lehrbuch: Punkte auf der Geraden: F = 0")
    add("fehlerquadrate", ["{1,2,3}", "{1,2,2}", "1/2", "1"], "exakte Eingabe")
    add("fehlerquadrate", ["{-2,0,3}", "{4,-1,-5}", "-1.5", "-0.5"], "negative Werte, negative Steigung")
    add("fehlerquadrate", ["{1000,2000}", "{3*10^6,5*10^6}", "2500", "0"], "große Werte")
    add("fehlerquadrate", ["{0,1,2,3}", "{1,3,5,7}", "0", "0"], "Gerade y = 0 (Randfall k = d = 0)")
    add("fehlerquadrate", [R1[0], R1[1], "k", "d"], "Lehrbuch: F(k,d) als Term", symbolic=True,
        points=[{"k": 1.3, "d": -0.7}])
    add("fehlerquadrate", ["{1,2,3}", "{1,2,2}", "k", "d"], "F(k,d) als Term, exakte Daten", symbolic=True,
        points=[{"k": 0.5, "d": 2.0}])
    add("fehlerquadrate", ["{1,2}", "{1,2,3}", "1", "0"], "Fehler: verschieden lange Listen")
    add("fehlerquadrate", ["{1,2}", "{1,c}", "1", "0"], "Fehler: Buchstabe in der y-Liste")
    # ------------------------------------------------------------------ expregression
    add("expregression", ["{0,10,20,24}", "{0.4,1.6156,6.5254,11.4057}"],
        "Lehrbuch: gedruckte Wertetabelle von y = 0.4 e^(0.1396 x); VD etwa 5",
        loose=[("μ", 0.1396, "rel 1e-5"), ("a = y(0)", 0.4, "rel 1e-5"), ("Verdopplungszeit", 5.0, "abs 0.05")])
    add("expregression", ["{2,15}", "{3.7,12.5}"],
        "Lehrbuch: μ = 0.0936458327, VD = 7.401794194, X0 = 3.068046851")
    add("expregression", ["{0,21}", "{1,8}"], "Lehrbuch: 8 Flaschen in 21 d, VD = 7 d")
    add("expregression", ["{0,21}", "{1,10}"], "Lehrbuch: 10 Flaschen in 21 d, VD = 6.32 d")
    add("expregression", ["{0,20}", "{3*10^5,1.8*10^5}"],
        "Lehrbuch: Zerfallskonstante 0.02554, HWZ 27.138 s")
    add("expregression", ["{2,10}", "{3,48}"], "Lehrbuch: zwei Punkte: μ = ln2/2, a = 1.5")
    add("expregression", ["{0,1,2,4,8,16}", "{10,10.3,10.62,11.27,12.71,16.16}"],
        "Lehrbuch: Messwerte von X(t) = 10 e^(0.03 t) (gerundet)",
        loose=[("μ", 0.03, "abs 0.0005"), ("a = y(0)", 10.0, "abs 0.05")])
    add("expregression", ["{0,12}", "{1,0.15}"], "Lehrbuch: Sterilisation Stufe 1: HWZ = 4.384 min")
    add("expregression", ["{12,36}", "{0.15,0.0002}"], "Lehrbuch: Sterilisation Stufe 2: HWZ = 2.513 min")
    add("expregression", ["{36,50}", "{2*10^(-4),7*10^(-5)}"], "Lehrbuch: Sterilisation Stufe 3: HWZ = 9.244 min")
    add("expregression", ["{0,30}", "{1,10^(-6)}"],
        "Lehrbuch: 6 Zehnerpotenzen in 30 s, μ = ln(10)/5, HWZ = 1.505 s")
    add("expregression", ["{-3,-1,2}", "{0.5,2,9}"], "negative x-Werte, 3 Punkte")
    add("expregression", ["{1,2,3}", "{1,2,1}"], "μ = 0 (keine Verdopplungs-/Halbwertszeit), r = 0")
    add("expregression", ["{1,2,3}", "{7,7,7}"], "alle y gleich: μ = 0, r nicht definiert")
    add("expregression", ["{0,1,2,3}", "{1/2,1/4,1/8,1/16}"], "exakte Brüche, Halbierung pro Schritt: HWZ = 1")
    xs = sorted(set(rng.randint(0, 30) for _ in range(7)))
    ys = [repr(round(2.5 * math.exp(0.08 * v) * rng.uniform(0.93, 1.07), 3)) for v in xs]
    add("expregression", [_calclist([str(v) for v in xs]), _calclist(ys)], "Zufallsdaten Wachstum (Seed)")
    add("expregression", ["{1,2,3}", "{2,0,5}"], "Fehler: y = 0")
    add("expregression", ["{1,2,3}", "{2,-1,5}"], "Fehler: y negativ")
    add("expregression", ["{4,4}", "{2,3}"], "Fehler: alle x gleich")
    add("expregression", ["{1}", "{2}"], "Fehler: nur ein Wertepaar")
    # ------------------------------------------------------------------ potregression
    add("potregression", ["{2,8}", "{12,192}"], "Lehrbuch: zwei Punkte: a = 3, b = 2")
    add("potregression", ["{1,2,3,4,5}", "{3,12,27,48,75}"], "Lehrbuch: Punkte auf y = 3 x²")
    add("potregression", ["{1,2,4}", "{5,2.5,1.25}"], "negativer Exponent: y = 5/x")
    add("potregression", ["{0.01,0.1,10,1000}", "{0.3,1,9,90}"], "x über 5 Dekaden")
    add("potregression", ["{1/4,1,9}", "{1/2,1,3}"], "exakte Brüche: y = sqrt(x)")
    add("potregression", ["{2,3}", "{7,7}"], "alle y gleich: b = 0, r nicht definiert")
    xs = sorted(set(rng.randint(1, 50) for _ in range(6)))
    ys = [repr(round(1.7 * v ** 0.6 * rng.uniform(0.95, 1.05), 3)) for v in xs]
    add("potregression", [_calclist([str(v) for v in xs]), _calclist(ys)], "Zufallsdaten (Seed)")
    add("potregression", ["{0,1,2}", "{1,2,3}"], "Fehler: x = 0")
    add("potregression", ["{1,2,3}", "{1,-2,3}"], "Fehler: y negativ")
    add("potregression", ["{5,5}", "{1,2}"], "Fehler: alle x gleich")
    add("potregression", ["{1,2,3}", "{1,2}"], "Fehler: verschieden lange Listen")
    return S


def make_vector_safe(fn, args, src, **kw):
    try:
        return make_vector(fn, args, src, **kw)
    except NonNumeric:
        call = kw.get("call") or "%s(%s)" % (fn, ",".join(args))
        return {"fn": fn, "call": call, "source": src, "checks": [{"startswith": "Fehler"}]}


def build():
    vecs = [make_vector_safe(fn, args, src, **kw) for fn, args, src, kw in specs()]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors", "p10_statistik.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return vecs


def crosscheck():
    """Compare the reference with known textbook results and brute-force the school quartile rule."""
    def close(a, b, rel=1e-12):
        return abs(_f(a) - b) <= rel * max(1.0, abs(b))
    s = statistik([4, 8, 15, 16, 23, 42, 7, 9, 12])
    assert close(s["mean"], 15.11111111111111) and close(s["q1"], 8) and close(s["q3"], 16)
    assert close(s["h1"], 7.5) and close(s["h3"], 19.5) and close(s["var1"], 134.11111111111111)
    s = statistik([12, 15, 11, 18, 14, 16, 19, 13])
    assert close(s["q1"], 12.5) and close(s["q1lo"], 12) and close(s["q1hi"], 13) and close(s["q3"], 17)
    s = statistikh([1, 2, 3, 4, 5], [3, 7, 10, 6, 4])
    assert close(s["var"], 1.3655555555555556) and close(s["sd1"], 1.1885468767200222)
    assert close(geomittel(["1.03", "1.03", "1.0325", "1.035", "1.06"]) - 1, 0.03743798416305277)
    assert close(geomittel([1, 3, 9, 27]), 5.196152422706632)
    r = linregression([2, 4, 4, 6, 9, 11, 12], ["14.5", "11.0", "12.5", "9.0", "8.5", "4.0", "3.5"])
    assert close(r["k"], -1.0409967845659165) and close(r["d"], 16.138263665594856)
    assert close(r["r"], -0.9716178269719421, 1e-12)
    assert close(fehlerquadrate([1, 2, 3, 4, 5], ["2.1", "3.9", "6.2", "7.8", "10.1"], 2, 0), 0.11)
    assert close(fehlerquadrate([1, 2, 3, 4, 5], ["2.1", "3.9", "6.2", "7.8", "10.1"], "1.99", "0.05"), 0.107)
    e = expregression([2, 15], ["3.7", "12.5"])
    assert close(e["mu"], 0.0936458327, 1e-9) and close(e["vd"], 7.401794194, 1e-9) and close(e["a"], 3.068046851, 1e-9)
    e = expregression([0, 21], [1, 8])
    assert close(e["vd"], 7) and close(e["mu"], 0.0990210258, 1e-9)
    e = expregression([0, 20], ["3*10^5", "1.8*10^5"])
    assert close(e["mu"], -0.02554128119, 1e-9) and close(e["hwz"], 27.13830898, 1e-9)
    e = expregression([0, 12], [1, "0.15"])
    assert abs(_f(e["hwz"]) - 4.384) < 0.001
    e = expregression([0, 30], [1, "10^(-6)"])
    assert close(e["hwz"], 1.505149978, 1e-9) and close(1 / -e["mu"], 2.171472410, 1e-9)
    assert abs(_f(expregression([12, 36], ["0.15", "0.0002"])["hwz"]) - 2.513) < 0.001
    assert abs(_f(expregression([36, 50], ["2*10^(-4)", "7*10^(-5)"])["hwz"]) - 9.244) < 0.001
    e = expregression([0, 21], [1, 10])
    assert close(e["vd"], 6.321629909, 1e-9) and close(e["mu"], 0.1096469092, 1e-9)
    p = potregression([2, 8], [12, 192])
    assert close(p["a"], 3) and close(p["b"], 2)
    # brute force: the shown quartile always satisfies the verbal school definition
    rng = random.Random(1)
    for n in range(2, 41):
        for _ in range(20):
            xs = sorted(mp.mpf(rng.randint(0, 15)) for _ in range(n))
            q1, lo1, hi1 = quartile_school(xs, (1, 4))
            q3, lo3, hi3 = quartile_school(xs, (3, 4))
            assert satisfies_school(xs, q1, (1, 4)) and satisfies_school(xs, lo1, (1, 4)) and satisfies_school(xs, hi1, (1, 4))
            assert satisfies_school(xs, q3, (3, 4)) and satisfies_school(xs, lo3, (3, 4)) and satisfies_school(xs, hi3, (3, 4))
            # nothing outside the interval satisfies it
            assert not satisfies_school(xs, lo1 - mp.mpf("0.01"), (1, 4)) and not satisfies_school(xs, hi1 + mp.mpf("0.01"), (1, 4))
            assert not satisfies_school(xs, lo3 - mp.mpf("0.01"), (3, 4)) and not satisfies_school(xs, hi3 + mp.mpf("0.01"), (3, 4))
            assert satisfies_school(xs, median_sorted(xs), (1, 2))


if __name__ == "__main__":
    crosscheck()
    v = build()
    from collections import Counter
    print(len(v), "vectors", dict(Counter(x["fn"] for x in v)))
