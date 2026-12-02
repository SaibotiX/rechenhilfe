"""Independent reference implementation for package p07b (wachstum).

Written from the textbook formulas for growth and decay processes, power and exponential
functions listed below, independently of tests/vectors/p07b_wachstum_expected.py.
All mathematics is done with mpmath at 40 digits and converted to float at the end.

Running this file writes tests/vectors/p07b_wachstum.verify.json (fixed random seed) and runs
self-checks (round trips: every closed-form inversion must reproduce the forward formula).

Formulas:
  growth linear       N(t) = N0 + k*t   /  N(t) = N0 - k*t                 (k in R+)
         exponentiell N(t) = N0*a^t  (a>1 Wachstum, 0<a<1 Abnahme)  |  N0*e^(lambda*t) / N0*e^(-lambda*t)
                      (a, lambda in R+, a != 1, N0 > 0)
         beschraenkt  N(t) = S - b*a^t, b = S-N0   |  S - b*e^(-lambda*t)   (Saettigungsfunktion)
                      N(t) = S + b*a^t, b = |S-N0| |  S + b*e^(-lambda*t)   (Abklingfunktion)
                      (S, a, lambda in R+, 0<a<1)  -> one formula N = S - (S-N0)*e^(-lambda*t), a = e^(-lambda)
         logistisch   N(t) = S/(1 + c*a^t) | S/(1 + c*e^(-lambda*t)),  c = (S-N0)/N0
                      (S, a, lambda in R+, 0<a<1, N0>0); inflection N = S/2 at t_w = ln(c)/lambda
  power      y = a*x^b through (x1,y1),(x2,y2): b = ln(y2/y1)/ln(x2/x1), a = y1/x1^b
  exp. fn    y = a*q^x = a*e^(mu*x), ln(q) = mu (mu<0 Zerfall); y_n = a*(1+-p)^n
  bases      a*q^t = a*2^(lambda*t) = a*e^(mu*t) = a*10^(zeta*t): lambda = log2 q, mu = ln q, zeta = lg q
  logistic   X(t) = alpha*omega/(alpha + (omega-alpha)*e^(-omega*k*t)), alpha, omega, k > 0
  processes  G(t) = k*t + G0;  X(t) = X0*e^(mu*t); VD = ln(2)/mu
             y(t) = y0*e^(-mu*t), mu > 0; HWZ = ln(2)/mu; mittlere Lebensdauer (MRT) = 1/mu;
             D = ln(10)/mu (Dezimalreduktionsdauer)
  log scale  position lg(x), decades between a and b = lg(b/a), midpoint sqrt(a*b)
"""
import json
import os
import random
import re

import mpmath as mp

mp.mp.dps = 40
LN2 = mp.log(2)
LN10 = mp.log(10)

ERR = "ERR"  # marker: the function must answer with a "Fehler: ..." string


def M(v):
    return mp.mpf(v) if not isinstance(v, mp.mpf) else v


def lg(v):
    return mp.log(v, 10)


# ----------------------------------------------------------------------------- linear

def linwachstum(N0, k, t, Nt):
    """N(t) = N0 + k*t; exactly one argument is None (= x)."""
    if [N0, k, t, Nt].count(None) != 1:
        return ERR
    if Nt is None:
        Nt = N0 + k * t
    elif N0 is None:
        N0 = Nt - k * t
    elif k is None:
        if t == 0:
            return ERR
        k = (Nt - N0) / t
    else:
        if k == 0:
            return ERR
        t = (Nt - N0) / k
    return {"N0": N0, "k": k, "t": t, "N(t)": Nt}


# ----------------------------------------------------------------------------- exponentiell

def expwachstum(N0, la, t, Nt):
    """N(t) = N0*e^(lambda*t), lambda signed (lambda<0 = Abnahme); N0 > 0 and N(t) > 0."""
    if [N0, la, t, Nt].count(None) != 1:
        return ERR
    if (N0 is not None and N0 <= 0) or (Nt is not None and Nt <= 0):
        return ERR
    if Nt is None:
        Nt = N0 * mp.exp(la * t)
    elif N0 is None:
        N0 = Nt / mp.exp(la * t)
    elif la is None:
        if t == 0:
            return ERR
        la = mp.log(Nt / N0) / t
    else:
        if la == 0:
            return ERR
        t = mp.log(Nt / N0) / la
    r = {"N0": N0, "λ": la, "t": t, "N(t)": Nt, "Faktor a=e^λ": mp.exp(la)}
    if la > 0:
        r["Verdopplungszeit"] = LN2 / la
    elif la < 0:
        r["Halbwertszeit"] = LN2 / (-la)
    return r


def expwachstuma(N0, a, t, Nt):
    """N(t) = N0*a^t; N0, a, N(t) > 0."""
    if [N0, a, t, Nt].count(None) != 1:
        return ERR
    for v in (N0, a, Nt):
        if v is not None and v <= 0:
            return ERR
    if Nt is None:
        Nt = N0 * a ** t
    elif N0 is None:
        N0 = Nt / a ** t
    elif a is None:
        if t == 0:
            return ERR
        a = (Nt / N0) ** (1 / t)
    else:
        if a == 1:
            return ERR
        t = mp.log(Nt / N0) / mp.log(a)
    lam = mp.log(a)
    r = {"N0": N0, "a": a, "t": t, "N(t)": Nt, "λ=ln(a)": lam, "Änderung p in %": (a - 1) * 100}
    if lam > 0:
        r["Verdopplungszeit"] = LN2 / lam
    elif lam < 0:
        r["Halbwertszeit"] = LN2 / (-lam)
    return r


# ----------------------------------------------------------------------------- beschraenkt

def beschrwachstum(S, N0, la, t, Nt):
    """N(t) = S - (S-N0)*e^(-lambda*t), lambda > 0.  Covers Saettigungs- and Abklingfunktion."""
    if [S, N0, la, t, Nt].count(None) != 1:
        return ERR
    if la is not None and la <= 0:
        return ERR
    if Nt is None:
        Nt = S - (S - N0) * mp.exp(-la * t)
    elif N0 is None:
        N0 = S - (S - Nt) * mp.exp(la * t)
    elif S is None:
        if t == 0:
            return ERR
        E = mp.exp(-la * t)
        S = (Nt - N0 * E) / (1 - E)
    else:
        if S == N0:
            return ERR
        r = (S - Nt) / (S - N0)
        if r <= 0:
            return ERR
        if la is None:
            if t == 0:
                return ERR
            la = -mp.log(r) / t
            if la <= 0:
                return ERR
        else:
            t = -mp.log(r) / la
    return {"S": S, "N0": N0, "λ": la, "t": t, "N(t)": Nt, "b=|S-N0|": abs(S - N0), "a=e^(-λ)": mp.exp(-la)}


# ----------------------------------------------------------------------------- logistisch

def logwachstum(S, N0, la, t, Nt):
    """N(t) = S/(1 + c*e^(-lambda*t)), c = (S-N0)/N0; S, N0, lambda, N(t) > 0."""
    if [S, N0, la, t, Nt].count(None) != 1:
        return ERR
    for v in (S, N0, la, Nt):
        if v is not None and v <= 0:
            return ERR
    if Nt is None:
        h = 1 + (S - N0) / N0 * mp.exp(-la * t)
        if h <= 0:
            return ERR
        Nt = S / h
    elif N0 is None:
        # S/N - 1 = (S/N0 - 1)*e^(-la t)  ->  S/N0 = 1 + (S/N - 1)*e^(la t)
        h = 1 + (S / Nt - 1) * mp.exp(la * t)
        if h <= 0:
            return ERR
        N0 = S / h
    elif S is None:
        if t == 0:
            return ERR
        E = mp.exp(-la * t)
        # N*(N0 + (S-N0)*E) = S*N0  ->  S*(N0 - N*E) = N*N0*(1-E)
        den = N0 - Nt * E
        if den == 0:
            return ERR
        S = Nt * N0 * (1 - E) / den
        if S <= 0:
            return ERR
    else:
        if S == N0:
            return ERR
        c = (S - N0) / N0
        r = (S / Nt - 1) / c
        if r <= 0:
            return ERR
        if la is None:
            if t == 0:
                return ERR
            la = -mp.log(r) / t
            if la <= 0:
                return ERR
        else:
            t = -mp.log(r) / la
    c = (S - N0) / N0
    res = {"S": S, "N0": N0, "λ": la, "t": t, "N(t)": Nt, "c": c, "a=e^(-λ)": mp.exp(-la)}
    if c > 0:
        res["Wendezeit tw"] = mp.log(c) / la
        res["N(tw)=S/2"] = S / 2
    else:
        res["Wendezeit tw"] = "keine (N0≥S)"
    return res


# ----------------------------------------------------------------------------- logistisch, alpha-omega form

def _logx(al, om, k, t):
    return al * om / (al + (om - al) * mp.exp(-om * k * t))


def logistischk(al, om, k, t, X):
    """X(t) = alpha*omega/(alpha + (omega-alpha)*e^(-omega*k*t)); alpha, omega, k, X > 0."""
    if [al, om, k, t, X].count(None) != 1:
        return ERR
    for v in (al, om, k, X):
        if v is not None and v <= 0:
            return ERR
    if X is None:
        h = al + (om - al) * mp.exp(-om * k * t)
        if h <= 0:
            return ERR
        X = al * om / h
    elif al is None:
        E = mp.exp(-om * k * t)
        den = om - X * (1 - E)
        if den == 0:
            return ERR
        al = X * om * E / den
        if al <= 0:
            return ERR
    elif om is None:
        if t <= 0:
            return ERR          # (t = 0: X = alpha for every omega)
        if X == al:
            om = al
        else:
            # X(omega) is strictly increasing in omega for t > 0; limit omega->0+ is al/(1+al*k*t),
            # limit omega->oo is oo.  Bisection with mpmath, then polish.
            lo_lim = al / (1 + al * k * t)
            if X <= lo_lim:
                return ERR
            lo = mp.mpf("1e-30")
            hi = max(X, al) * 2
            while _logx(al, hi, k, t) < X:
                hi *= 2
            for _ in range(400):
                mid = (lo + hi) / 2
                if _logx(al, mid, k, t) < X:
                    lo = mid
                else:
                    hi = mid
            om = (lo + hi) / 2
    else:
        if om == al:
            return ERR
        if X == om:
            return ERR
        # e^(-om k t) = al*(om-X)/(X*(om-al))
        r = X * (om - al) / (al * (om - X))
        if r <= 0:
            return ERR
        if k is None:
            if t == 0:
                return ERR
            k = mp.log(r) / (om * t)
            if k <= 0:
                return ERR
        else:
            t = mp.log(r) / (om * k)
    res = {"α": al, "ω": om, "k": k, "t": t, "X(t)": X, "λ=ω·k": om * k}
    if om > al:
        res["Wendezeit tw"] = mp.log((om - al) / al) / (om * k)
        res["X(tw)=ω/2"] = om / 2
    else:
        res["Wendezeit tw"] = "keine (α≥ω)"
    return res


# ----------------------------------------------------------------------------- exponential functions, bases

def expform(q):
    if q <= 0:
        return ERR
    mu = mp.log(q)
    r = {"Faktor q": q, "Änderung p in %": (q - 1) * 100, "μ=ln(q)": mu, "λ=log2(q)": mp.log(q, 2),
         "lg(q)": lg(q)}
    if q > 1:
        r["Verdopplungszeit"] = LN2 / mu
    elif q < 1:
        r["Halbwertszeit"] = LN2 / (-mu)
    return r


def expfunktion2p(x1, y1, x2, y2):
    """y = a*q^x through two points."""
    if x1 == x2:
        return ERR
    if y1 * y2 <= 0:
        return ERR
    q = (y2 / y1) ** (1 / (x2 - x1))
    mu = mp.log(q)
    a = y1 / q ** x1
    r = {"a": a, "q": q, "μ=ln(q)": mu, "Änderung p in %": (q - 1) * 100}
    if mu > 0:
        r["Verdopplungszeit"] = LN2 / mu
    elif mu < 0:
        r["Halbwertszeit"] = LN2 / (-mu)
        r["D=ln(10)/|μ|"] = LN10 / (-mu)
    return r


def potenzfkt2p(x1, y1, x2, y2):
    """y = a*x^b through two points."""
    if x1 <= 0 or x2 <= 0 or x1 == x2 or y1 * y2 <= 0:
        return ERR
    b = mp.log(y2 / y1) / mp.log(x2 / x1)
    return {"a": y1 / x1 ** b, "b": b}


# ----------------------------------------------------------------------------- Kenngroessen

def _kenn_table(mu):
    return {"μ (Rate > 0)": mu, "q Wachstum e^μ": mp.exp(mu), "q Zerfall e^(-μ)": mp.exp(-mu),
            "VD bzw. HWZ": LN2 / mu, "Lebensdauer 1/μ": 1 / mu, "D-Wert ln(10)/μ": LN10 / mu}


def kenngroessen(art, w):
    a = art.lower()
    if a in ("mu", "μ", "µ"):
        if w == 0:
            return ERR
        mu = abs(w)
    elif a == "q":
        if w <= 0 or w == 1:
            return ERR
        mu = abs(mp.log(w))
    elif a in ("hwz", "vd"):
        if w <= 0:
            return ERR
        mu = LN2 / w
    elif a in ("tau", "mrt"):
        if w <= 0:
            return ERR
        mu = 1 / w
    elif a == "d":
        if w <= 0:
            return ERR
        mu = LN10 / w
    else:
        return ERR
    return _kenn_table(mu)


def muausfaktor(F, t):
    """Change by the factor F within the time t: X = X0*e^(mu*t) with e^(mu*t) = F."""
    if F <= 0 or F == 1 or t <= 0:
        return ERR
    mu = mp.log(F) / t
    if mu > 0:
        return {"μ in e^(μ·t)": mu, "Verdopplungszeit": LN2 / mu, "q je Zeiteinheit": mp.exp(mu)}
    m = -mu
    return {"μ in e^(-μ·t)": m, "Halbwertszeit": LN2 / m, "Lebensdauer 1/μ": 1 / m,
            "D-Wert ln(10)/μ": LN10 / m, "q je Zeiteinheit": mp.exp(mu)}


def verdopplung(mu):
    if mu <= 0:
        return ERR
    return LN2 / mu


def halbwertszeit(mu):
    if mu == 0:
        return ERR
    return LN2 / abs(mu)


def dezimalredukt(mu):
    if mu == 0:
        return ERR
    return LN10 / abs(mu)


def lebensdauer(mu):
    if mu == 0:
        return ERR
    return 1 / abs(mu)


def sterilisation(N0, Nt, t):
    if N0 <= 0 or Nt <= 0 or t <= 0 or Nt >= N0:
        return ERR
    mu = mp.log(N0 / Nt) / t
    return {"μ in e^(-μ·t)": mu, "Halbwertszeit": LN2 / mu, "Lebensdauer 1/μ": 1 / mu,
            "D-Wert ln(10)/μ": LN10 / mu, "Zehnerpotenzen": lg(N0 / Nt), "Restanteil": Nt / N0,
            "abgetötet in %": (1 - Nt / N0) * 100}


# ----------------------------------------------------------------------------- log. Skala

def logmittel(a, b):
    if a <= 0 or b <= 0:
        return ERR
    return mp.sqrt(a * b)


def dekaden(a, b):
    if a <= 0 or b <= 0:
        return ERR
    return lg(b / a)


REF = {f.__name__: f for f in (linwachstum, expwachstum, expwachstuma, beschrwachstum, logwachstum,
                               logistischk, expform, expfunktion2p, potenzfkt2p, kenngroessen, muausfaktor,
                               verdopplung, halbwertszeit, dezimalredukt, lebensdauer, sterilisation,
                               logmittel, dekaden)}


# ============================================================================= vector generation

_NUM = re.compile(r"(?<![A-Za-z_])(\d+\.\d*|\d*\.\d+|\d+)")


def tiv(text):
    """Evaluate a calculator argument string (numbers, + - * / ^, ln, sqrt, exp, pi) exactly with mpmath."""
    if text == "x":
        return None
    if text.startswith('"'):
        return text.strip('"')
    py = _NUM.sub(lambda m: "mp.mpf('%s')" % m.group(1), text).replace("^", "**")
    return eval(py, {"mp": mp, "ln": mp.log, "sqrt": mp.sqrt, "exp": mp.exp, "pi": mp.pi,
                     "log": lambda a, b=10: mp.log(a, b)})


def fmt(v, digits=14):
    """Plain calculator decimal text with `digits` significant digits, no E-notation (as typed by a user)."""
    v = mp.mpf(v)
    if v == 0:
        return "0"
    s = mp.nstr(v, digits, strip_zeros=True, min_fixed=-mp.inf, max_fixed=mp.inf)
    if "e" in s or "E" in s:
        raise ValueError(s)
    if s.startswith("-"):
        return "-" + s[1:]
    return s


def _tol(v, rel="1e-9"):
    if abs(v) < mp.mpf("1e-7"):
        return "abs 1e-12"
    return "rel " + rel


def make(fn, args, source, rel="1e-9", only=None, skip=()):
    vals = [tiv(a) for a in args]
    res = REF[fn](*vals)
    call = "%s(%s)" % (fn, ",".join(args))
    if res == ERR:
        checks = [{"startswith": "Fehler"}]
    elif isinstance(res, dict):
        checks = []
        for lab, v in res.items():
            if only is not None and lab not in only:
                continue
            if lab in skip:
                continue
            if isinstance(v, str):
                checks.append({"label": lab, "string": v})
            else:
                checks.append({"label": lab, "value": float(v), "tol": _tol(v, rel)})
    else:
        checks = [{"value": float(res), "tol": _tol(res, rel)}]
    return {"fn": fn, "call": call, "source": "verify: " + source, "checks": checks}


def xvariants(fn, base, source, rel="1e-9", positions=None):
    """One vector per x-position: the forward formula yields the last argument; then each position is x."""
    n = len(base)
    vals = [tiv(a) for a in base]
    full = REF[fn](*vals[:-1], None)
    assert full != ERR, (fn, base)
    keys = list(full.keys())[:n]
    args_full = list(base[:-1]) + [fmt(full[keys[-1]])]
    out = []
    for i in range(n) if positions is None else positions:
        a = list(args_full)
        a[i] = "x"
        out.append(make(fn, a, "%s (x an Position %d)" % (source, i + 1), rel=rel))
    return out


def specs():
    V = []
    rnd = random.Random(20261202)

    def rv(lo, hi, nd=3):
        return fmt(round(rnd.uniform(lo, hi), nd))

    # ------------------------------------------------------------------ linwachstum
    fn = "linwachstum"
    V.append(make(fn, ["30", "0.9", "100", "x"], "G(t)=k*t+G0"))
    V.append(make(fn, ["50", "3", "12", "x"], "lineares Wachstum"))
    V.append(make(fn, ["50", "-3", "12", "x"], "lineare Abnahme N0-k*t"))
    V.append(make(fn, ["50", "-3", "x", "0"], "lineare Abnahme: Bestand 0"))
    V.append(make(fn, ["40", "x", "90", "112"], "k=dG/dt aus (10;40),(100;112)"))
    V.append(make(fn, ["x", "0.8", "10", "40"], "G0 aus k=0.8 und (10;40)"))
    V.append(make(fn, ["1/3", "2/7", "x", "5"], "exakte Brueche"))
    V.append(make(fn, ["-12.5", "0.25", "-8", "x"], "negative Werte"))
    V.append(make(fn, ["10^6", "-2.5*10^3", "x", "0"], "grosse Werte"))
    V.append(make(fn, ["0", "0", "5", "x"], "k=0: konstant"))
    for _ in range(3):
        V += xvariants(fn, [rv(-50, 500), rv(-20, 20), rv(0.5, 50), None][:3] + ["x"], "Zufall")
    V.append(make(fn, ["5", "x", "0", "7"], "Fehler: t=0, k gesucht"))
    V.append(make(fn, ["5", "0", "x", "7"], "Fehler: k=0, t gesucht"))
    V.append(make(fn, ["x", "x", "3", "7"], "Fehler: zwei x"))
    V.append(make(fn, ["1", "2", "3", "4"], "Fehler: kein x"))

    # ------------------------------------------------------------------ expwachstum
    fn = "expwachstum"
    V.append(make(fn, ["2", "0.25", "8", "x"], "X(t)=X0*e^(mu*t)"))
    V.append(make(fn, ["2", "0.25", "x", "100"], "Zeit bis Zielwert"))
    V.append(make(fn, ["200", "0.03", "10", "x"], "N0*e^(lambda*t)"))
    V.append(make(fn, ["200", "-0.1", "5", "x"], "N0*e^(-lambda*t), lambda=0.1"))
    V.append(make(fn, ["1000", "-0.05", "30", "x"], "y0*e^(-mu*t)"))
    V.append(make(fn, ["1", "x", "5730", "0.5"], "HWZ=5730 -> mu"))
    V.append(make(fn, ["1", "-ln(2)/5730", "10000", "x"], "Restanteil nach 10000"))
    V.append(make(fn, ["1", "-0.05", "30", "x"], "Restanteil e^(-mu*t)"))
    for xx in ("0", "10", "20", "24"):
        V.append(make(fn, ["0.4", "0.1396", xx, "x"], "Wertetabelle x=%s" % xx))
    V.append(make(fn, ["0.4", "0.1396", "x", "5"], "y(x)=5 -> x=18.09"))
    V.append(make(fn, ["3.068046851212494", "0.09364583266600589", "24", "x"], "X(24)"))
    V.append(make(fn, ["3.7*(12.5/3.7)^(-2/13)", "ln(12.5/3.7)/13", "x", "15"],
                  "t fuer 15 g/L"))
    V.append(make(fn, ["3*10^5", "-ln(3/1.8)/20", "x", "10^(-3)"], "Zeit bis 10^-3 Zellen"))
    V.append(make(fn, ["1", "-ln(1/0.15)/12", "10", "x"], "X(10) Stufe 1"))
    V.append(make(fn, ["1", "-ln(1/0.15)/12", "50", "x"], "X(50) mit Stufe-1-Rate"))
    V.append(make(fn, ["0.15", "-ln(0.15/(2*10^(-4)))/24", "x", "0.01"], "1 % in Stufe 2 (+12 min)"))
    for i in ("1", "2", "3"):
        V.append(make(fn, ["1000", "-0.5", "x", "1000-%s" % i],
                      "Lebensdauer t_%s des %s. Keims" % (i, i)))
    V.append(make(fn, ["1", "-ln(10)/2", "12", "x"], "Restanteil 10^(-t/D), D=2, t=12"))
    V.append(make(fn, ["1", "ln(0.88)", "1", "x"], "q aus mu<0: e^(ln 0.88)=0.88"))
    V.append(make(fn, ["0.4", "0.1396", "1", "x"], "Faktor e^mu pro Einheit"))
    V.append(make(fn, ["1", "ln(2)", "x", "8"], "exakt: 2^t=8 -> t=3"))
    V.append(make(fn, ["5", "1/4", "-4", "x"], "negatives t"))
    V.append(make(fn, ["7", "x", "3", "7"], "N(t)=N0 -> lambda=0 (kein VD/HWZ)"))
    V.append(make(fn, ["10^9", "-2.3", "x", "1"], "grosse Werte"))
    for _ in range(3):
        V += xvariants(fn, [rv(0.5, 900), rv(-0.9, 0.9, 4), rv(0.5, 30), "x"], "Zufall")
    V.append(make(fn, ["0", "0.1", "5", "x"], "Fehler: N0=0"))
    V.append(make(fn, ["-5", "0.1", "5", "x"], "Fehler: N0<0"))
    V.append(make(fn, ["5", "0.1", "x", "-2"], "Fehler: N(t)<0"))
    V.append(make(fn, ["5", "x", "0", "7"], "Fehler: t=0, lambda gesucht"))
    V.append(make(fn, ["5", "0", "x", "7"], "Fehler: lambda=0, t gesucht"))
    V.append(make(fn, ["x", "0.1", "x", "7"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ expwachstuma
    fn = "expwachstuma"
    V.append(make(fn, ["200", "1.05", "10", "x"], "N0*a^t, a>1"))
    V.append(make(fn, ["200", "0.9", "5", "x"], "N0*a^t, 0<a<1"))
    V.append(make(fn, ["200", "0.9", "x", "50"], "Zeit bis Zielwert"))
    V.append(make(fn, ["200", "x", "5", "260"], "a aus zwei Werten"))
    V.append(make(fn, ["0.4", "1.135", "5", "x"], "y=a*q^x"))
    V.append(make(fn, ["100", "1+0.05", "10", "x"], "y_n=a*(1+p)^n"))
    V.append(make(fn, ["100", "1-0.12", "8", "x"], "y_n=a*(1-p)^n"))
    V.append(make(fn, ["x", "1.08", "11", "1398.98"], "K0 aus q=1.08", rel="1e-9"))
    V.append(make(fn, ["600", "1.08", "18", "x"], "Kontrolle K18"))
    V.append(make(fn, ["1398.98", "x", "7", "2397.61"], "q aus 7 Jahren"))
    V.append(make(fn, ["1", "0.15^(1/12)", "50", "x"], "0.15^(50/12)"))
    V.append(make(fn, ["0.4", "1.135", "10", "x"], "X(10)"))
    V.append(make(fn, ["5", "0.5", "10", "x"], "a*q^x -> 0 fuer 0<q<1"))
    V.append(make(fn, ["1", "2", "63", "x"], "W_63=2^63"))
    V.append(make(fn, ["3", "1/2", "x", "3/8"], "exakt: (1/2)^t=1/8 -> t=3"))
    V.append(make(fn, ["5", "2", "-3", "x"], "negatives t"))
    V.append(make(fn, ["5", "1", "4", "x"], "a=1 (konstant)"))
    for _ in range(3):
        V += xvariants(fn, [rv(0.5, 900), rv(0.3, 2.5, 4), rv(0.5, 30), "x"], "Zufall")
    V.append(make(fn, ["5", "1", "x", "7"], "Fehler: a=1, t gesucht"))
    V.append(make(fn, ["5", "x", "0", "7"], "Fehler: t=0, a gesucht"))
    V.append(make(fn, ["5", "-2", "3", "x"], "Fehler: a<0"))
    V.append(make(fn, ["0", "1.1", "3", "x"], "Fehler: N0=0"))
    V.append(make(fn, ["5", "1.1", "x", "0"], "Fehler: N(t)=0"))
    V.append(make(fn, ["5", "1.1", "3", "7"], "Fehler: kein x"))

    # ------------------------------------------------------------------ beschrwachstum
    fn = "beschrwachstum"
    V.append(make(fn, ["100", "20", "0.2", "5", "x"], "Saettigungsfunktion e-Form"))
    V.append(make(fn, ["100", "20", "-ln(0.8)", "5", "x"], "Saettigungsfunktion a-Form a=0.8"))
    V.append(make(fn, ["20", "90", "-ln(0.8)", "5", "x"], "Abklingfunktion a-Form"))
    V.append(make(fn, ["20", "90", "0.1", "10", "x"], "Abklingfunktion e-Form"))
    V.append(make(fn, ["100", "20", "0.2", "x", "90"], "Zeit bis Zielwert"))
    V.append(make(fn, ["100", "20", "0.2", "x", "10"], "N(t) vor t=0 -> negatives t"))
    V.append(make(fn, ["-5", "20", "0.3", "x", "0"], "Abkuehlung auf -5 Grad (S negativ)"))
    V.append(make(fn, ["x", "20", "0.2", "5", "70.5696447062846"], "S gesucht (Saettigung)"))
    V.append(make(fn, ["x", "90", "0.1", "10", "45.75156088200096"], "S gesucht (Abklingen)"))
    V.append(make(fn, ["100", "x", "0.2", "5", "70.5696447062846"], "N0 gesucht"))
    V.append(make(fn, ["100", "20", "x", "5", "70.5696447062846"], "lambda gesucht"))
    V.append(make(fn, ["100", "20", "1/5", "5", "x"], "exakte Eingabe"))
    for _ in range(3):
        V += xvariants(fn, [rv(50, 900), rv(0, 40), rv(0.05, 0.9, 4), rv(0.5, 20), "x"], "Zufall Wachstum")
    for _ in range(2):
        V += xvariants(fn, [rv(-30, 30), rv(50, 120), rv(0.05, 0.9, 4), rv(0.5, 20), "x"], "Zufall Abnahme")
    V.append(make(fn, ["100", "20", "0", "5", "x"], "Fehler: lambda=0"))
    V.append(make(fn, ["100", "20", "-0.2", "5", "x"], "Fehler: lambda<0"))
    V.append(make(fn, ["100", "20", "0.2", "x", "100"], "Fehler: N(t)=S wird nie erreicht"))
    V.append(make(fn, ["100", "20", "0.2", "x", "120"], "Fehler: N(t) jenseits von S"))
    V.append(make(fn, ["100", "100", "0.2", "x", "100"], "Fehler: S=N0"))
    V.append(make(fn, ["100", "20", "x", "5", "10"], "Fehler: lambda waere negativ"))
    V.append(make(fn, ["x", "20", "0.2", "0", "30"], "Fehler: t=0, S gesucht"))
    V.append(make(fn, ["100", "20", "x", "0", "30"], "Fehler: t=0, lambda gesucht"))
    V.append(make(fn, ["x", "20", "0.2", "x", "30"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ logwachstum
    fn = "logwachstum"
    V.append(make(fn, ["1000", "50", "0.4", "6", "x"], "logistisch e-Form, Wendepunkt"))
    V.append(make(fn, ["1000", "50", "-ln(0.7)", "6", "x"], "logistisch a-Form a=0.7"))
    V.append(make(fn, ["1000", "50", "0.4", "x", "900"], "Zeit bis Zielwert"))
    V.append(make(fn, ["1000", "50", "0.4", "ln(19)/0.4", "x"], "N(tw)=S/2"))
    V.append(make(fn, ["1", "0.005", "1", "5", "x"], "Graph in der Form S/(1+c*e^(-lambda*t)) (S=1, N0=0.005, lambda=1)", rel="1e-9"))
    V.append(make(fn, ["x", "50", "0.4", "6", "367.15556811467656"], "S gesucht"))
    V.append(make(fn, ["1000", "x", "0.4", "6", "367.15556811467656"], "N0 gesucht"))
    V.append(make(fn, ["1000", "50", "x", "6", "367.15556811467656"], "lambda gesucht"))
    V.append(make(fn, ["100", "400", "0.5", "2", "x"], "N0>S: logistische Abnahme, keine Wendestelle"))
    V.append(make(fn, ["100", "400", "0.5", "x", "150"], "N0>S: t gesucht"))
    V.append(make(fn, ["100", "80", "0.5", "1", "x"], "c<1: Wendezeit negativ"))
    V.append(make(fn, ["100", "100", "0.5", "3", "x"], "N0=S: konstant, c=0"))
    V.append(make(fn, ["1000", "50", "2/5", "6", "x"], "exakte Eingabe"))
    for _ in range(3):
        V += xvariants(fn, [rv(200, 2000), rv(1, 100), rv(0.05, 0.9, 4), rv(0.5, 15), "x"], "Zufall")
    V.append(make(fn, ["0", "50", "0.4", "6", "x"], "Fehler: S=0"))
    V.append(make(fn, ["1000", "0", "0.4", "6", "x"], "Fehler: N0=0"))
    V.append(make(fn, ["1000", "50", "-0.4", "6", "x"], "Fehler: lambda<0"))
    V.append(make(fn, ["1000", "50", "0.4", "x", "1000"], "Fehler: N(t)=S nie erreicht"))
    V.append(make(fn, ["1000", "50", "0.4", "x", "1200"], "Fehler: N(t) jenseits von S"))
    V.append(make(fn, ["1000", "50", "x", "6", "40"], "Fehler: lambda waere negativ"))
    V.append(make(fn, ["x", "50", "0.4", "6", "3000"], "Fehler: S waere negativ (schneller als exponentiell)"))
    V.append(make(fn, ["1000", "50", "0.4", "x", "x"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ logistischk
    fn = "logistischk"
    V.append(make(fn, ["10", "500", "0.001", "5", "x"], "eigener Fall X(5)"))
    V.append(make(fn, ["10", "500", "0.001", "x", "250"], "t fuer X1=250"))
    V.append(make(fn, ["10", "500", "0.001", "0", "x"], "X(0)=alpha"))
    V.append(make(fn, ["10", "500", "0.001", "10^4", "x"], "Grenzwert omega", rel="1e-9"))
    for tt in ("5", "10"):
        V.append(make(fn, ["0.005", "1", "1", tt, "x"], "Graph alpha=0.005, omega=1, k=1, t=%s" % tt))
    V.append(make(fn, ["0.005", "1", "1", "x", "0.5"], "Graph X=0.5 bei t=ln(199)"))
    V.append(make(fn, ["x", "500", "0.001", "5", "99.55865781254433"], "alpha gesucht"))
    V.append(make(fn, ["10", "x", "0.001", "5", "99.55865781254433"], "omega gesucht (numerisch, X>alpha)", rel="1e-8"))
    V.append(make(fn, ["10", "500", "x", "5", "99.55865781254433"], "k gesucht"))
    V.append(make(fn, ["400", "x", "0.002", "1.5", "250"], "omega gesucht (numerisch, X<alpha)", rel="1e-8"))
    V.append(make(fn, ["400", "x", "0.002", "1.5", "300.25"], "omega gesucht (numerisch, X<alpha, nahe alpha)", rel="1e-8"))
    V.append(make(fn, ["400", "100", "0.002", "3", "x"], "alpha>omega: Abnahme, keine Wendestelle"))
    V.append(make(fn, ["400", "100", "0.002", "x", "150"], "alpha>omega: t gesucht"))
    V.append(make(fn, ["10", "x", "0.001", "5", "10"], "omega gesucht, X=alpha -> omega=alpha"))
    V.append(make(fn, ["1/2", "3/2", "1/4", "2", "x"], "exakte Eingabe"))
    for _ in range(3):
        V += xvariants(fn, [rv(1, 100), rv(150, 900), rv(0.0005, 0.003, 5), rv(0.5, 10), "x"], "Zufall",
                       rel="1e-8")
    V.append(make(fn, ["400", "x", "0.002", "1.5", "200"], "Fehler: omega gesucht, X zu klein (X <= alpha/(1+alpha*k*t))"))
    V.append(make(fn, ["10", "x", "0.001", "0", "50"], "Fehler: omega gesucht, t=0"))
    V.append(make(fn, ["10", "x", "0.001", "-2", "50"], "Fehler: omega gesucht, t<0"))
    V.append(make(fn, ["0", "500", "0.001", "5", "x"], "Fehler: alpha=0"))
    V.append(make(fn, ["10", "500", "0", "5", "x"], "Fehler: k=0"))
    V.append(make(fn, ["10", "500", "0.001", "x", "500"], "Fehler: X=omega nie erreicht"))
    V.append(make(fn, ["10", "500", "0.001", "x", "600"], "Fehler: X jenseits von omega"))
    V.append(make(fn, ["10", "10", "0.001", "x", "10"], "Fehler: alpha=omega"))
    V.append(make(fn, ["10", "500", "x", "5", "5"], "Fehler: k waere negativ"))
    V.append(make(fn, ["10", "500", "0.001", "x", "x"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ expform
    fn = "expform"
    V.append(make(fn, ["1.135"], "lambda=log2, mu=ln, zeta=lg"))
    V.append(make(fn, ["0.88"], "Zerfall q=0.88 -> mu<0"))
    V.append(make(fn, ["1.05"], "Verdopplungszeit a=1.05"))
    V.append(make(fn, ["exp(-0.1)"], "Halbwertszeit lambda=0.1"))
    V.append(make(fn, ["2"], "exakt q=2: VD=1"))
    V.append(make(fn, ["1/2"], "exakt q=1/2: HWZ=1"))
    V.append(make(fn, ["10"], "q=10: lg(q)=1"))
    V.append(make(fn, ["1"], "q=1: keine Aenderung"))
    V.append(make(fn, ["1000"], "grosser Faktor"))
    V.append(make(fn, ["0.001"], "kleiner Faktor"))
    for _ in range(3):
        V.append(make(fn, [rv(0.05, 3, 4)], "Zufall"))
    V.append(make(fn, ["0"], "Fehler: q=0"))
    V.append(make(fn, ["-1.1"], "Fehler: q<0"))

    # ------------------------------------------------------------------ expfunktion2p
    fn = "expfunktion2p"
    V.append(make(fn, ["2", "3.7", "15", "12.5"], "mu, VD, X0"))
    V.append(make(fn, ["2", "3", "10", "48"], "zwei Messpunkte"))
    V.append(make(fn, ["2", "12", "5", "96"], "Exponentialfunktion durch 2 Punkte"))
    V.append(make(fn, ["11", "1398.98", "18", "2397.61"], "K0 und q", rel="1e-8"))
    V.append(make(fn, ["0", "200", "5", "260"], "a aus zwei Werten"))
    V.append(make(fn, ["0", "1", "12", "0.15"], "Stufe 1"))
    V.append(make(fn, ["12", "0.15", "36", "2*10^(-4)"], "Stufe 2"))
    V.append(make(fn, ["36", "2*10^(-4)", "50", "7*10^(-5)"], "Stufe 3"))
    V.append(make(fn, ["0", "0.4", "10", "0.4*exp(1.396)"], "y=0.4*e^(0.1396x)"))
    V.append(make(fn, ["15", "12.5", "2", "3.7"], "Punkte in umgekehrter Reihenfolge"))
    V.append(make(fn, ["-3", "-2", "4", "-16"], "beide y negativ (a<0)"))
    V.append(make(fn, ["1", "5", "3", "5"], "gleiche y: q=1"))
    V.append(make(fn, ["1/2", "1/3", "5/2", "3"], "exakte Brueche"))
    for _ in range(3):
        V.append(make(fn, [rv(-5, 5), rv(0.1, 50), rv(6, 20), rv(0.1, 50)], "Zufall"))
    V.append(make(fn, ["2", "3", "2", "5"], "Fehler: x1=x2"))
    V.append(make(fn, ["1", "3", "2", "-5"], "Fehler: verschiedene Vorzeichen"))
    V.append(make(fn, ["1", "0", "2", "5"], "Fehler: y1=0"))

    # ------------------------------------------------------------------ potenzfkt2p
    fn = "potenzfkt2p"
    V.append(make(fn, ["9", "9", "25", "15"], "y=3*sqrt(x)"))
    V.append(make(fn, ["2", "40", "6", "1080"], "y=5*x^3"))
    V.append(make(fn, ["1", "2", "4", "16"], "Beispiel"))
    V.append(make(fn, ["2", "3", "8", "0.75"], "b<0"))
    V.append(make(fn, ["2", "12", "8", "192"], "doppeltlog. Diagramm"))
    V.append(make(fn, ["4*pi", "4*pi/3", "16*pi", "32*pi/3"], "V(O)=a*O^b Kugel"))
    V.append(make(fn, ["0.5", "-2", "3", "-0.25"], "negative y-Werte"))
    V.append(make(fn, ["3", "7", "12", "7"], "gleiche y: b=0"))
    V.append(make(fn, ["1/4", "1/2", "9", "3"], "exakte Brueche"))
    for _ in range(3):
        V.append(make(fn, [rv(0.1, 5), rv(0.1, 50), rv(6, 30), rv(0.1, 50)], "Zufall"))
    V.append(make(fn, ["0", "1", "2", "3"], "Fehler: x1=0"))
    V.append(make(fn, ["-1", "1", "2", "3"], "Fehler: x1<0"))
    V.append(make(fn, ["2", "1", "2", "3"], "Fehler: x1=x2"))
    V.append(make(fn, ["1", "1", "2", "-3"], "Fehler: verschiedene Vorzeichen"))

    # ------------------------------------------------------------------ kenngroessen
    fn = "kenngroessen"
    V.append(make(fn, ['"hwz"', "6"], "MRT aus HWZ=6"))
    V.append(make(fn, ['"mu"', "0.25"], "VD aus mu=0.25"))
    V.append(make(fn, ['"vd"', "20"], "mu aus VD=20"))
    V.append(make(fn, ['"hwz"', "5730"], "mu aus HWZ=5730"))
    V.append(make(fn, ['"d"', "2"], "aus D=2: mu, HWZ, Lebensdauer"))
    V.append(make(fn, ['"d"', "5"], "D=5 s -> Lebensdauer"))
    V.append(make(fn, ['"mu"', "0.5"], "Lebensdauer, D"))
    V.append(make(fn, ['"tau"', "2"], "mittlere Lebensdauer 2 -> mu=0.5"))
    V.append(make(fn, ['"q"', "1.135"], "q=1.135"))
    V.append(make(fn, ['"q"', "0.88"], "q=0.88 (Zerfall)"))
    V.append(make(fn, ['"mu"', "-0.05"], "Schreibweise mu<0 (Zerfall)"))
    V.append(make(fn, ['"HWZ"', "6"], "Grossschreibung"))
    V.append(make(fn, ['"μ"', "0.5"], "griechisches mu (U+03BC)"))
    V.append(make(fn, ['"µ"', "0.5"], "Mikro-Zeichen (U+00B5)"))
    V.append(make(fn, ['"vd"', "ln(2)/0.1396"], "VD -> mu=0.1396"))
    V.append(make(fn, ['"mu"', "1/8"], "exakte Eingabe"))
    V.append(make(fn, ['"hwz"', "0"], "Fehler: HWZ=0"))
    V.append(make(fn, ['"d"', "-3"], "Fehler: D<0"))
    V.append(make(fn, ['"q"', "1"], "Fehler: q=1"))
    V.append(make(fn, ['"q"', "-2"], "Fehler: q<0"))
    V.append(make(fn, ['"mu"', "0"], "Fehler: mu=0"))
    V.append(make(fn, ['"xyz"', "3"], "Fehler: unbekannte art"))

    # ------------------------------------------------------------------ muausfaktor
    fn = "muausfaktor"
    V.append(make(fn, ["8", "21"], "8 Flaschen in 21 d"))
    V.append(make(fn, ["10", "21"], "10 Flaschen in 21 d"))
    V.append(make(fn, ["10^(-6)", "30"], "6 Zehnerpotenzen in 30 s"))
    V.append(make(fn, ["1.8/3", "20"], "von 3*10^5 auf 1.8*10^5 in 20 s"))
    V.append(make(fn, ["2", "5"], "exakt: Verdopplung in 5 -> VD=5"))
    V.append(make(fn, ["1/2", "5"], "exakt: Halbierung in 5 -> HWZ=5"))
    V.append(make(fn, ["0.15", "12"], "Stufe 1"))
    for _ in range(3):
        V.append(make(fn, [rv(0.01, 50), rv(0.5, 40)], "Zufall"))
    V.append(make(fn, ["1", "5"], "Fehler: F=1"))
    V.append(make(fn, ["0", "5"], "Fehler: F=0"))
    V.append(make(fn, ["-2", "5"], "Fehler: F<0"))
    V.append(make(fn, ["2", "0"], "Fehler: t=0"))
    V.append(make(fn, ["2", "-3"], "Fehler: t<0"))

    # ------------------------------------------------------------------ verdopplung / halbwertszeit / dezimalredukt / lebensdauer
    fn = "verdopplung"
    V.append(make(fn, ["0.25"], "VD"))
    V.append(make(fn, ["0.1396"], "VD etwa 5"))
    V.append(make(fn, ["0.09364583266600589"], "VD"))
    V.append(make(fn, ["ln(8)/21"], "VD=7 d"))
    V.append(make(fn, ["ln(1.05)"], "Verdopplungszeit a=1.05"))
    V.append(make(fn, ["ln(2)"], "exakt: VD=1"))
    V.append(make(fn, ["10^(-5)"], "kleines mu"))
    V.append(make(fn, ["0"], "Fehler: mu=0"))
    V.append(make(fn, ["-0.3"], "Fehler: mu<0"))
    fn = "halbwertszeit"
    V.append(make(fn, ["0.05"], "HWZ"))
    V.append(make(fn, ["0.1"], "Halbwertszeit lambda=0.1"))
    V.append(make(fn, ["0.025541281188299535"], "HWZ"))
    V.append(make(fn, ["ln(10)/5"], "HWZ"))
    V.append(make(fn, ["ln(1/0.15)/12"], "Stufe 1"))
    V.append(make(fn, ["-0.05"], "mu<0 (Schreibweise e^(mu*x)) -> Betrag"))
    V.append(make(fn, ["ln(2)/3"], "exakt: HWZ=3"))
    V.append(make(fn, ["0"], "Fehler: mu=0"))
    fn = "dezimalredukt"
    V.append(make(fn, ["0.5"], "D"))
    V.append(make(fn, ["0.025541281188299535"], "D"))
    V.append(make(fn, ["ln(1/0.15)/12"], "Stufe 1"))
    V.append(make(fn, ["ln(10)/5"], "D=5"))
    V.append(make(fn, ["-0.5"], "mu<0 -> Betrag"))
    V.append(make(fn, ["10^3"], "grosses mu"))
    V.append(make(fn, ["0"], "Fehler: mu=0"))
    fn = "lebensdauer"
    V.append(make(fn, ["0.5"], "mittlere Lebensdauer"))
    V.append(make(fn, ["ln(2)/6"], "MRT aus HWZ=6"))
    V.append(make(fn, ["0.025541281188299535"], "mittlere Ueberlebensdauer"))
    V.append(make(fn, ["ln(10)/5"], "mittlere Lebensdauer"))
    V.append(make(fn, ["-4"], "mu<0 -> Betrag"))
    V.append(make(fn, ["1/3"], "exakt"))
    V.append(make(fn, ["0"], "Fehler: mu=0"))

    # ------------------------------------------------------------------ sterilisation
    fn = "sterilisation"
    V.append(make(fn, ["3*10^5", "1.8*10^5", "20"], "Beispiel"))
    V.append(make(fn, ["1", "10^(-6)", "30"], "6 Zehnerpotenzen in 30 s"))
    V.append(make(fn, ["1", "0.15", "12"], "Stufe 1"))
    V.append(make(fn, ["0.15", "2*10^(-4)", "24"], "Stufe 2"))
    V.append(make(fn, ["2*10^(-4)", "7*10^(-5)", "14"], "Stufe 3"))
    V.append(make(fn, ["1", "7*10^(-5)", "50"], "Restanteil 7*10^-5 = 0.007 %"))
    V.append(make(fn, ["1000", "223.1301601484298", "30"], "y(30) von 1000 -> mu=0.05"))
    V.append(make(fn, ["1000", "500", "3"], "exakt: Halbierung in 3"))
    V.append(make(fn, ["10^8", "1", "60"], "grosse Keimzahl"))
    for _ in range(2):
        V.append(make(fn, [rv(100, 10000, 1), rv(1, 99, 2), rv(1, 60)], "Zufall"))
    V.append(make(fn, ["3*10^5", "1.2*10^5", "0"], "Fehler: t=0"))
    V.append(make(fn, ["100", "100", "5"], "Fehler: keine Abnahme"))
    V.append(make(fn, ["100", "150", "5"], "Fehler: Zunahme"))
    V.append(make(fn, ["100", "0", "5"], "Fehler: N(t)=0"))
    V.append(make(fn, ["-100", "10", "5"], "Fehler: N0<0"))

    # ------------------------------------------------------------------ logmittel / dekaden
    fn = "logmittel"
    V.append(make(fn, ["1", "100"], "Mitte 1..100"))
    V.append(make(fn, ["2", "50"], "Mitte 2..50"))
    V.append(make(fn, ["0.1", "1000"], "Skala 10^-1..10^3"))
    V.append(make(fn, ["3", "5"], "sqrt(15)"))
    V.append(make(fn, ["10^(-5)", "10^7"], "grosser Bereich"))
    V.append(make(fn, ["50", "2"], "vertauschte Reihenfolge"))
    V.append(make(fn, ["0", "5"], "Fehler: a=0"))
    V.append(make(fn, ["4", "-9"], "Fehler: b<0"))
    fn = "dekaden"
    V.append(make(fn, ["0.1", "1000"], "4 Dekaden"))
    V.append(make(fn, ["0.1", "100"], "3 Dekaden 10^-1..10^2"))
    V.append(make(fn, ["1", "4"], "Abstand 1..4"))
    V.append(make(fn, ["5", "20"], "Abstand 5..20"))
    for xx in ("0.1", "1.5", "3", "50", "1000"):
        V.append(make(fn, ["1", xx], "Position lg(%s) auf der log. Skala" % xx))
    V.append(make(fn, ["0.4", "11.405654807099015"], "Wertebereich y(0)..y(24)"))
    V.append(make(fn, ["1000", "0.1"], "umgekehrte Reihenfolge: negativ"))
    V.append(make(fn, ["7", "7"], "gleiche Werte: 0"))
    V.append(make(fn, ["0", "10"], "Fehler: a=0"))
    V.append(make(fn, ["1", "-10"], "Fehler: b<0"))
    return V


def build():
    vecs = specs()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors", "p07b_wachstum.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return out, len(vecs)


# ============================================================================= self-checks

def crosscheck():
    def close(a, b, rel=mp.mpf("1e-25")):
        return abs(a - b) <= rel * max(1, abs(a), abs(b))

    rnd = random.Random(7)
    for _ in range(200):
        N0, k, t = [mp.mpf(rnd.uniform(-50, 50)) for _ in range(3)]
        Nt = linwachstum(N0, k, t, None)["N(t)"]
        assert close(linwachstum(None, k, t, Nt)["N0"], N0)
        assert close(linwachstum(N0, None, t, Nt)["k"], k)
        assert close(linwachstum(N0, k, None, Nt)["t"], t)
        N0, la, t = mp.mpf(rnd.uniform(0.1, 50)), mp.mpf(rnd.uniform(-1, 1)), mp.mpf(rnd.uniform(-10, 10))
        Nt = expwachstum(N0, la, t, None)["N(t)"]
        assert close(expwachstum(None, la, t, Nt)["N0"], N0)
        assert close(expwachstum(N0, None, t, Nt)["λ"], la)
        assert close(expwachstum(N0, la, None, Nt)["t"], t)
        a = mp.mpf(rnd.uniform(0.2, 3))
        Nt = expwachstuma(N0, a, t, None)["N(t)"]
        assert close(Nt, N0 * mp.exp(mp.log(a) * t))
        assert close(expwachstuma(N0, None, t, Nt)["a"], a)
        assert close(expwachstuma(N0, a, None, Nt)["t"], t)
        S, N0, la, t = (mp.mpf(rnd.uniform(-50, 200)), mp.mpf(rnd.uniform(-50, 200)), mp.mpf(rnd.uniform(0.01, 1)),
                        mp.mpf(rnd.uniform(0.1, 10)))
        Nt = beschrwachstum(S, N0, la, t, None)["N(t)"]
        # a-form: S - b*a^t with b = S-N0 (N0<S) resp. S + b*a^t with b = |S-N0| (N0>S), a = e^(-la)
        b, aa = abs(S - N0), mp.exp(-la)
        assert close(Nt, S - b * aa ** t if N0 < S else S + b * aa ** t)
        assert close(beschrwachstum(None, N0, la, t, Nt)["S"], S, mp.mpf("1e-20"))
        assert close(beschrwachstum(S, None, la, t, Nt)["N0"], N0)
        assert close(beschrwachstum(S, N0, None, t, Nt)["λ"], la, mp.mpf("1e-20"))
        assert close(beschrwachstum(S, N0, la, None, Nt)["t"], t, mp.mpf("1e-20"))
        S, N0 = mp.mpf(rnd.uniform(1, 2000)), mp.mpf(rnd.uniform(1, 2000))
        Nt = logwachstum(S, N0, la, t, None)["N(t)"]
        c = (S - N0) / N0
        assert close(Nt, S / (1 + c * mp.exp(-la * t)))
        assert close(logwachstum(None, N0, la, t, Nt)["S"], S, mp.mpf("1e-18"))
        assert close(logwachstum(S, None, la, t, Nt)["N0"], N0, mp.mpf("1e-18"))
        if S != N0:
            assert close(logwachstum(S, N0, None, t, Nt)["λ"], la, mp.mpf("1e-18"))
            assert close(logwachstum(S, N0, la, None, Nt)["t"], t, mp.mpf("1e-18"))
        al, om, kk, t = (mp.mpf(rnd.uniform(1, 500)), mp.mpf(rnd.uniform(1, 500)), mp.mpf(rnd.uniform(1e-4, 3e-3)),
                         mp.mpf(rnd.uniform(0.1, 10)))
        X = logistischk(al, om, kk, t, None)["X(t)"]
        # alpha-omega form == S/(1+c*e^(-lambda*t)) with S=omega, N0=alpha, lambda=omega*k
        assert close(X, logwachstum(om, al, om * kk, t, None)["N(t)"])
        assert close(logistischk(None, om, kk, t, X)["α"], al, mp.mpf("1e-18"))
        assert close(logistischk(al, None, kk, t, X)["ω"], om, mp.mpf("1e-18"))
        assert close(logistischk(al, om, None, t, X)["k"], kk, mp.mpf("1e-18"))
        assert close(logistischk(al, om, kk, None, X)["t"], t, mp.mpf("1e-18"))
    # known results of the worked examples
    assert abs(float(expwachstum(mp.mpf(2), mp.mpf("0.25"), mp.mpf(8), None)["N(t)"]) - 14.7781121978613) < 1e-12
    assert abs(float(logistischk(mp.mpf(10), mp.mpf(500), mp.mpf("0.001"), None, mp.mpf(250))["t"])
               - 7.783640596221253) < 1e-12
    e = expform(mp.mpf("1.135"))
    assert abs(float(e["λ=log2(q)"]) - 0.1826922975161903) < 1e-15
    assert abs(float(e["lg(q)"]) - 0.05499586152914153) < 1e-15
    s = sterilisation(mp.mpf(3e5), mp.mpf(1.8e5), mp.mpf(20))
    assert abs(float(s["D-Wert ln(10)/μ"]) - 90.15151103887696) < 1e-10
    p = potenzfkt2p(4 * mp.pi, 4 * mp.pi / 3, 16 * mp.pi, 32 * mp.pi / 3)
    assert abs(float(p["a"]) - 0.09403159725795938) < 1e-15 and abs(float(p["b"]) - 1.5) < 1e-15
    return True


if __name__ == "__main__":
    crosscheck()
    path, n = build()
    print("self-checks OK; wrote", n, "vectors to", os.path.normpath(path))
