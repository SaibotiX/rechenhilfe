"""Step 5 of the build: the self-test set that the Lua app runs on the calculator (DATA.tests).

For every function up to ``per_function`` (2) checks are taken from the test vectors,
vectors marked as textbook examples (source "Lehrbuch: ...") first.  A check becomes one of

    {f, c, r, k, v, t, rel[, K]}   cell of a label table: the app evaluates c[r,k] in matrix
                                   form and c[(r-1)*K+k] in list form (row found by running
                                   the emulator)
    {f, e, v, t, rel}              numeric expression (also list/matrix elements e = call[i]);
                                   a complex result becomes two tests real(call) and imag(call)
    {f, e, s} / {f, e, p}          string result (exact / prefix); booleans as "true"/"false"

A symbolic result that is an expression in ONE variable is tested as
``limit(<call>,var,value)`` - never with the ``|`` operator, which would substitute the
value before the call.  A symbolic list without variables ({30,150}, {2-sqrt(3),2+sqrt(3)})
becomes element tests call[1] and call[n].  Everything else that cannot be expressed is
skipped (e.g. text or complex cells of a label table: the app's table test is numeric, and
an index into a table differs between the matrix and the list form: a vector such as
``rowDim(f())``, ``colDim(f())`` or ``expr(f()[1,3])`` around a function ``f`` that returns a
label table is "not expressible (depends on the table form)").

Every computed label-table result of a function with tables of 2 and 3 columns is also checked
against the app's list-form rule (``sources.table_value_misread``).

Tolerances for the device are widened to at least rel 1e-6 (1e-5 for functions that use a
probability-distribution built-in) and are never tighter than the vector's own tolerance.

EVERY candidate is executed here through the app's own ``Test.runOne`` against the emulator
(``EmuDevice``), once on a matrix-form device and once on a simulated list-form device, and
is only written when it passes on both.  The others are dropped and logged.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .appsession import AppSession
from .common import BuildError, Report, write_text
from .devices import EmuDevice
from .sources import Library, func_entry, table_value_misread
from .vectorrun import VectorFile
from . import luabuild

from emulator import BUILTINS, Calculator, CalcError, CalcList, CalcMatrix, to_float     # noqa: E402
from emulator import parser as P                                                  # noqa: E402
from emulator.values import free_symbols, is_expr                                 # noqa: E402
from emulator.vectors import parse_tol                                            # noqa: E402

DEVICE_REL = 1e-6                      # widest of: this, the vector's tolerance
DEVICE_REL_DISTRIBUTION = 1e-5
MAX_TRIES = 12                         # candidates verified per function at most
TEXTBOOK_SOURCE = re.compile(r"^\s*Lehrbuch\b")
DISTRIBUTIONS = frozenset(k.lower() for k, b in BUILTINS.items() if b.group == "stat")
KIND_RANK = {"cell": 0, "number": 0, "element": 0, "limit": 1, "complex": 1, "string": 2, "bool": 2, "prefix": 3}


@dataclass
class Candidate:
    fn: str
    test: dict
    kind: str
    origin: str                        # human-readable: file, vector number, source
    vector: tuple                      # (file index, vector index) - identity of the vector
    textbook: bool
    order: tuple = field(default=())
    file_order: bool = False           # generated functions: the generator lists the best checks first

    def key(self) -> tuple:
        if self.file_order:
            return (0, 0) + self.order
        return (0 if self.textbook else 1, KIND_RANK[self.kind]) + self.order


def is_textbook_source(source: str) -> bool:
    return bool(TEXTBOOK_SOURCE.match(source or ""))


def device_tolerance(tol: str | None, value: float, floor: float) -> tuple[float, bool]:
    """(t, rel) for the device from a vector tolerance such as ``"rel 1e-9"`` / ``"abs 0.005"``."""
    relative, t = parse_tol(tol or "rel 1e-9")
    if relative:
        return max(t, floor), True
    return round_up(max(t, floor * abs(value) if value != 0 else floor)), False


def complex_tolerance(tol: str | None, z: complex, floor: float) -> float:
    """Absolute tolerance for the real and the imaginary part of the complex value ``z``
    (a relative tolerance refers to the modulus, like the vector runner's comparison)."""
    relative, t = parse_tol(tol or "rel 1e-9")
    size = abs(z) if z != 0 else 1.0
    return round_up(max(t, floor) * size if relative else max(t, floor * size))


def round_up(t: float, digits: int = 3) -> float:
    """``t`` rounded UP to ``digits`` significant digits (a tolerance is never made tighter)."""
    if t <= 0 or not math.isfinite(t):
        return t
    exp = math.floor(math.log10(t)) - (digits - 1)
    scaled = t / 10 ** exp
    up = math.ceil(scaled - 1e-9)
    return float("%.*e" % (digits - 1, up * 10 ** exp))


def uses_distribution(func: Any) -> bool:
    try:
        tree = P.parse_program(func.newline_form())
    except CalcError:
        return False
    return any(isinstance(n, P.Call) and n.name in DISTRIBUTIONS for n in P.walk(tree))


def plain_number(x: Any) -> float | None:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def complex_number(x: Any) -> complex | None:
    """A vector's ``{"re": a, "im": b}`` (or a plain number) as a Python complex."""
    if isinstance(x, dict) and set(x) == {"re", "im"}:
        re_, im_ = plain_number(x["re"]), plain_number(x["im"])
        return None if re_ is None or im_ is None else complex(re_, im_)
    value = plain_number(x)
    return None if value is None else complex(value)


def number_text(x: float | int) -> str:
    """A number as Basic entry text (no exponent notation: the letter E is not accepted)."""
    if isinstance(x, int) or float(x).is_integer() and abs(x) < 1e15:
        return str(int(x))
    text = repr(float(x))
    if "e" in text or "E" in text:
        text = "%.15f" % x
        text = text.rstrip("0")
    return text


class Converter:
    """Vector checks -> candidates (uses one emulator document with the complete library)."""

    def __init__(self, lib: Library):
        self.lib = lib
        self.names = {f.name for f in lib.funcs}
        self.generated = {f.name for f in lib.funcs if f.generated}
        self.floor = {f.name: (DEVICE_REL_DISTRIBUTION if uses_distribution(f) else DEVICE_REL) for f in lib.funcs}
        self.calc = lib.calculator()                                   # Radian, Auto, Real
        self.calc_deg = lib.calculator(angle="deg")
        self.snapshots = [(c, dict(c.interp.globals)) for c in (self.calc, self.calc_deg)]
        self.skipped: list[dict] = []
        self.funcs = lib.by_name()
        self.table_funcs = {f.name for f in lib.funcs if f.app is not None and func_entry(f.app)["ret"] == "table"}
        self.misread: list[str] = []

    def _reset(self) -> None:
        for calc, snap in self.snapshots:
            calc.interp.globals.clear()
            calc.interp.globals.update(snap)

    def complex_value(self, text: str) -> complex | None:
        """Value of a Basic expression if it is a (real or complex) number that does not depend on
        the angle mode (evaluated in Radian and in Degree)."""
        values = []
        for calc, _ in self.snapshots:
            self._reset()
            try:
                z = complex(to_float(calc.eval("approx(%s)" % text)))
            except (CalcError, ValueError, TypeError):
                return None
            if not (math.isfinite(z.real) and math.isfinite(z.imag)):
                return None
            values.append(z)
        if abs(values[0] - values[1]) > 1e-12 * max(1.0, abs(values[0])):
            return None
        return values[0]

    def numeric(self, text: str) -> float | None:
        """Value of a Basic expression if it is a real number that does not depend on the angle mode."""
        z = self.complex_value(text)
        return z.real if z is not None and z.imag == 0 else None

    def numeric_list(self, text: str) -> list[float] | None:
        """Values of a Basic list expression if every element is a real number that does not depend
        on the angle mode."""
        values = []
        for calc, _ in self.snapshots:
            self._reset()
            try:
                v = calc.eval("approx(%s)" % text)
                if not isinstance(v, CalcList) or not v.items:
                    return None
                zs = [complex(to_float(x)) for x in v.items]
            except (CalcError, ValueError, TypeError):
                return None
            if any(z.imag != 0 or not math.isfinite(z.real) for z in zs):
                return None
            values.append([z.real for z in zs])
        if any(abs(a - b) > 1e-12 * max(1.0, abs(a)) for a, b in zip(*values)):
            return None
        return values[0]

    def skip(self, fn: str, origin: str, check: dict, reason: str) -> None:
        self.skipped.append({"f": fn, "origin": origin, "check": check, "reason": reason})

    def form_dependent(self, expr: Any) -> str | None:
        """Name of a label-table function whose result ``expr`` measures or indexes (rowDim, colDim,
        [r,c] - different on a list-form device, where the table is a flat list), else None."""
        def table_call(node: Any) -> str | None:
            for n in P.walk(node):
                if isinstance(n, P.Call) and n.name.rpartition("\\")[2] in self.table_funcs:
                    return n.name.rpartition("\\")[2]
            return None
        for node in P.walk(expr):
            if isinstance(node, P.Call) and node.name in ("rowdim", "coldim", "dim") and node.args:
                name = table_call(node.args[0])
            elif isinstance(node, P.Index):
                name = table_call(node.obj)
            else:
                continue
            if name:
                return name
        return None

    def candidates(self, vfiles: list[VectorFile]) -> dict[str, list[Candidate]]:
        out: dict[str, list[Candidate]] = {}
        for fi, vf in enumerate(vfiles):
            for vi, vec in enumerate(vf.vectors, 1):
                fn = vec["fn"]
                if fn not in self.names:
                    continue
                origin = "%s #%d%s" % (vf.path.name, vi, " [%s]" % vec["source"] if vec.get("source") else "")
                for ci, cand in enumerate(self.convert(vec, origin)):
                    cand.vector = (fi, vi)
                    cand.textbook = is_textbook_source(vec.get("source", ""))
                    cand.order = (1 if vf.verify else 0, fi, vi, ci)
                    cand.file_order = fn in self.generated
                    out.setdefault(fn, []).append(cand)
        for cands in out.values():
            cands.sort(key=Candidate.key)
        return out

    # ------------------------------------------------------------ one vector
    def convert(self, vec: dict, origin: str) -> list[Candidate]:
        fn, call = vec["fn"], vec["call"].strip()
        checks = vec.get("checks", [])
        try:
            stmts = P.parse_program(call)
        except CalcError:
            return []
        if len(stmts) != 1 or not isinstance(stmts[0], P.ExprStmt):
            for chk in checks:
                self.skip(fn, origin, chk, "the call consists of several statements")
            return []
        expr = stmts[0].expr
        pure = isinstance(expr, P.Call) and expr.name.rpartition("\\")[2] == fn      # name(args), nothing around it
        if not pure:
            table_fn = self.form_dependent(expr)
            if table_fn:
                for chk in checks:
                    self.skip(fn, origin, chk, "not expressible (depends on the table form): %s() returns a label "
                              "table, a flat list on a list-form handheld (rowDim/colDim/dim/[r,c] differ)" % table_fn)
                return []
        self._reset()
        try:
            result = self.calc.eval(call)
        except CalcError as e:
            for chk in checks:
                self.skip(fn, origin, chk, "the call fails in the emulator: %s" % e)
            return []
        if pure and fn in self.funcs and table_value_misread(self.funcs[fn], result):
            self.misread.append("%s: the result of %s is a label table that the app would show with the wrong "
                                "number of columns on a list-form handheld" % (origin, call))
        floor = self.floor[fn]
        out: list[Candidate] = []

        def add(kind: str, test: dict) -> None:
            out.append(Candidate(fn, {"f": fn, **test}, kind, origin, (), False))

        def numeric_test(key: str, text: str, value: float, tol: str | None, kind: str = "number", **extra: Any) -> None:
            t, rel = device_tolerance(tol, value, floor)
            add(kind, {key: text, **extra, "v": value, "t": t, "rel": rel})

        def complex_tests(text: str, z: complex, tol: str | None) -> None:
            # real(call) and imag(call): both are plain numbers on every device
            t = complex_tolerance(tol, z, floor)
            add("complex", {"e": "real(%s)" % text, "v": z.real, "t": t, "rel": False})
            add("complex", {"e": "imag(%s)" % text, "v": z.imag, "t": t, "rel": False})

        label_table = (isinstance(result, CalcMatrix) and result.ncols >= 2
                       and all(isinstance(r[0], str) for r in result.rows))
        for chk in checks:
            tol = chk.get("tol")
            if "label" in chk or ("cell" in chk and label_table):
                if not pure:
                    self.skip(fn, origin, chk, "table check on a wrapped call")
                    continue
                if not label_table:
                    self.skip(fn, origin, chk, "the result is not a label table")
                    continue
                if "label" in chk:
                    rows = [i for i, r in enumerate(result.rows, 1) if r[0] == chk["label"]]
                    if len(rows) != 1:
                        self.skip(fn, origin, chk, "label found %d times" % len(rows))
                        continue
                    r, k = rows[0], int(chk.get("col", 2))
                else:
                    r, k = int(chk["cell"][0]), int(chk["cell"][1])
                if not (1 <= r <= result.nrows and 2 <= k <= result.ncols):
                    self.skip(fn, origin, chk, "cell outside the table")
                    continue
                value = None
                if "value" in chk:
                    value = plain_number(chk["value"])
                elif "equals" in chk and not chk.get("at"):
                    value = self.numeric(chk["equals"])
                if value is None:
                    self.skip(fn, origin, chk, "table row without a plain numeric expectation")
                    continue
                extra = {"r": r, "k": k}
                if result.ncols != 2:
                    extra["K"] = result.ncols
                numeric_test("c", call, value, tol, "cell", **extra)
            elif "cell" in chk:
                value = plain_number(chk.get("value"))
                if not pure or value is None:
                    self.skip(fn, origin, chk, "matrix cell of a wrapped call or without a plain number")
                    continue
                numeric_test("e", "%s[%d,%d]" % (call, chk["cell"][0], chk["cell"][1]), value, tol, "element")
            elif "value" in chk:
                value = plain_number(chk["value"])
                if value is not None:
                    numeric_test("e", call, value, tol)
                    continue
                z = complex_number(chk["value"])
                if z is None or isinstance(result, (CalcList, CalcMatrix, str, bool)):
                    self.skip(fn, origin, chk, "the expected value is not a plain real or complex number")
                elif z.imag == 0:
                    numeric_test("e", call, z.real, tol)
                else:
                    complex_tests(call, z, tol)
            elif "list" in chk:
                items = chk["list"]
                picks = [0, len(items) - 1] if len(items) > 1 else [0]
                if not pure or not items:
                    self.skip(fn, origin, chk, "list check on a wrapped call")
                    continue
                for i in picks:
                    value = plain_number(items[i])
                    if value is None:
                        self.skip(fn, origin, chk, "list element %d is not a plain number" % (i + 1))
                    else:
                        numeric_test("e", "%s[%d]" % (call, i + 1), value, tol, "element")
            elif "matrix" in chk:
                rows = chk["matrix"]
                if not pure or not rows or not rows[0]:
                    self.skip(fn, origin, chk, "matrix check on a wrapped call")
                    continue
                cells = [(0, 0)] + ([(len(rows) - 1, len(rows[-1]) - 1)] if len(rows) * len(rows[0]) > 1 else [])
                for r, c in cells:
                    value = plain_number(rows[r][c])
                    if value is None:
                        self.skip(fn, origin, chk, "matrix cell [%d,%d] is not a plain number" % (r + 1, c + 1))
                    else:
                        numeric_test("e", "%s[%d,%d]" % (call, r + 1, c + 1), value, tol, "element")
            elif "string" in chk:
                add("string", {"e": call, "s": chk["string"]})
            elif "startswith" in chk:
                add("prefix", {"e": call, "p": chk["startswith"]})
            elif "bool" in chk:
                add("bool", {"e": call, "s": "true" if chk["bool"] else "false"})
            elif "equals" in chk:
                self.symbolic(fn, origin, chk, call, result, floor, add, pure, complex_tests, numeric_test)
            else:
                self.skip(fn, origin, chk, "unknown kind of check")
        return out

    def symbolic(self, fn: str, origin: str, chk: dict, call: str, result: Any, floor: float, add: Any,
                 pure: bool = False, complex_tests: Any = None, numeric_test: Any = None) -> None:
        at = chk.get("at") or {}
        tol = chk.get("tol")
        if isinstance(result, CalcList) and pure and numeric_test is not None and not free_symbols(result):
            # a list without variables: first and last element as numbers
            values = self.numeric_list(chk["equals"])
            if values is None or len(values) != len(result.items):
                self.skip(fn, origin, chk, "symbolic list whose elements are not plain numbers")
                return
            for i in sorted({0, len(values) - 1}):
                numeric_test("e", "%s[%d]" % (call, i + 1), values[i], tol, "element")
            return
        if isinstance(result, (CalcList, CalcMatrix, str, bool)) or not is_expr(result):
            self.skip(fn, origin, chk, "symbolic check of a list, matrix or text")
            return
        free = {s.name for s in result.free_symbols}
        if not at or not free:
            z = self.complex_value(chk["equals"]) if not free else None
            if z is not None and z.imag != 0 and complex_tests is not None:
                complex_tests(call, z, tol)
                return
            value = z.real if z is not None and z.imag == 0 else None
            if value is None:
                self.skip(fn, origin, chk, "symbolic result without a point to evaluate it at")
                return
            t, rel = device_tolerance(tol, value, floor)
            add("number", {"e": call, "v": value, "t": t, "rel": rel})
            return
        inside = [k for k in at if k in free]
        if len(free) > 1:
            self.skip(fn, origin, chk, "symbolic result in several variables")
            return
        if len(inside) != 1:
            self.skip(fn, origin, chk, "the result is not an expression in the one variable of 'at'")
            return
        var, point = inside[0], at[inside[0]]
        if plain_number(point) is None or not re.fullmatch(r"[a-z][a-z0-9_]*", var) or not free <= {var}:
            self.skip(fn, origin, chk, "the result is not an expression in the one variable of 'at'")
            return
        where = number_text(point)
        value = self.numeric("limit(%s,%s,%s)" % (chk["equals"], var, where))
        if value is None:
            self.skip(fn, origin, chk, "the expected value at the point is not a real number or depends on the angle mode "
                      "(the self-test runs with the document settings of the handheld)")
            return
        t, rel = device_tolerance(tol, value, floor)
        add("limit", {"e": "limit(%s,%s,%s)" % (call, var, where), "v": value, "t": t, "rel": rel})


# ------------------------------------------------------------------ verification
class Verifier:
    """Runs candidates through the app on a matrix-form and on a list-form device."""

    FORMS = ("matrix", "list")

    def __init__(self, lib: Library, version: str, app_file: Any):
        data = luabuild.make_data(lib, [], version)
        script = luabuild.make_script(app_file, data)
        self.sessions: dict[str, AppSession] = {}
        expected = len(data["defs"])
        for form in self.FORMS:
            session = AppSession(script, EmuDevice(form, "A")).start()
            inst = session.inst
            if inst.get("ok") != expected or inst.get("form") != form:
                fails = inst.get("fails") or []
                raise BuildError("self-test set: the library cannot be installed on the %s-form device" % form, [
                    "installed %s of %d, table form %s" % (inst.get("ok"), expected, inst.get("form"))] + [
                    "%s: %s" % (f.get("name"), f.get("err")) for f in (fails if isinstance(fails, list) else [])])
            self.sessions[form] = session

    def check(self, test: dict) -> str | None:
        """None if the test passes on both devices, else a description of the first failure."""
        for form in self.FORMS:
            passed, fail = self.sessions[form].run_test(test)
            if not passed:
                fail = fail or {}
                got = fail.get("got")
                detail = "got %s" % got if got is not None else "error %s" % fail.get("err")
                return "%s form: expected %s, %s (%s)" % (form, fail.get("want"), detail, fail.get("x"))
        return None


def select(lib: Library, cands: dict[str, list[Candidate]], verifier: Verifier, per_function: int = 2
           ) -> tuple[list[dict], list[dict]]:
    """Pick up to ``per_function`` verified tests per function.  Returns (tests, dropped)."""
    tests: list[dict] = []
    dropped: list[dict] = []
    for func in lib.funcs:
        todo = list(cands.get(func.name, []))
        chosen: list[Candidate] = []
        tried = 0
        seen: set[str] = set()
        for different_vectors in (True, False):
            rest = []
            for cand in todo:
                if len(chosen) >= per_function or tried >= MAX_TRIES:
                    break
                ident = json.dumps({k: v for k, v in cand.test.items() if k in ("c", "e", "r", "k")}, sort_keys=True)
                if ident in seen:
                    continue
                if different_vectors and any(c.vector == cand.vector for c in chosen):
                    rest.append(cand)
                    continue
                seen.add(ident)
                tried += 1
                problem = verifier.check(cand.test)
                if problem is None:
                    chosen.append(cand)
                else:
                    dropped.append({"f": cand.fn, "origin": cand.origin, "test": cand.test, "reason": problem})
            todo = rest
        tests += [c.test for c in chosen]
    return tests, dropped


# -------------------------------------------------------------------------- step
UNTESTED_FILE = Path(__file__).resolve().parent / "no_device_test.json"
MAX_DROPPED_WARNINGS = 12


def load_untested(path: Path | None = None) -> dict[str, str]:
    """The allow-list of functions that may go without a device self-test: {name: reason}."""
    path = Path(path or UNTESTED_FILE)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise BuildError("cannot read the list of functions without a device test %s" % path, [str(e)]) from None
    entries = data.get("functions") if isinstance(data, dict) else None
    if not isinstance(entries, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip()
                                                for k, v in entries.items()):
        raise BuildError("%s must hold {\"functions\": {\"name\": \"reason\", ...}}" % path)
    return {k: v.strip() for k, v in entries.items()}


def why_untested(name: str, cands: dict, dropped: list[dict], skipped: list[dict]) -> str:
    """Why the build found no device test for ``name`` (for the report)."""
    drop = [d for d in dropped if d["f"] == name]
    skip = [s for s in skipped if s["f"] == name]
    if drop:
        return "%d candidate(s) failed on a simulated handheld, e.g. %s" % (len(drop), drop[0]["reason"])
    if skip:
        return "%d check(s) cannot be expressed for the device, e.g. %s" % (len(skip), skip[0]["reason"])
    if not cands.get(name):
        return "no vector with a check"
    return "no candidate was selected"


def build_selftest(lib: Library, vfiles: list[VectorFile], version: str, app_file: Any, report: Report,
                   per_function: int = 2, untested: dict[str, str] | None = None, strict: bool = False) -> dict:
    """Step 5.  Returns {"tests", "dropped", "skipped", "without_test"}.

    ``untested``: functions that may go without a device test (``no_device_test.json``);
    ``strict`` (release builds): any other function without a device test fails the step."""
    conv = Converter(lib)
    cands = conv.candidates(vfiles)
    if conv.misread:
        raise BuildError("%d label-table result(s) would be shown with the wrong number of columns on a list-form "
                         "handheld (the function returns tables of 2 and 3 columns)" % len(conv.misread), conv.misread)
    report.info("%d candidate checks for %d of %d functions (%d checks cannot be expressed for the device)" % (
        sum(len(c) for c in cands.values()), len(cands), len(lib.funcs), len(conv.skipped)))
    verifier = Verifier(lib, version, app_file)
    tests, dropped = select(lib, cands, verifier, per_function)
    count: dict[str, int] = {}
    for t in tests:
        count[t["f"]] = count.get(t["f"], 0) + 1
    without = [f.name for f in lib.funcs if f.name not in count]
    kinds = {"table cell": sum(1 for t in tests if "c" in t),
             "number": sum(1 for t in tests if "e" in t and "v" in t),
             "text": sum(1 for t in tests if "s" in t or "p" in t)}
    report.info("%d device tests for %d functions, each passed on the matrix-form and on the list-form device (%s)" % (
        len(tests), len(count), ", ".join("%d %s" % (n, k) for k, n in kinds.items())))
    for d in dropped[:MAX_DROPPED_WARNINGS]:
        report.warn("self-test candidate dropped: %s  %s: %s" % (d["f"], d["origin"], d["reason"]))
    if len(dropped) > MAX_DROPPED_WARNINGS:
        report.warn("%d further self-test candidate(s) dropped (all in build/selftest.json, key 'dropped')"
                    % (len(dropped) - MAX_DROPPED_WARNINGS))
    untested = dict(untested or {})
    allowed = [n for n in without if n in untested]
    missing = [n for n in without if n not in untested]
    stale = sorted(n for n in count if n in untested)
    if allowed:
        report.info("%d function(s) without a device test, on the list %s: %s" % (
            len(allowed), UNTESTED_FILE.name, "; ".join("%s (%s)" % (n, untested[n]) for n in allowed)))
    if stale:
        report.info("%s lists function(s) that now have a device test - remove them from the list: %s"
                    % (UNTESTED_FILE.name, ", ".join(stale)))
    reasons = ["%s: %s" % (n, why_untested(n, cands, dropped, conv.skipped)) for n in missing]
    if missing and strict:
        raise BuildError("%d function(s) have NO device self-test and are not on the list %s (give them a vector "
                         "the device can check, or add them to the list with a reason)" % (len(missing), UNTESTED_FILE),
                         reasons)
    if missing:
        report.warn("%d function(s) have NO device test: %s" % (len(missing), "; ".join(reasons)))
    one = sorted(n for n, c in count.items() if c < per_function)
    if one:
        report.info("%d function(s) have fewer than %d device tests: %s" % (len(one), per_function, ", ".join(one)))
    report.put("device_tests", {"tests": len(tests), "functions": len(count), "dropped": len(dropped),
                                "dropped_details": ["%s %s: %s" % (d["f"], d["origin"], d["reason"]) for d in dropped],
                                "not_expressible": len(conv.skipped), "without_test": without,
                                "without_test_allowed": {n: untested[n] for n in allowed}})
    return {"tests": tests, "dropped": dropped, "skipped": conv.skipped, "without_test": without}


def write_selftest(result: dict, path: Any) -> None:
    write_text(path, json.dumps(result, ensure_ascii=False, indent=1) + "\n")
