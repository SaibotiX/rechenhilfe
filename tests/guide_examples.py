"""Helpers for the data-driven Reference Guide example tests.

``guide/builtins_a.json`` holds the worked examples of the reference guide (the
examples are screenshots in the guide; they were transcribed into Basic text by hand).
Each example is evaluated under the mode noted in the guide and compared with the
printed result: floats to the printed precision, exact values exactly/symbolically.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import sympy as sp

from emulator import Calculator, CalcLogic, CalcList, CalcMatrix, CalcRel
from emulator.format import ascii_form

GUIDE = Path(__file__).resolve().parent / "guide"


def load_examples() -> list[dict]:
    """All examples as dicts: builtin, text, out, mode, page, key."""
    out = []
    for entry in json.loads((GUIDE / "builtins_a.json").read_text(encoding="utf-8")):
        for i, ex in enumerate(entry.get("examples", [])):
            out.append({"builtin": entry["name"], "text": ex["in"], "out": str(ex["out"]),
                        "mode": ex.get("mode", ""), "page": ex.get("page"),
                        "key": f"{entry['name']} #{i + 1}: {ex['in']}"})
    return out


def calculator_for(example: dict) -> Calculator:
    m = example["mode"].lower()
    kw = {}
    if "degree" in m and "any" not in m and "gradian or" not in m:
        kw["angle"] = "deg"
    elif "gradian" in m and "any" not in m and "or radian" not in m:
        kw["angle"] = "grad"
    if "approx" in m:
        kw["calc"] = "approx"
    if "rectangular" in m or ("real" not in m and "@i" in example["text"] + example["out"]):
        kw["cplx"] = "rect"
    return Calculator(**kw)


def same(calc: Calculator, a, b, tol: float = 2e-5) -> bool:
    """Equality to the precision printed in the guide (6 significant digits)."""
    m = calc.interp.m
    if isinstance(a, CalcList) and isinstance(b, CalcList):
        if len(a) != len(b):
            return False
        if all(same(calc, x, y, tol) for x, y in zip(a, b)):
            return True
        # zeros()/polyRoots() do not document an order: accept any permutation
        return all(any(same(calc, x, y, tol) for y in b) for x in a)
    if isinstance(a, CalcMatrix) and isinstance(b, CalcMatrix):
        return (a.nrows, a.ncols) == (b.nrows, b.ncols) and all(
            same(calc, x, y, tol) for r, s in zip(a.rows, b.rows) for x, y in zip(r, s))
    if isinstance(a, CalcRel) and isinstance(b, CalcRel):
        return a.op == b.op and same(calc, a.lhs, b.lhs, tol) and same(calc, a.rhs, b.rhs, tol)
    if isinstance(a, CalcLogic) and isinstance(b, CalcLogic):
        return a.op == b.op and len(a.args) == len(b.args) and all(
            any(same(calc, x, y, tol) for y in b.args) for x in a.args)
    if isinstance(a, str) and isinstance(b, str):
        return ascii_form(a) == ascii_form(b)
    if isinstance(a, sp.Basic) and isinstance(b, sp.Basic):
        if a == b:
            return True
        if not a.free_symbols and not b.free_symbols and a.is_real and b.is_real:
            # real numbers: exact vs decimal must agree with the print (2 is not 2.), and a printed zero is
            # an exact zero (cos(90°) = 0., not 6.1E-17) - review findings M03/M07.  (Complex results are
            # exempt: RG p.107 prints log(-3) as log(3,10)+1.36438*i, exact real part, decimal imaginary part.)
            if a.has(sp.Float) != b.has(sp.Float):
                return False
            if b.is_zero or (isinstance(b, sp.Float) and b == 0):
                return bool(a.is_zero or (isinstance(a, sp.Float) and a == 0))
        try:
            d = sp.expand((m.inn(a) - m.inn(b)).doit())
            if d == 0:
                return True
            if not d.free_symbols:
                scale = m.inn(b).doit()
                return abs(complex(sp.N(d))) <= tol * max(1.0, abs(complex(sp.N(scale))) if not scale.free_symbols else 1.0)
            if sp.simplify(d) == 0:
                return True
            rng = random.Random(4711)
            for _ in range(4):
                point = {s: sp.Float(rng.uniform(0.3, 1.7)) for s in d.free_symbols}
                if abs(complex(sp.N(d.subs(point)))) > tol:
                    return False
            return True
        except (TypeError, ValueError):      # undef, infinities, unevaluated integrals: not comparable
            return False
    return a == b
