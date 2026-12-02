"""Whitelisted distribution and finance built-ins (scipy / closed formulas).

All results are decimal numbers.  Argument orders are those of the Reference
Guide; rates of the finance functions are in PERCENT (RG p.196 table of TVM
arguments: I = annual interest rate, PpY and CpY default to 1 independently,
PmtAt 0 = end / 1 = beginning of each period).  The cash-flow sign convention
(money received > 0, paid < 0) is confirmed by the guide's examples, e.g.
tvmFV(120,5,0,-500,12,12) = 77641.1 (RG p.195).

Optional arguments can only be omitted at the end; the calculator's empty
argument form (``f(a,,b)``) is not supported.

Argument cases that the guide does not define are refused (NotEmulated)
instead of answered with a guess: lowBound > upBound, non-integer XVal or
bounds of the discrete distributions, one list bound mixed with one number,
Area 0 or 1 of the inverse distributions, λ = 0, several possible interest
rates.  Interval probabilities are computed from the survival function in the
upper tail, so that tiny tail probabilities keep their relative accuracy.
"""
from __future__ import annotations

import math
from typing import Any, Callable

import sympy as sp
from scipy import optimize
from scipy import stats as st

from .errors import NotEmulated, CalcError
from .registry import builtin
from .values import CalcList


def _f(it, v: Any, what: str) -> float:
    return it.m.as_real(v, what)


def _out(it, x: float) -> sp.Basic:
    if x != x:
        return sp.nan
    return it.m.settle(sp.Float(x, 15))


def _each(it, fn: Callable[..., float], *args: Any) -> Any:
    """Apply ``fn`` to numbers; list arguments (equal length) give a list."""
    lists = [a for a in args if isinstance(a, CalcList)]
    if not lists:
        return _out(it, fn(*[_f(it, a, "argument") for a in args]))
    if len({len(x) for x in lists}) != 1:
        raise CalcError(240, "list arguments")
    return CalcList(_out(it, fn(*[_f(it, a.items[i] if isinstance(a, CalcList) else a, "argument") for a in args]))
                  for i in range(len(lists[0])))


def _trials(it, n: Any) -> int:
    k = it.m.as_int(n, "n")
    if k < 0:
        raise CalcError(260, "number of trials must be ≥ 0")
    return k


def _prob(it, p: Any) -> float:
    q = _f(it, p, "p")
    if not 0 <= q <= 1:
        raise CalcError(260, "probability must be between 0 and 1")
    return q


def _whole(x: float, what: str) -> int:
    """Value of a discrete random variable: must be a whole number (anything else is not documented)."""
    if x != x or x in (math.inf, -math.inf) or x != math.floor(x):
        raise NotEmulated(f"{what} = {x} of a discrete distribution is not a whole number (not documented)")
    return int(x)


def _same_kind(lo: Any, up: Any, name: str) -> None:
    """"number if lowBound and upBound are numbers, list if lowBound and upBound are lists"."""
    if isinstance(lo, CalcList) != isinstance(up, CalcList):
        raise NotEmulated(f"{name} with one list bound and one number (not documented)")


def _interval(cdf: Callable[[float], float], sf: Callable[[float], float], lo: float, up: float,
              upper_tail: bool) -> float:
    """P(lo < X ≤ up) without cancellation: survival functions in the upper tail."""
    return sf(lo) - sf(up) if upper_tail else cdf(up) - cdf(lo)


def _ordered(lo: float, up: float, name: str) -> None:
    if lo > up:
        raise NotEmulated(f"{name} with lowBound > upBound (the guide defines the probability between the "
                          "bounds only)")


@builtin("binomPdf", ["binomPdf(n,p)", "binomPdf(n,p,XVal)"], (2, 3), 20, "stat")
def _binompdf(it, n, p, x=None):
    """P(X=XVal); without XVal the list of P(X=0..n).  XVal may be a list (whole numbers)."""
    k, q = _trials(it, n), _prob(it, p)
    if x is None:
        return CalcList(_out(it, float(st.binom.pmf(i, k, q))) for i in range(k + 1))
    return _each(it, lambda v: float(st.binom.pmf(_whole(v, "XVal"), k, q)), x)


def _discrete_range(dist, lo: float, up: float, name: str) -> float:
    a, b = _whole(lo, "lowBound"), _whole(up, "upBound")
    _ordered(a, b, name)
    below = float(dist.cdf(a - 1))
    return float(_interval(dist.cdf, dist.sf, a - 1, b, below > 0.5))


@builtin("binomCdf", ["binomCdf(n,p)", "binomCdf(n,p,lowBound,upBound)", "binomCdf(n,p,upBound)"], (2, 4), 20, "stat")
def _binomcdf(it, n, p, a=None, b=None):
    """P(lowBound≤X≤upBound) (both inclusive, whole numbers, lowBound ≤ upBound); with one bound
    P(0≤X≤upBound); without bounds the list of P(X≤0..n)."""
    k, q = _trials(it, n), _prob(it, p)
    dist = st.binom(k, q)
    if a is None:
        return CalcList(_out(it, float(dist.cdf(i))) for i in range(k + 1))
    if b is None:
        return _each(it, lambda up: float(dist.cdf(_whole(up, "upBound"))), a)
    _same_kind(a, b, "binomCdf")
    return _each(it, lambda lo, up: _discrete_range(dist, lo, up, "binomCdf"), a, b)


def _sigma(it, s: Any) -> float:
    v = _f(it, s, "σ")
    if v <= 0:
        raise CalcError(260, "σ must be > 0")
    return v


@builtin("normPdf", "normPdf(XVal[,μ[,σ]])", (1, 3), 125, "stat")
def _normpdf(it, x, mu=sp.Integer(0), sigma=sp.Integer(1)):
    """Density of the normal distribution (defaults μ=0, σ=1)."""
    m, s = _f(it, mu, "μ"), _sigma(it, sigma)
    return _each(it, lambda v: float(st.norm.pdf(v, m, s)), x)


def _continuous_range(dist, centre: float, lo: float, up: float, name: str) -> float:
    _ordered(lo, up, name)
    return float(_interval(dist.cdf, dist.sf, lo, up, lo > centre))


@builtin("normCdf", "normCdf(lowBound,upBound[,μ[,σ]])", (2, 4), 125, "stat")
def _normcdf(it, lo, up, mu=sp.Integer(0), sigma=sp.Integer(1)):
    """P(lowBound≤X≤upBound), lowBound ≤ upBound; use -infinity as lowBound for P(X≤upBound)."""
    m, s = _f(it, mu, "μ"), _sigma(it, sigma)
    _same_kind(lo, up, "normCdf")
    dist = st.norm(m, s)
    return _each(it, lambda a, b: _continuous_range(dist, m, a, b, "normCdf"), lo, up)


def _area(it, a: Any) -> float:
    v = _f(it, a, "Area")
    if not 0 <= v <= 1:
        raise CalcError(260, "Area must be between 0 and 1")
    if v in (0.0, 1.0):
        raise NotEmulated(f"inverse distribution for Area = {v:g} (the result ∓infinity is not documented)")
    return v


@builtin("invNorm", "invNorm(Area[,μ[,σ]])", (1, 3), 95, "stat")
def _invnorm(it, area, mu=sp.Integer(0), sigma=sp.Integer(1)):
    """x with P(X≤x) = Area (left tail), 0 < Area < 1."""
    return _out(it, float(st.norm.ppf(_area(it, area), _f(it, mu, "μ"), _sigma(it, sigma))))


def _df(it, df: Any) -> float:
    v = _f(it, df, "df")
    if v <= 0:
        raise CalcError(260, "df must be > 0")
    return v


@builtin("tPdf", "tPdf(XVal,df)", 2, 192, "stat")
def _tpdf(it, x, df):
    """Density of the Student-t distribution."""
    d = _df(it, df)
    return _each(it, lambda v: float(st.t.pdf(v, d)), x)


@builtin("tCdf", "tCdf(lowBound,upBound,df)", 3, 187, "stat")
def _tcdf(it, lo, up, df):
    """P(lowBound≤T≤upBound), lowBound ≤ upBound; use -infinity as lowBound for P(T≤upBound)."""
    d = _df(it, df)
    _same_kind(lo, up, "tCdf")
    dist = st.t(d)
    return _each(it, lambda a, b: _continuous_range(dist, 0.0, a, b, "tCdf"), lo, up)


@builtin("invt", "invt(Area,df)", 2, 95, "stat")
def _invt(it, area, df):
    """t with P(T≤t) = Area (left tail), 0 < Area < 1."""
    return _out(it, float(st.t.ppf(_area(it, area), _df(it, df))))


def _lam(it, lam: Any) -> float:
    v = _f(it, lam, "λ")
    if v < 0:
        raise CalcError(260, "λ must be > 0")
    if v == 0:
        raise NotEmulated("Poisson distribution with mean λ = 0 (not documented)")
    return v


@builtin("poissPdf", "poissPdf(λ,XVal)", 2, 133, "stat")
def _poisspdf(it, lam, x):
    """P(X=XVal) for the Poisson distribution with mean λ > 0 (XVal: whole numbers)."""
    m = _lam(it, lam)
    return _each(it, lambda v: float(st.poisson.pmf(_whole(v, "XVal"), m)), x)


@builtin("poissCdf", ["poissCdf(λ,lowBound,upBound)", "poissCdf(λ,upBound)"], (2, 3), 132, "stat")
def _poisscdf(it, lam, a, b=None):
    """P(lowBound≤X≤upBound) (inclusive, whole numbers, lowBound ≤ upBound); with one bound P(0≤X≤upBound)."""
    m = _lam(it, lam)
    dist = st.poisson(m)
    if b is None:
        return _each(it, lambda up: float(dist.cdf(_whole(up, "upBound"))), a)
    _same_kind(a, b, "poissCdf")
    return _each(it, lambda lo, up: _discrete_range(dist, lo, up, "poissCdf"), a, b)


# ------------------------------------------------------------------ finance
def _period_rate(i_percent: float, ppy: float, cpy: float) -> float:
    base = 1 + i_percent / (100.0 * cpy)
    if base <= 0:
        raise CalcError(260, "the interest rate per compounding period must be greater than -100 %")
    return base ** (cpy / ppy) - 1


def _growth(n: float, i: float) -> float:
    """(1+i)^n, overflow-safe (inf instead of an OverflowError)."""
    try:
        return math.exp(n * math.log1p(i))
    except OverflowError:
        return math.inf


def _tvm_equation(n: float, i: float, pv: float, pmt: float, fv: float, at: int) -> float:
    """PV·(1+i)^N + Pmt·(1+i·PmtAt)·((1+i)^N−1)/i + FV (= 0 for consistent values)."""
    if i == 0:
        return pv + pmt * n + fv
    g = _growth(n, i)
    return pv * g + pmt * (1 + i * at) * (g - 1) / i + fv


def _tvm_scaled(n: float, i: float, pv: float, pmt: float, fv: float, at: int) -> float:
    """The TVM equation divided by (1+i)^N for i > 0 (same zeros and signs, no overflow for large N)."""
    if i <= 0:
        return _tvm_equation(n, i, pv, pmt, fv, at)
    d = _growth(-n, i)
    return pv + pmt * (1 + i * at) * (1 - d) / i + fv * d


def _tvm_tail(it, tail: tuple) -> tuple[float, float, int]:
    """PpY and CpY are "integer > 0" (RG p.196 table), PmtAt is 0 (end) or 1 (beginning)."""
    ppy = it.m.as_int(tail[0], "PpY") if len(tail) > 0 else 1
    cpy = it.m.as_int(tail[1], "CpY") if len(tail) > 1 else 1
    at = it.m.as_int(tail[2], "PmtAt") if len(tail) > 2 else 0
    if ppy <= 0 or cpy <= 0 or at not in (0, 1):
        raise CalcError(260, "PpY and CpY must be integers > 0, PmtAt 0 or 1")
    return float(ppy), float(cpy), at


@builtin("tvmFV", "tvmFV(N,I,PV,Pmt[,PpY[,CpY[,PmtAt]]])", (4, 7), 195, "finance")
def _tvmfv(it, n, i, pv, pmt, *tail):
    """Future value."""
    ppy, cpy, at = _tvm_tail(it, tail)
    r = _period_rate(_f(it, i, "I"), ppy, cpy)
    return _out(it, -_tvm_equation(_f(it, n, "N"), r, _f(it, pv, "PV"), _f(it, pmt, "Pmt"), 0.0, at))


@builtin("tvmPV", "tvmPV(N,I,Pmt,FV[,PpY[,CpY[,PmtAt]]])", (4, 7), 196, "finance")
def _tvmpv(it, n, i, pmt, fv, *tail):
    """Present value."""
    ppy, cpy, at = _tvm_tail(it, tail)
    r, nn = _period_rate(_f(it, i, "I"), ppy, cpy), _f(it, n, "N")
    return _out(it, -_tvm_equation(nn, r, 0.0, _f(it, pmt, "Pmt"), _f(it, fv, "FV"), at) / (1 + r) ** nn)


@builtin("tvmPmt", "tvmPmt(N,I,PV,FV[,PpY[,CpY[,PmtAt]]])", (4, 7), 196, "finance")
def _tvmpmt(it, n, i, pv, fv, *tail):
    """Amount of each payment."""
    ppy, cpy, at = _tvm_tail(it, tail)
    r, nn, p, f = _period_rate(_f(it, i, "I"), ppy, cpy), _f(it, n, "N"), _f(it, pv, "PV"), _f(it, fv, "FV")
    if nn == 0:
        raise CalcError(260, "N must not be 0")
    if r == 0:
        return _out(it, -(p + f) / nn)
    g = (1 + r) ** nn
    return _out(it, -(p * g + f) * r / ((1 + r * at) * (g - 1)))


@builtin("tvmN", "tvmN(I,PV,Pmt,FV[,PpY[,CpY[,PmtAt]]])", (4, 7), 195, "finance")
def _tvmn(it, i, pv, pmt, fv, *tail):
    """Number of payment periods."""
    ppy, cpy, at = _tvm_tail(it, tail)
    r, p, m, f = _period_rate(_f(it, i, "I"), ppy, cpy), _f(it, pv, "PV"), _f(it, pmt, "Pmt"), _f(it, fv, "FV")
    if r == 0:
        if m == 0:
            raise CalcError(260, "tvmN: no payment and no interest")
        return _out(it, -(p + f) / m)
    c = m * (1 + r * at) / r
    if c + p == 0 or (c - f) / (c + p) <= 0:
        raise CalcError(260, "tvmN: no solution for these cash flows")
    return _out(it, math.log((c - f) / (c + p)) / math.log(1 + r))


def _sign_roots(g: Callable[[float], float], grid: list[float]) -> list[float]:
    """Zeros of g located by sign changes on a grid (zeros at grid points counted once)."""
    roots: list[float] = []
    values = [g(x) for x in grid]
    for (a, fa), (b, fb) in zip(zip(grid, values), zip(grid[1:], values[1:])):
        if fa == 0:
            roots.append(a)
        elif fb != 0 and (fa > 0) != (fb > 0) and math.isfinite(fa) and math.isfinite(fb):
            roots.append(optimize.brentq(g, a, b, xtol=1e-16, rtol=1e-15))
    if values[-1] == 0:
        roots.append(grid[-1])
    out: list[float] = []
    for r in roots:
        if not out or abs(r - out[-1]) > 1e-12 * max(1.0, abs(r)):
            out.append(r)
    return out


_RATE_GRID = [-0.99 + 0.01 * k for k in range(0, 99)] + [0.0] + [0.0001 * 1.05 ** k for k in range(0, 260)]


@builtin("tvmI", "tvmI(N,PV,Pmt,FV[,PpY[,CpY[,PmtAt]]])", (4, 7), 195, "finance")
def _tvmi(it, n, pv, pmt, fv, *tail):
    """Interest rate per year in percent.  The rate per payment period is searched between -99 % and
    +3000 %; if the cash flows allow several rates (or none) the calculator's answer is not documented
    and the call is refused."""
    ppy, cpy, at = _tvm_tail(it, tail)
    nn, p, m, f = _f(it, n, "N"), _f(it, pv, "PV"), _f(it, pmt, "Pmt"), _f(it, fv, "FV")
    scale = max(abs(p), abs(m), abs(f), 1e-300)

    def g(r: float) -> float:
        v = _tvm_scaled(nn, r, p, m, f, at)
        return 0.0 if abs(v) < 1e-13 * scale and r == 0.0 else v

    roots = _sign_roots(g, _RATE_GRID)
    if len(roots) != 1:
        raise NotEmulated(f"tvmI with {len(roots)} possible rates (the calculator's choice is not documented)")
    return _out(it, 100.0 * cpy * ((1 + roots[0]) ** (ppy / cpy) - 1))


def _cash_flows(it, cf0: Any, cflist: Any, freq: Any, grouped: bool = False) -> list:
    """All cash flows in order (CF0 first); ``grouped``: (amount, count) pairs instead."""
    if not isinstance(cflist, CalcList):
        raise CalcError(90, "CFList")
    flows = [_f(it, x, "cash flow") for x in cflist.items]
    if freq is None:
        counts = [1] * len(flows)
    else:
        if not isinstance(freq, CalcList) or len(freq) != len(flows):
            raise CalcError(240, "CFFreq")
        counts = [it.m.as_int(x, "CFFreq element") for x in freq.items]
        if any(not 0 < c < 10000 for c in counts):
            raise CalcError(260, "CFFreq elements must be positive integers < 10000")
    if grouped:
        return [(_f(it, cf0, "CF0"), 1)] + list(zip(flows, counts))
    out = [_f(it, cf0, "CF0")]
    for x, c in zip(flows, counts):
        out += [x] * c
    return out


@builtin("npv", "npv(InterestRate,CF0,CFList[,CFFreq])", (3, 4), 127, "finance")
def _npv(it, rate, cf0, cflist, freq=None):
    """Net present value; InterestRate in percent per period, CF0 at time 0 undiscounted."""
    q = 1 + _f(it, rate, "InterestRate") / 100.0
    if q <= 0:
        raise CalcError(260, "InterestRate must be > -100")
    return _out(it, sum(cf / q ** t for t, cf in enumerate(_cash_flows(it, cf0, cflist, freq))))


def _flow_groups(it, cf0: Any, cflist: Any, freq: Any) -> tuple[float, list[tuple[float, int, int]]]:
    """CF0 and the groups (amount, first period − 1, count) of consecutive equal cash flows."""
    flows = _cash_flows(it, cf0, cflist, freq, grouped=True)
    groups, start = [], 0
    for amount, count in flows[1:]:
        groups.append((amount, start, count))
        start += count
    return flows[0][0], groups


@builtin("irr", "irr(CF0,CFList[,CFFreq])", (2, 3), 95, "finance")
def _irr(it, cf0, cflist, freq=None):
    """Internal rate of return in percent (rate per period between -99 % and +100000 %).  With several
    solutions the calculator's choice is not documented, so that case is refused."""
    c0, groups = _flow_groups(it, cf0, cflist, freq)
    total = sum(c for _, _, c in groups)

    def g(r: float) -> float:
        """Net present value for r > 0, future value for r ≤ 0 (same sign and zeros, no overflow)."""
        if r == 0:
            return c0 + sum(a * c for a, _, c in groups)
        if r > 0:
            return c0 + sum(a * _growth(-s, r) * (1 - _growth(-c, r)) / r for a, s, c in groups)
        return c0 * _growth(total, r) + sum(a * _growth(total - s - c, r) * (_growth(c, r) - 1) / r
                                             for a, s, c in groups)

    grid = [-0.99 + 0.01 * k for k in range(0, 99)] + [0.0] + [0.0001 * 1.05 ** k for k in range(0, 330)]
    roots = _sign_roots(g, grid)
    if not roots:
        raise CalcError(260, "irr: no real solution")
    if len(roots) > 1:
        raise NotEmulated(f"irr with {len(roots)} real solutions")
    return _out(it, 100.0 * roots[0])


@builtin("mirr", "mirr(financeRate,reinvestRate,CF0,CFList[,CFFreq])", (4, 5), 115, "finance")
def _mirr(it, finance, reinvest, cf0, cflist, freq=None):
    """Modified internal rate of return in percent: negative flows discounted at financeRate,
    positive flows compounded at reinvestRate to the end."""
    flows = _cash_flows(it, cf0, cflist, freq)
    n = len(flows) - 1
    qf, qr = 1 + _f(it, finance, "financeRate") / 100.0, 1 + _f(it, reinvest, "reinvestRate") / 100.0
    pv_neg = sum(cf / qf ** t for t, cf in enumerate(flows) if cf < 0)
    fv_pos = sum(cf * qr ** (n - t) for t, cf in enumerate(flows) if cf > 0)
    if pv_neg == 0 or fv_pos == 0 or n == 0:
        raise CalcError(260, "mirr needs positive and negative cash flows")
    return _out(it, 100.0 * ((fv_pos / -pv_neg) ** (1.0 / n) - 1))


@builtin("eff", "eff(nominalRate,CpY)", 2, 59, "finance")
def _eff(it, nominal, cpy):
    """Annual effective rate (percent) from a nominal rate with CpY compounding periods."""
    c = _f(it, cpy, "CpY")
    if c <= 0:
        raise CalcError(260, "CpY must be > 0")
    base = 1 + _f(it, nominal, "nominalRate") / (100.0 * c)
    if base <= 0:
        raise CalcError(260, "nominalRate/CpY must be greater than -100")
    return _out(it, 100.0 * (base ** c - 1))


@builtin("nom", "nom(effectiveRate,CpY)", 2, 123, "finance")
def _nom(it, effective, cpy):
    """Nominal rate (percent) from an annual effective rate with CpY compounding periods."""
    c = _f(it, cpy, "CpY")
    if c <= 0:
        raise CalcError(260, "CpY must be > 0")
    base = 1 + _f(it, effective, "effectiveRate") / 100.0
    if base <= 0:
        raise CalcError(260, "effectiveRate must be greater than -100")
    return _out(it, 100.0 * c * (base ** (1.0 / c) - 1))
