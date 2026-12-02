"""Static checks of CONVENTIONS.md (sections 1-7) for ``.bas`` library sources.

Messages have the form ``file:line: rule: text``.  Rules (section of
CONVENTIONS.md in brackets):

[1] encoding, line-ending, line-length, blank-line, meta-position, meta-key,
    meta-missing, meta-duplicate, meta-name, meta-gruppe, meta-kurz,
    meta-syntax, meta-param, meta-beispiel, meta-spalten,
    meta-hinweis, define-line, comment-line, comment-extra, endfunc-line,
    colon-separator, func-only
[2] name-format, name-catalog, name-builtin, zz-prefix, local-duplicate,
    x-identifier, global-symbol, local-unassigned, local-symbol, library-call
[3] statement, store-arrow, assign-target, list-append, matrix-assign,
    if-form, return-value, return-path
[4] non-ascii, syntax, implicit-mult, ascii-spelling, at-shortcut,
    e-notation, infinity, number-format, unary-minus, concat-operand,
    empty-list, matrix-literal, label-length, label-char, label-table,
    label-value, string-quote, gettype-compare, constraint-left,
    forbidden-function, tvm-cpy, not-whitelisted, unknown-function, arity
[5] angle-mode, setmode-form
[7] error-string
(Section 6 and the "decidable condition" / "never divide by 0" rules are
run-time properties; the emulator and the test vectors cover them.)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from . import parser as P
from .errors import CalcError, CalcSyntaxError
from .lexer import EXP_SIGN, tokenize
from .library import COMMENT, LibraryError, Source, catalog_names, read_source, source_files, calc_builtin_names
from .modes import EMULATED, SETTINGS
from .registry import BUILTINS

META_KEYS = ("name", "gruppe", "syntax", "kurz", "param", "beispiel")
OPTIONAL_KEYS = ("spalten", "hinweis")          # CONVENTIONS §1: column titles / one extra line of help
MAX_LINE = 250
NAME_RE = re.compile(r"^[a-z][a-z0-9]{0,14}$")
ZZ_RE = re.compile(r"^zz[a-z0-9]{1,12}$")
DUMMY_SYMBOLS = {"yy1", "yy2", "yy3"}
CONSTANT_NAMES = {"pi", "infinity", "true", "false", "undef", "@i", "@e"}
X_VARIABLE_CALLS = {"nsolve", "zeros", "solve"}
ANGLE_DEPENDENT = {"sin", "cos", "tan", "arcsin", "arccos", "arctan", "derivative", "integral", "angle"}
CONCAT_CALLS = {"string", "format"}
_OPERAND_END_OPS = {")", "]", "}", "!", "%", "°", "ʳ", "ᵀ", "'"}
_REL_OPS = ("=", "≠", "<", "≤", ">", "≥")
_LABEL_FORBIDDEN = '";,[]'
TVM_CALLS = {"tvmn", "tvmi", "tvmpv", "tvmpmt", "tvmfv"}
#: special forms and the positions of their variable arguments (None: every argument from 1 on)
VARIABLE_ARGS = {
    "derivative": (1,), "integral": (1,), "limit": (1,), "lim": (1,), "zeros": None, "czeros": None,
    "solve": None, "csolve": None, "linsolve": None, "nsolve": (1,), "seq": (1,), "sumseq": (1,),
    "prodseq": (1,), "tangentline": (1,), "normalline": (1,), "arclen": (1,), "avgrc": (1,),
    "nderivative": (1,), "nint": (1,), "fmin": (1,), "fmax": (1,), "desolve": (1, 2),
}


@dataclass(frozen=True)
class LintMessage:
    path: str
    line: int
    rule: str
    text: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule}: {self.text}"


class _Linter:
    def __init__(self, src: Source, catalog: Iterable[str] | None, run_example: bool):
        self.src = src
        self.catalog = None if catalog is None else set(catalog)
        self.run_example = run_example
        self.out: list[LintMessage] = []
        self.code = src.newline_form()
        self.first_code_line = src.code_lines[0][0] if src.code_lines else 1

    def add(self, line: int, rule: str, text: str) -> None:
        self.out.append(LintMessage(str(self.src.path), line, rule, text))

    def file_line(self, code_line: int) -> int:
        """Line number in the file for a (1-based) line of the code text."""
        idx = min(max(code_line, 1), len(self.src.code_lines)) - 1
        return self.src.code_lines[idx][0] if self.src.code_lines else 1

    # ------------------------------------------------------------------ run
    def run(self) -> list[LintMessage]:
        self.check_text()
        define = self.check_structure()
        self.check_meta(define)
        if define is not None:
            self.check_names(define)
            self.check_body(define)
            if self.run_example and not self.out:
                self.check_example()
        self.out.sort(key=lambda m: (m.line, m.rule))
        return self.out

    # ------------------------------------------------------- text level [1,4]
    def check_text(self) -> None:
        src = self.src
        if "\r" in src.raw:
            self.add(1, "line-ending", "file must use LF line endings (CR found)")
        seen_code = False
        for no, key, _ in src.meta_lines:
            if any(c < no for c, _ in src.code_lines):
                seen_code = True
            if seen_code:
                self.add(no, "meta-position", "## metadata lines must precede the code")
            if key not in META_KEYS + OPTIONAL_KEYS:
                self.add(no, "meta-key", "unknown or malformed metadata line (keys: "
                                         f"{', '.join(META_KEYS + OPTIONAL_KEYS)})")
        for no, text in src.code_lines:
            if len(text) > MAX_LINE:
                self.add(no, "line-length", f"line has {len(text)} characters (maximum {MAX_LINE})")
            if not text.strip():
                self.add(no, "blank-line", "blank lines are not allowed in the code")
        if not src.code_lines:
            self.add(1, "define-line", "the file contains no code")
            return
        comment_lines = [no for no, text in src.code_lines if text.startswith(COMMENT)]
        for no, text in src.code_lines:
            stripped = _outside_strings(text)
            if COMMENT in stripped and not text.startswith(COMMENT):
                self.add(no, "comment-extra", "comments are allowed only on the © help line (line 2 of the code)")
            if not text.startswith(COMMENT):
                bad = sorted({c for c in stripped if ord(c) > 127 and c != COMMENT})
                if bad:
                    self.add(no, "non-ascii", "special characters outside strings: "
                             + " ".join(f"{c!r} (U+{ord(c):04X})" for c in bad) + " — use the ASCII spellings")
        second = src.code_lines[1] if len(src.code_lines) > 1 else (self.first_code_line, "")
        if not second[1].startswith(COMMENT):
            self.add(second[0], "comment-line", "line 2 of the code must be the © help line")
        elif len(second[1]) > 80:
            self.add(second[0], "comment-line", f"© help line has {len(second[1])} characters (maximum 80)")
        for no in comment_lines:
            if no != second[0]:
                self.add(no, "comment-extra", "only one © line (directly after the Define line) is allowed")
        last_no, last = src.code_lines[-1]
        if last != "EndFunc":
            self.add(last_no, "endfunc-line", "the last line must be exactly 'EndFunc'")

    # ------------------------------------------------------------ structure
    def check_structure(self) -> P.Define | None:
        try:
            toks = tokenize(self.code)
        except CalcError as e:
            self.add(self.file_line(e.line or 1), "name-format" if e.code == 990 else "syntax", e.describe())
            return None
        for t in toks:
            line = self.file_line(t.line)
            if t.kind == "sep" and t.value == ":":
                self.add(line, "colon-separator", "one statement per line: ':' separators are not allowed")
            if t.kind == "str" and '""' in t.text[1:-1]:
                self.add(line, "string-quote", 'strings must not contain the " character')
            if t.kind == "id" and t.value.startswith("zz") and t.text != t.value:
                self.add(line, "zz-prefix", f"'{t.text}': write zz names in lower case")
            if t.kind == "num":
                if t.text.startswith("."):
                    self.add(line, "number-format", f"'{t.text}': write a digit before the decimal point (0.5)")
                if any(mark in t.text for mark in ("@E", EXP_SIGN, "ᴇ")):
                    self.add(line, "e-notation", f"'{t.text}': no E-notation; write a power of ten such as 10^(0-5)")
            if t.kind == "id":
                if t.value == "infinity":
                    self.add(line, "infinity", "do not use infinity; use 10^99 and 0-10^99 as bounds")
                elif t.value in ("@i", "@e") or t.value.startswith("@c"):
                    self.add(line, "at-shortcut", f"'{t.text}': no @-shortcuts (the imaginary unit is sqrt(0-1) "
                                                  "under setMode(4,2), Euler's number is exp(1))")
                elif "@>" in t.text:
                    self.add(line, "at-shortcut", f"'{t.text}': do not use the @> conversion functions "
                                                  "(mat>list, list>mat ...)")
        self.check_unary_minus(toks)
        try:
            stmts = P.parse_program(self.code)
        except CalcSyntaxError as e:
            rule = "implicit-mult" if e.code == 440 else "syntax"
            self.add(self.file_line(e.line or 1), rule, e.describe())
            return None
        except CalcError as e:
            self.add(self.file_line(e.line or 1), "syntax", e.describe())
            return None
        if len(stmts) != 1 or not isinstance(stmts[0], P.Define):
            self.add(self.first_code_line, "define-line", "the file must contain exactly one Define ... EndFunc")
            return None
        d = stmts[0]
        if d.kind != "func":
            self.add(self.first_code_line, "func-only", "only functions (Func) are allowed in the library")
            return None
        first = self.src.code_lines[0][1]
        expected = f"Define LibPub {d.name}({','.join(d.params)})=Func"
        if d.lib != "pub" or not d.same_line or first != expected:
            self.add(self.first_code_line, "define-line", f"line 1 must be exactly: {expected}")
        return d

    def check_unary_minus(self, toks: list) -> None:
        """CONVENTIONS §4: no prefix minus at all (binary '-' only): write 0-a, (0-5), a^(0-1), {0-1,2}."""
        prev = None
        for t in toks:
            if t.kind == "op" and t.value == "-":
                binary = prev is not None and (
                    prev.kind in ("num", "str") or (prev.kind == "id" and prev.value not in P.RESERVED)
                    or (prev.kind == "op" and prev.value in _OPERAND_END_OPS))
                if not binary:
                    self.add(self.file_line(t.line), "unary-minus",
                             "no prefix minus: write 0-a, (0-5), a^(0-1), {0-1,2} (binary '-' only)")
            prev = t

    # -------------------------------------------------------------- metadata
    def check_meta(self, d: P.Define | None) -> None:
        src = self.src
        values: dict[str, list[tuple[int, str]]] = {}
        for no, key, value in src.meta_lines:
            values.setdefault(key, []).append((no, value))
        for key in META_KEYS:
            if key == "param":
                continue
            if key not in values:
                self.add(1, "meta-missing", f"metadata key '{key}' is missing")
            elif len(values[key]) > 1:
                self.add(values[key][1][0], "meta-duplicate", f"metadata key '{key}' appears more than once")
            elif not values[key][0][1]:
                self.add(values[key][0][0], f"meta-{key}", f"metadata key '{key}' is empty")
        for key in OPTIONAL_KEYS:
            if len(values.get(key, [])) > 1:
                self.add(values[key][1][0], "meta-duplicate", f"metadata key '{key}' appears more than once")
        for no, value in values.get("spalten", [])[:1]:
            if not value or not all(f.strip() for f in value.split("|")):
                self.add(no, "meta-spalten", "spalten must be: title 1 | title 2 | ... (no empty title)")
        for no, value in values.get("hinweis", [])[:1]:
            if not value:
                self.add(no, "meta-hinweis", "metadata key 'hinweis' is empty")

        def first(key: str) -> tuple[int, str] | None:
            return values[key][0] if values.get(key) and values[key][0][1] else None

        name = first("name")
        if name and d is not None and name[1] != d.name:
            self.add(name[0], "meta-name", f"'## name: {name[1]}' differs from the defined function '{d.name}'")
        if name and src.path.stem != name[1]:
            self.add(name[0], "meta-name", f"file name '{src.path.name}' must be '{name[1]}.bas'")
        gruppe = first("gruppe")
        if gruppe and not (gruppe[1].isdigit() and 1 <= int(gruppe[1]) <= 30):
            self.add(gruppe[0], "meta-gruppe", "gruppe must be an integer from 1 to 30")
        kurz = first("kurz")
        if kurz and len(kurz[1]) > 70:
            self.add(kurz[0], "meta-kurz", f"kurz has {len(kurz[1])} characters (maximum 70)")
        nparams = len(d.params) if d is not None else None
        syntax = first("syntax")
        if syntax:
            m = re.fullmatch(r"([a-z][a-z0-9]*)\((.*)\)", syntax[1])
            if not m or (d is not None and m.group(1) != d.name):
                self.add(syntax[0], "meta-syntax", "syntax must have the form name(param,...) with the function's name")
            elif nparams is not None:
                shown = [p for p in m.group(2).split(",") if p.strip()]
                if len(shown) != nparams:
                    self.add(syntax[0], "meta-syntax", f"syntax shows {len(shown)} parameter(s), the function has {nparams}")
            second = src.code_lines[1][1] if len(src.code_lines) > 1 else ""
            if second.startswith(COMMENT) and not second.startswith(f"{COMMENT}{syntax[1]}: "):
                self.add(src.code_lines[1][0], "comment-line", f"the help line must start with '{COMMENT}{syntax[1]}: '")
        params = values.get("param", [])
        if nparams is not None and len(params) != nparams:
            self.add(params[0][0] if params else 1, "meta-param",
                     f"{len(params)} '## param:' line(s) for {nparams} parameter(s)")
        for no, value in params:
            fields = [f.strip() for f in value.split("|")]
            if len(fields) != 3 or not all(fields):
                self.add(no, "meta-param", "param line must be: display name | German explanation | example value")
        beispiel = first("beispiel")
        if beispiel:
            try:
                call = P.parse_expression(beispiel[1])
            except CalcError as e:
                self.add(beispiel[0], "meta-beispiel", f"beispiel does not parse: {e.describe()}")
            else:
                if d is not None and not (isinstance(call, P.Call) and call.name == d.name
                                          and len(call.args) == len(d.params)):
                    self.add(beispiel[0], "meta-beispiel",
                             f"beispiel must be a complete call {d.name}(...) with {len(d.params)} argument(s)")

    def check_example(self) -> None:
        """The beispiel call must run in the emulator and must not return an error message."""
        from .evaluator import Calculator
        beispiel = self.src.meta.get("beispiel", "")
        line = next(no for no, key, _ in self.src.meta_lines if key == "beispiel")
        try:
            calc = Calculator()
            calc.eval(self.code)
            result = calc.eval(beispiel)
        except CalcError as e:
            self.add(line, "meta-beispiel", f"beispiel fails in the emulator: {e.describe()}")
            return
        if result is None or (isinstance(result, str) and result.startswith("Fehler")):
            self.add(line, "meta-beispiel", f"beispiel does not produce a result: {result!r}")

    # ----------------------------------------------------------------- names
    def check_names(self, d: P.Define) -> None:
        line = self.first_code_line
        if not NAME_RE.match(d.name):
            self.add(line, "name-format", f"function name '{d.name}' must be lowercase letters/digits, start with a "
                                          "letter and have at most 15 characters")
        if d.name in calc_builtin_names() or d.name in BUILTINS:
            self.add(line, "name-builtin", f"function name '{d.name}' collides with a built-in")
        if self.catalog is not None and d.name not in self.catalog:
            self.add(line, "name-catalog", f"function name '{d.name}' is not one of the names fixed in CATALOG.md")
        for p in d.params:
            if not ZZ_RE.match(p):
                self.add(line, "zz-prefix", f"parameter '{p}' must be zz + 1-12 lowercase letters/digits")
        if len(set(d.params)) != len(d.params):
            self.add(line, "local-duplicate", "duplicate parameter name")

    # ------------------------------------------------------------------ body
    def check_body(self, d: P.Define) -> None:
        self.d = d
        self.declared = set(d.params)
        self.local_names: set[str] = set()
        self.setmode_line: int | None = None
        self.first_angle_use: tuple[int, str] | None = None
        for node in P.walk(d.body):
            if isinstance(node, P.Local):
                for n in node.names:
                    if not ZZ_RE.match(n):
                        self.add(self.file_line(node.line), "zz-prefix",
                                 f"local variable '{n}' must be zz + 1-12 lowercase letters/digits")
                    if n in self.declared:
                        self.add(self.file_line(node.line), "local-duplicate", f"'{n}' is declared more than once")
                    self.declared.add(n)
                    self.local_names.add(n)
        self.statements(d.body)
        self.expressions(d.body, None)
        if not self.returns(d.body):
            self.add(self.src.code_lines[-1][0], "return-path", "not every code path ends in Return")
        self.flow(d.body, set(d.params))
        if self.first_angle_use is not None and (self.setmode_line is None or self.setmode_line > self.first_angle_use[0]):
            self.add(self.file_line(self.first_angle_use[0]), "angle-mode",
                     f"{self.first_angle_use[1]}() is used without setting the angle mode first "
                     "(zzmo:=setMode(2,1) for Radian or zzmo:=setMode(2,2) for Degree)")

    def statements(self, block: list) -> None:
        for st in block:
            line = self.file_line(st.line)
            if isinstance(st, P.Local):
                continue
            if isinstance(st, P.Assign):
                if st.arrow:
                    self.add(line, "store-arrow", "assign with := only (no store arrow)")
                t = st.target
                target = t.name if isinstance(t, P.Name) else (t.obj.name if isinstance(t, P.Index) else None)
                if target is None:
                    self.add(line, "assign-target", "only variables and elements var[i], var[r,c] can be assigned")
                elif target not in self.declared:
                    self.add(line, "assign-target", f"'{target}' is not a parameter or declared Local")
                if isinstance(t, P.Index) and _is_append_index(t):
                    self.add(line, "list-append", "do not append with l[dim(l)+1]:=v; use augment(l,{v})")
                if isinstance(t, P.Index) and len(t.idx) == 2:
                    self.add(line, "matrix-assign", "matrix element assignment m[r,c]:=v is undocumented; build "
                                                    "the matrix with augment/colAugment or as a literal")
            elif isinstance(st, P.If):
                if not st.block_form:
                    self.add(line, "if-form", "use the block form If ... Then ... EndIf")
                for _, b in st.branches:
                    self.statements(b)
                if st.orelse is not None:
                    self.statements(st.orelse)
            elif isinstance(st, P.For):
                if st.var not in self.declared:
                    self.add(line, "assign-target", f"For variable '{st.var}' is not declared Local")
                self.statements(st.body)
            elif isinstance(st, P.While):
                self.statements(st.body)
            elif isinstance(st, P.Return):
                if st.expr is None:
                    self.add(line, "return-value", "Return needs a value")
                elif (isinstance(st.expr, P.Str) and st.expr.value.startswith("Fehler")
                      and not st.expr.value.startswith("Fehler: ")):
                    self.add(line, "error-string", 'error messages must start with "Fehler: "')
            else:
                what = {P.ExprStmt: "an expression without assignment", P.Loop: "Loop", P.Try: "Try",
                        P.Disp: "Disp", P.Request: "Request", P.Text: "Text", P.Define: "Define"}.get(type(st))
                if what is None:
                    what = getattr(st, "name", getattr(st, "cmd", type(st).__name__))
                self.add(line, "statement", f"{what} is not in the allowed statement subset "
                                            "(Local, :=, If/ElseIf/Else, For, While, Return)")
                for attr in ("body", "handler"):
                    if isinstance(getattr(st, attr, None), list):
                        self.statements(getattr(st, attr))

    def expressions(self, node: Any, parent: Any, arg_of: tuple[str, int] | None = None) -> None:
        """Expression-level rules; ``arg_of`` = (function name, argument index) for call arguments."""
        if isinstance(node, (list, tuple)):
            for x in node:
                self.expressions(x, parent, arg_of)
            return
        if not hasattr(node, "__dataclass_fields__"):
            return
        line = self.file_line(getattr(node, "line", 1))
        if isinstance(node, P.Name):
            self.name_use(node, line, arg_of)
        elif isinstance(node, P.Call):
            self.call(node, line, parent)
            for i, a in enumerate(node.args):
                inner = a
                if node.name == "nsolve" and i == 1 and isinstance(a, P.Binary) and a.op == "=":
                    self.expressions(a.b, a)
                    inner = a.a
                self.expressions(inner, node, (node.name, i))
            return
        elif isinstance(node, P.ListLit) and not node.items:
            self.add(line, "empty-list", "empty list literal {} is not allowed (use newList(n))")
        elif isinstance(node, P.MatLit):
            self.matrix_literal(node, line, parent)
        elif isinstance(node, P.With):
            self.constraint(node, line)
            return
        elif isinstance(node, P.Binary) and node.op == "&":
            for operand in (node.a, node.b):
                ok = (isinstance(operand, (P.Str, P.Paren))
                      or (isinstance(operand, P.Call) and operand.name in CONCAT_CALLS)
                      or (isinstance(operand, P.Binary) and operand.op == "&"))
                if not ok:
                    self.add(line, "concat-operand", "operands of & must be string literals, string(...), "
                                                     "format(...) or parenthesised expressions")
            if isinstance(parent, P.Binary) and parent.op in ("+", "-", "*", "/", "^") or isinstance(parent, P.Unary):
                self.add(line, "concat-operand", "& binds tighter than * and +: parenthesise the arithmetic "
                                                 "and convert it with string()")
        elif isinstance(node, P.Postfix) and node.op in ("°", "ʳ", "ᵀ"):
            self.add(line, "ascii-spelling", "do not use @d/@r/@t post-operators; set the angle mode with setMode")
        for name in node.__dataclass_fields__:
            if name != "line":
                self.expressions(getattr(node, name), node)

    def matrix_literal(self, node: P.MatLit, line: int, parent: Any) -> None:
        """CONVENTIONS §4: only [a,b;c,d] and [a,b,c]; label tables only directly in Return."""
        if node.form == "rows":
            self.add(line, "matrix-literal", "write matrices in the semicolon form [a,b;c,d] (a row vector is "
                                             "[a,b,c]); the row-bracket form [[a,b][c,d]] is not allowed")
        labels = [row[0] for row in node.rows if isinstance(row[0], P.Str)]
        for label in labels:
            if len(label.value) > 16:
                self.add(line, "label-length", f"table label \"{label.value}\" has {len(label.value)} "
                                               "characters (maximum 16)")
            bad = sorted({c for c in label.value if c in _LABEL_FORBIDDEN})
            if bad:
                self.add(line, "label-char", f"table label \"{label.value}\" contains {' '.join(bad)} "
                                             "(not allowed: \" ; , [ ])")
        if labels:
            if not (isinstance(parent, P.Return) and parent.expr is node):
                self.add(line, "label-table", "a label table must be written directly in the Return statement "
                                              "(no variables holding label tables, no colAugment with strings)")
            if len(labels) != len(node.rows):
                self.add(line, "label-table", "every row of a label table must start with a string literal "
                                              "(label rows and value rows cannot be mixed)")
            columns = sorted({len(row) for row in node.rows})
            if columns not in ([2], [3]):
                self.add(line, "label-table", "a label table has 2 columns (label, value) or 3 columns (label, "
                                              f"value 1, value 2) in every row; found {columns} column(s)")
            for row in node.rows:
                for cell in row[1:]:
                    if isinstance(cell, (P.ListLit, P.MatLit)):
                        self.add(line, "label-value", "a table value cannot be a list or a matrix "
                                                      "(convert it with string())")

    def constraint(self, node: P.With, line: int) -> None:
        """CONVENTIONS §4: expr|sym=value only with a literal global symbol on the left of each relation."""
        self.expressions(node.expr, node)

        def relations(c: Any) -> list:
            while isinstance(c, P.Paren):
                c = c.x
            if isinstance(c, P.Binary) and c.op == "and":
                return relations(c.a) + relations(c.b)
            return [c]

        for rel in relations(node.cond):
            ok = (isinstance(rel, P.Binary) and rel.op in _REL_OPS and isinstance(rel.a, P.Name)
                  and rel.a.name not in self.declared and rel.a.name not in CONSTANT_NAMES)
            if not ok:
                self.add(line, "constraint-left", "the | operator needs a literal global symbol on the left of "
                                                  "each relation (zzf|yy1=zzv); zzf|zzv=3 is undocumented - use "
                                                  "limit(zzf,zzv,zzx0) or seq()")
                self.expressions(rel, node)
                continue
            if rel.a.name != "x":
                self.name_use(rel.a, line, None)
            self.expressions(rel.b, rel)

    def name_use(self, node: P.Name, line: int, arg_of: tuple[str, int] | None) -> None:
        n = node.name
        if n in self.declared or n in CONSTANT_NAMES or n in DUMMY_SYMBOLS:
            return
        if n == "x":
            if not (arg_of is not None and arg_of[0] in X_VARIABLE_CALLS and arg_of[1] == 1):
                self.add(line, "x-identifier", "x may only be written as the variable argument of "
                                               'nSolve/zeros/solve (detect unknowns with string(arg)="x")')
            return
        self.add(line, "global-symbol", f"'{n}' is neither a parameter, a Local nor an allowed symbol "
                                        "(yy1, yy2, yy3)")

    def call(self, node: P.Call, line: int, parent: Any) -> None:
        name = node.name
        if name == "d":
            self.add(line, "ascii-spelling", "write derivative(...): a plain d( is a user-function call on the calculator")
            return
        b = BUILTINS.get(name)
        if b is None:
            if name == self.d.name or (self.catalog is not None and name in self.catalog) or "\\" in name:
                self.add(line, "library-call", f"library functions must be self-contained: '{name}' must not be called")
            elif name in calc_builtin_names():
                self.add(line, "not-whitelisted", f"built-in '{name}' is not in WHITELIST.md")
            else:
                self.add(line, "unknown-function", f"'{name}' is not a whitelisted built-in")
            return
        try:
            b.check_arity(len(node.args))
        except CalcError as e:
            self.add(line, "arity", e.detail)
        if name == "sign":
            self.add(line, "forbidden-function", "do not use sign() (sign(0) is the unresolved ±1); compare with 0")
        if name == "gettype":
            other = None
            if isinstance(parent, P.Binary) and parent.op in ("=", "≠"):
                other = parent.b if parent.a is node else parent.a
            if not (isinstance(other, P.Str) and other.value == "NUM"):
                self.add(line, "gettype-compare", 'getType(var) may only be compared with "NUM" '
                                                  '(getType(zzv)="NUM" or getType(zzv)/="NUM")')
        if name in TVM_CALLS and len(node.args) == 5:
            self.add(line, "tvm-cpy", f"{b.name}: pass CpY whenever PpY is passed (the documented default CpY=1 "
                                      "could not be verified on the device)")
        if name in VARIABLE_ARGS:
            positions = VARIABLE_ARGS[name] or range(1, len(node.args))
            for i in positions:
                if i < len(node.args):
                    self.variable_argument(node.args[i], line, b.name)
        if name in ANGLE_DEPENDENT and self.first_angle_use is None:
            self.first_angle_use = (node.line, b.name)
        if name == "setmode":
            ok = (isinstance(parent, P.Assign) and parent.expr is node and len(node.args) == 2
                  and all(isinstance(a, P.Num) and a.value.is_Integer for a in node.args))
            if ok:
                mode, setting = int(node.args[0].value), int(node.args[1].value)
                ok = mode in SETTINGS and setting in EMULATED[mode]
            if not ok:
                self.add(line, "setmode-form", "use zzmo:=setMode(mode,setting) with literal integers "
                                               "(2,1 Radian; 2,2 Degree; 5,2 Approximate; 4,2 Rectangular)")
            elif mode == 2 and self.setmode_line is None:
                self.setmode_line = node.line

    def variable_argument(self, arg: Any, line: int, fname: str) -> None:
        """A Local is never symbolic (PE p.18): the variable of a special form must be a parameter that
        holds the user's variable, yy1..yy3 or (for the solvers) x."""
        while isinstance(arg, P.Paren):
            arg = arg.x
        if isinstance(arg, P.Binary) and arg.op == "=":          # Var=Guess / Var=Point
            arg = arg.a
        for n in (arg.items if isinstance(arg, P.ListLit) else [arg]):
            if isinstance(n, P.Name) and n.name in self.local_names:
                self.add(line, "local-symbol", f"{fname}: the Local '{n.name}' cannot be the variable (a Local is "
                                               "never symbolic); use a For loop, the user's variable or yy1..yy3")

    # ------------------------------------------------------- flow analysis
    def returns(self, block: list) -> bool:
        for st in block:
            if isinstance(st, P.Return):
                return True
            if isinstance(st, P.If) and st.orelse is not None and self.returns(st.orelse) and all(
                    self.returns(b) for _, b in st.branches):
                return True
        return False

    def reads(self, node: Any, assigned: set) -> None:
        for n in P.walk(node):
            if isinstance(n, P.Call) and n.name == "gettype":
                continue
            if isinstance(n, P.Name) and n.name in self.declared and n.name not in assigned:
                if not self._inside_gettype(node, n):
                    self.add(self.file_line(n.line), "local-unassigned",
                             f"local variable '{n.name}' may be read before it is assigned")
                    assigned.add(n.name)          # report once

    @staticmethod
    def _inside_gettype(root: Any, name: P.Name) -> bool:
        return any(isinstance(c, P.Call) and c.name == "gettype" and c.args and c.args[0] is name
                   for c in P.walk(root))

    def flow(self, block: list, assigned: set) -> set | None:
        """Definite-assignment analysis; returns the assigned set after the block, None if it returns."""
        for st in block:
            if isinstance(st, P.Assign):
                self.reads(st.expr, assigned)
                if isinstance(st.target, P.Index):
                    self.reads(st.target, assigned)
                elif isinstance(st.target, P.Name):
                    assigned.add(st.target.name)
            elif isinstance(st, P.Return):
                self.reads(st.expr, assigned)
                return None
            elif isinstance(st, P.If):
                results = []
                for cond, body in st.branches:
                    self.reads(cond, assigned)
                    results.append(self.flow(body, set(assigned)))
                results.append(self.flow(st.orelse, set(assigned)) if st.orelse is not None else set(assigned))
                live = [r for r in results if r is not None]
                if not live:
                    return None
                assigned = set.intersection(*live)
            elif isinstance(st, P.For):
                for e in (st.lo, st.hi, st.step):
                    self.reads(e, assigned)
                assigned.add(st.var)
                self.flow(st.body, set(assigned))
            elif isinstance(st, P.While):
                self.reads(st.cond, assigned)
                self.flow(st.body, set(assigned))
            elif not isinstance(st, P.Local):
                self.reads(st, assigned)
        return assigned


def _outside_strings(line: str) -> str:
    """The characters of a line that are not inside string literals."""
    out, in_string = [], False
    for c in line:
        if c == '"':
            in_string = not in_string
        elif not in_string:
            out.append(c)
    return "".join(out)


def _is_append_index(t: P.Index) -> bool:
    """True for the pattern name[dim(name)+1]."""
    i = t.idx[0]
    return (len(t.idx) == 1 and isinstance(i, P.Binary) and i.op == "+" and isinstance(i.a, P.Call)
            and i.a.name == "dim" and len(i.a.args) == 1 and isinstance(i.a.args[0], P.Name)
            and i.a.args[0].name == t.obj.name)


_DEFAULT = object()


def lint_source(src: Source, catalog: Any = _DEFAULT, run_example: bool = True) -> list[LintMessage]:
    """Lint one parsed source.  ``catalog``: allowed function names (default: the packaged
    catalog_names.txt; ``None`` disables the catalog rule)."""
    names = (catalog_names() or None) if catalog is _DEFAULT else catalog
    return _Linter(src, names, run_example).run()


def lint_paths(paths: Iterable[str | Path], catalog: Any = _DEFAULT, run_example: bool = True) -> list[LintMessage]:
    """Lint files and folders (folders recursively, ``*.bas``)."""
    out: list[LintMessage] = []
    for path in paths:
        try:
            files = source_files(path)
        except LibraryError as e:
            out.append(LintMessage(str(path), 1, "encoding", str(e)))
            continue
        for f in files:
            try:
                out += lint_source(read_source(f), catalog, run_example)
            except LibraryError as e:
                out.append(LintMessage(str(f), 1, "encoding", str(e)))
    return out
