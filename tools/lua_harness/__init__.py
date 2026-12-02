"""PC test harness for the MATHE Lua front end (src/lua/app.lua).

runtime     Lua 5.1 host (lupa) with strict mocks of the device's Lua API
mathserver  FakeMathServer (scriptable) and EmuMathServer (emulator adapter)
render      recorded frame -> PNG (Pillow)
samples     sample data set, fake models of the sample functions, sample build
shots       ``python -m lua_harness.shots <outdir>``: screenshots of every screen
"""
from .mathserver import EmuMathServer, Exact, FakeMathServer, Mat, MathServer, Sym, CalcErr
from .runtime import Frame, PilMetrics, Runtime, SimpleMetrics

__all__ = [
    "EmuMathServer", "Exact", "FakeMathServer", "Frame", "Mat", "MathServer", "PilMetrics",
    "Runtime", "SimpleMetrics", "Sym", "CalcErr",
]
