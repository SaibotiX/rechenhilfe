"""Registry of the whitelisted built-in functions.

Each built-in records the accepted forms (as printed in the Reference Guide),
the allowed argument counts and the guide page it was taken from.  The
evaluator refuses every function name that is neither registered here nor a
user/library function ("not whitelisted").
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .errors import CalcError


class NotWhitelisted(CalcError):
    """Call of a function that is neither whitelisted nor defined."""

    def __init__(self, name: str, known_calc_name: bool, line: int | None = None):
        if known_calc_name:
            detail = f"'{name}' is a built-in that is not whitelisted (see WHITELIST.md)"
        else:
            detail = (f"'{name}' is not whitelisted and not a defined function "
                      "(the calculator would silently keep it symbolic)")
        super().__init__(None, detail, line)
        self.name = name


@dataclass
class Builtin:
    name: str                      # canonical spelling, e.g. "colAugment"
    forms: list[str]               # accepted forms as in the guide
    min_args: int
    max_args: int | None           # None = unbounded
    fn: Callable
    page: int                      # printed page of the Reference Guide
    group: str
    special: bool = False          # receives unevaluated argument nodes
    note: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)
    final: bool = False            # the result is not re-evaluated under the calculation mode (exact, approx)

    def check_arity(self, n: int) -> None:
        if n < self.min_args:
            raise CalcError(930, f"{self.name}() got {n} argument(s); forms: {'; '.join(self.forms)}")
        if self.max_args is not None and n > self.max_args:
            raise CalcError(940, f"{self.name}() got {n} argument(s); forms: {'; '.join(self.forms)}")


BUILTINS: dict[str, Builtin] = {}


def builtin(name: str, forms: list[str] | str, args: tuple[int, int | None] | int, page: int, group: str,
            special: bool = False, aliases: tuple[str, ...] = (), note: str = "", final: bool = False):
    """Decorator registering a built-in under its lower-case name (and aliases)."""
    lo, hi = (args, args) if isinstance(args, int) else args

    def deco(fn: Callable) -> Callable:
        b = Builtin(name, [forms] if isinstance(forms, str) else list(forms), lo, hi, fn, page, group,
                    special, note or (fn.__doc__ or "").strip().split("\n\n")[0], tuple(aliases), final)
        for key in (name, *aliases):
            BUILTINS[key.lower()] = b
        return fn

    return deco
