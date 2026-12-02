#!/usr/bin/env python3
"""Independent expected values for package p01_mengen_einheiten (sets, number sets, prefixes, units, ratios).

Run:  python tests/vectors/p01_mengen_einheiten_expected.py
It writes tests/vectors/p01_mengen_einheiten.json next to itself.

Nothing here calls the Basic emulator.  Every expected value is computed in plain Python
(exact rational arithmetic with fractions.Fraction, Python sets/lists, math) from the usual
textbook definitions (set operations, number sets, SI prefixes, unit conversion, ratios,
dilution and mixing).  The unit and
prefix tables below are DERIVED (prefix exponent x base unit, squared / cubed for areas and
volumes) instead of being typed as one flat list, so that they are independent of the flat table
inside umrechnen.bas.  Hand-calculated textbook results are asserted at the end of each section.
"""
from __future__ import annotations

import json
import math
from fractions import Fraction as Fr
from pathlib import Path

VECTORS: list[dict] = []
REL = "rel 1e-12"
ABS0 = "abs 0"


def vec(fn: str, call: str, source: str, *checks: dict, comment: str | None = None) -> None:
    v = {"fn": fn, "call": call, "source": source, "checks": list(checks)}
    if comment:
        v["comment"] = comment
    VECTORS.append(v)


def fl(x) -> float:
    """Fraction/int -> float (full double precision)."""
    return float(Fr(x))


def val(x, tol: str | None = None, **sel) -> dict:
    x = Fr(x) if not isinstance(x, float) else x
    f = float(x)
    if tol is None:
        tol = "abs 1e-12" if f == 0 else REL
    return {**sel, "value": f, "tol": tol}


def lst(xs, tol: str = REL) -> dict:
    return {"list": [fl(x) for x in xs], "tol": tol}


def ctext(x) -> str:
    """Text of a number as a user types it (Fraction given as decimal string or int)."""
    return str(x)


def calc_list(xs) -> str:
    return "{" + ",".join(str(x) for x in xs) + "}"


# =====================================================================================
# Sets: element, intersection, union, difference, (proper) subset
# =====================================================================================
def dedupe(xs):
    out = []
    for x in xs:
        if x not in out:
            out.append(x)
    return out


def schnitt(a, b):
    return [x for x in dedupe(a) if x in set(b)]


def verein(a, b):
    return dedupe(list(a) + list(b))


def differenz(a, b):
    return [x for x in dedupe(a) if x not in set(b)]


A, B = [1, 2, 3, 4, 5], [4, 5, 6, 7]                      
A2, B2 = [2, 4, 6, 8], [1, 3, 5]                          # disjoint
G, P, D = [2, 4, 6, 8, 10], [2, 3, 5, 7], list(range(1, 11))

# the hand results a student writes down (as sets)
assert set(schnitt(A, B)) == {4, 5} and set(verein(A, B)) == {1, 2, 3, 4, 5, 6, 7}
assert set(differenz(A, B)) == {1, 2, 3} and set(differenz(B, A)) == {6, 7}
assert schnitt(A2, B2) == [] and set(verein(A2, B2)) == {1, 2, 3, 4, 5, 6, 8}
assert set(schnitt(G, P)) == {2} and len(verein(G, P)) == 8
assert set(differenz(D, verein(G, P))) == {1, 9}

# --- istelement
for e, m in [(3, A), (6, A)]:
    vec("istelement", f"istelement({e},{calc_list(m)})", "Lehrbuch: Element von / nicht Element von",
        {"bool": e in m})
vec("istelement", "istelement(1,{})", "Lehrbuch: edge: leere Menge { }", {"bool": 1 in []})
vec("istelement", "istelement(0.5,{1/2,2})", "Lehrbuch: edge: Dezimalzahl und Bruch sind dieselbe Zahl",
    {"bool": Fr("0.5") in [Fr(1, 2), Fr(2)]})
vec("istelement", "istelement(2,{1,3,5,7})", "Lehrbuch", {"bool": 2 in [1, 3, 5, 7]})
vec("istelement", "istelement(a,{a,b,c})", "Lehrbuch: edge: Symbole als Elemente", {"bool": "a" in ["a", "b", "c"]})
vec("istelement", "istelement(d,{a,b,c})", "Lehrbuch: edge: Symbole als Elemente", {"bool": "d" in ["a", "b", "c"]})
vec("istelement", "istelement(sqrt(2),{1,sqrt(2),pi})", "Lehrbuch: edge: exakte irrationale Zahlen", {"bool": True})
vec("istelement", "istelement(2,{1,sqrt(2),pi})", "Lehrbuch: edge: Zahl gegen irrationale Elemente", {"bool": False})
vec("istelement", "istelement(-3,{-1,-2,-3})", "Lehrbuch: edge: negative Zahlen", {"bool": -3 in [-1, -2, -3]})

# --- schnittmenge
vec("schnittmenge", f"schnittmenge({calc_list(A)},{calc_list(B)})", "Lehrbuch: Durchschnitt",
    lst(schnitt(A, B), ABS0))
vec("schnittmenge", f"schnittmenge({calc_list(A2)},{calc_list(B2)})", "Lehrbuch: disjunkte Mengen: leere Menge",
    lst(schnitt(A2, B2), ABS0))
vec("schnittmenge", f"dim(schnittmenge({calc_list(A2)},{calc_list(B2)}))", "Lehrbuch: leere Menge hat 0 Elemente",
    val(len(schnitt(A2, B2)), ABS0))
vec("schnittmenge", f"schnittmenge({calc_list(G)},{calc_list(P)})", "Lehrbuch: gerade Zahlen und Primzahlen",
    lst(schnitt(G, P), ABS0))
vec("schnittmenge", "schnittmenge({1,1,2,2,3},{3,2,2,1})", "Lehrbuch: edge: Mehrfachnennungen, Reihenfolge von A",
    lst(schnitt([1, 1, 2, 2, 3], [3, 2, 2, 1]), ABS0))
vec("schnittmenge", "schnittmenge({},{1,2})", "Lehrbuch: edge: leere Menge als Eingabe", lst(schnitt([], [1, 2]), ABS0))
vec("schnittmenge", "schnittmenge({a,b,c},{c,a,d})", "Lehrbuch: edge: Symbole", {"equals": "{a,c}", "at": {"a": 1.3, "c": 0.7}})
vec("schnittmenge", "schnittmenge({0.5,1/3,2},{1/2,2.0,7})", "Lehrbuch: edge: Brüche und Dezimalzahlen",
    lst(schnitt([Fr(1, 2), Fr(1, 3), Fr(2)], [Fr(1, 2), Fr(2), Fr(7)])))

# --- vereinigung
vec("vereinigung", f"vereinigung({calc_list(A)},{calc_list(B)})", "Lehrbuch: Vereinigung",
    lst(verein(A, B), ABS0))
vec("vereinigung", f"vereinigung({calc_list(A2)},{calc_list(B2)})", "Lehrbuch: disjunkte Mengen",
    lst(verein(A2, B2), ABS0))
vec("vereinigung", f"vereinigung({calc_list(G)},{calc_list(P)})", "Lehrbuch", lst(verein(G, P), ABS0))
vec("vereinigung", f"dim(vereinigung({calc_list(G)},{calc_list(P)}))", "Lehrbuch: Anzahl der Elemente",
    val(len(verein(G, P)), ABS0))
vec("vereinigung", "vereinigung({},{})", "Lehrbuch: edge: beide Mengen leer", lst(verein([], []), ABS0))
vec("vereinigung", "vereinigung({},{3,3,1})", "Lehrbuch: edge: A leer, B mit Mehrfachnennung", lst(verein([], [3, 3, 1]), ABS0))
vec("vereinigung", "vereinigung({1,1,2},{2,1})", "Lehrbuch: edge: B ist Teilmenge von A", lst(verein([1, 1, 2], [2, 1]), ABS0))
vec("vereinigung", "vereinigung({a,b},{b,c})", "Lehrbuch: edge: Symbole", {"equals": "{a,b,c}", "at": {"a": 1.3, "b": 0.7, "c": 2.1}})

# --- differenzmenge
vec("differenzmenge", f"differenzmenge({calc_list(A)},{calc_list(B)})", "Lehrbuch: Differenzmenge A ohne B",
    lst(differenz(A, B), ABS0))
vec("differenzmenge", f"differenzmenge({calc_list(B)},{calc_list(A)})", "Lehrbuch: B ohne A",
    lst(differenz(B, A), ABS0))
vec("differenzmenge", f"differenzmenge({calc_list(A2)},{calc_list(B2)})", "Lehrbuch: disjunkt: A bleibt",
    lst(differenz(A2, B2), ABS0))
vec("differenzmenge", f"differenzmenge({calc_list(G)},{calc_list(P)})", "Lehrbuch", lst(differenz(G, P), ABS0))
vec("differenzmenge", f"differenzmenge({calc_list(P)},{calc_list(G)})", "Lehrbuch", lst(differenz(P, G), ABS0))
vec("differenzmenge", f"differenzmenge({calc_list(D)},vereinigung({calc_list(G)},{calc_list(P)}))",
    "Lehrbuch: kombiniert: D ohne (G vereinigt P)", lst(differenz(D, verein(G, P)), ABS0))
vec("differenzmenge", "differenzmenge({1,2},{2,1})", "Lehrbuch: edge: gleiche Mengen ergeben die leere Menge",
    lst(differenz([1, 2], [2, 1]), ABS0))
vec("differenzmenge", "differenzmenge({5,5,6,6},{6})", "Lehrbuch: edge: Mehrfachnennungen", lst(differenz([5, 5, 6, 6], [6]), ABS0))
vec("differenzmenge", "differenzmenge({a,b,c},{b})", "Lehrbuch: edge: Symbole", {"equals": "{a,c}", "at": {"a": 1.3, "c": 0.7}})


# --- teilmenge
def teil(a, b):
    sa, sb = set(a), set(b)
    return {"A Teilmenge B": sa <= sb, "echte Teilmenge": sa < sb, "A gleich B": sa == sb}


def teil_checks(a, b):
    return [{"label": k, "bool": v} for k, v in teil(a, b).items()]


T = [2, 4]
assert teil(T, A) == {"A Teilmenge B": True, "echte Teilmenge": True, "A gleich B": False}
assert teil(A, A) == {"A Teilmenge B": True, "echte Teilmenge": False, "A gleich B": True}
assert teil(B, A)["A Teilmenge B"] is False and teil([], A)["echte Teilmenge"] is True
for a, b, src in [(T, A, "Lehrbuch: Teilmenge und echte Teilmenge"),
                  (A, A, "Lehrbuch: A ist Teilmenge von A, aber keine echte"),
                  (B, A, "Lehrbuch: keine Teilmenge"),
                  ([], A, "Lehrbuch: edge: die leere Menge ist Teilmenge jeder Menge"),
                  ([], [], "Lehrbuch: edge: leere Menge und leere Menge"),
                  ([2, 1, 1], [1, 2], "Lehrbuch: edge: Reihenfolge und Mehrfachnennung spielen keine Rolle"),
                  (A, T, "Lehrbuch: edge: Obermenge statt Teilmenge")]:
    vec("teilmenge", f"teilmenge({calc_list(a)},{calc_list(b)})", src, *teil_checks(a, b))
vec("teilmenge", "teilmenge({a,c},{a,b,c})", "Lehrbuch: edge: Symbole", *teil_checks(["a", "c"], ["a", "b", "c"]))

# --- zahlenmenge (N = {0, 1, 2, ...}, Z, Q, R, C)
ZN = "N: natürliche Zahl (liegt auch in Z, Q, R und C)"
ZZ = "Z: ganze Zahl (liegt auch in Q, R und C, aber nicht in N)"
ZQ = "Q: rationale Zahl (liegt auch in R und C, aber nicht in Z)"
ZQD = "Q: rationale Zahl, endliche Dezimalzahl (liegt auch in R und C, aber nicht in Z)"
ZR = "R: irrationale Zahl (liegt auch in C, aber nicht in Q)"
ZC = "C: komplexe Zahl (nicht reell, liegt nicht in R)"
ZU = "UNKLAR: gerundete Dezimalzahl. Bitte exakt eingeben (1/3, sqrt(2), pi) und Berechnungsmodus Auto wählen"
GUARD = ("The Approximate document mode turns every argument into a decimal before the function is called, so an "
         "exact root or fraction cannot reach the function there; the call is therefore guarded with getMode(5) "
         "(1 = Auto, 2 = Approximate) and checks the exact text for that mode.")


def classify(x) -> str:
    """Smallest number set of an exactly given real number (Fraction) - usual school definition, N contains 0."""
    x = Fr(x)
    if x.denominator == 1:
        return "N" if x >= 0 else "Z"
    return "Q"


# whole numbers: same answer in every document mode
for text, x in [("7", 7), ("0", 0), ("-3", -3), ("-sqrt(9)", -3), ("3.0", 3), ("2^10", 1024), ("-7/7", -1),
                ("10^20", 10 ** 20), ("sqrt(2)*sqrt(2)", 2)]:
    vec("zahlenmenge", f"zahlenmenge({text})", "Lehrbuch: Zahlenmengen: N = {0, 1, 2, ...} und Z",
        {"string": {"N": ZN, "Z": ZZ}[classify(x)]})
# decimals as typed: a terminating decimal is rational
for text, x in [("-2.5", "-2.5"), ("12345.678", "12345.678"), ("0.00025", "0.00025"), ("0.1+0.2", "0.3")]:
    assert classify(x) == "Q"
    vec("zahlenmenge", f"zahlenmenge({text})", "Lehrbuch: Zahlenmengen: endliche Dezimalzahl ist rational", {"string": ZQD})
# exact fractions
assert classify(Fr(3, 4)) == "Q"
vec("zahlenmenge", "zahlenmenge(3/4)", "Lehrbuch: Zahlenmengen: Bruch", {"startswith": "Q: rationale Zahl"},
    comment="Auto: exact fraction; Approximate: the argument arrives as 0.75 - both answers start with this text.")
vec("zahlenmenge", f'when(getMode(5)=1,zahlenmenge(3/4),"{ZQ}")', "Lehrbuch: Zahlenmengen: Bruch, Modus Auto", {"string": ZQ},
    comment=GUARD)
vec("zahlenmenge", f'when(getMode(5)=1,zahlenmenge(1/3),"{ZQ}")', "Lehrbuch: Zahlenmengen: periodischer Bruch, Modus Auto",
    {"string": ZQ}, comment=GUARD)
vec("zahlenmenge", f'when(getMode(5)=2,zahlenmenge(1/3),"{ZU}")', "edge: Modus Approximiert macht aus 1/3 eine gerundete Dezimalzahl",
    {"string": ZU}, comment=GUARD)
# irrational numbers
for text in ("sqrt(2)", "pi", "pi/4", "(1+sqrt(5))/2", "2^(1/3)", "1000*sqrt(2)"):
    vec("zahlenmenge", f'when(getMode(5)=1,zahlenmenge({text}),"{ZR}")', "Lehrbuch: Zahlenmengen: irrationale Zahl, Modus Auto",
        {"string": ZR}, comment=GUARD)
vec("zahlenmenge", f'when(getMode(5)=2,zahlenmenge(sqrt(2)),"{ZU}")', "edge: Modus Approximiert macht aus sqrt(2) eine Dezimalzahl",
    {"string": ZU}, comment=GUARD)
vec("zahlenmenge", "zahlenmenge(1.4142135623731)", "edge: gerundete Dezimalzahl mit 14 Stellen", {"string": ZU})
vec("zahlenmenge", "zahlenmenge(0.33333333333333)", "edge: gerundete Dezimalzahl mit 14 Stellen", {"string": ZU})
vec("zahlenmenge", 'inString(zahlenmenge(sqrt(3+2*sqrt(2))-sqrt(2)),"irrational")',
    "edge: Term mit dem Wert 1 darf nie als irrational gemeldet werden", val(0, ABS0),
    comment="sqrt(3+2*sqrt(2))-sqrt(2) = 1. A CAS that simplifies it answers N, one that does not must answer UNKLAR "
            "(numeric safety net); in Approximate mode the argument is the decimal 1. The check only requires that the "
            "word irrational does not occur, so it holds for every simplifier.")
vec("zahlenmenge", "zahlenmenge(2+3*@i)", "Lehrbuch: Zahlenmengen: komplexe Zahl", {"string": ZC})
vec("zahlenmenge", "zahlenmenge(a)", "edge: Variable statt Zahl", {"startswith": "Fehler"})
vec("zahlenmenge", "zahlenmenge({1,2})", "edge: Liste statt Zahl", {"startswith": "Fehler"})

# =====================================================================================
# SI prefixes (Vorsilben)
# =====================================================================================
VORSILBEN_TABELLE = [("T", "Tera", 12), ("G", "Giga", 9), ("M", "Mega", 6), ("k", "Kilo", 3), ("h", "Hekto", 2),
                ("da", "Deka", 1), ("d", "Dezi", -1), ("c", "Zenti", -2), ("m", "Milli", -3), ("μ", "Mikro", -6),
                ("n", "Nano", -9), ("p", "Pico", -12)]
PREFIX = {s: e for s, _, e in VORSILBEN_TABELLE}
PREFIX.update({"": 0, "1": 0, "u": -6, "µ": -6})        # no prefix; ASCII and Latin-1 spellings of micro
assert PREFIX["μ"] == PREFIX["µ"] == -6


def vorsilbe(w, von: str, nach: str) -> Fr:
    return Fr(w) * Fr(10) ** (PREFIX[von] - PREFIX[nach])


# textbook conversions (description, w, von, nach, hand result)
PREFIX_CASES = [("3.5 km -> m", "3.5", "k", "", 3500), ("250 nm -> m", "250", "n", "", 2.5e-07),
       ("4.7 µF -> F", "4.7", "µ", "", 4.7e-06), ("1500 mg -> kg", "1500", "m", "k", 0.0015),
       ("2.4 GW -> MW", "2.4", "G", "M", 2400), ("5 hl -> l", "5", "h", "", 500), ("12 dag -> g", "12", "da", "", 120),
       ("7.5 dm -> m", "7.5", "d", "", 0.75), ("33 cl -> l", "33", "c", "", 0.33), ("2 TB -> GB", "2", "T", "G", 2000),
       ("680 pF -> nF", "680", "p", "n", 0.68), ("0.045 m -> mm", "0.045", "", "m", 45), ("72 cm -> dm", "72", "c", "d", 7.2),
       ("0.3 MW -> kW", "0.3", "M", "k", 300), ("15 µm -> nm", "15", "μ", "n", 15000)]
for desc, w, von, nach, hand in PREFIX_CASES:
    r = vorsilbe(w, von, nach)
    assert math.isclose(fl(r), hand, rel_tol=1e-12), desc
    vec("vorsilbe", f'vorsilbe({w},"{von}","{nach}")', f"Lehrbuch: Vorsilben: {desc}", val(r))
vec("vorsilbe", 'vorsilbe(0.005,"m","u")', "Lehrbuch: 0,005 mg in µg (u statt µ)", val(vorsilbe("0.005", "m", "u")))
vec("vorsilbe", 'vorsilbe(0.001,"μ","m")', "Lehrbuch: 0,001 µg in mg", val(vorsilbe("0.001", "μ", "m")))
vec("vorsilbe", 'vorsilbe(1,"1","µ")', "Lehrbuch: 1 L = 10^6 µL", val(vorsilbe(1, "1", "µ"), ABS0))
vec("vorsilbe", 'vorsilbe(5*10^-4,"","n")', "Lehrbuch: 5·10^-4 L in nL", val(vorsilbe(Fr(5, 10 ** 4), "", "n")))
vec("vorsilbe", 'vorsilbe(7,"k","k")', "edge: gleiche Vorsilbe", val(vorsilbe(7, "k", "k"), ABS0))
vec("vorsilbe", 'vorsilbe(1,"T","p")', "edge: größter Sprung der Vorsilben-Tabelle (10^24)", val(vorsilbe(1, "T", "p")))
vec("vorsilbe", 'vorsilbe(2,"K","m")', "edge: unbekannte Vorsilbe (Großschreibung)", {"startswith": "Fehler"})
vec("vorsilbe", 'vorsilbe(2,"k","kilo")', "edge: unbekannte Vorsilbe", {"startswith": "Fehler"})
UNQUOTED = ("Emulator check of the friendly message for a forgotten quotation mark: when(text=\"\",1,0,2) is 2 for a "
            "symbol or number. How the handheld compares a symbol with a string is not documented - do not use this "
            "vector in the on-device self-test.")
vec("vorsilbe", "vorsilbe(5,k,m)", "edge: Anführungszeichen vergessen", {"startswith": "Fehler"}, comment=UNQUOTED)
vec("vorsilbe", 'vorsilbe(5,"k",1)', "edge: Zahl 1 statt Text", {"startswith": "Fehler"}, comment=UNQUOTED)
assert vorsilbe(1, "1", "µ") == 10 ** 6 and vorsilbe("0.005", "m", "u") == 5 and vorsilbe("0.001", "μ", "m") == Fr(1, 10 ** 6)

# --- vorsilben(): the prefix table itself
vec("vorsilben", "vorsilben()", "Lehrbuch: Vorsilben: Namen",
    *[{"label": s, "string": name} for s, name, _ in VORSILBEN_TABELLE])
vec("vorsilben", "vorsilben()", "Lehrbuch: Vorsilben: Zehnerpotenzen",
    *[{"label": s, "col": 3, "string": f"10^{e}"} for s, _, e in VORSILBEN_TABELLE])
vec("vorsilben", "vorsilben()", "Lehrbuch: Vorsilben: Reihenfolge wie in der Tabelle (erste und letzte Zeile)",
    {"cell": [1, 1], "string": VORSILBEN_TABELLE[0][0]}, {"cell": [12, 1], "string": VORSILBEN_TABELLE[-1][0]},
    {"cell": [6, 1], "string": "da"}, {"cell": [10, 2], "string": "Mikro"})
vec("vorsilben", "rowDim(vorsilben())", "Lehrbuch: Vorsilben: 12 Zeilen", val(len(VORSILBEN_TABELLE), ABS0))
vec("vorsilben", "colDim(vorsilben())", "Lehrbuch: Vorsilben: 3 Spalten", val(3, ABS0))
vec("vorsilben", "expr(vorsilben()[1,3])", "Lehrbuch: Vorsilben: Tera = 10^12 als Zahl", val(10 ** PREFIX["T"], ABS0))
vec("vorsilben", "expr(vorsilben()[4,3])", "Lehrbuch: Vorsilben: Kilo = 10^3 als Zahl", val(10 ** PREFIX["k"], ABS0))

# =====================================================================================
# Normalised floating-point form (Gleitkommadarstellung)  x = ± m · 10^p,  1 <= m < 10
# =====================================================================================
def gleitkomma(x) -> tuple[Fr, int]:
    x = Fr(x)
    if x == 0:
        return Fr(0), 0
    p = 0
    m = x
    # p = floor(log10(|x|)), found with exact rational comparisons
    while abs(x) >= Fr(10) ** (p + 1):
        p += 1
    while abs(x) < Fr(10) ** p:
        p -= 1
    m = x / Fr(10) ** p
    assert 1 <= abs(m) < 10
    return m, p


def gk_checks(x):
    m, p = gleitkomma(x)
    return [val(m, label="Mantisse m"), val(p, ABS0, label="Exponent p")]


assert gleitkomma("0.00032") == (Fr("3.2"), -4) and gleitkomma(-123456) == (Fr("-1.23456"), 5)
assert gleitkomma(10) == (1, 1) and gleitkomma("0.15") == (Fr("1.5"), -1) and gleitkomma("0.0045") == (Fr("4.5"), -3)
for text, x, src in [("0.00032", "0.00032", "Lehrbuch: 3,2·10^-4"),
                     ("-123456", -123456, "Lehrbuch: negative Zahl"),
                     ("10", 10, "Lehrbuch: x = 10 hat m = 1 und p = 1"),
                     ("0.15", "0.15", "Lehrbuch: V = 0,15 L = 1,5·10^-1 L"),
                     ("0.0045", "0.0045", "Lehrbuch: V = 0,0045 L = 4,5·10^-3 L"),
                     ("0", 0, "edge: z = 0 ergibt m = 0 und p = 0"),
                     ("1", 1, "edge: z = 1 (p = 0)"),
                     ("9.99", "9.99", "edge: knapp unter 10 (p = 0)"),
                     ("0.99", "0.99", "Lehrbuch: für p < 0 gilt |x| < 1"),
                     ("12.5", "12.5", "Lehrbuch: für p > 0 gilt |x| >= 10"),
                     ("-0.5", "-0.5", "edge: negativ und kleiner als 1"),
                     ("1/3", Fr(1, 3), "edge: exakter Bruch"),
                     ("6.022*10^23", Fr("6.022") * 10 ** 23, "edge: große Zahl"),
                     ("100000", 100000, "edge: glatte Zehnerpotenz")]:
    vec("gleitkomma", f"gleitkomma({text})", src, *gk_checks(x))
vec("gleitkomma", "gleitkomma(a)", "edge: Variable statt Zahl", {"startswith": "Fehler"})
vec("gleitkomma", "gleitkomma(2+3*@i)", "edge: komplexe Zahl", {"startswith": "Fehler"})

# =====================================================================================
# Names of large numbers (Zahlennamen), long and short scale
# =====================================================================================
EINER = {1: "M", 2: "B", 3: "Tr", 4: "Quadr", 5: "Quint", 6: "Sext", 7: "Sept", 8: "Okt", 9: "Non"}
# from 10 on: Latin unit prefix + tens word, as in Untrigintillion (31), Dotrigintillion (32) and
# Sexdezillion (16) - the prefix for 2 is "Do", so 12 and 22 are named the same way.
VOR = {0: "", 1: "un", 2: "do", 3: "tre", 4: "quattuor", 5: "quin", 6: "sex", 7: "septen", 8: "okto", 9: "novem"}
ZEHNER = {1: "dez", 2: "vigint", 3: "trigint"}


def latein(n: int) -> str:
    """Latin stem of the N-illion (N = 1 .. 39)."""
    if n < 10:
        return EINER[n]
    z, e = divmod(n, 10)
    return (VOR[e] + ZEHNER[z]).capitalize()


def lange_skala(p: int) -> str:
    """N-illion = Million^N = 10^(6N); N-illiarde = Million^(N+0.5) = 10^(6N+3)  (long scale)."""
    if p == 0:
        return "Eins"
    if p == 3:
        return "Tausend"
    n, rest = divmod(p, 6)
    return latein(n) + ("illion" if rest == 0 else "illiarde")


def kurze_skala(p: int) -> str:
    """N-illion = Tausend^(1+N) = 10^(3(N+1))  (short scale)."""
    if p == 0:
        return "Eins"
    if p == 3:
        return "Tausend"
    return latein(p // 3 - 1) + "illion"


# a reference table of number names (rows for 10^24 and 10^27 are often misprinted as 10^18 / 10^21)
NAMEN_TABELLE = {0: ("Eins", "Eins"), 3: ("Tausend", "Tausend"), 6: ("Million", "Million"), 9: ("Milliarde", "Billion"),
              12: ("Billion", "Trillion"), 15: ("Billiarde", "Quadrillion"), 18: ("Trillion", "Quintillion"),
              21: ("Trilliarde", "Sextillion"), 24: ("Quadrillion", "Septillion"), 27: ("Quadrilliarde", "Oktillion"),
              96: ("Sexdezillion", "Untrigintillion"), 99: ("Sexdezilliarde", "Dotrigintillion")}
NAMEN_SYSTEMATIK = {0: (0, 0), 3: (0.5, 1), 6: (1, 2), 9: (1.5, 3), 12: (2, 4), 15: (2.5, 5), 18: (3, 6), 21: (3.5, 7),
                 24: (4, 8), 27: (4.5, 9), 96: (16, 32), 99: (16.5, 33)}        # Million^.. , Tausend^(1+N)
for p_, (lang_, kurz_) in NAMEN_TABELLE.items():
    assert (lange_skala(p_), kurze_skala(p_)) == (lang_, kurz_), p_
    assert (p_ / 6, p_ / 3) == NAMEN_SYSTEMATIK[p_], p_

for p_ in range(0, 100, 3):
    src = "Lehrbuch: Zahlennamen, Tabelle" if p_ in NAMEN_TABELLE else "Lehrbuch: Zahlennamen (Systematik der Tabelle fortgesetzt)"
    if p_ in (24, 27):
        src += " (nicht 10^18 bzw. 10^21)"
    vec("zahlenname", f"zahlenname({p_})", src,
        {"label": "Lange Skala", "string": lange_skala(p_)}, {"label": "Kurze Skala", "string": kurze_skala(p_)},
        val(Fr(p_, 6), label="Million hoch"), val(Fr(p_, 3), ABS0, label="Tausend hoch"),
        val(p_, ABS0, label="Exponent p"))
vec("zahlenname", "zahlenname(9.0)", "edge: Exponent als Dezimalzahl",
    {"label": "Lange Skala", "string": lange_skala(9)}, {"label": "Kurze Skala", "string": kurze_skala(9)})
for bad, why in [("4", "kein Vielfaches von 3"), ("102", "größer als 99"), ("-3", "negativ"), ("7.5", "keine ganze Zahl"),
                 ("a", "Variable")]:
    vec("zahlenname", f"zahlenname({bad})", f"edge: {why}", {"startswith": "Fehler"})

# =====================================================================================
# Units (prefixes, pseudo units, area and volume units) and unit conversion
# kinds: exponent vector (length, mass, time, amount)
# =====================================================================================
UNITS: dict[str, tuple[Fr, tuple[int, int, int, int]]] = {}


def add_unit(name: str, factor, dim) -> None:
    UNITS[name] = (Fr(factor), dim)


LEN, MASS, TIME, AMOUNT, NONE = (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (0, 0, 0, 0)
for pre in ("k", "", "d", "c", "m", "μ", "n"):                       # lengths: prefix + m, base metre
    e = PREFIX[pre]
    add_unit(pre + "m", Fr(10) ** e, LEN)
for pre in ("k", "", "d", "c", "m"):                                 # areas: (prefix m)^2, base m2
    add_unit(pre + "m2", Fr(10) ** (2 * PREFIX[pre]), (2, 0, 0, 0))
add_unit("a", 100, (2, 0, 0, 0))                                     # 100 m2 = 1 a
add_unit("ha", Fr(1, 100) * Fr(10) ** 6, (2, 0, 0, 0))               # 0,01 km2 = 1 ha
for pre in ("", "d", "c", "m"):                                      # volumes: (prefix m)^3, base m3
    add_unit(pre + "m3", Fr(10) ** (3 * PREFIX[pre]), (3, 0, 0, 0))
LITER = UNITS["dm3"][0]                                              # 1 dm3 = 1 L
for pre in ("h", "", "d", "c", "m", "μ", "n"):
    add_unit(pre + "L", LITER * Fr(10) ** PREFIX[pre], (3, 0, 0, 0))
    add_unit(pre + "l", LITER * Fr(10) ** PREFIX[pre], (3, 0, 0, 0))
for pre in ("k", "da", "", "m", "μ", "n"):                           # masses: prefix + g, base gram
    add_unit(pre + "g", Fr(10) ** PREFIX[pre], MASS)
add_unit("t", 1000 * UNITS["kg"][0], MASS)                           # 1 t = 1000 kg
add_unit("s", 1, TIME)
add_unit("ms", Fr(1, 1000), TIME)
add_unit("min", 60, TIME)
add_unit("h", 60 * 60, TIME)
add_unit("d", 24 * 60 * 60, TIME)
for pre in ("", "m", "μ"):
    add_unit(pre + "mol", Fr(10) ** PREFIX[pre], AMOUNT)
for name, e in (("1", 0), ("%", -2), ("promille", -3), ("Promille", -3), ("ppm", -6), ("ppb", -9)):   # pseudo units
    add_unit(name, Fr(10) ** e, NONE)
for name in list(UNITS):                                             # spellings of micro: Greek mu, micro sign, u
    if name.startswith("μ"):
        UNITS["µ" + name[1:]] = UNITS[name]
        UNITS["u" + name[1:]] = UNITS[name]
assert UNITS["cm3"][0] == UNITS["mL"][0] and UNITS["mm3"][0] == UNITS["μL"][0] and UNITS["dm3"][0] == UNITS["L"][0]   # 1 cm3 = 1 mL
assert UNITS["ha"][0] == 10000 and UNITS["a"][0] == 100                                                             # 1 ha, 1 a


def einheit(text: str) -> tuple[Fr, tuple[int, ...]]:
    text = text.replace("^", "").replace("²", "2").replace("³", "3").replace(" ", "")
    if "/" in text:
        zaehler, nenner = text.split("/", 1)
    else:
        zaehler, nenner = text, "1"
    (f1, d1), (f2, d2) = UNITS[zaehler], UNITS[nenner]
    return f1 / f2, tuple(a - b for a, b in zip(d1, d2))


def umrechnen(w, von: str, nach: str) -> Fr:
    (f1, d1), (f2, d2) = einheit(von), einheit(nach)
    if d1 != d2:
        raise ValueError(f"{von} -> {nach}: verschiedene Größenarten")
    return Fr(w) * f1 / f2


def um(wtext: str, w, von: str, nach: str, source: str, tol: str | None = None) -> Fr:
    r = umrechnen(w, von, nach)
    vec("umrechnen", f'umrechnen({wtext},"{von}","{nach}")', source, val(r, tol))
    return r


assert um("1", 1, "L", "µL", "Lehrbuch: 1 L = 10^6 µL", ABS0) == 10 ** 6
assert um("1", 1, "mg/kg", "ppm", "Lehrbuch: 1 mg/kg = 1 ppm", ABS0) == 1
U111 = [("0.001", "0.001", "µg", "mg", "(a)"), ("1500", 1500, "ppm", "g/kg", "(b)"), ("0.005", "0.005", "mg", "µg", "(c)"),
        ("2", 2, "ppb", "promille", "(d)"), ("5*10^-4", Fr(5, 10 ** 4), "L", "nL", "(e)"),
        ("1.3*10^-2", Fr("0.013"), "mg/L", "µg/mL", "(f)")]
U111_HAND = [1e-6, 1.5, 5, 2e-6, 500000, 0.013]            # fixed-point results
U111_GK = [(1, -6), (1.5, 0), (5, 0), (2, -6), (5, 5), (1.3, -2)]
for (wt, w, von, nach, _part), hand, (m_hand, p_hand) in zip(U111, U111_HAND, U111_GK):
    r = um(wt, w, von, nach, "Lehrbuch: Festkommadarstellung")
    assert math.isclose(fl(r), hand, rel_tol=1e-12)
    m, p = gleitkomma(r)
    assert math.isclose(fl(m), m_hand, rel_tol=1e-12) and p == p_hand
    vec("gleitkomma", f'gleitkomma(umrechnen({wt},"{von}","{nach}"))', "Lehrbuch: normierte Gleitkommadarstellung",
        val(m, label="Mantisse m"), val(p, ABS0, label="Exponent p"))
# spellings of micro and of the litre
um("0.001", "0.001", "ug", "mg", "Lehrbuch: mit u statt µ")
um("0.005", "0.005", "mg", "μg", "Lehrbuch: mit griechischem μ")
um("1.3*10^-2", Fr("0.013"), "mg/l", "ug/ml", "Lehrbuch: mit kleinem l und u")
# area and volume units
assert um("350", 350, "m2", "a", "Lehrbuch: Flächeneinheiten: 100 m2 = 1 a") == Fr("3.5")
assert um("2.5", "2.5", "ha", "m2", "Lehrbuch: Flächeneinheiten: 1 ha = 10000 m2") == 25000
assert um("2.5", "2.5", "ha", "km2", "Lehrbuch: Flächeneinheiten: 0,01 km2 = 1 ha") == Fr("0.025")
assert um("750", 750, "cm3", "L", "Lehrbuch: Volumseinheiten: 1 cm3 = 1 mL") == Fr("0.75")
assert um("0.0045", "0.0045", "L", "mL", "Lehrbuch: 0,0045 L = 4,5 mL") == Fr("4.5")
assert um("2", 2, "m3", "L", "Lehrbuch: Volumseinheiten: 1 dm3 = 1 L") == 2000
assert um("1", 1, "mm3", "µL", "Lehrbuch: Volumseinheiten: 1 mm3 = 1 µL", ABS0) == 1
um("1", 1, "dm3", "L", "Lehrbuch: Volumseinheiten: 1 dm3 = 1 L", ABS0)
um("1", 1, "cm³", "mL", "Lehrbuch: Volumseinheiten: 1 cm3 = 1 mL (Schreibweise cm³)", ABS0)
um("3", 3, "m^2", "dm²", "edge: Schreibweisen m^2 und dm²")
um("1", 1, "km2", "ha", "Lehrbuch: Flächeneinheiten: 1 km2 = 100 ha")
um("1", 1, "m3", "cm3", "edge: Volumen: Faktor hoch 3")
um("1", 1, "m2", "cm2", "edge: Fläche: Faktor hoch 2")
um("1", 1, "hl", "dl", "edge: Hektoliter in Deziliter")
um("33", 33, "cl", "nl", "edge: Zentiliter in Nanoliter")
# pseudo units
um("1", 1, "%", "ppm", "Lehrbuch: Pseudoeinheiten: Prozent in ppm")
um("1", 1, "Promille", "ppb", "Lehrbuch: Pseudoeinheiten: Promille in ppb")
um("0.35", "0.35", "%", "1", "Lehrbuch: Pseudoeinheiten: Prozent als Zahl")
um("250", 250, "ppm", "%", "Lehrbuch: Pseudoeinheiten: ppm in Prozent")
# conversions needed in the dilution examples below
assert um("25", 25, "µL", "mL", "Lehrbuch: 25 µL = 0,025 mL") == Fr("0.025")
assert um("500", 500, "µL", "mL", "Lehrbuch: 500 µL = 0,5 mL") == Fr("0.5")
assert um("0.005", "0.005", "mg/mL", "mg/L", "Lehrbuch: 2/400 mg/mL = 5 mg/L") == 5
assert um("0.0012", "0.0012", "mg/µL", "mg/mL", "Lehrbuch: 0,003 mg in 2,5 µL = 1,2 mg/mL") == Fr("1.2")
assert um("0.03", "0.03", "mg/µL", "g/L", "Lehrbuch: Serum 0,03 mg/µL = 30 g/L") == 30
# further kinds: mass, time, amount, speed, mixed dimension
um("72", 72, "km/h", "m/s", "edge: Geschwindigkeit km/h in m/s")
um("1", 1, "m/s", "km/h", "edge: Geschwindigkeit m/s in km/h")
um("1", 1, "km/h", "m/s", "edge: nicht abbrechende Dezimalzahl 5/18")
um("2.5", "2.5", "t", "kg", "edge: Tonne in kg")
um("12", 12, "dag", "g", "Lehrbuch: 12 dag in g")
um("3", 3, "ng", "µg", "edge: ng in µg")
um("1", 1, "d", "min", "edge: Tag in Minuten")
um("90", 90, "min", "h", "edge: Minuten in Stunden")
um("250", 250, "ms", "s", "edge: Millisekunden in Sekunden")
um("5", 5, "mmol", "µmol", "edge: Stoffmenge")
um("0.2", "0.2", "mol/L", "mmol/mL", "edge: Stoffmengenkonzentration")
um("1", 1, "g/kg", "%", "edge: g/kg ist dimensionslos (Promille)")
um("1", 1, "m3/m2", "cm", "edge: Volumen durch Fläche ist eine Länge")
um("1", 1, "1/s", "1/min", "edge: Kehrwert einer Zeit")
um("15", 15, "µm", "nm", "Lehrbuch: 15 µm in nm")
um("0", 0, "km", "mm", "edge: Wert 0", ABS0)
um("-4", -4, "cm", "mm", "edge: negativer Wert")
vec("umrechnen", 'umrechnen(5,"kg","m")', "edge: verschiedene Größenarten", {"startswith": "Fehler"})
vec("umrechnen", 'umrechnen(1,"mg/L","ppm")', "edge: mg/L ist nicht dimensionslos (nur mg/kg = ppm)", {"startswith": "Fehler"})
vec("umrechnen", 'umrechnen(5,"Kg","g")', "edge: unbekannte Einheit (Großschreibung)", {"startswith": "Fehler: unbekannte Einheit Kg"})
vec("umrechnen", 'umrechnen(5,"m/","g")', "edge: Einheit nach dem Bruchstrich fehlt", {"startswith": "Fehler"})
vec("umrechnen", 'umrechnen(5,"","g")', "edge: leerer Einheitentext", {"startswith": "Fehler"})
vec("umrechnen", 'umrechnen(5,"g/kg/s","g")', "edge: zwei Bruchstriche", {"startswith": "Fehler"})
vec("umrechnen", 'umrechnen(5,"m2","m3")', "edge: Fläche in Volumen", {"startswith": "Fehler"})
vec("umrechnen", "umrechnen(5,km,m)", "edge: Anführungszeichen vergessen", {"startswith": "Fehler"}, comment=UNQUOTED)
vec("umrechnen", 'umrechnen(0.35,"%",1)', "edge: Zahl 1 statt Text", {"startswith": "Fehler"}, comment=UNQUOTED)

# Kr 1.14 ppm, of which 0.35 % is 79Kr  ->  3.99 ppb
kr = umrechnen(umrechnen("1.14", "ppm", "1") * umrechnen("0.35", "%", "1"), "1", "ppb")
assert kr == Fr("3.99")
vec("umrechnen", 'umrechnen(umrechnen(1.14,"ppm","1")*umrechnen(0.35,"%","1"),"1","ppb")',
    "Lehrbuch: Volumsanteil von 79Kr in ppb", val(kr))
# 90 g toothpaste, 1500 ppm fluoride, 3 x daily, 30 days -> 1.5 mg per brushing
fluorid = umrechnen(Fr(90) * umrechnen(1500, "ppm", "1") / (3 * 30), "g", "mg")
assert fluorid == Fr("1.5")
vec("umrechnen", 'umrechnen(90*umrechnen(1500,"ppm","1")/(3*30),"g","mg")', "Lehrbuch: Fluorid je Zähneputzen in mg",
    val(fluorid))
# Fe atom d = 2e-8 cm, sphere volume vs. 1 dm3: N = V / (pi/6 d^3)   (volume ratio)
v_cm3 = umrechnen(1, "dm3", "cm3")
assert v_cm3 == 1000
n_fe = float(v_cm3) / (math.pi / 6 * (2e-8) ** 3)
assert math.isclose(n_fe, 2.38732414637843e26, rel_tol=1e-12)
vec("umrechnen", 'umrechnen(1,"dm3","cm3")/(pi/6*(2*10^-8)^3)', "Lehrbuch: Anzahl Eisenatome (Volumenverhältnis)",
    {"value": n_fe, "tol": "rel 1e-11"})
m_fe = n_fe / 1e26
vec("gleitkomma", 'gleitkomma(umrechnen(1,"dm3","cm3")/(pi/6*(2*10^-8)^3))', "Lehrbuch: Größenordnung 10^26",
    {"label": "Mantisse m", "value": m_fe, "tol": "rel 1e-11"}, val(26, ABS0, label="Exponent p"))
# CO2 d = 0.26 nm, how many fit on 1 cm
n_co2 = umrechnen(1, "cm", "nm") / Fr("0.26")
assert math.isclose(fl(n_co2), 3.8461538461538464e7, rel_tol=1e-12)
vec("umrechnen", 'umrechnen(1,"cm","nm")/0.26', "Lehrbuch: Anzahl CO2-Moleküle auf 1 cm", val(n_co2))
m_co2, p_co2 = gleitkomma(n_co2)
vec("gleitkomma", 'gleitkomma(umrechnen(1,"cm","nm")/0.26)', "Lehrbuch: normierte Gleitkommadarstellung",
    val(m_co2, label="Mantisse m"), val(p_co2, ABS0, label="Exponent p"))

# =====================================================================================
# mmol/L <-> mg/dL (cholesterol M = 386 g/mol)
# c[mg/dL] = c[mmol/L] * M / 10 ;  c[mmol/L] = c[mg/dL] * 10 / M
# derived from the unit definitions: 1 mmol = M mg, 1 L = 10 dL
# =====================================================================================
def mmol_zu_mg(c, mm) -> Fr:
    mg_pro_l = Fr(c) * Fr(mm)                       # mmol/L * (mg/mmol) = mg/L
    return mg_pro_l * umrechnen(1, "mg/L", "mg/dl")


def mg_zu_mmol(c, mm) -> Fr:
    mg_pro_l = Fr(c) * umrechnen(1, "mg/dl", "mg/L")
    return mg_pro_l / Fr(mm)


assert mmol_zu_mg(5, 386) == 193 and mmol_zu_mg(1, 386) == Fr("38.6")
assert math.isclose(fl(mg_zu_mmol(200, 386)), 5.181347150259067, rel_tol=1e-15)
for ct, c, mt, mm, src in [("5", 5, "386", 386, "Lehrbuch: 5 mmol/L Cholesterin = 193 mg/dL"),
                           ("1", 1, "386", 386, "Lehrbuch: Umrechnungsfaktor 38,6"),
                           ("5.2", "5.2", "386", 386, "Lehrbuch: Cholesterin 5,2 mmol/L"),
                           ("5.5", "5.5", "180.16", "180.16", "edge: Glukose M = 180,16 g/mol"),
                           ("0", 0, "386", 386, "edge: Konzentration 0")]:
    vec("mmolzumg", f"mmolzumg({ct},{mt})", src, val(mmol_zu_mg(c, mm)))
vec("mmolzumg", "mmolzumg(mgzummol(200,386),386)", "Lehrbuch: hin und zurück", val(200, "rel 1e-11"))
vec("mmolzumg", "mmolzumg(c,386)", "Lehrbuch: Umrechnungsformel mg/dL = 38,6 · c",
    {"equals": "38.6*c", "at": {"c": 2.5}, "tol": "rel 1e-12"})
vec("mmolzumg", "mmolzumg(c,m)", "Lehrbuch: allgemeine Umrechnungsformel c · M / 10",
    {"equals": "c*m/10", "at": {"c": 2.5, "m": 180.16}, "tol": "rel 1e-12"})
vec("mmolzumg", "mmolzumg(5,0)", "edge: molare Masse 0", {"startswith": "Fehler"})
vec("mmolzumg", "mmolzumg(5,-386)", "edge: negative molare Masse", {"startswith": "Fehler"})
vec("mmolzumg", "mmolzumg(-1,386)", "edge: negative Konzentration", {"startswith": "Fehler"})
for ct, c, mt, mm, src in [("200", 200, "386", 386, "Lehrbuch: 200 mg/dL Cholesterin = 5,18 mmol/L"),
                           ("193", 193, "386", 386, "Lehrbuch: 193 mg/dL = 5 mmol/L"),
                           ("1", 1, "386", 386, "Lehrbuch: Umrechnungsfaktor 1/38,6"),
                           ("99", 99, "180.16", "180.16", "edge: Glukose M = 180,16 g/mol"),
                           ("0", 0, "386", 386, "edge: Konzentration 0")]:
    vec("mgzummol", f"mgzummol({ct},{mt})", src, val(mg_zu_mmol(c, mm)))
vec("mgzummol", "mgzummol(mmolzumg(5,386),386)", "Lehrbuch: hin und zurück", val(5, "rel 1e-11"))
vec("mgzummol", "mgzummol(c,386)", "Lehrbuch: Umrechnungsformel mmol/L = c / 38,6",
    {"equals": "c/38.6", "at": {"c": 200}, "tol": "rel 1e-12"})
vec("mgzummol", "mgzummol(c,m)", "Lehrbuch: allgemeine Umrechnungsformel c · 10 / M",
    {"equals": "10*c/m", "at": {"c": 99.0, "m": 180.16}, "tol": "rel 1e-12"})
vec("mgzummol", "mgzummol(200,0)", "edge: molare Masse 0 (Division durch 0)", {"startswith": "Fehler"})
vec("mgzummol", "mgzummol(200,-1)", "edge: negative molare Masse", {"startswith": "Fehler"})
vec("mgzummol", "mgzummol(-200,386)", "edge: negative Konzentration", {"startswith": "Fehler"})

# =====================================================================================
# Ratios: proportion a : b = c : d  (a*d = b*c), teilen, massstab
# =====================================================================================
def proportion(a, b, c, d) -> dict:
    """Exactly one argument is None (the unknown)."""
    if a is None:
        a = Fr(b) * Fr(c) / Fr(d)
    elif b is None:
        b = Fr(a) * Fr(d) / Fr(c)
    elif c is None:
        c = Fr(a) * Fr(d) / Fr(b)
    else:
        d = Fr(b) * Fr(c) / Fr(a)
    a, b, c, d = Fr(a), Fr(b), Fr(c), Fr(d)
    assert a * d == b * c and a / b == c / d
    return {"a": a, "b": b, "c": c, "d": d, "Quotient a/b": a / b}


def prop_vec(args, source):
    text = ",".join("x" if v is None else str(v) for v in args)
    res = proportion(*args)
    vec("proportion", f"proportion({text})", source, *[val(v, label=k) for k, v in res.items()])
    return res


assert prop_vec((1, 4, 5, None), "Lehrbuch: Verdünnung 1 : 4, 5 mL Stammlösung (d gesucht)")["d"] == 20
assert prop_vec((None, 4, 5, 20), "Lehrbuch: a : b = 1 : 4 (a gesucht)")["a"] == 1
assert prop_vec((1, None, 5, 20), "Lehrbuch: a : b = 1 : 4 (b gesucht)")["b"] == 4
assert prop_vec((1, 4, None, 20), "Lehrbuch: a : b = 1 : 4 (c gesucht)")["c"] == 5
assert prop_vec((1, 4, None, 10), "Lehrbuch: Maßstab 1 : 4: Plan zu 10 in Wirklichkeit")["c"] == Fr("2.5")
assert prop_vec((1, 4, None, 1), "Lehrbuch: das Verhältnis 1 : 4 als Quotient 0,25")["Quotient a/b"] == Fr("0.25")
prop_vec((4, 9, 8, None), "Lehrbuch: fortlaufende Proportion b : c = 4 : 9 mit b = 8")
prop_vec((1, 3, None, 10), "edge: Ergebnis ist kein ganzer Wert (10/3)")
prop_vec((None, "2.5", "7.5", 3), "edge: Dezimalzahlen")
prop_vec((6, None, 9, 12), "Lehrbuch: Strahlensatz: 6 : x = 9 : 12")
prop_vec((-2, 4, None, 6), "edge: negatives Glied")
prop_vec((0, 4, None, 20), "edge: a = 0 ergibt c = 0")
# golden ratio: whole : longer = longer : shorter, t = (1+sqrt 5)/2
T_GOLD = (1 + math.sqrt(5)) / 2
assert math.isclose((T_GOLD + 1) / T_GOLD, T_GOLD / 1, rel_tol=1e-15)
vec("proportion", "proportion((1+sqrt(5))/2+1,(1+sqrt(5))/2,(1+sqrt(5))/2,x)",
    "Lehrbuch: goldener Schnitt (a+b) : a = a : b mit a = (1+√5)/2 ergibt b = 1",
    {"label": "d", "value": 1.0, "tol": "rel 1e-12"}, {"label": "Quotient a/b", "value": T_GOLD, "tol": "rel 1e-12"})
for call, why in [("proportion(1,4,5,20)", "kein x"), ("proportion(x,4,x,20)", "zwei x"),
                  ("proportion(1,0,5,x)", "b = 0"), ("proportion(2,3,x,0)", "d = 0"), ("proportion(x,0,5,20)", "b = 0"),
                  ("proportion(0,4,5,x)", "a = 0, d gesucht: keine Lösung"), ("proportion(0,x,5,20)", "a = 0, b gesucht"),
                  ("proportion(3,x,0,20)", "c = 0, b gesucht: Division durch 0"), ("proportion(3,4,0,x)", "c = 0, d gesucht"),
                  ("proportion(3,x,5,0)", "d = 0, b gesucht")]:
    vec("proportion", call, f"edge: {why}", {"startswith": "Fehler"})


def teilen(g, v) -> list[Fr]:
    s = sum(Fr(x) for x in v)
    return [Fr(g) * Fr(x) / s for x in v]


assert teilen(10, [1, 4]) == [2, 8] and teilen(20, [1, 4]) == [4, 16] and teilen(28, [1, 4, 9]) == [2, 8, 18]
assert teilen(100, [1, 4]) == [20, 80]
for gt, g, v, src in [("100", 100, [1, 4], "CATALOG-Beispiel; Verhältnis 1 : 4"),
                      ("10", 10, [1, 4], "Lehrbuch: Strecke der Länge 10 im Verhältnis 1 : 4"),
                      ("20", 20, [1, 4], "Lehrbuch: Mischungsrechnung: Zement : Sand = 1 : 4 bei 20 Teilen"),
                      ("28", 28, [1, 4, 9], "Lehrbuch: fortlaufende Proportion a : b : c = 1 : 4 : 9"),
                      ("100", 100, [1, 2], "edge: Ergebnis mit Dritteln"),
                      ("2.5", "2.5", [1, 4], "edge: Gesamtmenge als Dezimalzahl"),
                      ("7", 7, [3], "edge: nur ein Teil"),
                      ("60", 60, [0, 1, 2], "edge: ein Anteil 0"),
                      ("1", 1, ["0.5", "1.5"], "edge: Verhältniszahlen als Dezimalzahlen")]:
    vec("teilen", f"teilen({gt},{calc_list(v)})", src, lst(teilen(g, v)))
vec("teilen", "sum(teilen(123.4,{2,3,7}))", "edge: die Teile ergeben zusammen wieder g", val(Fr("123.4"), "rel 1e-12"))
gold = [T_GOLD / (T_GOLD + 1), 1 / (T_GOLD + 1)]
assert math.isclose(gold[0], 0.6180339887498949, rel_tol=1e-14) and math.isclose(gold[1], 0.38196601125010515, rel_tol=1e-14)
vec("teilen", "teilen(1,{(1+sqrt(5))/2,1})", "Lehrbuch: goldener Schnitt, Anteile 61,8 % und 38,2 %",
    {"list": gold, "tol": "rel 1e-12"})
vec("teilen", "teilen(100,{0,0})", "edge: Summe der Verhältniszahlen 0", {"startswith": "Fehler"})
vec("teilen", "teilen(100,{1,-4})", "edge: negative Verhältniszahl", {"startswith": "Fehler"})
vec("teilen", "teilen(100,{})", "edge: leere Liste", {"startswith": "Fehler"})


def massstab(pl, m, wi) -> dict:
    if pl is None:
        pl = Fr(wi) / Fr(m)
    elif m is None:
        m = Fr(wi) / Fr(pl)
    else:
        wi = Fr(pl) * Fr(m)
    assert Fr(pl) * Fr(m) == Fr(wi)
    return {"Länge im Plan": Fr(pl), "Maßstabszahl m": Fr(m), "Wirklichkeit": Fr(wi)}


def mass_vec(args, source):
    text = ",".join("x" if v is None else str(v) for v in args)
    res = massstab(*args)
    vec("massstab", f"massstab({text})", source, *[val(v, label=k) for k, v in res.items()])
    return res


assert mass_vec((3, 4, None), "Lehrbuch: Maßstab 1 : 4: Plan 3 ergibt Wirklichkeit 12")["Wirklichkeit"] == 12
assert mass_vec((None, 4, 10), "Lehrbuch: Maßstab 1 : 4: Wirklichkeit 10 ergibt Plan 2,5")["Länge im Plan"] == Fr("2.5")
assert mass_vec((3, None, 12), "Lehrbuch: Maßstab: Maßstabszahl aus Plan und Wirklichkeit")["Maßstabszahl m"] == 4
mass_vec((3, 25000, None), "edge: Landkarte 1 : 25000, 3 cm im Plan")
mass_vec((None, 50000, 1200), "edge: Landkarte 1 : 50000, Plan ist kein ganzer Wert")
mass_vec(("4.2", None, 105), "edge: Dezimalzahlen")
mass_vec((5, "0.1", None), "edge: Vergrößerung 10 : 1 (m = 0,1)")
for call, why in [("massstab(3,4,12)", "kein x"), ("massstab(x,x,12)", "zwei x"), ("massstab(0,4,x)", "Länge 0"),
                  ("massstab(3,x,0)", "Wirklichkeit 0"), ("massstab(x,0,12)", "Maßstabszahl 0 (Division durch 0)"),
                  ("massstab(-3,x,12)", "negative Länge"), ("massstab(0,x,12)", "Plan 0 (Division durch 0)")]:
    vec("massstab", call, f"edge: {why}", {"startswith": "Fehler"})

# =====================================================================================
# Dilution: F = V_after / V_before ; c_after = c_before / F ; several steps: F = F1*F2*...
# =====================================================================================
def verduennung(c0, v0, v1) -> dict:
    f = Fr(v1) / Fr(v0)
    return {"Faktor F": f, "Konz. nachher": Fr(c0) / f, "Lösungsmittel": Fr(v1) - Fr(v0)}


def verd_vec(c0, v0, v1, source):
    res = verduennung(c0, v0, v1)
    vec("verduennung", f"verduennung({c0},{v0},{v1})", source, *[val(v, label=k) for k, v in res.items()])
    return res


b4a = verd_vec(2, "0.025", 10, "Lehrbuch: 25 µL auf 10 mL, 2 mg/mL")
assert b4a["Faktor F"] == 400 and b4a["Konz. nachher"] == Fr("0.005")              # 1 : 400 ; 0,005 mg/mL = 5 mg/L
b4b = verd_vec(5, "0.5", 5, "Lehrbuch: 500 µL auf 5 mL, 5 mg/L")
assert b4b["Faktor F"] == 10 and b4b["Konz. nachher"] == Fr("0.5")                 # 1 : 10 ; 0,5 mg/L
f33 = verd_vec(10, 2, 50, "Lehrbuch: Verdünnungsfaktor: 2 mL auf 50 mL")
assert f33["Faktor F"] == 25 and f33["Konz. nachher"] == Fr("0.4")
f31 = verd_vec(1, 5, 20, "Lehrbuch: Verdünnung 1 : 4: 5 mL Stammlösung auf 20 mL")
assert f31["Faktor F"] == 4 and f31["Lösungsmittel"] == 15
u132 = verd_vec(30, 5, 125, "Lehrbuch: Serum 30 mg/mL, 5 µL 1 : 25 verdünnt ergibt 1,2 mg/mL")
assert u132["Faktor F"] == 25 and u132["Konz. nachher"] == Fr("1.2") == Fr("0.003") / Fr("2.5") * 1000
f34 = verd_vec(8, 1, 4, "Lehrbuch: Stammlösung und Lösungsmittel im Verhältnis 1 : (F − 1)")
assert f34["Lösungsmittel"] == f34["Faktor F"] - 1 == 3
verd_vec(2, 1, 3, "edge: Konzentration mit Dritteln")
verd_vec(7, 4, 4, "edge: F = 1 (keine Verdünnung)")
verd_vec(0, 1, 10, "edge: Konzentration 0")
vec("verduennung", 'verduennung(2,umrechnen(25,"µL","mL"),10)', "Lehrbuch: Volumen mit umrechnen in mL",
    *[val(v, label=k) for k, v in b4a.items()])
for call, why in [("verduennung(2,10,5)", "V1 kleiner als V0"), ("verduennung(2,0,5)", "V0 = 0 (Division durch 0)"),
                  ("verduennung(2,-1,5)", "V0 negativ"), ("verduennung(-2,1,5)", "negative Konzentration")]:
    vec("verduennung", call, f"edge: {why}", {"startswith": "Fehler"})


def verdkette(c0, factors) -> dict:
    f = Fr(1)
    konz = []
    for x in factors:
        f *= Fr(x)
        konz.append(Fr(c0) / f)
    return {"F": f, "ende": konz[-1], "schritte": konz}


def kette_vec(c0, factors, source):
    res = verdkette(c0, factors)
    call = f"verdkette({c0},{calc_list(factors)})"
    vec("verdkette", call, source, val(res["F"], label="Gesamtfaktor F"), val(res["ende"], label="Konz. am Ende"))
    # the row "Konz. je Schritt" is a string (CONVENTIONS: no list inside a table); it is read back with expr().
    # string() shows 6 significant digits, hence the tolerance.
    vec("verdkette", f"expr({call}[3,2])", source + " - Konzentration nach jedem Schritt (Text der 3. Zeile)",
        {"list": [fl(x) for x in res["schritte"]], "tol": "rel 1e-5"})
    return res


b4 = kette_vec(2, [400, 10], "Lehrbuch: F = 400 · 10, Lösung A 2 mg/mL")
assert b4["F"] == 4000 and b4["schritte"] == [Fr("0.005"), Fr("0.0005")]           # 5 mg/L and 0,5 mg/L
kette_vec(2, [400], "Lehrbuch: nur der erste Schritt")
kette_vec(1000, [10, 10, 10], "edge: Verdünnungsreihe 1 : 10 dreimal")
kette_vec(1, [3, 3], "edge: Konzentrationen mit Dritteln")
kette_vec("2.5", ["2.5", 4], "edge: Dezimalzahlen")
kette_vec(2, [1, 1], "edge: Faktoren 1 (keine Verdünnung)")
vec("verdkette", 'umrechnen(verdkette(2,{400,10})[2,2],"mg/mL","mg/L")', "Lehrbuch: Lösung C in mg/L",
    val(umrechnen(b4["ende"], "mg/mL", "mg/L")))
assert umrechnen(b4["ende"], "mg/mL", "mg/L") == Fr("0.5")
for call, why in [("verdkette(2,{})", "leere Liste"), ("verdkette(2,{10,0.5})", "Faktor kleiner als 1"),
                  ("verdkette(2,{0,10})", "Faktor 0 (Division durch 0)"), ("verdkette(-2,{10})", "negative Konzentration")]:
    vec("verdkette", call, f"edge: {why}", {"startswith": "Fehler"})


# =====================================================================================
# Mixing: c = (c1 V1 + c2 V2)/(V1 + V2); mixing cross V1 : V2 = (c2 - cz) : (cz - c1)
# =====================================================================================
def mischung(c1, v1, c2, v2) -> dict:
    s = Fr(v1) + Fr(v2)
    return {"Gesamtmenge": s, "Konzentration": (Fr(c1) * Fr(v1) + Fr(c2) * Fr(v2)) / s}


def misch_vec(c1, v1, c2, v2, source):
    res = mischung(c1, v1, c2, v2)
    vec("mischung", f"mischung({c1},{v1},{c2},{v2})", source, *[val(v, label=k) for k, v in res.items()])
    return res


m1 = misch_vec(100, 1, 0, 4, "Lehrbuch: Mischungsrechnung: 1 Teil Zement + 4 Teile Sand = 5 Teile, Zementanteil 20 %")
assert m1 == {"Gesamtmenge": 5, "Konzentration": 20}
m2 = misch_vec(40, 2, 10, 3, "eigenes Beispiel: 2 L mit 40 % und 3 L mit 10 %")
assert m2 == {"Gesamtmenge": 5, "Konzentration": 22}
misch_vec("0.9", 200, "0.1", 300, "edge: Dezimalzahlen")
misch_vec(1, 1, 2, 2, "edge: Ergebnis mit Dritteln")
misch_vec(40, 0, 10, 3, "edge: Menge 0 der ersten Lösung")
misch_vec(15, 2, 15, 7, "edge: gleiche Konzentrationen")
for call, why in [("mischung(40,0,10,0)", "Gesamtmenge 0 (Division durch 0)"), ("mischung(40,-1,10,3)", "negative Menge"),
                  ("mischung(40,1,10,-3)", "negative Menge")]:
    vec("mischung", call, f"edge: {why}", {"startswith": "Fehler"})


def mischkreuz(c1, c2, cz) -> dict:
    c1, c2, cz = Fr(c1), Fr(c2), Fr(cz)
    t1, t2 = abs(c2 - cz), abs(cz - c1)
    res = {"Teile Lösung 1": t1, "Teile Lösung 2": t2, "Anteil Lösung 1": t1 / (t1 + t2), "Anteil Lösung 2": t2 / (t1 + t2)}
    # the mixture of t1 parts of solution 1 and t2 parts of solution 2 really has the concentration cz
    assert mischung(c1, t1, c2, t2)["Konzentration"] == cz
    return res


def kreuz_vec(c1, c2, cz, source):
    res = mischkreuz(c1, c2, cz)
    vec("mischkreuz", f"mischkreuz({c1},{c2},{cz})", source, *[val(v, label=k) for k, v in res.items()])
    return res


k1 = kreuz_vec(40, 10, 22, "eigenes Beispiel: 40 % und 10 % auf 22 % (Gegenprobe zu mischung(40,2,10,3))")
assert k1["Teile Lösung 1"] == 12 and k1["Teile Lösung 2"] == 18 and k1["Anteil Lösung 1"] == Fr(2, 5)
k2 = kreuz_vec(100, 0, 20, "Lehrbuch: Mischungsrechnung: Zement (100 %) und Sand (0 %) im Verhältnis 1 : 4")
assert k2["Teile Lösung 1"] * 4 == k2["Teile Lösung 2"]
kreuz_vec(96, 40, 70, "edge: Alkohol 96 % und 40 % auf 70 %")
kreuz_vec(10, 40, 22, "edge: c1 kleiner als c2")
kreuz_vec("0.9", "0.1", "0.42", "edge: Dezimalzahlen")
kreuz_vec(40, 10, 40, "edge: Ziel gleich c1 (nur Lösung 1)")
kreuz_vec(40, 10, 10, "edge: Ziel gleich c2 (nur Lösung 2)")
vec("mischkreuz", "mischung(40,mischkreuz(40,10,22)[1,2],10,mischkreuz(40,10,22)[2,2])",
    "Gegenprobe: die Teile des Mischungskreuzes ergeben mit mischung die Zielkonzentration",
    val(22, label="Konzentration"), val(30, label="Gesamtmenge"))
for call, why in [("mischkreuz(40,10,50)", "Ziel größer als beide"), ("mischkreuz(40,10,5)", "Ziel kleiner als beide"),
                  ("mischkreuz(40,40,40)", "c1 = c2 (Division durch 0)")]:
    vec("mischkreuz", call, f"edge: {why}", {"startswith": "Fehler"})

# =====================================================================================
if __name__ == "__main__":
    out = Path(__file__).with_name("p01_mengen_einheiten.json")
    out.write_text("[\n" + ",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VECTORS) + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    for name in sorted(counts):
        print(f"  {name}: {counts[name]}")
