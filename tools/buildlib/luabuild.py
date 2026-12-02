"""Step 6 of the build (first half): DATA block -> ``mathe.lua`` -> ``luac -p`` -> Luna ->
``mathe.tns`` -> structural check of the container (``tnscheck``)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .common import BuildError, Report, need_tool, unlimited_child, write_text
from .helpgen import LIST_TABLE_FUNCTIONS
from .sources import Library, func_entry
from . import tnscheck

import appdata                                                        # noqa: E402

CDATA_END = "]]>"


def make_data(lib: Library, tests: list[dict], version: str) -> dict:
    """The DATA structure of the app (``lib`` includes the generated functions).

    Same as ``appdata.build_data``, but the entry of each function is built on its own (a
    problem names the file) and a function with label tables of 2 and 3 columns gets K = 3
    (``sources.func_entry``)."""
    names = [f.name for f in lib.funcs]
    dup = sorted({n for n in names if names.count(n) > 1})
    problems = ["duplicate function name: %s" % n for n in dup]
    funcs, defs = [], []
    for f in lib.funcs:
        if f.app is None:
            problems.append("%s: the file could not be parsed" % f.path)
            continue
        try:
            funcs.append(func_entry(f.app))
            defs.append(appdata.def_entry(f.app))
        except appdata.BasError as e:
            problems.append("%s: %s" % (f.path, e))
    if problems:
        raise BuildError("the DATA block cannot be built", problems)
    data = {
        "version": version,
        "groups": [{"id": int(g["id"]), "title": str(g["title"])} for g in lib.groups],
        "funcs": funcs,
        "defs": defs,
        "tests": [dict(t) for t in tests],
    }
    generated = {f.name for f in lib.funcs if f.generated}
    for entry in data["funcs"]:
        # hilfe(), kapitel(n), suche(t) return the list form of a label table on every device:
        # tell the app to show the flat list as a two-column table
        if entry["name"] in LIST_TABLE_FUNCTIONS and entry["name"] in generated:
            entry["ret"], entry["K"] = "table", 2
    return data


def make_script(app_file: Path, data: dict, unicode_ui: bool = False) -> str:
    """``app.lua`` with the DATA block injected (pure ASCII)."""
    try:
        app_text = Path(app_file).read_text(encoding="ascii")
    except (OSError, UnicodeDecodeError) as e:
        raise BuildError("cannot read %s as ASCII" % app_file, [str(e)]) from None
    try:
        script = appdata.build_script(app_text, data, ascii_ui=not unicode_ui)
    except (ValueError, TypeError) as e:
        raise BuildError("the Lua script cannot be assembled", [str(e)]) from None
    if CDATA_END in script:
        line = script[:script.index(CDATA_END)].count("\n") + 1
        raise BuildError("the Lua script contains ']]>' (line %d); Luna stores the script in a CDATA section "
                         "that this text would end" % line)
    return script


def luac_check(lua_file: Path, report: Report) -> None:
    luac = need_tool("luac", "LUAC")
    res = subprocess.run([luac, "-v"], capture_output=True, text=True, preexec_fn=unlimited_child)
    banner = (res.stdout + res.stderr).strip().split("\n")[0]
    if "Lua 5.1" not in banner:
        raise BuildError("%s is not Lua 5.1 (%s); the handheld runs Lua 5.1" % (luac, banner or "no version text"))
    res = subprocess.run([luac, "-p", str(lua_file)], capture_output=True, text=True, preexec_fn=unlimited_child)
    if res.returncode != 0:
        raise BuildError("luac -p rejects %s" % lua_file, (res.stderr or res.stdout).strip().split("\n"))
    report.info("luac -p (%s): syntax OK" % banner.split("  ")[0])


def luna_pack(lua_file: Path, tns_file: Path, report: Report) -> None:
    luna = need_tool("luna", "LUNA")
    tns_file.parent.mkdir(parents=True, exist_ok=True)
    if tns_file.exists():
        tns_file.unlink()
    res = subprocess.run([luna, str(lua_file), str(tns_file)], capture_output=True, text=True, preexec_fn=unlimited_child)
    if res.returncode != 0 or not tns_file.exists() or tns_file.stat().st_size == 0:
        if tns_file.exists():
            tns_file.unlink()
        raise BuildError("luna failed (exit code %d)" % res.returncode,
                         (res.stderr or res.stdout).strip().split("\n"))
    report.info("luna: %s (%d bytes)" % (tns_file, tns_file.stat().st_size))


def verify_tns(tns_file: Path, report: Report) -> None:
    """Check the container Luna wrote (signatures, entries, CRC-32, directory, end record).
    The entries themselves are not decoded; the script that Luna packed is ``mathe.lua``,
    which the end-to-end check runs."""
    data = tns_file.read_bytes()
    try:
        info = tnscheck.check_container(data)
    except tnscheck.TnsError as e:
        tns_file.unlink()
        raise BuildError("the .tns written by luna is not a well-formed document", [str(e)]) from None
    report.info("container %s checked: entries %s, %d bytes" % (
        info["magic"].decode("ascii", "replace"),
        ", ".join("%s (method %d, %d bytes)" % entry for entry in info["entries"]), len(data)))


def build_lua(lib: Library, tests: list[dict], version: str, app_file: Path, lua_file: Path, report: Report,
              unicode_ui: bool = False) -> tuple[dict, str]:
    """DATA + mathe.lua (written to ``lua_file``).  Returns (data, script text)."""
    data = make_data(lib, tests, version)
    script = make_script(app_file, data, unicode_ui)
    write_text(lua_file, script, encoding="ascii")
    alt = sum(len(d["alt"] or {}) for d in data["defs"])
    report.info("DATA: version %s, %d groups, %d functions, %d definitions (%d list-form lines), %d self-tests" % (
        version, len(data["groups"]), len(data["funcs"]), len(data["defs"]), alt, len(data["tests"])))
    report.info("%s: %d bytes, %d lines" % (lua_file, len(script), script.count("\n") + 1))
    return data, script
