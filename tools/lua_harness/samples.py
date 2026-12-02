"""Sample data set (the five sample functions + ueber()) and synthetic test data.

* ``sample_data()`` / ``sample_script()`` build DATA and the complete Lua script
  from ``lua_harness/sample_data/*.bas`` (five small sample functions).
* ``sample_server()`` is a ``FakeMathServer`` with Python models of the sample
  functions, so the app can be exercised without the Basic emulator.
* ``synthetic_data(n)`` produces an arbitrary number of dummy functions to
  test the user interface at full size (250 functions, 30 groups).
* ``python -m lua_harness.samples`` writes ``build/mathe_sample.lua`` and, when
  ``luna`` is found, ``build/mathe_sample.tns``.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import appdata  # noqa: E402

from .mathserver import IMAG, MINUS, Exact, FakeMathServer, Mat, Sym, CalcErr  # noqa: E402

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"
APP_LUA = ROOT / "src" / "lua" / "app.lua"
GROUPS_JSON = ROOT / "src" / "meta" / "groups.json"
SAMPLE_VERSION = "0.1-sample"

FALLBACK_GROUPS = [
    {"id": 5, "title": "Quadratische Gleichungen"}, {"id": 6, "title": "Ebene Figuren"},
    {"id": 16, "title": "Ableitung und Integral"}, {"id": 18, "title": "Statistik"},
    {"id": 21, "title": "Finanzmathematik"}, {"id": 30, "title": "Ergebnis prüfen"},
]


# ----------------------------------------------------------------------- data
def load_groups() -> list[dict]:
    if GROUPS_JSON.exists():
        return json.loads(GROUPS_JSON.read_text(encoding="utf-8"))
    return list(FALLBACK_GROUPS)


def sample_sources(version: str = SAMPLE_VERSION, sample_dir: Path | str | None = None) -> list[appdata.Source]:
    sources = appdata.load_library(sample_dir or SAMPLE_DIR)
    sources.append(appdata.parse_bas(appdata.ueber_bas(version), "<generated ueber>"))
    return sources


def sample_vectors(sample_dir: Path | str | None = None) -> list[dict]:
    return json.loads((Path(sample_dir or SAMPLE_DIR) / "samples.json").read_text(encoding="utf-8"))


def sample_data(version: str = SAMPLE_VERSION, sample_dir: Path | str | None = None) -> dict:
    sources = sample_sources(version, sample_dir)
    tests = appdata.tests_from_vectors(sample_vectors(sample_dir), sources)
    tests.append({"f": "ueber", "e": "ueber()", "s": version})
    return appdata.build_data(sources, load_groups(), tests, version)


def app_source() -> str:
    return APP_LUA.read_text(encoding="ascii")


def script_for(data: dict) -> str:
    """app.lua with ``data`` injected."""
    return appdata.build_script(app_source(), data)


def sample_script(version: str = SAMPLE_VERSION) -> str:
    return script_for(sample_data(version))


def synthetic_data(n: int = 250, groups: int = 30, version: str = "9.9.9", tests_per_function: int = 2) -> dict:
    """``n`` dummy functions spread over ``groups`` groups (for UI scale tests)."""
    all_groups = load_groups()
    if len(all_groups) < groups:
        all_groups = [{"id": i, "title": "Gruppe %d" % i} for i in range(1, groups + 1)]
    all_groups = all_groups[:groups]
    sources = []
    for i in range(1, n + 1):
        g = all_groups[(i - 1) % len(all_groups)]["id"]
        name = "fn%03d" % i
        npar = 1 + i % 6
        params = ["zz%s" % chr(96 + k) for k in range(1, npar + 1)]
        lines = ["## name: %s" % name, "## gruppe: %d" % g,
                 "## syntax: %s(%s)" % (name, ",".join("p%d" % k for k in range(1, npar + 1))),
                 "## kurz: Testfunktion Nummer %d mit einer längeren Beschreibung für die Liste" % i]
        for k in range(1, npar + 1):
            lines.append("## param: p%d | Größe Nummer %d der Funktion | %d" % (k, k, k))
        lines += ["## beispiel: %s(%s)" % (name, ",".join(str(k) for k in range(1, npar + 1))),
                  
                  "Define LibPub %s(%s)=Func" % (name, ",".join(params)),
                  "©%s(...): Testfunktion %d" % (name, i),
                  "Local zzs",
                  "zzs:=%s" % "+".join(params),
                  'Return ["Summe",zzs;"Doppelt",2*zzs]',
                  "EndFunc"]
        sources.append(appdata.parse_bas("\n".join(lines), name))
    sources.append(appdata.parse_bas(appdata.ueber_bas(version), "<ueber>"))
    tests = []
    for s in sources[:-1]:
        total = float(sum(range(1, len(s.params) + 1)))
        if tests_per_function >= 1:
            tests.append({"f": s.name, "c": s.example, "r": 1, "k": 2, "v": total, "t": 1e-9, "rel": True})
        if tests_per_function >= 2:
            tests.append({"f": s.name, "c": s.example, "r": 2, "k": 2, "v": 2 * total, "t": 1e-9, "rel": True})
    return appdata.build_data(sources, all_groups, tests, version)


def demo_source(name: str, npar: int, kurz: str = "Testfunktion", hinweis: str | None = None,
                desc: str = "Größe %d", group: int = 5) -> appdata.Source:
    """A function with ``npar`` parameters that returns their sum (for layout tests and screenshots)."""
    params = ["zz%s%s" % (chr(97 + k // 26), chr(97 + k % 26)) for k in range(npar)]
    lines = ["## name: %s" % name, "## gruppe: %d" % group,
             "## syntax: %s(%s)" % (name, ",".join("p%d" % (k + 1) for k in range(npar))), "## kurz: " + kurz]
    lines += ["## param: p%d | %s | %d" % (k + 1, desc % (k + 1), k + 1) for k in range(npar)]
    lines += ["## beispiel: %s(%s)" % (name, ",".join(str(k + 1) for k in range(npar)))]
    if hinweis:
        lines.append("## hinweis: " + hinweis)
    lines += ["Define LibPub %s(%s)=Func" % (name, ",".join(params)), "©%s(...): Test" % name,
              "Return %s" % "+".join(params), "EndFunc"]
    return appdata.parse_bas("\n".join(lines), name)


def demo_data(sources: list, version: str = "1.0") -> dict:
    """DATA for ``sources`` (+ ueber()) without self-tests."""
    sources = list(sources) + [appdata.parse_bas(appdata.ueber_bas(version), "<ueber>")]
    return appdata.build_data(sources, load_groups(), [], version)


def synthetic_server(data: dict | None = None, **behaviour: Any) -> FakeMathServer:
    """Fake server for the synthetic functions: its small interpreter runs them as defined."""
    return FakeMathServer(**behaviour)


# --------------------------------------------------------------------- models
def _isx(v: Any) -> bool:
    return isinstance(v, Sym) and v.text.lower() == "x"


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _frac(q: Fraction) -> Any:
    if q.denominator == 1:
        return int(q)
    return Exact((MINUS if q < 0 else "") + "%d/%d" % (abs(q.numerator), q.denominator), float(q))


def m_zinseszins(k0: Any = None, i: Any = None, n: Any = None, kn: Any = None, *extra: Any) -> Any:
    if extra or kn is None:
        return CalcErr(940 if extra else 930)
    args = (k0, i, n, kn)
    if sum(_isx(a) for a in args) != 1 or not all(_isx(a) or _num(a) for a in args):
        return "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
    if _isx(kn):
        return Mat([["K0", float(k0)], ["i", float(i)], ["n", float(n)], ["Kn", k0 * (1 + i) ** n]])
    if _isx(k0):
        return Mat([["K0", kn / (1 + i) ** n], ["i", float(i)], ["n", float(n)], ["Kn", float(kn)]])
    if _isx(i):
        return Mat([["K0", float(k0)], ["i", (kn / k0) ** (1 / n) - 1], ["n", float(n)], ["Kn", float(kn)]])
    c = math.log(kn / k0) / math.log(1 + i)
    up = float(math.ceil(c))
    return Mat([["K0", float(k0)], ["i", float(i)], ["n", c], ["Kn", float(kn)],
                ["n aufgerundet", up], ["Kn dann", k0 * (1 + i) ** up]])


def m_kreis(r: Any = None, a: Any = None, u: Any = None, *extra: Any) -> Any:
    if extra or u is None:
        return CalcErr(940 if extra else 930)
    args = (r, a, u)
    if sum(_isx(v) for v in args) != 2 or not all(_isx(v) or _num(v) for v in args):
        return "Fehler: genau eine Größe angeben, die anderen zwei als x"
    if not _isx(r) and isinstance(r, int):
        return Mat([["Radius r", r], ["Durchmesser d", 2 * r],
                    ["Fläche A", Exact("%d*π" % (r * r), math.pi * r * r)],
                    ["Umfang u", Exact("%d*π" % (2 * r), 2 * math.pi * r)]])
    if not _isx(r):
        rr = float(r)
    elif not _isx(a):
        rr = math.sqrt(a / math.pi)
    else:
        rr = u / (2 * math.pi)
    return Mat([["Radius r", rr], ["Durchmesser d", 2 * rr], ["Fläche A", math.pi * rr * rr],
                ["Umfang u", 2 * math.pi * rr]])


def m_quadgl(a: Any = None, b: Any = None, c: Any = None, *extra: Any) -> Any:
    if extra or c is None:
        return CalcErr(940 if extra else 930)
    if not all(_num(v) for v in (a, b, c)):
        return CalcErr(20)                      # "If zza=0 Then" with a symbol: test is not true/false
    if a == 0:
        return "Fehler: a darf nicht 0 sein (keine quadratische Gleichung)"
    d = b * b - 4 * a * c
    if all(isinstance(v, int) for v in (a, b, c)):
        xs, ys = _frac(Fraction(-b, 2 * a)), _frac(Fraction(c) - Fraction(b * b, 4 * a))
        root = math.isqrt(abs(d))
        if d >= 0 and root * root == d:
            x1, x2 = _frac(Fraction(-b - root, 2 * a)), _frac(Fraction(-b + root, 2 * a))
        elif d >= 0:
            s = math.sqrt(d)
            x1 = Exact("(%d-√(%d))/%d" % (-b, d, 2 * a), (-b - s) / (2 * a))
            x2 = Exact("(%d+√(%d))/%d" % (-b, d, 2 * a), (-b + s) / (2 * a))
        else:
            s = math.sqrt(-d)
            x1 = Exact("(%d-√(%d)*%s)/%d" % (-b, -d, IMAG, 2 * a), complex(-b / (2 * a), -s / (2 * a)))
            x2 = Exact("(%d+√(%d)*%s)/%d" % (-b, -d, IMAG, 2 * a), complex(-b / (2 * a), s / (2 * a)))
        return Mat([["Diskriminante", d], ["x1", x1], ["x2", x2], ["Scheitel xs", xs], ["Scheitel ys", ys]])
    s = complex(d) ** 0.5
    x1, x2 = (-b - s) / (2 * a), (-b + s) / (2 * a)
    if d >= 0:
        x1, x2 = x1.real, x2.real
    return Mat([["Diskriminante", float(d)], ["x1", x1], ["x2", x2], ["Scheitel xs", -b / (2 * a)],
                ["Scheitel ys", c - b * b / (4 * a)]])


def m_ableitung(f: Any = None, v: Any = None, *extra: Any) -> Any:
    if extra or v is None:
        return CalcErr(940 if extra else 930)
    if not isinstance(v, Sym):
        return CalcErr(140)                     # the variable has a value: "Argument must be a variable name"
    if _num(f):
        return 0
    text = f.text.replace(" ", "") if isinstance(f, Sym) else str(f)
    table = {"x^2*sin(x)": "x^2*cos(x)+2*x*sin(x)", "x^2": "2*x", "x^3": "3*x^2", "sin(x)": "cos(x)", "x": "1"}
    if text in table:
        return Sym(table[text])
    return Sym("derivative(%s,%s)" % (text, v.text))


def m_geomittel(values: Any = None, *extra: Any) -> Any:
    if extra or values is None:
        return CalcErr(940 if extra else 930)
    if not isinstance(values, list) or not values or not all(_num(v) for v in values):
        return CalcErr(90)
    if any(v <= 0 for v in values):
        return "Fehler: alle Werte müssen größer als 0 sein"
    return math.prod(values) ** (1 / len(values))


def sample_models(version: str = SAMPLE_VERSION) -> dict:
    return {
        "zinseszins": m_zinseszins, "kreis": m_kreis, "quadgl": m_quadgl, "ableitung": m_ableitung,
        "geomittel": m_geomittel, "ueber": lambda *a: version,
    }


def sample_server(version: str = SAMPLE_VERSION, **behaviour: Any) -> FakeMathServer:
    """Fake math server with models of the sample functions."""
    server = FakeMathServer(sample_models(version), **behaviour)
    # a self-test expression the fake cannot compute itself (call minus 1)
    server.canned["geomittel({1.03,1.03,1.0325,1.035,1.06})-1"] = m_geomittel([1.03, 1.03, 1.0325, 1.035, 1.06]) - 1
    return server


# ---------------------------------------------------------------------- build
def find_tool(name: str, env: str, extra: list[str] | None = None) -> str | None:
    """Locate luac / luna: environment variable, tools/bin, PATH."""
    cand = [os.environ.get(env), str(TOOLS / "bin" / name)] + (extra or [])
    for c in cand:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    return shutil.which(name)


def luac_check(lua_file: Path, luac: str | None = None) -> bool | None:
    """``luac -p``; None when no Lua 5.1 compiler is available."""
    luac = luac or find_tool("luac", "LUAC") or shutil.which("luac5.1")
    if not luac:
        return None
    res = subprocess.run([luac, "-p", str(lua_file)], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError("luac: " + res.stderr.strip())
    return True


def build(out_dir: Path, luna: str | None = None, luac: str | None = None, version: str = SAMPLE_VERSION) -> dict:
    """Write mathe_sample.lua (and .tns when luna is available) into ``out_dir``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lua_file = out_dir / "mathe_sample.lua"
    lua_file.write_text(sample_script(version), encoding="ascii", newline="\n")
    result = {"lua": str(lua_file), "luac": luac_check(lua_file, luac), "tns": None}
    luna = luna or find_tool("luna", "LUNA")
    if luna:
        tns = out_dir / "mathe_sample.tns"
        res = subprocess.run([luna, str(lua_file), str(tns)], capture_output=True, text=True)
        if res.returncode != 0 or not tns.exists() or tns.stat().st_size == 0:
            raise RuntimeError("luna failed: " + (res.stderr or res.stdout).strip())
        result["tns"] = str(tns)
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the sample script build/mathe_sample.lua (+ .tns)")
    ap.add_argument("--out", default=str(ROOT / "build"))
    ap.add_argument("--luna", help="path of the luna binary (default: $LUNA, tools/bin/luna, PATH)")
    ap.add_argument("--luac", help="path of a Lua 5.1 luac (default: $LUAC, tools/bin/luac, PATH)")
    ap.add_argument("--version", default=SAMPLE_VERSION)
    args = ap.parse_args(argv)
    res = build(Path(args.out), args.luna, args.luac, args.version)
    print("lua : %s (%d bytes)" % (res["lua"], Path(res["lua"]).stat().st_size))
    print("luac: %s" % {True: "syntax OK", None: "not found - skipped"}[res["luac"]])
    if res["tns"]:
        print("tns : %s (%d bytes)" % (res["tns"], Path(res["tns"]).stat().st_size))
    else:
        print("tns : luna not found - skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
