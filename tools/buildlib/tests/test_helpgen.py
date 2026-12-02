"""Step 3: the generated help functions ueber(), hilfe(), kapitel(n), suche(text)."""
from __future__ import annotations

import json

import pytest

from buildlib import helpgen, sources
from buildlib.common import BuildError
from buildlib.devices import EmuDevice, string_matrix_literal

import appdata
from emulator import Calculator, CalcList
from emulator.linter import lint_source

from .conftest import VERSION, load_samples, quiet

HELP = ("hilfe", "kapitel", "suche", "ueber")


def _pairs(value):
    assert isinstance(value, CalcList) and len(value.items) % 2 == 0, value
    items = value.items
    return [(items[i], items[i + 1]) for i in range(0, len(items), 2)]


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    out = tmp_path_factory.mktemp("gen")
    lib = load_samples()
    funcs, vfile = helpgen.build_help(lib, VERSION, out, quiet())
    texts, vectors, entries = helpgen.generate(lib, VERSION, out)
    calc = sources.calculator_for(lib.funcs + funcs)
    return {"out": out, "lib": lib, "funcs": {f.name: f for f in funcs}, "vfile": vfile, "entries": entries,
            "texts": texts, "calc": calc}


def test_four_functions_in_group_30_lint_clean(generated):
    funcs = generated["funcs"]
    assert sorted(funcs) == sorted(HELP)
    for f in funcs.values():
        assert f.group == helpgen.HELP_GROUP and f.generated and f.package == sources.GENERATED_PACKAGE
        assert lint_source(f.emu, catalog=generated["lib"].catalog) == []
        assert (generated["out"] / (f.name + ".bas")).read_text(encoding="utf-8") == generated["texts"][f.name]


def test_conventions_line_length_names_and_no_string_matrices(generated):
    for f in generated["funcs"].values():
        code = [t for _, t in f.emu.code_lines]
        assert max(len(t) for t in code) <= helpgen.MAX_LINE
        # zz-names only (the linter checks it as well)
        assert code[0].startswith("Define LibPub %s(" % f.name)
        # no matrix with strings anywhere: nothing to rewrite for list-form devices
        assert not any(string_matrix_literal(t) for t in code)
        assert appdata.def_entry(f.app)["alt"] is None


def test_ueber(generated):
    assert generated["calc"].eval("ueber()") == VERSION


def test_hilfe_content(generated):
    rows = _pairs(generated["calc"].eval("hilfe()"))
    labels = [r[0] for r in rows]
    assert labels[:4] == ["mathe", "kapitel(n)", "suche(text)", "x"]
    assert "x = gesuchte Größe" in rows[3][1]
    assert VERSION in rows[0][1]
    used = sorted({f.group for f in generated["lib"].funcs} | {helpgen.HELP_GROUP})
    titles = {g["id"]: g["title"] for g in generated["lib"].groups}
    assert rows[4:] == [(str(g), titles[g]) for g in used]


def test_kapitel_every_group_matches_the_metadata(generated):
    calc, entries = generated["calc"], generated["entries"]
    for g in sorted({e.group for e in entries}):
        expected = [(e.name, e.text) for e in entries if e.group == g]
        assert _pairs(calc.eval("kapitel(%d)" % g)) == expected
    zins = dict(_pairs(calc.eval("kapitel(21)")))
    assert zins["zinseszins"].startswith("(K0,i,n,Kn): Zinseszins")
    assert calc.eval("kapitel(0)") == helpgen.ERR_GROUP
    assert calc.eval("kapitel(29)") == helpgen.ERR_GROUP         # a group without functions
    assert calc.eval("kapitel(2.5)") == helpgen.ERR_GROUP
    assert calc.eval("kapitel(y)") == helpgen.ERR_GROUP           # a symbol instead of a number
    assert calc.eval('kapitel("21")') == helpgen.ERR_GROUP


def test_suche(generated):
    calc, entries = generated["calc"], generated["entries"]
    rows = _pairs(calc.eval('suche("zins")'))
    assert rows[0] == (helpgen.SEARCH_HEADER, "zins")
    assert [r[0] for r in rows[1:]] == [e.name for e in entries if "zins" in e.haystack] == ["zinseszins"]
    # searches the description too, case-insensitively against the lower-cased text
    found = [r[0] for r in _pairs(calc.eval('suche("größe")'))[1:]]
    assert found == [e.name for e in entries if "größe" in e.haystack] == ["kreis", "zinseszins"]
    assert [r[0] for r in _pairs(calc.eval('suche("mittel")'))[1:]] == ["geomittel"]
    assert [r[0] for r in _pairs(calc.eval('suche("ableitung")'))[1:]] == ["ableitung"]
    # the user has to type lower case (Basic has no lower-case function)
    assert calc.eval('suche("ZINS")') == helpgen.NOT_FOUND
    assert calc.eval("suche(5)") == helpgen.ERR_NOT_TEXT
    assert calc.eval('suche("")') == helpgen.ERR_EMPTY
    assert "klein" in generated["funcs"]["suche"].meta["hinweis"]


def test_help_functions_work_on_a_list_form_device(generated):
    """No strings in matrices: the same code works on a device that refuses them."""
    dev = EmuDevice("list", "D")
    for f in list(generated["lib"].funcs) + list(generated["funcs"].values()):
        _value, err = dev.eval(appdata.install_text(appdata.def_entry(f.app), "D", "list"))
        assert err is None, (f.name, err)
    for call in ("hilfe()", "kapitel(21)", 'suche("kreis")', "ueber()"):
        text, err = dev.eval_str(call)
        assert err is None and text, (call, err)


def test_generated_vectors_are_part_of_the_build(generated):
    vfile = generated["vfile"]
    assert vfile.package == "generated" and all(r.ok for r in vfile.results)
    fns = {v["fn"] for v in vfile.vectors}
    assert fns == set(HELP)
    data = json.loads((generated["out"] / "generated.json").read_text(encoding="utf-8"))
    assert data == vfile.vectors


def test_deterministic(generated, tmp_path):
    lib = load_samples()
    texts, vectors, _ = helpgen.generate(lib, VERSION, tmp_path)
    assert texts == generated["texts"]


def test_name_clash_is_an_error(tmp_path, generated):
    lib = load_samples()
    lib.funcs.append(generated["funcs"]["hilfe"])
    with pytest.raises(BuildError, match="generated by the build"):
        helpgen.generate(lib, VERSION, tmp_path)


def test_clean_text_for_string_literals():
    assert helpgen.clean('Größe "A" ©  x') == "Größe 'A' (c) x"


# --------------------------------------------------------------------------------- scale
def _fake_entries(n_groups=29, per_group=10):
    entries = []
    for g in range(1, n_groups + 1):
        for i in range(per_group):
            name = "fn%02d%02d" % (g, i)
            kurz = ("Beschreibung %d.%d: berechnet eine Größe aus den anderen – gesuchte Größe als x eingeben, "
                    "Ergebnis als Tabelle" % (g, i))
            entries.append(helpgen.Entry(name, g, "%s(a,b,c,d)" % name, kurz))
    return entries


def test_full_size_library_stays_within_the_line_limit(tmp_path):
    """~300 functions with long descriptions: every line <= 250 characters, the functions
    still evaluate correctly (the emulator, not the device, is the judge here)."""
    groups = [{"id": g, "title": "Gruppe %d" % g} for g in range(1, 31)]
    entries = _fake_entries() + helpgen.help_entries(1, "zins", VERSION)
    texts = {"hilfe": helpgen.hilfe_bas(entries, groups, VERSION), "kapitel": helpgen.kapitel_bas(entries, 1),
             "suche": helpgen.suche_bas(entries, "zins")}
    calc = Calculator()
    for name, text in texts.items():
        lines = [ln for ln in text.splitlines() if not ln.startswith("##")]
        assert max(len(ln) for ln in lines) <= helpgen.MAX_LINE, name
        calc.eval("\n".join(lines))
    rows = _pairs(calc.eval("kapitel(17)"))
    assert [r[0] for r in rows] == ["fn17%02d" % i for i in range(10)]
    assert len(_pairs(calc.eval("hilfe()"))) == 4 + 30
    hits = _pairs(calc.eval('suche("beschreibung 17.")'))
    assert [r[0] for r in hits[1:]] == ["fn17%02d" % i for i in range(10)]
    assert len(_pairs(calc.eval('suche("tabelle")'))) == 1 + 29 * 10


def test_overlong_entry_is_refused():
    with pytest.raises(BuildError, match="too long"):
        helpgen.pack_pairs("zzl", [("a", "b" * 300)], start=True)
