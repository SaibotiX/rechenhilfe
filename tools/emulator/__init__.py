"""emulator - a strict emulator for the subset of the calculator's Basic language used by the library.

Purpose: run the real Basic sources of the MATHE library on a PC and test
them against independently computed values.  See README.md for usage and
limits, WHITELIST.md for the supported built-ins.
"""
from . import builtins as _builtins  # noqa: F401  (registers the built-ins)
from . import cas as _cas            # noqa: F401
from . import stats as _stats        # noqa: F401
from .errors import NotEmulated, CalcError, CalcSyntaxError
from .evaluator import Calculator
from .registry import BUILTINS, NotWhitelisted
from .values import CalcLogic, CalcList, CalcMatrix, CalcRel, VOID, calc_equal, to_float

__all__ = [
    "BUILTINS", "Calculator", "NotEmulated", "NotWhitelisted", "CalcError", "CalcLogic", "CalcList", "CalcMatrix",
    "CalcRel", "CalcSyntaxError", "VOID", "calc_equal", "to_float",
]
