"""Whitelisted CAS built-ins, mapped to sympy.

General scheme: arguments arrive as mode-neutral values, are converted to
sympy form with `Math.inn` (angle mode applied), processed, converted back
with `Math.ext` and settled.  Functions that take a variable (d, ∫, limit,
solve, seq, ...) are *special forms*: the variable argument is resolved to a
symbol without recalling its value, the expression is evaluated with that
symbol shielded, and a stored value / "|" value of the variable is substituted
into the result afterwards — the evaluation order documented for d() on
RG p.222-223.

Known deviations from the calculator (all refused with NotEmulated rather
than guessed, or documented below):
* periodic solution families (``x=n1·π``) and parametric families (``c1``);
* solve/zeros with a guess (``Var=Guess``);
* non-linear inequalities;
* results are mathematically equivalent to, but not always written like, the
  calculator's results (no attempt is made to reproduce the device's simplifier).

Real branch (RG p.214, p.173): in the Real complex format ``x^(p/q)`` with an
odd q is real for negative x.  sympy and mpmath use the principal branch, so
every numeric step (limits at a point, definite and numeric integrals, nSolve,
tangent lines, numeric derivatives, fMin/fMax) first rewrites such powers with
:func:`real_branch`.  In the Rectangular format solve()/zeros() accept only
principal-branch values.

Numeric integration (RG p.123, p.224): the interval is split at kinks (zeros of
abs/sign arguments) and at singularities; improper integrals are decided
symbolically (divergence gives ±∞, poles with opposite signs undef); a
numeric result whose error estimate misses "six significant digits" is refused.
"""
from __future__ import annotations

import math
import sys
from typing import Any, Callable

import mpmath
import sympy as sp
from scipy import optimize
from sympy.core.function import AppliedUndef
from sympy.functions.elementary.trigonometric import InverseTrigonometricFunction, TrigonometricFunction
from sympy.polys.solvers import PolyNonlinearError
from sympy.solvers.solveset import NonlinearError

from . import parser as P
from .arith import exact_form, exponent_fraction, is_decimal
from .errors import NotEmulated, CalcError
from .registry import builtin
from .values import (NEUTRAL_TRIG, CalcLogic, CalcList, CalcMatrix, CalcRel, int_value, is_expr, is_numeric, is_zero,
                     map_value, sym)

ALL = object()          # "every value of the variable is a solution"


# ------------------------------------------------------------------ helpers
def finish(it, e: sp.Basic, had_i: bool = True) -> sp.Basic:
    """sympy result -> settled neutral value."""
    return it.m.settle(it.m.ext(e), had_i)


def var_and_value(it, node: Any, what: str) -> tuple[sp.Symbol, Any]:
    """Parse a ``Var`` or ``Var=Value`` argument."""
    while isinstance(node, P.Paren):
        node = node.x
    if isinstance(node, P.Binary) and node.op == "=":
        return it.resolve_var(node.a, what), it.ev(node.b)
    return it.resolve_var(node, what), None


def held(it, node: Any, *variables: sp.Symbol) -> Any:
    """Evaluate ``node`` without recalling values of the given variables."""
    if not variables:
        return it.ev(node)
    with it.shielded(variables[0].name):
        return held(it, node, *variables[1:])


def over(it, value: Any, fn: Callable[[sp.Basic], sp.Basic], name: str = "", lists: bool = True,
         matrices: bool = True) -> Any:
    """Apply an internal-form function to a scalar or element-wise to a list/matrix.

    ``lists`` / ``matrices``: whether the Reference Guide documents that argument form for the
    built-in ``name``; undocumented container forms are refused."""
    def one(e):
        it.m.need_expr(e)
        return finish(it, fn(it.m.inn(e)), e.has(sp.I))
    if isinstance(value, (CalcList, CalcMatrix)):
        if (isinstance(value, CalcList) and not lists) or (isinstance(value, CalcMatrix) and not matrices):
            kind = "list" if isinstance(value, CalcList) else "matrix"
            raise NotEmulated(f"{name}() of a {kind} (the guide documents no such form)")
        return map_value(value, one)
    return one(value)


def no_containers(v: Any, name: str) -> None:
    if isinstance(v, (CalcList, CalcMatrix)):
        kind = "list" if isinstance(v, CalcList) else "matrix"
        raise NotEmulated(f"{name}() of a {kind} (the guide documents {name}(Expr1) only)")


def real_branch(it, e: sp.Basic, var: sp.Symbol | None = None) -> sp.Basic:
    """Real format: write x^(p/q) with odd q as sign(x)^p·|x|^(p/q), which sympy and mpmath evaluate
    on the real branch for negative x (RG p.214).  Bases known to be nonnegative are left alone; with
    ``var`` only powers whose base contains no other symbol are rewritten."""
    if not it.m.real or not e.has(sp.Pow):
        return e

    def odd_root(n: sp.Basic) -> bool:
        if not n.is_Pow or n.exp.is_Integer or n.base.is_number or n.base.is_nonnegative:
            return False
        if var is not None and n.base.free_symbols - {var}:
            return False
        fr = exponent_fraction(n.exp) if n.exp.is_number else None
        return fr is not None and not fr.is_Integer and fr.q % 2 == 1

    def rewrite(n: sp.Basic) -> sp.Basic:
        fr = exponent_fraction(n.exp)
        root = sp.Abs(n.base) ** n.exp
        return sp.sign(n.base) * root if fr.p % 2 else root

    return e.replace(odd_root, rewrite)


def at_point(it, e: sp.Basic, var: sp.Symbol, p: sp.Basic) -> sp.Basic:
    """Value of a sympy-form expression at var = p with the calculator's power rules (real branch,
    error 800 for non-real powers in Real format, no sign(0))."""
    return it.m.rebuild(e, {var: p})


def scalar_in(it, v: Any, what: str) -> sp.Basic:
    it.m.need_expr(v)
    return it.m.inn(v)


def symbol_arg(v: Any, what: str) -> sp.Symbol:
    if not isinstance(v, sp.Symbol):
        raise CalcError(140, f"{what} (it has a value or is not a variable)")
    return v


def num(e: sp.Basic) -> complex:
    return complex(sp.N(e, 20))


def _order(it, sols: list) -> list:
    """Order of several solutions: numeric ones ascending, or reversed when the runner asks for it."""
    if all(is_numeric(s) for s in sols):
        sols = sorted(sols, key=lambda s: (round(num(s).real, 12), round(num(s).imag, 12)))
    return sols[::-1] if it.zeros_order == "desc" else sols


# ------------------------------------------------------------- root finding
def _numeric_roots(poly: sp.Poly) -> list:
    try:
        return list(poly.nroots(n=15, maxsteps=200))
    except sp.PolynomialError as exc:                     # pragma: no cover - depends on sympy internals
        raise NotEmulated(f"numeric root finding failed: {exc}") from None


def poly_roots(poly: sp.Poly, complex_: bool) -> list:
    """Roots (with multiplicity) of a univariate polynomial with numeric coefficients.

    Exact for linear and quadratic rational factors and for binomials a·x^n+b;
    other irreducible factors give decimal approximations ("exact solutions when
    they are concise, supplemented by ... approximate arithmetic", RG p.171).
    Decimal coefficients: the roots of the polynomial with the exact decimal
    values are found the same way (so that a double root stays one root) and
    returned as decimals.
    """
    x = poly.gen
    if any(c.has(sp.Float) for c in poly.all_coeffs()):
        exact = sp.Poly(exact_form(poly.as_expr()), x)
        out = []
        for r in poly_roots(exact, complex_):
            v = sp.N(r, 15)
            re, im = v.as_real_imag()
            out.append(re if abs(im) < 1e-13 * max(1, abs(v)) else v)
        return out
    try:
        _, factors = sp.factor_list(poly.as_expr(), x)
    except sp.PolynomialError:
        factors = [(poly.as_expr(), 1)]
    out: list = []
    for f, mult in factors:
        p = sp.Poly(f, x)
        d, co = p.degree(), p.all_coeffs()
        if d == 0:
            continue
        if d == 1:
            roots = [-co[1] / co[0]]
        elif d == 2:
            a, b, c = co
            disc = sp.expand(b * b - 4 * a * c)
            if disc.is_negative:
                roots = [(-b - sp.sqrt(-disc) * sp.I) / (2 * a), (-b + sp.sqrt(-disc) * sp.I) / (2 * a)] if complex_ else []
            else:
                roots = [(-b - sp.sqrt(disc)) / (2 * a), (-b + sp.sqrt(disc)) / (2 * a)]
        elif all(c == 0 for c in co[1:-1]):
            r = -co[-1] / co[0]
            if complex_:
                roots = list(sp.roots(p, multiple=True)) or _numeric_roots(p)
            elif d % 2:
                roots = [sp.sign(r) * sp.Abs(r) ** sp.Rational(1, d)]
            else:
                roots = [-r ** sp.Rational(1, d), r ** sp.Rational(1, d)] if r.is_positive else []
        else:
            roots = _numeric_roots(p)
            roots = [sp.re(r) if abs(sp.im(r)) < 1e-10 * max(1, abs(r)) else r for r in roots
                     if complex_ or abs(sp.im(r)) < 1e-10 * max(1, abs(r))]
        out += [sp.simplify(r) if not r.has(sp.Float) else r for r in roots] * mult
    return out


def _bounds(it, cons: list[CalcRel]) -> tuple[float, float]:
    lo, hi = -math.inf, math.inf
    for rel in cons:
        if rel.op != "≠" and is_numeric(rel.rhs):
            b = it.m.as_real(rel.rhs)
            if rel.op in (">", "≥"):
                lo = max(lo, b)
            else:
                hi = min(hi, b)
    return lo, hi


def _passes(it, cons: list[CalcRel], s: sp.Basic) -> bool:
    for rel in cons:
        if it.m.compare(rel.op, finish(it, s), rel.rhs) is False:
            return False
    return True


def _real_function(e: sp.Basic, x: sp.Symbol) -> Callable[[float], float | None]:
    """Python function t -> real value of e at x=t (None where e is undefined or not real).

    A value that is not zero but underflows a Python float keeps its sign (e^(-750) is not 0)."""
    f = sp.lambdify(x, e, "mpmath")
    tiny = sys.float_info.min

    def g(t: float) -> float | None:
        try:
            raw = mpmath.mpmathify(f(mpmath.mpf(t)))
            v = complex(raw)
        except (ZeroDivisionError, ValueError, TypeError, OverflowError, AttributeError):
            return None
        if v != v or abs(v.imag) > 1e-12 * max(1.0, abs(v.real)) or math.isinf(v.real):
            return None
        if v.real == 0.0 and raw != 0:
            re = mpmath.re(raw)
            return 0.0 if re == 0 else math.copysign(tiny, float(mpmath.sign(re)))
        return v.real
    return g


def scan_roots(e: sp.Basic, x: sp.Symbol, lo: float, hi: float, samples: int = 2000) -> list[float]:
    """Real roots of ``e`` in [lo, hi] located by sign changes on a uniform grid."""
    g = _real_function(e, x)
    xs = [lo + (hi - lo) * i / samples for i in range(samples + 1)]
    ys = [g(t) for t in xs]
    roots: list[float] = []
    for (a, fa), (b, fb) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if fa is None or fb is None:
            continue
        if fa == 0:
            roots.append(a)
        elif fa * fb < 0:
            try:
                r = optimize.brentq(lambda t: g(t) if g(t) is not None else math.nan, a, b, xtol=1e-15, rtol=1e-15)
            except (ValueError, RuntimeError):
                continue
            scale = max(abs(fa), abs(fb), 1e-300)
            if abs(g(r) or 0.0) <= 1e-6 * scale:        # reject poles (sign change through infinity)
                roots.append(r)
    if ys[-1] == 0:
        roots.append(xs[-1])
    out: list[float] = []
    for r in roots:
        if not out or abs(r - out[-1]) > 1e-9 * max(1.0, abs(r)):
            out.append(r)
    return out


def _sympy_solve(e: sp.Basic, x: sp.Symbol, complex_: bool) -> list:
    """sympy.solve for one unknown.  The emulator's symbols are real, so sympy drops solutions it
    can prove to be non-real; for cSolve the unknown is replaced by a complex dummy.  Symbolic
    solutions that contain i are non-real for generic real parameters and are dropped for solve()."""
    if complex_:
        z = sp.Dummy("z")
        return list(sp.solve(e.subs(x, z), z))
    return [s for s in sp.solve(e, x) if is_numeric(s) or not s.has(sp.I)]


_ELEMENTARY = (sp.log, sp.exp, sp.Abs, sp.sign, TrigonometricFunction, InverseTrigonometricFunction,
               sp.functions.elementary.hyperbolic.HyperbolicFunction,
               sp.functions.elementary.hyperbolic.InverseHyperbolicFunction)


def _elementary(e: sp.Basic) -> bool:
    """False if the expression needs functions the calculator cannot display (LambertW, ...)."""
    return all(isinstance(f, _ELEMENTARY) for f in e.atoms(sp.Function))


def _fractional_substitution(e: sp.Basic, x: sp.Symbol):
    """If ``e`` uses x^(p/q) terms, return (q, e with x = t^q) so that it becomes rational in t."""
    q = 1
    for p in e.atoms(sp.Pow):
        if p.base == x and p.exp.is_Rational and not p.exp.is_Integer:
            q = sp.ilcm(q, p.exp.q)
    if q == 1:
        return None
    t = sp.Symbol("t_", real=True)
    sub = e.replace(lambda n: n.is_Pow and n.base == x and n.exp.is_Rational, lambda n: t ** (n.exp * q))
    sub = sub.subs(x, t ** q)
    return int(q), t, sub


def solve_roots(it, e: sp.Basic, x: sp.Symbol, complex_: bool, cons: list[CalcRel], multiple: bool = False):
    """All solutions of e = 0 for x (list of sympy values), or ALL.  ``e`` is in sympy form.

    Fractional powers of x (RG p.173): in Real format odd denominators denote the real branch;
    otherwise (cSolve, or solve in the Rectangular format) only the principal branch counts."""
    frac = _fractional_substitution(e, x)
    if frac is not None:
        q, t, sub = frac
        principal = complex_ or not it.m.real
        ts = solve_roots(it, sub, t, principal, [], multiple)
        if ts is ALL:
            return ALL
        keep = []
        for s in ts:
            if is_numeric(s):
                z = num(s)
                if principal:
                    ok = z == 0 or -math.pi / q < math.atan2(z.imag, z.real) <= math.pi / q + 1e-12
                else:
                    ok = q % 2 == 1 or z.real >= 0
                if not ok:
                    continue
            r = sp.simplify(s ** q)
            if not complex_ and is_numeric(r) and abs(num(r).imag) > 1e-10 * max(1.0, abs(num(r))):
                continue
            keep.append(r)
        return [s for s in keep if _passes(it, cons, s)]
    e = sp.together(e)
    if e.is_rational_function(x):
        e = sp.cancel(e)        # "default cancellation of the greatest common divisor" (RG p.172)
    numer, denom = sp.fraction(e)
    if not numer.has(x):
        zero = it.m.equal(finish(it, numer), sp.Integer(0))
        if zero is None:
            raise NotEmulated("solve: the equation does not contain the variable and cannot be decided")
        return ALL if zero else []
    others = numer.free_symbols - {x}
    lo, hi = _bounds(it, cons)
    bounded = math.isfinite(lo) and math.isfinite(hi)
    if numer.is_polynomial(x):
        poly = sp.Poly(numer, x)
        if not others:
            sols = poly_roots(poly, complex_)
            if not multiple:
                sols = list(dict.fromkeys(sols))
        else:
            sols = _sympy_solve(numer, x, complex_)
    else:
        periodic = any(isinstance(f, TrigonometricFunction) and f.has(x) for f in numer.atoms(sp.Function))
        if others:
            if periodic:
                raise NotEmulated("solve: periodic solutions with undefined parameters")
            try:
                sols = _sympy_solve(numer, x, complex_)
            except NotImplementedError:
                raise NotEmulated("solve: no symbolic solution found by the emulator") from None
        elif periodic or bounded:
            if not bounded:
                raise NotEmulated("solve: periodic solution family (the calculator answers with n1); "
                                  "restrict the variable with | lower≤x and x≤upper")
            sols = None
            if periodic:
                try:
                    sset = sp.solveset(numer, x, sp.Interval(sp.nsimplify(lo), sp.nsimplify(hi)))
                    if isinstance(sset, sp.FiniteSet):
                        sols = list(sset)
                except (NotImplementedError, ValueError, TypeError):
                    sols = None
            if sols is None:
                try:
                    sols = [s for s in _sympy_solve(numer, x, complex_) if is_numeric(s)] if not periodic else None
                except NotImplementedError:
                    sols = None
            if sols is None:
                sols = [sp.Float(r, 15) for r in scan_roots(numer, x, lo, hi)]
        else:
            try:
                sols = _sympy_solve(numer, x, complex_)
            except NotImplementedError:
                raise NotEmulated("solve: transcendental equation without symbolic solution; the calculator "
                                  "would search numerically — use nSolve() or restrict x with |") from None
        check = _real_function(e, x) if not others else None
        verified = []
        for s in sols:
            if is_numeric(s):
                if not _elementary(s):
                    s = sp.N(s, 15)                      # LambertW etc.: the calculator shows decimals
                z = num(s)
                if not complex_:
                    if abs(z.imag) > 1e-10 * max(1.0, abs(z)):
                        continue
                    if s.has(sp.I):
                        s = sp.Float(z.real, 15)
                    val = check(z.real) if check is not None else 0.0
                    if val is None or abs(val) > 1e-7 * max(1.0, abs(z.real)):
                        continue
            verified.append(s)
        sols = verified
    out = []
    for s in sols:
        if is_numeric(s):
            if not complex_ and abs(num(s).imag) > 1e-10 * max(1.0, abs(num(s))):
                continue
            d = denom.subs(x, s)
            if is_numeric(d) and abs(num(d)) < 1e-12:
                continue
        if _passes(it, cons, s):
            out.append(s)
    return out


def _as_bool(var: sp.Symbol, sols: Any, it) -> Any:
    if sols is ALL:
        return True
    if not sols:
        return False
    rels = [CalcRel("=", var, finish(it, s)) for s in _order(it, sols)]
    return rels[0] if len(rels) == 1 else CalcLogic("or", rels)


def _relation_parts(v: Any) -> list[CalcRel] | None:
    if isinstance(v, CalcRel):
        return [v]
    if isinstance(v, CalcLogic) and v.op == "and" and all(isinstance(a, CalcRel) for a in v.args):
        return list(v.args)
    if isinstance(v, CalcList) and all(isinstance(a, CalcRel) for a in v.items):
        return list(v.items)
    return None


def _variable_nodes(nodes: list) -> list:
    out = []
    for n in nodes:
        while isinstance(n, P.Paren):
            n = n.x
        out += n.items if isinstance(n, P.ListLit) else [n]
    for n in out:
        if isinstance(n, P.Binary) and n.op == "=":
            raise NotEmulated("solve/zeros with an initial guess (Var=Guess)", n.line)
    return out


def _solve_system(it, exprs: list, variables: list, complex_: bool) -> list[dict]:
    unknowns = [sp.Dummy(v.name) for v in variables] if complex_ else list(variables)
    swap = dict(zip(variables, unknowns))
    try:
        sols = sp.solve([e.subs(swap) for e in exprs], unknowns, dict=True)
    except NotImplementedError:
        raise NotEmulated("system of equations without symbolic solution") from None
    out = []
    for s in sols:
        if set(s) != set(unknowns):
            raise NotEmulated("solution family with arbitrary constants (c1 ...)")
        s = {v: s[u] for v, u in swap.items()}
        if any(not _elementary(v) for v in s.values()):
            raise NotEmulated("transcendental system (the calculator iterates numerically to at most one solution)")
        if not complex_ and any((is_numeric(v) and abs(num(v).imag) > 1e-10) or (not is_numeric(v) and v.has(sp.I))
                                for v in s.values()):
            continue
        # "|" constraints restrict the solutions of a system too (RG p.172, p.235)
        if not all(_passes(it, it.constraints_for(v), s[v]) for v in variables):
            continue
        out.append(s)
    key = [tuple((round(num(s[v]).real, 12), round(num(s[v]).imag, 12)) if is_numeric(s[v]) else (0, 0)
                 for v in variables) for s in out]
    order = sorted(range(len(out)), key=lambda i: key[i])
    out = [out[i] for i in order]
    return out[::-1] if it.zeros_order == "desc" else out


def _is_list_node(node: Any) -> bool:
    while isinstance(node, P.Paren):
        node = node.x
    return isinstance(node, P.ListLit)


def _list_form(nodes: list, name: str) -> None:
    """{Eqn1,Eqn2} needs {Var1,Var2}: the list form is documented with a list of variables only."""
    first, second = nodes[0], nodes[1]
    while isinstance(second, P.Paren):
        second = second.x
    while isinstance(first, P.Paren):
        first = first.x
    if isinstance(first, P.ListLit) and not isinstance(second, P.ListLit):
        raise NotEmulated(f"{name}({{...}},Var): the list form is documented with a list of variables")


def _solve(it, nodes: list, complex_: bool) -> Any:
    _list_form(nodes, "solve")
    var_nodes = _variable_nodes(nodes[1:])
    variables = [it.resolve_var(n, "solve variable") for n in var_nodes]
    eq = held(it, nodes[0], *variables)
    if isinstance(eq, bool):
        return eq
    if isinstance(eq, CalcList) and not _is_list_node(nodes[1]):
        raise NotEmulated("solve(List,Var): the list form is documented with a list of variables")
    parts = _relation_parts(eq)
    if parts is None:
        raise CalcError(320)
    for r in parts:
        it.m.need_expr(r.lhs, r.rhs)
    if len(variables) > 1 or len(parts) > 1:
        if any(r.op != "=" for r in parts):
            raise NotEmulated("systems with inequalities")
        if len(variables) > len(parts):
            raise NotEmulated("more solution variables than equations (families with arbitrary constants c1 ...)")
        if len(parts) != len(variables):
            raise CalcError(40, "the number of solution variables must match the number of equations")
        sols = _solve_system(it, [it.m.inn(r.lhs - r.rhs) for r in parts], variables, complex_)
        if not sols:
            return False
        rows = [CalcLogic("and", [CalcRel("=", v, finish(it, s[v])) for v in variables]) for s in sols]
        return it.refresh(rows[0] if len(rows) == 1 else CalcLogic("or", rows))
    var, rel = variables[0], parts[0]
    e = it.m.inn(rel.lhs - rel.rhs)
    cons = it.constraints_for(var)
    if rel.op == "=":
        return it.refresh(_as_bool(var, solve_roots(it, e, var, complex_, cons), it))
    if rel.op == "≠":
        sols = solve_roots(it, e, var, complex_, cons)
        if sols is ALL:
            return False
        out: Any = True
        for s in _order(it, sols):
            out = it.m.logic("and", out, CalcRel("≠", var, finish(it, s)))
        return it.refresh(out)
    poly = sp.Poly(sp.expand(e), var) if e.is_polynomial(var) else None
    if poly is None or poly.degree() != 1 or not all(is_numeric(c) for c in poly.all_coeffs()):
        raise NotEmulated("solve of a non-linear inequality (or one with parameters)")
    a, b = poly.all_coeffs()
    op = rel.op if a.is_positive else {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}[rel.op]
    return it.refresh(CalcRel(op, var, finish(it, -b / a)))


@builtin("solve", ["solve(Equation,Var)", "solve(Inequality,Var)", "solve(Eqn1 and Eqn2[and …],Var1,Var2[,…])",
                   "solve({Eqn1,Eqn2[,…]},{Var1,Var2[,…]})"], (2, None), 172, "cas", special=True)
def _solve_real(it, nodes):
    """Real solutions as a Boolean value (``x=1 or x=2``, true, false); "|" constraints filter them.

    Inequalities: linear only.  Guesses, periodic families and families with arbitrary
    constants are not emulated."""
    return _solve(it, nodes, False)


@builtin("cSolve", ["cSolve(Equation,Var)", "cSolve(Eqn1 and Eqn2[and …],Var1,Var2[,…])"], (2, None), 38, "cas",
         special=True)
def _solve_complex(it, nodes):
    """Like solve() but over the complex numbers, also in Real complex format (RG p.38)."""
    saved = it.modes[4]
    it.modes[4] = 2
    try:
        return _solve(it, nodes, True)
    finally:
        it.modes[4] = saved


def _zeros(it, nodes: list, complex_: bool) -> Any:
    _list_form(nodes, "zeros")
    var_nodes = _variable_nodes(nodes[1:])
    variables = [it.resolve_var(n, "zeros variable") for n in var_nodes]
    for var in variables:
        if it.has_value(var):
            # zeros(Expr,Var) is exp►list(solve(Expr=0,Var),Var) (RG p.203), which has no meaning for a
            # variable that has a value (solve() answers false or true there)
            raise NotEmulated(f"zeros() for the variable '{var.name}', which has a value")
    v = held(it, nodes[0], *variables)
    if isinstance(v, CalcList) and not _is_list_node(nodes[1]):
        raise NotEmulated("zeros(List,Var) (the guide documents zeros(Expr,Var) and the system form only)")
    if isinstance(v, CalcList):
        if len(variables) > len(v):
            raise NotEmulated("more unknowns than expressions (families with arbitrary constants c1 ...)")
        if len(v) != len(variables):
            raise CalcError(40, "the number of unknowns must match the number of expressions")
        it.m.need_expr(*v.items)
        sols = _solve_system(it, [it.m.inn(x) for x in v.items], variables, complex_)
        if not sols:
            raise NotEmulated("zeros of a system without solutions (empty matrix)")
        return it.refresh(CalcMatrix([finish(it, s[x]) for x in variables] for s in sols))
    if len(variables) != 1:
        raise CalcError(40, "zeros(Expr,Var)")
    it.m.need_expr(v)
    var = variables[0]
    sols = solve_roots(it, it.m.inn(v), var, complex_, it.constraints_for(var))
    if sols is ALL:
        raise NotEmulated("zeros() of an expression that is identically 0")
    return it.refresh(CalcList(finish(it, s) for s in _order(it, sols)))


@builtin("zeros", ["zeros(Expr,Var)", "zeros({Expr1,Expr2},{Var1,Var2[,…]})"], 2, 203, "cas", special=True)
def _zeros_real(it, nodes):
    """List of the real zeros of Expr (matrix of zeros, one row each, for a system); order not guaranteed."""
    return _zeros(it, nodes, False)


@builtin("cZeros", ["cZeros(Expr,Var)", "cZeros({Expr1,Expr2[,…]},{Var1,Var2[,…]})"], 2, 44, "cas", special=True)
def _zeros_complex(it, nodes):
    """Like zeros() but including non-real zeros."""
    saved = it.modes[4]
    it.modes[4] = 2
    try:
        return _zeros(it, nodes, True)
    finally:
        it.modes[4] = saved


@builtin("nSolve", ["nSolve(Equation,Var[=Guess])", "nSolve(Equation,Var[=Guess],lowBound)",
                    "nSolve(Equation,Var[=Guess],lowBound,upBound)"], (2, 4), 127, "cas", special=True)
def _nsolve(it, nodes):
    """One approximate real solution, or the string "No solution found" (RG p.127-128).

    Emulation: the root nearest to the guess (default 0, or the middle of the bounds) found by
    bracketing; with several roots the calculator's choice is not documented — isolate the root
    with bounds or "|" constraints.  Without a guess the "descending" configuration of the vector
    runner returns the root farthest from the default start instead, so that a library call that
    depends on the undocumented choice fails its vectors."""
    var, guess = var_and_value(it, nodes[1], "nSolve variable")
    if it.has_value(var):
        raise NotEmulated(f"nSolve() for the variable '{var.name}', which has a value")
    eq = held(it, nodes[0], var)
    if not isinstance(eq, CalcRel) or eq.op != "=":
        raise CalcError(310)
    it.m.need_expr(eq.lhs, eq.rhs)
    e = real_branch(it, it.m.inn(eq.lhs - eq.rhs))
    if e.free_symbols - {var}:
        raise CalcError(310, f"undefined variable(s) {sorted(s.name for s in e.free_symbols - {var})}")
    cons = it.constraints_for(var)
    lo, hi = _bounds(it, cons)
    if len(nodes) > 2:
        lo = max(lo, it.m.as_real(it.ev(nodes[2]), "lowBound"))
    if len(nodes) > 3:
        hi = min(hi, it.m.as_real(it.ev(nodes[3]), "upBound"))
    if lo >= hi:
        raise CalcError(170)
    if guess is not None:
        g0 = it.m.as_real(guess, "Guess")
    elif lo <= 0 <= hi:
        g0 = 0.0
    elif math.isfinite(lo) and math.isfinite(hi):
        g0 = (lo + hi) / 2
    else:
        g0 = lo if math.isfinite(lo) else hi
    found: list[float] = []
    for radius in (1.0, 10.0, 100.0, 1e3, 1e4, 1e6):
        a, b = max(lo, g0 - radius), min(hi, g0 + radius)
        if a >= b:
            continue
        found = [r for r in scan_roots(e, var, a, b, 400) if _passes(it, cons, sp.Float(r))]
        if found or (a == lo and b == hi):
            break
    if not found:
        try:
            r = complex(mpmath.findroot(sp.lambdify(var, e, "mpmath"), g0 if g0 else 0.1))
            if abs(r.imag) < 1e-12 and lo <= r.real <= hi and _passes(it, cons, sp.Float(r.real)):
                check = _real_function(e, var)(r.real)
                if check is not None and abs(check) < 1e-9:
                    found = [r.real]
        except (ValueError, ZeroDivisionError, TypeError, OverflowError):
            pass
    if not found:
        return "No solution found"
    ordered = sorted(found, key=lambda r: (abs(r - g0), r))
    root = ordered[-1] if guess is None and it.zeros_order == "desc" else ordered[0]
    return it.m.settle(sp.Float(root, 15))


@builtin("linSolve", ["linSolve(SystemOfLinearEqns,Var1,Var2,...)", "linSolve(LinearEqn1 and LinearEqn2 and ...,Var1,Var2,...)",
                      "linSolve({LinearEqn1,LinearEqn2,...},{Var1,Var2,...})"], (2, None), 103, "cas", special=True)
def _linsolve(it, nodes):
    """List of the solutions of a system of linear equations; non-linear or inconsistent → Argument Error."""
    variables = [it.resolve_var(n, "linSolve variable") for n in _variable_nodes(nodes[1:])]
    parts = _relation_parts(held(it, nodes[0], *variables))
    if parts is None or any(r.op != "=" for r in parts):
        raise CalcError(1250)
    for r in parts:
        it.m.need_expr(r.lhs, r.rhs)
    try:
        a, b = sp.linear_eq_to_matrix([it.m.inn(r.lhs - r.rhs) for r in parts], variables)
    except (NonlinearError, PolyNonlinearError, ValueError):
        raise CalcError(1250) from None
    sset = sp.linsolve((a, b), variables)
    if not sset:
        raise CalcError(1250, "the system has no solution")
    sol = list(sset)[0]
    if any(s.free_symbols & set(variables) for s in sol):
        raise NotEmulated("linSolve of an under-determined system (arbitrary constants)")
    return it.refresh(CalcList(finish(it, sp.simplify(s)) for s in sol))


@builtin("exp►list", "exp►list(Expr,Var)", 2, 65, "cas")
def _exp2list(it, v, var):
    """Right-hand sides of the ``Var=…`` parts of a Boolean result joined by "or" (RG p.65).
    ASCII spelling: exp@>list(...)."""
    var = symbol_arg(var, "exp►list variable")
    parts = v.args if isinstance(v, CalcLogic) and v.op == "or" else [v]
    return CalcList(p.rhs for p in parts if isinstance(p, CalcRel) and p.op == "=" and p.lhs == var)


# ----------------------------------------------------------------- calculus
_NOT_CALC = (sp.Min, sp.Max, sp.Heaviside, sp.DiracDelta, sp.Piecewise, sp.SingularityFunction)


def _calc_expression(r: sp.Basic, what: str) -> sp.Basic:
    """Refuse results that contain functions the calculator does not have (Min, DiracDelta, ...)."""
    if r.has(*_NOT_CALC):
        raise NotEmulated(f"{what}: the result needs a piecewise description (not a Basic expression)")
    return r


def _antiderivative(e: sp.Basic, var: sp.Symbol) -> sp.Basic:
    """Term-wise anti-derivative; "returns itself for pieces of Expr1 that it cannot determine"
    (RG p.224).  Logarithms introduced by the integration get an absolute value, which makes the
    anti-derivative valid for negative arguments as well (the calculator answers ln(|x|) for 1/x;
    RG p.223: expressions "are sometimes added to make an anti-derivative valid over a larger interval")."""
    total = sp.Integer(0)
    old_logs = e.atoms(sp.log)
    for term in sp.Add.make_args(e):
        r = sp.integrate(term, var)
        if r.has(sp.Piecewise):
            raise NotEmulated("anti-derivative that depends on conditions on the parameters")
        if not _elementary(r) or r.has(sp.Integral):
            factor, rest = term.as_independent(var)
            r = factor * sp.Integral(rest, var)
        else:
            new_logs = {n for n in r.atoms(sp.log) if n not in old_logs and n.args[0].has(var)
                        and n.args[0].is_positive is not True and n.args[0].is_extended_real is not False}
            r = r.xreplace({n: sp.log(sp.Abs(n.args[0])) for n in new_logs})
        total += r
    return _calc_expression(total, "integral")


@builtin("derivative", ["derivative(Expr1,Var[,Order])", "derivative(List1,Var[,Order])",
                        "derivative(Matrix1,Var[,Order])"], (2, 3), 222, "cas", special=True)
def _derivative(it, nodes):
    """The derivative d(Expr1,Var[,Order]), typed derivative(...) (RG p.255); a plain letter d( is a
    user-function call on the calculator and is therefore not accepted.  A negative order gives an
    anti-derivative.  Evaluation order as on RG p.222: the value of Var (stored or given with "|")
    is substituted into the result.  An equation is differentiated on both sides (warning 10001,
    RG p.271)."""
    var = it.resolve_var(nodes[1], "differentiation variable")
    f = held(it, nodes[0], var)
    order = it.m.as_int(it.ev(nodes[2]), "Order") if len(nodes) == 3 else 1

    def fn(e):
        if order >= 0:
            r = sp.diff(e, var, order)
            if r.has(sp.DiracDelta):
                raise NotEmulated("derivative of a discontinuous expression (sign(), repeated abs())")
            return r
        for _ in range(-order):
            e = _antiderivative(e, var)
        return e

    if isinstance(f, CalcRel) and f.op == "=":
        return it.refresh(CalcRel("=", over(it, f.lhs, fn, "derivative"), over(it, f.rhs, fn, "derivative")))
    return it.refresh(over(it, f, fn, "derivative"))


def _split_abs(e: sp.Basic, x: sp.Symbol, a: sp.Basic, b: sp.Basic):
    """Break points of |g(x)| terms inside (a, b): zeros of the arguments of Abs and sign."""
    points = set()
    for node in e.atoms(sp.Abs, sp.sign):
        g = node.args[0]
        if g.has(x) and g.is_polynomial(x) and not (g.free_symbols - {x}):
            for r in poly_roots(sp.Poly(g, x), False):
                if a < r < b:
                    points.add(r)
        elif g.has(x):
            try:
                exact = sp.solveset(g, x, sp.Interval.open(a, b))
            except (NotImplementedError, ValueError, TypeError):
                exact = None
            if isinstance(exact, sp.FiniteSet):
                points |= set(exact)
                continue
            if not (a.is_finite and b.is_finite):
                raise NotEmulated("kinks of abs()/sign() on an unbounded interval")
            for r in scan_roots(g, x, float(a), float(b)):
                points.add(sp.nsimplify(r) if abs(r - round(r)) < 1e-12 else sp.Float(r, 15))
    return sorted(points, key=lambda r: float(sp.N(r)))


def _singular_points(e: sp.Basic, x: sp.Symbol, a: sp.Basic, b: sp.Basic) -> list | None:
    """Points of [a, b] where e is singular (poles, logarithms of 0); None if they cannot be determined."""
    try:
        found = sp.singularities(e, x, sp.Interval(a, b))
    except (NotImplementedError, ValueError, TypeError, AttributeError, RecursionError):
        return None
    if found is sp.S.EmptySet:
        return []
    if isinstance(found, sp.FiniteSet) and all(is_numeric(p) and p.is_real for p in found):
        return sorted(found, key=lambda r: float(sp.N(r)))
    return None


def _resolve_abs(e: sp.Basic, x: sp.Symbol, mid: sp.Basic) -> sp.Basic:
    """e on an interval without kinks: Abs and sign replaced according to the sign at ``mid``."""
    if not e.has(sp.Abs, sp.sign):
        return e

    def positive(g):
        v = g.subs(x, mid)
        if not (is_numeric(v) and v.is_real):
            raise NotEmulated("abs()/sign() of a non-real or undecidable argument inside an integral")
        return v >= 0

    e = e.replace(sp.Abs, lambda g: (g if positive(g) else -g) if g.has(x) else sp.Abs(g))
    return e.replace(sp.sign, lambda g: (sp.Integer(1) if positive(g) else sp.Integer(-1)) if g.has(x) else sp.sign(g))


def _numeric_integral(e: sp.Basic, x: sp.Symbol, a: sp.Basic, b: sp.Basic, points: list = ()) -> sp.Basic:
    """mpmath quadrature split at ``points``; refused when the error estimate misses the calculator's
    goal of six significant digits (RG p.123), e.g. at an undetected singularity."""
    f = sp.lambdify(x, e, "mpmath")
    lo = -mpmath.inf if a == -sp.oo else mpmath.mpf(float(sp.N(a, 17)))
    hi = mpmath.inf if b == sp.oo else mpmath.mpf(float(sp.N(b, 17)))
    nodes = [lo] + [mpmath.mpf(float(sp.N(p, 17))) for p in points] + [hi]
    try:
        val, err = mpmath.quad(f, nodes, error=True)
    except (ZeroDivisionError, ValueError, TypeError) as exc:
        raise NotEmulated(f"numerical integration failed: {exc}") from None
    val = complex(val)
    if val != val or math.isinf(val.real) or float(err) > max(5e-7 * abs(val), 1e-12):
        raise NotEmulated("numerical integration did not converge to six significant digits "
                          "(singularity, discontinuity or divergence)")
    return sp.Float(val.real, 15) if abs(val.imag) < 1e-12 * max(1.0, abs(val.real)) else sp.nan


def _usable(val: sp.Basic) -> bool:
    """A real number or ±∞ (the value of one piece of a definite integral)."""
    if val in (sp.oo, -sp.oo):
        return True
    return not (val.has(sp.Integral, sp.nan, sp.zoo, sp.oo, sp.I, sp.AccumBounds, sp.Limit) or val.has(*_NOT_CALC)
                or not _elementary(val) or val.is_extended_real is False)


def _by_antiderivative(e: sp.Basic, x: sp.Symbol, lo: sp.Basic, hi: sp.Basic) -> sp.Basic | None:
    """F(hi-) − F(lo+) with the real anti-derivative F (logarithms of absolute values); None if undecided."""
    try:
        big = _antiderivative(e, x)
        if big.has(sp.Integral):
            return None
        upper = sp.limit(big, x, hi, "-") if hi.is_finite else sp.limit(big, x, hi)
        lower = sp.limit(big, x, lo, "+") if lo.is_finite else sp.limit(big, x, lo)
    except (CalcError, NotImplementedError, ValueError, TypeError, sp.PoleError):
        return None
    if not (_usable(upper) and _usable(lower)):
        return None
    if upper in (sp.oo, -sp.oo) and lower in (sp.oo, -sp.oo):
        return None if upper == lower else upper          # ∞ − ∞ is undecided; ∞ − (−∞) = ∞
    val = upper - lower
    return val if _usable(val) else None


def _exact_pieces(e: sp.Basic, x: sp.Symbol, pts: list) -> sp.Basic | None:
    """Sum of the symbolic integrals over consecutive points; None if sympy cannot decide a piece.
    Divergent pieces: one sign gives ±∞, opposite signs undef."""
    total, infinite = sp.Integer(0), set()
    for lo, hi in zip(pts, pts[1:]):
        if lo == -sp.oo and hi == sp.oo:
            mid = sp.Integer(0)
        elif lo == -sp.oo:
            mid = hi - 1
        elif hi == sp.oo:
            mid = lo + 1
        else:
            mid = (lo + hi) / 2
        piece = _resolve_abs(e, x, mid)
        try:
            val = sp.integrate(piece, (x, lo, hi))
        except (NotImplementedError, ValueError, TypeError, sp.PolynomialError):
            return None
        if not _usable(val):
            val = _by_antiderivative(piece, x, lo, hi)      # poles at the ends: one-sided limits
            if val is None:
                return None
        if val in (sp.oo, -sp.oo):
            infinite.add(val)
            continue
        total += val
    if len(infinite) == 2:
        return sp.nan
    return infinite.pop() if infinite else total


def definite_integral(it, e: sp.Basic, x: sp.Symbol, a: sp.Basic, b: sp.Basic) -> sp.Basic:
    """Definite integral in sympy form (RG p.224).

    Numeric integrand and bounds: the interval is split at kinks and singularities.  Auto mode without
    decimals: symbolic, numeric fallback.  Approximate mode or a decimal in the integrand or a bound:
    numeric (decimal result).  Improper integrals are always decided symbolically first."""
    numeric_ok = not (e.free_symbols - {x}) and is_numeric(a) and is_numeric(b)
    if not numeric_ok:
        try:
            r = sp.integrate(e, (x, a, b))
        except (NotImplementedError, ValueError, TypeError):
            r = sp.Integral(e, (x, a, b))
        if r.has(sp.Piecewise):
            raise NotEmulated("integral whose result depends on conditions on the parameters")
        _calc_expression(r, "integral")
        return sp.simplify(r) if r.free_symbols and not r.has(sp.Integral) else r
    wants_float = it.m.approx or any(v.has(sp.Float) for v in (e, a, b))
    a, b = exact_form(a), exact_form(b)
    if not (a.is_extended_real and b.is_extended_real):
        raise NotEmulated("integral with non-real bounds")
    if a == b:
        return sp.Float(0) if wants_float else sp.Integer(0)
    if (a > b) == True:  # noqa: E712 - sympy relational
        r = definite_integral(it, e, x, b, a)
        return -r
    er = real_branch(it, e)
    kinks = _split_abs(er, x, a, b) if er.has(sp.Abs, sp.sign) else []
    singular = _singular_points(exact_form(er), x, a, b)
    improper = bool(singular) or a == -sp.oo or b == sp.oo
    inner = sorted({p for p in list(kinks) + list(singular or []) if (a < p) == True and (p < b) == True},  # noqa: E712
                   key=lambda r: float(sp.N(r)))
    if improper or not wants_float:
        r = _exact_pieces(exact_form(er), x, [a] + inner + [b])
        if r is not None and singular is None and r.is_finite:
            # singularities could not be located: the symbolic value must agree with the quadrature
            check = _numeric_integral(er, x, a, b, inner)
            if check is sp.nan or abs(sp.N(r) - check) > 1e-5 * max(1.0, abs(check)):
                raise NotEmulated("integral: symbolic and numeric value disagree (undetected singularity?)")
        if r is not None:
            return sp.N(r, 15) if wants_float and r.is_finite else r
    # numeric: an improper integral that could not be decided symbolically is accepted only if the
    # quadrature converges (removable or integrable singularities); divergence is refused there
    return _numeric_integral(er, x, a, b, inner)


@builtin("integral", ["integral(Expr1,Var)", "integral(Expr1,Var,Constant)", "integral(Expr1,Var,Lower,Upper)"],
         (2, 4), 223, "cas", special=True)
def _integral(it, nodes):
    """∫: anti-derivative (without constant, or plus the given Constant) or definite integral."""
    var = it.resolve_var(nodes[1], "integration variable")
    f = held(it, nodes[0], var)
    no_containers(f, "integral")
    extra = [it.ev(n) for n in nodes[2:]]
    for x in extra:
        it.m.need_expr(x)
    if len(extra) == 2:
        a, b = (it.m.inn(x) for x in extra)
        return it.refresh(over(it, f, lambda e: definite_integral(it, e, var, a, b)))

    def anti(e):
        return (it.m.inn(extra[0]) if extra else sp.Integer(0)) + _antiderivative(e, var)

    return it.refresh(over(it, f, anti))


@builtin("limit", ["limit(Expr1,Var,Point[,Direction])", "limit(List1,Var,Point[,Direction])",
                   "limit(Matrix1,Var,Point[,Direction])"], (3, 4), 108, "cas", special=True, aliases=("lim",))
def _limit(it, nodes):
    """Limit; Direction negative = from the left, positive = from the right, otherwise both
    (German guide 4.5 p.108; the English guide only shows the template, p.7).  undef if the
    two-sided limit does not exist."""
    var = it.resolve_var(nodes[1], "limit variable")
    f = held(it, nodes[0], var)
    point = scalar_in(it, it.ev(nodes[2]), "Point")
    side = "+-"
    if len(nodes) == 4:
        c = it.m.cmp(it.ev(nodes[3]), sp.Integer(0))
        side = "-" if c is not None and c < 0 else ("+" if c is not None and c > 0 else "+-")
    if point in (sp.oo, -sp.oo):
        side = "-" if point == sp.oo else "+"

    def fn(e):
        if is_numeric(point):
            e = real_branch(it, e, var)     # odd roots are real for negative arguments (RG p.214)
        try:
            r = sp.limit(e, var, point, side)
        except (ValueError, NotImplementedError, sp.PoleError):
            return sp.nan
        if r.has(sp.Limit, sp.AccumBounds, sp.zoo) or (r.has(sp.oo) and r.free_symbols):
            if it.any_constraints():
                raise NotEmulated("limit that depends on \"|\" constraints for other variables")
            return sp.nan
        return r

    return it.refresh(over(it, f, fn, "limit"))


def _point_argument(it, nodes: list, what: str) -> tuple[sp.Symbol, sp.Basic]:
    var, value = var_and_value(it, nodes[1], f"{what} variable")
    if len(nodes) == 3:
        if value is not None:
            raise CalcError(940, f"{what}(Expr1,Var=Point)")
        value = it.ev(nodes[2])
    if value is None:
        raise CalcError(930, f"{what}(Expr1,Var,Point)")
    return var, scalar_in(it, value, "Point")


def _real_limit(e: sp.Basic, var: sp.Symbol, p: sp.Basic, side: str) -> sp.Basic | None:
    """One-sided limit as a real number or ±∞; None if it does not exist as such."""
    try:
        r = sp.limit(e, var, p, side)
    except (ValueError, NotImplementedError, sp.PoleError, TypeError):
        raise NotEmulated("one-sided limit of the derivative cannot be determined") from None
    if r in (sp.oo, -sp.oo):
        return r
    if r.has(sp.Limit, sp.AccumBounds, sp.zoo, sp.nan, sp.oo, sp.I) or r.is_extended_real is False:
        return None
    return r


def _slope_kind(it, e: sp.Basic, var: sp.Symbol, p: sp.Basic) -> tuple[str, sp.Basic]:
    """('finite', slope) | ('vertical', _) | ('undef', _) for the derivative of e at p.

    Where the derivative has no plain value (kinks of abs(), cusps, poles) the one-sided limits decide:
    equal finite limits give the slope, equal infinite limits a vertical tangent, anything else means
    that no tangent exists (undef, RG p.185/125)."""
    d = sp.diff(e, var)
    if not d.has(sp.sign, sp.Abs, sp.DiracDelta):
        try:
            s = at_point(it, d, var, p)
        except CalcError:
            s = sp.nan
        if s.is_finite and not s.has(sp.nan, sp.zoo) and (not is_numeric(s) or abs(num(s).imag) < 1e-12):
            return "finite", s
    if not is_numeric(p) or d.free_symbols - {var}:
        raise NotEmulated("tangent/normal line at a point where the derivative is not defined symbolically")
    d = real_branch(it, d)
    left, right = _real_limit(d, var, p, "-"), _real_limit(d, var, p, "+")
    if left is None or right is None:
        return "undef", sp.nan
    if left in (sp.oo, -sp.oo) or right in (sp.oo, -sp.oo):
        return ("vertical", sp.oo) if left == right else ("undef", sp.nan)
    if it.m.equal(finish(it, left), finish(it, right)) is True:
        return "finite", left
    return "undef", sp.nan


def _line(it, nodes: list, normal: bool) -> Any:
    what = "normalLine" if normal else "tangentLine"
    var, p = _point_argument(it, nodes, what)
    defined = it.has_value(var)
    f = held(it, nodes[0], var)
    no_containers(f, what)
    it.m.need_expr(f)
    if f.has(sp.I):
        raise CalcError(1220)                 # "support real-valued functions only" (RG p.269)
    e = it.m.inn(f)
    try:
        y0 = at_point(it, e, var, p)
    except NotEmulated:
        raise
    except CalcError as err:
        if err.code != 800:
            raise
        return sp.nan                       # the function is not real at the point
    if y0.has(sp.nan, sp.zoo) or (is_numeric(y0) and abs(num(y0).imag) > 1e-12):
        return sp.nan
    kind, slope = _slope_kind(it, e, var, p)
    if kind == "undef":
        return sp.nan
    vertical_line = CalcRel("=", var, finish(it, p))
    if kind == "vertical":                      # vertical tangent: the normal is horizontal
        return it.refresh(finish(it, y0) if normal else vertical_line)
    if normal and is_zero(slope):                   # horizontal tangent: the normal is vertical
        return it.refresh(vertical_line)
    if not normal and is_zero(slope) and defined:
        # RG p.185: "If f1(x):=5 and x:=3, then tangentLine(f1(x),x,2) returns 'false'" (the sentence
        # is the same as for normalLine, p.125; it is reproduced as documented)
        return False
    k = -1 / slope if normal else slope
    return it.refresh(finish(it, sp.expand(y0 + k * (var - p))))


@builtin("tangentLine", ["tangentLine(Expr1,Var,Point)", "tangentLine(Expr1,Var=Point)"], (2, 3), 185, "cas",
         special=True)
def _tangent(it, nodes):
    """Tangent line as an expression in Var; a vertical tangent gives the equation Var=Point,
    no tangent (kink, cusp with different sides, function not real) gives undef (RG p.185);
    a complex-valued expression is error 1220."""
    return _line(it, nodes, False)


@builtin("normalLine", ["normalLine(Expr1,Var,Point)", "normalLine(Expr1,Var=Point)"], (2, 3), 125, "cas",
         special=True)
def _normal(it, nodes):
    """Normal line as an expression in Var; a horizontal tangent gives the equation Var=Point (RG p.125)."""
    return _line(it, nodes, True)


@builtin("arcLen", ["arcLen(Expr1,Var,Start,End)", "arcLen(List1,Var,Start,End)"], 4, 15, "cas", special=True)
def _arclen(it, nodes):
    """Arc length ∫√(1+(dExpr1/dVar)²) from Start to End."""
    var = it.resolve_var(nodes[1], "arcLen variable")
    f = held(it, nodes[0], var)
    a, b = (scalar_in(it, it.ev(n), "bound") for n in nodes[2:])
    return it.refresh(over(it, f, lambda e: definite_integral(it, sp.sqrt(1 + sp.diff(e, var) ** 2), var, a, b),
                           "arcLen", matrices=False))


@builtin("avgRC", ["avgRC(Expr1,Var[=Value][,Step])", "avgRC(Expr1,Var[=Value][,List1])",
                   "avgRC(List1,Var[=Value][,Step])", "avgRC(Matrix1,Var[=Value][,Step])"], (2, 3), 16, "cas",
         special=True)
def _avgrc(it, nodes):
    """Forward difference quotient (f(x+h)−f(x))/h; Step defaults to 0.001 (RG p.16)."""
    var, value = var_and_value(it, nodes[1], "avgRC variable")
    f = held(it, nodes[0], var)
    step = it.ev(nodes[2]) if len(nodes) == 3 else sp.Float("0.001")
    if isinstance(step, CalcList) and isinstance(f, (CalcList, CalcMatrix)):
        raise NotEmulated("avgRC of a list/matrix with a list of steps")

    def with_step(h):
        hi = scalar_in(it, h, "Step")

        def fn(e):
            r = (e.subs(var, var + hi) - e) / hi
            r = sp.expand(r) if r.is_polynomial(var) else r
            return at_point(it, r, var, it.m.inn(value)) if value is not None else r
        return over(it, f, fn, "avgRC")

    out = CalcList(with_step(h) for h in step.items) if isinstance(step, CalcList) else with_step(step)
    return it.refresh(out)


@builtin("nDerivative", ["nDerivative(Expr1,Var=Value[,Order])", "nDerivative(Expr1,Var[,Order])|Var=Value"],
         (2, 3), 121, "cas", special=True)
def _nderivative(it, nodes):
    """Numerical derivative at a point; Order 1 or 2; undef where the derivative does not exist."""
    var, value = var_and_value(it, nodes[1], "nDerivative variable")
    order = it.m.as_int(it.ev(nodes[2]), "Order") if len(nodes) == 3 else 1
    if order not in (1, 2):
        raise CalcError(1270)
    f = held(it, nodes[0], var)
    if value is None:
        value = it.lookup(var.name)
        if value == var:
            raise NotEmulated("nDerivative without a value for the variable (stays symbolic)")
    p = scalar_in(it, value, "Value")
    no_containers(f, "nDerivative")
    it.m.need_expr(f)
    e = it.m.inn(f)
    if e.free_symbols - {var} or not (is_numeric(p) and p.is_extended_real and p.is_finite):
        raise NotEmulated("nDerivative with undefined variables or a non-numeric point (stays symbolic)")
    d = sp.diff(e, var, order)
    g = _real_function(real_branch(it, sp.diff(e, var, order - 1)), var)
    x0, h = float(sp.N(p)), 1e-6
    left, mid, right = g(x0 - h), g(x0), g(x0 + h)
    if None in (left, mid, right):
        return sp.nan
    dl, dr = (mid - left) / h, (right - mid) / h
    if abs(dl - dr) > 1e-3 * max(1.0, abs(dl), abs(dr)):
        return sp.nan
    try:
        r = at_point(it, d, var, p)
    except NotEmulated:
        raise
    except CalcError:
        return sp.nan
    return it.refresh(sp.nan if r.has(sp.nan, sp.zoo) else finish(it, r))


@builtin("nInt", "nInt(Expr1,Var,Lower,Upper)", 4, 122, "cas", special=True)
def _nint(it, nodes):
    """Numerical integral (decimal result); the integrand may contain no other undefined variable.
    The interval is split at kinks and singularities; six significant digits are required (RG p.123)."""
    var = it.resolve_var(nodes[1], "nInt variable")
    f = held(it, nodes[0], var)
    no_containers(f, "nInt")
    it.m.need_expr(f)
    e = it.m.inn(f)
    a, b = (exact_form(scalar_in(it, it.ev(n), "bound")) for n in nodes[2:])
    if e.free_symbols - {var} or not (is_numeric(a) and is_numeric(b)):
        raise NotEmulated("nInt with undefined variables (stays symbolic)")
    if not (a.is_extended_real and b.is_extended_real):
        raise NotEmulated("nInt with non-real bounds")
    if a == b:
        return it.m.settle(sp.Float(0))
    if (a > b) == True:  # noqa: E712
        raise NotEmulated("nInt with Lower > Upper")
    er = real_branch(it, e)
    kinks = _split_abs(er, var, a, b) if er.has(sp.Abs, sp.sign) else []
    singular = _singular_points(exact_form(er), var, a, b) or []
    inner = sorted({p for p in list(kinks) + list(singular) if (a < p) == True and (p < b) == True},  # noqa: E712
                   key=lambda r: float(sp.N(r)))
    return it.refresh(finish(it, _numeric_integral(er, var, a, b, inner)))


def _kink_points(e: sp.Basic, var: sp.Symbol, lo: sp.Basic, hi: sp.Basic) -> list:
    """Points inside (lo, hi) where e may fail to be differentiable: zeros of abs/sign arguments
    (this includes the bases of real-branch odd roots after :func:`real_branch`) and of the bases of
    other fractional powers."""
    pts = set(_split_abs(e, var, lo, hi)) if e.has(sp.Abs, sp.sign) else set()
    for pw in e.atoms(sp.Pow):
        if pw.base.has(var) and not pw.exp.is_Integer and not pw.base.has(sp.Abs, sp.sign):
            try:
                zeros = sp.solveset(pw.base, var, sp.Interval.open(lo, hi))
            except (NotImplementedError, ValueError, TypeError):
                zeros = None
            if not isinstance(zeros, sp.FiniteSet) and zeros is not sp.S.EmptySet:
                raise NotEmulated("fMin/fMax: zeros of the base of a fractional power cannot be determined")
            pts |= set(zeros)
    return sorted(pts, key=lambda r: float(sp.N(r)))


def _extremum(it, nodes: list, sign: int) -> Any:
    var = it.resolve_var(nodes[1], "fMin/fMax variable")
    if it.has_value(var):
        raise NotEmulated(f"fMin/fMax for the variable '{var.name}', which has a value")
    f = held(it, nodes[0], var)
    no_containers(f, "fMin/fMax")
    it.m.need_expr(f)
    e = it.m.inn(f)
    cons = it.constraints_for(var)
    lo, hi = _bounds(it, cons)
    if len(nodes) > 2:
        lo = max(lo, it.m.as_real(it.ev(nodes[2]), "lowBound"))
    if len(nodes) > 3:
        hi = min(hi, it.m.as_real(it.ev(nodes[3]), "upBound"))
    if lo > hi:
        raise CalcError(170)
    if e.free_symbols - {var}:
        d1 = sp.diff(e, var)
        crit = sp.solve(d1, var)
        curv = sp.diff(e, var, 2)
        if len(crit) == 1 and math.isinf(lo) and math.isinf(hi):
            c2 = sp.simplify(curv.subs(var, crit[0]))
            if (c2.is_negative and sign < 0) or (c2.is_positive and sign > 0):
                return it.refresh(CalcRel("=", var, finish(it, crit[0])))
            if (c2.is_negative and sign > 0) or (c2.is_positive and sign < 0):
                return it.refresh(CalcLogic("or", [CalcRel("=", var, -sp.oo), CalcRel("=", var, sp.oo)]))
        raise NotEmulated("fMin/fMax with undefined parameters")
    if not e.has(var):
        raise NotEmulated("fMin/fMax of a constant expression")

    def exact(bound: float) -> sp.Basic:
        if math.isinf(bound):
            return sp.oo if bound > 0 else -sp.oo
        return sp.nsimplify(bound) if float(bound).is_integer() else exact_form(sp.Float(bound, 15))

    er = real_branch(it, exact_form(e))
    # the real domain of the expression inside the bounds must be one interval without poles
    try:
        dom = sp.calculus.util.continuous_domain(er, var, sp.Interval(exact(lo), exact(hi)))
    except (NotImplementedError, ValueError, TypeError, AttributeError, RecursionError):
        raise NotEmulated("fMin/fMax: the domain of the expression cannot be determined") from None
    if isinstance(dom, sp.FiniteSet) or dom is sp.S.EmptySet or not isinstance(dom, sp.Interval):
        raise NotEmulated("fMin/fMax of an expression with poles or gaps inside the interval (the infimum/"
                          "supremum is approached at a pole)")
    a, b = dom.start, dom.end
    inner = _kink_points(er, var, a, b)
    g = _real_function(er, var)
    cands: list[tuple[float, sp.Basic]] = []
    pts = [a] + inner + [b]
    for left, right in zip(pts, pts[1:]):                 # stationary points of each smooth piece
        if left == -sp.oo and right == sp.oo:
            mid = sp.Integer(0)
        elif left == -sp.oo:
            mid = right - 1
        elif right == sp.oo:
            mid = left + 1
        else:
            mid = (left + right) / 2
        d1 = sp.diff(_resolve_abs(er, var, mid), var)
        inside = ([CalcRel(">", var, left)] if left.is_finite else []) + ([CalcRel("<", var, right)] if right.is_finite else [])
        crit = solve_roots(it, d1, var, False, inside)
        if crit is ALL:
            raise NotEmulated("fMin/fMax of an expression that is constant on an interval")
        for c in crit:
            v = g(float(sp.N(c)))
            if v is not None:
                cands.append((sign * v, c))
    for c in inner:                                       # kinks and cusps
        v = g(float(sp.N(c)))
        if v is not None:
            cands.append((sign * v, c))
    for bound, side in ((a, "+"), (b, "-")):              # end points: "locate its greatest lower bound"
        try:
            lim = sp.limit(er, var, bound, side) if bound.is_finite else sp.limit(er, var, bound)
        except (ValueError, NotImplementedError, sp.PoleError):
            raise NotEmulated("fMin/fMax: limit at an end of the interval cannot be determined") from None
        if lim.has(sp.AccumBounds) or lim is sp.nan or lim.has(sp.zoo, sp.I):
            if bound.is_finite:
                raise NotEmulated("fMin/fMax: no limit at an end of the interval")
            continue
        cands.append((sign * float(lim), bound))
    if not cands:
        raise NotEmulated("fMin/fMax: no candidate found")
    best = min(v for v, _ in cands)
    winners = [c for v, c in cands if v == best or (math.isfinite(best) and v <= best + 1e-12 * max(1.0, abs(best)))]
    unique: list = []
    for c in sorted(winners, key=lambda c: float(sp.N(c))):
        fc = float(sp.N(c))
        if (not unique or math.isinf(fc) or math.isinf(float(sp.N(unique[-1])))
                or abs(fc - float(sp.N(unique[-1]))) > 1e-10 * max(1.0, abs(fc))):
            if not unique or c != unique[-1]:
                unique.append(c)
    if e.has(sp.Float):
        unique = [sp.N(c, 15) if c.is_finite else c for c in unique]
    if it.zeros_order == "desc":
        unique.reverse()
    rels = [CalcRel("=", var, finish(it, c)) for c in unique]
    return it.refresh(rels[0] if len(rels) == 1 else CalcLogic("or", rels))


@builtin("fMin", ["fMin(Expr,Var)", "fMin(Expr,Var,lowBound)", "fMin(Expr,Var,lowBound,upBound)"], (2, 4), 73,
         "cas", special=True)
def _fmin(it, nodes):
    """Boolean value ``Var=…`` with the candidate(s) that minimise Expr or locate its greatest lower
    bound (may be ±∞ or an end of the interval, also of a "|" interval); expressions with poles in the
    interval are refused."""
    return _extremum(it, nodes, 1)


@builtin("fMax", ["fMax(Expr,Var)", "fMax(Expr,Var,lowBound)", "fMax(Expr,Var,lowBound,upBound)"], (2, 4), 72,
         "cas", special=True)
def _fmax(it, nodes):
    """Boolean value ``Var=…`` with the candidate(s) that maximise Expr or locate its least upper
    bound (may be ±∞ or an end of the interval); expressions with poles in the interval are refused."""
    return _extremum(it, nodes, -1)


def _split_and(node: Any) -> list:
    while isinstance(node, P.Paren):
        node = node.x
    if isinstance(node, P.Binary) and node.op == "and":
        return _split_and(node.a) + _split_and(node.b)
    return [node]


_ODE_HINTS = ("1st_linear", "almost_linear", "Bernoulli", "separable", "1st_rational_riccati")


def _ode_solution(ode: sp.Basic, yfun: sp.Basic, var: sp.Symbol, ics: dict) -> sp.Basic:
    """Explicit real solution y = rhs of a first-order ODE with exact coefficients, verified by
    substitution into the ODE and the initial condition."""
    try:
        hints = sp.classify_ode(ode, yfun)
    except (NotImplementedError, ValueError, TypeError) as exc:
        raise NotEmulated(f"deSolve: sympy cannot classify this ODE ({exc})") from None
    for hint in _ODE_HINTS:
        if hint not in hints:
            continue
        try:
            sol = sp.dsolve(ode, yfun, hint=hint, ics=ics or None)
        except (NotImplementedError, ValueError, TypeError, IndexError, AttributeError):
            continue
        if not isinstance(sol, sp.Equality) or sol.lhs != yfun:
            continue
        rhs = sp.simplify(sol.rhs)
        if rhs.has(AppliedUndef, sp.Integral, sp.I) or rhs.has(*_NOT_CALC) or not _elementary(rhs):
            continue
        consts = sorted((c for c in rhs.free_symbols if c.name.startswith("C") and c.name[1:].isdigit()),
                        key=lambda c: c.name)
        if len(consts) > (0 if ics else 1):
            continue
        # verification: residual of the ODE at sample points, and the initial condition
        trial = rhs.subs({c: sp.Rational(7, 5) for c in consts})
        residual = ode.subs(yfun, trial).doit()
        ok = True
        for x0 in (sp.Rational(3, 10), sp.Rational(11, 10), sp.Rational(-2, 5)):
            try:
                val = complex(sp.N(residual.subs(var, x0), 20))
            except (TypeError, ValueError):
                continue                             # outside the domain of the solution
            if val == val and abs(val) > 1e-9:
                ok = False
        for cond, y0 in ics.items():
            x0 = cond.args[0]
            if not sp.simplify(rhs.subs(var, x0) - y0) == 0:
                ok = False
        if ok:
            return rhs
    raise NotEmulated("deSolve: no explicit real solution found by the emulator (implicit, multiple or "
                      "unverified solutions are not emulated)")


@builtin("deSolve", ["deSolve(1stOrderODE,Var,depVar)", "deSolve(1stOrderODE and initCond,Var,depVar)"], 3, 50,
         "cas", special=True)
def _desolve(it, nodes):
    """First-order ODEs only, best effort via sympy.dsolve (explicit, verified solutions only).  The
    derivative is written depVar' (apostrophe); an initial condition as depVar(x0)=y0.  The arbitrary
    constant of a general solution is the special symbol @ck (k = 1..255, RG p.50-51); its number
    changes from call to call, and it is not the ordinary variable ck."""
    var = it.resolve_var(nodes[1], "independent variable")
    dep = it.resolve_var(nodes[2], "dependent variable")
    yfun = sp.Function("Y_")(var)
    dsym = sp.Symbol("y_prime_", real=True)
    ode, ics, decimal = None, {}, False
    for part in _split_and(nodes[0]):
        if not (isinstance(part, P.Binary) and part.op == "="):
            raise CalcError(40, "deSolve needs an equation (and initial conditions joined by and)")
        if isinstance(part.a, P.Call) and part.a.name == dep.name and len(part.a.args) == 1:
            x0, y0 = scalar_in(it, it.ev(part.a.args[0]), "x0"), scalar_in(it, it.ev(part.b), "y0")
            decimal = decimal or x0.has(sp.Float) or y0.has(sp.Float)
            ics[yfun.subs(var, exact_form(x0))] = exact_form(y0)
            continue
        primes = [n for n in P.walk(part) if isinstance(n, P.Prime)]
        if any(n.name != dep.name or n.order != 1 for n in primes) or not primes:
            raise NotEmulated("deSolve: only first-order ODEs in depVar' are emulated")
        it.prime = (dep.name, dsym)
        try:
            lhs, rhs = held(it, part.a, var, dep), held(it, part.b, var, dep)
        finally:
            it.prime = None
        it.m.need_expr(lhs, rhs)
        ode = (it.m.inn(lhs) - it.m.inn(rhs)).subs(dsym, yfun.diff(var)).subs(dep, yfun)
    if ode is None:
        raise CalcError(40, "deSolve: no differential equation found")
    decimal = decimal or ode.has(sp.Float) or it.m.approx
    rhs = _ode_solution(exact_form(ode), yfun, var, ics)      # decimal coefficients are solved exactly
    consts = [c for c in rhs.free_symbols if c.name.startswith("C") and c.name[1:].isdigit()]
    if consts:
        rhs = rhs.subs(consts[0], sym(f"@c{it.constant_index}"))
        it.constant_index = it.constant_index % 255 + 1
    if decimal:
        rhs = sp.N(rhs, 15)
    return it.refresh(CalcRel("=", dep, finish(it, rhs)))


# ------------------------------------------------------------------ algebra
def _optional_var(args: tuple, what: str) -> sp.Symbol | None:
    return symbol_arg(args[0], what) if args else None


def _real_root_extension(denom: sp.Basic, x: sp.Symbol) -> list:
    """Square roots needed to split the quadratic factors (in x, numeric coefficients, positive
    discriminant) of a denominator into real linear factors."""
    ext = []
    try:
        _, factors = sp.factor_list(denom, x)
    except sp.PolynomialError:
        return ext
    for f, _ in factors:
        if not f.is_polynomial(x):
            continue
        poly = sp.Poly(f, x)
        if poly.degree() == 2 and all(c.is_Rational for c in poly.all_coeffs()):
            a, b, c = poly.all_coeffs()
            disc = b * b - 4 * a * c
            if disc > 0 and not sp.sqrt(disc).is_Rational:
                ext.append(sp.sqrt(sp.nsimplify(disc)))
    return ext


def _expand(e: sp.Basic, var: sp.Symbol | None) -> sp.Basic:
    """Polynomial expansion; partial fractions for rational expressions (RG p.66-67).

    With Var: powers of Var are collected with unexpanded coefficients (expand((x+y+1)^2,y) =
    y^2+2*y*(x+1)+(x+1)^2), partial fractions are taken with respect to Var only, and the
    denominator is factored "more completely" into real linear factors (1/(x-√2)+1/(x+√2)+x+1)."""
    r = sp.expand(e)
    variables = [var] if var is not None else sorted(e.free_symbols, key=lambda s: s.name)
    if not variables or not r.is_rational_function(*variables):
        return r
    if r.is_polynomial(*variables):
        if var is not None and (r.free_symbols - {var}) and r.has(var):
            return sp.collect(r, var, sp.factor)
        return r
    try:
        out = sp.together(r)
        for v in variables:
            terms = []
            for t in sp.Add.make_args(out):
                if not t.has(v):
                    terms.append(t)
                    continue
                ext = _real_root_extension(sp.fraction(sp.together(t))[1], v) if var is not None else []
                terms.append(sp.apart(t, v, extension=ext) if ext else sp.apart(t, v, full=False))
            out = sp.Add(*terms)
        return out
    except (NotImplementedError, sp.PolynomialError):
        return r


@builtin("expand", ["expand(Expr1[,Var])", "expand(List1[,Var])", "expand(Matrix1[,Var])"], (1, 2), 66, "cas")
def _expand_b(it, v, *var):
    """Expands polynomials; rational expressions become partial fractions.  With Var the result is
    collected in powers of Var and expanded with respect to Var only."""
    x = _optional_var(var, "expand variable")
    return over(it, v, lambda e: _expand(e, x), "expand")


def _prime_factors(n: sp.Integer) -> sp.Basic:
    fac = sp.factorint(abs(n))
    if len(fac) == 0 or (len(fac) == 1 and list(fac.values()) == [1] and n > 0):
        return n
    parts = [sp.Pow(p, k, evaluate=False) if k > 1 else sp.Integer(p) for p, k in sorted(fac.items())]
    if n < 0:
        parts.insert(0, sp.Integer(-1))
    return sp.UnevaluatedExpr(sp.Mul(*parts, evaluate=False)) if len(parts) > 1 else parts[0]


def _split_factor(f: sp.Basic, x: sp.Symbol, complex_: bool) -> sp.Basic:
    """Split one irreducible factor into (real or complex) linear factors in x where possible."""
    if not f.has(x) or not f.is_polynomial(x):
        return f
    p = sp.Poly(f, x)
    d = p.degree()
    if d < 2:
        return f
    co = p.all_coeffs()
    if d == 2:
        a, b, c = co
        disc = sp.expand(b * b - 4 * a * c)
        if disc.is_negative and not complex_:
            return f
        if disc.is_negative:
            root = sp.sqrt(-disc) * sp.I
        elif disc.is_positive or not is_numeric(disc):
            root = sp.sqrt(disc) if not (complex_ and disc.could_extract_minus_sign()) else sp.sqrt(-disc) * sp.I
        else:
            return f
        return a * (x - (-b + root) / (2 * a)) * (x - (-b - root) / (2 * a))
    if not all(is_numeric(c) for c in co):
        return f
    roots = _numeric_roots(p)
    out = co[0]
    done = []
    for r in roots:
        if any(abs(r - s) < 1e-9 for s in done):
            continue
        if abs(sp.im(r)) < 1e-10 * max(1, abs(r)):
            out *= (x - sp.Float(sp.re(r), 15))
        elif complex_:
            out *= (x - r)
        else:
            done.append(sp.conjugate(r))
            out *= sp.expand((x - r) * (x - sp.conjugate(r)))
            out = out.xreplace({a: sp.Float(sp.re(a), 15) for a in out.atoms(sp.Float)})
    return out


def _gaussian_split(r: sp.Basic, main: sp.Symbol | None) -> sp.Basic:
    """cFactor without Var: Gaussian-rational factors.  RG p.22 shows that only the factors of the main
    variable are split: cFactor(a^3*x^2+a*x^2+a^3+a) = a*(a^2+1)*(x-i)*(x+i).  ``main`` = that variable
    (None: split every factor)."""
    out = sp.Integer(1)
    for f in sp.Mul.make_args(r):
        base, exp = f.as_base_exp()
        if base.free_symbols and (main is None or main in base.free_symbols):
            try:
                base = sp.factor(base, gaussian=True)
            except sp.PolynomialError:
                pass
        out *= base ** exp
    return out


def _main_variable(e: sp.Basic) -> sp.Symbol | None:
    """The variable the device treats as the main one, as far as the guide shows it: a lone variable, or x when
    it occurs (RG p.22, p.66, p.139 examples).  None when the guide gives no evidence."""
    free = sorted(e.free_symbols, key=lambda s: s.name)
    if len(free) == 1:
        return free[0]
    for s in free:
        if s.name == "x":
            return s
    return None


def _factor(e: sp.Basic, x: sp.Symbol | None, complex_: bool) -> sp.Basic:
    if x is None and isinstance(e, sp.Integer):
        return _prime_factors(e)
    if x is None and isinstance(e, sp.Rational):
        raise NotEmulated("factor() of a fraction")
    try:
        r = sp.factor(e)
    except sp.PolynomialError:
        return e
    if x is None:
        return _gaussian_split(r, _main_variable(e)) if complex_ else r
    numer, denom = sp.fraction(r)

    def split(part: sp.Basic) -> sp.Basic:
        """Factors that contain Var are split into (real or complex) linear factors; the factors without
        Var are kept as one coefficient with only its common monomial pulled out (RG p.69:
        factor(a^3*x^2-a*x^2-a^3+a,x) = a*(a^2-1)*(x-1)*(x+1))."""
        out, coeff = sp.Integer(1), sp.Integer(1)
        for f in sp.Mul.make_args(part):
            base, exp = f.as_base_exp()
            if base.has(x):
                out *= _split_factor(base, x, complex_) ** exp
            else:
                coeff *= f
        if coeff.free_symbols:
            coeff = sp.factor_terms(sp.expand(coeff))
        return coeff * out

    return split(numer) / split(denom)


@builtin("factor", ["factor(Expr1[,Var])", "factor(List1[,Var])", "factor(Matrix1[,Var])", "factor(rationalNumber)"],
         (1, 2), 69, "cas")
def _factor_b(it, v, *var):
    """Factors over the rationals; with Var further into real linear factors in Var (irrational or
    decimal constants allowed); an integer is factored into primes."""
    x = _optional_var(var, "factor variable")
    return over(it, v, lambda e: _factor(e, x, False), "factor")


@builtin("cFactor", ["cFactor(Expr1[,Var])", "cFactor(List1[,Var])", "cFactor(Matrix1[,Var])"], (1, 2), 22, "cas")
def _cfactor_b(it, v, *var):
    """Like factor() but allows non-real constants (complex linear factors)."""
    x = _optional_var(var, "cFactor variable")
    saved = it.modes[4]
    it.modes[4] = 2
    try:
        return over(it, v, lambda e: _factor(e, x, True), "cFactor")
    finally:
        it.modes[4] = saved


@builtin("comDenom", ["comDenom(Expr1[,Var])", "comDenom(List1[,Var])", "comDenom(Matrix1[,Var])"], (1, 2), 26, "cas")
def _comdenom(it, v, *var):
    """Reduced ratio of an expanded numerator over an expanded denominator.  With Var numerator and
    denominator are collected in powers of Var; if Var does not occur in Expr1 the ratio is returned
    with unexpanded (factored) numerator and denominator (RG p.27)."""
    x = _optional_var(var, "comDenom variable")

    def fn(e):
        r = sp.cancel(sp.together(e))
        if x is None:
            return r
        if not r.has(x):
            return sp.factor(r)
        numer, denom = sp.fraction(r)
        return sp.collect(sp.expand(numer), x) / sp.collect(sp.expand(denom), x)

    return over(it, v, fn, "comDenom")


def _proper(e: sp.Basic, variables: list) -> sp.Basic:
    """Proper fraction of e with respect to variables[0]; the coefficients of the polynomial part are
    made proper with respect to the remaining variables ("and so on", RG p.139)."""
    if not variables:
        return e
    v, rest = variables[0], variables[1:]
    numer, denom = sp.fraction(sp.cancel(sp.together(e)))
    if not (numer.is_polynomial(v) and denom.is_polynomial(v)):
        return e
    if not denom.has(v):
        poly = sp.Poly(sp.expand(numer), v)
        return sp.Add(*[_proper(c / denom, rest) * v ** k for (k,), c in poly.terms()])
    q, r = sp.div(numer, denom, v)
    out = sp.cancel(r / denom) if r != 0 else sp.Integer(0)
    if q != 0:
        poly = sp.Poly(q, v)
        out += sp.Add(*[_proper(sp.cancel(c), rest) * v ** k for (k,), c in poly.terms()])
    return out


def _propfrac(e: sp.Basic, x: sp.Symbol | None) -> sp.Basic:
    if isinstance(e, sp.Rational):
        whole = sp.Integer(int(e))           # truncation toward zero: both parts keep the sign
        rest = e - whole
        return e if whole == 0 or rest == 0 else sp.UnevaluatedExpr(sp.Add(whole, rest, evaluate=False))
    if x is None:
        # no Var: proper with respect to the most main variable, then the coefficients of the polynomial
        # part with respect to the next one (alphabetical order; the guide example uses x before y)
        variables = sorted(e.free_symbols, key=lambda s: s.name)
        return _proper(e, variables) if variables and e.is_rational_function(*variables) else e
    out = sp.Integer(0)
    for term in sp.Add.make_args(e):
        numer, denom = sp.fraction(sp.cancel(sp.together(term)))
        if not denom.has(x) or not (numer.is_polynomial(x) and denom.is_polynomial(x)):
            out += term
            continue
        q, r = sp.div(numer, denom, x)
        out += q + r / denom
    return out


@builtin("propFrac", ["propFrac(Expr1[,Var])"], (1, 2), 139, "cas")
def _propfrac_b(it, v, *var):
    """Rational number: integer + proper fraction of the same sign.  Rational expression:
    polynomial + proper ratio with respect to Var (without Var: with respect to every variable)."""
    x = _optional_var(var, "propFrac variable")
    no_containers(v, "propFrac")
    return over(it, v, lambda e: _propfrac(e, x))


def _trig_identity(it, v: Any, fn: Callable[[sp.Basic], sp.Basic]) -> Any:
    """Apply a trigonometric identity transformation; identities hold in every angle unit, so the
    neutral functions are mapped 1:1 (no pi/180 scaling, which would hide the pattern, RG p.188)."""
    to_sympy = dict(zip(NEUTRAL_TRIG, (sp.sin, sp.cos, sp.tan, sp.asin, sp.acos, sp.atan)))
    back = {g: f for f, g in to_sympy.items()}

    def one(e):
        it.m.need_expr(e)
        r = fn(e.replace(lambda n: n.func in to_sympy, lambda n: to_sympy[n.func](*n.args)))
        r = r.replace(lambda n: n.func in back, lambda n: back[n.func](*n.args))
        return it.m.settle(r, True)

    no_containers(v, "tCollect/tExpand")
    return one(v)


@builtin("tCollect", "tCollect(Expr1)", 1, 187, "cas")
def _tcollect(it, v):
    """Products and powers of sines and cosines → linear combination of multiple angles."""
    from sympy.simplify.fu import TR8
    return _trig_identity(it, v, lambda e: TR8(sp.expand(e)))


@builtin("tExpand", "tExpand(Expr1)", 1, 188, "cas")
def _texpand(it, v):
    """Sines and cosines of multiple angles and angle sums → expanded form."""
    return _trig_identity(it, v, lambda e: sp.expand_trig(e))


def _fraction(e: sp.Basic) -> tuple[sp.Basic, sp.Basic]:
    if isinstance(e, sp.Rational):
        return sp.Integer(e.p), sp.Integer(e.q)
    return sp.fraction(sp.cancel(sp.together(e)))


builtin("getNum", "getNum(Expr1)", 1, 86, "cas", note="Numerator of the reduced common-denominator form.")(
    lambda it, v: over(it, v, lambda e: _fraction(e)[0], "getNum", lists=False, matrices=False))
builtin("getDenom", "getDenom(Expr1)", 1, 80, "cas", note="Denominator of the reduced common-denominator form.")(
    lambda it, v: over(it, v, lambda e: _fraction(e)[1], "getDenom", lists=False, matrices=False))


def _poly(it, v: Any, var: tuple, what: str, expanded: bool = False) -> sp.Poly:
    it.m.need_expr(v)
    raw = it.m.inn(v)
    e = sp.expand(raw)
    if expanded and e != raw:
        raise NotEmulated(f"{what}() of a polynomial that is not in expanded form (error 1280 \"Use a "
                          "polynomial in expanded form in one variable\" exists, RG p.270)")
    if var:
        x = symbol_arg(var[0], f"{what} variable")
    else:
        free = sorted(e.free_symbols, key=lambda s: s.name)
        if len(free) > 1:
            raise NotEmulated(f"{what}() without Var for an expression in several variables")
        x = free[0] if free else sym("x")
    if not e.is_polynomial(x):
        raise CalcError(1140, what)
    return sp.Poly(e, x)


@builtin("polyCoeffs", "polyCoeffs(Poly[,Var])", (1, 2), 134, "cas")
def _polycoeffs(it, v, *var):
    """Coefficients in descending degree."""
    return CalcList(finish(it, c) for c in _poly(it, v, var, "polyCoeffs").all_coeffs())


def _degree(e: sp.Basic, x: sp.Symbol) -> int:
    """Degree without expanding ("the degree can be extracted without expanding the polynomial", RG p.135)."""
    if not e.has(x):
        return 0
    if e == x:
        return 1
    if e.is_Add:
        return max(_degree(a, x) for a in e.args)
    if e.is_Mul:
        return sum(_degree(a, x) for a in e.args)
    if e.is_Pow and e.exp.is_Integer and e.exp >= 0:
        return _degree(e.base, x) * int(e.exp)
    raise CalcError(1140, "polyDegree")


@builtin("polyDegree", "polyDegree(Poly[,Var])", (1, 2), 134, "cas")
def _polydegree(it, v, *var):
    """Degree with respect to Var (0 for constants); the polynomial is not expanded."""
    e = scalar_in(it, v, "polynomial")
    if var:
        x = symbol_arg(var[0], "polyDegree variable")
    else:
        free = sorted(e.free_symbols, key=lambda s: s.name)
        if len(free) > 1:
            raise NotEmulated("polyDegree() without Var for an expression in several variables")
        x = free[0] if free else sym("x")
    return it.m.settle(sp.Integer(_degree(e, x)))


@builtin("polyEval", ["polyEval(List1,Expr1)", "polyEval(List1,List2)"], 2, 135, "cas")
def _polyeval(it, coeffs, x):
    """Value of the polynomial with the given descending coefficients."""
    co = [scalar_in(it, c, "coefficient") for c in coeffs.items] if isinstance(coeffs, CalcList) else None
    if co is None:
        raise CalcError(90, "polyEval coefficients")
    return over(it, x, lambda t: sp.expand(sum(c * t ** (len(co) - 1 - i) for i, c in enumerate(co))),
                "polyEval", matrices=False)


def _polyroots(it, args: tuple, complex_: bool) -> CalcList:
    if len(args) == 1:
        co = [scalar_in(it, c, "coefficient") for c in args[0].items] if isinstance(args[0], CalcList) else None
        if co is None:
            raise CalcError(90, "polyRoots(ListOfCoeffs)")
        x = sp.Symbol("x_", real=True)
        poly = sp.Poly(sum(c * x ** (len(co) - 1 - i) for i, c in enumerate(co)), x)
    else:
        poly = _poly(it, args[0], args[1:], "polyRoots", expanded=True)
    if not all(is_numeric(c) for c in poly.all_coeffs()):
        raise CalcError(1300)
    if poly.degree() < 1:
        raise CalcError(1290)
    roots = poly_roots(poly, complex_)
    key = sorted(roots, key=lambda s: (round(num(s).real, 12), round(num(s).imag, 12)))
    return CalcList(finish(it, r) for r in (key[::-1] if it.zeros_order == "desc" else key))


@builtin("polyRoots", ["polyRoots(Poly,Var)", "polyRoots(ListOfCoeffs)"], (1, 2), 136, "cas")
def _polyroots_real(it, *args):
    """Real roots with multiplicity ({} if none); numeric coefficients required."""
    return _polyroots(it, args, False)


@builtin("cPolyRoots", ["cPolyRoots(Poly,Var)", "cPolyRoots(ListOfCoeffs)"], (1, 2), 36, "cas")
def _polyroots_complex(it, *args):
    """Complex roots with multiplicity."""
    saved = it.modes[4]
    it.modes[4] = 2
    try:
        return _polyroots(it, args, True)
    finally:
        it.modes[4] = saved


@builtin("completeSquare", ["completeSquare(ExprOrEqn,Var)", "completeSquare(ExprOrEqn,Var^Power)"], (2, None), 27,
         "cas")
def _completesquare(it, v, var, *more):
    """a·x²+b·x+c → a·(x−h)²+k, or the equation form a·(x−h)²=k (RG p.27).  The forms with several
    variables are not emulated."""
    if more or isinstance(var, CalcList):
        raise NotEmulated("completeSquare with several variables")
    term = scalar_in(it, var, "completeSquare variable")
    base, power = term.as_base_exp()
    if not (isinstance(base, sp.Symbol) and power.is_Rational and power > 0):
        raise CalcError(140, "completeSquare: the second argument must be Var or Var^Power")
    x = sp.Dummy("u", real=True) if power != 1 else base

    def parts(e):
        e = sp.expand(e)
        if power != 1:
            e = e.replace(lambda n: n.is_Pow and n.base == base, lambda n: x ** (n.exp / power)).subs(base, x ** (1 / power))
        if not e.is_polynomial(x) or sp.Poly(e, x).degree() != 2:
            raise CalcError(40, "completeSquare needs a quadratic in the second argument")
        a, b, c = sp.Poly(e, x).all_coeffs()
        return a, (-b / (2 * a)), sp.simplify(c - b * b / (4 * a))

    def back(e):
        return e.subs(x, term) if power != 1 else e

    if isinstance(v, CalcRel) and v.op == "=":
        a, h, k = parts(scalar_in(it, v.lhs, "equation") - scalar_in(it, v.rhs, "equation"))
        return CalcRel("=", finish(it, back(a * (x - h) ** 2)), finish(it, -k))
    a, h, k = parts(scalar_in(it, v, "expression"))
    return finish(it, back(a * (x - h) ** 2 + k))


def _accumulate(it, nodes: list, product: bool) -> Any:
    var = it.resolve_var(nodes[1], "index variable")
    lo, hi = it.ev(nodes[2]), it.ev(nodes[3])
    it.m.need_expr(lo, hi)
    op = "*" if product else "+"
    unit = it.m.settle(sp.Integer(1 if product else 0))
    if int_value(lo) is not None and int_value(hi) is not None:
        a, b = int_value(lo), int_value(hi)
        if b == a - 1:
            return unit
        inverse = b < a - 1               # Σ(low..high) = −Σ(high+1..low−1); Π analogously the reciprocal
        if inverse:
            a, b = b + 1, a - 1
        if b - a > 100000:
            raise CalcError(None, "emulator: more than 100000 terms")
        total = unit
        for k in range(a, b + 1):
            with it.bound({var.name: it.m.settle(sp.Integer(k))}):
                total = it.m.binary(op, total, it.ev(nodes[0]))
        if inverse:
            total = it.m.binary("/", unit, total) if product else it.m.neg(total)
        return total
    for bound in (lo, hi):
        if is_numeric(bound) and bound not in (sp.oo, -sp.oo) and int_value(bound) is None:
            # the index runs Low, Low+1, ... (RG p.226); the guide shows whole-number bounds only
            raise NotEmulated("sumSeq/prodSeq with a bound that is not a whole number")
    f = held(it, nodes[0], var)
    no_containers(f, "sumSeq/prodSeq")
    # symbolic sum/product: whole-number decimal bounds (Approximate mode turns 1 into 1.) are the
    # integers they stand for, decimals of the expression their exact values; a result of decimals
    # is made decimal again afterwards
    a, b = (sp.Integer(int_value(x)) if int_value(x) is not None else it.m.inn(x) for x in (lo, hi))
    decimal = [False]

    def fn(e):
        decimal[0] = decimal[0] or e.has(sp.Float)
        r = (sp.product if product else sp.summation)(exact_form(e), (var, a, b))
        if r.has(sp.Sum, sp.Product, sp.Piecewise):
            raise NotEmulated("sum/product without a closed form")
        if r.has(sp.RisingFactorial, sp.FallingFactorial, sp.gamma, sp.binomial):
            r = sp.combsimp(r)                      # (n+1)!/n! -> n+1; the calculator writes factorials
        foreign = sorted({type(n).__name__ for n in r.atoms(sp.Function)
                          if not isinstance(n, _ELEMENTARY + (sp.factorial,))})
        if foreign:
            raise NotEmulated("sum/product whose closed form needs functions the calculator does not have ("
                              + ", ".join(foreign) + ")")
        return sp.factor(r) if r.free_symbols and r.is_polynomial() else r

    result = over(it, f, fn)
    if decimal[0]:
        result = it.m.settle_value(result, True, approx=True)
    return it.refresh(result)


@builtin("sumSeq", "sumSeq(Expr1,Var,Low,High)", 4, 226, "cas", special=True)
def _sumseq(it, nodes):
    """Σ(Expr1,Var,Low,High); Σ(…,Low,Low−1)=0 and reversed bounds give the negative sum (RG p.226).
    Symbolic or infinite bounds: only closed forms made of elementary functions and factorials."""
    return _accumulate(it, nodes, False)


@builtin("prodSeq", "prodSeq(Expr1,Var,Low,High)", 4, 225, "cas", special=True)
def _prodseq(it, nodes):
    """Π(Expr1,Var,Low,High); Π(…,Low,Low−1)=1 and reversed bounds give the reciprocal (RG p.225).
    Symbolic or infinite bounds: only closed forms made of elementary functions and factorials."""
    return _accumulate(it, nodes, True)
