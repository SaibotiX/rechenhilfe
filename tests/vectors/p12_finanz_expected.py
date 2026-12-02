"""Expected values for the test vectors of package p12_finanz.

Run:  .venv/bin/python tests/vectors/p12_finanz_expected.py
It recomputes every expected number from the usual textbook formulas of financial mathematics
with mpmath (40 digits) -- independently of the Basic sources and of the emulator -- and writes
tests/vectors/p12_finanz.json .

Formulas:
  einfache Verzinsung   Kn = K0*(1+i*n)
  Zinseszinsen          Kn = K0*(1+i)^n
  unterjaehrig          Kn = K0*(1+im)^(n*m);  im = (1+i)^(1/m)-1, i = (1+im)^m-1   (conformal rate)
  Bankkonvention        Periodenzins inom/m, effektiv (1+inom/m)^m-1      (nominal-rate reading)
  capital-gains tax     p_eff = (1-st)*p
  wechselnde Zinssaetze p = ((1+p1)...(1+pn))^(1/n)-1
  Barwert               B = K*(1+i)^(-n)
  Renten                E_nach = R*(q^n-1)/(q-1), E_vor = E_nach*q,
                        B_nach = E_nach/q^n, B_vor = E_nach/q^(n-1)
  ewige Rente           B_nach = R/i, B_vor = R*q/i
  Tilgungsplan          Zins = Restschuld_vorher*i, Annuitaet = Zins+Tilgung, Rest = vorher-Tilgung
  Kapitalwert           C0 = -A0 + sum R_t/(1+i)^t
  interner Zinssatz     C0(i_intern) = 0
  mod. interner Zins    A0*(1+i_mod)^n = E, E = sum R_t*(1+iw)^(n-t)
Independence: annuity values are computed here as explicit sums of the single payments (each
compounded/discounted individually) and compared with the closed forms; unknown rates are found by
bisection on the explicit sums (renten) and by mpmath.polyroots (internal rate); the amortisation
schedules are simulated with exact fractions.  Known textbook results (rounded values of worked
examples) are used only as cross-checks (assert).
"""
from __future__ import annotations

import json
import math
from fractions import Fraction as Fr
from pathlib import Path

from mpmath import mp, mpf, ln, polyroots, sqrt

mp.dps = 40
REL = "rel 1e-9"
ABS = "abs 1e-9"
NUM = "rel 1e-8"            # rates found numerically by nSolve / polyRoots in the Basic code

VECTORS: list[dict] = []


def M(v) -> mpf:
    if isinstance(v, Fr):
        return mpf(v.numerator) / v.denominator
    return mpf(v) if not isinstance(v, str) else mpf(v)


def num(v) -> float:
    return float(M(v)) if isinstance(v, Fr) else float(v)


def lab(label: str, value, tol: str | None = None) -> dict:
    value = num(value)
    return {"label": label, "value": value, "tol": tol or (ABS if value == 0 else REL)}


def lab_s(label: str, text: str) -> dict:
    return {"label": label, "string": text}


def val(value, tol: str | None = None) -> dict:
    value = num(value)
    return {"value": value, "tol": tol or (ABS if value == 0 else REL)}


def vec(fn: str, call: str, source: str, *checks: dict) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": list(checks)})


def err(fn: str, call: str, source: str, prefix: str = "Fehler: ") -> None:
    vec(fn, call, source, {"startswith": prefix})


def close(a, b, rel=1e-9) -> bool:
    return abs(M(a) - M(b)) <= rel * max(abs(M(b)), mpf(1))


def bisect(f, lo, hi, it=200):
    """Root of a monotone function f on [lo, hi] (sign change required)."""
    lo, hi = mpf(lo), mpf(hi)
    flo = f(lo)
    assert flo * f(hi) < 0, (lo, hi)
    for _ in range(it):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm < 0) == (flo < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def ceil_years(n) -> int:
    return int(math.ceil(float(M(n)) - 1e-9))


E_X = "Fehler: genau eine"

# ---------------------------------------------------------------- explicit-sum helpers (no closed forms)


def e_sum(R, i, n, vs):
    """Endwert: payment k (k=1..n) at the end (vs=0) / beginning (vs=1) of period k, value at time n."""
    q = 1 + M(i)
    return sum(M(R) * q ** (n - k + vs) for k in range(1, n + 1))


def b_sum(R, i, n, vs):
    """Barwert: the same payments discounted to time 0."""
    q = 1 + M(i)
    return sum(M(R) * q ** (-(k - vs)) for k in range(1, n + 1))


def e_closed(R, i, n, vs):
    R, i = M(R), M(i)
    if i == 0:
        return n * R
    q = 1 + i
    return R * (q ** n - 1) / (q - 1) * q ** vs


def b_closed(R, i, n, vs):
    R, i = M(R), M(i)
    if i == 0:
        return n * R
    q = 1 + i
    return R * (q ** n - 1) / (q - 1) / q ** (n - vs)


# =========================================================================== einfachzins
# Kn = K0*(1+i*n)


def ez_rows(k0, i, n, kn):
    assert close(M(k0) * (1 + M(i) * M(n)), kn, 1e-25)
    return [lab("K0", k0), lab("i", i), lab("n", n), lab("Kn", kn), lab("Zinsen Kn-K0", M(kn) - M(k0))]


kn = M(1000) * (1 + M("0.03") * 5)
assert close(kn, 1150)                                                    # textbook value
vec("einfachzins", "einfachzins(1000,0.03,5,x)", "Lehrbuch: einfache Verzinsung",
    *ez_rows(1000, "0.03", 5, kn))
kn = M(2500) * (1 + M("0.045") * M("0.5"))
assert close(kn, 2556.25)                                                 # textbook value
vec("einfachzins", "einfachzins(2500,0.045,0.5,x)", "Lehrbuch: einfache Verzinsung, halbes Jahr",
    *ez_rows(2500, "0.045", "0.5", kn))
n7 = mpf(7) / 12
kn = M(8000) * (1 + M("0.02") * n7)
assert close(kn, 8093.333333333333)                                       # textbook value
vec("einfachzins", "einfachzins(8000,0.02,7/12,x)", "Lehrbuch: einfache Verzinsung, 7 Monate",
    *ez_rows(8000, "0.02", n7, kn))
vec("einfachzins", "einfachzins(x,0.03,5,1150)", "Lehrbuch: einfache Verzinsung umgeformt: K0 gesucht",
    *ez_rows(M(1150) / (1 + M("0.03") * 5), "0.03", 5, 1150))
vec("einfachzins", "einfachzins(2500,x,0.5,2556.25)", "Lehrbuch: einfache Verzinsung umgeformt: i gesucht",
    *ez_rows(2500, (M("2556.25") / 2500 - 1) / M("0.5"), "0.5", "2556.25"))
vec("einfachzins", "einfachzins(1000,0.04,x,1300)", "Lehrbuch: einfache Verzinsung umgeformt: n gesucht",
    *ez_rows(1000, "0.04", (M(1300) / 1000 - 1) / M("0.04"), 1300))
err("einfachzins", "einfachzins(1000,0.03,5,1150)", "Fehlerfall: keine Größe ist x", E_X)
err("einfachzins", "einfachzins(x,0.03,x,1150)", "Fehlerfall: zwei Größen sind x", E_X)
err("einfachzins", "einfachzins(1000,0,x,1300)", "Fehlerfall: n gesucht, i = 0", "Fehler: i darf nicht 0 sein")
err("einfachzins", "einfachzins(1000,x,0,1300)", "Fehlerfall: i gesucht, n = 0", "Fehler: n darf nicht 0 sein")
err("einfachzins", "einfachzins(1000,0.04,x,900)", "Fehlerfall: n wäre negativ", "Fehler: n wäre negativ")

# =========================================================================== zinseszins
# Kn = K0*(1+i)^n


def zz_rows(k0, i, n, kn, n_unknown=False):
    k0, i, n, kn = M(k0), M(i), M(n), M(kn)
    # year-by-year compounding as an independent check (whole n only)
    if n == int(n) and n >= 0:
        k = k0
        for _ in range(int(n)):
            k = k + k * i
        assert close(k, kn, 1e-20)
    assert close(k0 * (1 + i) ** n, kn, 1e-25)
    rows = [lab("K0", k0), lab("i", i), lab("n", n), lab("Kn", kn), lab("q=1+i", 1 + i),
            lab("Faktor q^n", (1 + i) ** n), lab("Zinsen Kn-K0", kn - k0)]
    if n_unknown:
        g = ceil_years(n)
        rows += [lab("n aufgerundet", g, ABS), lab("Kn bei n aufger.", k0 * (1 + i) ** g)]
    return rows


kn = 2000 * (1 + M("0.06")) ** 6
assert close(kn, 2837.038224512001)                                      # textbook value
vec("zinseszins", "zinseszins(2000,0.06,6,x)", "Lehrbuch: K6 = 2837,04 €, q^6 = 1,4185",
    *zz_rows(2000, "0.06", 6, kn))
i16b = (M(5125) / 4000) ** (mpf(1) / 3) - 1
assert close(i16b, 0.08612037144215301)                                  # textbook value
vec("zinseszins", "zinseszins(4000,x,3,5125)", "Lehrbuch: p = 8,61 %",
    *zz_rows(4000, i16b, 3, 5125))
n16c = ln(M(5500) / 4000) / ln(M("1.05"))
assert close(n16c, 6.52700675514537) and ceil_years(n16c) == 7           # textbook value
assert close(4000 * M("1.05") ** 7, 5628.401690625002)
vec("zinseszins", "zinseszins(4000,0.05,x,5500)", "Lehrbuch: n ≈ 6,53 → 7 Jahre, K7 = 5628,40 €",
    *zz_rows(4000, "0.05", n16c, 5500, n_unknown=True))
k016d = M(35000) * M("1.045") ** -3
assert close(k016d, 30670.38114192183)                                   # textbook value
vec("zinseszins", "zinseszins(x,0.045,3,35000)", "Lehrbuch: Barwert 30670,38 €",
    *zz_rows(k016d, "0.045", 3, 35000))
kn = 1000 * M("1.05") ** 10
assert close(kn, 1628.894626777442)                                      # textbook value
vec("zinseszins", "zinseszins(1000,0.05,10,x)", "Lehrbuch: Kn=K0·q^n",
    *zz_rows(1000, "0.05", 10, kn))
ip = M(2) ** (mpf(1) / 10) - 1
assert close(ip, 0.07177346253629313)                                    # textbook value
vec("zinseszins", "zinseszins(1000,x,10,2000)", "Lehrbuch: Verdopplung in 10 Jahren: p",
    *zz_rows(1000, ip, 10, 2000))
nn = ln(M(2)) / ln(M("1.05"))
assert close(nn, 14.206699082890461) and ceil_years(nn) == 15            # textbook value
vec("zinseszins", "zinseszins(1000,0.05,x,2000)", "Lehrbuch: Laufzeit aufrunden: 14,21 → 15 Jahre",
    *zz_rows(1000, "0.05", nn, 2000, n_unknown=True))
kn = 15000 * M("1.0175") ** 8
assert close(kn, 17233.226744338914)                                     # textbook value
vec("zinseszins", "zinseszins(15000,0.0175,8,x)", "Lehrbuch: Zinseszinsen",
    *zz_rows(15000, "0.0175", 8, kn))
kn = 1000 * (1 + M("0.75") * M("0.04")) ** 10
assert close(kn, 1343.9163793441223)                                     # textbook value
vec("zinseszins", "zinseszins(1000,0.75*0.04,10,x)", "Lehrbuch: Steuer: peff = 0,75·4 % = 3 %, K10",
    *zz_rows(1000, M("0.75") * M("0.04"), 10, kn))
# edge: n exactly whole although computed with decimals -> n aufgerundet must stay 10
vec("zinseszins", "zinseszins(1000,0.05,x,1000*1.05^10)", "Randfall: n ist genau 10 → n aufgerundet = 10 (nicht 11)",
    *zz_rows(1000, "0.05", 10, 1000 * M("1.05") ** 10, n_unknown=True))
err("zinseszins", "zinseszins(2000,0.06,6,5)", "Fehlerfall: keine Größe ist x", E_X)
err("zinseszins", "zinseszins(x,0.06,x,5)", "Fehlerfall: zwei Größen sind x", E_X)
err("zinseszins", "zinseszins(1000,0,x,2000)", "Fehlerfall: n gesucht, i = 0", "Fehler: i darf nicht 0 sein")
err("zinseszins", "zinseszins(-1000,0.05,10,x)", "Fehlerfall: K0 negativ", "Fehler: K0 und Kn müssen größer als 0 sein")
err("zinseszins", "zinseszins(1000,-1,10,x)", "Fehlerfall: i = −100 %", "Fehler: i muss größer als −1 sein")
err("zinseszins", "zinseszins(1000,x,0,2000)", "Fehlerfall: i gesucht, n = 0", "Fehler: n darf nicht 0 sein")
err("zinseszins", "zinseszins(2000,0.05,x,1000)", "Fehlerfall: n wäre negativ", "Fehler: n wäre negativ")

# =========================================================================== unterjaehrig
# Kn = K0*(1+im)^(n*m)


def uj_rows(k0, im, m, n, kn, n_unknown=False):
    k0, im, n, kn = M(k0), M(im), M(n), M(kn)
    assert close(k0 * (1 + im) ** (n * m), kn, 1e-25)
    rows = [lab("K0", k0), lab("im", im), lab("m", m), lab("n", n), lab("Kn", kn),
            lab("Perioden n·m", n * m), lab("i effektiv", (1 + im) ** m - 1)]
    if n_unknown:
        g = ceil_years(n * m)
        rows += [lab("n·m aufgerundet", g, ABS), lab("Kn bei n·m aufg.", k0 * (1 + im) ** g)]
    return rows


kn = 1000 * M("1.0025") ** 60
assert close(kn, 1161.616781555274)                                      # textbook value
vec("unterjaehrig", "unterjaehrig(1000,0.0025,12,5,x)", "Lehrbuch: unterjährige Verzinsung, monatlich",
    *uj_rows(1000, "0.0025", 12, 5, kn))
kn = 5000 * M("1.01") ** 12
assert close(kn, 5634.125150659848)                                      # textbook value
vec("unterjaehrig", "unterjaehrig(5000,0.01,4,3,x)", "Lehrbuch: unterjährige Verzinsung, quartalsweise",
    *uj_rows(5000, "0.01", 4, 3, kn))
kn = 2000 * M("1.015") ** 20
assert close(kn, 2693.710013100112)                                      # textbook value
vec("unterjaehrig", "unterjaehrig(2000,0.015,2,10,x)", "Lehrbuch: unterjährige Verzinsung, p. s.",
    *uj_rows(2000, "0.015", 2, 10, kn))
p4 = M("1.15") ** (mpf(1) / 4) - 1
kn = 1000 * (1 + p4) ** 6
assert close(kn, 1233.2376088978149)                                     # textbook value (conformal rate)
vec("unterjaehrig", "unterjaehrig(1000,1.15^(1/4)-1,4,1.5,x)", "Lehrbuch: konformer Quartalszins (übliche Definition): 1233,24 €",
    *uj_rows(1000, p4, 4, "1.5", kn))
kn = 1000 * M("1.0375") ** 6
assert close(kn, 1247.1785483131414)                                     # textbook value (nominal-rate reading)
vec("unterjaehrig", "unterjaehrig(1000,0.0375,4,1.5,x)", "Lehrbuch: Lesart Bank 15 %/4 = 3,75 % p. q.: 1247,18 €",
    *uj_rows(1000, "0.0375", 4, "1.5", kn))
p12 = M("1.06") ** (mpf(1) / 12) - 1
e5 = sum(150 * (1 + p12) ** (60 - k + 1) for k in range(1, 61))          # 60 monthly instalments, beginning of month
kn = e5 * (1 + p12) ** 24
assert close(e5, 10473.601757360735) and close(kn, 11768.138934570527)   # textbook value
vec("unterjaehrig", "unterjaehrig(150*1.06^(1/12)*(1.06^5-1)/(1.06^(1/12)-1),1.06^(1/12)-1,12,2,x)",
    "Lehrbuch: Guthaben nach 5 Jahren (10473,60 €) noch 2 Jahre monatlich verzinst: 11768,14 €",
    *uj_rows(e5, p12, 12, 2, kn))
vec("unterjaehrig", "unterjaehrig(x,0.0025,12,5,1161.616781555274)", "Lehrbuch: unterjährig umgeformt: K0 gesucht",
    *uj_rows(M("1161.616781555274") / M("1.0025") ** 60, "0.0025", 12, 5, "1161.616781555274"))
im = (M("5634.125150659848") / 5000) ** (mpf(1) / 12) - 1
vec("unterjaehrig", "unterjaehrig(5000,x,4,3,5634.125150659848)", "Lehrbuch: unterjährig umgeformt: im gesucht",
    *uj_rows(5000, im, 4, 3, "5634.125150659848"))
nu = ln(M(2)) / (12 * ln(M("1.005")))
vec("unterjaehrig", "unterjaehrig(1000,0.005,12,x,2000)", "Lehrbuch: unterjährig umgeformt: n gesucht (Verdopplung bei 0,5 % p. m.)",
    *uj_rows(1000, "0.005", 12, nu, 2000, n_unknown=True))
err("unterjaehrig", "unterjaehrig(1000,0.0025,x,5,x)", "Fehlerfall: m ist x", "Fehler: m (Zinsperioden pro Jahr)")
err("unterjaehrig", "unterjaehrig(1000,0.0025,0,5,x)", "Fehlerfall: m = 0", "Fehler: m muss eine positive ganze Zahl sein")
err("unterjaehrig", "unterjaehrig(1000,0.0025,2.5,5,x)", "Fehlerfall: m nicht ganzzahlig", "Fehler: m muss eine positive ganze Zahl sein")
err("unterjaehrig", "unterjaehrig(x,0.0025,12,x,1000)", "Fehlerfall: zwei Größen sind x", E_X)
err("unterjaehrig", "unterjaehrig(1000,0,12,x,2000)", "Fehlerfall: n gesucht, im = 0", "Fehler: im darf nicht 0 sein")

# =========================================================================== zinsumrechnung
# im = (1+i)^(1/m) - 1 ; i = (1+im)^m - 1


def zu_rows(i, m, im):
    i, im = M(i), M(im)
    assert close((1 + im) ** m, 1 + i, 1e-30)
    return [lab("i", i), lab("m", m), lab("im", im)]


for (i, m, exp_im) in [("0.04", 12, 0.0032737397821989145),
                       ("0.04", 4, 0.009853406548968824),
                       ("0.04", 2, 0.01980390271855703),
                       ("0.06", 12, 0.004867550565343048)]:
    im = (1 + M(i)) ** (mpf(1) / m) - 1
    assert close(im, exp_im)
    vec("zinsumrechnung", f"zinsumrechnung({i},{m},x)", "Lehrbuch: äquivalente Zinssätze im = m-te Wurzel(1+i) − 1",
        *zu_rows(i, m, im))
im = M("1.15") ** (mpf(1) / 4) - 1
assert close(im, 0.035558076341622114)                                   # textbook value (conformal quarterly rate)
vec("zinsumrechnung", "zinsumrechnung(0.15,4,x)", "Lehrbuch: konformer Quartalszinssatz zu 15 % p. a.",
    *zu_rows("0.15", 4, im))
for (im, m, exp_i) in [("0.005", 12, 0.06167781186449957),
                       ("0.01", 4, 0.04060401),
                       ("0.02", 2, 0.0404),
                       ("0.02", 4, 0.08243215999999998)]:
    i = (1 + M(im)) ** m - 1
    assert close(i, exp_i)
    vec("zinsumrechnung", f"zinsumrechnung(x,{m},{im})", "Lehrbuch: effektiver Jahreszinssatz i = (1+im)^m − 1",
        *zu_rows(i, m, im))
vec("zinsumrechnung", "zinsumrechnung(0.08243216,4,x)", "Lehrbuch: Rückrichtung pk",
    *zu_rows("0.08243216", 4, M("1.08243216") ** (mpf(1) / 4) - 1))
err("zinsumrechnung", "zinsumrechnung(x,12,x)", "Fehlerfall: i und im sind x", E_X)
err("zinsumrechnung", "zinsumrechnung(0.04,12,0.003)", "Fehlerfall: keine Größe ist x", E_X)
err("zinsumrechnung", "zinsumrechnung(0.04,x,0.003)", "Fehlerfall: m ist x", "Fehler: m (Zinsperioden pro Jahr)")
err("zinsumrechnung", "zinsumrechnung(0.04,-12,x)", "Fehlerfall: m negativ", "Fehler: m muss eine positive ganze Zahl sein")
err("zinsumrechnung", "zinsumrechnung(-1.5,12,x)", "Fehlerfall: i kleiner als −100 %", "Fehler: i muss größer als −1 sein")

# =========================================================================== nominalzins
# relative Periodenzins inom/m, effektiver Jahreszins (1+inom/m)^m - 1


def nz_rows(inom, m):
    inom = M(inom)
    p = inom / m
    eff = (1 + p) ** m - 1
    return [lab("i nominal", inom), lab("m", m), lab("Periodenzins i/m", p), lab("eff. Jahreszins", eff)], eff


rows, eff = nz_rows("0.15", 4)
assert close(eff, 0.15865041503906285)                                   # textbook value (nominal-rate reading)
vec("nominalzins", "nominalzins(0.15,4)", "Lehrbuch: Lesart Bank: 3,75 % p. q., effektiv 15,87 %", *rows)
rows, eff = nz_rows("0.06", 12)
assert close(eff, 0.06167781186449957)                                   # textbook value (monthly nominal rate)
vec("nominalzins", "nominalzins(0.06,12)", "Lehrbuch: Lesart Bank: 0,5 % p. m.", *rows)
rows, eff = nz_rows("0.0575", 12)
assert abs(float(eff) * 100 - 5.90398) < 5e-6                            # reference guide p.59: eff(5.75,12) = 5.90398
vec("nominalzins", "nominalzins(0.0575,12)", "Handbuch des Rechners: eff(5.75,12) = 5.90398 %", *rows)
rows, eff = nz_rows("0.04", 1)
vec("nominalzins", "nominalzins(0.04,1)", "Randfall m = 1: effektiv = nominal", *rows)
err("nominalzins", "nominalzins(0.06,0)", "Fehlerfall: m = 0", "Fehler: m muss eine positive ganze Zahl sein")
err("nominalzins", "nominalzins(0.06,1.5)", "Fehlerfall: m nicht ganzzahlig", "Fehler: m muss eine positive ganze Zahl sein")
err("nominalzins", "nominalzins(-5,4)", "Fehlerfall: inom/m kleiner als −100 %", "Fehler: inom/m muss größer als −1 sein")

# =========================================================================== kest (capital-gains tax)
vec("kest", "kest(0.04,0.25)", "Lehrbuch: peff = 0,75·p", val(M("0.75") * M("0.04")))
vec("kest", "kest(0.05,0.25)", "Lehrbuch: 5 % mit Steuer → 3,75 %", val(M("0.75") * M("0.05")))
vec("kest", "kest(0.03,0.25)", "Lehrbuch: Steuer 25 % von 3 %",
    val(M("0.75") * M("0.03")))
vec("kest", "kest(0.03,0)", "Randfall: ohne Steuer", val("0.03"))
err("kest", "kest(0.04,25)", "Fehlerfall: Steuersatz in Prozent statt dezimal", "Fehler: st als Dezimalzahl")
err("kest", "kest(0.04,-0.25)", "Fehlerfall: negativer Steuersatz", "Fehler: der Steuersatz st darf nicht negativ sein")

# =========================================================================== mittlererzins


def mittel(lst):
    p = mpf(1)
    for r in lst:
        p *= 1 + M(r)
    return p ** (mpf(1) / len(lst)) - 1


m422 = mittel(["0.03", "0.03", "0.0325", "0.035", "0.06"])
assert close(m422, 0.03743798416305277)                                  # textbook value
vec("mittlererzins", "mittlererzins({0.03,0.03,0.0325,0.035,0.06})", "Lehrbuch: Klettersparbuch: 3,7438 %",
    val(m422))
vec("mittlererzins", "mittlererzins({0.06,0.035,0.0325,0.03,0.03})", "Lehrbuch: umgekehrte Reihenfolge: gleiches Ergebnis",
    val(m422))
mw = mittel(["0.02", "0.03", "0.04"])
assert close(mw, 0.029967636523575703)                                   # textbook value
vec("mittlererzins", "mittlererzins({0.02,0.03,0.04})", "Lehrbuch: Verzinsung mit unterschiedlichen Zinssätzen",
    val(mw))
vec("mittlererzins", "mittlererzins({0.05})", "Randfall: ein einziges Jahr", val("0.05"))
err("mittlererzins", "mittlererzins({0.03,-1.2})", "Fehlerfall: Zinssatz unter −100 %", "Fehler: jeder Zinssatz muss größer als −1 sein")
err("mittlererzins", "mittlererzins(0.03)", "Fehlerfall: keine Liste", "Fehler: die Zinssätze als Liste eingeben")

# =========================================================================== barwert / endwert
b = M(35000) / M("1.045") ** 3
assert close(b, 30670.38114192183)                                       # textbook value
vec("barwert", "barwert(35000,0.045,3)", "Lehrbuch: B = 35000·1,045^(−3) = 30670,38 €", val(b))
b = M(10000) / M("1.03") ** 5
assert close(b, 8626.087843841638)                                       # textbook value
vec("barwert", "barwert(10000,0.03,5)", "Lehrbuch: Abzinsen", val(b))
b = M(105) / M("1.03")
assert close(b, 101.94174757281553)                                      # textbook value
vec("barwert", "barwert(105,0.03,1)", "Lehrbuch: Szenario 1a: Barwert von 105 € bei 3 %", val(b))
b = M(105) / M("1.075")
assert close(b, 97.67441860465117)                                       # textbook value
vec("barwert", "barwert(105,0.075,1)", "Lehrbuch: Szenario 1b: Barwert von 105 € bei 7,5 %", val(b))
vec("barwert", "barwert(8000,0.055,2)", "Lehrbuch: Angebot 2: Barwert der 8000 € in 2 Jahren = 7187,62 €",
    val(M(8000) / M("1.055") ** 2))
vec("barwert", "barwert(500,0,7)", "Randfall i = 0: Barwert = Betrag", val(500))
err("barwert", "barwert(1000,-1,3)", "Fehlerfall: i = −100 %", "Fehler: i muss größer als −1 sein")

k = 5000 * M("1.025") ** 8
assert close(k, 6092.014487549586)                                       # textbook value
vec("endwert", "endwert(5000,0.025,8)", "Lehrbuch: K = B·(1+p)^n", val(k))
vec("endwert", "endwert(100,0.03,1)", "Lehrbuch: Szenario 1a: 100 € heute sind in einem Jahr 103 €",
    val(103))
vec("endwert", "endwert(100,0.075,1)", "Lehrbuch: Szenario 1b: 107,50 €", val("107.5"))
k = 2000 * M("1.06") ** 6
vec("endwert", "endwert(2000,0.06,6)", "Lehrbuch: Endwert 2837,04 €", val(k))
vec("endwert", "endwert(1000,0.05,0)", "Randfall n = 0", val(1000))
err("endwert", "endwert(1000,-2,3)", "Fehlerfall: i kleiner als −100 %", "Fehler: i muss größer als −1 sein")

# =========================================================================== barwertsumme / barwerttabelle
pay18 = [(0, 10000), (2, 8000), (4, 6000)]
bw18 = [M(z) / M("1.055") ** t for t, z in pay18]
assert close(bw18[1], 7187.619325711463) and close(bw18[2], 4843.300459813209)   # textbook value
B2_18 = sum(bw18)
assert close(B2_18, 22030.91978552467)
vec("barwertsumme", "barwertsumme({10000,8000,6000},{0,2,4},0.055)", "Lehrbuch: Angebot 2: B2 = 22030,92 €",
    val(B2_18))
pay427 = [(0, 30000), (1, 20000), (2, 25000)]
B1_427 = sum(M(z) / M("1.025") ** t for t, z in pay427)
assert close(B1_427, 73307.55502676978)                                  # textbook value
vec("barwertsumme", "barwertsumme({30000,20000,25000},{0,1,2},0.025)", "Lehrbuch: Angebot 1: 73307,56 €",
    val(B1_427))
vec("barwertsumme", "barwertsumme({8000,8000,8000,8000,8000,8000,8000,8000,8000,8000},{1,2,3,4,5,6,7,8,9,10},0.025)",
    "Lehrbuch: Angebot 2 als Einzelzahlungen: 70016,51 €",
    val(sum(M(8000) / M("1.025") ** t for t in range(1, 11))))
vec("barwertsumme", "barwertsumme({105},{1},0.03)", "Lehrbuch: Szenario 1a als Liste", val(M(105) / M("1.03")))
err("barwertsumme", "barwertsumme({1000,2000},{1},0.05)", "Fehlerfall: Listen verschieden lang", "Fehler: Z und t müssen gleich viele")
err("barwertsumme", "barwertsumme({1000},{1},-1)", "Fehlerfall: i = −100 %", "Fehler: i muss größer als −1 sein")
err("barwertsumme", "barwertsumme(1000,1,0.05)", "Fehlerfall: Zahlen statt Listen", "Fehler: Z und t als Listen eingeben")

vec("barwerttabelle", "barwerttabelle({10000,8000,6000},{0,2,4},0.055)", "Lehrbuch: Tabelle: 10000,00 / 7187,62 / 4843,30 €",
    {"matrix": [[t, z, num(b)] for (t, z), b in zip(pay18, bw18)], "tol": REL})
vec("barwerttabelle", "barwerttabelle({30000,20000,25000},{0,1,2},0.025)", "Lehrbuch: Angebot 1",
    {"matrix": [[t, z, num(M(z) / M("1.025") ** t)] for t, z in pay427], "tol": REL})
vec("barwerttabelle", "barwerttabelle({105},{1},0.075)", "Lehrbuch: Szenario 1b: eine Zahlung",
    {"matrix": [[1, 105, num(M(105) / M("1.075"))]], "tol": REL})
err("barwerttabelle", "barwerttabelle({1000,2000},{1,2,3},0.05)", "Fehlerfall: Listen verschieden lang", "Fehler: Z und t müssen gleich viele")
err("barwerttabelle", "barwerttabelle({1000},{1},-1.5)", "Fehlerfall: i unter −100 %", "Fehler: i muss größer als −1 sein")

# =========================================================================== rente


def rente_rows(R, i, n):
    vals = {}
    for vs, tag in ((0, "nachschüssig"), (1, "vorschüssig")):
        e, bb = e_sum(R, i, n, vs), b_sum(R, i, n, vs)
        assert close(e, e_closed(R, i, n, vs), 1e-25) and close(bb, b_closed(R, i, n, vs), 1e-25)
        vals["E " + tag], vals["B " + tag] = e, bb
    return [lab(k, vals[k]) for k in ("E nachschüssig", "B nachschüssig", "E vorschüssig", "B vorschüssig")], vals


rows, v = rente_rows(1000, "0.03", 10)
assert close(v["E nachschüssig"], 11463.879311470731) and close(v["B vorschüssig"], 8786.108921879104)   # textbook value
vec("rente", "rente(1000,0.03,10)", "Lehrbuch: Rentenrechnung", *rows)
rows, v = rente_rows(250, "0.004", 60)
assert close(v["B nachschüssig"], 13312.216955005188)                    # textbook value
vec("rente", "rente(250,0.004,60)", "Lehrbuch: Rentenrechnung monatlich", *rows)
rows, v = rente_rows(1200, "0.05", 1)
vec("rente", "rente(1200,0.05,1)", "Lehrbuch: Rentenrechnung n = 1", *rows)
rows, v = rente_rows(500, "-0.01", 20)
assert close(v["E vorschüssig"], 9013.606588937071)                      # textbook value
vec("rente", "rente(500,-0.01,20)", "Lehrbuch: Rentenrechnung, negativer Zinssatz", *rows)
rows, v = rente_rows(100, 0, 12)
vec("rente", "rente(100,0,12)", "Randfall i = 0: alle Werte n·R = 1200", *rows)
rows, v = rente_rows(250, "0.0175", 24)
assert close(v["B nachschüssig"], 4865.171411356022) and close(v["E vorschüssig"], 7506.86478790789)   # textbook value
vec("rente", "rente(250,0.0175,24)", "Lehrbuch: Rententabelle", *rows)
rows, v = rente_rows(1000, "0.04", 10)
assert close(v["E nachschüssig"], 12006.107122958598) and close(v["B nachschüssig"], 8110.895779355026)
assert close(v["E vorschüssig"], 12486.351407876942) and close(v["B vorschüssig"], 8435.331610529227)
vec("rente", "rente(1000,0.04,10)", "Lehrbuch: Endwert/Barwert nach- und vorschüssig", *rows)
rows, v = rente_rows(4000, "0.02025", 7)
assert close(v["E nachschüssig"], 29759.585497510394) and close(v["B nachschüssig"], 25863.10445234593)  # textbook value
vec("rente", "rente(4000,0.02025,7)", "Lehrbuch: E = 29759,59 €, B = 25863,10 €", *rows)
rows, v = rente_rows(2900, "0.055", 9)
assert close(v["B vorschüssig"], 21270.24136480918)                      # textbook value
vec("rente", "rente(2900,0.055,9)", "Lehrbuch: Angebot 1: B_vor = 21270,24 €", *rows)
err("rente", "rente(1000,-1,10)", "Fehlerfall: i = −100 %", "Fehler: i muss größer als −1 sein")
err("rente", "rente(1000,0.03,0)", "Fehlerfall: n = 0", "Fehler: die Anzahl der Raten n muss größer als 0 sein")

# =========================================================================== rentenendwert


def art(vs):
    return "vorschüssig" if vs else "nachschüssig"


def re_rows(R, i, n, E, vs, n_unknown=False, tol_i=None):
    R, i, n, E = M(R), M(i), M(n), M(E)
    if n == int(n):
        assert close(e_sum(R, i, int(n), vs), E, 1e-12)
    else:
        assert close(e_closed(R, i, n, vs), E, 1e-25)
    rows = [lab("R", R), lab("i", i, tol_i), lab("n", n), lab("E", E), lab_s("Rentenart", art(vs))]
    if n_unknown:
        g = ceil_years(n)
        rows += [lab("n aufgerundet", g, ABS), lab("E bei n aufger.", e_sum(R, i, g, vs))]
    return rows


def rate_from_e(R, n, E, vs):
    """i with e_sum(R,i,n,vs) = E, by bisection on the explicit sum."""
    return bisect(lambda i: e_sum(R, i, n, vs) - M(E), mpf("-0.99"), mpf(5))


e17a = e_sum(200, "0.03", 18, 1)
assert close(e17a, 4823.373687180673)                                    # textbook value
vec("rentenendwert", "rentenendwert(200,0.03,18,x,1)", "Lehrbuch: E = 4823,37 €",
    *re_rows(200, "0.03", 18, e17a, 1))
r17b = M(5500) / e_sum(1, "0.03", 18, 1)
assert close(r17b, 228.05614313556612)                                   # textbook value
vec("rentenendwert", "rentenendwert(x,0.03,18,5500,1)", "Lehrbuch: R = 228,06 €",
    *re_rows(r17b, "0.03", 18, 5500, 1))
q = M("1.03")
n17c = ln(M(5500) * (q - 1) / (200 * q) + 1) / ln(q)
assert close(n17c, 19.90357691121094) and ceil_years(n17c) == 20        # textbook value
assert close(e_sum(200, "0.03", 20, 1), 5535.297144729977)
vec("rentenendwert", "rentenendwert(200,0.03,x,5500,1)", "Lehrbuch: n ≈ 19,90 → 20 Jahre, dann 5535,30 €",
    *re_rows(200, "0.03", n17c, 5500, 1, n_unknown=True))
e424 = e_sum(4000, "0.02025", 7, 0)
vec("rentenendwert", "rentenendwert(4000,0.02025,7,x,0)", "Lehrbuch: E = 29759,59 €",
    *re_rows(4000, "0.02025", 7, e424, 0))
r425 = M(400000) / e_sum(1, "0.05", 20, 0)
assert close(r425, 12097.034876276513)                                   # textbook value
vec("rentenendwert", "rentenendwert(x,0.05,20,400000,0)", "Lehrbuch: ohne Steuer: R = 12097,03 €",
    *re_rows(r425, "0.05", 20, 400000, 0))
r425k = M(400000) / e_sum(1, M("0.75") * M("0.05"), 20, 0)
assert close(r425k, 13784.838931777142)                                  # textbook value with capital-gains tax
vec("rentenendwert", "rentenendwert(x,0.75*0.05,20,400000,0)", "Lehrbuch: mit Steuer (3,75 %): R = 13784,84 €",
    *re_rows(r425k, M("0.75") * M("0.05"), 20, 400000, 0))
r = M(50000) / e_sum(1, "0.03", 15, 0)
assert close(r, 2688.329023114402)                                       # textbook value
vec("rentenendwert", "rentenendwert(x,0.03,15,50000,0)", "Lehrbuch: Rate aus Endwert nachschüssig",
    *re_rows(r, "0.03", 15, 50000, 0))
q = M("1.03")
nn = ln(M(20000) * (q - 1) / 1000 + 1) / ln(q)
assert close(nn, 15.900631744311791)                                     # textbook value
vec("rentenendwert", "rentenendwert(1000,0.03,x,20000,0)", "Lehrbuch: Anzahl der Raten aus Endwert",
    *re_rows(1000, "0.03", nn, 20000, 0, n_unknown=True))
E1 = e_sum(1000, "0.03", 10, 0)
vec("rentenendwert", "rentenendwert(1000,x,10,11463.879311470731,0)", "Lehrbuch: Zinssatz aus Endwert nachschüssig (numerisch)",
    *re_rows(1000, rate_from_e(1000, 10, "11463.879311470731", 0), 10, "11463.879311470731", 0, tol_i=NUM))
vec("rentenendwert", "rentenendwert(1000,x,10,11807.795690814852,1)", "Lehrbuch: Zinssatz aus Endwert vorschüssig (numerisch)",
    *re_rows(1000, rate_from_e(1000, 10, "11807.795690814852", 1), 10, "11807.795690814852", 1, tol_i=NUM))
vec("rentenendwert", "rentenendwert(500,x,20,9104.653120138457,0)", "Lehrbuch: Zinssatz negativ (numerisch)",
    *re_rows(500, rate_from_e(500, 20, "9104.653120138457", 0), 20, "9104.653120138457", 0, tol_i=NUM))
vec("rentenendwert", "rentenendwert(200,x,18,4823.373687180673,1)", "Lehrbuch: rückwärts: Zinssatz aus E (numerisch)",
    *re_rows(200, rate_from_e(200, 18, "4823.373687180673", 1), 18, "4823.373687180673", 1, tol_i=NUM))
vec("rentenendwert", "rentenendwert(100,x,12,1200,0)", "Randfall: E = n·R → i = 0",
    *re_rows(100, 0, 12, 1200, 0))
# rates near 0: the Basic code uses the series of s_m(1+i) for |E/R - m| <= m/1000 (nSolve would meet
# cancellation in (q^m-1)/(q-1) near q = 1) and nSolve above; one vector on each side of the switch
for E, src in [("1200.000001", "Randfall: Zinssatz fast 0 (Reihenentwicklung statt nSolve)"),
               ("1200.01", "Randfall: sehr kleiner Zinssatz (Reihenentwicklung)"),
               ("1201.1", "Randfall: kleiner Zinssatz knapp innerhalb der Reihenentwicklung (|E/R−n| ≤ n/1000)"),
               ("1201.3", "Randfall: kleiner Zinssatz knapp außerhalb der Reihenentwicklung (nSolve)")]:
    vec("rentenendwert", f"rentenendwert(100,x,12,{E},0)", src,
        *re_rows(100, rate_from_e(100, 12, E, 0), 12, E, 0, tol_i=NUM))
vec("rentenendwert", "rentenendwert(50,x,360,18000.9,1)", "Randfall: 360 Monatsraten vorschüssig, Zinssatz fast 0 (Reihenentwicklung)",
    *re_rows(50, rate_from_e(50, 360, "18000.9", 1), 360, "18000.9", 1, tol_i=NUM))
vec("rentenendwert", "rentenendwert(1000,x,2,2100,0)", "Randfall n = 2: E = R·(1+q) → i = 0,1",
    *re_rows(1000, "0.1", 2, 2100, 0, tol_i=NUM))
vec("rentenendwert", "rentenendwert(100,0,12,x,1)", "Randfall i = 0: E = n·R", *re_rows(100, 0, 12, 1200, 1))
vec("rentenendwert", "rentenendwert(100,0,x,1250,0)", "Randfall i = 0, n gesucht: n = E/R = 12,5 → 13",
    *re_rows(100, 0, "12.5", 1250, 0, n_unknown=True))
err("rentenendwert", "rentenendwert(200,0.03,18,x,2)", "Fehlerfall: vs weder 0 noch 1", "Fehler: vs muss 0 (nachschüssig) oder 1")
err("rentenendwert", "rentenendwert(x,0.03,18,x,1)", "Fehlerfall: zwei Größen sind x", E_X)
err("rentenendwert", "rentenendwert(1000,x,1,1000,0)", "Fehlerfall: n = 1 nachschüssig, i nicht bestimmt", "Fehler: bei n=1 nachschüssig")
err("rentenendwert", "rentenendwert(1000,x,10,900,0)", "Fehlerfall: E kleiner als R", "Fehler: kein Zinssatz größer als −100 %")
err("rentenendwert", "rentenendwert(100,-0.5,x,1000,0)", "Fehlerfall: E wird nie erreicht", "Fehler: der Endwert E wird mit diesen Raten nie erreicht")
err("rentenendwert", "rentenendwert(1000,x,10.5,12000,0)", "Fehlerfall: i gesucht, n nicht ganzzahlig", "Fehler: ist i gesucht, muss n eine ganze Zahl sein")
err("rentenendwert", "rentenendwert(-200,0.03,18,x,1)", "Fehlerfall: R negativ", "Fehler: R und E müssen größer als 0 sein")

# =========================================================================== rentenbarwert


def rb_rows(R, i, n, B, vs, n_unknown=False, tol_i=None):
    R, i, n, B = M(R), M(i), M(n), M(B)
    if n == int(n):
        assert close(b_sum(R, i, int(n), vs), B, 1e-12)
    else:
        assert close(b_closed(R, i, n, vs), B, 1e-25)
    rows = [lab("R", R), lab("i", i, tol_i), lab("n", n), lab("B", B), lab_s("Rentenart", art(vs))]
    if n_unknown:
        rows.append(lab("n aufgerundet", ceil_years(n), ABS))
    return rows


def rate_from_b(R, n, B, vs):
    return bisect(lambda i: b_sum(R, i, n, vs) - M(B), mpf("-0.9"), mpf(5))


b18 = b_sum(2900, "0.055", 9, 1)
assert close(b18, 21270.24136480918)                                     # textbook value
vec("rentenbarwert", "rentenbarwert(2900,0.055,9,x,1)", "Lehrbuch: Angebot 1: B1 = 21270,24 €",
    *rb_rows(2900, "0.055", 9, b18, 1))
vec("rentenbarwert", "rentenbarwert(4000,0.02025,7,x,0)", "Lehrbuch: B = 25863,10 €",
    *rb_rows(4000, "0.02025", 7, b_sum(4000, "0.02025", 7, 0), 0))
r426 = M(49000) / b_sum(1, "0.04", 4, 0)
assert close(r426, 13499.012222875303)                                   # textbook value
vec("rentenbarwert", "rentenbarwert(x,0.04,4,49000,0)", "Lehrbuch: Kredit: Rate 13499,01 €",
    *rb_rows(r426, "0.04", 4, 49000, 0))
b427 = b_sum(8000, "0.025", 10, 0)
assert close(b427, 70016.5114477675)                                     # textbook value
vec("rentenbarwert", "rentenbarwert(8000,0.025,10,x,0)", "Lehrbuch: Angebot 2: B2 = 70016,51 €",
    *rb_rows(8000, "0.025", 10, b427, 0))
r = M(100000) / b_sum(1, "0.04", 10, 0)
assert close(r, 12329.094433013652)                                      # textbook value
vec("rentenbarwert", "rentenbarwert(x,0.04,10,100000,0)", "Lehrbuch: Rate aus Barwert",
    *rb_rows(r, "0.04", 10, 100000, 0))
r = M(21270) / b_sum(1, "0.055", 9, 1)
vec("rentenbarwert", "rentenbarwert(x,0.055,9,21270,1)", "Lehrbuch: Rate aus Barwert vorschüssig (Umkehrung)",
    *rb_rows(r, "0.055", 9, 21270, 1))
q = M("1.03")
nn = -ln(1 - M(8000) * (q - 1) / 1000) / ln(q)
assert close(nn, 9.284437287382502)                                      # textbook value
vec("rentenbarwert", "rentenbarwert(1000,0.03,x,8000,0)", "Lehrbuch: Anzahl der Raten aus Barwert",
    *rb_rows(1000, "0.03", nn, 8000, 0, n_unknown=True))
q = M("1.04")
nn = -ln(1 - M("8435.331610529227") * (q - 1) / (1000 * q)) / ln(q)
assert close(nn, 10, 1e-12)                                              # textbook value (n from the annuity-due present value)
vec("rentenbarwert", "rentenbarwert(1000,0.04,x,8435.331610529227,1)", "Lehrbuch: Laufzeit aus Barwert vorschüssig",
    *rb_rows(1000, "0.04", nn, "8435.331610529227", 1, n_unknown=True))
ib = rate_from_b(1000, 10, 8000, 0)
assert abs(ib - mpf("0.04277497803511143")) < 1e-12                      # textbook value
vec("rentenbarwert", "rentenbarwert(1000,x,10,8000,0)", "Lehrbuch: Zinssatz aus Barwert (numerisch)",
    *rb_rows(1000, ib, 10, 8000, 0, tol_i=NUM))
vec("rentenbarwert", "rentenbarwert(2900,x,9,21270.24136480918,1)", "Lehrbuch: rückwärts: Zinssatz 5,5 % aus B1 (numerisch)",
    *rb_rows(2900, rate_from_b(2900, 9, "21270.24136480918", 1), 9, "21270.24136480918", 1, tol_i=NUM))
vec("rentenbarwert", "rentenbarwert(500,x,20,11131.649215356016,0)", "Lehrbuch: negativer Zinssatz rückwärts (numerisch)",
    *rb_rows(500, rate_from_b(500, 20, "11131.649215356016", 0), 20, "11131.649215356016", 0, tol_i=NUM))
vec("rentenbarwert", "rentenbarwert(1200,x,1,1142.857142857143,0)", "Randfall n = 1 nachschüssig: B = R/q",
    *rb_rows(1200, mpf(1200) / M("1142.857142857143") - 1, 1, "1142.857142857143", 0, tol_i=NUM))
for B, src in [("1199.999999", "Randfall: Zinssatz fast 0 (Reihenentwicklung statt nSolve)"),
               ("1198.9", "Randfall: kleiner Zinssatz knapp innerhalb der Reihenentwicklung (|B/R−n| ≤ n/1000)"),
               ("1198.7", "Randfall: kleiner Zinssatz knapp außerhalb der Reihenentwicklung (nSolve)"),
               ("1200.5", "Randfall: kleiner negativer Zinssatz (Reihenentwicklung)")]:
    vec("rentenbarwert", f"rentenbarwert(100,x,12,{B},0)", src,
        *rb_rows(100, rate_from_b(100, 12, B, 0), 12, B, 0, tol_i=NUM))
vec("rentenbarwert", "rentenbarwert(50,x,360,17999.5,1)", "Randfall: 360 Monatsraten vorschüssig, Zinssatz fast 0 (Reihenentwicklung)",
    *rb_rows(50, rate_from_b(50, 360, "17999.5", 1), 360, "17999.5", 1, tol_i=NUM))
vec("rentenbarwert", "rentenbarwert(100,0,12,x,0)", "Randfall i = 0: B = n·R", *rb_rows(100, 0, 12, 1200, 0))
vec("rentenbarwert", "rentenbarwert(x,0,4,49000,0)", "Randfall i = 0: R = B/n", *rb_rows(12250, 0, 4, 49000, 0))
err("rentenbarwert", "rentenbarwert(1000,0.05,x,25000,0)", "Fehlerfall: Rate deckt die Zinsen nicht (R ≤ B·i)", "Fehler: die Rate R ist nicht größer als die Zinsen")
err("rentenbarwert", "rentenbarwert(1000,x,1,1000,1)", "Fehlerfall: n = 1 vorschüssig, i nicht bestimmt", "Fehler: bei n=1 vorschüssig")
err("rentenbarwert", "rentenbarwert(1000,x,5,800,1)", "Fehlerfall: vorschüssig B kleiner als R", "Fehler: kein Zinssatz möglich")
err("rentenbarwert", "rentenbarwert(1000,0.05,10,x,0.5)", "Fehlerfall: vs weder 0 noch 1", "Fehler: vs muss 0 (nachschüssig) oder 1")
err("rentenbarwert", "rentenbarwert(1000,0.05,10,8000,0)", "Fehlerfall: keine Größe ist x", E_X)

# =========================================================================== ewigerente
# B_nach = R/i, B_vor = R*q/i = R/i + R


def ew_rows(R, i, B, vs):
    R, i, B = M(R), M(i), M(B)
    # limit of the finite Barwert for n -> infinity as an independent check
    assert close(b_closed(R, i, 4000, vs), B, 1e-12) if i > mpf("0.01") else True
    assert close(R / i + (R if vs else 0), B, 1e-25)
    return [lab("R", R), lab("i", i), lab("B", B), lab_s("Rentenart", art(vs))]


vec("ewigerente", "ewigerente(1000,0.04,x,0)", "Lehrbuch: ewige Rente nachschüssig: 25000 €",
    *ew_rows(1000, "0.04", 25000, 0))
vec("ewigerente", "ewigerente(1000,0.04,x,1)", "Lehrbuch: ewige Rente vorschüssig: 26000 €",
    *ew_rows(1000, "0.04", 26000, 1))
vec("ewigerente", "ewigerente(3500,0.02,x,0)", "Lehrbuch: Barwert der Pacht 175000 € > 150000 € → verpachten",
    *ew_rows(3500, "0.02", 175000, 0))
vec("ewigerente", "ewigerente(3500,0.02,x,1)", "Lehrbuch: vorschüssig: 178500 €",
    *ew_rows(3500, "0.02", 178500, 1))
vec("ewigerente", "ewigerente(3500,x,150000,0)", "Lehrbuch: gleichwertig bei i = 2,33 %",
    *ew_rows(3500, M(3500) / 150000, 150000, 0))
vec("ewigerente", "ewigerente(x,0.02,150000,0)", "Lehrbuch: 150000 € bringen 3000 € Zinsen pro Jahr",
    *ew_rows(3000, "0.02", 150000, 0))
vec("ewigerente", "ewigerente(1000,x,26000,1)", "Lehrbuch: ewige Rente vorschüssig: i aus B (B·i = R·(1+i))",
    *ew_rows(1000, M(1000) / (26000 - 1000), 26000, 1))
vec("ewigerente", "ewigerente(x,0.04,26000,1)", "Lehrbuch: ewige Rente vorschüssig: R aus B",
    *ew_rows(1000, "0.04", 26000, 1))
err("ewigerente", "ewigerente(1000,0,x,0)", "Fehlerfall: i = 0", "Fehler: i muss größer als 0 sein")
err("ewigerente", "ewigerente(1000,x,800,1)", "Fehlerfall: vorschüssig B ≤ R", "Fehler: bei vorschüssig muss B größer als R sein")
err("ewigerente", "ewigerente(x,x,1000,0)", "Fehlerfall: zwei Größen sind x", E_X)
err("ewigerente", "ewigerente(1000,0.04,x,3)", "Fehlerfall: vs weder 0 noch 1", "Fehler: vs muss 0 (nachschüssig) oder 1")

# =========================================================================== Tilgungsplaene (exact fractions)


def plan_annuity(K0, i, n):
    K0, i = Fr(K0), Fr(i)
    q = 1 + i
    A = K0 / n if i == 0 else K0 * q ** n * (q - 1) / (q ** n - 1)
    rows, K = [], K0
    for j in range(1, n + 1):
        Z = K * i
        T = A - Z
        K = K - T
        rows.append([j, Z, T, A, K])
    assert K == 0
    return A, rows


def plan_raten(K0, i, n):
    K0, i = Fr(K0), Fr(i)
    T = K0 / n
    rows, K = [], K0
    for j in range(1, n + 1):
        Z = K * i
        K = K - T
        rows.append([j, Z, T, Z + T, K])
    assert K == 0
    return rows


def plan_given_a(K0, i, A):
    K0, i, A = Fr(K0), Fr(i), Fr(A)
    rows, K, j = [], K0, 0
    while K > 0:
        j += 1
        Z = K * i
        T = K if K + Z <= A else A - Z
        K = K - T
        rows.append([j, Z, T, Z + T, K])
    return rows


def mat(rows):
    return [[float(M(c)) if isinstance(c, Fr) else c for c in r] for r in rows]


def mcheck(rows):
    return {"matrix": mat(rows), "tol": "rel 1e-9"}


# Restschuld 0 is compared absolutely; the runner applies one tolerance per matrix -> use abs for
# matrices that contain the final 0 together with an appropriate scale
def mcheck_abs(rows, scale):
    return {"matrix": mat(rows), "tol": f"abs {scale}"}


A, rows = plan_annuity(49000, Fr(4, 100), 4)
assert close(M(A), 13499.012222875303)                                   # textbook value
vec("kredit", "kredit(49000,0.04,4)", "Lehrbuch: Rate 13499,01 €, zurückgezahlt 53996,05 €",
    lab("Annuität A", M(A)), lab("Gesamtzahlung", 4 * M(A)), lab("Zinsen gesamt", 4 * M(A) - 49000))
A, rows = plan_annuity(10000, Fr(5, 100), 4)
assert close(M(A), 2820.118326034628)                                    # textbook value
vec("kredit", "kredit(10000,0.05,4)", "Lehrbuch: Annuitätentilgung",
    lab("Annuität A", M(A)), lab("Gesamtzahlung", 4 * M(A)), lab("Zinsen gesamt", 4 * M(A) - 10000))
A, rows = plan_annuity(100000, Fr(4, 100), 10)
assert close(M(A), 12329.094433013652)                                   # textbook value
assert close(sum(M(r[1]) for r in rows), 23290.94433013651)
vec("kredit", "kredit(100000,0.04,10)", "Lehrbuch: Annuitätentilgung 10 Jahre",
    lab("Annuität A", M(A)), lab("Gesamtzahlung", 10 * M(A)), lab("Zinsen gesamt", 10 * M(A) - 100000))
vec("kredit", "kredit(12000,0,6)", "Randfall i = 0: A = K0/n, keine Zinsen",
    lab("Annuität A", 2000), lab("Gesamtzahlung", 12000), lab("Zinsen gesamt", 0, ABS))
err("kredit", "kredit(10000,0.05,0)", "Fehlerfall: n = 0", "Fehler: n muss eine ganze Zahl ab 1 sein")
err("kredit", "kredit(10000,0.05,2.5)", "Fehlerfall: n nicht ganzzahlig", "Fehler: n muss eine ganze Zahl ab 1 sein")
err("kredit", "kredit(-10000,0.05,4)", "Fehlerfall: K0 negativ", "Fehler: der Kreditbetrag K0 muss größer als 0 sein")

A, rows = plan_annuity(10000, Fr(5, 100), 4)
# textbook amortisation schedule (interest, repayment, remaining debt per year) as a cross-check
e1 = {"zinsanteil": [500, 383.99408369826864, 262.1878715814507, 134.2913488587918],
      "tilgungsanteil": [2320.118326034628, 2436.124242336359, 2557.930454453177, 2685.826977175836],
      "restschuld": [7679.881673965372, 5243.757431629013, 2685.826977175836, 0]}
for r, z, t, k in zip(rows, e1["zinsanteil"], e1["tilgungsanteil"], e1["restschuld"]):
    assert close(M(r[1]), z) and close(M(r[2]), t) and abs(M(r[4]) - k) < 1e-9
vec("tilgungsplan", "tilgungsplan(10000,0.05,4)", "Lehrbuch: Tilgungsplan Annuitätentilgung",
    mcheck_abs(rows, "1e-8"))
A, rows = plan_annuity(100000, Fr(4, 100), 10)
# textbook values: interest 4000 in year 1, remaining debt 91670.91 after year 1, total interest 23290.94
assert close(M(rows[0][1]), 4000) and close(M(rows[0][4]), 91670.90556698634) and abs(M(rows[-1][4])) < 1e-8
assert close(sum(M(r[1]) for r in rows), 23290.94433013651)
vec("tilgungsplan", "tilgungsplan(100000,0.04,10)", "Lehrbuch: Tilgungsplan 10 Jahre",
    mcheck_abs(rows, "1e-7"))
A, rows = plan_annuity(49000, Fr(4, 100), 4)
vec("tilgungsplan", "tilgungsplan(49000,0.04,4)", "Lehrbuch: Tilgungsplan des Kredits endet bei 0",
    mcheck_abs(rows, "1e-8"))
A, rows = plan_annuity(12000, 0, 3)
vec("tilgungsplan", "tilgungsplan(12000,0,3)", "Randfall i = 0", mcheck_abs(rows, "1e-9"))
A, rows = plan_annuity(5000, Fr(6, 100), 1)
vec("tilgungsplan", "tilgungsplan(5000,0.06,1)", "Randfall n = 1: eine Rate K0·(1+i)", mcheck_abs(rows, "1e-9"))
err("tilgungsplan", "tilgungsplan(10000,0.05,2.5)", "Fehlerfall: n nicht ganzzahlig", "Fehler: n muss eine ganze Zahl von 1 bis 600 sein")
err("tilgungsplan", "tilgungsplan(10000,0.05,601)", "Fehlerfall: zu viele Zeilen", "Fehler: n muss eine ganze Zahl von 1 bis 600 sein")
err("tilgungsplan", "tilgungsplan(0,0.05,4)", "Fehlerfall: K0 = 0", "Fehler: der Kreditbetrag K0 muss größer als 0 sein")

rows = plan_raten(10000, Fr(5, 100), 4)
er = {"zinsanteil": [500, 375, 250, 125], "annuitaet": [3000, 2875, 2750, 2625]}      # textbook schedule
assert [float(M(r[1])) for r in rows] == er["zinsanteil"] and [float(M(r[3])) for r in rows] == er["annuitaet"]
vec("tilgplanraten", "tilgplanraten(10000,0.05,4)", "Lehrbuch: Tilgungsplan Ratentilgung",
    mcheck_abs(rows, "1e-9"))
rows = plan_raten(49000, Fr(4, 100), 4)
vec("tilgplanraten", "tilgplanraten(49000,0.04,4)", "Lehrbuch: Ratentilgung mit den Kreditdaten 49000 €, 4 %, 4 Jahre", mcheck_abs(rows, "1e-9"))
rows = plan_raten(10000, Fr(3, 100), 3)
vec("tilgplanraten", "tilgplanraten(10000,0.03,3)", "Randfall: K0/n ist kein endlicher Dezimalbruch (3333,33…)", mcheck_abs(rows, "1e-8"))
rows = plan_raten(8000, Fr(5, 100), 1)
vec("tilgplanraten", "tilgplanraten(8000,0.05,1)", "Randfall n = 1", mcheck_abs(rows, "1e-9"))
err("tilgplanraten", "tilgplanraten(10000,0.05,0)", "Fehlerfall: n = 0", "Fehler: n muss eine ganze Zahl von 1 bis 600 sein")
err("tilgplanraten", "tilgplanraten(10000,-1,4)", "Fehlerfall: i = −100 %", "Fehler: i muss größer als −1 sein")

rows = plan_given_a(20000, Fr(3, 100), 4100)
ez = {"zinsanteil": 600, "annuitaet": 4100, "restschuld": 16500}                         # textbook first row
assert rows[0][1] == ez["zinsanteil"] and rows[0][3] == ez["annuitaet"] and rows[0][4] == ez["restschuld"]
vec("tilgplanannu", "tilgplanannu(20000,0.03,4100)", "Lehrbuch: Tilgungsplan Zeile 1: Zins 600, A1 = 4100, K1 = 16500",
    mcheck_abs(rows, "1e-8"))
rows = plan_given_a(10000, Fr(5, 100), 3000)
vec("tilgplanannu", "tilgplanannu(10000,0.05,3000)", "Lehrbuch: Tilgungsplan mit fester Annuität, letzte Rate kleiner", mcheck_abs(rows, "1e-8"))
A4, rows4 = plan_annuity(10000, Fr(5, 100), 4)
vec("tilgplanannu", "tilgplanannu(10000,0.05,2820.118326034628)", "Randfall: A = genaue Annuität für 4 Jahre → genau 4 Zeilen",
    mcheck_abs(rows4, "1e-7"))
rows = plan_given_a(9000, 0, 2500)
vec("tilgplanannu", "tilgplanannu(9000,0,2500)", "Randfall i = 0: 3 volle Raten und Restrate 1500", mcheck_abs(rows, "1e-9"))
err("tilgplanannu", "tilgplanannu(10000,0.05,500)", "Fehlerfall: A = K0·i, es wird nie getilgt", "Fehler: die Annuität A muss größer als die Zinsen")
err("tilgplanannu", "tilgplanannu(10000,0.001,20)", "Fehlerfall: mehr als 600 Zeilen (A nur knapp über K0·i)", "Fehler: mehr als 600 Zeilen")
err("tilgplanannu", "tilgplanannu(10000,0,-5)", "Fehlerfall: negative Annuität", "Fehler: die Annuität A muss größer als 0 sein")

# =========================================================================== kapitalwert


def c0(A0, R, i):
    return -M(A0) + sum(M(r) / (1 + M(i)) ** t for t, r in enumerate(R, 1))


for A0, R, i, expv in [(80000, [30000, 35000, 40000], "0.08", 9537.92612914698),
                       (100000, [30000, 40000, 50000, 20000], "0.06", 21724.581809397932),
                       (1000, [300, 300, 300], "0.1", -253.94440270473328),
                       (50000, [0, 0, 0, 0, 80000], "0.07", 7038.894358693475),
                       (12000, [5000, 5000, 5000], "0.05", 1616.2401468523917),
                       (10000, [6000, -2000, 9000], "0.08", 985.3680841335163)]:
    v = c0(A0, R, i)
    assert close(v, expv)
    lst = "{" + ",".join(str(r) for r in R) + "}"
    vec("kapitalwert", f"kapitalwert({A0},{lst},{i})", "Lehrbuch: Kapitalwert C0", val(v))
vec("kapitalwert", "kapitalwert(100,{105},0.05)", "Lehrbuch: 100 € heute gegen 105 € in einem Jahr bei 5 % gleichwertig (C0 = 0)",
    val(0, "abs 1e-9"))
err("kapitalwert", "kapitalwert(1000,{300,300},-1)", "Fehlerfall: i = −100 %", "Fehler: i muss größer als −1 sein")
err("kapitalwert", "kapitalwert(1000,300,0.05)", "Fehlerfall: R keine Liste", "Fehler: die Rückflüsse R als Liste eingeben")

# =========================================================================== internerzins
# real roots v > 0 of  sum R_t v^t - A0 = 0,  i = 1/v - 1  (mpmath.polyroots, then checked with C0 = 0)


def irr_all(A0, R):
    coeffs = [mpf(r) for r in reversed(R)] + [-mpf(A0)]
    while coeffs and coeffs[0] == 0:
        coeffs.pop(0)
    roots = polyroots(coeffs, maxsteps=400, extraprec=200)
    out = []
    for z in roots:
        if abs(mp.im(z)) < mpf(10) ** -25 and mp.re(z) > 0:
            i = 1 / mp.re(z) - 1
            assert abs(c0(A0, R, i)) < mpf(10) ** -20 * max(1, abs(A0))
            out.append(i)
    return sorted(out)


for A0, R, expv in [(80000, [30000, 35000, 40000], 0.14174451434986443),
                    (100000, [30000, 40000, 50000, 20000], 0.1532213787718154),
                    (1000, [300, 300, 300], -0.050885441372620605),
                    (50000, [0, 0, 0, 0, 80000], 0.09856054330611776),
                    (12000, [5000, 5000, 5000], 0.12044398297696568)]:
    roots = irr_all(A0, R)
    assert len(roots) == 1 and abs(roots[0] - expv) < 1e-12
    lst = "{" + ",".join(str(r) for r in R) + "}"
    vec("internerzins", f"internerzins({A0},{lst})", "Lehrbuch: interner Zinssatz", val(roots[0], NUM))
roots = irr_all(100, [105])
assert len(roots) == 1 and abs(roots[0] - mpf("0.05")) < 1e-30          # textbook value
vec("internerzins", "internerzins(100,{105})", "Lehrbuch: interner Zinssatz: 100 € heute oder 105 € in einem Jahr → 5 %",
    val(roots[0], NUM))
# exercise with two offers: offer 1 minus Angebot 2 as one payment stream; both offers equivalent at i_intern
d427 = [20000 - 8000, 25000 - 8000] + [-8000] * 8                         # t = 1..10, t = 0: +30000 -> A0 = -30000
roots = irr_all(-30000, d427)
assert len(roots) == 1 and abs(roots[0] - mpf("0.014404")) < 1e-6        # textbook: "equivalent at p = 1.4404 %"
vec("internerzins", "internerzins(-30000,{12000,17000,-8000,-8000,-8000,-8000,-8000,-8000,-8000,-8000})",
    "Lehrbuch: Angebote gleichwertig bei 1,44 % (Differenz der Zahlungsreihen)", val(roots[0], NUM))
# example with two offers: offer 2 minus offer 1 (the buyer pays): t=0: 10000-2900, ...
d18 = {0: 10000 - 2900}
for t in range(1, 9):
    d18[t] = -2900
d18[2] += 8000
d18[4] += 6000
roots = irr_all(-d18[0], [d18[t] for t in range(1, 9)])
assert len(roots) == 1 and abs(roots[0] - mpf("0.037869")) < 1e-6        # textbook: "equivalent at p = 3.7869 %"
vec("internerzins", "internerzins(-7100,{-2900,5100,-2900,3100,-2900,-2900,-2900,-2900})",
    "Lehrbuch: Angebote gleichwertig bei 3,79 % (Differenz der Zahlungsreihen)", val(roots[0], NUM))
roots = irr_all(100, [230, -132])
assert len(roots) == 2 and abs(roots[0] - mpf("0.1")) < 1e-30 and abs(roots[1] - mpf("0.2")) < 1e-30
vec("internerzins", "internerzins(100,{230,-132})", "Randfall: zwei interne Zinssätze 10 % und 20 % (Vorzeichen wechselt zweimal)",
    {"string": "Mehrere interne Zinssätze: {0.1,0.2} (die Zahlungsreihe wechselt mehrmals das Vorzeichen)"})
vec("internerzins", "internerzins(12000,{5000,5000,5000,0,0})", "Randfall: Nullen am Ende der Liste (sonst wie Lehrbuch-Fall 12000/5000)",
    val(irr_all(12000, [5000, 5000, 5000])[0], NUM))
err("internerzins", "internerzins(100,{-50})", "Fehlerfall: kein interner Zinssatz", "Fehler: kein interner Zinssatz")
err("internerzins", "internerzins(100,{0,0})", "Fehlerfall: alle Rückflüsse 0", "Fehler: alle Rückflüsse sind 0")
err("internerzins", "internerzins(0,{100,100})", "Fehlerfall: A0 = 0", "Fehler: A0 darf nicht 0 sein")
err("internerzins", "internerzins(100,105)", "Fehlerfall: R keine Liste", "Fehler: die Rückflüsse R als Liste eingeben")

# =========================================================================== modinternzins


def mirr_textbook(A0, R, iw):
    n = len(R)
    E = sum(M(r) * (1 + M(iw)) ** (n - t) for t, r in enumerate(R, 1))
    return E, (E / M(A0)) ** (mpf(1) / n) - 1, n


for A0, R, iw, expE, expi in [(80000, [30000, 35000, 40000], "0.05", 109825, 0.11140004060200281),
                              (100000, [30000, 40000, 50000, 20000], "0.04", 149009.92, 0.10485120934917203),
                              (1000, [300, 300, 300], "0.03", 927.27, -0.024856037036892542),
                              (50000, [0, 0, 0, 0, 80000], "0.07", 80000, 0.09856054330611785),
                              (12000, [5000, 5000, 5000], "0.05", 15762.5, 0.09516935911532665),
                              (10000, [6000, -2000, 9000], "0.05", 13515, 0.1056186349125785)]:
    E, im, n = mirr_textbook(A0, R, iw)
    assert close(E, expE) and close(im, expi)
    lst = "{" + ",".join(str(r) for r in R) + "}"
    vec("modinternzins", f"modinternzins({A0},{lst},{iw})", "Lehrbuch: modifizierter interner Zinssatz",
        lab("Endwert E", E), lab("i_mod", im), lab("Nutzungsdauer n", n))
err("modinternzins", "modinternzins(0,{300,300},0.05)", "Fehlerfall: A0 = 0", "Fehler: die Anschaffungskosten A0 müssen größer als 0 sein")
err("modinternzins", "modinternzins(1000,{-300,100},0.05)", "Fehlerfall: Endwert E negativ", "Fehler: der Endwert E der Rückflüsse ist nicht größer als 0")
err("modinternzins", "modinternzins(1000,{300,300},-1)", "Fehlerfall: iw = −100 %", "Fehler: iw muss größer als −1 sein")

# =========================================================================== rueckfluesse
vec("rueckfluesse", "rueckfluesse({50000,60000,70000},{20000,25000,30000})", "Lehrbuch: Rt = Et − At",
    {"list": [30000, 35000, 40000], "tol": "abs 0"})
vec("rueckfluesse", "rueckfluesse({8000,9000,4000},{2000,11000,1000})", "Lehrbuch: Rt = Et − At mit negativem Rückfluss",
    {"list": [6000, -2000, 3000], "tol": "abs 0"})
vec("rueckfluesse", "rueckfluesse({1250.5},{300.25})", "Lehrbuch: ein Jahr, Dezimalzahlen", {"list": [950.25], "tol": "abs 1e-9"})
err("rueckfluesse", "rueckfluesse({1,2,3},{1,2})", "Fehlerfall: Listen verschieden lang", "Fehler: E und A müssen gleich viele")
err("rueckfluesse", "rueckfluesse(5,{1})", "Fehlerfall: E keine Liste", "Fehler: E und A als Listen eingeben")

# =========================================================================== write
out = Path(__file__).with_name("p12_finanz.json")
with open(out, "w", encoding="utf-8") as f:
    f.write("[\n")
    f.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VECTORS))
    f.write("\n]\n")
fns = sorted({v["fn"] for v in VECTORS})
print(f"{len(VECTORS)} vectors for {len(fns)} functions written to {out}")
