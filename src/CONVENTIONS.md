# MATHE library – coding conventions for the Basic sources

The library is written in the calculator's Basic language ("Basic" below). There is no real
handheld to test on during development. Therefore every source file must stay inside a small,
documented, conservative subset of Basic ("SAFE SUBSET") that is (a) backed by the documented
behaviour of the device (reference guide, program editor guide, Lua scripting API reference)
and (b) executable by the Python emulator `tools/emulator`. The linter rejects everything outside this subset. If you believe
you need something that is not allowed here, do NOT use it — restructure the code.

## 1. File format: one function per file  `src/basic/<package>/<name>.bas`  (UTF-8, LF)

```
## name: zinseszins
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
Local zzu,zzmo
...
Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd]
EndFunc
```

* `##` lines are metadata (stripped by the build). Required keys: name, gruppe, syntax, kurz,
  one `param:` line per parameter (`display name | German explanation | example value`;
  `|` separates the three fields and must not appear inside them – a conditional probability
  P(B|A) is written `P(B unter A)` there),
  beispiel (a complete call that works). `kurz` ≤ 70 characters.
  Optional: `## spalten: A | B | C` (column titles of a numeric result matrix),
  `## hinweis: ...` (one extra line of user help).
  The `beispiel` call must be exactly `<name>(<example value 1>,<example value 2>,…)` built from
  the example values of the `param:` lines in order (the app pre-fills its input form with these
  values), it must be a meaningful first example (preferably a typical textbook exercise) and it must run.
  `syntax` and `param` display names use the usual textbook symbols (K0, i, n, α, …).
* Line 1 of code: `Define LibPub <name>(<params>)=Func`  (Func on the SAME line as Define).
* Line 2 of code: exactly one comment line starting with `©`: `©<syntax>: <short help>` (≤ 80 chars).
  It becomes the Catalog help text. NO other comments anywhere in the code.
* Last line: `EndFunc`. One statement per line. No `:` statement separators, no blank lines,
  no leading indentation required (allowed: spaces at line start).
* Only functions (`Func`). No programs.

## 2. Names
* Function names: lowercase ASCII letters/digits, start with a letter, max 15 characters, exactly
  the names fixed in CATALOG.md; must not collide with any built-in name of the device (builtin_names.txt).
* EVERY parameter and EVERY local variable starts with `zz` followed by 1-12 lowercase
  letters/digits (`zza`, `zzk0`, `zzres`). Reason (documented): arguments are symbolic values that
  are re-evaluated inside the function; a local named `a` could capture the user's symbol `a`
  (program editor guide p.20). No exceptions.
* Locals are NEVER symbolic: "Functions and programs cannot use a local variable to perform
  symbolic calculations" (program editor guide p.18). A Local must be assigned before it is read.
  Where a symbolic variable is needed, use the variable the USER passed as an argument
  (e.g. `derivative(zzf,zzv)` with zzv holding the user's `x`). Where the user supplies none,
  use the reserved global dummy names `yy1`, `yy2`, `yy3` (never Local, never assigned).
  In x-style functions the user's unknown is the global symbol `x`; code may write `x` ONLY
  inside the string "x" and as the variable argument of `nSolve`/`zeros`/`solve`.
* A library function must be self-contained: it must NOT call any other function of the library.

## 3. Statements allowed (nothing else)
```
Local zza,zzb
zza:=<expr>                      (assignment ONLY with := )
zzl[<i>]:=<expr>                 (list element, existing index only)
If <cond> Then / ElseIf <cond> Then / Else / EndIf      (block form only)
For zzi,<from>,<to>  /  For zzi,<from>,<to>,<step>  ... EndFor
While <cond> ... EndWhile
Return <expr>
```
Forbidden: store arrow, one-line If, Goto/Lbl, Loop, Exit, Cycle, Try, Disp, Request, Text,
Define, DelVar, SortA/SortD, matrix element assignment `zzm[r,c]:=…` (undocumented), list append
by index dim+1 (use `augment(zzl,{v})`). Every code path must end in `Return`.
Parameters may be reassigned (documented) but prefer separate locals for clarity.

## 4. Expressions
* ASCII spellings only: `:=`, `<=`, `>=`, `/=`, `sqrt()`, `pi`, `abs()`, `arcsin()`, `arccos()`,
  `arctan()`, `derivative()`, `integral()`, `exp()`, `ln()`, `log(x,base)`.
  NO `@`-shortcuts (`@i @e @d @r @t @>`), NO special characters of the device in code (they are fine inside
  "strings" and in the © help line), NO E-notation (write `10^(0-5)`), NO `infinity`
  (use `10^99` and `0-10^99` as bounds).
* NO prefix minus. Write `0-zza`, `(0-5)`, `zza^(0-1)`, `{0-1,2}`. (Binary `-` only.)
* Always explicit multiplication `*` (never `2a`, `a(b+c)`, `(a)(b)`).
* `&` binds tighter than `*` and `+`: operands of `&` must be string literals, `string(...)`,
  `format(...)` or parenthesised.
* Conditions of If/While must evaluate to true/false, otherwise the calculator raises error 20. A comparison
  involving a value that may be the symbol x (x-style functions) must sit INSIDE an
  `If string(zzarg)/="x" Then` block (nested If — do not rely on `and` short-circuiting).
  Numeric functions may assume numeric input (a symbol other than x simply produces a device error).
* Lists: `{a,b,c}`, element `zzl[i]`, `dim(zzl)`, grow with `augment(zzl,{v})`, `newList(n)`.
  No empty list literal `{}`.
* Matrices: literal ONLY in the documented semicolon form `[a,b;c,d]` (rows separated by `;`);
  a row vector is `[a,b,c]`. Read elements with `zzm[r,c]`; `rowDim()`, `colDim()`;
  append a row with `colAugment(zzm,[a,b])`, a column with `augment(zzm,zzn)`.
  REMEMBER: scalar + square matrix adds only on the diagonal (documented rule) — use `.+ .- .* ./ .^`
  for element-wise operations with scalars; `*` between matrices is the matrix product.
* RESULT TABLES ("label tables"): a 2-column matrix literal whose first column are string
  literals, written directly in the Return statement:
  `Return ["Label 1",zza;"Label 2",zzb]`  — labels German, ≤ 16 characters, no `"` `;` `,` `[` `]`
  inside labels. The build tool mechanically rewrites exactly this pattern into alternative
  forms for devices that do not accept strings in matrix literals, so ALWAYS use this pattern
  and never build label tables in any other way (no colAugment with strings, no variables
  holding label tables). A 3-column label table (label, value 1, value 2) is allowed in the
  same style, also next to 2-column tables in the same function (the build checks that the app
  can still tell them apart on handhelds that return label tables as flat lists).
  TABLE VALUES must be numbers, symbolic expressions, true/false or strings — NEVER a list or a
  matrix (the device: a matrix element cannot be a list or matrix). To show a list/vector inside a
  table convert it with `string(zzl)`; functions whose main result is a vector or list return
  that list directly instead of a table.
* Numeric result matrices of variable size (schedules, value tables) contain numbers only; give
  their column titles in the metadata line `## spalten:`.
* Strings: `"..."`, concatenate with `&`, compare with `=`. No `"` inside strings.
  To put a number into a message use `string(round(zzv,4))`.
* `getType(zzv)` may only be compared with "NUM" (documented); treat anything else as "not a
  number". `nSolve` returns a string on failure: test `getType(zzr)="NUM"` before using it.
* SUBSTITUTION / evaluating at a point: the `|` operator may ONLY be used with a literal global
  symbol on the left side (`zzf|x=3`, `zzf|yy1=zzv`); NEVER with a zz-variable on the left
  (`zzf|zzv=3` is undocumented). To evaluate an expression zzf at a point when the variable is
  held in a parameter zzv use `limit(zzf,zzv,zzx0)` (single point, also symbolic points) or
  `seq(zzf,zzv,zza,zzb,zzs)` (many numeric points). Built-ins that take the variable as an
  argument are fine with a parameter: `derivative(zzf,zzv)`, `integral(zzf,zzv,zza,zzb)`,
  `limit(zzf,zzv,zzx0)`, `zeros(zzf,zzv)`, `solve(zzeq,zzv)`, `nSolve(zzeq,zzv)`,
  `seq(zzf,zzv,zza,zzb)`, `sumSeq(zzf,zzv,zza,zzb)`.
* Numbers: always a digit before the decimal point (`0.5`, never `.5`).
* Do not use: sign(), seq()/sumSeq()/prodSeq() with a Local index (use For loops), int() on
  negatives (int = floor), 3-argument max/min, transposition, mat>list/list>mat, anything
  not in WHITELIST.md.

### Label style (consistency across the whole library)
German with umlauts and ß; Greek letters α β γ δ λ μ σ φ ω π ρ Δ Σ and ² ³ · ° are allowed inside
strings. Use the usual textbook symbols and these standard labels where they apply: "Fläche A", "Umfang u",
"Volumen V", "Oberfläche O", "Mantel M", "Radius r", "Durchmesser d", "Höhe h", "Seite a",
"Winkel α" (degrees unless the label says "(rad)"), "Diagonale", "Steigung k", "Abschnitt d".
For x-style tables use the plain symbol of each quantity as label ("K0", "i", "n", "Kn").
Checker functions return strings that start with "RICHTIG", "FALSCH" or "UNKLAR".
Error strings start with "Fehler: ". Decimal point (device standard), never a decimal comma.

## 5. Modes — every function must be independent of the document settings
`setMode` is temporary inside a function (documented: "The change is limited to the duration of
the program/function's execution"). Put the needed lines directly after `Local`:
```
zzmo:=setMode(2,2)     angle = Degree   (geometry: angles in degrees)
zzmo:=setMode(2,1)     angle = Radian   (analysis, oscillation, complex, everything else with trig)
zzmo:=setMode(5,2)     Approximate      (decimal results: triangle solver, statistics, probability, finance, growth, numeric solving)
zzmo:=setMode(4,2)     complex format Rectangular (only where complex results are wanted)
```
Rules: any function using sin/cos/tan/arc*, derivative or integral MUST set the angle mode.
The imaginary unit is obtained as `sqrt(0-1)` under `setMode(4,2)`. Exact-result functions
(algebra, areas with π, sequences, vectors, matrices, analysis) do not set mode 5.

## 6. The "x = gesucht" convention (x-style functions)
* The user passes the free symbol `x` for each unknown quantity. Detect with `string(zzarg)="x"`.
* Count the unknowns first; if the count is wrong return
  `"Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"` (adapt the number).
* Compute the unknown with an explicit closed formula per case (If/ElseIf). Use `nSolve` only
  where no closed form exists, with a sensible guess and bounds, and check its result type.
* Return the complete table of all quantities (knowns and computed).

## 7. Errors and edge cases
* Foreseeable invalid input → `Return "Fehler: <German explanation>"` (division by zero,
  non-positive lengths, impossible triangle, different list lengths, non-square matrix, …).
* Never divide by something that can be 0 without checking first.
* q = 1 / i = 0 special cases of the geometric-sum formulas must be handled (limit n·b1 / n·R).

## 8. Test vectors  `tests/vectors/<package>.json`
Array of objects:
```
{"fn":"zinseszins", "call":"zinseszins(2000,0.06,6,x)", "source":"Lehrbuch: Zinseszins, Endkapital",
 "checks":[{"label":"Kn","value":2837.038224512, "tol":"rel 1e-9"}]}
```
`checks` variants (each check is one of):
* `{"label":L,"value":number,"tol":T}`    – row with label L of a label table (column 2; add `"col":3` for a third column)
* `{"cell":[r,c],"value":number,"tol":T}` – matrix cell
* `{"value":number,"tol":T}`              – the whole result is a number
* `{"list":[...numbers...],"tol":T}`      – the result is a list of numbers
* `{"matrix":[[...]],"tol":T}`            – numeric matrix
* `{"string":"..."}` / `{"startswith":"Fehler"}` / `{"bool":true}`
* `{"equals":"<Basic expression>","at":{"x":1.3,"t":0.7}}` – symbolic result; both sides are compared
  numerically after substituting the given values (and also symbolically in the emulator)
* `{"label":L,"equals":"<Basic expression>","at":{...}}` – same for a table row
* `{"complex":[re,im],"tol":T}` (also with "label") – complex number
Calls and `equals` expressions are written exactly as a user would type them on a PC keyboard
(here prefix minus IS allowed: `quadgl(1,-1,-1)`).
The runner validates vectors strictly: `call` must parse and must call the function named in
`fn`; tolerances must be finite and ≥ 0; a relative tolerance above 1e-2 needs `"loose": true`
in the check (use only for values read off a graph).
Tolerances: `"rel 1e-9"`, `"abs 0.005"`. Every function needs ≥ 3 vectors incl. at least one
error/edge case; typical textbook examples that the function can check should be vectors (with a
`source` such as `Lehrbuch: <description>`). Expected values must be computed independently (Python script kept
next to the vectors as `tests/vectors/<package>_expected.py`), never copied from emulator output.
