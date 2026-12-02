"""Tokeniser for Basic text.

Accepts the ASCII spellings of the Reference Guide ("Shortcuts for Entering
Math Expressions", p.255-256: ``<=  >=  /=  =>  <=>  =:  pi  infinity  @i  @e
@E  @d  @r  @t  @>``) and the native device characters (→ ≤ ≥ ≠ √ π ∞ ° ᵀ © ...).

Decisions (with sources):
* names are case-insensitive (desktop software guide (SS), "Naming variables") and are
  normalised to lower case;
* the plain letters ``e`` and ``i`` are ordinary variables, the constants are
  ``@e`` / ``@i`` or the special glyphs (RG p.256);
* scientific notation needs the special E (U+F000, small capital E U+1D07) or
  ``@E`` (RG p.228); a plain letter ``E`` after a digit is a variable and thus
  implied multiplication, which the strict parser rejects;
* ``©`` starts a comment that runs to the end of the line (RG p.236);
* ``:`` separates statements, ``:=`` is assignment;
* names (SS p.110): each part of ``xxx`` / ``lib\\xxx`` has at most 16 characters
  (error 990); Π cannot be part of a name; a leading underscore denotes a unit (``_m``), which is
  not emulated; ``_`` alone is the void element;
* ``@c1`` ... ``@c255`` are the arbitrary constants of deSolve() (RG p.50-51); they are special
  symbols, not variables (the plain name ``c1`` is an ordinary variable).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Context, Decimal

import sympy as sp

from .errors import NotEmulated, CalcSyntaxError

NEG_SIGN = "−"          # the calculator's negation sign in result strings
EXP_SIGN = ""          # the calculator's small capital E (Lua API guide p.35)
IMAG_SIGN = ""         # the calculator's imaginary unit (Lua API guide p.35)
EULER_SIGN = "ℯ"        # script small e, used here for the constant e
CONVERT = "►"           # "►" as printed in the guide (mat►list)
ALT_CONVERT = chr(0x25B6)  # the same operator in another arrow glyph (code point, not a literal)

_EXP_MARKS = (EXP_SIGN, "ᴇ", "@E")
_CHAR_OPS = {
    "→": "sto", "≤": "<=", "≥": ">=", "≠": "/=", "⇒": "=>", "⇔": "<=>",
    NEG_SIGN: "-", "·": "*", "•": "*", "×": "*", "⋅": "*", "÷": "/", "⁄": "/",
    "°": "°", "ʳ": "ʳ", "ᵀ": "ᵀ",
}
_CHAR_IDS = {
    "√": "sqrt", "∫": "integral", "π": "pi", "∞": "infinity", "θ": "theta",
    IMAG_SIGN: "@i", "\U0001d48a": "@i", EULER_SIGN: "@e",
}
_MULTI_OPS = ("<=>", ":=", "=:", "<=", ">=", "/=", "=>", ".+", ".-", ".*", "./", ".^")
_SINGLE_OPS = "+-*/^=<>&|!%()[]{},;'#"
_AT_OPS = {"@d": "°", "@r": "ʳ", "@t": "ᵀ"}
_NUM_RE = re.compile(r"\d+\.?\d*|\.\d+")
_CONST_RE = re.compile(r"@c(\d{1,3})(?![A-Za-z0-9_])")
MAX_NAME = 16
_LITERAL_DIGITS = 14     # significant digits of a decimal number (see arith.py)
_LITERAL_CONTEXT = Context(prec=_LITERAL_DIGITS, rounding=ROUND_HALF_UP)


def _decimal_literal(text: str) -> sp.Float:
    """Value of a typed decimal number.  A literal with more than 14 significant digits is rounded in
    decimal (a tie away from zero, like every decimal result) before it is stored as a float."""
    d = Decimal(text)
    if len(d.as_tuple().digits) > _LITERAL_DIGITS:
        text = str(_LITERAL_CONTEXT.plus(d))
    return sp.Float(text, 15)
_SPACES = " \t    "


@dataclass
class Token:
    kind: str            # num | str | id | op | sep | eof
    value: object
    line: int
    col: int
    text: str = ""       # original spelling (for the linter)


def _ident_char(c: str) -> bool:
    """Letters (also Greek/accented, but not the special symbols such as π or the transpose T), digits, _."""
    return (c.isalpha() or c.isdigit() or c == "_") and c not in _CHAR_OPS and c not in _CHAR_IDS


def tokenize(text: str) -> list[Token]:
    """Split ``text`` into tokens; raises :class:`CalcSyntaxError` on illegal characters."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    toks: list[Token] = []
    i, line, col0, n = 0, 1, 0, len(text)

    def add(kind: str, value: object, start: int, end: int) -> None:
        toks.append(Token(kind, value, line, start - col0 + 1, text[start:end]))

    while i < n:
        c = text[i]
        if c in _SPACES:
            i += 1
        elif c == "\n":
            add("sep", "\n", i, i + 1)
            i += 1
            line += 1
            col0 = i
        elif c == "©":
            while i < n and text[i] != "\n":
                i += 1
        elif c == '"':
            j, buf = i + 1, []
            while True:
                if j >= n or text[j] == "\n":
                    raise CalcSyntaxError(700, "string is not closed", line)
                if text[j] == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    break
                buf.append(text[j])
                j += 1
            add("str", "".join(buf), i, j + 1)
            i = j + 1
        elif c.isdigit() or (c == "." and i + 1 < n and text[i + 1].isdigit()):
            m = _NUM_RE.match(text, i)
            j = m.end()
            mant, is_float, exp = m.group(), "." in m.group(), ""
            for mark in _EXP_MARKS:
                if text.startswith(mark, j):
                    k = j + len(mark)
                    sign = ""
                    if k < n and text[k] in "+-" + NEG_SIGN:
                        sign = "-" if text[k] != "+" else ""
                        k += 1
                    d = k
                    while k < n and text[k].isdigit():
                        k += 1
                    if d == k:
                        raise CalcSyntaxError(910, "exponent digits expected after E", line)
                    exp, j, is_float = "e" + sign + text[d:k], k, True
                    break
            value = _decimal_literal(mant + exp) if is_float else sp.Integer(mant)
            add("num", value, i, j)
            i = j
        elif c == "@":
            two = text[i:i + 2]
            const = _CONST_RE.match(text, i)
            if const and 1 <= int(const.group(1)) <= 255:
                add("id", "@c" + str(int(const.group(1))), i, const.end())
                i = const.end()
                continue
            if two in ("@i", "@e"):
                add("id", two, i, i + 2)
            elif two.lower() in _AT_OPS:
                add("op", _AT_OPS[two.lower()], i, i + 2)
            else:
                raise CalcSyntaxError(910, f"unsupported @ shortcut {text[i:i + 3]!r}", line)
            i += 2
        elif c in _CHAR_IDS:
            add("id", _CHAR_IDS[c], i, i + 1)
            i += 1
        elif c in _CHAR_OPS:
            add("op", _CHAR_OPS[c], i, i + 1)
            i += 1
        elif c in ("Σ", "Π") and text[i + 1:].lstrip(_SPACES).startswith("("):
            add("id", "sumseq" if c == "Σ" else "prodseq", i, i + 1)
            i += 1
        elif _ident_char(c) and not c.isdigit():
            j = i
            while j < n:
                if _ident_char(text[j]) or text[j] in (CONVERT, ALT_CONVERT):
                    j += 1
                elif text[j] == "\\" and j + 1 < n and text[j + 1].isalpha():
                    j += 1
                elif text.startswith("@>", j) and j + 2 < n and text[j + 2].isalpha():
                    j += 2
                else:
                    break
            raw = text[i:j]
            if "Π" in raw or "π" in raw:
                raise CalcSyntaxError(990, f"'{raw}': Π cannot be part of a name (SS p.110)", line)
            if raw[0] == "_" and len(raw) > 1:
                raise NotEmulated(f"'{raw}': a name cannot start with an underscore; a leading underscore "
                                  "denotes a unit, and units are not emulated", line)
            if any(len(part) > MAX_NAME for part in raw.split("\\")):
                raise CalcSyntaxError(990, f"'{raw}' is longer than {MAX_NAME} characters", line)
            name = raw.lower().replace("@>", CONVERT).replace(ALT_CONVERT, CONVERT)
            if name.startswith("δlist"):        # "Δlist" lower-cased
                name = "deltalist" + name[5:]
            add("id", "void" if name == "_" else name, i, j)
            i = j
        elif c == ":":
            if text.startswith(":=", i):
                add("op", ":=", i, i + 2)
                i += 2
            else:
                add("sep", ":", i, i + 1)
                i += 1
        else:
            for op in _MULTI_OPS:
                if text.startswith(op, i):
                    add("op", "sto" if op == "=:" else op, i, i + len(op))
                    i += len(op)
                    break
            else:
                if c in _SINGLE_OPS:
                    add("op", c, i, i + 1)
                else:
                    raise CalcSyntaxError(910, f"illegal character {c!r} (U+{ord(c):04X})", line)
                i += 1
    toks.append(Token("eof", None, line, i - col0 + 1))
    return toks
