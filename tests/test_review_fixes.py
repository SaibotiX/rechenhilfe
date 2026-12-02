"""Maintainer's regression tests for the review findings that came without a failing test
(LANG-01 related cases, M20, CAS-24/25/26, STAT-07 b-e, STAT-10, STAT-11) and for the side effects of
the fixes.  Expected values come from the reference guide (RG, printed pages), the program editor
guide (PE), the desktop software guide (SS) or from independent arithmetic - never from emulator output.
"""
from __future__ import annotations

import math
import time

import pytest
import sympy as sp
from scipy import optimize

from emulator import Calculator, NotEmulated, CalcError, CalcList, CalcSyntaxError, VOID, to_float
from emulator.format import ascii_form
from emulator.vectors import Checker


def ev(text: str, **modes):
    return Calculator(**modes).eval(text)


def run(*lines: str, **modes):
    calc = Calculator(**modes)
    result = None
    for line in lines:
        result = calc.eval(line)
    return result


def show(text: str, **modes) -> str:
    calc = Calculator(**modes)
    return ascii_form(calc.string(calc.eval(text)))


def refused(*lines: str, **modes) -> None:
    with pytest.raises(NotEmulated):
        run(*lines, **modes)


def code(*lines: str, **modes):
    with pytest.raises(CalcError) as info:
        run(*lines, **modes)
    assert not isinstance(info.value, NotEmulated), info.value
    return info.value.code


# ------------------------------------------------------------------ LANG-01: locals are never symbolic
def test_assigned_local_or_numeric_parameter_as_variable_is_refused():
    """PE p.18: 'Functions and programs cannot use a local variable to perform symbolic calculations.'
    What the calculator does with a Local/parameter that holds a number in the variable position is not
    documented, so the emulator refuses instead of answering."""
    refused("Define f()=Func:Local zzt:zzt:=5:Return zeros(zzt^2-4,zzt):EndFunc", "f()")
    refused("Define f()=Func:Local zzt:zzt:=5:Return seq(zzt^2,zzt,1,3):EndFunc", "f()")
    refused("Define f(zzf,zzv)=Func:Return derivative(zzf,zzv):EndFunc", "f(x^2,3)")
    refused("Define f(zzf,zzv)=Func:Return derivative(zzf,zzv):EndFunc", "x:=3", "f(x^2,x)")
    assert code("Define f()=Func:Local zzt:Return sumSeq(zzt,zzt,1,3):EndFunc", "f()") == 960      # PE p.17


def test_parameter_holding_the_users_symbol_is_the_variable():
    """RG p.222 step 1: the variable argument is simplified as far as it stays a variable; CONVENTIONS §4:
    derivative(zzf,zzv), seq(zzf,zzv,a,b), limit(zzf,zzv,x0) with zzv holding the user's symbol."""
    define = "Define f(zzf,zzv)=Func:Return {derivative(zzf,zzv),limit(zzf,zzv,2),sum(seq(zzf,zzv,1,3))}:EndFunc"
    t = sp.Symbol("t", real=True)
    assert run(define, "f(t^2,t)") == CalcList([2 * t, sp.Integer(4), sp.Integer(14)])
    # a parameter that carries the same name as the user's symbol is that symbol
    assert run("Define f(x)=Func:Return derivative(x^2,x):EndFunc", "f(x)") == 2 * sp.Symbol("x", real=True)


def test_global_variable_with_a_stored_value_follows_rg_p222():
    """RG p.222: d() does not recall the stored value of the variable and substitutes it afterwards:
    x:=3, d(x^2,x) = 6 (2*x at x=3)."""
    assert run("x:=3", "derivative(x^2,x)") == 6


# ------------------------------------------------------------- LANG-02: bindings and called functions
def test_special_forms_hold_the_variable_inside_called_functions():
    """RG p.222 step 2: the first argument is simplified 'only to the extent that it does not recall any
    stored value for the variable'.  With x:=4 and f() = x^2 the derivative d(f(),x) is 2*x at x=4 = 8."""
    assert run("x:=4", "Define f()=Func:Return x^2:EndFunc", "derivative(f(),x)") == 8


def test_constraint_does_not_touch_parameters_of_the_called_function():
    """RG p.234 substitutes for the variable of the expression; a parameter of the called function that
    happens to have the same name already has its argument value: f(2)|x=3 with f(x)=x^2 is 4."""
    assert run("Define f(x)=x^2", "f(2)|x=3") == 4
    # a constraint of the caller reaches a library-style function through the user's symbol
    assert show("solve(zzq^2=4,zzq)|zzq>0") == "zzq=2"
    calc = Calculator()
    calc.eval("Define f(zzf,zzv)=Func:Return zeros(zzf,zzv):EndFunc")
    assert calc.eval("f(x^2-4,x)|x>0") == CalcList([sp.Integer(2)])


# ------------------------------------------------------------------ LANG-04/05/06: names, Ans, locals
def test_name_rules():
    """SS p.110: 1 to 16 characters; no leading underscore; not Π.  RG p.268 error 990."""
    assert run("abcdefghijklmnop:=7", "abcdefghijklmnop") == 7
    with pytest.raises(CalcSyntaxError) as info:
        ev("abcdefghijklmnopq+1")
    assert info.value.code == 990
    assert code("Define LibPub abcdefghijklmnop(x)=x") == 1180            # library objects: 15 characters
    assert ev("_") is VOID and run("z_:=3", "z_+1") == 4                   # '_' alone is void; z_ is a name
    refused("5*_kg")
    assert ev("Π(k,k,1,4)") == 24                                          # the product template is not a name
    assert code("@c1:=3") == 870                                           # special constants are not variables


def test_ans_and_errcode():
    """SS p.111: Ans is the last result.  RG p.25 (ClrErr) / p.132 (PassErr): errCode is 0 when no error is
    pending."""
    assert run("6*7", "ans/2") == 21
    refused("ans")                                                         # nothing calculated yet
    refused("1+1", "Define f()=Func:Return ans:EndFunc", "f()")            # inside a function: not emulated
    assert ev("errCode") == 0
    calc = Calculator()
    calc.eval("Define p()=Prgm:Try:Disp 1/{1}[2]:Else:Disp errCode:ClrErr:EndTry:Disp errCode:EndPrgm")
    calc.eval("p()")
    assert calc.output == ["230", "0"]


def test_local_function_rules():
    """PE p.18: a function can define a local function, not a global one (error 450, RG p.265)."""
    assert run("Define f(x)=Func:Local zq:Define zq(t)=t+1:Return zq(zq(x)):EndFunc", "f(1)") == 3
    assert code("Define f(x)=Func:Define zq(t)=t+1:Return zq(x):EndFunc", "f(1)") == 450
    assert code("Define f(x)=Func:Local zq:Define zq()=Prgm:Disp 1:EndPrgm:Return 1:EndFunc", "f(1)") == 450
    calc = Calculator()
    calc.eval("Define f(x)=Func:Local zq:Define zq(t)=t+1:Return getType(zq):EndFunc")
    assert calc.eval("f(1)") == "FUNC" and calc.eval("getType(zq)") == "NONE"


# ----------------------------------------------------------------------------- M02/M04/M05/M18: numbers
def test_decimal_numbers_keep_14_digits_and_exponents_to_e999():
    """Decimal arithmetic of the device's CAS engine: 14 significant digits, exponents up to E999 (RG p.266 error
    830 'Overflow', p.270 warning 10017)."""
    assert ev("exact(1/3.)") == sp.Rational(33333333333333, 10 ** 14)
    assert show("1.@E999") == "1.E999" and show("1.@E-999") == "1.E-999"
    refused("1.@E600*1.@E600")
    assert to_float(ev("1.@E-600*1.@E-600")) == 0.0
    assert show("round(1.@E600/3,2)") == "3.33333E599"
    assert ev('format(2.@E600/3,"s3")') == "6.667599"
    assert ev("1.@E600<1.@E601") is True and ev("1.@E400=1.@E401") is False


def test_powers_of_negative_numbers_with_decimal_exponents():
    """RG p.214: reduced exponents with odd denominators use the real branch; every other fractional or
    irrational exponent of a negative base is non-real in the Real format (error 800, RG p.266)."""
    assert to_float(ev("(-32)^0.2")) == pytest.approx(-2)                   # 0.2 = 1/5
    assert to_float(ev("(-8)^0.33333333333333")) == pytest.approx(-2)       # Approximate mode's 1/3
    assert code("(-8)^0.5") == 800 and code("(-8)^0.25") == 800 and code("(-2)^sqrt(2)") == 800
    assert code("(-8)^0.3333") == 800                                       # 3333/10000: even denominator
    z = complex(to_float(ev("(-8)^(1/3)", cplx="rect")))                    # principal branch 1+sqrt(3)i
    assert z == pytest.approx(complex(1, math.sqrt(3)))


def test_trig_of_decimals_near_but_not_at_quarter_turns():
    """Only arguments that equal a multiple of a quarter turn to the stored 14 digits are exact;
    sin(3.14159265359) is the true value pi-3.14159265359 = -2.0676E-13."""
    assert to_float(ev("sin(3.14159265359)")) == pytest.approx(math.pi - 3.14159265359, rel=1e-3)
    assert to_float(ev("cos(60.)", angle="deg")) == pytest.approx(0.5, abs=1e-14)
    assert to_float(ev("sin(90.000000001)", angle="deg")) == pytest.approx(1.0)
    assert to_float(ev("arcsin(0.5)", angle="deg")) == 30.0 and to_float(ev("arctan(1.)", angle="grad")) == 50.0


# ------------------------------------------------------------------------------------------ M20
def test_log_and_ln_of_zero_agree():
    """M20(a): ln(0) and log(0) give the same result (-infinity)."""
    assert ev("ln(0)") == -sp.oo and ev("log(0)") == -sp.oo and ev("log(0,2)") == -sp.oo


def test_sum_and_product_ranges():
    """M20(b), RG p.139/182: Start and End 'specify a range of elements'.  Positions outside the list are
    a Dimension error; a reversed range is not documented."""
    assert ev("sum({1,3,5,7,9},2,4)") == 15 and ev("product({1,3,5,7,9},4)") == 63 and ev("sum({})") == 0
    assert code("sum({1,3,5,7,9},1,6)") == 230 and code("sum({1,3,5,7,9},6)") == 230
    assert code("sum({1,3,5,7,9},0,2)") == 230
    refused("sum({1,3,5,7,9},4,2)")


def test_statistics_need_two_elements_and_whole_frequencies():
    """M20(c)/STAT-10, RG p.179/180/199: 'List must have at least two elements'; freqList elements count
    occurrences (RG p.112) - the German 4.5 guide calls them weights, so fractions are refused."""
    for text in ("stDevSamp({5},{3})", "stDevPop({5})", "varPop({5})", "varSamp({5},{4})"):
        with pytest.raises(CalcError):
            ev(text)
    refused("varPop({5,7},{1,0})")
    refused("mean({1,2,3},{0.5,0.5,1})")
    refused("stDevPop({1,2,3},{1,1.5,1})")
    assert ev("varPop({5,7},{2,0})") == 0 and ev("mean({1,2,3},{3,2,1})") == sp.Rational(5, 3)


def test_crossp_dimension_and_sort_of_vectors():
    """M20(d): RG p.264 error 300 'Expected 2 or 3-element list or matrix'.  M20(e): SortA Vector1 is
    documented (RG p.175) but not emulated."""
    assert code("crossP({1,2,3,4},{1,2,3,4})") == 300
    assert code("crossP({1,2,3},{1,2})") == 240
    refused("m:=[3,1,2]", "SortA m")
    assert code("m:=3", "SortA m") == 90


def test_decimal_argument_gives_decimal_result():
    """M20(f)/STAT-08: angle(-2.) = 3.14159, nPr(5,2.) = 20., but max/min return their argument."""
    assert show("angle(-2.)") == "3.14159" and show("nPr(5,2.)") == "20." and show("abs(-2.)") == "2."
    assert show("max(2.5,3)") == "3" and show("min({1,2.5})") == "1"


# -------------------------------------------------------------------------------------- void elements
def test_void_in_matrix_arithmetic_is_refused_not_a_device_error():
    """M09: a void where the emulator has no documented rule must be refused, not answered with error 210."""
    refused("det([1,_;3,4])")
    refused("[1,_;3,4]*[1,2;3,4]")
    assert ev("abs(_)") is VOID and ev("-_") is VOID
    assert ev("max({1,_,3})") == 3                                          # RG p.112: voids are ignored


# ---------------------------------------------------------------------------------- CAS-24/25/26
def test_undocumented_container_forms_are_refused():
    """CAS-25: the guide documents Expr1 only for integral (p.223), propFrac (p.139), getNum (p.86),
    getDenom (p.80), tCollect (p.187), tExpand (p.188); Expr1/List1 for arcLen (p.15)."""
    for text in ("integral({x,x^2},x)", "integral([x,x^2],x,0,1)", "propFrac({4/3,7/2})", "getNum({1/2,2/3})",
                 "getDenom([1/2,2/3])", "tCollect({(cos(x))^2})", "tExpand({sin(2*x)})",
                 "arcLen([x,x^2],x,0,1)", "zeros({x^2-4},x)", "solve({x^2=4},x)", "nInt({x,x^2},x,0,1)"):
        refused(text)
    assert to_float(ev("arcLen({x},x,0,1)").items[0]) == pytest.approx(math.sqrt(2))     # List1 is documented
    assert ev("derivative([x^2,x^3],x)").rows[0][1] == 3 * sp.Symbol("x", real=True) ** 2  # d(Matrix1) is documented


def test_polyroots_needs_the_expanded_form():
    """CAS-25: error 1280 'Use a polynomial in expanded form in one variable' exists (RG p.270); the
    unexpanded form is refused."""
    refused("polyRoots((x-1)*(x+2),x)")
    assert sorted(to_float(r) for r in ev("polyRoots(x^2+x-2,x)").items) == [-2, 1]


def test_nderivative_needs_numbers():
    """CAS-26(a): nDerivative with an undefined parameter or a symbolic point is refused cleanly."""
    refused("nDerivative(a*x^3,x=2)")
    refused("nDerivative(x^3,x=a)")
    assert ev("nDerivative(x^3,x=2)") == 12


def test_nsolve_underflow_is_not_a_root():
    """CAS-26(b): e^x has no zero; e^(-750) underflows a double but is not 0 (RG p.127: the string
    'No solution found')."""
    assert ev("nSolve(@e^x=0,x)") == "No solution found"


def test_solver_variable_with_a_value():
    """CAS-26(c): zeros(Expr,Var) is exp>list(solve(Expr=0,Var),Var) (RG p.203); with x:=3 solve() answers
    false, and the emulator refuses zeros/nSolve/fMin instead of returning zeros of the unevaluated text."""
    assert run("x:=3", "solve(x^2=4,x)") is False
    for call in ("zeros(x^2-4,x)", "nSolve(x^2=2,x)", "fMin(x^2,x)"):
        refused("x:=3", call)


def test_nsolve_without_guess_is_perturbed_in_the_descending_configuration():
    """CAS-26(d): the calculator's choice among several roots is not documented; the 'desc' runs of the
    vector runner return the other root, so a library call without guess/bounds cannot pass its vectors.
    With a guess or bounds the result is the same in both configurations."""
    a, b = (to_float(Calculator(zeros_order=o).eval("nSolve(x^2=2,x)")) for o in ("asc", "desc"))
    assert {round(a, 6), round(b, 6)} == {round(-math.sqrt(2), 6), round(math.sqrt(2), 6)}
    for text in ("nSolve(x^2=2,x=1)", "nSolve(x^2=2,x,0,5)", "nSolve(x^3=2,x)"):
        a, b = (to_float(Calculator(zeros_order=o).eval(text)) for o in ("asc", "desc"))
        assert a == b


# ------------------------------------------------------------------------------- integrals (CAS-02/16)
def test_improper_integrals():
    """RG p.224 (discontinuities are located, the interval is subdivided): convergent improper integrals
    have their value, divergence gives infinity, poles with opposite signs undef."""
    assert ev("integral(1/sqrt(x),x,0,1)") == 2 and ev("integral(ln(x),x,0,1)") == -1
    assert ev("integral(1/x^2,x,-1,1)") == sp.oo and ev("integral(1/x,x,1,infinity)") == sp.oo
    assert ev("integral(1/x,x,-1,1)") is sp.nan
    assert to_float(ev("integral(1/x^2,x,1,infinity)", calc="approx")) == pytest.approx(1.0)
    assert ev("integral(x^2,x,1,0)") == sp.Rational(-1, 3)
    refused("nInt(1/(x-1),x,0,3)")                                          # no six-digit result


def test_antiderivative_keeps_logarithms_of_the_integrand():
    """CAS-16: only logarithms introduced by the integration get an absolute value: the anti-derivative of
    ln(x) stays x*ln(x)-x."""
    calc = Calculator()
    calc.eval("zq1:=integral(ln(x),x)")
    assert "abs" not in ascii_form(calc.string(calc.eval("zq1")))
    assert to_float(calc.eval("zq1|x=2")) == pytest.approx(2 * math.log(2) - 2)
    calc.eval("zq2:=integral(tan(x),x)")
    assert to_float(calc.eval("approx(zq2|x=2)")) == pytest.approx(-math.log(abs(math.cos(2))))


# ----------------------------------------------------------------------------- distributions (STAT-07)
def test_undocumented_distribution_arguments_are_refused():
    """STAT-07 (b)-(e): non-integer XVal/bounds of discrete distributions, Area 0 or 1, one list bound with
    one number, lambda = 0 - none of them is defined on RG p.20/95/125/132/133."""
    for text in ("binomPdf(5,0.5,2.5)", "poissPdf(3,2.5)", "binomCdf(10,0.5,2.5,4.5)", "poissCdf(3,1.5)",
                 "invNorm(0)", "invNorm(1)", "invt(0,5)", "invt(1,5)", "binomCdf(10,0.5,1,{3,4})",
                 "normCdf({-1,-2},1)", "tCdf(0,{1,2},5)", "poissCdf(3,{1,2},5)", "poissPdf(0,2)",
                 "poissCdf(0,1,2)", "normCdf(1,-1)", "tCdf(2,1,5)", "poissCdf(3,5,2)"):
        refused(text)
    assert to_float(ev("binomCdf(10,0.5,{1,2},{3,4})").items[1]) == pytest.approx(
        sum(math.comb(10, k) for k in (2, 3, 4)) / 1024)
    assert to_float(ev("binomCdf(10,0.5,3,3)")) == pytest.approx(math.comb(10, 3) / 1024)


def test_t_distribution_tail_is_accurate():
    """STAT-06: tCdf uses the survival function in the upper tail.  For df=1 (Cauchy) the tail is
    arctan(1/x)/pi."""
    assert to_float(ev("tCdf(1000000,infinity,1)")) == pytest.approx(math.atan(1e-6) / math.pi, rel=1e-9)


# --------------------------------------------------------------------------------- finance (STAT-11)
def test_finance_domain_errors():
    """STAT-11(d): a rate of -100 % or less per compounding period has no real growth factor (Domain error)."""
    assert code("nom(-150,2)") == 260 and code("eff(-250,2)") == 260 and code("tvmFV(10,-150,-1000,0)") == 260
    assert code("tvmFV(10,5,-1000,0,0,1)") == 260 and code("tvmFV(10,5,-1000,0,1,1,2)") == 260
    assert to_float(ev("tvmFV(10,5,-1000,0,12.,12.)")) == pytest.approx(1000 * (1 + 0.05 / 12) ** 10)


def test_tvmi_still_refuses_ambiguous_rates():
    """STAT-11(b): with two mathematically possible rates the calculator's answer is not documented."""
    refused("tvmI(240,100000,-1000,1319.6,12,12)")
    refused("tvmI(10,1000,100,0)")                                          # no rate at all


def test_irr_with_large_frequencies_is_fast_and_right():
    """STAT-11(c): CFFreq up to 9999 (RG p.95).  3000 payments of 1 for 1000: (1-(1+r)^-3000)/r = 1000."""
    rate = optimize.brentq(lambda r: (1 - (1 + r) ** -3000) / r - 1000, 1e-6, 0.01, xtol=1e-16)
    start = time.time()
    got = to_float(ev("irr(-1000,{1},{3000})"))
    assert time.time() - start < 5
    assert got == pytest.approx(100 * rate, rel=1e-9)
    assert to_float(ev("irr(-1000,{100,1100},{9,1})")) == pytest.approx(10.0)
    assert code("irr(-100,{-50,-60})") == 260


# ------------------------------------------------------------------- vector checker and mode-neutral values
def test_vector_checker_evaluates_exact_trig_constants_under_the_document_modes():
    """An exact result such as arctan(2) is mode-neutral (its meaning depends on the angle mode in force,
    as on the calculator).  The checker evaluates it under the document's modes, so it matches only the
    mode it was computed for."""
    rad, deg = Calculator(cplx="rect"), Calculator(angle="deg", cplx="rect")
    v_rad, v_deg = rad.eval("angle(1+2*@i)"), deg.eval("angle(1+2*@i)")
    with pytest.raises(ValueError):
        to_float(v_rad)
    assert Checker(rad).check(v_rad, {"value": math.atan(2), "tol": "rel 1e-12"}) is None
    assert Checker(deg).check(v_deg, {"value": math.degrees(math.atan(2)), "tol": "rel 1e-12"}) is None
    assert Checker(deg).check(v_rad, {"value": math.atan(2), "tol": "rel 1e-12"}) is not None
    assert Checker(rad).check(rad.eval("sin(x)+1"), {"equals": "1+sin(x)", "at": {"x": 1}}) is None


def test_desolve_constant_numbering_differs_between_configurations():
    """CAS-05: the suffix of the arbitrary constant changes from call to call (RG p.50: c3, c4 ...); the
    'desc' configuration starts with another number so that library code cannot rely on @c1."""
    first = ascii_form(Calculator().string(Calculator().eval("deSolve(y'=y,x,y)")))
    other = Calculator(zeros_order="desc")
    assert first == "y=@c1*@e^(x)" and "@c1" not in ascii_form(other.string(other.eval("deSolve(y'=y,x,y)")))
    calc = Calculator()
    calc.eval("deSolve(y'=y,x,y)")
    assert "@c2" in ascii_form(calc.string(calc.eval("deSolve(y'=2*y,x,y)")))
