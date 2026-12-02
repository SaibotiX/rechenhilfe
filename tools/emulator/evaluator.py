"""Statement/expression evaluator and the public :class:`Calculator` API.

Device rules enforced here (sources: reference guide = RG, program editor guide = PE):

* a Func may store to parameters and declared Locals only (PE p.18, RG p.106);
  storing to a global, Define/DelVar, Request/RequestStr/Text, Stop, SortA/SortD
  inside a Func raise error 450 (RG p.265);
* a Local that is read before it is assigned raises "Variable is not defined"
  (PE p.17); a Local is never a free symbol (PE p.18): an unassigned Local as
  the variable of d(), solve(), seq() ... raises the same error, a Local or
  parameter that holds a value other than a symbol is refused there;
* a Func/Prgm may define a function in a name it declared Local (PE p.18/19);
* Stop ends the whole program run, also from a called program (RG p.181);
* names have 1 to 16 characters, do not start with an underscore (units are
  not emulated) and do not contain Π (desktop software guide (SS) p.110);
* Ans is the last result of the entry line (top level only), errCode is 0
  until a Try block catches an error;
* If/While conditions that are neither true nor false raise error 20 (RG p.263);
* wrong argument counts raise error 930/940; a called name that is neither a
  whitelisted built-in nor a defined function raises NotWhitelisted (the
  calculator would silently keep it symbolic);
* modes are per call frame: a called function inherits the caller's modes and
  its own setMode changes vanish when it returns (RG p.164);
* a Func without Return yields the last evaluated value (RG p.74 example),
  error 10 if there is none;
* ``a+1→a`` with undefined ``a`` is a Circular definition, error 190 (RG p.264).

Variable capture: after fetching a value, free symbols that currently have a
value (a "|" substitution, an assigned local/parameter of the running frame,
an assigned global) are replaced by that value; the fetched variable itself is
excluded.  This models the calculator re-evaluating symbolic values by name
(documented for an earlier calculator lineage; unverified for this device -
the zz-prefix convention of the library makes the question moot, the
emulation makes violations visible).

"|" operator (RG p.234): ``expr|var=value`` binds the variable while ``expr``
is evaluated (overriding a stored value), also inside functions called from
``expr`` as far as the name is not one of their own parameters/locals;
inequalities and ``≠`` become domain constraints for solve/zeros/nSolve/fMin/
fMax, and a constraint that fixes the sign of a variable is used to simplify
the result (RG p.234: √(x)·√(1/x)|x>0 = 1).  A local or parameter on the
left side of a constraint is refused: the guide does not say whether it is
evaluated to the symbol it holds.  Constraints joined by "or" are refused
(RG p.234 allows them, the error table on p.264 does not).
"""
from __future__ import annotations

from collections import deque
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import sympy as sp

from . import parser as P
from .arith import Math
from .errors import NotEmulated, CalcError
from .format import calc_string
from .modes import make_modes
from .registry import BUILTINS, NotWhitelisted
from .values import (REL_OPS, CalcLogic, CalcList, CalcMatrix, CalcRel, UserFunc, VOID, free_symbols, is_expr, is_zero,
                     map_value, sym)

CONSTANTS = {"pi": sp.pi, "infinity": sp.oo, "@i": sp.I, "@e": sp.E, "true": True, "false": False,
             "undef": sp.nan, "void": VOID}
_ARITH = {"+", "-", "*", "/", "^", ".+", ".-", ".*", "./", ".^"}
_LOGIC = {"and", "or", "xor", "nor", "nand", "=>", "<=>"}
_MISSING = object()
_SHIELD = object()
MAX_DEPTH = 40
MAX_NAME = 16
MAX_STEPS = 500_000


class Signal(Exception):
    """Control flow (not an error)."""


class ReturnSignal(Signal):
    def __init__(self, value: Any):
        self.value = value


class ExitSignal(Signal):
    pass


class CycleSignal(Signal):
    pass


class StopSignal(Signal):
    pass


class Frame:
    """One call frame: variables, declared locals, modes and '|' state."""

    def __init__(self, kind: str, name: str, variables: dict, modes: dict):
        self.kind, self.name, self.vars, self.modes = kind, name, variables, modes
        self.locals: set[str] = set(variables) if kind != "global" else set()
        self.subs: list[dict] = []          # '|' substitutions, innermost last
        self.cons: list[list] = []          # '|' domain constraints (CalcRel)
        self.shield: list[str] = []         # variables of d(), solve(), seq() ... being held symbolic
        self.last: Any = _MISSING
        self.loops = 0


@lru_cache(maxsize=1)
def _reserved_names() -> frozenset[str]:
    """Names that can never be assigned (built-ins, constants, keywords, system variables)."""
    return frozenset(set(BUILTINS) | set(CONSTANTS) | P.RESERVED | {"ans", "errcode"})


class Interp:
    """Evaluator state: globals, call frames, scripted I/O."""

    def __init__(self, modes: dict, zeros_order: str = "asc"):
        self.globals: dict[str, Any] = {}
        self.frames = [Frame("global", "", self.globals, modes)]
        self.m = Math(self)
        self.zeros_order = zeros_order
        self.output: list[str] = []
        self.inputs: deque = deque()
        self.libraries: dict[str, set[str]] = {}
        self.errors: list[CalcError] = []
        self.steps = 0
        self.calc_names: set[str] = set()         # device built-ins that are not whitelisted
        self.prime: tuple[str, sp.Symbol] | None = None    # (depVar, symbol for depVar') while in deSolve
        self.answer: Any = _MISSING             # Ans: last result of the entry line
        self.constant_index = 1                 # suffix k of the next arbitrary constant @ck (deSolve)

    # ------------------------------------------------------------------ frames
    @property
    def frame(self) -> Frame:
        return self.frames[-1]

    @property
    def modes(self) -> dict:
        return self.frames[-1].modes

    @contextmanager
    def shielded(self, name: str):
        self.frame.shield.append(name)
        try:
            yield
        finally:
            self.frame.shield.pop()

    @contextmanager
    def bound(self, subs: dict, cons: Iterable = ()):
        fr = self.frame
        fr.subs.append(subs)
        fr.cons.append(list(cons))
        try:
            yield
        finally:
            fr.subs.pop()
            fr.cons.pop()

    # --------------------------------------------------------------- variables
    def _stored(self, name: str) -> Any:
        """Stored value of a name in the running frame or the globals (no '|' bindings)."""
        fr = self.frame
        if fr.kind != "global":
            if name in fr.vars:
                v = fr.vars[name]
                return _MISSING if isinstance(v, UserFunc) else v
            if name in fr.locals:
                return _MISSING
        v = self.globals.get(name, _MISSING)
        return _MISSING if isinstance(v, UserFunc) else v

    def _binding(self, name: str) -> Any:
        """Innermost "|" value of a name, _SHIELD while a special form holds it symbolic, else _MISSING.

        Bindings of the calling frames apply to names that are not parameters/locals of the running
        frame: ``f()|x=3`` substitutes 3 for the global x that f uses (RG p.234), and d(f(),x) does
        not recall a stored x while f() is evaluated (RG p.222)."""
        fr = self.frame
        local = fr.kind != "global" and name in fr.locals
        for f in reversed(self.frames):
            if f is not fr and local:
                break
            if name in f.shield:
                return _SHIELD
            for d in reversed(f.subs):
                if name in d:
                    return d[name]
        return _MISSING

    def lookup(self, name: str, line: int | None = None) -> Any:
        fr = self.frame
        b = self._binding(name)
        if b is _SHIELD:
            return sym(name)
        if b is not _MISSING:
            return b
        if fr.kind != "global" and name in fr.locals and name not in fr.vars:
            raise CalcError(960, f"local variable '{name}' is read before it is assigned", line)
        if name == "ans":
            if fr.kind != "global" or self.answer is _MISSING:
                raise NotEmulated("Ans without a previous result, or inside a function/program", line)
            return self.answer
        v = self._stored(name)
        if v is _MISSING:
            if name == "errcode":
                return sp.Integer(0)             # no error pending (RG p.25, p.132)
            if (isinstance(self.globals.get(name), UserFunc) or name in BUILTINS
                    or isinstance(fr.vars.get(name), UserFunc)):
                raise CalcError(620, f"'{name}' is a function; it must be called with an argument list", line)
            return sym(name)
        return self.refresh(v, name)

    def capture_map(self, symbols: set, exclude: str | None) -> dict:
        out = {}
        for s in symbols:
            n = s.name
            if n == exclude:
                continue
            b = self._binding(n)
            if b is _SHIELD:
                continue
            if b is not _MISSING:
                out[s] = b
            else:
                v = self._stored(n)
                if v is not _MISSING and v != s:     # a parameter that holds its own name stays a symbol
                    out[s] = v
        return out

    def refresh(self, v: Any, exclude: str | None = None) -> Any:
        """Re-evaluate a stored value: capture symbols that have values, apply the current modes."""
        for _ in range(8):
            mapping = self.capture_map(free_symbols(v), exclude)
            if not mapping:
                break
            v = self.m.subst(v, mapping)
        else:
            raise CalcError(190, "symbols keep being replaced by values that contain them")
        return self.resettle(v)

    def resettle(self, v: Any) -> Any:
        """Apply the current modes to an existing value (complex entries count as given input)."""
        if is_expr(v):
            return self.m.settle(v, v.has(sp.I))
        if isinstance(v, (CalcList, CalcMatrix)):
            return map_value(v, self.resettle)
        if isinstance(v, (CalcRel, CalcLogic)):
            return self.m.settle_value(v, True)
        return v

    @staticmethod
    def check_name(name: str, line: int | None = None, limit: int = MAX_NAME) -> None:
        """Naming rules of the desktop software guide (SS p.110): 1 to 16 characters (the lexer already refuses a
        leading underscore and Π)."""
        if len(name) > limit:
            raise CalcError(990, f"'{name}' has {len(name)} characters (maximum {limit})", line)

    def scope_for_write(self, name: str, line: int | None = None) -> dict:
        fr = self.frame
        if name in _reserved_names() or name in self.calc_names or name.startswith("@"):
            raise CalcError(870, f"'{name}' cannot be assigned", line)
        if "\\" in name:
            raise CalcError(None, "Invalid use of library pathname (error 1170)", line)
        self.check_name(name, line)
        if fr.kind == "func":
            if name not in fr.locals:
                raise CalcError(450, f"a function can store to local variables only; '{name}' is not a "
                                   "parameter and not declared Local", line)
            return fr.vars
        if fr.kind == "prgm" and name in fr.locals:
            return fr.vars
        return self.globals

    def assign(self, name: str, value: Any, line: int | None = None) -> None:
        scope = self.scope_for_write(name, line)
        if any(s.name == name for s in free_symbols(value)):
            raise CalcError(190, f"the value stored to '{name}' contains '{name}' itself", line)
        if isinstance(self.globals.get(name), UserFunc) and scope is self.globals:
            del self.globals[name]
        scope[name] = value

    def resolve_var(self, node: Any, what: str) -> sp.Symbol:
        """Variable argument of d(), solve(), seq() ...: "simplified only to the extent that it does
        not lead to a non-variable" (RG p.222).

        A parameter that holds the user's symbol resolves to that symbol.  Locals are never symbolic
        (PE p.18): an unassigned Local raises "Variable is not defined" (PE p.17); a Local or parameter
        that holds anything but a symbol is refused, because the guide does not say what the calculator
        does with it.  A global variable with a stored value stays the variable (RG p.222)."""
        while isinstance(node, P.Paren):
            node = node.x
        if not isinstance(node, P.Name) or node.name in CONSTANTS:
            raise CalcError(140, what, getattr(node, "line", None))
        name, seen = node.name, set()
        while self._binding(name) is not _SHIELD:
            v = self._stored(name)
            if isinstance(v, sp.Symbol) and v.name not in seen:
                seen.add(name)
                name = v.name
            else:
                break
        fr = self.frame
        if fr.kind != "global" and name in fr.locals and self._binding(name) is _MISSING:
            if name not in fr.vars:
                raise CalcError(960, f"{what}: local variable '{name}' has no value; a Local cannot be used "
                                   "for symbolic calculations (PE p.18)", node.line)
            if not isinstance(fr.vars[name], sp.Symbol):
                raise NotEmulated(f"{what}: '{name}' is a local variable/parameter that holds a value, not a "
                                  "variable name (\"Functions and programs cannot use a local variable to "
                                  "perform symbolic calculations\", PE p.18)", node.line)
        return sym(name)

    def has_value(self, var: sp.Symbol) -> bool:
        """True if the variable has a stored value or a "|" value (it is 'defined')."""
        b = self._binding(var.name)
        if b is _SHIELD:
            return False
        if b is not _MISSING:
            return True
        v = self._stored(var.name)
        return v is not _MISSING and v != var

    def constraints_for(self, var: sp.Symbol) -> list[CalcRel]:
        """Active '|' constraints that restrict ``var`` (normalised to var on the left)."""
        flip = {"<": ">", ">": "<", "≤": "≥", "≥": "≤", "≠": "≠"}
        out = []
        for frame in self.frames:
            for group in frame.cons:
                for rel in group:
                    if rel.lhs == var and is_expr(rel.rhs) and var not in rel.rhs.free_symbols:
                        out.append(rel)
                    elif rel.rhs == var and is_expr(rel.lhs) and var not in rel.lhs.free_symbols:
                        out.append(CalcRel(flip[rel.op], var, rel.lhs))
        return out

    def any_constraints(self) -> bool:
        return any(group for frame in self.frames for group in frame.cons)

    # ------------------------------------------------------------- expressions
    def ev(self, node: Any) -> Any:
        try:
            return getattr(self, "ev_" + type(node).__name__)(node)
        except CalcError as e:
            raise e.at(getattr(node, "line", None))

    def ev_Num(self, n):
        return self.m.settle(n.value)

    def ev_Str(self, n):
        return n.value

    def ev_Paren(self, n):
        return self.ev(n.x)

    def ev_Name(self, n):
        if n.name in CONSTANTS:
            return self.m.settle_value(CONSTANTS[n.name], True)
        return self.lookup(n.name, n.line)

    def ev_ListLit(self, n):
        items = [self.ev(x) for x in n.items]
        for x in items:
            if isinstance(x, (CalcList, CalcMatrix)):
                raise CalcError(510, "a list cannot contain a list or a matrix")
        return CalcList(items)

    def ev_MatLit(self, n):
        rows = [[self.ev(x) for x in row] for row in n.rows]
        for row in rows:
            for x in row:
                if isinstance(x, (CalcList, CalcMatrix)):
                    raise CalcError(510, "a matrix element cannot be a list or a matrix")
        return CalcMatrix(rows)

    def ev_Unary(self, n):
        v = self.ev(n.x)
        return self.m.neg(v) if n.op == "neg" else self.m.lnot(v)

    def ev_Binary(self, n):
        if n.op == "^":
            base = n.a
            while isinstance(base, P.Paren):
                base = base.x
            if isinstance(base, P.Name) and base.name == "@e":
                # e^(Expr1) is the exponential function and the same as exp(Expr1) (RG p.59, p.65), also in
                # Approximate mode, where the constant e alone is the decimal 2.718281828459
                return self.ev(P.Call("exp", [n.b], n.line))
        a, b = self.ev(n.a), self.ev(n.b)
        if n.op in _ARITH:
            return self.m.binary(n.op, a, b)
        if n.op in REL_OPS:
            return self.m.compare(n.op, a, b)
        if n.op in _LOGIC:
            return self.m.logic(n.op, a, b)
        if not (isinstance(a, str) and isinstance(b, str)):
            raise CalcError(130, "both operands of & must be strings (use string())")
        return a + b

    def ev_Postfix(self, n):
        v = self.ev(n.x)
        if n.op == "ᵀ":
            if not isinstance(v, CalcMatrix):
                raise CalcError(100, "transpose")
            self.m.to_sympy(v)
            return CalcMatrix([self.m.settle(sp.conjugate(v.rows[r][c]), True) for r in range(v.nrows)]
                            for c in range(v.ncols))
        if n.op == "%":
            return self.m.binary("/", v, sp.Integer(100))
        if n.op == "!":
            from .builtins import factorial_value
            return factorial_value(self, v)
        # degree sign: x*pi/180 in Radian, unchanged in Degree, x*10/9 in Gradian (RG p.230);
        # radian sign: x*180/pi in Degree, x*200/pi in Gradian (RG p.229)
        factor = (sp.pi / 180) / self.m.k if n.op == "°" else 1 / self.m.k
        return self.m.binary("*", v, factor)

    def ev_Index(self, n):
        obj = self.ev(n.obj)
        idx = [self.m.as_int(self.ev(i), "index") for i in n.idx]
        if isinstance(obj, CalcList):
            if len(idx) != 1:
                raise CalcError(950, "a list has one subscript")
            if not 1 <= idx[0] <= len(obj):
                raise CalcError(230, f"list index {idx[0]} outside 1..{len(obj)}")
            return obj.items[idx[0] - 1]
        if isinstance(obj, CalcMatrix):
            if not 1 <= idx[0] <= obj.nrows or (len(idx) == 2 and not 1 <= idx[1] <= obj.ncols):
                raise CalcError(230, f"matrix index {idx} outside {obj.nrows}x{obj.ncols}")
            return CalcMatrix([obj.rows[idx[0] - 1]]) if len(idx) == 1 else obj.rows[idx[0] - 1][idx[1] - 1]
        raise CalcError(510, "only lists and matrices can be indexed")

    def ev_Prime(self, n):
        if self.prime is not None and n.name == self.prime[0] and n.order == 1:
            return self.prime[1]
        raise CalcError(910, "the prime symbol is valid inside deSolve() only")

    def ev_Assign(self, n):
        raise CalcError(910, "an assignment cannot be part of an expression")

    def ev_With(self, n):
        subs, patterns, cons = self.parse_constraint(n.cond)
        with self.bound(subs, cons):
            v = self.ev(n.expr)
        for pat, repl in patterns:
            v = self.resettle(map_value(v, lambda e: e.subs(pat, repl) if is_expr(e) else e))
        return self.assume(v, cons) if cons else v

    def assume(self, v: Any, cons: list) -> Any:
        """"Interval constraints also permit simplification that otherwise might be invalid" (RG p.234):
        a constraint that fixes the sign of a variable lets powers and absolute values of that variable
        simplify (√(x)·√(1/x)|x>0 = 1, abs(x)|x<0 = −x)."""
        flip = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}
        signs: dict[sp.Symbol, dict] = {}
        for rel in cons:
            op, var, bound = rel.op, rel.lhs, rel.rhs
            if not isinstance(var, sp.Symbol) and isinstance(bound, sp.Symbol) and op in flip:
                op, var, bound = flip[op], bound, var
            if not isinstance(var, sp.Symbol) or op not in flip or not is_expr(bound):
                continue
            c = self.m.cmp(bound, sp.Integer(0))
            if c is None:
                continue
            if op in (">", "≥") and c >= 0:
                signs[var] = {"positive": True} if (op == ">" or c > 0) else {"nonnegative": True}
            elif op in ("<", "≤") and c <= 0:
                signs[var] = {"negative": True} if (op == "<" or c < 0) else {"nonpositive": True}
        if not signs:
            return v
        there = {s: sp.Dummy(s.name, real=True, **kw) for s, kw in signs.items()}
        back = {d: s for s, d in there.items()}

        def one(e: Any) -> Any:
            if not is_expr(e) or not (e.free_symbols & there.keys()):
                return e
            try:
                r = sp.powsimp(e.xreplace(there)).xreplace(back)
            except (TypeError, ValueError):
                return e
            return self.m.settle(r, r.has(sp.I))

        return map_value(v, one)

    def parse_constraint(self, node: Any) -> tuple[dict, list, list]:
        """Split the right operand of '|' into substitutions, pattern substitutions and constraints."""
        while isinstance(node, P.Paren):
            node = node.x
        if isinstance(node, P.Binary) and node.op == "and":
            a, b = self.parse_constraint(node.a), self.parse_constraint(node.b)
            return {**a[0], **b[0]}, a[1] + b[1], a[2] + b[2]
        if isinstance(node, P.Binary) and node.op == "or":
            raise NotEmulated("a \"|\" constraint joined by 'or' (RG p.234 gives the syntax, the error table "
                              "on p.264 calls it invalid)", node.line)
        if not (isinstance(node, P.Binary) and node.op in REL_OPS):
            raise CalcError(200, "the right side of | must be relations joined by 'and'", getattr(node, "line", None))
        fr = self.frame
        if isinstance(node.a, P.Name) and node.a.name not in CONSTANTS:
            name = node.a.name
            if fr.kind != "global" and name in fr.locals:
                raise NotEmulated(f"'{name}' on the left side of a | constraint is a local/parameter; the "
                                  "guide does not define whether it is evaluated to the symbol it holds "
                                  "(use limit(), seq() or a literal global symbol)", node.line)
            if node.op == "=":
                return {name: self.ev(node.b)}, [], []
            return {}, [], [CalcRel(node.op, sym(name), self.ev(node.b))]
        lhs, rhs = self.ev(node.a), self.ev(node.b)
        if node.op == "=":
            if not (is_expr(lhs) and is_expr(rhs)):
                raise CalcError(200, "substitution needs expressions", node.line)
            return {}, [(lhs, rhs)], []
        rel = self.m.compare(node.op, lhs, rhs)
        return {}, [], [rel] if isinstance(rel, CalcRel) else []

    def ev_Call(self, n):
        name = n.name
        target = self.find_function(name, n.line)
        if target is not None:
            if target.kind == "prgm":
                raise CalcError(580, f"program '{name}' used inside an expression", n.line)
            return self.call_user(target, [self.ev(a) for a in n.args], n.line)
        b = BUILTINS.get(name)
        if b is None:
            if self._stored(name) is not _MISSING or (self.frame.kind != "global" and name in self.frame.locals):
                raise CalcError(750, f"'{name}' is a variable", n.line)
            raise NotWhitelisted(name, name in self.calc_names, n.line)
        b.check_arity(len(n.args))
        result = b.fn(self, n.args) if b.special else b.fn(self, *[self.ev(a) for a in n.args])
        return result if b.final else self.resettle(result)

    def find_function(self, name: str, line: int | None = None) -> UserFunc | None:
        if "\\" in name:
            lib, _, obj = name.partition("\\")
            if lib not in self.libraries:
                raise CalcError(None, f"Library document not found: {lib} (error 1190)", line)
            if obj not in self.libraries[lib] or not isinstance(self.globals.get(obj), UserFunc):
                raise CalcError(None, f"Library variable not found: {name} (error 1200)", line)
            name = obj
        fr = self.frame
        if fr.kind != "global" and name in fr.locals:
            f = fr.vars.get(name)                # a local function / internal subroutine (PE p.18-19)
            return f if isinstance(f, UserFunc) else None
        f = self.globals.get(name)
        return f if isinstance(f, UserFunc) else None

    def call_user(self, f: UserFunc, args: list, line: int | None = None) -> Any:
        if len(args) != len(f.params):
            raise CalcError(930 if len(args) < len(f.params) else 940,
                          f"{f.name}({','.join(f.params)}) called with {len(args)} argument(s)", line)
        if len(self.frames) > MAX_DEPTH:
            raise CalcError(860, f.name, line)
        kind = "prgm" if f.kind == "prgm" else "func"
        self.frames.append(Frame(kind, f.name, dict(zip(f.params, args)), dict(self.modes)))
        result = _MISSING
        try:
            if f.kind == "expr":
                result = self.ev(f.body)
            else:
                try:
                    self.run(f.body)
                    result = self.frame.last
                except ReturnSignal as r:
                    result = r.value
                # a StopSignal is not caught here: Stop "terminates the program" (RG p.181), i.e. the
                # whole run; only Return leaves just the subroutine (PE p.20)
        finally:
            self.frames.pop()
        if kind == "prgm":
            return None
        if result is _MISSING or result is None:
            raise CalcError(10, f.name, line)
        return self.resettle(result)

    # --------------------------------------------------------------- statements
    def run_text(self, text: str) -> Any:
        """expr(String): parse and execute text in the running frame (RG p.67)."""
        stmts = P.parse_program(text)
        if len(stmts) == 1 and isinstance(stmts[0], P.ExprStmt):
            return self.ev(stmts[0].expr)
        self.run(stmts)
        last = self.frame.last
        return None if last is _MISSING else last

    def run(self, stmts: list) -> None:
        for st in stmts:
            self.steps += 1
            if self.steps > MAX_STEPS:
                raise CalcError(None, "emulator: statement limit exceeded (endless loop?)", st.line)
            try:
                getattr(self, "ex_" + type(st).__name__)(st)
            except CalcError as e:
                raise e.at(st.line)

    def in_func(self) -> bool:
        return self.frame.kind == "func"

    def forbid_in_func(self, what: str, line: int) -> None:
        if self.in_func():
            raise CalcError(450, f"{what} is not allowed inside a function", line)

    def ex_ExprStmt(self, st):
        e = st.expr
        if isinstance(e, P.Call):
            f = self.find_function(e.name, e.line)
            if f is not None and f.kind == "prgm":
                self.forbid_in_func(f"calling the program '{f.name}'", st.line)
                self.call_user(f, [self.ev(a) for a in e.args], st.line)
                self.frame.last = None
                return
        self.frame.last = self.ev(e)

    def ex_Assign(self, st):
        t = st.target
        if isinstance(t, P.Name):
            value = self.ev(st.expr)
            self.assign(t.name, value, st.line)
        elif isinstance(t, P.Index):
            value = self.ev(st.expr)
            self.assign_element(t, value, st.line)
        else:
            self.define(P.Define(t.name, [a.name for a in t.args], "expr", st.expr, None, True, st.line))
            value = None
        self.frame.last = value

    def assign_element(self, t: P.Index, value: Any, line: int) -> None:
        name = t.obj.name
        scope = self.scope_for_write(name, line)
        if name not in scope:
            raise CalcError(960, f"'{name}' has no value", line)
        obj = scope[name]
        idx = [self.m.as_int(self.ev(i), "index") for i in t.idx]
        if isinstance(value, (CalcList, CalcMatrix)):
            raise CalcError(510, "an element cannot be a list or a matrix", line)
        if isinstance(obj, CalcList) and len(idx) == 1:
            items = list(obj.items)
            if idx[0] == len(items) + 1:
                items.append(value)      # documented append (index dim+1 extends the list)
            elif 1 <= idx[0] <= len(items):
                items[idx[0] - 1] = value
            else:
                raise CalcError(230, f"list index {idx[0]} outside 1..{len(items) + 1}", line)
            scope[name] = CalcList(items)
        elif isinstance(obj, CalcMatrix) and len(idx) == 2:
            if not (1 <= idx[0] <= obj.nrows and 1 <= idx[1] <= obj.ncols):
                raise CalcError(230, f"matrix index {idx} outside {obj.nrows}x{obj.ncols}", line)
            rows = [list(r) for r in obj.rows]
            rows[idx[0] - 1][idx[1] - 1] = value
            scope[name] = CalcMatrix(rows)
        elif isinstance(obj, CalcMatrix):
            raise NotEmulated("assignment of a whole matrix row m[r]:=...", line)
        else:
            raise CalcError(510, f"'{name}' is not a list or matrix", line)

    def ex_Define(self, st):
        self.define(st)
        self.frame.last = None

    def define(self, st: P.Define) -> None:
        fr = self.frame
        local = fr.kind != "global" and st.name in fr.locals
        if self.in_func() and not (local and st.params is not None):
            # "A function cannot define a global function, but it can define a local function" (PE p.18)
            raise CalcError(450, "a function cannot define a global function or variable", st.line)
        if st.params is None:
            self.assign(st.name, self.ev(st.body), st.line)
            return
        reserved = _reserved_names() | self.calc_names
        if st.name in reserved:
            raise CalcError(870, f"'{st.name}' cannot be defined", st.line)
        self.check_name(st.name, st.line)
        if st.lib and len(st.name) > 15:
            raise CalcError(1180, f"'{st.name}' has {len(st.name)} characters (a library object name has at "
                                "most 15)", st.line)
        for p in st.params:
            if p in reserved:
                raise CalcError(870, f"parameter '{p}'", st.line)
            self.check_name(p, st.line)
        if len(set(st.params)) != len(st.params):
            raise CalcError(None, "Duplicate variable name (error 270)", st.line)
        func = UserFunc(st.name, list(st.params), st.kind, st.body, st.lib)
        if local:
            if fr.kind == "func" and st.kind == "prgm":
                raise CalcError(450, "a function cannot define a program", st.line)
            fr.vars[st.name] = func              # local function / internal subroutine (PE p.18-19)
        else:
            self.globals[st.name] = func

    def ex_Local(self, st):
        fr = self.frame
        if fr.kind == "global":
            raise CalcError(550, "Local", st.line)
        reserved = _reserved_names() | self.calc_names
        for n in st.names:
            if n in reserved or "\\" in n:
                raise CalcError(610, n, st.line)
            self.check_name(n, st.line)
            fr.locals.add(n)

    def condition(self, node: Any, line: int) -> bool:
        v = self.ev(node)
        if not isinstance(v, bool):
            raise CalcError(20, f"condition evaluates to {calc_string(v, self.modes, True)}", line)
        return v

    def ex_If(self, st):
        for cond, block in st.branches:
            if self.condition(cond, st.line):
                self.run(block)
                return
        if st.orelse is not None:
            self.run(st.orelse)

    def _loop_body(self, body: list) -> bool:
        """Run a loop body; returns False when the loop was left with Exit."""
        self.steps += 1
        if self.steps > MAX_STEPS:
            raise CalcError(None, "emulator: statement limit exceeded (endless loop?)")
        self.frame.loops += 1
        try:
            self.run(body)
        except ExitSignal:
            return False
        except CycleSignal:
            pass
        finally:
            self.frame.loops -= 1
        return True

    def ex_For(self, st):
        lo, hi = self.ev(st.lo), self.ev(st.hi)
        step = self.ev(st.step) if st.step is not None else self.m.settle(sp.Integer(1))
        for v, what in ((lo, "start"), (hi, "end"), (step, "step")):
            self.m.as_real(v, f"For {what} value")
        up = self.m.cmp(step, sp.Integer(0))
        if up == 0:
            raise CalcError(260, "For step is 0", st.line)
        if up is None:
            raise NotEmulated("For with a step whose sign cannot be decided", st.line)
        self.assign(st.var, lo, st.line)
        while True:
            c = self.m.cmp(self.lookup(st.var), hi)
            if c is None:
                raise CalcError(20, "For loop variable is not a real number", st.line)
            if c * up > 0:
                break
            if not self._loop_body(st.body):
                break
            self.assign(st.var, self.m.scalar_op("+", self.lookup(st.var), step), st.line)

    def ex_While(self, st):
        while self.condition(st.cond, st.line):
            if not self._loop_body(st.body):
                break

    def ex_Loop(self, st):
        while self._loop_body(st.body):
            pass

    def ex_Return(self, st):
        if self.frame.kind == "global":
            raise CalcError(550, "Return", st.line)
        if st.expr is None:
            if self.in_func():
                raise CalcError(10, "Return without a value inside a function", st.line)
            raise ReturnSignal(None)
        if self.frame.kind == "prgm":
            raise CalcError(None, "Return with a value inside a program (use Return without argument, RG p.152)",
                          st.line)
        raise ReturnSignal(self.ev(st.expr))

    def ex_Try(self, st):
        try:
            self.run(st.body)
        except (NotEmulated, NotWhitelisted):
            raise
        except CalcError as e:
            self.globals["errcode"] = sp.Integer(e.code if e.code is not None else 1)
            self.errors.append(e)
            try:
                self.run(st.handler)
            finally:
                self.errors.pop()

    def ex_Command(self, st):
        c = st.name
        if c in ("exit", "cycle"):
            if not self.frame.loops:
                raise CalcError(560, c.capitalize(), st.line)
            raise ExitSignal() if c == "exit" else CycleSignal()
        if c == "stop":
            self.forbid_in_func("Stop", st.line)
            raise StopSignal()
        if c == "clrerr":
            self.globals["errcode"] = sp.Integer(0)
        elif c == "passerr":
            if self.errors and self.globals.get("errcode", sp.Integer(0)) != 0:
                raise self.errors[-1]
        else:
            raise NotEmulated(f"{c.capitalize()} (Goto/Lbl are outside the supported subset)", st.line)

    def ex_Disp(self, st):
        self.output.append(" ".join(calc_string(self.ev(a), self.modes) for a in st.args))

    def ex_Request(self, st):
        what = "RequestStr" if st.as_string else "Request"
        self.forbid_in_func(what, st.line)
        if self.frame.kind != "prgm":
            raise CalcError(565, what, st.line)
        prompt = self.ev(st.prompt)
        if not isinstance(prompt, str):
            raise CalcError(130, "promptString", st.line)
        if not self.inputs:
            raise CalcError(None, f"emulator: no scripted input left for {what} {prompt!r}", st.line)
        answer = str(self.inputs.popleft())
        show = st.flag is None or not is_zero(self.ev(st.flag))
        if show:
            self.output.append(prompt + answer)
        if st.as_string:
            self.assign(st.target.name, answer, st.line)
        elif isinstance(st.target, P.Call):
            self.define(P.Define(st.target.name, [a.name for a in st.target.args], "expr",
                                 P.parse_expression(answer), None, True, st.line))
        else:
            self.assign(st.target.name, self.ev(P.parse_expression(answer)), st.line)
        if st.status is not None:
            self.assign(st.status.name, sp.Integer(1), st.line)

    def ex_Text(self, st):
        self.forbid_in_func("Text", st.line)
        if self.frame.kind != "prgm":
            raise CalcError(565, "Text", st.line)
        text = self.ev(st.expr)
        if not isinstance(text, str):
            raise CalcError(130, "promptString", st.line)
        if st.flag is None or not is_zero(self.ev(st.flag)):
            self.output.append(text)

    def ex_NameList(self, st):
        self.forbid_in_func({"delvar": "DelVar", "sorta": "SortA", "sortd": "SortD"}[st.cmd], st.line)
        if st.cmd == "delvar":
            for n in st.names:
                fr = self.frame
                scope = fr.vars if fr.kind == "prgm" and n in fr.locals else self.globals
                scope.pop(n, None)
            return
        scopes = [self.scope_for_write(n, st.line) for n in st.names]
        lists = []
        for n, scope in zip(st.names, scopes):
            v = scope.get(n)
            if isinstance(v, CalcMatrix) and 1 in (v.nrows, v.ncols):
                raise NotEmulated("SortA/SortD of a vector (documented on RG p.175, not emulated)", st.line)
            if not isinstance(v, CalcList):
                raise CalcError(90, f"SortA/SortD argument '{n}'", st.line)
            lists.append(v)
        if len({len(x) for x in lists}) != 1:
            raise CalcError(240, "SortA/SortD lists", st.line)
        # void elements of the first list go to the bottom (RG p.253)
        first = lists[0].items
        filled = [i for i, x in enumerate(first) if x is not VOID]
        keys = {i: self.m.as_real(first[i], "SortA/SortD element") for i in filled}
        order = sorted(filled, key=lambda i: keys[i], reverse=st.cmd == "sortd")
        order += [i for i, x in enumerate(first) if x is VOID]
        for n, scope, lst in zip(st.names, scopes, lists):
            scope[n] = CalcList(lst.items[i] for i in order)

    # ---------------------------------------------------------------- top level
    def execute(self, text: str) -> Any:
        """Run entry-line text; returns the value of the last statement (None for commands)."""
        stmts = P.parse_program(text)
        self.steps = 0
        base = len(self.frames)
        self.frame.last = None
        try:
            self.run(stmts)
        except ReturnSignal as r:
            return r.value
        except StopSignal:
            return None
        except Signal:
            raise CalcError(560, "Exit/Cycle") from None
        except CalcError:
            raise
        except Exception as exc:
            # a Python-level failure inside sympy/mpmath/scipy (ValueError, PolynomialError, PoleError,
            # NoConvergence ...) must never look like a calculator result nor escape as a traceback
            raise NotEmulated(f"internal emulator error ({type(exc).__name__}: {exc})") from exc
        finally:
            del self.frames[base:]
        last = self.frame.last
        if last is _MISSING or last is None:
            return None
        self.answer = last
        return last


class Calculator:
    """A calculator document: global variables, mode settings and loaded library functions.

    >>> calc = Calculator(angle="deg")
    >>> calc.eval("sin(30)")
    1/2

    ``angle``: "rad" | "deg" | "grad";  ``calc``: "auto" | "approx";
    ``cplx``: "real" | "rect";  ``zeros_order``: "asc" | "desc" — the order in
    which solve()/zeros() deliver several solutions (the calculator does not
    document an order, so library code must not depend on it).
    """

    def __init__(self, angle: str = "rad", calc: str = "auto", cplx: str = "real", zeros_order: str = "asc"):
        if zeros_order not in ("asc", "desc"):
            raise ValueError("zeros_order must be 'asc' or 'desc'")
        from . import library  # late import: library imports the linter, which imports the registry
        self.interp = Interp(make_modes(angle, calc, cplx), zeros_order)
        # the suffix of deSolve's arbitrary constant changes from call to call on the calculator (RG p.50);
        # a different start in the "desc" runs keeps library code from relying on a particular number
        self.interp.constant_index = 1 if zeros_order == "asc" else 4
        self.interp.calc_names = {n for n in library.calc_builtin_names() if len(n) > 1} - set(BUILTINS)
        self.metadata: dict[str, dict] = {}

    @property
    def modes(self) -> dict:
        """Mode dict of the document (mode integer -> setting integer)."""
        return self.interp.frames[0].modes

    @property
    def output(self) -> list[str]:
        """Lines written by Disp/Request/Text so far."""
        return self.interp.output

    def set_inputs(self, *answers: str) -> None:
        """Queue the answers that Request/RequestStr will receive (as typed text)."""
        self.interp.inputs.extend(answers)

    def eval(self, text: str) -> Any:
        """Evaluate entry-line text exactly as a user would type it.

        Statements may be separated by ``:`` or newlines.  Returns the value of
        the last statement, or ``None`` for commands such as Define.
        """
        return self.interp.execute(text)

    def load(self, path: str | Path, form: str = "newline", lint: bool = True, libname: str = "mathe") -> list[str]:
        """Define every ``.bas`` function below ``path`` (a file or a folder).

        ``form``: "newline" (multi-line text incl. the © line) or "colon"
        (statements joined by ':' without the comment line).  With ``lint`` the
        files must pass the linter.  Returns the defined names.
        """
        from . import library
        names = []
        for src in library.load_sources(path, lint=lint):
            self.eval(src.text(form))
            self.metadata[src.name] = src.meta
            self.interp.libraries.setdefault(libname, set()).add(src.name)
            names.append(src.name)
        return names

    def string(self, value: Any) -> str:
        """Text of a value as string() / the history would show it."""
        return calc_string(value, self.modes, quote=True)

    def table(self, value: Any) -> dict[str, Any]:
        """Convert a result table (matrix whose first column holds labels) to ``{label: value}``.

        Rows with more than two columns map the label to the list of the remaining cells.
        """
        if not isinstance(value, CalcMatrix) or value.ncols < 2:
            raise ValueError(f"not a result table: {value!r}")
        out = {}
        for row in value.rows:
            if not isinstance(row[0], str):
                raise ValueError(f"table label is not a string: {row[0]!r}")
            out[row[0]] = row[1] if len(row) == 2 else list(row[1:])
        return out


