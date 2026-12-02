"""Independent review of emulator: MATH, STRINGS, LISTS, MATRICES.

Every test states one behaviour of the real calculator as documented in its
reference guide ("RG p.N" = printed page of the English edition; the worked
examples are screenshots in the guide).

Expected values come from the guide or from independent arithmetic - never from
emulator output.  Tests that FAIL are review findings (the emulator deviates from
the guide); they are kept as regression tests for the fix.  The section headers
"FINDING Mxx" are the ids of the findings.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from emulator import (Calculator, NotEmulated, NotWhitelisted, CalcError, CalcList, CalcMatrix, CalcRel,  # noqa: E402
                        CalcSyntaxError, VOID, calc_equal, to_float)
from emulator.format import ascii_form  # noqa: E402


# ----------------------------------------------------------------- helpers
def ev(text: str, **modes):
    return Calculator(**modes).eval(text)


def show(text: str, **modes) -> str:
    """Result as ASCII text (special device characters replaced by their ASCII spellings)."""
    calc = Calculator(**modes)
    return ascii_form(calc.string(calc.eval(text)))


def num(text: str, **modes):
    return to_float(ev(text, **modes))


def code_of(text: str, **modes):
    """Device error code raised by ``text`` (pytest fails if nothing is raised)."""
    with pytest.raises(CalcError) as info:
        ev(text, **modes)
    assert not isinstance(info.value, (NotEmulated, NotWhitelisted)), info.value
    return info.value.code


def is_float(v) -> bool:
    return isinstance(v, sp.Basic) and v.has(sp.Float)


def is_exact(v) -> bool:
    return isinstance(v, sp.Basic) and not v.has(sp.Float)


def close(a, b, tol=1e-9) -> bool:
    return abs(complex(a) - complex(b)) <= tol * max(1.0, abs(complex(b)))


# ======================================================================
# PART 1 - behaviour that was checked and found faithful (regression net)
# ======================================================================

# ------------------------------------------------------------ elementary
def test_abs_guide_examples():
    """RG p.8: abs({pi/2,-pi/3}) = {pi/2,pi/3}; abs(2-3i) = sqrt(13); abs(x+y*i) = sqrt(x^2+y^2)."""
    assert ev("abs({pi/2,-pi/3})") == CalcList([sp.pi / 2, sp.pi / 3])
    assert ev("abs(2-3*@i)", cplx="rect") == sp.sqrt(13)
    x, y = sp.Symbol("x", real=True), sp.Symbol("y", real=True)
    assert sp.simplify(ev("abs(x+y*@i)", cplx="rect") - sp.sqrt(x**2 + y**2)) == 0


def test_sqrt_exact_and_float():
    """RG p.224: sqrt(4)=2, sqrt({9,a,4})={3,sqrt(a),2}; a decimal argument gives a decimal result."""
    assert ev("sqrt(4)") == 2 and is_exact(ev("sqrt(4)"))
    assert show("sqrt({9,a,4})") == "{3,sqrt(a),2}"
    r = ev("sqrt(2.)")
    assert is_float(r) and close(r, math.sqrt(2))


def test_exp_guide_examples():
    """RG p.65: exp(1)=e, exp(1.)=2.71828, exp({1,1.,0.5}) = {e,2.71828,1.64872}."""
    assert ev("exp(1)") == sp.E
    assert show("exp(1.)") == "2.71828"
    assert show("exp({1,1.,0.5})") == "{@e,2.71828,1.64872}"


def test_ln_guide_examples():
    """RG p.104: ln(2.)=0.693147; Rectangular: ln({-3,1.2,5}) = {ln(3)+pi*i, 0.182322, ln(5)}."""
    assert show("ln(2.)") == "0.693147"
    r = ev("ln({-3,1.2,5})", cplx="rect")
    assert close(to_float(r.items[0]), complex(math.log(3), math.pi))
    assert is_float(r.items[1]) and close(r.items[1], math.log(1.2))
    assert r.items[2] == sp.log(5)


def test_log_base_and_argument_order():
    """RG p.107: log(2.)=0.30103 (base 10), log(2.,4)=0.5 (value first, base second)."""
    assert show("log(2.)") == "0.30103"
    assert show("log(2.,4)") == "0.5"
    assert ev("log(100)") == 2 and ev("log(8,2)") == 3
    assert sp.simplify(sp.expand_log(ev("log(10,3)-log(5,3)") - sp.log(2) / sp.log(3), force=True)) == 0


def test_log_negative_real_mode_is_non_real_result():
    """RG p.107 screenshot: complex format Real, log({-3,1.2,5}) -> "Error: Non-real result" (error 800)."""
    assert code_of("log({-3,1.2,5})") == 800


# ------------------------------------------------------------------ trig
@pytest.mark.parametrize("text,mode,expected", [
    ("sin((pi/4)@r)", "deg", sp.sqrt(2) / 2), ("sin(45)", "deg", sp.sqrt(2) / 2),
    ("sin(50)", "grad", sp.sqrt(2) / 2), ("sin(pi/4)", "rad", sp.sqrt(2) / 2), ("sin(45@d)", "rad", sp.sqrt(2) / 2),
    ("cos(45)", "deg", sp.sqrt(2) / 2), ("cos(45@d)", "grad", sp.sqrt(2) / 2), ("cos((pi/4)@r)", "grad", sp.sqrt(2) / 2),
    ("tan(45)", "deg", sp.Integer(1)), ("tan(pi/4)", "rad", sp.Integer(1)), ("tan((pi/4)@r)", "deg", sp.Integer(1)),
])
def test_trig_exact_values_in_each_angle_mode(text, mode, expected):
    """RG p.168 (sin), p.30 (cos), p.184 (tan): the argument is read in the current angle mode;
    the post-operators degree (p.230) and radian (p.229) override it."""
    r = ev(text, angle=mode)
    assert is_exact(r) and sp.simplify(r - expected) == 0


def test_trig_lists_and_poles():
    """RG p.168/30/184 Degree: sin({0,60,90}) = {0,sqrt(3)/2,1}; cos({0,60,90}) = {1,1/2,0};
    tan({0,60,90}) = {0,sqrt(3),undef}; Gradian: tan({0,50,100}) = {0,1,undef}."""
    assert ev("sin({0,60,90})", angle="deg") == CalcList([sp.Integer(0), sp.sqrt(3) / 2, sp.Integer(1)])
    assert ev("cos({0,60,90})", angle="deg") == CalcList([sp.Integer(1), sp.Rational(1, 2), sp.Integer(0)])
    assert show("tan({0,60,90})", angle="deg") == "{0,sqrt(3),undef}"
    assert show("tan({0,50,100})", angle="grad") == "{0,1,undef}"
    assert show("tan({pi,pi/3,-pi,pi/4})") == "{0,sqrt(3),0,1}"


@pytest.mark.parametrize("text,mode,expected", [
    ("arcsin(1)", "deg", "90"), ("arcsin(1)", "grad", "100"), ("arccos(1)", "deg", "0"),
    ("arccos(0)", "grad", "100"), ("arctan(1)", "deg", "45"), ("arctan(1)", "grad", "50"),
    ("arcsin({0,0.2,0.5})", "rad", "{0,0.201358,0.523599}"),
    ("arccos({0,0.2,0.5})", "rad", "{pi/2,1.36944,1.0472}"),
    ("arctan({0,0.2,0.5})", "rad", "{0,0.197396,0.463648}"),
])
def test_inverse_trig_results_follow_angle_mode(text, mode, expected):
    """RG p.169 (arcsin), p.31 (arccos), p.184 (arctan): results are returned in the current angle mode."""
    assert show(text, angle=mode) == expected


def test_inverse_trig_float_in_degree_mode():
    """RG p.169/31: the result is in degrees also for decimal arguments: arcsin(0.5)=30., arccos(0.5)=60."""
    assert close(num("arcsin(0.5)", angle="deg"), 30.0)
    assert close(num("arccos(0.5)", angle="deg"), 60.0)
    assert close(num("arctan(2.)", angle="deg"), math.degrees(math.atan(2)))


def test_degree_and_radian_post_operators_in_each_mode():
    """RG p.230: degree sign multiplies by pi/180 in Radian, is neutral in Degree, multiplies by 10/9 in
    Gradian.  RG p.229: radian sign multiplies by 180/pi in Degree mode."""
    assert ev("45@d", angle="rad") == sp.pi / 4
    assert ev("45@d", angle="deg") == 45
    assert ev("90@d", angle="grad") == 100
    assert ev("pi@r", angle="deg") == 180
    assert ev("pi@r", angle="grad") == 200
    assert ev("pi@r", angle="rad") == sp.pi
    assert ev("{30,60}@d", angle="rad") == CalcList([sp.pi / 6, sp.pi / 3])


def test_radian_post_operator_list_example():
    """RG p.229: cos({0r,(pi/12)r,-(pi)r}) = {1,(sqrt(3)+1)*sqrt(2)/4,-1} in Degree, Gradian or Radian mode."""
    for mode in ("deg", "grad", "rad"):
        r = ev("cos({0@r,(pi/12)@r,-(pi)@r})", angle=mode)
        assert r.items[0] == 1 and r.items[2] == -1
        assert sp.simplify(r.items[1] - (sp.sqrt(3) + 1) * sp.sqrt(2) / 4) == 0


def test_hyperbolic_functions():
    """RG p.169: sinh(1.2)=1.50946, sinh({0,1.2,3.})={0,1.50946,10.0179}; p.185: tanh(1.2)=0.833655,
    tanh({0,1})={0,tanh(1)}; p.32: Degree mode cosh((pi/4)r) = cosh(45)."""
    assert show("sinh(1.2)") == "1.50946"
    assert show("sinh({0,1.2,3.})") == "{0,1.50946,10.0179}"
    assert show("tanh(1.2)") == "0.833655"
    assert show("tanh({0,1})") == "{0,tanh(1)}"
    assert show("cosh((pi/4)@r)", angle="deg") == "cosh(45)"
    assert close(num("cosh(1.)", angle="deg"), math.cosh(1.0))          # no angle scaling for plain numbers


# ---------------------------------------------------- integer / fraction parts
def test_floor_ceiling_int_guide_examples():
    """RG p.72: floor(-2.14)=-3., floor({3/2,0,-5.3})={1,0,-6.}; p.21: ceiling(.456)=1.,
    ceiling({-3.1,1,2.5})={-3.,1,3.}; p.92: int(-2.5)=-3., int([-1.234,0,0.37])=[-2.,0,0.]."""
    assert show("floor(-2.14)") == "-3."
    assert show("floor({3/2,0,-5.3})") == "{1,0,-6.}"
    assert show("ceiling(.456)") == "1."
    assert show("ceiling({-3.1,1,2.5})") == "{-3.,1,3.}"
    assert show("int(-2.5)") == "-3."
    assert show("int([-1.234,0,0.37])") == "[[-2.,0,0.]]"
    assert ev("floor(-5/2)") == -3 and ev("ceiling(-5/2)") == -2 and ev("int(-5/2)") == -3


def test_ipart_fpart_keep_sign():
    """RG p.95: iPart(-1.234)=-1., iPart({3/2,-2.3,7.003})={1,-2.,7.}; p.75: fPart(-1.234)=-0.234,
    fPart({1,-2.3,7.003})={0,-0.3,0.003}."""
    assert show("iPart(-1.234)") == "-1."
    assert show("iPart({3/2,-2.3,7.003})") == "{1,-2.,7.}"
    assert show("fPart(-1.234)") == "-0.234"
    assert show("fPart({1,-2.3,7.003})") == "{0,-0.3,0.003}"
    assert ev("iPart(-7/2)") == -3 and ev("fPart(-7/2)") == sp.Rational(-1, 2)


def test_round_guide_examples_and_limits():
    """RG p.156: round(1.234567,3)=1.235; round({pi,sqrt(2),ln(2)},4)={3.1416,1.4142,0.6931};
    round([ln(5),ln(3);pi,e^1],1)=[1.6,1.1;3.1,2.7]; digits must be an integer 0..12."""
    assert show("round(1.234567,3)") == "1.235"
    assert show("round({pi,sqrt(2),ln(2)},4)") == "{3.1416,1.4142,0.6931}"
    assert show("round([ln(5),ln(3);pi,@e^(1)],1)") == "[[1.6,1.1][3.1,2.7]]"
    assert code_of("round(2/3,13)") == 260
    assert code_of("round(2/3,-1)") == 260
    assert close(num("round(1/3)"), 0.333333333333)                      # 12 significant digits


def test_sign_guide_examples():
    """RG p.166: sign(-3.2)=-1., sign({2,3,4,-5})={1,1,1,-1}, sign(1+abs(x))=1."""
    assert show("sign(-3.2)") == "-1."
    assert show("sign({2,3,4,-5})") == "{1,1,1,-1}"
    assert ev("sign(1+abs(x))") == 1


@pytest.mark.parametrize("text,expected", [
    ("mod(7,0)", "7"), ("mod(7,3)", "1"), ("mod(-7,3)", "2"), ("mod(7,-3)", "-2"), ("mod(-7,-3)", "-1"),
    ("mod({12,-14,16},{9,7,-5})", "{3,0,-4}"),
    ("remain(7,0)", "7"), ("remain(7,3)", "1"), ("remain(-7,3)", "-1"), ("remain(7,-3)", "1"),
    ("remain(-7,-3)", "-1"), ("remain({12,-14,16},{9,7,-5})", "{3,0,1}"),
    ("remain([9,-7;6,4],[4,3;4,-3])", "[[1,-1][2,1]]"),
])
def test_mod_and_remain_with_negative_arguments(text, expected):
    """RG p.116: mod(x,0)=x, mod(x,y)=x-y*floor(x/y) (sign of the second argument);
    RG p.150: remain(x,0)=x, remain(x,y)=x-y*iPart(x/y) (sign of the first argument)."""
    assert show(text) == expected


def test_mod_remain_fractions_and_floats():
    """RG p.116/150 identities applied to rationals and decimals."""
    assert ev("mod(-1/2,1/3)") == sp.Rational(1, 6)
    assert ev("remain(-1/2,1/3)") == sp.Rational(-1, 6)
    assert close(num("mod(-7.5,2)"), 0.5) and close(num("remain(-7.5,2)"), -1.5)
    assert close(num("mod(5.5,-2)"), -0.5)


def test_gcd_lcm_guide_examples():
    """RG p.78: gcd(18,33)=3, gcd({12,14,16},{9,7,5})={3,7,1}, gcd of fractional floats is 1.0;
    RG p.97: lcm(6,9)=18, lcm({1/3,-14,16},{2/15,7,5})={2/3,14,80}."""
    assert ev("gcd(18,33)") == 3
    assert show("gcd({12,14,16},{9,7,5})") == "{3,7,1}"
    assert show("gcd([2,4;6,8],[4,8;12,16])") == "[[2,4][6,8]]"
    assert show("gcd(4.5,6)") == "1."
    assert ev("gcd(2/3,4/9)") == sp.Rational(2, 9)
    assert ev("lcm(6,9)") == 18
    assert show("lcm({1/3,-14,16},{2/15,7,5})") == "{2/3,14,80}"
    assert code_of("gcd(12,18,24)") == 940 and code_of("gcd({12,18})") == 930


def test_max_min_all_forms():
    """RG p.112/115: two expressions, two lists (pairwise), one list (extreme element), one matrix
    (row vector of the column extremes)."""
    assert show("max(2.3,1.4)") == "2.3" and show("min(2.3,1.4)") == "1.4"
    assert show("max({1,2},{-4,3})") == "{1,3}" and show("min({1,2},{-4,3})") == "{-4,2}"
    assert show("max({0,1,-7,1.3,0.5})") == "1.3" and show("min({0,1,-7,1.3,0.5})") == "-7"
    assert show("max([1,-3,7;-4,0,0.3])") == "[[1,0,7]]"
    assert show("min([1,-3,7;-4,0,0.3])") == "[[-4,-3,0.3]]"
    assert code_of("max({1,2},{1,2,3})") == 240
    assert code_of("max(1,2,3)") == 940


def test_real_imag_conj_guide_examples():
    """RG p.146: real(2+3i)=2, real(z)=z, real(x+i*y)=x; p.91: imag(1+2i)=2, imag(z)=0, imag(x+i*y)=y;
    p.28: conj(1+2i)=1-2i, conj([2,1-3i;-i,-7])=[2,1+3i;i,-7], conj(z)=z."""
    assert ev("real(2+3*@i)") == 2 and show("real(z)") == "z" and show("real(x+@i*y)") == "x"
    assert show("real({a+@i*b,3,@i})") == "{a,3,0}"
    assert ev("imag(1+2*@i)") == 2 and ev("imag(z)") == 0 and show("imag(x+@i*y)") == "y"
    assert show("imag({-3,4-@i,@i})") == "{0,-1,1}"
    assert ev("conj(1+2*@i)", cplx="rect") == 1 - 2 * sp.I
    assert ev("conj([2,1-3*@i;-@i,-7])", cplx="rect") == CalcMatrix([[2, 1 + 3 * sp.I], [sp.I, -7]])
    assert show("conj(z)") == "z"


def test_angle_in_each_angle_mode():
    """RG p.10: Degree angle(0+2i)=90; Gradian angle(0+3i)=100; Radian angle(1+i)=pi/4."""
    assert ev("angle(0+2*@i)", angle="deg", cplx="rect") == 90
    assert ev("angle(0+3*@i)", angle="grad", cplx="rect") == 100
    assert ev("angle(1+@i)", cplx="rect") == sp.pi / 4
    r = ev("angle({1+2*@i,3+0*@i,0-4*@i})", cplx="rect")
    # maintainer note (fix of M13): the first element is now the mode-neutral arctan(2), as on the device
    # (tan^-1(2)); its numeric value depends on the angle mode and is obtained with approx().
    first = to_float(ev("approx(angle({1+2*@i,3+0*@i,0-4*@i}))", cplx="rect").items[0])
    assert close(first, math.atan2(2, 1)) and r.items[1] == 0 and r.items[2] == -sp.pi / 2


def test_approx_guide_examples():
    """RG p.13: approx(1/3)=0.333333, approx({1/3,1/9}), approx({sin(pi),cos(pi)})={0.,-1.},
    approx([sqrt(2),sqrt(3)])=[1.41421,1.73205]."""
    assert show("approx(1/3)") == "0.333333"
    assert show("approx({1/3,1/9})") == "{0.333333,0.111111}"
    assert show("approx({sin(pi),cos(pi)})") == "{0.,-1.}"
    assert show("approx([sqrt(2),sqrt(3)])") == "[[1.41421,1.73205]]"


def test_exact_guide_examples():
    """RG p.64: exact(0.25)=1/4, exact(0.333333)=333333/1000000, exact(0.333333,0.001)=1/3,
    exact(3.5x+y)=7x/2+y, exact({0.2,0.33,4.125})={1/5,33/100,33/8}."""
    assert ev("exact(0.25)") == sp.Rational(1, 4)
    assert ev("exact(0.333333)") == sp.Rational(333333, 1000000)
    assert ev("exact(0.333333,0.001)") == sp.Rational(1, 3)
    assert show("exact(3.5*x+y)") == "7*x/2+y"
    assert show("exact({0.2,0.33,4.125})") == "{1/5,33/100,33/8}"


def test_root_argument_order_and_real_branch():
    """RG p.154: root(8,3)=2, root(3,3)=3^(1/3), root(3.,3)=1.44225; RG p.214: in the real domain odd
    roots of negative numbers use the real branch."""
    assert ev("root(8,3)") == 2
    assert show("root(3,3)") == "3^(1/3)"
    assert show("root(3.,3)") == "1.44225"
    assert ev("root(-8,3)") == -2 and ev("(-8)^(1/3)") == -2 and ev("(-27)^(2/3)") == 9
    assert ev("root(2)") == sp.sqrt(2)


def test_is_prime():
    """RG p.96: isPrime(5)=true, isPrime(6)=false; whole numbers >= 2 only."""
    assert ev("isPrime(5)") is True and ev("isPrime(6)") is False
    assert ev("isPrime(152417172689)") is False             # = 123457 * 1234577
    assert ev("isPrime(1)") is False and ev("isPrime(2)") is True


def test_ncr_npr_rules():
    """RG p.120: nCr(Expr,0)=1, nCr(Expr,negInteger)=0, nCr(Expr,posInteger)=Expr(Expr-1).../posInteger!;
    RG p.126: nPr(Expr,0)=1, nPr(Expr,negInteger)=1/((Expr+1)...(Expr-negInteger))."""
    z = sp.Symbol("z", real=True)
    assert sp.expand(ev("nCr(z,3)") - z * (z - 1) * (z - 2) / 6) == 0
    assert ev("nCr(z,0)") == 1 and ev("nCr(z,-2)") == 0
    assert show("nCr({5,4,3},{2,4,2})") == "{10,1,3}"
    assert show("nCr([6,5;4,3],[2,2;2,2])") == "[[15,10][6,3]]"
    assert sp.expand(ev("nPr(z,3)") - z * (z - 1) * (z - 2)) == 0
    assert sp.simplify(ev("nPr(z,-3)") - 1 / ((z + 1) * (z + 2) * (z + 3))) == 0
    assert ev("nPr(z,0)") == 1
    assert show("nPr({5,4,3},{2,4,2})") == "{20,24,6}"
    assert ev("nCr(z,3)|z=5") == 10 and ev("nPr(z,3)|z=5") == 60


def test_factorial_and_percent_post_operators():
    """RG p.222: 5!=120, {5,4,3}!={120,24,6}, [1,2;3,4]!=[1,2;6,24]; RG p.217: 13% = 13/100 (0.13);
    RG p.257: post operators bind tighter than ^ and negation."""
    assert ev("5!") == 120 and show("{5,4,3}!") == "{120,24,6}" and show("[1,2;3,4]!") == "[[1,2][6,24]]"
    assert ev("13%") == sp.Rational(13, 100)
    assert show("approx(({1,10,100})%)") == "{0.01,0.1,1.}"
    assert ev("2^3!") == 64 and ev("-3!") == -6 and ev("0!") == 1


# ------------------------------------------------------- modes / contagion
def test_auto_mode_decimal_contagion():
    """RG p.211-213 examples: {1.,2,3}*{4,5,6} = {4.,10,18}; {1.,2,3}/{4,5,6} = {0.25,2/5,1/2}:
    only operations that involve a decimal give a decimal."""
    assert show("{1.,2,3}*{4,5,6}") == "{4.,10,18}"
    assert show("{1.,2,3}/{4,5,6}") == "{0.25,2/5,1/2}"
    assert show("[1,2;3,4]*0.01") == "[[0.01,0.02][0.03,0.04]]"
    assert is_float(ev("2.*pi")) and is_exact(ev("2*pi"))


def test_approximate_mode_makes_results_decimal():
    """RG p.86/164 (mode 5 = 2 Approximate): numeric results are decimal; RG p.160 seq example
    sum(seq(1/n^2,n,1,10,1)) = 1.54977 with ctrl+enter."""
    assert show("sum(seq(1/n^2,n,1,10,1))", calc="approx") == "1.54977"
    assert show("sum(seq(1/n^2,n,1,10,1))") == "1968329/1270080"
    assert show("1/3", calc="approx") == "0.333333"
    assert show("sqrt(2)", calc="approx") == "1.41421"


def test_real_vs_rectangular_format():
    """RG p.267 (error 1100 example) / p.104: in the Real setting sqrt(-1) and ln(-3) are errors;
    Rectangular gives complex results."""
    with pytest.raises(CalcError):
        ev("sqrt(-1)")
    with pytest.raises(CalcError):
        ev("ln(-1)")
    with pytest.raises(CalcError):
        ev("arcsin(2)")
    assert ev("sqrt(-4)", cplx="rect") == 2 * sp.I
    assert ev("ln(-1)", cplx="rect") == sp.I * sp.pi
    assert close(num("arcsin(2.)", cplx="rect"), complex(math.pi / 2, -math.log(2 + math.sqrt(3))))


def test_complex_input_is_allowed_in_real_format():
    """Real format only forbids non-real RESULTS of real input; entering i is allowed (RG p.146 real(2+3i),
    p.28 conj(1+2i) are printed without a mode note)."""
    assert ev("(1+@i)*(1-@i)") == 2
    assert ev("@i^2") == -1
    assert ev("abs(3+4*@i)") == 5


def test_infinity_arithmetic_basic():
    """RG p.255 (infinity) and the usual rules of the device: inf+1=inf, 1/inf=0, inf-inf=undef, 0*inf=undef."""
    assert ev("infinity+1") == sp.oo and ev("-infinity") == -sp.oo
    assert ev("1/infinity") == 0
    assert ev("infinity-infinity") is sp.nan and ev("0*infinity") is sp.nan
    assert ev("infinity>5") is True
    assert ev("1/0") is sp.nan


# ----------------------------------------------------------------- strings
def test_string_guide_examples():
    """RG p.181: string(1.2345)="1.2345", string(1+2)="3", string(cos(x)+sqrt(3))="cos(x)+√(3)"."""
    assert ev("string(1.2345)") == "1.2345"
    assert ev("string(1+2)") == "3"
    assert ev("string(cos(x)+sqrt(3))") == "cos(x)+√(3)"
    assert ev("string(x)") == "x"


def test_expr_guide_examples():
    """RG p.67: expr("1+2+x^2+x") = x^2+x+3; expr("expand((1+x)^2)") = x^2+2x+1."""
    x = sp.Symbol("x", real=True)
    assert sp.expand(ev('expr("1+2+x^2+x")') - (x**2 + x + 3)) == 0
    assert sp.expand(ev('expr("expand((1+x)^2)")') - (x**2 + 2 * x + 1)) == 0
    assert code_of("expr(5)") == 130


def test_concatenation_needs_strings():
    """RG p.222 (& append): String1 & String2; numbers must be converted with string()."""
    assert ev('"Hello "&"Nick"') == "Hello Nick"
    assert ev('"a"&string(1)') == "a1"
    with pytest.raises(CalcError):
        ev('"a"&1')


def test_instring():
    """RG p.92: inString("Hello there","the")=7; inString("ABCEFG","D")=0; search begins at Start."""
    assert ev('inString("Hello there","the")') == 7
    assert ev('inString("ABCEFG","D")') == 0
    assert ev('inString("Hello there","e",3)') == 9
    assert ev('inString("Hello there","e",12)') == 0


def test_left_right_mid():
    """RG p.97: left("Hello",2)="He", left({1,3,-2,4},3)={1,3,-2}, left(x<3)=x; p.153: right({1,3,-2,4},3)
    ={3,-2,4}, right("Hello",2)="lo", right(x<3)=3; p.114: mid examples incl. Count=0 -> "" / {}."""
    assert ev('left("Hello",2)') == "He" and ev('right("Hello",2)') == "lo"
    assert show("left({1,3,-2,4},3)") == "{1,3,-2}" and show("right({1,3,-2,4},3)") == "{3,-2,4}"
    assert show("left(x<3)") == "x" and ev("right(x<3)") == 3
    assert ev('mid("Hello there",2)') == "ello there"
    assert ev('mid("Hello there",7,3)') == "the"
    assert ev('mid("Hello there",1,5)') == "Hello"
    assert ev('mid("Hello there",1,0)') == ""
    assert show("mid({9,8,7,6},3)") == "{7,6}" and show("mid({9,8,7,6},2,2)") == "{8,7}"
    assert show("mid({9,8,7,6},1,0)") == "{}"
    assert ev('mid({"A","B","C","D"},2,2)') == CalcList(["B", "C"])


def test_dim_char_ord():
    """RG p.53: dim({0,1,2})=3, dim("Hello")=5, dim("Hello "&"there")=11, dim([1,-1;2,-2;3,5])={3,2};
    p.23: char(38)="&", char(65)="A"; p.131: ord("hello")=104, ord(char(24))=24, ord({"alpha","beta"})={97,98}."""
    assert ev("dim({0,1,2})") == 3 and ev('dim("Hello")') == 5 and ev('dim("Hello "&"there")') == 11
    assert show("dim([1,-1;2,-2;3,5])") == "{3,2}"
    assert ev("char(38)") == "&" and ev("char(65)") == "A"
    assert ev('ord("hello")') == 104 and ev("ord(char(24))") == 24
    assert show('ord({"alpha","beta"})') == "{97,98}"


def test_format_guide_examples():
    """RG p.74-75: format(1.234567,"f3")="1.235", "s2" -> "1.23E0", "e3" -> "1.235E0", "g3" -> "1.235",
    format(1234.567,"g3")="1,234.567", format(1.234567,"g3,r:")="1:235"."""
    assert ev('format(1.234567,"f3")') == "1.235"
    assert ascii_form(ev('format(1.234567,"s2")')) == "1.23E0"
    assert ascii_form(ev('format(1.234567,"e3")')) == "1.235E0"
    assert ev('format(1.234567,"g3")') == "1.235"
    assert ev('format(1234.567,"g3")') == "1,234.567"
    assert ev('format(1.234567,"g3,r:")') == "1:235"


# ------------------------------------------------------------------- lists
def test_augment_seq_newlist():
    """RG p.16: augment({1,-3,2},{5,4}); p.160: seq(n^2,n,1,6), seq(1/n,n,1,10,2); p.121: newList(4)."""
    assert show("augment({1,-3,2},{5,4})") == "{1,-3,2,5,4}"
    assert show("augment([1,2;3,4],[5;6])") == "[[1,2,5][3,4,6]]"
    assert show("seq(n^2,n,1,6)") == "{1,4,9,16,25,36}"
    assert show("seq(1/n,n,1,10,2)") == "{1,1/3,1/5,1/7,1/9}"
    assert show("newList(4)") == "{0,0,0,0}"
    assert ev("n:=5:seq(n^2,n,1,3):n") == 5              # "The original contents of Var are still there"


def test_sum_product_with_start_end():
    """RG p.182: sum({1,2,3,4,5})=15, sum({a,2a,3a})=6a, sum({1,3,5,7,9},3)=21, matrix forms;
    RG p.139: product({4,5,8,9},2,3)=40, product of matrix columns and row range."""
    assert ev("sum({1,2,3,4,5})") == 15 and show("sum({a,2*a,3*a})") == "6*a"
    assert ev("sum({1,3,5,7,9},3)") == 21 and ev("sum({1,3,5,7,9},2,4)") == 15
    assert show("sum([1,2,3;4,5,6])") == "[[5,7,9]]"
    assert show("sum([1,2,3;4,5,6;7,8,9],2,3)") == "[[11,13,15]]"
    assert ev("product({1,2,3,4})") == 24 and ev("product({4,5,8,9},2,3)") == 40
    assert show("product([1,2,3;4,5,6;7,8,9])") == "[[28,80,162]]"
    assert show("product([1,2,3;4,5,6;7,8,9],1,2)") == "[[4,10,18]]"


def test_cumulative_sum_and_delta_list():
    """RG p.42: cumulativeSum({1,2,3,4})={1,3,6,10}, matrix form down the columns; p.103: deltaList."""
    assert show("cumulativeSum({1,2,3,4})") == "{1,3,6,10}"
    assert show("cumulativeSum([1,2;3,4;5,6])") == "[[1,2][4,6][9,12]]"
    assert show("deltaList({20,30,45,70})") == "{10,15,25}"


def test_mean_median_with_frequency_lists():
    """RG p.112: mean({0.2,0,1,-0.3,0.4})=0.26, mean({1,2,3},{3,2,1})=5/3, matrix forms;
    RG p.113: median({0.2,0,1,-0.3,0.4})=0.2, median([0.2,0;1,-0.3;0.4,-0.5])=[0.4,-0.3]."""
    assert show("mean({0.2,0,1,-0.3,0.4})") == "0.26"
    assert ev("mean({1,2,3},{3,2,1})") == sp.Rational(5, 3)
    assert show("mean([1/5,0;-1,3;2/5,-1/2])") == "[[-2/15,5/6]]"
    assert show("mean([1,2;3,4;5,6],[5,3;4,1;6,2])") == "[[47/15,11/3]]"
    assert show("median({0.2,0,1,-0.3,0.4})") == "0.2"
    assert show("median([0.2,0;1,-0.3;0.4,-0.5])") == "[[0.4,-0.3]]"
    assert ev("median({1,2,3,4},{1,1,1,3})") == sp.Rational(7, 2)     # 1,2,3,4,4,4 -> (3+4)/2
    assert code_of("mean({1,2,3},{1,1})") == 240


def test_standard_deviation_and_variance():
    """RG p.179-180: stDevPop({1,2,5,-6,3,-2})=sqrt(465)/6, stDevPop({1.3,2.5,-6.4},{3,2,5})=4.11107,
    stDevPop([1,2,5;-3,0,1;5,7,3])=[4*sqrt(6)/3,sqrt(78)/3,2*sqrt(6)/3]; stDevSamp(...)=sqrt(62)/2,
    4.33345, [4,sqrt(13),2], [2.7005,5.44695]; RG p.199-200: varPop({5,10,15,20,25,30})=875/12,
    varSamp({1,2,5,-6,3,-2})=31/2, varSamp({1,3,5},{4,6,2})=68/33, matrix forms."""
    assert ev("stDevPop({1,2,5,-6,3,-2})") == sp.sqrt(465) / 6
    assert show("stDevPop({1.3,2.5,-6.4},{3,2,5})") == "4.11107"
    r = ev("stDevPop([1,2,5;-3,0,1;5,7,3])")
    assert r == CalcMatrix([[4 * sp.sqrt(6) / 3, sp.sqrt(78) / 3, 2 * sp.sqrt(6) / 3]])
    assert show("stDevPop([-1.2,5.3;2.5,7.3;6,-4],[4,2;3,3;1,7])") == "[[2.52608,5.21506]]"
    assert ev("stDevSamp({1,2,5,-6,3,-2})") == sp.sqrt(62) / 2
    assert show("stDevSamp({1.3,2.5,-6.4},{3,2,5})") == "4.33345"
    assert ev("stDevSamp([1,2,5;-3,0,1;5,7,3])") == CalcMatrix([[4, sp.sqrt(13), 2]])
    assert show("stDevSamp([-1.2,5.3;2.5,7.3;6,-4],[4,2;3,3;1,7])") == "[[2.7005,5.44695]]"
    assert ev("varPop({5,10,15,20,25,30})") == sp.Rational(875, 12)
    assert ev("varSamp({1,2,5,-6,3,-2})") == sp.Rational(31, 2)
    assert ev("varSamp({1,3,5},{4,6,2})") == sp.Rational(68, 33)
    assert show("varSamp([1,2,5;-3,0,1;.5,.7,3])") == "[[4.75,1.03,4]]"
    assert show("varSamp([-1.1,2.2;3.4,5.1;-2.3,4.3],[6,3;2,4;5,1])") == "[[3.91731,2.08411]]"


def test_count():
    """RG p.35: count(2,4,6)=3, count({2,4,6})=3, count(2,{4,6},[8,10;12,14])=7; undef, strings and
    symbolic expressions are not counted."""
    assert ev("count(2,4,6)") == 3 and ev("count({2,4,6})") == 3
    assert ev("count(2,{4,6},[8,10;12,14])") == 7
    assert ev('count(1/2,3+4*@i,undef,"hello",x+5.)', cplx="rect") == 2


def test_sorta_sortd_parallel_lists():
    """RG p.175-176: SortA list1 sorts ascending in place; further lists are permuted in parallel;
    SortD list1,list2 with {2,1,4,3},{1,2,3,4} gives list2 = {3,4,1,2}."""
    assert show("list1:={2,1,4,3}:SortA list1:list1") == "{1,2,3,4}"
    assert show("list1:={1,2,3,4}:list2:={4,3,2,1}:SortA list2,list1:list2") == "{1,2,3,4}"
    assert show("list1:={1,2,3,4}:list2:={4,3,2,1}:SortA list2,list1:list1") == "{4,3,2,1}"
    assert show("list1:={2,1,4,3}:list2:={1,2,3,4}:SortD list1,list2:list1") == "{4,3,2,1}"
    assert show("list1:={2,1,4,3}:list2:={1,2,3,4}:SortD list1,list2:list2") == "{3,4,1,2}"


def test_list_arithmetic_broadcast_and_dimension_mismatch():
    """RG p.211-214 examples; error 240 "Dimension mismatch" for lists of unequal length (RG p.264)."""
    assert show("{22,pi,pi/2}+{10,5,pi/2}") == "{32,pi+5,pi}"
    assert show("15-{10,15,20}") == "{5,0,-5}" and show("{10,15,20}-15") == "{-5,0,5}"
    assert show("{1,2,3,4}^(-2)") == "{1,1/4,1/9,1/16}"
    assert show("{2,4,6}^2") == "{4,16,36}"
    assert code_of("{1,2}+{1,2,3}") == 240
    assert code_of("{1,2,3}/{1,2}") == 240
    assert code_of("{1,2}={1,2,3}") == 240


def test_list_index_errors():
    """RG p.264 error 230: "if the list {1,2,3,4} is stored in L1, then L1[5] is a dimension error"."""
    assert ev("l1:={1,2,3,4}:l1[4]") == 4
    assert code_of("l1:={1,2,3,4}:l1[5]") == 230
    assert code_of("l1:={1,2,3,4}:l1[0]") == 230
    assert code_of("{{1,2},3}") == 510


# ---------------------------------------------------------------- matrices
def test_matrix_dimensions_and_constructors():
    """RG p.156 rowDim, p.26 colDim/colAugment, p.121 newMat, p.89 identity."""
    assert ev("rowDim([1,2;3,4;5,6])") == 3 and ev("colDim([0,1,2;3,4,5])") == 3
    assert show("newMat(2,3)") == "[[0,0,0][0,0,0]]"
    assert show("identity(4)") == "[[1,0,0,0][0,1,0,0][0,0,1,0][0,0,0,1]]"
    assert show("colAugment([1,2;3,4],[5,6])") == "[[1,2][3,4][5,6]]"
    assert code_of("colAugment([1,2;3,4],[5;6])") == 240
    assert code_of("augment([1,2;3,4],[5,6])") == 240


def test_submat_defaults():
    """RG p.181: subMat([1,2,3;4,5,6;7,8,9],2,1,3,2)=[4,5;7,8]; subMat(m,2,2)=[5,6;8,9];
    defaults startRow=1, startCol=1, endRow=last row, endCol=last column."""
    assert show("subMat([1,2,3;4,5,6;7,8,9],2,1,3,2)") == "[[4,5][7,8]]"
    assert show("subMat([1,2,3;4,5,6;7,8,9],2,2)") == "[[5,6][8,9]]"
    assert show("subMat([1,2,3;4,5,6;7,8,9])") == "[[1,2,3][4,5,6][7,8,9]]"
    assert show("subMat([1,2,3;4,5,6;7,8,9],2)") == "[[4,5,6][7,8,9]]"
    assert show("subMat([1,2,3;4,5,6;7,8,9],2,2,2)") == "[[5,6]]"


def test_det_inverse_transpose():
    """RG p.52: det([a,b;c,d])=a*d-b*c, det([1,2;3,4])=-2; RG p.233: [1,2;3,4]^-1=[-2,1;3/2,-1/2];
    RG p.183: transpose examples incl. the complex conjugate transpose."""
    a, b, c, d = (sp.Symbol(s, real=True) for s in "abcd")
    assert sp.expand(ev("det([a,b;c,d])") - (a * d - b * c)) == 0
    assert ev("det([1,2;3,4])") == -2
    assert code_of("det([1,2,3;4,5,6])") == 230
    assert show("[1,2;3,4]^-1") == "[[-2,1][3/2,-1/2]]"
    assert show("[1,2,3;4,5,6;7,8,9]@t") == "[[1,4,7][2,5,8][3,6,9]]"
    assert ev("[1+@i,2+@i;3+@i,4+@i]@t", cplx="rect") == CalcMatrix(
        [[1 - sp.I, 3 - sp.I], [2 - sp.I, 4 - sp.I]])


def test_singular_matrix_is_an_error():
    """RG p.233 (^-1): squareMatrix1 must be a non-singular square matrix."""
    with pytest.raises(CalcError) as info:
        ev("[1,2;2,4]^-1")
    assert not isinstance(info.value, NotEmulated)
    with pytest.raises(CalcError):
        ev("simult([1,2;2,4],[1;2])")


def test_rref_ref_simult():
    """RG p.157: rref example; p.148: ref example; p.166: simult([1,2;3,4],[1;-1])=[-3;2] and the
    constMatrix form [-3,-7;2,9/2]."""
    assert show("rref([-2,-2,0,-6;1,-1,9,-9;-5,2,4,-4])") == "[[1,0,0,66/71][0,1,0,147/71][0,0,1,-62/71]]"
    assert show("ref([-2,-2,0,-6;1,-1,9,-9;-5,2,4,-4])") == "[[1,-2/5,-4/5,4/5][0,1,4/7,11/7][0,0,1,-62/71]]"
    assert show("simult([1,2;3,4],[1;-1])") == "[[-3][2]]"
    assert show("simult([1,2;3,4],[1,2;-1,-3])") == "[[-3,-7][2,9/2]]"


def test_norm_dotp_unitv_trace():
    """RG p.124: norm([1,2;3,4])=sqrt(30), norm([1,2])=sqrt(5); p.58: dotP({1,2},{5,6})=17,
    dotP([1,2,3],[4,5,6])=32; p.198: unitV([1,2,1]), unitV([1;2;3]); p.192: trace."""
    assert ev("norm([1,2;3,4])") == sp.sqrt(30) and ev("norm([1,2])") == sp.sqrt(5) and ev("norm([1;2])") == sp.sqrt(5)
    assert ev("dotP({1,2},{5,6})") == 17 and ev("dotP([1,2,3],[4,5,6])") == 32
    assert ev("unitV([1,2,1])") == CalcMatrix([[sp.sqrt(6) / 6, sp.sqrt(6) / 3, sp.sqrt(6) / 6]])
    assert ev("unitV([1;2;3])") == CalcMatrix([[sp.sqrt(14) / 14], [sp.sqrt(14) / 7], [3 * sp.sqrt(14) / 14]])
    assert ev("trace([1,2,3;4,5,6;7,8,9])") == 15 and show("trace([a,0;1,a])") == "2*a"
    assert code_of("dotP({1,2},{1,2,3})") == 240


def test_crossp_2d_and_3d_exact():
    """RG p.36: crossP({a1,b1},{a2,b2})={0,0,a1*b2-a2*b1}; crossP([1,2,3],[4,5,6])=[-3,6,-3];
    crossP([1,2],[3,4])=[0,0,-2]."""
    assert show("crossP({a1,b1},{a2,b2})") == "{0,0,a1*b2-a2*b1}"
    assert show("crossP([1,2,3],[4,5,6])") == "[[-3,6,-3]]"
    assert show("crossP([1,2],[3,4])") == "[[0,0,-2]]"
    with pytest.raises(CalcError):
        ev("crossP({1,2,3,4},{4,5,6,7})")


def test_mat_list_conversions():
    """RG p.111: mat>list([1,2,3;4,5,6])={1,2,3,4,5,6}; RG p.104: list>mat({1,2,3})=[1,2,3],
    list>mat({1,2,3,4,5},2)=[1,2;3,4;5,0] (zeros are added)."""
    assert show("mat@>list([1,2,3;4,5,6])") == "{1,2,3,4,5,6}"
    assert show("list@>mat({1,2,3})") == "[[1,2,3]]"
    assert show("list@>mat({1,2,3,4,5},2)") == "[[1,2][3,4][5,0]]"


def test_dot_operators():
    """RG p.215-216: [a,2;b,3].+[c,4;5,d], x.+[c,4;5,d], .-, .*, ./, .^ element by element."""
    assert show("[1,2;3,4].*[1,2;3,4]") == "[[1,4][9,16]]"
    assert show("[1,2;3,4]./[1,2;3,4]") == "[[1,1][1,1]]"
    assert show("x.+[1,2;3,4]") == "[[x+1,x+2][x+3,x+4]]"
    assert show("[1,2;3,4].^[1,2;3,4]") == "[[1,4][27,256]]"
    assert show("2 .^[1,2;3,4]") == "[[2,4][8,16]]"
    assert code_of("[1,2;3,4].*[1,2,3]") == 240


def test_matrix_product_power_and_dimension_errors():
    """RG p.212-214: matrix product needs columns(1)=rows(2); 20+[1,2;3,4]=[21,2;3,24] (diagonal);
    [1,2;3,4]^2=[7,10;15,22], ^-2=[11/2,-5/2;-15/4,7/4]; error 240 example "[1,2]+[1,2,3]" (RG p.264)."""
    assert show("[1,2;3,4]*[1,2;3,4]") == "[[7,10][15,22]]"
    assert show("[1,2,3]*[4;5;6]") == "[[32]]"
    assert code_of("[1,2;3,4]*[1,2,3]") == 240
    assert code_of("[1,2]+[1,2,3]") == 240
    assert show("20+[1,2;3,4]") == "[[21,2][3,24]]" and show("20-[1,2;3,4]") == "[[19,-2][-3,16]]"
    assert show("[1,2;3,4]^2") == "[[7,10][15,22]]"
    assert show("[1,2;3,4]^-2") == "[[11/2,-5/2][-15/4,7/4]]"
    with pytest.raises(CalcError):
        ev("[1,2,3;4,5,6]^2")


def test_matrices_and_lists_with_strings():
    """RG p.87-88 (getVarInfo result) and p.178 (stat.results): matrices may mix strings and numbers and
    can be indexed; RG p.131/114: lists of strings."""
    assert ev('m:=["a",1;"b",2]:m[2,1]') == "b"
    assert ev('m:=["a",1;"b",2]:m[2,2]') == 2
    assert ev('m:=["a",1;"b",2]:m[1]') == CalcMatrix([["a", 1]])
    assert show('m:=["a",1;"b",2]:dim(m)') == "{2,2}"
    assert ev('m:=["a",1;"b",2]:mat@>list(m)') == CalcList(["a", 1, "b", 2])
    assert code_of("[{1,2},3]") == 510


# ======================================================================
# PART 2 - FINDINGS (these tests fail until the emulator is fixed)
# ======================================================================

# ---- FINDING M01 (high): approx() leaves sin/cos/tan/arcsin/arccos/arctan of exact numbers unevaluated
def test_M01_approx_evaluates_sin_of_exact_number():
    """RG p.13: approx() "returns the evaluation of the argument as an expression containing decimal
    values, when possible, regardless of the current Auto or Approximate mode" - approx(sin(1)) = 0.841471."""
    r = ev("approx(sin(1))")
    assert is_float(r) and close(r, math.sin(1))


def test_M01_approx_evaluates_trig_in_degree_mode():
    """RG p.13 + p.168: Degree mode, approx(sin(37)) = 0.601815, approx(tan(10)) = 0.176327."""
    assert close(num("approx(sin(37))", angle="deg"), math.sin(math.radians(37)))
    assert close(num("approx(tan(10))", angle="deg"), math.tan(math.radians(10)))
    assert is_float(ev("approx(cos(37))", angle="deg"))


def test_M01_approx_evaluates_inverse_trig():
    """RG p.13 + p.184: approx(arctan(2)) = 1.10715 (Radian), 63.4349 (Degree); approx(arcsin(1/3))."""
    assert close(num("approx(arctan(2))"), math.atan(2))
    assert close(num("approx(arctan(2))", angle="deg"), math.degrees(math.atan(2)))
    assert close(num("approx(arcsin(1/3))"), math.asin(1 / 3))


def test_M01_approx_evaluates_trig_inside_expressions_and_lists():
    """RG p.13: approx(List1) - "each element has been evaluated to a decimal value, when possible"."""
    r = ev("approx({sin(1),cos(2)})")
    assert all(is_float(x) for x in r.items)
    assert close(r.items[0], math.sin(1)) and close(r.items[1], math.cos(2))
    assert close(num("approx(sin(1)^2)"), math.sin(1) ** 2)
    assert close(num("approx(@e^sin(1))"), math.exp(math.sin(1)))


def test_M01_approx_of_stored_trig_value_inside_function():
    """RG p.13: the same holds inside a library function that returns approx(...) of a computed value."""
    r = ev("Define f(x)=Func:Local r:r:=sin(x):Return approx(r):EndFunc:f(1)")
    assert is_float(r) and close(r, math.sin(1))


def test_M01_approx_arcsin_out_of_range_rectangular():
    """RG p.13 + p.169: Rectangular format, approx(arcsin(2)) = 1.5708-1.31696i."""
    r = ev("approx(arcsin(2))", cplx="rect")
    assert close(to_float(r), complex(math.pi / 2, -math.log(2 + math.sqrt(3))), 1e-6)


# ---- FINDING M02 (high): Approximate mode breaks the real branch of odd roots
def test_M02_cube_root_of_negative_in_approximate_mode():
    """RG p.214: "In the real domain, fractional powers that have reduced exponents with odd denominators
    use the real branch"; RG p.13: approx(x) equals entering x in Approximate mode (ctrl+enter).
    (-8)^(1/3) is -2. in Approximate mode, not a "Non-real result" error."""
    r = ev("(-8)^(1/3)", calc="approx")
    assert close(r, -2.0)
    assert close(num("approx((-8)^(1/3))"), -2.0)            # the Auto-mode twin (passes today)


def test_M02_root_function_of_negative_in_approximate_mode():
    """RG p.154 root(Expr1,Expr2) + p.214: root(-8,3) = -2. and (-27)^(2/3) = 9. in Approximate mode."""
    assert close(num("root(-8,3)", calc="approx"), -2.0)
    assert close(num("(-27)^(2/3)", calc="approx"), 9.0)


def test_M02_cube_root_inside_function_in_approximate_mode():
    """RG p.214: a library function x^(1/3) must work for negative x in every Auto/Approximate setting."""
    assert close(num("Define f(x)=Func:Return x^(1/3):EndFunc:f(-8)", calc="approx"), -2.0)


# ---- FINDING M03 (high): decimal trig at multiples of 90 degrees is not exact
def test_M03_guide_p230_cos_list_in_approximate_evaluation():
    """RG p.230 screenshot (Radian mode, approximate result): cos({0,pi/4,90°,30.12°}) =
    {1.,0.707107,0.,0.864976} - the third element is exactly 0., not 6.1E-17."""
    assert show("cos({0,pi/4,90@d,30.12@d})", calc="approx") == "{1.,0.707107,0.,0.864976}"


def test_M03_degree_mode_decimal_cos90_and_sin180_are_zero():
    """RG p.230 (cos(90°) = 0. in a decimal evaluation) / p.30: in Degree mode cos(90.) and sin(180.)
    are exactly 0."""
    assert to_float(ev("cos(90.)", angle="deg")) == 0.0
    assert to_float(ev("sin(180.)", angle="deg")) == 0.0
    assert ev("cos(90.)=0", angle="deg") is True


def test_M03_degree_approximate_mode_cos90_is_zero():
    """RG p.230: Degree + Approximate mode (one of the three vector-run mode sets): cos(90) = 0.,
    sin(180) = 0., so tests such as cos(w)=0 behave as on the device."""
    assert to_float(ev("cos(90)", angle="deg", calc="approx")) == 0.0
    assert to_float(ev("sin(180)", angle="deg", calc="approx")) == 0.0
    assert ev("cos(90)=0", angle="deg", calc="approx") is True


def test_M03_degree_approximate_mode_tan90_is_undef():
    """RG p.184: Degree mode tan({0,60,90}) = {0,sqrt(3),undef}; with cos(90)=0. (RG p.230) the decimal
    evaluation is undef as well, not 1.6E16."""
    assert ev("tan(90)", angle="deg", calc="approx") is sp.nan


# ---- FINDING M04 (high): Real format accepts even roots of negative numbers
def test_M04_fourth_root_of_negative_is_an_error_in_real_format():
    """RG p.214 (real branch only for odd denominators) + p.266/267 (errors 800 "Non-real result" /
    1100 "Non-real calculation"): (-16)^(1/4) has no real value; the Real format must raise an error
    instead of returning 2*(-1)^(1/4)."""
    with pytest.raises(CalcError) as info:
        ev("(-16)^(1/4)")
    assert info.value.code in (800, 1100)


def test_M04_root_function_even_index_negative_radicand():
    """RG p.154 + p.266: root(-16,4) and x^(1/6)|x=-2 are non-real in the Real format."""
    with pytest.raises(CalcError) as info:
        ev("root(-16,4)")
    assert info.value.code in (800, 1100)
    with pytest.raises(CalcError):
        ev("x^(1/6)|x=-2")


def test_M04_approx_of_even_root_of_negative_does_not_return_complex():
    """RG p.266: in the Real format approx((-16)^(1/4)) must not return 1.41421+1.41421i."""
    with pytest.raises(CalcError):
        ev("approx((-16)^(1/4))")


# ---- FINDING M05 (high): binary doubles instead of the device's decimal floating point
def test_M05_decimal_sum_cancels_exactly():
    """The handheld calculates with decimal floats (RG p.156: 12 significant digits are kept by round();
    display modes up to Float 12, RG p.86): 0.1+0.2-0.3 is exactly 0. and the test =0 is true."""
    assert to_float(ev("0.1+0.2-0.3")) == 0.0
    assert ev("0.1+0.2-0.3=0") is True
    assert ev("1-0.9-0.1=0") is True


def test_M05_floor_of_decimal_products():
    """RG p.72 floor / p.92 int: 0.29*100 is exactly 29 in decimal arithmetic -> floor = 29. (binary
    doubles give 28.999999999999996 -> 28.); likewise 4.35*100 = 435, 1.15*100 = 115."""
    assert to_float(ev("floor(0.29*100)")) == 29.0
    assert to_float(ev("floor(4.35*100)")) == 435.0
    assert to_float(ev("int(1.15*100)")) == 115.0
    assert to_float(ev("iPart(0.29*100)")) == 29.0


def test_M05_floor_and_mod_of_decimal_quotients():
    """RG p.72/116: 0.3/0.1 = 3 exactly -> floor(0.3/0.1) = 3., int(0.6/0.2) = 3., mod(0.3,0.1) = 0."""
    assert to_float(ev("floor(0.3/0.1)")) == 3.0
    assert to_float(ev("int(0.6/0.2)")) == 3.0
    assert to_float(ev("mod(0.3,0.1)")) == 0.0


def test_M05_exact_of_computed_decimal():
    """RG p.64: exact() returns the rational equivalent of the decimal: exact(0.1+0.2) = 3/10
    (not 7500000000000001/25000000000000000)."""
    assert ev("exact(0.1+0.2)") == sp.Rational(3, 10)


# ---- FINDING M06 (medium): -infinity cannot be ordered
def test_M06_negative_infinity_comparisons():
    """RG p.255 (infinity) / p.125 (normCdf uses -infinity as a bound): -infinity < 5 is true."""
    assert ev("-infinity<5") is True
    assert ev("5>-infinity") is True
    assert ev("-infinity<-5") is True


def test_M06_min_max_with_negative_infinity():
    """RG p.115/112: min(-infinity,5) = -infinity, max(-infinity,3) = 3, min({-infinity,3}) = -infinity."""
    assert ev("min(-infinity,5)") == -sp.oo
    assert ev("max(-infinity,3)") == 3
    assert ev("min({-infinity,3})") == -sp.oo


# ---- FINDING M07 (medium): a decimal zero collapses to the exact integer 0
def test_M07_guide_p36_crossp_decimal_middle_element():
    """RG p.36 screenshot: crossP({0.1,2.2,-5},{1,-0.5,0}) = {-2.5,-5.,-2.25} (middle element decimal:
    -5*1-0.1*0 where 0.1*0 = 0.)."""
    assert show("crossP({0.1,2.2,-5},{1,-0.5,0})") == "{-2.5,-5.,-2.25}"


def test_M07_decimal_times_zero_is_decimal_zero():
    """RG p.131 screenshot P>Ry({-3,10,1.3},{pi/3,-pi/4,0}) = {-3*sqrt(3)/2,-5*sqrt(2),0.}: 1.3*sin(0)
    is the decimal 0."""
    assert show("1.3*sin(0)") == "0."
    assert show("1.3*0") == "0."


def test_M07_decimal_difference_zero_is_decimal():
    """Decimal contagion (RG p.211-213 examples, p.13 approx({sin(pi),cos(pi)}) = {0.,-1.}): a result of
    decimal arithmetic stays decimal: 2.5-2.5 = 0., fPart(5.) = 0. (RG p.75), int(0.37) = 0. (RG p.92)."""
    assert show("2.5-2.5") == "0."
    assert show("fPart(5.)") == "0."
    assert show("int(0.37)") == "0."


def test_M07_adding_decimal_zero_forces_decimal_evaluation():
    """RG p.13/211: a decimal operand makes the result decimal: sin(1)+0. = 0.841471 and 0.5-0.5+sqrt(2)
    = 1.41421 (the emulator drops the decimal zero and stays exact)."""
    assert is_float(ev("sin(1)+0."))
    assert is_float(ev("0.5-0.5+sqrt(2)"))


# ---- FINDING M08 (low): complex decimals lose their decimal point in floor/ceiling/int/iPart
def test_M08_guide_p21_ceiling_of_complex_decimal():
    """RG p.21 screenshot: ceiling([0,-3.2i;1.3,4]) = [0,-3.*i;2.,4] (decimal in, decimal out)."""
    r = ev("ceiling([0,-3.2*@i;1.3,4])", cplx="rect")
    assert r.rows[0][1] == -3 * sp.I or close(to_float(r.rows[0][1]), -3j)
    assert is_float(r.rows[0][1]), "imaginary part must stay decimal (-3.*i)"
    assert is_float(r.rows[1][0]) and is_exact(r.rows[1][1]) and is_exact(r.rows[0][0])


def test_M08_floor_of_complex_decimal_keeps_decimal_parts():
    """RG p.72: floor accepts "a real or a complex number"; 2.5+3.7i -> 2.+3.*i."""
    r = ev("floor(2.5+3.7*@i)", cplx="rect")
    assert close(to_float(r), 2 + 3j) and is_float(r)


# ---- FINDING M09 (medium): void elements
def test_M09_void_arithmetic_gives_void():
    """RG p.253 screenshot "Calculations involving void elements": _ -> _, gcd(100,_) -> _, 3+_ -> _,
    {5,_,10}-{3,6,9} -> {2,_,1}."""
    assert ev("_") is VOID
    assert ev("3+_") is VOID
    assert ev("gcd(100,_)") is VOID
    assert ev("{5,_,10}-{3,6,9}") == CalcList([sp.Integer(2), VOID, sp.Integer(1)])


def test_M09_sum_and_product_ignore_void():
    """RG p.253: sum({2,_,3,5,6.6}) = 16.6 (passes today)."""
    assert close(num("sum({2,_,3,5,6.6})"), 16.6)
    assert ev("product({2,_,3})") == 6


def test_M09_median_and_mean_ignore_void():
    """RG p.253: median({1,2,_,_,_,3}) = 2; RG p.112: mean - "Empty (void) elements are ignored"."""
    assert ev("median({1,2,_,_,_,3})") == 2
    assert ev("mean({1,_,3})") == 2


def test_M09_cumulative_sum_with_void():
    """RG p.253: cumulativeSum({1,2,_,4,5}) = {1,3,_,7,12}; cumulativeSum([1,2;3,_;5,6]) = [1,2;4,_;9,8]."""
    assert ev("cumulativeSum({1,2,_,4,5})") == CalcList([sp.Integer(1), sp.Integer(3), VOID, sp.Integer(7),
                                                        sp.Integer(12)])
    assert ev("cumulativeSum([1,2;3,_;5,6])") == CalcMatrix([[1, 2], [4, VOID], [9, 8]])


def test_M09_variance_and_deviation_ignore_void():
    """RG p.179/180/199: stDevPop, stDevSamp, varPop, varSamp - "Empty (void) elements are ignored"."""
    assert ev("varPop({1,_,3})") == 1
    assert ev("varSamp({1,_,3})") == 2
    assert ev("stDevPop({1,_,3})") == 1
    assert ev("stDevSamp({1,_,3})") == sp.sqrt(2)


def test_M09_sorta_moves_void_to_the_bottom():
    """RG p.253 screenshot: {5,4,3,_,1}->list1, {5,4,3,2,1}->list2, SortA list1,list2 gives
    list1 = {1,3,4,5,_} and list2 = {1,3,4,5,2}."""
    assert ev("list1:={5,4,3,_,1}:list2:={5,4,3,2,1}:SortA list1,list2:list1") == CalcList(
        [sp.Integer(1), sp.Integer(3), sp.Integer(4), sp.Integer(5), VOID])
    assert show("list1:={5,4,3,_,1}:list2:={5,4,3,2,1}:SortA list1,list2:list2") == "{1,3,4,5,2}"


# ---- FINDING M10 (low): error code of sqrt/ln of negative numbers in the Real format
def test_M10_sqrt_of_negative_is_error_1100():
    """RG p.267: error 1100 "Non-real calculation - For example, if the software is in the Real setting,
    sqrt(-1) is invalid."  (errCode is what a Try..Else block of the library can test.)"""
    assert code_of("sqrt(-1)") == 1100


def test_M10_ln_of_negative_is_non_real_calculation():
    """RG p.104 screenshot: complex format Real, ln({-3,1.2,5}) -> "Error: Non-real calculation"
    (= message of error 1100, RG p.267; log() on p.107 shows "Non-real result" = error 800)."""
    assert code_of("ln({-3,1.2,5})") == 1100


# ---- FINDING M11 (low): 1^infinity and 1^undef
def test_M11_one_to_the_power_infinity_is_one():
    """RG p.269 warnings 10015 "1^infinity or 1^undef replaced by 1" and 10013 "infinity^0 or undef^0
    replaced by 1": the calculator returns 1."""
    assert ev("infinity^0") == 1 and ev("undef^0") == 1          # pass today
    assert ev("1^infinity") == 1
    assert ev("1^undef") == 1


# ---- FINDING M12 (medium): e^(complex) outside Radian mode
def test_M12_e_power_complex_in_degree_mode_is_domain_error():
    """RG p.59 e^(): "You can enter a complex number in r*e^(i*theta) polar form. However, use this form
    in Radian angle mode only; it causes a Domain error in Degree or Gradian angle mode."  The emulator
    raises error 260 for exp(i*pi) but evaluates the documented spelling @e^(i*pi)."""
    assert code_of("exp(@i*pi)", angle="deg", cplx="rect") == 260       # passes today
    assert code_of("@e^(@i*pi)", angle="deg", cplx="rect") == 260
    assert code_of("2*@e^(@i*pi/2)", angle="grad", cplx="rect") == 260


# ---- FINDING M13 (medium): results that print an inverse trig function with the wrong angle unit
def test_M13_angle_result_survives_string_expr_round_trip_in_degree_mode():
    """RG p.10: angle() returns the angle "in the current angle mode"; Degree: angle(1+2i) = 63.4349.
    The emulator returns the text 180*arctan(2)/pi, in which arctan is a radian arctangent although the
    mode is Degree, so expr(string(...)) evaluates to 3634.55."""
    calc = Calculator(angle="deg", cplx="rect")
    direct = to_float(calc.eval("approx(angle(1+2*@i))"))
    assert close(direct, math.degrees(math.atan(2)))                     # passes today
    again = to_float(calc.eval("approx(expr(string(angle(1+2*@i))))"))
    assert close(again, math.degrees(math.atan(2)))


def test_complex_power_text_round_trip_in_degree_mode():
    """RG p.214 (principal branch in complex mode): the printed result of (1+2i)^(1/3) re-evaluates to
    the same number in Degree mode (passes today; companion of finding M13)."""
    calc = Calculator(angle="deg", cplx="rect")
    value = to_float(calc.eval("approx((1+2*@i)^(1/3))"))
    assert close(value, complex(1, 2) ** (1 / 3), 1e-6)                  # passes today
    again = to_float(calc.eval("approx(expr(string((1+2*@i)^(1/3))))"))
    assert close(again, complex(1, 2) ** (1 / 3), 1e-6)


# ---- FINDING M14 (low): Float 6 display of small decimals
def test_M14_string_of_small_decimal_float6():
    """RG p.21 screenshot: centralDiff(x^3,x,0.01) = 3.*(x^2+0.000033): under the default Float 6 the
    number 0.0000333... is shown as 0.000033, not in scientific notation."""
    assert ev("string(0.0000333333333333)") == "0.000033"


# ---- FINDING M15 (medium): exact() in Approximate mode
def test_M15_exact_overrides_approximate_mode():
    """RG p.64: exact() "uses Exact mode arithmetic to return, when possible, the rational-number
    equivalent of the argument" - also when the document is in Approximate mode."""
    assert ev("exact(0.25)", calc="approx") == sp.Rational(1, 4)
    assert is_exact(ev("exact(0.25)", calc="approx"))


# ---- FINDING M16 (low): det() with a tolerance-zero pivot
def test_M16_guide_p52_det_tolerance_result_is_exact_zero():
    """RG p.52 screenshot: [1.E20,1;0,1]->mat1, det(mat1) = 0 (printed without decimal point);
    det(mat1,.1) = 1.E20."""
    assert show("det([1.@E20,1;0,1])") == "0"
    assert show("det([1.@E20,1;0,1],.1)") == "1.E20"


# ---- FINDING M17 (low): format() without a format string is reported as a device error
def test_M17_format_without_format_string_is_not_error_930():
    """RG p.74: format(Expr[, formatString]) - the format string is optional on the calculator.  The
    emulator may refuse the form (NotEmulated) but must not raise device error 930 "Too few arguments",
    which a Try..Else block of the library would see as a calculator error."""
    try:
        r = ev("format(1.5)")
    except NotEmulated:
        return
    except CalcError as e:
        pytest.fail(f"format(Expr) raised a device error that the calculator does not raise: {e}")
    assert isinstance(r, str)


# ---- FINDING M18 (low): decimal range
def test_M18_large_decimals_do_not_overflow_at_1e308():
    """RG p.266 error 830 "Overflow" / p.270 warning 10017 "Overflow replaced by infinity": overflow is a
    reported event.  1.E300*1.E300 = 1.E600 is an ordinary number on the handheld (decimal exponent range
    up to 999); the emulator prints it as infinity and cannot compare such numbers."""
    r = ev("1.@E300*1.@E300")
    assert math.isfinite(float(sp.log(r, 10))) and close(float(sp.log(r, 10)), 600.0)     # passes today
    assert show("1.@E300*1.@E300") == "1.E600"
    assert ev("1.@E600>1.@E599") is True


# ---- FINDING M19 (low): sign() of a complex number stays unevaluated
def test_M19_sign_of_complex_number():
    """RG p.166: "For real and complex Expr1, returns Expr1/abs(Expr1) when Expr1 != 0":
    sign(3+4i) = 3/5+4/5*i (the emulator returns the unevaluated sign(3+4*i))."""
    r = ev("sign(3+4*@i)", cplx="rect")
    assert close(to_float(r), 0.6 + 0.8j)                                # passes today
    assert r == sp.Rational(3, 5) + sp.Rational(4, 5) * sp.I
