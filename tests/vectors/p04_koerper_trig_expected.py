"""Expected values for the test vectors of package p04_koerper_trig.

Run:  python tests/vectors/p04_koerper_trig_expected.py
It recomputes every expected number from the usual textbook formulas (solids, trigonometry,
oscillation and rotation, polar coordinates, inclined plane) with mpmath (30 digits) --
independently of the Basic sources and of the emulator -- and writes
tests/vectors/p04_koerper_trig.json .

Hand-calculated textbook results are used only as a cross-check (assert), never as the
source of a value.
"""
from __future__ import annotations

import json
from pathlib import Path

from mpmath import mp, mpf, sqrt, sin, cos, asin, atan, atan2, cbrt, pi, radians, degrees

mp.dps = 30
G_ERDE = mpf("9.81")           # g = 9.81 m/s² (usual textbook value)
REL = "rel 1e-9"
ABS = "abs 1e-9"

VECTORS: list[dict] = []


def num(v) -> float:
    return float(v)


def lab(label: str, value, tol: str | None = None) -> dict:
    """Row of a label table; relative tolerance unless the expected value is 0."""
    value = num(value)
    return {"label": label, "value": value, "tol": tol or (ABS if value == 0 else REL)}


def eq(label: str | None, expr: str) -> dict:
    """Exact (symbolic) expectation, written as a calculator expression without trig functions."""
    c = {"equals": expr, "at": {}}
    if label is not None:
        c = {"label": label, **c}
    return c


def val(value, tol: str | None = None) -> dict:
    value = num(value)
    return {"value": value, "tol": tol or (ABS if value == 0 else REL)}


def lst(values, tol: str | None = None) -> dict:
    values = [num(v) for v in values]
    return {"list": values, "tol": tol or (ABS if any(v == 0 for v in values) else REL)}


def vec(fn: str, call: str, source: str, *checks: dict) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": list(checks)})


# beginnings of the error messages (the vectors check which error is reported, not only that one is)
E_X = "Fehler: genau eine Größe muss x sein"            # x-style: number of unknowns is not 1
E_EINE = "Fehler: genau eine Größe angeben"             # "exactly one known": number of x is not 2
E_POS = "Fehler: alle gegebenen Größen müssen größer als 0 sein"
E_POS1 = "Fehler: die gegebene Größe muss größer als 0 sein"


def err(fn: str, call: str, source: str = "Fehlerfall", prefix: str = "Fehler: ") -> None:
    vec(fn, call, source, {"startswith": prefix})


def close(a, b, rel=1e-12) -> bool:
    return abs(mpf(a) - mpf(b)) <= rel * max(abs(mpf(b)), mpf(1))


# =========================================================================== solids (Koerper)
# ---- Prisma: V = G*h, M = uG*h, O = 2*G + M
def prisma(g, ug, h):
    g, ug, h = mpf(g), mpf(ug), mpf(h)
    return g * h, ug * h, 2 * g + ug * h


def prisma_vec(call, source, g, ug, h):
    v, m, o = prisma(g, ug, h)
    vec("prisma", call, source, lab("Volumen V", v), lab("Mantel M", m), lab("Oberfläche O", o))


prisma_vec("prisma(12,16,5)", "Lehrbuch: Prisma", 12, 16, 5)
assert prisma(12, 16, 5) == (60, 80, 104)
prisma_vec("prisma(6,12,10)", "Lehrbuch: Prisma, Grundfläche Dreieck 3-4-5", 6, 12, 10)
assert prisma(6, 12, 10) == (60, 120, 132)
prisma_vec("prisma(7.5,11.2,3.4)", "Lehrbuch: Prisma, Dezimalzahlen", "7.5", "11.2", "3.4")
vec("prisma", "prisma(9*pi,6*pi,5)", "Lehrbuch: Prisma = Drehzylinder r=3, h=5 (exakt)",
    eq("Volumen V", "45*pi"), eq("Mantel M", "30*pi"), eq("Oberfläche O", "48*pi"),
    lab("Oberfläche O", 48 * pi))
err("prisma", "prisma(0,16,5)", "Fehlerfall: G = 0", "Fehler: G, uG und h müssen größer als 0 sein")
err("prisma", "prisma(12,16,-5)", "Fehlerfall: negative Höhe", "Fehler: G, uG und h")
err("prisma", "prisma(12,-1,5)", "Fehlerfall: negativer Umfang", "Fehler: G, uG und h")


# ---- Drehzylinder: V = pi*r^2*h, M = 2*pi*r*h, O = 2*pi*r^2 + 2*pi*r*h
def zyl(r, h):
    r, h = mpf(r), mpf(h)
    return pi * r**2 * h, 2 * pi * r * h, 2 * pi * r**2 + 2 * pi * r * h


def zyl_vec(call, source, r, h, *extra):
    v, m, o = zyl(r, h)
    vec("zylinder", call, source, lab("Radius r", r), lab("Höhe h", h), lab("Volumen V", v),
        lab("Mantel M", m), lab("Oberfläche O", o), *extra)


zyl_vec("zylinder(3,5,x)", "Lehrbuch: Drehzylinder", 3, 5,
        eq("Volumen V", "45*pi"), eq("Mantel M", "30*pi"), eq("Oberfläche O", "48*pi"))
assert close(zyl(3, 5)[0], "141.3716694115407") and close(zyl(3, 5)[2], "150.79644737231007")
zyl_vec("zylinder(2.5,8,x)", "Lehrbuch: Drehzylinder", "2.5", 8)
assert close(zyl("2.5", 8)[0], "157.07963267948966") and close(zyl("2.5", 8)[2], "164.93361431346415")
h_ = mpf(1000) / (pi * 25)                                   # h = V/(pi r^2)
assert close(h_, "12.732395447351626")
zyl_vec("zylinder(5,x,1000)", "Lehrbuch: Drehzylinder, Höhe aus V und r", 5, h_,
        eq("Höhe h", "40/pi"))
r_ = sqrt(mpf(1000) / (pi * 5))                              # r = sqrt(V/(pi h))
zyl_vec("zylinder(x,5,1000)", "Lehrbuch: Drehzylinder, Radius aus V und h", r_, 5, eq("Radius r", "sqrt(200/pi)"))
r_ = sqrt(mpf("150.5") / (pi * mpf("2.4")))
zyl_vec("zylinder(x,2.4,150.5)", "Lehrbuch: Drehzylinder, Radius aus V und h (dezimal)", r_, "2.4")
err("zylinder", "zylinder(x,x,10)", "Fehlerfall: zwei Unbekannte", E_X)
err("zylinder", "zylinder(3,5,7)", "Fehlerfall: keine Unbekannte", E_X)
err("zylinder", "zylinder(-3,5,x)", "Fehlerfall: negativer Radius", E_POS)
err("zylinder", "zylinder(3,0,x)", "Fehlerfall: Höhe 0", E_POS)
err("zylinder", "zylinder(x,0,10)", "Fehlerfall: Division durch 0 abgefangen", E_POS)
err("zylinder", "x:=5:zylinder(3,5,x)", "Fehlerfall: x hat einen Wert", E_X)


# ---- Quader: V = a*b*c, O = 2*(ab+ac+bc); Raumdiagonale sqrt(a^2+b^2+c^2)
def quader_vec(call, source, a, b, c, *extra):
    a, b, c = mpf(a), mpf(b), mpf(c)
    vec("quader", call, source, lab("Kante a", a), lab("Kante b", b), lab("Kante c", c),
        lab("Volumen V", a * b * c), lab("Oberfläche O", 2 * (a * b + a * c + b * c)),
        lab("Raumdiagonale", sqrt(a**2 + b**2 + c**2)), *extra)


quader_vec("quader(2,3,4,x)", "Lehrbuch: Quader", 2, 3, 4, eq("Raumdiagonale", "sqrt(29)"))
quader_vec("quader(1.5,2.5,4,x)", "Lehrbuch: Quader", "1.5", "2.5", 4)
quader_vec("quader(x,3,4,24)", "Lehrbuch: Quader, a gesucht", 2, 3, 4)
quader_vec("quader(2,x,4,24)", "Lehrbuch: Quader, b gesucht", 2, 3, 4)
quader_vec("quader(2,3,x,24)", "Lehrbuch: Quader, c gesucht", 2, 3, 4)
quader_vec("quader(x,2.5,4,15)", "Lehrbuch: Quader, a gesucht (dezimal)", "1.5", "2.5", 4)
err("quader", "quader(2,3,4,24)", "Fehlerfall: keine Unbekannte", E_X)
err("quader", "quader(x,x,4,24)", "Fehlerfall: zwei Unbekannte", E_X)
err("quader", "quader(2,0,x,24)", "Fehlerfall: Kante 0 (Division durch 0 abgefangen)", E_POS)
err("quader", "quader(-2,3,4,x)", "Fehlerfall: negative Kante", E_POS)


# ---- Wuerfel: V = a^3, O = 6*a^2; Raumdiagonale a*sqrt(3)
def wuerfel_vec(call, source, a, *extra):
    a = mpf(a)
    vec("wuerfel", call, source, lab("Kante a", a), lab("Volumen V", a**3), lab("Oberfläche O", 6 * a**2),
        lab("Raumdiagonale", a * sqrt(3)), *extra)


wuerfel_vec("wuerfel(3,x,x)", "Lehrbuch: Würfel", 3, eq("Raumdiagonale", "3*sqrt(3)"))
wuerfel_vec("wuerfel(2.5,x,x)", "Lehrbuch: Würfel", "2.5")
a_ = cbrt(200)
assert close(a_, "5.848035476425732") and close(6 * a_**2, "205.19711360120363")
wuerfel_vec("wuerfel(x,200,x)", "Lehrbuch: Würfel, Kante aus V", a_)
wuerfel_vec("wuerfel(x,x,54)", "Lehrbuch: Würfel, Kante aus O", sqrt(mpf(54) / 6), eq("Kante a", "3"))
wuerfel_vec("wuerfel(x,x,37.5)", "Lehrbuch: Würfel, Kante aus O (dezimal)", sqrt(mpf("37.5") / 6))
wuerfel_vec("wuerfel(1,x,x)", "Lehrbuch: Raumdiagonale r des Einheitswürfels, r² = 1 + 2", 1,
            eq("Raumdiagonale", "sqrt(3)"))
err("wuerfel", "wuerfel(3,27,x)", "Fehlerfall: zwei Größen angegeben", E_EINE)
err("wuerfel", "wuerfel(x,x,x)", "Fehlerfall: nichts angegeben", E_EINE)
err("wuerfel", "wuerfel(x,-8,x)", "Fehlerfall: negatives Volumen", E_POS1)
err("wuerfel", "wuerfel(0,x,x)", "Fehlerfall: Kante 0", E_POS1)


# ---- Pyramide: V = G*h/3
def pyr_vec(call, source, g, h):
    g, h = mpf(g), mpf(h)
    vec("pyramide", call, source, lab("Grundfläche G", g), lab("Höhe h", h), lab("Volumen V", g * h / 3))


pyr_vec("pyramide(36,4,x)", "Lehrbuch: Pyramide", 36, 4)
assert mpf(36) * 4 / 3 == 48
pyr_vec("pyramide(x,4,48)", "Lehrbuch: Pyramide, G gesucht", mpf(3) * 48 / 4, 4)
pyr_vec("pyramide(36,x,48)", "Lehrbuch: Pyramide, h gesucht", 36, mpf(3) * 48 / 36)
pyr_vec("pyramide(12.5,7.2,x)", "Lehrbuch: Pyramide (dezimal)", "12.5", "7.2")
pyr_vec("pyramide(x,2.5,10)", "Lehrbuch: Pyramide, G gesucht (dezimal)", mpf(3) * 10 / mpf("2.5"), "2.5")
err("pyramide", "pyramide(36,4,48)", "Fehlerfall: keine Unbekannte", E_X)
err("pyramide", "pyramide(x,x,48)", "Fehlerfall: zwei Unbekannte", E_X)
err("pyramide", "pyramide(0,x,48)", "Fehlerfall: G = 0 (Division durch 0 abgefangen)", E_POS)
err("pyramide", "pyramide(36,-4,x)", "Fehlerfall: negative Höhe", E_POS)


# ---- Quadratische Pyramide (base edge a, height h): G = a^2, V = G*h/3, O = G + M;
#      Seitenhoehe ha = sqrt(h^2 + (a/2)^2), M = 4 * a*ha/2, Seitenkante s = sqrt(h^2 + (a*sqrt(2)/2)^2)
def qpyr_vec(call, source, a, h, *extra):
    a, h = mpf(a), mpf(h)
    ha = sqrt(h**2 + (a / 2) ** 2)
    m = 4 * (a * ha / 2)
    s = sqrt(h**2 + (a * sqrt(2) / 2) ** 2)
    vec("quadpyramide", call, source, lab("Grundfläche G", a**2), lab("Volumen V", a**2 * h / 3),
        lab("Seitenhöhe ha", ha), lab("Mantel M", m), lab("Oberfläche O", a**2 + m), lab("Seitenkante s", s), *extra)
    return ha, m, a**2 + m


res = qpyr_vec("quadpyramide(6,4)", "Lehrbuch: Pyramide, quadratische Grundfläche", 6, 4,
               eq("Seitenkante s", "sqrt(34)"))
assert res == (5, 60, 96)
qpyr_vec("quadpyramide(2,1)", "Lehrbuch: Pyramide (exakt)", 2, 1, eq("Seitenhöhe ha", "sqrt(2)"),
         eq("Oberfläche O", "4+4*sqrt(2)"), eq("Seitenkante s", "sqrt(3)"), eq("Volumen V", "4/3"))
qpyr_vec("quadpyramide(10,12)", "Lehrbuch: Pyramide (Seitenhöhe 13)", 10, 12)
qpyr_vec("quadpyramide(2.5,3)", "Lehrbuch: Pyramide (dezimal)", "2.5", 3)
err("quadpyramide", "quadpyramide(0,4)", "Fehlerfall: a = 0", "Fehler: a und h müssen größer als 0 sein")
err("quadpyramide", "quadpyramide(6,-4)", "Fehlerfall: negative Höhe", "Fehler: a und h müssen größer als 0 sein")


# ---- Drehkegel: V = pi*r^2*h/3, M = pi*r*s, O = pi*r^2 + pi*r*s, s = sqrt(h^2 + r^2)
def kegel(r, h):
    r, h = mpf(r), mpf(h)
    s = sqrt(h**2 + r**2)
    return s, pi * r**2 * h / 3, pi * r * s, pi * r**2 + pi * r * s


def kegel_vec(call, source, r, h, *extra):
    s, v, m, o = kegel(r, h)
    vec("kegel", call, source, lab("Radius r", r), lab("Höhe h", h), lab("Mantellinie s", s),
        lab("Volumen V", v), lab("Mantel M", m), lab("Oberfläche O", o), *extra)


kegel_vec("kegel(3,4,x)", "Lehrbuch: Drehkegel", 3, 4,
          eq("Volumen V", "12*pi"), eq("Mantel M", "15*pi"), eq("Oberfläche O", "24*pi"))
assert close(kegel(3, 4)[1], "37.69911184307752") and close(kegel(3, 4)[3], "75.39822368615503")
kegel_vec("kegel(5,12,x)", "Lehrbuch: Drehkegel", 5, 12)
assert close(kegel(5, 12)[2], "204.20352248333657")
kegel_vec("kegel(2,7,x)", "Lehrbuch: Drehkegel", 2, 7)
assert close(kegel(2, 7)[0], "7.280109889280518") and close(kegel(2, 7)[3], "58.30865010533933")
h_ = 3 * (96 * pi) / (pi * 36)                                # h = 3V/(pi r^2)
assert close(h_, 8) and close(kegel(6, 8)[1], "301.59289474462014")
kegel_vec("kegel(6,x,96*pi)", "Lehrbuch: Drehkegel r=6, s=10, h=8, h aus V", 6, h_,
          eq("Höhe h", "8"), eq("Mantellinie s", "10"))
r_ = sqrt(3 * (12 * pi) / (pi * 4))                           # r = sqrt(3V/(pi h))
kegel_vec("kegel(x,4,12*pi)", "Lehrbuch: Drehkegel, r aus V und h", r_, 4, eq("Radius r", "3"))
r_ = sqrt(3 * mpf("314.1592653589793") / (pi * 12))
kegel_vec("kegel(x,12,314.1592653589793)", "Lehrbuch: Drehkegel, r aus V und h (dezimal, r = 5)", r_, 12)
h_ = 3 * mpf(100) / (pi * mpf("2.5") ** 2)
kegel_vec("kegel(2.5,x,100)", "Lehrbuch: Drehkegel, h aus V und r (dezimal)", "2.5", h_)
err("kegel", "kegel(3,4,5)", "Fehlerfall: keine Unbekannte", E_X)
err("kegel", "kegel(x,x,10)", "Fehlerfall: zwei Unbekannte", E_X)
err("kegel", "kegel(0,x,10)", "Fehlerfall: r = 0 (Division durch 0 abgefangen)", E_POS)
err("kegel", "kegel(3,-4,x)", "Fehlerfall: negative Höhe", E_POS)


# ---- Kugel: V = 4/3*pi*r^3, O = 4*pi*r^2
def kugel_vec(call, source, r, *extra):
    r = mpf(r)
    vec("kugel", call, source, lab("Radius r", r), lab("Durchmesser d", 2 * r),
        lab("Volumen V", mpf(4) / 3 * pi * r**3), lab("Oberfläche O", 4 * pi * r**2), *extra)


kugel_vec("kugel(3,x,x)", "Lehrbuch: Kugel", 3, eq("Volumen V", "36*pi"), eq("Oberfläche O", "36*pi"))
kugel_vec("kugel(1,x,x)", "Lehrbuch: Kugel", 1, eq("Volumen V", "4*pi/3"))
kugel_vec("kugel(6.371,x,x)", "Lehrbuch: Kugel", "6.371")
assert close(mpf(4) / 3 * pi * mpf("6.371") ** 3, "1083.2069168457538")
r_ = cbrt(3 * mpf(1000) / (4 * pi))                           # r = (3V/(4 pi))^(1/3)
assert close(r_, "6.203504908994")
kugel_vec("kugel(x,1000,x)", "Lehrbuch: Kugel, Radius aus V", r_)
r_ = sqrt(mpf(100) / (4 * pi))                                # r = sqrt(O/(4 pi))
assert close(r_, "2.8209479177387813")
kugel_vec("kugel(x,x,100)", "Lehrbuch: Kugel, Radius aus O", r_)
kugel_vec("kugel(x,36*pi,x)", "Lehrbuch: Kugel, Radius aus V (exakt r = 3)", cbrt(3 * 36 * pi / (4 * pi)), eq("Radius r", "3"))
err("kugel", "kugel(3,x,5)", "Fehlerfall: zwei Größen angegeben", E_EINE)
err("kugel", "kugel(x,x,x)", "Fehlerfall: nichts angegeben", E_EINE)
err("kugel", "kugel(x,0,x)", "Fehlerfall: V = 0", E_POS1)
err("kugel", "kugel(-3,x,x)", "Fehlerfall: negativer Radius", E_POS1)
err("kugel", "x:=2:kugel(x,x,100)", "Fehlerfall: x hat einen Wert", E_EINE)


# ===================================================================== trigonometry
# ---- Gradmass -> Bogenmass: w * pi/180
for w, src in [(180, "Lehrbuch"), (45, "Lehrbuch"),
               (270, "Lehrbuch"), (1, "Lehrbuch: 1° = π/180"),
               ("22.5", "Lehrbuch"), (-90, "Lehrbuch: negativer Winkel"),
               (400, "Lehrbuch: Winkel über 360°"), (360, "Lehrbuch: 360° = 2π"),
               ("109.47", "Lehrbuch: 109,47° im Bogenmaß"), (0, "Randfall 0°")]:
    vec("gradzurad", f"gradzurad({w})", src, val(mpf(w) * pi / 180))
vec("gradzurad", "gradzurad(60)", "Lehrbuch: Bogen b am Einheitskreis für 60° (exakt π/3)", eq(None, "pi/3"),
    val(radians(60)))
assert close(mpf(60) * pi / 180, "1.0471975511965976") and close(mpf("109.47") * pi / 180, "1.9106119321581925")
vec("gradzurad", "gradzurad(30)", "Lehrbuch: exakt", eq(None, "pi/6"))

# ---- Bogenmass -> Gradmass: w * 180/pi
for call, w, src in [("radzugrad(pi/3)", pi / 3, "Lehrbuch"),
                     ("radzugrad(1)", 1, "Lehrbuch: 1 rad in Grad"),
                     ("radzugrad(2.5)", "2.5", "Lehrbuch"),
                     ("radzugrad(2*pi)", 2 * pi, "Lehrbuch: 2π = 360°"),
                     ("radzugrad(5*pi/6)", 5 * pi / 6, "Lehrbuch"),
                     ("radzugrad(-pi/4)", -pi / 4, "Lehrbuch: negativer Winkel"),
                     ("radzugrad(3*pi/4)", 3 * pi / 4, "Lehrbuch"),
                     ("radzugrad(1.9106332362490186)", "1.9106332362490186",
                      "Lehrbuch: α = arccos(−1/3) ≈ 109,47°"),
                     ("radzugrad(0)", 0, "Randfall 0")]:
    vec("radzugrad", call, src, val(mpf(w) * 180 / pi))
assert close(mpf(1) * 180 / pi, "57.29577951308232")
assert close(mpf("1.9106332362490186") * 180 / pi, "109.47122063449069")
vec("radzugrad", "radzugrad(pi/6)", "Lehrbuch: exakt 30", eq(None, "30"))

# ---- Winkelumrechnung grad / rad / gon: Vollwinkel 360° = 2*pi = 400 gon
VOLL = {"grad": mpf(360), "rad": 2 * pi, "gon": mpf(400)}


def umr(w, von, nach):
    return mpf(w) * VOLL[nach] / VOLL[von]


vec("winkelumr", 'winkelumr(100,"gon","grad")', "Lehrbuch: 100 gon = 90°", val(umr(100, "gon", "grad")), eq(None, "90"))
vec("winkelumr", 'winkelumr(100,"gon","rad")', "Lehrbuch: 100 gon = π/2", val(umr(100, "gon", "rad")), eq(None, "pi/2"))
vec("winkelumr", 'winkelumr(45,"grad","gon")', "Lehrbuch: 45° = 50 gon", val(umr(45, "grad", "gon")))
assert umr(45, "grad", "gon") == 50 and umr(100, "gon", "grad") == 90
vec("winkelumr", 'winkelumr(180,"grad","rad")', "Lehrbuch: 180° = π", val(umr(180, "grad", "rad")), eq(None, "pi"))
vec("winkelumr", 'winkelumr(pi/3,"rad","grad")', "Lehrbuch: π/3 = 60°", val(umr(pi / 3, "rad", "grad")))
vec("winkelumr", 'winkelumr(2*pi,"rad","gon")', "Lehrbuch: Vollwinkel 2π = 400 gon", val(umr(2 * pi, "rad", "gon")))
vec("winkelumr", 'winkelumr(1,"rad","gon")', "1 rad in gon", val(umr(1, "rad", "gon")), eq(None, "200/pi"))
vec("winkelumr", 'winkelumr(37.5,"grad","grad")', "Randfall: gleiche Einheit", val(mpf("37.5")))
vec("winkelumr", 'winkelumr(90,"Grad","Rad")', "Schreibweise mit Großbuchstaben", val(umr(90, "grad", "rad")))
vec("winkelumr", 'winkelumr(200,"Gon","deg")', "Schreibweisen Gon / deg", val(umr(200, "gon", "grad")))
vec("winkelumr", 'winkelumr(-22.5,"grad","rad")', "negativer Winkel", val(umr("-22.5", "grad", "rad")))
err("winkelumr", 'winkelumr(45,"GRAD","rad")', "Fehlerfall: unbekannte Einheit (GRAD ist am Rechner der Gon-Modus)",
    "Fehler: unbekannte Einheit")
err("winkelumr", 'winkelumr(45,"grad","bogen")', "Fehlerfall: unbekannte Einheit", "Fehler: unbekannte Einheit")
err("winkelumr", "winkelumr(45,grad,rad)", "Fehlerfall: Einheit ohne Anführungszeichen", "Fehler: Einheit als Text")
err("winkelumr", "winkelumr(45,1,2)", "Fehlerfall: Zahl statt Einheit", "Fehler: Einheit als Text")


# ---- sin(alpha) = s: both angles in [0°, 180°]
def sinw(s):
    a = degrees(asin(mpf(s)))
    return [a, 180 - a]


vec("sinwinkel", "sinwinkel(0.6)", "Lehrbuch: Einheitskreis", lst(sinw("0.6")))
assert close(sinw("0.6")[0], "36.86989764584402") and close(sinw("0.6")[1], "143.13010235415598")
vec("sinwinkel", "sinwinkel(5/7)", "Lehrbuch: Sinussatz: a=7, b=10, α=30° → sin β = 5/7 (zwei Winkel)",
    lst(sinw(mpf(5) / 7)))
assert close(sinw(mpf(5) / 7)[0], "45.58469140280702") and close(sinw(mpf(5) / 7)[1], "134.415308597193")
vec("sinwinkel", "sinwinkel(1/2)", "Lehrbuch: sin 30° = sin 150° = 1/2 (exakt)", lst(sinw("0.5")), eq(None, "{30,150}"))
s_ = 109 * sin(radians(mpf("47.4"))) / 133                    # Sinussatz: sin(beta) = b*sin(alpha)/a
assert close(sinw(s_)[0], "37.104277981936185")
vec("sinwinkel", "sinwinkel(109*sin(47.4°)/133)",
    "Lehrbuch: sin β = b·sin α / a (β = 37,10°; 142,90° scheidet aus, da a > b)", lst(sinw(s_)))
vec("sinwinkel", "sinwinkel(5/12)", "Lehrbuch: Sinussatz a=12, b=10, α=30°", lst(sinw(mpf(5) / 12)))
assert close(sinw(mpf(5) / 12)[0], "24.624318352164074")
vec("sinwinkel", "sinwinkel(sqrt(3)/2)", "Lehrbuch: exakte Werte 60° und 120°", lst(sinw(sqrt(3) / 2)), eq(None, "{60,120}"))
vec("sinwinkel", "sinwinkel(1)", "Grenzfall sin β = 1: nur 90°", {"list": [90.0], "tol": ABS})
vec("sinwinkel", "sinwinkel(0)", "Randfall s = 0: 0° und 180°", {"list": [0.0, 180.0], "tol": ABS})
err("sinwinkel", "sinwinkel(1.25)", "Fehlerfall: sin β = 1,25 > 1, kein Dreieck",
    "Fehler: s muss zwischen 0 und 1 liegen")
err("sinwinkel", "sinwinkel(-0.5)", "Fehlerfall: negativer Sinuswert (kein Winkel in [0°,180°])",
    "Fehler: s muss zwischen 0 und 1 liegen")


# ---- general sine function y = A*sin(omega*t + phi): T = 2*pi/omega = 1/f, t0 = -phi/omega
def sinus_vec(call, source, a, om, ph, *extra):
    a, om, ph = mpf(a), mpf(om), mpf(ph)
    t = 2 * pi / om
    vec("sinusfkt", call, source, lab("Amplitude A", a), lab("Kreisfrequenz ω", om), lab("Nullphase φ", ph),
        lab("Periodendauer T", t), lab("Frequenz f", 1 / t), lab("Nullstelle t0", -ph / om), *extra)
    return t, 1 / t, -ph / om


res = sinus_vec("sinusfkt(3,2,pi/4)", "Lehrbuch: Allgemeine Sinusfunktion", 3, 2, pi / 4,
                eq("Periodendauer T", "pi"), eq("Frequenz f", "1/pi"), eq("Nullstelle t0", "-pi/8"))
assert close(res[0], "3.141592653589793") and close(res[1], "0.3183098861837907") and close(res[2], "-0.39269908169872414")
res = sinus_vec("sinusfkt(230*sqrt(2),100*pi,-pi/3)", "Lehrbuch: Netzspannung 230 V / 50 Hz",
                230 * sqrt(2), 100 * pi, -pi / 3, eq("Periodendauer T", "1/50"), eq("Nullstelle t0", "1/300"))
assert close(res[0], "0.02") and close(res[2], "0.0033333333333333335")
res = sinus_vec("sinusfkt(1,4*pi,pi/5)", "Lehrbuch: T = 0,5 und t0 = −0,05", 1, 4 * pi, pi / 5)
assert close(res[0], "0.5") and close(res[2], "-0.05") and close(res[1], 2)
sinus_vec("sinusfkt(2.5,0.8,1.2)", "Lehrbuch: Allgemeine Sinusfunktion (dezimal)", "2.5", "0.8", "1.2")
sinus_vec("sinusfkt(4,3,0)", "Randfall φ = 0: t0 = 0", 4, 3, 0)
err("sinusfkt", "sinusfkt(3,0,0)", "Fehlerfall: ω = 0 (Division durch 0 abgefangen)", "Fehler: ω muss größer als 0 sein")
err("sinusfkt", "sinusfkt(-3,2,0)", "Fehlerfall: negative Amplitude", "Fehler: A muss größer als 0 sein")
err("sinusfkt", "sinusfkt(3,-2,1)", "Fehlerfall: negatives ω", "Fehler: ω muss größer als 0 sein")
err("sinusfkt", "sinusfkt(0,2,1)", "Fehlerfall: A = 0", "Fehler: A muss größer als 0 sein")


# ============================================================ oscillation & rotation
# ---- oscillation: y = A*sin(omega*(x + phi0)); omega = 2*pi*f, f = 1/T, T = 2*pi/omega;
#      graph of A*sin(omega*x) shifted by phi0 to the left (rising zero at -phi0); phi = omega*phi0
def schw_vec(call, source, a, om, p0, *extra):
    a, om, p0 = mpf(a), mpf(om), mpf(p0)
    t = 2 * pi / om
    vec("schwingung", call, source, lab("Amplitude A", a), lab("Kreisfrequenz ω", om), lab("Nullphase φ0", p0),
        lab("Periodendauer T", t), lab("Frequenz f", om / (2 * pi)), lab("Verschiebung -φ0", -p0),
        lab("Phase φ=ω·φ0", om * p0), *extra)
    return t, om / (2 * pi), om * p0


res = schw_vec("schwingung(1.5,1,3*pi/4)", "Lehrbuch: (gedruckte Formel 1,5·sin(x+3π/4))", "1.5", 1, 3 * pi / 4,
               eq("Periodendauer T", "2*pi"), eq("Verschiebung -φ0", "-3*pi/4"))
assert close(res[0], "6.283185307179586")
schw_vec("schwingung(1.5,1,-3*pi/4)",
         "Lehrbuch: (Graph wie gezeichnet = 1,5·sin(x−3π/4); Kästchen 6: steigende Nullstelle 3π/4)",
         "1.5", 1, -3 * pi / 4, eq("Verschiebung -φ0", "3*pi/4"))
res = schw_vec("schwingung(4,1/4,pi)", "Lehrbuch: y = 4·sin((x+π)/4)", 4, mpf(1) / 4, pi,
               eq("Periodendauer T", "8*pi"), eq("Frequenz f", "1/(8*pi)"), eq("Phase φ=ω·φ0", "pi/4"))
assert close(res[0], "25.132741228718345") and close(res[1], "0.039788735772973836") and close(res[2], "0.7853981633974483")
res = schw_vec("schwingung(2,3,pi/6)", "Lehrbuch: y = 2·sin(3·(x+π/6)) = 2·cos(3x)", 2, 3, pi / 6,
               eq("Periodendauer T", "2*pi/3"), eq("Frequenz f", "3/(2*pi)"), eq("Phase φ=ω·φ0", "pi/2"))
assert close(res[0], "2.0943951023931953") and close(res[1], "0.47746482927568606")
res = schw_vec("schwingung(1.5,2,0.25)", "Lehrbuch", "1.5", 2, "0.25")
assert close(res[0], "3.141592653589793")
schw_vec("schwingung(1,1,0)", "Randfall: y = sin(x)", 1, 1, 0)
err("schwingung", "schwingung(4,0,pi)", "Fehlerfall: ω = 0 (Division durch 0 abgefangen)", "Fehler: ω muss größer als 0 sein")
err("schwingung", "schwingung(0,1,0)", "Fehlerfall: A = 0", "Fehler: A muss größer als 0 sein")
err("schwingung", "schwingung(-1.5,1,0)", "Fehlerfall: negative Amplitude", "Fehler: A muss größer als 0 sein")
err("schwingung", "schwingung(2,-3,0)", "Fehlerfall: negatives ω", "Fehler: ω muss größer als 0 sein")


# ---- omega = 2*pi*f, f = 1/T, T = 2*pi/omega
def kf_vec(call, source, f, *extra):
    f = mpf(f)
    vec("kreisfrequenz", call, source, lab("Kreisfrequenz ω", 2 * pi * f), lab("Periodendauer T", 1 / f),
        lab("Frequenz f", f), *extra)
    return 2 * pi * f, 1 / f


res = kf_vec("kreisfrequenz(x,x,50)", "Lehrbuch: f = 50 Hz", 50,
             eq("Kreisfrequenz ω", "100*pi"), eq("Periodendauer T", "1/50"))
assert close(res[0], "314.1592653589793") and close(res[1], "0.02")
f_ = (mpf(1) / 4) / (2 * pi)                                  # f from omega
res = kf_vec("kreisfrequenz(1/4,x,x)", "Lehrbuch: ω = 1/4", f_,
             eq("Periodendauer T", "8*pi"), eq("Frequenz f", "1/(8*pi)"))
assert close(res[1], "25.132741228718345") and close(f_, "0.039788735772973836")
kf_vec("kreisfrequenz(x,8*pi,x)", "Lehrbuch: T = 8π abgelesen → ω = 1/4", 1 / (8 * pi),
       eq("Kreisfrequenz ω", "1/4"))
res = kf_vec("kreisfrequenz(x,2*pi/3,x)", "Lehrbuch: T = 2π/3 abgelesen → ω = 3", 1 / (2 * pi / 3),
             eq("Kreisfrequenz ω", "3"), eq("Frequenz f", "3/(2*pi)"))
assert close(res[0], 3)
res = kf_vec("kreisfrequenz(x,0.5,x)", "Lehrbuch: T = 0,5 → ω, f", 1 / mpf("0.5"))
assert close(res[0], "12.566370614359172")
kf_vec("kreisfrequenz(x,2*pi,x)", "Lehrbuch: Periode 2π → ω = 1", 1 / (2 * pi), eq("Kreisfrequenz ω", "1"))
kf_vec("kreisfrequenz(2,x,x)", "Lehrbuch: ω = 2 → T = π, f = 1/π", mpf(2) / (2 * pi),
       eq("Periodendauer T", "pi"))
err("kreisfrequenz", "kreisfrequenz(x,x,x)", "Fehlerfall: nichts angegeben", E_EINE)
err("kreisfrequenz", "kreisfrequenz(1,2,x)", "Fehlerfall: zwei Größen angegeben", E_EINE)
err("kreisfrequenz", "kreisfrequenz(x,0,x)", "Fehlerfall: T = 0 (Division durch 0 abgefangen)", E_POS1)
err("kreisfrequenz", "kreisfrequenz(x,x,-50)", "Fehlerfall: negative Frequenz", E_POS1)


# ---- superposition: C1*sin(wx) + C2*cos(wx) = A*sin(w*(x+phi0)), C1 = A*cos(w*phi0), C2 = A*sin(w*phi0)
#      => A = sqrt(C1^2 + C2^2), w*phi0 = atan2(C2, C1) in (-pi, pi], phi0 = (w*phi0)/w
def sc_vec(call, source, c1, c2, om, *extra):
    c1, c2, om = mpf(c1), mpf(c2), mpf(om)
    a, ph = sqrt(c1**2 + c2**2), atan2(c2, c1)
    # independent check of the identity at an arbitrary point x = 0.37
    xx = mpf("0.37")
    assert close(c1 * sin(om * xx) + c2 * cos(om * xx), a * sin(om * (xx + ph / om)), 1e-20)
    vec("sincos", call, source, lab("Amplitude A", a), lab("Phase φ=ω·φ0", ph), lab("Nullphase φ0", ph / om), *extra)
    return a, ph, ph / om


res = sc_vec("sincos(3,4,2)", "Lehrbuch", 3, 4, 2)
assert close(res[0], 5) and close(res[1], "0.9272952180016122") and close(res[2], "0.4636476090008061")
res = sc_vec("sincos(-1,1,1)", "Lehrbuch: Quadrant beachten", -1, 1, 1,
             eq("Amplitude A", "sqrt(2)"), eq("Phase φ=ω·φ0", "3*pi/4"))
assert close(res[1], "2.356194490192345")
sc_vec("sincos(0,2,3)", "Lehrbuch: 2·cos(3x) = 2·sin(3·(x+π/6))", 0, 2, 3,
       eq("Phase φ=ω·φ0", "pi/2"), eq("Nullphase φ0", "pi/6"))
sc_vec("sincos(2*sqrt(2),2*sqrt(2),1/4)", "Lehrbuch: 4·sin(x/4+π/4) → A = 4, φ0 = π", 2 * sqrt(2), 2 * sqrt(2),
       mpf(1) / 4, eq("Amplitude A", "4"), eq("Phase φ=ω·φ0", "pi/4"), eq("Nullphase φ0", "pi"))
sc_vec("sincos(-3,-4,2)", "Formel aus dem Lehrbuch, eigener Fall: 3. Quadrant", -3, -4, 2)
sc_vec("sincos(3,-4,2)", "Formel aus dem Lehrbuch, eigener Fall: 4. Quadrant", 3, -4, 2)
sc_vec("sincos(0,-2,1)", "Randfall C1 = 0, C2 < 0: Phase −π/2", 0, -2, 1, eq("Phase φ=ω·φ0", "-pi/2"))
sc_vec("sincos(-5,0,1)", "Randfall C2 = 0, C1 < 0: Phase π", -5, 0, 1, eq("Phase φ=ω·φ0", "pi"))
sc_vec("sincos(5,0,2)", "Randfall C2 = 0: Phase 0", 5, 0, 2)
sc_vec("sincos(1.2,0.5,3.5)", "Formel aus dem Lehrbuch, eigener Fall (dezimal)", "1.2", "0.5", "3.5")
err("sincos", "sincos(0,0,1)", "Fehlerfall: C1 = C2 = 0", "Fehler: C1 und C2 dürfen nicht beide 0 sein")
err("sincos", "sincos(3,4,0)", "Fehlerfall: ω = 0 (Division durch 0 abgefangen)", "Fehler: ω muss größer als 0 sein")
err("sincos", "sincos(3,4,-2)", "Fehlerfall: negatives ω", "Fehler: ω muss größer als 0 sein")


# ---- reverse direction: C1 = A*cos(w*phi0), C2 = A*sin(w*phi0)
def scr_vec(call, source, a, om, p0, *extra):
    a, om, p0 = mpf(a), mpf(om), mpf(p0)
    c1, c2 = a * cos(om * p0), a * sin(om * p0)
    if abs(c1) < mpf(10) ** -25:
        c1 = mpf(0)
    if abs(c2) < mpf(10) ** -25:
        c2 = mpf(0)
    vec("sincosrueck", call, source, lab("C1", c1), lab("C2", c2), *extra)
    return c1, c2


res = scr_vec("sincosrueck(2,3,pi/6)", "Lehrbuch: 2·sin(3(x+π/6)) = 2·cos(3x)",
              2, 3, pi / 6, eq("C1", "0"), eq("C2", "2"))
assert res == (0, 2)
res = scr_vec("sincosrueck(5,2,0.4636476090008061)", "Formel aus dem Lehrbuch, eigener Fall: Umkehrung von sincos(3,4,2)", 5, 2,
              "0.4636476090008061")
assert close(res[0], 3, 1e-12) and close(res[1], 4, 1e-12)
scr_vec("sincosrueck(4,1/4,pi)", "Lehrbuch: 4·sin((x+π)/4)", 4, mpf(1) / 4, pi,
        eq("C1", "2*sqrt(2)"), eq("C2", "2*sqrt(2)"))
res = scr_vec("sincosrueck(1.5,1,3*pi/4)", "Lehrbuch: gedruckte Formel: C2 = y(0)", "1.5", 1, 3 * pi / 4)
assert close(res[1], "1.0606601717798212")
scr_vec("sincosrueck(2,1,1)", "kein besonderer Winkel (Dezimalergebnis)", 2, 1, 1)
scr_vec("sincosrueck(2,1,pi/5)", "Winkel π/5 (Dezimalergebnis)", 2, 1, pi / 5)
scr_vec("sincosrueck(3,2,0)", "Randfall φ0 = 0", 3, 2, 0, eq("C1", "3"), eq("C2", "0"))
scr_vec("sincosrueck(2,1,-pi/6)", "negativer Winkel (exakt)", 2, 1, -pi / 6, eq("C1", "sqrt(3)"), eq("C2", "-1"))
scr_vec("sincosrueck(2,1,25*pi/6)", "Winkel über 2π (exakt)", 2, 1, 25 * pi / 6, eq("C1", "sqrt(3)"), eq("C2", "1"))
scr_vec("sincosrueck(sqrt(2),2,7*pi/8)", "Winkel 7π/4 (exakt)", sqrt(2), 2, 7 * pi / 8, eq("C1", "1"), eq("C2", "-1"))


# ---- rotation: v = r*omega, a = r*omega^2
def rot_vec(call, source, r, om, *extra):
    r, om = mpf(r), mpf(om)
    vec("rotation", call, source, lab("Geschw. v (m/s)", r * om), lab("Beschl. a (m/s²)", r * om**2), *extra)
    return r * om, r * om**2


res = rot_vec("rotation(0.1,100*pi)", "Lehrbuch: r = 0,1 m, 3000 UpM", "0.1", 100 * pi)
assert close(res[0], "31.415926535897935") and close(res[1], "9869.60440108936")
assert close(mpf("0.002") * res[1], "19.73920880217872")       # F = m*r*omega^2 = m*a
rot_vec("rotation(2,3)", "Formel aus dem Lehrbuch, eigener Fall (exakt)", 2, 3, eq("Geschw. v (m/s)", "6"), eq("Beschl. a (m/s²)", "18"))
rot_vec("rotation(0.5,12.5)", "Formel aus dem Lehrbuch, eigener Fall (dezimal)", "0.5", "12.5")
res = rot_vec("rotation(0.08,1107.361729517505)", "Lehrbuch: a = RZB·g für RZB = 10000",
              "0.08", "1107.361729517505")
assert close(res[1], 98100, 1e-12)
rot_vec("rotation(0,5)", "Randfall r = 0", 0, 5)
err("rotation", "rotation(-1,5)", "Fehlerfall: negativer Radius", "Fehler: r und ω dürfen nicht negativ sein")
err("rotation", "rotation(1,-5)", "Fehlerfall: negatives ω", "Fehler: r und ω dürfen nicht negativ sein")

# ---- 1 U/s = 2*pi 1/s, 1 UpM = pi/30 1/s
for call, n, src, extra in [
        ("upmzuomega(3000)", 3000, "Lehrbuch: 3000 UpM", [eq(None, "100*pi")]),
        ("upmzuomega(1)", 1, "Lehrbuch: 1 UpM = π/30 1/s", [eq(None, "pi/30")]),
        ("upmzuomega(60)", 60, "Lehrbuch: 1 U/s = 60 UpM = 2π 1/s", [eq(None, "2*pi")]),
        ("upmzuomega(50*60)", 3000, "Lehrbuch: 50 U/s", []),
        ("upmzuomega(10574.525582610077)", "10574.525582610077", "Lehrbuch", []),
        ("upmzuomega(0)", 0, "Randfall 0", [])]:
    vec("upmzuomega", call, src, val(mpf(n) * pi / 30), *extra)
assert close(mpf(3000) * pi / 30, "314.1592653589793") and close(pi / 30, "0.10471975511965977")
assert close(mpf("10574.525582610077") * pi / 30, "1107.361729517505")
for call, om, src, extra in [
        ("omegazuupm(100*pi)", 100 * pi, "Lehrbuch: ω = 100π 1/s = 3000 UpM", [eq(None, "3000")]),
        ("omegazuupm(pi/30)", pi / 30, "Lehrbuch: π/30 1/s = 1 UpM", [eq(None, "1")]),
        ("omegazuupm(2*pi)", 2 * pi, "Lehrbuch: 2π 1/s = 1 U/s = 60 UpM", []),
        ("omegazuupm(1107.361729517505)", "1107.361729517505", "Lehrbuch", []),
        ("omegazuupm(1)", 1, "1 1/s in UpM", [eq(None, "30/pi")]),
        ("omegazuupm(0)", 0, "Randfall 0", [])]:
    vec("omegazuupm", call, src, val(mpf(om) * 30 / pi), *extra)
assert close(mpf("1107.361729517505") * 30 / pi, "10574.525582610077")


# ---- RZB = a/g = omega^2*r/g, g = 9.81
def rzb_vec(call, source, r, om):
    r, om = mpf(r), mpf(om)
    z = om**2 * r / G_ERDE
    vec("rzb", call, source, lab("r (m)", r), lab("ω (1/s)", om), lab("Drehzahl (UpM)", om * 30 / pi), lab("RZB", z))
    return z


z_ = rzb_vec("rzb(0.1,100*pi,x)", "Lehrbuch: r = 0,1 m, 3000 UpM", "0.1", 100 * pi)
assert close(z_, "1006.0758818643587")
om_ = sqrt(mpf(10000) * G_ERDE / mpf("0.08"))                 # omega = sqrt(RZB*g/r)
assert close(om_, "1107.361729517505") and close(om_ * 30 / pi, "10574.525582610077")
rzb_vec("rzb(0.08,x,10000)", "Lehrbuch: Drehzahl für RZB = 10000", "0.08", om_)
r_ = mpf("1006.0758818643587") * G_ERDE / (100 * pi) ** 2      # r = RZB*g/omega^2
rzb_vec("rzb(x,100*pi,1006.0758818643587)", "Formel aus dem Lehrbuch: Radius aus RZB und ω", r_, 100 * pi)
r_ = mpf(500) * G_ERDE / mpf(200) ** 2
rzb_vec("rzb(x,200,500)", "Formel aus dem Lehrbuch, eigener Fall: Radius aus RZB und ω", r_, 200)
rzb_vec("rzb(0.15,250,x)", "Formel aus dem Lehrbuch, eigener Fall: RZB aus r und ω", "0.15", 250)
err("rzb", "rzb(0.1,x,x)", "Fehlerfall: zwei Unbekannte", E_X)
err("rzb", "rzb(0.1,100,1000)", "Fehlerfall: keine Unbekannte", E_X)
err("rzb", "rzb(0,x,1000)", "Fehlerfall: r = 0 (Division durch 0 abgefangen)", E_POS)
err("rzb", "rzb(x,0,100)", "Fehlerfall: ω = 0 (Division durch 0 abgefangen)", E_POS)
err("rzb", "rzb(0.1,-5,x)", "Fehlerfall: negatives ω", E_POS)


# ---- centrifugation (Stokes): v = (delta_rho*d^2)/(18*eta) * r*omega^2 ; a = r*omega^2 ; RZB = a/g ;
#      sedimentation in gravity: v_g = (delta_rho*d^2)/(18*eta) * g ; both speeds also in micrometres per second
#      (1 m/s = 10^6 um/s) because the handheld shows 2.74E-5 as 0.000027 in the default Float 6 display
def zen_vec(call, source, dr, d, eta, r, om):
    dr, d, eta, r, om = mpf(dr), mpf(d), mpf(eta), mpf(r), mpf(om)
    a = r * om**2
    k = dr * d**2 / (18 * eta)
    vec("zentrifuge", call, source, lab("v Zentrifuge", k * a), lab("v Zentr. (μm/s)", k * a * 10**6),
        lab("Beschl. a (m/s²)", a), lab("RZB", a / G_ERDE), lab("v Schwerefeld", k * G_ERDE),
        lab("v Schw. (μm/s)", k * G_ERDE * 10**6))
    return k * a, a / G_ERDE, k * G_ERDE


res = zen_vec("zentrifuge(50,0.000001,0.001,0.1,100*pi)", "Lehrbuch: Kasten",
              50, "1e-6", "1e-3", "0.1", 100 * pi)
assert close(res[0], "2.7415567780803772e-05") and close(res[1], "1006.0758818643586") and close(res[2], "2.725e-08")
zen_vec("zentrifuge(50,10^-6,10^-3,0.1,100*pi)", "Lehrbuch: Kasten, Eingabe mit Zehnerpotenzen", 50, "1e-6", "1e-3",
        "0.1", 100 * pi)
zen_vec("zentrifuge(-20,0.000002,0.0012,0.15,200)", "Formel aus dem Lehrbuch Kasten, eigener Fall: Δρ < 0 (Teilchen leichter, v negativ)", -20, "2e-6",
        "0.0012", "0.15", 200)
zen_vec("zentrifuge(100,5*10^-6,0.001,0.08,1107.361729517505)", "Lehrbuch: RZB = 10000",
        100, "5e-6", "0.001", "0.08", "1107.361729517505")
zen_vec("zentrifuge(50,0.000001,0.001,0.1,0)", "Randfall ω = 0: nur Schwerefeld", 50, "1e-6", "1e-3", "0.1", 0)
err("zentrifuge", "zentrifuge(50,0.000001,0,0.1,100)", "Fehlerfall: η = 0 (Division durch 0 abgefangen)",
    "Fehler: d und eta müssen größer als 0 sein")
err("zentrifuge", "zentrifuge(50,0,0.001,0.1,100)", "Fehlerfall: d = 0", "Fehler: d und eta müssen größer als 0 sein")
err("zentrifuge", "zentrifuge(50,0.000001,0.001,-0.1,100)", "Fehlerfall: negativer Radius",
    "Fehler: r und ω dürfen nicht negativ sein")
err("zentrifuge", "zentrifuge(50,0.000001,0.001,0.1,-100)", "Fehlerfall: negatives ω",
    "Fehler: r und ω dürfen nicht negativ sein")


# ---- polar coordinates: x = r*cos(phi), y = r*sin(phi); r = sqrt(x^2+y^2), phi = atan2(y, x)
def p2k_vec(call, source, r, ph, *extra):
    r, ph = mpf(r), mpf(ph)
    xk, yk = r * cos(ph), r * sin(ph)
    if abs(xk) < mpf(10) ** -25:
        xk = mpf(0)
    if abs(yk) < mpf(10) ** -25:
        yk = mpf(0)
    vec("polarzukart", call, source, lab("x", xk), lab("y", yk), *extra)
    return xk, yk


res = p2k_vec("polarzukart(2,-pi/6)", "Lehrbuch: A(2, −π/6)", 2, -pi / 6, eq("x", "sqrt(3)"), eq("y", "-1"))
assert close(res[0], "1.7320508075688772") and close(res[1], -1)
res = p2k_vec("polarzukart(sqrt(18),3*pi/4)", "Lehrbuch: B(√18, 3π/4)", sqrt(18), 3 * pi / 4,
              eq("x", "-3"), eq("y", "3"))
assert close(res[0], -3) and close(res[1], 3)
res = p2k_vec("polarzukart(3,pi/2)", "Lehrbuch: C(3, π/2)", 3, pi / 2, eq("x", "0"), eq("y", "3"))
assert res == (0, 3)
p2k_vec("polarzukart(2,pi/3)", "Lehrbuch: Zahlenprobe", 2, pi / 3, eq("x", "1"), eq("y", "sqrt(3)"))
res = p2k_vec("polarzukart(5,0.9272952180016122)", "Probe: aus r = 5, φ = 0,9273 wieder U(3|4)", 5, "0.9272952180016122")
assert close(res[0], 3, 1e-12) and close(res[1], 4, 1e-12)
p2k_vec("polarzukart(2,1)", "kein besonderer Winkel (Dezimalergebnis)", 2, 1)
p2k_vec("polarzukart(3,pi/5)", "Winkel π/5 (Dezimalergebnis)", 3, pi / 5)
p2k_vec("polarzukart(2,25*pi/6)", "Winkel über 2π (exakt)", 2, 25 * pi / 6, eq("x", "sqrt(3)"), eq("y", "1"))
p2k_vec("polarzukart(2,-3*pi/4)", "3. Quadrant (exakt)", 2, -3 * pi / 4, eq("x", "-sqrt(2)"), eq("y", "-sqrt(2)"))
p2k_vec("polarzukart(4,pi)", "Randfall φ = π", 4, pi)
p2k_vec("polarzukart(0,1)", "Randfall r = 0", 0, 1)
err("polarzukart", "polarzukart(-2,1)", "Fehlerfall: negatives r", "Fehler: r darf nicht negativ sein")


def k2p_vec(call, source, xk, yk, *extra):
    xk, yk = mpf(xk), mpf(yk)
    r, ph = sqrt(xk**2 + yk**2), atan2(yk, xk)
    vec("kartzupolar", call, source, lab("r", r), lab("φ (rad)", ph), lab("φ (°)", degrees(ph)), *extra)
    return r, ph, degrees(ph)


res = k2p_vec("kartzupolar(3,4)", "Lehrbuch: U(3|4)", 3, 4, eq("r", "5"))
assert close(res[1], "0.9272952180016122") and close(res[2], "53.13010235415598")
res = k2p_vec("kartzupolar(-4,-8)", "Lehrbuch: V(−4|−8)", -4, -8, eq("r", "4*sqrt(5)"))
assert close(res[0], "8.94427190999916") and close(res[1], "-2.0344439357957027") and close(res[2], "-116.56505117707799")
res = k2p_vec("kartzupolar(-3.2,0)", "Lehrbuch: T(−3,2|0)", "-3.2", 0)
assert close(res[0], "3.2") and close(res[1], pi) and close(res[2], 180)
k2p_vec("kartzupolar(sqrt(3),-1)", "Probe: aus (√3|−1) wieder r = 2, φ = −π/6", sqrt(3), -1, eq("r", "2"), eq("φ (rad)", "-pi/6"),
        eq("φ (°)", "-30"))
k2p_vec("kartzupolar(-3,3)", "Probe: aus (−3|3) wieder r = √18, φ = 3π/4", -3, 3, eq("r", "sqrt(18)"), eq("φ (rad)", "3*pi/4"),
        eq("φ (°)", "135"))
k2p_vec("kartzupolar(0,3)", "Probe: aus (0|3) wieder r = 3, φ = π/2", 0, 3, eq("φ (rad)", "pi/2"), eq("φ (°)", "90"))
k2p_vec("kartzupolar(0,-2)", "Randfall x = 0, y < 0", 0, -2, eq("φ (rad)", "-pi/2"))
k2p_vec("kartzupolar(5,-12)", "4. Quadrant", 5, -12, eq("r", "13"))
k2p_vec("kartzupolar(-5,12)", "2. Quadrant", -5, 12)
k2p_vec("kartzupolar(1,0)", "Randfall positive x-Achse", 1, 0)
k2p_vec("kartzupolar(2.5,2.5)", "1. Quadrant (dezimal, 45°)", "2.5", "2.5")
err("kartzupolar", "kartzupolar(0,0)", "Fehlerfall: Ursprung", "Fehler: im Ursprung")


# ---- inclined plane: tan(delta) = Steigung/100; Fg = m*g; F = Fg*sin(delta); FN = Fg*cos(delta)
def se_vec(call, source, m, st):
    m, st = mpf(m), mpf(st)
    delta = atan(st / 100)
    fg = m * G_ERDE
    vec("schiefeebene", call, source, lab("Winkel δ (°)", degrees(delta)), lab("Gewichtskraft Fg", fg),
        lab("Hangabtrieb F", fg * sin(delta)), lab("Normalkraft FN", fg * cos(delta)))
    return degrees(delta), fg, fg * sin(delta), fg * cos(delta)


res = se_vec("schiefeebene(800,17)", "Lehrbuch: m = 800 kg, Steigung 17 %", 800, 17)
assert close(res[0], "9.648045316098157") and close(res[1], 7848) and close(res[2], "1315.2894363930036")
assert close(res[3], "7736.996684664727")
se_vec("schiefeebene(1200,100)", "Formel aus dem Lehrbuch, eigener Fall: Steigung 100 % = 45°", 1200, 100)
se_vec("schiefeebene(50,0)", "Randfall: Steigung 0 %", 50, 0)
se_vec("schiefeebene(2.5,8.5)", "Formel aus dem Lehrbuch, eigener Fall (dezimal)", "2.5", "8.5")
err("schiefeebene", "schiefeebene(0,17)", "Fehlerfall: Masse 0", "Fehler: die Masse m muss größer als 0 sein")
err("schiefeebene", "schiefeebene(800,-5)", "Fehlerfall: negative Steigung", "Fehler: die Steigung darf nicht negativ sein")
err("schiefeebene", "schiefeebene(-3,10)", "Fehlerfall: negative Masse", "Fehler: die Masse m muss größer als 0 sein")


def main() -> None:
    out = Path(__file__).with_name("p04_koerper_trig.json")
    lines = [" " + json.dumps(v, ensure_ascii=False) for v in VECTORS]
    out.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors for {len(counts)} functions written to {out}")
    for fn in sorted(counts):
        print(f"  {fn}: {counts[fn]}")


if __name__ == "__main__":
    main()
