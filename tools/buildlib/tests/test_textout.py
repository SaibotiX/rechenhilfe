"""Step 7: dist/mathe_definitionen.txt and dist/einzeln/<name>.txt."""
from __future__ import annotations

import copy

import pytest

from buildlib import textout
from buildlib.common import BuildError

from .conftest import VERSION, quiet


@pytest.fixture(scope="module")
def dist(help_lib, tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    textout.write_definitions(help_lib.lib, VERSION, out, quiet())
    return out


def _lines(path):
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")                    # UTF-8 with BOM
    text = raw[3:].decode("utf-8")
    assert "\n" not in text.replace("\r\n", "")               # CR LF only
    assert text.endswith("\r\n")
    return text[:-2].split("\r\n")


def test_all_definitions_file(dist, help_lib):
    lines = _lines(dist / "mathe_definitionen.txt")
    text = "\n".join(lines)
    assert "Version %s, %d Funktionen" % (VERSION, len(help_lib.lib.funcs)) in text
    assert "Computer-Software des Herstellers" in text and "Calculator" in text
    starts = [i for i, ln in enumerate(lines) if ln.startswith("Define LibPub ")]
    assert len(starts) == len(help_lib.lib.funcs)
    names = [lines[i].split()[2].split("(")[0] for i in starts]
    assert names == sorted(names)
    for i in starts[1:]:
        assert lines[i - 1] == "" and lines[i - 2] == "EndFunc"   # one blank line between two functions
    assert lines[-1] == "EndFunc"
    assert "## " not in text                                       # no metadata lines


def test_single_files(dist, help_lib):
    files = sorted(p.name for p in (dist / "einzeln").iterdir())
    assert files == sorted(f.name + ".txt" for f in help_lib.lib.funcs)
    for f in help_lib.lib.funcs:
        assert _lines(dist / "einzeln" / (f.name + ".txt")) == [t for _, t in f.emu.code_lines]


def test_code_is_typeable_on_a_pc_keyboard(help_lib, tmp_path):
    assert textout.check_ascii(help_lib.lib) == []
    lib = copy.copy(help_lib.lib)
    func = copy.copy(lib.funcs[0])
    func.emu = copy.deepcopy(func.emu)
    func.emu.code_lines[2] = (func.emu.code_lines[2][0], "zza:=√(4)")
    lib.funcs = [func]
    problems = textout.check_ascii(lib)
    assert len(problems) == 1 and "U+221A" in problems[0]
    with pytest.raises(BuildError, match="typeable"):
        textout.write_definitions(lib, VERSION, tmp_path, quiet())
    assert not any(tmp_path.iterdir())
