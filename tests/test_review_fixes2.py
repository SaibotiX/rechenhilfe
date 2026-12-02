"""Maintainer's regression tests for the second fix round (findings R-01 ... R-07 of tests/review/test_recheck.py)
and for the side effects of the fixes.

Expected values are computed independently of the emulator: decimal arithmetic with Python's ``decimal``
module (14 significant digits, ties away from zero - the model documented in tools/emulator/README.md),
function values with mpmath at 40 digits, statements of the Reference Guide (RG, printed pages).
"""
from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Context, Decimal

import mpmath
import pytest
import sympy as sp

from emulator import Calculator, NotEmulated, CalcError, CalcRel, to_float
from emulator.arith import decimal14
from emulator.format import ascii_form
from emulator.library import read_source
from emulator.linter import lint_source
from emulator.vectors import VectorError, validate

CTX = Context(prec=14, rounding=ROUND_HALF_UP, Emax=999999, Emin=-999999)
MODES = [{}, {"calc": "approx"}, {"angle": "deg", "calc": "approx", "cplx": "rect"}]


def ev(text: str, **modes):
    return Calculator(**modes).eval(text)


def show(text: str, **modes) -> str:
    calc = Calculator(**modes)
    return ascii_form(calc.string(calc.eval(text)))


def dec(value) -> Decimal:
    """The 14-digit decimal an emulator result stands for."""
    return Decimal(0) if value == 0 else decimal14(value)


def ctext(d: Decimal) -> str:
    """A decimal as entry-line text, e.g. (-1.2345@E-7)."""
    mant, _, exp = f"{d:E}".partition("E")
    return f"({mant}{'' if '.' in mant else '.'}@E{int(exp)})"


def r14(x) -> Decimal:
    """mpmath value rounded to 14 significant digits."""
    return CTX.plus(Decimal(mpmath.nstr(x, 40, strip_zeros=False, min_fixed=-10 ** 9, max_fixed=10 ** 9)))


# ------------------------------------------------------------------------------- R-06: decimal arithmetic
def random_decimal(rng: random.Random) -> Decimal:
    digits = rng.choice([1, 2, 3, 5, 8, 14, 14, 14])
    exponent = rng.choice([-20, -14, -5, -3, -2, -1, 0, 0, 0, 1, 2, 3, 5, 14, 20]) - (digits - 1)
    return Decimal(rng.choice([1, 1, -1]) * rng.randrange(1, 10 ** digits)).scaleb(exponent)


@pytest.mark.parametrize("modes", MODES)
def test_four_operations_agree_with_decimal_arithmetic(modes):
    """+ - * / on two decimals: the exact result of the decimal operands, rounded once to 14 digits.
    600 random pairs (a third of them nearly equal, so that leading digits cancel) against decimal.Context."""
    rng, calc = random.Random(20261004), Calculator(**modes)
    for _ in range(150):
        a, b = random_decimal(rng), random_decimal(rng)
        if rng.random() < 0.35:
            b = CTX.plus(a + Decimal(rng.randrange(-50, 50)).scaleb(a.adjusted() - rng.choice([10, 12, 13, 14])))
        for op, reference in (("+", CTX.add), ("-", CTX.subtract), ("*", CTX.multiply), ("/", CTX.divide)):
            if op == "/" and b == 0:
                continue
            assert dec(calc.eval(f"{ctext(a)}{op}{ctext(b)}")) == reference(a, b), f"{a} {op} {b}"


def test_functions_of_decimals_are_evaluated_at_the_decimal_argument():
    """A function of a decimal is the true function value at the exact decimal argument, rounded to 14 digits
    (ln(1.001) is 0.00099950033308353, not the 0.00099950033308342 of the binary float 1.001)."""
    mpmath.mp.dps = 50
    rng, calc = random.Random(7), Calculator()
    functions = {"sqrt": (mpmath.sqrt, lambda x: x > 0), "ln": (mpmath.log, lambda x: x > 0),
                 "exp": (mpmath.exp, lambda x: abs(x) < 500), "sin": (mpmath.sin, lambda x: abs(x) < 1e6),
                 "cos": (mpmath.cos, lambda x: abs(x) < 1e6), "arctan": (mpmath.atan, lambda x: True),
                 "sinh": (mpmath.sinh, lambda x: abs(x) < 500), "tanh": (mpmath.tanh, lambda x: True)}
    for _ in range(60):
        a = random_decimal(rng)
        x = mpmath.mpf(str(a))
        for name, (f, defined) in functions.items():
            if defined(x):
                assert dec(calc.eval(f"{name}{ctext(a)}")) == r14(f(x)), f"{name}({a})"
    assert dec(calc.eval("ln(1.001)")) == Decimal("0.00099950033308353")
    assert dec(calc.eval("1.005^360")) == r14(mpmath.mpf("1.005") ** 360)


def test_powers_of_decimals():
    mpmath.mp.dps = 50
    rng, calc = random.Random(3), Calculator()
    for _ in range(150):
        a, b = abs(random_decimal(rng)), random_decimal(rng)
        if abs(b) > 300:
            continue
        value = mpmath.power(mpmath.mpf(str(a)), mpmath.mpf(str(b)))
        if abs(mpmath.log10(value)) < 900:
            assert dec(calc.eval(f"{ctext(a)}^{ctext(b)}")) == r14(value), f"{a}^{b}"


@pytest.mark.parametrize("text, expected", [
    ("fPart(100.1)", "0.1"), ("fPart(-100.1)", "-0.1"), ("mod(100.1,1)", "0.1"), ("remain(100.1,1)", "0.1"),
    ("mod(2837.04,0.01)", "0"), ("int(100.1-100)", "0"), ("floor((100.1-100)*10)", "1"), ("ceiling(0.07*100)", "7"),
    ("fPart(2837.04)*100", "4"), ("2837.04*100-283704", "0"), ("1.1*1.1", "1.21"), ("sqrt(0.01)", "0.1"),
    ("round(1.005,2)", "1.01"), ("sum({0.1,0.2,-0.3})", "0"), ("sum({100.1,-100})", "0.1"),
    ("product({1.1,1.1})", "1.21"), ("1.@E14+5", "100000000000010"), ("1-5.@E-15", "1"),
    ("1.00000000000005", "1.0000000000001"), ("1.00000000000004", "1"), ("123456789012345678.", "1.2345678901235E17"),
])
def test_decimal_results(text, expected):
    """Money and fractional parts (the cases of finding R-06) and the tie rule (away from zero)."""
    for modes in MODES:
        assert dec(ev(text, **modes)) == Decimal(expected), (text, modes)


def test_cumulative_sum_and_lists_use_decimal_arithmetic():
    assert [dec(x) for x in ev("cumulativeSum({0.1,0.2,-0.3})").items] == [Decimal("0.1"), Decimal("0.3"), Decimal(0)]
    assert [dec(x) for x in ev("{100.1,1.001}-{100,1}").items] == [Decimal("0.1"), Decimal("0.001")]
    assert dec(ev("[1.001,2]-[1,2]").rows[0][0]) == Decimal("0.001")
    assert dec(ev("dotP({100.1,1},{1,-100})")) == Decimal("0.1")
    assert dec(ev("mean({100.1,100.2})")) == Decimal("100.15")


def test_a_sum_is_not_trusted_below_the_14th_digit_of_its_largest_term():
    """1E20+1-1E20 is 0 on a 14-digit machine; sum() of the same numbers must not be more exact than that."""
    assert dec(ev("1.@E20+1-1.@E20")) == 0
    assert dec(ev("sum({1.@E20,1,-1.@E20})")) == 0
    assert dec(ev("1.0000000000000-0.99999999999999")) == Decimal("1E-14")          # two decimals: exact


def test_symbolic_sums_collect_like_terms_in_decimal():
    x = sp.Symbol("x", real=True)
    assert ev("x+1.001-1") == x + ev("0.001") and ev("1.001*x-x") == ev("0.001") * x
    assert ev("x+0.1+0.2-0.3") == x and ev("0.1*x+0.2*x-0.3*x") == 0
    assert show("0.5*x+1/3") == "0.5*x+1/3"                                         # no decimal: stays exact
    assert ev("sum({1.001*x,0-x})") == ev("0.001") * x


def test_evaluating_a_stored_expression_at_a_decimal_point():
    """f|x=decimal and f(decimal) calculate with the decimal value of the point."""
    calc = Calculator()
    calc.eval("f(x):=x^2-1")
    calc.eval("g:=y^2-1")
    assert dec(calc.eval("f(1.001)")) == Decimal("0.002001") and dec(calc.eval("g|y=1.001")) == Decimal("0.002001")
    assert dec(calc.eval("(x-1)|x=1.001")) == Decimal("0.001")
    assert dec(calc.eval("x^(1/3)|x=-8.")) == Decimal(-2)                            # real branch, RG p.214
    with pytest.raises(CalcError) as info:
        calc.eval("x^(1/4)|x=-16.")
    assert info.value.code == 800


# ------------------------------------------------------------------------- R-07: approx() of exact constants
WORK = Context(prec=20, rounding=ROUND_HALF_UP, Emax=999999, Emin=-999999)       # 14 digits + 6 guard digits


def w20(x) -> Decimal:
    return WORK.plus(Decimal(mpmath.nstr(x, 45, strip_zeros=False, min_fixed=-10 ** 9, max_fixed=10 ** 9)))


def test_approx_is_a_floating_point_evaluation_with_guard_digits():
    """approx() of an exact constant: bottom-up, 20 digits inside the evaluation, 14 in the result.  The
    references are calculated here step by step with decimal contexts."""
    mpmath.mp.dps = 60
    # well-conditioned expressions: the correctly rounded true value
    assert dec(ev("approx(sqrt(2)*1.5)")) == r14(mpmath.sqrt(2) * 1.5)
    assert dec(ev("approx(pi/3)")) == r14(mpmath.pi / 3) and dec(ev("approx(ln(2)*sqrt(3)/7)")) == r14(mpmath.log(2) * mpmath.sqrt(3) / 7)
    assert dec(ev("approx(1/3)")) == Decimal("0.33333333333333") and dec(ev("approx(2/3)")) == Decimal("0.66666666666667")
    assert dec(ev("approx(tan(3))", angle="deg")) == r14(mpmath.tan(mpmath.pi / 60))
    # cancellation inside the guard digits: the difference of two 20-digit roots keeps 20-10 = 10 digits
    for text, big, small in (("approx(sqrt(3+10^(-9))-sqrt(3))", 3 + mpmath.mpf(10) ** -9, 3),
                             ("approx(sqrt(7+10^(-11))-sqrt(7))", 7 + mpmath.mpf(10) ** -11, 7)):
        step = CTX.plus(WORK.subtract(w20(mpmath.sqrt(big)), w20(mpmath.sqrt(small))))
        assert dec(ev(text)) == step and step != r14(mpmath.sqrt(big) - mpmath.sqrt(small)), text
    # cancellation beyond the guard digits shows as on a floating-point machine
    assert dec(ev("approx(sqrt(10^20+1)-10^10)")) == 0
    # an exact zero is 0., and so is every sum below the 14th digit of its largest term
    assert dec(ev("approx(ln(6)-ln(2)-ln(3))")) == 0 and dec(ev("approx(fPart(@e^180))")) == 0
    assert dec(ev("approx(sqrt(1+10^(-13))-1)")) == Decimal("5E-14")                 # 5E-14 >= 1E-14: kept


@pytest.mark.parametrize("angle", ["rad", "deg", "grad"])
@pytest.mark.parametrize("text", [
    "approx(sin(1)^2+cos(1)^2-1)", "approx(sin(2)-2*sin(1)*cos(1))", "approx(tan(1)-sin(1)/cos(1))",
    "approx(ln(6)-ln(2)-ln(3))", "approx(sinh(1)+cosh(1)-@e)", "approx(sqrt(2)*sqrt(3)-sqrt(6))",
    "approx(arcsin(1/3)+arccos(1/3)-arcsin(1))",
])
def test_approx_of_an_exact_zero_is_zero(angle, text):
    """Every one of these expressions is exactly 0: no 1E-16 or 1E-125 of a binary or symbolic evaluation."""
    assert to_float(Calculator(angle=angle).eval(text)) == 0


def test_exact_factors_are_combined_before_the_decimal_evaluation():
    """(pi/180)*180. is 1.*pi for the CAS, so 180° is pi to all 14 digits and its sine is 0. - the degree
    sign in an approximate evaluation (RG p.230 shows cos(90°) = 0.) must not depend on the multiple of 90."""
    for text in ("sin(180@d)", "cos(90@d)", "cos(270@d)", "cos(450@d)", "sin(720@d)"):
        assert to_float(ev(text, calc="approx")) == 0, text
    assert ev("tan(90@d)", calc="approx") is sp.nan
    assert dec(ev("pi/180*180.")) == Decimal("3.1415926535898") and to_float(ev("sin(pi/180*180.)")) == 0
    assert dec(ev("sqrt(2)-1.4142135623731")) == 0 and dec(ev("sqrt(2)*sqrt(2.)")) == 2


def test_overflow_and_underflow_of_decimal_results():
    """Exponents beyond E999 are refused (the device reports an overflow or infinity), below E-999 give 0."""
    for text in ("10.^1000", "(1.@E600)^2", "exp(2500.)", "1.5^1000000", "9.99@E999*10", "2.^(1.@E400)", "500.!"):
        with pytest.raises(NotEmulated):
            ev(text)
    for text in ("10.^(-1000)", "exp(-2500.)", "1.5^(-1000000)", "0.5^(1.@E400)"):
        assert to_float(ev(text)) == 0
    assert show("10.^999") == "1.E999" and show("10.^(-999)") == "1.E-999" and show("1.^(1.@E400)") == "1."
    mpmath.mp.dps = 50
    assert dec(ev("1.0000000000001^(1.@E15)")) == r14(mpmath.mpf("1.0000000000001") ** (10 ** 15))


def test_symbolic_approx_keeps_the_form_of_the_expression():
    """approx() of a symbolic expression: numeric parts decimal, integer exponents and functions as they are."""
    assert show("approx(x^2/3+pi*x)") == "0.333333*x^2+3.14159*x"
    assert show("approx(-x)") == "-x" and show("approx(sin(2*x))") == "sin(2*x)" and show("approx(1/x)") == "1/x"
    assert show("approx(x*(1+sqrt(2)))") == "2.41421*x"


# -------------------------------------------------------------------------------- R-01: exact comparisons
def test_relations_between_exact_constants_share_one_decision():
    """RG p.217-220: a relation is true or false only when it is decided."""
    calc = Calculator()
    for lhs, rhs in (("sin(2)", "2*sin(1)*cos(1)"), ("ln(6)", "ln(2)+ln(3)"), ("sqrt(2)*sqrt(3)", "sqrt(6)")):
        results = {op: calc.eval(f"{lhs}{op}{rhs}") for op in ("=", "/=", "<", "<=", ">", ">=")}
        assert results == {"=": True, "/=": False, "<": False, "<=": True, ">": False, ">=": True}, (lhs, results)
    for op in ("=", "/=", "<", "<=", ">", ">="):                    # true, but not provable here: undecided
        assert isinstance(calc.eval(f"arctan(2)+arctan(1/2){op}pi/2"), CalcRel)
    assert calc.eval("sin(1)>cos(1)") is True and calc.eval("sin(1)=cos(1)") is False
    assert calc.eval("sin(1)/=cos(1)") is True and calc.eval("sqrt(2)+sqrt(3)<pi") is False
    assert calc.eval("max(sin(1),cos(1))=sin(1)") is True


def test_undecided_relation_is_error_20_in_an_if():
    calc = Calculator()
    calc.eval('Define f(zza)=Func\nIf arctan(zza)+arctan(1/zza)=pi/2 Then\nReturn "ja"\nEndIf\nReturn "nein"\nEndFunc')
    with pytest.raises(CalcError) as info:
        calc.eval("f(2)")
    assert info.value.code == 20


def test_decimals_are_compared_by_their_14_digits():
    assert ev("sin(1)=0.8414709848079") is True and ev("sin(1)<0.85") is True
    assert ev("pi=3.1415926535898") is True and ev("pi>3.1415926535898") is False
    assert ev("1/3.*3=1") is False                                  # no guard digits (README)


# ------------------------------------------------------------------------------------ R-02: e^x
def test_e_power_is_the_exponential_function_in_every_mode():
    """RG p.59/p.65: e^(Expr1) and exp(Expr1) are the same function."""
    for modes in MODES[:2]:
        calc = Calculator(**modes)
        for arg in ("x", "2*x", "-x^2", "ln(x)", "0", "1", "2.5", "100", "@i*pi", "@i*pi/2", "1+@i"):
            assert calc.string(calc.eval(f"@e^({arg})")) == calc.string(calc.eval(f"exp({arg})")), (modes, arg)
    assert show("@e^x", calc="approx") == "@e^(x)" and show("(@e)^(2*x)", calc="approx") == "@e^(2.*x)"
    mpmath.mp.dps = 50
    assert dec(ev("@e^2.5")) == r14(mpmath.exp(2.5)) and dec(ev("@e^100", calc="approx")) == r14(mpmath.exp(100))


def test_polar_form_follows_the_decimal_trig_rule():
    """e^(i*pi) = -1. and e^(i*pi/2) = i in Approximate mode (like sin(pi) = 0., RG p.13); other angles
    have the true value."""
    assert show("@e^(@i*pi)", calc="approx") == "-1." and show("exp(@i*pi/2)", calc="approx") == "1.*@i"
    mpmath.mp.dps = 50
    z = mpmath.exp(mpmath.mpc(2, "1.2"))
    value = ev("exp(2+1.2*@i)", cplx="rect")
    assert dec(sp.re(value)) == r14(z.real) and dec(sp.im(value)) == r14(z.imag)
    for text in ("@e^(@i*pi)", "exp(1.5*@i)", "2*@e^(@i*pi/4)"):
        with pytest.raises(CalcError) as info:
            ev(text, angle="grad", calc="approx", cplx="rect")
        assert info.value.code == 260                               # RG p.59: Domain error outside Radian


# ------------------------------------------------------------------------------ R-03: sumSeq / prodSeq
@pytest.mark.parametrize("modes", MODES)
def test_symbolic_sums_and_products(modes):
    """RG p.225/226 screenshots: Π(k^2,k,1,n) = (n!)^2, Σ(1/n^2,n,1,∞) = π^2/6; (k+1)/k telescopes to n+1."""
    calc = Calculator(**modes)
    n = sp.Symbol("n", real=True)
    assert calc.eval("prodSeq(k^2,k,1,n)") == sp.factorial(n) ** 2 and calc.eval("prodSeq(k,k,1,n)") == sp.factorial(n)
    closed = calc.eval("prodSeq(1+1/k,k,1,n)")                      # n+1 (n+1. in Approximate mode)
    assert "factorial" not in str(closed).lower() and to_float(calc.interp.m.subst(closed, {n: sp.Integer(7)})) == 8
    if modes.get("calc") == "approx":                               # numeric bounds: 14-digit arithmetic, term by term
        product = Decimal(1)
        for k in range(1, 8):
            product = CTX.multiply(product, CTX.add(Decimal(1), CTX.divide(Decimal(1), Decimal(k))))
        assert dec(calc.eval("prodSeq(1+1/k,k,1,7)")) == product
    else:
        assert calc.eval("prodSeq(1+1/k,k,1,7)") == 8
    assert to_float(calc.eval("approx(sumSeq(1/k^2,k,1,infinity))")) == pytest.approx(float(mpmath.pi ** 2 / 6), rel=1e-13)
    assert to_float(calc.eval("sumSeq(k,k,1,n)|n=100")) == 5050
    for text in ("sumSeq(1/k,k,1,n)", "sumSeq(1/k^3,k,1,infinity)", "prodSeq(k+2,k,1,n)"):
        with pytest.raises(NotEmulated):                            # harmonic(n), zeta(3), gamma: not device functions
            calc.eval(text)


def test_python_exceptions_never_escape_eval(monkeypatch):
    """A failure inside sympy must be a refusal (NotEmulated), whatever its exception class."""
    def broken(*args, **kwargs):
        raise sp.PolynomialError("contains an element of the set of generators")
    monkeypatch.setattr(sp, "summation", broken)
    with pytest.raises(NotEmulated):
        ev("sumSeq(1/k^2,k,1,infinity)")
    monkeypatch.setattr(sp, "summation", lambda *a, **k: (_ for _ in ()).throw(mpmath.libmp.NoConvergence("x")))
    with pytest.raises(NotEmulated):
        ev("sumSeq(1/k^2,k,1,infinity)")


def test_results_with_functions_the_calculator_does_not_have_cannot_be_printed():
    calc = Calculator()
    with pytest.raises(NotEmulated):
        calc.string(sp.RisingFactorial(2, sp.Symbol("n")))
    with pytest.raises(NotEmulated):
        calc.string(sp.zeta(3))
    assert ascii_form(calc.string(sp.log(sp.Symbol("x")) + sp.Abs(sp.Symbol("y")))) == "ln(x)+abs(y)"


# ------------------------------------------------------------------------------------- R-04: vectors
def test_vector_validation_of_call_and_tolerance():
    ok = {"fn": "kreis", "call": "kreis(5,x,x)", "checks": [{"label": "Umfang u", "value": 31.4, "tol": "rel 1e-2"}]}
    validate([ok], "t.json")
    for call in ("kreis(5,x,x)[1,2]", "x:=5:kreis(x,x,x)", "2*KREIS(5,x,x)-1", "mathe\\kreis(5,x,x)", "sum(seq(kreis(k,x,x)[1,2],k,1,3))"):
        validate([dict(ok, call=call)], "t.json")
    for call in ("quadgl(1,-1,-1)", "kreise(5,x,x)", "kreis", "5", "kreis(5,x,x", "2kreis(5,x,x)"):
        with pytest.raises(VectorError):
            validate([dict(ok, call=call)], "t.json")
    for tol in ("rel 0.5", "rel 1e9", "abs -1", "abs nan", "rel inf", "abs x"):
        with pytest.raises(VectorError):
            validate([dict(ok, checks=[{"value": 1, "tol": tol}])], "t.json")
    validate([dict(ok, checks=[{"value": 1, "tol": "rel 0.05", "loose": True}])], "t.json")
    validate([dict(ok, checks=[{"value": 1, "tol": "abs 0.5"}])], "t.json")
    with pytest.raises(VectorError):
        validate([dict(ok, checks=[{"value": 1, "tol": "rel 0.05", "loose": False}])], "t.json")


# -------------------------------------------------------------------------------------- R-05: linter
META = ["## name: heron", "## gruppe: 6", "## syntax: heron(a,b,c)", "## kurz: Test",
        "## param: a | Seite a | 3", "## param: b | Seite b | 4", "## param: c | Seite c | 5",
        "## beispiel: heron(3,4,5)"]


def lint_rules(tmp_path, body: list[str]) -> list[str]:
    code = ["Define LibPub heron(zza,zzb,zzc)=Func", "©heron(a,b,c): Test"] + body + ["EndFunc"]
    path = tmp_path / "heron.bas"
    path.write_text("\n".join(META + code) + "\n", encoding="utf-8")
    return [m.rule for m in lint_source(read_source(path), catalog=None, run_example=False)]


def test_label_table_shapes(tmp_path):
    """CONVENTIONS section 4: a label table has 2 (or 3) columns and a string literal at the start of every row."""
    assert lint_rules(tmp_path, ['Return ["Seite a",zza;"Seite b",zzb]']) == []
    assert lint_rules(tmp_path, ['Return ["Seite a",zza,zzb;"Seite b",zzb,zzc]']) == []
    assert lint_rules(tmp_path, ['Return ["Seite a",zza]']) == []
    assert lint_rules(tmp_path, ['Return ["Seite a","Text";"Seite b",zza=zzb]']) == []      # strings/Booleans as values
    assert lint_rules(tmp_path, ["Return [zza,zzb;zzb,zzc]"]) == []                          # a numeric matrix
    for body in (['Return ["Seite a",zza,zzb,zzc;"Seite b",zzb,zzc,zza]'], ['Return ["Seite a",zza;zzb,zzc]'],
                 ['Return [zza,zzb;"Seite b",zzc]'], ['Return ["Seite a";"Seite b"]'],
                 ['Return ["Seite a",zza,zzb,zzc,zza]']):
        assert "label-table" in lint_rules(tmp_path, body), body
