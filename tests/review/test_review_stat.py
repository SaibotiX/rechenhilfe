"""Independent review of the emulator: STATISTICS, PROBABILITY, FINANCE.

Every test cites the page of the device's reference guide (RG)
(EN, printed page numbers) whose text or
screenshot example it encodes.  Reference values that are not printed in the
guide are computed here independently of the emulator's implementation
(``math.comb`` sums, ``math.erfc``, mpmath quadrature, period-by-period cash
flow simulation, ``fractions``) - never with the scipy calls the emulator uses.

Tests marked ``FINDING`` in their docstring are expected to fail until the
emulator is fixed; they are the regression tests for the fix.
"""
from __future__ import annotations

import math
import statistics
import sys
from fractions import Fraction
from pathlib import Path

import mpmath as mp
import pytest
from scipy import optimize

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from emulator import Calculator, NotEmulated, CalcError, CalcList, CalcMatrix, to_float  # noqa: E402

INF = "∞"          # the calculator's infinity character


# --------------------------------------------------------------------------- helpers
def ev(text: str, **modes):
    """Evaluate entry-line text in a fresh calculator (Radian, Auto, Real by default)."""
    return Calculator(**modes).eval(text)


def num(text: str, **modes) -> float:
    v = to_float(ev(text, **modes))
    assert isinstance(v, float), f"{text} -> {v!r} is not real"
    return v


def nums(text: str, **modes) -> list[float]:
    v = ev(text, **modes)
    assert isinstance(v, CalcList), f"{text} -> {v!r} is not a list"
    return [to_float(x) for x in v.items]


def row(text: str, **modes) -> list[float]:
    """Numeric values of a one-row matrix result."""
    v = ev(text, **modes)
    assert isinstance(v, CalcMatrix), f"{text} -> {v!r} is not a matrix"
    assert len(v.rows) == 1, f"{text} -> {v!r} is not a row vector"
    return [to_float(x) for x in v.rows[0]]


def shown(text: str, **modes) -> str:
    """Result as displayed by the emulator (Float 6), with an ASCII minus sign."""
    c = Calculator(**modes)
    return c.string(c.eval(text)).replace("−", "-")


def close(a: float, b: float, rel: float = 1e-10, abs_: float = 0.0) -> bool:
    return math.isclose(a, b, rel_tol=rel, abs_tol=abs_)


def is_decimal(v) -> bool:
    """True when the value is a decimal (floating-point) number, as opposed to an exact one."""
    import sympy as sp
    return isinstance(v, sp.Float)


# independent reference implementations -------------------------------------------------
def binom_pmf(n: int, p: float, k: int) -> float:
    return math.comb(n, k) * p ** k * (1 - p) ** (n - k) if 0 <= k <= n else 0.0


def binom_range(n: int, p: float, lo: int, up: int) -> float:
    return math.fsum(binom_pmf(n, p, k) for k in range(lo, up + 1))


def pois_pmf(lam: float, k: int) -> float:
    return math.exp(-lam) * lam ** k / math.factorial(k)


def phi(x: float) -> float:
    """Standard normal distribution function, via erfc (accurate in both tails)."""
    return 0.5 * math.erfc(-x / math.sqrt(2))


def t_pdf(x: float, df: float) -> float:
    return math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2)) * (1 + x * x / df) ** (-(df + 1) / 2)


def t_area(lo: float, up: float, df: float) -> float:
    return float(mp.quad(lambda x: mp.mpf(t_pdf(float(x), df)), [lo, 0, up] if lo < 0 < up else [lo, up]))


def period_rate(i_percent: float, ppy: int = 1, cpy: int = 1) -> float:
    return (1 + i_percent / (100 * cpy)) ** (cpy / ppy) - 1


def simulate(n: int, rate: float, pv: float, pmt: float, at: int) -> float:
    """Balance after n periods, cash-flow sign convention PV + payments + FV = 0 -> returns FV."""
    v = pv
    for _ in range(n):
        if at == 1:
            v = (v + pmt) * (1 + rate)
        else:
            v = v * (1 + rate) + pmt
    return -v


def npv_ref(rate_percent: float, flows: list[float]) -> float:
    q = 1 + rate_percent / 100
    return math.fsum(cf / q ** t for t, cf in enumerate(flows))


LISTS = "list1:={6000,-8000,2000,-3000}:list2:={2,2,2,1}:"
FLOWS = [5000, 6000, 6000, -8000, -8000, 2000, 2000, -3000]      # CF0 + list1 repeated by list2


# =========================================================================== mean
def test_mean_guide_decimal_list():
    """RG p.112 screenshot: mean({0.2,0,1,-0.3,0.4}) = 0.26."""
    assert shown("mean({0.2,0,1,-0.3,0.4})") == "0.26"


def test_mean_guide_freq_list_exact():
    """RG p.112 screenshot: mean({1,2,3},{3,2,1}) = 5/3 (exact, weighted by freqList)."""
    assert ev("mean({1,2,3},{3,2,1})") == Fraction(5, 3)
    assert shown("mean({1,2,3},{3,2,1})") == "5/3"


def test_mean_guide_matrix_decimal():
    """RG p.112 screenshot: mean([0.2,0;-1,3;0.4,-0.5]) = [-0.133333 0.833333] (row vector of column means)."""
    r = row("mean([0.2,0;-1,3;0.4,-0.5])")
    assert close(r[0], -0.4 / 3) and close(r[1], 2.5 / 3)


def test_mean_guide_matrix_exact():
    """RG p.112 screenshot: mean([1/5,0;-1,3;2/5,-1/2]) = [-2/15 5/6]."""
    v = ev("mean([1/5,0;-1,3;2/5,-1/2])")
    assert [Fraction(int(x.p), int(x.q)) for x in v.rows[0]] == [Fraction(-2, 15), Fraction(5, 6)]


def test_mean_guide_matrix_with_freq_matrix():
    """RG p.112 screenshot: mean([1,2;3,4;5,6],[5,3;4,1;6,2]) = [47/15 11/3]."""
    v = ev("mean([1,2;3,4;5,6],[5,3;4,1;6,2])")
    assert [Fraction(int(x.p), int(x.q)) for x in v.rows[0]] == [Fraction(47, 15), Fraction(11, 3)]


def test_mean_exact_and_decimal_contagion():
    """RG p.112 '=> expression': exact data give an exact mean, one decimal element makes it decimal."""
    assert shown("mean({1,2,3,4})") == "5/2"
    assert shown("mean({1.,2,3,4})") == "2.5"


def test_mean_approximate_mode_is_decimal():
    """Approximate mode: every result is decimal (RG p.112 example evaluated in Approximate)."""
    v = ev("mean({1,2,3},{3,2,1})", calc="approx")
    assert is_decimal(v) and close(float(v), 5 / 3)


def test_mean_symbolic_elements():
    """RG p.112 '=> expression': mean of symbolic elements is (a+b+c)/3."""
    assert close(num("mean({a,b,c})|a=1.5 and b=-4 and c=10"), 2.5)


def test_mean_freq_list_dimension_mismatch_is_error():
    """RG p.112: 'Each freqList element counts ... the corresponding element in List' - sizes must agree."""
    with pytest.raises(CalcError):
        ev("mean({1,2,3},{1,2})")


def test_mean_too_many_arguments():
    """RG p.112: mean(List[, freqList]) has at most two arguments."""
    with pytest.raises(CalcError):
        ev("mean({1,2},{1,2},{1,2})")


def test_mean_requires_list_or_matrix():
    """RG p.112: the argument is a List or a Matrix."""
    with pytest.raises(CalcError):
        ev("mean(5)")


def test_mean_ignores_void_elements():
    """FINDING. RG p.112: 'Empty (void) elements are ignored'; RG p.253 lists mean among the functions that
    skip void elements.  mean({1,_,3}) = 2."""
    assert ev("mean({1,_,3})") == 2


# =========================================================================== median
def test_median_guide_list():
    """RG p.113 screenshot: median({0.2,0,1,-0.3,0.4}) = 0.2."""
    assert shown("median({0.2,0,1,-0.3,0.4})") == "0.2"


def test_median_guide_matrix():
    """RG p.113 screenshot: median([0.2,0;1,-0.3;0.4,-0.5]) = [0.4 -0.3]."""
    r = row("median([0.2,0;1,-0.3;0.4,-0.5])")
    assert close(r[0], 0.4) and close(r[1], -0.3)


def test_median_even_count_is_mean_of_middle_pair():
    """RG p.113: median of an even number of elements; exact data stay exact (5/2)."""
    assert shown("median({4,1,3,2})") == "5/2"


def test_median_with_freq_list():
    """RG p.113: 'Each freqList element counts the number of consecutive occurrences' -
    {1,2,3,4} with {1,1,1,3} is 1,2,3,4,4,4 -> 7/2."""
    data = [1, 2, 3, 4, 4, 4]
    assert ev("median({1,2,3,4},{1,1,1,3})") == Fraction(statistics.median(data)).limit_denominator()
    assert ev("median({3,1,2},{1,0,1})") == Fraction(5, 2)


def test_median_entries_must_be_numbers():
    """RG p.113 note: 'All entries in the list or matrix must simplify to numbers.'"""
    with pytest.raises(CalcError):
        ev("median({a,1,2})")


def test_median_guide_void_example():
    """FINDING. RG p.253 screenshot: median({1,2,_,_,3}) = 2 (void elements are ignored; also RG p.113 note)."""
    assert ev("median({1,2,_,_,3})") == 2


# =========================================================================== stDevPop
def test_stdevpop_guide_symbolic():
    """RG p.179 screenshot: stDevPop({a,b,c}) = sqrt(2*(a^2-a*(b+c)+b^2-b*c+c^2))/3."""
    a, b, c = 1.3, -2.0, 7.0
    want = math.sqrt(2 * (a * a - a * (b + c) + b * b - b * c + c * c)) / 3
    assert close(num("stDevPop({a,b,c})|a=1.3 and b=-2 and c=7"), want)


def test_stdevpop_guide_exact():
    """RG p.179 screenshot: stDevPop({1,2,5,-6,3,-2}) = sqrt(465)/6."""
    assert close(num("stDevPop({1,2,5,-6,3,-2})"), math.sqrt(465) / 6, 1e-14)
    assert not is_decimal(ev("stDevPop({1,2,5,-6,3,-2})"))            # exact root, not a decimal


def test_stdevpop_guide_freq_list():
    """RG p.179 screenshot: stDevPop({1.3,2.5,-6.4},{3,2,5}) = 4.11107."""
    assert shown("stDevPop({1.3,2.5,-6.4},{3,2,5})") == "4.11107"
    data = [1.3] * 3 + [2.5] * 2 + [-6.4] * 5
    assert close(num("stDevPop({1.3,2.5,-6.4},{3,2,5})"), statistics.pstdev(data), 1e-12)


def test_stdevpop_guide_matrix():
    """RG p.180 screenshot: stDevPop([1,2,5;-3,0,1;5,7,3]) = [4*sqrt(6)/3 sqrt(78)/3 2*sqrt(6)/3]."""
    r = row("stDevPop([1,2,5;-3,0,1;5,7,3])")
    want = [4 * math.sqrt(6) / 3, math.sqrt(78) / 3, 2 * math.sqrt(6) / 3]
    assert all(close(x, y, 1e-14) for x, y in zip(r, want))


def test_stdevpop_guide_matrix_with_freq_matrix():
    """RG p.180 screenshot: stDevPop([-1.2,5.3;2.5,7.3;6,-4],[4,2;3,3;1,7]) = [2.52608 5.21506]."""
    r = row("stDevPop([-1.2,5.3;2.5,7.3;6,-4],[4,2;3,3;1,7])")
    assert [round(x, 5) for x in r] == [2.52608, 5.21506]


def test_stdevpop_needs_two_elements():
    """RG p.179 note: 'List must have at least two elements.'"""
    with pytest.raises(CalcError):
        ev("stDevPop({5})")


def test_stdevpop_matrix_needs_two_rows():
    """RG p.180 note: 'Matrix1 must have at least two rows.'"""
    with pytest.raises(CalcError):
        ev("stDevPop([1,2,3])")


def test_stdevpop_ignores_void_elements():
    """FINDING. RG p.179 note: 'Empty (void) elements are ignored' (also RG p.253).
    stDevPop({1,_,3,5}) = stDevPop({1,3,5}) = sqrt(8/3)."""
    assert close(num("stDevPop({1,_,3,5})"), math.sqrt(8 / 3), 1e-14)


# =========================================================================== stDevSamp
def test_stdevsamp_guide_symbolic():
    """RG p.180 screenshot: stDevSamp({a,b,c}) = sqrt(3*(a^2-a*(b+c)+b^2-b*c+c^2))/3."""
    a, b, c = 1.3, -2.0, 7.0
    want = math.sqrt(3 * (a * a - a * (b + c) + b * b - b * c + c * c)) / 3
    assert close(num("stDevSamp({a,b,c})|a=1.3 and b=-2 and c=7"), want)


def test_stdevsamp_guide_exact():
    """RG p.180 screenshot: stDevSamp({1,2,5,-6,3,-2}) = sqrt(62)/2."""
    assert close(num("stDevSamp({1,2,5,-6,3,-2})"), math.sqrt(62) / 2, 1e-14)


def test_stdevsamp_guide_freq_list():
    """RG p.180 screenshot: stDevSamp({1.3,2.5,-6.4},{3,2,5}) = 4.33345."""
    assert shown("stDevSamp({1.3,2.5,-6.4},{3,2,5})") == "4.33345"
    data = [1.3] * 3 + [2.5] * 2 + [-6.4] * 5
    assert close(num("stDevSamp({1.3,2.5,-6.4},{3,2,5})"), statistics.stdev(data), 1e-12)


def test_stdevsamp_guide_matrix():
    """RG p.180 screenshot: stDevSamp([1,2,5;-3,0,1;5,7,3]) = [4 sqrt(13) 2]."""
    r = row("stDevSamp([1,2,5;-3,0,1;5,7,3])")
    assert all(close(x, y, 1e-14) for x, y in zip(r, [4, math.sqrt(13), 2]))


def test_stdevsamp_guide_matrix_with_freq_matrix():
    """RG p.180 screenshot: stDevSamp([-1.2,5.3;2.5,7.3;6,-4],[4,2;3,3;1,7]) = [2.7005 5.44695]."""
    r = row("stDevSamp([-1.2,5.3;2.5,7.3;6,-4],[4,2;3,3;1,7])")
    assert [round(x, 5) for x in r] == [2.70050, 5.44695]


def test_stdevsamp_needs_two_elements():
    """RG p.180 note: 'List must have at least two elements.'"""
    with pytest.raises(CalcError):
        ev("stDevSamp({5})")


# =========================================================================== varPop
def test_varpop_guide_exact():
    """RG p.199 screenshot: varPop({5,10,15,20,25,30}) = 875/12."""
    assert ev("varPop({5,10,15,20,25,30})") == Fraction(875, 12)


def test_varpop_guide_times_decimal():
    """RG p.199 screenshot: Ans*1. = 72.9167."""
    assert shown("varPop({5,10,15,20,25,30})*1.") == "72.9167"


def test_varpop_with_freq_list():
    """RG p.199: varPop(List[, freqList]) - divisor is the number of data points."""
    data = [Fraction(1)] * 4 + [Fraction(3)] * 6 + [Fraction(5)] * 2
    assert ev("varPop({1,3,5},{4,6,2})") == statistics.pvariance(data)


def test_varpop_needs_two_elements():
    """RG p.199 note: 'List must contain at least two elements.'"""
    with pytest.raises(CalcError):
        ev("varPop({5})")


def test_varpop_matrix_form_is_not_documented():
    """FINDING. RG p.199 documents only varPop(List[, freqList]) (unlike varSamp, stDevPop, stDevSamp, mean and
    median, which each list a Matrix form).  The strict emulator must not accept the undocumented
    varPop(Matrix1[, freqMatrix]) (its WHITELIST.md claims that form is printed in the guide)."""
    with pytest.raises(CalcError):
        ev("varPop([1,2;3,4])")


def test_varpop_ignores_void_pairs():
    """FINDING. RG p.199: 'If an element in either list is empty (void), that element is ignored, and the
    corresponding element in the other list is also ignored.'  Data {1,5,7} with frequencies {1,2,1}."""
    data = [Fraction(1), Fraction(5), Fraction(5), Fraction(7)]
    assert ev("varPop({1,_,3,5,7},{1,1,_,2,1})") == statistics.pvariance(data)


# =========================================================================== varSamp
def test_varsamp_guide_symbolic():
    """RG p.199 screenshot: varSamp({a,b,c}) = (a^2-a*(b+c)+b^2-b*c+c^2)/3."""
    a, b, c = 1.3, -2.0, 7.0
    want = (a * a - a * (b + c) + b * b - b * c + c * c) / 3
    assert close(num("varSamp({a,b,c})|a=1.3 and b=-2 and c=7"), want)


def test_varsamp_guide_exact():
    """RG p.199 screenshot: varSamp({1,2,5,-6,3,-2}) = 31/2."""
    assert ev("varSamp({1,2,5,-6,3,-2})") == Fraction(31, 2)


def test_varsamp_guide_freq_list():
    """RG p.199 screenshot: varSamp({1,3,5},{4,6,2}) = 68/33."""
    assert ev("varSamp({1,3,5},{4,6,2})") == Fraction(68, 33)


def test_varsamp_guide_matrix():
    """RG p.200 screenshot: varSamp([1,2,5;-3,0,1;.5,.7,3]) = [4.75 1.03 4]."""
    r = row("varSamp([1,2,5;-3,0,1;.5,.7,3])")
    assert all(close(x, y, 1e-12) for x, y in zip(r, [4.75, 1.03, 4]))


def test_varsamp_guide_matrix_with_freq_matrix():
    """RG p.200 screenshot: varSamp([-1.1,2.2;3.4,5.1;-2.3,4.3],[6,3;2,4;5,1]) = [3.91731 2.08411]."""
    r = row("varSamp([-1.1,2.2;3.4,5.1;-2.3,4.3],[6,3;2,4;5,1])")
    assert [round(x, 5) for x in r] == [3.91731, 2.08411]


def test_varsamp_matrix_needs_two_rows():
    """RG p.200 note: 'Matrix1 must contain at least two rows.'"""
    with pytest.raises(CalcError):
        ev("varSamp([1,2,3])")


def test_statistics_of_cancelling_decimals_stay_decimal():
    """FINDING (low). Decimal data give a decimal result ('2.*pi -> 6.28319' contagion; all guide examples with
    decimal data print decimals, RG p.112/179).  mean({1.5,-1.5}) and stDevPop({1.5,1.5}) are 0. on the
    calculator, the emulator returns the exact integer 0 (0.5-0.5 collapses to an exact zero)."""
    assert shown("mean({1.5,-1.5})") == "0."
    assert shown("stDevPop({1.5,1.5})") == "0."


# =========================================================================== nCr
def test_ncr_guide_symbolic_pos_integer():
    """RG p.120 screenshot: nCr(z,3) = z*(z-2)*(z-1)/6 and Ans|z=5 = 10."""
    assert ev("nCr(z,3)|z=5") == 10
    assert close(num("nCr(z,3)|z=7.5"), 7.5 * 5.5 * 6.5 / 6)


def test_ncr_guide_symbolic_both():
    """RG p.120 screenshot: nCr(z,c) = z!/(c!*(z-c)!) and Ans/nPr(z,c) = 1/c!."""
    assert ev("nCr(z,c)|z=7 and c=3") == 35
    assert ev("(nCr(z,c)/nPr(z,c))|c=4") == Fraction(1, 24)


def test_ncr_guide_lists():
    """RG p.120 screenshot: nCr({5,4,3},{2,4,2}) = {10,1,3}."""
    assert nums("nCr({5,4,3},{2,4,2})") == [10, 1, 3]


def test_ncr_guide_matrices():
    """RG p.121 screenshot: nCr([6,5;4,3],[2,2;2,2]) = [15,10;6,3]."""
    v = ev("nCr([6,5;4,3],[2,2;2,2])")
    assert [[int(x) for x in r] for r in v.rows] == [[15, 10], [6, 3]]


def test_ncr_zero_gives_one():
    """RG p.120: nCr(Expr, 0) => 1."""
    assert ev("nCr(z,0)") == 1 and ev("nCr(5,0)") == 1 and ev("nCr(0,0)") == 1


def test_ncr_negative_integer_gives_zero():
    """RG p.120: nCr(Expr, negInteger) => 0."""
    assert ev("nCr(z,-2)") == 0 and ev("nCr(5,-1)") == 0


def test_ncr_pos_integer_rule_beyond_n():
    """RG p.120: nCr(Expr, posInteger) => Expr*(Expr-1)...(Expr-posInteger+1)/posInteger! -
    so nCr(5,7) = 0, nCr(-2,3) = -4, nCr(5/2,2) = 15/8."""
    assert ev("nCr(5,7)") == 0
    assert ev("nCr(-2,3)") == -4
    assert ev("nCr(5/2,2)") == Fraction(15, 8)


def test_ncr_non_integer_second_argument():
    """RG p.120: nCr(Expr, nonInteger) => Expr!/((Expr-nonInteger)!*nonInteger!)."""
    want = math.gamma(6) / (math.gamma(3.5) * math.gamma(3.5))
    assert close(num("nCr(5,2.5)"), want, 1e-12)
    assert close(num("nCr(5,5/2)"), want, 1e-12)


@pytest.mark.parametrize("n,k", [(5, 2), (10, 10), (45, 6), (52, 5), (100, 50), (20, 0)])
def test_ncr_integers_match_math_comb(n, k):
    """RG p.120: for integers Expr1 >= Expr2 >= 0 nCr is the binomial coefficient (exact integer)."""
    assert int(ev(f"nCr({n},{k})")) == math.comb(n, k)


def test_ncr_list_size_mismatch_is_error():
    """RG p.121: 'The arguments must be the same size list.'"""
    with pytest.raises(CalcError):
        ev("nCr({5,4},{2})")


def test_ncr_decimal_argument_gives_decimal_result():
    """FINDING (low). Auto mode: a decimal argument gives a decimal result (the guide's decimal contagion,
    e.g. RG p.199 'Ans*1.' = 72.9167).  nCr(5,2.) is 10. on the calculator; the emulator returns the exact
    integer 10 (and exact 20 for nPr(5,2.))."""
    assert shown("nCr(5.,2)") == "10."
    assert shown("nCr(5,2.)") == "10."
    assert shown("nPr(5,2.)") == "20."


# =========================================================================== nPr
def test_npr_guide_symbolic_pos_integer():
    """RG p.126 screenshot: nPr(z,3) = z*(z-2)*(z-1) and Ans|z=5 = 60."""
    assert ev("nPr(z,3)|z=5") == 60
    assert close(num("nPr(z,3)|z=7.5"), 7.5 * 6.5 * 5.5)


def test_npr_guide_negative_integer():
    """RG p.126 screenshot: nPr(z,-3) = 1/((z+1)*(z+2)*(z+3))."""
    assert ev("nPr(z,-3)|z=1") == Fraction(1, 24)
    assert ev("nPr(5,-2)") == Fraction(1, 42)


def test_npr_guide_symbolic_both():
    """RG p.126 screenshot: nPr(z,c) = z!/(z-c)! and Ans*nPr(z-c,-c) = 1."""
    assert ev("nPr(z,c)|z=5 and c=2") == 20
    assert ev("nPr(z,c)*nPr(z-c,-c)") == 1


def test_npr_guide_lists():
    """RG p.126 screenshot: nPr({5,4,3},{2,4,2}) = {20,24,6}."""
    assert nums("nPr({5,4,3},{2,4,2})") == [20, 24, 6]


def test_npr_guide_matrices():
    """RG p.127 screenshot: nPr([6,5;4,3],[2,2;2,2]) = [30,20;12,6]."""
    v = ev("nPr([6,5;4,3],[2,2;2,2])")
    assert [[int(x) for x in r] for r in v.rows] == [[30, 20], [12, 6]]


def test_npr_zero_gives_one():
    """RG p.126: nPr(Expr, 0) => 1."""
    assert ev("nPr(z,0)") == 1 and ev("nPr(5,0)") == 1


def test_npr_pos_integer_rule_beyond_n():
    """RG p.126: nPr(Expr, posInteger) => Expr*(Expr-1)...(Expr-posInteger+1): nPr(3,5) = 0, nPr(-3,2) = 12."""
    assert ev("nPr(3,5)") == 0
    assert ev("nPr(-3,2)") == 12


def test_npr_non_integer_second_argument():
    """RG p.126: nPr(Expr, nonInteger) => Expr!/(Expr-nonInteger)!."""
    assert close(num("nPr(5,2.5)"), math.gamma(6) / math.gamma(3.5), 1e-12)


@pytest.mark.parametrize("n,k", [(5, 2), (10, 3), (10, 10), (30, 7)])
def test_npr_integers_match_math_perm(n, k):
    """RG p.126: for integers Expr1 >= Expr2 >= 0 nPr is the number of permutations (exact integer)."""
    assert int(ev(f"nPr({n},{k})")) == math.perm(n, k)


def test_ncr_npr_arity():
    """RG p.120/126: exactly two arguments."""
    for text in ("nCr(5)", "nCr(5,2,1)", "nPr(5)", "nPr(5,2,1)"):
        with pytest.raises(CalcError):
            ev(text)


# =========================================================================== binomPdf
@pytest.mark.parametrize("n,p,k", [(5, 0.25, 3), (45, 0.07, 0), (45, 0.07, 1), (10, 0.5, 10), (20, 0.3, 0), (1, 0.4, 1)])
def test_binompdf_number(n, p, k):
    """RG p.20: binomPdf(n,p,XVal) => number, probability of exactly XVal successes."""
    assert close(num(f"binomPdf({n},{p},{k})"), binom_pmf(n, p, k), 1e-12)


def test_binompdf_two_arguments_gives_list_from_zero():
    """RG p.20: binomPdf(n,p) => list (P(X=0), ..., P(X=n): n+1 elements)."""
    r = nums("binomPdf(6,0.3)")
    assert len(r) == 7
    assert all(close(x, binom_pmf(6, 0.3, k), 1e-12) for k, x in enumerate(r))
    assert close(math.fsum(r), 1.0, 1e-12)


def test_binompdf_list_xval_gives_list():
    """RG p.20: 'list if XVal is a list'."""
    r = nums("binomPdf(4,0.5,{0,1,2})")
    assert all(close(x, y, 1e-12) for x, y in zip(r, [0.0625, 0.25, 0.375]))


def test_binompdf_exact_arguments_give_decimal():
    """RG p.20: the result is a number - distribution functions return decimals even for exact input."""
    v = ev("binomPdf(5,1/4,3)")
    assert is_decimal(v) and close(float(v), 90 / 1024, 1e-12)


def test_binompdf_p_one_and_zero():
    """RG p.20: probability p of success - degenerate cases p=0 and p=1."""
    assert close(num("binomPdf(5,1,5)"), 1.0) and close(num("binomPdf(5,0,0)"), 1.0)
    assert num("binomPdf(5,1,4)") == 0.0


def test_binompdf_invalid_probability():
    """RG p.20: p is a probability - values outside 0..1 are a domain error."""
    for text in ("binomPdf(5,1.5,2)", "binomPdf(5,-0.1,2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_binompdf_invalid_trials():
    """RG p.20: n is the number of trials - a non-integer or negative n is an error."""
    for text in ("binomPdf(5.5,0.5,2)", "binomPdf(-1,0.5)"):
        with pytest.raises(CalcError):
            ev(text)


def test_binompdf_symbolic_argument_is_error():
    """RG p.20: numeric function - an undefined symbol must not produce a number."""
    with pytest.raises(CalcError):
        ev("binomPdf(5,0.5,x)")


def test_binompdf_arity():
    """RG p.20: two or three arguments."""
    for text in ("binomPdf(5)", "binomPdf(5,0.5,1,2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_binompdf_name_is_case_insensitive():
    """Basic names are not case sensitive (binompdf( typed in lower case is the same function)."""
    assert close(num("binompdf(5,0.25,3)"), binom_pmf(5, 0.25, 3), 1e-12)


# =========================================================================== binomCdf
def test_binomcdf_three_arguments_is_zero_to_upper():
    """RG p.20: binomCdf(n,p,upBound) for P(0<=X<=upBound)."""
    assert close(num("binomCdf(5,0.25,3)"), binom_range(5, 0.25, 0, 3), 1e-12)
    assert close(num("binomCdf(45,0.07,3)"), binom_range(45, 0.07, 0, 3), 1e-12)
    assert close(num("binomCdf(10,0.5,10)"), 1.0, 1e-12)


def test_binomcdf_four_arguments_inclusive_bounds():
    """RG p.20: binomCdf(n,p,lowBound,upBound) = P(lowBound<=X<=upBound), both bounds included
    ('For P(X<=upBound), set lowBound=0')."""
    assert close(num("binomCdf(5,0.25,4,5)"), binom_range(5, 0.25, 4, 5), 1e-12)
    assert close(num("binomCdf(45,0.07,4,8)"), binom_range(45, 0.07, 4, 8), 1e-12)
    assert close(num("binomCdf(10,0.5,3,3)"), binom_pmf(10, 0.5, 3), 1e-12)
    assert close(num("binomCdf(10,0.5,0,4)"), num("binomCdf(10,0.5,4)"), 1e-14)


def test_binomcdf_two_arguments_gives_cumulative_list():
    """RG p.20: binomCdf(n,p) => list (P(X<=0), ..., P(X<=n))."""
    r = nums("binomCdf(6,0.3)")
    assert len(r) == 7
    assert all(close(x, binom_range(6, 0.3, 0, k), 1e-12) for k, x in enumerate(r))


def test_binomcdf_list_bounds_give_list():
    """RG p.20: 'list if lowBound and upBound are lists' / 'list if upBound is a list'."""
    r = nums("binomCdf(10,0.5,{1,2},{3,4})")
    assert all(close(x, y, 1e-12) for x, y in zip(r, [binom_range(10, 0.5, 1, 3), binom_range(10, 0.5, 2, 4)]))
    r = nums("binomCdf(10,0.5,{1,2})")
    assert all(close(x, y, 1e-12) for x, y in zip(r, [binom_range(10, 0.5, 0, 1), binom_range(10, 0.5, 0, 2)]))


def test_binomcdf_complement_identity():
    """RG p.20: P(X>=k) = binomCdf(n,p,k,n) = 1 - binomCdf(n,p,k-1)."""
    assert close(num("binomCdf(20,0.3,8,20)"), 1 - binom_range(20, 0.3, 0, 7), 1e-12)
    assert close(num("1-binomCdf(5,0.25,3)"), binom_range(5, 0.25, 4, 5), 1e-12)


def test_binomcdf_agrees_with_sum_of_pdf_list():
    """RG p.20 + p.182: sum(binomPdf(45,0.07),1,4) = binomCdf(45,0.07,3) (list element 1 is P(X=0))."""
    assert close(num("sum(binomPdf(45,0.07),1,4)"), num("binomCdf(45,0.07,3)"), 1e-12)


def test_binomcdf_list_bounds_size_mismatch():
    """RG p.20: list bounds are paired element by element - different sizes are an error."""
    with pytest.raises(CalcError):
        ev("binomCdf(20,0.3,{1,2},{3})")


def test_binomcdf_arity():
    """RG p.20: two, three or four arguments."""
    for text in ("binomCdf(10)", "binomCdf(10,0.5,0,10,1)"):
        with pytest.raises(CalcError):
            ev(text)


def test_binomcdf_usable_inside_func():
    """RG p.20 '=> number': the function can be used in a Func (library use case 'at least k successes')."""
    assert close(num("Define bk(n,p,k)=Func:Return binomCdf(n,p,k,n):EndFunc:bk(10,0.5,8)"),
                 binom_range(10, 0.5, 8, 10), 1e-12)


def test_binomcdf_upper_tail_is_accurate():
    """FINDING (low). RG p.20: binomCdf(n,p,lowBound,upBound) is P(lowBound<=X<=upBound).
    P(20<=X<=100) for n=100, p=0.01 is 2.49442E-20; the emulator computes cdf(up)-cdf(low-1) = 1-1 = 0."""
    want = binom_range(100, 0.01, 20, 100)
    assert want > 0
    assert close(num("binomCdf(100,0.01,20,100)"), want, 1e-6)


def test_binomcdf_reversed_bounds_is_not_a_negative_probability():
    """FINDING (low). RG p.20 defines binomCdf only as the probability P(lowBound<=X<=upBound).  With
    lowBound>upBound the emulator returns cdf(up)-cdf(low-1) = -0.65625, a negative 'probability' that the
    guide does not document; it must refuse (NotEmulated / error) or return 0 for the empty range."""
    try:
        v = num("binomCdf(10,0.5,7,3)")
    except CalcError:
        return
    assert v >= 0


# =========================================================================== normPdf
def test_normpdf_defaults():
    """RG p.125: normPdf(XVal[,mu[,sigma]]) - defaults mu=0, sigma=1."""
    assert close(num("normPdf(0)"), 1 / math.sqrt(2 * math.pi), 1e-12)
    assert close(num("normPdf(1.2)"), math.exp(-0.72) / math.sqrt(2 * math.pi), 1e-12)


def test_normpdf_argument_order_mu_then_sigma():
    """RG p.125: normPdf(XVal,mu,sigma) - mu is the 2nd, sigma the 3rd argument."""
    want = math.exp(-((1 - 2) / 3) ** 2 / 2) / (3 * math.sqrt(2 * math.pi))
    assert close(num("normPdf(1,2,3)"), want, 1e-12)
    assert close(num("normPdf(1,2)"), math.exp(-0.5) / math.sqrt(2 * math.pi), 1e-12)


def test_normpdf_list_xval():
    """RG p.125: 'list if XVal is a list'."""
    r = nums("normPdf({0,1},0,1)")
    assert close(r[0], 0.3989422804014327, 1e-12) and close(r[1], 0.24197072451914337, 1e-12)


def test_normpdf_sigma_must_be_positive():
    """RG p.125: sigma is a standard deviation - sigma <= 0 is a domain error."""
    for text in ("normPdf(1,0,0)", "normPdf(1,0,-1)"):
        with pytest.raises(CalcError):
            ev(text)


# =========================================================================== normCdf
def test_normcdf_argument_order_low_up_mu_sigma():
    """RG p.125: normCdf(lowBound,upBound[,mu[,sigma]])."""
    want = phi((110 - 100) / 15) - phi((90 - 100) / 15)
    assert close(num("normCdf(90,110,100,15)"), want, 1e-12)
    assert shown("normCdf(90,110,100,15)") == "0.495015"


def test_normcdf_defaults_standard_normal():
    """RG p.125: mu default=0, sigma default=1."""
    assert close(num("normCdf(-1,1)"), phi(1) - phi(-1), 1e-12)
    assert close(num("normCdf(-1.96,1.96)"), 0.9500042097035591, 1e-12)
    assert close(num("normCdf(0,1,5)"), phi(-4) - phi(-5), 1e-9)       # 3 arguments: mu given, sigma=1


def test_normcdf_minus_infinity_lower_bound():
    """RG p.125: 'For P(X <= upBound), set lowBound = -infinity.'"""
    assert close(num(f"normCdf(-{INF},120,100,15)"), phi(20 / 15), 1e-12)
    assert close(num("normCdf(-infinity,120,100,15)"), phi(20 / 15), 1e-12)      # RG p.254 shortcut 'infinity'
    assert close(num(f"normCdf(-{INF},0)"), 0.5, 1e-14)


def test_normcdf_plus_infinity_upper_bound():
    """RG p.125: probability between lowBound and upBound; upBound = infinity gives the upper tail."""
    assert close(num(f"normCdf(90,{INF},100,15)"), 1 - phi(-10 / 15), 1e-12)
    assert close(num(f"normCdf(-{INF},{INF})"), 1.0, 1e-14)


def test_normcdf_huge_finite_bound_equals_infinite_bound():
    """RG p.125 / distribution wizard default -9E999: a huge finite lower bound gives the same value."""
    assert close(num("normCdf(-9ᴇ999,120,100,15)"), phi(20 / 15), 1e-12)
    assert close(num("normCdf(-1000,-0.54,0,1)"), phi(-0.54), 1e-12)


def test_normcdf_list_bounds():
    """RG p.125: 'list if lowBound and upBound are lists'."""
    r = nums("normCdf({-1,-2},{1,2})")
    assert close(r[0], phi(1) - phi(-1), 1e-12) and close(r[1], phi(2) - phi(-2), 1e-12)


def test_normcdf_sigma_must_be_positive():
    """RG p.125: sigma is a standard deviation - sigma <= 0 is a domain error."""
    with pytest.raises(CalcError):
        ev("normCdf(0,1,0,0)")


def test_normcdf_arity():
    """RG p.125: two to four arguments."""
    for text in ("normCdf(1)", "normCdf(0,1,0,1,2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_normcdf_symbolic_bound_is_error():
    """RG p.125 '=> number': an undefined symbol as bound must not give a number."""
    with pytest.raises(CalcError):
        ev("normCdf(a,1)")


def test_normcdf_same_in_all_modes():
    """RG p.125: the result does not depend on angle mode, Auto/Approximate or complex format."""
    want = phi(20 / 15)
    for modes in ({"angle": "deg"}, {"calc": "approx"}, {"cplx": "rect"}, {"angle": "grad", "calc": "approx"}):
        assert close(num(f"normCdf(-{INF},120,100,15)", **modes), want, 1e-12)


def test_normcdf_upper_tail_is_accurate():
    """FINDING (low). RG p.125: probability between lowBound and upBound.  P(X>8) for the standard normal
    distribution is 6.22096E-16; the emulator computes cdf(inf)-cdf(8) = 1-0.999... = 6.66134E-16 (7 % off)
    and returns 0 for normCdf(10,inf)."""
    assert close(num(f"normCdf(8,{INF})"), 0.5 * math.erfc(8 / math.sqrt(2)), 1e-6)
    assert close(num(f"normCdf(10,{INF})"), 0.5 * math.erfc(10 / math.sqrt(2)), 1e-6)


# =========================================================================== invNorm
def test_invnorm_left_tail_area_defaults():
    """RG p.95: invNorm(Area[,mu[,sigma]]) - inverse cumulative normal distribution (area to the left)."""
    assert close(num("invNorm(0.975)"), 1.959963984540054, 1e-10)
    assert close(num("invNorm(0.95)"), 1.6448536269514722, 1e-10)
    assert close(num("invNorm(0.5)"), 0.0, abs_=1e-14)
    assert num("invNorm(0.1)") < 0


def test_invnorm_argument_order_mu_then_sigma():
    """RG p.95: invNorm(Area,mu,sigma) = mu + sigma*z."""
    assert close(num("invNorm(0.9,6.84,1.55)"), 6.84 + 1.55 * 1.2815515655446004, 1e-10)
    assert close(num("invNorm(0.9,5)"), 5 + 1.2815515655446004, 1e-10)
    assert shown("invNorm(0.9,0,1)") == "1.28155"


def test_invnorm_inverts_normcdf():
    """RG p.95 + p.125: normCdf(-inf, invNorm(a,mu,sigma), mu, sigma) = a."""
    for a in (0.01, 0.3, 0.77, 0.999):
        assert close(num(f"normCdf(-{INF},invNorm({a},2,3),2,3)"), a, 1e-10)


def test_invnorm_area_outside_unit_interval():
    """RG p.95: Area is an area under the density curve - values outside 0..1 are a domain error."""
    for text in ("invNorm(1.2)", "invNorm(-0.1)"):
        with pytest.raises(CalcError):
            ev(text)


def test_invnorm_sigma_must_be_positive():
    """RG p.95: sigma <= 0 is a domain error."""
    with pytest.raises(CalcError):
        ev("invNorm(0.9,0,-1)")


# =========================================================================== tPdf / tCdf / invt
@pytest.mark.parametrize("x,df", [(0, 5), (1, 5), (-2.5, 3), (0.3, 1), (4, 30), (1.5, 2.5)])
def test_tpdf_number(x, df):
    """RG p.192: tPdf(XVal,df) - Student-t probability density."""
    assert close(num(f"tPdf({x},{df})"), t_pdf(x, df), 1e-11)


def test_tpdf_list_xval():
    """RG p.192: 'list if XVal is a list'."""
    r = nums("tPdf({0,1},5)")
    assert close(r[0], t_pdf(0, 5), 1e-11) and close(r[1], t_pdf(1, 5), 1e-11)


def test_tpdf_df_must_be_positive():
    """RG p.192: degrees of freedom df > 0."""
    with pytest.raises(CalcError):
        ev("tPdf(0,0)")


@pytest.mark.parametrize("lo,up,df", [(-1, 1, 10), (0, 2.228138852, 10), (-3, 0.5, 4), (1.55, 40, 14)])
def test_tcdf_argument_order_low_up_df(lo, up, df):
    """RG p.187: tCdf(lowBound,upBound,df) - probability between the bounds."""
    assert close(num(f"tCdf({lo},{up},{df})"), t_area(lo, up, df), 1e-9)


def test_tcdf_minus_infinity_lower_bound():
    """RG p.187: 'For P(X <= upBound), set lowBound = -infinity.'"""
    assert close(num(f"tCdf(-{INF},2.228138852,10)"), 0.975, 1e-8)
    assert close(num(f"tCdf(-{INF},0,7)"), 0.5, 1e-13)
    assert close(num(f"tCdf(-{INF},{INF},3)"), 1.0, 1e-13)


def test_tcdf_list_bounds():
    """RG p.187: 'list if lowBound and upBound are lists'."""
    r = nums("tCdf({-1,-2},{1,2},10)")
    assert close(r[0], t_area(-1, 1, 10), 1e-9) and close(r[1], t_area(-2, 2, 10), 1e-9)


def test_tcdf_arity_and_df():
    """RG p.187: exactly three arguments; df > 0."""
    for text in ("tCdf(0,1)", "tCdf(0,1,5,2)", "tCdf(0,1,-2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_invt_left_tail_area():
    """RG p.95: invt(Area,df) - inverse cumulative Student-t (area to the left); table values
    t(0.975;10) = 2.228139, t(0.95;5) = 2.015048, and the symmetric negative quantile."""
    assert close(num("invt(0.975,10)"), 2.2281388519649385, 1e-9)
    assert close(num("invt(0.95,5)"), 2.015048372669157, 1e-9)
    assert close(num("invt(0.025,11)"), -2.200985160082949, 1e-9)
    assert shown("invt(0.05,47)") == "-1.67793"


def test_invt_inverts_tcdf():
    """RG p.95 + p.187: tCdf(-inf, invt(a,df), df) = a."""
    for a, df in ((0.9, 7), (0.2, 3), (0.995, 25)):
        assert close(num(f"tCdf(-{INF},invt({a},{df}),{df})"), a, 1e-10)


def test_invt_domain():
    """RG p.95: Area is an area under the curve (0..1), df > 0."""
    for text in ("invt(1.5,3)", "invt(0.975,0)"):
        with pytest.raises(CalcError):
            ev(text)


# =========================================================================== poissPdf / poissCdf
@pytest.mark.parametrize("lam,k", [(3, 2), (3, 0), (0.5, 4), (12.5, 10)])
def test_poisspdf_argument_order_lambda_first(lam, k):
    """RG p.133: poissPdf(lambda,XVal) - mean first, then the value."""
    assert close(num(f"poissPdf({lam},{k})"), pois_pmf(lam, k), 1e-12)


def test_poisspdf_list_xval():
    """RG p.133: 'list if XVal is a list'."""
    r = nums("poissPdf(3,{0,1,2})")
    assert all(close(x, pois_pmf(3, k), 1e-12) for k, x in enumerate(r))


def test_poisscdf_two_arguments_is_zero_to_upper():
    """RG p.132: poissCdf(lambda,upBound) for P(0<=X<=upBound)."""
    assert close(num("poissCdf(3,2)"), math.fsum(pois_pmf(3, k) for k in range(3)), 1e-12)


def test_poisscdf_three_arguments_inclusive_bounds():
    """RG p.132: poissCdf(lambda,lowBound,upBound) = P(lowBound<=X<=upBound); 'For P(X<=upBound), set lowBound=0'."""
    assert close(num("poissCdf(3,1,2)"), pois_pmf(3, 1) + pois_pmf(3, 2), 1e-12)
    assert close(num("poissCdf(3,0,4)"), num("poissCdf(3,4)"), 1e-14)
    assert close(num("poissCdf(3,2,2)"), pois_pmf(3, 2), 1e-12)


def test_poisscdf_list_bounds():
    """RG p.132: 'list if lowBound and upBound are lists' / 'list if upBound is a list'."""
    r = nums("poissCdf(3,{0,1},{2,3})")
    assert close(r[0], math.fsum(pois_pmf(3, k) for k in (0, 1, 2)), 1e-12)
    assert close(r[1], math.fsum(pois_pmf(3, k) for k in (1, 2, 3)), 1e-12)
    r = nums("poissCdf(3,{1,2})")
    assert close(r[0], pois_pmf(3, 0) + pois_pmf(3, 1), 1e-12)


def test_poisson_negative_mean_is_error():
    """RG p.132/133: lambda is the mean of a Poisson distribution - negative values are a domain error."""
    for text in ("poissPdf(-1,0)", "poissCdf(-1,2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_poisscdf_arity():
    """RG p.132: two or three arguments."""
    for text in ("poissCdf(3)", "poissCdf(3,1,2,3)", "poissPdf(3)", "poissPdf(3,1,2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_poisscdf_upper_tail_is_accurate():
    """FINDING (low). RG p.132: poissCdf(lambda,lowBound,upBound) is P(lowBound<=X<=upBound).
    P(25<=X<=1000) for lambda=1 is 2.46642E-26; the emulator returns 1-1 = 0."""
    want = math.fsum(pois_pmf(1, k) for k in range(25, 80))
    assert close(num("poissCdf(1,25,1000)"), want, 1e-6)


# =========================================================================== tvm: guide examples
def test_tvmfv_guide_example():
    """RG p.195 screenshot: tvmFV(120,5,0,-500,12,12) = 77641.1 (money paid < 0, received > 0)."""
    assert shown("tvmFV(120,5,0,-500,12,12)") == "77641.1"


def test_tvmi_guide_example():
    """RG p.195 screenshot: tvmI(240,100000,-1000,0,12,12) = 10.5241 (annual rate in percent)."""
    assert shown("tvmI(240,100000,-1000,0,12,12)") == "10.5241"


def test_tvmn_guide_example():
    """RG p.195 screenshot: tvmN(5,0,-500,77641,12,12) = 120. (decimal result)."""
    assert shown("tvmN(5,0,-500,77641,12,12)") == "120."


def test_tvmpmt_guide_example():
    """RG p.196 screenshot: tvmPmt(60,4,30000,0,12,12) = -552.496."""
    assert shown("tvmPmt(60,4,30000,0,12,12)") == "-552.496"


def test_tvmpv_guide_example():
    """RG p.196 screenshot: tvmPV(48,4,-500,30000,12,12) = -3426.7."""
    assert shown("tvmPV(48,4,-500,30000,12,12)") == "-3426.7"


# --------------------------------------------------------------------------- tvm: independent checks
def test_tvmfv_annuity_due_script_example():
    """Math script: 200 at the BEGINNING of each of 18 years at 3 % -> 4823.37
    (RG p.196: PmtAt 1 = beginning; tvmFV(N,I,PV,Pmt,PpY,CpY,PmtAt))."""
    want = math.fsum(200 * 1.03 ** k for k in range(1, 19))
    assert close(num("tvmFV(18,3,0,-200,1,1,1)"), want, 1e-12)
    assert round(num("tvmFV(18,3,0,-200,1,1,1)"), 2) == 4823.37


def test_tvmfv_ordinary_annuity_year_end():
    """4000 at each year END for 7 years at 2.025 % (RG p.196: PmtAt default = end, PpY = CpY = 1 by default)."""
    want = math.fsum(4000 * 1.02025 ** k for k in range(7))
    assert close(num("tvmFV(7,2.025,0,-4000)"), want, 1e-12)
    assert close(num("tvmFV(7,2.025,0,-4000,1,1,0)"), want, 1e-12)
    assert round(want, 2) == 29759.59


def test_tvmfv_default_payment_at_end():
    """RG p.196: 'PmtAt ... default=end'.  Two payments of 100 at 10 %: end -> 210, beginning -> 231."""
    assert close(num("tvmFV(2,10,0,-100)"), 210.0, 1e-12)
    assert close(num("tvmFV(2,10,0,-100,1,1,1)"), 231.0, 1e-12)


def test_tvmfv_compound_interest_only():
    """RG p.195/196: tvmFV(N,I,PV,Pmt) with Pmt=0 is compound interest; the sign is opposite to PV."""
    assert close(num("tvmFV(10,5,-1000,0)"), 1000 * 1.05 ** 10, 1e-12)
    assert close(num("tvmFV(10,5,1000,0)"), -1000 * 1.05 ** 10, 1e-12)


def test_tvm_cpy_default_is_one_not_ppy():
    """RG p.196 table: 'PpY ... default=1', 'CpY ... default=1' - CpY does not follow PpY.
    12 monthly periods at 12 % p.a. with annual compounding give exactly 1120; with CpY=12 give 1126.83."""
    assert close(num("tvmFV(12,12,-1000,0,12)"), 1120.0, 1e-12)
    assert close(num("tvmFV(12,12,-1000,0,12,1)"), 1120.0, 1e-12)
    assert close(num("tvmFV(12,12,-1000,0,12,12)"), 1000 * 1.01 ** 12, 1e-12)


@pytest.mark.parametrize("n,i,pv,pmt,ppy,cpy,at", [
    (40, 6, 0, -100, 4, 12, 1), (40, 6, -2500, -100, 4, 12, 0), (36, 4.5, 20000, -550, 12, 12, 0),
    (15, 3.2, -1000, 250, 1, 2, 1), (24, 7, 5000, -300, 12, 4, 1), (10, 0, -1000, -100, 1, 1, 0)])
def test_tvmfv_matches_period_simulation(n, i, pv, pmt, ppy, cpy, at):
    """RG p.196 table of TVM arguments: I annual rate in percent, PpY payments per year, CpY compounding
    periods per year, PmtAt 0 = end / 1 = beginning.  Compared with a period-by-period simulation using the
    period rate (1+I/(100*CpY))^(CpY/PpY)-1."""
    want = simulate(n, period_rate(i, ppy, cpy), pv, pmt, at)
    assert close(num(f"tvmFV({n},{i},{pv},{pmt},{ppy},{cpy},{at})"), want, 1e-10, 1e-8)


@pytest.mark.parametrize("n,i,pmt,fv,ppy,cpy,at", [
    (48, 4, -500, 30000, 12, 12, 0), (9, 5.5, -2900, 0, 1, 1, 1), (40, 6, -100, 0, 4, 12, 1), (20, 3, 150, -5000, 2, 1, 0)])
def test_tvmpv_round_trip(n, i, pmt, fv, ppy, cpy, at):
    """RG p.196: tvmPV(N,I,Pmt,FV,PpY,CpY,PmtAt) - simulating N periods from the returned PV ends at FV."""
    pv = num(f"tvmPV({n},{i},{pmt},{fv},{ppy},{cpy},{at})")
    assert close(simulate(n, period_rate(i, ppy, cpy), pv, pmt, at), fv, 1e-9, 1e-6)


def test_tvmpv_script_example_annuity_due():
    """Math script p.61: present value of 9 payments of 2900 at the beginning of each year, 5.5 % -> 21270.24."""
    assert round(num("tvmPV(9,5.5,-2900,0,1,1,1)"), 2) == 21270.24
    want = math.fsum(2900 / 1.055 ** k for k in range(9))
    assert close(num("tvmPV(9,5.5,-2900,0,1,1,1)"), want, 1e-12)


@pytest.mark.parametrize("n,i,pv,fv,ppy,cpy,at", [
    (60, 4, 30000, 0, 12, 12, 0), (18, 3, 0, 5500, 1, 1, 1), (360, 4, 200000, 0, 12, 12, 0), (40, 6, -3000, 500, 4, 12, 1),
    (10, 0, 1000, 0, 1, 1, 0)])
def test_tvmpmt_round_trip(n, i, pv, fv, ppy, cpy, at):
    """RG p.196: tvmPmt(N,I,PV,FV,PpY,CpY,PmtAt) - simulating N periods with the returned payment ends at FV."""
    pmt = num(f"tvmPmt({n},{i},{pv},{fv},{ppy},{cpy},{at})")
    assert close(simulate(n, period_rate(i, ppy, cpy), pv, pmt, at), fv, 1e-9, 1e-6)


def test_tvmpmt_script_example():
    """Math script p.59: tvmPmt(18,3,0,5500,1,1,1) = -228.06 (payment is paid: negative)."""
    assert round(num("tvmPmt(18,3,0,5500,1,1,1)"), 2) == -228.06


@pytest.mark.parametrize("n,i,pv,pmt,ppy,cpy,at", [
    (120, 5, 0, -500, 12, 12, 0), (18, 3, 0, -200, 1, 1, 1), (40, 6, -3000, 100, 4, 12, 1), (25, 2.5, 10000, -400, 1, 1, 0),
    (10, 0, -1000, 100, 1, 1, 0)])
def test_tvmn_recovers_number_of_periods(n, i, pv, pmt, ppy, cpy, at):
    """RG p.195: tvmN(I,PV,Pmt,FV,PpY,CpY,PmtAt) - argument order I first; recovers N of a simulated plan."""
    fv = simulate(n, period_rate(i, ppy, cpy), pv, pmt, at)
    assert close(num(f"tvmN({i},{pv},{pmt},{fv!r},{ppy},{cpy},{at})"), n, 1e-8)


def test_tvmn_script_example():
    """Math script p.59: tvmN(3,0,-200,5500,1,1,1) = 19.90 (not rounded to an integer)."""
    assert round(num("tvmN(3,0,-200,5500,1,1,1)"), 2) == 19.90


@pytest.mark.parametrize("n,i,pv,pmt,ppy,cpy,at", [
    (240, 10.5, 100000, -900, 12, 12, 0), (18, 3, 0, -200, 1, 1, 1), (40, 6, -3000, 40, 4, 12, 1), (5, 6.2, -950, 50, 1, 1, 0),
    (10, 7, -1000, 0, 1, 1, 0), (12, 9, -1000, 0, 12, 1, 0), (60, 4.5, 20000, -100, 12, 2, 0)])
def test_tvmi_recovers_annual_rate(n, i, pv, pmt, ppy, cpy, at):
    """RG p.195: tvmI(N,PV,Pmt,FV,PpY,CpY,PmtAt) returns the interest rate PER YEAR in percent (nominal for
    CpY compounding periods); recovers I of a simulated plan.  Only plans whose cash flows change sign once
    are used (otherwise a second rate exists and the calculator's choice is not documented)."""
    fv = simulate(n, period_rate(i, ppy, cpy), pv, pmt, at)
    assert close(num(f"tvmI({n},{pv},{pmt},{fv!r},{ppy},{cpy},{at})"), i, 1e-8)


def test_tvmi_negative_rate():
    """RG p.195/196: I is a real number - 1000 shrinking to 500 in one period is -50 %."""
    assert close(num("tvmI(1,-1000,0,500)"), -50.0, 1e-9)


def test_tvmi_zero_rate():
    """FINDING (medium). RG p.195: tvmI calculates the interest rate per year.  A loan of 1000 repaid with
    10 payments of 100 has the unique rate 0 %.  The emulator counts the root 0 twice (grid point 0.0 and the
    separate g(0) test) and raises NotEmulated('tvmI with 2 possible rates')."""
    assert close(num("tvmI(10,1000,-100,0)"), 0.0, abs_=1e-9)
    assert close(num("tvmI(10,-1000,0,1000)"), 0.0, abs_=1e-9)


def test_tvmi_long_monthly_loan():
    """FINDING (medium). RG p.195: tvmI(N,PV,Pmt,FV,PpY,CpY).  A 30-year monthly loan (N=360; anything with
    N >= 249) makes the emulator's root scan overflow ((1+16.5)^N) and raise NotEmulated('internal emulator
    error (OverflowError ...)'), although the guide's own example with N=240 works."""
    rate = optimize.brentq(lambda r: 200000 * (1 + r) ** 360 - 1000 * ((1 + r) ** 360 - 1) / r, 1e-6, 0.05,
                           xtol=1e-16)
    assert close(num("tvmI(360,200000,-1000,0,12,12)"), 1200 * rate, 1e-8)


def test_tvm_results_are_decimal_in_auto_mode():
    """RG p.195/196 screenshots: results are decimal numbers (tvmN example prints '120.')."""
    for text in ("tvmFV(10,5,-1000,0)", "tvmPV(10,5,0,1000)", "tvmPmt(10,5,1000,0)", "tvmN(5,-1000,0,2000)",
                 "tvmI(10,-1000,0,2000)"):
        assert is_decimal(ev(text)), text


def test_tvm_same_in_approximate_and_degree_mode():
    """RG p.195: finance functions do not depend on the angle mode or Auto/Approximate."""
    want = math.fsum(200 * 1.03 ** k for k in range(1, 19))
    assert close(num("tvmFV(18,3,0,-200,1,1,1)", angle="deg", calc="approx"), want, 1e-12)


def test_tvm_usable_inside_func():
    """RG p.196 '=> value': usable in a Func (library use case: annuity of a loan)."""
    text = "Define rt(k,i,n)=Func:Local q:q:=tvmPmt(n,i,k,0,1,1,0):Return -q:EndFunc:rt(10000,5,10)"
    assert close(num(text), 10000 * 0.05 / (1 - 1.05 ** -10), 1e-12)


def test_tvm_arity():
    """RG p.195/196: four required arguments, at most seven."""
    for text in ("tvmFV(10,5,-1000)", "tvmFV(10,5,-1000,0,1,1,1,1)", "tvmPV(10,5,0)", "tvmPmt(10,5,1000)",
                 "tvmN(5,-1000,0)", "tvmI(10,-1000,0)", "tvmI(10,-1000,0,2000,1,1,0,0)"):
        with pytest.raises(CalcError):
            ev(text)


def test_tvm_pmtat_must_be_zero_or_one():
    """RG p.196 table: PmtAt 'integer (0=end, 1=beginning)'."""
    with pytest.raises(CalcError):
        ev("tvmFV(10,5,-1000,0,1,1,2)")


def test_tvm_ppy_cpy_must_be_positive():
    """RG p.196 table: PpY and CpY 'integer > 0'."""
    for text in ("tvmFV(10,5,-1000,0,0)", "tvmFV(10,5,-1000,0,1,0)", "tvmFV(10,5,-1000,0,-12,12)"):
        with pytest.raises(CalcError):
            ev(text)


def test_tvm_ppy_cpy_must_be_integers():
    """FINDING (medium). RG p.196 table: PpY 'integer > 0', CpY 'integer > 0'.  The emulator accepts
    tvmFV(10,5,-1000,0,1.5) and tvmFV(10,5,-1000,0,1,2.5) and returns a number."""
    for text in ("tvmFV(10,5,-1000,0,1.5)", "tvmFV(10,5,-1000,0,1,2.5)", "tvmPmt(10,5,1000,0,0.5,1)"):
        with pytest.raises(CalcError):
            ev(text)


def test_tvm_arguments_must_be_real_numbers():
    """RG p.196 table: every TVM argument is a real number - symbols and lists are errors."""
    for text in ("tvmFV(10,x,-1000,0)", "tvmFV({10,20},5,-1000,0)", "tvmPV(10,5,0,\"a\")"):
        with pytest.raises(CalcError):
            ev(text)


# =========================================================================== npv / irr / mirr
def test_npv_guide_example():
    """RG p.127 screenshot: list1:={6000,-8000,2000,-3000}, list2:={2,2,2,1}, npv(10,5000,list1,list2) = 4769.91."""
    assert shown(LISTS + "npv(10,5000,list1,list2)") == "4769.91"
    assert close(num(LISTS + "npv(10,5000,list1,list2)"), npv_ref(10, FLOWS), 1e-12)


def test_npv_rate_is_percent_and_cf0_undiscounted():
    """RG p.127: InterestRate 'over one period', CF0 'initial cash flow at time 0', CFList 'after the initial
    cash flow'.  npv(10,-1000,{1100}) = 0."""
    assert close(num("npv(10,-1000,{1100})"), 0.0, abs_=1e-9)
    assert close(num("npv(5.5,10000,{0,8000,0,6000})"), npv_ref(5.5, [10000, 0, 8000, 0, 6000]), 1e-12)
    assert round(num("npv(5.5,10000,{0,8000,0,6000})"), 2) == 22030.92            # Math script p.61


def test_npv_frequency_default_is_one():
    """RG p.127: CFFreq 'The default is 1'."""
    assert close(num("npv(8,-1000,{500,500,500})"), num("npv(8,-1000,{500,500,500},{1,1,1})"), 1e-14)
    assert close(num("npv(8,-1000,{500},{3})"), npv_ref(8, [-1000, 500, 500, 500]), 1e-12)


def test_npv_frequency_must_be_positive_integers_below_10000():
    """RG p.127: CFFreq values 'must be positive integers < 10,000'."""
    for text in ("npv(10,-1000,{500,500},{2,0})", "npv(10,-1000,{500,500},{2,1.5})", "npv(10,-1000,{500,500},{2,10000})",
                 "npv(10,-1000,{500,500},{2,-1})"):
        with pytest.raises(CalcError):
            ev(text)


def test_npv_cf0_must_be_real_number_and_cflist_a_list():
    """RG p.127: 'CF0 ... must be a real number', 'CFList is a list of cash flow amounts'."""
    for text in ("npv(10,{1},{500})", "npv(10,-1000,500)", "npv(10,x,{500})"):
        with pytest.raises(CalcError):
            ev(text)


def test_npv_arity():
    """RG p.127: npv(InterestRate,CF0,CFList[,CFFreq])."""
    for text in ("npv(10,-1000)", "npv(10,-1000,{1},{1},{1})"):
        with pytest.raises(CalcError):
            ev(text)


def test_irr_guide_example():
    """RG p.95 screenshot: irr(5000,list1,list2) = -4.64484."""
    assert shown(LISTS + "irr(5000,list1,list2)") == "-4.64484"
    r = num(LISTS + "irr(5000,list1,list2)")
    assert abs(npv_ref(r, FLOWS)) < 1e-6


@pytest.mark.parametrize("cf0,flows", [(-1000, [500, 500, 500]), (-1000, [0, 1210]), (-1000, [1100, 0]),
                                       (-5000, [1200, 1400, 1600, 1800]), (-1000, [100]), (-1000, [-500, 2000])])
def test_irr_is_the_rate_with_zero_npv(cf0, flows):
    """RG p.95 + p.127: irr is the rate (percent per period) at which npv(rate,CF0,CFList) = 0."""
    lst = "{" + ",".join(str(x) for x in flows) + "}"
    r = num(f"irr({cf0},{lst})")
    assert abs(npv_ref(r, [cf0] + flows)) < 1e-7
    assert abs(num(f"npv({r!r},{cf0},{lst})")) < 1e-7


def test_irr_with_frequency_list_equals_annuity_rate():
    """RG p.95: CFFreq groups consecutive equal cash flows.  100000 repaid by 240 payments of 1000 has the
    monthly rate tvmI(240,100000,-1000,0,12,12)/12 (RG p.195 example 10.5241 % p.a.)."""
    assert close(num("irr(-100000,{1000},{240})"), num("tvmI(240,100000,-1000,0,12,12)") / 12, 1e-8)
    assert close(num("irr(-1000,{500},{3})"), num("irr(-1000,{500,500,500})"), 1e-10)


def test_irr_frequency_must_be_positive_integers_below_10000():
    """RG p.95: CFFreq values 'must be positive integers < 10,000'; one frequency per cash flow."""
    for text in ("irr(-1000,{500,500},{1,0})", "irr(-1000,{500,500},{1,1.5})", "irr(-1000,{500,500},{1})",
                 "irr(-1000,{500,500},{1,10000})"):
        with pytest.raises(CalcError):
            ev(text)


def test_irr_arguments():
    """RG p.95: 'CF0 ... must be a real number', 'CFList is a list'."""
    for text in ("irr(-1000,500)", "irr(-1000,{500,x})", "irr(-1000)", "irr(-1000,{1},{1},{1})"):
        with pytest.raises(CalcError):
            ev(text)


def test_mirr_guide_example():
    """RG p.115 screenshot: mirr(4.65,12,5000,list1,list2) = 13.41608607."""
    assert close(num(LISTS + "mirr(4.65,12,5000,list1,list2)"), 13.41608607, 1e-9)


def test_mirr_independent_formula():
    """RG p.115: financeRate 'that you pay on the cash flow amounts', reinvestRate 'at which the cash flows
    are reinvested' (both in percent).  -1000, then 3 x 500: (FV of inflows at 12 % / 1000)^(1/3) - 1."""
    fv = 500 * 1.12 ** 2 + 500 * 1.12 + 500
    assert close(num("mirr(10,12,-1000,{500,500,500})"), 100 * ((fv / 1000) ** (1 / 3) - 1), 1e-12)
    pv = 1000 + 400 / 1.10 ** 2
    fv = 900 * 1.12 ** 2 + 800
    assert close(num("mirr(10,12,-1000,{900,-400,800})"), 100 * ((fv / pv) ** (1 / 3) - 1), 1e-12)


def test_mirr_arity():
    """RG p.115: mirr(financeRate,reinvestRate,CF0,CFList[,CFFreq])."""
    for text in ("mirr(10,12,-1000)", "mirr(10,12,-1000,{500},{1},{1})"):
        with pytest.raises(CalcError):
            ev(text)


# =========================================================================== eff / nom
def test_eff_guide_example():
    """RG p.59 screenshot: eff(5.75,12) = 5.90398."""
    assert shown("eff(5.75,12)") == "5.90398"
    assert close(num("eff(5.75,12)"), 100 * ((1 + 0.0575 / 12) ** 12 - 1), 1e-12)


def test_nom_guide_example():
    """RG p.123 screenshot: nom(5.90398,12) = 5.75."""
    assert shown("nom(5.90398,12)") == "5.75"
    assert close(num("nom(5.90398,12)"), 1200 * (1.0590398 ** (1 / 12) - 1), 1e-12)


def test_eff_nom_are_inverse():
    """RG p.59/123: eff converts nominal -> effective, nom effective -> nominal, same CpY."""
    for rate, cpy in ((12, 12), (3.5, 4), (8, 2), (6, 365)):
        assert close(num(f"nom(eff({rate},{cpy}),{cpy})"), rate, 1e-10)
    assert close(num("eff(12,12)"), 100 * (1.01 ** 12 - 1), 1e-12)
    assert close(num("eff(7,1)"), 7.0, 1e-12)


def test_eff_nom_cpy_must_be_positive():
    """RG p.59/123: 'CpY must be a real number > 0'."""
    for text in ("eff(5.75,0)", "eff(5.75,-1)", "nom(5,0)", "nom(5,-2)"):
        with pytest.raises(CalcError):
            ev(text)


def test_eff_nom_real_cpy_is_allowed():
    """RG p.59/123: CpY is 'a real number > 0' (not necessarily an integer, unlike the TVM CpY)."""
    assert close(num("eff(5.75,2.5)"), 100 * ((1 + 0.0575 / 2.5) ** 2.5 - 1), 1e-12)
    assert close(num("nom(5.75,2.5)"), 250 * (1.0575 ** (1 / 2.5) - 1), 1e-12)


def test_eff_nom_arguments_must_be_real_numbers():
    """RG p.59/123: 'nominalRate must be a real number' / 'effectiveRate must be a real number'."""
    for text in ("eff(x,2)", "eff({5,6},12)", "nom(x,2)", "eff(5)", "nom(5,2,1)"):
        with pytest.raises(CalcError):
            ev(text)
