"""Step 6: DATA block -> mathe.lua -> luac -p -> Luna -> .tns -> container check; and the
END-TO-END gate in the PC harness (install, self-test, guided mode for every function)."""
from __future__ import annotations

import copy
import os
import stat

import pytest

from buildlib import common, e2e, luabuild, selftest, tnscheck, vectorrun
from buildlib.common import BuildError

from .conftest import APP, SAMPLE_VECTORS, SAMPLES, VERSION, needs_tools, quiet


@pytest.fixture(scope="module")
def built(help_lib):
    lib = help_lib.lib
    vfiles = vectorrun.run_vectors(SAMPLES, [SAMPLE_VECTORS], [f.name for f in lib.funcs], quiet(), skip=True)
    tests = selftest.build_selftest(lib, vfiles + [help_lib.vfile], VERSION, APP, quiet())["tests"]
    data = luabuild.make_data(lib, tests, VERSION)
    script = luabuild.make_script(APP, data)
    functions = [(f.name, f.beispiel) for f in lib.funcs]
    return {"lib": lib, "tests": tests, "data": data, "script": script, "functions": functions}


# ------------------------------------------------------------------- DATA + script
def test_data_block(built):
    data = built["data"]
    assert data["version"] == VERSION and len(data["groups"]) == 30
    assert [f["name"] for f in data["funcs"]] == [d["name"] for d in data["defs"]] == [f.name for f in built["lib"].funcs]
    funcs = {f["name"]: f for f in data["funcs"]}
    for name in ("hilfe", "kapitel", "suche"):                # flat lists shown as two-column tables
        assert (funcs[name]["ret"], funcs[name]["K"]) == ("table", 2)
    assert funcs["ueber"]["ret"] is None
    assert funcs["zinseszins"]["ret"] == "table"
    defs = {d["name"]: d for d in data["defs"]}
    assert defs["kreis"]["alt"]                                 # list-form line of its label table
    assert data["tests"] == built["tests"]


def test_script_is_ascii_and_deterministic(built, help_lib):
    script = built["script"]
    script.encode("ascii")
    assert script.startswith("platform.apilevel = '2.0'")
    assert "--@@DATA@@" not in script and "]]>" not in script
    again = luabuild.make_script(APP, luabuild.make_data(help_lib.lib, built["tests"], VERSION))
    assert again == script


def test_cdata_terminator_is_refused(built):
    data = copy.deepcopy(built["data"])
    data["funcs"][0]["kurz"] = "a]]>b"
    with pytest.raises(BuildError, match=r"\]\]>"):
        luabuild.make_script(APP, data)


def test_unicode_ui_switch(built):
    script = luabuild.make_script(APP, built["data"], unicode_ui=True)
    assert "local ASCII_UI = false" in script


# ------------------------------------------------------------------ tool lookup
def _exe(path):
    path.write_text("#!/bin/sh\nexit 0\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def test_tools_bin_first_then_environment(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    env_tool = _exe(tmp_path / "luac-from-env")
    monkeypatch.setattr(common, "BIN_DIR", bin_dir)
    monkeypatch.setenv("LUAC", str(env_tool))
    assert common.find_tool("luac", "LUAC") == str(env_tool)
    own = _exe(bin_dir / "luac")
    assert common.find_tool("luac", "LUAC") == str(own)
    monkeypatch.delenv("LUAC")
    os.unlink(own)
    assert common.find_tool("luac", "LUAC") is None
    with pytest.raises(BuildError, match="luac not found") as exc:
        common.need_tool("luac", "LUAC")
    assert any("get_tools.sh" in d for d in exc.value.details)


# -------------------------------------------------------------- luac, Luna, .tns
@needs_tools
def test_luac_accepts_the_script_and_rejects_broken_lua(built, tmp_path):
    good = tmp_path / "mathe.lua"
    good.write_text(built["script"], encoding="ascii")
    luabuild.luac_check(good, quiet())
    bad = tmp_path / "bad.lua"
    bad.write_text(built["script"] + "\nfunction (\n", encoding="ascii")
    with pytest.raises(BuildError, match="luac -p rejects"):
        luabuild.luac_check(bad, quiet())


@needs_tools
def test_luna_container_check_and_tamper_detection(built, tmp_path):
    lua = tmp_path / "mathe.lua"
    lua.write_text(built["script"], encoding="ascii")
    tns = tmp_path / "dist" / "mathe.tns"
    luabuild.luna_pack(lua, tns, quiet())
    data = tns.read_bytes()
    assert data.startswith(b"*TIMLP")
    info = tnscheck.check_container(data)
    assert [name for name, _method, _size in info["entries"]] == ["Document.xml", "Problem1.xml"]
    luabuild.verify_tns(tns, quiet())
    # deterministic: the same script gives the same document; another script another one
    tns2 = tmp_path / "again.tns"
    luabuild.luna_pack(lua, tns2, quiet())
    assert tns2.read_bytes() == data
    other = tmp_path / "other.lua"
    other.write_text(built["script"] + "-- changed\n", encoding="ascii")
    tns3 = tmp_path / "other.tns"
    luabuild.luna_pack(other, tns3, quiet())
    assert tns3.read_bytes() != data
    # a document with a changed byte inside an entry is refused AND deleted
    damaged = bytearray(data)
    damaged[len(data) // 2] ^= 0xFF
    tns.write_bytes(bytes(damaged))
    with pytest.raises(BuildError, match="not a well-formed document"):
        luabuild.verify_tns(tns, quiet())
    assert not tns.exists()
    broken = tmp_path / "broken.tns"
    broken.write_bytes(b"*TIMLP0500 garbage")
    with pytest.raises(BuildError, match="not a well-formed document"):
        luabuild.verify_tns(broken, quiet())
    assert not broken.exists()
    for bad in (data + b"x", data[:-1], b"PK\x03\x04" + data[4:]):
        with pytest.raises(tnscheck.TnsError):
            tnscheck.check_container(bad)


# ----------------------------------------------------------------- end-to-end gate
def test_gate_passes_on_all_four_devices(built):
    report = quiet()
    results = e2e.run_e2e(built["script"], built["functions"], len(built["tests"]), report, jobs=1)
    assert [r["label"] for r in results] == ["matrix form, variant A", "list form, variant A",
                                             "matrix form, variant D", "list form, variant D"]
    n = len(built["functions"])
    for r in results:
        assert r["failures"] == [] and r["installed"] == n and r["evaluated"] == n
        assert r["tests_ok"] == len(built["tests"])
    assert results[0]["libpub"] == n                           # variant A: every function public


def _script_with(built, **changes):
    data = copy.deepcopy(built["data"])
    for key, fn in changes.items():
        fn(data)
    return luabuild.make_script(APP, data)


def test_gate_fails_on_a_failing_self_test(built):
    def bad_test(data):
        data["tests"].append({"f": "geomittel", "e": "geomittel({1,2,4})", "v": 3, "t": 1e-9, "rel": True})

    script = _script_with(built, tests=bad_test)
    with pytest.raises(BuildError) as exc:
        e2e.run_e2e(script, built["functions"], len(built["tests"]) + 1, quiet(), configs=(("matrix", "A"),))
    assert any("self-test" in d for d in exc.value.details)
    assert any("geomittel" in d for d in exc.value.details)


def test_gate_fails_when_a_definition_is_not_accepted(built):
    def bad_def(data):
        d = next(d for d in data["defs"] if d["name"] == "geomittel")
        d["lines"][1] = "zzn:=dim(zzl"                          # unbalanced bracket

    script = _script_with(built, defs=bad_def)
    with pytest.raises(BuildError) as exc:
        e2e.run_e2e(script, built["functions"], len(built["tests"]), quiet(), configs=(("list", "D"),))
    assert any("not installed: geomittel" in d for d in exc.value.details)


def test_gate_fails_when_an_example_gives_an_error(built):
    def bad_example(data):
        f = next(f for f in data["funcs"] if f["name"] == "kreis")
        f["params"][0]["e"] = "x"                               # kreis(x,x,x): "Fehler: ..."

    script = _script_with(built, funcs=bad_example)
    with pytest.raises(BuildError) as exc:
        e2e.run_e2e(script, built["functions"], len(built["tests"]), quiet(), configs=(("matrix", "A"),))
    assert any("guided mode kreis" in d for d in exc.value.details)
