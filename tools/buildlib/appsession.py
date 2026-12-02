"""The Lua app on the PC, driven by the build: one ``AppSession`` = one opened ``mathe.tns``
on one (simulated) handheld.  Uses the harness in ``tools/lua_harness`` unchanged."""
from __future__ import annotations

from typing import Any

from . import common  # noqa: F401  (puts tools/ on sys.path)
from .devices import EmuDevice

import appdata                                                        # noqa: E402
from lua_harness.runtime import Runtime, SimpleMetrics                # noqa: E402

_RUN_ONE = """
function(t)
  local server = APP.MS
  local was = server.inTimer
  server.inTimer = true
  local ok, passed, fail = pcall(APP.Test.runOne, t)
  server.inTimer = was
  if not ok then return false, { err = "Lua: " .. tostring(passed) } end
  return passed and true or false, fail
end
"""


class AppSession:
    """A fresh document: the app is started, installs the library and runs its self-test."""

    def __init__(self, script: str, device: EmuDevice):
        self.device = device
        self.rt = Runtime(script, device, metrics=SimpleMetrics(), name="mathe.lua")
        self._run_one = None

    # ----------------------------------------------------------------- start
    def start(self) -> "AppSession":
        """Open the document and let the timer run until the app is idle (installation and,
        when DATA.tests is not empty, the self-test)."""
        self.rt.boot()
        self.rt.run()
        return self

    def lua(self, expr: str) -> Any:
        return self.rt.eval(expr)

    @property
    def inst(self) -> dict:
        return self.lua("APP.S.inst") or {}

    @property
    def test(self) -> dict:
        return self.lua("APP.S.test") or {}

    def problems(self) -> list[str]:
        """Lua errors that escaped a handler and broken API rules (must be empty)."""
        rt = self.rt
        out = ["Lua error in %s: %s" % e for e in rt.errors] + list(rt.violations)
        bad = sorted(rt.math_contexts() - {"timer"})
        if bad:
            out.append("math server called outside on.timer: %s" % ", ".join(bad))
        return out

    # -------------------------------------------------------------- self-test
    def run_test(self, test: dict) -> tuple[bool, dict | None]:
        """One DATA.tests entry through the app's own ``Test.runOne`` (math server calls as in
        on.timer).  Returns (passed, failure record)."""
        rt = self.rt
        if self._run_one is None:
            self._run_one = rt.lua.eval(_RUN_ONE)
        table = rt.lua.table_from({k: v for k, v in test.items() if v is not None})
        old = rt.ctx
        rt.ctx = "timer"
        try:
            res = self._run_one(table)
        finally:
            rt.ctx = old
        passed, fail = res if isinstance(res, tuple) else (res, None)
        return bool(passed), (rt.to_python(fail) if fail is not None else None)

    # ------------------------------------------------------------ guided mode
    def evaluate(self, name: str) -> dict:
        """Guided mode for function ``name``: open its form (pre-filled with the example
        values), press enter, wait for the result page.  Returns what the app shows."""
        rt = self.rt
        before = len(rt.errors)
        opened = self.lua("APP.Guide.openForm(APP.Guide.funcIndex(%s) or 0)" % appdata.lua_string(name))
        if not opened:
            return {"name": name, "ok": False, "why": "the app does not know the function"}
        rt.paint()
        call = self.lua("APP.Guide.compose(APP.S.form, false)")
        rt.press("enter")
        rt.run()
        out: dict = {"name": name, "call": call, "screen": rt.screen}
        if rt.screen != "result":
            note = self.lua("APP.S.form and APP.S.form.note")
            out.update(ok=False, why="screen '%s' instead of the result page%s" % (
                rt.screen, " (%s)" % note if note else ""))
            return out
        err = self.lua("APP.S.result.err")
        view = self.lua("APP.S.result.view") or {}
        out.update(err=err, kind=view.get("kind"), raw=self.lua("APP.S.result.raw"), view=view)
        if err is not None:
            out.update(ok=False, why="error: %s" % err)
        elif not view:
            out.update(ok=False, why="no result view")
        elif view.get("missing"):
            out.update(ok=False, why="the function is not installed")
        elif view.get("kind") == "text" and str(view.get("text", "")).startswith("Fehler"):
            out.update(ok=False, why="error text: %s" % view.get("text"))
        elif len(rt.errors) > before:
            out.update(ok=False, why="Lua error: %s" % (rt.errors[-1],))
        else:
            out["ok"] = True
        return out
