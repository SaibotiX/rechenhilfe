"""Strict recursive-descent parser: Basic text -> AST.

Operator precedence follows the EOS table of the Reference Guide (p.257):
post operators > ^ (right associative) > negation > & > * / > + - > relations
> not > and > or > xor/nor/nand > => > <=> > "|" > store.

Strictness (deliberately narrower than the calculator):
* implied multiplication of any kind (``2x``, ``2(x+1)``, ``(a)(b)``) is a
  syntax error (device error 440 exists for ``x(x+1)``; RG p.265);
* ``ident(`` is always a function call (RG p.258);
* the one-statement ``If cond`` form is accepted only with the statement on
  the next line (the layout shown on RG p.89), not after a ``:``;
* indirection ``#`` and empty arguments (``f(a,,b)``) are rejected.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .errors import NotEmulated, CalcSyntaxError
from .lexer import Token, tokenize


# --------------------------------------------------------------------------- AST
@dataclass
class Num:
    value: Any
    line: int = 0


@dataclass
class Str:
    value: str
    line: int = 0


@dataclass
class Name:
    name: str
    line: int = 0


@dataclass
class Call:
    name: str
    args: list
    line: int = 0


@dataclass
class Index:
    obj: Any
    idx: list
    line: int = 0


@dataclass
class ListLit:
    items: list
    line: int = 0


@dataclass
class MatLit:
    rows: list
    form: str = "rows"        # rows = [[a,b][c,d]] ; semi = [a,b;c,d] ; flat = [a,b]
    line: int = 0


@dataclass
class Unary:
    op: str                   # neg | not
    x: Any
    line: int = 0


@dataclass
class Binary:
    op: str
    a: Any
    b: Any
    line: int = 0


@dataclass
class Postfix:
    op: str                   # ! % ° ʳ ᵀ
    x: Any
    line: int = 0


@dataclass
class With:
    expr: Any
    cond: Any
    line: int = 0


@dataclass
class Paren:
    x: Any
    line: int = 0


@dataclass
class Prime:
    name: str
    order: int
    line: int = 0


@dataclass
class Assign:
    target: Any               # Name | Index | Call (function definition)
    expr: Any
    arrow: bool = False       # written with the store arrow
    line: int = 0


@dataclass
class Define:
    name: str
    params: list | None       # None: variable definition
    kind: str                 # func | prgm | expr
    body: Any                 # list of statements, or an expression
    lib: str | None = None    # pub | priv
    same_line: bool = True    # Func/Prgm keyword on the Define line
    line: int = 0


@dataclass
class Local:
    names: list
    line: int = 0


@dataclass
class If:
    branches: list            # [(cond, block), ...]
    orelse: list | None = None
    block_form: bool = True
    line: int = 0


@dataclass
class For:
    var: str
    lo: Any
    hi: Any
    step: Any
    body: list = field(default_factory=list)
    line: int = 0


@dataclass
class While:
    cond: Any
    body: list
    line: int = 0


@dataclass
class Loop:
    body: list
    line: int = 0


@dataclass
class Try:
    body: list
    handler: list
    line: int = 0


@dataclass
class Return:
    expr: Any = None
    line: int = 0


@dataclass
class Command:
    """Argument-less or simple commands: exit cycle stop clrerr passerr goto lbl."""
    name: str
    arg: Any = None
    line: int = 0


@dataclass
class Disp:
    args: list
    line: int = 0


@dataclass
class Request:
    prompt: Any
    target: Any
    flag: Any = None
    status: Any = None
    as_string: bool = False
    line: int = 0


@dataclass
class Text:
    expr: Any
    flag: Any = None
    line: int = 0


@dataclass
class NameList:
    """DelVar / SortA / SortD: a command applied to variable names."""
    cmd: str
    names: list
    line: int = 0


@dataclass
class ExprStmt:
    expr: Any
    line: int = 0


BLOCK_END = {"endfunc", "endprgm", "endif", "endfor", "endwhile", "endloop", "endtry", "else", "elseif"}
STATEMENT_KW = {
    "define", "local", "if", "for", "while", "loop", "try", "return", "exit", "cycle", "stop",
    "clrerr", "passerr", "disp", "request", "requeststr", "text", "delvar", "sorta", "sortd",
    "goto", "lbl",
}
WORD_OPS = {"and", "or", "not", "xor", "nor", "nand"}
RESERVED = BLOCK_END | STATEMENT_KW | WORD_OPS | {"then", "func", "prgm", "libpub", "libpriv"}
_REL = {"=": "=", "/=": "≠", "<": "<", "<=": "≤", ">": ">", ">=": "≥"}
_POSTFIX = {"!", "%", "°", "ʳ", "ᵀ"}


class Parser:
    def __init__(self, text: str):
        self.toks: list[Token] = tokenize(text)
        self.pos = 0

    # ------------------------------------------------------------------ helpers
    @property
    def tok(self) -> Token:
        return self.toks[self.pos]

    def advance(self) -> Token:
        t = self.toks[self.pos]
        self.pos += 1
        return t

    def is_op(self, *ops: str) -> bool:
        return self.tok.kind == "op" and self.tok.value in ops

    def is_kw(self, *names: str) -> bool:
        return self.tok.kind == "id" and self.tok.value in names

    def expect_op(self, op: str, code: int = 910) -> Token:
        if not self.is_op(op):
            raise CalcSyntaxError(code, f"expected {op!r} but found {self.describe()}", self.tok.line)
        return self.advance()

    def expect_kw(self, name: str, code: int = 730) -> Token:
        if not self.is_kw(name):
            raise CalcSyntaxError(code, f"expected {name} but found {self.describe()}", self.tok.line)
        return self.advance()

    def describe(self) -> str:
        t = self.tok
        return "end of text" if t.kind == "eof" else ("end of statement" if t.kind == "sep" else repr(t.text))

    def skip_seps(self) -> None:
        while self.tok.kind == "sep":
            self.advance()

    def end_statement(self) -> None:
        """A statement must be followed by a newline, ':' or the end of the text."""
        if self.tok.kind not in ("sep", "eof"):
            raise CalcSyntaxError(910, f"unexpected {self.describe()}", self.tok.line)

    def ident(self, what: str = "name") -> str:
        t = self.tok
        if t.kind != "id" or t.value in RESERVED or t.value.startswith("@"):
            raise CalcSyntaxError(620, f"{what} expected but found {self.describe()}", t.line)
        return self.advance().value

    # --------------------------------------------------------------- statements
    def program(self) -> list:
        stmts = self.block(set())
        if self.tok.kind != "eof":
            raise CalcSyntaxError(730, f"unexpected {self.describe()}", self.tok.line)
        return stmts

    def block(self, enders: set) -> list:
        stmts = []
        while True:
            self.skip_seps()
            if self.tok.kind == "eof" or self.is_kw(*BLOCK_END):
                if self.tok.kind == "id" and self.tok.value not in enders:
                    raise CalcSyntaxError(730, f"unexpected {self.describe()}", self.tok.line)
                return stmts
            stmts.append(self.statement())
            self.end_statement()

    def statement(self):
        t = self.tok
        line = t.line
        if t.kind == "id" and t.value in STATEMENT_KW:
            kw = self.advance().value
            return getattr(self, "st_" + kw)(line)
        if t.kind == "id" and t.value in ("then", "func", "prgm", "libpub", "libpriv"):
            raise CalcSyntaxError(730, f"unexpected {self.describe()}", line)
        e = self.expr()
        if self.is_op(":="):
            self.advance()
            return Assign(self.check_target(e), self.expr(), False, line)
        if isinstance(e, Assign):
            return e
        return ExprStmt(e, line)

    def check_target(self, e):
        ok = isinstance(e, Name) or (isinstance(e, Index) and isinstance(e.obj, Name)) or (
            isinstance(e, Call) and all(isinstance(a, Name) for a in e.args))
        if not ok:
            raise CalcSyntaxError(390, "left side must be a variable, an element var[i] or f(params)", self.tok.line)
        return e

    def st_define(self, line):
        lib = None
        if self.is_kw("libpub", "libpriv"):
            lib = self.advance().value[3:]
        name = self.ident("function or variable name")
        params = None
        if self.is_op("("):
            self.advance()
            params = []
            if not self.is_op(")"):
                params.append(self.ident("parameter name"))
                while self.is_op(","):
                    self.advance()
                    params.append(self.ident("parameter name"))
            self.expect_op(")", 690)
        self.expect_op("=")
        same_line = True
        while self.tok.kind == "sep" and self.tok.value == "\n":
            nxt = self.toks[self.pos + 1]
            if not (nxt.kind == "id" and nxt.value in ("func", "prgm")) and nxt.kind != "sep":
                break
            self.advance()
            same_line = False
        if self.is_kw("func", "prgm"):
            kind = self.advance().value
            if params is None:
                raise CalcSyntaxError(910, "Func/Prgm definition needs a parameter list ()", line)
            self.end_statement()
            body = self.block({"end" + kind})
            self.expect_kw("end" + kind)
            return Define(name, params, kind, body, lib, same_line, line)
        return Define(name, params, "expr", self.expr(), lib, True, line)

    def st_local(self, line):
        names = [self.ident("local variable name")]
        while self.is_op(","):
            self.advance()
            names.append(self.ident("local variable name"))
        return Local(names, line)

    def st_if(self, line):
        cond = self.expr()
        if not self.is_kw("then"):
            if not (self.tok.kind == "sep" and self.tok.value == "\n"):
                raise CalcSyntaxError(740, "one-statement If needs the statement on the next line "
                                         "(the 'If c:stmt' form is undocumented); use If..Then..EndIf", line)
            self.skip_seps()
            if self.tok.kind == "eof" or self.is_kw(*BLOCK_END):
                raise CalcSyntaxError(740, "statement expected after If", line)
            return If([(cond, [self.statement()])], None, False, line)
        self.advance()
        self.end_statement()
        branches = [(cond, self.block({"elseif", "else", "endif"}))]
        orelse = None
        while self.is_kw("elseif"):
            self.advance()
            c = self.expr()
            self.expect_kw("then", 740)
            self.end_statement()
            branches.append((c, self.block({"elseif", "else", "endif"})))
        if self.is_kw("else"):
            self.advance()
            self.end_statement()
            orelse = self.block({"endif"})
        self.expect_kw("endif")
        return If(branches, orelse, True, line)

    def st_for(self, line):
        var = self.ident("loop variable")
        self.expect_op(",")
        lo = self.expr()
        self.expect_op(",")
        hi = self.expr()
        step = None
        if self.is_op(","):
            self.advance()
            step = self.expr()
        self.end_statement()
        body = self.block({"endfor"})
        self.expect_kw("endfor")
        return For(var, lo, hi, step, body, line)

    def st_while(self, line):
        cond = self.expr()
        self.end_statement()
        body = self.block({"endwhile"})
        self.expect_kw("endwhile")
        return While(cond, body, line)

    def st_loop(self, line):
        self.end_statement()
        body = self.block({"endloop"})
        self.expect_kw("endloop")
        return Loop(body, line)

    def st_try(self, line):
        self.end_statement()
        body = self.block({"else", "endtry"})
        if not self.is_kw("else"):
            raise CalcSyntaxError(290, "", line)
        self.advance()
        self.end_statement()
        handler = self.block({"endtry"})
        self.expect_kw("endtry")
        return Try(body, handler, line)

    def st_return(self, line):
        if self.tok.kind in ("sep", "eof") or self.is_kw(*BLOCK_END):
            return Return(None, line)
        return Return(self.expr(), line)

    def _simple(name):  # noqa: N805 - factory for argument-less commands
        def st(self, line):
            return Command(name, None, line)
        return st

    st_exit, st_cycle, st_stop = _simple("exit"), _simple("cycle"), _simple("stop")
    st_clrerr, st_passerr = _simple("clrerr"), _simple("passerr")

    def st_goto(self, line):
        return Command("goto", self.ident("label"), line)

    def st_lbl(self, line):
        return Command("lbl", self.ident("label"), line)

    def arglist(self) -> list:
        args = [self.expr()]
        while self.is_op(","):
            self.advance()
            args.append(self.expr())
        return args

    def st_disp(self, line):
        if self.tok.kind in ("sep", "eof"):
            return Disp([], line)
        return Disp(self.arglist(), line)

    def st_request(self, line, as_string=False):
        args = self.arglist()
        limit = 3 if as_string else 4
        if not 2 <= len(args) <= limit:
            raise CalcSyntaxError(930 if len(args) < 2 else 940, "Request promptString, var[, DispFlag[, statusVar]]", line)
        args += [None] * (4 - len(args))
        target = args[1]
        if not (isinstance(target, Name) or (not as_string and isinstance(target, Call)
                                             and all(isinstance(a, Name) for a in target.args))):
            raise CalcSyntaxError(140, "", line)
        if args[3] is not None and not isinstance(args[3], Name):
            raise CalcSyntaxError(140, "statusVar", line)
        return Request(args[0], target, args[2], args[3], as_string, line)

    def st_requeststr(self, line):
        return self.st_request(line, True)

    def st_text(self, line):
        args = self.arglist()
        if len(args) > 2:
            raise CalcSyntaxError(940, "Text promptString[, DispFlag]", line)
        return Text(args[0], args[1] if len(args) == 2 else None, line)

    def _names(cmd):  # noqa: N805
        def st(self, line):
            names = [self.ident("variable name")]
            while self.is_op(","):
                self.advance()
                names.append(self.ident("variable name"))
            return NameList(cmd, names, line)
        return st

    st_delvar, st_sorta, st_sortd = _names("delvar"), _names("sorta"), _names("sortd")

    # -------------------------------------------------------------- expressions
    def expr(self):
        e = self.p_with()
        while self.is_op("sto"):
            line = self.advance().line
            target = self.check_target(self.p_postfix())
            e = Assign(target, e, True, line)
        return e

    def p_with(self):
        e = self.p_binary(0)
        while self.is_op("|"):
            line = self.advance().line
            e = With(e, self.p_binary(0), line)
        return e

    # levels 16..12 of the EOS table, lowest precedence first
    _LEVELS = (("<=>",), ("=>",), ("xor", "nor", "nand"), ("or",), ("and",))

    def p_binary(self, level: int):
        if level == len(self._LEVELS):
            return self.p_not()
        ops = self._LEVELS[level]
        e = self.p_binary(level + 1)
        while (self.tok.kind in ("op", "id")) and self.tok.value in ops:
            t = self.advance()
            e = Binary(t.value, e, self.p_binary(level + 1), t.line)
        return e

    def p_not(self):
        if self.is_kw("not"):
            line = self.advance().line
            return Unary("not", self.p_not(), line)
        return self.p_relation()

    def p_relation(self):
        e = self.p_additive()
        while self.tok.kind == "op" and self.tok.value in _REL:
            t = self.advance()
            e = Binary(_REL[t.value], e, self.p_additive(), t.line)
        return e

    def p_additive(self):
        e = self.p_mult()
        while self.is_op("+", "-", ".+", ".-"):
            t = self.advance()
            e = Binary(t.value, e, self.p_mult(), t.line)
        return e

    def p_mult(self):
        e = self.p_concat()
        while self.is_op("*", "/", ".*", "./"):
            t = self.advance()
            e = Binary(t.value, e, self.p_concat(), t.line)
        return e

    def p_concat(self):
        e = self.p_unary()
        while self.is_op("&"):
            t = self.advance()
            e = Binary("&", e, self.p_unary(), t.line)
        return e

    def p_unary(self):
        if self.is_op("-"):
            line = self.advance().line
            return Unary("neg", self.p_unary(), line)
        if self.is_op("+"):
            raise CalcSyntaxError(910, "unary plus is not Basic syntax", self.tok.line)
        return self.p_power()

    def p_power(self):
        base = self.p_postfix()
        if self.is_op("^", ".^"):
            t = self.advance()
            return Binary(t.value, base, self.p_power_rhs(), t.line)
        return base

    def p_power_rhs(self):
        if self.is_op("-"):
            line = self.advance().line
            return Unary("neg", self.p_power_rhs(), line)
        return self.p_power()

    def p_postfix(self):
        e = self.p_primary()
        while True:
            t = self.tok
            if t.kind == "op" and t.value in _POSTFIX:
                self.advance()
                e = Postfix(t.value, e, t.line)
            elif t.kind == "op" and t.value == "[":
                self.advance()
                idx = [self.expr()]
                while self.is_op(","):
                    self.advance()
                    idx.append(self.expr())
                self.expect_op("]", 710)
                if len(idx) > 2:
                    raise CalcSyntaxError(950, "", t.line)
                e = Index(e, idx, t.line)
            elif t.kind == "op" and t.value == "'" and isinstance(e, (Name, Prime)):
                self.advance()
                e = Prime(e.name, e.order + 1 if isinstance(e, Prime) else 1, t.line)
            else:
                break
        t = self.tok
        starts_operand = (t.kind in ("num", "str") or (t.kind == "op" and t.value in ("(", "{"))
                          or (t.kind == "id" and t.value not in RESERVED))
        if starts_operand:
            raise CalcSyntaxError(440, f"implied multiplication before {self.describe()} is not allowed "
                                     "(write * explicitly)", t.line)
        return e

    def p_primary(self):
        t = self.tok
        if t.kind == "num":
            self.advance()
            return Num(t.value, t.line)
        if t.kind == "str":
            self.advance()
            return Str(t.value, t.line)
        if t.kind == "id":
            if t.value in RESERVED:
                raise CalcSyntaxError(910, f"unexpected keyword {t.text!r}", t.line)
            self.advance()
            if self.is_op("(") and not t.value.startswith("@"):
                self.advance()
                args = []
                if not self.is_op(")"):
                    args = self.arglist()
                self.expect_op(")", 690)
                return Call(t.value, args, t.line)
            return Name(t.value, t.line)
        if t.kind == "op":
            if t.value == "(":
                self.advance()
                e = self.expr()
                self.expect_op(")", 690)
                return Paren(e, t.line)
            if t.value == "{":
                self.advance()
                items = []
                if not self.is_op("}"):
                    items = self.arglist()
                self.expect_op("}", 720)
                return ListLit(items, t.line)
            if t.value == "[":
                return self.p_matrix()
            if t.value == "#":
                raise NotEmulated("indirection operator #", t.line)
        raise CalcSyntaxError(910, f"unexpected {self.describe()}", t.line)

    def p_matrix(self):
        line = self.advance().line
        rows, form = [], "rows"
        if self.is_op("["):
            while self.is_op("["):
                self.advance()
                rows.append(self.arglist())
                self.expect_op("]", 710)
        else:
            form = "flat"
            rows.append(self.arglist())
            while self.is_op(";"):
                self.advance()
                form = "semi"
                rows.append(self.arglist())
        self.expect_op("]", 710)
        if len({len(r) for r in rows}) != 1:
            raise CalcSyntaxError(510, "matrix rows have different lengths", line)
        return MatLit(rows, form, line)


def parse_program(text: str) -> list:
    """Parse statements separated by newlines or ':'."""
    return Parser(text).program()


def parse_expression(text: str):
    """Parse a single expression (trailing separators allowed)."""
    p = Parser(text)
    p.skip_seps()
    e = p.expr()
    p.skip_seps()
    if p.tok.kind != "eof":
        raise CalcSyntaxError(910, f"unexpected {p.describe()}", p.tok.line)
    return e


def walk(node):
    """Yield ``node`` and all AST nodes below it (statements and expressions)."""
    if isinstance(node, (list, tuple)):
        for x in node:
            yield from walk(x)
        return
    if not hasattr(node, "__dataclass_fields__"):
        return
    yield node
    for name in node.__dataclass_fields__:
        if name != "line":
            yield from walk(getattr(node, name))
