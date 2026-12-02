"""Error types of the emulator.

`CalcError` mirrors the error dialog of the calculator: it carries the numeric
error code of the Reference Guide ("Error Codes and Messages", printed pages
263-270) where the guide documents one.  `NotEmulated` marks constructs whose
behaviour the guide does not define precisely enough to emulate; the emulator
refuses them instead of guessing.
"""
from __future__ import annotations

#: Messages of the Reference Guide error table (pages 263-270), keyed by code.
MESSAGES = {
    10: "A function did not return a value",
    20: "A test did not resolve to TRUE or FALSE",
    40: "Argument error",
    50: "Argument mismatch",
    60: "Argument must be a Boolean expression or integer",
    90: "Argument must be a list",
    100: "Argument must be a matrix",
    130: "Argument must be a string",
    140: "Argument must be a variable name",
    160: "Argument must be an expression",
    170: "Bound",
    190: "Circular definition",
    200: "Constraint expression invalid",
    210: "Invalid Data type",
    230: "Dimension",
    240: "Dimension mismatch",
    250: "Divide by zero",
    260: "Domain error",
    290: "EndTry is missing the matching Else statement",
    300: "Expected 2 or 3-element list or matrix",
    310: "The first argument of nSolve must be an equation in a single variable",
    320: "First argument of solve or cSolve must be an equation or inequality",
    390: "Invalid assignment",
    430: "Invalid for the current mode settings",
    440: "Invalid implied multiply",
    450: "Invalid in a function or current expression",
    510: "Invalid list or matrix",
    550: "Invalid outside function or program",
    560: "Invalid outside Loop..EndLoop, For..EndFor, or While..EndWhile blocks",
    565: "Invalid outside program",
    580: "Invalid program reference",
    610: "Invalid variable name in a Local statement",
    620: "Invalid variable or function name",
    680: "Missing (",
    690: "Missing )",
    700: 'Missing "',
    710: "Missing ]",
    720: "Missing }",
    730: "Missing start or end of block syntax",
    740: "Missing Then in the If..EndIf block",
    750: "Name is not a function or program",
    780: "No solution found",
    800: "Non-real result",
    830: "Overflow",
    860: "Recursion too deep",
    870: "Reserved name or system variable",
    910: "Syntax error",
    930: "Too few arguments",
    940: "Too many arguments",
    950: "Too many subscripts",
    960: "Variable is not defined",
    990: "Invalid variable name",
    1100: "Non-real calculation",
    1130: "Argument cannot be a list or matrix",
    1140: "Argument error: the first argument must be a polynomial expression in the second argument",
    1180: "Invalid library variable name",
    1220: "Domain error: tangentLine and normalLine support real-valued functions only",
    1250: "Argument Error: Use a system of linear equations",
    1270: "Argument Error: Order of the derivative must be equal to 1 or 2",
    1290: "Argument Error: Use a polynomial in one variable",
    1300: "Argument Error: The coefficients of the polynomial must evaluate to numeric values",
}


class CalcError(Exception):
    """An error the calculator would raise (``code`` = device error code or None)."""

    def __init__(self, code: int | None, detail: str = "", line: int | None = None):
        self.code = code
        self.detail = detail
        self.line = line
        super().__init__(self.describe())

    def describe(self) -> str:
        base = MESSAGES.get(self.code, "") if self.code is not None else ""
        text = f"{base}: {self.detail}" if base and self.detail else (base or self.detail)
        prefix = f"error {self.code}" if self.code is not None else "error"
        where = f" (line {self.line})" if self.line else ""
        return f"{prefix}: {text}{where}"

    def at(self, line: int | None) -> "CalcError":
        """Attach a source line if none is recorded yet."""
        if self.line is None and line:
            self.line = line
            self.args = (self.describe(),)
        return self


class CalcSyntaxError(CalcError):
    """Text that the strict parser does not accept."""


class NotEmulated(CalcError):
    """Behaviour that the Reference Guide does not define (emulator refuses to guess)."""

    def __init__(self, detail: str, line: int | None = None):
        super().__init__(None, "emulator: not emulated / undocumented: " + detail, line)
