"""Stand-ins for the device's math server behind ``math.eval`` / ``math.evalStr``.

Contract that both classes imitate (Lua scripting API reference p.35-36):

* ``math.eval(expr)``    -> Lua number / string / boolean on success (approximate
  mode); ``nil, errorNumber`` on error; ``nil, "incompatible data type."`` for
  symbolic results.  Lists and matrices are NOT returned as tables by default
  (the documentation is contradictory, the app must not depend on it).
* ``math.evalStr(expr)`` -> string (minus sign U+2212, exponent marker U+F000,
  imaginary unit U+F02F); nothing for commands without a result;
  ``nil, errorNumber`` on error.

``FakeMathServer``  scriptable behaviours for every installer fallback path and
                    canned results; no Basic code is executed.
``EmuMathServer``   adapter to ``emulator.Calculator``: the real Basic
                    sources run, so install -> self-test -> guided evaluation
                    work end to end.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Callable

MINUS = "−"
EXP = ""
IMAG = ""
INCOMPATIBLE = "incompatible data type."


class CalcErr(Exception):
    """An error of the math server with its error number."""

    def __init__(self, code: int | str):
        super().__init__("device error %s" % (code,))
        self.code = code


@dataclass
class Exact:
    """An exact result: the text the calculator prints and its numeric value."""

    text: str
    value: float | complex | None = None


@dataclass
class Sym:
    """A symbolic result without a numeric value (e.g. ``x^2*cos(x)``)."""

    text: str


class Mat(list):
    """A matrix: list of rows."""


NOVALUE = object()          # result of a command such as Define or DelVar


class GetType(str):
    """Result of getType(): a string whose evalStr text may lack the quotes."""


# ----------------------------------------------------------------- formatting
def fmt_float(x: float) -> str:
    """Full-precision float text in the device's style (12 significant digits)."""
    if x != x:
        return "undef"
    if math.isinf(x):
        return (MINUS if x < 0 else "") + "∞"
    s = "%.12g" % abs(x)
    if "e" in s:
        mant, exp = s.split("e")
        if "." not in mant:
            mant += "."
        e = int(exp)
        s = mant + EXP + (MINUS if e < 0 else "") + str(abs(e))
    elif "." not in s:
        s += "."
    return (MINUS if x < 0 else "") + s


def fmt_complex(z: complex) -> str:
    if abs(z.imag) < 1e-300:
        return fmt_float(z.real)
    im = fmt_float(abs(z.imag)) + "*" + IMAG
    if abs(z.real) < 1e-300:
        return (MINUS if z.imag < 0 else "") + im
    return fmt_float(z.real) + ("-" if z.imag < 0 else "+") + im


def fmt_value(v: Any, approx: bool = False, matrix_style: str = "brackets") -> str:
    """Text of a result as ``math.evalStr`` would return it."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        if approx:
            return fmt_float(float(v))
        return (MINUS if v < 0 else "") + str(abs(v))
    if isinstance(v, float):
        return fmt_float(v)
    if isinstance(v, complex):
        return fmt_complex(v)
    if isinstance(v, str):
        return '"' + v.replace('"', '""') + '"'
    if isinstance(v, Exact):
        if approx and v.value is not None:
            return fmt_value(v.value if isinstance(v.value, complex) else float(v.value), True)
        return v.text
    if isinstance(v, Sym):
        return v.text
    if isinstance(v, Mat):
        rows = [",".join(fmt_value(c, approx, matrix_style) for c in row) for row in v]
        if matrix_style == "semicolon":
            return "[" + ";".join(rows) + "]"
        return "[" + "".join("[" + r + "]" for r in rows) + "]"
    if isinstance(v, (list, tuple)):
        return "{" + ",".join(fmt_value(c, approx, matrix_style) for c in v) + "}"
    raise TypeError("cannot format %r" % (v,))


def _split_top(text: str, sep: str) -> list[str]:
    out, depth, start, i, n = [], 0, 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = text.find('"', i + 1)
            if j == -1:
                break
            i = j
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == sep and depth == 0 and not (sep == ":" and text[i + 1:i + 2] == "="):
            out.append(text[start:i])
            start = i + 1
        i += 1
    out.append(text[start:])
    return out


# ------------------------------------------------------------------------ base
class MathServer:
    """Interface used by ``lua_harness.runtime``."""

    cost_ms = 15            # simulated duration of one math server call

    def eval(self, expr: str) -> tuple[Any, Any]:          # pragma: no cover - interface
        raise NotImplementedError

    def eval_str(self, expr: str) -> tuple[Any, Any]:      # pragma: no cover - interface
        raise NotImplementedError


@dataclass
class FakeFunc:
    name: str
    params: str
    statements: list[str]
    libpub: bool
    text: str
    variant: str
    list_form: bool
    broken: bool = False


class FakeMathServer(MathServer):
    """Scriptable fake.  Behaviour switches (all can be changed at any time):

    accept_cr            Define text containing CR + ":" line breaks is accepted
    accept_comment       a (c) comment line inside a Define is accepted
    accept_libpub        ``Define LibPub`` is accepted
    accept_string_matrix strings inside a matrix literal are accepted
    accept_string_list   strings inside a list literal are accepted
    accept_define        ``Define`` works at all
    comment_breaks       a Define with a comment line "succeeds" (type FUNC) but
                         the function cannot be called (error 10)
    fail_names           names whose Define always fails
    define_result        None: Define returns nothing; "incompatible": math.eval
                         returns nil, "incompatible data type." after a success
    gettype_quotes       evalStr("getType(..)") returns the text with quotes
    gettype_str_only     math.eval("getType(..)") is unusable
    index_calls          ``call[r,k]`` / ``call[i]`` on a function result works
    eval_tables          math.eval returns Lua tables for lists / matrices
    matrix_style         "brackets" -> [[a,b][c,d]], "semicolon" -> [a,b;c,d]
    gen2                 ``DrawLine`` answers error 930 (second-generation handheld)
                         instead of a symbol
    libpub_works         ``Define LibPub`` really makes a public library object
                         (False: accepted, but getVarInfo() does not say "LibPub ")
    varinfo              "names"  -> getVarInfo() rows start with the variable name
                         "quoted" -> ... with the name as a string
                         "values" -> ... with something else (the name is not readable)
                         "none"   -> getVarInfo() answers "NONE"
                         an int   -> getVarInfo() raises this error number
    reparse_exact        ``approx(<text of an exact result>)`` works (the result
                         text can be sent back to the math server)

    ``canned[expr]`` overrides any result (value, ``CalcErr`` instance or callable),
    ``models[name]`` computes the result of an installed function from its
    parsed arguments, ``vars[name]`` are variables of the document (e.g. x).
    """

    def __init__(self, models: dict[str, Callable] | None = None, **behaviour: Any):
        self.accept_cr = True
        self.accept_comment = True
        self.accept_libpub = True
        self.accept_string_matrix = True
        self.accept_string_list = True
        self.accept_define = True
        self.comment_breaks = False
        self.fail_names: set[str] = set()
        self.define_result: str | None = None
        self.gettype_quotes = True
        self.gettype_str_only = False
        self.index_calls = True
        self.eval_tables = False
        self.matrix_style = "brackets"
        self.gen2 = True
        self.libpub_works = True
        self.varinfo: Any = "names"
        self.reparse_exact = True
        self.define_error = 910
        self.libpub_error = 410
        self.string_matrix_error = 210
        for k, v in behaviour.items():
            if not hasattr(self, k):
                raise AttributeError("unknown behaviour %r" % k)
            setattr(self, k, v)
        self.models: dict[str, Callable] = dict(models or {})
        self.default_model: Callable | None = None
        self.canned: dict[str, Any] = {}
        self.funcs: dict[str, FakeFunc] = {}
        self.vars: dict[str, Any] = {}
        self.exacts: dict[str, Any] = {}              # text of an exact result -> the result
        self.log: list[tuple[str, str]] = []          # (api, expression)

    # ------------------------------------------------------------- public API
    def eval(self, expr: str) -> tuple[Any, Any]:
        self.log.append(("eval", expr))
        try:
            v = self._compute(expr.strip())
        except CalcErr as e:
            return None, e.code
        if v is NOVALUE:
            if self.define_result == "incompatible":
                return None, INCOMPATIBLE
            return None, None
        if isinstance(v, GetType):
            if self.gettype_str_only:
                return None, INCOMPATIBLE
            return str(v), None
        return self._to_lua(v)

    def eval_str(self, expr: str) -> tuple[Any, Any]:
        self.log.append(("evalStr", expr))
        try:
            v = self._compute(expr.strip())
        except CalcErr as e:
            return None, e.code
        if v is NOVALUE:
            return None, None
        if isinstance(v, GetType):
            return ('"%s"' % v if self.gettype_quotes else str(v)), None
        self._remember(v)
        return fmt_value(v, False, self.matrix_style), None

    def _remember(self, v: Any) -> None:
        """Exact results can be sent back as text (``approx(25*π)``), also with the keyboard minus."""
        if isinstance(v, Exact):
            self.exacts[v.text] = v
            self.exacts[v.text.replace(MINUS, "-")] = v
        elif isinstance(v, (list, tuple)):
            for x in v:
                self._remember(x)

    # convenience for tests
    def defines(self) -> list[str]:
        return [e for _, e in self.log if e.startswith("Define")]

    def count(self, prefix: str) -> int:
        return sum(1 for _, e in self.log if e.startswith(prefix))

    def install(self, defs: list[dict], variant: str = "A", form: str = "matrix") -> None:
        """Pre-install definitions (as if a saved document was opened again)."""
        for d in defs:
            alt = d.get("alt") or {}
            lines = [alt[i] if form == "list" and i in alt else line for i, line in enumerate(d["lines"], 1)]
            params = d["head"][d["head"].index("(") + 1:d["head"].rindex(")")]
            self.funcs[d["name"].lower()] = FakeFunc(d["name"], params, ["Func"] + lines + ["EndFunc"],
                                                    variant in "AB", "", variant, form == "list")

    # ------------------------------------------------------------ conversions
    def _to_lua(self, v: Any) -> tuple[Any, Any]:
        if isinstance(v, bool):
            return v, None
        if isinstance(v, (int, float)):
            return float(v), None
        if isinstance(v, str):
            return v, None
        if isinstance(v, Exact):
            if isinstance(v.value, (int, float)) and not isinstance(v.value, bool):
                return float(v.value), None
            return None, INCOMPATIBLE
        if isinstance(v, (list, tuple)) and self.eval_tables:
            return self._table(v), None
        return None, INCOMPATIBLE

    def _table(self, v: Any) -> Any:
        if isinstance(v, (list, tuple)):
            return [self._table(x) for x in v]
        if isinstance(v, Exact):
            return v.value
        if isinstance(v, Sym):
            return v.text
        return v

    # -------------------------------------------------------------- evaluator
    def _compute(self, expr: str) -> Any:
        if expr in self.canned:
            return self._canned(self.canned[expr])
        if expr.startswith("Define"):
            return self._define(expr)
        if expr == "getVarInfo()":
            return self._var_info()
        if self.reparse_exact and expr in self.exacts:
            return self.exacts[expr]
        m = re.match(r"^DelVar\s+(.+)$", expr)
        if m:
            for name in m.group(1).split(","):
                self.funcs.pop(name.strip().lower(), None)
                self.vars.pop(name.strip().lower(), None)
            return NOVALUE
        m = re.match(r"^getType\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)$", expr)
        if m:
            return GetType(self._type_of(m.group(1).lower()))
        if expr == "DrawLine":
            if self.gen2:
                raise CalcErr(930)
            return Sym("drawline")
        m = re.match(r"^approx\((.*)\)$", expr, re.S)
        if m and self._balanced(m.group(1)):
            return self._approx(self._compute(m.group(1).strip()))
        m = re.match(r"^(.*\))\[(\d+)(?:,(\d+))?\]$", expr, re.S)
        if m and self._balanced(m.group(1)):
            if not self.index_calls:
                raise CalcErr(910)
            return self._index(self._compute(m.group(1)), int(m.group(2)), m.group(3) and int(m.group(3)))
        if expr[:1] in '[{"' or re.match(r"^[\d.−-]", expr):
            return self._literal(expr)
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\((.*)\)$", expr, re.S)
        if m and self._balanced(m.group(2)):
            return self._call(m.group(1), m.group(2), expr)
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", expr):
            if expr.lower() in self.vars:
                return self.vars[expr.lower()]
            return Sym(expr.lower())
        return Sym(expr)

    def _canned(self, c: Any) -> Any:
        if callable(c):
            c = c()
        if isinstance(c, CalcErr):
            raise c
        return c

    @staticmethod
    def _balanced(text: str) -> bool:
        depth, instr = 0, False
        for c in text:
            if c == '"':
                instr = not instr
            elif instr:
                continue
            elif c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
                if depth < 0:
                    return False
        return depth == 0 and not instr

    def _type_of(self, name: str) -> str:
        if name in self.funcs:
            return "FUNC"
        if name in self.vars:
            v = self.vars[name]
            if isinstance(v, str):
                return "STR"
            if isinstance(v, Mat):
                return "MAT"
            if isinstance(v, list):
                return "LIST"
            if isinstance(v, Sym):
                return "EXPR"
            return "NUM"
        return "NONE"

    def _var_info(self) -> Any:
        """getVarInfo(): [name, type, library access, locked] per variable, or "NONE"."""
        if isinstance(self.varinfo, int):
            raise CalcErr(self.varinfo)
        rows = []
        for name in sorted(set(self.funcs) | set(self.vars)):
            f = self.funcs.get(name)
            access = "LibPub " if (f is not None and f.libpub and self.libpub_works) else ""
            first: Any = Sym(name)
            if self.varinfo == "quoted":
                first = name
            elif self.varinfo == "values":
                first = 0
            rows.append([first, self._type_of(name), access, 0])
        if not rows or self.varinfo == "none":
            return "NONE"
        return Mat(rows)

    def _approx(self, v: Any) -> Any:
        if isinstance(v, Mat):
            return Mat([[self._approx(c) for c in row] for row in v])
        if isinstance(v, (list, tuple)):
            return [self._approx(c) for c in v]
        if isinstance(v, bool) or isinstance(v, str):
            return v
        if isinstance(v, int):
            return float(v)
        if isinstance(v, Exact) and v.value is not None:
            return v.value if isinstance(v.value, complex) else float(v.value)
        return v

    def _index(self, v: Any, r: int, k: int | None) -> Any:
        if isinstance(v, GetType):
            raise CalcErr(210)
        if isinstance(v, Mat):
            if k is None or not (1 <= r <= len(v)) or not (1 <= k <= len(v[r - 1])):
                raise CalcErr(230)
            return v[r - 1][k - 1]
        if isinstance(v, (list, tuple)):
            if k is not None or not (1 <= r <= len(v)):
                raise CalcErr(230)
            return v[r - 1]
        raise CalcErr(210)

    def _literal(self, text: str) -> Any:
        t = text.strip()
        if t.startswith('"') and t.endswith('"') and len(t) >= 2:
            return t[1:-1].replace('""', '"')
        if t.startswith("{") and t.endswith("}"):
            items = [self._literal(c) for c in _split_top(t[1:-1], ",")] if t[1:-1].strip() else []
            if not self.accept_string_list and any(isinstance(i, str) for i in items):
                raise CalcErr(self.string_matrix_error)
            return items
        if t.startswith("[") and t.endswith("]"):
            inner = t[1:-1].strip()
            if inner.startswith("["):
                rows = [_split_top(r, ",") for r in re.findall(r"\[([^\[\]]*)\]", inner)]
            else:
                rows = [_split_top(r, ",") for r in _split_top(inner, ";")]
            m = Mat([[self._literal(c) for c in row] for row in rows])
            if not self.accept_string_matrix and any(isinstance(c, str) for row in m for c in row):
                raise CalcErr(self.string_matrix_error)
            return m
        num = self._number(t)
        if num is not None:
            return num
        if t.lower() in self.vars:
            return self.vars[t.lower()]
        return Sym(t)

    @staticmethod
    def _number(t: str) -> Any:
        s = t.replace(MINUS, "-").replace(EXP, "e").strip()
        if re.match(r"^-?\d+$", s):
            return int(s)
        if re.match(r"^-?(\d+\.?\d*|\.\d+)(e-?\d+)?$", s):
            return float(s)
        return None

    def _call(self, name: str, argtext: str, expr: str) -> Any:
        f = self.funcs.get(name.lower())
        if f is None:
            return Sym(expr.replace(" ", ""))      # the calculator leaves an unknown call symbolic
        if f.broken:
            raise CalcErr(10)
        args = [self._literal(a) for a in _split_top(argtext, ",")] if argtext.strip() else []
        model = self.models.get(name.lower())
        if model is not None:
            v = model(*args)
        elif self.default_model is not None:
            v = self.default_model(name.lower(), args)
        else:
            return self._interpret(f, args, expr.replace(" ", ""))
        if isinstance(v, CalcErr):
            raise v
        if f.list_form and isinstance(v, Mat) and v and isinstance(v[0][0], str):
            return [c for row in v for c in row]   # label table installed in list form
        return v

    # A function without a Python model is "run" by a tiny interpreter that
    # understands Local, simple assignments and Return of numbers, strings and
    # literal lists / matrices.  Anything else stays symbolic.
    def _interpret(self, f: FakeFunc, args: list, expr: str) -> Any:
        params = [p.strip().lower() for p in f.params.split(",") if p.strip()]
        if len(args) != len(params):
            raise CalcErr(930 if len(args) < len(params) else 940)
        env = dict(zip(params, args))
        for st in f.statements[1:-1]:
            if st.startswith("Local "):
                continue
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):=(.*)$", st)
            if m:
                v = self._arith(m.group(2), env)
                if v is None:
                    return Sym(expr)
                env[m.group(1).lower()] = v
                continue
            m = re.match(r"^Return\s+(.*)$", st)
            if m:
                v = self._returned(m.group(1).strip(), env)
                return Sym(expr) if v is None else v
            return Sym(expr)                       # control structures are not interpreted
        raise CalcErr(10)

    def _returned(self, text: str, env: dict) -> Any:
        if text.startswith('"') and text.endswith('"'):
            return text[1:-1].replace('""', '"')
        if text.startswith("[") and text.endswith("]"):
            inner = text[1:-1].strip()
            if inner.startswith("["):
                rows = [_split_top(r, ",") for r in re.findall(r"\[([^\[\]]*)\]", inner)]
            else:
                rows = [_split_top(r, ",") for r in _split_top(inner, ";")]
            m = Mat([[self._returned(c.strip(), env) for c in row] for row in rows])
            return None if any(c is None for row in m for c in row) else m
        if text.startswith("{") and text.endswith("}"):
            items = [self._returned(c.strip(), env) for c in _split_top(text[1:-1], ",")]
            return None if any(c is None for c in items) else items
        return self._arith(text, env)

    @staticmethod
    def _arith(text: str, env: dict) -> Any:
        t = text.replace("^", "**").lower().strip()
        if not re.fullmatch(r"[0-9a-z_+\-*/(). ]+", t):
            return None
        names = set(re.findall(r"[a-z_][a-z0-9_]*", t))
        if not names <= set(env) or any(isinstance(env[n], bool) or not isinstance(env[n], (int, float)) for n in names):
            return None
        try:
            return eval(t, {"__builtins__": {}}, dict(env))    # noqa: S307 - digits, names and + - * / only
        except Exception:                                      # noqa: BLE001
            return None

    def _define(self, text: str) -> Any:
        m = re.match(r"^Define\s+(?:(LibPub|LibPriv)\s+)?([A-Za-z_][A-Za-z0-9_]*)\((.*?)\)=(.*)$", text, re.S)
        if not m or not self.accept_define:
            raise CalcErr(self.define_error)
        lib, name, params, body = m.groups()
        if name.lower() in self.fail_names:
            raise CalcErr(self.define_error)
        if lib and not self.accept_libpub:
            raise CalcErr(self.libpub_error)
        has_cr = "\r" in body
        if has_cr and not self.accept_cr:
            raise CalcErr(self.define_error)
        has_comment = "©" in body
        if has_comment and not self.accept_comment and not self.comment_breaks:
            raise CalcErr(self.define_error)
        if has_cr:
            pieces = body.split("\r")
            statements = [pieces[0]]
            for p in pieces[1:]:
                if not p.startswith(":"):
                    raise CalcErr(self.define_error)
                statements.append(p[1:].strip())
            statements = [s for s in statements if not s.startswith("©")]
        else:
            if has_comment:
                body = body[:body.index("©")]         # a comment swallows the rest of the line
            statements = [s.strip() for s in _split_top(body, ":")]
        if not statements or statements[0] != "Func" or statements[-1] != "EndFunc":
            raise CalcErr(self.define_error)
        joined = "\n".join(statements)
        if not self.accept_string_matrix and re.search(r'\[\s*\[?\s*"', joined):
            raise CalcErr(self.string_matrix_error)
        if not self.accept_string_list and re.search(r'Return\s*\{\s*"', joined):
            raise CalcErr(self.string_matrix_error)
        variant = ("A" if has_cr else "B") if lib else ("C" if has_cr else "D")
        self.funcs[name.lower()] = FakeFunc(
            name, params, statements, bool(lib), text, variant,
            bool(re.search(r'Return\s*\{\s*"', joined)),
            broken=bool(has_comment and self.comment_breaks),
        )
        return NOVALUE


# ------------------------------------------------------------------- emulator
class EmuMathServer(MathServer):
    """Adapter to the Python emulator ``emulator`` (see tools/emulator/README.md).

    * ``Define`` and every other text go through the emulator's own parser
      (``Calculator.eval``), exactly as the Lua installer sends them.
    * ``evalStr`` texts come from ``emulator.format`` with 12 display digits
      ("all evaluations are performed at full precision", guide p.36).
    * ``eval`` runs in approximate mode and returns a float / string / bool;
      symbolic results, lists and matrices give ``nil, "incompatible data type."``.
    * An unknown function is left symbolic like on the calculator (the strict
      emulator raises ``NotWhitelisted`` instead).
    * ``getVarInfo()`` is answered by the adapter from the Define / DelVar
      commands the emulator accepted (the emulator has no such function).

    The emulator is developed in parallel: everything is accessed defensively
    and ``EmuMathServer.available()`` tells whether it can be used at all.
    """

    cost_ms = 25

    def __init__(self, calc: Any = None, **calc_args: Any):
        import emulator                                   # noqa: F401  (ImportError = not available)
        from emulator import Calculator

        self.calc = calc if calc is not None else Calculator(**calc_args)
        self.log: list[tuple[str, str]] = []
        self.last_error: str | None = None
        self.unknown_error = 910
        self.defined: dict[str, bool] = {}                  # name -> defined with LibPub (for getVarInfo)

    @staticmethod
    def available() -> bool:
        try:
            from emulator import Calculator
            calc = Calculator()
            return calc.eval("1+1") == 2
        except Exception:
            return False

    # -------------------------------------------------------------- internals
    def _modes(self) -> dict | None:
        try:
            modes = self.calc.modes
            return modes if isinstance(modes, dict) else None
        except Exception:
            return None

    def _run(self, expr: str, approx: bool) -> Any:
        modes = self._modes()
        old = None
        if approx and modes is not None:
            old = modes.get(5)
            modes[5] = 2                                    # Auto or Approx. = Approximate
        try:
            value = self.calc.eval(expr)
        finally:
            if approx and modes is not None and old is not None:
                modes[5] = old
        self._track(expr)
        return value

    _DEFINE = re.compile(r"^Define\s+(?:(LibPub|LibPriv)\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(")
    _DELVAR = re.compile(r"^DelVar\s+(.+)$")

    def _track(self, expr: str) -> None:
        """Remember what the emulator accepted, for the adapter's own getVarInfo()."""
        m = self._DEFINE.match(expr)
        if m:
            self.defined[m.group(2).lower()] = (m.group(1) == "LibPub")
            return
        m = self._DELVAR.match(expr.strip())
        if m:
            for name in m.group(1).split(","):
                self.defined.pop(name.strip().lower(), None)

    def _var_info(self) -> str:
        """Text of getVarInfo() (the emulator has no symbol-table function of its own)."""
        if not self.defined:
            return '"NONE"'
        rows = ['[%s,"FUNC","%s",0]' % (name, "LibPub " if pub else "") for name, pub in sorted(self.defined.items())]
        return "[" + "".join(rows) + "]"

    def _error(self, exc: Exception, expr: str, as_string: bool) -> tuple[Any, Any]:
        self.last_error = "%s: %s" % (type(exc).__name__, exc)
        if type(exc).__name__ == "NotWhitelisted":
            # the calculator would silently keep the unknown call symbolic
            return (expr.replace(" ", ""), None) if as_string else (None, INCOMPATIBLE)
        code = getattr(exc, "code", None)
        if isinstance(code, int):
            return None, code
        if hasattr(exc, "code"):
            return None, self.unknown_error                 # CalcError without a number (syntax, not emulated)
        return None, 1020                                   # Python error inside the emulator

    def _string(self, value: Any) -> str:
        try:
            from emulator.format import calc_string
            modes = dict(self._modes() or {})
            modes[1] = 13                                   # Display Digits = Float 12
            return calc_string(value, modes, quote=True)
        except Exception:
            return self.calc.string(value)

    # ------------------------------------------------------------- public API
    def eval(self, expr: str) -> tuple[Any, Any]:
        self.log.append(("eval", expr))
        try:
            v = self._run(expr, approx=True)
        except Exception as exc:                            # noqa: BLE001 - every failure is an error number
            return self._error(exc, expr, False)
        if v is None or type(v).__name__ == "_Void":
            return None, None
        if isinstance(v, bool):
            return v, None
        if isinstance(v, str):
            return v, None
        if isinstance(v, (int, float)):
            return float(v), None
        try:
            if getattr(v, "is_Boolean", False):
                return bool(v), None
            if getattr(v, "is_number", False) and getattr(v, "is_real", False):
                f = float(v)
                if f == f and not math.isinf(f):
                    return f, None
        except Exception:                                   # noqa: BLE001
            pass
        return None, INCOMPATIBLE

    def eval_str(self, expr: str) -> tuple[Any, Any]:
        self.log.append(("evalStr", expr))
        if expr.strip() == "getVarInfo()":
            return self._var_info(), None
        try:
            v = self._run(expr, approx=False)
        except Exception as exc:                            # noqa: BLE001
            return self._error(exc, expr, True)
        if v is None or type(v).__name__ == "_Void":
            return None, None
        try:
            return self._string(v), None
        except Exception as exc:                            # noqa: BLE001
            self.last_error = "%s: %s" % (type(exc).__name__, exc)
            return None, 1020

    def defines(self) -> list[str]:
        return [e for _, e in self.log if e.startswith("Define")]
