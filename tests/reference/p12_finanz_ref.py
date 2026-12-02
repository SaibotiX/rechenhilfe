"""Independent reference implementation for package p12 (finanz).

Written from the textbook formulas of financial mathematics (interest, annuities, amortisation,
investment appraisal, comparison of payments), independently of p12_finanz_expected.py.  All
mathematics is done with mpmath at 50 digits (inputs are parsed exactly) and converted to float
only at the end.  Root finding (i of an annuity, internal rate) is done by bisection on monotone
payment sums / by mp.polyroots - never with the closed forms that cancel near q = 1.

Running this file writes tests/vectors/p12_finanz.verify.json (fixed random seed) and runs
self-checks (round trips of every inversion; closed forms against explicit payment sums;
amortisation schedules against month-by-month bookkeeping).

Formulas:
  interest  einfache Verzinsung  Kn = K0*(1 + i*n)
            Zinseszinsen         Kn = K0*(1 + i)^n
            unterjaehrig         Kn = K0*(1 + i_m)^(n*m);  aequivalent: i_m = m-th root(1+i) - 1,
                                 i = (1 + i_m)^m - 1
            Rente (q = 1+i, Rentenperiode = Zinsperiode)
                                 E_nach = R*(q^n-1)/(q-1)        E_vor = R*(q^n-1)/(q-1)*q
                                 B_nach = R*(q^n-1)/(q-1)/q^n    B_vor = R*(q^n-1)/(q-1)/q^(n-1)
            Tilgungsplan         row k: Zinsanteil K_(k-1)*i, Tilgung T_k, Annuitaet A_k = K_(k-1)*i + T_k,
                                 Restschuld K_k = K_(k-1) - T_k
  investment  R_t = E_t - A_t ;  C0 = -A0 + Sum R_t/(1+i)^t ;  i_intern: C0(i_intern) = 0 ;
            A0*(1+i_mod)^n = E,  E = R_1*(1+i_w)^(n-1) + ... + R_(n-1)*(1+i_w) + R_n
  growth    Kn = K0*(1+p)^n (discrete: n must be whole -> round UP);
            p_k = (1+p)^(1/k) - 1, p = (1+p_k)^k - 1;  capital-gains tax: p_eff = (1-0.25)*p;
            changing rates: p = ((1+p1)...(1+pn))^(1/n) - 1;  Barwert B = K*(1+p)^(-n)
  annuities same four annuity formulas; ewige Rente: B_nach = R/p, B_vor = R*q/p
  comparison  Vergleich von Zahlungen mittels Barwert (sum of single present values)
Bank convention (nominal rate): period rate i_nom/m, effective (1+i_nom/m)^m - 1.
Annuity loan: loan = Barwert of a nachschuessige Rente -> A = K0*q^n*(q-1)/(q^n-1).
"""
import json
import os
import random
import re

import mpmath as mp

mp.mp.dps = 50

ERR = "ERR"          # the function must answer with a "Fehler: ..." string
MULTI = "MULTI"      # several internal rates: the function must say so (string "Mehrere ...")
NACH, VOR = "nachschüssig", "vorschüssig"


def M(v):
    return v if isinstance(v, mp.mpf) else mp.mpf(v)


def is_whole(v, tol=mp.mpf("1e-30")):
    return abs(v - mp.nint(v)) <= tol


def ceil_periods(n):
    """Whole number of periods needed: round UP; a mathematically whole n
    (up to 1e-9) stays as it is."""
    r = mp.nint(n)
    if abs(n - r) <= mp.mpf("1e-9"):
        return r
    return mp.ceil(n)


# ============================================================================= interest

def einfachzins(K0, i, n, Kn):
    if [K0, i, n, Kn].count(None) != 1:
        return ERR
    if Kn is None:
        Kn = K0 * (1 + i * n)
    elif K0 is None:
        if 1 + i * n == 0:
            return ERR
        K0 = Kn / (1 + i * n)
    elif i is None:
        if K0 == 0 or n == 0:
            return ERR
        i = (Kn / K0 - 1) / n
    else:
        if K0 == 0 or i == 0:
            return ERR
        n = (Kn / K0 - 1) / i
        if n < 0:
            return ERR
    return {"K0": K0, "i": i, "n": n, "Kn": Kn, "Zinsen Kn-K0": Kn - K0}


def zinseszins(K0, i, n, Kn):
    if [K0, i, n, Kn].count(None) != 1:
        return ERR
    if (K0 is not None and K0 <= 0) or (Kn is not None and Kn <= 0):
        return ERR
    if i is not None and i <= -1:
        return ERR
    extra = {}
    if Kn is None:
        Kn = K0 * (1 + i) ** n
    elif K0 is None:
        K0 = Kn / (1 + i) ** n
    elif i is None:
        if n == 0:
            return ERR
        i = (Kn / K0) ** (1 / n) - 1
    else:
        if i == 0:
            return ERR
        n = mp.log(Kn / K0) / mp.log(1 + i)
        if n < -mp.mpf("1e-30"):
            return ERR
        g = ceil_periods(n)
        extra = {"n aufgerundet": g, "Kn bei n aufger.": K0 * (1 + i) ** g}
    out = {"K0": K0, "i": i, "n": n, "Kn": Kn, "q=1+i": 1 + i, "Faktor q^n": (1 + i) ** n,
           "Zinsen Kn-K0": Kn - K0}
    out.update(extra)
    return out


def unterjaehrig(K0, im, m, n, Kn):
    if m is None or m <= 0 or not is_whole(m):
        return ERR
    if [K0, im, n, Kn].count(None) != 1:
        return ERR
    if (K0 is not None and K0 <= 0) or (Kn is not None and Kn <= 0):
        return ERR
    if im is not None and im <= -1:
        return ERR
    extra = {}
    if Kn is None:
        Kn = K0 * (1 + im) ** (n * m)
    elif K0 is None:
        K0 = Kn / (1 + im) ** (n * m)
    elif im is None:
        if n == 0:
            return ERR
        im = (Kn / K0) ** (1 / (n * m)) - 1
    else:
        if im == 0:
            return ERR
        n = mp.log(Kn / K0) / (m * mp.log(1 + im))
        if n < -mp.mpf("1e-30"):
            return ERR
        g = ceil_periods(n * m)
        extra = {"n·m aufgerundet": g, "Kn bei n·m aufg.": K0 * (1 + im) ** g}
    out = {"K0": K0, "im": im, "m": m, "n": n, "Kn": Kn, "Perioden n·m": n * m,
           "i effektiv": (1 + im) ** m - 1}
    out.update(extra)
    return out


def zinsumrechnung(i, m, im):
    if m is None or m <= 0 or not is_whole(m):
        return ERR
    if [i, im].count(None) != 1:
        return ERR
    if i is None:
        if im <= -1:
            return ERR
        i = (1 + im) ** m - 1
    else:
        if i <= -1:
            return ERR
        im = (1 + i) ** (1 / m) - 1
    return {"i": i, "m": m, "im": im}


def nominalzins(inom, m):
    if m <= 0 or not is_whole(m):
        return ERR
    p = inom / m
    if p <= -1:
        return ERR
    return {"i nominal": inom, "m": m, "Periodenzins i/m": p, "eff. Jahreszins": (1 + p) ** m - 1}


def kest(i, st):
    if st < 0 or st > 1:
        return ERR
    return (1 - st) * i


def mittlererzins(l):
    if not isinstance(l, list):
        return ERR
    prod = mp.mpf(1)
    for p in l:
        if p <= -1:
            return ERR
        prod *= 1 + p
    return prod ** (mp.mpf(1) / len(l)) - 1


def barwert(K, i, n):
    if i <= -1:
        return ERR
    return K * (1 + i) ** (-n)


def endwert(K, i, n):
    if i <= -1:
        return ERR
    return K * (1 + i) ** n


def _lists_ok(z, t):
    return isinstance(z, list) and isinstance(t, list) and len(z) == len(t)


def barwertsumme(z, t, i):
    if not _lists_ok(z, t) or i <= -1:
        return ERR
    return mp.fsum(zk * (1 + i) ** (-tk) for zk, tk in zip(z, t))


def barwerttabelle(z, t, i):
    if not _lists_ok(z, t) or i <= -1:
        return ERR
    return [[tk, zk, zk * (1 + i) ** (-tk)] for zk, tk in zip(z, t)]


# ============================================================================= annuities
# Payment sums (no cancellation):  E = R * Sum_{k=vs}^{n-1+vs} q^k ;  B = R * Sum_{k=1-vs}^{n-vs} q^(-k)

def _e_factor(q, n, vs):
    if n == int(n):
        return mp.fsum(q ** k for k in range(vs, int(n) + vs))
    return q ** vs * (q ** n - 1) / (q - 1) if q != 1 else n


def _b_factor(q, n, vs):
    if n == int(n):
        return mp.fsum(q ** (-k) for k in range(1 - vs, int(n) - vs + 1))
    return q ** vs * (1 - q ** (-n)) / (q - 1) if q != 1 else n


def rente(R, i, n):
    if i <= -1 or n <= 0:
        return ERR
    q = 1 + i
    if i == 0:
        en = bn = R * n
    else:
        en = R * (q ** n - 1) / (q - 1)            # E_nach
        bn = R * (q ** n - 1) / (q - 1) / q ** n   # B_nach
    ev = en * q                                    # E_vor = R*(q^n-1)/(q-1)*q
    bv = R * (q ** n - 1) / (q - 1) / q ** (n - 1) if i != 0 else R * n   # B_vor
    return {"E nachschüssig": en, "B nachschüssig": bn, "E vorschüssig": ev, "B vorschüssig": bv}


def _bisect(f, lo, hi, increasing):
    """Root of a monotone function on [lo,hi] to full working precision."""
    flo = f(lo)
    for _ in range(400):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm < 0) == increasing:
            lo = mid
        else:
            hi = mid
        if hi - lo < mp.mpf(10) ** (-45) * max(1, abs(mid)):
            break
    return (lo + hi) / 2


def _solve_q(fac, target, increasing):
    """q>0 with fac(q) = target, fac monotone in q."""
    lo, hi = mp.mpf("1e-12"), mp.mpf(2)
    while (fac(hi) < target) == increasing:
        hi *= 2
        if hi > 10 ** 12:
            return None
    return _bisect(lambda q: fac(q) - target, lo, hi, increasing)


def rentenendwert(R, i, n, E, vs):
    if vs is None or vs not in (0, 1):
        return ERR
    vs = int(vs)
    if [R, i, n, E].count(None) != 1:
        return ERR
    if (R is not None and R <= 0) or (E is not None and E <= 0):
        return ERR
    if i is not None and i <= -1:
        return ERR
    if n is not None and n <= 0:
        return ERR
    art = VOR if vs == 1 else NACH
    extra = {}
    if E is None:
        E = R * _e_factor(1 + i, n, vs)
    elif R is None:
        R = E / _e_factor(1 + i, n, vs)
    elif n is None:
        q = 1 + i
        if i == 0:
            n = E / R
        else:
            s = E * (q - 1) / (R * q ** vs) + 1
            if s <= 0:
                return ERR
            n = mp.log(s) / mp.log(q)
        g = ceil_periods(n)
        extra = {"n aufgerundet": g, "E bei n aufger.": R * _e_factor(1 + i, g, vs)}
    else:
        if not is_whole(n):
            return ERR
        n = int(mp.nint(n))
        if n + vs == 1:                       # n=1 nachschuessig: E = R for every rate
            return ERR
        # E/R = Sum_{k=vs}^{n-1+vs} q^k is increasing in q>0, from (1 if vs=0 else 0) to infinity
        if vs == 0 and E / R <= 1:
            return ERR
        q = _solve_q(lambda qq: _e_factor(qq, n, vs), E / R, True)
        if q is None:
            return ERR
        i = q - 1
    out = {"R": R, "i": i, "n": n, "E": E, "Rentenart": art}
    out.update(extra)
    return out


def rentenbarwert(R, i, n, B, vs):
    if vs is None or vs not in (0, 1):
        return ERR
    vs = int(vs)
    if [R, i, n, B].count(None) != 1:
        return ERR
    if (R is not None and R <= 0) or (B is not None and B <= 0):
        return ERR
    if i is not None and i <= -1:
        return ERR
    if n is not None and n <= 0:
        return ERR
    art = VOR if vs == 1 else NACH
    extra = {}
    if B is None:
        B = R * _b_factor(1 + i, n, vs)
    elif R is None:
        R = B / _b_factor(1 + i, n, vs)
    elif n is None:
        q = 1 + i
        if i == 0:
            n = B / R
        else:
            s = 1 - B * (q - 1) / (R * q ** vs)
            if s <= 0:
                return ERR
            n = -mp.log(s) / mp.log(q)
        extra = {"n aufgerundet": ceil_periods(n)}
    else:
        if not is_whole(n):
            return ERR
        n = int(mp.nint(n))
        if n - vs == 0:                       # n=1 vorschuessig: B = R for every rate
            return ERR
        # B/R = Sum_{k=1-vs}^{n-vs} q^-k decreasing in q>0 from infinity to (0 if vs=0 else 1)
        if vs == 1 and B / R <= 1:
            return ERR
        q = _solve_q(lambda qq: _b_factor(qq, n, vs), B / R, False)
        if q is None:
            return ERR
        i = q - 1
    out = {"R": R, "i": i, "n": n, "B": B, "Rentenart": art}
    out.update(extra)
    return out


def ewigerente(R, i, B, vs):
    """Perpetuity: B_nach = R/p, B_vor = R*q/p."""
    if vs is None or vs not in (0, 1):
        return ERR
    vs = int(vs)
    if [R, i, B].count(None) != 1:
        return ERR
    if (R is not None and R <= 0) or (B is not None and B <= 0):
        return ERR
    if i is not None and i <= 0:
        return ERR
    art = VOR if vs == 1 else NACH
    if B is None:
        B = R / i if vs == 0 else R * (1 + i) / i
    elif R is None:
        R = B * i if vs == 0 else B * i / (1 + i)
    else:
        if vs == 0:
            i = R / B
        else:                                  # B = R/i + R
            if B <= R:
                return ERR
            i = R / (B - R)
    return {"R": R, "i": i, "B": B, "Rentenart": art}


# ============================================================================= amortisation

def _annuitaet(K0, i, n):
    if i == 0:
        return K0 / n
    q = 1 + i
    return K0 * q ** n * (q - 1) / (q ** n - 1)


def kredit(K0, i, n):
    if K0 <= 0 or i <= -1 or n < 1 or not is_whole(n):
        return ERR
    A = _annuitaet(K0, i, n)
    return {"Annuität A": A, "Gesamtzahlung": n * A, "Zinsen gesamt": n * A - K0}


def tilgungsplan(K0, i, n):
    if K0 <= 0 or i <= -1 or n < 1 or n > 600 or not is_whole(n):
        return ERR
    n = int(n)
    A = _annuitaet(K0, i, n)
    rows, K = [], K0
    for j in range(1, n + 1):
        Z = K * i
        T = A - Z
        K = K - T
        rows.append([j, Z, T, A, K])
    rows[-1][4] = mp.mpf(0) if abs(rows[-1][4]) < mp.mpf("1e-30") * K0 else rows[-1][4]
    return rows


def tilgplanraten(K0, i, n):
    if K0 <= 0 or i <= -1 or n < 1 or n > 600 or not is_whole(n):
        return ERR
    n = int(n)
    T = K0 / n
    rows, K = [], K0
    for j in range(1, n + 1):
        Z = K * i
        K = K0 - j * T
        rows.append([j, Z, T, Z + T, K])
    return rows


def tilgplanannu(K0, i, A):
    if K0 <= 0 or i <= -1 or A <= 0 or A <= K0 * i:
        return ERR
    rows, K, j = [], K0, 0
    while K > mp.mpf("1e-30") * K0:
        j += 1
        if j > 600:
            return ERR
        Z = K * i
        if K + Z <= A * (1 + mp.mpf("1e-12")):   # last (smaller) payment
            T = K
        else:
            T = A - Z
        K = K - T
        rows.append([j, Z, T, Z + T, K])
    return rows


# ============================================================================= investment appraisal

def rueckfluesse(E, A):
    if not _lists_ok(E, A):
        return ERR
    return [e - a for e, a in zip(E, A)]


def kapitalwert(A0, R, i):
    if not isinstance(R, list) or i <= -1:
        return ERR
    return -A0 + mp.fsum(r / (1 + i) ** t for t, r in enumerate(R, 1))


def internerzins(A0, R):
    """All i > -1 with -A0 + Sum R_t*(1+i)^(-t) = 0, via the polynomial in v = 1/(1+i) > 0."""
    if not isinstance(R, list) or A0 == 0:
        return ERR
    while R and R[-1] == 0:
        R = R[:-1]
    if not R:
        return ERR
    coeffs = [M(r) for r in reversed(R)] + [-M(A0)]          # descending powers of v
    while coeffs and coeffs[0] == 0:
        coeffs = coeffs[1:]
    with mp.workdps(80):
        roots = mp.polyroots(coeffs, maxsteps=500, extraprec=400) if len(coeffs) > 1 else []
    rates = []
    for r in roots:
        r = mp.mpc(r)
        if abs(r.imag) < mp.mpf("1e-20") and r.real > 0:
            rates.append(1 / r.real - 1)
    rates.sort()
    uniq = []
    for v in rates:
        if not uniq or v - uniq[-1] > mp.mpf("1e-12") * max(1, abs(v)):
            uniq.append(v)
    if not uniq:
        return ERR
    if len(uniq) == 1:
        return uniq[0]
    return (MULTI, uniq)


def modinternzins(A0, R, iw):
    if not isinstance(R, list) or A0 <= 0 or iw <= -1:
        return ERR
    n = len(R)
    E = mp.fsum(r * (1 + iw) ** (n - t) for t, r in enumerate(R, 1))
    if E <= 0:
        return ERR
    return {"Endwert E": E, "i_mod": (E / A0) ** (mp.mpf(1) / n) - 1, "Nutzungsdauer n": n}


REF = {f.__name__: f for f in (einfachzins, zinseszins, unterjaehrig, zinsumrechnung, nominalzins, kest,
                               mittlererzins, barwert, endwert, barwertsumme, barwerttabelle, rente,
                               rentenendwert, rentenbarwert, ewigerente, kredit, tilgungsplan,
                               tilgplanraten, tilgplanannu, kapitalwert, internerzins, modinternzins,
                               rueckfluesse)}


# ============================================================================= vector generation

_NUM = re.compile(r"(?<![A-Za-z_\d.])(\d+\.\d*|\d+)")


def cval(text):
    """Evaluate a calculator argument string exactly (numbers, + - * / ^, %, lists {..}, sqrt, ln)."""
    text = text.strip()
    if text == "x":
        return None
    if text.startswith("{"):
        return [cval(p) for p in _split(text[1:-1])]
    py = re.sub(r"(\d+(?:\.\d*)?)%", r"(\1/100)", text)
    py = _NUM.sub(lambda m_: "mp.mpf('%s')" % m_.group(1), py).replace("^", "**")
    return eval(py, {"mp": mp, "ln": mp.log, "sqrt": mp.sqrt, "exp": mp.exp})


def _split(s):
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def fmt(v, digits=15):
    v = mp.mpf(v)
    if v == 0:
        return "0"
    s = mp.nstr(v, digits, strip_zeros=True, min_fixed=-mp.inf, max_fixed=mp.inf)
    if "e" in s or "E" in s:
        raise ValueError(s)
    return s


def _tol(v, rel="1e-9", absfloor="1e-9"):
    if abs(v) < mp.mpf("1e-4"):
        return "abs " + absfloor
    return "rel " + rel


def _checks_from(res, rel, only=None, skip=(), absfloor="1e-9"):
    if res == ERR:
        return [{"startswith": "Fehler"}]
    if isinstance(res, tuple) and res[0] == MULTI:
        return [{"startswith": "Mehrere interne Zinssätze"}]
    if isinstance(res, dict):
        out = []
        for lab, v in res.items():
            if (only is not None and lab not in only) or lab in skip:
                continue
            if isinstance(v, str):
                out.append({"label": lab, "string": v})
            else:
                out.append({"label": lab, "value": float(v), "tol": _tol(v, rel, absfloor)})
        return out
    if isinstance(res, list) and res and isinstance(res[0], list):
        tol = "abs " + absfloor if all(abs(c) < 1e-4 for r in res for c in r) else None
        # matrix: relative tolerance does not work for cells that are 0 -> use an absolute one
        # scaled to the size of the numbers
        big = max(abs(c) for r in res for c in r)
        return [{"matrix": [[float(c) for c in r] for r in res],
                 "tol": tol or "abs " + fmt(mp.mpf(10) ** (mp.floor(mp.log10(big)) - 9), 3)}]
    if isinstance(res, list):
        big = max([abs(c) for c in res] + [mp.mpf(1)])
        return [{"list": [float(c) for c in res], "tol": "abs " + fmt(mp.mpf(10) ** (mp.floor(mp.log10(big)) - 9), 3)}]
    return [{"value": float(res), "tol": _tol(res, rel, absfloor)}]


def make(fn, args, source, rel="1e-9", only=None, skip=(), absfloor="1e-9", wrap=None, post=None):
    """wrap = calculator text around the call (e.g. "%s-21270.24"), post = the same operation on the result."""
    vals = [cval(a) for a in args]
    res = REF[fn](*vals)
    call = "%s(%s)" % (fn, ",".join(args))
    if wrap:
        call = wrap % call
        res = post(res)
    return {"fn": fn, "call": call, "source": "verify: " + source,
            "checks": _checks_from(res, rel, only, skip, absfloor)}


def xvariants(fn, base, xpos, source, unknowns, rel="1e-9", extra_args=()):
    """base = all values but the one at position xpos (None); compute it, then make one vector per
    unknown position (positions in `unknowns`), the trailing extra_args are appended unchanged."""
    vals = [cval(a) if a is not None else None for a in base]
    res = REF[fn](*vals, *[cval(a) for a in extra_args])
    assert res != ERR, (fn, base)
    keys = list(res.keys())
    full = list(base)
    full[xpos] = fmt(res[keys[xpos]], 15)
    out = []
    for p in unknowns:
        a = list(full)
        a[p] = "x"
        out.append(make(fn, a + list(extra_args), "%s (x an Position %d)" % (source, p + 1), rel=rel))
    return out


def specs():
    V = []
    rnd = random.Random(20261202)

    def rv(lo, hi, nd=4):
        return fmt(round(rnd.uniform(lo, hi), nd))

    # ------------------------------------------------------------------ einfachzins
    fn = "einfachzins"
    V.append(make(fn, ["1000", "0.03", "5", "x"], "Lehrbuch: einfache Verzinsung"))
    V.append(make(fn, ["2500", "0.045", "0.5", "x"], "Lehrbuch: halbes Jahr"))
    V.append(make(fn, ["8000", "0.02", "7/12", "x"], "Lehrbuch: 7 Monate exakt 7/12"))
    V += xvariants(fn, ["1000", "0.03", "5", None], 3, "Lehrbuch: einfache Verzinsung", [0, 1, 2])
    K0, i, n = rv(100, 50000, 2), rv(0.001, 0.12), rv(0.25, 30, 2)
    V += xvariants(fn, [K0, i, n, None], 3, "Zufallswerte (seed)", [0, 1, 2, 3])
    V.append(make(fn, ["1000", "-0.02", "3", "x"], "negativer Zinssatz"))
    V.append(make(fn, ["1000", "0.05", "x", "1000"], "Kn = K0 -> n = 0"))
    V.append(make(fn, ["1000", "0.05", "x", "900"], "Fehler: n waere negativ"))
    V.append(make(fn, ["1000", "0", "x", "1100"], "Fehler: i = 0 und n gesucht"))
    V.append(make(fn, ["1000", "x", "0", "1100"], "Fehler: n = 0 und i gesucht"))
    V.append(make(fn, ["x", "-0.5", "2", "1100"], "Fehler: 1+i*n = 0"))
    V.append(make(fn, ["x", "0.03", "x", "1100"], "Fehler: zwei x"))
    V.append(make(fn, ["1000", "0.03", "5", "1150"], "Fehler: kein x"))

    # ------------------------------------------------------------------ zinseszins
    fn = "zinseszins"
    V.append(make(fn, ["2000", "0.06", "6", "x"], "Lehrbuch: 2837.04, q^6=1.4185, +41.85 %"))
    V.append(make(fn, ["4000", "x", "3", "5125"], "Lehrbuch: q=1.0861, p=8.61 %"))
    V.append(make(fn, ["4000", "0.05", "x", "5500"], "Lehrbuch: n=6.53 -> 7, K7=5628.40"))
    V.append(make(fn, ["x", "0.045", "3", "35000"], "Lehrbuch: 30670.38"))
    V.append(make(fn, ["1000", "0.05", "10", "x"], "Lehrbuch"))
    V.append(make(fn, ["1000", "x", "10", "2000"], "Lehrbuch: p aus K0,Kn,n"))
    V.append(make(fn, ["1000", "0.05", "x", "2000"], "Lehrbuch: n -> 15"))
    V.append(make(fn, ["1000", "0.03", "x", "2000"], "Lehrbuch: n gesucht"))
    V.append(make(fn, ["1000", "x", "5", "1500"], "Lehrbuch: i gesucht"))
    V.append(make(fn, ["15000", "0.0175", "8", "x"], "Lehrbuch"))
    V.append(make(fn, ["1000", "0.04*(1-0.25)", "10", "x"], "Lehrbuch: Steuer p_eff=0.75p"))
    V.append(make(fn, ["2000", "6%", "6", "x"], "Zinseszins-Beispiel mit Prozentzeichen 6%"))
    V.append(make(fn, ["2000", "3/50", "6", "x"], "Zinseszins-Beispiel exakter Bruch 3/50"))
    V.append(make(fn, ["1000", "0.1", "x", "1610.51"], "ganzzahliges n = 5: aufgerundet bleibt 5"))
    V.append(make(fn, ["1000", "-0.05", "x", "500"], "negativer Zinssatz, Abnahme auf die Haelfte"))
    V.append(make(fn, ["1000000", "0.05", "100", "x"], "grosse Werte"))
    V.append(make(fn, ["1000", "0.05", "x", "1000"], "Kn = K0 -> n = 0"))
    K0, i, n = rv(100, 50000, 2), rv(0.001, 0.12), str(rnd.randint(1, 40))
    V += xvariants(fn, [K0, i, n, None], 3, "Zufallswerte (seed)", [0, 1, 2, 3])
    V.append(make(fn, ["1000", "0.05", "x", "900"], "Fehler: n waere negativ"))
    V.append(make(fn, ["1000", "0", "x", "1100"], "Fehler: i = 0, n gesucht"))
    V.append(make(fn, ["1000", "x", "0", "1100"], "Fehler: n = 0, i gesucht"))
    V.append(make(fn, ["0", "0.05", "x", "1100"], "Fehler: K0 = 0"))
    V.append(make(fn, ["1000", "-1", "5", "x"], "Fehler: i = -1"))
    V.append(make(fn, ["x", "x", "5", "1100"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ unterjaehrig
    fn = "unterjaehrig"
    V.append(make(fn, ["1000", "0.0025", "12", "5", "x"], "Lehrbuch"))
    V.append(make(fn, ["5000", "0.01", "4", "3", "x"], "Lehrbuch"))
    V.append(make(fn, ["2000", "0.015", "2", "10", "x"], "Lehrbuch"))
    V.append(make(fn, ["1000", "1.15^(1/4)-1", "4", "1.5", "x"],
                  "Lehrbuch: konformer Quartalszins: 1233.24"))
    V.append(make(fn, ["1000", "0.15/4", "4", "1.5", "x"], "Lehrbuch: Bankkonvention 15 %/4: 1247.18"))
    V.append(make(fn, ["1000", "0.0025", "12", "x", "1200"], "n gesucht, Perioden aufrunden"))
    V.append(make(fn, ["1000", "0.01", "4", "x", "1104.62"], "n gesucht"))
    V += xvariants(fn, ["1000", "0.0025", "12", "5", None], 4, "Lehrbuch", [0, 1, 3, 4])
    V.append(make(fn, ["1000", "0.0025", "x", "5", "1200"], "Fehler: m = x"))
    V.append(make(fn, ["1000", "0.0025", "2.5", "5", "x"], "Fehler: m nicht ganz"))
    V.append(make(fn, ["1000", "0.0025", "0", "5", "x"], "Fehler: m = 0"))
    V.append(make(fn, ["1000", "x", "12", "5", "x"], "Fehler: zwei x"))
    V.append(make(fn, ["1000", "0", "12", "x", "1200"], "Fehler: im = 0, n gesucht"))

    # ------------------------------------------------------------------ zinsumrechnung
    fn = "zinsumrechnung"
    V.append(make(fn, ["0.04", "12", "x"], "Lehrbuch: aequivalent"))
    V.append(make(fn, ["0.04", "4", "x"], "Lehrbuch: aequivalent"))
    V.append(make(fn, ["0.04", "2", "x"], "Lehrbuch: aequivalent"))
    V.append(make(fn, ["0.06", "12", "x"], "Lehrbuch"))
    V.append(make(fn, ["x", "12", "0.005"], "Lehrbuch: i aus im"))
    V.append(make(fn, ["x", "4", "0.02"], "Lehrbuch: p aus p_4"))
    V.append(make(fn, ["0.08243216", "4", "x"], "Lehrbuch: Umkehrung"))
    V.append(make(fn, ["0.15", "4", "x"], "Lehrbuch: konformer Quartalszins"))
    V.append(make(fn, ["1/25", "12", "x"], "exakter Bruch 1/25"))
    V.append(make(fn, ["-0.02", "12", "x"], "negativer Zinssatz"))
    V.append(make(fn, ["x", "1", "0.07"], "m = 1: i = im"))
    V.append(make(fn, ["0.04", "12", "0.003"], "Fehler: kein x"))
    V.append(make(fn, ["x", "12", "x"], "Fehler: zwei x"))
    V.append(make(fn, ["0.04", "0", "x"], "Fehler: m = 0"))
    V.append(make(fn, ["0.04", "x", "0.003"], "Fehler: m = x"))
    V.append(make(fn, ["-1.5", "12", "x"], "Fehler: i <= -1"))

    # ------------------------------------------------------------------ nominalzins
    fn = "nominalzins"
    V.append(make(fn, ["0.15", "4"], "Lehrbuch: Bankkonvention"))
    V.append(make(fn, ["0.06", "12"], "Lehrbuch: nominal 0.5 %/Monat"))
    V.append(make(fn, ["0.04", "1"], "m = 1: effektiv = nominal"))
    V.append(make(fn, ["3/50", "12"], "exakter Bruch"))
    V.append(make(fn, [rv(0.001, 0.2), str(rnd.choice([2, 4, 12, 52, 365]))], "Zufallswerte (seed)"))
    V.append(make(fn, ["0.15", "2.5"], "Fehler: m nicht ganz"))
    V.append(make(fn, ["0.15", "0"], "Fehler: m = 0"))
    V.append(make(fn, ["-5", "4"], "Fehler: inom/m <= -1"))

    # ------------------------------------------------------------------ kest
    fn = "kest"
    V.append(make(fn, ["0.04", "0.25"], "Lehrbuch: Steuer p_eff=0.75p"))
    V.append(make(fn, ["0.05", "0.25"], "Lehrbuch: p_eff = 3.75 %"))
    V.append(make(fn, ["0.03", "0"], "kein Steuerabzug"))
    V.append(make(fn, ["0.03", "1"], "Steuer 100 %"))
    V.append(make(fn, ["3/100", "1/4"], "exakte Brueche"))
    V.append(make(fn, ["0.04", "25%"], "Steuersatz mit Prozentzeichen"))
    V.append(make(fn, ["0.04", "-0.25"], "Fehler: negativer Steuersatz"))
    V.append(make(fn, ["0.04", "25"], "Fehler: Steuersatz in Prozent statt dezimal"))

    # ------------------------------------------------------------------ mittlererzins
    fn = "mittlererzins"
    V.append(make(fn, ["{0.03,0.03,0.0325,0.035,0.06}"], "Lehrbuch: 3.7438 %"))
    V.append(make(fn, ["{0.06,0.035,0.0325,0.03,0.03}"], "Lehrbuch: umgekehrte Reihenfolge"))
    V.append(make(fn, ["{0.02,0.03,0.04}"], "Lehrbuch"))
    V.append(make(fn, ["{0.05}"], "ein einziger Zinssatz"))
    V.append(make(fn, ["{0.1,-0.1}"], "positiver und negativer Zinssatz"))
    V.append(make(fn, ["{1/50,3/100}"], "exakte Brueche"))
    V.append(make(fn, ["{0.03,-1}"], "Fehler: Zinssatz -100 %"))
    V.append(make(fn, ["0.03"], "Fehler: keine Liste"))

    # ------------------------------------------------------------------ barwert / endwert
    fn = "barwert"
    V.append(make(fn, ["35000", "0.045", "3"], "Lehrbuch: 30670.38"))
    V.append(make(fn, ["10000", "0.03", "5"], "Lehrbuch"))
    V.append(make(fn, ["105", "0.03", "1"], "Lehrbuch: Szenario 3 %"))
    V.append(make(fn, ["105", "0.075", "1"], "Lehrbuch: Szenario 7.5 %"))
    V.append(make(fn, ["8000", "0.055", "2"], "Lehrbuch: Angebot 2 (7187.62)"))
    V.append(make(fn, ["6000", "0.055", "4"], "Lehrbuch: Angebot 2 (4843.30)"))
    V.append(make(fn, ["1000", "0", "10"], "i = 0"))
    V.append(make(fn, ["1000", "0.05", "0"], "n = 0"))
    V.append(make(fn, ["1000", "0.05", "2.5"], "nicht ganzzahliges n"))
    V.append(make(fn, ["1000", "-1", "3"], "Fehler: i = -1"))
    fn = "endwert"
    V.append(make(fn, ["5000", "0.025", "8"], "Lehrbuch"))
    V.append(make(fn, ["100", "0.03", "1"], "Lehrbuch: Szenario 1a: 103"))
    V.append(make(fn, ["100", "0.075", "1"], "Lehrbuch: Szenario 1b: 107.50"))
    V.append(make(fn, ["2000", "0.06", "6"], "Lehrbuch"))
    V.append(make(fn, ["1000", "-0.01", "20"], "negativer Zinssatz"))
    V.append(make(fn, ["1000", "1/20", "3"], "exakter Bruch"))
    V.append(make(fn, ["1000", "-2", "3"], "Fehler: i <= -1"))

    # ------------------------------------------------------------------ barwertsumme / barwerttabelle
    for fn in ("barwertsumme", "barwerttabelle"):
        V.append(make(fn, ["{10000,8000,6000}", "{0,2,4}", "0.055"], "Lehrbuch: Angebot 2: 22030.92"))
        V.append(make(fn, ["{30000,20000,25000}", "{0,1,2}", "0.025"], "Lehrbuch: Angebot 1: 73307.56"))
        V.append(make(fn, ["{105}", "{1}", "0.03"], "Lehrbuch: eine Zahlung"))
        V.append(make(fn, ["{1000,1000}", "{0.5,1.5}", "0.04"], "halbe Jahre"))
        V.append(make(fn, ["{100,-50,200}", "{1,2,3}", "0"], "i = 0, negative Zahlung"))
        V.append(make(fn, ["{100,200}", "{1,2,3}", "0.05"], "Fehler: verschieden lange Listen"))
        V.append(make(fn, ["100", "1", "0.05"], "Fehler: keine Listen"))
        V.append(make(fn, ["{100}", "{1}", "-1"], "Fehler: i = -1"))
    V.append(make("barwertsumme", ["{2900,2900,2900,2900,2900,2900,2900,2900,2900}", "{0,1,2,3,4,5,6,7,8}",
                                   "0.055"], "Lehrbuch: Angebot 1 als Einzelzahlungen: 21270.24"))
    V.append(make("barwertsumme", ["{10000,8000,6000}", "{0,2,4}", "0.055"], "Lehrbuch: B2-B1 = 760.68 (gedruckt falsch 413.65)",
                  wrap="%s-21270.241364809", post=lambda b: b - mp.mpf("21270.241364809")))

    # ------------------------------------------------------------------ rente
    fn = "rente"
    V.append(make(fn, ["1000", "0.03", "10"], "Lehrbuch: Rentenrechnung"))
    V.append(make(fn, ["250", "0.004", "60"], "Lehrbuch"))
    V.append(make(fn, ["1200", "0.05", "1"], "Lehrbuch: n = 1"))
    V.append(make(fn, ["500", "-0.01", "20"], "Lehrbuch: negativer Zinssatz"))
    V.append(make(fn, ["100", "0", "12"], "Lehrbuch: i = 0: n*R"))
    V.append(make(fn, ["1000", "0.04", "10"], "Lehrbuch"))
    V.append(make(fn, ["250", "0.0175", "24"], "Lehrbuch: Tabelle"))
    V.append(make(fn, ["200", "0.03", "18"], "Lehrbuch: E_vor = 4823.37"))
    V.append(make(fn, ["4000", "0.02025", "7"], "Lehrbuch: E=29759.59, B=25863.10"))
    V.append(make(fn, ["2900", "0.055", "9"], "Lehrbuch: Angebot 1: B_vor = 21270.24"))
    V.append(make(fn, ["8000", "0.025", "10"], "Lehrbuch: Angebot 2: B_nach = 70016.51"))
    V.append(make(fn, ["100", "0.001", "1000"], "grosses n, kleiner Zinssatz"))
    V.append(make(fn, ["100", "1/100", "12"], "exakter Bruch"))
    V.append(make(fn, ["1000", "0.03", "0"], "Fehler: n = 0"))
    V.append(make(fn, ["1000", "-1", "10"], "Fehler: i = -1"))

    # ------------------------------------------------------------------ rentenendwert
    fn = "rentenendwert"
    V.append(make(fn, ["200", "0.03", "18", "x", "1"], "Lehrbuch: 4823.37"))
    V.append(make(fn, ["x", "0.03", "18", "5500", "1"], "Lehrbuch: 228.06"))
    V.append(make(fn, ["200", "0.03", "x", "5500", "1"], "Lehrbuch: n=19.90 -> 20, 5535.30"))
    V.append(make(fn, ["4000", "0.02025", "7", "x", "0"], "Lehrbuch: E_nach = 29759.59"))
    V.append(make(fn, ["x", "0.05", "20", "400000", "0"], "Lehrbuch: ohne Steuer: 12097.03"))
    V.append(make(fn, ["x", "0.05*(1-0.25)", "20", "400000", "0"], "Lehrbuch: mit Steuer: 13784.84"))
    V.append(make(fn, ["150", "1.06^(1/12)-1", "60", "x", "1"], "Lehrbuch: nach 5 Jahren (konform): 10473.60"))
    V.append(make(fn, ["150", "0.005", "60", "x", "1"], "Lehrbuch: nach 5 Jahren (0.5 %/Monat): 10517.83"))
    V.append(make(fn, ["1000", "0.04", "10", "x", "0"], "Lehrbuch"))
    V.append(make(fn, ["x", "0.03", "15", "50000", "0"], "Lehrbuch: R aus E"))
    V.append(make(fn, ["x", "0.03", "15", "50000", "1"], "Lehrbuch: R aus E_vor"))
    V.append(make(fn, ["1000", "0.03", "x", "20000", "0"], "Lehrbuch: n aus E"))
    V.append(make(fn, ["200", "x", "18", "4823.3736871807", "1"], "Lehrbuch: i zurueck (3 %)"))
    V.append(make(fn, ["1000", "x", "10", "12006.107122959", "0"], "Lehrbuch: i zurueck (4 %)"))
    V.append(make(fn, ["100", "x", "12", "1200", "0"], "i gesucht, E = n*R -> i = 0"))
    V.append(make(fn, ["100", "x", "12", "1201", "0"], "i gesucht nahe 0 (Reihenzweig)"))
    V.append(make(fn, ["100", "x", "12", "1250", "1"], "i gesucht, vorschuessig, nahe der Grenze m/1000"))
    V.append(make(fn, ["100", "x", "12", "1100", "0"], "i gesucht, negativer Zinssatz"))
    V.append(make(fn, ["100", "x", "1", "250", "1"], "i gesucht, n = 1 vorschuessig: E = R*q"))
    V.append(make(fn, ["100", "x", "2", "250", "0"], "i gesucht, n = 2 nachschuessig: E = R*(1+q)"))
    V.append(make(fn, ["100", "x", "360", "100000", "0"], "i gesucht, 360 Monatsraten"))
    V.append(make(fn, ["100", "x", "5", "50", "1"], "i gesucht, vorschuessig, E < R (stark negativer Zins)"))
    V.append(make(fn, ["100", "x", "12", "1212", "0"], "i gesucht knapp ueber der Grenze |rho-m| = m/1000"))
    V.append(make(fn, ["100", "x", "12", "1211.9", "0"], "i gesucht knapp unter der Grenze |rho-m| = m/1000"))
    V.append(make(fn, ["100", "0", "12", "x", "1"], "i = 0: E = n*R"))
    V.append(make(fn, ["100", "0", "x", "1250", "0"], "i = 0, n gesucht"))
    R, i, n = rv(50, 5000, 2), rv(0.001, 0.1), str(rnd.randint(2, 40))
    for vs in ("0", "1"):
        V += xvariants(fn, [R, i, n, None], 3, "Zufallswerte vs=" + vs, [0, 1, 2, 3], rel="1e-8",
                       extra_args=(vs,))
    V.append(make(fn, ["100", "x", "1", "250", "0"], "Fehler: n = 1 nachschuessig, i unbestimmt"))
    V.append(make(fn, ["100", "x", "5", "80", "0"], "Fehler: E < R nachschuessig, kein Zinssatz"))
    V.append(make(fn, ["100", "x", "5.5", "800", "0"], "Fehler: i gesucht, n nicht ganz"))
    V.append(make(fn, ["100", "0.05", "10", "x", "2"], "Fehler: vs = 2"))
    V.append(make(fn, ["100", "0.05", "10", "x", "x"], "Fehler: vs = x"))
    V.append(make(fn, ["-100", "0.05", "10", "x", "0"], "Fehler: R < 0"))
    V.append(make(fn, ["100", "-0.5", "x", "500", "0"], "Fehler: E wird nie erreicht"))
    V.append(make(fn, ["x", "0.05", "x", "500", "0"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ rentenbarwert
    fn = "rentenbarwert"
    V.append(make(fn, ["2900", "0.055", "9", "x", "1"], "Lehrbuch: Angebot 1: 21270.24"))
    V.append(make(fn, ["4000", "0.02025", "7", "x", "0"], "Lehrbuch: B_nach = 25863.10"))
    V.append(make(fn, ["x", "0.04", "4", "49000", "0"], "Lehrbuch: R = 13499.01"))
    V.append(make(fn, ["8000", "0.025", "10", "x", "0"], "Lehrbuch: Angebot 2: 70016.51"))
    V.append(make(fn, ["1000", "0.04", "10", "x", "0"], "Lehrbuch"))
    V.append(make(fn, ["1000", "0.04", "10", "x", "1"], "Lehrbuch"))
    V.append(make(fn, ["x", "0.04", "10", "100000", "0"], "Lehrbuch: R aus B"))
    V.append(make(fn, ["1000", "0.03", "x", "8000", "0"], "Lehrbuch: n aus B"))
    V.append(make(fn, ["1000", "x", "10", "8000", "0"], "Lehrbuch: i aus B"))
    V.append(make(fn, ["2900", "x", "9", "22030.919785525", "1"],
                  "Lehrbuch: Zinssatz, bei dem Angebot 1 so viel wert ist wie B2"))
    V.append(make(fn, ["1000", "x", "10", "10000", "0"], "i gesucht, B = n*R -> i = 0"))
    V.append(make(fn, ["1000", "x", "10", "9995", "0"], "i gesucht nahe 0 (Reihenzweig)"))
    V.append(make(fn, ["1000", "x", "10", "10500", "1"], "i gesucht vorschuessig, negativer Zins"))
    V.append(make(fn, ["1000", "x", "2", "1900", "1"], "i gesucht, n = 2 vorschuessig: B = R + R/q"))
    V.append(make(fn, ["100", "x", "360", "20000", "0"], "i gesucht, 360 Monatsraten"))
    V.append(make(fn, ["100", "x", "12", "1188", "0"], "i gesucht knapp ueber der Grenze |rho-m| = m/1000"))
    V.append(make(fn, ["100", "x", "12", "1188.1", "0"], "i gesucht knapp unter der Grenze |rho-m| = m/1000"))
    V.append(make(fn, ["100", "x", "12", "3000", "0"], "i gesucht, B > n*R: stark negativer Zins"))
    V.append(make(fn, ["1000", "0", "x", "7500", "1"], "i = 0, n gesucht"))
    V.append(make(fn, ["1000", "0.05", "x", "5000", "1"], "n gesucht vorschuessig"))
    R, i, n = rv(50, 5000, 2), rv(0.001, 0.1), str(rnd.randint(3, 40))
    for vs in ("0", "1"):
        V += xvariants(fn, [R, i, n, None], 3, "Zufallswerte vs=" + vs, [0, 1, 2, 3], rel="1e-8",
                       extra_args=(vs,))
    V.append(make(fn, ["1000", "x", "1", "1000", "1"], "Fehler: n = 1 vorschuessig, i unbestimmt"))
    V.append(make(fn, ["1000", "x", "5", "900", "1"], "Fehler: vorschuessig B < R"))
    V.append(make(fn, ["1000", "0.05", "x", "25000", "0"], "Fehler: R <= B*i (Barwert nie aufgebraucht)"))
    V.append(make(fn, ["1000", "0.05", "10", "x", "3"], "Fehler: vs = 3"))
    V.append(make(fn, ["1000", "0.05", "10", "0", "x"], "Fehler: vs = x"))
    V.append(make(fn, ["x", "0.05", "10", "x", "0"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ ewigerente
    fn = "ewigerente"
    V.append(make(fn, ["3500", "0.02", "x", "0"], "Lehrbuch: 175000 > 150000 -> verpachten"))
    V.append(make(fn, ["3500", "0.02", "x", "1"], "Lehrbuch: vorschuessig: 178500"))
    V.append(make(fn, ["1000", "0.04", "x", "0"], "Lehrbuch: R/p = 25000"))
    V.append(make(fn, ["1000", "0.04", "x", "1"], "Lehrbuch: Tabelle R*q/p = 26000"))
    V.append(make(fn, ["3500", "x", "150000", "0"], "Lehrbuch: Grenzzinssatz 2.33 %"))
    V.append(make(fn, ["x", "0.02", "150000", "0"], "Lehrbuch: 150000 bringen 3000 pro Jahr"))
    V.append(make(fn, ["x", "0.04", "26000", "1"], "vorschuessig R aus B"))
    V.append(make(fn, ["1000", "x", "26000", "1"], "vorschuessig i aus B"))
    V.append(make(fn, ["1000", "1/25", "x", "0"], "exakter Bruch"))
    V.append(make(fn, ["1000", "0", "x", "0"], "Fehler: i = 0"))
    V.append(make(fn, ["1000", "x", "900", "1"], "Fehler: vorschuessig B < R"))
    V.append(make(fn, ["1000", "x", "1000", "1"], "Fehler: vorschuessig B = R"))
    V.append(make(fn, ["1000", "0.04", "x", "2"], "Fehler: vs = 2"))
    V.append(make(fn, ["x", "x", "1000", "0"], "Fehler: zwei x"))

    # ------------------------------------------------------------------ kredit
    fn = "kredit"
    V.append(make(fn, ["49000", "0.04", "4"], "Lehrbuch: R = 13499.01, gesamt 53996.05"))
    V.append(make(fn, ["100000", "0.04", "10"], "Lehrbuch: Annuitaet"))
    V.append(make(fn, ["10000", "0.05", "4"], "Lehrbuch: Tilgungsplan"))
    V.append(make(fn, ["10000", "0", "4"], "i = 0: K0/n"))
    V.append(make(fn, ["10000", "0.05", "1"], "n = 1"))
    V.append(make(fn, ["200000", "0.03/12", "360"], "Monatsraten 30 Jahre"))
    V.append(make(fn, ["10000", "0.05", "2.5"], "Fehler: n nicht ganz"))
    V.append(make(fn, ["10000", "0.05", "0"], "Fehler: n = 0"))
    V.append(make(fn, ["0", "0.05", "4"], "Fehler: K0 = 0"))

    # ------------------------------------------------------------------ tilgungsplan / tilgplanraten
    fn = "tilgungsplan"
    V.append(make(fn, ["10000", "0.05", "4"], "Lehrbuch: Tilgungsplan"))
    V.append(make(fn, ["100000", "0.04", "10"], "Lehrbuch: Tilgungsplan"))
    V.append(make(fn, ["49000", "0.04", "4"], "Lehrbuch: Plan endet bei 0"))
    V.append(make(fn, ["10000", "0", "4"], "i = 0"))
    V.append(make(fn, ["10000", "0.05", "1"], "n = 1"))
    V.append(make(fn, ["1000", "1/20", "3"], "exakter Bruch"))
    V.append(make(fn, ["10000", "0.05", "0"], "Fehler: n = 0"))
    V.append(make(fn, ["10000", "0.05", "601"], "Fehler: n > 600"))
    V.append(make(fn, ["-10000", "0.05", "4"], "Fehler: K0 < 0"))
    fn = "tilgplanraten"
    V.append(make(fn, ["10000", "0.05", "4"], "Lehrbuch: Ratentilgung"))
    V.append(make(fn, ["49000", "0.04", "4"], "Lehrbuch: als Ratentilgung"))
    V.append(make(fn, ["10000", "0", "5"], "i = 0"))
    V.append(make(fn, ["10000", "0.05", "1"], "n = 1"))
    V.append(make(fn, ["1000", "0.03", "3"], "K0/n nicht endlich darstellbar (1000/3)"))
    V.append(make(fn, ["10000", "0.05", "4.5"], "Fehler: n nicht ganz"))
    V.append(make(fn, ["10000", "-1", "4"], "Fehler: i = -1"))
    V.append(make(fn, ["0", "0.05", "4"], "Fehler: K0 = 0"))

    # ------------------------------------------------------------------ tilgplanannu
    fn = "tilgplanannu"
    V.append(make(fn, ["10000", "0.05", "3000"], "Lehrbuch: Schema A1=K0*i+T1 bei gegebener Annuitaet"))
    V.append(make(fn, ["20000", "0.03", "4100"], "Lehrbuch: Zeile 1: Zinsen 600, T1 3500"))
    V.append(make(fn, ["49000", "0.04", "13499.012222875"], "Lehrbuch: Annuitaet genau -> 4 Zeilen"))
    V.append(make(fn, ["10000", "0.05", "2820.1183260346"], "Annuitaet aus Lehrbuch-Beispiel -> 4 Zeilen"))
    V.append(make(fn, ["10000", "0", "3000"], "i = 0: Restrate 1000"))
    V.append(make(fn, ["10000", "0.05", "20000"], "Annuitaet groesser als Schuld: eine Zeile"))
    V.append(make(fn, ["10000", "0.05", "500"], "Fehler: A = K0*i, nie getilgt"))
    V.append(make(fn, ["10000", "0.05", "400"], "Fehler: A < K0*i"))
    V.append(make(fn, ["10000", "0.001", "11"], "Fehler: mehr als 600 Zeilen"))
    V.append(make(fn, ["10000", "0.05", "0"], "Fehler: A = 0"))

    # ------------------------------------------------------------------ rueckfluesse
    fn = "rueckfluesse"
    V.append(make(fn, ["{50000,60000,70000}", "{20000,25000,30000}"], "Lehrbuch"))
    V.append(make(fn, ["{100,50}", "{150,20}"], "negativer Rueckfluss"))
    V.append(make(fn, ["{1/2,1/3}", "{1/4,1/6}"], "exakte Brueche"))
    V.append(make(fn, ["{1000}", "{1000}"], "Rueckfluss 0"))
    V.append(make(fn, ["{1,2,3}", "{1,2}"], "Fehler: verschieden lange Listen"))
    V.append(make(fn, ["5", "{1,2}"], "Fehler: keine Liste"))

    # ------------------------------------------------------------------ kapitalwert
    fn = "kapitalwert"
    V.append(make(fn, ["80000", "{30000,35000,40000}", "0.08"], "Lehrbuch"))
    V.append(make(fn, ["100000", "{30000,40000,50000,20000}", "0.06"], "Lehrbuch"))
    V.append(make(fn, ["1000", "{300,300,300}", "0.1"], "Lehrbuch: negativ"))
    V.append(make(fn, ["50000", "{0,0,0,0,80000}", "0.07"], "Lehrbuch"))
    V.append(make(fn, ["12000", "{5000,5000,5000}", "0.05"], "Lehrbuch"))
    V.append(make(fn, ["10000", "{6000,-2000,9000}", "0.08"], "Lehrbuch: negativer Rueckfluss"))
    V.append(make(fn, ["80000", "{30000,35000,40000}", "0"], "i = 0: Summe - A0"))
    V.append(make(fn, ["80000", "{30000,35000,40000}", "0.14174451434986"], "beim internen Zinssatz: C0 = 0",
                  absfloor="1e-6"))
    V.append(make(fn, ["80000", "{30000,35000,40000}", "-1"], "Fehler: i = -1"))
    V.append(make(fn, ["80000", "30000", "0.08"], "Fehler: R keine Liste"))

    # ------------------------------------------------------------------ internerzins
    fn = "internerzins"
    V.append(make(fn, ["80000", "{30000,35000,40000}"], "Lehrbuch", rel="1e-8"))
    V.append(make(fn, ["100000", "{30000,40000,50000,20000}"], "Lehrbuch", rel="1e-8"))
    V.append(make(fn, ["1000", "{300,300,300}"], "Lehrbuch: negativ", rel="1e-8"))
    V.append(make(fn, ["50000", "{0,0,0,0,80000}"], "Lehrbuch", rel="1e-8"))
    V.append(make(fn, ["12000", "{5000,5000,5000}"], "Lehrbuch", rel="1e-8"))
    V.append(make(fn, ["100", "{105}"], "Lehrbuch: 100 sofort oder 105 in einem Jahr: 5 %", rel="1e-8"))
    V.append(make(fn, ["10000", "{6000,-2000,9000}"], "Lehrbuch: negativer Rueckfluss", rel="1e-8"))
    V.append(make(fn, ["-7100", "{-2900,5100,-2900,3100,-2900,-2900,-2900,-2900}"],
                  "Lehrbuch: Differenz Angebot 2 - Angebot 1", rel="1e-8"))
    V.append(make(fn, ["-27100", "{-12100,-8100,-8000,-8000,-8000,-8000,-8000,-8000,-8000,-8000}"],
                  "Lehrbuch: Differenz Angebot 1 - Angebot 2", rel="1e-8"))
    V.append(make(fn, ["1000", "{1000}"], "interner Zinssatz 0"))
    V.append(make(fn, ["100", "{230,-132}"], "zwei interne Zinssaetze 10 % und 20 %"))
    V.append(make(fn, ["100", "{220,-121}"], "doppelte Nullstelle: C0 beruehrt 0 bei 10 %"))
    V.append(make(fn, ["1000", "{100,100,1100,0,0}"], "nachfolgende Nullen (Anleihe 10 %)", rel="1e-8"))
    V.append(make(fn, ["1000", "{-100,-100}"], "Fehler: nur negative Rueckfluesse"))
    V.append(make(fn, ["1000", "{0,0}"], "Fehler: alle Rueckfluesse 0"))
    V.append(make(fn, ["0", "{100,100}"], "Fehler: A0 = 0"))
    V.append(make(fn, ["1000", "500"], "Fehler: R keine Liste"))

    # ------------------------------------------------------------------ modinternzins
    fn = "modinternzins"
    V.append(make(fn, ["80000", "{30000,35000,40000}", "0.05"], "Lehrbuch"))
    V.append(make(fn, ["100000", "{30000,40000,50000,20000}", "0.04"], "Lehrbuch"))
    V.append(make(fn, ["1000", "{300,300,300}", "0.03"], "Lehrbuch: negativ"))
    V.append(make(fn, ["50000", "{0,0,0,0,80000}", "0.07"], "Lehrbuch: gleich dem internen Zinssatz"))
    V.append(make(fn, ["12000", "{5000,5000,5000}", "0.05"], "Lehrbuch"))
    V.append(make(fn, ["10000", "{6000,-2000,9000}", "0.05"], "Lehrbuch: negativer Rueckfluss: alle R werden aufgezinst"))
    V.append(make(fn, ["1000", "{1100}", "0.05"], "n = 1: i_mod = R1/A0 - 1"))
    V.append(make(fn, ["1000", "{100,-500}", "0.05"], "Fehler: E <= 0"))
    V.append(make(fn, ["0", "{100}", "0.05"], "Fehler: A0 = 0"))
    V.append(make(fn, ["1000", "{100}", "-1"], "Fehler: iw = -1"))
    return V


def build():
    vecs = specs()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors", "p12_finanz.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return os.path.normpath(out), len(vecs)


# ============================================================================= self-checks

def crosscheck():
    def close(a, b, rel=mp.mpf("1e-30")):
        return abs(a - b) <= rel * max(1, abs(a), abs(b))

    rnd = random.Random(11)
    # rounded results printed in the textbook examples
    assert round(float(zinseszins(M(2000), M("0.06"), M(6), None)["Kn"]), 2) == 2837.04
    assert round(float(zinseszins(M(2000), M("0.06"), M(6), None)["Faktor q^n"]), 4) == 1.4185
    r = zinseszins(M(4000), M("0.05"), None, M(5500))
    assert round(float(r["n"]), 2) == 6.53 and r["n aufgerundet"] == 7 and round(float(r["Kn bei n aufger."]), 2) == 5628.40
    assert round(float(zinseszins(None, M("0.045"), M(3), M(35000))["K0"]), 2) == 30670.38
    assert round(float(zinseszins(M(4000), None, M(3), M(5125))["i"]), 4) == 0.0861
    r = rentenendwert(M(200), M("0.03"), None, M(5500), 1)
    assert round(float(r["n"]), 2) == 19.90 and r["n aufgerundet"] == 20 and round(float(r["E bei n aufger."]), 2) == 5535.30
    assert round(float(rentenendwert(M(200), M("0.03"), M(18), None, 1)["E"]), 2) == 4823.37
    assert round(float(rentenendwert(None, M("0.03"), M(18), M(5500), 1)["R"]), 2) == 228.06
    assert round(float(rentenbarwert(M(2900), M("0.055"), M(9), None, 1)["B"]), 2) == 21270.24
    b2 = barwertsumme([M(10000), M(8000), M(6000)], [M(0), M(2), M(4)], M("0.055"))
    assert round(float(b2), 2) == 22030.92
    assert [round(float(x[2]), 2) for x in barwerttabelle([M(10000), M(8000), M(6000)], [M(0), M(2), M(4)],
                                                           M("0.055"))] == [10000.00, 7187.62, 4843.30]
    assert ewigerente(M(3500), M("0.02"), None, 0)["B"] == 175000
    assert mittlererzins([M("0.02"), M("0.03"), M("0.04")]) < M("0.03")
    # annuity formulas vs explicit payment sums (closed forms) and B*q^n = E
    for _ in range(300):
        R = M(rnd.uniform(1, 1000))
        i = M(rnd.uniform(-0.3, 0.3))
        n = rnd.randint(1, 60)
        q = 1 + i
        t = rente(R, i, M(n))
        assert close(t["E nachschüssig"], mp.fsum(R * q ** (n - j) for j in range(1, n + 1)))
        assert close(t["B nachschüssig"], mp.fsum(R * q ** (-j) for j in range(1, n + 1)))
        assert close(t["E vorschüssig"], mp.fsum(R * q ** (n - j + 1) for j in range(1, n + 1)))
        assert close(t["B vorschüssig"], mp.fsum(R * q ** (-(j - 1)) for j in range(1, n + 1)))
        assert close(t["B nachschüssig"] * q ** n, t["E nachschüssig"])
        assert close(t["B vorschüssig"] * q ** n, t["E vorschüssig"])
        for vs in (0, 1):
            key = "E vorschüssig" if vs else "E nachschüssig"
            E = t[key]
            assert close(rentenendwert(R, i, M(n), None, vs)["E"], E)
            assert close(rentenendwert(None, i, M(n), E, vs)["R"], R, mp.mpf("1e-25"))
            assert close(rentenendwert(R, i, None, E, vs)["n"], n, mp.mpf("1e-25"))
            if n + vs > 1:
                assert close(rentenendwert(R, None, M(n), E, vs)["i"], i, mp.mpf("1e-25"))
            key = "B vorschüssig" if vs else "B nachschüssig"
            B = t[key]
            assert close(rentenbarwert(R, i, M(n), None, vs)["B"], B)
            assert close(rentenbarwert(None, i, M(n), B, vs)["R"], R, mp.mpf("1e-25"))
            if i != 0:
                assert close(rentenbarwert(R, i, None, B, vs)["n"], n, mp.mpf("1e-20"))
            if n - vs > 0:
                assert close(rentenbarwert(R, None, M(n), B, vs)["i"], i, mp.mpf("1e-25"))
    # ewige Rente = limit of the finite annuity
    for vs in (0, 1):
        lim = rentenbarwert(M(1000), M("0.04"), M(5000), None, vs)["B"]
        assert close(lim, ewigerente(M(1000), M("0.04"), None, vs)["B"], mp.mpf("1e-30"))
    # interest-rate round trips
    for _ in range(200):
        K0, i, n = M(rnd.uniform(1, 1e5)), M(rnd.uniform(-0.5, 0.5)), M(rnd.randint(1, 50))
        Kn = zinseszins(K0, i, n, None)["Kn"]
        assert close(zinseszins(None, i, n, Kn)["K0"], K0)
        assert close(zinseszins(K0, None, n, Kn)["i"], i, mp.mpf("1e-25"))
        if i != 0:
            assert close(zinseszins(K0, i, None, Kn)["n"], n, mp.mpf("1e-25"))
        m = M(rnd.choice([1, 2, 4, 12, 52, 365]))
        im = zinsumrechnung(i, m, None)["im"]
        assert close(zinsumrechnung(None, m, im)["i"], i, mp.mpf("1e-25"))
        assert close(unterjaehrig(K0, im, m, n, None)["Kn"], Kn, mp.mpf("1e-25"))
        Kn = einfachzins(K0, i, n, None)["Kn"]
        assert close(einfachzins(K0, None, n, Kn)["i"], i, mp.mpf("1e-25"))
    # amortisation: month-by-month bookkeeping, sum of Tilgung = K0, last Restschuld 0
    for _ in range(50):
        K0, i, n = M(rnd.uniform(1e3, 1e6)), M(rnd.uniform(-0.05, 0.2)), rnd.randint(1, 40)
        plan = tilgungsplan(K0, i, M(n))
        assert close(mp.fsum(r[2] for r in plan), K0) and abs(plan[-1][4]) < mp.mpf("1e-25") * K0
        A = kredit(K0, i, M(n))["Annuität A"]
        assert all(close(r[3], A) for r in plan)
        assert close(rentenbarwert(A, i, M(n), None, 0)["B"], K0)
        plan = tilgplanraten(K0, i, M(n))
        assert close(mp.fsum(r[2] for r in plan), K0) and abs(plan[-1][4]) < mp.mpf("1e-25") * K0
        A2 = A * M(rnd.uniform(1.0, 1.5))
        if A2 > K0 * i:
            plan = tilgplanannu(K0, i, A2)
            assert plan != ERR and close(mp.fsum(r[2] for r in plan), K0, mp.mpf("1e-25"))
            assert len(plan) <= n
    # internal rate: C0 = 0 there; modified internal rate with all R >= 0 equals the usual MIRR
    for _ in range(100):
        A0 = M(rnd.uniform(100, 1e5))
        R = [M(rnd.uniform(0, A0)) for _ in range(rnd.randint(1, 8))]
        r = internerzins(A0, R)
        assert r != ERR and not isinstance(r, tuple)
        assert abs(kapitalwert(A0, R, r)) < mp.mpf("1e-25") * A0
    print("ALL CROSS-CHECKS PASSED")


if __name__ == "__main__":
    import sys
    if "--fast" not in sys.argv:
        crosscheck()
    path, cnt = build()
    print("wrote", path, cnt, "vectors")
