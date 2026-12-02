"""Mode tables of getMode()/setMode() (Reference Guide p.85-86 and p.163-164).

The integer tables are identical in the 4.5 and the current guide.  A mode
state is a plain dict ``{mode_integer: setting_integer}``.
"""
from __future__ import annotations

from .errors import NotEmulated, CalcError

DISPLAY, ANGLE, EXPFMT, COMPLEX, CALC, VECTOR, BASE, UNITS = 1, 2, 3, 4, 5, 6, 7, 8

MODE_NAMES = {
    1: "Display Digits", 2: "Angle", 3: "Exponential Format", 4: "Real or Complex",
    5: "Auto or Approx.", 6: "Vector Format", 7: "Base", 8: "Unit system",
}

SETTINGS: dict[int, dict[int, str]] = {
    1: {**{1: "Float"}, **{i + 1: f"Float{i}" for i in range(1, 13)},
        **{i + 14: f"Fix{i}" for i in range(0, 13)}},
    2: {1: "Radian", 2: "Degree", 3: "Gradian"},
    3: {1: "Normal", 2: "Scientific", 3: "Engineering"},
    4: {1: "Real", 2: "Rectangular", 3: "Polar"},
    5: {1: "Auto", 2: "Approximate", 3: "Exact"},
    6: {1: "Rectangular", 2: "Cylindrical", 3: "Spherical"},
    7: {1: "Decimal", 2: "Hex", 3: "Binary"},
    8: {1: "SI", 2: "Eng/US"},
}

#: Settings whose effect the emulator implements.  Everything else is a valid
#: device setting but is refused (NotEmulated) because results would not be faithful.
EMULATED: dict[int, set[int]] = {
    1: set(range(1, 27)), 2: {1, 2, 3}, 3: {1}, 4: {1, 2}, 5: {1, 2}, 6: {1}, 7: {1}, 8: {1, 2},
}

#: Factory defaults; getMode(0) on p.85 shows {1,7,2,1,3,1,4,1,5,1,6,1,7,1,8,1}.
DEFAULTS = {1: 7, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1}

_ALIASES = {
    "angle": {"rad": 1, "radian": 1, "deg": 2, "degree": 2, "grad": 3, "gradian": 3},
    "calc": {"auto": 1, "approx": 2, "approximate": 2},
    "cplx": {"real": 1, "rect": 2, "rectangular": 2},
}


def make_modes(angle: str = "rad", calc: str = "auto", cplx: str = "real") -> dict[int, int]:
    """Build a mode dict from the short names used by the Python API."""
    modes = dict(DEFAULTS)
    for key, mode, value in (("angle", ANGLE, angle), ("calc", CALC, calc), ("cplx", COMPLEX, cplx)):
        try:
            modes[mode] = _ALIASES[key][str(value).lower()]
        except KeyError:
            raise ValueError(f"unknown {key} setting {value!r}") from None
    return modes


def check_setting(mode: int, setting: int) -> None:
    """Validate one (mode, setting) pair against the guide tables."""
    if mode not in SETTINGS:
        raise CalcError(260, f"setMode: unknown mode integer {mode}")
    if setting not in SETTINGS[mode]:
        raise CalcError(260, f"setMode: {setting} is not a setting of mode {mode} ({MODE_NAMES[mode]})")
    if setting not in EMULATED[mode]:
        raise NotEmulated(f"mode {MODE_NAMES[mode]} = {SETTINGS[mode][setting]}")
