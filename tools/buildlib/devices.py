"""Simulated handhelds for the build checks: the harness' ``EmuMathServer`` (real Basic
sources in the Python emulator) plus the restrictions of a device that is pickier than the
emulator.  Nobody knows which variant a real handheld needs - the app probes it at install
time - so the build exercises the two ends of each scale:

table form
    ``matrix``  strings inside a matrix are accepted (canonical label tables)
    ``list``    a matrix literal that contains a string is refused (error 210), and so is a
                result that is a matrix with strings; the app then installs the pre-computed
                list-form lines (``alt``) and label tables arrive as flat lists
installer variant
    ``A``  ``Define LibPub`` + CR-":" lines + the (c) help line are accepted
    ``B``  no CR-":" lines        ``C``  no ``LibPub``        ``D``  neither (plain one-liner)
size limit (optional, not part of the end-to-end gate)
    ``max_define``  a ``Define`` longer than this many bytes (UTF-8) is refused with error 670
                    (memory); nobody knows whether a handheld has such a limit for a definition
                    sent through math.eval - the build tests use it to show what the app does
                    when the large generated help functions are refused
"""
from __future__ import annotations

from typing import Any

from . import common  # noqa: F401  (puts tools/ on sys.path)

from lua_harness.mathserver import EmuMathServer                      # noqa: E402
from emulator import Calculator, CalcError, CalcMatrix                  # noqa: E402
from emulator import parser as P                                    # noqa: E402

FORMS = ("matrix", "list")
VARIANTS = ("A", "B", "C", "D")
VARIANT_NUMBER = {"A": 1, "B": 2, "C": 3, "D": 4}
ERR_DATA_TYPE = 210          # "Data type"
ERR_SYNTAX = 910             # "Syntax error" (what the fake server of the harness answers, too)
ERR_LIBPUB = 410
ERR_MEMORY = 670


def _has_strings(value: Any) -> bool:
    return isinstance(value, CalcMatrix) and any(isinstance(c, str) for row in value.rows for c in row)


class _ListFormCalculator(Calculator):
    """Emulator document of a device that cannot return a matrix with strings."""

    def eval(self, text: str) -> Any:
        value = super().eval(text)
        if _has_strings(value):
            raise CalcError(ERR_DATA_TYPE, "simulated list-form device: the result is a matrix with strings")
        return value


def string_matrix_literal(text: str) -> bool:
    """True if ``text`` contains a matrix literal with a string literal in one of its cells."""
    if '"' not in text or "[" not in text:
        return False
    try:
        tree = P.parse_program(text)
    except CalcError:
        return False                               # the emulator reports the syntax error itself
    for node in P.walk(tree):
        if isinstance(node, P.MatLit) and any(isinstance(c, P.Str) for row in node.rows for c in row):
            return True
    return False


class EmuDevice(EmuMathServer):
    """``EmuMathServer`` restricted to what a device of the given kind accepts."""

    def __init__(self, form: str = "matrix", variant: str = "A", max_define: int | None = None):
        if form not in FORMS or variant not in VARIANTS:
            raise ValueError("unknown device %r / %r" % (form, variant))
        super().__init__(Calculator() if form == "matrix" else _ListFormCalculator())
        self.form, self.variant = form, variant
        self.max_define = max_define
        self.refused: list[tuple[int, str]] = []

    @property
    def label(self) -> str:
        return "%s form, variant %s" % (self.form, self.variant)

    def _refusal(self, expr: str) -> int | None:
        text = expr.lstrip()
        if text.startswith("Define"):
            head = text[6:].lstrip()
            if self.variant in "CD" and head.startswith(("LibPub", "LibPriv")):
                return ERR_LIBPUB
            if self.variant in "BD" and "\r" in text:
                return ERR_SYNTAX
            if self.max_define is not None and len(text.encode("utf-8")) > self.max_define:
                return ERR_MEMORY
        if self.form == "list" and string_matrix_literal(expr):
            return ERR_DATA_TYPE
        return None

    def eval(self, expr: str) -> tuple[Any, Any]:
        code = self._refusal(expr)
        if code is not None:
            self.log.append(("eval", expr))
            self.refused.append((code, expr))
            return None, code
        return super().eval(expr)

    def eval_str(self, expr: str) -> tuple[Any, Any]:
        code = self._refusal(expr)
        if code is not None:
            self.log.append(("evalStr", expr))
            self.refused.append((code, expr))
            return None, code
        return super().eval_str(expr)

    def type_of(self, name: str) -> str:
        """``getType(name)`` asked directly (not through the app)."""
        text, _err = EmuMathServer.eval_str(self, "getType(%s)" % name)
        return (text or "").strip('"')
