"""Independent API-conformance review of src/lua/app.lua (run: python -m pytest tools/lua_harness/tests -q).

Three kinds of tests:

* conformance  - every platform call of app.lua against the reviewed API table ``GUIDE`` below
                 (section of the Lua scripting API reference, signature line, "Introduced in
                 platform.apiLevel").
* limits       - Lua 5.1 only, no global leaks, the generated DATA block at more than full scale.
* findings     - tests that pin down the review findings (R1 ... R10).  All of them are fixed in
                 app.lua; the tests stay as regression tests.
"""
from __future__ import annotations

import copy
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[2]
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import appdata  # noqa: E402
from lua_harness import FakeMathServer, Runtime, SimpleMetrics, CalcErr  # noqa: E402
from lua_harness import samples  # noqa: E402

APP_LUA = ROOT / "src" / "lua" / "app.lua"
CR = "\r"
CMT = "©"


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def data() -> dict:
    return samples.sample_data()


@pytest.fixture(scope="module")
def script(data) -> str:
    return samples.script_for(data)


def new_rt(script: str, server=None, **kw) -> Runtime:
    kw.setdefault("metrics", SimpleMetrics())
    return Runtime(script, server if server is not None else samples.sample_server(), **kw)


def code_only(src: str) -> str:
    """app.lua without comments and with empty string literals (both quote styles, escapes honoured)."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "-" and src.startswith("--", i):
            assert not src.startswith("--[", i), "long comments are not expected in app.lua"
            while i < n and src[i] != "\n":
                i += 1
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                assert src[j] != "\n", "unterminated string"
                j += 2 if src[j] == "\\" else 1
            out.append(c + c)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def find_luac() -> str | None:
    cands = [os.environ.get("LUAC"), str(TOOLS / "bin" / "luac")]
    for c in cands:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    for name in ("luac5.1", "luac"):
        exe = shutil.which(name)
        if exe:
            out = subprocess.run([exe, "-v"], capture_output=True, text=True)
            if "5.1" in (out.stdout + out.stderr):
                return exe
    return None


# ----------------------------------------------------------------------------
# 1. conformance with the reviewed API table
# ----------------------------------------------------------------------------
# name used in app.lua -> (section of the API reference, signature line, introduced in)
GUIDE = {
    "clipboard.addText":              ("5.1 addText", "clipboard.addText(string)", "1.0"),
    "clipboard.getText":              ("5.2 getText", "clipboard.getText()", "1.0"),
    "document.markChanged":           ("7.1 markChanged", "document.markChanged()", "1.0"),
    "on.activate":                    ("8.1 activate", "on.activate()", "1.0"),
    "on.arrowDown":                   ("8.2 arrowDown", "on.arrowDown()", "1.0"),
    "on.arrowLeft":                   ("8.4 arrowLeft", "on.arrowLeft()", "1.0"),
    "on.arrowRight":                  ("8.5 arrowRight", "on.arrowRight()", "1.0"),
    "on.arrowUp":                     ("8.6 arrowUp", "on.arrowUp()", "1.0"),
    "on.charIn":                      ("8.7 charIn", "on.charIn(char)", "1.0"),
    "on.backspaceKey":                ("8.8 backspaceKey", "on.backspaceKey()", "1.0"),
    "on.backtabKey":                  ("8.9 backTabKey", "on.backtabKey()", "1.0"),
    "on.clearKey":                    ("8.10 clearKey", "on.clearKey()", "1.0"),
    "on.construction":                ("8.11 construction", "on.construction()", "2.0"),
    "on.copy":                        ("8.13 copy", "on.copy()", "1.0"),
    "on.deleteKey":                   ("8.18 deleteKey", "on.deleteKey()", "1.0"),
    "on.enterKey":                    ("8.20 enterKey", "on.enterKey()", "1.0"),
    "on.escapeKey":                   ("8.21 escapeKey", "on.escapeKey()", "1.0"),
    "on.getFocus":                    ("8.22 getFocus", "on.getFocus()", "2.0"),
    "on.help":                        ("8.26 help", "on.help()", "1.0"),
    "on.mouseDown":                   ("8.30 mouseDown", "on.mouseDown(x, y)", "1.0"),
    "on.mouseMove":                   ("8.31 mouseMove", "on.mouseMove(x, y)", "1.0"),
    "on.paint":                       ("8.33 paint", "on.paint(gc, x, y, width, height)", "1.0"),
    "on.paste":                       ("8.34 paste", "on.paste()", "1.0"),
    "on.resize":                      ("8.36 resize", "on.resize(width, height)", "1.0"),
    "on.restore":                     ("8.37 restore", "on.restore(state)", "1.0"),
    "on.returnKey":                   ("8.38 returnKey", "on.returnKey()", "1.0"),
    "on.save":                        ("8.41 save", "on.save()", "1.0"),
    "on.tabKey":                      ("8.42 tabKey", "on.tabKey()", "1.0"),
    "on.timer":                       ("8.43 timer", "on.timer()", "1.0"),
    "gc:drawLine":                    ("9.4 drawLine", "gc:drawLine(x1, y1, x2, y2)", "1.0"),
    "gc:drawRect":                    ("9.6 drawRect", "gc:drawRect(x, y, width, height)", "1.0"),
    "gc:drawString":                  ("9.7 drawString", 'gc:drawString("text", x, y [,vertalignment])', "1.0"),
    "gc:fillRect":                    ("9.10 fillRect", "gc:fillRect(x, y, width, height)", "1.0"),
    "gc:getStringHeight":             ("9.11 getStringHeight", 'gc:getStringHeight("text")', "1.0"),
    "gc:getStringWidth":              ("9.12 getStringWidth", 'gc:getStringWidth("text")', "1.0"),
    "gc:setColorRGB":                 ("9.13 setColorRGB", "gc:setColorRGB(red, green, blue)", "1.0"),
    "gc:setFont":                     ("9.14 setFont", "gc:setFont(family, style, size)", "1.0"),
    "math.eval":                      ("12.1 eval", "math.eval(math_expression) -- platform.apiLevel = '2.0'", "1.0"),
    "math.evalStr":                   ("12.2 evalStr", "math.evalStr(math_expression)", "2.0"),
    "platform.apilevel":              ("14.1 apiLevel", "platform.apiLevel", "2.0"),
    "platform.hw":                    ("14.2 hw", "platform.hw()", "2.0"),
    "platform.registerErrorHandler":  ("14.6 registerErrorHandler", "platform.registerErrorHandler(function(lineNumber, errorMessage,", "2.0"),
    "platform.window":                ("14.7 window", "platform.window", "1.0"),
    "platform.window:height":         ("14.7.1 height and width", "platform.window:height()", "1.0"),
    "platform.window:width":          ("14.7.1 height and width", "platform.window:width()", "1.0"),
    "platform.window:invalidate":     ("14.7.2 invalidate", "platform.window:invalidate(x, y, width, height)", "1.0"),
    "timer.getMilliSecCounter":       ("16.1 getMilliSecCounter", "timer.getMilliSecCounter()", "1.0"),
    "timer.start":                    ("16.2 start", "timer.start(period)", "1.0"),
    "timer.stop":                     ("16.3 stop", "timer.stop()", "1.0"),
    "toolpalette.register":           ("17.1 register", "toolpalette.register(menuStructure)", "1.0"),
    "toolpalette.enableCopy":         ("17.4 enableCopy", "toolpalette.enableCopy(enable)", "1.0"),
    "toolpalette.enablePaste":        ("17.5 enablePaste", "toolpalette.enablePaste(enable)", "1.0"),
    "var.list":                       ("18.1 list", "var.list()", "1.0"),
}
# standard Lua 5.1 library functions the guide lists as available (chapter 1, p.1-2)
STD = {
    "math": {"abs", "acos", "asin", "atan", "atan2", "ceil", "cos", "cosh", "deg", "exp", "floor", "fmod", "frexp",
             "huge", "ldexp", "log", "log10", "max", "min", "modf", "pi", "pow", "rad", "random", "randomseed",
             "sin", "sinh", "sqrt", "tan", "tanh"},
    "string": {"byte", "char", "dump", "find", "format", "gmatch", "gsub", "len", "lower", "match", "rep",
               "reverse", "sub", "upper"},
    "table": {"concat", "insert", "maxn", "remove", "sort"},
}
BASIC = {"assert", "collectgarbage", "error", "getfenv", "getmetatable", "ipairs", "load", "loadstring", "next",
         "pairs", "pcall", "rawequal", "rawget", "rawset", "select", "setfenv", "setmetatable", "tonumber",
         "tostring", "type", "unpack", "xpcall"}


def used_api(code: str) -> set[str]:
    used = set()
    for lib in ("clipboard", "document", "timer", "toolpalette", "var", "cursor", "locale", "image", "touch"):
        used |= {"%s.%s" % (lib, n) for n in re.findall(r"\b%s\.(\w+)" % lib, code)}
    used |= {"gc:" + n for n in re.findall(r"\bgc[:.](\w+)", code)}
    used |= {"on." + n for n in re.findall(r"\bfunction on\.(\w+)", code)}
    used |= {"platform." + n for n in re.findall(r"\bplatform\.(\w+)", code)}
    used |= {"platform.window:" + n for n in re.findall(r"\bplatform\.window[:.](\w+)", code)}
    used |= {"math." + n for n in re.findall(r"\bmath\.(\w+)", code) if n not in STD["math"]}
    used |= {"string." + n for n in re.findall(r"\bstring\.(\w+)", code) if n not in STD["string"]}
    used |= {"table." + n for n in re.findall(r"\btable\.(\w+)", code) if n not in STD["table"]}
    return used


def test_every_platform_call_is_documented_for_api_level_2_0():
    code = code_only(APP_LUA.read_text("ascii"))
    used = used_api(code)
    unknown = sorted(used - set(GUIDE))
    assert not unknown, "not in the reviewed API table: %s" % unknown
    too_new = sorted(n for n in used if float(GUIDE[n][2]) > 2.0)
    assert not too_new, too_new
    # what the review saw; a new API call must be reviewed against the guide first
    assert used == set(GUIDE) - {"platform.window"} | ({"platform.window"} & used)
    # methods of objects are called with ":" and library functions with "." (guide signatures)
    assert not re.search(r"\bgc\.\w+\(", code)
    assert not re.search(r"\bplatform\.window\.\w+\(", code)
    assert not re.search(r"\b(timer|clipboard|document|toolpalette|var|math|string|table):\w+", code)


def test_argument_conventions_of_the_calls():
    """Argument order / types of every call site, as far as the source shows them."""
    src = APP_LUA.read_text("ascii")
    code = "\n".join(line.split(" --")[0] for line in src.split("\n") if not line.lstrip().startswith("--"))
    assert src.split("\n")[0] == "platform.apilevel = '2.0'"
    # fonts: family, style, size with the sizes that exist on the handheld (guide p.31)
    fonts = re.findall(r'\{\s*"(\w+)",\s*"(\w+)",\s*(\d+)\s*\}', code[code.index("local FONTS"):code.index("local U = {}")])
    assert len(fonts) >= 5
    for family, style, size in fonts:
        assert family in ("sansserif", "serif") and style in ("r", "b", "i", "bi") and int(size) in (7, 9, 10, 11, 12)
    assert re.findall(r"gc:setFont\(([^)]*)\)", code) == ["f[1], f[2], f[3]", '"sansserif", "r", 9']
    # drawString(text, x, y, "top") - always four arguments, whole pixels
    for args in re.findall(r"gc:drawString\((.*)\)", code):
        assert args.rstrip().endswith('"top"'), args
    assert 'gc:drawString(s, floor(x), floor(y), "top")' in code
    # colours: three components
    for args in re.findall(r"gc:setColorRGB\(([^)]*)\)", code):
        assert len(args.split(",")) == 3, args
    # timer period >= 0.01 s, only one period is used
    m = re.search(r"local TICK\s*=\s*([\d.]+)", code)
    assert m and float(m.group(1)) >= 0.01
    assert set(re.findall(r"timer\.start,\s*(\w+)", code)) == {"TICK"} and "timer.start(" not in code
    # tool palette is registered in the main chunk (not inside a function that paint could call)
    tail = src[src.index("-- tool palette = the menu key"):]
    assert "toolpalette.register({" in tail and tail.count("toolpalette.register") == 1
    # on.save returns a table, on.restore never touches the math server directly
    body = code_only(re.search(r"^function on\.restore\(state\)(.*?)^end", src, re.M | re.S).group(1))
    assert "MS." not in body and "math." not in body and "Q.push" not in body and "Q.start" not in body


def test_lua_51_only_no_newer_syntax_or_libraries():
    src = APP_LUA.read_text("ascii")
    code = code_only(src)
    for pattern in (r"\bgoto\b", r"::\w+::", r"\bbit32\b", r"\butf8\.", r"table\.(unpack|pack|move)", r"math\.(tointeger|type|ult)\b",
                    r"string\.(pack|unpack|packsize)", r"//", r"<<", r">>", r"[^~=<>]~[^=]", r"(?<![&])&(?![&])", r"\|",
                    r"\bpairs\s*\(", r"\bnext\s*\(", r"\bsetfenv\b", r"\bgetfenv\b", r"\bloadstring\b", r"\bload\s*\(",
                    r"\bcoroutine\.", r"\bselect\s*\(", r"\b_ENV\b", r"\brequire\b", r"\bos\.", r"\bio\.", r"\bdebug\."):
        assert not re.search(pattern, code), pattern
    # string escapes of Lua 5.2+ (\x, \z, \u{...}) do not exist in 5.1
    assert not re.search(r"\\x[0-9A-Fa-f]{2}|\\z|\\u\{", src)
    # every basic function that is called is on the guide's list (p.1)
    called = set(re.findall(r"(?<![.:\w])([a-z_][A-Za-z_0-9]*)\s*\(", code)) & (BASIC | {"print", "dofile", "loadfile", "module"})
    assert called <= {"pcall", "tostring", "tonumber", "type"}, called


def test_no_global_is_written_or_read_by_accident(script, data):
    """Runtime check: the script defines DATA and APP only and never reads an undefined global."""
    server = samples.sample_server()
    rt = new_rt(script, server)
    rt.lua.execute("""
        REVIEW_NEW, REVIEW_NIL = {}, {}
        setmetatable(_G, {
          __newindex = function(t, k, v) REVIEW_NEW[k] = true; rawset(t, k, v) end,
          __index = function(t, k) REVIEW_NIL[k] = true; return nil end,
        })
    """)
    rt.boot()
    rt.run()                                              # install + self-test
    for key in ("enter", "enter", "down", "down", "down", "enter", "enter", "enter"):
        rt.press(key)
        rt.run()
    rt.press("esc"); rt.press("esc"); rt.press("esc")
    rt.type_text("zins"); rt.press("enter"); rt.press("copy"); rt.press("paste"); rt.press("enter")
    rt.run()
    rt.press("help"); rt.press("esc")
    rt.menu(2, 3); rt.press("copy"); rt.press("esc")
    rt.save()
    assert rt.problems() == []
    new = set(rt.eval("(function() local t = {} for k in pairs(REVIEW_NEW) do t[#t + 1] = k end return t end)()") or [])
    nil_reads = set(rt.eval("(function() local t = {} for k in pairs(REVIEW_NIL) do t[#t + 1] = k end return t end)()") or [])
    assert new == {"DATA", "APP"}, new
    assert nil_reads - {"debug"} == set(), nil_reads       # "debug" is looked up by the host (lupa), not by app.lua
    assert "debug" not in code_only(APP_LUA.read_text("ascii"))


def heavy_data(n: int = 300, extra_lines: int = 60) -> dict:
    """More than full scale: n functions with long bodies, many tests."""
    data = copy.deepcopy(samples.synthetic_data(n))
    for i, d in enumerate(data["defs"]):
        if d["name"] == "ueber":
            continue
        extra = []
        for k in range(extra_lines):
            if k % 3 == 0:
                extra.append("If zza>%d Then" % k)
            elif k % 3 == 1:
                extra.append("zzs:=zzs+%d*zza^%d-approx(sqrt(%d.5))" % (k, k, i * 1000 + k))
            else:
                extra.append("EndIf")
        d["lines"] = d["lines"][:2] + extra + d["lines"][2:]
        d.pop("alt", None)
    data["tests"] = data["tests"] + [dict(t) for t in data["tests"][:200]]
    return data


def test_data_block_beyond_full_scale_respects_lua_51_limits(tmp_path):
    """300 functions with 60-line bodies and 800 tests: loads in Lua 5.1, far below every limit."""
    data = heavy_data()
    text = appdata.build_script(samples.app_source(), data)
    assert len(text) > 600000
    rt = new_rt(text, samples.synthetic_server(data))
    rt.boot()
    assert rt.errors == [] and rt.violations == []
    assert rt.eval("#DATA.defs") == 301 and rt.eval("#DATA.funcs") == 301 and rt.eval("#DATA.tests") == 800
    assert rt.eval("#DATA.defs[150].lines") == len(data["defs"][149]["lines"])
    luac = find_luac()
    if luac is None:
        return                                            # lupa already compiled it with Lua 5.1
    f = tmp_path / "heavy.lua"
    f.write_text(text, encoding="ascii")
    assert subprocess.run([luac, "-p", str(f)], capture_output=True, text=True).returncode == 0
    listing = subprocess.run([luac, "-l", "-o", os.devnull, str(f)], capture_output=True, text=True).stdout
    heads = re.findall(r"(\d+)\+? params?, (\d+) slots?, (\d+) upvalues?, (\d+) locals?, (\d+) constants?, (\d+) functions?",
                       listing)
    assert len(heads) > 200
    assert max(int(h[1]) for h in heads) < 250            # registers per function (MAXSTACK)
    assert max(int(h[2]) for h in heads) < 60             # upvalues per function (LUAI_MAXUPVALUES)
    assert max(int(h[4]) for h in heads) < 262144 // 8    # constants per function (2^18)
    main = re.search(r"^main <.*?\n(\d+)\+? params?, \d+ slots?, \d+ upvalues?, (\d+) locals?", listing, re.M)
    assert main
    # app.lua itself: only DATA and APP are written as globals
    f2 = tmp_path / "app.lua"
    f2.write_text(APP_LUA.read_text("ascii"), encoding="ascii")
    listing = subprocess.run([luac, "-l", "-o", os.devnull, str(f2)], capture_output=True, text=True).stdout
    assert set(re.findall(r"SETGLOBAL\s+\S+\s+\S+\s+; (\w+)", listing)) == {"APP"}
    locals_main = int(re.search(r"^main <.*?\n\d+\+? params?, \d+ slots?, \d+ upvalues?, (\d+) locals?", listing, re.M).group(1))
    assert locals_main < 160, "main chunk of app.lua has %d locals (limit 200 active)" % locals_main


# ----------------------------------------------------------------------------
# 2. installer logic against ref/lua_installer.md
# ----------------------------------------------------------------------------
def test_define_texts_of_the_four_variants(script, data):
    rt = new_rt(script)
    rt.boot()
    d = next(x for x in data["defs"] if x["name"] == "zinseszins")
    build = rt.lua.eval("function(i, v, form) return APP.Inst.build(DATA.defs[i], v, form) end")
    idx = [x["name"] for x in data["defs"]].index("zinseszins") + 1
    a, b, c, dd = (build(idx, v, "matrix") for v in (1, 2, 3, 4))
    sep = CR + ":"
    assert a == "Define LibPub " + d["head"] + "=Func" + sep + d["cmt"] + sep + sep.join(d["lines"]) + sep + "EndFunc"
    assert b == "Define LibPub " + d["head"] + "=Func:" + ":".join(d["lines"]) + ":EndFunc"
    assert c == "Define " + d["head"] + "=Func" + sep + sep.join(d["lines"]) + sep + "EndFunc"
    assert dd == "Define " + d["head"] + "=Func:" + ":".join(d["lines"]) + ":EndFunc"
    assert d["cmt"].startswith(CMT) and CMT in a and CMT not in b + c + dd      # a comment only where a CR ends it
    assert "\n" not in a + b + c + dd                                          # never a bare newline
    assert a.count(CR) == a.count(CR + ":")                                    # every CR is followed by ":"
    # list form uses the pre-computed alternative lines
    lst = build(idx, 1, "list")
    assert d.get("alt") and lst != a and 'Return {"' in lst and 'Return [' not in lst


def test_variant_order_delvar_and_gettype_for_every_attempt(script, data):
    """Nothing can be defined: every definition walks A, B, C, D; each attempt is DelVar, Define, getType."""
    server = samples.sample_server(accept_define=False)
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    log = [e for _, e in server.log]
    name = data["defs"][0]["name"]
    start = next(i for i, e in enumerate(log) if e.startswith("Define LibPub " + name + "("))
    seq = log[start - 1:start + 4 * 4]
    kinds = []
    for e in seq:
        if e.startswith("DelVar " + name):
            kinds.append("del")
        elif e.startswith("Define LibPub " + name) and CR in e:
            kinds.append("A")
        elif e.startswith("Define LibPub " + name):
            kinds.append("B")
        elif e.startswith("Define " + name) and CR in e:
            kinds.append("C")
        elif e.startswith("Define " + name):
            kinds.append("D")
        elif e == "getType(" + name + ")":
            kinds.append("type")
    assert [k for k in kinds if k in "ABCD"] == ["A", "B", "C", "D"], kinds
    for letter in "ABCD":
        i = kinds.index(letter)
        assert kinds[i - 1] == "del" and kinds[i + 1] == "type", (letter, kinds)
    assert rt.eval("APP.S.inst.ok") == 0 and rt.eval("#APP.S.inst.fails") == len(data["defs"])
    assert re.fullmatch(r"A\d+ B\d+ C\d+ D\d+", rt.eval("APP.S.inst.fails[1].err"))
    assert rt.problems() == [] and rt.math_contexts() <= {"timer"}


def test_return_value_of_define_is_never_trusted(script, data):
    """A Define that 'answers' but defines nothing is a failure; an error answer with a defined function is a success."""
    base = type(samples.sample_server())

    class Liar(base):
        def eval(self, expr):
            if expr.startswith("Define") and re.match(r"Define (LibPub )?kreis\(", expr):
                self.log.append(("eval", expr))
                return "Done", None                       # looks like a success, nothing is defined
            value, err = super().eval(expr)
            if expr.startswith("Define") and re.match(r"Define (LibPub )?quadgl\(", expr):
                return None, 910                          # looks like an error, but the function exists
            return value, err

    server = samples.sample_server()
    server.__class__ = Liar
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    fails = rt.eval("(function() local t = {} for i, f in ipairs(APP.S.inst.fails) do t[i] = f.name end return t end)()") or []
    assert fails == ["kreis"], fails
    assert rt.eval("APP.S.inst.ok") == len(data["defs"]) - 1
    assert "quadgl" in server.funcs and "kreis" not in server.funcs
    assert rt.problems() == [] and rt.math_contexts() <= {"timer"}


def test_start_sequence_of_figure_8_1_and_timer_rules(script):
    """main, on.construction, (on.restore), on.resize, on.activate, on.getFocus, on.paint - guide p.20."""
    server = samples.sample_server()
    rt = new_rt(script, server)
    rt.boot()
    assert rt.math_calls == [], "no math server call before the first timer tick"
    assert rt.timer_on and rt.timer_period == 0.15
    assert rt.enabled == {"copy": True, "paste": True}
    assert rt.error_handler is not None and rt.palette is not None
    rt.run()
    assert not rt.timer_on, "timer is stopped when the queue is empty"
    assert rt.math_contexts() == {"timer"} and rt.problems() == []
    assert rt.changed, "document.markChanged after installing"


# ----------------------------------------------------------------------------
# 3. findings of the review (all fixed; kept as regression tests)
# ----------------------------------------------------------------------------
# fixed finding R1: a definition that cannot be defined on the device (one of the sampled ones) causes a complete re-installation + self-test at EVERY opening of the saved document
def test_r1_failed_definition_does_not_reinstall_at_every_open(script, data):
    server = samples.sample_server()
    server.fail_names = {data["defs"][0]["name"]}
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.eval("APP.S.inst.ok") == len(data["defs"]) - 1
    state = rt.save()                                      # the user saves the document (ctrl+S)
    before = len(server.defines())
    rt2 = new_rt(script, server)
    rt2.boot(state=state)
    rt2.run()
    assert len(server.defines()) == before, "second opening defined %d functions again" % (len(server.defines()) - before)
    assert rt2.screen == "menu"
    assert rt2.eval("APP.S.inst.ok") == len(data["defs"]) - 1 and rt2.eval("APP.S.inst.present") is False
    assert not rt2.changed and rt2.math_contexts() <= {"timer"} and rt2.problems() == []
    # the check itself stays short: ueber() + at most five getType calls
    start = [e for c, a, e in rt2.math_calls]
    assert start[0] == "ueber()" and len(start) <= 8 and all(e.startswith(("ueber", "getType")) for e in start)


@pytest.mark.parametrize("name", ["ueber", "kreis", "zinseszins", "quadgl", "geomittel", "ableitung"])
def test_r1_any_single_definition_may_fail_for_good(script, data, name):
    """Whatever definition the device rejects: the saved document opens in the menu, nothing is defined again."""
    server = samples.sample_server()
    server.fail_names = {name}
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.screen == "done" and rt.eval("APP.S.inst.ok") == len(data["defs"]) - 1
    state = rt.save()
    before = len(server.defines())
    rt2 = new_rt(script, server)
    rt2.boot(state=state)
    ticks = rt2.run()
    assert rt2.screen == "menu" and ticks <= 2 and len(server.defines()) == before
    assert [f["name"] for f in rt2.to_python(rt2.lua.eval("APP.S.inst.fails")) or []] == [name]


def test_r1_reinstalls_when_an_installed_function_is_gone_or_the_version_changed(script, data):
    server = samples.sample_server()
    server.fail_names = {"geomittel"}
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    state = rt.save()
    # (a) a function that WAS installed has disappeared (DelVar in the Calculator, another document ...)
    gone = [n for n in server.funcs if n != "ueber"][0]
    for name in list(server.funcs):
        if name != "ueber":
            server.funcs.pop(name)
    rt2 = new_rt(script, server)
    rt2.boot(state=state)
    rt2.tick()
    assert rt2.screen == "install", "missing %s: the library is installed again" % gone
    rt2.run()
    assert rt2.eval("APP.S.inst.ok") == len(data["defs"]) - 1
    # (b) the saved state belongs to other data: it is not trusted
    other = dict(state, ver="0.0-other")
    rt3 = new_rt(script, server)
    rt3.boot(state=other)
    rt3.tick()
    assert rt3.screen == "install"
    # (c) nothing at all could be installed last time: try again (the next step the page recommends)
    none = samples.sample_server(accept_define=False)
    rt4 = new_rt(script, none)
    rt4.boot()
    rt4.run()
    state4 = rt4.save()
    none.accept_define = True
    rt5 = new_rt(script, none)
    rt5.boot(state=state4)
    rt5.run()
    assert rt5.screen == "done" and rt5.eval("APP.S.inst.ok") == len(data["defs"])
    # (d) the first installation was cancelled: it starts again when the document is opened
    big = samples.synthetic_data(60)
    big_script = samples.script_for(big)
    srv = samples.synthetic_server()
    rt6 = new_rt(big_script, srv)
    rt6.boot()
    for _ in range(4):
        rt6.tick()
    rt6.press("esc")
    rt6.run()
    assert rt6.eval("APP.S.inst.cancelled") is True
    rt7 = new_rt(big_script, srv)
    rt7.boot(state=rt6.save())
    rt7.tick()
    assert rt7.screen == "install"


# fixed finding R2: numeric self-tests are evaluated with math.eval first = approximate mode (guide p.35); the user's path (math.evalStr / Calculator page, document settings) is not what is verified
def test_r2_numeric_selftests_use_the_document_mode_first(script, data):
    server = samples.sample_server()
    server.install(data["defs"])
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    del server.log[:]
    rt.eval("APP.App.openTools()")
    rt.press("enter")
    rt.run()
    assert rt.eval("APP.S.test.ok") == rt.eval("APP.S.test.n")
    numeric = [t for t in data["tests"] if "v" in t]
    first_api = {}
    for api, expr in server.log:
        for t in numeric:
            call = t.get("c") or t.get("e")
            if expr.startswith(call) and call not in first_api:
                first_api[call] = api
    assert first_api and set(first_api.values()) == {"evalStr"}, first_api


# fixed finding R3: the dead-timer watchdog measures from the START of the last tick; one slow tick (>= 3 s) plus a few queued key presses moves math-server work into key events although the timer works
def test_r3_slow_tick_is_not_mistaken_for_a_dead_timer(script):
    server = samples.sample_server()
    server.cost_ms = 1200                                  # a slow handheld: 1.2 s per math-server call
    rt = new_rt(script, server)
    rt.boot()
    rt.tick()
    rt.tick()                                              # the tick itself took several seconds
    for _ in range(8):                                     # key presses that were queued meanwhile
        rt.press("down")
    assert rt.math_contexts() == {"timer"}, rt.math_contexts()


# fixed finding R4: key/paint events restart the running timer (every 4th event); the guide says a running timer 'is reset to the new period', so fast events (key repeat) postpone the ticks
def test_r4_events_do_not_restart_a_timer_that_just_ticked(script):
    rt = new_rt(script)
    rt.boot()
    rt.tick()                                              # the timer demonstrably works
    assert rt.screen == "install"
    starts = rt.timer_starts
    for _ in range(8):
        rt.press("down")
    assert rt.timer_starts == starts, "timer.start was called %d times within the same tick period" % (rt.timer_starts - starts)


# fixed finding R5: LibPub is assumed from the variant letter and never verified (the fix: verify with getVarInfo); the report cannot tell whether the functions really are library objects
def test_r5_report_verifies_libpub_with_getvarinfo(script):
    server = samples.sample_server()
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert any("getVarInfo" in e for _, e in server.log)
    assert [(c, a) for c, a, e in rt.math_calls if e == "getVarInfo()"] == [("timer", "evalStr")], "one call, in on.timer"
    assert rt.eval("APP.S.inst.lib") == {"pub": 6, "of": 6}
    assert "LibPub: 6 von 6" in rt.eval("APP.Rep.text()").split("\n")
    assert any("LibPub 6/6" in t for t in rt.texts()), "the finished page shows it"
    assert rt.save()["inst"]["lib"] == {"pub": 6, "of": 6}


@pytest.mark.parametrize("behaviour, line, warned", [
    ({"libpub_works": False}, "LibPub: 0 von 6", True),            # Define LibPub accepted, but not public
    ({"varinfo": "quoted"}, "LibPub: 6 von 6", False),             # names as strings
    ({"varinfo": "values"}, "LibPub: 6 von 6", False),             # first column not readable: FUNC rows counted
    ({"varinfo": 910}, "LibPub: nicht pr\u00fcfbar (Fehler 910)", False),
    ({"varinfo": "none"}, "LibPub: nicht pr\u00fcfbar (NONE)", False),
    ({"accept_libpub": False}, "LibPub: 0 von 6", False),          # variant C: the 'ohne LibPub' warning says it
])
def test_r5_libpub_is_verified_not_assumed(script, behaviour, line, warned):
    server = samples.sample_server(**behaviour)
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6 and rt.eval("APP.S.test.ok") == rt.eval("APP.S.test.n")
    report = rt.eval("APP.Rep.text()").split("\n")
    assert line in report, report
    assert any(l.startswith("Achtung: nicht alle Funktionen sind als Bibliothek (LibPub) sichtbar.") for l in report) == warned
    assert ("Achtung: ohne LibPub nur in diesem Dokument nutzbar." in report) == ("accept_libpub" in behaviour)
    assert rt.problems() == [] and rt.math_contexts() <= {"timer"}
    # known not to be a library: the finished page and the help page say so (no false promise of mathe\name)
    off = warned or "accept_libpub" in behaviour
    note = "Hinweis: Auf diesem Ger\u00e4t sind die Funktionen nur in diesem Dokument nutzbar (kein LibPub)."
    assert rt.screen == "done" and (note in " ".join(rt.texts())) == off
    rt.press("esc")
    rt.press("help")
    seen = []
    for _ in range(70):
        seen += [t for t in rt.texts() if t not in seen]
        rt.press("down")
    assert (note in " ".join(x.strip() for x in seen)) == off
    rt.press("esc")
    # the result survives save / restore
    rt2 = new_rt(script, server)
    rt2.boot(state=rt.save())
    rt2.run()
    assert rt2.screen == "menu" and line in rt2.eval("APP.Rep.text()").split("\n")


def test_r5_selftest_checks_libpub_when_no_installation_ran(script, data):
    server = samples.sample_server()
    server.install(data["defs"])
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.screen == "menu" and rt.eval("APP.S.inst.lib") is None
    rt.menu(2, 1)
    rt.run()
    assert "LibPub: 6 von 6" in rt.eval("APP.Rep.text()").split("\n")
    assert rt.math_contexts() <= {"timer"}


# fixed finding R6: after re-opening a saved document with failed definitions the status says 'Installiert: n von n' although the saved report lists failures
def test_r6_status_after_reopen_keeps_the_failed_count(script, data):
    server = samples.sample_server()
    names = [d["name"] for d in data["defs"]]
    n = len(names)
    sampled = {1, n, (n + 1) // 2, (n + 3) // 4, (3 * n + 1) // 4}
    unsampled = [i for i in range(1, n + 1) if i not in sampled]
    assert unsampled, "sample set too small for this test"
    server.fail_names = {names[unsampled[0] - 1]}
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.eval("APP.S.inst.ok") == n - 1
    state = rt.save()
    rt2 = new_rt(script, server)
    rt2.boot(state=state)
    rt2.run()
    assert rt2.screen == "menu"
    assert rt2.eval("#APP.S.inst.fails") == 1
    assert rt2.eval("APP.S.inst.ok") == n - 1, "status claims %s of %s" % (rt2.eval("APP.S.inst.ok"), n)
    rt2.eval("APP.App.openTools()")
    rt2.paint()
    assert "Installiert: %d von %d Funktionen" % (n - 1, n) in rt2.texts()
    assert rt2.last_frame.color_of("Installiert:") == (190, 0, 0)
    assert "1 Funktion fehlt - siehe Bericht" in rt2.texts()
    assert "%d von %d Funktionen installiert" % (n - 1, n) in rt2.eval("APP.Rep.text()")
    # a state that arrives after the start (on.restore in the running app) is applied the same way
    server2 = samples.sample_server()
    server2.install(data["defs"])
    rt3 = new_rt(script, server2)
    rt3.boot()
    rt3.run()
    assert rt3.eval("APP.S.inst.ok") == n
    rt3.call("restore", rt3._to_lua(state))
    assert rt3.eval("APP.S.inst.ok") == n - 1 and rt3.eval("#APP.S.inst.fails") == 1


def test_r6_more_than_40_failed_definitions_are_all_remembered():
    data = samples.synthetic_data(120)
    script = samples.script_for(data)
    server = samples.synthetic_server()
    server.fail_names = {"fn%03d" % i for i in range(1, 120, 2)}          # 60 definitions fail
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 61
    state = rt.save()
    assert len(state["inst"]["fails"]) == 40 and len(state["inst"]["more"]) == 20 and state["inst"]["nfails"] == 60
    report = rt.eval("APP.Rep.text()")
    assert all(name in report for name in server.fail_names), "every failed definition is named"
    before = len(server.defines())
    rt2 = new_rt(script, server)
    rt2.boot(state=state)
    rt2.run()
    assert rt2.screen == "menu" and len(server.defines()) == before
    assert rt2.eval("APP.S.inst.ok") == 61 and rt2.eval("#APP.S.inst.fails") == 60


# fixed finding R7: text from the clipboard is not checked with U.valid; a broken UTF-8 sequence reaches gc:drawString / gc:getStringWidth and math.evalStr
def test_r7_pasted_text_is_valid_utf8(script, data):
    server = samples.sample_server()
    server.install(data["defs"])
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    rt.type_text("zins")
    rt.press("enter")
    assert rt.screen == "form"
    rt.press("clear")
    rt.lua.execute('clipboard.getText = function() return "12\\195" end')
    rt.press("paste")
    assert rt.lua.eval("APP.U.valid(APP.fieldText(APP.S.form.fields[APP.S.form.focus]))")
    text = lambda: rt.lua.eval("APP.fieldText(APP.S.form.fields[APP.S.form.focus])")   # noqa: E731
    assert text() == "12", "the broken byte is dropped, the rest is kept"
    # typed input (on.charIn) is filtered the same way: form field and search filter
    char = rt.lua.eval("function(s) on.charIn(s) end")
    char(b"\xff3\xc3")
    char(b"\xe2\x88")                                     # two thirds of a minus sign
    char("\u2212".encode("utf-8"))                         # a complete one
    assert rt.lua.eval("APP.U.valid(APP.fieldText(APP.S.form.fields[APP.S.form.focus]))")
    assert text() == "123\u2212"
    rt.eval("APP.App.goMenu()")
    char(b"\xc3")                                          # nothing typeable: no search is opened
    assert rt.screen == "menu"
    char(b"k\xc3")
    char(b"\xa4r\xff")
    assert rt.screen == "list" and rt.eval("APP.S.list.filter") == "kr"
    assert rt.lua.eval("APP.U.valid(APP.S.list.filter)")
    rt.paint()
    for t in rt.texts():
        assert "\ufffd" not in t
    assert rt.errors == [] and rt.violations == []


def test_r8_reinstall_needs_a_confirmation(script, data):
    server = samples.sample_server()
    server.install(data["defs"])
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    rt.eval("APP.App.openTools()")
    rt.paint()
    rt.press("down")
    rt.press("enter")
    assert rt.screen == "confirm" and server.defines() == [] and not rt.timer_on
    rt.press("esc")
    assert rt.screen == "tools"
    rt.menu(2, 2)                                           # tool palette
    assert rt.screen == "confirm" and server.defines() == []
    rt.press("enter")
    assert rt.screen == "install"
    rt.run()
    assert len([d for d in server.defines() if "zzmprobe" not in d]) == len(data["defs"])


def test_r9_preferred_variant_changes_when_another_one_keeps_working():
    """The probe passes with variant A, but the real definitions only work as B (their help line is rejected)."""
    data = samples.synthetic_data(30)
    script = samples.script_for(data)

    class Picky(FakeMathServer):
        def _define(self, text):
            if CMT in text and "zzmprobe" not in text:
                raise CalcErr(910)
            return super()._define(text)

    server = Picky()
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    inst = rt.eval("APP.S.inst")
    assert inst["ok"] == 31 and inst["variant"] == 2, "B became the preferred variant"
    sent = [d for d in server.defines() if "zzmprobe" not in d]
    with_a = [d for d in sent if CR in d]
    assert len(with_a) == 3, "A is tried for the first three definitions only, not for all %d" % len(with_a)
    assert len(sent) == 31 + 3
    assert any(l.startswith("Variante B (LibPub, einzeilig)") for l in rt.eval("APP.Rep.text()").split("\n"))
    assert rt.eval("APP.S.test.ok") == rt.eval("APP.S.test.n")
    assert rt.problems() == []


def test_r9_one_odd_definition_does_not_change_the_variant(script, data):
    class OneOdd(type(samples.sample_server())):
        def _define(self, text):
            if CMT in text and "kreis(" in text:
                raise CalcErr(910)
            return super()._define(text)

    server = samples.sample_server()
    server.__class__ = OneOdd
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6 and rt.eval("APP.S.inst.variant") == 1
    assert "Variante A (LibPub, mehrzeilig mit Hilfetext), B: 1" in rt.eval("APP.Rep.text()").split("\n")


def test_r10_ascii_ui_switch(script, data):
    """ASCII_UI = true: no typographic character in the app's own texts; false: the Unicode ones."""
    src = APP_LUA.read_text("ascii")
    assert src.count("local ASCII_UI = true") == 1
    server = samples.sample_server()
    rt = new_rt(script, server)
    rt.boot()
    rt.run()
    typographic = "\u2013\u2014\u2026\u2248\u25ba\u25c4\u25b2\u25bc"
    texts = [str(v) for v in rt.eval("APP.TXT").values()] + [str(v) for v in rt.eval("APP.ERR").values()]
    seen = set(rt.texts())
    rt.press("enter")
    for keys in ([], ["down"] * 4 + ["enter"], ["enter"], ["enter"]):
        for k in keys:
            rt.press(k)
        rt.run()
        seen.update(rt.texts())
    rt.press("help")
    for _ in range(60):
        seen.update(rt.texts())
        rt.press("down")
    for t in texts + sorted(seen):
        assert not any(ch in t for ch in typographic + "\u00b7") or "K0\u00b7(1+i)" in t, t
    # the report carries the test line that tells whether the handheld font has the characters
    assert rt.eval("APP.Rep.text()").split("\n")[-1] == "Zeichentest: \u2013 \u2026 \u00b7 \u2248 (4 Zeichen, K\u00e4stchen = fehlt)"
    # the switch flipped: typographic characters, same behaviour
    uni = appdata.build_script(samples.app_source(), data, ascii_ui=False)      # what --unicode-ui builds
    assert uni == samples.script_for(data).replace("local ASCII_UI = true", "local ASCII_UI = false")
    with pytest.raises(ValueError):
        appdata.unicode_ui("platform.apilevel = '2.0'\n--@@DATA@@\n")
    rt2 = new_rt(uni, samples.sample_server())
    rt2.boot()
    rt2.run()
    assert rt2.texts()[0] == "MATHE \u2013 fertig eingerichtet"
    rt2.press("enter")
    assert rt2.texts()[1] == "MATHE \u2013 Hauptmen\u00fc"
    assert "enter = \u00f6ffnen \u00b7 Buchstaben tippen = Suche" in rt2.texts()
    rt2.type_text("kreis")
    rt2.press("enter")
    rt2.press("enter")
    assert "Rechne \u2026" in rt2.texts()
    rt2.run()
    assert "\u2248 78.53981634" in rt2.texts()
    assert "Zeichentest" not in rt2.eval("APP.Rep.text()")
    assert rt2.problems() == []
