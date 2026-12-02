"""Host for app.lua on the PC: Lua 5.1 (lupa) + mocks of the device's Lua API.

Only the API documented for apiLevel 2.0 in the Lua scripting API reference
is provided; the standard libraries that the handheld does
not have (os, io, debug, package, dofile, loadfile, module, require) are
removed.  The mocks are strict and record every rule violation in
``Runtime.violations``:

* math.eval / math.evalStr during script initialisation, in on.restore or in
  on.paint (guide p.27, p.36)
* gc used outside on.paint, wrong font family/style/size, negative sizes,
  non-numeric coordinates, methods called with "." instead of ":"
* timer.start with a period below 0.01 s or from inside on.timer (guide p.46)
* platform.isDeviceModeRendering during initialisation / on.restore (p.41)

Lua errors that escape an event handler are collected in ``Runtime.errors``
(on the handheld such an error stops the script and the page stays blank).
``Runtime.overflows`` lists texts drawn outside the window.

Typical use::

    rt = Runtime(source, FakeMathServer())
    rt.boot()                 # main chunk, on.construction, on.resize, ... first paint
    rt.run()                  # timer ticks until the timer stops
    rt.press("down"); rt.press("enter"); rt.type_text("2000")
    assert "Hauptmenü" in rt.screen_text()
"""
from __future__ import annotations

from typing import Any

import lupa.lua51 as lua51

from .mathserver import FakeMathServer, MathServer

CALC_GLYPHS = {"": "ᴇ", "": "i"}        # exponent marker, imaginary unit


def display_text(text: str) -> str:
    """Replace the device's private-use characters by look-alikes of ordinary fonts."""
    for k, v in CALC_GLYPHS.items():
        text = text.replace(k, v)
    return text


# ------------------------------------------------------------------ font metrics
class SimpleMetrics:
    """Table-driven approximation of a proportional sans-serif font.

    ``em = size * scale`` pixels; widths are fractions of the em.  ``scale`` 4/3
    corresponds to 96 dpi; larger values test layouts with bigger fonts.
    """

    NARROW = set("iIl.,:;!|'`j ")
    SEMI = set("frt()[]{}-/\\\"*")
    WIDE = set("mwMW@%")

    def __init__(self, scale: float = 4 / 3, line: float = 1.3):
        self.scale, self.line = scale, line

    def _frac(self, ch: str) -> float:
        if ch in self.NARROW:
            return 0.29
        if ch in self.SEMI:
            return 0.38
        if ch in self.WIDE:
            return 0.86
        if ch.isdigit():
            return 0.56
        if ch.isupper():
            return 0.68
        if ord(ch) < 128:
            return 0.55
        return 0.62

    def width(self, family: str, style: str, size: float, text: str) -> int:
        em = size * self.scale
        w = sum(self._frac(c) for c in display_text(text)) * em
        if "b" in style:
            w *= 1.07
        return int(round(w))

    def height(self, family: str, style: str, size: float) -> int:
        return int(round(size * self.scale * self.line))


class PilMetrics:
    """Metrics of a real TrueType font through Pillow (default: DejaVu Sans)."""

    FILES = {"r": "DejaVuSans.ttf", "b": "DejaVuSans-Bold.ttf", "i": "DejaVuSans-Oblique.ttf",
             "bi": "DejaVuSans-BoldOblique.ttf"}

    def __init__(self, scale: float = 4 / 3):
        from PIL import ImageFont                      # noqa: F401  (ImportError = no Pillow)
        self.scale = scale
        self._fonts: dict[tuple[str, int], Any] = {}
        self.font("r", 10)                             # raises OSError when the font is missing

    def font(self, style: str, size: float, zoom: int = 1) -> Any:
        from PIL import ImageFont
        px = max(4, int(round(size * self.scale * zoom)))
        key = (style, px)
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(self.FILES.get(style, self.FILES["r"]), px)
        return self._fonts[key]

    def width(self, family: str, style: str, size: float, text: str) -> int:
        if not text:
            return 0
        return int(self.font(style, size).getlength(display_text(text)) + 0.999)

    def height(self, family: str, style: str, size: float) -> int:
        ascent, descent = self.font(style, size).getmetrics()
        return int(ascent + descent)


def default_metrics() -> Any:
    try:
        return PilMetrics()
    except Exception:                                  # noqa: BLE001 - no Pillow or no font
        return SimpleMetrics()


# ------------------------------------------------------------------------ frame
class Frame:
    """Draw operations of one on.paint call."""

    def __init__(self, width: int, height: int):
        self.width, self.height = width, height
        self.ops: list[tuple] = []

    def texts(self) -> list[str]:
        return [op[1] for op in self.ops if op[0] == "text"]

    def text_ops(self) -> list[tuple]:
        return [op for op in self.ops if op[0] == "text"]

    def find(self, part: str) -> list[tuple]:
        return [op for op in self.ops if op[0] == "text" and part in op[1]]

    def color_of(self, part: str) -> tuple | None:
        hits = self.find(part)
        return hits[0][8] if hits else None


# ---------------------------------------------------------------- the Lua mocks
PRELUDE = r"""
local HOST = ...
local function fail(msg)
  HOST.violation(msg)
  error(msg, 3)
end
local function isnum(x) return type(x) == "number" and x == x and x ~= math.huge and x ~= -math.huge end

-- standard libraries that do not exist on the handheld (guide p.2) ----------
os, io, debug, package, require, module, dofile, loadfile = nil, nil, nil, nil, nil, nil, nil, nil
print = function(...) HOST.print(...) end

-- string library extension (guide p.44) ---------------------------------------
function string.uchar(...)
  local out = {}
  for _, c in ipairs({ ... }) do
    if c < 128 then out[#out + 1] = string.char(c)
    elseif c < 2048 then out[#out + 1] = string.char(192 + math.floor(c / 64), 128 + c % 64)
    elseif c < 65536 then
      out[#out + 1] = string.char(224 + math.floor(c / 4096), 128 + math.floor(c / 64) % 64, 128 + c % 64)
    else
      out[#out + 1] = string.char(240 + math.floor(c / 262144), 128 + math.floor(c / 4096) % 64,
                                  128 + math.floor(c / 64) % 64, 128 + c % 64)
    end
  end
  return table.concat(out)
end

-- graphics context (guide p.29-31) ---------------------------------------------
local SIZES = { [7] = true, [9] = true, [10] = true, [11] = true, [12] = true, [24] = true }
local ALIGN = { top = true, middle = true, bottom = true, baseline = true }

local function newGC(drawing)
  local gc = {}
  local font = { "sansserif", "r", 11 }
  local color = { 0, 0, 0 }
  local function check(self, what)
    if not rawequal(self, gc) then fail("gc." .. what .. " must be called as gc:" .. what .. "(...)") end
    if not HOST.gcValid() then fail("gc:" .. what .. " used outside on.paint / platform.withGC") end
  end
  local function draws(what)
    if not drawing then fail("gc:" .. what .. ": the graphics context of platform.withGC cannot draw") end
  end
  function gc.setFont(self, family, style, size)
    check(self, "setFont")
    if family ~= "sansserif" and family ~= "serif" then fail("gc:setFont: family " .. tostring(family)) end
    if style ~= "r" and style ~= "b" and style ~= "i" and style ~= "bi" then fail("gc:setFont: style " .. tostring(style)) end
    if not SIZES[size] then fail("gc:setFont: size " .. tostring(size) .. " does not exist on the handheld") end
    local f1, f2, f3 = font[1], font[2], font[3]
    font = { family, style, size }
    return f1, f2, f3
  end
  function gc.setColorRGB(self, r, g, b)
    check(self, "setColorRGB")
    if g == nil and b == nil then
      if not isnum(r) or r < 0 or r > 16777215 then fail("gc:setColorRGB: bad colour") end
      color = { math.floor(r / 65536), math.floor(r / 256) % 256, r % 256 }
    else
      for _, v in ipairs({ r, g, b }) do
        if not isnum(v) or v < 0 or v > 255 then fail("gc:setColorRGB: component not in 0..255") end
      end
      if b == nil then fail("gc:setColorRGB: needs 1 or 3 arguments") end
      color = { r, g, b }
    end
  end
  function gc.getStringWidth(self, s)
    check(self, "getStringWidth")
    if type(s) ~= "string" then fail("gc:getStringWidth: text is " .. type(s)) end
    return HOST.textWidth(font[1], font[2], font[3], s)
  end
  function gc.getStringHeight(self, s)
    check(self, "getStringHeight")
    if type(s) ~= "string" then fail("gc:getStringHeight: text is " .. type(s)) end
    return HOST.textHeight(font[1], font[2], font[3])
  end
  function gc.drawString(self, s, x, y, align)
    check(self, "drawString"); draws("drawString")
    if type(s) ~= "string" then fail("gc:drawString: text is " .. type(s)) end
    if not isnum(x) or not isnum(y) then fail("gc:drawString: bad coordinates") end
    if align ~= nil and not ALIGN[align] then fail("gc:drawString: alignment " .. tostring(align)) end
    HOST.record("text", s, x, y, align or "top", font[1], font[2], font[3], color[1], color[2], color[3])
    return x + HOST.textWidth(font[1], font[2], font[3], s)
  end
  local function rect(what)
    return function(self, x, y, w, h)
      check(self, what); draws(what)
      if not (isnum(x) and isnum(y) and isnum(w) and isnum(h)) then fail("gc:" .. what .. ": bad arguments") end
      if w < 0 or h < 0 then fail("gc:" .. what .. ": width and height must be >= 0") end
      HOST.record(what, x, y, w, h, color[1], color[2], color[3])
    end
  end
  gc.fillRect = rect("fillRect")
  gc.drawRect = rect("drawRect")
  function gc.drawLine(self, x1, y1, x2, y2)
    check(self, "drawLine"); draws("drawLine")
    if not (isnum(x1) and isnum(y1) and isnum(x2) and isnum(y2)) then fail("gc:drawLine: bad arguments") end
    HOST.record("drawLine", x1, y1, x2, y2, color[1], color[2], color[3])
  end
  function gc.clipRect(self, op, x, y, w, h)
    check(self, "clipRect")
    if op ~= "set" and op ~= "reset" and op ~= "null" then fail("gc:clipRect: operation " .. tostring(op)) end
    if op == "set" and ((w ~= nil and w < 0) or (h ~= nil and h < 0)) then fail("gc:clipRect: negative size") end
    HOST.record("clip", op, x or 0, y or 0, w or -1, h or -1)
  end
  function gc.setPen(self, thickness, style)
    check(self, "setPen")
    if thickness ~= nil and thickness ~= "thin" and thickness ~= "medium" and thickness ~= "thick" then
      fail("gc:setPen: thickness " .. tostring(thickness))
    end
    if style ~= nil and style ~= "smooth" and style ~= "dotted" and style ~= "dashed" then
      fail("gc:setPen: style " .. tostring(style))
    end
  end
  local function poly(what)
    return function(self, pts)
      check(self, what); draws(what)
      if type(pts) ~= "table" or #pts < 4 or #pts % 2 ~= 0 then fail("gc:" .. what .. ": bad point list") end
      for i = 1, #pts do if not isnum(pts[i]) then fail("gc:" .. what .. ": bad point list") end end
      HOST.record(what, table.concat(pts, ","), color[1], color[2], color[3])
    end
  end
  gc.fillPolygon = poly("fillPolygon")
  gc.drawPolyLine = poly("drawPolyLine")
  local function arc(what)
    return function(self, x, y, w, h, a1, a2)
      check(self, what); draws(what)
      if not (isnum(x) and isnum(y) and isnum(w) and isnum(h) and isnum(a1) and isnum(a2)) or w < 0 or h < 0 then
        fail("gc:" .. what .. ": bad arguments")
      end
      HOST.record(what, x, y, w, h, a1, a2, color[1], color[2], color[3])
    end
  end
  gc.drawArc = arc("drawArc")
  gc.fillArc = arc("fillArc")
  return gc
end

-- platform (guide p.40-43) --------------------------------------------------------
local window = {}
function window.width(self)
  if not rawequal(self, window) then fail("use platform.window:width()") end
  return HOST.width()
end
function window.height(self)
  if not rawequal(self, window) then fail("use platform.window:height()") end
  return HOST.height()
end
function window.invalidate(self, x, y, w, h)
  if not rawequal(self, window) then fail("use platform.window:invalidate()") end
  HOST.invalidate()
end
function window.setFocus(self, flag)
  if not rawequal(self, window) then fail("use platform.window:setFocus()") end
end

platform = {
  window = window,
  hw = function() return HOST.hw() end,
  isColorDisplay = function() return true end,
  isDeviceModeRendering = function()
    local c = HOST.ctx()
    if c == "init" or c == "restore" then fail("platform.isDeviceModeRendering during " .. c) end
    return true
  end,
  registerErrorHandler = function(f)
    if type(f) ~= "function" then fail("platform.registerErrorHandler: function expected") end
    HOST.setErrorHandler(f)
  end,
  withGC = function(f, ...)
    if type(f) ~= "function" then fail("platform.withGC: function expected") end
    local args = { ... }
    args[#args + 1] = newGC(false)
    HOST.gcEnter()
    local res = { pcall(f, unpack(args)) }
    HOST.gcLeave()
    if not res[1] then error(res[2], 0) end
    return unpack(res, 2)
  end,
}

-- timer (guide p.46) ----------------------------------------------------------------
timer = {
  start = function(period)
    if not isnum(period) or period < 0.01 then fail("timer.start: the period must be >= 0.01 s") end
    if HOST.ctx() == "timer" then fail("timer.start called while on.timer is running") end
    HOST.timerStart(period)
  end,
  stop = function() HOST.timerStop() end,
  getMilliSecCounter = function() return HOST.clock() end,
}

-- clipboard (p.14), document (p.18), tool palette (p.47-48) --------------------------
clipboard = {
  addText = function(s)
    if type(s) ~= "string" then fail("clipboard.addText: string expected") end
    HOST.clipAdd(s)
  end,
  getText = function() return HOST.clipGet() end,
}
document = { markChanged = function() HOST.markChanged() end }
toolpalette = {
  register = function(menu)
    if HOST.ctx() == "paint" then fail("toolpalette.register inside on.paint") end
    if menu ~= nil then
      if type(menu) ~= "table" or #menu > 15 then fail("toolpalette.register: at most 15 toolboxes") end
      for _, box in ipairs(menu) do
        if type(box) ~= "table" or type(box[1]) ~= "string" then fail("toolpalette.register: toolbox name") end
        if #box - 1 > 30 then fail("toolpalette.register: at most 30 items per toolbox") end
        for i = 2, #box do
          local item = box[i]
          if item ~= "-" and not (type(item) == "table" and type(item[1]) == "string" and type(item[2]) == "function") then
            fail("toolpalette.register: item must be {name, function} or \"-\"")
          end
        end
      end
    end
    HOST.setPalette(menu)
  end,
  enable = function(tool, item, flag) return true end,
  enableCopy = function(flag) HOST.enable("copy", flag and true or false) end,
  enableCut = function(flag) HOST.enable("cut", flag and true or false) end,
  enablePaste = function(flag) HOST.enable("paste", flag and true or false) end,
}

-- math server (guide p.35-36) ----------------------------------------------------------
local function mathCall(which, expr)
  if type(expr) ~= "string" then fail("math." .. which .. ": string expected") end
  local c = HOST.ctx()
  if c == "init" or c == "restore" or c == "paint" then
    fail("math." .. which .. " called during " .. c .. ": " .. expr)
  end
  return HOST.math(which, expr)
end
math.eval = function(expr) return mathCall("eval", expr) end
math.evalStr = function(expr) return mathCall("evalStr", expr) end
math.getEvalSettings = function() return {} end
math.setEvalSettings = function(t) end

-- variable library (guide p.49): only var.list is provided
var = {
  list = function()
    local c = HOST.ctx()
    if c == "init" or c == "restore" then fail("var.list during " .. c) end
    return HOST.varList()
  end,
}

on = {}
return newGC
"""

KEYS = {
    "enter": "enterKey", "return": "returnKey", "esc": "escapeKey", "tab": "tabKey",
    "backtab": "backtabKey", "up": "arrowUp", "down": "arrowDown", "left": "arrowLeft",
    "right": "arrowRight", "del": "backspaceKey", "backspace": "backspaceKey",
    "delete": "deleteKey", "clear": "clearKey", "copy": "copy", "paste": "paste", "help": "help",
}


class Runtime:
    """One script application instance (= one opened document)."""

    def __init__(self, source: str, server: MathServer | None = None, width: int = 318, height: int = 212,
                 metrics: Any = None, hw: int = 3, auto_paint: bool = True, name: str = "app.lua"):
        self.source = source
        self.server = server if server is not None else FakeMathServer()
        self.width, self.height = width, height
        self.metrics = metrics if metrics is not None else default_metrics()
        self.hw = hw
        self.auto_paint = auto_paint
        self.name = name
        self.ctx = "init"
        self.gc_depth = 0
        self.errors: list[tuple[str, str]] = []          # Lua errors that escaped a handler
        self.violations: list[str] = []                  # broken API rules
        self.overflows: list[str] = []                   # texts drawn outside the window
        self.math_calls: list[tuple[str, str, str]] = [] # (context, api, expression)
        self.timer_on = False
        self.timer_period: float | None = None
        self.timer_starts = 0
        self.clock_ms = 0.0
        self.invalidated = False
        self.clipboard: str | None = None
        self.changed = False                             # document.markChanged was called
        self.palette: Any = None
        self.enabled: dict[str, bool] = {}
        self.error_handler: Any = None
        self.printed: list[str] = []
        self.frame: Frame | None = None
        self.frames = 0
        self.booted = False
        self.visible = False                             # set by the first paint of boot()
        self.lua = lua51.LuaRuntime(unpack_returned_tuples=True, register_eval=False, register_builtins=False)
        self._install()

    # ------------------------------------------------------------------ set-up
    def _install(self) -> None:
        lua = self.lua
        g = lua.globals()
        g.python = None
        host = lua.table_from({
            "violation": self._violation,
            "print": lambda *a: self.printed.append(" ".join(str(x) for x in a)),
            "gcValid": lambda: self.gc_depth > 0,
            "gcEnter": self._gc_enter,
            "gcLeave": self._gc_leave,
            "textWidth": lambda fam, sty, size, s: self.metrics.width(fam, sty, size, s),
            "textHeight": lambda fam, sty, size: self.metrics.height(fam, sty, size),
            "record": self._record,
            "width": lambda: self.width if self.booted_size else 0,
            "height": lambda: self.height if self.booted_size else 0,
            "invalidate": self._invalidate,
            "hw": lambda: self.hw,
            "ctx": lambda: self.ctx.split(":")[0],
            "setErrorHandler": self._set_error_handler,
            "timerStart": self._timer_start,
            "timerStop": self._timer_stop,
            "clock": lambda: self.clock_ms,
            "clipAdd": self._clip_add,
            "clipGet": lambda: self.clipboard,
            "markChanged": self._mark_changed,
            "setPalette": self._set_palette,
            "enable": self._enable,
            "math": self._math,
            "varList": self._var_list,
        })
        self.booted_size = False
        load = lua.eval("function(src, name) return loadstring(src, name) end")
        chunk = load(PRELUDE, "=prelude")
        if chunk is None:
            raise RuntimeError("prelude does not compile")
        self._new_gc = chunk(host)
        self._load = load
        self._call = lua.eval(
            "function(f, ...) local r = { pcall(f, ...) } if r[1] then return true, r[2] end return false, tostring(r[2]) end")

    def _violation(self, msg: str) -> None:
        self.violations.append("[%s] %s" % (self.ctx, msg))

    def _gc_enter(self) -> None:
        self.gc_depth += 1

    def _gc_leave(self) -> None:
        self.gc_depth -= 1

    def _invalidate(self) -> None:
        self.invalidated = True

    def _set_error_handler(self, f: Any) -> None:
        self.error_handler = f

    def _timer_start(self, period: float) -> None:
        self.timer_on = True
        self.timer_period = period
        self.timer_starts += 1

    def _timer_stop(self) -> None:
        self.timer_on = False

    def _clip_add(self, s: str) -> None:
        self.clipboard = s

    def _mark_changed(self) -> None:
        self.changed = True

    def _set_palette(self, menu: Any) -> None:
        self.palette = menu

    def _enable(self, what: str, flag: bool) -> None:
        self.enabled[what] = bool(flag)

    def _record(self, op: str, *args: Any) -> None:
        if self.frame is None:
            return
        if op == "text":
            s, x, y, align, fam, sty, size, r, g, b = args
            self.frame.ops.append(("text", s, x, y, align, fam, sty, size, (int(r), int(g), int(b))))
            w = self.metrics.width(fam, sty, size, s)
            h = self.metrics.height(fam, sty, size)
            if s.strip() and (x < 0 or y < 0 or x + w > self.width + 1 or y + h > self.height + 2):
                self.overflows.append("%r at (%s,%s) size %sx%s on screen %r" % (s, x, y, w, h, self.screen))
            if x != int(x) or y != int(y):
                self.violations.append("[%s] drawString at non-integer position (%s,%s): %r" % (self.ctx, x, y, s))
        elif op in ("fillRect", "drawRect"):
            x, y, w, h, r, g, b = args
            self.frame.ops.append((op, x, y, w, h, (int(r), int(g), int(b))))
            if any(v != int(v) for v in (x, y, w, h)):
                self.violations.append("[%s] %s with non-integer arguments %r" % (self.ctx, op, (x, y, w, h)))
        elif op == "drawLine":
            x1, y1, x2, y2, r, g, b = args
            self.frame.ops.append((op, x1, y1, x2, y2, (int(r), int(g), int(b))))
        else:
            self.frame.ops.append((op,) + tuple(args))

    def _var_list(self) -> Any:
        names = sorted(set(getattr(self.server, "funcs", {})) | set(getattr(self.server, "vars", {})))
        return self._to_lua(names)

    def _math(self, which: str, expr: str) -> Any:
        self.math_calls.append((self.ctx, which, expr))
        self.clock_ms += getattr(self.server, "cost_ms", 15)
        value, err = self.server.eval(expr) if which == "eval" else self.server.eval_str(expr)
        if isinstance(value, (list, tuple)):
            value = self._to_lua(value)
        if value is None and err is None:
            return None
        return value, err

    # -------------------------------------------------------------- conversions
    def _to_lua(self, v: Any) -> Any:
        if isinstance(v, dict):
            t = self.lua.table()
            for k, x in v.items():
                t[k] = self._to_lua(x)
            return t
        if isinstance(v, (list, tuple)):
            t = self.lua.table()
            for i, x in enumerate(v, 1):
                t[i] = self._to_lua(x)
            return t
        return v

    def to_python(self, v: Any) -> Any:
        """Lua table -> dict / list (arrays 1..n become lists), other values unchanged."""
        if lua51.lua_type(v) != "table":
            return v
        keys = list(v.keys())
        n = len(keys)
        if n > 0 and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, n + 1)):
            return [self.to_python(v[i]) for i in range(1, n + 1)]
        return {k: self.to_python(v[k]) for k in keys}

    def eval(self, code: str) -> Any:
        """Evaluate a Lua expression in the script's global environment (returns Python data)."""
        return self.to_python(self.lua.eval(code))

    def execute(self, code: str) -> Any:
        return self.lua.execute(code)

    # ------------------------------------------------------------------- events
    def _handler(self, name: str) -> Any:
        return self.lua.globals().on[name]

    def has_handler(self, name: str) -> bool:
        return self._handler(name) is not None

    def call(self, handler: str, *args: Any, ctx: str | None = None) -> Any:
        """Call ``on.<handler>(...)`` like the system does; returns its result."""
        fn = self._handler(handler)
        if fn is None:
            return None
        old = self.ctx
        self.ctx = ctx or ("timer" if handler == "timer" else "restore" if handler == "restore"
                           else "event:" + handler)
        try:
            ok, res = self._call(fn, *args)
        finally:
            self.ctx = old
        if not ok:
            self.errors.append((handler, str(res)))
            res = None
        if handler == "timer":
            self.clock_ms += 20
        if self.auto_paint and self.invalidated and self.visible:
            self.paint()
        return res

    def boot(self, state: Any = None, resize: bool = True, paint: bool = True) -> "Runtime":
        """Open the document: main chunk and the event sequence of guide p.20 (figure 8.1)."""
        chunk = self._load(self.source, "=" + self.name)
        if chunk is None:
            # compile again to get the message
            ok, msg = self.lua.eval("function(src) local f, e = loadstring(src, '=app.lua') return f ~= nil, e end")(self.source)
            raise SyntaxError(str(msg))
        self.ctx = "init"
        ok, res = self._call(chunk)
        self.ctx = "idle"
        if not ok:
            self.errors.append(("main", str(res)))
            return self
        self.booted = True
        self.call("construction")
        if state is not None:
            self.call("restore", self._to_lua(state))
        if resize:
            self.booted_size = True
            self.call("resize", self.width, self.height)
        self.call("activate")
        self.call("getFocus")
        self.visible = True
        if paint:
            self.paint()
        return self

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.booted_size = True
        self.call("resize", width, height)

    def paint(self) -> Frame:
        """Run on.paint and return the recorded frame."""
        frame = Frame(self.width, self.height)
        self.frame = frame
        self.invalidated = False
        fn = self._handler("paint")
        if fn is not None:
            gc = self._new_gc(True)
            old = self.ctx
            self.ctx = "paint"
            self.gc_depth += 1
            try:
                ok, res = self._call(fn, gc)
            finally:
                self.gc_depth -= 1
                self.ctx = old
            if not ok:
                self.errors.append(("paint", str(res)))
            clips = [op for op in frame.ops if op[0] == "clip"]
            if clips and clips[-1][1] != "reset":
                self.violations.append("[paint] clipRect was not reset at the end of on.paint")
        self.frames += 1
        self.last_frame = frame
        self.frame = None
        return frame

    def press(self, key: str) -> None:
        """Key press by name: enter return esc tab backtab up down left right del delete clear copy paste help."""
        if key not in KEYS:
            raise KeyError("unknown key %r" % key)
        handler = KEYS[key]
        if handler in ("copy", "paste") and not self.enabled.get(handler, False):
            return                                        # guide p.48: not delivered unless enabled
        self.call(handler)

    def type_text(self, text: str) -> None:
        for ch in text:
            self.call("charIn", ch)

    def char(self, s: str) -> None:
        """One on.charIn event with an arbitrary string (e.g. "sin(" from a shortcut key)."""
        self.call("charIn", s)

    def move(self, x: float, y: float) -> None:
        """The pointer is moved to (x, y): on.mouseMove (guide p.25)."""
        self.call("mouseMove", x, y)

    def click(self, x: float, y: float, move: bool = True) -> None:
        """A click at (x, y).  ``move=True``: the pointer is moved there first (mouse / touchpad use);
        ``move=False``: only on.mouseDown, the click key pressed while the pointer rests there."""
        if move:
            self.move(x, y)
        self.call("mouseDown", x, y)

    def tick(self) -> bool:
        """One timer tick (if the timer is running)."""
        if not self.timer_on:
            return False
        self.call("timer")
        return True

    def run(self, max_ticks: int = 20000) -> int:
        """Tick until the timer stops; returns the number of ticks."""
        n = 0
        while self.timer_on and n < max_ticks:
            self.tick()
            n += 1
        if self.timer_on:
            raise RuntimeError("timer still running after %d ticks (screen %r)" % (n, self.screen))
        return n

    def menu(self, toolbox: int, item: int) -> None:
        """Choose an entry of the tool palette (menu key): 1-based toolbox and item numbers."""
        box = self.palette[toolbox]
        entry = box[item + 1]
        old = self.ctx
        self.ctx = "event:menu"
        try:
            ok, res = self._call(entry[2], box[1], entry[1])
        finally:
            self.ctx = old
        if not ok:
            self.errors.append(("menu", str(res)))
        if self.auto_paint and self.invalidated and self.visible:
            self.paint()

    def save(self) -> Any:
        """on.save(): the state table as Python data."""
        return self.to_python(self.call("save"))

    # ------------------------------------------------------------------ queries
    @property
    def screen(self) -> str:
        try:
            return str(self.lua.eval("APP and APP.S.screen"))
        except Exception:                                  # noqa: BLE001
            return "?"

    def texts(self) -> list[str]:
        """Texts drawn by the last on.paint."""
        if self.invalidated or getattr(self, "last_frame", None) is None:
            self.paint()
        return self.last_frame.texts()

    def screen_text(self) -> str:
        return "\n".join(self.texts())

    def shows(self, part: str) -> bool:
        return any(part in t for t in self.texts())

    def problems(self) -> list[str]:
        """Everything that must be empty for a healthy run."""
        return ["Lua error in %s: %s" % e for e in self.errors] + self.violations + self.overflows

    def math_contexts(self) -> set[str]:
        return {c.split(":")[0] for c, _, _ in self.math_calls}
