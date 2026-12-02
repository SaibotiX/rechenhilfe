"""Independent re-check of the emulator after the fix round.

Expected behaviour follows the documented behaviour of the device, never emulator output:

* RG   = the device's reference guide (English, current edition), printed page numbers;
* CONV = the project's CONVENTIONS.md.

Every test in this file describes a problem that was still present after the fix round
(findings R-01 ... R-06).  A test accepts every behaviour that is faithful or
strict (the documented result, or a CalcError/NotEmulated refusal) and fails only for a wrong
definite answer, a result the device cannot produce or a raw Python exception.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from emulator import Calculator, CalcError, to_float  # noqa: E402
from emulator.library import read_source  # noqa: E402
from emulator.linter import lint_source  # noqa: E402
from emulator.vectors import VectorError, VectorRunner, validate  # noqa: E402

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


# --------------------------------------------------------------------------------------- R-01
# RG p.217, "= (equal)": "Returns true if Expr1 is determined to be equal to Expr2.  Returns
# false if Expr1 is determined to not be equal to Expr2.  Anything else returns a simplified
# form of the equation."  For exact trigonometric constants the emulator answers `false`
# for identities that are true (and `true` for the corresponding "not equal"), although the
# same identity with a variable (sin(x)^2+cos(x)^2=1) is answered `true`.
TRUE_IDENTITIES = [
    "sin(1)^2+cos(1)^2=1",
    "cos(1)^2=1-sin(1)^2",
    "tan(1)=sin(1)/cos(1)",
    "2*sin(1)*cos(1)=sin(2)",
    "arctan(2)+arctan(1/2)=pi/2",
]


@pytest.mark.parametrize("text", TRUE_IDENTITIES)
def test_r01_true_identity_of_exact_trig_constants_is_never_false(text):
    result = Calculator().eval(text)
    assert result is not False, f"{text} is mathematically true but the emulator answers false"


@pytest.mark.parametrize("text", TRUE_IDENTITIES)
def test_r01_not_equal_of_a_true_identity_is_never_true(text):
    result = Calculator().eval(text.replace("=", "/=", 1))
    assert result is not True, f"{text} holds, so the 'not equal' relation must not be true"


def test_r01_degree_mode_identity_is_never_false():
    assert Calculator(angle="deg").eval("sin(37)^2+cos(37)^2=1") is not False


def test_r01_if_does_not_take_the_wrong_branch():
    """A library function must take the same branch for a number as for a symbol: either the test is
    true or it is undecided (error 20, RG p.263), but never false."""
    calc = Calculator()
    calc.eval('Define rck1(zza)=Func\nIf sin(zza)^2+cos(zza)^2=1 Then\nReturn "ok"\nEndIf\n'
              'Return "falsch"\nEndFunc')
    assert calc.eval("rck1(x)") == "ok"
    try:
        result = calc.eval("rck1(1)")
    except CalcError as e:
        assert e.code == 20
    else:
        assert result == "ok"


# --------------------------------------------------------------------------------------- R-02
# RG p.59 (entry e^()) and p.65 (entry exp()): "You can enter a complex number in r*e^(i*theta)
# polar form.  However, use this form in Radian angle mode only; it causes a Domain error in
# Degree or Gradian angle mode."  The check added for finding M12 tests `base is E`; in
# Approximate mode the constant e has already become the decimal 2.7182818284590, so the
# check is skipped and the power is evaluated with the 14-digit decimal as base.
@pytest.mark.parametrize("angle", ["deg", "grad"])
@pytest.mark.parametrize("cplx", ["real", "rect"])
def test_r02_e_power_complex_is_domain_error_outside_radian_in_approximate_mode(angle, cplx):
    calc = Calculator(angle=angle, calc="approx", cplx=cplx)
    with pytest.raises(CalcError) as exc:
        calc.eval("@e^(@i*pi)")
    assert exc.value.code == 260


def test_r02_e_power_and_exp_agree_in_approximate_mode():
    """e^(Expr1) and exp(Expr1) both "return e raised to the Expr1 power" (RG p.59, p.65); they are one
    function.  In Radian/Approximate mode the two spellings must therefore show the same result."""
    calc = Calculator(calc="approx")
    assert calc.string(calc.eval("@e^(@i*pi)")) == calc.string(calc.eval("exp(@i*pi)"))


def test_r02_e_power_of_a_real_number_is_the_exponential_function():
    """@e^100 in Approximate mode: e^100 = 2.6881171418161E43 (14 digits).  The emulator raises the
    rounded constant 2.7182818284590 to the power 100 and gets 2.6881171418116E43."""
    calc = Calculator(calc="approx")
    assert to_float(calc.eval("@e^100")) == pytest.approx(2.6881171418161354e43, rel=2e-14)
    # Corrected in fix round 2: the tolerance was rel=2e-14, which the correct result cannot meet.
    # e^300 = 1.94242639524125594E130; its 14-digit decimal (the value this finding itself names as
    # "exact") is 1.9424263952413E130, i.e. 2.27e-14 away from the true value.  A 14-digit decimal is
    # within half a unit of its last digit, at most 5e-14 relative; the old result 1.9424263952315E130
    # (relative error 5e-12) still fails this assertion.
    assert to_float(calc.eval("@e^300.")) == pytest.approx(1.9424263952412559e130, rel=5e-14)
    assert to_float(calc.eval("@e^300.")) == 1.9424263952413e130


# --------------------------------------------------------------------------------------- R-03
# RG p.226 screenshot: sumSeq(1/n^2,n,1,infinity) = pi^2/6 (1.64493 as an approximate result).
# In Approximate mode the bounds reach sympy as the decimals 1. and the evaluation ends in a
# raw sympy PolynomialError, which Interp.execute() does not convert ("a Python-level failure
# inside sympy/scipy must never look like a calculator result").
@pytest.mark.parametrize("angle", ["rad", "deg"])
def test_r03_infinite_sum_in_approximate_mode_is_a_number_or_a_device_error(angle):
    calc = Calculator(angle=angle, calc="approx")
    try:
        result = calc.eval("sumSeq(1/k^2,k,1,infinity)")
    except CalcError:
        return                                   # a refusal (NotEmulated) is acceptable
    assert to_float(result) == pytest.approx(1.6449340668482, rel=1e-9)


# RG p.225 screenshots: prodSeq(1/n,n,1,5) = 1/120, prodSeq(k^2,k,1,n) = (n!)^2.  Results must
# consist of device functions only; "risingfactorial" is a sympy name, not a device function.
@pytest.mark.parametrize("modes, text", [
    ({}, "prodSeq(1+1/k,k,1,n)"),
    ({"calc": "approx"}, "prodSeq(k^2,k,1,n)"),
    ({"calc": "approx"}, "prodSeq(k,k,1,n)"),
    ({"calc": "approx"}, "prodSeq(1+1/k,k,1,n)"),
])
def test_r03_symbolic_product_contains_no_sympy_function_names(modes, text):
    calc = Calculator(**modes)
    try:
        result = calc.eval(text)
    except CalcError:
        return                                   # a refusal (NotEmulated) is acceptable
    assert "risingfactorial" not in calc.string(result).lower()


# --------------------------------------------------------------------------------------- R-04
# CONV section 8: every vector names its function ("fn") and the call that is executed
# ("call"); coverage ("every function needs >= 3 vectors") is counted by "fn".  A vector
# whose call does not call the named function is accepted and counted for that function.
def test_r04_vector_whose_call_does_not_use_fn_is_rejected():
    vector = {"fn": "kreis", "call": "quadgl(1,-1,-1)", "source": "recheck",
              "checks": [{"label": "Diskriminante", "value": 5, "tol": "abs 0"}]}
    try:
        validate([vector], "recheck.json")
    except VectorError:
        return
    result = VectorRunner(SAMPLES).run_vector(vector, "recheck.json", 1)
    assert not result.ok, "a kreis vector that calls quadgl() passes and counts as kreis coverage"


# --------------------------------------------------------------------------------------- R-05
# CONV section 4, result tables: "a 2-column matrix literal whose first column are string
# literals ... A 3-column label table (label, value 1, value 2) is allowed in the same style."
# The build tool rewrites exactly these patterns; wider label tables are not part of the subset.
META = ["## name: heron", "## gruppe: 6", "## syntax: heron(a,b,c)", "## kurz: Test",
        "## param: a | Seite a | 3", "## param: b | Seite b | 4", "## param: c | Seite c | 5",
        "## beispiel: heron(3,4,5)"]


def lint_rules(body: list[str]) -> list[str]:
    code = ["Define LibPub heron(zza,zzb,zzc)=Func", "©heron(a,b,c): Test"] + body + ["EndFunc"]
    path = Path(tempfile.mkdtemp()) / "heron.bas"
    path.write_text("\n".join(META + code) + "\n", encoding="utf-8")
    return [m.rule for m in lint_source(read_source(path), catalog=None, run_example=False)]


def test_r05_two_and_three_column_label_tables_are_clean():
    assert lint_rules(['Return ["Seite a",zza;"Seite b",zzb]']) == []
    assert lint_rules(['Return ["Seite a",zza,zzb;"Seite b",zzb,zzc]']) == []


def test_r05_label_table_with_four_columns_is_reported():
    rules = lint_rules(['Return ["Seite a",zza,zzb,zzc;"Seite b",zzb,zzc,zza]'])
    assert rules, "a 4-column label table passes the linter (CONV allows 2 or 3 columns only)"


def test_r05_label_table_with_a_non_label_row_is_reported():
    """Every row of a label table starts with a string literal (CONV: 'whose first column are string
    literals'); a row that starts with a value makes the mechanical rewrite of the build tool wrong."""
    rules = lint_rules(['Return ["Seite a",zza;zzb,zzc]'])
    assert rules, "a table that mixes label rows and value rows passes the linter"


def test_r01_equal_greater_and_greater_or_equal_are_consistent():
    """For one pair of numbers '>=' cannot be true while both '>' and '=' are false."""
    calc = Calculator()
    ge = calc.eval("sin(2)-2*sin(1)*cos(1)>=0")
    gt = calc.eval("sin(2)-2*sin(1)*cos(1)>0")
    eq = calc.eval("sin(2)-2*sin(1)*cos(1)=0")
    assert not (ge is True and gt is False and eq is False)


# --------------------------------------------------------------------------------------- R-06
# The handheld calculates in decimal (finding M05; README "Decimal numbers": every decimal
# result has 14 significant decimal digits, 0.1+0.2-0.3 -> 0.).  Rounding the binary result of
# a subtraction to 14 significant digits does not remove the binary error when leading digits
# cancel: 1.001-1 is 0.00099999999999989 in binary and is kept as such, so (1.001-1=0.001)
# is false, 1.0000000000001-1 shows 9.99201E-14 instead of 1.E-13 and 1.001-1-0.001 is
# -1.09938E-16 instead of 0.  In decimal arithmetic all of these are exact.
@pytest.mark.parametrize("text", [
    "1.001-1=0.001",
    "10.01-10=0.01",
    "100.1-100=0.1",
    "1000.1-1000=0.1",
    "2837.04-2837=0.04",
    "123456.7-123456=0.7",
    "fPart(100.1)=0.1",
    "(100.1-100)*10=1",
    "1001/10.-100=0.1",
])
def test_r06_decimal_subtraction_with_cancellation_is_exact(text):
    assert Calculator().eval(text) is True


def test_r06_decimal_subtraction_values():
    calc = Calculator()
    assert to_float(calc.eval("1.0000000000001-1")) == pytest.approx(1e-13, rel=1e-12)
    assert calc.string(calc.eval("1.0000000000001-1")).startswith("1.")      # 1.E-13, not 9.99201E-14
    assert to_float(calc.eval("1.001-1-0.001")) == 0
    assert to_float(calc.eval("sin(2.)-2*sin(1.)*cos(1.)")) in (0.0, pytest.approx(-1e-14, rel=1e-9),
                                                                 pytest.approx(1e-14, rel=1e-9))


# --------------------------------------------------------------------------------------- R-07
# approx() of an exact expression evaluates the whole expression in one binary step, so an
# expression whose value is 0 becomes rounding noise far below anything a 14-digit decimal
# calculation can produce: approx(ln(6)-ln(2)-ln(3)) = 4.72729E-125 (then 1/that is 2.E124
# instead of undef, and "=0" is false).  With 14-digit operands of magnitude 1 a difference
# is 0 or at least 1.E-14.
@pytest.mark.parametrize("text", [
    "approx(ln(6)-ln(2)-ln(3))",
    "approx(sin(2)-2*sin(1)*cos(1))",
    "approx(sin(1)^2+cos(1)^2-1)",
    "approx(tan(1)-sin(1)/cos(1))",
])
def test_r07_approx_of_an_exact_zero_is_not_sub_precision_noise(text):
    value = abs(to_float(Calculator().eval(text)))
    assert value == 0 or value >= 9e-15, f"{text} = {value!r}"
