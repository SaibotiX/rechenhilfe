"""Independent review of emulator, area "cas" (CAS / calculus built-ins).

Every expected value is taken from the device's reference guide (RG, printed page
numbers of the current English edition; "RG-DE" = German edition for OS 4.5) or follows
directly from a rule stated there.  Nothing is copied from emulator output.

Results are compared mathematically (numerically at sample points), not by text, unless the
guide's point is the form of the result (zeros() gives a list, solve() a Boolean expression,
nSolve() a number or a string, propFrac() a proper fraction ...).

Tests marked "FINDING" in the docstring fail at the time of writing because the emulator
deviates from the documented behaviour; they are the regression tests for the fix.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from emulator import (Calculator, NotEmulated, NotWhitelisted, CalcError, CalcList, CalcLogic,  # noqa: E402
                        CalcMatrix, CalcRel, to_float)
from emulator.format import ascii_form  # noqa: E402

REFUSED = (NotEmulated, NotWhitelisted)
GE, LE, NE = ("≥", ">="), ("≤", "<="), ("≠", "/=")


# ------------------------------------------------------------------------------ helpers
def ev(text: str, **modes):
    """Evaluate entry-line text in a fresh document."""
    return Calculator(**modes).eval(text)


def num(text: str, **modes):
    return to_float(ev(text, **modes))


def shown(text: str, **modes) -> str:
    """Result as the calculator would print it, in ASCII spelling."""
    calc = Calculator(**modes)
    return ascii_form(calc.string(calc.eval(text)))


def is_undef(value) -> bool:
    return not isinstance(value, (bool, str, CalcList, CalcMatrix, CalcRel, CalcLogic)) and \
        ascii_form(Calculator().string(value)) == "undef"


def at(text: str, point: dict, setup: str = "", **modes):
    """Numeric value of the (symbolic) result of ``text`` at the given point.

    The result is stored first and substituted afterwards, so that the substitution cannot
    influence how the function under test works.  ``setup`` is executed before (definitions)."""
    calc = Calculator(**modes)
    if setup:
        calc.eval(setup)
    calc.eval("rvw9:=" + text)
    where = " and ".join(f"{k}={v}" for k, v in point.items())
    return to_float(calc.eval(f"rvw9|{where}"))


def agree(text: str, expected: str, points: list[dict], tol: float = 1e-9, setup: str = "", **modes) -> None:
    """The results of two entry lines are the same function (checked at sample points)."""
    for p in points:
        a, b = at(text, p, setup, **modes), at(expected, p, **modes)
        assert a == pytest.approx(b, rel=tol, abs=tol), f"{text} differs from {expected} at {p}: {a} vs {b}"


def parts_or(value) -> list:
    """The alternatives of a Boolean solve() result."""
    if value is False:
        return []
    if isinstance(value, CalcLogic) and value.op == "or":
        return list(value.args)
    return [value]          # one equation, or one "x=.. and y=.." solution of a system


def sols(value) -> list:
    """Solutions of a one-variable solve()/cSolve()/fMin() result, sorted (floats or complex)."""
    out = []
    for p in parts_or(value):
        assert isinstance(p, CalcRel) and p.op == "=", p
        out.append(to_float(p.rhs))
    return sorted(out, key=lambda z: (complex(z).real, complex(z).imag))


def items(value) -> list:
    assert isinstance(value, CalcList), value
    return sorted((to_float(x) for x in value.items), key=lambda z: (complex(z).real, complex(z).imag))


def system_sols(value, names: tuple) -> list:
    """Solutions of a system as sorted tuples of floats, in the order of ``names``."""
    out = []
    for alt in parts_or(value):
        assert not isinstance(alt, CalcLogic) or alt.op == "and", alt
        rels = alt.args if isinstance(alt, CalcLogic) else [alt]
        d = {ascii_form(Calculator().string(r.lhs)): to_float(r.rhs) for r in rels}
        out.append(tuple(d[n] for n in names))
    return sorted(out, key=lambda t: tuple((complex(z).real, complex(z).imag) for z in t))


def raises(text: str, code=None, **modes):
    with pytest.raises(CalcError) as info:
        ev(text, **modes)
    assert not isinstance(info.value, REFUSED), f"refused instead of the documented error: {info.value}"
    if code is not None:
        assert info.value.code == code, info.value
    return info.value


def approx(x, rel=2e-6):
    return pytest.approx(x, rel=rel, abs=1e-12)


# ================================================================================ solve
def test_solve_returns_boolean_or_of_equations():
    """RG p.65/172: solve(x^2-x-2=0,x) is the Boolean expression x=-1 or x=2 (not a list)."""
    v = ev("solve(x^2-x-2=0,x)")
    assert isinstance(v, CalcLogic) and v.op == "or"
    assert all(isinstance(p, CalcRel) and p.op == "=" and shown("x") == ascii_form(Calculator().string(p.lhs))
               for p in v.args)
    assert sols(v) == [-1, 2]


def test_solve_single_solution_is_one_equation():
    """RG p.173: solve(-sqrt(x)=-2,x) prints x=4 (a single equation)."""
    v = ev("solve(-sqrt(x)=-2,x)")
    assert isinstance(v, CalcRel) and v.op == "=" and to_float(v.rhs) == 4


def test_solve_no_solution_is_false():
    """RG p.173: 'false is returned when no real solutions are found': solve(x=x+1,x)."""
    assert ev("solve(x=x+1,x)") is False


def test_solve_identity_is_true():
    """RG p.173: 'true is returned if solve() can determine that any finite real value of Var
    satisfies the equation': solve(x=x,x)."""
    assert ev("solve(x=x,x)") is True


def test_solve_real_solutions_only():
    """RG p.38: solve(x^3=-1,x) gives x=-1 only (cSolve gives three solutions)."""
    assert sols(ev("solve(x^3=-1,x)")) == [-1]
    assert ev("solve(x^2+1=0,x)") is False


def test_solve_general_quadratic():
    """RG p.172: solve(a*x^2+b*x+c=0,x) gives the two branches of the quadratic formula."""
    calc = Calculator()
    calc.eval("rvw9:=solve(a*x^2+b*x+c=0,x)")
    v = calc.eval("rvw9|a=1 and b=-3 and c=2")
    # with numbers substituted the equations stay "x=1 or x=2"
    assert sols(v) == [1, 2]


def test_solve_exact_and_numeric_mixed():
    """RG p.172: solve((x-a)*e^x=-x*(x-a),x) gives x=a or x=-0.567143 (Auto mode: exact when concise,
    supplemented by an approximate search)."""
    v = ev("solve((x-a)*@e^(x)=-x*(x-a),x)")
    rhs = sorted(shown_value(p.rhs) for p in parts_or(v))
    assert "a" in rhs
    other = [p.rhs for p in parts_or(v) if shown_value(p.rhs) != "a"]
    assert len(other) == 1 and to_float(other[0]) == approx(-0.567143)


def shown_value(value) -> str:
    return ascii_form(Calculator().string(value))


def test_solve_linear_inequality():
    """RG p.172: solve(5*x-2>=2*x,x) gives x>=2/3."""
    v = ev("solve(5*x-2>=2*x,x)")
    assert isinstance(v, CalcRel) and v.op in GE and to_float(v.rhs) == approx(2 / 3)


def test_solve_inequality_with_negative_coefficient_flips():
    """RG p.172 (linear inequalities are solved explicitly): -2x<4 <=> x>-2."""
    v = ev("solve(-2*x<4,x)")
    assert isinstance(v, CalcRel) and v.op == ">" and to_float(v.rhs) == -2


def test_solve_not_equal():
    """RG p.173: solve(x^2/=9,x) is a conjunction of exclusions (printed inside
    '2*x-1<=1 and solve(x^2/=9,x)' as x/=-3 and ...)."""
    v = ev("solve(x^2/=9,x)")
    assert isinstance(v, CalcLogic) and v.op == "and"
    assert sorted(to_float(p.rhs) for p in v.args) == [-3, 3]
    assert all(p.op in NE for p in v.args)


def test_solve_interval_constraint():
    """RG p.172: solve(tan(x)=1/x,x)|x>0 and x<1 gives x=0.860334 (Radian);
    RG p.234: solve(x^2-1=0,x)|x>0 and x<2 gives x=1."""
    assert sols(ev("solve(tan(x)=1/x,x)|x>0 and x<1")) == [approx(0.860334)]
    assert sols(ev("solve(x^2-1=0,x)|x>0 and x<2")) == [1]


def test_solve_exclusion_constraint():
    """RG p.235: solve(x^2-1=0,x)|x/=1 gives x=-1."""
    assert sols(ev("solve(x^2-1=0,x)|x/=1")) == [-1]


def test_solve_constraint_excluding_everything_is_false():
    """RG p.172/173: the constraint restricts the solution interval; nothing left -> false."""
    assert ev("solve(x^2=4,x)|x>5") is False


def test_solve_fractional_powers_real_branch_in_real_mode():
    """RG p.173: 'In Real mode, fractional powers having odd denominators denote only the real
    branch': solve(x^(1/3)=-1,x) -> x=-1, solve(sqrt(x)=-2,x) -> false."""
    assert sols(ev("solve(x^(1/3)=-1,x)")) == [-1]
    assert ev("solve(sqrt(x)=-2,x)") is False


def test_solve_rectangular_mode_uses_principal_branch():
    """FINDING.  RG p.173: 'In Real mode, fractional powers having odd denominators denote only the
    real branch.  Otherwise, multiple branched expressions such as fractional powers ... denote
    only the principal branch.'  In Rectangular complex format (-1) is not a principal cube root
    value, so solve(x^(1/3)=-1,x) has no solution (as shown for the complex domain on RG p.39)."""
    assert ev("solve(x^(1/3)=-1,x)", cplx="rect") is False
    assert items(ev("zeros(x^(1/3)+1,x)", cplx="rect")) == []


def test_solve_first_argument_must_be_equation():
    """RG p.265, error 320: 'First argument of solve or cSolve must be an equation or inequality'."""
    raises("solve(x^2-2,x)", 320)
    raises("cSolve(x^2-2,x)", 320)


def test_solve_variable_must_be_a_variable():
    """RG p.262, error 140 'Argument must be a variable name'."""
    raises("solve(x^2=4,2)", 140)


def test_solve_cancelled_common_factor_gives_limit_solution():
    """FINDING.  RG p.172: 'Due to default cancellation of the greatest common divisor from the
    numerator and denominator of ratios, solutions might be solutions only in the limit from one
    or both sides' (example: (x+1)*(x-1)/(x-1)+x-3 is 2*x-2).  (x^2-1)/(x-1) is x+1 on the
    calculator, so solve((x^2-1)/(x-1)=2,x) gives x=1."""
    assert sols(ev("solve((x+1)*(x-1)/(x-1)+x-3=0,x)")) == [1]
    assert sols(ev("solve((x^2-1)/(x-1)=2,x)")) == [1]


def test_solve_decimal_double_root_listed_once():
    """FINDING.  RG p.172/203: solve() returns the candidate solutions, zeros() the list of
    candidate values; a double root is one solution (only polyRoots() repeats multiple roots,
    RG p.136: polyRoots(x^2+2*x+1,x) = {-1,-1}).  This must not depend on decimal coefficients."""
    assert items(ev("zeros((x-1)^2,x)")) == [1]
    assert sols(ev("solve((x-1.5)^2=0,x)")) == [approx(1.5)]
    assert items(ev("zeros(x^2-3.*x+2.25,x)")) == [approx(1.5)]


def test_solve_system_with_and():
    """RG p.173: solve(y=x^2-2 and x+2*y=-1,{x,y}) gives x=-3/2 and y=1/4 or x=1 and y=-1."""
    v = ev("solve(y=x^2-2 and x+2*y=-1,{x,y})")
    assert system_sols(v, ("x", "y")) == [(-1.5, 0.25), (1.0, -1.0)]


def test_solve_system_variables_as_separate_arguments():
    """RG p.173: solve(Eqn1 and Eqn2, VarOrGuess1, VarOrGuess2)."""
    v = ev("solve(y=x^2-2 and x+2*y=-1,x,y)")
    assert system_sols(v, ("x", "y")) == [(-1.5, 0.25), (1.0, -1.0)]


def test_solve_system_as_lists():
    """RG p.173: solve({Eqn1,Eqn2},{VarOrGuess1,VarOrGuess2})."""
    v = ev("solve({x+y=0,x-y=5},{x,y})")
    assert system_sols(v, ("x", "y")) == [(2.5, -2.5)]


def test_solve_system_with_parameter():
    """RG p.174: two circles of radius r: x=r/2 and y=sqrt(3)*r/2 or x=r/2 and y=-sqrt(3)*r/2."""
    calc = Calculator()
    calc.eval("rvw9:=solve(x^2+y^2=r^2 and (x-r)^2+y^2=r^2,{x,y})")
    v = calc.eval("rvw9|r=2")
    assert system_sols(v, ("x", "y")) == [(1.0, approx(-math.sqrt(3))), (1.0, approx(math.sqrt(3)))]


def test_solve_system_linear_in_solution_variables():
    """RG p.175: solve(x+e^z*y=1 and x-y=sin(z),{x,y}) gives
    x=(e^z*sin(z)+1)/(e^z+1) and y=-(sin(z)-1)/(e^z+1)."""
    calc = Calculator()
    calc.eval("rvw9:=solve(x+@e^(z)*y=1 and x-y=sin(z),{x,y})")
    v = calc.eval("rvw9|z=0.7")
    ez, sz = math.exp(0.7), math.sin(0.7)
    assert system_sols(v, ("x", "y")) == [(approx((ez * sz + 1) / (ez + 1)), approx(-(sz - 1) / (ez + 1)))]


def test_solve_inconsistent_system_is_false():
    """RG p.173: false when no real solutions are found."""
    assert ev("solve(x+y=1 and x+y=2,x,y)") is False


def test_solve_system_respects_constraint():
    """FINDING.  RG p.172: 'Use the constraint ("|") operator to restrict the solution interval
    and/or other variables that occur in the equation'.  For a system the emulator silently
    ignores the constraint and returns both intersection points."""
    v = ev("solve(x^2+y^2=1 and y=x,x,y)|x>0")
    r = math.sqrt(0.5)
    assert system_sols(v, ("x", "y")) == [(approx(r), approx(r))]


def test_zeros_system_respects_constraint():
    """FINDING.  RG p.204 with p.172/235: constraints restrict the candidates of zeros() too."""
    v = ev("zeros({x^2+y^2-1,y-x},{x,y})|x>0")
    assert isinstance(v, CalcMatrix) and v.nrows == 1
    assert to_float(v.rows[0][0]) == approx(math.sqrt(0.5))


# =============================================================================== cSolve
def test_csolve_cubic():
    """RG p.38: cSolve(x^3=-1,x) gives x=1/2+sqrt(3)/2*i or x=1/2-sqrt(3)/2*i or x=-1."""
    got = sols(ev("cSolve(x^3=-1,x)"))
    want = sorted([-1, complex(0.5, -math.sqrt(3) / 2), complex(0.5, math.sqrt(3) / 2)],
                  key=lambda z: (complex(z).real, complex(z).imag))
    assert len(got) == 3
    for g, w in zip(got, want):
        assert complex(g) == pytest.approx(complex(w), abs=1e-12)


def test_csolve_works_in_real_complex_format():
    """RG p.38: 'Even if Equation is real, cSolve() allows non-real results in Real result
    Complex Format.'"""
    got = sols(ev("cSolve(x^2+1=0,x)", cplx="real"))
    assert [complex(z) for z in got] == [complex(0, -1), complex(0, 1)]


def test_csolve_principal_branch_of_fractional_powers():
    """RG p.39: cSolve(x^(1/3)=-1,x) is false while solve(x^(1/3)=-1,x) is x=-1."""
    assert ev("cSolve(x^(1/3)=-1,x)") is False


def test_csolve_polynomial_system():
    """RG p.40: cSolve(u*v-u=v and v^2=-u,{u,v}) has the three solutions shown for cZeros on
    RG p.44: (0,0), (1/2-sqrt(3)/2 i, 1/2+sqrt(3)/2 i), (1/2+sqrt(3)/2 i, 1/2-sqrt(3)/2 i)."""
    got = system_sols(ev("cSolve(u*v-u=v and v^2=-u,{u,v})"), ("u", "v"))
    s = math.sqrt(3) / 2
    want = [(0, 0), (complex(0.5, -s), complex(0.5, s)), (complex(0.5, s), complex(0.5, -s))]
    assert len(got) == 3
    for g, w in zip(got, want):
        assert complex(g[0]) == pytest.approx(complex(w[0]), abs=1e-12)
        assert complex(g[1]) == pytest.approx(complex(w[1]), abs=1e-12)


def _csolve_linear_complex(cplx: str):
    calc = Calculator(cplx=cplx)
    calc.eval("rvw9:=cSolve(u+v=@e^(w) and u-v=@i,{u,v})")
    got = system_sols(calc.eval("rvw9|w=0.3"), ("u", "v"))
    e = math.exp(0.3)
    assert len(got) == 1
    assert complex(got[0][0]) == pytest.approx(complex(e / 2, 0.5), abs=1e-12)
    assert complex(got[0][1]) == pytest.approx(complex(e / 2, -0.5), abs=1e-12)


def test_csolve_linear_system_with_complex_constant():
    """RG p.40: cSolve(u+v=e^w and u-v=i,{u,v}) gives u=(e^w+i)/2 and v=(e^w-i)/2."""
    _csolve_linear_complex("rect")


def test_csolve_result_can_be_reused_in_real_format():
    """FINDING.  RG p.38: 'cSolve() allows non-real results in Real result Complex Format', and a
    stored result that already contains i is complex *input* when it is used again.  In the
    emulator 'u=(x+i)/2|x=3' works when typed directly, but the same equation recalled from a
    variable (s:=cSolve(...): s|w=0.3) raises error 800 'Non-real result'."""
    assert complex(to_float(ev("right(u=(x+@i)/2|x=3)"))) == complex(1.5, 0.5)
    assert complex(to_float(ev("rvw9:=(u=(x+@i)/2):right(rvw9|x=3)"))) == complex(1.5, 0.5)
    _csolve_linear_complex("real")


# ======================================================================== zeros / cZeros
def test_zeros_returns_list():
    """RG p.203: zeros(Expr,Var) => list; it is exp►list(solve(Expr=0,Var),Var)."""
    v = ev("zeros(x^2-x-2,x)")
    assert isinstance(v, CalcList) and items(v) == [-1, 2]


def test_zeros_general_quadratic():
    """RG p.203: zeros(a*x^2+b*x+c,x) = {(sqrt(b^2-4ac)-b)/(2a), -(sqrt(b^2-4ac)+b)/(2a)}."""
    calc = Calculator()
    calc.eval("rvw9:=zeros(a*x^2+b*x+c,x)")
    assert items(calc.eval("rvw9|a=1 and b=-3 and c=2")) == [1, 2]


def test_zeros_no_real_zero_is_empty_list():
    """RG p.203 with p.173: no real solution -> solve() is false -> zeros() is { }."""
    v = ev("zeros(x^2+1,x)")
    assert isinstance(v, CalcList) and len(v) == 0


def test_czeros_includes_non_real_zeros():
    """RG p.44: cZeros() is exp►list(cSolve(Expr=0,Var),Var)."""
    assert [complex(z) for z in items(ev("cZeros(x^2+1,x)"))] == [complex(0, -1), complex(0, 1)]


def test_czeros_quintic_numeric():
    """RG p.44 (Display Digits Fix 3): cZeros(x^5+4x^4+5x^3-6x-3,x) =
    {-1.114+1.073i, -1.114-1.073i, -2.125, -0.612, 0.965}."""
    got = [complex(z) for z in items(ev("cZeros(x^5+4*x^4+5*x^3-6*x-3,x)"))]
    want = sorted([complex(-1.114, 1.073), complex(-1.114, -1.073), -2.125, -0.612, 0.965],
                  key=lambda z: (complex(z).real, complex(z).imag))
    assert len(got) == 5
    for g, w in zip(got, want):
        assert g == pytest.approx(complex(w), abs=6e-4)


def test_zeros_with_constraint():
    """RG p.235: exclusions/intervals apply to zeros() as well."""
    assert items(ev("zeros(x^2-4,x)|x>0")) == [2]
    assert items(ev("zeros(x^2-4,x)|x/=2")) == [-2]


def test_zeros_system_is_matrix_one_row_per_zero():
    """RG p.204: zeros({x^2+y^2-r^2,(x-r)^2+y^2-r^2},{x,y}) =
    [r/2, -sqrt(3)*r/2; r/2, sqrt(3)*r/2]; 'Each row ... represents an alternate zero, with the
    components ordered the same as the varOrGuess list'."""
    calc = Calculator()
    calc.eval("rvw9:=zeros({x^2+y^2-r^2,(x-r)^2+y^2-r^2},{x,y})")
    m = calc.eval("rvw9|r=2")
    assert isinstance(m, CalcMatrix) and (m.nrows, m.ncols) == (2, 2)
    rows = sorted((to_float(a), to_float(b)) for a, b in m.rows)
    assert rows == [(1.0, approx(-math.sqrt(3))), (1.0, approx(math.sqrt(3)))]


def test_zeros_system_row_extraction():
    """RG p.204: 'To extract a row, index the matrix by [row]' (a one-row matrix)."""
    calc = Calculator()
    calc.eval("rvw9:=zeros({x+y,x-y-5},{x,y})")
    row = calc.eval("rvw9[1]")
    assert isinstance(row, CalcMatrix) and (row.nrows, row.ncols) == (1, 2)
    assert [to_float(c) for c in row.rows[0]] == [2.5, -2.5]


def test_czeros_system():
    """RG p.44: cZeros({u*v-u-v,v^2+u},{u,v}) = [0,0; 1/2-sqrt(3)/2 i, 1/2+sqrt(3)/2 i;
    1/2+sqrt(3)/2 i, 1/2-sqrt(3)/2 i]."""
    m = ev("cZeros({u*v-u-v,v^2+u},{u,v})")
    assert isinstance(m, CalcMatrix) and (m.nrows, m.ncols) == (3, 2)
    got = sorted(((complex(to_float(a)), complex(to_float(b))) for a, b in m.rows),
                 key=lambda t: (t[0].real, t[0].imag))
    s = math.sqrt(3) / 2
    want = [(0j, 0j), (complex(0.5, -s), complex(0.5, s)), (complex(0.5, s), complex(0.5, -s))]
    for g, w in zip(got, want):
        assert g[0] == pytest.approx(w[0], abs=1e-12) and g[1] == pytest.approx(w[1], abs=1e-12)


def test_zeros_needs_a_variable():
    """RG p.262, error 140."""
    raises("zeros(x^2-4,5)", 140)


# =============================================================================== nSolve
def test_nsolve_returns_a_number():
    """RG p.127: nSolve(x^2+5*x-25=9,x) = 3.84429 (a number, not 'x=...')."""
    v = ev("nSolve(x^2+5*x-25=9,x)")
    assert not isinstance(v, (CalcRel, CalcLogic, str, bool))
    assert to_float(v) == approx(3.84429)


def test_nsolve_guess_selects_solution():
    """RG p.127: nSolve(x^2=4,x=-1) = -2. and nSolve(x^2=4,x=1) = 2. (decimal results)."""
    assert num("nSolve(x^2=4,x=-1)") == approx(-2)
    assert num("nSolve(x^2=4,x=1)") == approx(2)
    assert shown("nSolve(x^2=4,x=1)") == "2."


def test_nsolve_constraint():
    """RG p.128: nSolve(x^2+5*x-25=9,x)|x<0 = -8.84429 and
    nSolve(((1+r)^24-1)/r=26,r)|r>0 and r<0.25 = 0.006886."""
    assert num("nSolve(x^2+5*x-25=9,x)|x<0") == approx(-8.84429)
    assert num("nSolve(((1+r)^24-1)/r=26,r)|r>0 and r<0.25") == pytest.approx(0.006886, abs=6e-7)


def test_nsolve_bounds_as_arguments():
    """RG p.127: nSolve(Equation,Var[=Guess],lowBound,upBound)."""
    assert num("nSolve(x^2=4,x,0,5)") == approx(2)
    assert num("nSolve(x^2=4,x,-5,0)") == approx(-2)
    assert num("nSolve(x^2=4,x=10,-5,-1)") == approx(-2)


def test_nsolve_no_solution_string():
    """RG p.128: nSolve(x^2=-1,x) returns the string "No solution found"."""
    v = ev("nSolve(x^2=-1,x)")
    assert isinstance(v, str) and v == "No solution found"


def test_nsolve_no_solution_inside_bounds():
    """RG p.127/128: the search is restricted to the bounds; no root of x^2=4 in [3,5]."""
    assert ev("nSolve(x^2=4,x,3,5)") == "No solution found"


def test_nsolve_bounds_in_wrong_order():
    """RG p.263, error 170 'Bound: The lower bound must be less than the upper bound'."""
    raises("nSolve(x^2=4,x,5,0)", 170)


def test_nsolve_other_undefined_variable():
    """RG p.265, error 310: the equation 'cannot contain a non-valued variable other than the
    variable of interest'."""
    raises("nSolve(x^2=a,x)", 310)


def test_nsolve_first_argument_must_be_equation():
    """RG p.265, error 310: 'The first argument of nSolve must be an equation in a single
    variable'."""
    raises("nSolve(x^2-4,x)", 310)


def test_nsolve_in_degree_mode():
    """RG p.127 (iterative real solution) with the Degree angle mode: sin(x)=0.5 -> 30."""
    assert num("nSolve(sin(x)=0.5,x)", angle="deg") == approx(30)


# ============================================================================== linSolve
@pytest.mark.parametrize("text,expected", [
    ("linSolve({2*x+4*y=3,5*x-3*y=7},{x,y})", [37 / 26, 1 / 26]),
    ("linSolve({2*x=3,5*x-3*y=7},{x,y})", [3 / 2, 1 / 6]),
    ("linSolve({apple+4*pear=23,5*apple-pear=17},{apple,pear})", [13 / 3, 14 / 3]),
    ("linSolve({apple*4+pear/3=14,-apple+pear=6},{apple,pear})", [36 / 13, 114 / 13]),
])
def test_linsolve_guide_examples(text, expected):
    """RG p.103: the four worked examples; the result is a list in the order of the variables."""
    v = ev(text)
    assert isinstance(v, CalcList)
    assert [to_float(x) for x in v.items] == [approx(e) for e in expected]


@pytest.mark.parametrize("text", [
    "linSolve(2*x+4*y=3 and 5*x-3*y=7,x,y)",
    "linSolve({2*x+4*y=3,5*x-3*y=7},x,y)",
    "linSolve(2*x+4*y=3 and 5*x-3*y=7,{x,y})",
])
def test_linsolve_argument_forms(text):
    """RG p.103: equations joined by 'and' or as a list; variables as arguments or as a list."""
    assert [to_float(x) for x in ev(text).items] == [approx(37 / 26), approx(1 / 26)]


def test_linsolve_exact_result():
    """RG p.103: the results are exact fractions (37/26, 1/26)."""
    assert shown("linSolve({2*x+4*y=3,5*x-3*y=7},{x,y})") == "{37/26,1/26}"


def test_linsolve_inconsistent_is_argument_error():
    """RG p.103: 'evaluating linSolve(x=1 and x=2,x) produces an "Argument Error" result'
    (error 1250, RG p.270)."""
    raises("linSolve(x=1 and x=2,x)", 1250)


def test_linsolve_nonlinear_is_argument_error():
    """RG p.103: 'The first argument must evaluate to a system of linear equations or a single
    linear equation.  Otherwise, an argument error occurs.'"""
    raises("linSolve(x^2=1,x)", 1250)


# ============================================================================ derivative
def test_derivative_basic_and_order():
    """RG p.5/6: d(x^3,x)=3x^2, second derivative 6x."""
    agree("derivative(x^3,x)", "3*x^2", [{"x": 1.3}, {"x": -2.1}])
    agree("derivative(x^3,x,2)", "6*x", [{"x": 1.3}, {"x": -2.1}])


def test_derivative_at_a_point_with_constraint_operator():
    """RG p.5/6 and p.223 ('a value specified by the constraint operator is substituted into the
    result'): d(x^3,x)|x=3 = 27, second derivative 18, third derivative 6."""
    assert num("derivative(x^3,x)|x=3") == 27
    assert num("derivative(x^3,x,2)|x=3") == 18
    assert num("derivative(x^3,x,3)|x=3") == 6


def test_derivative_nested_partial():
    """RG p.222: d(d(x^2*y^3,x),y) = 6*y^2*x."""
    agree("derivative(derivative(x^2*y^3,x),y)", "6*y^2*x", [{"x": 1.3, "y": 0.7}])


def test_derivative_of_list():
    """RG p.222: d({x^2,x^3,x^4},x) = {2x, 3x^2, 4x^3}."""
    calc = Calculator()
    calc.eval("rvw9:=derivative({x^2,x^3,x^4},x)")
    v = calc.eval("rvw9|x=2")
    assert isinstance(v, CalcList) and [to_float(e) for e in v.items] == [4, 12, 32]


def test_derivative_of_matrix():
    """RG p.222: d(Matrix1,Var[,Order]) => matrix."""
    calc = Calculator()
    calc.eval("rvw9:=derivative([x^2,x^3;x,1],x)")
    m = calc.eval("rvw9|x=2")
    assert isinstance(m, CalcMatrix) and [[to_float(c) for c in r] for r in m.rows] == [[4, 12], [1, 0]]


def test_derivative_negative_order_is_antiderivative():
    """RG p.222: 'If the order is less than zero, the result will be an anti-derivative.'"""
    calc = Calculator()
    calc.eval("rvw9:=derivative(x^3,x,-1)")
    assert to_float(calc.eval("derivative(rvw9,x)|x=1.7")) == approx(1.7 ** 3)


def test_derivative_order_must_be_integer():
    """RG p.222: 'Order, if included, must be an integer.'"""
    with pytest.raises(CalcError):
        ev("derivative(x^3,x,1.5)")


def test_derivative_stored_value_is_substituted_into_result():
    """RG p.222-223: the first argument is simplified without recalling a stored value of Var;
    'If the variable from step 1 has a stored value ..., substitute that value into the result
    from step 3': x:=3, d(x^2,x) = 6 (not 0)."""
    assert num("x:=3:derivative(x^2,x)") == 6


def test_derivative_variable_argument_must_be_variable():
    """RG p.262, error 140 'Argument must be a variable name'."""
    raises("derivative(x^2,3)", 140)
    raises("derivative(x^2,x+1)", 140)


def test_derivative_parameter_holding_the_symbol():
    """RG p.222 step 1: 'Simplify the second argument only to the extent that it does not lead
    to a non-variable' - a parameter that holds the symbol t differentiates with respect to t."""
    agree("rvwf(t^3,t)", "3*t^2", [{"t": 1.3}],
          setup="Define rvwf(zzf,zzv)=Func:Return derivative(zzf,zzv):EndFunc")


def test_derivative_degree_mode_factor():
    """RG p.188 ('Degree-mode scaling by pi/180'): in Degree mode d(sin(x),x) = pi/180*cos(x)."""
    assert num("derivative(sin(x),x)|x=60", angle="deg") == approx(math.pi / 180 * 0.5)
    assert num("derivative(cos(x),x)|x=30", angle="deg") == approx(-math.pi / 180 * 0.5)
    assert num("derivative(sin(x),x,2)|x=90", angle="deg") == approx(-(math.pi / 180) ** 2)


def test_derivative_arctan_degree_mode():
    """Degree mode: arctan returns degrees, so d(arctan(x),x) = 180/pi/(1+x^2) (RG p.184:
    'The result is returned as a degree, gradian or radian angle, according to the current
    angle mode setting')."""
    assert num("derivative(arctan(x),x)|x=1", angle="deg") == approx(90 / math.pi)


def test_derivative_radian_function_called_from_degree_document():
    """RG p.163-164: setMode inside a function is temporary; a function that sets Radian mode
    differentiates the caller's sin(x) as a radian sine."""
    setup = "Define rvwf(zzf,zzv)=Func:Local zzmo:zzmo:=setMode(2,1):Return derivative(zzf,zzv):EndFunc"
    calc = Calculator(angle="deg")
    calc.eval(setup)
    assert ascii_form(calc.string(calc.eval("rvwf(sin(x),x)"))) == "cos(x)"
    # ... while the document itself is in Degree mode
    assert to_float(calc.eval("derivative(sin(x),x)|x=0")) == approx(math.pi / 180)


def test_derivative_exp_example():
    """RG p.65 (exp()): d(e^x+e^(-x),x) = 2*sinh(x)."""
    agree("derivative(@e^(x)+@e^(-x),x)", "2*sinh(x)", [{"x": 0.6}])


def test_derivative_of_abs_at_zero_is_not_zero():
    """FINDING.  d(abs(x),x) is sign(x); RG p.166 shows sign({-3,0,3}) = {-1, ±1, 1} in Real mode,
    i.e. sign(0) is not 0, and nDerivative(|x|,x)|x=0 is undef (RG p.121).  The emulator itself
    refuses sign(0), but the substitution into the derivative leaks sympy's sign(0)=0."""
    try:
        v = ev("derivative(abs(x),x)|x=0")
    except REFUSED:
        return
    assert is_undef(v) or shown_value(v) not in ("0", "0."), "d(|x|,x) at 0 must not be 0"


def test_second_derivative_of_abs_uses_only_builtin_functions():
    """FINDING (low).  The result of d() must be an expression of device functions (RG p.222:
    '=> expression'); the emulator answers d(abs(x),x,2) with 2*diracdelta(x), a function that
    does not exist on the calculator (the device gives 0)."""
    try:
        s = shown("derivative(abs(x),x,2)")
    except REFUSED:
        return
    assert "dirac" not in s.lower()


# ============================================================================== integral
def test_integral_indefinite_without_constant():
    """RG p.223: integral(x^2,x) = x^3/3 ('A symbolic constant of integration is omitted')."""
    assert num("integral(x^2,x)|x=0") == 0
    agree("integral(x^2,x)", "x^3/3", [{"x": 1.3}])


def test_integral_with_constant_argument():
    """RG p.223: integral(a*x^2,x,c) = a*x^3/3+c."""
    agree("integral(a*x^2,x,c)", "a*x^3/3+c", [{"x": 1.3, "a": 0.7, "c": 5}])


def test_integral_definite_symbolic_bounds():
    """RG p.223: integral(x^2,x,a,b) = b^3/3-a^3/3."""
    agree("integral(x^2,x,a,b)", "b^3/3-a^3/3", [{"a": 0.4, "b": 1.9}])


def test_integral_reversed_bounds():
    """RG p.223 formula: integral from 2 to 1 is the negative of the integral from 1 to 2."""
    assert num("integral(x^2,x,2,1)") == approx(-7 / 3)


def test_integral_returns_itself_for_unknown_pieces():
    """RG p.224: integral(b*e^(-x^2)+a/(x^2+a^2),x) = b*integral(e^(-x^2),x)+arctan(x/a)."""
    s = shown("integral(b*@e^(-x^2)+a/(x^2+a^2),x)")
    assert "integral(" in s and "arctan(x/a)" in s


def test_integral_numeric_when_no_antiderivative():
    """RG p.224: integral(e^(-x^2),x,-1,1) = 1.49365 (approximate result)."""
    assert num("integral(@e^(-x^2),x,-1,1)", calc="approx") == approx(1.49365)
    assert num("integral(@e^(-x^2),x,-1,1)") == approx(1.49365)


def test_integral_nested():
    """RG p.224: integral(integral(ln(x+y),y,0,x),x,0,a) = a^2*ln(a)/2 + a^2*(4*ln(2)-3)/4."""
    agree("integral(integral(ln(x+y),y,0,x),x,0,a)", "a^2*ln(a)/2+a^2*(4*ln(2)-3)/4", [{"a": 2}, {"a": 0.5}])


def test_integral_improper():
    """RG p.223-224 (limits may be infinite; a limit is determined): convergent and divergent."""
    assert num("integral(1/x^2,x,1,infinity)") == 1
    assert num("integral(@e^(-x),x,0,infinity)") == 1
    assert num("integral(1/x,x,1,infinity)") == math.inf
    assert num("integral(1/sqrt(x),x,0,1)") == 2


def test_integral_subdivides_at_kinks():
    """RG p.224: 'an attempt is made to locate any discontinuities or discontinuous derivatives
    in the interval ... and to subdivide the interval at those places': exact 5/2."""
    assert shown("integral(abs(x),x,-1,2)") == "5/2"


def test_integral_degree_mode():
    """Degree mode: the integral of sin(x degrees) from 0 to 180 is 360/pi."""
    assert num("integral(sin(x),x,0,180)", angle="deg") == approx(360 / math.pi)


def test_integral_stored_parameter_is_used():
    """Normal evaluation of the first argument: a stored value of another variable is used."""
    assert num("a:=2:integral(a*x,x,0,1)") == 1


def test_integral_variable_must_be_variable():
    """RG p.262, error 140."""
    raises("integral(x,x^2)", 140)


def test_integral_approximate_mode_kink_accuracy():
    """FINDING.  RG p.224: in Approximate mode numerical integration is tried first, with the
    interval subdivided at discontinuous derivatives; RG p.123: 'The goal is six significant
    digits'.  The emulator returns 2.49982 for the integral of |x| over [-1,2] (exact 2.5)."""
    assert num("integral(abs(x),x,-1,2)", calc="approx") == pytest.approx(2.5, rel=2e-6)


def test_integral_through_a_pole_is_not_a_finite_number():
    """FINDING.  RG p.224: discontinuities inside Lower<Var<Upper are located and the interval is
    subdivided; 1/(x-1) has a non-integrable pole at x=1, so the integral over [0,3] is not a
    finite number (the device answers undef).  The emulator returns the number 117.6."""
    try:
        v = ev("integral(1/(x-1),x,0,3)")
    except REFUSED:
        return
    assert is_undef(v) or math.isinf(to_float(v)), shown_value(v)


def test_integral_of_tan_through_its_pole_is_not_a_finite_number():
    """FINDING.  Same rule (RG p.224): tan(x) has a pole at pi/2 inside [0,2]; the emulator
    returns -1.92235 (neither the principal value 0.8767 nor undef)."""
    try:
        v = ev("integral(tan(x),x,0,2)")
    except REFUSED:
        return
    assert is_undef(v) or math.isinf(to_float(v)), shown_value(v)


def test_integral_divergent_in_approximate_mode():
    """FINDING.  RG p.224: in Approximate mode 'Anti-derivatives are sought only where such
    numerical integration is inapplicable or fails'.  The integral of 1/x over [0,1] diverges
    (Auto mode: infinity); the emulator returns the number 44.0904 in Approximate mode."""
    try:
        v = ev("integral(1/x,x,0,1)", calc="approx")
    except REFUSED:
        return
    assert is_undef(v) or math.isinf(to_float(v)), shown_value(v)


def test_integral_decimal_bound_gives_decimal_result():
    """FINDING (low).  Auto mode: a floating-point number in the input gives a floating-point
    result (RG p.140: 'The floating-point number (9.) in m1 causes results to be calculated in
    floating-point form').  integral(x^2,x,0,1.) is 0.333333 in the emulator, but
    integral(x^2,x,0.,1) stays the exact 1/3."""
    assert shown("integral(x^2,x,0,1.)") == "0.333333"
    assert shown("integral(x^2,x,0.,1)") == "0.333333"


def test_integral_one_over_x_is_valid_for_negative_x():
    """FINDING (low; device behaviour, the guide only hints at it).  RG p.223: 'piecewise constant
    expressions are sometimes added to make an anti-derivative valid over a larger interval than
    the usual formula' - the calculator returns ln(|x|) for the anti-derivative of 1/x, which is
    real for x<0.  The emulator returns ln(x) and raises 'Non-real result' at x=-2."""
    calc = Calculator()
    calc.eval("rvw9:=integral(1/x,x)")
    assert to_float(calc.eval("rvw9|x=-2")) == approx(math.log(2))


def test_integral_result_can_always_be_displayed():
    """FINDING (low).  The integral of |x-a| over [0,3] depends on the parameter a; the emulator
    returns an internal sympy Min/Max expression that string() cannot print instead of refusing
    (NotEmulated) or returning a Basic expression."""
    calc = Calculator()
    try:
        v = calc.eval("integral(abs(x-a),x,0,3)")
    except REFUSED:
        return
    calc.string(v)          # must not raise


# ================================================================================= limit
@pytest.mark.parametrize("text,expected", [
    ("limit(2*x+3,x,5)", 13),
    ("limit(1/x,x,0,1)", math.inf),
    ("limit(sin(x)/x,x,0)", 1),
    ("limit((1+1/n)^n,n,infinity)", math.e),
])
def test_limit_template_examples(text, expected):
    """RG p.7 (Limit template examples)."""
    assert num(text) == approx(expected)


def test_limit_symbolic_result():
    """RG p.7: lim((sin(x+h)-sin(x))/h, h, 0) = cos(x)."""
    agree("limit((sin(x+h)-sin(x))/h,h,0)", "cos(x)", [{"x": 0.6}])


def test_limit_direction():
    """RG-DE p.108: 'Richtung: negativ=von links, positiv=von rechts, ansonsten=beide'."""
    assert num("limit(1/x,x,0,-1)") == -math.inf
    assert num("limit(1/x,x,0,1)") == math.inf
    assert num("limit(abs(x)/x,x,0,-1)") == -1
    assert num("limit(abs(x)/x,x,0,2.5)") == 1


def test_limit_two_sided_not_unique_is_undef():
    """RG-DE p.108: limit() returns undef when no unique limit can be determined; direction
    0 / omitted means both sides."""
    assert is_undef(ev("limit(1/x,x,0)"))
    assert is_undef(ev("limit(1/x,x,0,0)"))
    assert is_undef(ev("limit(abs(x)/x,x,0)"))


def test_limit_at_infinity_is_one_sided():
    """RG-DE p.108: limits at +infinity and -infinity are always converted to one-sided limits
    from the finite side."""
    assert num("limit(1/x,x,infinity)") == 0
    assert num("limit(@e^x,x,-infinity)") == 0
    assert num("limit((2*x^2+1)/(x^2-1),x,infinity)") == 2
    assert num("limit(x^3,x,-infinity)") == -math.inf


def test_limit_removable_singularity():
    """RG-DE p.109: limit() works with methods like L'Hopital's rule."""
    assert num("limit((x^2-1)/(x-1),x,1)") == 2


def test_limit_of_list():
    """RG-DE p.108: limit(List1,Var,Point[,Direction]) => list."""
    v = ev("limit({x,x^2},x,2)")
    assert isinstance(v, CalcList) and [to_float(e) for e in v.items] == [2, 4]


def test_limit_unknown_parameter_is_undef():
    """RG-DE p.110: limit(a^x,x,infinity) = undef (constraints on a are needed)."""
    assert is_undef(ev("limit(a^x,x,infinity)"))


def test_limit_degree_mode():
    """Degree mode: sin(x)/x -> pi/180 for x -> 0."""
    assert num("limit(sin(x)/x,x,0)", angle="deg") == approx(math.pi / 180)


def test_lim_alias():
    """RG-DE p.108 heading 'limit() oder lim()'."""
    assert num("lim(x^2,x,3)") == 9


def test_limit_as_substitution_with_parameter_variable():
    """Library idiom (CONVENTIONS.md): limit(zzf,zzv,zzx0) evaluates at a point when the
    variable is held in a parameter; RG p.222 step 1 applies to the variable argument."""
    assert num("Define rvwf(zzf,zzv)=Func:Return limit(zzf,zzv,2):EndFunc:rvwf(t^2+1,t)") == 5


# ================================================================ tangentLine / normalLine
def test_tangentline_examples():
    """RG p.185: tangentLine(x^2,x,1) = 2x-1; tangentLine((x-3)^2-4,x=3) = -4."""
    agree("tangentLine(x^2,x,1)", "2*x-1", [{"x": 0.3}, {"x": 4}])
    assert num("tangentLine((x-3)^2-4,x=3)") == -4


def test_tangentline_vertical_tangent_is_equation():
    """RG p.185: tangentLine(x^(1/3),x=0) = 'x=0'."""
    v = ev("tangentLine(x^(1/3),x=0)")
    assert isinstance(v, CalcRel) and v.op == "=" and shown_value(v.lhs) == "x" and to_float(v.rhs) == 0


def test_tangentline_no_tangent_is_undef():
    """RG p.185: tangentLine(sqrt(x^2-4),x=2) = undef."""
    assert is_undef(ev("tangentLine(sqrt(x^2-4),x=2)"))


def test_tangentline_defined_variable():
    """RG p.185: 'x:=3: tangentLine(x^2,x,1)' = 5."""
    assert num("x:=3:tangentLine(x^2,x,1)") == 5


def test_tangentline_defined_variable_constant_function_is_false():
    """FINDING (low).  RG p.185: 'Make sure that the independent variable is not defined.  For
    example, If f1(x):=5 and x:=3, then tangentLine(f1(x),x,2) returns "false."'"""
    assert ev("Define f1(x)=5:x:=3:tangentLine(f1(x),x,2)") is False


def test_normalline_defined_variable_constant_function_is_false():
    """RG p.125: 'If f1(x):=5 and x:=3, then normalLine(f1(x),x,2) returns "false."'"""
    assert ev("Define f1(x)=5:x:=3:normalLine(f1(x),x,2)") is False


def test_tangentline_at_a_kink_has_no_tangent():
    """FINDING.  |x| has no tangent at 0 (left slope -1, right slope 1); RG p.185 shows undef
    when there is no tangent (tangentLine(sqrt(x^2-4),x=2)) and RG p.125 undef for
    normalLine(sqrt(|x|),x=0).  The emulator returns the line 0 because sympy's sign(0) is 0."""
    try:
        v = ev("tangentLine(abs(x),x,0)")
    except REFUSED:
        return
    assert is_undef(v), shown_value(v)


def test_normalline_at_a_kink_has_no_normal():
    """FINDING.  Same case for normalLine(abs(x),x,0): the emulator returns the equation x=0."""
    try:
        v = ev("normalLine(abs(x),x,0)")
    except REFUSED:
        return
    assert is_undef(v), shown_value(v)


def test_tangentline_complex_valued_function_is_domain_error():
    """FINDING (low).  RG p.269, error 1220: 'Domain error: The tangentLine and normalLine
    functions support real-valued functions only.'  The emulator returns undef."""
    raises("tangentLine(@i*x,x,1)", 1220, cplx="rect")


def test_normalline_examples():
    """RG p.125: normalLine(x^2,x,1) = 3/2-x/2; normalLine((x-3)^2-4,x,3) = 'x=3';
    normalLine(x^(1/3),x=0) = 0; normalLine(sqrt(|x|),x=0) = undef."""
    agree("normalLine(x^2,x,1)", "3/2-x/2", [{"x": 0.3}, {"x": 4}])
    v = ev("normalLine((x-3)^2-4,x,3)")
    assert isinstance(v, CalcRel) and v.op == "=" and to_float(v.rhs) == 3
    assert num("normalLine(x^(1/3),x=0)") == 0
    assert is_undef(ev("normalLine(sqrt(abs(x)),x=0)"))


def test_tangentline_degree_mode():
    """Degree mode: the slope of sin at 0 is pi/180."""
    assert at("tangentLine(sin(x),x,0)", {"x": 90}, angle="deg") == approx(math.pi / 2)


# ========================================================= arcLen / avgRC / nDerivative / nInt
def test_arclen_examples():
    """RG p.15: arcLen(cos(x),x,0,pi) = 3.8202; arcLen({sin(x),cos(x)},x,0,pi) = {3.8202,3.8202}."""
    assert num("arcLen(cos(x),x,0,pi)") == approx(3.8202, rel=2e-5)
    v = ev("arcLen({sin(x),cos(x)},x,0,pi)")
    assert isinstance(v, CalcList) and [to_float(e) for e in v.items] == [approx(3.8202, rel=2e-5)] * 2


def test_arclen_exact():
    """RG p.15: 'Arc length is calculated as an integral assuming a function mode definition':
    the line y=x from 0 to 1 has length sqrt(2)."""
    assert shown("arcLen(x,x,0,1)") == "sqrt(2)"


def test_avgrc_examples():
    """RG p.16: avgRC(x^2-x+2,x) = 2.*(x-0.4995); avgRC(x^2-x+2,x,0.1) = 2.*(x-0.45);
    avgRC(x^2-x+2,x,3) = 2*(x+1)."""
    agree("avgRC(x^2-x+2,x)", "2.*(x-0.4995)", [{"x": 1.3}, {"x": -2}])
    agree("avgRC(x^2-x+2,x,0.1)", "2.*(x-0.45)", [{"x": 1.3}])
    agree("avgRC(x^2-x+2,x,3)", "2*(x+1)", [{"x": 1.3}])


def test_avgrc_symbolic_step_and_constraint():
    """RG p.16: avgRC(sin(x),x,h)|x=2 = (sin(h+2)-sin(2))/h."""
    assert at("avgRC(sin(x),x,h)|x=2", {"h": 0.25}) == approx((math.sin(2.25) - math.sin(2)) / 0.25)


def test_avgrc_value_overrides_assignment_and_constraint():
    """RG p.16: 'When Value is specified, it overrides any prior variable assignment or any
    current "|" substitution for the variable.'"""
    assert num("x:=5:avgRC(x^2,x=2,1)") == 5
    assert num("avgRC(x^2,x=2,1)|x=5") == 5


def test_avgrc_list_of_steps():
    """RG p.16: avgRC(Expr1,Var[=Value][,List1]) => list."""
    v = ev("avgRC(x^2,x=2,{1,2})")
    assert isinstance(v, CalcList) and [to_float(e) for e in v.items] == [5, 6]


def test_nderivative_examples():
    """RG p.121: nDerivative(|x|,x=1) = 1; nDerivative(|x|,x)|x=0 = undef;
    nDerivative(sqrt(x-1),x)|x=1 = undef."""
    assert num("nDerivative(abs(x),x=1)") == 1
    assert is_undef(ev("nDerivative(abs(x),x)|x=0"))
    assert is_undef(ev("nDerivative(sqrt(x-1),x)|x=1"))


def test_nderivative_order():
    """RG p.121: 'Order of the derivative must be 1 or 2' (error 1270, RG p.270)."""
    assert num("nDerivative(x^3,x=2,2)") == approx(12)
    raises("nDerivative(x^3,x=2,3)", 1270)


def test_nderivative_value_overrides():
    """RG p.121: 'When Value is specified, it overrides any prior variable assignment or any
    current "|" substitution for the variable.'"""
    assert num("x:=5:nDerivative(x^3,x=2)") == approx(12)
    assert num("nDerivative(x^3,x=2)|x=5") == approx(12)


def test_nint_example():
    """RG p.122: nInt(e^(-x^2),x,-1,1) = 1.49365 (decimal result)."""
    assert num("nInt(@e^(-x^2),x,-1,1)") == approx(1.49365)
    assert "." in shown("nInt(x^2,x,0,3)")


def test_nint_tiny_result():
    """RG p.123: nInt(cos(x),x,-pi,pi+1E-12) = -1.04144E-12 (about -1E-12, not 0)."""
    v = num("nInt(cos(x),x,-pi,pi+10^(-12))")
    assert -2e-12 < v < -0.5e-12


def test_nint_six_significant_digits_with_kink():
    """FINDING.  RG p.123: 'The goal is six significant digits.'  nInt(abs(x),x,-1,2) is 2.5; the
    emulator returns 2.49982 (and 1.03287 for nInt(sign(x),x,-1,2), exact 1)."""
    assert num("nInt(abs(x),x,-1,2)") == pytest.approx(2.5, rel=2e-6)
    assert num("nInt(sign(x),x,-1,2)") == pytest.approx(1.0, rel=2e-6)


# ========================================================================== fMin / fMax
def test_fmax_examples():
    """RG p.72: fMax(1-(x-a)^2-(x-b)^2,x) = 'x=(a+b)/2'; fMax(.5*x^3-x-2,x) = 'x=infinity';
    fMax(0.5*x^3-x-2,x)|x<=1 = 'x=-0.816497'."""
    v = ev("fMax(1-(x-a)^2-(x-b)^2,x)")
    assert isinstance(v, CalcRel) and v.op == "="
    assert at("right(fMax(1-(x-a)^2-(x-b)^2,x))", {"a": 1, "b": 4}) == 2.5
    assert sols(ev("fMax(0.5*x^3-x-2,x)")) == [math.inf]
    assert sols(ev("fMax(0.5*x^3-x-2,x)|x<=1")) == [approx(-0.816497)]


def test_fmin_examples():
    """RG p.73: fMin(1-(x-a)^2-(x-b)^2,x) = 'x=-infinity or x=infinity';
    fMin(0.5*x^3-x-2,x)|x>=1 = 'x=1.'."""
    assert sols(ev("fMin(1-(x-a)^2-(x-b)^2,x)")) == [-math.inf, math.inf]
    assert sols(ev("fMin(0.5*x^3-x-2,x)|x>=1")) == [1]
    assert shown("fMin(0.5*x^3-x-2,x)|x>=1") == "x=1."


def test_fmin_bounds_as_arguments():
    """RG p.73: fMin(Expr,Var,lowBound,upBound)."""
    assert sols(ev("fMin(x^3-3*x,x,0,5)")) == [1]
    assert sols(ev("fMax(x*(10-x),x,0,10)")) == [5]
    assert sols(ev("fMin(x^2,x,1,3)")) == [1]


def test_fmin_strict_lower_bound_locates_greatest_lower_bound():
    """FINDING.  RG p.73: fMin returns 'candidate values of Var that minimize Expr or locate its
    greatest lower bound'.  On x>1 the greatest lower bound of x^2 is located at x=1; the
    emulator answers x=infinity (where x^2 is unbounded above)."""
    try:
        v = ev("fMin(x^2,x)|x>1")
    except REFUSED:
        return
    assert sols(v) == [1]


def test_fmin_non_smooth_function():
    """FINDING.  RG p.73: fMin(abs(x-1),x,0,3) must give x=1 (minimum value 0); the emulator
    only compares stationary points and end points and answers x=0 (value 1)."""
    try:
        v = ev("fMin(abs(x-1),x,0,3)")
    except REFUSED:
        return
    assert sols(v) == [1]


def test_fmax_of_ln_is_only_at_plus_infinity():
    """FINDING.  RG p.72: candidates that 'maximize Expr or locate its least upper bound'.  ln(x)
    is real only for x>0 and unbounded for x -> infinity, so the answer is x=infinity; the
    emulator answers 'x=-infinity or x=infinity' (sympy's log(-oo) = oo)."""
    try:
        v = ev("fMax(ln(x),x)")
    except (REFUSED, CalcError):
        return
    assert sols(v) == [math.inf]


def test_fmin_candidate_must_locate_the_greatest_lower_bound():
    """FINDING (low).  RG p.73.  1/x tends to 0 for x -> ±infinity, but its greatest lower bound
    (-infinity) is approached at x -> 0 from the left; 'x=-infinity or x=infinity' (emulator)
    is not a candidate for the minimum."""
    try:
        v = ev("fMin(1/x,x)")
    except REFUSED:
        return
    assert not any(math.isinf(s) for s in sols(v)), shown_value(v)


def test_fmin_bounds_in_wrong_order():
    """RG p.263, error 170 'Bound'."""
    raises("fMin(x^2,x,3,1)", 170)


# =============================================================================== deSolve
def test_desolve_first_order_general_solution():
    """RG p.50: the general solution of a 1st-order equation is an equation depVar=... that
    contains one arbitrary constant; it satisfies the ODE."""
    calc = Calculator()
    v = calc.eval("deSolve(y'=2*y,x,y)")
    assert isinstance(v, CalcRel) and v.op == "=" and shown_value(v.lhs) == "y"
    calc.eval("rvw9:=right(deSolve(y'=2*y,x,y))")
    # y = c*e^(2x): the arbitrary constant cancels in y(1)/y(0) and in y'/y
    assert to_float(calc.eval("(rvw9|x=1)/(rvw9|x=0)")) == approx(math.exp(2))
    assert to_float(calc.eval("(derivative(rvw9,x)|x=0.3)/(rvw9|x=0.3)")) == approx(2)


def test_desolve_initial_condition():
    """RG p.51: deSolve(1stOrderODE and initCond,Var,depVar) => a particular solution;
    initCond has the form depVar(initialIndependentValue)=initialDependentValue."""
    assert at("right(deSolve(y'=y and y(0)=2,x,y))", {"x": 1.5}) == approx(2 * math.exp(1.5))


def test_desolve_symbolic_initial_values():
    """RG p.51: 'The initialIndependentValue and initialDependentValue can be variables such as
    x0 and y0 that have no stored values.'"""
    assert at("right(deSolve(y'=k*y and y(0)=y0,t,y))", {"t": 2, "k": 0.3, "y0": 5}) == approx(5 * math.exp(0.6))


def test_desolve_prime_only_inside_desolve():
    """RG p.50: 'The prime symbol is used for derivatives within deSolve() only.'"""
    with pytest.raises(CalcError):
        ev("y'")


def test_desolve_logistic_example_is_real():
    """FINDING.  RG p.153 (rk23 example, 'CAS exact solution obtained using deSolve()'):
    deSolve(y'=0.001*y*(100-y) and y(0)=10,t,y) = 'y=100.*(1.10517)^t/((1.10517)^t+9.)'.
    The emulator returns an expression with complex exponentials e^(0.1*t-3.14159*i) whose
    evaluation raises 'Non-real result' in Real format."""
    calc = Calculator()
    calc.eval("rvw9:=right(deSolve(y'=0.001*y*(100-y) and y(0)=10,t,y))")
    v = to_float(calc.eval("rvw9|t=5"))
    assert complex(v) == pytest.approx(100 * math.exp(0.5) / (math.exp(0.5) + 9), rel=1e-5)
    assert "@i" not in ascii_form(calc.string(calc.eval("rvw9"))), "real ODE, Real format: no i in the solution"
    assert isinstance(v, float), f"the value at t=5 must be real, got {v!r}"


def test_desolve_arbitrary_constant_is_not_the_user_variable_c1():
    """FINDING.  RG p.50: the general solution 'contains an arbitrary constant of the form ck,
    where k is an integer suffix from 1 through 255' - a system constant typed @ck (the guide
    substitutes with 'Ans|@c4=c-1', RG p.51) whose number changes from call to call (c3, c4 in
    the examples).  The emulator returns the ordinary user variable c1, so library code such as
    'zzs|c1=5' works in the emulator but not on the calculator."""
    calc = Calculator()
    calc.eval("rvw9:=right(deSolve(y'=y,x,y))")
    v = calc.eval("rvw9|c1=5 and x=0")
    try:
        value = to_float(v)
    except ValueError:
        return                      # still symbolic: the constant was not the user variable c1
    assert value != 5, "substituting the user variable c1 must not replace the arbitrary constant"


# ======================================================================= expand / factor
def test_expand_polynomial():
    """RG p.66: expand((x+y+1)^2) = x^2+2*x*y+2*x+y^2+2*y+1."""
    assert "(" not in shown("expand((x+y+1)^2)")
    agree("expand((x+y+1)^2)", "x^2+2*x*y+2*x+y^2+2*y+1", [{"x": 1.3, "y": -0.4}])


def test_expand_partial_fractions():
    """RG p.66: expand((x^2-x+y^2-y)/(x^2*y^2-x^2*y-x*y^2+x*y)) = 1/(x-1)-1/x+1/(y-1)-1/y."""
    s = shown("expand((x^2-x+y^2-y)/(x^2*y^2-x^2*y-x*y^2+x*y))")
    assert "x*y" not in s and "y*x" not in s and "^2" not in s
    agree("expand((x^2-x+y^2-y)/(x^2*y^2-x^2*y-x*y^2+x*y))", "1/(x-1)-1/x+1/(y-1)-1/y",
          [{"x": 2.3, "y": -0.4}])


def test_expand_improper_rational():
    """RG p.67: expand((x^3+x^2-2)/(x^2-2)) = 2*x/(x^2-2)+x+1."""
    agree("expand((x^3+x^2-2)/(x^2-2))", "2*x/(x^2-2)+x+1", [{"x": 3.3}])


def test_expand_with_var_factors_denominator_completely():
    """FINDING (low, form).  RG p.67: 'Even when there is only one variable, using Var might make
    the denominator factorization used for partial fraction expansion more complete':
    expand((x^3+x^2-2)/(x^2-2),x) = 1/(x-sqrt(2))+1/(x+sqrt(2))+x+1."""
    s = shown("expand((x^3+x^2-2)/(x^2-2),x)")
    agree("expand((x^3+x^2-2)/(x^2-2),x)", "1/(x-sqrt(2))+1/(x+sqrt(2))+x+1", [{"x": 3.3}])
    assert "sqrt(2)" in s and "x^2" not in s, s


def test_expand_distributes_logarithms_and_roots():
    """RG p.67: expand(ln(2*x*y)+sqrt(2*x*y)) = ln(x*y)+sqrt(2)*sqrt(x*y)+ln(2)."""
    s = shown("expand(ln(2*x*y)+sqrt(2*x*y))")
    assert "ln(2)" in s and "sqrt(2)" in s


def test_expand_list():
    """RG p.66: expand(List1[,Var]) => list."""
    v = ev("expand({(x+1)^2,(x-1)^2})")
    assert isinstance(v, CalcList) and len(v) == 2


@pytest.mark.parametrize("text,same_as,expect_text", [
    ("factor(a^3*x^2-a*x^2-a^3+a)", "a*(a-1)*(a+1)*(x-1)*(x+1)", None),
    ("factor(x^2+1)", "x^2+1", "x^2+1"),
    ("factor(x^2-4)", "(x-2)*(x+2)", "(x-2)*(x+2)"),
    ("factor(x^2-3)", "x^2-3", "x^2-3"),
    ("factor(a^3*x^2-a*x^2-a^3+a,x)", "a*(a^2-1)*(x-1)*(x+1)", None),
    ("factor(x^2-3,x)", "(x+sqrt(3))*(x-sqrt(3))", None),
    ("factor(x^2-a,x)", "(x+sqrt(a))*(x-sqrt(a))", None),
    ("factor(x^5+4*x^4+5*x^3-6*x-3)", "x^5+4*x^4+5*x^3-6*x-3", "x^5+4*x^4+5*x^3-6*x-3"),
])
def test_factor_examples(text, same_as, expect_text):
    """RG p.69: worked examples of factor() without and with Var."""
    agree(text, same_as, [{"x": 2.3, "a": 1.7}])
    if expect_text is not None:
        assert shown(text) == expect_text


def test_factor_with_var_introduces_irrational_factors():
    """RG p.69: factor(x^2-3) stays x^2-3, factor(x^2-3,x) = (x+sqrt(3))*(x-sqrt(3))."""
    assert "sqrt" not in shown("factor(x^2-3)")
    assert shown("factor(x^2-3,x)").count("sqrt(3)") == 2


def test_factor_with_var_numeric_factors():
    """RG p.69: factor(x^5+4x^4+5x^3-6x-3,x) = (x-0.964673)*(x+0.611649)*(x+2.12543)*(...)."""
    s = shown("factor(x^5+4*x^4+5*x^3-6*x-3,x)")
    for piece in ("x-0.964673", "x+0.611649", "x+2.12543"):
        assert piece in s
    agree("factor(x^5+4*x^4+5*x^3-6*x-3,x)", "x^5+4*x^4+5*x^3-6*x-3", [{"x": 1.3}], tol=1e-5)


def test_factor_integer_into_primes():
    """RG p.70: factor(152417172689) = 123457*1234577."""
    assert shown("factor(152417172689)") == "123457*1234577"
    assert num("factor(152417172689)") == 152417172689


@pytest.mark.parametrize("text,same_as", [
    ("cFactor(a^3*x^2+a*x^2+a^3+a)", "a*(a^2+1)*(x^2+1)"),
    ("cFactor(x^2+4/9)", "x^2+4/9"),
    ("cFactor(x^2+3,x)", "x^2+3"),
    ("cFactor(x^2+a,x)", "x^2+a"),
])
def test_cfactor_examples_are_equivalent(text, same_as):
    """RG p.22: cFactor() results are equal to the input."""
    agree(text, same_as, [{"x": 2.3, "a": 1.7}])


def test_cfactor_forms():
    """RG p.22: cFactor(x^2+3) = x^2+3 but cFactor(x^2+3,x) = (x+sqrt(3)*i)*(x-sqrt(3)*i);
    cFactor(x^2+4/9) = (3x-2i)*(3x+2i)/9."""
    assert "@i" not in shown("cFactor(x^2+3)")
    assert shown("cFactor(x^2+3,x)").count("@i") == 2
    assert shown("cFactor(x^2+4/9)").count("@i") == 2


# ============================================= comDenom / propFrac / getNum / getDenom
def test_comdenom_example():
    """RG p.26: comDenom((y^2+y)/(x+1)^2+y^2+y) =
    (x^2*y^2+x^2*y+2*x*y^2+2*x*y+2*y^2+2*y)/(x^2+2*x+1)."""
    agree("comDenom((y^2+y)/(x+1)^2+y^2+y)", "(x^2*y^2+x^2*y+2*x*y^2+2*x*y+2*y^2+2*y)/(x^2+2*x+1)",
          [{"x": 1.3, "y": 0.7}])
    agree("getDenom(comDenom((y^2+y)/(x+1)^2+y^2+y))", "x^2+2*x+1", [{"x": 1.3, "y": 0.7}])


def test_propfrac_numbers():
    """RG p.139-140: propFrac(4/3) = 1+1/3, propFrac(-4/3) = -1-1/3, propFrac(11/7) = 1+4/7,
    propFrac(3+1/11+5+3/4) = 8+37/44, propFrac(3+1/11-(5+3/4)) = -2-29/44."""
    assert shown("propFrac(4/3)") == "1+1/3"
    assert shown("propFrac(-4/3)") == "-1-1/3"
    assert shown("propFrac(11/7)") == "1+4/7"
    assert shown("propFrac(3+1/11+5+3/4)") == "8+37/44"
    assert shown("propFrac(3+1/11-(5+3/4))") == "-2-29/44"


def test_propfrac_with_var():
    """RG p.139: propFrac((x^2+x+1)/(x+1)+(y^2+y+1)/(y+1),x) = 1/(x+1)+x+(y^2+y+1)/(y+1)."""
    text = "propFrac((x^2+x+1)/(x+1)+(y^2+y+1)/(y+1),x)"
    agree(text, "1/(x+1)+x+(y^2+y+1)/(y+1)", [{"x": 1.3, "y": 0.7}])
    assert "x^2" not in shown(text)


def test_propfrac_without_var_is_proper_in_every_variable():
    """FINDING (low, form).  RG p.139: 'If Var is omitted, a proper fraction expansion is done with
    respect to the most main variable.  The coefficients of the polynomial part are then made
    proper with respect to their most main variable first and so on.'  Example: propFrac of
    1/(x+1)+x+(y^2+y+1)/(y+1) = 1/(x+1)+x+1/(y+1)+y."""
    text = "propFrac(1/(x+1)+x+(y^2+y+1)/(y+1))"
    agree(text, "1/(x+1)+x+1/(y+1)+y", [{"x": 1.3, "y": 0.7}])
    assert "y^2" not in shown(text), shown(text)


def test_getnum_getdenom_examples():
    """RG p.86: getNum((x+2)/(y-3)) = x+2, getNum(2/7) = 2, getNum(1/x+1/y) = x+y;
    RG p.80: getDenom((x+2)/(y-3)) = y-3, getDenom(2/7) = 7, getDenom(1/x+(y^2+y)/y^2) = x*y."""
    assert shown("getNum((x+2)/(y-3))") == "x+2"
    assert num("getNum(2/7)") == 2
    agree("getNum(1/x+1/y)", "x+y", [{"x": 1.3, "y": 0.7}])
    assert shown("getDenom((x+2)/(y-3))") == "y-3"
    assert num("getDenom(2/7)") == 7
    agree("getDenom(1/x+(y^2+y)/y^2)", "x*y", [{"x": 1.3, "y": 0.7}])


# ================================================================== tCollect / tExpand
def test_tcollect_examples():
    """RG p.187: tCollect((cos(a))^2) = (cos(2a)+1)/2; tCollect(sin(a)*cos(b)) =
    (sin(a-b)+sin(a+b))/2."""
    agree("tCollect((cos(a))^2)", "(cos(2*a)+1)/2", [{"a": 0.7}])
    assert "^2" not in shown("tCollect((cos(a))^2)")
    agree("tCollect(sin(a)*cos(b))", "(sin(a-b)+sin(a+b))/2", [{"a": 0.7, "b": 0.2}])
    assert "sin(a)*cos(b)" not in shown("tCollect(sin(a)*cos(b))")


def test_texpand_examples():
    """RG p.188: tExpand(sin(3*p)) = 4*sin(p)*(cos(p))^2-sin(p); tExpand(cos(a-b)) =
    cos(a)*cos(b)+sin(a)*sin(b)."""
    agree("tExpand(sin(3*p))", "4*sin(p)*(cos(p))^2-sin(p)", [{"p": 0.7}])
    assert "3*p" not in shown("tExpand(sin(3*p))")
    agree("tExpand(cos(a-b))", "cos(a)*cos(b)+sin(a)*sin(b)", [{"a": 0.7, "b": 0.2}])
    assert "a-b" not in shown("tExpand(cos(a-b))")


# ========================================================================== polynomials
def test_polycoeffs_examples():
    """RG p.134: polyCoeffs(4*x^2-3*x+2,x) = {4,-3,2}; polyCoeffs((x-1)^2*(x+2)^3) =
    {1,4,1,-10,-4,8} ('Expands the polynomial and selects x for the omitted Var')."""
    assert [to_float(c) for c in ev("polyCoeffs(4*x^2-3*x+2,x)").items] == [4, -3, 2]
    assert [to_float(c) for c in ev("polyCoeffs((x-1)^2*(x+2)^3)").items] == [1, 4, 1, -10, -4, 8]


def test_polycoeffs_symbolic_coefficients():
    """RG p.134: polyCoeffs((x+y+z)^2,x) = {1, 2*(y+z), (y+z)^2}."""
    calc = Calculator()
    calc.eval("rvw9:=polyCoeffs((x+y+z)^2,x)")
    v = calc.eval("rvw9|y=2 and z=3")
    assert [to_float(c) for c in v.items] == [1, 10, 25]


def test_polycoeffs_not_a_polynomial():
    """RG p.268, error 1140: 'The first argument must be a polynomial expression in the second
    argument.'"""
    raises("polyCoeffs(sin(x),x)", 1140)


def test_polydegree_examples():
    """RG p.134-135: polyDegree(5) = 0; polyDegree(ln(2)+pi,x) = 0; polyDegree(4x^2-3x+2,x) = 2;
    polyDegree((x-1)^2*(x+2)^3) = 5; polyDegree((x+y^2+z^3)^2,x) = 2, ...,y) = 4;
    polyDegree((x-1)^10000,x) = 10000 (without expanding)."""
    assert num("polyDegree(5)") == 0
    assert num("polyDegree(ln(2)+pi,x)") == 0
    assert num("polyDegree(4*x^2-3*x+2,x)") == 2
    assert num("polyDegree((x-1)^2*(x+2)^3)") == 5
    assert num("polyDegree((x+y^2+z^3)^2,x)") == 2
    assert num("polyDegree((x+y^2+z^3)^2,y)") == 4
    assert num("polyDegree((x-1)^10000,x)") == 10000


def test_polyeval_examples():
    """RG p.135: polyEval({a,b,c},x) = a*x^2+b*x+c; polyEval({1,2,3,4},2) = 26;
    polyEval({1,2,3,4},{2,-7}) = {26,-262}."""
    agree("polyEval({a,b,c},x)", "a*x^2+b*x+c", [{"a": 2, "b": 3, "c": 5, "x": 1.5}])
    assert num("polyEval({1,2,3,4},2)") == 26
    assert [to_float(c) for c in ev("polyEval({1,2,3,4},{2,-7})").items] == [26, -262]


def test_polyroots_examples():
    """RG p.136: polyRoots(y^3+1,y) = {-1}; polyRoots(x^2+2*x+1,x) = {-1,-1};
    polyRoots({1,2,1}) = {-1,-1} (multiple roots are repeated)."""
    assert items(ev("polyRoots(y^3+1,y)")) == [-1]
    assert items(ev("polyRoots(x^2+2*x+1,x)")) == [-1, -1]
    assert items(ev("polyRoots({1,2,1})")) == [-1, -1]


def test_polyroots_no_real_root_is_empty_list():
    """RG p.136: 'If no real roots exist, returns an empty list: { }.'"""
    v = ev("polyRoots(x^2+1,x)")
    assert isinstance(v, CalcList) and len(v) == 0


def test_polyroots_needs_numeric_coefficients():
    """RG p.270, error 1300: 'The coefficients of the polynomial must evaluate to numeric values.'"""
    raises("polyRoots(x^2-a,x)", 1300)


def test_cpolyroots_examples():
    """RG p.36: cPolyRoots(y^3+1,y) = {-1, 1/2-sqrt(3)/2 i, 1/2+sqrt(3)/2 i};
    cPolyRoots({1,2,1}) = {-1,-1}."""
    got = [complex(z) for z in items(ev("cPolyRoots(y^3+1,y)"))]
    s = math.sqrt(3) / 2
    want = [complex(-1, 0), complex(0.5, -s), complex(0.5, s)]
    for g, w in zip(got, want):
        assert g == pytest.approx(w, abs=1e-12)
    assert items(ev("cPolyRoots({1,2,1})")) == [-1, -1]


# ============================================================= completeSquare / exp►list
def test_completesquare_examples():
    """RG p.27: completeSquare(x^2+2*x+3,x) = (x+1)^2+2; completeSquare(x^2+2*x=3,x) =
    '(x+1)^2=4'; completeSquare(x^6+2*x^3+3,x^3) = (x^3+1)^2+2."""
    assert shown("completeSquare(x^2+2*x+3,x)") == "(x+1)^2+2"
    v = ev("completeSquare(x^2+2*x=3,x)")
    assert isinstance(v, CalcRel) and v.op == "=" and to_float(v.rhs) == 4
    assert shown_value(v.lhs) == "(x+1)^2"
    assert shown("completeSquare(x^6+2*x^3+3,x^3)") == "(x^3+1)^2+2"


def test_completesquare_general():
    """RG p.28: a*x^2+b*x+c -> a*(x-h)^2+k."""
    agree("completeSquare(2*x^2-8*x+1,x)", "2*(x-2)^2-7", [{"x": 1.3}])
    assert shown("completeSquare(2*x^2-8*x+1,x)") == "2*(x-2)^2-7"


def test_exp_to_list():
    """RG p.65: exp►list(solve(x^2-x-2=0,x),x) = {-1,2}; typed exp@>list(...)."""
    assert items(ev("exp@>list(solve(x^2-x-2=0,x),x)")) == [-1, 2]
    assert items(ev("exp►list(solve(x^2-x-2=0,x),x)")) == [-1, 2]


def test_exp_to_list_keeps_only_var_equations():
    """RG p.66: 'returns a list containing the right-hand sides of the equations of the form
    Var=Expr' (parts separated by 'or')."""
    assert items(ev("exp@>list(x=1 or y=2 or x=3,x)")) == [1, 3]


def test_exp_to_list_of_fmin_result():
    """RG p.66: 'an easy way to extract some solution values embedded in the results of the
    solve(), cSolve(), fMin(), and fMax() functions'."""
    assert items(ev("exp@>list(fMin(x^2-2*x,x),x)")) == [1]


# ========================================================================= left / right
def test_left_right_of_comparison():
    """RG p.98: left(x<3) = x; RG p.153: right(x<3) = 3 ('Returns the right side of an equation
    or inequality')."""
    assert shown("left(x<3)") == "x"
    assert num("right(x<3)") == 3
    assert shown("right(x^2+1=y+2)") == "y+2"
    assert num("right(solve(2*x+1=7,x))") == 3


def test_left_right_of_lists_and_strings_still_work():
    """RG p.97/153: left(List1[,Num]), right(sourceString[,Num])."""
    assert [to_float(e) for e in ev("left({1,2,3},2)").items] == [1, 2]
    assert ev('right("hello",2)') == "lo"


# ====================================================================== sumSeq / prodSeq
def test_sumseq_examples():
    """RG p.226: sum(1/n,n,1,5) = 137/60; sum(k^2,k,1,n) = n*(n+1)*(2n+1)/6;
    sum(1/n^2,n,1,infinity) = pi^2/6."""
    assert shown("sumSeq(1/n,n,1,5)") == "137/60"
    agree("sumSeq(k^2,k,1,n)", "n*(n+1)*(2*n+1)/6", [{"n": 7}])
    assert num("sumSeq(1/n^2,n,1,infinity)") == approx(math.pi ** 2 / 6)


def test_sumseq_empty_and_reversed_ranges():
    """RG p.226: sum(k,k,4,3) = 0; sum(k,k,4,1) = -5; sum(k,k,4,1)+sum(k,k,2,4) = 4."""
    assert num("sumSeq(k,k,4,3)") == 0
    assert num("sumSeq(k,k,4,1)") == -5
    assert num("sumSeq(k,k,4,1)+sumSeq(k,k,2,4)") == 4


def test_sumseq_template_example():
    """RG p.5 (Sum template): sum(n,n,3,7) = 25."""
    assert num("sumSeq(n,n,3,7)") == 25


def test_sumseq_index_keeps_stored_value():
    """RG p.226 ('Evaluates Expr1 for each value of Var from Low to High'): a stored value of the
    index variable neither changes the result nor is it changed."""
    assert num("k:=7:sumSeq(k,k,1,3)") == 6
    assert num("k:=7:sumSeq(k,k,1,3):k") == 7


def test_sumseq_non_integer_upper_bound():
    """FINDING.  RG p.226: sumSeq 'Evaluates Expr1 for each value of Var from Low to High, and
    returns the sum of the results'.  For Low=1, High=2.5 the values are 1 and 2 (sum 3); the
    emulator inserts 2.5 into the closed form n*(n+1)/2 and returns 4.375."""
    try:
        v = ev("sumSeq(k,k,1,2.5)")
    except CalcError:          # refusing (or a domain error) is acceptable
        return
    assert to_float(v) == approx(3)


def test_prodseq_examples():
    """RG p.225: prod(1/n,n,1,5) = 1/120; prod(k^2,k,1,n) = (n!)^2;
    prod({1/n,n,2},n,1,5) = {1/120,120,32}."""
    assert shown("prodSeq(1/n,n,1,5)") == "1/120"
    agree("prodSeq(k^2,k,1,n)", "(n!)^2", [{"n": 5}])
    v = ev("prodSeq({1/n,n,2},n,1,5)")
    assert [to_float(e) for e in v.items] == [approx(1 / 120), 120, 32]


def test_prodseq_empty_and_reversed_ranges():
    """RG p.225: prod(k,k,4,3) = 1; prod(1/k,k,4,1) = 6; prod(1/k,k,4,1)*prod(1/k,k,2,4) = 1/4."""
    assert num("prodSeq(k,k,4,3)") == 1
    assert num("prodSeq(1/k,k,4,1)") == 6
    assert num("prodSeq(1/k,k,4,1)*prodSeq(1/k,k,2,4)") == 0.25


# ===================================================================== when / piecewise
def test_when_true_false_branches():
    """RG p.201: when(Condition,trueResult[,falseResult][,unknownResult])."""
    assert num("when(1<2,10,20)") == 10
    assert num("when(1>2,10,20)") == 20
    assert num("when(x>0,1,2,3)") == 3


def test_when_false_without_false_result_is_undef():
    """RG p.201: when(x<0,x+3)|x=5 = undef."""
    assert is_undef(ev("when(x<0,x+3)|x=5"))
    assert num("when(x<0,x+3)|x=-5") == -2


def test_when_evaluates_only_the_selected_branch():
    """RG p.202: 'when() is helpful for defining recursive functions':
    when(n>0,n*factoral(n-1),1)->factoral(n); factoral(3) = 6."""
    assert num("when(n>0,n*factoral(n-1),1)→factoral(n):factoral(3)") == 6


def test_when_in_function_definition():
    """RG p.47 (Define): Define h(x)=when(x<2,2*x-3,-2*x+3); h(-3) = -9, h(4) = -5."""
    assert num("Define h(x)=when(x<2,2*x-3,-2*x+3):h(-3)") == -9
    assert num("Define h(x)=when(x<2,2*x-3,-2*x+3):h(4)") == -5


def test_piecewise_example():
    """RG p.132: Define p(x)=piecewise(x,x>0,undef,x<=0); p(1) = 1; p(-1) = undef."""
    assert num("Define p(x)=piecewise(x,x>0,undef,x<=0):p(1)") == 1
    assert is_undef(ev("Define p(x)=piecewise(x,x>0,undef,x<=0):p(-1)"))


def test_piecewise_first_true_condition_and_otherwise():
    """RG p.132: piecewise(Expr1[,Cond1[,Expr2[,Cond2[,...]]]]); a last expression without a
    condition is the 'otherwise' row of the template."""
    v = ev("Define g(x)=piecewise(x^2,x<0,x,x>=0 and x<2,4):{g(-2),g(1),g(5)}")
    assert [to_float(e) for e in v.items] == [4, 1, 4]


# ================================================================== constraint operator
def test_constraint_substitution_examples():
    """RG p.234: x+1|x=3 = 4; x+y|x=sin(y) = sin(y)+y; x+y|sin(y)=x = x+y."""
    assert num("x+1|x=3") == 4
    assert at("x+y|x=sin(y)", {"y": 0.4}) == approx(math.sin(0.4) + 0.4)
    assert at("x+y|sin(y)=x", {"x": 2, "y": 0.4}) == approx(2.4)


def test_constraint_substitution_in_function_call():
    """RG p.234: x^3-2*x+7->f(x); f(x)|x=sqrt(3) = sqrt(3)+7."""
    assert num("x^3-2*x+7→f(x):f(x)|x=sqrt(3)") == approx(math.sqrt(3) + 7)


def test_constraint_substitution_of_subexpression():
    """RG p.234: (sin(x))^2+2*sin(x)-6|sin(x)=d = d^2+2*d-6."""
    assert at("(sin(x))^2+2*sin(x)-6|sin(x)=d", {"d": 3}) == 9
    assert "sin" not in shown("(sin(x))^2+2*sin(x)-6|sin(x)=d")


def test_constraint_overrides_stored_value():
    """RG p.234: 'Expr | Variable = value will substitute value for every occurrence of Variable
    in Expr' (also when the variable has a stored value)."""
    assert num("x:=5:x+1|x=3") == 4


def test_constraint_several_substitutions():
    """RG p.234: 'Multiple relations after | must be joined by logical "and" ...'."""
    assert num("x+y|x=1 and y=2") == 3


def test_constraint_on_list_and_matrix():
    """RG p.234: the operand to the left of | is an expression (lists/matrices element-wise)."""
    assert [to_float(e) for e in ev("{x,x^2}|x=2").items] == [2, 4]


def test_constraint_right_side_must_be_relation():
    """RG p.264, error 200 'Constraint expression invalid'."""
    raises("x+1|x", 200)


def test_interval_constraint_permits_simplification():
    """FINDING (low).  RG p.234: 'Interval constraints also permit simplification that otherwise
    might be invalid or not computable': sqrt(x)*sqrt(1/x)|x>0 = 1 (without the constraint the
    product stays sqrt(1/x)*sqrt(x))."""
    assert shown("sqrt(x)*sqrt(1/x)|x>0") == "1"


# ============================================ real branch of odd roots inside CAS functions
# RG p.214 (^ operator): "In the real domain, fractional powers that have reduced exponents with
# odd denominators use the real branch versus the principal branch for complex mode."
# RG p.173 (solve): "In Real mode, fractional powers having odd denominators denote only the real
# branch."  The emulator applies the rule in plain arithmetic ((-8)^(1/3) = -2), but not inside
# the sympy/mpmath based CAS functions.
def test_real_branch_plain_arithmetic():
    """RG p.214: (-8)^(1/3) = -2 and x^(1/3)|x=-8 = -2 in Real format (Auto mode)."""
    assert num("(-8)^(1/3)") == -2
    assert num("x^(1/3)|x=-8") == -2
    assert num("derivative(x^(1/3),x)|x=-8") == approx(1 / 12)


def test_real_branch_in_approximate_mode():
    """FINDING.  RG p.214: the real branch belongs to the real domain, not to the Auto setting.
    In Approximate mode the emulator raises error 800 'Non-real result' for (-8)^(1/3) and
    root(-8,3) (the calculator gives -2.)."""
    assert num("(-8)^(1/3)", calc="approx") == approx(-2)
    assert num("root(-8,3)", calc="approx") == approx(-2)
    assert num("x^(1/3)|x=-8", calc="approx") == approx(-2)


def test_real_branch_in_limit():
    """FINDING.  limit(x^(1/3),x,-8) is -2 (RG p.214); the emulator returns 2*(-1)^(1/3), sympy's
    principal value 1+1.732i.  limit(zzf,zzv,zzx0) is the library's documented idiom for
    evaluating an expression at a point (CONVENTIONS.md section 4)."""
    assert num("limit(x^(1/3),x,-8)") == approx(-2)
    assert num("limit(x^(2/3),x,-8)") == approx(4)
    assert num("limit(root(x,3),x,-8)") == approx(-2)


def test_real_branch_in_definite_integral():
    """FINDING.  The integral of x^(1/3) over [-8,0] is -12 and over [-1,1] it is 0 (RG p.214 real
    branch; anti-derivative 3*x^(4/3)/4).  The emulator returns 12*(-1)^(1/3) and
    3/4+3*(-1)^(1/3)/4."""
    assert num("integral(x^(1/3),x,-8,0)") == approx(-12)
    assert num("integral(x^(1/3),x,-1,1)") == pytest.approx(0, abs=1e-9)


def test_real_branch_in_nint():
    """FINDING.  nInt(x^(1/3),x,-8,0) = -12. (RG p.123 with the real branch of RG p.214); the
    emulator returns undef."""
    assert num("nInt(x^(1/3),x,-8,0)") == pytest.approx(-12, rel=2e-6)


def test_real_branch_in_nsolve():
    """FINDING.  solve(x^(1/3)=-1,x) is x=-1 (RG p.173); nSolve must find the same kind of root:
    nSolve(x^(1/3)=-2,x) = -8.  The emulator answers "No solution found"."""
    assert num("nSolve(x^(1/3)=-2,x)") == approx(-8)


def test_real_branch_in_tangentline_and_numeric_derivatives():
    """FINDING.  x^(1/3) is real and differentiable at x=-8 (slope 1/12, RG p.214 real branch):
    tangentLine = x/12-4/3, nDerivative = 1/12, avgRC(x^(1/3),x=-8,7) = ((-1)-(-2))/7 = 1/7.
    The emulator returns undef, undef and -(-1)^(1/3)/7."""
    agree("tangentLine(x^(1/3),x,-8)", "x/12-4/3", [{"x": 1.5}])
    assert num("nDerivative(x^(1/3),x=-8)") == approx(1 / 12)
    assert num("avgRC(x^(1/3),x=-8,7)") == approx(1 / 7)


def test_fmin_cusp_with_real_branch():
    """FINDING.  RG p.73 with RG p.214: x^(2/3) is real for all x with its minimum 0 at x=0; the
    emulator answers x=1 on [-1,1] and 'x=-infinity or x=infinity' without bounds."""
    try:
        v = ev("fMin(x^(2/3),x,-1,1)")
    except REFUSED:
        return
    assert sols(v) == [0]


# ======================================================================= documented forms
@pytest.mark.parametrize("text,needle,page", [
    ("cFactor(a^3*x^2+a*x^2+a^3+a)", "a^2+1", 22),          # a*(a^2+1)*(x-i)*(x+i)
    ("factor(a^3*x^2-a*x^2-a^3+a,x)", "a^2-1", 69),         # a*(a^2-1)*(x-1)*(x+1)
    ("comDenom((y^2+y)/(x+1)^2+y^2+y,abc)", "(x+1)^2", 27),  # (x^2+2x+2)*y*(y+1)/(x+1)^2
    ("expand((x+y+1)^2,y)", "(x+1)^2", 66),                 # y^2+2*y*(x+1)+(x+1)^2
])
def test_documented_result_forms(text, needle, page):
    """FINDING (low, form only).  The guide's worked examples show how the optional Var argument
    shapes the result: cFactor without Var keeps a^2+1 (RG p.22); factor(...,x) keeps a^2-1
    (RG p.69); comDenom(Expr,Var) with a Var that does not occur returns 'an unexpanded numerator
    over an unexpanded denominator' (RG p.27); expand(Expr,Var) collects powers of Var with
    unexpanded coefficients (RG p.66).  The emulator ignores Var (results are equivalent)."""
    assert needle in shown(text), f"RG p.{page}: got {shown(text)}"


def test_derivative_of_equation_is_not_a_data_type_error():
    """FINDING (low).  RG p.271, warning 10001 'Differentiating an equation may produce a false
    equation': d() of an equation is evaluated (both sides) with a warning.  The emulator raises
    device error 210 'Invalid Data type', i.e. it claims a calculator error; it should either
    differentiate both sides or refuse with NotEmulated."""
    try:
        v = ev("derivative(x^2=4*x,x)")
    except REFUSED:
        return
    assert isinstance(v, CalcRel) and v.op == "="
    # maintainer correction: 'left(rvw9)|x=3' substitutes x=3 into the stored equation first (RG p.234:
    # "substitute value for every occurrence"), which decides 6=4 to false before left() is applied
    # (left() is documented for comparisons, RG p.97).  The sides are therefore taken first.
    calc = Calculator()
    calc.eval("rvw9:=derivative(x^2=4*x,x)")
    calc.eval("rvw8:=left(rvw9)")
    calc.eval("rvw7:=right(rvw9)")
    assert to_float(calc.eval("rvw8|x=3")) == 6 and to_float(calc.eval("rvw7|x=3")) == 4
