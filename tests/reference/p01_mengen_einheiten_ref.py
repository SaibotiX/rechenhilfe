"""Independent reference implementation of package p01 (mengen-einheiten) and generator of
tests/vectors/p01_mengen_einheiten.verify.json.

Written from the usual textbook definitions only (sets, number sets, SI prefixes, numbers,
quantities and units, ratios, dilution and mixing) and from the semantics in CATALOG.md,
independently of the expected-value script tests/vectors/p01_mengen_einheiten_expected.py.

Exact arithmetic: fractions.Fraction for every rational quantity, sympy only for the
classification of irrational / complex numbers (zahlenmenge) and for gleitkomma of exact
irrational input.

Run:  .venv/bin/python tests/reference/p01_mengen_einheiten_ref.py
      (writes tests/vectors/p01_mengen_einheiten.verify.json; fixed random seed)
"""
from __future__ import annotations

import json
import random
from fractions import Fraction as Fr
from pathlib import Path

import sympy as sp

ERR = "Fehler"          # every invalid input -> a string that starts with "Fehler"
SEED = 20261202

# =====================================================================================
# Sets.  A set is given as a list; equality of elements is mathematical equality.
# =====================================================================================


def _eq(a, b) -> bool:
    try:
        return sp.simplify(sp.sympify(a) - sp.sympify(b)) == 0
    except (TypeError, ValueError):
        return a == b


def istelement(e, M) -> bool:
    """e ∈ M"""
    return any(_eq(e, m) for m in M)


def _as_set(seq) -> list:
    """remove duplicates, keep the order of the first occurrence"""
    out: list = []
    for v in seq:
        if not istelement(v, out):
            out.append(v)
    return out


def schnittmenge(A, B) -> list:
    """A ∩ B (order of A, no duplicates)"""
    return _as_set([a for a in A if istelement(a, B)])


def vereinigung(A, B) -> list:
    """A ∪ B (elements of A first, then the new ones of B; no duplicates)"""
    return _as_set(list(A) + list(B))


def differenzmenge(A, B) -> list:
    """A \\ B (order of A, no duplicates)"""
    return _as_set([a for a in A if not istelement(a, B)])


def teilmenge(A, B) -> dict:
    """A ⊆ B, A ⊂ B (echt: A ⊆ B and A ≠ B), A = B"""
    sub = all(istelement(a, B) for a in A)
    sup = all(istelement(b, A) for b in B)
    return {"A Teilmenge B": sub, "echte Teilmenge": sub and not sup, "A gleich B": sub and sup}


def zahlenmenge(z) -> str:
    """smallest of N = {0,1,2,...} ⊂ Z ⊂ Q ⊂ R ⊂ C containing z (N contains 0).
    z: a calculator/sympy text; a decimal literal is taken exactly as typed (terminating decimal = rational)."""
    v = sp.nsimplify(z, rational=True) if isinstance(z, str) and "." in z else sp.sympify(
        str(z).replace("@i", "I").replace("pi", "pi"))
    v = sp.simplify(v)
    if v.is_real is False or (v.is_real is None and sp.im(v) != 0):
        return "C"
    if v.is_integer:
        return "N" if v >= 0 else "Z"
    if v.is_rational:
        return "Q"
    return "R"


# =====================================================================================
# SI prefixes (Vorsilben) — symbol, name, power of ten
# =====================================================================================

PREFIXES = [("T", "Tera", 12), ("G", "Giga", 9), ("M", "Mega", 6), ("k", "Kilo", 3),
            ("h", "Hekto", 2), ("da", "Deka", 1), ("d", "Dezi", -1), ("c", "Zenti", -2),
            ("m", "Milli", -3), ("μ", "Mikro", -6), ("n", "Nano", -9), ("p", "Pico", -12)]
_PREFIX_EXP = {s: e for s, _, e in PREFIXES}
_PREFIX_EXP.update({"": 0, "1": 0, "µ": -6, "u": -6})     # catalog: "" = none, also "1"; µ also "u"


def vorsilbe(w, von: str, nach: str):
    if not isinstance(von, str) or not isinstance(nach, str):
        return ERR
    if von not in _PREFIX_EXP or nach not in _PREFIX_EXP:
        return ERR
    return Fr(w) * Fr(10) ** (_PREFIX_EXP[von] - _PREFIX_EXP[nach])


def vorsilben() -> list:
    return [(s, n, Fr(10) ** e) for s, n, e in PREFIXES]


# =====================================================================================
# Normalised floating-point form (Gleitkommadarstellung) x = ±m·10^p, 1 <= m < 10
# =====================================================================================


def gleitkomma(z):
    """-> (m, p) with z = m*10^p, 1 <= |m| < 10; z = 0 -> (0, 0).  z: number or sympy text."""
    v = sp.nsimplify(z, rational=True) if isinstance(z, str) and "." in z else sp.sympify(z)
    if not v.is_real:
        return ERR
    if v == 0:
        return (sp.Integer(0), 0)
    a = abs(v)
    p = int(sp.floor(sp.log(a, 10)))
    # exact correction (floating log may be off by one at powers of ten)
    while a / sp.Integer(10) ** p >= 10:
        p += 1
    while a / sp.Integer(10) ** p < 1:
        p -= 1
    return (sp.nsimplify(v / sp.Integer(10) ** p), p)


# =====================================================================================
# Number names (Zahlennamen): long scale N-illion = 10^(6N), N-illiarde = 10^(6N+3);
#                               short scale N-illion = 10^(3(N+1)).   (Latin numeral prefixes)
# =====================================================================================

_SMALL = {1: "M", 2: "B", 3: "Tr", 4: "Quadr", 5: "Quint", 6: "Sext", 7: "Sept", 8: "Okt", 9: "Non"}
_UNITS = ["", "Un", "Do", "Tre", "Quattuor", "Quin", "Sex", "Septen", "Okto", "Novem"]
_TENS = {1: "dez", 2: "vigint", 3: "trigint"}


def _latin(n: int) -> str:
    if n < 10:
        return _SMALL[n]
    t, u = divmod(n, 10)
    s = _UNITS[u] + _TENS[t]
    return s[0].upper() + s[1:]


def zahlenname(p):
    """-> (name lange Skala, name kurze Skala); p = 0, 3, ..., 99 (the usual table goes to 10^99)."""
    if not isinstance(p, (int, Fr)) or Fr(p).denominator != 1:
        return ERR
    p = int(p)
    if p < 0 or p > 99 or p % 3:
        return ERR
    if p == 0:
        return ("Eins", "Eins")
    if p == 3:
        return ("Tausend", "Tausend")
    n, r = divmod(p, 6)
    lang = _latin(n) + ("illion" if r == 0 else "illiarde")
    kurz = _latin(p // 3 - 1) + "illion"
    return (lang, kurz)


# =====================================================================================
# Units (prefixes, pseudo units, area and volume units)
# dimension = (length, mass, time, amount) exponents; factor to the base unit (m, g, s, mol)
# =====================================================================================

L1, A2, V3, MA, TM, AM, D0 = (1, 0, 0, 0), (2, 0, 0, 0), (3, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), \
    (0, 0, 0, 1), (0, 0, 0, 0)
UNITS = {
    "km": (Fr(1000), L1), "m": (Fr(1), L1), "dm": (Fr(1, 10), L1), "cm": (Fr(1, 100), L1),
    "mm": (Fr(1, 1000), L1), "µm": (Fr(1, 10**6), L1), "nm": (Fr(1, 10**9), L1),
    "km2": (Fr(10**6), A2), "ha": (Fr(10**4), A2), "a": (Fr(100), A2), "m2": (Fr(1), A2),
    "dm2": (Fr(1, 100), A2), "cm2": (Fr(1, 10**4), A2), "mm2": (Fr(1, 10**6), A2),
    "m3": (Fr(1), V3), "dm3": (Fr(1, 10**3), V3), "cm3": (Fr(1, 10**6), V3), "mm3": (Fr(1, 10**9), V3),
    "hl": (Fr(1, 10), V3), "l": (Fr(1, 10**3), V3), "dl": (Fr(1, 10**4), V3), "cl": (Fr(1, 10**5), V3),
    "ml": (Fr(1, 10**6), V3), "µl": (Fr(1, 10**9), V3), "nl": (Fr(1, 10**12), V3),
    "t": (Fr(10**6), MA), "kg": (Fr(1000), MA), "dag": (Fr(10), MA), "g": (Fr(1), MA),
    "mg": (Fr(1, 1000), MA), "µg": (Fr(1, 10**6), MA), "ng": (Fr(1, 10**9), MA),
    "d": (Fr(86400), TM), "h": (Fr(3600), TM), "min": (Fr(60), TM), "s": (Fr(1), TM), "ms": (Fr(1, 1000), TM),
    "mol": (Fr(1), AM), "mmol": (Fr(1, 1000), AM), "µmol": (Fr(1, 10**6), AM),
    "1": (Fr(1), D0), "%": (Fr(1, 100), D0), "promille": (Fr(1, 1000), D0),
    "ppm": (Fr(1, 10**6), D0), "ppb": (Fr(1, 10**9), D0),
}
ALIASES = {"L": "l", "mL": "ml", "µL": "µl", "nL": "nl", "uL": "µl", "ul": "µl", "μL": "µl", "μl": "µl",
           "um": "µm", "μm": "µm", "ug": "µg", "μg": "µg", "umol": "µmol", "μmol": "µmol",
           "m²": "m2", "cm²": "cm2", "m³": "m3", "cm³": "cm3", "dm³": "dm3"}


def _unit(u: str):
    u = ALIASES.get(u, u)
    return UNITS.get(u)


def _compound(text):
    if not isinstance(text, str):
        return None
    t = text.replace(" ", "").replace("^", "").replace("²", "2").replace("³", "3")
    num, sep, den = t.partition("/")
    a = _unit(num)
    b = _unit(den) if sep else (Fr(1), D0)
    if a is None or b is None:
        return None
    return a[0] / b[0], tuple(x - y for x, y in zip(a[1], b[1]))


def umrechnen(w, von, nach):
    a, b = _compound(von), _compound(nach)
    if a is None or b is None or a[1] != b[1]:
        return ERR
    return Fr(w) * a[0] / b[0]


# =====================================================================================
# mmol/L <-> mg/dL :  1 mmol = M mg, 1 L = 10 dL
# =====================================================================================


def mmolzumg(c, M):
    if Fr(M) <= 0 or Fr(c) < 0:
        return ERR
    return Fr(c) * Fr(M) / 10          # mg/dL


def mgzummol(c, M):
    if Fr(M) <= 0 or Fr(c) < 0:
        return ERR
    return Fr(c) * 10 / Fr(M)          # mmol/L


# =====================================================================================
# Ratios (Verhältnisse)
# =====================================================================================


def proportion(a, b, c, d):
    """a : b = c : d  <=>  a*d = b*c, exactly one argument is None (= x).  All four ratios must be
    defined (b, d ≠ 0) and the unknown must be determined uniquely."""
    vals = [a, b, c, d]
    if sum(v is None for v in vals) != 1:
        return ERR
    k = vals.index(None)
    a, b, c, d = (None if v is None else Fr(v) for v in vals)
    if k == 0:                         # a = b*c/d
        if d == 0 or b == 0:
            return ERR
        a = b * c / d
    elif k == 1:                       # b = a*d/c
        if c == 0 or d == 0 or a == 0:
            return ERR
        b = a * d / c
    elif k == 2:                       # c = a*d/b
        if b == 0 or d == 0:
            return ERR
        c = a * d / b
    else:                              # d = b*c/a
        if a == 0 or b == 0 or c == 0:
            return ERR
        d = b * c / a
    return {"a": a, "b": b, "c": c, "d": d, "Quotient a/b": a / b}


def teilen(g, v):
    """split g in the ratio v1 : v2 : ... -> parts g*v_i/sum(v)"""
    if not isinstance(v, (list, tuple)) or len(v) == 0:
        return ERR
    v = [Fr(x) for x in v]
    if any(x < 0 for x in v) or sum(v) == 0:
        return ERR
    s = sum(v)
    return [Fr(g) * x / s for x in v]


def massstab(pl, m, wi):
    """Maßstab 1 : m  ->  Länge im Plan : Länge in Wirklichkeit = 1 : m  ->  wi = pl*m"""
    vals = [pl, m, wi]
    if sum(v is None for v in vals) != 1:
        return ERR
    if any(v is not None and Fr(v) <= 0 for v in vals):
        return ERR
    if pl is None:
        pl = Fr(wi) / Fr(m)
    elif m is None:
        m = Fr(wi) / Fr(pl)
    else:
        wi = Fr(pl) * Fr(m)
    return {"Länge im Plan": Fr(pl), "Maßstabszahl m": Fr(m), "Wirklichkeit": Fr(wi)}


# =====================================================================================
# Dilution: F = V_after / V_before (F >= 1), c_after = c_before / F,
#   stock solution : solvent = 1 : (F-1)  ->  solvent = V_after - V_before;
#   several steps: F = F1*F2*...
# =====================================================================================


def verduennung(c0, v0, v1):
    c0, v0, v1 = Fr(c0), Fr(v0), Fr(v1)
    if v0 <= 0 or v1 < v0 or c0 < 0:
        return ERR
    F = v1 / v0
    return {"Faktor F": F, "Konz. nachher": c0 / F, "Lösungsmittel": v1 - v0}


def verdkette(c0, fl):
    if not isinstance(fl, (list, tuple)) or len(fl) == 0:
        return ERR
    c0 = Fr(c0)
    fl = [Fr(f) for f in fl]
    if c0 < 0 or any(f < 1 for f in fl):
        return ERR
    F, steps = Fr(1), []
    for f in fl:
        F *= f
        steps.append(c0 / F)
    return {"Gesamtfaktor F": F, "Konz. am Ende": steps[-1], "steps": steps}


def mischung(c1, v1, c2, v2):
    c1, v1, c2, v2 = map(Fr, (c1, v1, c2, v2))
    if v1 < 0 or v2 < 0 or v1 + v2 == 0:
        return ERR
    return {"Gesamtmenge": v1 + v2, "Konzentration": (c1 * v1 + c2 * v2) / (v1 + v2)}


def mischkreuz(c1, c2, cz):
    """v1 : v2 = (c2 - cz) : (cz - c1)  (from c1*v1 + c2*v2 = cz*(v1+v2))"""
    c1, c2, cz = map(Fr, (c1, c2, cz))
    if c1 == c2 or not (min(c1, c2) <= cz <= max(c1, c2)):
        return ERR
    t1, t2 = abs(c2 - cz), abs(cz - c1)
    return {"Teile Lösung 1": t1, "Teile Lösung 2": t2,
            "Anteil Lösung 1": t1 / (t1 + t2), "Anteil Lösung 2": t2 / (t1 + t2)}


# =====================================================================================
# vector generation
# =====================================================================================

VECTORS: list[dict] = []


def tol_for(v) -> str:
    return "abs 1e-14" if v == 0 else "rel 1e-11"


def num(v) -> float:
    return float(v)


def add(fn, call, source, checks):
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def calc_num(x) -> str:
    """Calculator text for a Python number; decimals are passed as strings already."""
    if isinstance(x, str):
        return x
    x = Fr(x)
    if x.denominator == 1:
        return str(x.numerator)
    return f"({x.numerator}/{x.denominator})"


def calc_list(xs) -> str:
    return "{" + ",".join(calc_num(x) for x in xs) + "}"


def value_check(v, label=None, tol=None):
    c = {"value": num(v), "tol": tol or tol_for(v)}
    if label is not None:
        c = {"label": label, **c}
    return c


def err_check():
    return [{"startswith": "Fehler"}]


def approx_guard(call: str, prefix: str) -> str:
    """In Approximate document mode an exact argument (sqrt(2), 1/3, pi) arrives as a rounded
    decimal; the only correct reaction is UNKLAR.  The guard accepts UNKLAR only in that mode."""
    return (f'when(getMode(5)=2 and left({call},7)="UNKLAR:","{prefix} (Approx-Modus)",{call})')


def gen_sets(rng: random.Random):
    # textbook set examples
    A, B = [1, 2, 3, 4, 5], [4, 5, 6, 7]
    book = [
        (A, B, "Lehrbuch"),
        ([2, 4, 6, 8], [1, 3, 5], "Lehrbuch"),
        (B, A, "Lehrbuch"),
        ([2, 4, 6, 8, 10], [2, 3, 5, 7], "Lehrbuch"),
    ]
    for a, b, src in book:
        add("schnittmenge", f"schnittmenge({calc_list(a)},{calc_list(b)})", src,
            [{"list": [num(v) for v in schnittmenge(a, b)], "tol": "abs 0"}])
        add("vereinigung", f"vereinigung({calc_list(a)},{calc_list(b)})", src,
            [{"list": [num(v) for v in vereinigung(a, b)], "tol": "abs 0"}])
        add("differenzmenge", f"differenzmenge({calc_list(a)},{calc_list(b)})", src,
            [{"list": [num(v) for v in differenzmenge(a, b)], "tol": "abs 0"}])
    # D \ (G ∪ P) = {1, 9}
    G, P, D = [2, 4, 6, 8, 10], [2, 3, 5, 7], list(range(1, 11))
    add("differenzmenge", f"differenzmenge({calc_list(D)},vereinigung({calc_list(G)},{calc_list(P)}))",
        "Lehrbuch",
        [{"list": [num(v) for v in differenzmenge(D, vereinigung(G, P))], "tol": "abs 0"}])
    add("vereinigung", f"dim(vereinigung({calc_list(G)},{calc_list(P)}))", "Lehrbuch",
        [{"value": len(vereinigung(G, P)), "tol": "abs 0"}])
    # istelement
    for e, M, src in [(3, A, "Lehrbuch"), (6, A, "Lehrbuch"),
                      (0, [1, 2, 3], "edge: 0 nicht in der Menge"), (-2, [-3, -2, -1], "edge: negative Zahl"),
                      (Fr(1, 2), ["0.5", 3], "edge: 1/2 = 0.5 (exakt gegen Dezimalzahl)"),
                      ("2.", [1, 2, 3], "edge: Dezimalzahl 2. gegen exakt 2"),
                      (Fr(3, 4), [Fr(1, 4), Fr(1, 2)], "edge: Bruch nicht enthalten")]:
        Mv = [Fr(m) if isinstance(m, str) else m for m in M]
        ev = Fr(e) if isinstance(e, str) else e
        add("istelement", f"istelement({calc_num(e)},{calc_list(M)})", src, [{"bool": istelement(ev, Mv)}])
    add("istelement", "istelement(sqrt(2),{1,sqrt(2),pi})", "edge: Wurzel als Element",
        [{"bool": istelement(sp.sqrt(2), [1, sp.sqrt(2), sp.pi])}])
    add("istelement", "istelement(pi,{3,3.14})", "edge: pi ist nicht 3.14",
        [{"bool": istelement(sp.pi, [3, Fr("3.14")])}])
    add("istelement", "istelement(b,{a,b,c})", "edge: Buchstaben als Elemente", [{"bool": True}])
    add("istelement", "istelement(d,{a,b,c})", "edge: Buchstabe nicht enthalten", [{"bool": False}])
    add("istelement", "istelement(3,{})", "edge: leere Menge", [{"bool": False}])
    add("istelement", "istelement(3,5)", "edge: Menge ist keine Liste", err_check())
    # teilmenge
    T = [2, 4]
    for a, b, src in [(T, A, "Lehrbuch"), (A, A, "Lehrbuch"),
                      (B, A, "Lehrbuch"),
                      ([2, 1], [1, 2], "edge: gleiche Menge, andere Reihenfolge"),
                      ([1, 2, 2], [1, 2], "edge: doppeltes Element"),
                      ([1, 2, 3], [1, 2], "edge: A größer als B")]:
        r = teilmenge(a, b)
        add("teilmenge", f"teilmenge({calc_list(a)},{calc_list(b)})", src,
            [{"label": k, "bool": v} for k, v in r.items()])
    for a, b, src in [("{}", "{1,2,3,4,5}", "Lehrbuch"),
                      ("{}", "{}", "edge: leere Menge ⊆ leere Menge")]:
        r = teilmenge([], [] if b == "{}" else A)
        add("teilmenge", f"teilmenge({a},{b})", src, [{"label": k, "bool": v} for k, v in r.items()])
    # symbols and edge cases
    add("schnittmenge", "schnittmenge({a,b,c},{b,c,d})", "edge: Buchstaben",
        [{"equals": "{b,c}", "at": {"b": 1.3, "c": 2.7}}])
    add("vereinigung", "vereinigung({a,b},{b,c})", "edge: Buchstaben",
        [{"equals": "{a,b,c}", "at": {"a": 0.7, "b": 1.3, "c": 2.7}}])
    add("differenzmenge", "differenzmenge({a,b,c},{b})", "edge: Buchstaben",
        [{"equals": "{a,c}", "at": {"a": 0.7, "c": 2.7}}])
    for fn, f in (("schnittmenge", schnittmenge), ("vereinigung", vereinigung), ("differenzmenge", differenzmenge)):
        for a, b, src in [([1, 1, 2, 2, 3], [2, 3, 3], "edge: doppelte Elemente"),
                          ([1, 2, 3], [1, 2, 3], "edge: gleiche Mengen"),
                          ([Fr(1, 2), "0.25", -3], ["0.5", Fr(1, 4), 3], "edge: Bruch/Dezimalzahl gemischt, negativ")]:
            av = [Fr(x) for x in a]
            bv = [Fr(x) for x in b]
            add(fn, f"{fn}({calc_list(a)},{calc_list(b)})", src,
                [{"list": [num(v) for v in f(av, bv)], "tol": "rel 1e-12"}])
        add(fn, f"{fn}({{}},{{1,2}})", "edge: A leer", [{"list": [num(v) for v in f([], [1, 2])], "tol": "abs 0"}])
        add(fn, f"{fn}({{1,2}},{{}})", "edge: B leer", [{"list": [num(v) for v in f([1, 2], [])], "tol": "abs 0"}])
    # random sets
    for i in range(6):
        a = [rng.randint(-5, 12) for _ in range(rng.randint(3, 7))]
        b = [rng.randint(-5, 12) for _ in range(rng.randint(2, 7))]
        src = f"zufällig (seed {SEED}, Mengen #{i + 1})"
        add("schnittmenge", f"schnittmenge({calc_list(a)},{calc_list(b)})", src,
            [{"list": [num(v) for v in schnittmenge(a, b)], "tol": "abs 0"}])
        add("vereinigung", f"vereinigung({calc_list(a)},{calc_list(b)})", src,
            [{"list": [num(v) for v in vereinigung(a, b)], "tol": "abs 0"}])
        add("differenzmenge", f"differenzmenge({calc_list(a)},{calc_list(b)})", src,
            [{"list": [num(v) for v in differenzmenge(a, b)], "tol": "abs 0"}])
        add("teilmenge", f"teilmenge({calc_list(a)},{calc_list(b)})", src,
            [{"label": k, "bool": v} for k, v in teilmenge(a, b).items()])
        e = rng.randint(-5, 12)
        add("istelement", f"istelement({e},{calc_list(a)})", src, [{"bool": istelement(e, a)}])
        sub = sorted(set(a))[: max(1, len(set(a)) - 1)]
        add("teilmenge", f"teilmenge({calc_list(sub)},{calc_list(a)})", src + " echte Teilmenge",
            [{"label": k, "bool": v} for k, v in teilmenge(sub, a).items()])


def gen_zahlenmenge():
    cases = [  # (calculator text, sympy text, source)
        ("7", "7", "Lehrbuch"), ("0", "0", "Lehrbuch"),
        ("-3", "-3", "Lehrbuch"), ("3/4", "3/4", "Lehrbuch"),
        ("-2.5", "-2.5", "Lehrbuch"), ("sqrt(2)", "sqrt(2)", "Lehrbuch"),
        ("pi", "pi", "Lehrbuch"), ("-sqrt(9)", "-sqrt(9)", "Lehrbuch"),
        ("2+3*@i", "2+3*I", "Lehrbuch"),
        ("1/3", "1/3", "edge: periodischer Bruch"), ("-22/7", "-22/7", "edge: negativer Bruch"),
        ("0.1", "0.1", "edge: endliche Dezimalzahl"), ("2.", "2.", "edge: Dezimalzahl mit ganzem Wert"),
        ("-7.", "-7.", "edge: negative ganze Dezimalzahl"), ("10^20", "10**20", "edge: große natürliche Zahl"),
        ("-10^(-20)", "-10**(-20)", "edge: kleiner Bruch"), ("@e", "E", "edge: Eulersche Zahl"),
        ("ln(2)", "log(2)", "edge: Logarithmus"), ("sqrt(2)*sqrt(8)", "sqrt(2)*sqrt(8)", "edge: Wurzelprodukt = 4"),
        ("sqrt(12)/sqrt(3)", "sqrt(12)/sqrt(3)", "edge: Wurzelquotient = 2"),
        ("-sqrt(5)", "-sqrt(5)", "edge: negative Irrationalzahl"), ("10^5*pi", "10**5*pi", "edge: große Irrationalzahl"),
        ("pi/10^12", "pi/10**12", "edge: sehr kleine Irrationalzahl"),
        ("sqrt(2)/10^10", "sqrt(2)/10**10", "edge: sehr kleine Irrationalzahl"),
        ("@i^2", "I**2", "edge: i^2 = -1"), ("3*@i", "3*I", "edge: rein imaginär"),
        ("3.2*10^(-4)", "3.2e-4", "Lehrbuch: 3,2·10^-4"),
    ]
    for ctext, sy, src in cases:
        cat = zahlenmenge(sy if "." not in sy else sy)
        call = f"zahlenmenge({ctext})"
        exact_input = not any(ch in ctext for ch in ".") and cat in ("R", "Q") and "^(" not in ctext
        if cat == "R" or (cat == "Q" and exact_input and ctext not in ("3/4",)):
            call = approx_guard(call, cat + ":")
        add("zahlenmenge", call, src, [{"startswith": cat + ":"}])
    add("zahlenmenge", "zahlenmenge(x)", "edge: Variable statt Zahl", err_check())


def gen_vorsilbe(rng: random.Random):
    conv = [  # textbook prefix conversions
        ("3.5", "k", "", "3,5 km -> m"), ("250", "n", "", "250 nm -> m"), ("4.7", "μ", "", "4,7 µF -> F"),
        ("1500", "m", "k", "1500 mg -> kg"), ("2.4", "G", "M", "2,4 GW -> MW"), ("5", "h", "", "5 hl -> l"),
        ("12", "da", "", "12 dag -> g"), ("7.5", "d", "", "7,5 dm -> m"), ("33", "c", "", "33 cl -> l"),
        ("2", "T", "G", "2 TB -> GB"), ("680", "p", "n", "680 pF -> nF"), ("0.045", "", "m", "0,045 m -> mm"),
        ("72", "c", "d", "72 cm -> dm"), ("0.3", "M", "k", "0,3 MW -> kW"), ("15", "μ", "n", "15 µm -> nm"),
    ]
    for w, a, b, txt in conv:
        add("vorsilbe", f'vorsilbe({w},"{a}","{b}")', f"Lehrbuch: {txt}",
            [value_check(vorsilbe(Fr(w), a, b))])
    book = [("1", "", "μ", "Lehrbuch: 1 L = 10^6 µL"),
          ("0.001", "μ", "m", "Lehrbuch: 0,001 µg = 10^-6 mg"),
          ("0.005", "m", "μ", "Lehrbuch: 0,005 mg = 5 µg"),
          ("5*10^(-4)", "", "n", "Lehrbuch: 5·10^-4 L = 5·10^5 nL"),
          ("2", "n", "m", "Lehrbuch: als Vorsilbe: 2 ppb = 2·10^-6 ‰ (10^-9 -> 10^-3)")]
    for w, a, b, src in book:
        wv = Fr(5, 10**4) if w == "5*10^(-4)" else Fr(w)
        add("vorsilbe", f'vorsilbe({w},"{a}","{b}")', src, [value_check(vorsilbe(wv, a, b))])
    for w, a, b, src in [("1", "1", "k", "edge: ohne Vorsilbe als \"1\""), ("1", "", "", "edge: keine Umrechnung"),
                         ("-3", "k", "", "edge: negativer Wert"), ("0", "G", "p", "edge: Wert 0"),
                         ("(1/3)", "k", "", "edge: exakter Bruch"), ("4", "u", "µ", "edge: u und µ (U+00B5)"),
                         ("4", "µ", "μ", "edge: µ (U+00B5) und μ (U+03BC)"),
                         ("1", "T", "p", "edge: größter Sprung 10^24")]:
        wv = Fr(1, 3) if w == "(1/3)" else Fr(w)
        add("vorsilbe", f'vorsilbe({w},"{a}","{b}")', src, [value_check(vorsilbe(wv, a, b))])
    add("vorsilbe", 'vorsilbe(a,"k","m")', "edge: Variable als Wert", [{"equals": "1000000*a", "at": {"a": 1.7}}])
    for call, src in [('vorsilbe(5,"K","m")', "edge: K statt k"), ('vorsilbe(5,"mikro","")', "edge: Name statt Zeichen"),
                      ('vorsilbe(5,k,"m")', "edge: Anführungszeichen vergessen"),
                      ('vorsilbe(5,"m",M)', "edge: Anführungszeichen vergessen (nach)"),
                      ('vorsilbe(5,"km","m")', "edge: Einheit statt Vorsilbe")]:
        add("vorsilbe", call, src, err_check())
    syms = [s for s in _PREFIX_EXP if s not in ("µ",)]
    for i in range(6):
        a, b = rng.choice(syms), rng.choice(syms)
        w = f"{rng.randint(1, 9999)}.{rng.randint(0, 99):02d}"
        add("vorsilbe", f'vorsilbe({w},"{a}","{b}")', f"zufällig (seed {SEED}, Vorsilbe #{i + 1})",
            [value_check(vorsilbe(Fr(w), a, b))])
    # vorsilben(): one vector per row (factor as number via expr, name), plus size
    for r, (s, n, e) in enumerate(PREFIXES, start=1):
        add("vorsilben", f"expr(vorsilben()[{r},3])", f"Lehrbuch: Vorsilbe {n} = 10^{e}",
            [{"value": num(Fr(10) ** e), "tol": "rel 1e-12"}])
        add("vorsilben", f"vorsilben()[{r},2]", f"Lehrbuch: Zeichen {s} = {n}", [{"string": n}])
    add("vorsilben", "rowDim(vorsilben())", "Lehrbuch: 12 Vorsilben", [{"value": 12, "tol": "abs 0"}])
    add("vorsilben", "vorsilben()[6,1]", "Lehrbuch: Deka = da", [{"string": "da"}])
    add("vorsilben", "vorsilben()[4,1]", "Lehrbuch: Kilo = k (klein)", [{"string": "k"}])


def gen_gleitkomma(rng: random.Random):
    cases = [("3.2*10^(-4)", "3.2e-4", "Lehrbuch: 3,2·10^-4"),
             ("-123456", "-123456", "Lehrbuch"),
             ("10", "10", "Lehrbuch: x = 10 -> m = 1, p = 1"),
             ("0.15", "0.15", "Lehrbuch: V = 0,15 L"), ("0.0045", "0.0045", "Lehrbuch: V = 0,0045 L"),
             ("0.000001", "0.000001", "Lehrbuch: 10^-6 mg"), ("1.5", "1.5", "Lehrbuch"),
             ("5", "5", "Lehrbuch"), ("0.000002", "0.000002", "Lehrbuch"),
             ("500000", "500000", "Lehrbuch"), ("0.013", "0.013", "Lehrbuch"),
             ("3.99*10^(-9)", "3.99e-9", "Lehrbuch: 3,99·10^-9"),
             ("0", "0", "edge: z = 0"), ("1", "1", "edge: z = 1"), ("-1", "-1", "edge: z = -1"),
             ("9.99", "9.99", "edge: knapp unter 10"), ("1/3", "1/3", "edge: exakter Bruch"),
             ("sqrt(2)*1000", "sqrt(2)*1000", "edge: exakte Irrationalzahl"),
             ("-pi/10^5", "-pi/10**5", "edge: negative kleine Irrationalzahl"),
             ("10^99", "10**99", "edge: 10^99 (Zahlennamen-Tabelle)"), ("2^100", "2**100", "edge: große Zahl")]
    for ctext, sy, src in cases:
        m, p = gleitkomma(sy)
        add("gleitkomma", f"gleitkomma({ctext})", src,
            [{"label": "Mantisse m", "value": float(sp.N(m, 20)), "tol": tol_for(m)},
             {"label": "Exponent p", "value": p, "tol": "abs 0"}])
    for i in range(5):
        mant = f"{rng.randint(1, 9)}.{rng.randint(0, 9999):04d}"
        e = rng.randint(-15, 15)
        sign = rng.choice(["", "-"])
        ctext = f"{sign}{mant}*10^({e})"
        m, p = gleitkomma(f"{sign}{mant}e{e}")
        add("gleitkomma", f"gleitkomma({ctext})", f"zufällig (seed {SEED}, Gleitkomma #{i + 1})",
            [{"label": "Mantisse m", "value": float(m), "tol": "rel 1e-12"},
             {"label": "Exponent p", "value": p, "tol": "abs 0"}])
    # in Approximate mode the argument 10^(-1000) is already 0 before the call (case gleitkomma(0))
    add("gleitkomma", 'when(getMode(5)=2,["Mantisse m",1;"Exponent p",-1000],gleitkomma(10^(-1000)))',
        "edge: exakte Zahl unterhalb des Dezimalbereichs (nicht 0!); im Approximate-Modus ist schon das Argument 0 "
        "(Fall gleitkomma(0))",
        [{"label": "Mantisse m", "value": 1.0, "tol": "rel 1e-12"},
         {"label": "Exponent p", "value": -1000, "tol": "abs 0"}])
    add("gleitkomma", "gleitkomma(x)", "edge: Variable", err_check())
    add("gleitkomma", "gleitkomma(2+3*@i)", "edge: komplexe Zahl", err_check())


def gen_zahlenname():
    rows = [0, 3, 6, 9, 12, 15, 18, 21]
    for p in rows:
        lang, kurz = zahlenname(p)
        add("zahlenname", f"zahlenname({p})", f"Lehrbuch: Tabelle: 10^{p}",
            [{"label": "Lange Skala", "string": lang}, {"label": "Kurze Skala", "string": kurz}])
    for p, src in [(24, "Lehrbuch: Tabelle Zeile Quadrillion/Septillion (richtig 10^24, nicht 10^18)"),
                   (27, "Lehrbuch: Tabelle Zeile Quadrilliarde/Oktillion (richtig 10^27, nicht 10^21)"),
                   (96, "Lehrbuch: Tabelle: 10^96"), (99, "Lehrbuch: Tabelle: 10^99"),
                   (30, "edge: Quintillion / Nonillion"), (33, "edge"), (36, "edge"), (51, "edge"),
                   (60, "edge"), (63, "edge: Katalog-Obergrenze"), (66, "edge"), (69, "edge"), (93, "edge")]:
        lang, kurz = zahlenname(p)
        add("zahlenname", f"zahlenname({p})", src,
            [{"label": "Lange Skala", "string": lang}, {"label": "Kurze Skala", "string": kurz}])
    add("zahlenname", "zahlenname(9.)", "edge: Dezimalzahl 9.",
        [{"label": "Lange Skala", "string": "Milliarde"}, {"label": "Kurze Skala", "string": "Billion"}])
    for call, src in [("zahlenname(4)", "edge: kein Vielfaches von 3"), ("zahlenname(-3)", "edge: negativ"),
                      ("zahlenname(102)", "edge: zu groß"), ("zahlenname(1.5)", "edge: keine ganze Zahl"),
                      ("zahlenname(p)", "edge: Variable")]:
        add("zahlenname", call, src, err_check())


def gen_umrechnen(rng: random.Random):
    cases = [
        ("1", "L", "µL", "Lehrbuch: 1 L = 10^6 µL"),
        ("1", "mg/kg", "ppm", "Lehrbuch: 1 mg/kg = 1 ppm"),
        ("0.001", "µg", "mg", "Lehrbuch"), ("1500", "ppm", "g/kg", "Lehrbuch"),
        ("0.005", "mg", "µg", "Lehrbuch"), ("2", "ppb", "promille", "Lehrbuch"),
        ("5*10^(-4)", "L", "nL", "Lehrbuch"), ("1.3*10^(-2)", "mg/L", "µg/mL", "Lehrbuch"),
        ("100", "m2", "a", "Lehrbuch: Flächeneinheiten: 100 m² = 1 a"),
        ("0.01", "km2", "ha", "Lehrbuch: Flächeneinheiten: 0,01 km² = 1 ha"),
        ("350", "m2", "a", "Lehrbuch: 350 m² = 3,5 a"),
        ("2.5", "ha", "m2", "Lehrbuch: 2,5 ha = 25000 m²"),
        ("2.5", "ha", "km2", "Lehrbuch: 2,5 ha = 0,025 km²"),
        ("1", "dm3", "L", "Lehrbuch: Volumseinheiten: 1 dm³ = 1 L"),
        ("1", "cm3", "mL", "Lehrbuch: Volumseinheiten: 1 cm³ = 1 mL"),
        ("1", "mm3", "µL", "Lehrbuch: Volumseinheiten: 1 mm³ = 1 µL"),
        ("750", "cm3", "L", "Lehrbuch: 750 cm³ = 0,75 L"),
        ("0.0045", "L", "mL", "Lehrbuch: 0,0045 L = 4,5 mL"), ("2", "m3", "L", "Lehrbuch: 2 m³ = 2000 L"),
        ("1", "%", "promille", "Lehrbuch: Pseudoeinheiten"), ("1", "ppm", "ppb", "Lehrbuch: Pseudoeinheiten"),
        ("1", "g/kg", "promille", "Lehrbuch: Hinweis: g/kg = ‰"),
        ("10", "mg/mL", "mg/L", "Lehrbuch: Einheit mg/mL -> mg/L"),
        ("0.005", "mg/mL", "mg/L", "Lehrbuch: β_B = 5 mg/L"),
        ("0.0005", "mg/mL", "mg/L", "Lehrbuch: β_C = 0,5 mg/L"),
        ("0.025", "mL", "µL", "Lehrbuch: 25 µL = 0,025 mL"),
        ("0.0012", "mg/µL", "mg/mL", "Lehrbuch: 0,003 mg / 2,5 µL = 1,2 mg/mL"),
        ("0.03", "mg/µL", "g/L", "Lehrbuch: 0,03 mg/µL = 30 g/L"),
        ("36", "km/h", "m/s", "Katalog: km/h -> m/s"), ("1", "m/s", "km/h", "Katalog: m/s -> km/h"),
        ("1", "d", "s", "edge: Tag in Sekunden"), ("90", "min", "h", "edge: Minuten in Stunden"),
        ("2.5", "h", "min", "edge"), ("250", "ms", "s", "edge"),
        ("1", "t", "kg", "edge: Tonne"), ("12", "dag", "g", "edge: Dekagramm"), ("1", "kg", "µg", "edge"),
        ("1", "ng", "mg", "edge"), ("3", "mol", "mmol", "edge: Stoffmenge"), ("1", "µmol", "mmol", "edge"),
        ("1", "km", "nm", "edge: großer Sprung"), ("1", "µm", "mm", "edge"), ("1", "mm2", "cm2", "edge"),
        ("1", "m2", "dm2", "edge"), ("1", "hl", "dl", "edge"), ("1", "cl", "mL", "edge"),
        ("1", "nL", "µL", "edge"), ("1", "ul", "nl", "edge: u statt µ, kleines l"),
        ("1", "uL", "mL", "edge: uL"), ("1", "ug", "ng", "edge: ug"), ("1", "umol", "mol", "edge: umol"),
        ("1", "um", "m", "edge: um"), ("1", "mol/L", "mmol/mL", "edge: Stoffmengenkonzentration"),
        ("1", "g/cm3", "kg/m3", "edge: Dichte"), ("1", "kg/ha", "g/m2", "edge: Aufwandmenge"),
        ("25", "%", "1", "edge: Prozent als Zahl"), ("0.25", "1", "%", "edge: Zahl als Prozent"),
        ("1", "mg/g", "ppm", "edge"), ("1", "µg/kg", "ppb", "edge"),
        ("-5", "m", "cm", "edge: negativer Wert"), ("0", "km", "m", "edge: Wert 0"),
        ("(1/3)", "m", "cm", "edge: exakter Bruch"), ("1", "m3/m", "m2", "edge: m³/m = m²"),
        ("1", "m^2", "cm²", "edge: Hochzahl als ^ und ²"), ("1", "mg / L", "µg/mL", "edge: Leerzeichen"),
    ]
    for w, a, b, src in cases:
        wv = {"5*10^(-4)": Fr(5, 10**4), "1.3*10^(-2)": Fr(13, 1000), "(1/3)": Fr(1, 3)}.get(w, None)
        wv = Fr(w) if wv is None else wv
        add("umrechnen", f'umrechnen({w},"{a}","{b}")', src, [value_check(umrechnen(wv, a, b))])
    # exercises that need a short calculation around the conversion
    add("umrechnen", 'umrechnen(1.14,"ppm","ppb")*umrechnen(0.35,"%","1")',
        "Lehrbuch: 1,14 ppm · 0,35 % = 3,99 ppb",
        [value_check(umrechnen(Fr("1.14"), "ppm", "ppb") * umrechnen(Fr("0.35"), "%", "1"))])
    add("umrechnen", 'umrechnen(90*umrechnen(1500,"ppm","1"),"g","mg")/90',
        "Lehrbuch: 90 g · 1500 ppm / 90 = 1,5 mg pro Zähneputzen",
        [value_check(umrechnen(90 * umrechnen(1500, "ppm", "1"), "g", "mg") / 90)])
    add("umrechnen", 'umrechnen(1,"dm3","cm3")/(pi/6*(2*10^(-8))^3)',
        "Lehrbuch: Kugelvolumen 1 dm³ / Atomvolumen (π/6·d³)",
        [{"value": float(sp.N(umrechnen(1, "dm3", "cm3") / (sp.pi / 6 * sp.Rational(2, 10**8) ** 3), 20)),
          "tol": "rel 1e-11"}])
    add("umrechnen", 'umrechnen(1,"cm","nm")/0.26', "Lehrbuch: 1 cm / 0,26 nm",
        [value_check(umrechnen(1, "cm", "nm") / Fr("0.26"))])
    add("umrechnen", 'umrechnen(a,"m","cm")', "edge: Variable als Wert", [{"equals": "100*a", "at": {"a": 1.7}}])
    # errors
    for call, src in [('umrechnen(1,"kg","m")', "edge: Masse in Länge"), ('umrechnen(1,"m2","m3")', "edge: Fläche in Volumen"),
                      ('umrechnen(1,"mg/L","ppm")', "edge: mg/L ist keine Pseudoeinheit (Dichte nötig)"),
                      ('umrechnen(1,"km/h","m")', "edge: Geschwindigkeit in Länge"),
                      ('umrechnen(1,"Kg","g")', "edge: unbekannte Einheit Kg"), ('umrechnen(1,"m","")', "edge: leere Einheit"),
                      ('umrechnen(1,"mg/","g")', "edge: nichts nach dem Bruchstrich"),
                      ('umrechnen(1,km,"m")', "edge: Anführungszeichen vergessen"),
                      ('umrechnen(1,"m",cm)', "edge: Anführungszeichen vergessen (nach)"),
                      ('umrechnen(1,"Meter","m")', "edge: ausgeschriebene Einheit")]:
        add("umrechnen", call, src, err_check())
    # random conversions within each kind (simple and compound)
    kinds: dict[tuple, list[str]] = {}
    for u, (f, d) in UNITS.items():
        kinds.setdefault(d, []).append(u)
    for i in range(10):
        d = rng.choice(sorted(kinds))
        a, b = rng.choice(kinds[d]), rng.choice(kinds[d])
        w = f"{rng.randint(1, 999)}.{rng.randint(0, 999):03d}"
        add("umrechnen", f'umrechnen({w},"{a}","{b}")', f"zufällig (seed {SEED}, Einheit #{i + 1})",
            [value_check(umrechnen(Fr(w), a, b))])
    for i in range(4):
        n1, n2 = rng.choice(kinds[MA]), rng.choice(kinds[MA])
        d1, d2 = rng.choice(kinds[V3]), rng.choice(kinds[V3])
        w = f"{rng.randint(1, 999)}.{rng.randint(0, 99):02d}"
        add("umrechnen", f'umrechnen({w},"{n1}/{d1}","{n2}/{d2}")', f"zufällig (seed {SEED}, Konzentration #{i + 1})",
            [value_check(umrechnen(Fr(w), f"{n1}/{d1}", f"{n2}/{d2}"))])


def gen_mmol(rng: random.Random):
    for c, M, src in [(5, 386, "Lehrbuch: 5 mmol/L Cholesterin = 193 mg/dL"),
                      ("5.2", 386, "edge: Dezimalzahl"), (0, 386, "edge: c = 0"),
                      (1, "386.664", "Lehrbuch: Nebenbemerkung: M = 386,664 g/mol"),
                      ((1, 3), 3, "edge: exakter Bruch"), (10**6, "180.16", "edge: großer Wert (Glucose)")]:
        cv = Fr(*c) if isinstance(c, tuple) else Fr(c)
        tc = f"({c[0]}/{c[1]})" if isinstance(c, tuple) else str(c)
        add("mmolzumg", f"mmolzumg({tc},{M})", src, [value_check(mmolzumg(cv, Fr(M)))])
    add("mmolzumg", "mmolzumg(c,386)", "Lehrbuch: Umrechnungsformel c[mg/dL] = 38,6·c[mmol/L]",
        [{"equals": "38.6*c", "at": {"c": 1.7}}])
    for call, src in [("mmolzumg(5,0)", "edge: M = 0"), ("mmolzumg(5,-386)", "edge: M negativ"),
                      ("mmolzumg(-5,386)", "edge: c negativ")]:
        add("mmolzumg", call, src, err_check())
    for c, M, src in [(200, 386, "Lehrbuch: 200 mg/dL = 5,1813... mmol/L"),
                      (193, 386, "Lehrbuch: Gegenprobe: 193 mg/dL = 5 mmol/L"),
                      (0, 386, "edge: c = 0"), ("90", "180.16", "edge: Glucose 90 mg/dL"),
                      (200, "386.664", "Lehrbuch: Nebenbemerkung: M = 386,664 g/mol")]:
        add("mgzummol", f"mgzummol({c},{M})", src, [value_check(mgzummol(Fr(c), Fr(M)))])
    add("mgzummol", "mgzummol(c,386)", "Lehrbuch: Umrechnungsformel c[mmol/L] = c[mg/dL]/38,6",
        [{"equals": "c/38.6", "at": {"c": 1.7}, "tol": "rel 1e-9"}])
    add("mgzummol", "mgzummol(mmolzumg(7.3,386),386)", "Gegenprobe: hin und zurück", [value_check(Fr("7.3"))])
    for call, src in [("mgzummol(200,0)", "edge: M = 0"), ("mgzummol(200,-1)", "edge: M negativ"),
                      ("mgzummol(-200,386)", "edge: c negativ")]:
        add("mgzummol", call, src, err_check())
    for i in range(3):
        c = f"{rng.randint(1, 30)}.{rng.randint(0, 99):02d}"
        M = f"{rng.randint(20, 900)}.{rng.randint(0, 9)}"
        add("mmolzumg", f"mmolzumg({c},{M})", f"zufällig (seed {SEED})", [value_check(mmolzumg(Fr(c), Fr(M)))])
        add("mgzummol", f"mgzummol({c},{M})", f"zufällig (seed {SEED})", [value_check(mgzummol(Fr(c), Fr(M)))])


def _table_checks(r: dict, keys=None):
    return [value_check(v, label=k) for k, v in r.items() if keys is None or k in keys]


def gen_proportion(rng: random.Random):
    X = None
    cases = [((1, 4, 5, X), "Lehrbuch: 1 : 4 = 5 : x"), ((X, 4, 5, 20), "x an Position a"),
             ((1, X, 5, 20), "x an Position b"), ((1, 4, X, 20), "x an Position c"),
             ((X, 8, 1, 4), "Lehrbuch: Strecke 1 : 4, b = 8 -> a = 2"),
             ((3, 1, 1, X), "edge: Ergebnis 1/3"), (("1.5", 2, X, 8), "edge: Dezimalzahl"),
             ((-2, 4, X, 8), "edge: negativer Wert"), ((0, 4, X, 8), "edge: a = 0, c = 0"),
             ((2, 3, 10**6, X), "edge: großer Wert"), (((2, 7), (3, 5), X, 1), "edge: Brüche"),
             ((X, 10, 2.5, 5), "Strahlensatz-Beispiel: x : 10 = 2,5 : 5")]
    for args, src in cases:
        def conv(v):
            if v is None:
                return None
            if isinstance(v, tuple):
                return Fr(*v)
            return Fr(str(v))
        pv = [conv(v) for v in args]
        ctext = ",".join("x" if v is None else (f"({v[0]}/{v[1]})" if isinstance(v, tuple) else str(v)) for v in args)
        r = proportion(*pv)
        add("proportion", f"proportion({ctext})", src, _table_checks(r))
    # golden ratio: (a+b) : a = a : b with b = 1 -> a = t, t^2 = t + 1
    t = "(1+sqrt(5))/2"
    add("proportion", f"proportion({t}+1,{t},{t},x)",
        "Lehrbuch: goldener Schnitt (t+1) : t = t : 1 mit t = (1+√5)/2",
        [{"label": "d", "value": 1.0, "tol": "rel 1e-11"},
         {"label": "Quotient a/b", "value": float(sp.N((1 + sp.sqrt(5)) / 2 + 1, 20) / sp.N((1 + sp.sqrt(5)) / 2, 20)),
          "tol": "rel 1e-11"}])
    add("proportion", "proportion(1,4,x,1)", "Lehrbuch: 1 : 4 = 0,25 (Quotient)",
        [value_check(Fr(1, 4), label="Quotient a/b"), value_check(Fr(1, 4), label="c")])
    for call, src in [("proportion(1,4,5,6)", "edge: kein x"), ("proportion(x,x,5,20)", "edge: zwei x"),
                      ("proportion(x,x,x,x)", "edge: vier x"),
                      ("proportion(1,0,5,x)", "edge: b = 0"), ("proportion(x,4,5,0)", "edge: d = 0"),
                      ("proportion(x,0,5,8)", "edge: b = 0 bei gesuchtem a"),
                      ("proportion(1,4,x,0)", "edge: d = 0 bei gesuchtem c"),
                      ("proportion(0,x,0,8)", "edge: 0 : b = 0 : 8 nicht eindeutig"),
                      ("proportion(1,x,0,8)", "edge: c = 0 bei gesuchtem b"),
                      ("proportion(0,4,0,x)", "edge: 0 : 4 = 0 : d nicht eindeutig"),
                      ("proportion(2,4,0,x)", "edge: d wäre 0")]:
        add("proportion", call, src, err_check())
    for i in range(4):
        vals = [rng.randint(1, 50) for _ in range(4)]
        k = i
        args = [None if j == k else Fr(vals[j]) for j in range(4)]
        ctext = ",".join("x" if j == k else str(vals[j]) for j in range(4))
        add("proportion", f"proportion({ctext})", f"zufällig (seed {SEED}, x an Position {k + 1})",
            _table_checks(proportion(*args)))


def gen_teilen(rng: random.Random):
    for g, v, src in [(100, [1, 4], "Katalog-Beispiel"), (10, [1, 4], "Lehrbuch: Strecke 10 im Verhältnis 1 : 4"),
                      (20, [1, 4], "Lehrbuch: Zement : Sand = 1 : 4, Menge 20"),
                      (28, [1, 4, 9], "Lehrbuch: 1 : 4 : 9, Summe 28"),
                      (1, [1, 2], "edge: Drittel"), ("2.5", [3, 2], "edge: Dezimalzahl"),
                      (10, ["1.5", "2.5"], "edge: dezimale Verhältniszahlen"), (-100, [1, 4], "edge: negative Gesamtmenge"),
                      (10, [0, 5], "edge: eine Verhältniszahl 0"), (7, [3], "edge: nur ein Teil"),
                      (10**9, [1, 1, 1, 1], "edge: große Zahl, vier gleiche Teile")]:
        r = teilen(Fr(str(g)), [Fr(str(x)) for x in v])
        ctext = "{" + ",".join(str(x) for x in v) + "}"
        add("teilen", f"teilen({g},{ctext})", src, [{"list": [num(x) for x in r], "tol": "rel 1e-12"}])
    phi = (1 + sp.sqrt(5)) / 2
    add("teilen", "teilen(100,{(1+sqrt(5))/2,1})", "Lehrbuch: goldener Schnitt 61,80 % : 38,20 %",
        [{"list": [float(sp.N(100 * phi / (phi + 1), 20)), float(sp.N(100 / (phi + 1), 20))], "tol": "rel 1e-11"}])
    for call, src in [("teilen(10,{0,0})", "edge: Summe 0"), ("teilen(10,{1,-1})", "edge: negative Verhältniszahl"),
                      ("teilen(10,{})", "edge: leere Liste"), ("teilen(100,4)", "edge: Zahl statt Liste")]:
        add("teilen", call, src, err_check())
    for i in range(3):
        v = [rng.randint(1, 9) for _ in range(rng.randint(2, 4))]
        g = rng.randint(10, 5000)
        add("teilen", f"teilen({g},{calc_list(v)})", f"zufällig (seed {SEED})",
            [{"list": [num(x) for x in teilen(g, v)], "tol": "rel 1e-12"}])


def gen_massstab(rng: random.Random):
    X = None
    for args, src in [((3, 4, X), "Lehrbuch: Plan 3 -> Wirklichkeit 12"),
                      ((X, 4, 10), "Lehrbuch: Wirklichkeit 10 -> Plan 2,5"),
                      ((3, X, 12), "x an Position m"), (("2.5", 25000, X), "edge: Karte 1 : 25000, Dezimalzahl"),
                      ((4, 25000, X), "edge: 4 cm auf 1 : 25000 = 100000 cm = 1 km"),
                      ((X, 50000, 10**5), "edge: 1 km Wirklichkeit (in cm) auf 1 : 50000"),
                      ((X, 4, 7), "edge: Ergebnis 1,75"), ((X, 3, 1), "edge: Ergebnis 1/3"),
                      ((5, "0.01", X), "edge: Vergrößerung 100 : 1 (m = 0,01)")]:
        pv = [None if a is None else Fr(str(a)) for a in args]
        ctext = ",".join("x" if a is None else str(a) for a in args)
        add("massstab", f"massstab({ctext})", src, _table_checks(massstab(*pv)))
    for call, src in [("massstab(0,4,x)", "edge: Planlänge 0"), ("massstab(3,-4,x)", "edge: negative Maßstabszahl"),
                      ("massstab(x,0,5)", "edge: Maßstabszahl 0"), ("massstab(x,4,-1)", "edge: negative Länge"),
                      ("massstab(x,x,1)", "edge: zwei x"), ("massstab(1,2,3)", "edge: kein x")]:
        add("massstab", call, src, err_check())
    for k in range(3):
        vals = [rng.randint(1, 30), rng.choice([10, 50, 100, 1000, 2500, 25000]), 0]
        vals[2] = vals[0] * vals[1]
        args = [None if j == k else Fr(vals[j]) for j in range(3)]
        ctext = ",".join("x" if j == k else str(vals[j]) for j in range(3))
        add("massstab", f"massstab({ctext})", f"zufällig (seed {SEED}, x an Position {k + 1})",
            _table_checks(massstab(*args)))


def gen_verduennung(rng: random.Random):
    for args, src in [((2, "0.025", 10), "Lehrbuch: F1 = 10/0,025 = 400, β_B = 0,005 mg/mL"),
                      (("0.005", "0.5", 5), "Lehrbuch: F2 = 5/0,5 = 10, β_C = 0,0005 mg/mL"),
                      ((2, 25, 10000), "Lehrbuch: in µL: 25 µL auf 10000 µL"),
                      ((10, 2, 50), "Lehrbuch: 2 mL auf 50 mL, c = 10"),
                      ((1, 5, 20), "Lehrbuch: 5 mL auf 20 mL, 15 mL Lösungsmittel"),
                      ((30, 5, 125), "Lehrbuch: Probe: 30 mg/mL, 5 µL 1:25 auf 125 µL -> 1,2 mg/mL"),
                      ((10, 5, 5), "edge: F = 1 (keine Verdünnung)"), ((0, 1, 10), "edge: c0 = 0"),
                      ((1, 3, 10), "edge: F = 10/3"), (((1, 3), 1, 3), "edge: exakter Bruch"),
                      (("0.9", "0.1", "1000"), "edge: großer Faktor")]:
        pv = [Fr(*a) if isinstance(a, tuple) else Fr(str(a)) for a in args]
        ctext = ",".join(f"({a[0]}/{a[1]})" if isinstance(a, tuple) else str(a) for a in args)
        add("verduennung", f"verduennung({ctext})", src, _table_checks(verduennung(*pv)))
    for call, src in [("verduennung(10,0,5)", "edge: V0 = 0"), ("verduennung(10,-1,5)", "edge: V0 negativ"),
                      ("verduennung(10,5,4)", "edge: V1 < V0 (Aufkonzentrieren)"),
                      ("verduennung(-1,1,5)", "edge: c0 negativ")]:
        add("verduennung", call, src, err_check())
    for i in range(3):
        c0 = f"{rng.randint(1, 50)}.{rng.randint(0, 9)}"
        v0 = rng.randint(1, 20)
        v1 = v0 * rng.randint(1, 40) + rng.randint(0, 9)
        add("verduennung", f"verduennung({c0},{v0},{v1})", f"zufällig (seed {SEED})",
            _table_checks(verduennung(Fr(c0), v0, v1)))


def gen_verdkette(rng: random.Random):
    for c0, fl, src in [(2, [400, 10], "Lehrbuch: F = F1·F2 = 4000, β_C = 0,0005 mg/mL"),
                        (2, [400], "Lehrbuch: erster Schritt"), (10, [25], "Lehrbuch: F = 25, c = 0,4"),
                        (30, [25], "Lehrbuch: Probe: 30 mg/mL 1:25 -> 1,2 mg/mL"),
                        (1, [3, 3], "edge: Drittel"), (2, [1, 1], "edge: Faktoren 1"),
                        ("2.5", ["2.5", 4], "edge: Dezimalzahlen"), (1000, [10, 10, 10, 10, 10], "edge: Zehnerreihe"),
                        (0, [5, 2], "edge: c0 = 0")]:
        c0v, flv = Fr(str(c0)), [Fr(str(f)) for f in fl]
        r = verdkette(c0v, flv)
        ctext = "{" + ",".join(str(f) for f in fl) + "}"
        add("verdkette", f"verdkette({c0},{ctext})", src,
            [value_check(r["Gesamtfaktor F"], "Gesamtfaktor F"), value_check(r["Konz. am Ende"], "Konz. am Ende")])
        add("verdkette", f"expr(verdkette({c0},{ctext})[3,2])", src + " (Konzentration nach jedem Schritt, 6 Stellen)",
            [{"list": [num(s) for s in r["steps"]], "tol": "rel 1e-5" if any(s != 0 for s in r["steps"]) else "abs 1e-12"}])
    add("verdkette", 'umrechnen(verdkette(2,{400,10})[2,2],"mg/mL","mg/L")', "Lehrbuch: β_C = 0,5 mg/L",
        [value_check(umrechnen(verdkette(2, [400, 10])["Konz. am Ende"], "mg/mL", "mg/L"))])
    for call, src in [("verdkette(2,{})", "edge: leere Liste"), ("verdkette(2,{10,0.5})", "edge: Faktor < 1"),
                      ("verdkette(2,{0,10})", "edge: Faktor 0"), ("verdkette(-2,{10})", "edge: c0 negativ"),
                      ("verdkette(2,10)", "edge: einzelner Faktor ohne Listenklammern")]:
        add("verdkette", call, src, err_check())
    for i in range(3):
        fl = [rng.choice([2, 4, 5, 10, 20, 25, 50, 100]) for _ in range(rng.randint(2, 4))]
        c0 = rng.randint(1, 500)
        r = verdkette(c0, fl)
        add("verdkette", f"verdkette({c0},{calc_list(fl)})", f"zufällig (seed {SEED})",
            [value_check(r["Gesamtfaktor F"], "Gesamtfaktor F"), value_check(r["Konz. am Ende"], "Konz. am Ende")])


def gen_mischung(rng: random.Random):
    for args, src in [((100, 1, 0, 4), "Lehrbuch: Mischungsrechnung: 1 Teil Zement + 4 Teile Sand -> 20 % Zement"),
                      ((40, 2, 10, 3), "Katalog-Beispiel"), (("0.9", 200, "0.1", 300), "edge: Dezimalzahlen"),
                      ((1, 1, 2, 2), "edge: Drittel"), ((40, 0, 10, 3), "edge: V1 = 0"),
                      ((15, 2, 15, 7), "edge: gleiche Konzentrationen"), ((96, 1, 0, 1), "edge: 1 : 1 mit Wasser"),
                      ((5, 10**6, 95, 1), "edge: sehr ungleiche Mengen")]:
        pv = [Fr(str(a)) for a in args]
        add("mischung", f"mischung({','.join(str(a) for a in args)})", src, _table_checks(mischung(*pv)))
    for call, src in [("mischung(40,0,10,0)", "edge: Gesamtmenge 0"), ("mischung(40,-1,10,3)", "edge: V1 negativ"),
                      ("mischung(40,1,10,-3)", "edge: V2 negativ")]:
        add("mischung", call, src, err_check())
    for i in range(3):
        args = [rng.randint(0, 100), rng.randint(1, 50), rng.randint(0, 100), rng.randint(1, 50)]
        add("mischung", f"mischung({','.join(map(str, args))})", f"zufällig (seed {SEED})",
            _table_checks(mischung(*args)))


def gen_mischkreuz(rng: random.Random):
    for args, src in [((40, 10, 22), "Katalog-Beispiel (Gegenprobe zu mischung(40,2,10,3))"),
                      ((100, 0, 20), "Lehrbuch: Mischungsrechnung: Zement 100 % / Sand 0 % -> 1 : 4"),
                      ((96, 40, 70), "edge: Alkohol 96 % und 40 % auf 70 %"), ((10, 40, 22), "edge: c1 < c2"),
                      (("0.9", "0.1", "0.42"), "edge: Dezimalzahlen"), ((40, 10, 40), "edge: Ziel = c1"),
                      ((40, 10, 10), "edge: Ziel = c2"), ((-5, 5, 0), "edge: negative Werte (z. B. Temperaturen)")]:
        pv = [Fr(str(a)) for a in args]
        add("mischkreuz", f"mischkreuz({','.join(str(a) for a in args)})", src, _table_checks(mischkreuz(*pv)))
    add("mischkreuz", "mischung(40,mischkreuz(40,10,22)[1,2],10,mischkreuz(40,10,22)[2,2])",
        "Gegenprobe: die Teile ergeben die Zielkonzentration", [value_check(22, "Konzentration")])
    for call, src in [("mischkreuz(40,10,50)", "edge: Ziel über beiden"), ("mischkreuz(40,10,5)", "edge: Ziel unter beiden"),
                      ("mischkreuz(40,40,40)", "edge: c1 = c2"), ("mischkreuz(40,40,30)", "edge: c1 = c2, Ziel anders")]:
        add("mischkreuz", call, src, err_check())
    for i in range(3):
        c1, c2 = rng.sample(range(0, 101), 2)
        cz = rng.randint(min(c1, c2), max(c1, c2))
        add("mischkreuz", f"mischkreuz({c1},{c2},{cz})", f"zufällig (seed {SEED})",
            _table_checks(mischkreuz(c1, c2, cz)))


def self_test():
    """Checks of the reference against hand-calculated textbook results."""
    assert schnittmenge([1, 2, 3, 4, 5], [4, 5, 6, 7]) == [4, 5]
    assert vereinigung([2, 4, 6, 8, 10], [2, 3, 5, 7]) == [2, 4, 6, 8, 10, 3, 5, 7]
    assert differenzmenge(list(range(1, 11)), vereinigung([2, 4, 6, 8, 10], [2, 3, 5, 7])) == [1, 9]
    assert teilmenge([], [1]) == {"A Teilmenge B": True, "echte Teilmenge": True, "A gleich B": False}
    assert [zahlenmenge(z) for z in ("7", "0", "-3", "3/4", "-2.5", "sqrt(2)", "pi", "-sqrt(9)", "2+3*I")] == \
        ["N", "N", "Z", "Q", "Q", "R", "R", "Z", "C"]
    assert vorsilbe(Fr("0.005"), "m", "μ") == 5 and vorsilbe(1, "", "μ") == 10**6
    assert gleitkomma("3.2e-4") == (sp.Rational(16, 5), -4) and gleitkomma("10") == (1, 1)
    assert gleitkomma("-123456") == (sp.Rational(-123456, 100000), 5)
    assert zahlenname(9) == ("Milliarde", "Billion") and zahlenname(12) == ("Billion", "Trillion")
    assert zahlenname(24) == ("Quadrillion", "Septillion") and zahlenname(27) == ("Quadrilliarde", "Oktillion")
    assert zahlenname(96) == ("Sexdezillion", "Untrigintillion") and zahlenname(99) == ("Sexdezilliarde", "Dotrigintillion")
    assert zahlenname(21) == ("Trilliarde", "Sextillion") and zahlenname(18) == ("Trillion", "Quintillion")
    assert umrechnen(1, "L", "µL") == 10**6 and umrechnen(1, "mg/kg", "ppm") == 1
    assert umrechnen(1500, "ppm", "g/kg") == Fr(3, 2) and umrechnen(2, "ppb", "promille") == Fr(2, 10**6)
    assert umrechnen(Fr(5, 10**4), "L", "nL") == 500000 and umrechnen(Fr(13, 1000), "mg/L", "µg/mL") == Fr(13, 1000)
    assert umrechnen(Fr("0.001"), "µg", "mg") == Fr(1, 10**6) and umrechnen(Fr("0.005"), "mg", "µg") == 5
    assert umrechnen(Fr("1.14"), "ppm", "ppb") * umrechnen(Fr("0.35"), "%", "1") == Fr("3.99")
    assert mmolzumg(5, 386) == 193 and mgzummol(200, 386) == Fr(2000, 386)
    assert teilen(10, [1, 4]) == [2, 8] and teilen(28, [1, 4, 9]) == [2, 8, 18] and teilen(20, [1, 4]) == [4, 16]
    assert massstab(None, 4, 10)["Länge im Plan"] == Fr(5, 2) and massstab(3, 4, None)["Wirklichkeit"] == 12
    r = verduennung(2, Fr("0.025"), 10)
    assert r["Faktor F"] == 400 and r["Konz. nachher"] == Fr(1, 200)                    # 0,005 mg/mL = 5 mg/L
    r = verduennung(Fr(1, 200), Fr("0.5"), 5)
    assert r["Faktor F"] == 10 and umrechnen(r["Konz. nachher"], "mg/mL", "mg/L") == Fr(1, 2)
    assert verdkette(2, [400, 10])["Gesamtfaktor F"] == 4000
    assert verduennung(10, 2, 50) == {"Faktor F": 25, "Konz. nachher": Fr(2, 5), "Lösungsmittel": 48}
    assert verduennung(1, 5, 20)["Lösungsmittel"] == 15
    assert verduennung(30, 5, 125)["Konz. nachher"] == Fr("1.2")                        # serum dilution 1 : 25
    m = mischkreuz(40, 10, 22)
    assert mischung(40, m["Teile Lösung 1"], 10, m["Teile Lösung 2"])["Konzentration"] == 22
    assert mischkreuz(100, 0, 20)["Anteil Lösung 1"] == Fr(1, 5)
    assert proportion(1, 4, 5, None)["d"] == 20 and proportion(None, 8, 1, 4)["a"] == 2


def main():
    self_test()
    rng = random.Random(SEED)
    gen_sets(rng)
    gen_zahlenmenge()
    gen_vorsilbe(rng)
    gen_gleitkomma(rng)
    gen_zahlenname()
    gen_umrechnen(rng)
    gen_mmol(rng)
    gen_proportion(rng)
    gen_teilen(rng)
    gen_massstab(rng)
    gen_verduennung(rng)
    gen_verdkette(rng)
    gen_mischung(rng)
    gen_mischkreuz(rng)
    out = Path(__file__).resolve().parents[1] / "vectors" / "p01_mengen_einheiten.verify.json"
    with open(out, "w", encoding="utf-8") as f:
        f.write("[\n")
        f.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VECTORS))
        f.write("\n]\n")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors -> {out}")
    print(counts)


if __name__ == "__main__":
    main()
