"""Step 4: build/catalog.json - metadata + example call with its emulator result as text."""
from __future__ import annotations

import json

import pytest

from buildlib import catalog

from .conftest import VERSION, quiet

FIELDS = {"name", "group", "package", "generated", "syntax", "kurz", "params", "hinweis", "spalten",
          "help", "returns", "example"}


@pytest.fixture(scope="module")
def cat(help_lib):
    return catalog.build_catalog(help_lib.lib, VERSION, quiet())


def _fn(cat, name):
    return next(f for f in cat["functions"] if f["name"] == name)


def test_every_function_with_all_fields(cat, help_lib):
    assert cat["version"] == VERSION
    assert [f["name"] for f in cat["functions"]] == [f.name for f in help_lib.lib.funcs]
    for f in cat["functions"]:
        assert set(f) == FIELDS, f["name"]
        assert f["example"]["call"] == next(x.beispiel for x in help_lib.lib.funcs if x.name == f["name"])
        assert f["example"]["result"]["text"]
    assert {g["id"] for g in cat["groups"]} == set(range(1, 31))
    assert sum(g["count"] for g in cat["groups"]) == len(cat["functions"])


def test_metadata(cat):
    z = _fn(cat, "zinseszins")
    assert (z["group"], z["package"], z["syntax"]) == (21, "samples", "zinseszins(K0,i,n,Kn)")
    assert z["params"][0] == {"name": "K0", "text": "Anfangskapital", "example": "2000"}
    assert z["returns"] == "table" and z["hinweis"] is None
    assert _fn(cat, "suche")["hinweis"] and _fn(cat, "suche")["generated"] is True


def test_example_results_as_plain_text(cat):
    z = _fn(cat, "zinseszins")["example"]["result"]
    assert z["kind"] == "table"
    assert z["text"].splitlines()[-1] == "Kn: 2837.038225"              # Float 10, like the app
    k = _fn(cat, "kreis")["example"]["result"]
    row = next(r for r in k["rows"] if r["label"] == "Fläche A")
    assert row["values"][0] == {"exact": "25*π", "approx": "78.53981634"}
    q = _fn(cat, "quadgl")["example"]["result"]
    x1 = next(r for r in q["rows"] if r["label"] == "x1")["values"][0]
    assert x1["approx"] == "−0.6180339887" and "√" in x1["exact"]
    a = _fn(cat, "ableitung")["example"]["result"]
    assert a["kind"] == "value" and "cos(x)" in a["exact"] and a["approx"] is None
    g = _fn(cat, "geomittel")["example"]["result"]
    assert g == {"kind": "value", "exact": "1.037437984", "approx": None, "text": "1.037437984"}
    assert _fn(cat, "ueber")["example"]["result"]["text"] == VERSION
    h = _fn(cat, "hilfe")["example"]["result"]
    assert h["kind"] == "table" and h["rows"][0]["label"] == "mathe"
    assert h["rows"][0]["values"][0]["string"] is True


def test_written_as_json(cat, tmp_path):
    path = tmp_path / "catalog.json"
    catalog.write_catalog(cat, path)
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(cat))


def test_number_helpers():
    assert catalog.no_trailing_point("2000.") == "2000"
    assert catalog.no_trailing_point("{1.,2.5}") == "{1,2.5}"
    assert catalog.is_number("−5") and catalog.is_number("1.2E−5") and not catalog.is_number("5*π")
    assert catalog.approx_for("25*π", "78.53981634") == "78.53981634"
    assert catalog.approx_for("5", "5") is None
    assert catalog.approx_for("2.5", "2.5000001") is None
