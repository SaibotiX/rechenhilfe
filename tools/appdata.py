#!/usr/bin/env python3
"""appdata.py - generator of the Lua DATA block of the MATHE app.

The Lua front end ``src/lua/app.lua`` contains one line ``--@@DATA@@``.  The
build replaces that line by the block produced here (field reference:
docs/FILE_FORMAT.md, "The DATA block")::

    DATA = { version = "1.0.0", groups = {}, funcs = {}, defs = {}, tests = {} }
    do local function add(t) t[#t + 1] = {...} ... end add(DATA.funcs) end
    ...

* The output is pure ASCII: every byte outside 32..126 (and ``"``, ``\\``)
  inside a string literal is written as a decimal escape ``\\ddd``.
* Long lists are split into chunks; each chunk is its own Lua function, so the
  Lua 5.1 limits (2^18 constants per function, 200 locals) are never reached.
* For every ``Return ["L1",v1;"L2",v2]`` label table an alternative line
  ``Return {"L1",v1,"L2",v2}`` is pre-computed (``alt``) for devices that do
  not accept strings inside a matrix literal.

The module has its own parser for the ``.bas`` source format (CONVENTIONS.md
section 1), so it works without the ``emulator`` package; sources parsed by
``emulator.library`` are accepted as well (``from_emu_source``).

Command line::

    python tools/appdata.py --src src/basic --groups src/meta/groups.json \\
        --version 1.0.0 [--tests selftest.json | --vectors tests/vectors] \\
        --app src/lua/app.lua -o build/mathe.lua [--unicode-ui]

``--unicode-ui`` flips the switch ``ASCII_UI`` of app.lua: the app then draws
the typographic characters (dash, ellipsis, middle dot, approximately-equal)
instead of their ASCII stand-ins.  Use it only after the report line
"Zeichentest" has shown these characters on a real handheld.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

MARKER = "--@@DATA@@"
COMMENT = "©"
FIRST_LINE = "platform.apilevel = '2.0'"
ASCII_SWITCH = "local ASCII_UI = true"

_LUA_KEYWORDS = {
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function", "if", "in",
    "local", "nil", "not", "or", "repeat", "return", "then", "true", "until", "while",
}
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class BasError(ValueError):
    """A ``.bas`` source does not follow CONVENTIONS.md section 1."""


# --------------------------------------------------------------------------- Lua
def lua_string(s: str) -> str:
    """Lua string literal for ``s`` in pure ASCII (UTF-8 bytes as ``\\ddd`` escapes)."""
    out = ['"']
    for b in s.encode("utf-8"):
        if b == 0x22 or b == 0x5C:
            out.append("\\" + chr(b))
        elif 32 <= b <= 126:
            out.append(chr(b))
        else:
            out.append("\\%03d" % b)
    out.append('"')
    return "".join(out)


def lua_number(x: float | int) -> str:
    if isinstance(x, bool):
        raise TypeError("bool is not a number")
    if isinstance(x, int):
        return str(x)
    if math.isnan(x) or math.isinf(x):
        raise ValueError("NaN/Infinity cannot be written to the Lua data block")
    if x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return repr(float(x))


def _lua_key(k: Any) -> str:
    if isinstance(k, bool):
        raise TypeError("bool cannot be a table key here")
    if isinstance(k, int):
        return "[%d]=" % k
    if isinstance(k, str):
        if _IDENT.match(k) and k not in _LUA_KEYWORDS:
            return k + "="
        return "[" + lua_string(k) + "]="
    raise TypeError("unsupported table key %r" % (k,))


def lua_value(v: Any) -> str:
    """Lua source text of a Python value (dict -> table, list -> array, None -> nil)."""
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return lua_number(v)
    if isinstance(v, str):
        return lua_string(v)
    if isinstance(v, (list, tuple)):
        return "{" + ",".join(lua_value(x) for x in v) + "}"
    if isinstance(v, dict):
        parts = []
        for k, x in v.items():
            if x is None:
                continue                       # nil fields are simply left out
            parts.append(_lua_key(k) + lua_value(x))
        return "{" + ",".join(parts) + "}"
    raise TypeError("cannot convert %r to Lua" % (type(v),))


# ------------------------------------------------------------------- tokenizer
_OPEN, _CLOSE = "([{", ")]}"


def split_top(text: str, sep: str) -> list[str]:
    """Split ``text`` at every ``sep`` that is outside strings and brackets."""
    out, depth, start, i, n = [], 0, 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = text.find('"', i + 1)
            while j != -1 and j + 1 < n and text[j + 1] == '"':     # doubled quote inside a string
                j = text.find('"', j + 2)
            if j == -1:
                raise BasError("unterminated string in %r" % text)
            i = j
        elif c in _OPEN:
            depth += 1
        elif c in _CLOSE:
            depth -= 1
            if depth < 0:
                raise BasError("unbalanced brackets in %r" % text)
        elif c == sep and depth == 0:
            out.append(text[start:i])
            start = i + 1
        i += 1
    if depth != 0:
        raise BasError("unbalanced brackets in %r" % text)
    out.append(text[start:])
    return out


def _closing(text: str, i: int) -> int:
    """Index of the bracket closing the one at ``i`` (strings respected), -1 if none."""
    depth, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = text.find('"', i + 1)
            while j != -1 and j + 1 < n and text[j + 1] == '"':
                j = text.find('"', j + 2)
            if j == -1:
                return -1
            i = j
        elif c in _OPEN:
            depth += 1
        elif c in _CLOSE:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _is_string_literal(cell: str) -> bool:
    c = cell.strip()
    return len(c) >= 2 and c[0] == '"' and c[-1] == '"' and '"' not in c[1:-1].replace('""', "")


_RETURN = re.compile(r"^(\s*Return\s+)(\[.*)$")


def label_table(line: str) -> tuple[str, int] | None:
    """Rewrite ``Return ["L1",v1;"L2",v2]`` to ``Return {"L1",v1,"L2",v2}``.

    Returns ``(alternative line, number of columns)`` or ``None`` when the line
    is not a Return of a label-table literal.  Both matrix syntaxes are read
    (``[a,b;c,d]`` and ``[[a,b][c,d]]``).  Raises ``BasError`` for a label
    table with rows of different length.
    """
    m = _RETURN.match(line.rstrip())
    if not m:
        return None
    prefix, expr = m.group(1), m.group(2).strip()
    try:
        if _closing(expr, 0) != len(expr) - 1:
            return None                              # e.g. Return [1,2]+zza
        inner = expr[1:-1].strip()
        if inner.startswith("["):
            rows, i = [], 0
            while i < len(inner):
                if inner[i] in " ,;":
                    i += 1
                    continue
                if inner[i] != "[":
                    rows = None
                    break
                j = _closing(inner, i)
                if j == -1:
                    return None
                rows.append(split_top(inner[i + 1:j], ","))
                i = j + 1
            if rows is None:
                rows = [split_top(r, ",") for r in split_top(inner, ";")]
        else:
            rows = [split_top(r, ",") for r in split_top(inner, ";")]
    except BasError:
        return None
    if not rows or not all(_is_string_literal(r[0]) for r in rows):
        return None
    k = len(rows[0])
    if k < 2 or any(len(r) != k for r in rows):
        raise BasError("label table with rows of different length: %s" % line.strip())
    flat = ",".join(c.strip() for r in rows for c in r)
    return prefix + "{" + flat + "}", k


def label_rows(line: str) -> list[str] | None:
    """Labels (unquoted) of a label-table Return line, or None."""
    alt = label_table(line)
    if not alt:
        return None
    text, k = alt
    cells = split_top(text[text.index("{") + 1:text.rindex("}")], ",")
    return [cells[i].strip()[1:-1].replace('""', '"') for i in range(0, len(cells), k)]


# ------------------------------------------------------------------ .bas parser
@dataclass
class Source:
    """One function of the library: metadata + code lines."""

    name: str
    group: int
    syntax: str
    kurz: str
    params: list[dict] = field(default_factory=list)       # {"n": display, "d": explanation, "e": example}
    example: str = ""
    spalten: list[str] | None = None
    hinweis: str | None = None
    head: str = ""                                         # e.g. zinseszins(zzk0,zzi,zzn,zzkn)
    cmt: str = ""                                          # the (c) help line
    lines: list[str] = field(default_factory=list)         # body between the help line and EndFunc
    origin: str = ""


_DEFINE = re.compile(r"^Define\s+(?:(LibPub|LibPriv)\s+)?([A-Za-z][A-Za-z0-9_]*)\s*\((.*)\)\s*=\s*Func\s*$")


def parse_bas(text: str, origin: str = "<text>") -> Source:
    """Parse the text of one ``.bas`` file (CONVENTIONS.md section 1)."""
    meta: dict[str, str] = {}
    params: list[dict] = []
    code: list[str] = []
    for no, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        line = raw.rstrip()
        if line.startswith("##"):
            key, sep, value = line[2:].partition(":")
            key, value = key.strip().lower(), value.strip()
            if not sep or not key:
                raise BasError("%s:%d: metadata line without 'key: value'" % (origin, no))
            if key == "param":
                parts = [p.strip() for p in value.split("|")]
                if len(parts) < 3:
                    raise BasError("%s:%d: param needs 'name | explanation | example'" % (origin, no))
                params.append({"n": parts[0], "d": parts[1], "e": "|".join(parts[2:])})
            else:
                meta[key] = value
        elif line.strip():
            code.append(line.strip())
    for key in ("name", "gruppe", "syntax", "kurz", "beispiel"):
        if key not in meta:
            raise BasError("%s: metadata '%s' is missing" % (origin, key))
    if len(code) < 3:
        raise BasError("%s: no function body" % origin)
    m = _DEFINE.match(code[0])
    if not m:
        raise BasError("%s: first code line must be 'Define LibPub name(params)=Func'" % origin)
    name = m.group(2)
    if name != meta["name"]:
        raise BasError("%s: Define name '%s' differs from metadata name '%s'" % (origin, name, meta["name"]))
    if not code[1].startswith(COMMENT):
        raise BasError("%s: second code line must be the %s help line" % (origin, COMMENT))
    if code[-1] != "EndFunc":
        raise BasError("%s: last line must be EndFunc" % origin)
    try:
        group = int(meta["gruppe"])
    except ValueError:
        raise BasError("%s: gruppe must be a number" % origin) from None
    arglist = ",".join(a.strip() for a in m.group(3).split(",")) if m.group(3).strip() else ""
    spalten = [s.strip() for s in meta["spalten"].split("|")] if meta.get("spalten") else None
    return Source(
        name=name, group=group, syntax=meta["syntax"], kurz=meta["kurz"], params=params,
        example=meta["beispiel"], spalten=spalten,
        hinweis=meta.get("hinweis") or None, head="%s(%s)" % (name, arglist), cmt=code[1],
        lines=code[2:-1], origin=origin,
    )


def load_library(path: str | Path) -> list[Source]:
    """Parse every ``.bas`` file below ``path`` (a file or a folder), sorted by path."""
    p = Path(path)
    files = sorted(p.rglob("*.bas")) if p.is_dir() else [p]
    return [parse_bas(f.read_text(encoding="utf-8"), str(f)) for f in files]


def from_emu_source(src: Any) -> Source:
    """Convert a ``emulator.library.Source`` (duck typed) into a ``Source``."""
    raw = getattr(src, "raw", None)
    if isinstance(raw, str) and raw:
        return parse_bas(raw, str(getattr(src, "path", "<emu>")))
    meta = dict(src.meta)
    lines = ["## %s: %s" % (k, v) for k, v in meta.items() if k != "params"]
    for p in meta.get("params", []):
        lines.append("## param: %s | %s | %s" % (p.get("display", ""), p.get("text", ""), p.get("example", "")))
    lines += [text for _, text in src.code_lines]
    return parse_bas("\n".join(lines), str(getattr(src, "path", "<emu>")))


def ueber_bas(version: str, group: int = 30) -> str:
    """Source text of the generated ``ueber()`` function (returns the library version)."""
    return "\n".join([
        "## name: ueber",
        "## gruppe: %d" % group,
        "## syntax: ueber()",
        "## kurz: Version der mathe-Bibliothek",
        "## beispiel: ueber()",
        "Define LibPub ueber()=Func",
        COMMENT + "ueber(): Version der mathe-Bibliothek",
        'Return "%s"' % version,
        "EndFunc",
        "",
    ])


# -------------------------------------------------------------- data structures
def func_entry(src: Source) -> dict:
    """Entry of DATA.funcs: what the guided mode needs to know about a function."""
    ks = set()
    for line in src.lines:
        alt = label_table(line)
        if alt:
            ks.add(alt[1])
    # label tables of 2 and 3 columns in one function: K is the larger width; the app
    # falls back to 2 columns (P.asTable), the build checks that this is never misread
    ret = "table" if ks else None
    return {
        "name": src.name, "group": src.group, "syntax": src.syntax, "kurz": src.kurz,
        "params": [dict(p) for p in src.params], "example": src.example,
        "ret": ret, "K": (max(ks) if ks else None), "spalten": src.spalten, "hinweis": src.hinweis,
    }


def def_entry(src: Source) -> dict:
    """Entry of DATA.defs: what the installer sends to the math server."""
    alt = {}
    for i, line in enumerate(src.lines, 1):
        a = label_table(line)
        if a:
            alt[i] = a[0]
    return {"name": src.name, "head": src.head, "cmt": src.cmt, "lines": list(src.lines), "alt": alt or None}


def build_data(sources: Iterable[Source], groups: list[dict], tests: list[dict], version: str) -> dict:
    """The complete DATA structure as Python data (see docs/FILE_FORMAT.md)."""
    sources = list(sources)
    names = [s.name for s in sources]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise BasError("duplicate function names: %s" % ", ".join(sorted(dup)))
    return {
        "version": version,
        "groups": [{"id": int(g["id"]), "title": str(g["title"])} for g in groups],
        "funcs": [func_entry(s) for s in sources],
        "defs": [def_entry(s) for s in sources],
        "tests": [dict(t) for t in tests],
    }


def install_text(d: dict | Source, variant: str = "A", form: str = "matrix") -> str:
    """The Define command exactly as the Lua installer builds it (variants A-D)."""
    if isinstance(d, Source):
        d = def_entry(d)
    v = "ABCD".index(variant.upper()) + 1
    parts = ["Define " + ("LibPub " if v <= 2 else "") + d["head"] + "=Func"]
    if v == 1 and d.get("cmt"):
        parts.append(d["cmt"])
    alt = d.get("alt") or {}
    for i, line in enumerate(d["lines"], 1):
        parts.append(alt[i] if form == "list" and i in alt else line)
    parts.append("EndFunc")
    return ("\r:" if v in (1, 3) else ":").join(parts)


# ------------------------------------------------------------------------ tests
def _tolerance(tol: Any) -> tuple[float, bool]:
    if isinstance(tol, (int, float)):
        return float(tol), True
    m = re.match(r"^\s*(rel|abs)\s+(\S+)\s*$", str(tol or "rel 1e-9"))
    if not m:
        raise ValueError("unknown tolerance %r" % (tol,))
    return float(m.group(2)), m.group(1) == "rel"


def _calc_number(expr: str, at: dict | None) -> float | None:
    """Numeric value of a simple Basic expression such as ``25*pi`` (needs sympy)."""
    try:
        import sympy as sp
    except ImportError:                                    # pragma: no cover
        return None
    text = expr.replace("^", "**").replace("−", "-").replace("π", "pi").replace("√", "sqrt")
    names = {"pi": sp.pi, "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "ln": sp.log,
             "exp": sp.exp, "abs": sp.Abs, "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan}
    try:
        value = sp.sympify(text, locals=names)
        if at:
            value = value.subs({sp.Symbol(k): v for k, v in at.items()})
        value = complex(value.evalf(17))
    except Exception:
        return None
    if abs(value.imag) > 1e-14 or math.isnan(value.real) or math.isinf(value.real):
        return None
    return float(value.real)


def tests_from_vectors(vectors: list[dict], sources: Iterable[Source], per_function: int | None = None) -> list[dict]:
    """Convert test vectors (CONVENTIONS.md section 8) into DATA.tests entries.

    Table rows are located statically from the label tables of the function
    (only when a label has the same row number in every Return statement);
    the build may instead pass its own list found by running the emulator.
    Checks that cannot be expressed as one number or string are skipped, e.g.
    symbolic results whose variable is itself an argument of the call.
    """
    labels: dict[str, list[list[str]]] = {}
    cols: dict[str, int] = {}
    for s in sources:
        tabs = []
        for line in s.lines:
            rows = label_rows(line)
            if rows:
                tabs.append(rows)
                cols[s.name] = label_table(line)[1]
        labels[s.name] = tabs
    out: list[dict] = []
    count: dict[str, int] = {}

    def add(fn: str, entry: dict) -> None:
        if per_function is not None and count.get(fn, 0) >= per_function:
            return
        count[fn] = count.get(fn, 0) + 1
        out.append({"f": fn, **entry})

    for vec in vectors:
        fn, call = vec["fn"], vec["call"]
        for chk in vec.get("checks", []):
            if "label" in chk:
                rows = {t.index(chk["label"]) + 1 for t in labels.get(fn, []) if chk["label"] in t}
                if len(rows) != 1:
                    continue
                if "value" in chk:
                    value = chk["value"]
                elif "equals" in chk and not chk.get("at"):
                    value = _calc_number(chk["equals"], None)
                else:
                    value = None
                if value is None:
                    continue
                t, rel = _tolerance(chk.get("tol"))
                entry = {"c": call, "r": rows.pop(), "k": int(chk.get("col", 2)), "v": float(value), "t": t, "rel": rel}
                if cols.get(fn, 2) != 2:
                    entry["K"] = cols[fn]
                add(fn, entry)
            elif "cell" in chk:
                t, rel = _tolerance(chk.get("tol"))
                add(fn, {"e": "%s[%d,%d]" % (call, chk["cell"][0], chk["cell"][1]), "v": float(chk["value"]), "t": t, "rel": rel})
            elif "value" in chk:
                t, rel = _tolerance(chk.get("tol"))
                add(fn, {"e": call, "v": float(chk["value"]), "t": t, "rel": rel})
            elif "list" in chk:
                t, rel = _tolerance(chk.get("tol"))
                for i, x in enumerate(chk["list"], 1):
                    add(fn, {"e": "%s[%d]" % (call, i), "v": float(x), "t": t, "rel": rel})
            elif "string" in chk:
                add(fn, {"e": call, "s": chk["string"]})
            elif "startswith" in chk:
                add(fn, {"e": call, "p": chk["startswith"]})
            elif "bool" in chk:
                add(fn, {"e": call, "s": "true" if chk["bool"] else "false"})
            elif "equals" in chk:
                at = chk.get("at") or {}
                value = _calc_number(chk["equals"], at)
                if value is None:
                    continue
                expr = call
                if at:
                    # "(call)|x=1.3" substitutes x BEFORE the call.  That is wrong when x itself is
                    # an argument (ableitung(f,x) would differentiate with respect to 1.3): skip.
                    args = split_top(call[call.index("(") + 1:call.rindex(")")], ",") if "(" in call else []
                    if any(a.strip() in at for a in args):
                        continue
                    cond = " and ".join("%s=%s" % (k, lua_number(v)) for k, v in at.items())
                    expr = "approx((%s)|%s)" % (call, cond)
                add(fn, {"e": expr, "v": value, "t": 1e-9, "rel": True})
    return out


# ------------------------------------------------------------------------- emit
_LISTS = ("groups", "funcs", "defs", "tests")


def emit(data: dict, chunk: int = 40) -> str:
    """Lua source of the DATA block (pure ASCII, ends with a line break)."""
    if chunk < 1:
        raise ValueError("chunk must be >= 1")
    head = {k: v for k, v in data.items() if k not in _LISTS}
    out = ["-- DATA block generated by tools/appdata.py - do not edit by hand", "DATA = {"]
    for k, v in head.items():
        if v is not None:
            out.append("  " + _lua_key(k) + lua_value(v) + ",")
    out.append("  groups = {}, funcs = {}, defs = {}, tests = {},")
    out.append("}")
    for key in _LISTS:
        items = data.get(key) or []
        for start in range(0, len(items), chunk):
            out.append("do")
            out.append("  local function add(t)")
            for item in items[start:start + chunk]:
                out.append("    t[#t + 1] = " + lua_value(item))
            out.append("  end")
            out.append("  add(DATA.%s)" % key)
            out.append("end")
    text = "\n".join(out) + "\n"
    text.encode("ascii")                                   # raises if anything non-ASCII slipped through
    return text


def inject(app_lua_text: str, data_block: str) -> str:
    """Replace the marker line ``--@@DATA@@`` of app.lua by the data block."""
    lines = app_lua_text.split("\n")
    hits = [i for i, line in enumerate(lines) if line.strip() == MARKER]
    if len(hits) != 1:
        raise ValueError("app.lua must contain exactly one line %s (found %d)" % (MARKER, len(hits)))
    lines[hits[0]:hits[0] + 1] = data_block.rstrip("\n").split("\n")
    text = "\n".join(lines)
    try:
        text.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("the Lua script must be pure ASCII: %s" % exc) from None
    if not text.startswith(FIRST_LINE):
        raise ValueError("line 1 of the script must be: %s" % FIRST_LINE)
    return text


def unicode_ui(app_lua_text: str) -> str:
    """app.lua with ``ASCII_UI = false`` (typographic characters in the app's own texts)."""
    if app_lua_text.count(ASCII_SWITCH) != 1:
        raise ValueError("app.lua must contain exactly one line '%s'" % ASCII_SWITCH)
    return app_lua_text.replace(ASCII_SWITCH, ASCII_SWITCH.replace("true", "false"))


def build_script(app_lua_text: str, data: dict, chunk: int = 40, ascii_ui: bool = True) -> str:
    """app.lua with the DATA block injected (``ascii_ui=False``: see ``unicode_ui``)."""
    if not ascii_ui:
        app_lua_text = unicode_ui(app_lua_text)
    return inject(app_lua_text, emit(data, chunk))


# -------------------------------------------------------------------------- CLI
def _vector_files(path: Path) -> list[dict]:
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    out: list[dict] = []
    for f in files:
        if f.name.endswith(".verify.json"):
            continue
        out.extend(json.loads(f.read_text(encoding="utf-8")))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate the Lua DATA block / the complete mathe.lua")
    ap.add_argument("--src", required=True, help="folder with .bas files (searched recursively)")
    ap.add_argument("--groups", required=True, help="groups.json")
    ap.add_argument("--version", default="1.0.0")
    ap.add_argument("--tests", help="JSON file with the self-test list (DATA.tests entries)")
    ap.add_argument("--vectors", help="vector file/folder; converted with tests_from_vectors")
    ap.add_argument("--per-function", type=int, default=None, help="max. tests per function (vectors only)")
    ap.add_argument("--ueber", action="store_true", help="add the generated ueber() function if it is missing")
    ap.add_argument("--app", help="app.lua; when given the complete script is written")
    ap.add_argument("--chunk", type=int, default=40)
    ap.add_argument("--unicode-ui", action="store_true",
                    help="set ASCII_UI = false in app.lua (only after the 'Zeichentest' line of the report "
                         "showed the characters on a real handheld)")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args(argv)

    sources = load_library(args.src)
    if args.ueber and not any(s.name == "ueber" for s in sources):
        sources.append(parse_bas(ueber_bas(args.version), "<generated ueber>"))
    groups = json.loads(Path(args.groups).read_text(encoding="utf-8"))
    tests: list[dict] = []
    if args.tests:
        tests = json.loads(Path(args.tests).read_text(encoding="utf-8"))
    elif args.vectors:
        tests = tests_from_vectors(_vector_files(Path(args.vectors)), sources, args.per_function)
    data = build_data(sources, groups, tests, args.version)
    block = emit(data, args.chunk)
    if args.app:
        app_text = Path(args.app).read_text(encoding="ascii")
        text = inject(unicode_ui(app_text) if args.unicode_ui else app_text, block)
    else:
        text = block
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="ascii", newline="\n")
    print("%s: %d functions, %d tests, %d bytes" % (out, len(data["funcs"]), len(data["tests"]), len(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
