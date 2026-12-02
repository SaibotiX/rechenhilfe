"""Expected values for the test vectors of package p07b_wachstum (growth and decay models).

Run:  .venv/bin/python tests/vectors/p07b_wachstum_expected.py
It recomputes every expected number from the usual textbook formulas for growth models
with mpmath (30 digits) -- independently of the Basic sources and of the emulator -- and
writes tests/vectors/p07b_wachstum.json .

Formulas used:
  linear        N(t) = N0 + k*t                                   (also written G(t) = k*t + G0)
  exponentiell  N(t) = N0*e^(lambda*t) = N0*a^t                   (lambda<0 = Abnahme)
  beschraenkt   N(t) = S - (S-N0)*e^(-lambda*t)                   (b = S-N0 resp. |S-N0|)
  logistisch    N(t) = S/(1 + c*e^(-lambda*t)), c = (S-N0)/N0
  logistisch    X(t) = alpha*omega/(alpha + (omega-alpha)*e^(-omega*k*t))   (lambda = omega*k)
  VD = HWZ = ln2/mu, mittlere Lebensdauer = 1/mu, D = ln10/mu       (doubling time, half-life, decimal reduction)
  y = a*q^x through two points, y = a*x^b through two points
  log scale: midpoint sqrt(a*b), decades lg(b/a)
Inverse formulas (unknown = x) are solved here independently: closed forms where they exist,
mpmath.findroot for omega of the alpha-omega logistic form.
Known results of worked examples are used only as a cross-check (assert), never as the
source of a value.
"""
from __future__ import annotations

import json
from pathlib import Path

from mpmath import mp, mpf, exp, log, ln, sqrt, pi, findroot

mp.dps = 30
REL = "rel 1e-9"
ABS = "abs 1e-9"
NSOLVE = "rel 1e-7"            # omega of logistischk comes from nSolve (numeric root)

VECTORS: list[dict] = []
LN2, LN10 = ln(2), ln(10)


def M(v) -> mpf:
    return mpf(v) if not isinstance(v, str) else mpf(v)


def num(v) -> float:
    return float(v)


def lab(label: str, value, tol: str | None = None) -> dict:
    value = num(value)
    return {"label": label, "value": value, "tol": tol or (ABS if value == 0 else REL)}


def val(value, tol: str | None = None) -> dict:
    value = num(value)
    return {"value": value, "tol": tol or (ABS if value == 0 else REL)}


def vec(fn: str, call: str, source: str, *checks: dict) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": list(checks)})


def err(fn: str, call: str, source: str, prefix: str = "Fehler: ") -> None:
    vec(fn, call, source, {"startswith": prefix})


def close(a, b, rel=1e-12) -> bool:
    return abs(mpf(a) - mpf(b)) <= rel * max(abs(mpf(b)), mpf(1))


def lg(v):
    return log(v, 10)


E_X = "Fehler: genau eine Größe muss x sein"

# =========================================================================== linwachstum
# N(t) = N0 + k*t


def lin_rows(n0, k, t, nt):
    return [lab("N0", n0), lab("k", k), lab("t", t), lab("N(t)", nt)]


n0, k, t = M(30), M("0.9"), M(100)
nt = n0 + k * t
assert close(nt, 120)
vec("linwachstum", "linwachstum(30,0.9,100,x)", "Lehrbuch: G(t)=k·t+G0, G0=30, k=0,9, t=100",
    *lin_rows(n0, k, t, nt))
vec("linwachstum", "linwachstum(50,3,12,x)", "Lehrbuch: lineares Wachstum",
    *lin_rows(50, 3, 12, M(50) + 3 * 12))
vec("linwachstum", "linwachstum(50,-3,12,x)", "Lehrbuch: lineare Abnahme N0−k·t",
    *lin_rows(50, -3, 12, M(50) - 3 * 12))
t0 = (M(0) - 50) / M(-3)
assert close(t0, 16.666666666666668)
vec("linwachstum", "linwachstum(50,-3,x,0)", "Lehrbuch: lineare Abnahme: Zeitpunkt mit N=0",
    *lin_rows(50, -3, t0, 0))
kk = (M(112) - 40) / (M(100) - 10)
assert close(kk, 0.8)
vec("linwachstum", "linwachstum(40,x,90,112)", "Lehrbuch: k=ΔG/Δt aus (10;40) und (100;112), Δt=90",
    *lin_rows(40, kk, 90, 112))
g0 = M(40) - kk * 10
assert close(g0, 32)
vec("linwachstum", "linwachstum(x,0.8,10,40)", "Lehrbuch: Anfangsgewicht G0 aus G(10)=40, k=0,8",
    *lin_rows(g0, M("0.8"), 10, 40))
err("linwachstum", "linwachstum(30,0.9,100,120)", "Fehlerfall: keine Größe ist x", E_X)
err("linwachstum", "linwachstum(x,x,100,120)", "Fehlerfall: zwei Größen sind x", E_X)
err("linwachstum", "linwachstum(30,x,0,120)", "Fehlerfall: k gesucht, t=0", "Fehler: t darf nicht 0 sein")
err("linwachstum", "linwachstum(30,0,x,120)", "Fehlerfall: t gesucht, k=0", "Fehler: k darf nicht 0 sein")

# =========================================================================== expwachstum
# N(t) = N0*e^(lambda*t)


def expw_rows(n0, la, t, nt):
    n0, la, t, nt = M(n0), M(la), M(t), M(nt)
    assert close(n0 * exp(la * t), nt, 1e-20)
    rows = [lab("N0", n0), lab("λ", la), lab("t", t), lab("N(t)", nt), lab("Faktor a=e^λ", exp(la))]
    if la > 0:
        rows.append(lab("Verdopplungszeit", LN2 / la))
    elif la < 0:
        rows.append(lab("Halbwertszeit", LN2 / (-la)))
    return rows


def expw_N(n0, la, t):
    return M(n0) * exp(M(la) * M(t))


v = expw_N(2, "0.25", 8)
assert close(v, 14.7781121978613) and close(LN2 / mpf("0.25"), 2.772588722239781)
vec("expwachstum", "expwachstum(2,0.25,8,x)", "Lehrbuch: X(t)=X0·e^(μ·t), VD=ln(2)/μ",
    *expw_rows(2, "0.25", 8, v))
v = expw_N(200, "0.03", 10)
assert close(v, 269.9717615152006) and close(exp(mpf("0.03")), 1.030454533953517)
vec("expwachstum", "expwachstum(200,0.03,10,x)", "Lehrbuch: exponentielles Wachstum N0·e^(λ·t)",
    *expw_rows(200, "0.03", 10, v))
v = expw_N(200, "-0.1", 5)
assert close(v, 121.30613194252669) and close(LN2 / mpf("0.1"), 6.931471805599452)
vec("expwachstum", "expwachstum(200,-0.1,5,x)", "Lehrbuch: exponentielle Abnahme N0·e^(−λ·t), λ=0,1 als −0.1",
    *expw_rows(200, "-0.1", 5, v))
v = expw_N(1000, "-0.05", 30)
assert close(v, 223.1301601484298) and close(LN2 / mpf("0.05"), 13.862943611198904)
vec("expwachstum", "expwachstum(1000,-0.05,30,x)", "Lehrbuch: y(t)=y0·e^(−μ·t), HWZ=ln(2)/μ",
    *expw_rows(1000, "-0.05", 30, v))
tt = ln(mpf(100) / 2) / mpf("0.25")
assert close(tt, 15.648092021712584)
vec("expwachstum", "expwachstum(2,0.25,x,100)", "Lehrbuch: Zeit bis X=100",
    *expw_rows(2, "0.25", tt, 100))
tt = ln(mpf(5) / mpf("0.4")) / mpf("0.1396")
assert close(tt, 18.092612065245383) and close(LN2 / mpf("0.1396"), 4.965237683094164)
vec("expwachstum", "expwachstum(0.4,0.1396,x,5)", "Lehrbuch: y(x)=5 bei x≈18,1; VD≈5",
    *expw_rows("0.4", "0.1396", tt, 5))
for xx, known in ((10, 1.615604626145914), (20, 6.525445770060196), (24, 11.405654807099015)):
    v = expw_N("0.4", "0.1396", xx)
    assert close(v, known)
    vec("expwachstum", f"expwachstum(0.4,0.1396,{xx},x)", f"Lehrbuch: Wertetabelle y({xx})",
        lab("N(t)", v))
mu_bio = ln(mpf("12.5") / mpf("3.7")) / 13
assert close(mu_bio, 0.09364583266600589) and close(LN2 / mu_bio, 7.401794194431491)
vec("expwachstum", "expwachstum(3.7,x,13,12.5)", "Lehrbuch: μ aus (2 h; 3,7) und (15 h; 12,5), Δt=13 h",
    *expw_rows("3.7", mu_bio, 13, "12.5"))
x0 = mpf("3.7") * exp(-mu_bio * 2)
assert close(x0, 3.068046851212494)
vec("expwachstum", "expwachstum(x,ln(12.5/3.7)/13,2,3.7)", "Lehrbuch: Biomassedichte zu Beginn",
    *expw_rows(x0, mu_bio, 2, "3.7"))
x24 = mpf("3.7") * exp(mu_bio * 22)
assert close(x24, 29.03613643699193) and close(15 * x24, 435.542046554879)
vec("expwachstum", "expwachstum(3.7,ln(12.5/3.7)/13,22,x)", "Lehrbuch: X(24 h) aus X(2 h)=3,7 (22 h später); ×15 L = 435,54 g",
    *expw_rows("3.7", mu_bio, 22, x24))
t15 = ln(mpf(15) / mpf("3.7")) / mu_bio
assert close(t15 + 2, 16.946926538036312)
vec("expwachstum", "expwachstum(3.7,ln(12.5/3.7)/13,x,15)", "Lehrbuch: 15 g/L erreicht 14,947 h nach t=2 h, also bei 16,947 h",
    *expw_rows("3.7", mu_bio, t15, 15))
mu_cells = ln(mpf(3) / mpf("1.8")) / 20
tz = ln(mpf(3 * 10**5) / mpf("0.001")) / mu_cells
assert close(mu_cells, 0.025541281188299535) and close(tz, 764.2252903727581)
vec("expwachstum", "expwachstum(3*10^5,-ln(5/3)/20,x,10^(-3))", "Lehrbuch: Zeit bis nur noch 10^-3 Zellen vorhanden sind",
    *expw_rows(3 * 10**5, -mu_cells, tz, "0.001"))
v = expw_N(1, -LN2 / 5730, 10000)
assert close(v, 0.29829243642371434)
vec("expwachstum", "expwachstum(1,-ln(2)/5730,10000,x)", "Lehrbuch: Restanteil nach t=10000 bei HWZ=5730",
    *expw_rows(1, -LN2 / 5730, 10000, v))
mu1 = ln(mpf("0.15")) / 12
v = expw_N(1, mu1, 10)
assert close(v, 0.2057829470574427) and close((1 - v) * 100, 79.42170529425573)
vec("expwachstum", "expwachstum(1,ln(0.15)/12,10,x)", "Lehrbuch: Anteil nach 10 min in Stufe 1 (abgelesene Knoten (0;1), (12;0,15))",
    *expw_rows(1, mu1, 10, v))
v = expw_N(1, mu1, 50)
assert close(v, 0.0003690174578887851)
vec("expwachstum", "expwachstum(1,ln(0.15)/12,50,x)", "Lehrbuch: 50 min mit der Temperatur von Stufe 1",
    *expw_rows(1, mu1, 50, v))
mu2 = ln(mpf("0.0002") / mpf("0.15")) / 24
td = ln(mpf("0.01") / mpf("0.15")) / mu2
assert close(12 + td, 21.817596089774455)
vec("expwachstum", "expwachstum(0.15,ln(0.0002/0.15)/24,x,0.01)", "Lehrbuch: 1 % wird in Stufe 2 erreicht, 9,818 min nach t=12 (also bei 21,82 min)",
    *expw_rows("0.15", mu2, td, "0.01"))
vec("expwachstum", "expwachstum(2,0,8,x)", "Randfall λ=0: Bestand konstant, keine Verdopplungs-/Halbwertszeit",
    *expw_rows(2, 0, 8, 2))
err("expwachstum", "expwachstum(0,0.25,8,x)", "Fehlerfall: N0=0", "Fehler: N0 und N(t) müssen größer als 0 sein")
err("expwachstum", "expwachstum(2,x,8,-1)", "Fehlerfall: N(t) negativ", "Fehler: N0 und N(t) müssen größer als 0 sein")
err("expwachstum", "expwachstum(2,x,0,5)", "Fehlerfall: λ gesucht, t=0", "Fehler: t darf nicht 0 sein")
err("expwachstum", "expwachstum(2,0,x,5)", "Fehlerfall: t gesucht, λ=0", "Fehler: λ darf nicht 0 sein")
err("expwachstum", "expwachstum(2,0.25,8,14)", "Fehlerfall: keine Größe ist x", E_X)
err("expwachstum", "expwachstum(x,0.25,8,x)", "Fehlerfall: zwei Größen sind x", E_X)

# =========================================================================== expwachstuma
# N(t) = N0*a^t


def expa_rows(n0, a, t, nt):
    n0, a, t, nt = M(n0), M(a), M(t), M(nt)
    assert close(n0 * a ** t, nt, 1e-20)
    la = ln(a)
    rows = [lab("N0", n0), lab("a", a), lab("t", t), lab("N(t)", nt), lab("λ=ln(a)", la), lab("Änderung p in %", (a - 1) * 100)]
    if la > 0:
        rows.append(lab("Verdopplungszeit", LN2 / la))
    elif la < 0:
        rows.append(lab("Halbwertszeit", LN2 / (-la)))
    return rows


v = mpf(200) * mpf("1.05") ** 10
assert close(v, 325.7789253554883) and close(ln(mpf("1.05")), 0.04879016416943205) and close(LN2 / ln(mpf("1.05")), 14.206699082890461)
vec("expwachstuma", "expwachstuma(200,1.05,10,x)", "Lehrbuch: exponentielles Wachstum N0·a^t; Verdopplungszeit",
    *expa_rows(200, "1.05", 10, v))
v = mpf(200) * mpf("0.9") ** 5
assert close(v, 118.098) and close(-ln(mpf("0.9")), 0.10536051565782628)
vec("expwachstuma", "expwachstuma(200,0.9,5,x)", "Lehrbuch: exponentielle Abnahme N0·a^t, 0<a<1",
    *expa_rows(200, "0.9", 5, v))
tt = ln(mpf(50) / 200) / ln(mpf("0.9"))
assert close(tt, 13.15762695792117)
vec("expwachstuma", "expwachstuma(200,0.9,x,50)", "Lehrbuch: Zeit bis N=50",
    *expa_rows(200, "0.9", tt, 50))
aa = (mpf(260) / 200) ** (mpf(1) / 5)
assert close(aa, 1.0538739520617835) and close((aa - 1) * 100, 5.387395206178347)
vec("expwachstuma", "expwachstuma(200,x,5,260)", "Lehrbuch: Änderungsfaktor aus N0 und N(5)",
    *expa_rows(200, aa, 5, 260))
v = mpf("0.4") * mpf("1.135") ** 5
assert close(v, 0.7534237373837501)
vec("expwachstuma", "expwachstuma(0.4,1.135,5,x)", "Lehrbuch: y(x)=a·q^x",
    *expa_rows("0.4", "1.135", 5, v))
v = mpf(100) * mpf("1.05") ** 10
assert close(v, 162.8894626777442)
vec("expwachstuma", "expwachstuma(100,1.05,10,x)", "Lehrbuch: y_n=a·(1+p)^n, p=5 %",
    *expa_rows(100, "1.05", 10, v))
v = mpf(100) * mpf("0.88") ** 8
assert close(v, 35.96345248055296)
vec("expwachstuma", "expwachstuma(100,0.88,8,x)", "Lehrbuch: y_n=a·(1−p)^n, p=12 %",
    *expa_rows(100, "0.88", 8, v))
q_interest = (mpf("2397.61") / mpf("1398.98")) ** (mpf(1) / 7)
assert close(q_interest, 1.0800002654086023)
vec("expwachstuma", "expwachstuma(1398.98,x,7,2397.61)", "Lehrbuch: Faktor q aus K11=1398,98 und K18=2397,61",
    *expa_rows("1398.98", q_interest, 7, "2397.61"))
k0 = mpf("1398.98") / mpf("1.08") ** 11
vec("expwachstuma", "expwachstuma(x,1.08,11,1398.98)", "Lehrbuch: K0 bei 8 % aus K11=1398,98 (≈600)",
    *expa_rows(k0, "1.08", 11, "1398.98"))
v = 600 * mpf("1.08") ** 18
assert close(v, 2397.6116995109605)
vec("expwachstuma", "expwachstuma(600,1.08,18,x)", "Lehrbuch: Kontrolle Kn=600·1,08^n, n=18",
    *expa_rows(600, "1.08", 18, v))
v = mpf("0.4") * mpf("1.135") ** 10
assert close(v, 1.419118320133245)
vec("expwachstuma", "expwachstuma(0.4,1.135,10,x)", "Lehrbuch: X(10)=0,4·1,135^10",
    *expa_rows("0.4", "1.135", 10, v))
v = mpf(2) ** 63
vec("expwachstuma", "expwachstuma(1,2,63,x)", "Lehrbuch: W_n=2^n, Feld n=63",
    *expa_rows(1, 2, 63, v))
vec("expwachstuma", "expwachstuma(200,1,10,x)", "Randfall a=1: Bestand konstant, λ=0, keine Verdopplungs-/Halbwertszeit",
    *expa_rows(200, 1, 10, 200))
err("expwachstuma", "expwachstuma(200,1,x,300)", "Fehlerfall: t gesucht, a=1", "Fehler: a darf nicht 1 sein")
err("expwachstuma", "expwachstuma(200,-1.05,10,x)", "Fehlerfall: a negativ", "Fehler: N0, a und N(t) müssen größer als 0 sein")
err("expwachstuma", "expwachstuma(200,x,0,300)", "Fehlerfall: a gesucht, t=0", "Fehler: t darf nicht 0 sein")
err("expwachstuma", "expwachstuma(200,1.05,10,325)", "Fehlerfall: keine Größe ist x", E_X)

# =========================================================================== beschrwachstum
# N(t) = S - (S-N0)*e^(-lambda*t)


def besch_N(s, n0, la, t):
    s, n0, la, t = M(s), M(n0), M(la), M(t)
    return s - (s - n0) * exp(-la * t)


def besch_rows(s, n0, la, t, nt):
    s, n0, la, t, nt = M(s), M(n0), M(la), M(t), M(nt)
    assert close(besch_N(s, n0, la, t), nt, 1e-20)
    return [lab("S", s), lab("N0", n0), lab("λ", la), lab("t", t), lab("N(t)", nt),
            lab("b=|S-N0|", abs(s - n0)), lab("a=e^(-λ)", exp(-la))]


v = besch_N(100, 20, "0.2", 5)
assert close(v, 70.5696447062846)
vec("beschrwachstum", "beschrwachstum(100,20,0.2,5,x)", "Lehrbuch: beschränktes Wachstum S−b·e^(−λ·t), b=S−N0",
    *besch_rows(100, 20, "0.2", 5, v))
v = besch_N(20, 90, "0.1", 10)
assert close(v, 45.75156088200096)
vec("beschrwachstum", "beschrwachstum(20,90,0.1,10,x)", "Lehrbuch: beschränkte Abnahme S+b·e^(−λ·t), b=|S−N0|",
    *besch_rows(20, 90, "0.1", 10, v))
la8 = -ln(mpf("0.8"))
v = mpf(100) - (100 - 20) * mpf("0.8") ** 5          # a-form: S - b*a^t
assert close(v, 73.7856) and close(besch_N(100, 20, la8, 5), v, 1e-25)
vec("beschrwachstum", "beschrwachstum(100,20,-ln(0.8),5,x)", "Lehrbuch: beschränktes Wachstum S−b·a^t mit a=0,8 (λ=−ln a)",
    *besch_rows(100, 20, la8, 5, v))
v = mpf(20) + abs(20 - 90) * mpf("0.8") ** 5
assert close(v, 42.9376)
vec("beschrwachstum", "beschrwachstum(20,90,-ln(0.8),5,x)", "Lehrbuch: beschränkte Abnahme S+b·a^t mit a=0,8",
    *besch_rows(20, 90, la8, 5, v))
tt = -ln((mpf(100) - 90) / (100 - 20)) / mpf("0.2")
assert close(tt, 10.397207708399177)
vec("beschrwachstum", "beschrwachstum(100,20,0.2,x,90)", "Lehrbuch: Zeit bis N=90",
    *besch_rows(100, 20, "0.2", tt, 90))
NT = mpf("70.5696447062846")
E = exp(-mpf("0.2") * 5)
s_ = (NT - 20 * E) / (1 - E)
vec("beschrwachstum", "beschrwachstum(x,20,0.2,5,70.5696447062846)", "Lehrbuch: beschränktes Wachstum: Sättigungswert S gesucht (Umkehrung des ersten Falls)",
    *besch_rows(s_, 20, "0.2", 5, NT))
n0_ = 100 - (100 - NT) * exp(mpf("0.2") * 5)
vec("beschrwachstum", "beschrwachstum(100,x,0.2,5,70.5696447062846)", "Lehrbuch: beschränktes Wachstum: N0 gesucht (Umkehrung)",
    *besch_rows(100, n0_, "0.2", 5, NT))
la_ = -ln((100 - NT) / (100 - 20)) / 5
vec("beschrwachstum", "beschrwachstum(100,20,x,5,70.5696447062846)", "Lehrbuch: beschränktes Wachstum: λ gesucht (Umkehrung)",
    *besch_rows(100, 20, la_, 5, NT))
t_ = -ln((mpf(20) - 30) / (20 - 90)) / mpf("0.1")
vec("beschrwachstum", "beschrwachstum(20,90,0.1,x,30)", "Lehrbuch: beschränkte Abnahme (Abkühlung 90→20): Zeit bis 30",
    *besch_rows(20, 90, "0.1", t_, 30))
err("beschrwachstum", "beschrwachstum(100,20,-0.2,5,x)", "Fehlerfall: λ negativ", "Fehler: λ muss größer als 0 sein")
err("beschrwachstum", "beschrwachstum(50,50,0.2,x,60)", "Fehlerfall: S=N0, t gesucht", "Fehler: S und N0 dürfen nicht gleich sein")
err("beschrwachstum", "beschrwachstum(100,20,0.2,x,120)", "Fehlerfall: N(t) jenseits von S wird nie erreicht", "Fehler: N(t) muss zwischen N0 und S liegen")
err("beschrwachstum", "beschrwachstum(100,20,x,5,10)", "Fehlerfall: N(t)<N0 beim Wachstum (λ wäre negativ)", "Fehler: N(t) muss zwischen N0 und S liegen")
err("beschrwachstum", "beschrwachstum(x,20,0.2,0,30)", "Fehlerfall: S gesucht, t=0", "Fehler: t darf nicht 0 sein")
err("beschrwachstum", "beschrwachstum(100,20,0.2,5,70)", "Fehlerfall: keine Größe ist x", E_X)

# =========================================================================== logwachstum
# N(t) = S/(1 + c*e^(-lambda*t)), c = (S-N0)/N0


def logw_N(s, n0, la, t):
    s, n0, la, t = M(s), M(n0), M(la), M(t)
    return s / (1 + (s - n0) / n0 * exp(-la * t))


def logw_rows(s, n0, la, t, nt):
    s, n0, la, t, nt = M(s), M(n0), M(la), M(t), M(nt)
    assert close(logw_N(s, n0, la, t), nt, 1e-20)
    c = (s - n0) / n0
    rows = [lab("S", s), lab("N0", n0), lab("λ", la), lab("t", t), lab("N(t)", nt), lab("c", c), lab("a=e^(-λ)", exp(-la))]
    if c > 0:
        tw = ln(c) / la
        assert close(logw_N(s, n0, la, tw), s / 2)          # inflection point: N = S/2
        rows += [lab("Wendezeit tw", tw), lab("N(tw)=S/2", s / 2)]
    else:
        rows.append({"label": "Wendezeit tw", "startswith": "keine"})
    return rows


v = logw_N(1000, 50, "0.4", 6)
assert close(v, 367.15556811467656) and close(ln(mpf(19)) / mpf("0.4"), 7.361097447916101)
vec("logwachstum", "logwachstum(1000,50,0.4,6,x)", "Lehrbuch: logistisches Wachstum S/(1+c·e^(−λ·t)) und Wendezeit",
    *logw_rows(1000, 50, "0.4", 6, v))
v = mpf(1000) / (1 + mpf(19) * mpf("0.7") ** 6)        # a-form
assert close(v, 309.08738549471445) and close(logw_N(1000, 50, -ln(mpf("0.7")), 6), v, 1e-25)
vec("logwachstum", "logwachstum(1000,50,-ln(0.7),6,x)", "Lehrbuch: logistisch S/(1+c·a^t) mit a=0,7 (λ=−ln a)",
    *logw_rows(1000, 50, -ln(mpf("0.7")), 6, v))
tt = -ln((mpf(1000) / 900 - 1) / 19) / mpf("0.4")
assert close(tt, 12.854158891256647)
vec("logwachstum", "logwachstum(1000,50,0.4,x,900)", "Lehrbuch: logistisch: Zeit bis N=900",
    *logw_rows(1000, 50, "0.4", tt, 900))
NT = mpf("367.15556811467656")
E = exp(-mpf("0.4") * 6)
s_ = NT * 50 * (1 - E) / (50 - NT * E)
vec("logwachstum", "logwachstum(x,50,0.4,6,367.15556811467656)", "Lehrbuch: logistisch: Sättigungswert S gesucht (Umkehrung des ersten Falls)",
    *logw_rows(s_, 50, "0.4", 6, NT))
c_ = (1000 / NT - 1) * exp(mpf("0.4") * 6)
n0_ = 1000 / (1 + c_)
vec("logwachstum", "logwachstum(1000,x,0.4,6,367.15556811467656)", "Lehrbuch: logistisch: N0 gesucht (Umkehrung)",
    *logw_rows(1000, n0_, "0.4", 6, NT))
la_ = -ln((1000 / NT - 1) / 19) / 6
vec("logwachstum", "logwachstum(1000,50,x,6,367.15556811467656)", "Lehrbuch: logistisch: λ gesucht (Umkehrung)",
    *logw_rows(1000, 50, la_, 6, NT))
v = logw_N(100, 150, "0.4", 6)
vec("logwachstum", "logwachstum(100,150,0.4,6,x)", "Lehrbuch: logistisch mit N0>S (Abnahme auf S): c<0, keine Wendestelle",
    *logw_rows(100, 150, "0.4", 6, v))
err("logwachstum", "logwachstum(1000,0,0.4,6,x)", "Fehlerfall: N0=0", "Fehler: S, N0, λ und N(t) müssen größer als 0 sein")
err("logwachstum", "logwachstum(1000,50,-0.4,6,x)", "Fehlerfall: λ negativ", "Fehler: S, N0, λ und N(t) müssen größer als 0 sein")
err("logwachstum", "logwachstum(1000,50,0.4,x,1200)", "Fehlerfall: N(t) über S wird nie erreicht", "Fehler: N(t) muss zwischen N0 und S liegen")
err("logwachstum", "logwachstum(1000,1000,0.4,x,500)", "Fehlerfall: S=N0", "Fehler: S und N0 dürfen nicht gleich sein")
err("logwachstum", "logwachstum(1000,50,x,6,40)", "Fehlerfall: N(t)<N0 (λ wäre negativ)", "Fehler: N(t) muss zwischen N0 und S liegen")
err("logwachstum", "logwachstum(x,50,0.4,6,10000)", "Fehlerfall: S gesucht, Werte wachsen schneller als exponentiell", "Fehler: keine Lösung")
err("logwachstum", "logwachstum(1000,50,0.4,6,367)", "Fehlerfall: keine Größe ist x", E_X)

# =========================================================================== logistischk
# X(t) = alpha*omega/(alpha + (omega-alpha)*e^(-omega*k*t))


def logk_X(al, om, k, t):
    al, om, k, t = M(al), M(om), M(k), M(t)
    return al * om / (al + (om - al) * exp(-om * k * t))


def logk_rows(al, om, k, t, xt, omtol=None):
    al, om, k, t, xt = M(al), M(om), M(k), M(t), M(xt)
    assert close(logk_X(al, om, k, t), xt, 1e-18)
    rows = [lab("α", al), lab("ω", om, omtol), lab("k", k), lab("t", t), lab("X(t)", xt), lab("λ=ω·k", om * k, omtol)]
    if om > al:
        tw = ln((om - al) / al) / (om * k)
        assert close(logk_X(al, om, k, tw), om / 2)
        rows += [lab("Wendezeit tw", tw, omtol), lab("X(tw)=ω/2", om / 2, omtol)]
    else:
        rows.append({"label": "Wendezeit tw", "startswith": "keine"})
    return rows


v = logk_X(10, 500, "0.001", 5)
assert close(v, 99.55865781254433)
vec("logistischk", "logistischk(10,500,0.001,5,x)", "Lehrbuch: X(t) für α=10, ω=500, k=0,001, t=5",
    *logk_rows(10, 500, "0.001", 5, v))
tt = ln(250 * (mpf(500) - 10) / (10 * (mpf(500) - 250))) / (500 * mpf("0.001"))
assert close(tt, 7.783640596221253)
vec("logistischk", "logistischk(10,500,0.001,x,250)", "Lehrbuch: nach t aufgelöst, X1=250",
    *logk_rows(10, 500, "0.001", tt, 250))
XT = mpf("99.55865781254433")
k_ = ln(XT * (500 - 10) / (10 * (500 - XT))) / (500 * 5)
vec("logistischk", "logistischk(10,500,x,5,99.55865781254433)", "Lehrbuch: k gesucht (Umkehrung des ersten Falls)",
    *logk_rows(10, 500, k_, 5, XT))
E = exp(-500 * mpf("0.001") * 5)
al_ = XT * 500 * E / (500 - XT + XT * E)
vec("logistischk", "logistischk(x,500,0.001,5,99.55865781254433)", "Lehrbuch: Anfangspopulation α gesucht (Umkehrung)",
    *logk_rows(al_, 500, "0.001", 5, XT))
om_ = findroot(lambda w: logk_X(10, w, "0.001", 5) - XT, 400)
vec("logistischk", "logistischk(10,x,0.001,5,99.55865781254433)", "Lehrbuch: Maximalpopulation ω gesucht (numerisch, Umkehrung)",
    *logk_rows(10, om_, "0.001", 5, XT, NSOLVE))
v = logk_X("0.005", 1, 1, 5)
assert close(v, 0.4271949844558317)
vec("logistischk", "logistischk(0.005,1,1,5,x)", "Lehrbuch: Abbildung (mit 1 beschränkt; Parameter α=0,005, ω=1, k=1 aus dem Graphen geschätzt)",
    *logk_rows("0.005", 1, 1, 5, v))
tt = ln(mpf("0.5") * (1 - mpf("0.005")) / (mpf("0.005") * (1 - mpf("0.5"))))
assert close(tt, 5.293304824724492)
vec("logistischk", "logistischk(0.005,1,1,x,0.5)", "Lehrbuch: Abbildung: X=0,5 bei t=ln(199)≈5,3",
    *logk_rows("0.005", 1, 1, tt, "0.5"))
v = logk_X(500, 10, "0.001", 1)
vec("logistischk", "logistischk(500,10,0.001,1,x)", "Lehrbuch: Fall α>ω (Abnahme auf ω): keine Wendestelle",
    *logk_rows(500, 10, "0.001", 1, v))
XD = mpf("336.12131481835034")
om_ = findroot(lambda w: logk_X(500, w, "0.001", 1) - XD, 9)
vec("logistischk", "logistischk(500,x,0.001,1,336.12131481835034)", "Lehrbuch: Fall α>ω: ω gesucht (numerisch)",
    *logk_rows(500, om_, "0.001", 1, XD, NSOLVE))
vec("logistischk", "logistischk(10,x,0.001,5,10)", "Randfall X(t)=α: ω=α (konstante Population)",
    *logk_rows(10, 10, "0.001", 5, 10))
err("logistischk", "logistischk(10,500,0.001,x,600)", "Fehlerfall: X(t)>ω wird nie erreicht", "Fehler: X(t) muss zwischen α und ω liegen")
err("logistischk", "logistischk(10,500,0.001,x,500)", "Fehlerfall: X(t)=ω wird nie erreicht", "Fehler: X(t)=ω wird nie erreicht")
err("logistischk", "logistischk(10,10,0.001,x,10)", "Fehlerfall: α=ω", "Fehler: α und ω dürfen nicht gleich sein")
err("logistischk", "logistischk(500,x,0.001,1,200)", "Fehlerfall: ω gesucht, X(t) zu klein (keine Lösung)", "Fehler: keine Lösung")
err("logistischk", "logistischk(10,x,0.001,0,50)", "Fehlerfall: ω gesucht, t=0", "Fehler: ist ω gesucht, muss t größer als 0 sein")
err("logistischk", "logistischk(-10,500,0.001,5,x)", "Fehlerfall: α negativ", "Fehler: α, ω, k und X(t) müssen größer als 0 sein")
err("logistischk", "logistischk(10,500,x,0,99)", "Fehlerfall: k gesucht, t=0", "Fehler: t darf nicht 0 sein")
err("logistischk", "logistischk(10,500,0.001,5,99)", "Fehlerfall: keine Größe ist x", E_X)

# =========================================================================== expform


def expform_rows(q):
    q = M(q)
    mu = ln(q)
    rows = [lab("Faktor q", q), lab("Änderung p in %", (q - 1) * 100), lab("μ=ln(q)", mu),
            lab("λ=log2(q)", mu / LN2), lab("lg(q)", mu / LN10)]
    if q > 1:
        rows.append(lab("Verdopplungszeit", LN2 / mu))
    elif q < 1:
        rows.append(lab("Halbwertszeit", LN2 / (-mu)))
    return rows


q = mpf("1.135")
assert close(ln(q) / LN2, 0.1826922975161903) and close(ln(q), 0.126632650933366) and close(log(q, 10), 0.05499586152914153)
assert close(LN2 / ln(q), 5.473684515415213)
vec("expform", "expform(1.135)", "Lehrbuch: 0,4·1,135^t als a·2^(λt), a·e^(μt), a·10^(ζt)",
    *expform_rows("1.135"))
assert close(ln(mpf("0.88")), -0.12783337150988489)
vec("expform", "expform(0.88)", "Lehrbuch: ln(q)=μ<0 bei Zerfall, q=0,88",
    *expform_rows("0.88"))
vec("expform", "expform(1.05)", "Lehrbuch: q=1+p mit p=5 %", *expform_rows("1.05"))
vec("expform", "expform(2)", "Lehrbuch: q=2 (Verdopplung pro Feld)", *expform_rows(2))
vec("expform", "expform(1)", "Randfall q=1: keine Änderung, keine Verdopplungs-/Halbwertszeit", *expform_rows(1))
err("expform", "expform(0)", "Fehlerfall: q=0", "Fehler: q muss größer als 0 sein")
err("expform", "expform(-1.1)", "Fehlerfall: q negativ", "Fehler: q muss größer als 0 sein")

# =========================================================================== expfunktion2p
# y = a*q^x through (x1,y1), (x2,y2): q = (y2/y1)^(1/(x2-x1)), a = y1/q^x1


def exp2p_rows(x1, y1, x2, y2):
    x1, y1, x2, y2 = M(x1), M(y1), M(x2), M(y2)
    q = (y2 / y1) ** (1 / (x2 - x1))
    a = y1 / q ** x1
    assert close(a * q ** x2, y2)
    mu = ln(q)
    rows = [lab("a", a), lab("q", q), lab("μ=ln(q)", mu), lab("Änderung p in %", (q - 1) * 100)]
    if mu > 0:
        rows.append(lab("Verdopplungszeit", LN2 / mu))
    elif mu < 0:
        rows += [lab("Halbwertszeit", LN2 / (-mu)), lab("D=ln(10)/|μ|", LN10 / (-mu))]
    return rows, a, q, mu


rows, a, q, mu = exp2p_rows(2, "3.7", 15, "12.5")
assert close(mu, 0.09364583266600589) and close(LN2 / mu, 7.401794194431491) and close(a, 3.068046851212494)
vec("expfunktion2p", "expfunktion2p(2,3.7,15,12.5)", "Lehrbuch: μ, VD und X0 aus (2 h; 3,7 g/L), (15 h; 12,5 g/L)",
    *rows)
rows, a, q, mu = exp2p_rows(2, 12, 5, 96)
assert close(a, 3) and close(q, 2)
vec("expfunktion2p", "expfunktion2p(2,12,5,96)", "Lehrbuch: y=a·q^x durch (2;12), (5;96)", *rows)
rows, a, q, mu = exp2p_rows(2, 3, 10, 48)
assert close(mu, 0.34657359027997264) and close(a, 1.5) and close(mu * log(exp(1), 10), 0.1505149978319906)
vec("expfunktion2p", "expfunktion2p(2,3,10,48)", "Lehrbuch: μ und X0 aus zwei Messpunkten", *rows)
rows, a, q, mu = exp2p_rows(11, "1398.98", 18, "2397.61")
assert close(q, 1.0800002654086023) and close(a, 599.9969206210877)
vec("expfunktion2p", "expfunktion2p(11,1398.98,18,2397.61)", "Lehrbuch: K11=1398,98, K18=2397,61 → K0≈600, q≈1,08", *rows)
for (xa, ya, xb, yb, st, hwz, dd) in ((0, 1, 12, "0.15", 1, 4.384417555550493, 14.564719857500556),
                                       (12, "0.15", 36, "0.0002", 2, 2.5128925035192364, 8.347648206872393),
                                       (36, "0.0002", 50, "0.00007", 3, 9.243528309591703, 30.706336387519368)):
    rows, a, q, mu = exp2p_rows(xa, ya, xb, yb)
    assert close(LN2 / (-mu), hwz) and close(LN10 / (-mu), dd)
    vec("expfunktion2p", f"expfunktion2p({xa},{ya},{xb},{yb})",
        f"Lehrbuch: Stufe {st}, HWZ und D aus den abgelesenen Knoten", *rows)
rows, a, q, mu = exp2p_rows(0, "0.4", 24, "11.405654807099015")
assert close(mu, 0.1396) and close(a, 0.4)
vec("expfunktion2p", "expfunktion2p(0,0.4,24,11.405654807099015)", "Lehrbuch: y(0)=0,4, y(24)=11,4057 → μ=0,1396", *rows)
rows, a, q, mu = exp2p_rows(0, -2, 1, -6)
vec("expfunktion2p", "expfunktion2p(0,-2,1,-6)", "Randfall: beide y negativ (a<0), q=3", *rows)
rows, a, q, mu = exp2p_rows(1, 5, 3, 5)
vec("expfunktion2p", "expfunktion2p(1,5,3,5)", "Randfall: y1=y2 → q=1 (konstant), keine VD/HWZ", *rows)
err("expfunktion2p", "expfunktion2p(2,3,2,5)", "Fehlerfall: x1=x2", "Fehler: x1 und x2 dürfen nicht gleich sein")
err("expfunktion2p", "expfunktion2p(1,3,2,-5)", "Fehlerfall: y1, y2 mit verschiedenen Vorzeichen", "Fehler: y1 und y2 müssen dasselbe Vorzeichen haben")
err("expfunktion2p", "expfunktion2p(1,0,2,5)", "Fehlerfall: y1=0", "Fehler: y1 und y2 müssen dasselbe Vorzeichen haben")

# =========================================================================== potenzfkt2p
# y = a*x^b: b = ln(y2/y1)/ln(x2/x1), a = y1/x1^b


def pot2p_rows(x1, y1, x2, y2):
    x1, y1, x2, y2 = M(x1), M(y1), M(x2), M(y2)
    b = ln(y2 / y1) / ln(x2 / x1)
    a = y1 / x1 ** b
    assert close(a * x2 ** b, y2)
    return [lab("a", a), lab("b", b)], a, b


rows, a, b = pot2p_rows(9, 9, 25, 15)
assert close(a, 3) and close(b, 0.5)
vec("potenzfkt2p", "potenzfkt2p(9,9,25,15)", "Lehrbuch: A1=(9,9), A2=(25,15) → y=3·√x", *rows)
rows, a, b = pot2p_rows(2, 40, 6, 1080)
assert close(a, 5) and close(b, 3)
vec("potenzfkt2p", "potenzfkt2p(2,40,6,1080)", "Lehrbuch: A1=(2,40), A2=(6,1080) → y=5·x³", *rows)
rows, a, b = pot2p_rows(1, 2, 4, 16)
assert close(a, 2) and close(b, 1.5)
vec("potenzfkt2p", "potenzfkt2p(1,2,4,16)", "Lehrbuch: durch (1;2) und (4;16)", *rows)
rows, a, b = pot2p_rows(2, 3, 8, "0.75")
assert close(a, 6) and close(b, -1)
vec("potenzfkt2p", "potenzfkt2p(2,3,8,0.75)", "Lehrbuch: durch (2;3) und (8;0,75), negativer Exponent", *rows)
rows, a, b = pot2p_rows(2, 12, 8, 192)
assert close(a, 3) and close(b, 2)
vec("potenzfkt2p", "potenzfkt2p(2,12,8,192)", "Lehrbuch: doppeltlogarithmisch, Gerade mit Steigung b", *rows)
O1, V1, O2, V2 = 4 * pi, 4 * pi / 3, 16 * pi, 32 * pi / 3          # sphere r=1 and r=2
rows, a, b = pot2p_rows(O1, V1, O2, V2)
assert close(a, 0.09403159725795938) and close(b, 1.5) and close(mpf("1.25") ** b, 1.3975424859373686)
vec("potenzfkt2p", "potenzfkt2p(4*pi,4*pi/3,16*pi,32*pi/3)", "Lehrbuch: Kugel V(O)=a·O^b aus r=1 und r=2 → a=1/(6√π), b=3/2", *rows)
err("potenzfkt2p", "potenzfkt2p(0,1,2,3)", "Fehlerfall: x1=0", "Fehler: x1 und x2 müssen größer als 0 sein")
err("potenzfkt2p", "potenzfkt2p(-1,1,2,3)", "Fehlerfall: x1 negativ", "Fehler: x1 und x2 müssen größer als 0 sein")
err("potenzfkt2p", "potenzfkt2p(2,1,2,3)", "Fehlerfall: x1=x2", "Fehler: x1 und x2 dürfen nicht gleich sein")
err("potenzfkt2p", "potenzfkt2p(1,2,4,-16)", "Fehlerfall: y1, y2 mit verschiedenen Vorzeichen", "Fehler: y1 und y2 müssen dasselbe Vorzeichen haben")

# =========================================================================== kenngroessen


def kenn_rows(mu):
    mu = M(mu)
    return [lab("μ (Rate > 0)", mu), lab("q Wachstum e^μ", exp(mu)), lab("q Zerfall e^(-μ)", exp(-mu)),
            lab("VD bzw. HWZ", LN2 / mu), lab("Lebensdauer 1/μ", 1 / mu), lab("D-Wert ln(10)/μ", LN10 / mu)]


assert close(LN2 / mpf("0.25"), 2.772588722239781)
vec("kenngroessen", 'kenngroessen("mu",0.25)', "Lehrbuch: VD=ln(2)/μ", *kenn_rows("0.25"))
assert close(LN2 / 20, 0.03465735902799726)
vec("kenngroessen", 'kenngroessen("vd",20)', "Lehrbuch: μ aus VD=20", *kenn_rows(LN2 / 20))
assert close(LN2 / 5730, 0.00012096809433855938)
vec("kenngroessen", 'kenngroessen("hwz",5730)', "Lehrbuch: μ aus HWZ=5730", *kenn_rows(LN2 / 5730))
assert close(6 / LN2, 8.656170245333781)
vec("kenngroessen", 'kenngroessen("hwz",6)', "Lehrbuch: mittlere Verweildauer MRT=1/μ aus HWZ=6", *kenn_rows(LN2 / 6))
assert close(LN10 / 2, 1.151292546497023) and close(2 * log(2, 10), 0.6020599913279624) and close(2 / LN10, 0.8685889638065035)
vec("kenngroessen", 'kenngroessen("d",2)', "Lehrbuch: aus D=2 μ, HWZ, Lebensdauer", *kenn_rows(LN10 / 2))
assert close(5 / LN10, 2.171472409516259)
vec("kenngroessen", 'kenngroessen("D",5)', "Lehrbuch: D=5 s → mittlere Lebensdauer", *kenn_rows(LN10 / 5))
assert close(LN10 / mpf("0.5"), 4.605170185988092)
vec("kenngroessen", 'kenngroessen("mu",0.5)', "Lehrbuch: D=ln(10)/μ, Lebensdauer 1/μ", *kenn_rows("0.5"))
vec("kenngroessen", 'kenngroessen("tau",2)', "Lehrbuch: μ aus mittlerer Lebensdauer 2", *kenn_rows(mpf(1) / 2))
vec("kenngroessen", 'kenngroessen("q",1.135)', "Lehrbuch: μ=ln(q) aus q=1,135", *kenn_rows(ln(mpf("1.135"))))
vec("kenngroessen", 'kenngroessen("q",0.88)', "Lehrbuch: Zerfall q=0,88 → μ=−ln(q)>0", *kenn_rows(-ln(mpf("0.88"))))
vec("kenngroessen", 'kenngroessen("mu",-0.05)', "Schreibweise a·e^(μx) mit μ<0: Betrag von μ", *kenn_rows("0.05"))
err("kenngroessen", 'kenngroessen("xyz",6)', "Fehlerfall: unbekannte art", "Fehler: unbekannte art")
err("kenngroessen", "kenngroessen(hwz,6)", "Fehlerfall: art ohne Anführungszeichen", "Fehler: art als Text in Anführungszeichen")
err("kenngroessen", 'kenngroessen("hwz",0)', "Fehlerfall: HWZ=0", "Fehler: die Zeit w muss größer als 0 sein")
err("kenngroessen", 'kenngroessen("d",-3)', "Fehlerfall: D negativ", "Fehler: die Zeit w muss größer als 0 sein")
err("kenngroessen", 'kenngroessen("q",1)', "Fehlerfall: q=1", "Fehler: q muss größer als 0 und ungleich 1 sein")
err("kenngroessen", 'kenngroessen("mu",0)', "Fehlerfall: μ=0", "Fehler: μ darf nicht 0 sein")

# =========================================================================== muausfaktor


def mufak_rows(f, t):
    f, t = M(f), M(t)
    mu = ln(f) / t
    if mu > 0:
        return [lab("μ in e^(μ·t)", mu), lab("Verdopplungszeit", LN2 / mu), lab("q je Zeiteinheit", f ** (1 / t))]
    m = -mu
    return [lab("μ in e^(-μ·t)", m), lab("Halbwertszeit", LN2 / m), lab("Lebensdauer 1/μ", 1 / m),
            lab("D-Wert ln(10)/μ", LN10 / m), lab("q je Zeiteinheit", f ** (1 / t))]


assert close(ln(mpf(8)) / 21, 0.09902102579427789) and close(21 * LN2 / ln(mpf(8)), 7)
vec("muausfaktor", "muausfaktor(8,21)", "Lehrbuch: 8 Flaschen in 21 Tagen", *mufak_rows(8, 21))
assert close(ln(mpf(10)) / 21, 0.10964690919019267) and close(21 * LN2 / LN10, 6.321629908943604)
vec("muausfaktor", "muausfaktor(10,21)", "Lehrbuch: 10 Flaschen in 21 Tagen", *mufak_rows(10, 21))
assert close(LN10 * 6 / 30, 0.46051701859880917) and close(30 / (6 * LN10), 2.171472409516259)
vec("muausfaktor", "muausfaktor(10^(-6),30)", "Lehrbuch: Reduktion um 6 Zehnerpotenzen in 30 s → D=5 s",
    *mufak_rows(mpf(10) ** -6, 30))
vec("muausfaktor", "muausfaktor(1.8/3,20)", "Lehrbuch: 1,8·10^5 von 3·10^5 Zellen überleben 20 s",
    *mufak_rows(mpf("1.8") / 3, 20))
vec("muausfaktor", "muausfaktor(2,20)", "Lehrbuch: Verdopplung in 20 → μ=ln(2)/20", *mufak_rows(2, 20))
err("muausfaktor", "muausfaktor(1,5)", "Fehlerfall: F=1", "Fehler: F=1 bedeutet keine Änderung")
err("muausfaktor", "muausfaktor(0,5)", "Fehlerfall: F=0", "Fehler: der Faktor F muss größer als 0 sein")
err("muausfaktor", "muausfaktor(-2,5)", "Fehlerfall: F negativ", "Fehler: der Faktor F muss größer als 0 sein")
err("muausfaktor", "muausfaktor(2,0)", "Fehlerfall: t=0", "Fehler: die Zeit t muss größer als 0 sein")

# =========================================================================== verdopplung / halbwertszeit / dezimalredukt / lebensdauer
vec("verdopplung", "verdopplung(0.25)", "Lehrbuch: VD=ln(2)/μ", val(LN2 / mpf("0.25")))
vec("verdopplung", "verdopplung(0.1396)", "Lehrbuch: Verdopplungsdauer „in etwa 5“", val(LN2 / mpf("0.1396")))
vec("verdopplung", "verdopplung(ln(12.5/3.7)/13)", "Lehrbuch", val(LN2 / mu_bio))
vec("verdopplung", "verdopplung(ln(8)/21)", "Lehrbuch: genau 7 Tage", val(LN2 / (ln(mpf(8)) / 21)))
err("verdopplung", "verdopplung(0)", "Fehlerfall: μ=0", "Fehler: μ muss größer als 0 sein")
err("verdopplung", "verdopplung(-0.25)", "Fehlerfall: μ<0 (Abnahme)", "Fehler: μ muss größer als 0 sein")

vec("halbwertszeit", "halbwertszeit(0.05)", "Lehrbuch: HWZ=ln(2)/μ", val(LN2 / mpf("0.05")))
vec("halbwertszeit", "halbwertszeit(0.1)", "Lehrbuch: Halbwertszeit bei λ=0,1", val(LN2 / mpf("0.1")))
assert close(LN2 / mu_cells, 27.13830897713448)
vec("halbwertszeit", "halbwertszeit(ln(5/3)/20)", "Lehrbuch", val(LN2 / mu_cells))
vec("halbwertszeit", "halbwertszeit(-0.05)", "Schreibweise y=a·e^(μx) mit μ<0: Betrag", val(LN2 / mpf("0.05")))
err("halbwertszeit", "halbwertszeit(0)", "Fehlerfall: μ=0", "Fehler: μ darf nicht 0 sein")

vec("dezimalredukt", "dezimalredukt(0.5)", "Lehrbuch: D=ln(10)/μ", val(LN10 / mpf("0.5")))
assert close(LN10 / mu_cells, 90.15151103887696)
vec("dezimalredukt", "dezimalredukt(ln(5/3)/20)", "Lehrbuch", val(LN10 / mu_cells))
vec("dezimalredukt", "dezimalredukt(ln(10)/5)", "Lehrbuch: D=5 s", val(mpf(5)))
vec("dezimalredukt", "dezimalredukt(-0.5)", "Schreibweise mit μ<0: Betrag", val(LN10 / mpf("0.5")))
err("dezimalredukt", "dezimalredukt(0)", "Fehlerfall: μ=0", "Fehler: μ darf nicht 0 sein")

vec("lebensdauer", "lebensdauer(0.5)", "Lehrbuch: mittlere Lebensdauer 1/μ", val(2))
assert close(1 / mu_cells, 39.15230377942435)
vec("lebensdauer", "lebensdauer(ln(5/3)/20)", "Lehrbuch: mittlere Überlebensdauer", val(1 / mu_cells))
vec("lebensdauer", "lebensdauer(ln(10)/5)", "Lehrbuch: mittlere Lebensdauer bei D=5 s", val(5 / LN10))
vec("lebensdauer", "lebensdauer(ln(2)/6)", "Lehrbuch: MRT bei HWZ=6", val(6 / LN2))
vec("lebensdauer", "lebensdauer(-0.5)", "Schreibweise mit μ<0: Betrag", val(2))
err("lebensdauer", "lebensdauer(0)", "Fehlerfall: μ=0", "Fehler: μ darf nicht 0 sein")

# =========================================================================== sterilisation


def steri_rows(n0, nt, t):
    n0, nt, t = M(n0), M(nt), M(t)
    mu = ln(n0 / nt) / t
    return [lab("μ in e^(-μ·t)", mu), lab("Halbwertszeit", LN2 / mu), lab("Lebensdauer 1/μ", 1 / mu),
            lab("D-Wert ln(10)/μ", LN10 / mu), lab("Zehnerpotenzen", lg(n0 / nt)), lab("Restanteil", nt / n0),
            lab("abgetötet in %", (1 - nt / n0) * 100)]


vec("sterilisation", "sterilisation(3*10^5,1.8*10^5,20)", "Lehrbuch: 3·10^5 Zellen, nach 20 s 1,2·10^5 tote → 1,8·10^5 lebende",
    *steri_rows(3 * 10**5, mpf("1.8") * 10**5, 20))
vec("sterilisation", "sterilisation(1,10^(-6),30)", "Lehrbuch: 6 Zehnerpotenzen in 30 s → D=5 s",
    *steri_rows(1, mpf(10) ** -6, 30))
vec("sterilisation", "sterilisation(1,0.15,12)", "Lehrbuch: Stufe 1 aus den Knoten (0;1), (12;0,15)",
    *steri_rows(1, "0.15", 12))
vec("sterilisation", "sterilisation(0.15,0.0002,24)", "Lehrbuch: Stufe 2 (12;0,15) → (36;2·10^-4)",
    *steri_rows("0.15", "0.0002", 24))
vec("sterilisation", "sterilisation(0.0002,0.00007,14)", "Lehrbuch: Stufe 3 (36;2·10^-4) → (50;7·10^-5)",
    *steri_rows("0.0002", "0.00007", 14))
vec("sterilisation", "sterilisation(1,0.00007,50)", "Lehrbuch: am Ende 7·10^-5 = 0,007 %",
    *steri_rows(1, "0.00007", 50))
vec("sterilisation", "sterilisation(1000,223.1301601484298,30)", "Lehrbuch: y0=1000, y(30)=223,13 → μ=0,05 (Umkehrung)",
    *steri_rows(1000, "223.1301601484298", 30))
err("sterilisation", "sterilisation(100,200,5)", "Fehlerfall: N(t)>N0", "Fehler: N(t) muss kleiner als N0 sein")
err("sterilisation", "sterilisation(100,100,5)", "Fehlerfall: N(t)=N0", "Fehler: N(t) muss kleiner als N0 sein")
err("sterilisation", "sterilisation(100,50,0)", "Fehlerfall: t=0", "Fehler: die Zeit t muss größer als 0 sein")
err("sterilisation", "sterilisation(0,5,3)", "Fehlerfall: N0=0", "Fehler: N0 und N(t) müssen größer als 0 sein")
err("sterilisation", "sterilisation(100,-5,3)", "Fehlerfall: N(t) negativ", "Fehler: N0 und N(t) müssen größer als 0 sein")

# =========================================================================== logmittel / dekaden
vec("logmittel", "logmittel(1,100)", "Lehrbuch: Mitte zwischen 1 und 100", val(sqrt(mpf(100))))
vec("logmittel", "logmittel(2,50)", "Lehrbuch: Mitte zwischen 2 und 50, nicht 26", val(sqrt(mpf(100))))
vec("logmittel", "logmittel(0.1,1000)", "Lehrbuch: Mitte der Skala 10^-1 … 10^3", val(sqrt(mpf("0.1") * 1000)))
vec("logmittel", "logmittel(3,5)", "Lehrbuch: geometrisches Mittel √15", val(sqrt(mpf(15))))
err("logmittel", "logmittel(0,5)", "Fehlerfall: a=0", "Fehler: a und b müssen größer als 0 sein")
err("logmittel", "logmittel(-2,8)", "Fehlerfall: a negativ", "Fehler: a und b müssen größer als 0 sein")

vec("dekaden", "dekaden(0.1,1000)", "Lehrbuch: 10^-1 bis 10^3 = 4 Dekaden", val(lg(mpf(1000) / mpf("0.1"))))
vec("dekaden", "dekaden(1,1000)", "Lehrbuch: 1 bis 1000 = 3 Zehnerpotenzen", val(lg(mpf(1000))))
vec("dekaden", "dekaden(0.1,100)", "Lehrbuch: 3 Dekaden (von 10^-1 bis 10^2)", val(lg(mpf(100) / mpf("0.1"))))
assert close(lg(mpf(4)), 0.6020599913279624)
for (aa_, bb_) in ((1, 4), (2, 8), (5, 20)):
    vec("dekaden", f"dekaden({aa_},{bb_})", f"Lehrbuch: gleiches Verhältnis = gleicher Abstand ({aa_}<->{bb_})",
        val(lg(mpf(bb_) / aa_)))
vec("dekaden", "dekaden(0.4,11.405654807099015)", "Lehrbuch: Wertebereich y(0)…y(24) umfasst 1,455 Dekaden",
    val(lg(mpf("11.405654807099015") / mpf("0.4"))))
err("dekaden", "dekaden(0,10)", "Fehlerfall: a=0", "Fehler: a und b müssen größer als 0 sein")
err("dekaden", "dekaden(1,-10)", "Fehlerfall: b negativ", "Fehler: a und b müssen größer als 0 sein")


# =========================================================================== write
def main() -> None:
    out = Path(__file__).with_name("p07b_wachstum.json")
    lines = ",\n ".join(json.dumps(v, ensure_ascii=False) for v in VECTORS)
    out.write_text("[\n " + lines + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    for fn, n in sorted(counts.items()):
        print(f"  {fn:15s} {n}")


if __name__ == "__main__":
    main()
