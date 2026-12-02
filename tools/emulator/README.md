# emulator – strict emulator for the calculator's Basic subset

`emulator` executes the real sources of the MATHE library, written in the calculator's
Basic language, on a PC so that every function can be tested against independently
computed values. There is no calculator and no device emulator in this project, so the
emulator is deliberately **strict**: it accepts only constructs whose syntax and
semantics follow the documented behaviour of the device (its reference guide, cited as
`RG p.N`) and raises an error for everything else. Being too strict is acceptable; being too lenient would hide bugs that the
user later meets on the handheld.

Requirements: Python 3.12, `sympy`, `mpmath`, `scipy`, `numpy` (see `tools/requirements.txt`).

## Use from Python

```python
import sys; sys.path.insert(0, "tools")
from emulator import Calculator, to_float, calc_equal

calc = Calculator(angle="deg", calc="auto", cplx="real")   # document settings
calc.load("src/basic")                # lint + define every .bas function
t = calc.table(calc.eval("kreis(5,x,x)"))                  # {label: value}
assert calc_equal(t["Umfang u"], 31.41592653589793, 1e-12)
print(calc.string(t["Fläche A"]))                          # 25*π
print(to_float(calc.eval("sin(30)")))                      # 0.5
```

* `Calculator(angle="rad"|"deg"|"grad", calc="auto"|"approx", cplx="real"|"rect",
  zeros_order="asc"|"desc")`
* `.eval(text)` – evaluates entry-line text exactly as typed (statements separated by
  `:` or newlines); returns the last value, `None` for commands (`Define`, programs).
* `.load(path, form="newline"|"colon", lint=True)` – defines all `.bas` functions.
* `.table(value)`, `.string(value)`, `.set_inputs(...)` (answers for `Request`),
  `.output` (lines written by `Disp`, `Request`, `Text`).
* Values: sympy objects for numbers/expressions (`sympy.nan` = undef), Python `bool`
  and `str`, `CalcList`, `CalcMatrix`, `CalcRel` (unresolved relation such as `x=1`),
  `CalcLogic` (`x=1 or x=2`), `VOID` (the empty element `_`).
* `to_float(value)` converts numbers only. An exact trigonometric constant such as
  `sin(1)` or `arctan(2)` is stored mode-neutral (its meaning depends on the angle mode
  in force, exactly as on the calculator) and is therefore not a number for `to_float`;
  evaluate `approx(...)` in the calculator first. The vector checker does this under the
  modes of the document.
* Errors: `CalcError` (with the device error `code` where the guide documents one),
  `CalcSyntaxError`, `NotWhitelisted`, `NotEmulated` (the guide does not define the
  behaviour – the emulator refuses to guess). `.eval()` raises nothing else: any
  failure inside sympy/mpmath/scipy is reported as `NotEmulated` ("internal emulator
  error"), so a vector fails instead of ending in a traceback.

## Command line (run inside `tools/` or with `PYTHONPATH=tools`)

```
python -m emulator.cli lint src/basic                 # CONVENTIONS.md checks, file:line: rule: text
python -m emulator.cli eval 'kreis(5,x,x)' --src src/basic --angle deg
python -m emulator.cli vectors tests/vectors/*.json --src src/basic [--min-vectors 3]
python -m emulator.cli forms src/basic/p12_finanz/zinseszins.bas --form colon
python -m emulator.cli whitelist --write                # regenerate WHITELIST.md
python -m emulator.cli catalog CATALOG.md --write       # regenerate catalog_names.txt
```

`vectors` runs each vector under the global modes (Radian, Auto, Real),
(Degree, Approximate, Real) and (Degree, Auto, Rectangular), with zeros()/solve()
solutions in ascending and in descending order, and with both text forms of the
library (multi-line and `:`-joined) – 12 runs per vector, all must pass.
A vector file is validated before it runs: the `call` must be valid Basic and must
call the function named in `fn` (it may be wrapped, e.g. `geomittel({…})-1` or
`x:=5:liste(x)`; coverage is counted per `fn`), a tolerance must be a finite number
≥ 0, and a relative tolerance above 1 % is accepted only in a check that says
`"loose": true`.
The "descending" runs also perturb two other choices that the guide leaves open, so
that library code cannot depend on them: `nSolve` without a guess returns the root
farthest from the default start (instead of the nearest), and the arbitrary constant of
`deSolve` starts with `@c4` instead of `@c1`.

## Files

| File | Content |
|---|---|
| `lexer.py`, `parser.py` | tokens and AST; EOS precedence table of the guide (p.257) |
| `values.py` | value model, mode-neutral trig functions, `to_float`, `calc_equal` |
| `arith.py` | mode-aware arithmetic: decimal contagion, Approximate mode, angle modes, Real/Rectangular, comparisons |
| `evaluator.py` | statements, call frames, variable capture, `|` operator, `Calculator` |
| `builtins.py`, `cas.py`, `stats.py` | the whitelisted built-ins (`registry.py` holds the table) |
| `errors.py`, `modes.py` | `CalcError` with the device error codes; the getMode/setMode tables |
| `format.py` | `string()`, `format()`, result display |
| `library.py` | `.bas` files, metadata, the two installation text forms |
| `linter.py` | static checks of CONVENTIONS.md: semicolon matrices only, no prefix minus, no `@` shortcuts, label tables only in `Return` and only with 2 or 3 columns and a string literal at the start of every row, `getType` only against `"NUM"`, `\|` only with a literal global symbol, no Local as the variable of `seq`/`solve`/…, `spalten`/`hinweis` metadata |
| `vectors.py`, `cli.py` | test-vector runner and command line |
| `WHITELIST.md` | generated list of every accepted construct and built-in |
| `builtin_names.txt`, `catalog_names.txt` | built-in names of the device / function names fixed in CATALOG.md |

## How the modes are emulated

* **Auto**: exact arithmetic; a decimal number in an operation makes the numeric parts
  decimal (`2.*pi` → 6.28319, `0.5*x` stays `0.5*x`), and a result of decimal arithmetic
  stays decimal even when it is whole or zero (`2.5-2.5` → `0.`, `1.3*0` → `0.`,
  `nCr(5,2.)` → `10.`; `max`/`min` return their argument unchanged). **Approximate**:
  every numeric result is decimal. `approx()` and `exact()` override the mode.
* **Decimal numbers**: a decimal has 14 significant decimal digits and an exponent up to
  E999, and the emulator calculates with these decimal values, never with the binary
  floats that store them:
  - `+ - * / ^` on numbers use the exact decimal values of the operands and round the
    exact result once (`0.1+0.2-0.3` → `0.`, `1.001-1=0.001` → true,
    `1.0000000000001-1` → `1.E-13`, `floor(0.29*100)` → `29.`, `exact(0.1+0.2)` → 3/10);
    `sum`, `product` and `cumulativeSum` do the same;
  - a function of a decimal is evaluated at the exact decimal argument and rounded to
    14 digits (`fPart(100.1)` → `0.1`, `mod(2837.04,0.01)` → `0.`);
  - `approx()`, Approximate mode and an exact operand next to a decimal evaluate an exact
    constant bottom-up like a floating-point machine: constants and function values are
    calculated from the values of their operands, the arithmetic is decimal. Inside one
    such evaluation the values carry six guard digits (20 digits), so a well-conditioned
    expression gets its correctly rounded value (`approx(tan(3))` in Degree mode,
    `sqrt(2)*1.5`); cancellation beyond the guard digits shows as on the handheld
    (`approx(sqrt(10^20+1)-10^10)` → `0.`), and a sum that is smaller than the 14th digit
    of its largest term is `0.` (`approx(ln(6)-ln(2)-ln(3))` → `0.`, never noise such as
    4.7E-125). With an exact operand next to a decimal the numeric factors are combined
    exactly first, as the CAS does (`(pi/180)*180.` is `1.*pi`);
  - a tie is rounded away from zero, like `round()` and the display (the rounding rule
    of the device is not documented); a typed number with more than 14 digits is
    rounded the same way.

  The 14-digit format is the well-known format of the device's CAS engine; the reference guide
  does not state it. Stored decimals have exactly 14 digits and there are no guard digits
  between operations (`1/3.*3=1` is false here) – the emulator is a little more
  pessimistic than the handheld, whose guard digits are not documented. An overflow beyond E999 is refused, an
  underflow gives `0.`. Statistics, `dotP`, `crossP` and matrix arithmetic (product,
  power, inverse, `det`, `rref`, `ref`, `simult`) on decimal numbers are calculated exactly
  from the decimal values and rounded once at the end.
  Not decimal: the coefficient arithmetic that sympy performs inside symbolic products
  and CAS functions (`(1.1*x)*(1.1*x)`, `expand`, `factor`, `derivative` of expressions
  with decimal coefficients); sums and differences of like terms are decimal
  (`x+1.001-1` → `x+0.001`).
* **e^x**: `@e^x` is the exponential function and the same as `exp(x)` (RG p.59, p.65),
  also in Approximate mode, where the constant `@e` alone is the decimal 2.718281828459.
  A complex exponent is a Domain error outside Radian mode; in Radian mode
  `e^(a+b·i)` of decimals is `e^a·(cos(b)+i·sin(b))`, exact at multiples of π/2
  (`@e^(@i*pi)` → `-1.` in Approximate mode, like `sin(pi)` → `0.`).
* **Comparisons** (RG p.217): decimals are compared by their 14 digits. Exact constants
  (also with `sin`, `cos`, `arctan` …) are compared numerically; a difference that is
  numerically zero counts as zero only when it can be proved to be zero
  (`sin(1)^2+cos(1)^2=1` → true), otherwise the relation stays unresolved – never a
  guessed `true`/`false` (`arctan(2)+arctan(1/2)=pi/2` stays an equation and is error 20
  as an `If` condition). `=`, `/=`, `<`, `≤`, `>`, `≥` use the same decision.
* **Trigonometry of decimals** is evaluated from the exact angle: in Degree/Gradian mode
  whole quarter turns give exactly `0.`, `±1.` or undef (`cos(90.)` = `0.`, `tan(90.)` =
  undef); in Radian mode the same holds for arguments that equal a multiple of π/2 to
  their 14 digits (`cos(90°)` → `0.` in an approximate evaluation, RG p.230).
* **Angle**: `sin(x)` is stored mode-neutral and interpreted with the angle mode in force
  when it is evaluated – as on the calculator, a function that sets Radian mode
  differentiates the caller's `sin(x)` as a radian sine; in Degree mode the derivative of
  `sin(x)` is `π/180·cos(x)`.
* **Real**: a non-real result of real operands raises error 800 "Non-real result"
  (`sqrt()` and `ln()`: error 1100 "Non-real calculation", RG p.267/p.104; the split
  between the two codes is known from the guide for `sqrt`, `ln` and `log` only).
  Fractional powers of negative numbers: odd denominators use the real branch (also for
  the decimals `0.2` or `0.33333333333333`), even denominators and irrational exponents
  are non-real. The real branch is also used inside `limit`, definite integrals, `nInt`,
  `nSolve`, `tangentLine`, `nDerivative`, `avgRC`, `fMin`/`fMax`.
  **Rectangular**: complex results, principal branch (`(-8)^(1/3)` = 1+√3·i;
  `solve(x^(1/3)=-1,x)` = false).
* `setMode` changes last until the function returns; called functions inherit the
  caller's modes.

## Limits (see also the notes in WHITELIST.md)

* The results are mathematically equivalent to the calculator's, not textually
  identical: the device's automatic simplification and term order are not reproduced. Compare
  numerically or with the `equals` check, never by text (except `string(x)="x"`).
  The forms documented for the optional `Var` argument of `expand`, `factor`, `cFactor`,
  `comDenom` and `propFrac` (RG p.22, 27, 66-69, 139) are followed; `cFactor` without
  `Var` splits only the factors of the main variable (x, or the only variable), which is
  all the guide example shows.
* Decimal numbers follow the 14-digit decimal model described above (no guard digits
  between operations, ties away from zero); comparisons use these 14 digits.
* Not emulated (raises `NotEmulated`): periodic solution families (`n1`), arbitrary
  constants of systems, solve/zeros with a guess, non-linear inequalities,
  second-order `deSolve` and ODEs without an explicit, verified real solution, symbolic
  `when`/`piecewise` results, `ref()` with symbols, `sign(0)` (also inside an expression
  that is evaluated at a point), derivatives that would need a delta function
  (`d(sign(x),x)`, `d(abs(x),x,2)`), integrals whose result needs a case distinction or
  whose numeric value does not reach six significant digits, `fMin`/`fMax` of
  expressions with poles in the interval, arithmetic on equations (`(x=2)+1`,
  `expand(x^2=4)`; only `derivative` maps over both sides), bitwise logic, `Goto`/`Lbl`,
  indirection `#`, units (`_m`), Exact mode, Polar format, number bases, decimal
  overflow, voids inside matrix arithmetic, `Ans` inside functions, `format(Expr)`
  without a format string.
* Deliberately refused although plausible on the device, because the guides do not
  define the behaviour:
  - `expr|zzv=value` where `zzv` is a local/parameter; constraints joined by `or`
    (RG p.234 gives the syntax, the error table on p.264 calls it invalid);
  - a Local or a parameter that holds a number as the variable of `derivative`, `solve`,
    `zeros`, `seq`, `sumSeq` … (an unassigned Local is error 960; a parameter that holds
    the user's symbol is fine; a global variable with a stored value follows RG p.222
    for `derivative`/`integral`/`limit`, and is refused for `zeros`, `nSolve`, `fMin`,
    `fMax`);
  - list/matrix arguments where the guide documents `Expr1` only (`integral`,
    `propFrac`, `getNum`, `getDenom`, `tCollect`, `tExpand`, `nInt`), `varPop(Matrix)`,
    `polyRoots` of an unexpanded polynomial, `sumSeq`/`prodSeq` with non-integer bounds
    or with a closed form that needs functions the calculator does not have (harmonic
    numbers, zeta, gamma …), `sum`/`product` with Start > End;
  - statistics with non-integer frequencies or a frequency sum below 2;
  - distributions: lowBound > upBound, non-integer XVal/bounds of `binom…`/`poiss…`,
    one list bound mixed with a number, `invNorm`/`invt` for Area 0 or 1, λ = 0;
  - `tvmI`/`irr` when several rates (or none) solve the equation; non-integer PpY/CpY
    are a Domain error (RG p.196);
  - `d(` typed with a plain letter; the one-line `If c:stmt`; `getType` of a bare
    symbol, a Boolean or undef returns the marker `"?UNDOCUMENTED?"`, so only tests
    against the documented type strings (`"NUM"`, `"STR"`, `"LIST"`, `"MAT"`, `"EXPR"`,
    `"FUNC"`, `"NONE"`) work.
* Variable capture is emulated pessimistically: a symbol inside a fetched value is
  replaced when a parameter/local/global of that name has a value. A `|` value and the
  "held" variable of `derivative`, `solve`, … also apply inside called functions (for
  names that are not their own parameters/locals).
* Void elements (RG p.253): arithmetic and scalar functions with a void operand give
  void; `sum`, `product`, `count`, `max`, `min`, `mean`, `median`, `varPop`, `varSamp`,
  `stDevPop`, `stDevSamp` ignore voids (with the paired frequency element);
  `cumulativeSum` keeps them; `SortA`/`SortD` move them to the bottom.
* The arbitrary constant of `deSolve` is the special symbol `@ck` (printed `@c1`, typed
  `@c1`; RG p.50-51). Its number changes from call to call; it is not the variable `c1`.
* `nSolve` returns the root nearest to the guess; `fMin`/`fMax` (candidates: stationary
  points, kinks, both ends of the interval or of a `|` interval, ±∞ within the real
  domain of the expression) and `deSolve` are best effort.
* `tangentLine`/`normalLine`: no tangent (kink, different one-sided slopes, function not
  real at the point) gives undef; a complex-valued expression is error 1220; with a
  defined variable and a horizontal tangent `tangentLine` returns `false`, as the guide
  states on p.185.
* A result that contains a function the calculator does not have (gamma, zeta, erf,
  LambertW, harmonic numbers …) cannot be printed: `string()` and the display raise
  `NotEmulated` instead of producing text with a sympy function name.
* Display (`string()` of decimals, Float 6): fixed notation below 1 as long as one of the
  six decimals is not 0 (`0.000033`), otherwise scientific; inferred from the guide's
  examples, not a documented algorithm.
