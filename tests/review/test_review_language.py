"""Independent review of the emulator's LANGUAGE CORE (lexer, parser, evaluator, linter).

Every expected value follows the documented behaviour of the device, never emulator output:

* RG  = the device's reference guide (English, current edition), printed page numbers;
* PE  = the program editor guide (English);
* SS  = the desktop software guide (English), "Naming Variables" p.110-111;
* CONV = the project's CONVENTIONS.md for the linter rules.

Tests that fail describe a deviation of the emulator/linter from that documentation; they are
the regression tests for the fix.  The file is self-contained (it embeds the five sample
sources of tests/samples in their CONVENTIONS.md form).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pytest
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from emulator import (Calculator, NotEmulated, CalcError, CalcList, CalcMatrix, CalcSyntaxError,  # noqa: E402
                        calc_equal)
from emulator.library import read_source  # noqa: E402
from emulator.linter import lint_source  # noqa: E402

NEG = "−"          # the calculator's negation sign in result strings (Lua API guide p.36)


# ----------------------------------------------------------------------------- helpers
def ev(text: str, **modes):
    """Evaluate entry-line text in a fresh document."""
    return Calculator(**modes).eval(text)


def session(*lines: str, **modes):
    """Run several entry lines in one document; returns (calculator, last result)."""
    calc = Calculator(**modes)
    result = None
    for line in lines:
        result = calc.eval(line)
    return calc, result


def last(*lines: str, **modes):
    return session(*lines, **modes)[1]


def same(got, expected) -> bool:
    """Compare an emulator value with a Python value (bool, str, number, list) or emulator value."""
    if isinstance(expected, bool):
        return got is expected
    if isinstance(expected, str):
        return isinstance(got, str) and got == expected
    if isinstance(expected, (list, tuple)):
        return isinstance(got, CalcList) and len(got) == len(expected) and all(
            same(g, e) for g, e in zip(got.items, expected))
    if isinstance(expected, CalcList):
        return same(got, expected.items)
    if isinstance(expected, CalcMatrix):
        return isinstance(got, CalcMatrix) and len(got.rows) == len(expected.rows) and all(
            same(CalcList(g), list(e)) for g, e in zip(got.rows, expected.rows))
    if isinstance(got, (bool, str)) or not isinstance(got, sp.Basic):
        return False
    exp = sp.sympify(expected)
    if got == exp:
        return True
    try:
        return sp.simplify(got - exp) == 0
    except (TypeError, ValueError):
        return False


def raises(text: str, code=None, exc=CalcError, **modes):
    with pytest.raises(exc) as info:
        ev(text, **modes)
    if code is not None:
        assert info.value.code == code, info.value
    return info.value


def squash(line: str) -> str:
    """Disp output without spaces and with ASCII minus (the separator width is cosmetic)."""
    return "".join(line.split()).replace(NEG, "-")


# =============================================================================
# 1. EOS hierarchy (RG p.257-258)
# =============================================================================
R = sp.Rational

EOS_CASES = [
    # --- level 5/6: exponentiation before negation (RG p.258: "-9^2 = -81", "(-9)^2 ... 81")
    ("-9^2", -81), ("(-9)^2", 81), ("-2^2", -4), ("1-2^2", -3), ("2*-3^2", -18),
    ("2^-1", R(1, 2)), ("-2^-2", R(-1, 4)), ("2*-3", -6), ("2--3", 5), ("-2*3", -6), ("-2+3", 1),
    # --- level 5: ^ is evaluated from right to left (RG p.258: 2^3^2 = 512, (2^3)^2 = 64)
    ("2^3^2", 512), ("(2^3)^2", 64), ("2^2^3", 256),
    # --- level 4: post operators before ^ and negation (RG p.258: 4^3! = 4096)
    ("4^3!", 4096), ("-3!", -6), ("2*3!", 12), ("50%*2", 1), ("2*50%", 1), ("2^3!", 64),
    ("{4,5,6}[2]^2", 25), ("-{4,5,6}[2]", -5), ("2^{1,2,3}[3]", 8),
    # --- level 3: function calls before post operators
    ("sqrt(16)!", 24),
    # --- level 8/9: * / before + -, both left to right
    ("2+3*4", 14), ("(2+3)*4", 20), ("2*3+4", 10), ("8/4/2", 1), ("8-4-2", 2), ("8/4*2", 4), ("2-3+4", 3),
    # --- level 7: & before the relations (and before * and +)
    ('"a"&"b"&"c"', "abc"), ('"a"&"b"="ab"', True),
    # --- level 10: relations after arithmetic
    ("1+2=3", True), ("2*3=6", True), ("1+1=3", False), ("1+2<4", True), ("3>2+2", False), ("2^2>=4", True),
    ("2/=3", True), ("2<=1", False),
    # --- level 11: not after the relations, before and
    ("not 1=2", True), ("not 1>2 and false", False), ("not (1>2 and false)", True),
    # --- level 12/13: and before or
    ("true or true and false", True), ("(true or true) and false", False), ("false and true or true", True),
    # --- level 14: xor / nor / nand after or (and therefore after and)
    ("true xor true and false", True), ("true or true xor true", False), ("false nor false or true", False),
    ("true nand true and false", True), ("5>3 xor 3>5", True), ("true xor true", False),
    # --- level 15/16: => after xor, <=> after =>
    ("false => false xor true", True), ("true => false", False), ("false <=> false => true", False),
    ("true <=> true", True),
    # --- level 17: the constraint operator after everything except store
    ("x+1|x=3", 4), ("x^2|x=-3", 9), ("-x^2|x=3", -9), ("2*x|x=3+1", 8), ("x=1 or x=2|x=2", True),
    ("x<3 or x>5|x=4", False), ("not x|x=false", True), ("x+y|x=1 and y=2", 3),
]


@pytest.mark.parametrize("text,expected", EOS_CASES, ids=[c[0] for c in EOS_CASES])
def test_eos_precedence_table(text, expected):
    """RG p.257 (table of the 18 levels) and p.258 (worked examples for ^, negation, post operators)."""
    assert same(ev(text), expected), ev(text)


@pytest.mark.parametrize("lines,expected", [
    (("x+1|x=3→w", "w"), 4),          # store (18) after the constraint operator (17)
    (("1=1→w", "w"), True),           # store after the relations
    (("2+3→w", "w*2"), 10),
    (("w:=1+1=2", "w"), True),        # := takes the whole right-hand expression
    (("w:=x+1|x=2", "w"), 3),
    (("x^2+1|x=3=:w", "w"), 10),      # =: is the typed form of the store arrow (RG p.235)
])
def test_eos_store_is_lowest(lines, expected):
    """RG p.257: Store is level 18, below the constraint operator (level 17)."""
    assert same(last(*lines), expected)


@pytest.mark.parametrize("angle", ["rad", "deg", "grad"])
def test_eos_degree_post_operator_binds_first(angle):
    """RG p.230: 'In Degree, Gradian or Radian angle mode: cos(45°) = √2/2' - ° is a level-4 post operator."""
    assert same(ev("cos(45°)", angle=angle), sp.sqrt(2) / 2)
    assert same(ev("sin(30@d)", angle=angle), R(1, 2))          # @d is the typed form of ° (RG p.230)


def test_eos_degree_operator_in_radian_mode():
    """RG p.230: in Radian mode ° multiplies by π/180; as a post operator it binds before * and negation."""
    assert same(ev("2*30°"), sp.pi / 3)
    assert same(ev("-30°"), -sp.pi / 6)


def test_eos_missing_parenthesis_message():
    """RG p.258: '(1+2)/(3+4 will display the error message "Missing )"' (error 690, RG p.266)."""
    raises("(1+2)/(3+4", 690, CalcSyntaxError)


def test_eos_function_call_instead_of_implied_multiplication():
    """RG p.258: 'a(b+c) is the function a evaluated by b+c', not a·(b+c)."""
    calc, result = session("Define a(t)=t^2", "a(b+c)")
    assert same(result, calc.eval("(b+c)^2"))
    assert same(calc.eval("a(2+3)"), 25)


def test_invalid_implied_multiply_x_paren():
    """RG p.265 error 440: 'x(x+1) is invalid; whereas, x*(x+1) is the correct syntax'."""
    with pytest.raises(CalcError):
        ev("x(x+1)")
    assert same(ev("x*(x+1)|x=2"), 6)


@pytest.mark.parametrize("text", ["2x", "2(3)", "(1)(2)", "x y", "3x^2", "sin(x)cos(x)", "2pi"])
def test_implicit_multiplication_is_rejected(text):
    """tools/emulator/README.md: implied multiplication of any kind is a syntax error in strict mode (device error 440, RG p.265)."""
    raises(text, 440, CalcSyntaxError)


# =============================================================================
# 2. Lexer: ASCII shortcuts = Unicode characters, numbers, strings, names
# =============================================================================
@pytest.mark.parametrize("ascii_text,unicode_text", [
    ("2<=3", "2≤3"), ("2>=3", "2≥3"), ("2/=3", "2≠3"), ("pi", "π"), ("infinity", "∞"), ("sqrt(16)", "√(16)"),
    ("true=>false", "true⇒false"), ("true<=>false", "true⇔false"), ("30@d", "30°"), ("theta+1", "θ+1"),
    ("[1,2;3,4]@t", "[1,2;3,4]ᵀ"), ("-3", "−3"), ("2*3", "2·3"),
])
def test_ascii_shortcuts_equal_unicode_characters(ascii_text, unicode_text):
    """RG p.255-256 'Shortcuts for Entering Math Expressions': both spellings are the same input."""
    a, b = ev(ascii_text), ev(unicode_text)
    assert a == b or same(a, b)


def test_store_arrow_and_its_shortcut_are_identical():
    """RG p.235: 'You can insert this operator from the keyboard by typing =: ... pi/4 =: myvar'."""
    assert same(last("pi/4 =: myvar", "myvar"), sp.pi / 4)
    assert same(last("pi/4→myvar", "myvar"), sp.pi / 4)


def test_plain_letters_e_and_i_are_variables():
    """RG p.256: the constants are entered as @e and @i; plain letters are ordinary variable names
    (SS p.111 example table: 'a, b, c, d - Yes')."""
    assert same(last("e:=3", "e+1"), 4)
    assert same(last("i:=2", "i^2"), 4)
    assert same(ev("@i^2", cplx="rect"), -1)
    assert same(ev("ln(@e)"), 1)


@pytest.mark.parametrize("text,expected", [
    ("23000.", 23000.0),                     # RG p.228 example 1
    ("2300000000.+4.1@E15", 4.1000023e15),   # RG p.228 example 2 (shown as 4.1E15)
    ("2.3@E4", 23000.0),                     # RG p.228 note: 'type 2.3@E4 to enter 2.3E4'
    ("2.5@E-3", 0.0025),
])
def test_scientific_notation(text, expected):
    """RG p.228: mantissaEexponent is mantissa × 10^exponent; typed as @E; the result is a decimal."""
    got = ev(text)
    assert isinstance(got, sp.Float) and calc_equal(got, expected, 1e-12)


def test_power_of_ten_stays_exact():
    """RG p.228 hint: 'to enter a power of 10 without causing a decimal value result, use 10^integer' (3·10^4 = 30000)."""
    got = ev("3*10^4")
    assert isinstance(got, sp.Integer) and got == 30000


def test_plain_letter_E_is_not_scientific_notation():
    """RG p.228: the E of scientific notation is a special character (@E); a plain letter is a variable name."""
    with pytest.raises(CalcError):
        ev("1E3")


def test_decimal_point_forces_decimal_result():
    """SS p.82-83: 'including a decimal in the expression (for example, 43. instead of 43)' forces a decimal."""
    assert isinstance(ev("7/2"), sp.Rational) and same(ev("7/2"), R(7, 2))
    assert isinstance(ev("7./2"), sp.Float) and calc_equal(ev("7./2"), 3.5)
    assert isinstance(ev("2."), sp.Float)


def test_string_literals_and_concatenation():
    """RG p.235 ('"Hello"→str1' gives "Hello") and RG p.53 (dim("Hello "&"there") = 11)."""
    assert last('"Hello"→str1', "str1") == "Hello"
    assert same(ev('dim("Hello "&"there")'), 11)
    assert same(ev('dim("Hello")'), 5)


def test_unclosed_string_is_error_700():
    """RG p.266: error 700 'Missing "'."""
    raises('"abc', 700, CalcSyntaxError)


def test_comment_and_colon_inside_string_are_text():
    """RG p.236: © starts a comment - but not inside a string literal; ':' inside a string is no separator."""
    assert ev('"a©b:c"') == "a©b:c"


def test_names_are_case_insensitive():
    """SS p.110: 'The names AB22, Ab22, aB22, and ab22 all refer to the same variable.'"""
    assert same(last("AB22:=5", "ab22+aB22+Ab22"), 15)
    assert same(last("Define Quad(X)=X^2", "QUAD(3)+quad(1)"), 10)
    assert same(ev("SQRT(16)+Sqrt(9)"), 7)


def test_keywords_are_case_insensitive():
    """The guides print 'Define/Func/If' with capitals; names are case-insensitive (SS p.110)."""
    calc, _ = session("define ff(q)=func\nlocal r\nif q>1 then\nr:=1\nelseif q>0 then\nr:=2\nelse\nr:=3\nendif\n"
                      "return r\nendfunc")
    assert [int(calc.eval(t)) for t in ("FF(2)", "ff(0.5)", "Ff(-1)")] == [1, 2, 3]


def test_name_must_not_start_with_digit():
    """SS p.110: 'You cannot use a digit as the first character' (example '3rdTotal - No')."""
    with pytest.raises(CalcError):
        ev("3rdTotal:=1")


def test_name_must_not_contain_space():
    """SS p.110: 'Do not use spaces.'"""
    with pytest.raises(CalcError):
        ev("my var:=1")


@pytest.mark.parametrize("name", ["tan", "min", "sin", "pi", "true", "solve"])
def test_reserved_names_cannot_be_assigned(name):
    """SS p.111: 'You cannot use a preassigned variable, function, or command name, such as Ans, min, or tan';
    RG p.267 error 870 'Reserved name or system variable'."""
    raises(f"{name}:=3", 870)


def test_ans_cannot_be_assigned():
    """SS p.111: Ans is a preassigned system variable (example table: 'Log, Ans - No')."""
    raises("ans:=3", 870)


@pytest.mark.parametrize("name", ["temp", "tempsum", "step", "result", "answer", "counter", "start", "end", "name",
                                  "myvar", "lst5", "matg", "str1", "funcstr", "r", "z", "nn", "sum_of_recip"])
def test_variable_names_used_in_guide_examples_are_accepted(name):
    """Names that the Reference Guide itself uses in listings (p.64, 74, 150-152, 181, 202, 235) must be valid."""
    assert same(last(f"{name}:=7", name), 7)


def test_underscore_suffix_is_a_complex_variable_name():
    """RG p.232 / SS p.110: 'use an underscore as the last character' for a complex variable - a valid name."""
    assert same(last("z_:=3", "z_+1"), 4)


# =============================================================================
# 3. Define forms, separators, comments
# =============================================================================
def test_define_expression_function_example():
    """RG p.47: Define g(x,y)=2·x−3·y; g(1,2) = −4; '1→a: 2→b: g(a,b)' = −4."""
    calc, _ = session("Define g(x,y)=2*x-3*y")
    assert same(calc.eval("g(1,2)"), -4)
    assert same(calc.eval("1→a: 2→b: g(a,b)"), -4)


def test_define_with_when_example():
    """RG p.47: Define h(x)=when(x<2,2·x−3,−2·x+3); h(−3) = −9; h(4) = −5."""
    calc, _ = session("Define h(x)=when(x<2,2*x-3,-2*x+3)")
    assert same(calc.eval("h(-3)"), -9) and same(calc.eval("h(4)"), -5)


def test_define_func_block_example():
    """RG p.47: Define g(x,y)=Func / If x>y Then / Return x / Else / Return y / EndIf / EndFunc; g(3,−7) = 3."""
    assert same(last("Define g(x,y)=Func\nIf x>y Then\nReturn x\nElse\nReturn y\nEndIf\nEndFunc", "g(3,-7)"), 3)


def test_define_prgm_block_example():
    """RG p.48: the program g(x,y) displays '3 greater than −7' for g(3,−7)."""
    calc, result = session('Define g(x,y)=Prgm\nIf x>y Then\nDisp x," greater than ",y\nElse\n'
                           'Disp x," not greater than ",y\nEndIf\nEndPrgm', "g(3,-7)")
    assert result is None                                   # a program returns no value ("Done")
    assert [squash(s) for s in calc.output] == ["3greaterthan-7"]


def test_define_func_keyword_on_the_following_line():
    """RG p.152 (Return example): 'Define factorial(nn)=' with 'Func' on the next line; factorial(3) = 6."""
    assert same(last("Define factorial(nn)=\nFunc\nLocal answer,counter\n1→answer\nFor counter,1,nn\n"
                     "answer*counter→answer\nEndFor\nReturn answer\nEndFunc", "factorial(3)"), 6)


def test_define_colon_joined_one_line_form():
    """RG p.78 (Func): 'Block can be a single statement, a series of statements separated with the ":"
    character, or a series of statements on separate lines.'"""
    one = last("Define f(x)=Func:Local a:a:=x+1:If a>3 Then:Return a:Else:Return 0-a:EndIf:EndFunc", "{f(5),f(1)}")
    many = last("Define f(x)=Func\nLocal a\na:=x+1\nIf a>3 Then\nReturn a\nElse\nReturn 0-a\nEndIf\nEndFunc",
                "{f(5),f(1)}")
    assert same(one, [6, -2]) and same(many, [6, -2])


def test_define_libpub_and_libpriv_operate_like_define():
    """RG p.48: Define LibPriv / Define LibPub 'operate the same as Define'."""
    assert same(last("Define LibPub pubf(x)=Func\n©pubf(x): help text\nReturn x+1\nEndFunc", "pubf(1)"), 2)
    assert same(last("Define LibPriv privf(x)=x*2", "privf(4)"), 8)
    assert same(last("Define LibPub v=6", "v"), 6)


def test_store_and_assign_define_functions():
    """RG p.47 note ('equivalent to executing expression → Function(Param1,Param2)'), p.235 (2·cos(x)→y1(x))
    and p.236 (y1(x):=2·cos(x))."""
    assert same(last("2*cos(x)→y1(x)", "y1(0)"), 2)
    assert same(last("y1(x):=2*cos(x)", "y1(pi)"), -2)
    assert same(last("Define cube(x)=x^3", "cube(2)"), 8)


def test_define_variable_form():
    """RG p.47: 'Define Var = Expression' defines the variable Var."""
    assert same(last("Define v=5", "v+1"), 6)


@pytest.mark.parametrize("text", ["Define sin(x)=x", "Define ans(x)=x", "Define solve(x)=x"])
def test_define_rejects_builtin_and_system_names(text):
    """RG p.47: 'Var and Function cannot be the name of a system variable or built-in function or command.'"""
    with pytest.raises(CalcError):
        ev(text)


def test_function_argument_count_is_checked():
    """RG p.267: errors 930 'Too few arguments' / 940 'Too many arguments'."""
    calc, _ = session("Define f(x)=x^2")
    for text, code in (("f()", 930), ("f(1,2)", 940)):
        with pytest.raises(CalcError) as info:
            calc.eval(text)
        assert info.value.code == code


def test_multiple_statements_on_the_entry_line():
    """SS p.89: 'separate them with a colon (":"). Only the result of the last expression is shown.'"""
    assert same(ev("1:2:3"), 3)
    assert same(ev("a:=2:b:=3:a*b"), 6)


def test_comment_example():
    """RG p.236: the function with '© Declare variables' and 'For i,1,n,1 ©Loop n times'; g(3) = 14."""
    assert same(last("Define g(n)=Func\n© Declare variables\nLocal i,result\nresult:=0\n"
                     "For i,1,n,1 ©Loop n times\nresult:=result+i^2\nEndFor\nReturn result\nEndFunc", "g(3)"), 14)


def test_comment_runs_to_the_end_of_the_line():
    """RG p.236: 'Everything to the right of ©, to the end of the line, is the comment' - in a one-line
    text it therefore swallows the remaining statements including EndFunc."""
    with pytest.raises(CalcSyntaxError):
        ev("Define f()=Func:©help:Return 1:EndFunc")


@pytest.mark.parametrize("text,code", [
    ("Define f(x)=Func:Return x", 730),                              # EndFunc missing
    ("Define f(x)=Func:Return x:EndPrgm", 730),                      # wrong end keyword
    ("Define f(x)=Func:If x>0 Then:Return 1:EndFunc", 730),          # EndIf missing
    ("Define f(x)=Func:For i,1,3:EndWhile:EndFunc", 730),
])
def test_block_structure_errors(text, code):
    """RG p.266: error 730 'Missing start or end of block syntax'."""
    raises(text, code, CalcSyntaxError)


# =============================================================================
# 4. Local, assignment, element assignment
# =============================================================================
def test_local_is_invalid_outside_function_or_program():
    """RG p.265 error 550: 'Local cannot be used unless it is in a function or program.'"""
    raises("Local zz", 550)


def test_local_read_before_assignment_is_an_error():
    """PE p.17: 'An Undefined variable error message is displayed when you evaluate a user-defined function
    ... that references a local variable that is not initialized.'"""
    calc, _ = session("Define f()=Func:Local a:Return a+1:EndFunc")
    with pytest.raises(CalcError):
        calc.eval("f()")


def test_local_variables_are_deleted_when_the_function_finishes():
    """RG p.106: locals 'exist only during evaluation of a function and are deleted when the function
    finishes execution'; they 'do not disturb any existing global variable values'."""
    calc, _ = session("zq:=7", "Define f()=Func:Local zq,zr:zq:=1:zr:=2:Return zq+zr:EndFunc")
    assert same(calc.eval("f()"), 3)
    assert same(calc.eval("zq"), 7)
    assert calc.eval("getType(zr)") == "NONE"


def test_callee_cannot_see_the_callers_locals():
    """PE p.20: 'A subroutine cannot access local variables declared in the calling program.'"""
    calc, _ = session("Define inner()=Func:Return yq:EndFunc",
                      "Define outer()=Func:Local yq:yq:=3:Return inner():EndFunc")
    assert not same(calc.eval("outer()"), 3)


def test_parameters_are_local_variables_and_may_be_assigned():
    """PE p.18: 'Arguments used to pass values to a function are treated as local variables automatically.'"""
    calc, _ = session("n:=10", "Define f(n)=Func:n:=n+1:Return n:EndFunc")
    assert same(calc.eval("f(2)"), 3) and same(calc.eval("n"), 10)


def test_store_examples():
    """RG p.235: π/4→myvar; {1,2,3,4}→lst5; [1,2,3;4,5,6]→matg; "Hello"→str1."""
    calc, _ = session("pi/4→myvar", "{1,2,3,4}→lst5", "[1,2,3;4,5,6]→matg", '"Hello"→str1')
    assert same(calc.eval("myvar"), sp.pi / 4)
    assert same(calc.eval("lst5"), [1, 2, 3, 4])
    assert same(calc.eval("matg[2,3]"), 6) and same(calc.eval("dim(matg)"), [2, 3])
    assert calc.eval("str1") == "Hello"


def test_assign_examples():
    """RG p.236: myvar:=π/4; lst5:={1,2,3,4}; matg:=[1,2,3;4,5,6]; str1:="Hello"."""
    calc, _ = session("myvar:=pi/4", "lst5:={1,2,3,4}", "matg:=[1,2,3;4,5,6]", 'str1:="Hello"')
    assert same(calc.eval("myvar"), sp.pi / 4) and same(calc.eval("lst5[4]"), 4)
    assert same(calc.eval("matg[1,3]"), 3) and calc.eval("str1") == "Hello"


def test_circular_definition_error():
    """RG p.264 error 190: 'a+1->a, where a is an undefined variable, will cause this error.'"""
    raises("a+1→a", 190)
    raises("a:=a+1", 190)


def test_circular_definition_in_for_start_value():
    """PE p.20: 'For i,i,10,1 ... Causes a Circular definition error message if ... i does not have a value.'"""
    with pytest.raises(CalcError):
        ev("For i,i,10,1:Disp i:EndFor")


def test_list_element_assignment_and_append():
    """Documented list append: with {12,7,2}, 'mylist[4]:=17 results in mylist = {12,7,2,17}'."""
    calc, _ = session("mylist:={12,7,2}", "mylist[4]:=17", "mylist[1]:=0")
    assert same(calc.eval("mylist"), [0, 7, 2, 17])


@pytest.mark.parametrize("text", ["l1:={1,2,3,4}:l1[5]", "l1:={1,2,3,4}:l1[0]", "m:=[1,2;3,4]:m[3,1]",
                                  "m:=[1,2;3,4]:m[1,3]", "l1:={1,2}:l1[4]:=1"])
def test_dimension_errors(text):
    """RG p.264 error 230: 'L1[5] is a dimension error because L1 only contains four elements.'"""
    raises(text, 230)


def test_too_many_subscripts():
    """RG p.267 error 950 'Too many subscripts'."""
    with pytest.raises(CalcError) as info:
        ev("{1,2,3}[1,2]")
    assert info.value.code == 950


# =============================================================================
# 5. Lists and matrices
# =============================================================================
def test_matrix_literal_forms_are_equivalent():
    """WHITELIST.md: '[[a,b][c,d]]' and '[a,b;c,d]' are the same matrix; a row vector is [a,b,c]."""
    assert ev("[[1,2][3,4]]") == ev("[1,2;3,4]")
    assert same(ev("dim([1,2,3])"), [1, 3])
    assert same(ev("dim([1;2;3])"), [3, 1])


def test_matrix_subscripts():
    """RG p.88 (getVarInfo example): vs[1] returns the first row as a matrix, vs[2,1] an element."""
    calc, _ = session("m:=[1,2;3,4]")
    assert same(calc.eval("m[2,1]"), 3)
    row = calc.eval("m[2]")
    assert isinstance(row, CalcMatrix) and same(calc.eval("dim(m[2])"), [1, 2])


@pytest.mark.parametrize("text,code", [("{1,2", 720), ("[1,2", 710), ("[[1,2][3,4]", 710), ("sin(1", 690)])
def test_missing_closing_delimiters(text, code):
    """RG p.266: errors 690 'Missing )', 710 'Missing ]', 720 'Missing }'."""
    raises(text, code, CalcSyntaxError)


@pytest.mark.parametrize("text", ["{{1},2}", "{1,[1,2]}", "[1,{1};2,3]", "[1,2;3]"])
def test_invalid_list_or_matrix(text):
    """RG p.88: 'the current version of the software does not support a generalized matrix structure
    where an element of a matrix can be either a matrix or a list' (error 510 Invalid list or matrix)."""
    raises(text, 510)


def test_matrix_rows_must_not_be_comma_separated_brackets():
    """Only [[a,b][c,d]] and [a,b;c,d] are Basic matrix syntax; '[[1,2],[3,4]]' is not."""
    with pytest.raises(CalcError):
        ev("[[1,2],[3,4]]")


def test_list_arithmetic_is_element_wise_and_checks_dimensions():
    """RG p.211: lists are added element by element; RG p.264 error 240 Dimension mismatch."""
    assert same(ev("{1,2}+{3,4}"), [4, 6]) and same(ev("{1,2}*2"), [2, 4])
    raises("{1,2}+{3}", 240)


def test_strings_are_allowed_as_matrix_elements():
    """RG p.87-88: the getVarInfo() result is a matrix that contains strings (a "NUM" "[]" 0)."""
    m = ev('["A",1;"B",x]')
    assert isinstance(m, CalcMatrix) and m.rows[0][0] == "A" and m.rows[1][0] == "B"


# =============================================================================
# 6. If / For / While / Loop / Exit / Cycle / Return
# =============================================================================
def test_if_then_example():
    """RG p.89: Define g(x)=Func / If x<0 Then / Return x² / EndIf / EndFunc; g(−2) = 4."""
    assert same(last("Define g(x)=Func\nIf x<0 Then\nReturn x^2\nEndIf\nEndFunc", "g(-2)"), 4)


def test_if_then_else_example():
    """RG p.89: If x<0 Then Return −x Else Return x; g(12) = 12 and g(−12) = 12."""
    calc, _ = session("Define g(x)=Func\nIf x<0 Then\nReturn -x\nElse\nReturn x\nEndIf\nEndFunc")
    assert same(calc.eval("g(12)"), 12) and same(calc.eval("g(-12)"), 12)


def test_if_elseif_example():
    """RG p.90: the four-branch ElseIf example; g(−4) = 4 and g(10) = 3."""
    calc, _ = session("Define g(x)=Func\nIf x≤-5 Then\nReturn 5\nElseIf x>-5 and x<0 Then\nReturn -x\n"
                      "ElseIf x≥0 and x≠10 Then\nReturn x\nElseIf x=10 Then\nReturn 3\nEndIf\nEndFunc")
    assert same(calc.eval("g(-4)"), 4) and same(calc.eval("g(10)"), 3)
    assert same(calc.eval("g(-7)"), 5) and same(calc.eval("g(2)"), 2)


def test_if_single_statement_form():
    """RG p.89: 'If BooleanExpr / Statement' - only the next statement is conditional (used on p.43, 106, 181)."""
    calc, _ = session("Define f(x)=Func\nLocal r\nr:=0\nIf x>0\nr:=1\nr:=r+10\nReturn r\nEndFunc")
    assert same(calc.eval("f(1)"), 11) and same(calc.eval("f(-1)"), 10)


def test_if_condition_must_resolve_to_true_or_false():
    """RG p.263 error 20: 'the test If a<b will cause this error if either a or b is undefined'."""
    calc, _ = session("Define f(a,b)=Func:If a<b Then:Return 1:EndIf:Return 0:EndFunc")
    assert same(calc.eval("f(1,2)"), 1)
    with pytest.raises(CalcError) as info:
        calc.eval("f(p,q)")
    assert info.value.code == 20


def test_while_condition_must_resolve_to_true_or_false():
    """RG p.263 error 20 applies to every test, also While."""
    calc, _ = session("Define f(a)=Func:While a<3:a:=a+1:EndWhile:Return a:EndFunc")
    assert same(calc.eval("f(0)"), 3)
    with pytest.raises(CalcError) as info:
        calc.eval("f(q)")
    assert info.value.code == 20


def test_if_without_then_and_without_statement_is_an_error():
    """RG p.266 error 740 'Missing Then in the If..EndIf block'."""
    with pytest.raises(CalcError):
        ev("Define f(x)=Func:If x>0 Return 1:EndIf:EndFunc")


def test_for_example_and_implicit_result():
    """RG p.74: the function g() without Return (tempsum+i→tempsum for i = 1..100 step 'step') gives 5050."""
    assert same(last("Define g()=Func\nLocal tempsum,step,i\n0→tempsum\n1→step\nFor i,1,100,step\n"
                     "tempsum+i→tempsum\nEndFor\nEndFunc", "g()"), 5050)


def test_for_counter_after_the_loop():
    """PE p.24: 'For i,0,5,1 / Disp i / EndFor / Disp i' - 'Displays 0, 1, 2, 3, 4, and 5' then 'Displays 6'."""
    calc, _ = session("Define p()=Prgm\nFor i,0,5,1\nDisp i\nEndFor\nDisp i\nEndPrgm", "p()")
    assert [squash(s) for s in calc.output] == ["0", "1", "2", "3", "4", "5", "6"]


def test_for_negative_step():
    """RG p.74: 'Step can be positive or negative'; PE p.24: 'end ... less than begin, provided you also set
    increment to a negative value'."""
    calc, _ = session("Define f()=Func:Local i,s:s:=0:For i,10,1,-3:s:=s+i:EndFor:Return {s,i}:EndFunc")
    assert same(calc.eval("f()"), [10 + 7 + 4 + 1, -2])


def test_for_zero_iterations():
    """PE p.23: 'The loop exits when variable exceeds end' - with begin > end the block never runs."""
    calc, _ = session("Define f()=Func:Local i,s:s:=0:For i,5,1:s:=s+1:EndFor:Return {s,i}:EndFunc")
    assert same(calc.eval("f()"), [0, 5])


def test_for_default_step_is_one_and_fractional_steps_work():
    """RG p.74: 'The default value is 1.'"""
    calc, _ = session("Define f()=Func:Local i,s:s:=0:For i,1,4:s:=s+i:EndFor:Return s:EndFunc",
                      "Define g()=Func:Local i,c:c:=0:For i,0,1,0.1:c:=c+1:EndFor:Return c:EndFunc")
    assert same(calc.eval("f()"), 10)
    assert same(calc.eval("g()"), 11)          # 0, 0.1, ..., 1.0 in the calculator's decimal arithmetic


def test_for_counter_in_a_function_must_be_local():
    """RG p.106: 'Local variables must be used for For loops ... since modifications on global variables are
    not allowed in a function.'"""
    calc, _ = session("Define f()=Func:For gi,1,3:EndFor:Return 1:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f()")
    assert info.value.code == 450


def test_while_example():
    """RG p.202: sum_of_recip(n) with While i≤n; sum_of_recip(3) = 11/6."""
    assert same(last("Define sum_of_recip(n)=Func\nLocal i,tempsum\n1→i\n0→tempsum\nWhile i≤n\n"
                     "tempsum+1/i→tempsum\ni+1→i\nEndWhile\nReturn tempsum\nEndFunc", "sum_of_recip(3)"), R(11, 6))


def test_exit_example():
    """RG p.64: the For loop is left with Exit when temp>20; g() = 21."""
    assert same(last("Define g()=Func\nLocal temp,i\n0→temp\nFor i,1,100,1\ntemp+i→temp\nIf temp>20 Then\n"
                     "Exit\nEndIf\nEndFor\nEndFunc", "g()"), 21)


def test_cycle_example():
    """RG p.42-43: 'sums the integers from 1 to 100 skipping 50' with 'If i=50 / Cycle'; g() = 5000."""
    assert same(last("Define g()=Func\nLocal temp,i\n0→temp\nFor i,1,100,1\nIf i=50\nCycle\ntemp+i→temp\n"
                     "EndFor\nReturn temp\nEndFunc", "g()"), 5000)


def test_loop_with_exit():
    """RG p.110: Loop...EndLoop is 'executed endlessly, unless a Goto or Exit instruction is executed'."""
    assert same(last("Define f()=Func:Local s:s:=0:Loop:s:=s+1:If s>4 Then:Exit:EndIf:EndLoop:Return s:EndFunc",
                     "f()"), 5)


def test_exit_leaves_only_the_innermost_loop():
    """RG p.64: 'Exits the current For, While, or Loop block.'"""
    assert same(last("Define f()=Func:Local i,j,s:s:=0:For i,1,3:For j,1,3:If j=2 Then:Exit:EndIf:s:=s+1:"
                     "EndFor:EndFor:Return s:EndFunc", "f()"), 3)


@pytest.mark.parametrize("cmd", ["Exit", "Cycle"])
def test_exit_and_cycle_outside_loops(cmd):
    """RG p.64 / p.42: not allowed outside the three looping structures (error 560, RG p.266)."""
    calc, _ = session(f"Define f()=Func:{cmd}:Return 1:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f()")
    assert info.value.code == 560


def test_return_example():
    """RG p.152: factorial(nn) with 'Return answer'; factorial(3) = 6."""
    assert same(last("Define factorial(nn)=Func\nLocal answer,counter\n1→answer\nFor counter,1,nn\n"
                     "answer*counter→answer\nEndFor\nReturn answer\nEndFunc", "factorial(3)"), 6)


def test_return_stops_the_function_immediately():
    """PE p.8: 'Function execution continues until it reaches a Return command.'"""
    assert same(last("Define f()=Func:Return 1:Return 2:EndFunc", "f()"), 1)


def test_function_without_a_value_is_error_10():
    """RG p.263 error 10: 'A function did not return a value'."""
    calc, _ = session("Define f(x)=Func:If x>0 Then:Return 1:EndIf:EndFunc")
    assert same(calc.eval("f(1)"), 1)
    with pytest.raises(CalcError) as info:
        calc.eval("f(-1)")
    assert info.value.code == 10


def test_return_without_argument_exits_a_program():
    """RG p.152 note: 'Use Return without an argument within a Prgm...EndPrgm block to exit a program.'"""
    calc, _ = session('Define p()=Prgm:Disp "a":Return:Disp "b":EndPrgm', "p()")
    assert calc.output == ["a"]


def test_recursion_through_when_example():
    """RG p.202: when(n>0,n·factoral(n−1),1)→factoral(n); factoral(3) = 6."""
    assert same(last("when(n>0,n*factoral(n-1),1)→factoral(n)", "factoral(3)"), 6)


# =============================================================================
# 7. Try / ClrErr / PassErr / Stop
# =============================================================================
TRY_PROG = ('Define prog1()=Prgm\nTry\nz:=z+1\nDisp "z incremented."\nElse\nDisp "Sorry, z undefined."\n'
            'EndTry\nEndPrgm')


def test_try_example():
    """RG p.192: 'z:=1:prog1()' displays 'z incremented.'; 'DelVar z:prog1()' displays 'Sorry, z undefined.'"""
    calc, _ = session(TRY_PROG, "z:=1:prog1()")
    assert calc.output == ["z incremented."] and same(calc.eval("z"), 2)
    calc, _ = session(TRY_PROG, "z:=1", "DelVar z:prog1()")
    assert calc.output == ["Sorry, z undefined."]


def test_try_errcode_holds_the_error_code():
    """RG p.192: 'System variable errCode contains the error code'; p.193 example tests errCode=230 (Dimension)."""
    calc, _ = session("Define f()=Func:Local s:Try:s:={1,2}[5]:Else:s:=errCode:ClrErr:EndTry:Return s:EndFunc")
    assert same(calc.eval("f()"), 230)


def test_clrerr_sets_errcode_to_zero():
    """RG p.25: ClrErr 'clears the error status and sets system variable errCode to zero'."""
    calc, _ = session("Define f()=Func:Local s:Try:s:={1,2}[5]:Else:ClrErr:EndTry:Return errCode:EndFunc")
    assert same(calc.eval("f()"), 0)


def test_passerr_passes_the_error_to_the_next_level():
    """RG p.132: 'Passes an error to the next level'; with no pending handler the error is shown as normal."""
    calc, _ = session("Define f()=Func:Local s:Try:s:={1,2}[5]:Else:PassErr:EndTry:Return 7:EndFunc",
                      "Define g()=Func:Local s:Try:s:=f():Else:s:=0-errCode:ClrErr:EndTry:Return s:EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f()")
    assert info.value.code == 230
    assert same(calc.eval("g()"), -230)


def test_passerr_does_nothing_when_errcode_is_zero():
    """RG p.132: 'If system variable errCode is zero, PassErr does not do anything.'"""
    assert same(last("Define f()=Func:Local s:Try:s:={1,2}[5]:Else:ClrErr:PassErr:s:=3:EndTry:Return s:EndFunc",
                     "f()"), 3)


def test_try_without_else_is_error_290():
    """RG p.264 error 290: 'EndTry is missing the matching Else statement'."""
    raises("Define f()=Func:Try:Return 1:EndTry:EndFunc", 290, CalcSyntaxError)


def test_try_is_allowed_in_functions():
    """PE p.27: Try...EndTry 'lets a function or program execute a command and ... recover from an error'."""
    assert same(last("Define f(a)=Func:Local s:Try:s:=a+1:Else:s:=0:ClrErr:EndTry:Return s:EndFunc", "f(1)"), 2)


def test_stop_example():
    """RG p.181: i:=0; prog1 with 'For i,1,10,1 / If i=5 / Stop / EndFor'; afterwards i = 5."""
    calc, _ = session("i:=0", "Define prog1()=Prgm\nFor i,1,10,1\nIf i=5\nStop\nEndFor\nEndPrgm", "prog1()")
    assert same(calc.eval("i"), 5)


def test_stop_is_not_allowed_in_functions():
    """RG p.181: 'Stop is not allowed in functions.'"""
    calc, _ = session("Define f()=Func:Stop:Return 1:EndFunc")
    with pytest.raises(CalcError):
        calc.eval("f()")


# =============================================================================
# 8. Disp / Request / RequestStr / Text
# =============================================================================
def test_disp_example():
    """RG p.53: chars(240,243) displays '240 ð', '241 ñ', '242 ò', '243 ó' (thin spaces as separators)."""
    calc, _ = session('Define chars(start,end)=Prgm\nFor i,start,end\nDisp i," ",char(i)\nEndFor\nEndPrgm',
                      "chars(240,243)")
    assert [squash(s) for s in calc.output] == ["240ð", "241ñ", "242ò", "243ó"]


def test_disp_is_allowed_in_functions():
    """RG p.53: 'Useful mainly in programs and functions'; PE p.15: 'in a program or function'."""
    calc, result = session('Define f(x)=Func:Disp "x=",x:Return x+1:EndFunc', "f(2)")
    assert same(result, 3) and [squash(s) for s in calc.output] == ["x=2"]


def test_request_example():
    """RG p.150: response 6/2 to 'Request "Radius: ",r' - the response is evaluated (r = 3) and prompt and
    response are shown in the history ('Radius: 6/2')."""
    calc, _ = session('Define request_demo()=Prgm\nRequest "Radius: ",r\nDisp "Area = ",pi*r^2\nEndPrgm')
    calc.set_inputs("6/2")
    calc.eval("request_demo()")
    assert same(calc.eval("r"), 3)
    assert calc.output[0] == "Radius: 6/2"
    assert calc_equal(calc.eval("approx(pi*r^2)"), 28.2743338823, 1e-9)        # guide: 'Area= 28.2743'


def test_request_dispflag_and_statusvar():
    """RG p.150-151: DispFlag 0 hides prompt and response; statusVar is 1 after OK."""
    calc, _ = session('Define q()=Prgm\nRequest "v",v,0,st\nEndPrgm')
    calc.set_inputs("5")
    calc.eval("q()")
    assert calc.output == [] and same(calc.eval("v"), 5) and same(calc.eval("st"), 1)


def test_request_function_form_example():
    """RG p.151: Request "Enter a polynomial in x:",p(x) 'operates as if the user executed
    Define p(x)=response'; with x^3+3x+1 the program shows 'Real roots are: {−0.322185}'."""
    calc, _ = session('Define polynomial()=Prgm\nRequest "Enter a polynomial in x:",p(x)\n'
                      'Disp "Real roots are:",polyRoots(p(x),x)\nEndPrgm')
    calc.set_inputs("x^3+3*x+1")
    calc.eval("polynomial()")
    assert same(calc.eval("p(2)"), 15)
    assert squash(calc.output[-1]) == "Realrootsare:{-0.322185}"


def test_requeststr_example():
    """RG p.152: RequestStr "Your name:",name,0 with response Frank -> 'Response has 5 characters.' and the
    DispFlag 0 'omits the prompt and response from the history'."""
    calc, _ = session('Define requestStr_demo()=Prgm\nRequestStr "Your name:",name,0\n'
                      'Disp "Response has ",dim(name)," characters."\nEndPrgm')
    calc.set_inputs("Frank")
    calc.eval("requestStr_demo()")
    assert calc.eval("name") == "Frank"
    assert [squash(s) for s in calc.output] == ["Responsehas5characters."]


@pytest.mark.parametrize("stmt", ['Request "r?",zr', 'RequestStr "r?",zr', 'Text "hello"'])
def test_request_and_text_are_not_allowed_in_functions(stmt):
    """RG p.151 / p.152 / p.189: 'within a user-defined program but not within a function'."""
    calc, _ = session(f"Define f()=Func:Local zr:{stmt}:Return 1:EndFunc")
    calc.set_inputs("1")
    with pytest.raises(CalcError):
        calc.eval("f()")


def test_text_with_dispflag():
    """RG p.188-189: Text promptString[,DispFlag]; DispFlag 0 keeps the text out of the history."""
    calc, _ = session('Define q()=Prgm\nText "Hello"\nText "quiet",0\nEndPrgm', "q()")
    assert calc.output == ["Hello"]


# =============================================================================
# 9. What a function may not do (PE p.18, RG p.106, p.265)
# =============================================================================
@pytest.mark.parametrize("body", ["gq:=1", "1→gq", "gq[1]:=5", "DelVar gq", "Define gf(t)=t"])
def test_function_cannot_modify_globals(body):
    """PE p.18: 'A function can refer to any variable; however, it can store a value to a local variable only';
    'A function cannot define a global function'; RG p.265 error 450."""
    calc, _ = session("gq:={1,2}", f"Define f()=Func:{body}:Return 1:EndFunc")
    with pytest.raises(CalcError):
        calc.eval("f()")
    assert same(calc.eval("gq"), [1, 2])


def test_function_can_read_global_variables():
    """PE p.18: 'A function can refer to any variable'."""
    assert same(last("gq:=5", "Define f()=Func:Return gq+1:EndFunc", "f()"), 6)


def test_function_cannot_call_a_program():
    """PE p.18: 'A function cannot call a program as a subroutine'."""
    calc, _ = session("Define pp()=Prgm:EndPrgm", "Define f()=Func:pp():Return 1:EndFunc")
    with pytest.raises(CalcError):
        calc.eval("f()")


def test_program_cannot_be_used_in_an_expression():
    """PE p.18 ('3·func1(3) is valid, but not 3·prog1(3)'); RG p.265 error 580 Invalid program reference."""
    calc, _ = session("Define pp(x)=Prgm:EndPrgm")
    with pytest.raises(CalcError) as info:
        calc.eval("3*pp(3)")
    assert info.value.code == 580


def test_function_can_call_another_function():
    """PE p.18: '... but it can call another user-defined function.'"""
    assert same(last("Define f2(x)=Func:Local y:y:=x*2:Return y:EndFunc",
                     "Define f1(x)=Func:Return f2(x)+1:EndFunc", "f1(3)"), 7)


def test_program_can_store_to_global_and_local_variables():
    """PE p.18: 'Programs can store to local and global variables.'"""
    calc, _ = session("Define p()=Prgm:Local a:a:=3:b:=a+1:EndPrgm", "p()")
    assert same(calc.eval("b"), 4) and calc.eval("getType(a)") == "NONE"


# =============================================================================
# 10. Modes: getMode / setMode (RG p.85-86, 163-164)
# =============================================================================
def test_getmode_examples():
    """RG p.85: getMode(0) = {1,7,2,1,3,1,4,1,5,1,6,1,7,1,8,1}; getMode(1) = 7; getMode(8) = 1."""
    assert same(ev("getMode(0)"), [1, 7, 2, 1, 3, 1, 4, 1, 5, 1, 6, 1, 7, 1, 8, 1])
    assert same(ev("getMode(1)"), 7) and same(ev("getMode(8)"), 1)


def test_getmode_reflects_the_document_settings():
    """RG p.86 table: Angle = mode 2 (1 Radian, 2 Degree, 3 Gradian); Auto or Approx. = mode 5; Real or
    Complex = mode 4."""
    assert same(ev("getMode(2)", angle="deg"), 2) and same(ev("getMode(2)", angle="grad"), 3)
    assert int(ev("getMode(5)", calc="approx")) == 2
    assert same(ev("getMode(4)", cplx="rect"), 2)


def test_setmode_example_and_restore_on_exit():
    """RG p.163: prog1 displays 3.14159, then after setMode(1,16) 3.14; 'Check to see that the default is
    restored after the program executes.'"""
    calc, _ = session("Define prog1()=Prgm\nDisp approx(pi)\nsetMode(1,16)\nDisp approx(pi)\nEndPrgm", "prog1()")
    assert calc.output == ["3.14159", "3.14"]
    assert same(calc.eval("getMode(1)"), 7)
    assert calc.eval("string(approx(pi))") == "3.14159"


def test_setmode_returns_the_original_setting():
    """RG p.163: setMode 'returns an integer corresponding to the original setting of that mode'."""
    assert same(last("Define f()=Func:Local o:o:=setMode(2,2):Return {o,getMode(2),sin(30)}:EndFunc", "f()"),
                [1, 2, R(1, 2)])


def test_setmode_change_is_limited_to_the_function():
    """RG p.163: 'The change is limited to the duration of the program/function's execution.'"""
    calc, _ = session("Define f()=Func:Local o:o:=setMode(2,2):Return sin(30):EndFunc")
    assert same(calc.eval("f()"), R(1, 2))
    assert same(calc.eval("getMode(2)"), 1)
    assert not same(calc.eval("sin(30)"), R(1, 2))             # the document is still in Radian mode


def test_modes_are_passed_to_called_subroutines():
    """RG p.164 note: 'The current mode settings are passed to called subroutines.'"""
    assert same(last("Define inner()=Func:Return {getMode(2),sin(30)}:EndFunc",
                     "Define outer()=Func:Local o:o:=setMode(2,2):Return inner():EndFunc", "outer()"),
                [2, R(1, 2)])


def test_mode_change_of_a_subroutine_is_lost_on_return():
    """RG p.164 note: 'If any subroutine changes a mode setting, the mode change will be lost when control
    returns to the calling routine.'"""
    assert same(last("Define inner()=Func:Local o:o:=setMode(2,3):Return 0:EndFunc",
                     "Define outer()=Func:Local o,r:o:=setMode(2,2):r:=inner():Return {getMode(2),sin(30)}:EndFunc",
                     "outer()"), [2, R(1, 2)])


def test_setmode_list_form_with_getmode_0():
    """RG p.164: 'setMode(list) returns a similar list whose integer pairs represent the original modes and
    settings'; RG p.86: getMode(0)→var can be used with setMode(var)."""
    calc, _ = session("Define f()=Func:Local o,r:o:=setMode({2,2,1,16}):r:={getMode(2),getMode(1)}:"
                      "Return augment(o,r):EndFunc")
    assert same(calc.eval("f()"), [2, 1, 1, 7, 2, 16])
    assert same(last("Define g()=Func:Local s,o:s:=getMode(0):o:=setMode(2,2):o:=setMode(s):Return getMode(2):EndFunc",
                     "g()"), 1)


def test_setmode_is_valid_only_within_a_function_or_program():
    """RG p.163: 'Valid only within a function or program.'"""
    with pytest.raises(CalcError):
        ev("setMode(2,2)")


@pytest.mark.parametrize("mode,count", [(1, 26), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (7, 3), (8, 2)])
def test_setmode_table_of_setting_integers(mode, count):
    """RG p.164 table: Display Digits 1..26, Angle 1..3, Exponential Format 1..3, Real or Complex 1..3,
    Auto or Approx. 1..3, Vector Format 1..3, Base 1..3, Unit system 1..2.  A valid setting is accepted or
    refused as 'not emulated'; a setting outside the table is a calculator error."""
    for setting in range(1, count + 1):
        calc, _ = session(f"Define f()=Func:Local o:o:=setMode({mode},{setting}):Return getMode({mode}):EndFunc")
        try:
            assert int(calc.eval("f()")) == setting
        except NotEmulated:
            pass
    for setting in (0, count + 1):
        calc, _ = session(f"Define f()=Func:Local o:o:=setMode({mode},{setting}):Return 1:EndFunc")
        with pytest.raises(CalcError) as info:
            calc.eval("f()")
        assert not isinstance(info.value, NotEmulated)


def test_setmode_unknown_mode_integer():
    """RG p.163: modeNameInteger 'must be one of the mode integers from the table' (1..8)."""
    calc, _ = session("Define f()=Func:Return setMode(9,1):EndFunc")
    with pytest.raises(CalcError) as info:
        calc.eval("f()")
    assert not isinstance(info.value, NotEmulated)


def test_radian_function_differentiates_callers_sine_in_degree_document():
    """RG p.163-164 + CONV §5: a function that sets Radian mode must not depend on the document's angle mode."""
    calc, _ = session("Define f(zzf,zzv)=Func:Local o:o:=setMode(2,1):Return derivative(zzf,zzv):EndFunc",
                      "Define g(zzf,zzv,zzp)=Func:Local o:o:=setMode(2,1):Return limit(derivative(zzf,zzv),zzv,zzp):EndFunc",
                      angle="deg")
    assert calc.string(calc.eval("f(sin(x),x)")) == "cos(x)"           # not π/180·cos(x)
    assert same(calc.eval("g(sin(x),x,0)"), 1)


# =============================================================================
# 11. getType, string, when, ifFn
# =============================================================================
def test_gettype_examples():
    """RG p.87: {1,2,3}→temp: "LIST"; 3·i→temp: "EXPR"; DelVar temp: "NONE"."""
    calc, _ = session("{1,2,3}→temp")
    assert calc.eval("getType(temp)") == "LIST"
    calc.eval("3*@i→temp")
    assert calc.eval("getType(temp)") == "EXPR"
    calc.eval("DelVar temp")
    assert calc.eval("getType(temp)") == "NONE"


def test_gettype_strings_from_getvarinfo_examples():
    """RG p.87-88 (getVarInfo type column): a number is "NUM", a matrix "MAT", a function "FUNC"."""
    calc, _ = session("a:=1", "b:=[1,2]", "Define LibPub z(x)=3*x^2-x")
    assert [calc.eval(f"getType({n})") for n in "abz"] == ["NUM", "MAT", "FUNC"]


@pytest.mark.parametrize("arg,expected", [("1", "NUM"), ("1/2", "NUM"), ("0.5", "NUM"), ("-3", "NUM"),
                                          ("x+1", "EXPR"), ("{1}", "LIST"), ("[1,2]", "MAT"), ('"a"', "STR")])
def test_gettype_of_a_parameter(arg, expected):
    """RG p.87: getType(var) 'returns a string that indicates the data type of variable var' (a parameter is
    a local variable, PE p.18)."""
    assert last("Define qg(qa)=Func:Return getType(qa):EndFunc", f"qg({arg})") == expected


def test_string_examples():
    """RG p.181: string(1.2345) = "1.2345"; string(1+2) = "3"; string(cos(x)+√(3)) = "cos(x)+√(3)"."""
    assert ev("string(1.2345)") == "1.2345"
    assert ev("string(1+2)") == "3"
    assert ev("string(cos(x)+sqrt(3))") == "cos(x)+√(3)"


def test_string_of_the_unknown_x():
    """CONV §6: the x-style functions rely on string(x)="x" for an undefined x (any letter case typed)."""
    assert ev("string(x)") == "x" and ev("string(X)") == "x"
    assert ev('string(x)="x"') is True
    assert last("x:=5", 'string(x)="x"') is False


def test_string_of_negative_number_uses_the_negation_sign():
    """Lua Scripting API guide p.36: the result of 2-3 is encoded with U+2212, not with the ASCII hyphen."""
    assert ev("string(2-3)") == NEG + "1"


def test_when_example_undef():
    """RG p.201: when(x<0,x+3)|x=5 = undef."""
    assert ev("when(x<0,x+3)|x=5") is sp.nan


def test_when_selects_true_false_unknown():
    """RG p.201: 'Returns trueResult, falseResult, or unknownResult, depending on whether Condition is true,
    false, or unknown.'"""
    assert same(ev("when(1<2,10,20,30)"), 10) and same(ev("when(1>2,10,20,30)"), 20)
    assert same(ev("when(q<2,10,20,30)"), 30)


def test_iffn_examples():
    """RG p.90-91: the four ifFn examples."""
    assert same(ev("ifFn({1,2,3}<2.5,{5,6,7},{8,9,10})"), [5, 6, 10])
    assert same(ev("ifFn({1,2,3}<2.5,4,{8,9,10})"), [4, 4, 10])
    got = ev("ifFn({1,2,3}<2.5,{5,6,7})")
    assert same(CalcList(got.items[:2]), [5, 6]) and got.items[2] is sp.nan
    assert same(ev('ifFn({2,"a"}<2.5,{6,7},{9,10},"err")'), [6, "err"])


def test_xor_examples():
    """RG p.202: true xor true = false; 5>3 xor 3>5 = true."""
    assert ev("true xor true") is False and ev("5>3 xor 3>5") is True


def test_expr_examples():
    """RG p.67: expr("1+2+x^2+x") = x²+x+3; "Define cube(x)=x^3"→funcstr; expr(funcstr); cube(2) = 8."""
    assert same(ev('expr("1+2+x^2+x")'), sp.Symbol("x", real=True) ** 2 + sp.Symbol("x", real=True) + 3)
    assert same(last('"Define cube(x)=x^3"→funcstr', "expr(funcstr)", "cube(2)"), 8)


# =============================================================================
# 12. Constraint operator "|" (RG p.234-235)
# =============================================================================
def test_constraint_substitution_examples():
    """RG p.234: x+1|x=3 = 4; x+y|x=sin(y) = sin(y)+y; x+y|sin(y)=x = x+y."""
    assert same(ev("x+1|x=3"), 4)
    calc = Calculator()
    assert same(calc.eval("x+y|x=sin(y)"), calc.eval("sin(y)+y"))
    assert same(calc.eval("x+y|sin(y)=x"), calc.eval("x+y"))


def test_constraint_with_user_function_example():
    """RG p.234: x^3−2·x+7→f(x); f(x)|x=√(3) = √3+7."""
    assert same(last("x^3-2*x+7→f(x)", "f(x)|x=sqrt(3)"), sp.sqrt(3) + 7)


def test_constraint_substitution_of_a_subexpression_example():
    """RG p.234: (sin(x))^2+2·sin(x)−6|sin(x)=d gives d²+2·d−6."""
    calc = Calculator()
    assert same(calc.eval("(sin(x))^2+2*sin(x)-6|sin(x)=d"), calc.eval("d^2+2*d-6"))


def test_constraint_interval_and_exclusion_examples():
    """RG p.234-235: solve(x²−1=0,x)|x>0 and x<2 gives x=1; solve(x²−1=0,x)|x≠1 gives x=−1."""
    calc = Calculator()
    assert calc.string(calc.eval("solve(x^2-1=0,x)|x>0 and x<2")) == "x=1"
    assert calc.string(calc.eval("solve(x^2-1=0,x)|x/=1")) == "x=" + NEG + "1"


def test_constraint_joined_by_or_is_refused():
    """RG p.264 error 200: 'solve(3x^2-4=0,x) | x<0 or x>5 would produce this error message'.

    Maintainer correction (review finding CAS-24): the guide contradicts itself.  RG p.234 gives the syntax
    'Expr | BooleanExpr1 [or BooleanExpr2]...' and says the relations are 'joined by logical "and" or "or"
    operators' (same text in the German 4.5 guide, p.243), while the error table (RG p.264) calls a
    constraint separated by "or" invalid.  The emulator therefore refuses the form (NotEmulated) instead of
    asserting device error 200, so that no library test can rely on either behaviour."""
    err = raises("solve(3*x^2-4=0,x)|x<0 or x>5", exc=NotEmulated)
    assert err.code is None


def test_constraint_overrides_a_stored_value_only_temporarily():
    """RG p.222 (d(): 'a stored value or a value specified by the constraint ("|") operator'): the value given
    with | is used for the evaluation; the stored value is unchanged afterwards."""
    calc, _ = session("x:=5")
    assert same(calc.eval("x+1|x=3"), 4) and same(calc.eval("x"), 5)


def test_derivative_variable_with_stored_value_example():
    """RG p.222: the value of the variable is substituted into the result - x:=3, d(x^3,x) is 27."""
    assert same(last("x:=3", "derivative(x^3,x)"), 27)


# =============================================================================
# 13. Variable capture emulation (tools/emulator/README.md) and argument evaluation
# =============================================================================
def test_argument_symbol_is_captured_by_an_assigned_local():
    """Variable capture (must be emulated): a symbol in a parameter value is replaced when the
    function has an assigned local of the same name."""
    assert same(last("Define qt(qex)=Func:Local x:x:=5:Return qex:EndFunc", "qt(x+1)"), 6)


def test_zz_prefixed_locals_do_not_capture_user_symbols():
    """CONV §2: with zz-prefixed parameters and locals the user's symbols a, x, ... are left alone."""
    calc, _ = session("Define f(zzf)=Func:Local zza,zzx:zza:=2:zzx:=5:Return zzf+zza:EndFunc")
    assert same(calc.eval("f(a*x)"), calc.eval("a*x+2"))


def test_arguments_are_evaluated_by_the_caller():
    """Arguments are evaluated by the caller: if the user's variable has a value, the function receives the value."""
    calc, _ = session("Define f(zzf)=Func:Return string(zzf):EndFunc", "x:=3")
    assert calc.eval("f(x^2)") == "9"


def test_simple_function_of_an_expression_in_its_own_parameter_name():
    """Everyday use (RG p.234 'f(x)|x=√3', p.47): Define f(x)=x^2; f(y+1) = (y+1)^2 and f(x+1) = (x+1)^2."""
    calc, _ = session("Define f(x)=x^2")
    assert same(calc.eval("f(y+1)"), calc.eval("(y+1)^2"))
    assert same(calc.eval("f(x+1)"), calc.eval("(x+1)^2"))


# =============================================================================
# 14. FINDINGS - emulator (these tests fail until the emulator is corrected)
# =============================================================================
@pytest.mark.parametrize("call", ["derivative(zzt^3,zzt)", "solve(zzt^2=4,zzt)", "zeros(zzt^2-4,zzt)",
                                  "integral(zzt^2,zzt)", "limit(zzt^2,zzt,3)", "nSolve(zzt^2=2,zzt)"])
def test_finding_unassigned_local_must_not_act_as_a_free_symbol(call):
    """PE p.17: 'An Undefined variable error message is displayed when you evaluate a user-defined function
    ... that references a local variable that is not initialized'; PE p.18 (CAS): 'Functions and programs
    cannot use a local variable to perform symbolic calculations.'  The emulator lets a declared but
    unassigned Local pass as the variable of derivative/solve/zeros/... and even returns results that contain
    the local's name (3*zzt^2, 'zzt=-2 or zzt=2')."""
    calc, _ = session(f"Define f()=Func:Local zzt:Return {call}:EndFunc")
    with pytest.raises(CalcError):
        calc.eval("f()")


def test_finding_constraint_reaches_variables_used_inside_a_called_function():
    """RG p.234: 'Expr | Variable = value will substitute value for every occurrence of Variable in Expr'
    (example f(x)|x=√3).  A function whose body uses the global x must see the constraint as well: with
    Define f()=x^2 the entry f()|x=3 is 9 (the emulator answers x^2)."""
    assert same(last("Define f()=x^2", "f()|x=3"), 9)


def test_finding_constraint_overrides_stored_value_inside_a_called_function():
    """RG p.222/p.234: a value given with | takes the place of a stored value while the left side is
    evaluated; x:=4, Define f()=Func:Return x^2:EndFunc, f()|x=3 must be 9 (the emulator answers 16)."""
    assert same(last("x:=4", "Define f()=Func:Return x^2:EndFunc", "f()|x=3"), 9)


def test_finding_interval_constraint_example_simplifies():
    """RG p.234 example: √(x)·√(1/x)|x>0 = 1 ('Interval constraints also permit simplification that
    otherwise might be invalid or not computable')."""
    assert same(ev("sqrt(x)*sqrt(1/x)|x>0"), 1)


@pytest.mark.parametrize("lines", [
    ("abcdefghijklmnopq:=1",),                                          # 17 characters
    ("Define abcdefghijklmnopq=1",),
    ("Define f(abcdefghijklmnopq)=abcdefghijklmnopq", "f(1)"),
    ("Define f()=Func:Local abcdefghijklmnopq:abcdefghijklmnopq:=1:Return abcdefghijklmnopq:EndFunc", "f()"),
], ids=["assign", "define-var", "parameter", "local"])
def test_finding_variable_names_longer_than_16_characters(lines):
    """SS p.110: 'The xxx part can have 1 to 16 characters'; RG p.267-268 error 990 'Invalid variable name -
    Make sure that the name does not exceed the length limitations'.  The emulator checks the length only for
    function names."""
    with pytest.raises(CalcError):
        last(*lines)


def test_sixteen_character_variable_name_is_valid():
    """SS p.110: 1 to 16 characters."""
    assert same(last("abcdefghijklmnop:=1", "abcdefghijklmnop"), 1)


def test_finding_name_must_not_start_with_underscore():
    """SS p.110: 'You cannot use an underscore as the first character of the name' (a leading underscore
    denotes a unit such as _m, which the emulator does not support)."""
    with pytest.raises(CalcError):
        ev("_a:=3")


def test_finding_unit_names_are_not_plain_symbols():
    """SS p.110 / RG p.232: _m is a unit, not an ordinary variable; README: units are 'not emulated' and must
    be refused instead of being returned as a free symbol."""
    with pytest.raises(CalcError):
        ev("3*_m")


def test_finding_capital_pi_is_not_a_valid_name():
    """SS p.110: 'Letters can be U.S. or Greek letters (but not Π or π)'."""
    with pytest.raises(CalcError):
        ev("Π:=3")


def test_finding_ans_is_not_a_free_symbol():
    """SS p.111: Ans is a preassigned system variable (the last result).  The emulator returns the symbol
    'ans'; it must either give the last result or refuse (NotEmulated)."""
    calc, _ = session("1+1")
    try:
        got = calc.eval("ans+1")
    except CalcError:
        return
    assert same(got, 3)


def test_finding_function_can_define_a_local_function():
    """PE p.18: 'A function cannot define a global function, but it can define a local function.'"""
    assert same(last("Define f(x)=Func:Local zq:Define zq(t)=t+1:Return zq(x):EndFunc", "f(1)"), 2)


def test_finding_internal_subroutine_declared_local():
    """PE p.19 'Defining and Calling an Internal Subroutine': Local subtest / Define subtest()=Prgm...EndPrgm /
    subtest() - the subroutine is a local variable of the program and is gone afterwards."""
    calc, _ = session('Define p()=Prgm\nLocal subtest\nDefine subtest()=Prgm\nDisp "in"\nEndPrgm\nsubtest()\n'
                      'EndPrgm')
    calc.eval("p()")
    assert calc.output == ["in"]
    assert calc.eval("getType(subtest)") == "NONE"


def test_finding_stop_terminates_the_whole_program():
    """RG p.181: Stop 'Terminates the program' - PE p.20 names 'Return with no argument' as the way to leave
    only a subroutine.  (The guide does not show a nested example; kept because the wording is unambiguous
    about Stop ending the program run.)  The emulator continues the calling program after a subroutine's Stop."""
    calc, _ = session("Define p5()=Prgm:Stop:EndPrgm", 'Define p6()=Prgm:p5():Disp "after stop":EndPrgm', "p6()")
    assert calc.output == []


# =============================================================================
# 15. Linter - CONVENTIONS.md
# =============================================================================
def _source(body, params="zza", name="probe", meta_extra=()):
    n = len([p for p in params.split(",") if p])
    shown = ",".join("abcdefgh"[i] for i in range(n))
    meta = [f"## name: {name}", "## gruppe: 5", f"## syntax: {name}({shown})", "## kurz: Probe"]
    meta += [f"## param: {'abcdefgh'[i]} | Wert | 1" for i in range(n)]
    meta += [f"## beispiel: {name}({','.join('1' * n)})"] + list(meta_extra)
    code = [f"Define LibPub {name}({params})=Func", f"©{name}({shown}): Probe"] + list(body) + ["EndFunc"]
    return "\n".join(meta + code) + "\n"


def lint_text(text: str, name: str = "probe", **kw):
    kw.setdefault("catalog", None)
    kw.setdefault("run_example", False)
    with tempfile.TemporaryDirectory(prefix="review_lint_") as folder:
        path = Path(folder) / f"{name}.bas"
        path.write_bytes(text.encode("utf-8"))
        return list(lint_source(read_source(path), **kw))


def lint(body, **kw):
    """Lint messages for a function body (list of code lines between the © line and EndFunc)."""
    return lint_text(_source(body, **kw), kw.get("name", "probe"))


def mentions(messages, *words) -> bool:
    return any(w.lower() in (m.rule + " " + m.text).lower() for m in messages for w in words)


SAMPLES = {
    "ableitung": """## name: ableitung
## gruppe: 16
## syntax: ableitung(f,x)
## kurz: 1. Ableitung einer Funktion
## param: f | Funktionsterm | x^2*sin(x)
## param: x | Variable | x
## beispiel: ableitung(x^2*sin(x),x)
Define LibPub ableitung(zzf,zzv)=Func
©ableitung(f,x): 1. Ableitung von f nach x (Bogenmaß)
Local zzmo
zzmo:=setMode(2,1)
Return derivative(zzf,zzv)
EndFunc
""",
    "geomittel": """## name: geomittel
## gruppe: 18
## syntax: geomittel(liste)
## kurz: Geometrisches Mittel einer Liste positiver Zahlen
## param: liste | Daten, z. B. {1.03,1.03,1.0325,1.035,1.06} | {1.03,1.03,1.0325,1.035,1.06}
## beispiel: geomittel({1.03,1.03,1.0325,1.035,1.06})
Define LibPub geomittel(zzl)=Func
©geomittel(liste): Geometrisches Mittel (alle Werte > 0)
Local zzi,zzp,zzn
zzn:=dim(zzl)
zzp:=1
For zzi,1,zzn
If zzl[zzi]<=0 Then
Return "Fehler: alle Werte müssen größer als 0 sein"
EndIf
zzp:=zzp*zzl[zzi]
EndFor
Return zzp^(1/zzn)
EndFunc
""",
    "kreis": """## name: kreis
## gruppe: 6
## syntax: kreis(r,A,u)
## kurz: Kreis: eine Größe angeben, die anderen beiden als x
## param: r | Radius | 5
## param: A | Flächeninhalt | x
## param: u | Umfang | x
## beispiel: kreis(5,x,x)
Define LibPub kreis(zzr,zzfl,zzu)=Func
©kreis(r,A,u): Kreis – eine Größe angeben, die anderen als x
Local zzk,zzrr
zzk:=0
If string(zzr)="x" Then
zzk:=zzk+1
EndIf
If string(zzfl)="x" Then
zzk:=zzk+1
EndIf
If string(zzu)="x" Then
zzk:=zzk+1
EndIf
If zzk/=2 Then
Return "Fehler: genau eine Größe angeben, die anderen zwei als x"
EndIf
If string(zzr)/="x" Then
zzrr:=zzr
ElseIf string(zzfl)/="x" Then
zzrr:=sqrt(zzfl/pi)
Else
zzrr:=zzu/(2*pi)
EndIf
Return ["Radius r",zzrr;"Durchmesser d",2*zzrr;"Fläche A",pi*zzrr^2;"Umfang u",2*pi*zzrr]
EndFunc
""",
    "quadgl": """## name: quadgl
## gruppe: 5
## syntax: quadgl(a,b,c)
## kurz: Löst a·x²+b·x+c=0 (auch komplexe Lösungen), Scheitelpunkt
## param: a | Koeffizient von x² (nicht 0) | 1
## param: b | Koeffizient von x | -1
## param: c | Konstante | -1
## beispiel: quadgl(1,-1,-1)
Define LibPub quadgl(zza,zzb,zzc)=Func
©quadgl(a,b,c): Löst a·x²+b·x+c=0 (auch komplex), Scheitel
Local zzmo,zzd
If zza=0 Then
Return "Fehler: a darf nicht 0 sein (keine quadratische Gleichung)"
EndIf
zzmo:=setMode(4,2)
zzd:=zzb^2-4*zza*zzc
Return ["Diskriminante",zzd;"x1",(0-zzb-sqrt(zzd))/(2*zza);"x2",(0-zzb+sqrt(zzd))/(2*zza);"Scheitel xs",(0-zzb)/(2*zza);"Scheitel ys",zzc-zzb^2/(4*zza)]
EndFunc
""",
    "zinseszins": """## name: zinseszins
## gruppe: 21
## syntax: zinseszins(K0,i,n,Kn)
## kurz: Zinseszins Kn=K0·(1+i)^n – gesuchte Größe als x eingeben
## param: K0 | Anfangskapital | 2000
## param: i | Jahreszinssatz (0.06 = 6 %) | 0.06
## param: n | Laufzeit in Jahren | 6
## param: Kn | Endkapital | x
## beispiel: zinseszins(2000,0.06,6,x)
Define LibPub zinseszins(zzk0,zzi,zzn,zzkn)=Func
©zinseszins(K0,i,n,Kn): Zinseszins; gesuchte Größe = x
Local zzmo,zzu,zza,zzb,zzc,zzd
zzmo:=setMode(5,2)
zzu:=0
If string(zzk0)="x" Then
zzu:=zzu+1
EndIf
If string(zzi)="x" Then
zzu:=zzu+1
EndIf
If string(zzn)="x" Then
zzu:=zzu+1
EndIf
If string(zzkn)="x" Then
zzu:=zzu+1
EndIf
If zzu/=1 Then
Return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
EndIf
zza:=zzk0
zzb:=zzi
zzc:=zzn
zzd:=zzkn
If string(zzkn)="x" Then
zzd:=zzk0*(1+zzi)^zzn
ElseIf string(zzk0)="x" Then
zza:=zzkn/((1+zzi)^zzn)
ElseIf string(zzi)="x" Then
zzb:=(zzkn/zzk0)^(1/zzn)-1
Else
zzc:=ln(zzkn/zzk0)/ln(1+zzi)
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd;"n aufgerundet",ceiling(zzc);"Kn dann",zza*(1+zzb)^ceiling(zzc)]
EndIf
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd]
EndFunc
""",
}


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_lint_is_silent_on_the_reference_samples(name):
    """CONVENTIONS.md and tests/samples/*.bas: the five sample functions are the reference for clean code (semicolon
    matrix literals, '0-zzb' instead of a prefix minus).  The linter must report nothing for them."""
    messages = lint_text(SAMPLES[name], name, run_example=True)
    assert [str(m) for m in messages] == []


@pytest.mark.parametrize("name,call,label,value", [
    ("kreis", "kreis(5,x,x)", "Umfang u", 31.41592653589793),
    ("zinseszins", "zinseszins(2000,0.06,6,x)", "Kn", 2837.038224512),
    ("quadgl", "quadgl(1,-1,-1)", "x2", 1.618033988749895),
])
def test_reference_samples_run_in_the_emulator(name, call, label, value):
    """tests/samples/samples.json: the sample sources evaluate to the independently computed values in the
    newline form and in the colon-joined form."""
    src = SAMPLES[name]
    code = [ln for ln in src.splitlines() if not ln.startswith("##")]
    for text in ("\n".join(code), ":".join(ln for ln in code if not ln.startswith("©"))):
        calc = Calculator(angle="deg")
        calc.eval(text)
        table = calc.table(calc.eval(call))
        assert calc_equal(table[label], value, 1e-9)


def test_lint_baseline_is_clean():
    """A minimal conforming function produces no message (precondition of the 'must fire' tests below)."""
    assert lint(["Return zza"]) == []


# ---- §4 matrices and label tables -------------------------------------------------
def test_lint_accepts_semicolon_matrix_literal():
    """CONV §4: 'Matrices: literal ONLY in the documented semicolon form [a,b;c,d]'."""
    assert lint(['Return ["A",zza;"B",2*zza]']) == []
    assert lint(["Return [zza,1;2,3]"]) == []


def test_lint_accepts_row_vector_literal():
    """CONV §4: 'a row vector is [a,b,c]'."""
    assert lint(["Return [zza,1,2]"]) == []


def test_lint_rejects_row_bracket_matrix_literal():
    """CONV §4: the semicolon form is the ONLY allowed matrix literal - '[[a,b][c,d]]' must be reported."""
    assert lint(['Return [["A",zza]["B",2*zza]]']) != []


def test_lint_label_longer_than_16_characters():
    """CONV §4: 'labels German, ≤ 16 characters'."""
    assert mentions(lint(['Return ["12345678901234567",zza;"B",1]']), "label")
    assert not mentions(lint(['Return ["1234567890123456",zza;"B",1]']), "label")


def test_lint_label_length_in_three_column_table():
    """CONV §4: 'A 3-column label table (label, value 1, value 2) is allowed in the same style' - the label
    rules therefore apply to it as well."""
    assert mentions(lint(['Return ["12345678901234567",zza,1;"B",1,2]']), "label")


@pytest.mark.parametrize("label", ["a,b", "a;b", "a[b", "a]b"])
def test_lint_label_with_forbidden_character(label):
    """CONV §4: 'no " ; , [ ] inside labels' (the build tool rewrites the table mechanically)."""
    assert mentions(lint([f'Return ["{label}",zza;"B",1]']), "label")


def test_lint_label_table_only_in_return_statement():
    """CONV §4: label tables are 'written directly in the Return statement ... never build label tables in
    any other way (no colAugment with strings, no variables holding label tables)'."""
    assert mentions(lint(["Local zzt", 'zzt:=["A",zza;"B",1]', "Return zzt"]), "label", "table", "tabelle")
    assert mentions(lint(['Return colAugment(["A",zza],["B",1])']), "label", "table", "tabelle")


# ---- §4 minus, numbers, shortcuts ---------------------------------------------------
@pytest.mark.parametrize("line", ["Return -zza", "Return 2*-zza", "Return {-1,zza}", "Return zza^-1"])
def test_lint_rejects_bare_prefix_minus(line):
    """CONV §4: 'NO prefix minus. Write 0-zza, (0-5), zza^(0-1), {0-1,2}. (Binary - only.)'"""
    assert lint([line]) != []


@pytest.mark.parametrize("line", ["Return (-zza)", "Return zza^(-1)", "Return zza*(-1)", "Return sqrt(-zza)"])
def test_lint_rejects_prefix_minus_in_parentheses(line):
    """CONV §4: 'NO prefix minus ... (Binary - only.)' - a minus directly after '(' is still a prefix minus;
    the samples write (0-zzb)."""
    assert lint([line]) != []


@pytest.mark.parametrize("line", ["Return 0-zza", "Return (0-5)*zza", "Return zza^(0-1)", "Return {0-1,zza}",
                                  "Return zza-1", "Return (zza)-1", "Return zza!-1"])
def test_lint_accepts_binary_minus(line):
    """CONV §4: the binary minus forms are the prescribed spelling."""
    assert lint([line]) == []


def test_lint_rejects_number_without_leading_digit():
    """CONV §4: 'Numbers: always a digit before the decimal point (0.5, never .5).'"""
    assert lint(["Return .5*zza"]) != []
    assert lint(["Return 0.5*zza"]) == []


def test_lint_rejects_e_notation():
    """CONV §4: 'NO E-notation (write 10^(0-5))'."""
    assert lint(["Return 2@E3*zza"]) != []


def test_lint_rejects_infinity():
    """CONV §4: 'NO infinity (use 10^99 and 0-10^99 as bounds)'."""
    assert lint(["Local zzmo", "zzmo:=setMode(2,1)", "Return integral(zza^2,zza,0,infinity)"]) != []


@pytest.mark.parametrize("line", ["Return zza*@i", "Return zza*@e", "Return zza@d", "Return zza@r",
                                  "Return zza@t", "Return mat@>list(zza)", "Return list@>mat(zza,1)"])
def test_lint_rejects_at_shortcuts(line):
    """CONV §4: 'NO @-shortcuts (@i @e @d @r @t @>)'; 'Do not use: ... transposition, mat>list/list>mat'."""
    assert lint([line]) != []


@pytest.mark.parametrize("line", ["Return π*zza", "Return √(zza)", "If zza≤0 Then", "Return zza·2"])
def test_lint_rejects_special_characters_in_code(line):
    """CONV §4: 'NO special characters in code (they are fine inside "strings" and in the © help line)'."""
    body = [line, "Return 1", "EndIf", "Return 0"] if line.startswith("If") else [line]
    assert lint(body) != []


def test_lint_accepts_special_characters_in_strings():
    """CONV §4: special characters 'are fine inside "strings"'."""
    assert lint(['Return "Fläche π ≤ 2·r"']) == []


def test_lint_rejects_store_arrow_and_its_shortcut():
    """CONV §3: 'assignment ONLY with :='; forbidden: store arrow."""
    assert lint(["Local zzb", "zza=:zzb", "Return zzb"]) != []
    assert lint(["Local zzb", "zza→zzb", "Return zzb"]) != []


def test_lint_rejects_implicit_multiplication():
    """CONV §4: 'Always explicit multiplication * (never 2a, a(b+c), (a)(b))'."""
    assert lint(["Return 2zza"]) != [] and lint(["Return (zza)(zza)"]) != []


def test_lint_rejects_plain_d_for_derivative():
    """CONV §4: derivative() is the ASCII spelling; a plain d( is a user-function call (RG p.255)."""
    assert lint(["Local zzmo", "zzmo:=setMode(2,1)", "Return d(zza^2,zza)"]) != []


# ---- §4 strings, &, lists, getType, | -------------------------------------------------
@pytest.mark.parametrize("line", ['Return "a"&string(zza)', 'Return "a"&format(zza,"f2")', 'Return "a"&(string(zza))',
                                  'Return "a"&"b"&string(round(zza,4))'])
def test_lint_accepts_documented_concat_operands(line):
    """CONV §4: 'operands of & must be string literals, string(...), format(...) or parenthesised'."""
    assert lint([line]) == []


@pytest.mark.parametrize("line", ['Return "a"&2', 'Return "a"&zza*2', 'Return "a"&zza+1', 'Return 2*zza&"a"'])
def test_lint_rejects_arithmetic_next_to_concat(line):
    """CONV §4: '& binds tighter than * and +' (RG p.257 level 7)."""
    assert lint([line]) != []


@pytest.mark.parametrize("line", ['Return zza&"b"', 'Return "a"&mid("abc",1,1)'])
def test_lint_rejects_other_concat_operands(line):
    """CONV §4: only string literals, string(...), format(...) or parenthesised operands are allowed for &."""
    assert lint([line]) != []


def test_lint_rejects_empty_list_literal():
    """CONV §4: 'No empty list literal {}.'"""
    assert lint(["Local zzl", "zzl:={}", "Return zzl"]) != []


def test_lint_rejects_quote_inside_string():
    """CONV §4: 'No " inside strings.'"""
    assert lint(['Return "a""b"']) != []


def test_lint_gettype_only_compared_with_num():
    """CONV §4: 'getType(zzv) may only be compared with "NUM" (documented)'."""
    ok = ['If getType(zza)="NUM" Then', "Return 1", "EndIf", "Return 0"]
    assert lint(ok) == []
    for other in ("STR", "LIST", "MAT", "EXPR", "VAR"):
        bad = [f'If getType(zza)="{other}" Then', "Return 1", "EndIf", "Return 0"]
        assert lint(bad) != [], other


def test_lint_constraint_operator_needs_literal_global_symbol():
    """CONV §4: '| ... ONLY with a literal global symbol on the left side (zzf|yy1=zzv); NEVER with a
    zz-variable on the left (zzf|zzv=3 is undocumented)'."""
    assert lint(["Local zzv", "zzv:=3", "Return zza|yy1=zzv"]) == []
    assert lint(["Local zzv", "zzv:=1", "Return zza|zzv=3"]) != []


# ---- §3 statements ----------------------------------------------------------------
@pytest.mark.parametrize("body", [
    ["Disp zza", "Return zza"],
    ["Loop", "Return zza", "EndLoop"],
    ["Try", "Return zza", "Else", "Return 0", "EndTry"],
    ["Local zzi", "For zzi,1,3", "Exit", "EndFor", "Return zza"],
    ["Local zzi", "For zzi,1,3", "Cycle", "EndFor", "Return zza"],
    ["Goto ende", "Lbl ende", "Return zza"],
    ["DelVar zza", "Return 1"],
    ["Local zzl", "zzl:={2,1}", "SortA zzl", "Return zzl"],
    ["Local zzl", "zzl:={2,1}", "SortD zzl", "Return zzl"],
    ["Define zzf(zzq)=zzq", "Return zza"],
    ['Text "a"', "Return zza"],
    ['Request "a",zza', "Return zza"],
    ["If zza>0", "Return 1", "Return 0"],
    ["zza+1", "Return zza"],
])
def test_lint_rejects_forbidden_statements(body):
    """CONV §3: 'Forbidden: store arrow, one-line If, Goto/Lbl, Loop, Exit, Cycle, Try, Disp, Request, Text,
    Define, DelVar, SortA/SortD ...'."""
    assert lint(body) != []


def test_lint_rejects_colon_separators():
    """CONV §1: 'One statement per line. No ":" statement separators'."""
    assert lint(["zza:=zza+1:Return zza"]) != []


def test_lint_rejects_matrix_element_assignment():
    """CONV §3: forbidden: 'matrix element assignment zzm[r,c]:=… (undocumented)'."""
    assert lint(["Local zzm", "zzm:=newMat(2,2)", "zzm[1,2]:=zza", "Return zzm"]) != []


def test_lint_accepts_list_element_assignment():
    """CONV §3: 'zzl[<i>]:=<expr> (list element, existing index only)' is an allowed statement."""
    assert lint(["Local zzl", "zzl:={1,2}", "zzl[1]:=zza", "Return zzl"]) == []


def test_lint_rejects_list_append_by_index():
    """CONV §3: forbidden: 'list append by index dim+1 (use augment(zzl,{v}))'."""
    assert lint(["Local zzl", "zzl:={1}", "zzl[dim(zzl)+1]:=zza", "Return zzl"]) != []


def test_lint_accepts_reassigning_a_parameter():
    """CONV §3: 'Parameters may be reassigned (documented)'."""
    assert lint(["zza:=zza+1", "Return zza"]) == []


@pytest.mark.parametrize("body", [
    ["If zza>0 Then", "Return 1", "EndIf"],
    ["Local zzi", "For zzi,1,3", "Return zzi", "EndFor"],
    ["While zza>0", "Return 1", "EndWhile"],
    ["If zza>0 Then", "Return 1", "ElseIf zza<0 Then", "Return 2", "EndIf"],
])
def test_lint_every_path_must_end_in_return(body):
    """CONV §3: 'Every code path must end in Return.'"""
    assert lint(body) != []


def test_lint_accepts_allowed_statement_subset():
    """CONV §3: Local, :=, element assignment, If/ElseIf/Else, For (with step), While, Return - with indentation
    (CONV §1: 'allowed: spaces at line start')."""
    body = ["Local zzi,zzs,zzl", "zzs:=0", "zzl:={1,2,3}", "For zzi,1,3", "  zzs:=zzs+zzl[zzi]", "EndFor",
            "For zzi,3,1,0-1", "  zzl[zzi]:=zzs", "EndFor", "While zzs>100", "  zzs:=zzs-1", "EndWhile",
            "If zza>0 Then", "  Return zzs", "ElseIf zza<0 Then", "  Return 0-zzs", "Else", "  Return 0", "EndIf"]
    assert lint(body) == []


# ---- §2 names -----------------------------------------------------------------------
@pytest.mark.parametrize("params,body", [
    ("a", ["Return a"]),
    ("zz", ["Return zz"]),
    ("zzabcdefghijklm", ["Return zzabcdefghijklm"]),          # zz + 13 characters
    ("zza", ["Local s", "s:=zza", "Return s"]),
    ("zza", ["Local zzB", "zzB:=1", "Return zza"]),
    ("zza", ["Local zz_b", "zz_b:=1", "Return zza"]),
])
def test_lint_zz_prefix_rule(params, body):
    """CONV §2: 'EVERY parameter and EVERY local variable starts with zz followed by 1-12 lowercase
    letters/digits'."""
    assert lint(body, params=params) != []


def test_lint_accepts_zz_names_of_maximum_length():
    """CONV §2: zz + 12 characters is allowed."""
    assert lint(["Return zzabcdefghijkl"], params="zzabcdefghijkl") == []


@pytest.mark.parametrize("name,ok", [("abcdefghijklmno", True), ("abcdefghijklmnop", False), ("he_ron", False),
                                     ("p2", True)])
def test_lint_function_name_format(name, ok):
    """CONV §2: 'lowercase ASCII letters/digits, start with a letter, max 15 characters'."""
    assert (lint(["Return zza"], name=name) == []) is ok


@pytest.mark.parametrize("name", ["sum", "taylor", "mean", "det"])
def test_lint_function_name_must_not_be_a_builtin(name):
    """CONV §2: 'must not collide with any built-in (builtin_names.txt)'."""
    assert lint(["Return zza"], name=name) != []


def test_lint_function_name_must_be_in_the_catalog():
    """CONV §2: 'exactly the names fixed in CATALOG.md'."""
    assert lint_text(_source(["Return zza"]), catalog=["kreis"]) != []
    assert lint_text(_source(["Return zza"]), catalog=["probe"]) == []


@pytest.mark.parametrize("body", [["Return zza*x"], ["Return zza+y"], ["Return zza+yy4"], ["Return zza*@i+k"]])
def test_lint_rejects_global_symbols(body):
    """CONV §2: only the user's argument symbols and the reserved dummies yy1, yy2, yy3 may appear; x only
    inside the string "x" and as the variable argument of nSolve/zeros/solve."""
    assert lint(body) != []


def test_lint_accepts_reserved_dummy_symbols_and_x_as_solver_variable():
    """CONV §2: yy1..yy3 are allowed symbols; x 'as the variable argument of nSolve/zeros/solve'."""
    assert lint(["Return zeros(zza,x)"]) == []
    assert lint(["Local zzmo", "zzmo:=setMode(2,1)", "Return integral(zza*yy1,yy1,0,1)"]) == []


@pytest.mark.parametrize("body", [["yy1:=3", "Return zza"], ["Local yy1", "yy1:=3", "Return zza"]])
def test_lint_dummy_symbols_are_never_local_and_never_assigned(body):
    """CONV §2: 'yy1, yy2, yy3 (never Local, never assigned)'."""
    assert lint(body) != []


def test_lint_local_must_be_assigned_before_it_is_read():
    """CONV §2: 'A Local must be assigned before it is read.'"""
    assert lint(["Local zzb", "Return zza+zzb"]) != []
    assert lint(["Local zzb", "If zza>0 Then", "zzb:=1", "EndIf", "Return zzb"]) != []


@pytest.mark.parametrize("call", ["kreis(zza,x,x)", "probe(zza-1)", "mathe\\kreis(zza,1,1)"])
def test_lint_library_functions_are_self_contained(call):
    """CONV §2: 'it must NOT call any other function of the library'."""
    assert lint_text(_source([f"Return {call}"]), catalog=["probe", "kreis"]) != []


# ---- §4 "Do not use" ------------------------------------------------------------------
def test_lint_rejects_sign():
    """CONV §4: 'Do not use: sign() ...'."""
    assert lint(["Return sign(zza)"]) != []


@pytest.mark.parametrize("call", ["seq(zzi^2,zzi,1,zza)", "sumSeq(zzi^2,zzi,1,zza)", "prodSeq(zzi,zzi,1,zza)"])
def test_lint_rejects_seq_family_with_local_index(call):
    """CONV §4: 'Do not use: ... seq()/sumSeq()/prodSeq() with a Local index (use For loops)'; PE p.18:
    'Functions and programs cannot use a local variable to perform symbolic calculations.'"""
    assert lint(["Local zzi", "zzi:=1", f"Return {call}"]) != []


def test_lint_accepts_seq_with_the_users_variable():
    """CONV §4: 'seq(zzf,zzv,zza,zzb)' with the variable passed by the user is fine."""
    assert lint(["Return seq(zza,zzv,1,3)"], params="zza,zzv") == []


def test_lint_rejects_three_argument_max_min():
    """CONV §4: 'Do not use: ... 3-argument max/min'."""
    assert lint(["Return max(zza,1,2)"]) != [] and lint(["Return min(zza,1,2)"]) != []


@pytest.mark.parametrize("call", ["foo(zza)", "taylor(zza,zza,2)", "randInt(1,6)", "dim(zza,1)"])
def test_lint_rejects_functions_outside_the_whitelist_and_wrong_arity(call):
    """CONV §4: 'Do not use: ... anything not in WHITELIST.md'; built-ins are checked 'with valid arity'."""
    assert lint([f"Return {call}"]) != []


# ---- §5 modes --------------------------------------------------------------------------
@pytest.mark.parametrize("call", ["sin(zza)", "cos(zza)", "tan(zza)", "arcsin(zza)", "arccos(zza)", "arctan(zza)",
                                  "derivative(zza^2,zza)", "integral(zza,zza)"])
def test_lint_angle_mode_must_be_set(call):
    """CONV §5: 'any function using sin/cos/tan/arc*, derivative or integral MUST set the angle mode.'"""
    assert lint([f"Return {call}"]) != []
    assert lint(["Local zzmo", "zzmo:=setMode(2,1)", f"Return {call}"]) == []
    assert lint(["Local zzmo", "zzmo:=setMode(2,2)", f"Return {call}"]) == []
    assert lint(["Local zzmo", "zzmo:=setMode(5,2)", f"Return {call}"]) != []     # not the angle mode


def test_lint_angle_mode_must_be_set_before_the_use():
    """CONV §5: 'Put the needed lines directly after Local'."""
    assert lint(["Local zzmo,zzs", "zzs:=sin(zza)", "zzmo:=setMode(2,1)", "Return zzs"]) != []


@pytest.mark.parametrize("line", ["zzmo:=setMode(2,1)", "zzmo:=setMode(2,2)", "zzmo:=setMode(5,2)", "zzmo:=setMode(4,2)"])
def test_lint_accepts_the_documented_setmode_lines(line):
    """CONV §5: the four mode lines of the conventions."""
    assert lint(["Local zzmo", line, "Return zza"]) == []


@pytest.mark.parametrize("line", ["zzmo:=setMode(2,zza)", "zzmo:=setMode({2,1})", "zzmo:=setMode(5,3)",
                                  "zzmo:=setMode(9,1)"])
def test_lint_rejects_other_setmode_forms(line):
    """CONV §5 / RG p.164: literal mode and setting integers of the supported table only."""
    assert lint(["Local zzmo", line, "Return zza"]) != []


# ---- §7 and §1 --------------------------------------------------------------------------
def test_lint_error_strings_start_with_fehler_colon():
    """CONV §7: 'Return "Fehler: <German explanation>"'."""
    assert lint(['Return "Fehler ohne Doppelpunkt"']) != []
    assert lint(['Return "Fehler: Radius muss positiv sein"']) == []


def test_lint_accepts_optional_metadata_keys():
    """CONV §1: 'Optional: ## spalten: A | B | C (column titles ...), ## hinweis: ... (one extra line of
    user help)'."""
    assert lint(["Return zza"], meta_extra=["## spalten: Jahr | Zinsen | Rest"]) == []
    assert lint(["Return zza"], meta_extra=["## hinweis: x darf keinen Wert haben"]) == []


def test_lint_rejects_unknown_metadata_key():
    """CONV §1: only the listed metadata keys exist."""
    assert lint(["Return zza"], meta_extra=["## autor: ich"]) != []


@pytest.mark.parametrize("key", ["name", "gruppe", "syntax", "kurz", "beispiel", "param"])
def test_lint_required_metadata_keys(key):
    """CONV §1: 'Required keys: name, gruppe, syntax, kurz, one param: line per parameter, beispiel'."""
    text = "\n".join(ln for ln in _source(["Return zza"]).splitlines() if not ln.startswith(f"## {key}:")) + "\n"
    assert lint_text(text) != []


def test_lint_kurz_length():
    """CONV §1: 'kurz ≤ 70 characters'."""
    text = _source(["Return zza"])
    assert lint_text(text.replace("## kurz: Probe", "## kurz: " + "k" * 70)) == []
    assert lint_text(text.replace("## kurz: Probe", "## kurz: " + "k" * 71)) != []


def test_lint_define_line_format():
    """CONV §1: 'Line 1 of code: Define LibPub <name>(<params>)=Func (Func on the SAME line as Define)'."""
    text = _source(["Return zza"])
    for bad in ("Define probe(zza)=Func", "Define LibPriv probe(zza)=Func", "Define LibPub probe(zza)=\nFunc",
                "Define LibPub probe(zza)=Prgm"):
        assert lint_text(text.replace("Define LibPub probe(zza)=Func", bad)) != [], bad


def test_lint_comment_line_rules():
    """CONV §1: 'Line 2 of code: exactly one comment line starting with ©: ©<syntax>: <short help> (≤ 80
    chars) ... NO other comments anywhere in the code.'"""
    text = _source(["Return zza"])
    assert lint_text(text.replace("©probe(a): Probe\n", "")) != []                              # missing
    assert lint_text(text.replace("©probe(a): Probe", "©probe(a): " + "h" * 70)) != []          # > 80 chars
    assert lint_text(text.replace("©probe(a): Probe", "©nur Text")) != []                       # not the syntax
    assert lint_text(text.replace("Return zza", "Return zza ©Kommentar")) != []                 # second comment
    assert lint_text(text.replace("Return zza", "©noch einer\nReturn zza")) != []


def test_lint_last_line_and_blank_lines():
    """CONV §1: 'Last line: EndFunc ... no blank lines'."""
    text = _source(["Return zza"])
    assert lint_text(text.replace("Return zza\n", "Return zza\n\n")) != []
    assert lint_text(text + "zza:=1\n") != []
