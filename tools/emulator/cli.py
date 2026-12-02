"""Command line interface.

    python -m emulator.cli lint <files or dirs> [--catalog FILE|none] [--no-example]
    python -m emulator.cli eval '<expr>' [--src DIR] [--angle deg] [--calc approx] [--cplx rect]
    python -m emulator.cli vectors <json files> --src DIR [--min-vectors N] [--verbose]
    python -m emulator.cli forms <file.bas> [--form colon]
    python -m emulator.cli whitelist [--write]
    python -m emulator.cli catalog <CATALOG.md> [--write]

(run from the ``tools`` folder or with ``PYTHONPATH=tools``)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import BUILTINS, Calculator, CalcError
from .format import ascii_form
from .library import LibraryError, PACKAGE_DIR, parse_catalog, read_source
from .linter import lint_paths
from .vectors import VectorError, VectorRunner, coverage_problems, report

_GROUPS = (("math", "Numbers and elementary functions"), ("string", "Strings"), ("list", "Lists"),
           ("matrix", "Matrices"), ("cas", "Algebra and calculus (CAS)"), ("stat", "Probability distributions"),
           ("finance", "Finance"), ("misc", "Modes and data types"))

_SYNTAX = """\
## Language constructs

| Construct | Accepted forms |
|---|---|
| definitions | `Define [LibPub\\|LibPriv] name(p1,p2)=Func … EndFunc`, `…=Prgm … EndPrgm`, `Define name(p)=expr`, `Define name=expr`, `name(p):=expr`; inside a Func/Prgm a function may be defined in a name declared `Local` (local function / internal subroutine, PE p.18-19) |
| names | 1 to 16 characters (library objects 15), letters, digits and `_` (not as first character: a leading underscore is a unit, units are not emulated), no `Π`; case-insensitive (SS p.110) |
| statements | `Local a,b` · `var:=expr` · `expr→var` (also `=:`) · `lst[i]:=expr` (i ≤ dim+1) · `mat[r,c]:=expr` · `If … Then / ElseIf … Then / Else / EndIf` · `If cond` + statement on the next line · `For v,lo,hi[,step] … EndFor` · `While … EndWhile` · `Loop … EndLoop` · `Exit` · `Cycle` · `Return [expr]` · `Try … Else … EndTry` · `ClrErr` · `PassErr` · `Stop` · `Disp a,b,…` · `Request "prompt",var[,DispFlag[,statusVar]]` · `RequestStr "prompt",var[,DispFlag]` · `Text "text"[,DispFlag]` · `DelVar a,b` · `SortA l1[,l2…]` · `SortD l1[,l2…]` |
| not allowed in a Func | storing to a non-local variable, `Define` of a global object, `DelVar`, `Request`, `RequestStr`, `Text`, `Stop`, `SortA`, `SortD`, calling a Prgm (device error 450/580) |
| locals | a `Local` must be assigned before it is read and is never symbolic: as the variable of `derivative`, `solve`, `seq` … an unassigned Local is error 960, a Local/parameter holding a value other than a symbol is refused (PE p.17-18) |
| statement separators | newline and `:` ; comment `©` to the end of the line |
| numbers | `12`, `0.5`, `2.`, `.5`, scientific notation only with the special E (U+F000) or `@E`: `2.3@E4`; decimals keep 14 significant digits, exponents up to E999, and are calculated in decimal arithmetic (`1.001-1` = `0.001`, `fPart(100.1)` = `0.1`; a tie is rounded away from zero) |
| constants | `pi` `π`, `infinity` `∞`, `@i` (imaginary unit), `@e` (Euler's number; `@e^x` is the function e^x and the same as `exp(x)`, RG p.59), `true`, `false`, `undef`, `_` / `void` (a void operand gives a void result; statistics ignore voids, RG p.253), `@c1`…`@c255` (arbitrary constants of deSolve), `Ans` (last entry-line result, top level only), `errCode` |
| strings | `"text"`, concatenation `&` (strings only) |
| lists | `{a,b,c}`, `{}`, element `l[i]`; arithmetic and relations work element by element |
| matrices | `[[a,b][c,d]]`, `[a,b;c,d]`, `[a,b]`; element `m[r,c]`, row `m[r]` |
| operators (EOS order) | post operators `!` `%` `°`/`@d` `ʳ`/`@r` `ᵀ`/`@t` `[ ]` · `^` `.^` (right associative) · negation `-` · `&` · `*` `/` `.*` `./` · `+` `-` `.+` `.-` · `=` `/=` `<` `<=` `>` `>=` · `not` · `and` · `or` · `xor` `nor` `nand` · `=>` · `<=>` · `\\|` · store |
| relations | `true`/`false` only when the relation is decided (RG p.217): decimals are compared by their 14 digits; exact constants numerically, and a difference that is numerically zero counts as zero only if it can be proved to be zero - otherwise the relation stays unresolved (error 20 as an `If` condition) |
| matrix arithmetic | `m+m`, `m-m`, `m*m` (matrix product), `scalar*m`, `m/scalar`, `m^integer` (negative = inverse), `scalar±m` on the diagonal of a square matrix, dot operators element by element |
| constraint operator | `expr\\|var=value [and var2=value2]` (substitution, also inside called functions; `var` must be a literal global symbol, not a local/parameter), `expr\\|var>a and var<b`, `expr\\|var/=a` (domain constraints for solve, zeros, nSolve, fMin, fMax; a constraint that fixes the sign of `var` also simplifies the result); constraints joined by `or` are refused |
| NOT accepted | implied multiplication (`2x`, `2(x+1)`, `(a)(b)`), plain letter `E` for powers of ten, plain `e`/`i` as constants, `d(` for the derivative (write `derivative(`), indirection `#`, empty arguments `f(a,,b)`, `Goto`/`Lbl`, bitwise logic on integers, `If c:stmt` on one line, units (`_m`), arithmetic on equations (`(x=2)+1`), any function that is not listed below |

"""


def whitelist_markdown() -> str:
    """Text of WHITELIST.md, generated from the built-in registry."""
    seen, by_group = set(), {g: [] for g, _ in _GROUPS}
    for b in BUILTINS.values():
        if id(b) not in seen:
            seen.add(id(b))
            by_group[b.group].append(b)
    lines = ["# emulator – whitelist of Basic constructs and built-ins", "",
             "Generated by `python -m emulator.cli whitelist --write` — do not edit by hand.", "",
             "Everything that is not listed here is rejected by the emulator and by the linter.",
             "`RG p.N` = printed page of the device's reference guide (English, current edition);",
             "`PE` = program editor guide, `SS` = desktop software guide.",
             "Names are case-insensitive. Functions marked *special form* take a variable argument that",
             "is not evaluated to its value (as documented for d() on RG p.222).", "", _SYNTAX]
    for group, title in _GROUPS:
        lines += [f"## {title}", "", "| Built-in | Accepted forms | RG | Notes |", "|---|---|---|---|"]
        for b in sorted(by_group[group], key=lambda x: x.name.lower()):
            forms = "<br>".join(f"`{f}`" for f in b.forms)
            note = " ".join(b.note.split()).replace("|", "\\|")
            alias = f" Alias: `{'`, `'.join(b.aliases)}`." if b.aliases else ""
            special = " *Special form.*" if b.special else ""
            lines.append(f"| {b.name} | {forms.replace('|', chr(92) + '|')} | p.{b.page} | {note}{alias}{special} |")
        lines.append("")
    return "\n".join(lines)


def cmd_lint(args) -> int:
    catalog = "default"
    if args.catalog == "none":
        catalog = None
    elif args.catalog:
        text = Path(args.catalog).read_text(encoding="utf-8")
        catalog = parse_catalog(text) or [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    kwargs = {} if catalog == "default" else {"catalog": catalog}
    messages = lint_paths(args.paths, run_example=not args.no_example, **kwargs)
    for m in messages:
        print(m)
    print(f"{len(messages)} problem(s)" if messages else "lint: OK")
    return 1 if messages else 0


def cmd_eval(args) -> int:
    calc = Calculator(angle=args.angle, calc=args.calc, cplx=args.cplx, zeros_order=args.zeros)
    calc.set_inputs(*args.input)
    try:
        if args.src:
            calc.load(args.src, form=args.form, lint=not args.no_lint)
        result = calc.eval(args.text)
    except (CalcError, LibraryError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for line in calc.output:
        print(line if args.raw else ascii_form(line))
    text = "Done" if result is None else calc.string(result)
    print(text if args.raw else ascii_form(text))
    return 0


def cmd_vectors(args) -> int:
    try:
        runner = VectorRunner(args.src, lint=not args.no_lint)
        results = [r for f in args.files for r in runner.run_file(f)]
    except (LibraryError, VectorError, CalcError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(report(results, args.verbose))
    problems = coverage_problems(results, runner.names, args.min_vectors) if args.min_vectors else []
    for p in problems:
        print("coverage:", p)
    return 1 if problems or any(not r.ok for r in results) else 0


def cmd_forms(args) -> int:
    print(read_source(args.file).text(args.form))
    return 0


def cmd_whitelist(args) -> int:
    text = whitelist_markdown()
    if args.write:
        (PACKAGE_DIR / "WHITELIST.md").write_text(text, encoding="utf-8")
        print(f"written: {PACKAGE_DIR / 'WHITELIST.md'}")
    else:
        print(text)
    return 0


def cmd_catalog(args) -> int:
    names = [n for n in parse_catalog(Path(args.file).read_text(encoding="utf-8"))]
    text = ("# Function names fixed in CATALOG.md; generated by `python -m emulator.cli catalog <CATALOG.md> --write`.\n"
            "# The linter rule name-catalog accepts exactly these names.\n" + "\n".join(names) + "\n")
    if args.write:
        (PACKAGE_DIR / "catalog_names.txt").write_text(text, encoding="utf-8")
        print(f"written: {PACKAGE_DIR / 'catalog_names.txt'} ({len(names)} names)")
    else:
        print(text, end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="emulator", description="Strict emulator for the calculator's Basic subset")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("lint", help="check .bas files against CONVENTIONS.md")
    p.add_argument("paths", nargs="+")
    p.add_argument("--catalog", help="CATALOG.md or a file with one name per line; 'none' disables the rule")
    p.add_argument("--no-example", action="store_true", help="do not execute the beispiel call")
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser("eval", help="evaluate entry-line text")
    p.add_argument("text")
    p.add_argument("--src", help="library folder (or .bas file) to load first")
    p.add_argument("--form", choices=("newline", "colon"), default="newline")
    p.add_argument("--no-lint", action="store_true")
    p.add_argument("--angle", choices=("rad", "deg", "grad"), default="rad")
    p.add_argument("--calc", choices=("auto", "approx"), default="auto")
    p.add_argument("--cplx", choices=("real", "rect"), default="real")
    p.add_argument("--zeros", choices=("asc", "desc"), default="asc")
    p.add_argument("--input", action="append", default=[], help="scripted answer for Request (repeatable)")
    p.add_argument("--raw", action="store_true", help="print the special device characters instead of ASCII spellings")
    p.set_defaults(fn=cmd_eval)

    p = sub.add_parser("vectors", help="run test vectors in all mode/order/form combinations")
    p.add_argument("files", nargs="+")
    p.add_argument("--src", required=True, help="folder with the .bas sources")
    p.add_argument("--no-lint", action="store_true")
    p.add_argument("--min-vectors", type=int, default=0, help="fail if a function has fewer vectors")
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(fn=cmd_vectors)

    p = sub.add_parser("forms", help="print an installation text form of a .bas file")
    p.add_argument("file")
    p.add_argument("--form", choices=("newline", "colon"), default="newline")
    p.set_defaults(fn=cmd_forms)

    p = sub.add_parser("whitelist", help="print (or write) WHITELIST.md")
    p.add_argument("--write", action="store_true")
    p.set_defaults(fn=cmd_whitelist)

    p = sub.add_parser("catalog", help="extract the function names of a CATALOG.md")
    p.add_argument("file")
    p.add_argument("--write", action="store_true")
    p.set_defaults(fn=cmd_catalog)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
