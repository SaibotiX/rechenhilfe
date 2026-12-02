"""Self-tests of the emulator.

The expected values are taken from the device's reference guide (RG, printed page
numbers) or follow directly from documented rules; nothing is copied from emulator output.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
import sympy as sp

from guide_examples import calculator_for, load_examples, same
from emulator import (BUILTINS, Calculator, NotEmulated, NotWhitelisted, CalcError, CalcList, CalcLogic, CalcMatrix, CalcRel,
                        CalcSyntaxError, VOID, calc_equal, to_float)
from emulator import cli, library
from emulator.format import ascii_form
from emulator.linter import lint_paths
from emulator.vectors import VectorRunner

TESTS = Path(__file__).resolve().parent
SAMPLES = TESTS / "samples"
SKIPS = json.loads((TESTS / "guide" / "expected_skips.json").read_text(encoding="utf-8"))
EXAMPLES = load_examples()


def ev(text: str, **modes):
    return Calculator(**modes).eval(text)


def show(text: str, **modes) -> str:
    """Result as ASCII text (special device characters replaced by their ASCII spellings)."""
    calc = Calculator(**modes)
    return ascii_form(calc.string(calc.eval(text)))


def num(text: str, **modes) -> float:
    return to_float(ev(text, **modes))


def raises(text: str, code=None, exc=CalcError, **modes):
    with pytest.raises(exc) as info:
        ev(text, **modes)
    if code is not None:
        assert info.value.code == code, info.value
    return info.value


# ============================================================ Reference Guide examples
@pytest.mark.parametrize("example", EXAMPLES, ids=[e["key"] for e in EXAMPLES])
def test_reference_guide_example(example):
    """Every transcribed worked example of the guide: reproduced, or refused for a listed reason."""
    calc = calculator_for(example)
    reason = SKIPS.get(example["key"], "")
    if reason.startswith("refuse"):
        with pytest.raises((NotEmulated, NotWhitelisted)):
            calc.eval(example["text"])
        return
    if reason.startswith(("skip", "differs")):
        pytest.skip(reason)
    if example["out"].startswith('"Error'):
        with pytest.raises(CalcError):
            calc.eval(example["text"])
        return
    got = calc.eval(example["text"])
    expected = calc.eval(example["out"])
    assert same(calc, got, expected), f"RG p.{example['page']}: got {ascii_form(calc.string(got))}, guide prints {example['out']}"


def test_skip_list_matches_examples():
    keys = {e["key"] for e in EXAMPLES}
    assert set(SKIPS) <= keys
    assert len(EXAMPLES) - len(SKIPS) >= 450          # examples that are really checked


# ======================================================================= EOS hierarchy
@pytest.mark.parametrize("text,expected", [
    ("-2^2", "-4"),                       # negation below ^ (RG p.258: -9^2 = -81)
    ("-9^2", "-81"),
    ("(-9)^2", "81"),
    ("2^3^2", "512"),                     # right associative (RG p.258)
    ("(2^3)^2", "64"),
    ("4^3!", "4096"),                     # post operators first (RG p.258)
    ("2^-3", "1/8"),
    ("2*-3", "-6"),
    ("-2*3", "-6"),
    ("1+2*3", "7"),
    ("(1+2)*3", "9"),
    ("8/2/2", "2"),
    ("2-3-4", "-5"),
    ("2^2!", "4"),
    ("3!^2", "36"),
    ("10%", "1/10"),
    ("-5!", "-120"),
    ('"a"&"b"', '"ab"'),
    ('"a"&"b"="ab"', "true"),            # & binds tighter than =
    ("1+2=3", "true"),
    ("1<2 and 2<3", "true"),
    ("not 1=2", "true"),                  # relations before not
    ("true or false and false", "true"),  # and before or
    ("true xor true or true", "false"),   # or before xor
    ("not true or true", "true"),
    ("1=2 or 3=3", "true"),
    ("2<3=true", "true"),
    ("x+1|x=3", "4"),                     # | below everything but store (RG p.235)
    ("x*2+1|x=3", "7"),
    ("{1,2,3}[2]^2", "4"),                # subscript is a post operator
    ("2*{1,2}[2]", "4"),
])
def test_eos_precedence(text, expected):
    assert show(text) == expected


def test_store_is_lowest_precedence():
    calc = Calculator()
    calc.eval("x+1|x=3→a")
    assert calc.eval("a") == 4
    calc.eval("b:=2*3+1")
    assert calc.eval("b") == 7
    calc.eval("5=:c")
    assert calc.eval("c") == 5


# ======================================================================= strict syntax
@pytest.mark.parametrize("text", ["2x", "2(x+1)", "(a)(b)", "x y", "3x^2-4", "2pi", "x(x+1)(x+2)"])
def test_implied_multiplication_is_rejected(text):
    with pytest.raises(CalcError) as info:
        ev(text)
    assert isinstance(info.value, (CalcSyntaxError, NotWhitelisted))


@pytest.mark.parametrize("text,code", [
    ("(1+2", 690), ("{1,2", 720), ("[1,2", 710), ('"abc', 700), ("1+", 910), ("If x Then", 730),
    ("1E5", 440), ("f(1,,2)", 910), ("EndIf", 730), ("x:=", 910), ("3:=x", 390), ("[[1,2][3]]", 510),
])
def test_syntax_errors(text, code):
    raises(text, code, CalcSyntaxError)


def test_unsupported_syntax_is_refused():
    raises('#"x"', exc=NotEmulated)
    raises("Goto top", exc=NotEmulated)
    raises("d(x^2,x)", exc=NotWhitelisted)             # plain d( is a user-function call on the device
    raises("If 1=1:1→a", 740, CalcSyntaxError)           # undocumented one-line If form
    raises("x@q1", 910, CalcSyntaxError)                  # unknown @ shortcut (@c1..@c255 are deSolve constants)


def test_unicode_and_ascii_spellings_agree():
    assert show("√(16)") == show("sqrt(16)") == "4"
    assert show("π") == show("pi") == "pi"
    assert show("∞") == "infinity"
    assert ev("3≤4") is True and ev("3<=4") is True
    assert ev("3≥4") is False and ev("3>=4") is False
    assert ev("3≠4") is True and ev("3/=4") is True
    assert show("2·3") == show("2*3") == "6"
    assert show("2−5") == "-3"
    assert show("[1,2;3,4]ᵀ") == show("[1,2;3,4]@t") == "[[1,3][2,4]]"
    assert show("cos(45°)") == show("cos(45@d)") == "sqrt(2)/2"
    assert num("2.3@E4") == 23000.0 and num("2.34") == 23000.0
    assert show("mat►list([1,2;3,4])") == show("mat@>list([1,2;3,4])") == "{1,2,3,4}"
    assert show("Σ(k,k,1,4)") == show("sumSeq(k,k,1,4)") == "10"
    assert show("ΔList({1,4,9})") == show("deltaList({1,4,9})") == "{3,5}"
    assert show("∫(x,x,0,2)") == "2"


def test_names_are_case_insensitive():
    calc = Calculator()
    calc.eval("AbC:=5")
    assert calc.eval("abc+ABC") == 10
    assert show("SIN(PI/2)") == "1"
    assert show("Sqrt(4)") == "2"


def test_comment_and_separators():
    calc = Calculator()
    assert calc.eval("1→a: 2→b: a+b") == 3            # RG p.47 style entry line
    assert calc.eval("a+b © a comment\na*b") == 2
    assert calc.eval('"a:b"&"©c"') == "a:b©c"


def test_constants_and_plain_letters():
    assert show("@e^1") == "@e" and show("@i^2", cplx="rect") == "-1"
    assert show("e") == "e" and show("i") == "i"       # plain letters are variables (RG p.256)
    assert show("e^2") == "e^2"
    assert ev("undef") is sp.nan and ev("_") is VOID and ev("void") is VOID


# =============================================================================== modes
def test_auto_mode_exact_and_decimal_contagion():
    assert show("1/3+1/6") == "1/2"
    assert show("2.*pi") == "6.28319"
    assert show("0.5*x") == "0.5*x"
    assert show("sqrt(2)") == "sqrt(2)" and show("sqrt(2.)") == "1.41421"
    assert show("sqrt(2)*x+0.5") == "sqrt(2)*x+0.5"
    assert show("1/3.") == "0.333333"
    assert show("{1.,2,3}*{4,5,6}") == "{4.,10,18}"     # RG p.212
    assert show("2/3.45") == "0.57971"                 # RG p.213
    assert show("sin(0.5*pi)") == "1."
    assert show("x^2+1.") == "x^2+1."


def test_approximate_mode():
    assert show("1/3", calc="approx") == "0.333333"
    assert show("pi", calc="approx") == "3.14159"
    assert show("sqrt(2)", calc="approx") == "1.41421"
    assert show("2*x", calc="approx") == "2.*x"
    assert show("x^2", calc="approx") == "x^2"
    assert show("{1,2,3}[2]", calc="approx") == "2."
    assert show("identity(2)", calc="approx") == "[[1.,0.][0.,1.]]"
    assert show("seq(n^2,n,1,3)", calc="approx") == "{1.,4.,9.}"
    assert show("0*x+0", calc="approx") == "0."
    assert show("approx(1/3)") == "0.333333" and show("approx({sin(pi),cos(pi)})") == "{0.,-1.}"


def test_angle_modes():
    assert show("sin(30)", angle="deg") == "1/2"
    assert show("arccos(0.5)", angle="deg") == "60."
    assert show("arcsin(1)", angle="deg") == "90" and show("arcsin(1)", angle="grad") == "100"
    assert show("arctan(1)") == "pi/4"
    assert show("tan(90)", angle="deg") == "undef"      # RG p.184
    assert show("sin(50)", angle="grad") == "sqrt(2)/2"
    assert show("cos(45@d)") == "sqrt(2)/2"
    assert show("sin((pi/6)@r)", angle="deg") == "1/2"
    assert show("sin(x)", angle="deg") == "sin(x)"
    assert show("angle(0+2*@i)", angle="deg", cplx="rect") == "90"
    assert show("angle(1+@i)", cplx="rect") == "pi/4"
    assert math.isclose(num("sin(30.)", angle="deg"), 0.5)
    assert math.isclose(num("cos(1.)"), math.cos(1.0))


def test_degree_mode_is_symbolic_too():
    assert show("derivative(sin(x),x)", angle="deg") == "pi*cos(x)/180"
    assert show("derivative(sin(x),x)") == "cos(x)"
    assert show("integral(cos(x),x,0,90)", angle="deg") == "180/pi"
    assert show("sin(x)|x=30", angle="deg") == "1/2"
    assert show("solve(sin(x)=1/2,x)|x>=0 and x<=90", angle="deg") == "x=30"
    assert show("limit(sin(x)/x,x,0)", angle="deg") == "pi/180"


def test_trig_values_are_mode_neutral_between_frames():
    """A function that sets Radian mode treats the caller's sin(x) as a radian sine (RG p.164)."""
    calc = Calculator(angle="deg")
    calc.eval("Define abl(zzf,zzv)=Func:Local zzm:zzm:=setMode(2,1):Return derivative(zzf,zzv):EndFunc")
    assert ascii_form(calc.string(calc.eval("abl(sin(x),x)"))) == "cos(x)"
    assert ascii_form(calc.string(calc.eval("derivative(sin(x),x)"))) == "pi*cos(x)/180"
    calc.eval("Define ss(zzw)=Func:Local zzm:zzm:=setMode(2,1):Return sin(zzw):EndFunc")
    assert math.isclose(to_float(calc.eval("ss(30.)")), math.sin(30.0))
    assert calc.eval("sin(30)") == sp.Rational(1, 2)


def test_real_and_rectangular_complex_format():
    raises("sqrt(-4)", 1100)                           # "Non-real calculation" (RG p.267: sqrt(-1))
    raises("ln(-3)", 1100)                             # RG p.104 screenshot
    raises("log(-3)", 800)                             # "Non-real result" (RG p.107 screenshot)
    raises("(-8)^0.5", 800)
    raises("arcsin(2)", 800)
    assert show("sqrt(-4)", cplx="rect") == "2*@i"
    assert show("(-8)^(1/3)") == "-2"                               # real branch (RG p.214)
    assert show("(-8.)^(1/3)") == "-2."
    assert show("root(-8,3)") == "-2"
    assert math.isclose(to_float(ev("(-8)^(1/3)", cplx="rect")).real, 1.0)
    assert show("(1+2*@i)*(3-@i)") == "5+5*@i"                      # complex input is fine in Real mode
    assert show("x^(1/3)|x=-8") == "-2"
    assert show("0^0") == "undef" and show("1/0") == "undef" and show("ln(0)") == "-infinity"


def test_setmode_getmode():
    calc = Calculator()
    assert ascii_form(calc.string(calc.eval("getMode(0)"))) == "{1,7,2,1,3,1,4,1,5,1,6,1,7,1,8,1}"   # RG p.85
    assert calc.eval("getMode(1)") == 7 and calc.eval("getMode(8)") == 1
    assert calc_equal(Calculator(angle="deg", calc="approx", cplx="rect").eval("getMode(0)"),
                    [1, 7, 2, 2, 3, 1, 4, 2, 5, 2, 6, 1, 7, 1, 8, 1])
    raises("setMode(2,2)", 550)                                    # valid only within a function/program
    calc.eval("Define f(q)=Func:Local m:m:=setMode(5,2):Return {m,q,getMode(5)}:EndFunc")
    assert ascii_form(calc.string(calc.eval("f(1/3)"))) == "{1.,0.333333,2.}"       # evaluated in Approximate mode
    assert calc.eval("getMode(5)") == 1 and calc.eval("1/3") == sp.Rational(1, 3)     # restored on return
    calc.eval("Define g(q)=Func:Local m:m:=setMode({2,2,5,2}):Return sin(q):EndFunc")
    assert ascii_form(calc.string(calc.eval("g(30)"))) == "0.5"
    calc.eval("Define h()=Func:Local m:m:=setMode(2,2):Return inner()+getMode(2):EndFunc")
    calc.eval("Define inner()=Func:Local m,r:r:=getMode(2):m:=setMode(2,3):Return 10*r:EndFunc")
    assert calc.eval("h()") == 22                                   # callee inherits Degree, its Gradian is undone
    with pytest.raises(CalcError):
        calc.eval("Define b1()=Func:Return setMode(2,7):EndFunc:b1()")
    with pytest.raises(NotEmulated):
        calc.eval("Define b2()=Func:Return setMode(5,3):EndFunc:b2()")
    with pytest.raises(NotEmulated):
        calc.eval("Define b3()=Func:Return setMode(7,2):EndFunc:b3()")


def test_setmode_list_form_returns_previous_pairs():
    calc = Calculator()
    calc.eval("Define g(q)=Func:Local m:m:=setMode({2,2,5,2}):Return m:EndFunc")
    assert calc_equal(calc.eval("g(30)"), [2, 1, 5, 1])


def test_display_digits_program_from_guide():
    calc = Calculator()                                             # RG p.163
    calc.eval("Define prog1()=Prgm:Disp approx(pi):setMode(1,16):Disp approx(pi):EndPrgm")
    assert calc.eval("prog1()") is None
    assert calc.output == ["3.14159", "3.14"]
    assert ascii_form(calc.string(calc.eval("approx(pi)"))) == "3.14159"


# ============================================================== string() / number display
@pytest.mark.parametrize("text,expected", [
    ("string(x)", "x"), ("string(1.2345)", "1.2345"), ("string(1+2)", "3"),
    ("string(cos(x)+sqrt(3))", "cos(x)+√(3)"),                     # RG p.181
    ("string(1/2)", "1/2"), ("string(0.5)", "0.5"), ("string(2.)", "2."), ("string(-3)", "−3"),
    ("string(x-1)", "x-1"), ("string(-x)", "−x"), ("string(x^2)", "x^2"), ("string(2*x)", "2*x"),
    ("string({1,2})", "{1,2}"), ("string([[1,2][3,4]])", "[[1,2][3,4]]"), ("string(true)", "true"),
    ("string(x=1)", "x=1"), ("string(pi)", "π"), ("string(23000.)", "23000."),
    ("string(1.@E20)", "1.20"), ("string(0.006886)", "0.006886"), ("string(1/3.)", "0.333333"),
])
def test_string(text, expected):
    assert ev(text) == expected


def test_string_equals_x_convention():
    calc = Calculator()
    calc.eval('Define isx(q)=Func:Return string(q)="x":EndFunc')
    assert calc.eval("isx(x)") is True
    assert calc.eval("isx(2*x)") is False and calc.eval("isx(5)") is False and calc.eval("isx(y)") is False
    calc.eval("x:=7")
    assert calc.eval("isx(x)") is False                             # x has a value: the function receives 7


def test_format_function():                                         # RG p.74-75
    assert ev('format(1.234567,"f3")') == "1.235"
    assert ascii_form(ev('format(1.234567,"s2")')) == "1.23E0"
    assert ascii_form(ev('format(1.234567,"e3")')) == "1.235E0"
    assert ev('format(1.234567,"g3")') == "1.235"
    assert ev('format(1234.567,"g3")') == "1,234.567"
    assert ev('format(1.234567,"g3,r:")') == "1:235"
    assert ascii_form(ev('format(-2.5,"f1")')) == "-2.5"
    assert ev('format(1/3,"f4")') == "0.3333"
    raises('format(x,"f2")', 260)
    raises('format(1.5,"q2")', 260)


# ============================================================ variables, capture, "|"
def test_with_operator():
    assert show("x+1|x=3") == "4"                                   # RG p.235
    assert show("x+y|x=sin(y)") == "y+sin(y)"
    assert show("x+y|sin(y)=x") == "x+y"
    assert show("(sin(x))^2+2*sin(x)-6|sin(x)=d") == "d^2+2*d-6"
    assert show("x^2+y|x=3 and y=2") == "11"
    assert show("solve(x^2-1=0,x)|x>0 and x<2") == "x=1"
    assert show("solve(x^2-1=0,x)|x/=1") == "x=-1"
    assert show("zeros(x^2-4,x)|x>0") == "{2}"
    assert show("derivative(x^3,x)|x=3") == "27"                    # value substituted after differentiating
    assert show("nCr(z,3)|z=5") == "10"
    raises("x^2|x<0 or x>5", exc=NotEmulated)                       # RG p.234 allows it, p.264 (error 200) not
    raises("x^2|3", 200)
    calc = Calculator()
    calc.eval("x:=5")
    assert calc.eval("x^2|x=3") == 9                                # | overrides the stored value
    assert calc.eval("x^2") == 25


def test_with_operator_refuses_local_on_left_side():
    calc = Calculator()
    calc.eval("Define f(zzf,zzv)=Func:Return zzf|zzv=2:EndFunc")
    with pytest.raises(NotEmulated):
        calc.eval("f(x^2,x)")
    calc.eval("Define g(zzf)=Func:Return zzf|x=2:EndFunc")           # literal global symbol: documented
    assert calc.eval("g(x^2)") == 4


def test_variable_argument_resolution():
    """d(), limit(), seq() ... accept a parameter that holds the variable (RG p.222 rule)."""
    calc = Calculator()
    calc.eval("Define f(zzf,zzv)=Func:Return derivative(zzf,zzv):EndFunc")
    assert ascii_form(calc.string(calc.eval("f(t^3,t)"))) == "3*t^2"
    calc.eval("Define g(zzf,zzv,zza)=Func:Return limit(zzf,zzv,zza):EndFunc")
    assert calc.eval("g(x^2+1,x,2)") == 5
    calc.eval("Define h(zzf,zzv)=Func:Return seq(zzf,zzv,1,3):EndFunc")
    assert ascii_form(calc.string(calc.eval("h(k^2,k)"))) == "{1,4,9}"
    calc.eval("Define s(zzf,zzv)=Func:Return zeros(zzf,zzv):EndFunc")
    assert calc.eval("s(u^2-9,u)") == CalcList([sp.Integer(-3), sp.Integer(3)])
    raises("derivative(x^2,3)", 140)
    raises("derivative(x^2,x+1)", 140)


def test_stored_value_of_the_variable():
    calc = Calculator()
    calc.eval("x:=3")
    assert calc.eval("derivative(x^2,x)") == 6                      # RG p.223: value substituted into the result
    assert calc.eval("tangentLine(x^2,x,1)") == 5                   # RG p.185
    assert ascii_form(calc.string(calc.eval("seq(x^2,x,1,3)"))) == "{1,4,9}"
    assert calc.eval("x") == 3                                      # seq leaves the variable untouched (RG p.160)


def test_variable_capture():
    calc = Calculator()
    calc.eval("Define cap(zzf)=Func:Local a:a:=5:Return zzf:EndFunc")
    assert ascii_form(calc.string(calc.eval("cap(a*x)"))) == "5*x"   # local a captures the caller's symbol a
    calc.eval("Define nocap(zzf)=Func:Local zza:zza:=5:Return zzf:EndFunc")
    assert ascii_form(calc.string(calc.eval("nocap(a*x)"))) == "a*x"
    calc.eval("Define sq(x)=x^2")
    assert ascii_form(calc.string(calc.eval("sq(x+1)"))) == "(x+1)^2"   # a parameter does not capture itself
    calc.eval("a:=2")
    assert calc.eval("a*x|x=4") == 8                                # assigned globals are substituted
    calc.eval("Define useglobal(zzq)=Func:Return zzq*a:EndFunc")
    assert calc.eval("useglobal(3)") == 6                           # a function may read globals


def test_circular_definition():
    raises("a+1→a", 190)                                            # RG p.264
    raises("Define f()=Func:Local q:q:=q+1:Return q:EndFunc:f()", 960)


def test_assignment_forms_and_elements():
    calc = Calculator()
    calc.eval("l:={1,2,3}")
    calc.eval("l[2]:=9")
    assert calc.eval("l") == CalcList([sp.Integer(1), sp.Integer(9), sp.Integer(3)])
    calc.eval("l[4]:=7")                                            # append at dim+1 (documented list append)
    assert calc.eval("dim(l)") == 4
    with pytest.raises(CalcError) as info:
        calc.eval("l[6]:=1")
    assert info.value.code == 230
    with pytest.raises(CalcError) as info:
        calc.eval("l[5]")
    assert info.value.code == 230                                   # RG p.264
    calc.eval("m:=[[1,2][3,4]]:m[2,1]:=9")
    assert calc.eval("m[2,1]") == 9 and calc.eval("m[2]") == CalcMatrix([[sp.Integer(9), sp.Integer(4)]])
    with pytest.raises(CalcError):
        calc.eval("m[3,1]")
    with pytest.raises(CalcError):
        calc.eval("q[1]:=1")
    raises("sin:=3", 870)
    raises("pi:=3", 870)
    calc.eval("DelVar l,m")
    assert ascii_form(calc.string(calc.eval("l"))) == "l"


# ====================================================================== function rules
def test_func_cannot_store_to_globals():
    calc = Calculator()
    calc.eval("Define f(x)=Func:y:=x:Return y:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f(1)")
    assert info.value.code == 450
    calc.eval("Define g(x)=Func:x:=x+1:Return x:EndFunc")           # parameters are locals (PE p.18)
    assert calc.eval("g(1)") == 2
    assert ascii_form(calc.string(calc.eval("x"))) == "x"


@pytest.mark.parametrize("body,code", [
    ('Request "a",q', 450), ('RequestStr "a",q', 450), ('Text "a"', 450), ("Stop", 450), ("DelVar q", 450),
    ("Define h(x)=x", 450), ("Local l:l:={2,1}:SortA l", 450), ("pp()", 450), ('expr("Define zz(x)=x")', 450),
])
def test_program_only_commands_in_func(body, code):
    calc = Calculator()
    calc.eval("Define pp()=Prgm:Disp 1:EndPrgm")
    calc.eval(f"Define f()=Func:{body}:Return 1:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f()")
    assert info.value.code == code


def test_local_rules():
    calc = Calculator()
    calc.eval("Define f(x)=Func:Local y:Return y:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f(1)")
    assert info.value.code == 960                                   # read before assignment
    raises("Local a", 550)                                          # RG p.265
    raises("Define f()=Func:Local sin:Return 1:EndFunc:f()", 610)
    calc.eval("y:=99")
    calc.eval("Define g()=Func:Local y:y:=1:Return y:EndFunc")
    assert calc.eval("g()") == 1 and calc.eval("y") == 99           # the local shadows the global
    calc.eval("Define t()=Func:Local y:Return getType(y):EndFunc")
    assert calc.eval("t()") == "NONE"


def test_conditions_must_be_decidable():
    calc = Calculator()
    calc.eval("Define f(x)=Func:If x>0 Then:Return 1:EndIf:Return 0:EndFunc")
    assert calc.eval("f(2)") == 1 and calc.eval("f(-2)") == 0
    with pytest.raises(CalcError) as info:
        calc.eval("f(u)")
    assert info.value.code == 20                                    # RG p.263
    calc.eval("Define w(x)=Func:While x<3:x:=x+1:EndWhile:Return x:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("w(u)")
    assert info.value.code == 20
    calc.eval("Define l(x)=Func:If {1,2}={1,2} Then:Return 1:EndIf:Return 0:EndFunc")
    with pytest.raises(CalcError):
        calc.eval("l(1)")                                           # a list of Booleans is not a condition


def test_function_calls():
    calc = Calculator()
    calc.eval("Define f(a,b)=Func:Return a-b:EndFunc")
    assert calc.eval("f(5,3)") == 2
    with pytest.raises(CalcError) as info:
        calc.eval("f(1)")
    assert info.value.code == 930
    with pytest.raises(CalcError) as info:
        calc.eval("f(1,2,3)")
    assert info.value.code == 940
    raises("foo(3)", exc=NotWhitelisted)
    raises("taylor(x^2,x,2)", exc=NotWhitelisted)
    raises("sin(1,2)", 940)
    raises("mod(1)", 930)
    raises("sin", 620)
    calc.eval("v:=3")
    with pytest.raises(CalcError) as info:
        calc.eval("v(2)")
    assert info.value.code == 750
    calc.eval("Define nr(x)=Func:If x>0 Then:Return 1:EndIf:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("nr(-1)")
    assert info.value.code == 10                                    # RG p.263
    calc.eval("Define rec(n)=Func:Return rec(n+1):EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("rec(1)")
    assert info.value.code == 860
    calc.eval("Define pp()=Prgm:Disp 1:EndPrgm")
    with pytest.raises(CalcError) as info:
        calc.eval("1+pp()")
    assert info.value.code == 580                                   # RG p.266
    raises("Define sin(x)=x", 870)
    raises("Define averyveryverylongname(x)=x")


def test_function_without_return_yields_last_value():
    calc = Calculator()                                             # RG p.74 (For) and p.64 (Exit)
    calc.eval("Define g()=Func\nLocal tempsum,step,i\n0→tempsum\n1→step\nFor i,1,100,step\n"
              "tempsum+i→tempsum\nEndFor\nEndFunc")
    assert calc.eval("g()") == 5050
    calc.eval("Define g2()=Func\nLocal temp,i\n0→temp\nFor i,1,100,1\ntemp+i→temp\nIf temp>20 Then\nExit\n"
              "EndIf\nEndFor\nEndFunc")
    assert calc.eval("g2()") == 21


def test_one_expression_functions_and_recursion():
    calc = Calculator()
    calc.eval("when(n>0,n*factoral(n-1),1)→factoral(n)")            # RG p.201
    assert calc.eval("factoral(3)") == 6
    calc.eval("Define h(x)=when(x<2,2*x-3,-2*x+3)")
    assert calc.eval("h(-3)") == -9 and calc.eval("h(4)") == -5
    calc.eval("Define p(x)=piecewise(x,x>0,undef,x<=0)")            # RG p.132
    assert calc.eval("p(1)") == 1 and calc.eval("p(-1)") is sp.nan
    calc.eval("cube(x):=x^3")
    assert calc.eval("cube(2)") == 8
    assert calc.eval('expr("cube(3)")') == 27


# ====================================================================== control flow
def test_if_forms():
    calc = Calculator()
    calc.eval("Define g(x)=Func\nIf x≤-5 Then\nReturn 5\nElseIf x>-5 and x<0 Then\nReturn -x\n"
              "ElseIf x≥0 and x≠10 Then\nReturn x\nElseIf x=10 Then\nReturn 3\nEndIf\nEndFunc")   # RG p.90
    assert [calc.eval(f"g({v})") for v in (-6, -4, 7, 10)] == [5, 4, 7, 3]
    calc.eval("Define nextprim(n)=Func\nLoop\nn+1→n\nIf isPrime(n)\nReturn n\nEndLoop\nEndFunc")  # RG p.96
    assert calc.eval("nextprim(7)") == 11
    calc.eval("Define e(x)=Func\nIf x<0 Then\nReturn -x\nElse\nReturn x\nEndIf\nEndFunc")          # RG p.89
    assert calc.eval("e(12)") == 12 and calc.eval("e(-12)") == 12


def test_loops():
    calc = Calculator()
    calc.eval("Define s(n)=Func\nLocal i,t\n1→i\n0→t\nWhile i≤n\nt+1/i→t\ni+1→i\nEndWhile\nReturn t\nEndFunc")
    assert calc.eval("s(3)") == sp.Rational(11, 6)                  # RG p.202
    calc.eval("Define c()=Func\nLocal t,i\n0→t\nFor i,1,100,1\nIf i=50\nCycle\nt+i→t\nEndFor\nReturn t\nEndFunc")
    assert calc.eval("c()") == 5000                                 # RG p.42
    calc.eval("Define d2()=Func:Local i,t:t:=0:For i,10,1,-3:t:=t+i:EndFor:Return {t,i}:EndFunc")
    assert calc.eval("d2()") == CalcList([sp.Integer(22), sp.Integer(-2)])     # 10+7+4+1; counter ends at -2
    calc.eval("Define z()=Func:Local i,t:t:=0:For i,5,1:t:=t+1:EndFor:Return {t,i}:EndFunc")
    assert calc.eval("z()") == CalcList([sp.Integer(0), sp.Integer(5)])        # body never runs
    calc.eval("Define fl()=Func:Local i,t:t:=0:For i,0,1,0.25:t:=t+i:EndFor:Return t:EndFunc")
    assert math.isclose(to_float(calc.eval("fl()")), 2.5)
    raises("Exit", 560)
    raises("Define f()=Func:Local i:For i,1,3,0:EndFor:Return 1:EndFunc:f()", 260)
    raises("Define f()=Func:Local i:For i,1,x:EndFor:Return 1:EndFunc:f()", 260)
    raises("Define f()=Func:For i,1,3:EndFor:Return 1:EndFunc:f()", 450)     # loop variable must be Local
    raises("Define f()=Func:Loop:EndLoop:Return 1:EndFunc:f()")              # endless loop is stopped


def test_try_clrerr_passerr():
    calc = Calculator()                                             # RG p.192-193
    calc.eval('Define prog1()=Prgm\nTry\nz:=z+1\nDisp "z incremented."\nElse\nDisp "Sorry, z undefined."\n'
              "EndTry\nEndPrgm")
    calc.eval("z:=1:prog1()")
    calc.eval("DelVar z:prog1()")
    assert calc.output == ["z incremented.", "Sorry, z undefined."]
    calc.eval("Define t(m)=Func\nTry\nReturn det(m)\nElse\nIf errCode=230 Then\nClrErr\nReturn \"nicht quadratisch\"\n"
              "Else\nPassErr\nEndIf\nEndTry\nEndFunc")
    assert calc.eval("t([[1,2][3,4]])") == -2
    assert calc.eval("t([[1,2,3][4,5,6]])") == "nicht quadratisch"
    assert calc.eval("errcode") == 0
    with pytest.raises(CalcError) as info:
        calc.eval('t("abc")')                                       # other error: passed on
    assert info.value.code == 100
    raises("Define f()=Func:Try:Return 1:EndTry:EndFunc", 290, CalcSyntaxError)
    calc.eval("Define n()=Func:Try:Return foo(1):Else:Return 0:EndTry:EndFunc")
    with pytest.raises(NotWhitelisted):
        calc.eval("n()")                                            # emulator refusals are never swallowed by Try


# ===================================================================== programs and I/O
def test_request_disp_scripting():
    calc = Calculator()                                             # RG p.150
    calc.eval('Define request_demo()=Prgm\nRequest "Radius: ",r\nDisp "Area = ",pi*r^2\nEndPrgm')
    calc.set_inputs("6/2")
    assert calc.eval("request_demo()") is None
    assert calc.output[0] == "Radius: 6/2"
    assert calc.eval("r") == 3
    assert ascii_form(calc.output[1]) == "Area =  9*pi"
    calc.eval('Define rs()=Prgm\nRequestStr "Your name:",name,0\nDisp "Response has ",dim(name)," characters."\nEndPrgm')
    calc.set_inputs("Frank")
    calc.eval("rs()")                                               # RG p.152
    assert calc.output[-1] == "Response has  5  characters." and calc.eval("name") == "Frank"
    assert len(calc.output) == 3                                    # DispFlag 0: prompt not shown
    calc.eval('Define poly()=Prgm\nRequest "Enter a polynomial in x:",p(x)\nDisp "Real roots are:",polyRoots(p(x),x)\nEndPrgm')
    calc.set_inputs("x^3+3*x+1")
    calc.eval("poly()")                                             # RG p.151
    assert ascii_form(calc.output[-1]) == "Real roots are: {-0.322185}"
    calc.eval('Define st()=Prgm\nLocal a,ok\nRequest "a?",a,0,ok\nDisp a*ok\nText "fertig"\nStop\nDisp 99\nEndPrgm')
    calc.set_inputs("21")
    calc.eval("st()")
    assert calc.output[-2:] == ["21", "fertig"]
    with pytest.raises(CalcError):
        calc.eval("st()")                                           # no scripted input left
    raises('Request "a",b', 565)


def test_sort_commands():
    calc = Calculator()                                             # RG p.175-176
    calc.eval("{2,1,4,3}→list1")
    calc.eval("SortA list1")
    assert ascii_form(calc.string(calc.eval("list1"))) == "{1,2,3,4}"
    calc.eval("{4,3,2,1}→list2")
    calc.eval("SortA list2,list1")
    assert ascii_form(calc.string(calc.eval("list2"))) == "{1,2,3,4}"
    assert ascii_form(calc.string(calc.eval("list1"))) == "{4,3,2,1}"
    calc.eval("{2,1,4,3}→list1:{1,2,3,4}→list2:SortD list1,list2")
    assert ascii_form(calc.string(calc.eval("list1"))) == "{4,3,2,1}"
    assert ascii_form(calc.string(calc.eval("list2"))) == "{3,4,1,2}"


def test_gettype():
    calc = Calculator()                                             # RG p.87
    calc.eval("{1,2,3}→temp")
    assert calc.eval("getType(temp)") == "LIST"
    calc.eval("3*@i→temp")
    assert calc.eval("getType(temp)") == "EXPR"
    calc.eval("DelVar temp")
    assert calc.eval("getType(temp)") == "NONE"
    calc.eval('n:=1:r:=1/3:f:=2.5:s:="a":m:=[[1]]:e:=x+1:p:=pi')
    assert [calc.eval(f"getType({v})") for v in "nrfsmep"] == ["NUM", "NUM", "NUM", "STR", "MAT", "EXPR", "EXPR"]
    calc.eval("Define fn(x)=x:Define pr()=Prgm:EndPrgm")
    assert calc.eval("getType(fn)") == "FUNC" and calc.eval("getType(pr)") == "PRGM"
    calc.eval("Define t(q)=Func:Return getType(q):EndFunc")
    assert calc.eval("t(1)") == "NUM" and calc.eval("t(x+1)") == "EXPR" and calc.eval('t("s")') == "STR"
    undocumented = calc.eval("t(x)")                                # parameter holding a bare symbol
    assert undocumented not in ("NUM", "EXPR", "STR", "LIST", "MAT", "FUNC", "NONE", "VAR")
    raises("getType(1+2)", 140)


# ============================================================================ built-ins
def test_whitelist_is_complete_and_exclusive():
    wanted = """abs sqrt exp ln log sin cos tan arcsin arccos arctan sinh cosh tanh floor ceiling round int ipart
    fpart sign mod remain gcd lcm max min real imag conj angle approx exact root isprime ncr npr string expr instring
    left right mid dim char ord format augment seq newlist sum product cumulativesum mean median stdevpop stdevsamp
    varpop varsamp count deltalist rowdim coldim newmat identity colaugment submat det rref ref simult norm dotp
    crossp unitv trace mat►list list►mat solve csolve zeros czeros nsolve linsolve derivative integral limit lim
    tangentline normalline arclen avgrc nderivative nint fmin fmax desolve expand factor cfactor comdenom propfrac
    tcollect texpand getnum getdenom polycoeffs polyroots cpolyroots polyeval polydegree completesquare exp►list
    sumseq prodseq when piecewise iffn binompdf binomcdf normpdf normcdf invnorm tpdf tcdf invt poisspdf poisscdf
    tvmn tvmi tvmpv tvmpmt tvmfv npv irr mirr eff nom gettype getmode setmode isvoid""".split()
    assert sorted(set(wanted) - set(BUILTINS)) == []
    assert sorted(set(BUILTINS) - set(wanted) - {"δlist"}) == []
    for name in ("taylor", "series", "rand", "randint", "domain", "impdif", "countif", "getvarinfo", "eigvl"):
        raises(f"{name}(1)", exc=NotWhitelisted)


def test_whitelist_file_is_current():
    assert (library.PACKAGE_DIR / "WHITELIST.md").read_text(encoding="utf-8") == cli.whitelist_markdown()
    for b in BUILTINS.values():
        assert b.forms and b.page > 0 and b.note, b.name


@pytest.mark.parametrize("text,expected", [
    # documented identities and special cases
    ("mod(7,0)", "7"), ("mod(-7,3)", "2"), ("mod(7,-3)", "-2"), ("remain(-7,3)", "-1"), ("remain(7,-3)", "1"),
    ("gcd(18,33)", "3"), ("lcm(6,9)", "18"), ("gcd(1/3,2/15)", "1/15"), ("lcm(1/3,2/15)", "2/3"),
    ("gcd(2.5,1.5)", "1."), ("lcm(2.5,1.5)", "3.75"),
    ("floor(-2.14)", "-3."), ("ceiling(.456)", "1."), ("int(-2.5)", "-3."), ("iPart(-1.234)", "-1."),
    ("fPart(-1.234)", "-0.234"), ("floor(5/2)", "2"), ("iPart(-7/2)", "-3"),
    ("round(1.234567,3)", "1.235"), ("round(7,2)", "7"), ("round(2.5,0)", "3."), ("round(-2.5,0)", "-3."),
    ("sign(-3.2)", "-1."), ("abs(-7/2)", "7/2"), ("abs(2-3*@i)", "sqrt(13)"),
    ("nCr(5,2)", "10"), ("nCr(5,0)", "1"), ("nCr(5,-1)", "0"), ("nPr(5,2)", "20"), ("nPr(5,0)", "1"),
    ("isPrime(5)", "true"), ("isPrime(6)", "false"), ("isPrime(1)", "false"), ("isPrime(2.5)", "false"),
    ("5!", "120"), ("0!", "1"), ("(-1)!", "undef"), ("log(8,2)", "3"), ("log(1000)", "3"), ("ln(@e^3)", "3"),
    ("root(8,3)", "2"), ("root(16)", "4"), ("exact(0.25)", "1/4"), ("exact(0.333333,0.001)", "1/3"),
    ("max(2.3,1.4)", "2.3"), ("min({0,1,-7,1.3,0.5})", "-7"), ("max([1,-3,7;-4,0,0.3])", "[[1,0,7]]"),
    ("real(2+3*@i)", "2"), ("imag(2+3*@i)", "3"), ("conj(1+2*@i)", "1-2*@i"), ("real(z)", "z"), ("imag(z)", "0"),
    # strings
    ('inString("Hello there","the")', "7"), ('inString("ABCEFG","D")', "0"), ('inString("abcabc","b",3)', "5"),
    ('left("Hello",2)', '"He"'), ('right("Hello",2)', '"lo"'), ('mid("Hello there",7,3)', '"the"'),
    ('mid("Hello there",1,0)', '""'), ('dim("Hello")', "5"), ("char(65)", '"A"'), ('ord("hello")', "104"),
    ('left("Hi",9)', '"Hi"'), ('mid("abc",2)', '"bc"'),
    # lists
    ("augment({1,-3,2},{5,4})", "{1,-3,2,5,4}"), ("newList(4)", "{0,0,0,0}"), ("sum({1,3,5,7,9},3)", "21"),
    ("product({4,5,8,9},2,3)", "40"), ("cumulativeSum({1,2,3,4})", "{1,3,6,10}"), ("mid({9,8,7,6},2,2)", "{8,7}"),
    ("left({1,3,-2,4},3)", "{1,3,-2}"), ("right({1,3,-2,4},3)", "{3,-2,4}"), ("dim({0,1,2})", "3"),
    ("count(2,{4,6},[8,10;12,14])", "7"), ('count(1/2,3+4*@i,undef,"hello",x+5.)', "2"),
    ("{1,2,3}+{10,20,30}", "{11,22,33}"), ("15-{10,15,20}", "{5,0,-5}"), ("{2,4,6}^2", "{4,16,36}"),
    ("{1,2,3}<2.5", "{true,true,false}"), ("-{1,-2}", "{-1,2}"), ("{4,9}%", "{1/25,9/100}"),
    ("seq(1/n,n,1,10,2)", "{1,1/3,1/5,1/7,1/9}"), ("seq(n,n,3,1)", "{}"), ("seq(n,n,3,1,-1)", "{3,2,1}"),
    ("sum({})", "0"), ("mean({1,2,3},{3,2,1})", "5/3"), ("median({3,1,2,10})", "5/2"),
    # matrices
    ("[1,2;3,4]*[5;6]", "[[17][39]]"), ("[1,2;3,4]^2", "[[7,10][15,22]]"), ("[1,2;3,4]^(-2)", "[[11/2,-5/2][-15/4,7/4]]"),
    ("20+[1,2;3,4]", "[[21,2][3,24]]"), ("20-[1,2;3,4]", "[[19,-2][-3,16]]"), ("[1,2;3,4]-1", "[[0,2][3,3]]"),
    ("[1,2;3,4].+1", "[[2,3][4,5]]"), ("2 .^[1,2;3,4]", "[[2,4][8,16]]"), ("[1,2;3,4].*[1,2;3,4]", "[[1,4][9,16]]"),
    ("[2,4;6,8]/2", "[[1,2][3,4]]"), ("det([1,2;3,4])", "-2"), ("identity(2)", "[[1,0][0,1]]"),
    ("newMat(2,3)", "[[0,0,0][0,0,0]]"), ("dim([1,-1;2,-2;3,5])", "{3,2}"), ("rowDim([1,2;3,4;5,6])", "3"),
    ("colDim([0,1,2;3,4,5])", "3"), ("augment([1,2;3,4],[5;6])", "[[1,2,5][3,4,6]]"),
    ("colAugment([1,2;3,4],[5,6])", "[[1,2][3,4][5,6]]"), ("subMat([1,2,3;4,5,6;7,8,9],2,2)", "[[5,6][8,9]]"),
    ("trace([1,2,3;4,5,6;7,8,9])", "15"), ("norm([1,2;3,4])", "sqrt(30)"), ("dotP({1,2},{5,6})", "17"),
    ("crossP([1,2,3],[4,5,6])", "[[-3,6,-3]]"), ("list@>mat({1,2,3,4,5},2)", "[[1,2][3,4][5,0]]"),
    ("simult([1,2;3,4],[1;-1])", "[[-3][2]]"), ("[[1,2][3,4]][2,1]", "3"), ("[1,2;3,4][1]", "[[1,2]]"),
    ("rref([-2,-2,0,-6;1,-1,9,-9;-5,2,4,-4])", "[[1,0,0,66/71][0,1,0,147/71][0,0,1,-62/71]]"),
    ("ref([-2,-2,0,-6;1,-1,9,-9;-5,2,4,-4])", "[[1,-2/5,-4/5,4/5][0,1,4/7,11/7][0,0,1,-62/71]]"),
    ("det([1.@E20,1;0,1])", "0"), ("[1+@i,2;3,4-@i]@t", "[[1-@i,3][2,4+@i]]"),
    # branching
    ("when(1<2,10,20)", "10"), ("when(1>2,10,20)", "20"), ("when(x<0,1,2,3)", "3"), ("when(1>2,10)", "undef"),
    ("ifFn({1,2,3}<2.5,{5,6,7},{8,9,10})", "{5,6,10}"), ("ifFn({1,2,3}<2.5,4,{8,9,10})", "{4,4,10}"),
    ("ifFn({1,2,3}<2.5,{5,6,7})", "{5,6,undef}"), ('ifFn({2,"a"}<2.5,{6,7},{9,10},"err")', '{6,"err"}'),
    ("piecewise(1,2>3,5)", "5"), ("isVoid({1,_,3})", "{false,true,false}"),
    # relations and logic
    ("solve(x=x+1,x)", "false"), ("solve(x=x,x)", "true"), ("x<3", "x<3"), ("not(x<2)", "x>=2"),
    ("left(x<3)", "x"), ("right(x<3)", "3"), ("0.1+0.2=0.3", "true"), ("sqrt(2)^2=2", "true"),
    ("(1+sqrt(2))^2=3+2*sqrt(2)", "true"), ("pi>3", "true"), ("x+x=2*x", "true"), ("x=x+1", "false"),
    ('"a"="a"', "true"), ('"a"/="b"', "true"), ("true and x>1", "x>1"), ("false and x>1", "false"),
    ("5>3 xor 3>5", "true"), ("true nand true", "false"), ("false nor false", "true"), ("false => true", "true"),
    ("true <=> false", "false"), ("infinity>10^100", "true"),
])
def test_builtin_values(text, expected):
    assert show(text) == expected


@pytest.mark.parametrize("text,code", [
    ("{1,2}+{1,2,3}", 240), ("[1,2]+[1,2,3]", 240), ("[1,2;3,4]*[1,2,3]", 240), ('1+"a"', 210), ('"a"&1', 130),
    ("{1,2}[3]", 230), ("{1,2}[0]", 230), ("x[1]", 510), ("det([1,2,3;4,5,6])", 230), ("identity(0)", 260),
    ("mean(3)", 90), ("varPop({1})", 260), ("char(-1)", 260), ("round(1.5,13)", 260), ("{1,2}+[1,2]", 210),
    ("true+1", 210), ("1 and 2", None), ("solve(x^2-4,x)", 320), ("nSolve(a*x=1,x)", 310), ("left(5)", 210),
    ("polyRoots({a,1})", 1300), ("polyCoeffs(sin(x),x)", 1140), ("nDerivative(x^3,x=1,3)", 1270),
    ("linSolve(x^2=1,x)", 1250), ("nSolve(x=1,x,3,2)", 170), ("zeros(x^2-1,5)", 140), ("{1,{2}}", 510),
    ("2 .+ 3", 100), ("[1,2;3,4]^0.5", 260), ("mid(5,1)", 210), ('inString("a",1)', 130),
])
def test_builtin_errors(text, code):
    raises(text, code)


def test_singular_matrix_and_tolerance():
    with pytest.raises(CalcError, match="Singular"):
        ev("[1,2;2,4]^(-1)")
    with pytest.raises(CalcError, match="Singular"):
        ev("simult([1,2;2,4],[1;1])")
    assert math.isclose(num("det([1.@E20,1;0,1],.1)"), 1e20)        # RG p.52
    assert show("det([a,b;c,d])") == "a*d-b*c"


@pytest.mark.parametrize("text", [
    "sign(0)", "solve(sin(x)=0,x)", "ref([a,b;c,d])", "when(x<0,1,2)", "3 and 5", "mod(x,2)", "floor(x)",
    "solve(x^2>4,x)", "solve(x^2=4,x=1)", "angle(z)", "zeros({x+y,x-y},{x,y,z})", 'string("a")',
    "exact(solve(x^2=2.,x))", "isPrime(x)", "limit(a^x,x,infinity)|a>1",
])
def test_undocumented_behaviour_is_refused(text):
    raises(text, exc=NotEmulated)


# ================================================================================= CAS
def test_solve_and_zeros():
    assert show("solve(x^2-x-2=0,x)") == "x=-1 or x=2"              # RG p.65
    assert show("exp@>list(solve(x^2-x-2=0,x),x)") == "{-1,2}"
    assert show("solve(x^3=-1,x)") == "x=-1"                        # RG p.39
    assert show("cSolve(x^3=-1,x)") == "x=-1 or x=1/2-sqrt(3)*@i/2 or x=1/2+sqrt(3)*@i/2"
    assert show("solve(x^(1/3)=-1,x)") == "x=-1" and show("cSolve(x^(1/3)=-1,x)") == "false"
    assert show("solve(sqrt(x)=-2,x)") == "false" and show("solve(-sqrt(x)=-2,x)") == "x=4"   # RG p.173
    assert show("solve(5*x-2>=2*x,x)") == "x>=2/3"
    assert show("solve(-2*x<4,x)") == "x>-2"
    assert show("solve(x^2/=9,x)") == "x/=-3 and x/=3"
    assert show("solve(y=x^2-2 and x+2*y=-1,{x,y})") == "x=-3/2 and y=1/4 or x=1 and y=-1"
    assert show("zeros(x^2+1,x)") == "{}" and show("cZeros(x^2+1,x)") == "{-@i,@i}"
    assert show("zeros(x^2+2*x+1,x)") == "{-1}" and show("polyRoots(x^2+2*x+1,x)") == "{-1,-1}"
    assert show("solve(1/x=0,x)") == "false" and show("solve((x^2-1)/(x-1)=0,x)") == "x=-1"
    assert math.isclose(num("right(solve(tan(x)=1/x,x)|x>0 and x<1)"), 0.860334, rel_tol=1e-5)
    assert calc_equal(ev("zeros(x^5+4*x^4+5*x^3-6*x-3,x)"),
                    [-2.12543, -0.611649, 0.964673], 1e-5)           # RG p.70 (factor example)
    assert show("linSolve({2*x+4*y=3,5*x-3*y=7},{x,y})") == "{37/26,1/26}"
    assert show("linSolve(2*x+4*y=3 and 5*x-3*y=7,x,y)") == "{37/26,1/26}"
    assert show("zeros(a*x+b,x)") == "{-b/a}"


def test_zeros_order_option():
    asc, desc = Calculator(zeros_order="asc"), Calculator(zeros_order="desc")
    assert ascii_form(asc.string(asc.eval("zeros(x^2-4,x)"))) == "{-2,2}"
    assert ascii_form(desc.string(desc.eval("zeros(x^2-4,x)"))) == "{2,-2}"
    assert ascii_form(desc.string(desc.eval("solve(x^2-4=0,x)"))) == "x=2 or x=-2"
    assert ascii_form(desc.string(desc.eval("polyRoots(x^2-4,x)"))) == "{2,-2}"
    a, d = asc.eval("zeros(a*x^2+b*x+c,x)"), desc.eval("zeros(a*x^2+b*x+c,x)")
    assert a.items == d.items[::-1]
    with pytest.raises(ValueError):
        Calculator(zeros_order="random")


def test_nsolve():
    assert math.isclose(num("nSolve(x^2+5*x-25=9,x)"), 3.84429, rel_tol=1e-5)     # RG p.127
    assert num("nSolve(x^2=4,x=-1)") == -2.0 and num("nSolve(x^2=4,x=1)") == 2.0
    assert math.isclose(num("nSolve(x^2+5*x-25=9,x)|x<0"), -8.84429, rel_tol=1e-5)
    assert math.isclose(num("nSolve(((1+r)^24-1)/r=26,r)|r>0 and r<0.25"), 0.006886, rel_tol=1e-3)
    assert ev("nSolve(x^2=-1,x)") == "No solution found"
    assert math.isclose(num("nSolve(x^2=4,x,0,5)"), 2.0) and math.isclose(num("nSolve(x^2=4,x=1,-5,0)"), -2.0)
    assert math.isclose(num("nSolve(cos(x)=x,x)"), 0.7390851332151607, rel_tol=1e-9)
    assert math.isclose(num("nSolve(@e^x=5,x)"), math.log(5), rel_tol=1e-9)


def test_calculus():
    assert show("derivative(x^3,x)") == "3*x^2" and show("derivative(x^3,x,2)") == "6*x"
    assert show("derivative(derivative(x^2*y^3,x),y)") == "6*x*y^2"                # RG p.222
    assert show("derivative({x^2,x^3,x^4},x)") == "{2*x,3*x^2,4*x^3}"
    assert show("derivative(x^3,x,-1)") == "x^4/4"
    assert show("integral(x^2,x)") == "x^3/3" and show("integral(a*x^2,x,c)") == "a*x^3/3+c"   # RG p.223
    assert show("integral(x^2,x,0,3)") == "9" and show("integral(1/x,x,1,@e)") == "1"
    assert show("integral(abs(x^2-1),x,0,2)") == "2" and show("integral(abs(x),x,-1,2)") == "5/2"
    assert math.isclose(num("integral(@e^(-x^2),x,-1,1)"), 1.49365, rel_tol=1e-5)  # RG p.224
    assert math.isclose(num("nInt(@e^(-x^2),x,-1,1)"), 1.49365, rel_tol=1e-5)      # RG p.122
    assert show("integral(1/x^2,x,1,infinity)") == "1"
    assert show("limit(2*x+3,x,5)") == "13" and show("limit(1/x,x,0,1)") == "infinity"   # RG p.7
    assert show("limit(1/x,x,0,-1)") == "-infinity" and show("limit(1/x,x,0)") == "undef"
    assert show("limit((sin(x+h)-sin(x))/h,h,0)") == "cos(x)" and show("limit((1+1/n)^n,n,infinity)") == "@e"
    assert show("tangentLine(x^2,x,1)") == "2*x-1" and show("tangentLine((x-3)^2-4,x=3)") == "-4"   # RG p.185
    assert show("tangentLine(x^(1/3),x=0)") == "x=0" and show("tangentLine(sqrt(x^2-4),x=2)") == "undef"
    assert show("normalLine(x^2,x,1)") == "3/2-x/2" and show("normalLine((x-3)^2-4,x,3)") == "x=3"  # RG p.125
    assert show("normalLine(x^(1/3),x=0)") == "0" and show("normalLine(sqrt(abs(x)),x=0)") == "undef"
    assert math.isclose(num("arcLen(cos(x),x,0,pi)"), 3.8202, rel_tol=1e-5)        # RG p.15
    assert show("arcLen(2*x,x,0,1)") == "sqrt(5)"
    assert show("avgRC(x^2-x+2,x,3)") == "2*x+2"                                   # RG p.16: 2*(x+1)
    assert math.isclose(num("avgRC(x^2,x=1)"), 2.001, rel_tol=1e-9)
    assert show("nDerivative(abs(x),x=1)") == "1" and show("nDerivative(abs(x),x)|x=0") == "undef"   # RG p.121
    assert show("nDerivative(x^3,x=2,2)") == "12"
    assert show("sumSeq(1/n,n,1,5)") == "137/60" and show("sumSeq(k,k,4,3)") == "0"   # RG p.226
    assert show("sumSeq(k,k,4,1)") == "-5" and show("sumSeq(1/n^2,n,1,infinity)") == "pi^2/6"
    assert show("prodSeq(1/n,n,1,5)") == "1/120" and show("prodSeq(k,k,4,3)") == "1"  # RG p.225
    assert show("prodSeq(1/k,k,4,1)") == "6" and show("prodSeq({1/n,n,2},n,1,5)") == "{1/120,120,32}"


def test_fmin_fmax():                                               # RG p.72-73
    assert show("fMin(1-(x-a)^2-(x-b)^2,x)") == "x=-infinity or x=infinity"
    assert show("fMax(.5*x^3-x-2,x)") == "x=infinity"
    assert math.isclose(num("right(fMax(0.5*x^3-x-2,x)|x<=1)"), -0.816497, rel_tol=1e-5)
    assert num("right(fMin(0.5*x^3-x-2,x)|x>=1)") == 1.0
    assert show("fMin(x^2-2*x,x)") == "x=1" and show("fMin(x^2-2*x,x,2,5)") == "x=2"
    assert show("fMax(x^2-2*x,x,2,5)") == "x=5"
    c = Calculator()
    assert same(c, c.eval("right(fMax(1-(x-a)^2-(x-b)^2,x))"), c.eval("(a+b)/2"))


def test_desolve_first_order():
    c = Calculator()
    assert same(c, c.eval("right(deSolve(y'=2*y and y(0)=3,x,y))"), c.eval("3*@e^(2*x)"))
    assert same(c, c.eval("right(deSolve(y'=k*y,t,y))"), c.eval("@c1*@e^(k*t)"))     # @c1: special constant, RG p.50
    assert not same(c, c.eval("right(deSolve(y'=k*y,t,y))|c2=5"), c.eval("5*@e^(k*t)"))   # c2 is a plain variable
    assert same(c, c.eval("right(deSolve(y'=k*y,t,y))|@c3=5"), c.eval("5*@e^(k*t)"))     # the number changes
    assert same(c, c.eval("right(deSolve(y'+3*y=x and y(0)=1,x,y))"), c.eval("x/3-1/9+10/9*@e^(-3*x)"))
    assert same(c, c.eval("right(deSolve(y'=2*x and y(1)=5,x,y))"), c.eval("x^2+4"))
    assert c.eval("left(deSolve(y'=y,x,y))") == sp.Symbol("y", real=True)
    raises("deSolve(y''=y,x,y)", exc=NotEmulated)
    raises("y'+1", 910)


def test_algebra():
    c = Calculator()
    for text, expected in [
        ("expand((x+y+1)^2)", "x^2+2*x*y+2*x+y^2+2*y+1"),                           # RG p.66
        ("expand((x^2-x+y^2-y)/(x^2*y^2-x^2*y-x*y^2+x*y))", "1/(x-1)-1/x+1/(y-1)-1/y"),
        ("expand((x^3+x^2-2)/(x^2-2))", "2*x/(x^2-2)+x+1"),
        ("factor(a^3*x^2-a*x^2-a^3+a)", "a*(a-1)*(a+1)*(x-1)*(x+1)"),               # RG p.69
        ("factor(x^2-3,x)", "(x+sqrt(3))*(x-sqrt(3))"), ("cFactor(x^2+3,x)", "(x+sqrt(3)*@i)*(x-sqrt(3)*@i)"),
        ("comDenom((y^2+y)/(x+1)^2+y^2+y)", "(x^2*y^2+x^2*y+2*x*y^2+2*x*y+2*y^2+2*y)/(x^2+2*x+1)"),
        ("tCollect((cos(a))^2)", "(cos(2*a)+1)/2"), ("tCollect(sin(a)*cos(b))", "(sin(a-b)+sin(a+b))/2"),
        ("tExpand(sin(3*p))", "4*sin(p)*(cos(p))^2-sin(p)"), ("tExpand(cos(a-b))", "cos(a)*cos(b)+sin(a)*sin(b)"),
        ("propFrac((x^2+x+1)/(x+1)+(y^2+y+1)/(y+1),x)", "1/(x+1)+x+(y^2+y+1)/(y+1)"),
        ("completeSquare(2*x^2-8*x+1,x)", "2*(x-2)^2-7"),
    ]:
        assert same(c, c.eval(text), c.eval(expected)), text
    assert show("factor(x^2+1)") == "x^2+1" and show("factor(x^2-3)") == "x^2-3"
    assert show("factor(152417172689)") == "123457*1234577" and show("factor(12)") == "2^2*3"
    assert show("factor(7)") == "7" and show("factor(12)+1") == "13"
    assert show("propFrac(4/3)") == "1+1/3" and show("propFrac(-4/3)") == "-1-1/3"   # RG p.139
    assert show("getNum((x+2)/(y-3))") == "x+2" and show("getDenom(2/7)") == "7"     # RG p.86, 80
    assert show("getDenom(1/x+(y^2+y)/y^2)") == "x*y" and show("getNum(1/x+1/y)") == "x+y"
    assert show("polyCoeffs(4*x^2-3*x+2,x)") == "{4,-3,2}" and show("polyCoeffs((x-1)^2*(x+2)^3)") == "{1,4,1,-10,-4,8}"
    assert show("polyDegree(5)") == "0" and show("polyDegree((x+y^2+z^3)^2,y)") == "4"
    assert show("polyEval({1,2,3,4},2)") == "26" and show("polyEval({a,b,c},x)") == "a*x^2+b*x+c"
    assert show("polyRoots({1,2,1})") == "{-1,-1}" and show("polyRoots(y^3+1,y)") == "{-1}"
    assert show("completeSquare(x^2+2*x+3,x)") == "(x+1)^2+2" and show("completeSquare(x^2+2*x=3,x)") == "(x+1)^2=4"
    assert show("tExpand(sin(2*x))", angle="deg") == "2*sin(x)*cos(x)"               # identity holds in any unit


# ======================================================= statistics, distributions, finance
@pytest.mark.parametrize("text,expected,digits", [
    ("mean({0.2,0,1,-0.3,0.4})", 0.26, 9), ("median({0.2,0,1,-0.3,0.4})", 0.2, 9),               # RG p.112-113
    ("stDevPop({1.3,2.5,-6.4},{3,2,5})", 4.11107, 5), ("stDevSamp({1.3,2.5,-6.4},{3,2,5})", 4.33345, 5),
    ("binomPdf(5,0.25,3)", 0.087890625, 9), ("1-binomCdf(5,0.25,3)", 0.015625, 9),
    ("binomCdf(5,0.25,4,5)", 0.015625, 9), ("binomCdf(45,0.07,3)", 0.6125229128, 8),
    ("normCdf(-1000,-0.54,0,1)", 0.294598, 5), ("normCdf(90,110,100,15)", 0.4950149249, 8),
    ("normCdf(-infinity,120,100,15)", 0.9087887803, 8), ("normCdf(90,infinity,100,15)", 0.7475074625, 8),
    ("normCdf(-1.96,1.96)", 0.9500042097, 8), ("normPdf(0)", 0.3989422804, 8), ("normPdf(1,1,2)", 0.1994711402, 8),
    ("invNorm(0.9,0,1)", 1.28155, 5), ("invNorm(0.9,6.84,1.55)", 8.8264, 5), ("invNorm(0.975)", 1.959963985, 8),
    ("invt(0.025,11)", -2.20099, 5), ("invt(0.05,47)", -1.67793, 5), ("tCdf(1.55,1000,14)", 0.071724, 4),
    ("2*tCdf(-1000,-3.17,36)", 0.003108, 3), ("tPdf(0,5)", 0.3796066898, 8),
    ("poissPdf(2,3)", 0.180447044, 8), ("poissCdf(2,3)", 0.857123460, 8), ("poissCdf(2,1,3)", 0.721788177, 8),
    ("tvmFV(120,5,0,-500,12,12)", 77641.1, 5), ("tvmI(240,100000,-1000,0,12,12)", 10.5241, 5),   # RG p.195
    ("tvmN(5,0,-500,77641,12,12)", 120.0, 5), ("tvmPmt(60,4,30000,0,12,12)", -552.496, 5),        # RG p.195-196
    ("tvmPV(48,4,-500,30000,12,12)", -3426.7, 5), ("eff(5.75,12)", 5.90398, 5), ("nom(5.90398,12)", 5.75, 5),
    ("npv(10,5000,{6000,-8000,2000,-3000},{2,2,2,1})", 4769.91, 5),                              # RG p.127
    ("irr(5000,{6000,-8000,2000,-3000},{2,2,2,1})", -4.64484, 5),                                # RG p.95
    ("mirr(4.65,12,5000,{6000,-8000,2000,-3000},{2,2,2,1})", 13.41608607, 9),                    # RG p.115
    ("tvmFV(18,3,0,-200,1,1,1)", 200 * 1.03 * (1.03 ** 18 - 1) / 0.03, 11),                      # annuity due
    ("tvmPV(9,5.5,-2900,0,1,1,1)", 2900 * 1.055 * (1 - 1.055 ** -9) / 0.055, 11),
    ("tvmPmt(18,3,0,5500,1,1,1)", -5500 * 0.03 / (1.03 * (1.03 ** 18 - 1)), 11),
    ("tvmN(3,0,-200,5500,1,1,1)", math.log(1 + 5500 * 0.03 / (200 * 1.03)) / math.log(1.03), 11),
    ("npv(5.5,10000,{0,8000,0,6000})", 10000 + 8000 / 1.055 ** 2 + 6000 / 1.055 ** 4, 11),
    ("eff(6,2)", 6.09, 11), ("irr(-100,{110})", 10.0, 9),
])
def test_statistics_and_finance(text, expected, digits):
    assert math.isclose(num(text), expected, rel_tol=10.0 ** -digits * 5), text


def test_statistics_exact_and_list_forms():
    assert show("stDevPop({1,2,5,-6,3,-2})") == "sqrt(465)/6" and show("stDevSamp({1,2,5,-6,3,-2})") == "sqrt(62)/2"
    assert show("varPop({5,10,15,20,25,30})") == "875/12" and show("varSamp({1,3,5},{4,6,2})") == "68/33"   # RG p.199
    assert show("mean([1,2;3,4;5,6],[5,3;4,1;6,2])") == "[[47/15,11/3]]"
    assert calc_equal(ev("binomPdf(2,0.5)"), [0.25, 0.5, 0.25]) and calc_equal(ev("binomCdf(2,0.5)"), [0.25, 0.75, 1.0])
    assert calc_equal(ev("binomPdf(4,0.5,{0,4})"), [0.0625, 0.0625])
    assert calc_equal(ev("normCdf({-1,-2},{1,2})"), [0.6826894921, 0.9544997361], 1e-8)
    raises("binomPdf(5,1.5,2)", 260)
    raises("normCdf(0,1,0,-1)", 260)
    raises("irr(-100,{230,-132})", exc=NotEmulated)                 # two rates (10 % and 20 %)
    raises("tvmFV(10,5,0)", 930)


# ================================================================== library text forms
def test_text_forms():
    path = SAMPLES / "kreis.bas"
    newline, colon = library.to_newline_form(path), library.to_colon_form(path)
    assert newline.startswith("Define LibPub kreis(zzr,zzfl,zzu)=Func\n©kreis(r,A,u): ")
    assert newline.endswith("EndFunc") and "##" not in newline
    assert "\n" not in colon and "©" not in colon
    assert colon.startswith('Define LibPub kreis(zzr,zzfl,zzu)=Func:Local zzk,zzrr:zzk:=0:If string(zzr)="x" Then:')
    assert colon.endswith(":EndFunc")
    results = []
    for text in (newline, colon):
        calc = Calculator()
        assert calc.eval(text) is None
        results.append(calc.eval("kreis(x,50,x)"))
        assert calc.eval("getType(kreis)") == "FUNC"
    assert results[0] == results[1]
    src = library.read_source(path)
    assert src.name == "kreis" and src.meta["gruppe"] == "6" and len(src.meta["params"]) == 3
    assert src.meta["params"][0] == {"display": "r", "text": "Radius", "example": "5"}
    assert 'Return "a:b"' in library._strip_comment('Return "a:b" © c') and "©" not in library._strip_comment("x © c")


def test_load_both_forms_and_library_path():
    for form in ("newline", "colon"):
        calc = Calculator(angle="deg", calc="approx")
        names = calc.load(SAMPLES, form=form)
        assert sorted(names) == ["ableitung", "geomittel", "kreis", "quadgl", "zinseszins"]
        t = calc.table(calc.eval("zinseszins(2000,0.06,6,x)"))
        assert math.isclose(to_float(t["Kn"]), 2000 * 1.06 ** 6, rel_tol=1e-12)
        assert math.isclose(to_float(calc.eval("mathe\\kreis(1,x,x)[3,2]")), math.pi)
        assert calc.metadata["kreis"]["beispiel"] == "kreis(5,x,x)"
        with pytest.raises(CalcError):
            calc.eval("other\\kreis(1,x,x)")
    with pytest.raises(ValueError):
        Calculator().load(SAMPLES, form="tabs")


def test_python_api_helpers():
    calc = Calculator()
    calc.load(SAMPLES)
    table = calc.table(calc.eval("kreis(5,x,x)"))
    assert list(table) == ["Radius r", "Durchmesser d", "Fläche A", "Umfang u"]
    assert table["Fläche A"] == 25 * sp.pi and to_float(table["Umfang u"]) == pytest.approx(10 * math.pi)
    assert calc.string(table["Fläche A"]) == "25*π"
    with pytest.raises(ValueError):
        calc.table(calc.eval("{1,2}"))
    assert to_float(sp.Rational(1, 4)) == 0.25 and to_float(ev("2+3*@i", cplx="rect")) == 2 + 3j
    assert to_float(sp.oo) == math.inf
    for bad in (sp.Symbol("x"), "text", True, sp.nan, CalcList([sp.Integer(1)])):
        with pytest.raises(ValueError):
            to_float(bad)
    assert calc_equal(sp.Rational(1, 3), 0.3333333333333333) and not calc_equal(sp.Rational(1, 3), 0.3334, 1e-6)
    assert calc_equal(ev("{1,2.5}"), [1, 2.5]) and not calc_equal(ev("{1,2.5}"), [1, 2.5, 3])
    assert calc_equal(ev("[1,2;3,4]"), [[1, 2], [3, 4]]) and calc_equal("a", "a") and not calc_equal("a", "b")
    assert calc_equal(sp.Float(100.004), 100, 0.01, relative=False) and not calc_equal(sp.Float(100.02), 100, 0.01, relative=False)
    assert isinstance(ev("x=1"), CalcRel) and isinstance(ev("x=1 or x=2"), CalcLogic)


# =============================================================== samples: lint + vectors
def test_samples_are_lint_clean():
    assert [str(m) for m in lint_paths([SAMPLES])] == []


def test_sample_vectors_pass_in_all_configurations():
    runner = VectorRunner(SAMPLES)
    assert len(runner.configs) == 12                                # 3 mode combos x 2 orders x 2 text forms
    results = runner.run_file(SAMPLES / "samples.json")
    assert len(results) == 12
    for r in results:
        assert r.ok and r.runs == 12, (r.call, r.failures)


def test_cli(capsys):
    assert cli.main(["lint", str(SAMPLES)]) == 0
    assert "lint: OK" in capsys.readouterr().out
    assert cli.main(["vectors", str(SAMPLES / "samples.json"), "--src", str(SAMPLES)]) == 0
    assert "12 of 12 vectors passed" in capsys.readouterr().out
    assert cli.main(["eval", "kreis(5,x,x)[3,2]", "--src", str(SAMPLES)]) == 0
    assert capsys.readouterr().out.strip() == "25*pi"
    assert cli.main(["eval", "sin(30)", "--angle", "deg", "--calc", "approx"]) == 0
    assert capsys.readouterr().out.strip() == "0.5"
    assert cli.main(["eval", "foo(1)"]) == 1
    assert "not whitelisted" in capsys.readouterr().err
    assert cli.main(["forms", str(SAMPLES / "ableitung.bas"), "--form", "colon"]) == 0
    assert capsys.readouterr().out.strip() == ("Define LibPub ableitung(zzf,zzv)=Func:Local zzmo:"
                                               "zzmo:=setMode(2,1):Return derivative(zzf,zzv):EndFunc")
    assert cli.main(["whitelist"]) == 0
    assert "| derivative |" in capsys.readouterr().out
