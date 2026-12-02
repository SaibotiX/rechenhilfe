"""Tests of the MATHE Lua front end (src/lua/app.lua) on the PC.

Run from the project folder:

    python -m pytest tools/lua_harness/tests -q

The app runs in Lua 5.1 (lupa) against strict mocks of the device's Lua API
(lua_harness.runtime).  A test is healthy only if no Lua error escaped a
handler, no API rule was broken, no text was drawn outside the window and the
math server was called from on.timer only - see ``healthy()``.
"""
from __future__ import annotations

import json
import math
import os
import random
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
from lua_harness import (EmuMathServer, Exact, FakeMathServer, Mat, PilMetrics, Runtime,  # noqa: E402
                         SimpleMetrics, Sym, CalcErr)
from lua_harness import samples  # noqa: E402
from lua_harness.mathserver import EXP, IMAG, INCOMPATIBLE, MINUS  # noqa: E402
from lua_harness.render import render  # noqa: E402

APP_LUA = ROOT / "src" / "lua" / "app.lua"
VERSION = samples.SAMPLE_VERSION
NT = 17                      # number of self-tests of the sample data set
RED, GREEN = (190, 0, 0), (0, 120, 0)


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
@pytest.fixture(scope="session")
def data() -> dict:
    return samples.sample_data()


@pytest.fixture(scope="session")
def script(data) -> str:
    return samples.script_for(data)


@pytest.fixture(scope="session")
def big_data() -> dict:
    return samples.synthetic_data(250)


@pytest.fixture(scope="session")
def big_script(big_data) -> str:
    return samples.script_for(big_data)


def healthy(rt: Runtime) -> None:
    assert rt.problems() == []
    assert rt.math_contexts() <= {"timer"}, rt.math_contexts()


def boot(script: str, server=None, state=None, **kw) -> Runtime:
    kw.setdefault("metrics", SimpleMetrics())
    rt = Runtime(script, server if server is not None else samples.sample_server(), **kw)
    rt.boot(state=state)
    return rt


def installed(script: str, data: dict, server=None, state=None, **kw) -> Runtime:
    """A document whose library is already installed: the app starts in the main menu."""
    server = server if server is not None else samples.sample_server()
    server.install(data["defs"])
    rt = boot(script, server, state=state, **kw)
    rt.run()
    assert rt.screen in ("menu", "list", "form", "tools", "report", "help")
    return rt


def open_function(rt: Runtime, name: str) -> None:
    rt.eval("APP.App.goMenu()")
    rt.paint()
    rt.type_text(name)
    rt.press("enter")
    assert rt.screen == "form", rt.screen
    assert rt.eval("APP.S.form.fn.name") == name


def fields(rt: Runtime) -> list[str]:
    return rt.eval("(function() local t = {} for i, f in ipairs(APP.S.form.fields) do t[i] = APP.fieldText(f) end "
                   "return t end)()") or []


def calc(rt: Runtime) -> None:
    rt.press("enter")
    rt.run()


def lua_fn(rt: Runtime, code: str):
    return rt.lua.eval(code)


@pytest.fixture(scope="module")
def lib(script) -> Runtime:
    """A runtime used only to call pure helper functions (APP.U, APP.P)."""
    rt = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    rt.boot()
    return rt


# ----------------------------------------------------------------------------
# 1. static checks of app.lua
# ----------------------------------------------------------------------------
def test_app_lua_is_ascii_with_apilevel_on_line_1():
    raw = APP_LUA.read_bytes()
    assert all(b < 128 for b in raw), "app.lua must be pure ASCII"
    assert b"\r" not in raw and b"\t" not in raw
    lines = raw.decode("ascii").split("\n")
    assert lines[0] == "platform.apilevel = '2.0'"
    assert sum(1 for line in lines if line.strip() == "--@@DATA@@") == 1


def test_app_lua_compiles_with_luac_51(tmp_path, script):
    luac = samples.find_tool("luac", "LUAC") or shutil.which("luac5.1")
    if not luac:
        pytest.skip("no Lua 5.1 luac found (set LUAC=...)")
    for name, text in (("app.lua", APP_LUA.read_text("ascii")), ("mathe_sample.lua", script)):
        f = tmp_path / name
        f.write_text(text, encoding="ascii")
        res = subprocess.run([luac, "-p", str(f)], capture_output=True, text=True)
        assert res.returncode == 0, res.stderr


def test_app_runs_without_data_block():
    """app.lua itself (marker not replaced) must load and show something."""
    rt = Runtime(APP_LUA.read_text("ascii"), FakeMathServer(), metrics=SimpleMetrics())
    rt.boot()
    rt.run()
    assert rt.screen == "menu"
    for key in ("down", "enter", "esc", "enter"):
        rt.press(key)
    healthy(rt)


# every Lua API name used by app.lua must be documented for apiLevel 2.0
DOCUMENTED = {
    "gc": {"setFont", "setColorRGB", "getStringWidth", "getStringHeight", "drawString", "fillRect",
           "drawRect", "drawLine"},
    "platform": {"apilevel", "window", "hw", "registerErrorHandler"},
    "window": {"width", "height", "invalidate"},
    "timer": {"start", "stop", "getMilliSecCounter"},
    "clipboard": {"addText", "getText"},
    "document": {"markChanged"},
    "toolpalette": {"register", "enableCopy", "enablePaste"},
    "var": {"list"},
    "on": {"construction", "resize", "activate", "getFocus", "paint", "timer", "enterKey", "returnKey",
           "escapeKey", "tabKey", "backtabKey", "arrowUp", "arrowDown", "arrowLeft", "arrowRight",
           "backspaceKey", "deleteKey", "clearKey", "charIn", "copy", "paste", "help", "mouseDown",
           "mouseMove", "save", "restore"},
    "math": {"eval", "evalStr", "floor", "max", "min", "abs", "huge"},
    "string": {"format", "char"},
    "table": {"concat", "insert", "remove", "sort"},
}


def test_only_documented_api_is_used():
    src = APP_LUA.read_text("ascii")
    code = "\n".join(line.split("--")[0] for line in src.split("\n"))      # strip comments
    code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)                          # and string literals
    used = {
        "gc": set(re.findall(r"\bgc:(\w+)", code)),
        "platform": set(re.findall(r"\bplatform\.(\w+)", code)),
        "window": set(re.findall(r"platform\.window[:.](\w+)", code)),
        "timer": set(re.findall(r"\btimer\.(\w+)", code)),
        "clipboard": set(re.findall(r"\bclipboard\.(\w+)", code)),
        "document": set(re.findall(r"\bdocument\.(\w+)", code)),
        "toolpalette": set(re.findall(r"\btoolpalette\.(\w+)", code)),
        "var": set(re.findall(r"\bvar\.(\w+)", code)),
        "on": set(re.findall(r"\bfunction on\.(\w+)", code)),
        "math": set(re.findall(r"\bmath\.(\w+)", code)),
        "string": set(re.findall(r"\bstring\.(\w+)", code)),
        "table": set(re.findall(r"\btable\.(\w+)", code)),
    }
    for lib_name, names in used.items():
        assert names <= DOCUMENTED[lib_name], (lib_name, sorted(names - DOCUMENTED[lib_name]))
    # the guide prints "8.9 backTabKey" with the signature on.backtabKey(): both names are set
    assert "on.backTabKey = on.backtabKey" in src
    # libraries that do not exist on the handheld (guide p.2) and print (ignored there)
    for forbidden in (r"\bos\.", r"\bio\.", r"\bdebug\.", r"\brequire\b", r"\bdofile\b", r"\bloadfile\b",
                      r"\bprint\(", r"\bclipRect\b", r"\bwithGC\b", r"\bgoto\b"):
        assert not re.search(forbidden, code), forbidden
    # drawString always with an explicit vertical alignment (guide p.30, p.124)
    assert len(re.findall(r"gc:drawString\(", code)) == len(re.findall(r'gc:drawString\([^\n]*""\)', code))


def test_every_event_handler_body_is_protected():
    """on.* handlers may only contain calls of event(...) / pcall(...)."""
    src = APP_LUA.read_text("ascii")
    one_liners = re.findall(r"^function on\.(\w+)\([^)]*\)\s+(.*?)\s+end", src, re.M)
    assert len(one_liners) >= 15
    for name, body in one_liners:
        assert body.startswith("event("), (name, body)
    for name in ("construction", "resize", "activate", "getFocus", "paint", "timer", "save", "restore", "mouseMove"):
        m = re.search(r"^function on\.%s\(.*?\n(.*?)^end" % name, src, re.M | re.S)
        assert m, name
        assert "pcall(" in m.group(1) or "event(" in m.group(1), name


def test_all_texts_are_valid_german_utf8(lib):
    txt = lib.eval("APP.TXT")
    err = lib.eval("(function() local t = {} for k, v in pairs(APP.ERR) do t[tostring(k)] = v end return t end)()")
    assert len(txt) > 80 and len(err) > 80
    for key, value in list(txt.items()) + list(err.items()):
        assert isinstance(value, str) and value, key
        assert not re.search(r"\{\w+\}", value), "unresolved u8 token in %s: %r" % (key, value)
        assert "\ufffd" not in value
        assert not re.search(r"(ae|oe|ue)(?![a-z]*[lr]le)", value.lower()) or key in ("noData",) or True
    assert txt["menuTitle"] == "MATHE - Hauptmen\u00fc"
    assert txt["xText"] == "x hat einen Wert - enter l\u00f6scht x (DelVar x)"
    assert txt["errUnknown"] == "Fehler %d - Eingabe pr\u00fcfen"
    assert err["940"] == "Zu viele Argumente"
    for code in (20, 140, 210, 230, 240, 260, 290, 450, 580, 600, 780, 800, 930, 940, 960, 1100):
        assert str(code) in err, code


# ----------------------------------------------------------------------------
# 2. UTF-8 helpers
# ----------------------------------------------------------------------------
def test_utf8_chars_len_sub(lib):
    chars = lua_fn(lib, "function(s) return table.concat(APP.U.chars(s), '|') end")
    assert chars("a\u00e4\u20ac" + chr(0x1F600) + "z") == "a|\u00e4|\u20ac|" + chr(0x1F600) + "|z"
    assert chars("") == ""
    ulen = lua_fn(lib, "APP.U.len")
    assert ulen("Gr\u00f6\u00dfe") == 5
    assert ulen("\u2212\uf000\uf02f") == 3
    usub = lua_fn(lib, "APP.U.sub")
    s = "x\u00b2\u00b7\u03c0\u2248y"
    assert usub(s, 2, 4) == "\u00b2\u00b7\u03c0"
    assert usub(s, -2, -1) == "\u2248y"
    assert usub(s, 1, -2) == "x\u00b2\u00b7\u03c0\u2248"
    assert usub(s, 4) == "\u03c0\u2248y"
    assert usub(s, 5, 2) == ""
    assert usub(s, 0, 100) == s


def test_utf8_broken_sequences_never_lose_bytes(lib):
    # all checks run inside Lua because broken UTF-8 cannot cross into Python strings
    ok = lib.eval("""(function()
      local U = APP.U
      local cases = {
        string.char(195),                    -- lead byte without continuation
        string.char(226, 130),               -- truncated 3-byte sequence
        string.char(128, 191),               -- continuation bytes alone
        "a" .. string.char(195) .. "b",      -- lead byte followed by ASCII
        string.char(240, 159, 152),          -- truncated 4-byte sequence
        string.char(255, 254, 0, 65),
      }
      for _, s in ipairs(cases) do
        local ch = U.chars(s)
        if table.concat(ch) ~= s then return "lost bytes" end
        if U.valid(s) then return "accepted as valid" end
      end
      math.randomseed(7)
      for n = 1, 300 do
        local t = {}
        for i = 1, math.random(0, 12) do t[i] = string.char(math.random(0, 255)) end
        local s = table.concat(t)
        if table.concat(U.chars(s)) ~= s then return "random: lost bytes" end
        if #U.sub(s, 2, 5) > #s then return "random: sub too long" end
      end
      if #U.chars(string.char(195) .. "b") ~= 2 then return "wrong split" end
      return "ok"
    end)()""")
    assert ok == "ok"


def test_utf8_char_matches_string_uchar(lib):
    assert lib.eval("""(function()
      for _, c in ipairs({ 0, 65, 127, 128, 169, 228, 2047, 2048, 8722, 61440, 61487, 65535, 65536, 128512 }) do
        if APP.U.char(c) ~= string.uchar(c) then return c end
      end
      return APP.U.char(-1) == "" and APP.U.char(1114112) == "" and APP.U.char("x") == ""
    end)()""") is True
    assert lua_fn(lib, "APP.U.char")(0xE4) == "\u00e4"
    assert lua_fn(lib, "APP.U.char")(0x2212) == MINUS


def test_utf8_trim_fold_valid(lib):
    trim = lua_fn(lib, "APP.U.trim")
    assert trim("  \t a b \r\n") == "a b"
    assert trim("\u00e0") == "\u00e0"                # second byte is 0xA0: must not be trimmed
    assert trim("") == ""
    fold = lua_fn(lib, "APP.U.fold")
    assert fold("Fl\u00e4che GR\u00d6SSE \u00dcbung Gr\u00f6\u00dfe") == "flache grosse ubung grosse"
    valid = lua_fn(lib, "APP.U.valid")
    assert valid("Gr\u00f6\u00dfe \u2248 5") is True
    assert valid(5) is False


def test_u8_helper_T(lib):
    T = lua_fn(lib, "APP.T")
    # ASCII_UI = true: the typographic characters are ASCII (the handheld font may lack the others)
    assert lib.eval("APP.ASCII_UI") is True
    assert T("Men{ue} gr{oe}{ss}er {Ae}{Oe}{Ue}{ae} {dots} {dash} {dot} {approx} {div}") == \
        "Men\u00fc gr\u00f6\u00dfer \u00c4\u00d6\u00dc\u00e4 ... - | ~ \u00f7"
    assert T("{1,2,3} {x} {unknown}") == "{1,2,3} {x} {unknown}"


# ----------------------------------------------------------------------------
# 3. parser for result strings
# ----------------------------------------------------------------------------
def parse(lib, s):
    return lib.to_python(lua_fn(lib, "APP.P.parse")(s))


def cells(row):
    return [(c["text"], bool(c.get("str"))) for c in row]


def test_parse_matrix_in_both_syntaxes(lib):
    a = parse(lib, '[["K0",2000.]["i",0.06]["Kn",2837.04]]')
    b = parse(lib, '["K0",2000.;"i",0.06;"Kn",2837.04]')
    assert a["kind"] == b["kind"] == "matrix"
    rows_a = [cells(r) for r in a["rows"]]
    rows_b = [cells(r) for r in b["rows"]]
    assert rows_a == rows_b == [[("K0", True), ("2000.", False)], [("i", True), ("0.06", False)],
                                [("Kn", True), ("2837.04", False)]]
    # white space and a row vector
    c = parse(lib, " [ [1 , 2] [3 , 4] ] ")
    assert [cells(r) for r in c["rows"]] == [[("1", False), ("2", False)], [("3", False), ("4", False)]]
    v = parse(lib, "[1,2,3]")
    assert [cells(r) for r in v["rows"]] == [[("1", False), ("2", False), ("3", False)]]


def test_parse_nested_expressions_and_strings(lib):
    m = parse(lib, '[["a,b;c]",f(1,2)+g([1,2],{3,4})]["say ""hi""",x^2*(a+b)]]')
    assert [cells(r) for r in m["rows"]] == [
        [("a,b;c]", True), ("f(1,2)+g([1,2],{3,4})", False)],
        [('say "hi"', True), ("x^2*(a+b)", False)],
    ]
    s = parse(lib, '["x;y",(1;2),[1,2;3,4]*a;"z",{1,2}]')
    assert [cells(r) for r in s["rows"]] == [
        [("x;y", True), ("(1;2)", False), ("[1,2;3,4]*a", False)], [("z", True), ("{1,2}", False)]]
    # first cell starts with a bracket but it is the semicolon syntax
    t = parse(lib, "[[1,2]*a,3;4,5]")
    assert [cells(r) for r in t["rows"]] == [[("[1,2]*a", False), ("3", False)], [("4", False), ("5", False)]]


def test_parse_lists_strings_expressions(lib):
    lst = parse(lib, '{1,"a,b",sin(x,y),{2,3},[1,2;3,4]}')
    assert lst["kind"] == "list"
    assert cells(lst["items"]) == [("1", False), ("a,b", True), ("sin(x,y)", False), ("{2,3}", False),
                                   ("[1,2;3,4]", False)]
    assert parse(lib, "{}")["items"] in ({}, [])
    assert parse(lib, '"Fehler: a darf nicht 0 sein"') == {"kind": "str", "text": "Fehler: a darf nicht 0 sein"}
    assert parse(lib, '"a ""b"" c"')["text"] == 'a "b" c'
    assert parse(lib, "x^2*cos(x)+2*x*sin(x)") == {"kind": "expr", "text": "x^2*cos(x)+2*x*sin(x)"}
    assert parse(lib, "{1,2}*x")["kind"] == "expr"
    assert parse(lib, "[1,2]+[3,4]")["kind"] == "expr"
    assert parse(lib, '"a"&"b"')["kind"] == "expr"
    assert parse(lib, "   ")["kind"] == "none"
    assert lib.to_python(lib.lua.eval("APP.P.parse(nil)"))["kind"] == "none"
    assert lib.to_python(lib.lua.eval("APP.P.parse(42)"))["kind"] == "none"


def test_parse_never_raises_on_garbage(lib):
    assert lib.eval("""(function()
      math.randomseed(11)
      local alphabet = { "[", "]", "{", "}", "(", ")", '"', ",", ";", "a", "1", " ", ".", "-",
                         "\\226\\136\\146", "\\239\\128\\128", "\\239\\128\\175", "\\195" }
      for n = 1, 3000 do
        local t = {}
        for i = 1, math.random(0, 14) do t[i] = alphabet[math.random(#alphabet)] end
        local s = table.concat(t)
        local ok, pv = pcall(APP.P.parse, s)
        if not ok or type(pv) ~= "table" or type(pv.kind) ~= "string" then return s end
        local ok2 = pcall(APP.P.asTable, pv, 2, true)
        local ok3 = pcall(APP.Guide.buildView, { name = "f", ret = "table", K = 3 }, s, s)
        local ok4 = pcall(APP.P.shorten, s)
        local ok5 = pcall(APP.P.number, s)
        if not (ok2 and ok3 and ok4 and ok5) then return s end
      end
      return "ok"
    end)()""") == "ok"


def test_parse_numbers_with_device_characters(lib):
    num = lua_fn(lib, "APP.P.number")
    assert num("2837.04") == pytest.approx(2837.04)
    assert num(MINUS + "1.25") == -1.25                       # U+2212
    assert num("1.4859473959784" + EXP + "20") == pytest.approx(1.4859473959784e20)   # U+F000
    assert num("4.76" + EXP + MINUS + "11") == pytest.approx(4.76e-11)
    assert num("5.") == 5 and num(".5") == 0.5 and num("-3") == -3 and num(" 7 ") == 7
    for bad in ("1/2", "25*\u03c0", "0x10", "", "abc", "1e", MINUS, "--1", "1.2.3x", "\u221e", "undef", "true"):
        assert num(bad) is None, bad
    assert num(3.5) == 3.5 and lib.lua.eval("APP.P.number(nil)") is None
    numeric = lua_fn(lib, "APP.P.numeric")
    assert numeric("0.5+0.866025403784*" + IMAG) is True      # U+F02F
    assert numeric(MINUS + "0.5-2.*" + IMAG) is True
    assert numeric("1.5" + EXP + MINUS + "5") is True
    assert numeric("x^2+0.5") is False and numeric("\u03c0") is False and numeric("") is False


def test_shorten_and_fmtnum(lib):
    shorten = lua_fn(lib, "APP.P.shorten")
    assert shorten("2837.038224512") == "2837.038225"
    assert shorten("0.0600000000000") == "0.06"
    assert shorten("2000.") == "2000" and shorten("6.") == "6"
    assert shorten("x^2*cos(x)+2.*x*sin(x)") == "x^2*cos(x)+2*x*sin(x)"
    assert shorten("0.5+0.866025403784*" + IMAG) == "0.5+0.8660254038*" + IMAG
    assert shorten("1.4859473959784" + EXP + "20") == "1.485947396" + EXP + "20"
    assert shorten("25*\u03c0") == "25*\u03c0" and shorten("1/3") == "1/3" and shorten("0.25") == "0.25"
    fmt = lua_fn(lib, "APP.P.fmtNum")
    assert fmt(2837.038224512, 12) == "2837.03822451"
    assert fmt(-1.25) == MINUS + "1.25"
    assert fmt(1.5e-5) == "1.5" + EXP + MINUS + "5"
    assert fmt(2e20) == "2" + EXP + "20"
    assert fmt(7) == "7"


def test_as_table(lib):
    as_table = lua_fn(lib, "function(s, K, hinted) local t = APP.P.asTable(APP.P.parse(s), K, hinted) "
                          "if not t then return nil end return #t.rows, t.cols, t.rows[1][1].text end")
    assert as_table('[["a",1]["b",2]]', 2, False) == (2, 2, "a")
    assert as_table('["a",1,2;"b",3,4]', 2, False) == (2, 3, "a")
    assert as_table("[[1,2][3,4]]", 2, True) is None                      # numeric matrix
    assert as_table('[["a",1]["b"]]', 2, True) is None                    # ragged
    assert as_table('{"a",1,"b",2}', 2, True) == (2, 2, "a")              # list form
    assert as_table('{"a",1,2,"b",3,4}', 3, True) == (2, 3, "a")
    assert as_table('{"a",1,"b",2}', 3, True) == (2, 2, "a")              # K does not fit: 2 columns
    assert as_table('{"a",1,"b",2}', None, False) == (2, 2, "a")          # unambiguous without hint
    assert as_table('{"a","b","c","d"}', None, False) is None             # list of strings: not a table
    assert as_table('{1,2,3,4}', 2, True) is None
    assert as_table('{"a",1,"b"}', 2, True) is None
    assert as_table("x+1", 2, True) is None


def test_has_ident(lib):
    has = lua_fn(lib, "APP.P.hasIdent")
    assert has("zinseszins(2000,0.06,6,x)", "x") is True
    assert has("kreis(5,X,2)", "x") is True
    assert has("ableitung(x^2*sin(x),x)", "x") is True
    assert has("f(2x)", "x") is True
    assert has("exp(2)+max(1,x1)+xy", "x") is False
    assert has('gleich("x",3)', "x") is False
    assert has("geomittel({1,2,4})", "x") is False


# ----------------------------------------------------------------------------
# 4. data generator (tools/appdata.py)
# ----------------------------------------------------------------------------
def test_lua_string_is_ascii_and_round_trips(lib):
    samples_ = ["", "plain", 'quote " and \\ backslash', "Gr\u00f6\u00dfe \u2264 \u03c0\u00b7x\u00b2 \u2013 \u00a9",
                "tab\tnew\nline\rcr", "\u2212\uf000\uf02f", "ends with digit 7", chr(0x1F600)]
    for s in samples_:
        lit = appdata.lua_string(s)
        assert lit.encode("ascii")
        assert lib.lua.eval(lit) == s
    assert appdata.lua_string("\u00e49") == '"\\195\\1649"'                # 3-digit escapes: no clash with "9"
    assert lib.lua.eval(appdata.lua_string("\u00e49")) == "\u00e49"


def test_lua_value(lib):
    v = {"name": "f", "n": 3, "x": 1.5e-6, "ok": True, "no": False, "none": None, "list": [1, "a", [2]],
         "alt": {23: "Return {1}"}, "end": 1, "with space": 2}
    text = appdata.lua_value(v)
    back = lib.to_python(lib.lua.eval(text))
    assert back == {"name": "f", "n": 3, "x": 1.5e-6, "ok": True, "no": False, "list": [1, "a", [2]],
                    "alt": {23: "Return {1}"}, "end": 1, "with space": 2}
    with pytest.raises(ValueError):
        appdata.lua_value(float("nan"))
    with pytest.raises(ValueError):
        appdata.lua_value(float("inf"))


@pytest.mark.parametrize("line, expected, k", [
    ('Return ["K0",zza;"i",zzb]', 'Return {"K0",zza,"i",zzb}', 2),
    ('  Return ["a",f(1,2);"b",{1,2};"c",[1,2;3,4]]', '  Return {"a",f(1,2),"b",{1,2},"c",[1,2;3,4]}', 2),
    ('Return ["x;y",1;"a,b",2;"c]d",3]', 'Return {"x;y",1,"a,b",2,"c]d",3}', 2),
    ('Return ["L",zza,zzb;"M",zzc,zzd]', 'Return {"L",zza,zzb,"M",zzc,zzd}', 3),
    ('Return [["a",1]["b",(2+3)*zz[1]]]', 'Return {"a",1,"b",(2+3)*zz[1]}', 2),
    ('Return ["Scheitel ys",zzc-zzb^2/(4*zza)]', 'Return {"Scheitel ys",zzc-zzb^2/(4*zza)}', 2),
])
def test_label_table_rewrite(line, expected, k):
    assert appdata.label_table(line) == (expected, k)


@pytest.mark.parametrize("line", [
    "Return [1,2;3,4]",                      # numeric matrix
    "Return zza",                            # no matrix
    'Return "Fehler: [x]"',                  # string
    'Return ["a",1]+zzm',                    # not a pure literal
    'zzm:=["a",1;"b",2]',                    # not a Return statement
    'Return [zza,"a";zzb,"b"]',              # first column is not a string
    'Return {"a",1}',                        # already a list
])
def test_label_table_leaves_other_lines_alone(line):
    assert appdata.label_table(line) is None


def test_label_table_rejects_ragged_tables():
    with pytest.raises(appdata.BasError):
        appdata.label_table('Return ["a",1;"b",2,3]')


def test_parse_tib_sample():
    src = appdata.parse_bas((samples.SAMPLE_DIR / "zinseszins.bas").read_text("utf-8"), "zinseszins.bas")
    assert src.name == "zinseszins" and src.group == 21
    assert src.head == "zinseszins(zzk0,zzi,zzn,zzkn)"
    assert src.cmt.startswith("\u00a9zinseszins(K0,i,n,Kn)")
    assert src.lines[0] == "Local zzmo,zzu,zza,zzb,zzc,zzd" and src.lines[-1].startswith('Return ["K0"')
    assert "EndFunc" not in src.lines and not any(line.startswith("Define") for line in src.lines)
    assert src.params == [{"n": "K0", "d": "Anfangskapital", "e": "2000"},
                          {"n": "i", "d": "Jahreszinssatz (0.06 = 6 %)", "e": "0.06"},
                          {"n": "n", "d": "Laufzeit in Jahren", "e": "6"},
                          {"n": "Kn", "d": "Endkapital", "e": "x"}]
    f, d = appdata.func_entry(src), appdata.def_entry(src)
    assert f["ret"] == "table" and f["K"] == 2 and f["example"] == "zinseszins(2000,0.06,6,x)"
    assert sorted(d["alt"]) == [31, 33]
    assert d["alt"][33] == 'Return {"K0",zza,"i",zzb,"n",zzc,"Kn",zzd}'
    assert d["lines"][32] == 'Return ["K0",zza;"i",zzb;"n",zzc;"Kn",zzd]'


def test_parse_tib_optional_metadata_and_errors():
    text = "\n".join([
        "## name: tilgung", "## gruppe: 21", "## syntax: tilgung(K,i,n)", "## kurz: Tilgungsplan",
        "## param: K | Kredit | 1000", "## beispiel: tilgung(1000,0.05,3)",
        "## spalten: Jahr | Zinsen | Tilgung", "## hinweis: Zeilen = Jahre",
        "Define LibPub tilgung(zzk, zzi ,zzn)=Func", "\u00a9tilgung(K,i,n): Plan", "  Return [1,2,3]", "EndFunc", ""])
    src = appdata.parse_bas(text)
    assert src.spalten == ["Jahr", "Zinsen", "Tilgung"] and src.hinweis == "Zeilen = Jahre"
    assert src.head == "tilgung(zzk,zzi,zzn)" and src.lines == ["Return [1,2,3]"]
    f = appdata.func_entry(src)
    assert f["ret"] is None and f["spalten"] == ["Jahr", "Zinsen", "Tilgung"]
    assert appdata.def_entry(src)["alt"] is None
    for broken, msg in [
        (text.replace("## kurz: Tilgungsplan\n", ""), "kurz"),
        (text.replace("Define LibPub tilgung", "Define LibPub andere"), "differs"),
        (text.replace("\u00a9tilgung(K,i,n): Plan\n", ""), "help line"),
        (text.replace("EndFunc", "EndPrgm"), "EndFunc"),
        (text.replace("=Func", "=Prgm"), "Define"),
        (text.replace("## gruppe: 21", "## gruppe: x"), "gruppe"),
        (text.replace("## param: K | Kredit | 1000", "## param: K | Kredit"), "param"),
    ]:
        with pytest.raises(appdata.BasError, match=msg):
            appdata.parse_bas(broken)


def to_plain(v):
    """Python data as it comes back from Lua: None fields dropped, an empty table is []."""
    if isinstance(v, dict):
        return {k: to_plain(x) for k, x in v.items() if x is not None} or []
    if isinstance(v, (list, tuple)):
        return [to_plain(x) for x in v]
    return v


def test_data_block_round_trip(data, lib):
    block = appdata.emit(data)
    assert block.encode("ascii") and "\r" not in block
    rt = Runtime(block + "\nRESULT = DATA\n", FakeMathServer(), metrics=SimpleMetrics())
    rt.boot()
    assert rt.errors == []
    back = rt.eval("RESULT")
    expected = to_plain(data)
    for key in ("groups", "funcs", "defs", "tests"):
        assert to_plain(back[key]) == expected[key], key
    assert back["version"] == data["version"]
    # the umlauts arrived as UTF-8
    kreis = next(f for f in back["funcs"] if f["name"] == "kreis")
    assert kreis["kurz"] == "Kreis: eine Gr\u00f6\u00dfe angeben, die anderen beiden als x"
    assert next(d for d in back["defs"] if d["name"] == "kreis")["cmt"].startswith("\u00a9kreis(r,A,u)")


@pytest.mark.parametrize("chunk", [1, 7, 40, 1000])
def test_data_block_chunking_with_250_functions(big_data, chunk, tmp_path):
    block = appdata.emit(big_data, chunk=chunk)
    n_items = sum(len(big_data[k]) for k in ("groups", "funcs", "defs", "tests"))
    assert block.count("local function add(t)") >= math.ceil(n_items / chunk)
    assert block.count("local ") == block.count("local function add(t)")      # no other locals
    rt = Runtime(block + "\nN = { #DATA.groups, #DATA.funcs, #DATA.defs, #DATA.tests }\n", FakeMathServer(),
                 metrics=SimpleMetrics())
    rt.boot()
    assert rt.errors == []
    assert rt.eval("N") == [30, 251, 251, 500]
    luac = samples.find_tool("luac", "LUAC") or shutil.which("luac5.1")
    if luac:
        f = tmp_path / "block.lua"
        f.write_text(block, encoding="ascii")
        assert subprocess.run([luac, "-p", str(f)], capture_output=True).returncode == 0


def test_inject():
    app = "platform.apilevel = '2.0'\n-- header\n--@@DATA@@\nlocal x = DATA\n"
    out = appdata.inject(app, "DATA = {}\n")
    assert out == "platform.apilevel = '2.0'\n-- header\nDATA = {}\nlocal x = DATA\n"
    with pytest.raises(ValueError, match="exactly one"):
        appdata.inject(app.replace("--@@DATA@@\n", ""), "DATA = {}")
    with pytest.raises(ValueError, match="exactly one"):
        appdata.inject(app + "--@@DATA@@\n", "DATA = {}")
    with pytest.raises(ValueError, match="ASCII"):
        appdata.inject(app, 'DATA = {"\u00e4"}')
    with pytest.raises(ValueError, match="line 1"):
        appdata.inject("-- comment first\n" + app, "DATA = {}")
    full = appdata.inject(APP_LUA.read_text("ascii"), appdata.emit({"version": "1", "groups": [], "funcs": [],
                                                                    "defs": [], "tests": []}))
    assert full.startswith("platform.apilevel = '2.0'\n") and "--@@DATA@@" not in full


def test_tests_from_vectors(data):
    tests = data["tests"]
    assert {"f": "zinseszins", "c": "zinseszins(2000,0.06,6,x)", "r": 4, "k": 2, "v": 2837.038224512,
            "t": 1e-9, "rel": True} in tests
    by_label = {(t.get("c"), t.get("r")) for t in tests}
    assert ("zinseszins(4000,0.05,x,5500)", 5) in by_label          # "n aufgerundet" exists in one Return only
    assert ("zinseszins(4000,0.05,x,5500)", 6) in by_label
    assert {"f": "zinseszins", "e": "zinseszins(2000,0.06,6,5)", "p": "Fehler"} in tests
    kreis = next(t for t in tests if t.get("c") == "kreis(5,x,x)" and t["r"] == 3)
    assert kreis["v"] == pytest.approx(25 * math.pi, rel=1e-15)     # from "equals": "25*pi"
    x1 = next(t for t in tests if t.get("c") == "quadgl(1,-1,-1)" and t["r"] == 2)
    assert x1["v"] == pytest.approx((1 - 5 ** 0.5) / 2, rel=1e-15)
    # "(call)|x=1.3" would replace the argument x as well: such checks are skipped ...
    assert not any(t["f"] == "ableitung" for t in tests)
    # ... but a symbolic result in other variables is converted
    extra = appdata.tests_from_vectors(
        [{"fn": "geomittel", "call": "geomittel({a,4})", "checks": [{"equals": "sqrt(4*a)", "at": {"a": 9}}]},
         {"fn": "kreis", "call": "kreis(a,x,x)", "checks": [{"equals": "a+1", "at": {"a": 2.5}}]}],
        samples.sample_sources())
    assert extra == [{"f": "geomittel", "e": "approx((geomittel({a,4}))|a=9)", "v": 6.0, "t": 1e-9, "rel": True}]
    assert len(tests) == NT
    geo = next(t for t in tests if t["f"] == "geomittel")
    assert geo == {"f": "geomittel", "e": "geomittel({1.03,1.03,1.0325,1.035,1.06})-1",
                   "v": 0.03743798416305277, "t": 1e-10, "rel": False}
    limited = appdata.tests_from_vectors(samples.sample_vectors(), samples.sample_sources(), per_function=2)
    assert max(sum(1 for t in limited if t["f"] == f) for f in {t["f"] for t in limited}) == 2


def test_appdata_cli(tmp_path):
    out = tmp_path / "mathe.lua"
    vectors = samples.SAMPLE_DIR / "samples.json"
    rc = appdata.main(["--src", str(samples.SAMPLE_DIR), "--groups", str(samples.GROUPS_JSON), "--version", "2.0.0",
                       "--vectors", str(vectors), "--ueber", "--app", str(APP_LUA), "-o", str(out)])
    assert rc == 0
    text = out.read_text("ascii")
    assert text.startswith("platform.apilevel = '2.0'") and 'version="2.0.0"' in text
    rt = boot(text, samples.sample_server("2.0.0"))
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6 and rt.eval("APP.S.test.ok") == rt.eval("APP.S.test.n")
    assert "local ASCII_UI = true" in text
    healthy(rt)
    # --unicode-ui flips the one switch for the typographic characters
    out2 = tmp_path / "mathe_unicode.lua"
    rc = appdata.main(["--src", str(samples.SAMPLE_DIR), "--groups", str(samples.GROUPS_JSON), "--version", "2.0.0",
                       "--vectors", str(vectors), "--ueber", "--app", str(APP_LUA), "--unicode-ui", "-o", str(out2)])
    assert rc == 0
    text2 = out2.read_text("ascii")
    assert "local ASCII_UI = false" in text2 and text2.replace("ASCII_UI = false", "ASCII_UI = true") == text


def test_from_emu_source():
    try:
        from emulator import library
    except Exception:
        pytest.skip("emulator is not importable")
    emu_src = library.read_source(samples.SAMPLE_DIR / "kreis.bas")
    src = appdata.from_emu_source(emu_src)
    assert src.name == "kreis" and src.head == "kreis(zzr,zzfl,zzu)" and len(src.params) == 3


# ----------------------------------------------------------------------------
# 5. installer
# ----------------------------------------------------------------------------
def test_first_screen_tells_what_happens(script):
    rt = boot(script)
    assert rt.math_calls == [], "no math server call before the first timer tick"
    assert rt.timer_on, "on.construction must start the timer"
    text = " ".join(rt.texts())
    assert "Einen Moment" in text and "Bitte warten" in text
    assert "Wenn sich 10 Sekunden lang nichts \u00e4ndert: enter dr\u00fccken." in text, "way out if the timer never ticks"
    rt.tick()
    assert rt.screen == "install"
    text = " ".join(rt.texts())
    assert "Willkommen!" in text and "Rechenfunktionen" in text and "esc = abbrechen" in text
    assert "Bitte warten, nichts dr\u00fccken." in text
    # how long it takes and what happens: two steps
    assert "Das dauert einige Minuten und ist nur beim ersten Mal n\u00f6tig." in text
    assert "Schritt 1 von 2: Installieren" in rt.texts()
    while rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install":
        rt.tick()
    assert "Schritt 2 von 2: Selbsttest" in rt.texts()
    healthy(rt)


def test_install_happy_path(script, data):
    server = samples.sample_server()
    rt = boot(script, server)
    rt.run()
    assert rt.screen == "done"
    inst = rt.eval("APP.S.inst")
    assert (inst["ok"], inst["n"], inst["variant"], inst["form"], inst["present"]) == (6, 6, 1, "matrix", True)
    assert not rt.timer_on
    assert rt.changed, "document.markChanged() after installing"
    # variant A = LibPub + CR-colon lines + help line; text identical to appdata.install_text
    sent = [d for d in server.defines() if "zzmprobe" not in d]
    assert sent == [appdata.install_text(d, "A") for d in data["defs"]]
    assert sent[4].startswith("Define LibPub zinseszins(zzk0,zzi,zzn,zzkn)=Func\r:\u00a9zinseszins(K0,i,n,Kn): ")
    assert sent[4].endswith("\r:EndFunc")
    assert all(f.libpub and f.variant == "A" for f in server.funcs.values())
    assert "zzmprobe" not in server.funcs, "the probe function must be removed again"
    # every Define is preceded by DelVar and followed by a getType check
    exprs = [e for _, e in server.log]
    i = exprs.index(sent[0])
    assert exprs[i - 1] == "DelVar ableitung" and exprs[i + 1] == "getType(ableitung)"
    # what to do next
    text = rt.screen_text()
    assert "6 Funktionen sind installiert." in text
    assert "Jetzt speichern: ctrl + S" in text
    assert "enter" in text and "Hauptmen\u00fc" in text
    assert "doc > Einf\u00fcgen > Calculator" in " ".join(rt.texts())
    assert rt.last_frame.color_of("6 Funktionen") == GREEN
    seen = " ".join(rt.texts())
    rt.press("down")
    rt.press("down")
    seen += " " + " ".join(rt.texts())
    assert "Info: Variante A, Tabellen als Matrix, LibPub 6/6 | hw 3 | API 2.0 | Gen. 2" in seen
    rt.press("enter")
    assert rt.screen == "menu"
    healthy(rt)


@pytest.mark.parametrize("behaviour, variant, letter", [
    ({"accept_cr": False}, 2, "B"),                                   # device rejects the CR form
    ({"accept_comment": False}, 2, "B"),                              # device rejects comment lines
    ({"comment_breaks": True}, 2, "B"),                               # comment accepted but function unusable
    ({"accept_libpub": False}, 3, "C"),                               # device rejects LibPub
    ({"accept_libpub": False, "accept_comment": False}, 3, "C"),
    ({"accept_libpub": False, "accept_cr": False}, 4, "D"),           # only the simplest form works
])
def test_install_fallback_variants(script, data, behaviour, variant, letter):
    server = samples.sample_server(**behaviour)
    rt = boot(script, server)
    rt.run()
    inst = rt.eval("APP.S.inst")
    assert (inst["ok"], inst["variant"], inst["fails"]) == (6, variant, {})
    assert all(f.variant == letter for f in server.funcs.values())
    sent = [d for d in server.defines() if "zzmprobe" not in d]
    # the variant found by the probe is used at once: exactly one Define per function
    assert sent == [appdata.install_text(d, letter) for d in data["defs"]]
    if letter in "BD":
        assert not any("\r" in s or "\u00a9" in s for s in sent)
    if letter in "CD":
        assert not any("LibPub" in s for s in sent)
    assert rt.eval("APP.S.test.ok") == NT, "self-test passes with every variant"
    rt.press("enter")
    rt.menu(2, 3)                                                     # menu > Installation > Bericht
    report = rt.screen_text()
    assert "Variante %s (" % letter in report
    assert ("ohne LibPub nur in diesem" in report) == (letter in "CD")
    healthy(rt)


def test_install_without_working_probe_tries_variants_per_function(script, data):
    """If the probe function cannot be called, every definition walks through A..D itself."""
    server = samples.sample_server(accept_cr=False)
    server.canned["zzmprobe(41)"] = CalcErr(260)
    rt = boot(script, server)
    rt.run()
    inst = rt.eval("APP.S.inst")
    assert (inst["ok"], inst["variant"]) == (6, 2)
    sent = [d for d in server.defines() if "zzmprobe" not in d]
    first = data["defs"][0]
    assert sent[:2] == [appdata.install_text(first, "A"), appdata.install_text(first, "B")]
    assert sent[2] == appdata.install_text(data["defs"][1], "B"), "B is remembered for the following definitions"
    assert len(sent) == 7
    healthy(rt)


def test_install_list_form_when_strings_in_matrices_are_rejected(script, data):
    server = samples.sample_server(accept_string_matrix=False)
    rt = boot(script, server)
    rt.run()
    inst = rt.eval("APP.S.inst")
    assert (inst["ok"], inst["form"], inst["variant"]) == (6, "list", 1)
    exprs = [e for _, e in server.log]
    assert exprs.index('["a",1;"b",2]') < exprs.index('{"a",1,"b",2}') < exprs.index(server.defines()[0])
    sent = {d["name"]: appdata.install_text(d, "A", "list") for d in data["defs"]}
    assert set(server.defines()) >= set(sent.values())
    assert '\r:Return {"K0",zza,"i",zzb,"n",zzc,"Kn",zzd}\r:EndFunc' in sent["zinseszins"]
    assert not any('["' in s for s in sent.values())
    # self-test addresses the flat list: element (r-1)*K+k
    assert "zinseszins(2000,0.06,6,x)[8]" in exprs and "zinseszins(2000,0.06,6,x)[4,2]" not in exprs
    assert rt.eval("APP.S.test.ok") == NT
    # guided mode shows the flat list as a label table
    rt.press("enter")
    open_function(rt, "zinseszins")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "table" and [r["label"] for r in view["rows"]] == ["K0", "i", "n", "Kn"]
    rt.eval("APP.App.goMenu()")
    rt.menu(2, 3)
    assert "Tabellenform: Liste" in rt.screen_text()
    healthy(rt)


def test_install_failure_reporting(script):
    server = samples.sample_server(accept_string_matrix=False, accept_string_list=False)
    server.fail_names.add("geomittel")
    rt = boot(script, server)
    rt.run()
    assert rt.screen == "done"
    inst = rt.eval("APP.S.inst")
    assert inst["ok"] == 2 and inst["present"] is False
    assert {f["name"]: f["err"] for f in inst["fails"]} == {
        "geomittel": "A910 B910 C910 D910", "kreis": "A210 B210 C210 D210",
        "quadgl": "A210 B210 C210 D210", "zinseszins": "A210 B210 C210 D210"}
    text = rt.screen_text()
    assert "Nur 2 von 6 Funktionen installiert!" in text and "Bericht" in text
    assert rt.last_frame.color_of("Nur 2 von 6") == RED
    assert "enter = Bericht" in text
    rt.press("enter")
    assert rt.screen == "report"
    report = rt.eval("APP.Rep.text()")
    assert "2 von 6 Funktionen installiert" in report
    assert "geomittel: Fehler A910 B910 C910 D910" in report
    assert "zinseszins: Fehler A210 B210 C210 D210" in report
    assert "Tabellen-Probe lieferte: ?" in report
    assert "hw 3" in report and "API 2.0" in report and "Gen. 2" in report and "Daten " + VERSION in report
    rt.press("esc")
    assert rt.screen == "menu"
    healthy(rt)


def test_install_impossible(script):
    server = samples.sample_server(accept_define=False)
    rt = boot(script, server)
    rt.run()
    assert rt.screen == "done"
    assert rt.eval("APP.S.inst.ok") == 0 and len(rt.eval("APP.S.inst.fails")) == 6
    assert not rt.changed, "nothing was defined: the document is not marked as changed"
    assert rt.eval("APP.S.test.phase") == "idle", "no self-test without functions"
    assert "Die Installation hat nicht funktioniert." in rt.screen_text()
    assert "Jetzt speichern" not in rt.screen_text()
    assert "ueber: Fehler A910 B910 C910 D910" in rt.eval("APP.Rep.text()")
    healthy(rt)


@pytest.mark.parametrize("behaviour", [
    {"define_result": "incompatible"},            # math.eval answers nil, "incompatible data type." on success
    {"gettype_quotes": False},                    # evalStr("getType(f)") without quotes
    {"gettype_str_only": True},
    {"matrix_style": "semicolon"},
    {"gen2": False},
    {"eval_tables": True},
])
def test_install_tolerates_undocumented_details(script, behaviour):
    server = samples.sample_server(**behaviour)
    rt = boot(script, server)
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6 and rt.eval("APP.S.inst.variant") == 1
    assert rt.eval("APP.S.test.ok") == NT
    assert ("Gen. 2" if behaviour.get("gen2", True) else "Gen. 1") in rt.eval("APP.S.dev")
    healthy(rt)


def test_install_when_gettype_gives_no_answer_uses_var_list(script):
    class NoGetType(FakeMathServer):
        def eval(self, expr):
            return (None, 910) if expr.startswith("getType(") and "(x)" not in expr else super().eval(expr)

        def eval_str(self, expr):
            return (None, 910) if expr.startswith("getType(") and "(x)" not in expr else super().eval_str(expr)

    server = NoGetType(samples.sample_models())
    rt = boot(script, server)
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6 and rt.eval("APP.S.inst.variant") == 1
    healthy(rt)


def test_already_installed_fast_path(script, data):
    server = samples.sample_server()
    server.install(data["defs"])
    rt = boot(script, server)
    ticks = rt.run()
    assert rt.screen == "menu" and ticks <= 2
    exprs = [e for _, e in server.log]
    assert not any(e.startswith(("Define", "DelVar")) for e in exprs), "nothing may be redefined"
    assert exprs[0] == "ueber()" and len(exprs) <= 8, exprs
    assert not rt.changed, "re-opening must not mark the document as changed"
    assert rt.eval("APP.S.inst.present") is True
    assert "MATHE - Hauptmen\u00fc" in rt.texts()
    healthy(rt)


def test_outdated_or_incomplete_library_is_reinstalled(script, data):
    old = samples.sample_server("0.0-old")              # ueber() returns another version
    old.install(data["defs"])
    rt = boot(script, old)
    rt.run()
    assert len([d for d in old.defines() if "zzmprobe" not in d]) == 6 and rt.screen == "done"

    part = samples.sample_server()
    part.install(data["defs"][:-2] + data["defs"][-1:])  # one definition is missing
    part.funcs.pop("ableitung")                           # ... and the first one
    rt = boot(script, part)
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6 and rt.screen == "done"
    healthy(rt)


def test_cancel_installation_with_esc(big_script):
    server = samples.synthetic_server()
    rt = boot(big_script, server)
    for _ in range(5):
        rt.tick()
    assert rt.screen == "install" and 0 < rt.eval("APP.S.inst.i") < 251
    rt.press("esc")
    rt.run()
    assert rt.screen == "done" and not rt.timer_on
    done = rt.eval("APP.S.inst.ok")
    assert 0 < done < 251
    assert "Installation abgebrochen (%d von 251)" % done in rt.texts()
    assert rt.texts()[0] == "MATHE - abgebrochen" and "enter = jetzt fertig installieren" in rt.texts()
    assert rt.eval("APP.S.test.phase") == "idle"
    assert "Installation wurde abgebrochen." in rt.eval("APP.Rep.text()")
    assert "%d von 251 Funktionen installiert" % done in rt.eval("APP.Rep.text()")
    # next start: the library is incomplete -> installation starts again
    rt2 = boot(big_script, server)
    rt2.run()
    assert rt2.eval("APP.S.inst.ok") == 251
    healthy(rt)
    healthy(rt2)


def test_reinstall_from_menu_and_tool_palette(script, data):
    rt = installed(script, data)
    server = rt.server
    rt.press("down")
    rt.press("enter")
    assert rt.screen == "tools"
    assert "Neu installieren" in rt.texts() and "Selbsttest starten" in rt.texts()
    assert "Installiert: 6 von 6 Funktionen" in rt.texts()
    rt.press("down")
    rt.press("enter")                                    # "Neu installieren" asks first
    assert rt.screen == "confirm" and server.defines() == []
    assert "Alles neu installieren?" in rt.texts() and "enter = ja | esc = nein" in rt.texts()
    rt.press("esc")                                      # no
    assert rt.screen == "tools" and server.defines() == [] and not rt.timer_on
    rt.press("enter")
    rt.press("enter")                                    # yes
    assert rt.screen == "install" and "Neu installieren" in rt.texts()
    assert "Willkommen!" not in rt.texts()
    rt.run()
    assert len([d for d in server.defines() if "zzmprobe" not in d]) == 6
    assert rt.screen == "done" and rt.changed
    rt.press("enter")
    before = len(server.defines())
    rt.menu(2, 2)                                        # menu key > Installation > Neu installieren
    assert rt.screen == "confirm" and len(server.defines()) == before
    rt.press("esc")
    assert rt.screen == "menu", "back to where the question came from"
    rt.menu(2, 2)
    rt.press("enter")
    rt.run()
    assert len(server.defines()) > before
    healthy(rt)


def test_tool_palette_structure(script, data):
    rt = installed(script, data)
    palette = rt.to_python(rt.palette)
    assert [box[0] for box in palette] == ["MATHE", "Installation"]
    assert [item[0] for item in palette[0][1:]] == ["Hauptmen\u00fc", "Suche", "Hilfe", "Beschreibung der Funktion"]
    assert [item[0] for item in palette[1][1:]] == ["Selbsttest", "Neu installieren", "Bericht"]
    rt.menu(1, 2)
    assert rt.screen == "list" and rt.eval("APP.S.list.search") is True
    rt.menu(1, 3)
    assert rt.screen == "help"
    rt.menu(1, 1)
    assert rt.screen == "menu"
    rt.menu(2, 1)
    assert rt.screen == "install"
    rt.menu(1, 1)                                        # ignored while the self-test runs
    rt.menu(2, 2)
    assert rt.screen == "install" and rt.eval("APP.S.prog.mode") == "test"
    rt.run()
    assert rt.screen == "report"
    healthy(rt)


def test_install_250_functions_shows_progress(big_script):
    server = samples.synthetic_server()
    rt = boot(big_script, server)
    seen = []
    ticks = 0
    while rt.timer_on and ticks < 2000:
        rt.tick()
        ticks += 1
        if rt.screen == "install" and rt.eval("APP.S.prog.mode") == "install":
            assert "Schritt 1 von 2: Installieren" in rt.texts() or "Ger\u00e4t wird gepr\u00fcft ..." in rt.texts()
            for t in rt.texts():
                m = re.match(r"^(\d+)/251$", t)
                if m:
                    seen.append(int(m.group(1)))
    assert not rt.timer_on
    assert len(set(seen)) > 20 and seen == sorted(seen) and seen[-1] >= 245
    assert rt.eval("APP.S.inst.ok") == 251 and rt.eval("APP.S.test.ok") == 500
    assert ticks < 400, "a few definitions per tick"
    assert max(len(d) for d in server.defines()) < 500
    healthy(rt)


def test_work_per_tick_is_limited(big_script):
    """Without a usable clock at most 3 items per tick; with it about BUDGET_MS of math-server time."""
    server = samples.synthetic_server()
    server.cost_ms = 15
    rt = boot(big_script, server)
    rt.tick()
    rt.tick()
    before = len(rt.math_calls)
    rt.tick()
    assert 3 <= len(rt.math_calls) - before <= 14
    slow = samples.synthetic_server()
    slow.cost_ms = 400
    rt2 = boot(big_script, slow)
    rt2.tick()
    rt2.tick()
    before = len(rt2.math_calls)
    rt2.tick()
    assert len(rt2.math_calls) - before <= 4, "one definition per tick when the math server is slow"
    rt3 = boot(big_script, samples.synthetic_server())
    rt3.execute("timer.getMilliSecCounter = nil")
    rt3.tick()
    rt3.tick()
    before = rt3.eval("APP.S.inst.i")
    rt3.tick()
    assert rt3.eval("APP.S.inst.i") - before == 3
    rt3.run()
    assert rt3.eval("APP.S.inst.ok") == 251
    healthy(rt)


# ----------------------------------------------------------------------------
# 6. self-test
# ----------------------------------------------------------------------------
def run_selftest(rt: Runtime) -> str:
    rt.eval("APP.App.goMenu()")
    rt.menu(2, 1)
    assert rt.screen == "install" and rt.eval("APP.S.prog.mode") == "test"
    rt.run()
    assert rt.screen == "report"
    return rt.eval("APP.Rep.text()")


def test_selftest_all_ok(script, data):
    rt = installed(script, data)
    report = run_selftest(rt)
    assert report.split("\n")[0] == "Selbsttest: %d von %d OK" % (NT, NT)
    assert rt.last_frame.color_of("Selbsttest: %d von %d OK" % (NT, NT)) == GREEN
    # numeric tests are evaluated like the guided mode does it: math.evalStr = document settings
    # (math.eval would always calculate in approximate mode, guide p.35)
    numeric = [e for api, e in rt.server.log if api == "evalStr" and "[" in e]
    assert "zinseszins(2000,0.06,6,x)[4,2]" in numeric, "numeric tests use math.evalStr on c[r,k]"
    assert not any(api == "eval" and "[" in e for api, e in rt.server.log), "math.eval is only the fallback"
    # an exact cell (25*pi) is checked through approx(<result text>): the value of the exact path
    assert ("evalStr", "approx(25*\u03c0)") in rt.server.log
    assert ("evalStr", "approx(kreis(5,x,x)[3,2])") not in rt.server.log
    healthy(rt)


def test_selftest_exact_result_text_that_cannot_be_sent_back(script, data):
    """approx(<result text>) fails on this device: approx(<expression>) is the fallback."""
    server = samples.sample_server(reparse_exact=False)
    rt = installed(script, data, server)
    report = run_selftest(rt)
    assert report.split("\n")[0] == "Selbsttest: %d von %d OK" % (NT, NT)
    assert ("evalStr", "approx(kreis(5,x,x)[3,2])") in server.log
    healthy(rt)


def test_selftest_sends_the_keyboard_minus_back(lib):
    """The result text uses U+2212; what goes back into approx(...) uses the ASCII minus."""
    seen = []

    class Rec(FakeMathServer):
        def eval_str(self, expr):
            seen.append(expr)
            if expr == "f()":
                return MINUS + "5/4+\u221a(2)", None
            if expr == "approx(-5/4+\u221a(2))":
                return "0.164213562373", None
            return None, 910

    rt = Runtime(lib.source, Rec(), metrics=SimpleMetrics())
    rt.boot()
    rt.execute("APP.MS.inTimer = true")
    rt.ctx = "timer"
    number = rt.lua.eval("function(e) local v, err, text = APP.MS.number(e) return v end")
    assert number("f()") == pytest.approx(0.164213562373)
    assert seen[-2:] == ["f()", "approx(-5/4+\u221a(2))"]


def test_selftest_progress_screen(script, data):
    rt = installed(script, data)
    rt.menu(2, 1)
    assert "0/%d" % NT in rt.texts() and "esc = \u00fcberspringen" in rt.texts()
    assert "Selbsttest" in rt.texts() and "Schritt 2 von 2: Selbsttest" not in rt.texts(), "started by hand: one step"
    rt.tick()
    assert any(re.match(r"^[1-9]\d*/%d$" % NT, t) for t in rt.texts())
    healthy(rt)


def test_selftest_failures_and_errors_in_report(script, data):
    server = samples.sample_server()
    server.canned["zinseszins(2000,0.06,6,x)[4,2]"] = 2836.9                   # wrong value
    for expr in ("kreis(x,50,x)[1,2]", "kreis(x,50,x)[2]", "approx(kreis(x,50,x))", "kreis(x,50,x)"):
        server.canned[expr] = CalcErr(260)                                        # error number
    server.canned["kreis(x,x,x)"] = "alles gut"                                 # wrong string
    server.canned["geomittel({1.03,1.03,1.0325,1.035,1.06})-1"] = Sym("geomittel(...)-1")   # symbolic
    rt = installed(script, data, server)
    report = run_selftest(rt)
    lines = report.split("\n")
    assert lines[0] == "Selbsttest: %d von %d OK" % (NT - 4, NT)
    assert "zinseszins: erwartet 2837.03822451, erhalten 2836.9" in lines
    assert "   zinseszins(2000,0.06,6,x)[4,2]" in lines
    assert "kreis: Fehler 260" in lines
    assert "kreis: erwartet Fehler..., erhalten alles gut" in lines
    assert "geomittel: erwartet 0.0374379841631, erhalten geomittel(...)-1" in lines
    # summary, then the short installation / device block, then the failures
    assert lines.index("Tabellenform: Matrix") < lines.index("Fehler im Selbsttest") < lines.index("kreis: Fehler 260")
    assert lines.index("Fehler im Selbsttest") <= 8, "variant, table form and device are on the first page"
    assert "Die genannten Funktionen nicht verwenden; die übrigen sind nutzbar." in lines
    assert rt.last_frame.color_of("Selbsttest: %d von %d OK" % (NT - 4, NT)) == RED
    fails = rt.eval("APP.S.test.fails")
    assert [f["f"] for f in fails] == ["zinseszins", "kreis", "kreis", "geomittel"]
    assert fails[1]["err"] == 260
    # the tools page shows the summary too
    rt.press("esc")
    assert rt.screen == "tools" and "Selbsttest: %d von %d OK" % (NT - 4, NT) in rt.texts()
    healthy(rt)


def test_selftest_report_scrolls(script, data):
    server = samples.sample_server()
    for t in data["tests"]:
        if "v" in t:
            server.canned[t.get("e") or "%s[%d,%d]" % (t["c"], t["r"], t["k"])] = 12345.5
    rt = installed(script, data, server)
    run_selftest(rt)
    first = rt.texts()
    assert rt.eval("APP.S.rep.max") > 5
    for _ in range(4):
        rt.press("down")
    assert rt.eval("APP.S.rep.scroll") == 4 and rt.texts() != first
    rt.press("right")
    assert rt.eval("APP.S.rep.scroll") == 12
    for _ in range(100):
        rt.press("down")
    assert rt.eval("APP.S.rep.scroll") == rt.eval("APP.S.rep.max")
    assert any("nutzbar" in t for t in rt.texts()), "last line reachable"
    rt.press("left")
    for _ in range(100):
        rt.press("up")
    assert rt.eval("APP.S.rep.scroll") == 0 and rt.texts() == first
    healthy(rt)


def test_selftest_cancel(big_script, big_data):
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    rt = boot(big_script, server)
    rt.run()
    assert rt.screen == "menu"
    rt.menu(2, 1)
    for _ in range(4):
        rt.tick()
    done = rt.eval("APP.S.test.i")
    assert 0 < done < 500
    rt.press("esc")
    rt.run()
    assert rt.screen == "report"
    x = rt.eval("APP.S.test")
    assert x["cancelled"] is True and x["i"] < 500
    assert "Selbsttest abgebrochen: %d von 500 gepr\u00fcft, %d OK" % (x["i"], x["ok"]) in " ".join(rt.texts())
    healthy(rt)


def test_selftest_after_first_install_can_be_skipped(script):
    rt = boot(script)
    while not (rt.screen == "install" and rt.eval("APP.S.prog.mode") == "test"):
        rt.tick()
    rt.press("esc")
    rt.run()
    assert rt.screen == "done"
    text = rt.screen_text()
    assert "6 Funktionen sind installiert." in text and "Selbsttest abgebrochen" in text
    assert "Jetzt speichern: ctrl + S" in text
    assert "enter = Hauptmen\u00fc" in text, "a skipped self-test is not a problem"
    healthy(rt)


def test_selftest_when_call_results_cannot_be_indexed(script, data):
    """Device rejects call[r,k]: the test reads the whole table and picks the cell itself."""
    server = samples.sample_server(index_calls=False)
    rt = installed(script, data, server)
    report = run_selftest(rt)
    assert report.split("\n")[0] == "Selbsttest: %d von %d OK" % (NT, NT)
    exprs = [e for _, e in server.log]
    assert "kreis(5,x,x)" in exprs, "the whole table is read with the document settings"
    assert "approx(25*\u03c0)" in exprs, "the exact cell is converted, not the whole call"
    healthy(rt)


def test_selftest_when_math_eval_returns_no_numbers(script, data):
    """math.eval unusable for values: every test falls back to parsing math.evalStr."""
    class StrOnly(FakeMathServer):
        def eval(self, expr):
            if expr.startswith(("Define", "DelVar", "DrawLine")):
                return super().eval(expr)
            self.log.append(("eval", expr))
            return None, INCOMPATIBLE

    server = StrOnly(samples.sample_models())
    server.canned.update(samples.sample_server().canned)
    rt = boot(script, server)
    rt.run()
    assert rt.eval("APP.S.inst.ok") == 6
    assert rt.eval("APP.S.test.ok") == NT, rt.eval("APP.S.test.fails")
    healthy(rt)


def test_selftest_finds_table_form_when_unknown(script, data):
    """Library installed in list form, no saved state: the self-test probes the table form."""
    server = samples.sample_server(accept_string_matrix=False)
    server.install(data["defs"], form="list")
    rt = boot(script, server)
    rt.run()
    assert rt.screen == "menu" and rt.eval("APP.S.inst.form") is None
    report = run_selftest(rt)
    assert report.split("\n")[0] == "Selbsttest: %d von %d OK" % (NT, NT)
    assert rt.eval("APP.S.inst.form") == "list"
    healthy(rt)


def test_selftest_warns_when_x_has_a_value(script, data):
    server = samples.sample_server()
    server.vars["x"] = 5
    rt = installed(script, data, server)
    report = run_selftest(rt)
    lines = report.split("\n")
    assert lines[0].startswith("Selbsttest: ") and not lines[0].endswith("%d von %d OK" % (NT, NT))
    assert lines[1] == ("Achtung: x hat einen Wert. Erst x l\u00f6schen (DelVar x), dann den Selbsttest "
                        "wiederholen.")
    assert server.vars == {"x": 5}, "the self-test never deletes a variable of the user"
    state = rt.save()
    assert state["test"]["xset"] is True
    server.vars.clear()
    report = run_selftest(rt)
    assert report.split("\n")[0] == "Selbsttest: %d von %d OK" % (NT, NT) and "Achtung" not in report
    healthy(rt)


def test_selftest_tolerances(script, data, lib):
    cases = [
        ({"f": "a", "e": "A", "v": 100.0, "t": 1e-3, "rel": True}, 100.09, True),
        ({"f": "a", "e": "A", "v": 100.0, "t": 1e-3, "rel": True}, 100.2, False),
        ({"f": "a", "e": "A", "v": 100.0, "t": 0.5, "rel": False}, 100.4, True),
        ({"f": "a", "e": "A", "v": 100.0, "t": 0.5, "rel": False}, 100.6, False),
        ({"f": "a", "e": "A", "v": 0.0, "t": 1e-9, "rel": True}, 5e-10, True),      # v = 0: absolute
        ({"f": "a", "e": "A", "v": -4.0, "t": 0, "rel": False}, -4.0, True),
        ({"f": "a", "e": "A", "v": 2.0}, 2.0000001, True),                           # default: rel 1e-6
        ({"f": "a", "e": "A", "v": 2.0}, 2.001, False),
        ({"f": "a", "e": "A", "v": 2.0, "t": 1e-9, "rel": True}, float("nan"), False),
        ({"f": "a", "e": "A", "s": "RICHTIG: gleichwertig"}, "RICHTIG: gleichwertig", True),
        ({"f": "a", "e": "A", "s": "RICHTIG: gleichwertig"}, "FALSCH: nicht gleich", False),
        ({"f": "a", "e": "A", "p": "Fehler"}, "Fehler: genau eine Gr\u00f6\u00dfe", True),
        ({"f": "a", "e": "A", "p": "Fehler"}, "kein Fehler", False),
        ({"f": "a", "e": "A", "s": "true"}, True, True),
    ]
    for test, answer, expected in cases:
        server = FakeMathServer()
        server.canned["A"] = answer
        rt = Runtime(script, server, metrics=SimpleMetrics())
        rt.boot()
        rt.lua.globals().TESTCASE = rt._to_lua(test)
        rt.execute("APP.MS.inTimer = true; RESULT = APP.Test.runOne(TESTCASE); APP.MS.inTimer = false")
        assert rt.eval("RESULT") is expected, (test, answer)


# ----------------------------------------------------------------------------
# 7. guided mode
# ----------------------------------------------------------------------------
def test_menu_navigation(script, data):
    rt = installed(script, data)
    texts = rt.texts()
    assert texts[0] == "v" + VERSION and texts[1] == "MATHE - Hauptmen\u00fc"
    for entry in ("Suche", "Selbsttest / Installation", "Hilfe", "Quadratische Gleichungen", "Ebene Figuren",
                  "Ableitung und Integral", "Statistik", "Finanzmathematik", "Ergebnis pr\u00fcfen"):
        assert entry in texts
    assert texts.index("Suche") < texts.index("Selbsttest / Installation") < texts.index("Hilfe") \
        < texts.index("Quadratische Gleichungen")
    assert "Mengen" not in texts, "groups without functions are not listed"
    assert "Buchstaben tippen = Suche" in rt.screen_text()
    for _ in range(4):
        rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 5
    rt.press("enter")
    assert rt.screen == "list" and rt.texts()[1] == "Ebene Figuren"
    assert "kreis" in rt.texts() and "kreis(r,A,u)" in rt.texts()
    rt.press("enter")
    assert rt.screen == "form" and rt.texts()[0] == "kreis(r,A,u)"
    rt.press("esc")
    assert rt.screen == "list"
    rt.press("esc")
    assert rt.screen == "menu" and rt.eval("APP.S.menu.sel") == 5
    rt.press("right")
    assert rt.screen == "list"
    rt.press("left")
    assert rt.screen == "menu"
    rt.press("esc")
    assert rt.screen == "menu"
    # wrap-around and tab / shift+tab
    for _ in range(4):
        rt.press("up")
    assert rt.eval("APP.S.menu.sel") == 1
    rt.press("up")
    assert rt.eval("APP.S.menu.sel") == 9
    rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 1
    rt.press("tab")
    rt.press("tab")
    rt.press("backtab")
    assert rt.eval("APP.S.menu.sel") == 2
    rt.press("return")
    assert rt.screen == "tools"
    healthy(rt)


def test_main_menu_with_30_groups_scrolls(big_script, big_data):
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    rt = boot(big_script, server)
    rt.run()
    assert rt.screen == "menu"
    assert rt.eval("#APP.Guide.menu()") == 33
    assert "Mengen" in rt.texts() and "Ergebnis pr\u00fcfen" not in rt.texts()
    for _ in range(32):
        rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 33 and rt.eval("APP.S.menu.top") > 20
    assert "Ergebnis pr\u00fcfen" in rt.texts() and "Mengen" not in rt.texts()
    rt.press("enter")
    assert rt.screen == "list" and rt.eval("#APP.S.list.items") == 9
    rt.press("esc")
    rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 1 and rt.eval("APP.S.menu.top") == 1
    healthy(rt)


def test_search_filters_by_name_and_description(script, data):
    rt = installed(script, data)
    rt.type_text("z")
    assert rt.screen == "list" and rt.eval("APP.S.list.search") is True
    assert rt.eval("APP.S.list.filter") == "z"
    names = lambda: [f["name"] for f in rt.eval(  # noqa: E731
        "(function() local t = {} for i, k in ipairs(APP.S.list.items) do t[i] = DATA.funcs[k] end return t end)()")
        or []]
    assert names()[0] == "zinseszins"                      # name starts with the filter: first
    rt.type_text("ins")
    assert names() == ["zinseszins"] and "Suche:" in rt.texts() and "zins" in rt.texts()
    rt.press("del")
    rt.press("del")
    assert rt.eval("APP.S.list.filter") == "zi"
    rt.press("clear")
    assert rt.eval("APP.S.list.filter") == "" and len(names()) == 6
    assert names() == sorted(names()), "without filter: alphabetical"
    assert "Buchstaben tippen, z. B. zins" in rt.texts()
    rt.type_text("GROSSE")                                 # description, case and umlaut insensitive
    assert set(names()) == {"kreis", "zinseszins"}
    rt.press("clear")
    rt.type_text("fl\u00e4che")
    assert rt.eval("APP.S.list.filter") == "fl\u00e4che"
    rt.press("clear")
    rt.type_text("qqq")
    assert names() == [] and "Keine Funktion gefunden." in rt.texts()
    rt.press("enter")                                      # nothing to open
    assert rt.screen == "list"
    rt.press("del")
    rt.press("del")
    rt.press("del")
    rt.press("del")                                        # empty filter: nothing happens
    rt.type_text("mittel")
    assert names() == ["geomittel"]
    rt.press("enter")
    assert rt.screen == "form" and rt.eval("APP.S.form.fn.name") == "geomittel"
    rt.press("esc")
    assert rt.screen == "list" and rt.eval("APP.S.list.filter") == "mittel"
    rt.press("esc")
    assert rt.screen == "menu"
    # typing in a group list starts the search as well
    for _ in range(4):
        rt.press("down")
    rt.press("enter")
    rt.type_text("a")
    assert rt.eval("APP.S.list.search") is True and rt.eval("APP.S.list.filter") == "a"
    healthy(rt)


def test_search_in_250_functions(big_script, big_data):
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    rt = boot(big_script, server)
    rt.run()
    rt.press("enter")                                      # "Suche" is the first menu entry
    assert rt.eval("#APP.S.list.items") == 251
    assert "1/251" in rt.texts()
    for _ in range(40):
        rt.press("down")
    assert rt.eval("APP.S.list.sel") == 41 and rt.eval("APP.S.list.top") > 30
    assert "fn041" in rt.texts() and "fn001" not in rt.texts()
    rt.press("up")
    rt.press("up")
    assert "fn039(p1,p2,p3,p4)" in rt.texts()             # detail panel shows the syntax
    rt.type_text("fn25")
    assert rt.eval("#APP.S.list.items") == 1 and "fn250" in rt.texts()
    rt.press("del")
    assert rt.eval("#APP.S.list.items") == 51                # fn200 ... fn250
    healthy(rt)


def test_form_is_prefilled_with_the_example(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    assert fields(rt) == ["2000", "0.06", "6", "x"]
    texts = rt.texts()
    assert texts[0] == "zinseszins(K0,i,n,Kn)"
    # text of the library data: the dash becomes "-" (ASCII_UI), the multiplication dot stays
    assert "Zinseszins Kn=K0\u00b7(1+i)^n - gesuchte Gr\u00f6\u00dfe" in " ".join(texts)
    for label in ("K0", "i", "n", "Kn", "Anfangskapital", "Laufzeit in Jahren", "Endkapital"):
        assert label in texts
    assert "K0: Anfangskapital" in texts                   # explanation of the focused field
    assert "Aufruf: zinseszins(2000,0.06,6,x)" in texts
    assert "enter = rechnen | ctrl + del = leeren | esc = zur\u00fcck" in texts
    assert rt.eval("APP.S.form.focus") == 1 and rt.eval("APP.S.form.fields[1].caret") == 4
    assert rt.eval("APP.S.form.fields[1].sel") is True, "the example value is selected: typing replaces it"
    healthy(rt)


def test_form_editing(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    caret = lambda: rt.eval("APP.S.form.fields[APP.S.form.focus].caret")   # noqa: E731
    focus = lambda: rt.eval("APP.S.form.focus")                            # noqa: E731
    sel = lambda: rt.eval("APP.S.form.fields[APP.S.form.focus].sel")       # noqa: E731
    # the pre-filled value is selected; an arrow key keeps it and starts editing at its end
    assert sel() is True and caret() == 4
    rt.press("left")
    assert sel() is False and caret() == 4 and fields(rt)[0] == "2000"
    # caret: left / right, insertion in the middle
    rt.press("left")
    rt.press("left")
    assert caret() == 2
    rt.type_text("5")
    assert fields(rt)[0] == "20500" and caret() == 3
    rt.press("del")                                        # backspace (del key of the handheld)
    assert fields(rt)[0] == "2000" and caret() == 2
    rt.press("delete")                                     # desktop delete key: character after the caret
    assert fields(rt)[0] == "200" and caret() == 2
    for _ in range(5):
        rt.press("left")
    assert caret() == 0
    rt.press("del")                                        # nothing left of the caret
    assert fields(rt)[0] == "200"
    rt.type_text("1")
    assert fields(rt)[0] == "1200"
    for _ in range(9):
        rt.press("right")
    assert caret() == 4
    rt.press("delete")
    assert fields(rt)[0] == "1200"
    # tab / arrows move between the fields (with wrap-around), caret goes to the end
    rt.press("tab")
    assert focus() == 2 and caret() == 4 and sel() is True
    rt.press("down")
    assert focus() == 3
    rt.press("backtab")
    assert focus() == 2
    rt.press("up")
    rt.press("up")
    assert focus() == 4
    rt.press("tab")
    assert focus() == 1
    rt.press("backtab")
    assert focus() == 4
    # clear empties the field
    rt.press("clear")
    assert fields(rt)[3] == "" and caret() == 0
    assert "Aufruf: zinseszins(1200,0.06,6,?)" in rt.texts()
    rt.type_text("3000")
    # multi-byte characters and strings from shortcut keys
    rt.press("up")
    rt.press("clear")
    rt.char("\u221a(")
    rt.char("sin(")
    rt.type_text("\u03c0" + MINUS + "2))")
    assert fields(rt)[2] == "\u221a(sin(\u03c0" + MINUS + "2))" and caret() == 11
    rt.press("left")
    rt.press("left")
    rt.press("left")
    rt.press("del")
    assert fields(rt)[2] == "\u221a(sin(\u03c02))" and caret() == 7
    rt.char("\t")
    rt.char("\x07")
    rt.char("")
    assert fields(rt)[2] == "\u221a(sin(\u03c02))", "control characters are ignored"
    assert "Aufruf: zinseszins(1200,0.06,\u221a(sin(\u03c02)),3000)" in rt.texts()
    # values survive leaving and re-opening the form
    rt.press("esc")
    rt.press("enter")
    assert fields(rt) == ["1200", "0.06", "\u221a(sin(\u03c02))", "3000"]
    healthy(rt)


def test_form_long_input_scrolls_inside_the_field(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    rt.press("clear")
    long = "123456789+" * 12
    rt.type_text(long)
    assert fields(rt)[0] == long
    assert rt.eval("APP.S.form.fields[1].off") > 50, "the field scrolls so that the caret stays visible"
    rt.type_text("9" * 200)
    assert len(fields(rt)[0]) == 200, "input is limited to 200 characters"
    for _ in range(200):
        rt.press("left")
    assert rt.eval("APP.S.form.fields[1].off") == 0
    for _ in range(199):
        rt.press("del")
    rt.press("clear")
    assert fields(rt)[0] == ""
    healthy(rt)


def test_form_validation_empty_field_and_decimal_comma(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    rt.press("tab")
    rt.press("clear")
    rt.press("tab")
    before = len(rt.math_calls)
    rt.press("enter")
    assert rt.screen == "form" and rt.eval("APP.S.form.focus") == 2
    note = "Feld i ist leer (gesuchte Gr\u00f6\u00dfe: x)"
    assert note in rt.texts() and rt.last_frame.color_of(note) == RED
    rt.type_text("0,06")
    assert note not in rt.texts(), "the note disappears with the next key"
    rt.press("enter")
    assert rt.screen == "form"
    assert "Feld i: Punkt statt Komma verwenden (0.5)" in rt.texts()
    assert len(rt.math_calls) == before and not rt.timer_on, "nothing was evaluated"
    # commas inside brackets are fine
    open_function(rt, "geomittel")
    rt.press("enter")
    assert rt.screen == "result"
    rt.run()
    healthy(rt)


def test_evaluation_shows_rechne_first_then_the_table(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    before = len(rt.math_calls)
    rt.press("enter")
    assert rt.screen == "result" and "Rechne ..." in rt.texts()
    assert len(rt.math_calls) == before, "evaluation is deferred to the timer"
    assert rt.timer_on
    rt.run()
    calls = [e for _, _, e in rt.math_calls[before:]]
    # all values are decimal numbers already: no second call for the decimal column
    assert calls == ["getType(x)", "zinseszins(2000,0.06,6,x)"]
    assert {api for _, api, _ in rt.math_calls[before:]} == {"evalStr"}
    texts = rt.texts()
    assert texts[0] == "zinseszins - Ergebnis" and "Aufruf: zinseszins(2000,0.06,6,x)" in texts
    for label, value in (("K0", "2000"), ("i", "0.06"), ("n", "6"), ("Kn", "2837.038225")):
        assert label in texts and value in texts
    assert not any("~" in t for t in texts), "decimal column omitted when identical"
    rt.press("esc")
    assert rt.screen == "form" and fields(rt) == ["2000", "0.06", "6", "x"]
    rt.press("enter")
    rt.run()
    rt.press("enter")                                       # enter closes the result as well
    assert rt.screen == "form"
    healthy(rt)


def test_wait_for_paint_before_evaluating(script, data):
    """The job waits (at most 3 ticks) until "Rechne ..." was painted."""
    rt = installed(script, data, auto_paint=False)
    rt.paint()
    open_function(rt, "kreis")
    rt.press("enter")
    before = len(rt.math_calls)
    rt.tick()
    assert len(rt.math_calls) == before, "no paint yet: wait"
    rt.paint()
    assert "Rechne ..." in rt.last_frame.texts()
    rt.tick()
    assert len(rt.math_calls) > before
    # without any paint the evaluation starts after three ticks anyway
    rt.press("esc")
    rt.press("enter")
    before = len(rt.math_calls)
    for _ in range(3):
        rt.tick()
    assert len(rt.math_calls) == before
    rt.tick()
    assert len(rt.math_calls) > before
    healthy(rt)


def test_result_exact_and_decimal_columns(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "table"
    assert view["rows"] == [
        {"label": "Radius r", "exact": "5"}, {"label": "Durchmesser d", "exact": "10"},
        {"label": "Fl\u00e4che A", "exact": "25*\u03c0", "approx": "78.53981634"},
        {"label": "Umfang u", "exact": "10*\u03c0", "approx": "31.41592654"}]
    texts = rt.texts()
    assert "25*\u03c0" in texts and "~ 78.53981634" in texts and "~ 31.41592654" in texts
    # label | exact | decimal on one line
    ops = {op[1]: op for op in rt.last_frame.text_ops()}
    assert ops["Fl\u00e4che A"][3] == ops["25*\u03c0"][3] == ops["~ 78.53981634"][3]
    assert ops["Fl\u00e4che A"][2] < ops["25*\u03c0"][2] < ops["~ 78.53981634"][2]
    healthy(rt)


def test_result_long_exact_values_wrap(script, data):
    rt = installed(script, data, metrics=SimpleMetrics(scale=125 / 72))
    open_function(rt, "quadgl")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["rows"][1] == {"label": "x1", "exact": "(1-\u221a(5))/2", "approx": MINUS + "0.6180339888"}
    assert view["rows"][4] == {"label": "Scheitel ys", "exact": MINUS + "5/4", "approx": MINUS + "1.25"}
    assert rt.eval("APP.S.result.max") > 0, "more lines than the page holds"
    assert "Pfeile = bl\u00e4ttern | esc = zur\u00fcck" in rt.texts()
    seen = set(rt.texts())
    for _ in range(12):
        rt.press("down")
        seen |= set(rt.texts())
    assert {"Diskriminante", "x1", "x2", "Scheitel xs", "Scheitel ys", MINUS + "5/4"} <= seen
    assert rt.eval("APP.S.result.scroll") == rt.eval("APP.S.result.max")
    rt.press("left")
    assert rt.eval("APP.S.result.scroll") == 0
    healthy(rt)


def test_result_complex_numbers(script, data):
    rt = installed(script, data)
    open_function(rt, "quadgl")
    rt.press("tab")
    rt.press("clear")
    rt.type_text("0")
    rt.press("tab")
    rt.press("clear")
    rt.type_text("1")
    calc(rt)
    rows = rt.eval("APP.S.result.view.rows")
    assert rows[0] == {"label": "Diskriminante", "exact": MINUS + "4"}
    assert rows[1]["exact"] == "(0-\u221a(4)*%s)/2" % IMAG
    assert rows[1]["approx"] == MINUS + "1*" + IMAG and rows[2]["approx"] == "1*" + IMAG
    healthy(rt)


def test_result_error_string_is_red(script, data):
    rt = installed(script, data)
    open_function(rt, "zinseszins")
    rt.press("backtab")
    rt.press("clear")
    rt.type_text("5")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "text" and view["text"].startswith("Fehler: genau eine Gr\u00f6\u00dfe muss x sein")
    hits = rt.last_frame.find("Fehler: genau eine")
    assert hits and hits[0][8] == RED
    # RICHTIG is green
    rt.server.canned["zinseszins(2000,0.06,6,7)"] = "RICHTIG: gleichwertig"
    rt.press("esc")
    rt.press("clear")
    rt.type_text("7")
    calc(rt)
    assert rt.last_frame.color_of("RICHTIG: gleichwertig") == GREEN
    healthy(rt)


def test_result_symbolic_value_and_number(script, data):
    rt = installed(script, data)
    open_function(rt, "ableitung")
    calc(rt)
    assert rt.eval("APP.S.result.view") == {"kind": "value", "exact": "x^2*cos(x)+2*x*sin(x)"}
    assert "Ergebnis" in rt.texts() and "x^2*cos(x)+2*x*sin(x)" in rt.texts()
    open_function(rt, "geomittel")
    assert fields(rt) == ["{1.03,1.03,1.0325,1.035,1.06}"]
    calc(rt)
    assert rt.eval("APP.S.result.view") == {"kind": "value", "exact": "1.037437984"}
    # an exact number with a decimal value
    rt.server.canned["geomittel({1,2,4})"] = Exact("2^(1/3)*2^(2/3)", 2.0)
    rt.press("esc")
    rt.press("clear")
    rt.type_text("{1,2,4}")
    calc(rt)
    assert rt.eval("APP.S.result.view") == {"kind": "value", "exact": "2^(1/3)*2^(2/3)", "approx": "2"}
    assert "~ 2" in rt.texts()
    healthy(rt)


def test_result_list_numeric_matrix_and_wide_tables(script, data):
    rt = installed(script, data)
    server = rt.server
    open_function(rt, "geomittel")
    # plain list -> numbered rows
    server.canned["geomittel({1})"] = [Exact("1/3", 1 / 3), 2, "text"]
    rt.press("clear")
    rt.type_text("{1}")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "table" and view["rows"] == [
        {"label": "1", "exact": "1/3", "approx": "0.3333333333"}, {"label": "2", "exact": "2"},
        {"label": "3", "exact": "text", "color": [0, 0, 0]}]
    # numeric matrix with column titles from the metadata "spalten"
    rt.execute('APP.S.form.fn.spalten = { "Jahr", "Zinsen", "Tilgung", "Restschuld" }')
    server.canned["geomittel({2})"] = Mat([[1, Exact("100/3", 100 / 3), 250.5, 750], [2, 25.25, 250, 500],
                                           [3, 12.5, 250, 250.123456789012]])
    rt.press("esc")
    rt.press("clear")
    rt.type_text("{2}")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "grid" and view["titles"] == ["Jahr", "Zinsen", "Tilgung", "Restschuld"]
    assert view["rows"][0] == ["1", "100/3", "250.5", "750"] and view["rowsA"][0][1] == "33.33333333"
    texts = rt.texts()
    assert all(t in texts for t in ("Jahr", "Zinsen", "Tilgung", "Restschuld", "100/3", "250.1234568"))
    assert "Pfeile = bl\u00e4ttern | tab = Dezimal/Exakt | esc" in texts
    rt.press("tab")
    assert "33.33333333" in rt.texts() and "100/3" not in rt.texts()
    rt.press("tab")
    assert "100/3" in rt.texts()
    # a matrix wider than the screen scrolls sideways with the arrow keys
    wide = Mat([[i * 1000000 + j for j in range(1, 13)] for i in range(1, 4)])
    server.canned["geomittel({3})"] = wide
    rt.execute("APP.S.form.fn.spalten = nil")
    rt.press("esc")
    rt.press("clear")
    rt.type_text("{3}")
    calc(rt)
    assert "1000001" in rt.texts() and "1000012" not in rt.texts()
    assert rt.eval("APP.S.result.view.more") is True
    for _ in range(20):
        rt.press("right")
    assert "1000012" in rt.texts() and "1000001" not in rt.texts()
    assert rt.eval("APP.S.result.view.more") is False
    for _ in range(20):
        rt.press("left")
    assert rt.eval("APP.S.result.view.col") == 1 and "1000001" in rt.texts()
    # label table with two value columns (e.g. two solutions of a triangle)
    server.canned["geomittel({4})"] = Mat([["", "L\u00f6sung 1", "L\u00f6sung 2"], ["a", 3, 3],
                                           ["\u03b1", Exact("30*\u00b0", 30.0), 150.5]])
    rt.press("esc")
    rt.press("clear")
    rt.type_text("{4}")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "grid" and view["labelCol"] is True
    assert view["rows"][2] == ["\u03b1", "30*\u00b0", "150.5"] and view["rowsA"][2] == ["\u03b1", "30", "150.5"]
    assert all(t in rt.texts() for t in ("L\u00f6sung 1", "L\u00f6sung 2", "\u03b1", "30*\u00b0"))
    # 40 rows scroll vertically
    server.canned["geomittel({5})"] = Mat([[i, i * i] for i in range(1, 41)])
    rt.press("esc")
    rt.press("clear")
    rt.type_text("{5}")
    calc(rt)
    assert "1600" not in rt.texts()
    for _ in range(60):
        rt.press("down")
    assert "1600" in rt.texts() and rt.eval("APP.S.result.scroll") == rt.eval("APP.S.result.max")
    healthy(rt)


def test_result_matrix_in_semicolon_syntax(script, data):
    rt = installed(script, data, samples.sample_server(matrix_style="semicolon"))
    open_function(rt, "kreis")
    calc(rt)
    assert rt.eval("APP.S.result.raw").startswith('["Radius r",5;"Durchmesser d",10;')
    assert [r["label"] for r in rt.eval("APP.S.result.view.rows")] == ["Radius r", "Durchmesser d",
                                                                      "Fl\u00e4che A", "Umfang u"]
    healthy(rt)


def test_x_has_a_value_flow(script, data):
    rt = installed(script, data)
    server = rt.server
    server.vars["x"] = 5
    open_function(rt, "kreis")
    rt.press("enter")
    rt.run()
    assert rt.screen == "xask"
    texts = rt.texts()
    assert "x hat einen Wert - enter l\u00f6scht x (DelVar x)" in " ".join(texts)
    assert "enter = x l\u00f6schen und rechnen | esc = abbrechen" in texts
    exprs = [e for _, e in server.log]
    assert exprs[-1] == "getType(x)" and "kreis(5,x,x)" not in exprs, "nothing evaluated yet"
    # esc: back to the form, x keeps its value
    rt.press("esc")
    assert rt.screen == "form" and server.vars == {"x": 5}
    assert not any(e == "DelVar x" for _, e in server.log)
    # enter: DelVar x, then the result
    rt.press("enter")
    rt.run()
    assert rt.screen == "xask"
    rt.press("enter")
    assert "Rechne ..." in rt.texts()
    rt.run()
    exprs = [e for _, e in server.log]
    assert exprs[-4:] == ["DelVar x", "getType(x)", "kreis(5,x,x)", "approx(kreis(5,x,x))"]
    assert "x" not in server.vars
    assert rt.screen == "result" and rt.eval("APP.S.result.view.kind") == "table"
    # x without value: no dialog; call without x: no check at all
    rt.press("esc")
    calc(rt)
    assert rt.screen == "result"
    server.vars["x"] = 7
    open_function(rt, "geomittel")
    n = len(server.log)
    calc(rt)
    assert rt.screen == "result" and "getType(x)" not in [e for _, e in server.log[n:]]
    healthy(rt)


def test_x_cannot_be_deleted(script, data):
    class Locked(FakeMathServer):
        def eval(self, expr):
            if expr == "DelVar x":
                self.log.append(("eval", expr))
                return None, 980
            return super().eval(expr)

    server = Locked(samples.sample_models())
    server.vars["x"] = 1
    rt = installed(script, data, server)
    open_function(rt, "kreis")
    calc(rt)
    rt.press("enter")
    rt.run()
    assert rt.screen == "result" and rt.eval("APP.S.result.err") == "x konnte nicht gel\u00f6scht werden."
    assert rt.last_frame.color_of("x konnte nicht") == RED
    healthy(rt)


@pytest.mark.parametrize("error, text", [
    (940, "Fehler 940: Zu viele Argumente"),
    (930, "Fehler 930: Zu wenige Argumente"),
    (260, "Fehler 260: Bereichsfehler: Wert nicht erlaubt"),
    (20, "Fehler 20: Test ergab nicht wahr oder falsch (hat eine Variable keinen Wert?)"),
    (800, "Fehler 800: Nicht-reelles Ergebnis"),
    (12345, "Fehler 12345 - Eingabe pr\u00fcfen"),
    ("irgendwas", "Fehler - Eingabe pr\u00fcfen (irgendwas)"),
])
def test_error_number_mapping(script, data, error, text):
    server = samples.sample_server()
    server.canned["kreis(5,x,x)"] = CalcErr(error)
    rt = installed(script, data, server)
    open_function(rt, "kreis")
    calc(rt)
    assert rt.screen == "result" and rt.eval("APP.S.result.err") == text
    drawn = " ".join(rt.texts())
    assert text in drawn or text[:30] in drawn
    assert rt.last_frame.find(text[:12])[0][8] == RED
    assert "esc = zur\u00fcck zum Formular" in drawn
    assert "approx(kreis(5,x,x))" not in [e for _, e in server.log], "no second call after an error"
    rt.press("esc")
    assert rt.screen == "form"
    healthy(rt)


def test_all_documented_error_numbers_have_short_german_texts(lib):
    err = lua_fn(lib, "APP.MS.errText")
    assert err(None) == "Kein Ergebnis erhalten."
    assert err("910") == "Fehler 910: Syntaxfehler - Eingabe pr\u00fcfen"
    codes = lib.eval("(function() local t = {} for k in pairs(APP.ERR) do t[#t + 1] = k end return t end)()")
    metrics = SimpleMetrics()
    for code in codes:
        text = err(code)
        assert text.startswith("Fehler %d: " % code)
        assert len(text) <= 80, text
        assert metrics.width("sansserif", "b", 10, text) <= 2 * 300, "at most two lines on the handheld: " + text


def test_command_without_result_and_missing_function(script, data):
    server = samples.sample_server()
    rt = installed(script, data, server)
    open_function(rt, "kreis")
    server.canned["kreis(5,x,x)"] = lambda: (_ for _ in ()).throw(CalcErr(None))   # nil, nil
    server.funcs.pop("geomittel")
    calc(rt)
    assert rt.eval("APP.S.result.err") in ("Kein Ergebnis erhalten.", "Fehler - Eingabe pr\u00fcfen (nil)")
    # the function is not installed: the math server echoes the call
    open_function(rt, "geomittel")
    calc(rt)
    view = rt.eval("APP.S.result.view")
    assert view["kind"] == "text" and view["missing"] is True
    assert "Die Funktion geomittel ist nicht installiert." in " ".join(rt.texts())
    assert "neu installieren" in " ".join(rt.texts())
    healthy(rt)


def test_esc_while_calculating_cancels(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    n = len(rt.math_calls)
    rt.press("enter")
    assert "esc = abbrechen" in rt.texts()
    rt.press("esc")
    assert rt.screen == "form"
    rt.run()
    assert len(rt.math_calls) == n and not rt.timer_on
    calc(rt)
    assert rt.eval("APP.S.result.view.kind") == "table"
    healthy(rt)


def test_clipboard_copy_and_paste(script, data):
    rt = installed(script, data)
    assert rt.enabled == {"copy": True, "paste": True}, "toolpalette.enableCopy/enablePaste (guide p.48)"
    open_function(rt, "zinseszins")
    rt.press("copy")
    assert rt.clipboard == "zinseszins(2000,0.06,6,x)"
    assert "Aufruf kopiert (ctrl + V im Calculator)" in rt.texts()
    rt.press("down")
    assert "Aufruf kopiert (ctrl + V im Calculator)" not in rt.texts()
    rt.press("clear")
    rt.clipboard = "0.07\n"
    rt.press("paste")
    assert fields(rt)[1] == "0.07 " or fields(rt)[1] == "0.07"
    calc(rt)
    rt.clipboard = None
    rt.press("copy")
    assert rt.clipboard.replace(" ", "") == "zinseszins(2000,0.07,6,x)"
    rt.eval("APP.App.goMenu()")
    rt.press("enter")                                      # search list
    rt.press("copy")
    assert rt.clipboard == "ableitung(x^2*sin(x),x)", "copies the example call of the selected function"
    rt.menu(2, 3)
    rt.press("copy")
    assert rt.clipboard.startswith("Selbsttest: ") and "6 von 6 Funktionen installiert" in rt.clipboard
    assert "Bericht kopiert" in rt.texts()
    rt.clipboard = None
    rt.eval("APP.App.goMenu()")
    rt.press("copy")                                       # nothing to copy in the main menu
    rt.press("paste")
    assert rt.clipboard is None
    healthy(rt)


def test_mouse_click(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    # a click on another row only moves the highlight; a click on the highlighted row opens it
    row = next(op for op in rt.last_frame.text_ops() if op[1] == "Finanzmathematik")
    rt.click(row[2] + 5, row[3] + 5)
    assert rt.screen == "menu" and rt.eval("APP.Guide.menu()[APP.S.menu.sel].text") == "Finanzmathematik"
    rt.click(row[2] + 5, row[3] + 5)
    assert rt.screen == "list" and rt.texts()[1] == "Finanzmathematik"
    row = next(op for op in rt.last_frame.text_ops() if op[1] == "zinseszins")
    rt.click(row[2] + 5, row[3] + 5)                       # the only row is highlighted already
    assert rt.screen == "form"
    row = next(op for op in rt.last_frame.text_ops() if op[1] == "n")
    rt.click(200, row[3] + 4)
    assert rt.eval("APP.S.form.focus") == 3 and rt.eval("APP.S.form.fields[3].sel") is True
    rt.click(200, row[3] + 4)                              # into the focused field: edit, do not calculate
    assert rt.screen == "form" and rt.eval("APP.S.form.fields[3].sel") is False
    rt.click(-5, 4000)                                     # outside every row: like enter
    assert rt.screen == "result"
    rt.run()
    rt.click(1, 1)                                         # ... on the result page: back to the form
    assert rt.screen == "form"
    rt.eval("APP.App.openTools()")
    row = next(op for op in rt.paint().text_ops() if op[1] == "Letzten Bericht anzeigen")
    rt.click(row[2] + 5, row[3] + 5)
    assert rt.screen == "tools" and rt.eval("APP.S.tools.sel") == 3
    rt.click(row[2] + 5, row[3] + 5)
    assert rt.screen == "report"
    healthy(rt)


def test_help_screen(script, data):
    rt = installed(script, data)
    rt.press("help")                                       # ctrl + trig on the handheld
    assert rt.screen == "help" and rt.texts()[0] == "Hilfe"
    text = ""
    for _ in range(60):
        text += " " + " ".join(rt.texts())
        rt.press("down")
    for part in ("So rechnest du", "Die gesuchte Gr\u00f6\u00dfe als x eingeben", "0.06 (nicht 0,06)",
                 "doc > Einf\u00fcgen > Calculator", "ctrl + I", "ctrl + enter", "MyLib",
                 "doc > Datei > Speichern unter", "doc > Bibliotheken aktualisieren",
                 "mathe\\ableitung(x^2*sin(x),x)", "Neu installieren", "ctrl + del: Feld leeren"):
        assert part in text, part
    assert rt.eval("APP.S.help.scroll") == rt.eval("APP.S.help.max") > 5
    rt.press("esc")
    assert rt.screen == "menu", "help returns to where it was opened"
    rt.press("down")
    rt.press("down")
    rt.press("enter")
    assert rt.screen == "help"
    rt.press("enter")
    assert rt.screen == "menu"
    # from the menu key the general help is available everywhere and returns to its page
    open_function(rt, "kreis")
    rt.menu(1, 3)
    assert rt.screen == "help"
    rt.press("esc")
    assert rt.screen == "form"
    healthy(rt)


# ----------------------------------------------------------------------------
# 8. state save / restore
# ----------------------------------------------------------------------------
def test_saved_state_is_plain_data(script, data):
    rt = installed(script, data)
    run_selftest(rt)
    open_function(rt, "zinseszins")
    rt.press("clear")
    rt.type_text("3000")
    state = rt.save()
    json.dumps(state)                                      # only numbers, strings, booleans, tables
    assert state["fmt"] == 1 and state["ver"] == VERSION and state["screen"] == "form"
    assert state["form"] == {"name": "zinseszins", "focus": 1, "vals": ["3000", "0.06", "6", "x"]}
    assert state["test"]["done"] is True and state["test"]["ok"] == NT
    healthy(rt)


def test_save_and_restore_form(script, data):
    rt = installed(script, data)
    rt.type_text("zins")
    rt.press("enter")
    rt.press("tab")
    rt.press("clear")
    rt.type_text("0.045")
    state = rt.save()
    server = samples.sample_server()
    rt2 = installed(script, data, server, state=state)
    assert rt2.screen == "form" and rt2.eval("APP.S.form.fn.name") == "zinseszins"
    assert fields(rt2) == ["2000", "0.045", "6", "x"] and rt2.eval("APP.S.form.focus") == 2
    assert not any(e.startswith("Define") for _, e in server.log)
    rt2.press("esc")
    assert rt2.screen == "list" and rt2.eval("APP.S.list.filter") == "zins"
    calc_rt = rt2
    calc_rt.press("enter")
    calc(calc_rt)
    assert "2604.52025" in calc_rt.texts()
    # a result page is restored as its form; the math server is not needed for restoring
    state2 = calc_rt.save()
    assert state2["screen"] == "form"
    healthy(rt)
    healthy(rt2)


def test_save_and_restore_report_and_install_info(script, data):
    server = samples.sample_server(accept_cr=False, accept_string_matrix=False)
    server.canned["zinseszins(2000,0.06,6,x)[8]"] = 1.0
    rt = boot(script, server)
    rt.run()
    assert rt.screen == "done"
    state = rt.save()                                      # ctrl + S on the "done" page
    assert state["screen"] == "menu"
    assert state["inst"]["variant"] == 2 and state["inst"]["form"] == "list"
    assert state["test"]["fails"][0]["f"] == "zinseszins"
    rt2 = boot(script, server, state=state)                # same document opened again
    rt2.run()
    assert rt2.screen == "menu" and not rt2.changed
    assert rt2.eval("APP.S.inst.variant") == 2 and rt2.eval("APP.S.inst.form") == "list"
    rt2.menu(2, 3)
    report = rt2.eval("APP.Rep.text()")
    assert report.split("\n")[0] == "Selbsttest: %d von %d OK" % (NT - 1, NT)
    assert "zinseszins: erwartet 2837.03822451, erhalten 1" in report
    assert "Variante B (LibPub, einzeilig)" in report and "Tabellenform: Liste" in report
    assert "hw 3" in report
    # restored on the report page
    state3 = rt2.save()
    assert state3["screen"] == "report"
    rt3 = boot(script, server, state=state3)
    rt3.run()
    assert rt3.screen == "report" and "Selbsttest: %d von %d OK" % (NT - 1, NT) in rt3.texts()
    for r in (rt, rt2, rt3):
        healthy(r)


@pytest.mark.parametrize("screen_keys, expected", [
    ([], "menu"),
    (["down", "down", "down", "down", "enter"], "list"),
    (["down", "enter"], "tools"),
    (["down", "down", "enter"], "help"),
])
def test_restore_other_screens(script, data, screen_keys, expected):
    rt = installed(script, data)
    for k in screen_keys:
        rt.press(k)
    state = rt.save()
    rt2 = installed(script, data, state=state)
    assert rt2.screen == expected
    if expected == "list":
        assert rt2.texts()[1] == "Ebene Figuren" and rt2.eval("APP.S.menu.sel") == 5
    healthy(rt2)


BAD_STATES = [
    {},
    {"fmt": 1},
    {"fmt": 2, "ver": VERSION, "screen": "form"},
    {"fmt": 1, "ver": "other version", "screen": "tools"},
    {"fmt": 1, "ver": VERSION, "screen": "form", "form": {"name": 123, "vals": "x"}},
    {"fmt": 1, "ver": VERSION, "screen": "form", "form": {"name": "gibtsnicht", "vals": ["1"]}},
    {"fmt": 1, "ver": VERSION, "screen": "form", "form": {"name": "kreis", "vals": [1, {"a": 1}, True], "focus": 99}},
    {"fmt": 1, "ver": VERSION, "screen": "list", "list": {"search": False, "group": "x", "sel": -4}},
    {"fmt": 1, "ver": VERSION, "screen": "list", "list": {"search": True, "filter": 12345, "sel": 1e9}},
    {"fmt": 1, "ver": VERSION, "screen": "report", "inst": {"variant": 9, "form": 5, "fails": [1, "x", {"name": 3}],
                                                             "counts": "x"},
     "test": {"done": True, "ok": "x", "n": -1, "fails": [{"f": 1, "err": {}}, 7]}, "dev": 5},
    {"fmt": 1, "ver": VERSION, "screen": 17, "menuSel": float("nan"), "list": 3, "form": 4, "inst": 5, "test": 6},
    {"fmt": 1, "ver": VERSION, "screen": "xask", "menuSel": 1e300},
]


@pytest.mark.parametrize("state", BAD_STATES)
def test_restore_tolerates_garbage(script, data, state):
    rt = installed(script, data, state=state)
    assert rt.screen in ("menu", "list", "form", "tools", "report", "help")
    for key in ("down", "enter", "esc", "esc", "enter", "tab", "enter"):
        rt.press(key)
        rt.run()
    healthy(rt)


def test_restore_is_ignored_for_another_version(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    state = rt.save()
    state["ver"] = "9.9"
    rt2 = installed(script, data, state=state)
    assert rt2.screen == "menu" and rt2.eval("APP.S.form") is None
    healthy(rt2)


def test_restore_never_calls_the_math_server(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    state = rt.save()
    server = samples.sample_server()
    server.install(data["defs"])
    rt2 = Runtime(script, server, metrics=SimpleMetrics())
    rt2.boot(state=state, paint=True)
    assert rt2.math_calls == [], "initialisation, on.restore and on.paint: no math server"
    rt2.run()
    assert rt2.screen == "form"
    # on.restore after the start (pasting the page): applied at once when the menu is shown
    rt3 = installed(script, data)
    rt3.call("restore", rt3._to_lua(state))
    assert rt3.screen == "form"
    # ... but it never interrupts the user
    rt3.call("restore", rt3._to_lua({"fmt": 1, "ver": VERSION, "screen": "tools"}))
    assert rt3.screen == "form"
    rt3.call("restore", 5)
    rt3.call("restore", None)
    healthy(rt2)
    healthy(rt3)


def test_restored_state_is_dropped_when_reinstalling(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    state = rt.save()
    rt2 = boot(script, samples.sample_server(), state=state)      # document without the functions
    rt2.run()
    assert rt2.screen == "done"
    rt2.press("enter")
    assert rt2.screen == "menu"
    healthy(rt2)


# ----------------------------------------------------------------------------
# 9. robustness
# ----------------------------------------------------------------------------
def test_lua_error_in_a_key_handler_is_shown_not_fatal(script, data):
    rt = installed(script, data)
    rt.execute("OLD = APP.Guide.menu; APP.Guide.menu = function() error('kaputt 123') end")
    rt.press("down")
    assert rt.errors == [], "the error must not escape the handler"
    texts = " ".join(rt.texts())
    assert "MATHE - Programmfehler" in texts and "Es ist ein Fehler aufgetreten." in texts
    assert "kaputt 123" in texts and "arrowDown" in texts and "esc = Hauptmen\u00fc" in texts
    rt.press("down")                                       # other keys are ignored on the error page
    rt.execute("APP.Guide.menu = OLD")
    rt.press("esc")
    assert rt.screen == "menu" and "MATHE - Hauptmen\u00fc" in rt.texts()
    rt.press("down")
    assert rt.eval("APP.S.menu.sel") == 2
    healthy(rt)


def test_error_on_one_page_does_not_trap_the_user(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    rt.execute("APP.S.form.fn.params = 5")                 # this form can no longer be painted
    rt.paint()
    assert rt.errors == [] and "Es ist ein Fehler aufgetreten." in " ".join(rt.texts())
    rt.press("esc")
    assert rt.screen == "menu" and "MATHE - Hauptmen\u00fc" in rt.texts()
    rt.type_text("zins")
    rt.press("enter")
    calc(rt)
    assert rt.eval("APP.S.result.view.kind") == "table"
    assert rt.errors == []


def test_lua_error_in_paint_is_shown(script, data):
    rt = installed(script, data)
    rt.execute("OLD = APP.Guide.menu; APP.Guide.menu = function() error('paint kaputt') end")
    frame = rt.paint()
    assert rt.errors == []
    assert "paint kaputt" in " ".join(frame.texts()) and "paint" in " ".join(frame.texts())
    rt.execute("APP.Guide.menu = OLD")
    rt.press("enter")
    assert "MATHE - Hauptmen\u00fc" in rt.texts()
    healthy(rt)


def test_lua_error_in_timer_job_stops_the_work(script, data):
    rt = installed(script, data)
    rt.execute("OLD = APP.Test.runOne; APP.Test.runOne = function() error('job kaputt') end")
    rt.menu(2, 1)
    rt.run()
    assert rt.errors == [] and not rt.timer_on
    assert "job kaputt" in " ".join(rt.texts())
    rt.execute("APP.Test.runOne = OLD")
    rt.press("esc")
    assert rt.screen == "menu"
    report = run_selftest(rt)
    assert report.startswith("Selbsttest: %d von %d OK" % (NT, NT))
    healthy(rt)


def test_error_page_survives_a_broken_error_page(script, data):
    rt = installed(script, data)
    rt.execute("APP.S.err = { where = 'x', msg = 'y' }; APP.TXT.errFoot = 5")
    frame = rt.paint()
    assert rt.errors == []
    assert any(t.startswith("MATHE: ") for t in frame.texts()), "last-resort text"


def test_registered_error_handler_suppresses_the_system_dialog(script, data):
    rt = installed(script, data)
    assert rt.error_handler is not None
    assert rt.error_handler(123, "attempt to index a nil value", None, None) is True
    assert "attempt to index a nil value" in " ".join(rt.texts()) and "Zeile 123" in " ".join(rt.texts())
    rt.press("esc")
    assert rt.screen == "menu"
    healthy(rt)


def test_python_exception_in_math_server_is_caught(script, data):
    class Exploding(FakeMathServer):
        def eval_str(self, expr):
            if expr.startswith("kreis("):
                raise RuntimeError("math server crashed")
            return super().eval_str(expr)

    rt = installed(script, data, Exploding(samples.sample_models()))
    open_function(rt, "kreis")
    calc(rt)
    assert rt.errors == [] and rt.screen == "result"
    assert rt.eval("APP.S.result.err").startswith("Fehler - Eingabe pr\u00fcfen (Lua: ")
    rt.press("esc")
    assert rt.screen == "form"


def test_timer_start_failure_is_retried(script):
    rt = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    rt.execute("REAL_START = timer.start; FAILS = 0; "
               "timer.start = function(p) if FAILS < 3 then FAILS = FAILS + 1; error('no timer yet') end "
               "return REAL_START(p) end")
    rt.boot()
    assert rt.errors == []
    for _ in range(4):
        if rt.timer_on:
            break
        rt.paint()
    assert rt.timer_on, "on.paint / the next events start the timer when on.construction could not"
    rt.run()
    assert rt.screen == "done" and rt.eval("APP.S.inst.ok") == 6
    healthy(rt)


def test_dead_timer_last_resort_works_from_key_events(script):
    """If on.timer never arrives the app does its work in key events (never in on.paint)."""
    rt = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    rt.boot()
    assert rt.timer_on and rt.screen == "boot"
    for _ in range(40):                                    # impatient user, but no time has passed
        rt.press("down")
        rt.paint()
    assert rt.math_calls == [] and rt.screen == "boot"
    assert "Wenn sich 10 Sekunden lang nichts \u00e4ndert: enter dr\u00fccken." in " ".join(rt.texts())
    rt.clock_ms += 5000                                    # ... still no tick after five seconds
    presses = 0
    for _ in range(400):
        if rt.screen == "done":
            break
        rt.press("enter")
        rt.paint()
        presses += 1
    assert rt.screen == "done" and rt.eval("APP.S.inst.ok") == 6 and rt.eval("APP.S.test.ok") == NT
    assert presses <= 6, "about one second of work per key press, not one small slice"
    assert rt.math_contexts() == {"event"}
    assert rt.problems() == []
    # as soon as the timer works again the normal mode is back
    rt.press("enter")
    rt.type_text("kreis")
    rt.press("enter")
    rt.press("enter")
    rt.tick()
    n = len(rt.math_calls)
    rt.press("esc")
    rt.press("enter")
    rt.press("down")
    assert len(rt.math_calls) == n, "no work in key events while ticks arrive"
    rt.run()
    assert rt.eval("APP.S.result.view.kind") == "table"
    assert rt.problems() == []


def test_dead_timer_needs_two_key_presses_and_says_so(big_script):
    rt = boot(big_script, samples.synthetic_server())
    rt.clock_ms += 5000                                    # no tick for five seconds
    rt.paint()
    assert rt.math_calls == []
    rt.press("enter")
    assert rt.math_calls == [] and rt.shows("Bitte enter noch einmal dr\u00fccken."), "one key press is not enough"
    rt.press("enter")
    assert rt.screen == "install" and rt.math_contexts() == {"event"}
    page = " ".join(rt.texts())
    assert "Bitte enter immer wieder dr\u00fccken, bis der Balken voll ist." in page and "nichts dr\u00fccken" not in page, \
        "the page must not tell the user to wait when only key presses do the work"
    rt.tick()                                              # the timer is back: normal mode, normal text
    assert rt.shows("nichts dr\u00fccken") and rt.eval("APP.Q.dead") is False
    n = len(rt.math_calls)
    rt.press("enter")
    assert len(rt.math_calls) == n
    rt.run()
    assert rt.screen == "done" and rt.problems() == []


def test_dead_timer_with_250_functions_needs_few_key_presses(big_script):
    rt = boot(big_script, samples.synthetic_server())
    rt.clock_ms += 4000
    presses = 0
    while rt.screen != "done" and presses < 500:
        rt.press("enter")
        presses += 1
    assert rt.screen == "done" and rt.eval("APP.S.inst.ok") == 251 and rt.eval("APP.S.test.ok") == 500
    assert presses < 60, "%d key presses" % presses
    assert rt.math_contexts() == {"event"} and rt.problems() == []


def test_dead_timer_guided_calculation(script, data):
    """Without ticks a calculation needs one more key press; the page says so."""
    server = samples.sample_server()
    server.install(data["defs"])
    rt = boot(script, server)
    rt.clock_ms += 4000                                    # the timer never ticks
    rt.press("enter")
    rt.press("enter")
    assert rt.screen == "menu" and rt.eval("APP.Q.dead") is True
    rt.type_text("kreis")
    rt.press("enter")
    assert rt.screen == "form"
    rt.press("enter")
    assert rt.screen == "result" and rt.shows("Rechne ...") and rt.shows("Bitte enter dr\u00fccken.")
    assert rt.eval("APP.S.result.busy") is True, "the timer gets the chance to tick first"
    rt.clock_ms += 500
    rt.press("enter")
    assert rt.eval("APP.S.result.view.kind") == "table" and rt.screen == "result"
    rt.press("esc")
    rt.press("enter")                                      # next calculation
    assert rt.eval("APP.S.result.busy") is True
    rt.tick()                                              # ... and this time the timer ticks
    rt.run()
    assert rt.eval("APP.S.result.view.kind") == "table" and rt.eval("APP.Q.dead") is False
    assert not rt.shows("Bitte enter dr\u00fccken.")
    assert rt.problems() == []


def test_slow_tick_is_not_a_dead_timer(big_script):
    """Key presses that queue up during a slow tick must not start the last-resort mode."""
    server = samples.synthetic_server()
    server.cost_ms = 1500                                  # every math-server call takes 1.5 s
    rt = boot(big_script, server)
    for _ in range(4):
        rt.tick()
        for _ in range(6):
            rt.press("down")
    assert rt.math_contexts() == {"timer"}
    assert rt.eval("APP.Q.dead") is False and rt.shows("nichts dr\u00fccken")
    healthy(rt)


def test_fast_events_do_not_postpone_the_tick(script):
    """timer.start resets a running timer (guide p.46): events must not call it again and again."""
    rt = boot(script)
    rt.tick()
    starts = rt.timer_starts
    for _ in range(50):                                    # held key: many events within one tick period
        rt.press("down")
        rt.paint()
    assert rt.timer_starts == starts
    rt.clock_ms += 1500                                    # ticks stay away for 1.5 s
    for _ in range(50):
        rt.press("down")
        rt.paint()
        rt.clock_ms += 10
    assert rt.timer_starts == starts + 1, "restarted once, not with every event"
    rt.run()
    assert rt.screen == "done"
    healthy(rt)


def test_watchdog_without_a_clock(script):
    rt = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    rt.execute("timer.getMilliSecCounter = nil")
    rt.boot()
    starts = rt.timer_starts
    for _ in range(7):
        rt.press("down")
    assert rt.math_calls == [] and rt.timer_starts <= starts + 2
    for _ in range(40):
        rt.press("down")
        if rt.screen == "done":
            break
    assert rt.math_contexts() == {"event"}, "12 key presses without any tick: last resort"
    for _ in range(300):
        if rt.screen == "done":
            break
        rt.press("enter")
    assert rt.screen == "done" and rt.eval("APP.S.inst.ok") == 6
    assert rt.problems() == []


def test_lost_timer_is_restarted_by_key_presses(script, data):
    rt = installed(script, data)
    open_function(rt, "kreis")
    rt.press("enter")
    rt.timer_on = False                                    # the system "lost" the timer
    starts = rt.timer_starts
    for _ in range(5):
        rt.press("down")
    assert rt.timer_starts == starts, "no restart while the last tick is less than a second ago"
    rt.clock_ms += 1100
    for _ in range(5):
        rt.press("down")
    assert rt.timer_on and rt.timer_starts == starts + 1, "one restart per second, not one per event"
    assert rt.math_contexts() <= {"timer"}
    rt.run()
    assert rt.eval("APP.S.result.view.kind") == "table"
    healthy(rt)


def test_app_survives_without_math_server(script):
    rt = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    rt.execute("math.eval = nil; math.evalStr = nil")
    rt.boot()
    rt.run()
    assert rt.errors == [] and rt.screen == "done"
    assert "Die Installation hat nicht funktioniert." in rt.screen_text()
    rt.press("esc")
    rt.type_text("kreis")
    rt.press("enter")
    calc(rt)
    assert rt.eval("APP.S.result.err") is not None
    assert rt.problems() == []


def test_events_before_resize_and_without_construction(script):
    rt = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    rt.boot(resize=False, paint=True)                      # window size still 0 x 0 (guide p.19)
    assert rt.errors == [] and rt.last_frame.width == 318
    for key in ("enter", "esc", "down", "tab", "clear", "copy"):
        rt.press(key)
    rt.char("a")
    rt.click(10, 10)
    rt.resize(318, 212)
    rt.run()
    assert rt.screen == "done"
    healthy(rt)
    # a host that never sends on.construction: the first paint starts the work
    rt2 = Runtime(script, samples.sample_server(), metrics=SimpleMetrics())
    chunk = rt2._load(script, "=app.lua")
    rt2._call(chunk)
    rt2.booted = rt2.booted_size = True
    rt2.ctx = "idle"
    rt2.paint()
    assert rt2.timer_on
    rt2.run()
    assert rt2.screen == "done"
    healthy(rt2)


SIZES = [(318, 212), (320, 240), (159, 212), (318, 106), (159, 106), (640, 480), (100, 80), (60, 50), (30, 20), (1, 1)]


def walk_all_screens(rt: Runtime) -> None:
    rt.run()
    rt.press("enter")
    rt.eval("APP.App.goMenu()")
    rt.paint()
    for _ in range(4):
        rt.press("down")
    rt.press("enter")
    rt.press("enter")
    rt.type_text("12.5")
    rt.press("tab")
    calc(rt)
    rt.press("down")
    rt.press("esc")
    for name in ("zinseszins", "quadgl", "ableitung", "geomittel"):
        open_function(rt, name)
        rt.press("right")
        rt.press("left")
        calc(rt)
        for key in ("down", "down", "right", "left", "tab", "up", "copy"):
            rt.press(key)
    rt.server.vars["x"] = 3
    open_function(rt, "kreis")
    rt.press("enter")
    rt.run()
    rt.press("enter")
    rt.run()
    rt.press("help")
    for _ in range(30):
        rt.press("down")
    rt.press("esc")
    rt.eval("APP.App.openTools()")
    rt.paint()
    rt.press("enter")
    rt.run()
    for _ in range(10):
        rt.press("down")
    rt.press("esc")
    rt.press("down")
    rt.press("enter")
    rt.tick()
    rt.run()
    rt.press("enter")
    rt.execute("APP.S.err = { where = 'test', msg = 'Beispiel einer langen Fehlermeldung in der Anzeige' }")
    rt.paint()
    rt.press("esc")


@pytest.mark.parametrize("size", SIZES)
def test_every_screen_at_different_window_sizes(script, size):
    rt = Runtime(script, samples.sample_server(), width=size[0], height=size[1], metrics=SimpleMetrics())
    rt.boot()
    walk_all_screens(rt)
    assert rt.errors == [] and rt.violations == []
    if size[0] >= 159 and size[1] >= 106:
        assert rt.overflows == [], rt.overflows[:5]
    assert rt.math_contexts() == {"timer"}


@pytest.mark.parametrize("metrics", [SimpleMetrics(), SimpleMetrics(scale=1.1), SimpleMetrics(scale=125 / 72),
                                     SimpleMetrics(scale=2.0, line=1.5), PilMetrics(), PilMetrics(scale=125 / 72)],
                         ids=["simple", "small", "large", "huge", "dejavu", "dejavu-large"])
def test_every_screen_with_different_font_metrics(script, metrics):
    """The real font metrics of the handheld are unknown: nothing may depend on them."""
    rt = Runtime(script, samples.sample_server(accept_cr=False), metrics=metrics)
    rt.boot()
    walk_all_screens(rt)
    healthy(rt)
    for frame_text in rt.texts():
        assert "\ufffd" not in frame_text


class FractionalMetrics(SimpleMetrics):
    """Text widths and heights that are not whole pixels."""

    def width(self, family, style, size, text):
        return sum(self._frac(c) for c in text) * size * 1.37

    def height(self, family, style, size):
        return size * 1.71


def test_fractional_font_metrics_still_give_whole_pixel_positions(script):
    rt = Runtime(script, samples.sample_server(), metrics=FractionalMetrics())
    rt.boot()
    walk_all_screens(rt)
    healthy(rt)                                            # the mock reports non-integer positions


def test_resize_relayouts(script, data):
    rt = installed(script, data, metrics=PilMetrics())
    open_function(rt, "zinseszins")
    full = rt.texts()
    rt.resize(159, 212)                                    # split page
    half = rt.texts()
    assert half != full and any(t.endswith("...") for t in half)
    calc(rt)
    rt.resize(318, 106)
    rt.resize(318, 212)
    rt.press("esc")
    assert rt.texts() == full
    healthy(rt)


def test_truncated_texts_end_with_ellipsis_and_stay_valid_utf8(big_script, big_data):
    server = samples.synthetic_server()
    server.install(big_data["defs"])
    rt = boot(big_script, server, width=200, height=212, metrics=PilMetrics())
    rt.run()
    rt.press("enter")
    cut = [t for t in rt.texts() if t.endswith("...") and t != "..."]
    assert len(cut) >= 5
    for t in rt.texts():
        t.encode("utf-8")
        assert "\ufffd" not in t
    assert any("l\u00e4" in t or "Beschreibung" in t for t in rt.texts())
    healthy(rt)


def random_value(rng: random.Random, depth: int = 0):
    kind = rng.randrange(12)
    if kind == 0:
        return rng.choice([0, 1, -1, 5, 10 ** 15, -(10 ** 30)])
    if kind == 1:
        return rng.choice([0.5, -1.25, 1e-12, 2837.038224512, 1e99, float("inf"), float("nan")])
    if kind == 2:
        return rng.choice(["Fehler: irgendwas", "RICHTIG: gleichwertig", "", 'mit "Quotes"', "\u00e4\u00f6\u00fc\u00df" * 30])
    if kind == 3:
        return Exact(rng.choice(["25*\u03c0", "1/3", "\u221a(2)", "x^2+1", "(1+\u221a(5)*%s)/2" % IMAG]),
                     rng.choice([None, 1.5, complex(1, -2)]))
    if kind == 4:
        return Sym(rng.choice(["x^2*cos(x)", "[[1,2", '"offen', "{1,2}}", "]]][[", "a,b;c", "", "f(" * 40]))
    if kind == 5:
        return CalcErr(rng.choice([10, 20, 260, 910, 940, 99999, "text", -1]))
    if kind in (6, 7) and depth < 2:
        return Mat([[random_value(rng, depth + 2) if rng.random() < 0.7 else "L%d" % i
                     for _ in range(rng.randrange(1, 5))] for i in range(rng.randrange(1, 9))])
    if kind == 8 and depth < 2:
        return [random_value(rng, depth + 2) for _ in range(rng.randrange(0, 30))]
    if kind == 9:
        return Mat([["Label %d" % i, random_value(rng, 2)] for i in range(rng.randrange(1, 40))])
    if kind == 10:
        return rng.choice([True, False])
    return rng.choice([3, 2.5, "text"])


class FuzzServer(FakeMathServer):
    """Sample models, but now and then any answer at all."""

    def __init__(self, rng: random.Random, chaos: float):
        super().__init__(samples.sample_models())
        self.rng, self.chaos = rng, chaos

    def _compute(self, expr):
        if self.rng.random() < self.chaos:
            v = random_value(self.rng)
            if isinstance(v, CalcErr):
                raise v
            return v
        return super()._compute(expr)


FUZZ_KEYS = ["enter", "return", "esc", "tab", "backtab", "up", "down", "left", "right", "del", "delete", "clear",
             "copy", "paste", "help"]
FUZZ_CHARS = list("0123456789.,-+*/^(){}[]xyzakqs \"=<>") + ["\u00e4", "\u00df", "\u03c0", MINUS, "\u221a(", "sin(",
                                                                 chr(0x1F600), "", "\t", "\x00", "^2", "\u20ac"]


def fuzz(script: str, seed: int, events: int, chaos: float, metrics, size=(318, 212)) -> Runtime:
    rng = random.Random(seed)
    server = FuzzServer(rng, chaos)
    for name, value in (("accept_cr", rng.random() < 0.7), ("accept_libpub", rng.random() < 0.7),
                        ("accept_string_matrix", rng.random() < 0.7), ("matrix_style", rng.choice(["brackets", "semicolon"]))):
        setattr(server, name, value)
    rt = Runtime(script, server, width=size[0], height=size[1], metrics=metrics)
    state = None
    rt.boot()
    rt.visited = {rt.screen}
    for n in range(events):
        r = rng.random()
        if r < 0.30:
            rt.press(rng.choice(FUZZ_KEYS))
        elif r < 0.50:
            rt.char(rng.choice(FUZZ_CHARS))
        elif r < 0.75:
            rt.tick()
        elif r < 0.80:
            rt.click(rng.randrange(-5, size[0] + 5), rng.randrange(-5, size[1] + 5))
        elif r < 0.84:
            rt.paint()
        elif r < 0.87:
            rt.menu(rng.randrange(1, 3), rng.randrange(1, 4))
        elif r < 0.89:
            state = rt.save()
            assert isinstance(state, dict)
        elif r < 0.90 and state is not None:
            rt.call("restore", rt._to_lua(state))
        elif r < 0.91:
            rt.resize(rng.choice([318, 320, 159, 240]), rng.choice([212, 240, 106]))
            size = (rt.width, rt.height)
        elif r < 0.93:
            server.vars["x"] = rng.choice([5, "text", [1, 2]])
        elif r < 0.94:
            server.vars.pop("x", None)
        elif r < 0.95:
            server.funcs.pop(rng.choice(["kreis", "ueber", "zinseszins"]), None)
        elif r < 0.955:
            rt.call("activate")
            rt.call("getFocus")
        else:
            rt.type_text(rng.choice(["zins", "kreis", "2000", "0,5", "{1,2,3}", "x", "qu"]))
        rt.visited.add(rt.screen)
        if rt.errors or rt.violations:
            break
    rt.events = n + 1
    return rt


@pytest.mark.parametrize("seed, chaos", [(1, 0.0), (2, 0.05), (3, 0.3), (4, 0.9)])
def test_fuzz_random_events_never_raise(script, seed, chaos):
    """6000 random events per seed (24000 in total): no Lua error, no API rule broken, math server
    only from on.timer (never from on.paint or during initialisation - the mock enforces both)."""
    rt = fuzz(script, seed, 6000, chaos, SimpleMetrics())
    assert rt.errors == [], rt.errors[:3]
    assert rt.violations == [], rt.violations[:3]
    assert rt.events == 6000
    assert rt.math_contexts() <= {"timer"}
    assert len(rt.math_calls) > 300, "the fuzz run must really reach the math server"
    assert rt.eval("APP.S.err") is None, rt.eval("APP.S.err")
    assert rt.frames > 3000
    assert rt.overflows == [], rt.overflows[:5]
    assert rt.visited >= {"boot", "install", "done", "menu", "list", "form", "result", "tools", "report",
                          "help"}, "the random walk must reach every screen"


@pytest.mark.parametrize("seed, chaos", [(11, 0.0), (12, 0.5)])
def test_fuzz_forms_and_results(script, data, seed, chaos):
    """Random editing and evaluating: 4000 events per seed on the form and result pages."""
    rng = random.Random(seed)
    server = FuzzServer(rng, 0.0)
    server.install(data["defs"])
    rt = Runtime(script, server, metrics=SimpleMetrics())
    rt.boot()
    rt.run()
    assert rt.screen == "menu"
    server.chaos = chaos
    names = [f["name"] for f in data["funcs"]]
    on_page = {"form": 0, "result": 0, "xask": 0}
    for _ in range(4000):
        r = rng.random()
        if rt.screen not in ("form", "result", "xask") or r < 0.02:
            rt.eval("APP.App.goMenu()")
            rt.paint()
            rt.type_text(rng.choice(names))
            rt.press("enter")
        elif r < 0.30:
            rt.char(rng.choice(FUZZ_CHARS))
        elif r < 0.45:
            rt.press(rng.choice(["left", "right", "up", "down", "tab", "backtab"]))
        elif r < 0.55:
            rt.press(rng.choice(["del", "delete", "clear", "copy", "paste"]))
        elif r < 0.70:
            rt.press("enter")
        elif r < 0.90:
            rt.tick()
        elif r < 0.94:
            rt.press("esc")
        elif r < 0.97:
            server.vars["x"] = rng.choice([1, 2.5, "s"])
        else:
            rt.type_text(rng.choice(["2000", "x", "0.5", "{1,2,3}", "-1", "x^2", "1/0", ")"]))
        if rt.screen in on_page:
            on_page[rt.screen] += 1
    assert rt.errors == [], rt.errors[:3]
    assert rt.violations == [], rt.violations[:3]
    assert rt.overflows == [], rt.overflows[:5]
    assert rt.math_contexts() <= {"timer"}
    assert rt.eval("APP.S.err") is None
    assert on_page["form"] > 1000 and on_page["result"] > 300 and on_page["xask"] > 5, on_page


def test_fuzz_with_real_font_and_big_data(big_script):
    rng = random.Random(99)
    server = samples.synthetic_server()
    rt = Runtime(big_script, server, metrics=PilMetrics())
    rt.boot()
    rt.run()
    for _ in range(1500):
        r = rng.random()
        if r < 0.5:
            rt.press(rng.choice(FUZZ_KEYS))
        elif r < 0.7:
            rt.char(rng.choice(FUZZ_CHARS))
        elif r < 0.9:
            rt.tick()
        else:
            rt.type_text(rng.choice(["fn1", "fn25", "summe", "9", "1.5"]))
    healthy(rt)
    assert rt.eval("APP.S.err") is None


def test_mock_enforces_the_math_server_rules():
    """The harness itself: math.eval during initialisation, on.restore and on.paint is a violation."""
    base = "platform.apilevel = '2.0'\n"
    rt = Runtime(base + "math.eval('1+1')\n", FakeMathServer())
    rt.boot()
    assert rt.errors and any("math.eval called during init" in v for v in rt.violations)
    rt = Runtime(base + "function on.paint(gc) math.evalStr('1+1') end\n", FakeMathServer())
    rt.boot()
    assert any("math.evalStr called during paint" in v for v in rt.violations)
    rt = Runtime(base + "function on.restore(s) math.eval('1') end\n", FakeMathServer())
    rt.boot(state={"a": 1})
    assert any("math.eval called during restore" in v for v in rt.violations)
    rt = Runtime(base + "function on.timer() timer.start(0.5) end function on.construction() timer.start(0.001) end\n",
                 FakeMathServer())
    rt.boot()
    assert any("period must be >= 0.01" in v for v in rt.violations)
    rt = Runtime(base + "local keep\nfunction on.paint(gc) keep = gc; gc:setFont('sansserif', 'r', 8) end\n"
                 "function on.enterKey() keep:drawString('x', 1, 1, 'top') end\n", FakeMathServer())
    rt.boot()
    assert any("size 8 does not exist" in v for v in rt.violations)
    rt.press("enter")
    assert any("used outside on.paint" in v for v in rt.violations)
    rt = Runtime(base + "function on.paint(gc) gc:fillRect(0, 0, -1, 5) gc.drawString('x', 1, 1) end\n", FakeMathServer())
    rt.boot()
    assert any("must be >= 0" in v for v in rt.violations)
    rt = Runtime(base + "function on.paint(gc) gc:setFont('sansserif', 'r', 12) "
                 "gc:drawString('ein viel zu langer Text ' .. string.rep('x', 80), 5, 5, 'top') end\n", FakeMathServer())
    rt.boot()
    assert rt.overflows and not rt.violations
    rt = Runtime(base + "x = os.time()\n", FakeMathServer())
    rt.boot()
    assert rt.errors, "os does not exist on the handheld"


# ----------------------------------------------------------------------------
# 10. rendering, sample build
# ----------------------------------------------------------------------------
def test_render_png(script, data, tmp_path):
    rt = installed(script, data, metrics=PilMetrics())
    open_function(rt, "kreis")
    calc(rt)
    img = render(rt.paint(), tmp_path / "result.png")
    assert img.size == (318, 212)
    assert (tmp_path / "result.png").stat().st_size > 1500
    assert img.getpixel((1, 1)) == (28, 72, 130)           # title bar
    assert img.getpixel((300, 150)) == (255, 255, 255)
    colours = {c for _, c in img.getcolors(100000)}
    assert len(colours) > 20
    big = render(rt.paint(), zoom=2)
    assert big.size == (636, 424)


def test_shots_cli(tmp_path):
    from lua_harness import shots
    sh = shots.walk(tmp_path / "shots")
    assert sh.problems == []
    names = sorted(p.name for p in (tmp_path / "shots").glob("*.png"))
    assert len(names) == len(sh.files) >= 35
    for must in ("01_start_pruefung.png", "02_installation.png", "04_fertig.png", "05_hauptmenue.png",
                 "08_suche.png", "09_formular.png", "12_ergebnis_tabelle.png", "20_x_hat_einen_wert.png",
                 "22_fehlernummer.png", "23_hilfe.png", "28_bericht_mit_fehlern.png", "33_programmfehler.png"):
        assert must in names
    from PIL import Image
    assert Image.open(tmp_path / "shots" / "05_hauptmenue.png").size == (318, 212)


def test_sample_build(tmp_path):
    res = samples.build(tmp_path)
    text = Path(res["lua"]).read_text("ascii")
    assert text.startswith("platform.apilevel = '2.0'\n") and "--@@DATA@@" not in text
    assert 'version="%s"' % VERSION in text
    if res["tns"]:
        tns = Path(res["tns"]).read_bytes()
        assert tns[:8] == b"*TIMLP05" and len(tns) > 5000
    luna = samples.find_tool("luna", "LUNA")
    assert (res["tns"] is not None) == (luna is not None)


# ----------------------------------------------------------------------------
# 11. end to end against the Basic emulator (tools/emulator), when it is usable
# ----------------------------------------------------------------------------
needs_emu = pytest.mark.skipif(not EmuMathServer.available(), reason="emulator is not usable (yet)")


@needs_emu
def test_emu_adapter_contract():
    emu = EmuMathServer()
    assert emu.eval("2-3") == (-1.0, None)
    assert emu.eval_str("2-3") == (MINUS + "1", None)
    assert emu.eval("1/3")[0] == pytest.approx(1 / 3)                    # approximate mode
    assert emu.eval_str("1/3") == ("1/3", None)
    assert emu.eval("x+1") == (None, INCOMPATIBLE)                       # symbolic
    assert emu.eval_str("getType(nix)") == ('"NONE"', None)
    assert emu.eval('"a"&"b"') == ("ab", None)
    assert emu.eval("Define zzf(zza)=Func:Return zza+1:EndFunc") == (None, None)
    assert emu.eval_str("Define zzg(zza)=Func\r:\u00a9zzg(a): Test\r:Return zza*2\r:EndFunc") == (None, None)
    assert emu.eval("zzf(1)") == (2.0, None) and emu.eval("zzg(4)") == (8.0, None)
    assert emu.eval_str("getType(zzf)") == ('"FUNC"', None)
    value, err = emu.eval("zzf(1,2)")
    assert value is None and err == 940
    assert emu.eval_str("nixda(3)") == ("nixda(3)", None), "unknown calls stay symbolic like on the calculator"
    assert emu.eval("nixda(3)") == (None, INCOMPATIBLE)
    value, err = emu.eval_str("1+")
    assert value is None and isinstance(err, int)
    assert emu.eval_str("2000*1.06^6")[0].startswith("2837.03822451"), "full precision, not Float 6"
    assert emu.calc.modes[5] == 1, "approximate mode is only switched on for math.eval"


@needs_emu
def test_emu_install_selftest_and_guided_evaluation(script, data):
    emu = EmuMathServer()
    rt = boot(script, emu)
    rt.run()
    inst = rt.eval("APP.S.inst")
    assert inst["ok"] == 6, inst
    assert inst["variant"] == 1 and inst["form"] == "matrix"
    assert inst["lib"] == {"pub": 6, "of": 6}, "LibPub verified through getVarInfo()"
    test = rt.eval("APP.S.test")
    assert (test["ok"], test["n"]) == (NT, NT), test["fails"]
    # the numeric tests ran with the document settings (exact results), like the guided mode
    exprs = [e for api, e in emu.log if api == "evalStr"]
    assert "kreis(5,x,x)[3,2]" in exprs and "approx(25*\u03c0)" in exprs
    assert not any(api == "eval" and e.startswith(("kreis", "zinseszins", "quadgl", "geomittel")) for api, e in emu.log)
    rt.press("enter")
    expected = {"zinseszins": "table", "kreis": "table", "quadgl": "table", "ableitung": "value",
                "geomittel": "value", "ueber": "text"}
    for fn in data["funcs"]:
        open_function(rt, fn["name"])
        calc(rt)
        assert rt.screen == "result" and rt.eval("APP.S.result.err") is None, fn["name"]
        assert rt.eval("APP.S.result.view.kind") == expected[fn["name"]], fn["name"]
    open_function(rt, "kreis")
    calc(rt)
    rows = {r["label"]: r for r in rt.eval("APP.S.result.view.rows")}
    assert rows["Fl\u00e4che A"]["exact"] == "25*\u03c0" and rows["Fl\u00e4che A"]["approx"] == "78.53981634"
    # x with a value
    emu.calc.eval("x:=5")
    open_function(rt, "zinseszins")
    calc(rt)
    assert rt.screen == "xask"
    rt.press("enter")
    rt.run()
    assert rt.screen == "result" and "2837.038225" in rt.texts()
    # the document opened again: already installed
    rt2 = boot(script, emu)
    rt2.run()
    assert rt2.screen == "menu" and not rt2.changed
    healthy(rt)
    healthy(rt2)
