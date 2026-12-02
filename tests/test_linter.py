"""Linter tests: a correct file is clean, and every rule fires on a deliberately bad snippet."""
from __future__ import annotations

from pathlib import Path

import pytest

from emulator import cli
from emulator.library import read_source
from emulator.linter import lint_paths, lint_source

GOOD_META = [
    "## name: heron",
    "## gruppe: 6",
    "## syntax: heron(a,b,c)",
    "## kurz: Dreiecksfläche nach Heron",
    "## param: a | Seite a | 3",
    "## param: b | Seite b | 4",
    "## param: c | Seite c | 5",
    "## beispiel: heron(3,4,5)",
]
GOOD_CODE = [
    "Define LibPub heron(zza,zzb,zzc)=Func",
    "©heron(a,b,c): Dreiecksfläche nach Heron",
    "Local zzs,zzi,zzl",
    "zzs:=(zza+zzb+zzc)/2",
    "If zza<=0 Then",
    'Return "Fehler: Seiten müssen positiv sein"',
    "EndIf",
    "zzl:={zza,zzb,zzc}",
    "For zzi,1,3",
    "zzl[zzi]:=zzs-zzl[zzi]",
    "EndFor",
    "Return sqrt(zzs*zzl[1]*zzl[2]*zzl[3])",
    "EndFunc",
]


def write(tmp_path: Path, meta: list[str], code: list[str], name: str = "heron", newline: str = "\n") -> Path:
    path = tmp_path / f"{name}.bas"
    path.write_bytes((newline.join(meta + code) + newline).encode("utf-8"))
    return path


def rules(tmp_path, meta=None, code=None, name="heron", newline="\n", **kw) -> list[str]:
    path = write(tmp_path, GOOD_META if meta is None else meta, GOOD_CODE if code is None else code, name, newline)
    return [m.rule for m in lint_source(read_source(path), **kw)]


def with_line(lines: list[str], old: str, *new: str) -> list[str]:
    assert old in lines, old
    i = lines.index(old)
    return lines[:i] + list(new) + lines[i + 1:]


def test_good_file_is_clean(tmp_path):
    assert rules(tmp_path) == []


def test_message_format(tmp_path):
    path = write(tmp_path, GOOD_META, with_line(GOOD_CODE, "zzs:=(zza+zzb+zzc)/2", "zzs:=2zza"))
    messages = lint_source(read_source(path))
    assert len(messages) == 1
    assert str(messages[0]).startswith(f"{path}:12: implicit-mult: ")       # 8 metadata lines + code line 4


# ------------------------------------------------------------------ section 1: file format
@pytest.mark.parametrize("rule,meta", [
    ("meta-missing", [m for m in GOOD_META if not m.startswith("## beispiel")]),
    ("meta-missing", [m for m in GOOD_META if not m.startswith("## kurz")]),
    ("meta-duplicate", GOOD_META + ["## gruppe: 7"]),
    ("meta-key", GOOD_META + ["## autor: ich"]),
    ("meta-key", GOOD_META + ["## nur text"]),
    ("meta-name", with_line(GOOD_META, "## name: heron", "## name: kreis")),
    ("meta-gruppe", with_line(GOOD_META, "## gruppe: 6", "## gruppe: 31")),
    ("meta-gruppe", with_line(GOOD_META, "## gruppe: 6", "## gruppe: sechs")),
    ("meta-kurz", with_line(GOOD_META, "## kurz: Dreiecksfläche nach Heron", "## kurz: " + "x" * 71)),
    ("meta-kurz", with_line(GOOD_META, "## kurz: Dreiecksfläche nach Heron", "## kurz:")),
    ("meta-syntax", with_line(GOOD_META, "## syntax: heron(a,b,c)", "## syntax: heron(a,b)")),
    ("meta-syntax", with_line(GOOD_META, "## syntax: heron(a,b,c)", "## syntax: Heron a b c")),
    ("meta-param", [m for m in GOOD_META if m != "## param: c | Seite c | 5"]),
    ("meta-param", with_line(GOOD_META, "## param: c | Seite c | 5", "## param: c | Seite c")),
    ("meta-beispiel", with_line(GOOD_META, "## beispiel: heron(3,4,5)", "## beispiel: heron(3,4)")),
    ("meta-beispiel", with_line(GOOD_META, "## beispiel: heron(3,4,5)", "## beispiel: heron(3,4,")),
    ("meta-beispiel", with_line(GOOD_META, "## beispiel: heron(3,4,5)", "## beispiel: heron(0,4,5)")),   # returns Fehler
    ("meta-beispiel", with_line(GOOD_META, "## beispiel: heron(3,4,5)", "## beispiel: heron(x,4,5)")),   # undecidable If
    ("meta-duplicate", GOOD_META + ["## hinweis: a", "## hinweis: b"]),
    ("meta-spalten", GOOD_META + ["## spalten: Jahr | | Rest"]),
    ("meta-spalten", GOOD_META + ["## spalten:"]),
    ("meta-hinweis", GOOD_META + ["## hinweis:"]),
])
def test_metadata_rules(tmp_path, rule, meta):
    assert rule in rules(tmp_path, meta=meta)


def test_optional_metadata_keys(tmp_path):
    """CONVENTIONS §1: '## spalten: A | B | C' and '## hinweis: ...' are optional keys."""
    assert rules(tmp_path, meta=GOOD_META + ["## spalten: Jahr | Zinsen | Rest", "## hinweis: x ohne Wert"]) == []
    src = read_source(write(tmp_path, GOOD_META + ["## spalten: Jahr | Zinsen", "## hinweis: Tipp"], GOOD_CODE))
    assert src.meta["spalten"] == "Jahr | Zinsen" and src.meta["hinweis"] == "Tipp"


def test_metadata_position_and_file_name(tmp_path):
    assert "meta-position" in rules(tmp_path, meta=GOOD_META[:-1], code=GOOD_CODE[:3] + ["## beispiel: heron(3,4,5)"] + GOOD_CODE[3:])
    assert "meta-name" in rules(tmp_path, name="andere", catalog=None)


@pytest.mark.parametrize("rule,code", [
    ("define-line", with_line(GOOD_CODE, GOOD_CODE[0], "Define heron(zza,zzb,zzc)=Func")),
    ("define-line", with_line(GOOD_CODE, GOOD_CODE[0], "Define LibPriv heron(zza,zzb,zzc)=Func")),
    ("define-line", with_line(GOOD_CODE, GOOD_CODE[0], "define libpub heron(zza,zzb,zzc)=func")),
    ("define-line", with_line(GOOD_CODE, GOOD_CODE[0], "Define LibPub heron(zza, zzb, zzc)=Func")),
    ("define-line", with_line(GOOD_CODE, GOOD_CODE[0], "Define LibPub heron(zza,zzb,zzc)=", "Func")),
    ("define-line", GOOD_CODE + ["zza:=1"]),
    ("func-only", ["Define LibPub heron(zza,zzb,zzc)=Prgm", GOOD_CODE[1], "Disp zza", "EndPrgm"]),
    ("comment-line", GOOD_CODE[:1] + GOOD_CODE[2:]),
    ("comment-line", with_line(GOOD_CODE, GOOD_CODE[1], "©heron(a,b,c): " + "x" * 70)),
    ("comment-line", with_line(GOOD_CODE, GOOD_CODE[1], "©Dreiecksfläche nach Heron")),
    ("comment-extra", with_line(GOOD_CODE, "EndIf", "EndIf", "©zweiter Kommentar")),
    ("comment-extra", with_line(GOOD_CODE, "zzs:=(zza+zzb+zzc)/2", "zzs:=(zza+zzb+zzc)/2 ©halber Umfang")),
    ("endfunc-line", GOOD_CODE[:-1] + ["EndFunc "]),
    ("endfunc-line", GOOD_CODE[:-1] + ["endfunc"]),
    ("colon-separator", with_line(GOOD_CODE, "zzs:=(zza+zzb+zzc)/2", "zzs:=zza:zzs:=(zzs+zzb+zzc)/2")),
    ("blank-line", with_line(GOOD_CODE, "EndIf", "EndIf", "")),
    ("line-length", with_line(GOOD_CODE, "zzs:=(zza+zzb+zzc)/2", "zzs:=(zza+zzb+zzc)/2" + "+0" * 120)),
])
def test_file_structure_rules(tmp_path, rule, code):
    assert rule in rules(tmp_path, code=code)


def test_encoding_and_line_endings(tmp_path):
    assert "line-ending" in rules(tmp_path, newline="\r\n")
    path = tmp_path / "heron.bas"
    path.write_bytes("\n".join(GOOD_META + GOOD_CODE).encode("latin-1"))
    assert [m.rule for m in lint_paths([path])] == ["encoding"]
    assert [m.rule for m in lint_paths([tmp_path / "missing.bas"])] == ["encoding"]


# ------------------------------------------------------------------------ section 2: names
def variant(tmp_path, name: str, params: str, *statements: str, catalog=None):
    """Lint a function ``name(params)`` with the given body (metadata generated to match)."""
    plist = [p for p in params.split(",") if p]
    display = ",".join(chr(97 + i) for i in range(len(plist)))
    meta = [f"## name: {name}", "## gruppe: 6", f"## syntax: {name}({display})", "## kurz: Test"]
    meta += [f"## param: {chr(97 + i)} | Wert | 1" for i in range(len(plist))]
    meta += [f"## beispiel: {name}({','.join('2' for _ in plist)})"]
    code = [f"Define LibPub {name}({params})=Func", f"©{name}({display}): Test"] + list(statements) + ["EndFunc"]
    path = write(tmp_path, meta, code, name)
    return [m.rule for m in lint_source(read_source(path), catalog=catalog, run_example=False)]


@pytest.mark.parametrize("rule,name,params,statements", [
    ("name-format", "heronsformelsehrlang", "zza", ["Return zza"]),
    ("name-format", "he_ron", "zza", ["Return zza"]),
    ("name-builtin", "sum", "zza", ["Return zza"]),
    ("name-builtin", "taylor", "zza", ["Return zza"]),
    ("zz-prefix", "heron", "a", ["Return a"]),
    ("zz-prefix", "heron", "zz", ["Return zz"]),
    ("zz-prefix", "heron", "zzabcdefghijklmn", ["Return zzabcdefghijklmn"]),
    ("zz-prefix", "heron", "zza", ["Local s", "s:=zza", "Return s"]),
    ("zz-prefix", "heron", "zza", ["Local zzB", "Return zza"]),
    ("local-duplicate", "heron", "zza", ["Local zzb,zzb", "Return zza"]),
    ("local-duplicate", "heron", "zza", ["Local zza", "Return zza"]),
    ("local-duplicate", "heron", "zza,zza", ["Return zza"]),
    ("x-identifier", "heron", "zza", ["Return zza*x"]),
    ("x-identifier", "heron", "zza", ["Return derivative(zza,x)"]),
    ("x-identifier", "heron", "zza", ["Return nSolve(x^2=zza,zza)"]),
    ("global-symbol", "heron", "zza", ["Return zza*y"]),
    ("global-symbol", "heron", "zza", ["Return zza+yy4"]),
    ("local-unassigned", "heron", "zza", ["Local zzb", "Return zza+zzb"]),
    ("local-unassigned", "heron", "zza", ["Local zzb", "If zza>0 Then", "zzb:=1", "EndIf", "Return zzb"]),
    ("local-unassigned", "heron", "zza", ["Local zzb,zzi", "For zzi,1,zza", "zzb:=zzi", "EndFor", "Return zzb"]),
    ("local-unassigned", "heron", "zza", ["Local zzb", "zzb:=zzb+1", "Return zzb"]),
    ("local-symbol", "heron", "zza", ["Local zzi", "zzi:=1", "Return seq(zzi^2,zzi,1,zza)"]),
    ("local-symbol", "heron", "zza", ["Local zzi", "zzi:=1", "Return sumSeq(zzi,zzi,1,zza)"]),
    ("local-symbol", "heron", "zza", ["Local zzi", "zzi:=1", "Return prodSeq(zzi,zzi,1,zza)"]),
    ("local-symbol", "heron", "zza", ["Local zzt", "zzt:=zza", "Return zeros(zzt^2-4,zzt)"]),
    ("local-symbol", "heron", "zza", ["Local zzt", "zzt:=zza", "Return nSolve(zzt^2=2,zzt=1)"]),
    ("local-symbol", "heron", "zza", ["Local zzt,zzu", "zzt:=zza", "zzu:=zza", "Return solve(zzt=1 and zzu=2,{zzt,zzu})"]),
    ("library-call", "heron", "zza", ["Return kreis(zza,x,x)"]),
    ("library-call", "heron", "zza", ["Return heron(zza-1)"]),
    ("library-call", "heron", "zza", ["Return mathe\\kreis(zza,1,1)"]),
])
def test_name_rules(tmp_path, rule, name, params, statements):
    catalog = {"heron", "kreis", "sum", "taylor", "heronsformelsehrlang", "he_ron"}
    assert rule in variant(tmp_path, name, params, *statements, catalog=catalog)


def test_catalog_rule(tmp_path):
    assert "name-catalog" in variant(tmp_path, "meinefunktion", "zza", "Return zza", catalog={"heron"})
    assert "name-catalog" not in variant(tmp_path, "meinefunktion", "zza", "Return zza", catalog=None)
    path = write(tmp_path, [m.replace("heron", "frei") for m in GOOD_META], [c.replace("heron", "frei") for c in GOOD_CODE], "frei")
    assert [m.rule for m in lint_source(read_source(path))] == ["name-catalog"]       # packaged CATALOG names


def test_allowed_symbols(tmp_path):
    ok = variant(tmp_path, "heron", "zza", "Local zzm,zzr", "zzm:=setMode(2,1)",
                 "zzr:=nSolve(zza^2=2,x=1,0,10)+sum(zeros(zza^2-2,x))+derivative(yy1^2,yy1)+pi+exp(1)",
                 'If string(zza)="x" or getType(zzr)/="NUM" Then', "Return solve(zza=1,x)", "EndIf",
                 "Return zzr+limit(zza,yy2,3)+(zza|yy3=zzr)+(zza|x=2)")
    assert ok == []


# ------------------------------------------------------------------- section 3: statements
@pytest.mark.parametrize("rule,statements", [
    ("statement", ["Disp zza", "Return zza"]),
    ("statement", ["Loop", "Return zza", "EndLoop"]),
    ("statement", ["Try", "Return zza", "Else", "Return 0", "EndTry"]),
    ("statement", ["Local zzi", "For zzi,1,3", "Exit", "EndFor", "Return zza"]),
    ("statement", ["Local zzi", "For zzi,1,3", "Cycle", "EndFor", "Return zza"]),
    ("statement", ["Goto ende", "Lbl ende", "Return zza"]),
    ("statement", ["DelVar zza", "Return 1"]),
    ("statement", ["Local zzl", "zzl:={2,1}", "SortA zzl", "Return zzl"]),
    ("statement", ["Define zzf(zzq)=zzq", "Return zza"]),
    ("statement", ["zza+1", "Return zza"]),
    ("statement", ["setMode(2,1)", "Return zza"]),
    ("statement", ["Stop", "Return zza"]),
    ("statement", ['Request "a",zza', "Return zza"]),
    ("store-arrow", ["Local zzb", "zza=:zzb", "Return zzb"]),
    ("assign-target", ["zzq:=zza", "Return zza"]),
    ("assign-target", ["For zzi,1,3", "EndFor", "Return zza"]),
    ("assign-target", ["zzf(zzq):=zzq", "Return zza"]),
    ("list-append", ["Local zzl", "zzl:={1}", "zzl[dim(zzl)+1]:=zza", "Return zzl"]),
    ("matrix-assign", ["Local zzm", "zzm:=newMat(2,2)", "zzm[1,2]:=zza", "Return zzm"]),
    ("if-form", ["If zza>0", "Return 1", "Return 0"]),
    ("return-value", ["Return"]),
    ("return-path", ["Local zzb", "zzb:=zza"]),
    ("return-path", ["If zza>0 Then", "Return 1", "EndIf"]),
    ("return-path", ["If zza>0 Then", "Return 1", "ElseIf zza<0 Then", "Return 2", "EndIf"]),
    ("return-path", ["Local zzi", "For zzi,1,3", "Return zzi", "EndFor"]),
    ("return-path", ["While zza>0", "Return zza", "EndWhile"]),
])
def test_statement_rules(tmp_path, rule, statements):
    assert rule in variant(tmp_path, "heron", "zza", *statements)


def test_return_in_all_branches_is_accepted(tmp_path):
    assert variant(tmp_path, "heron", "zza", "If zza>0 Then", "Return 1", "ElseIf zza<0 Then", "Return 2", "Else",
                   "Return 0", "EndIf") == []


# ------------------------------------------------------------------ section 4: expressions
@pytest.mark.parametrize("rule,statements", [
    ("non-ascii", ["Return zza≤1"]),
    ("non-ascii", ["Return √(zza)"]),
    ("non-ascii", ["Return zza·2"]),
    ("non-ascii", ["Return π*zza"]),
    ("non-ascii", ["Local zzb", "zza→zzb", "Return zzb"]),
    ("implicit-mult", ["Return 2zza"]),
    ("implicit-mult", ["Return 2(zza+1)"]),
    ("implicit-mult", ["Return (zza)(zza)"]),
    ("syntax", ["Return (zza"]),
    ("syntax", ["If zza>0", "EndIf", "Return 1"]),
    ("syntax", ["Return zza+"]),
    ("ascii-spelling", ["Return d(zza^2,zza)"]),
    ("ascii-spelling", ["Return zza@d"]),
    ("ascii-spelling", ["Return zza@t"]),
    ("at-shortcut", ["Return zza*@i"]),
    ("at-shortcut", ["Return zza*@e"]),
    ("at-shortcut", ["Return zza*@c1"]),
    ("at-shortcut", ["Return mat@>list(zza)"]),
    ("at-shortcut", ["Return list@>mat(zza,2)"]),
    ("e-notation", ["Return 2@E3*zza"]),
    ("infinity", ["Return zza+infinity"]),
    ("number-format", ["Return .5*zza"]),
    ("unary-minus", ["Return -zza"]),
    ("unary-minus", ["Return zza*-1"]),
    ("unary-minus", ["Return zza^-1"]),
    ("unary-minus", ["Return {1,-1}"]),
    ("unary-minus", ["Local zzb", "zzb:=-zza", "Return zzb"]),
    ("unary-minus", ["Return (-zza)"]),                      # CONVENTIONS.md: no prefix minus at all
    ("unary-minus", ["Return zza^(-1)"]),
    ("unary-minus", ["Return sqrt(-zza)"]),
    ("concat-operand", ['Return "a"&zza+1']),
    ("concat-operand", ['Return "a"&zza^2']),
    ("concat-operand", ['Return "a"&2']),
    ("concat-operand", ['Return 2*"a"&"b"']),
    ("concat-operand", ['Return zza&"b"']),                  # a plain variable is not an allowed operand
    ("concat-operand", ['Return "a"&mid("abc",1,1)']),       # only string(...) and format(...) calls
    ("empty-list", ["Return {}"]),
    ("matrix-literal", ["Return [[1,2][3,4]]"]),             # CONVENTIONS.md: semicolon form only
    ("matrix-literal", ['Return [["A",zza]["B",1]]']),
    ("label-length", ['Return ["Ein viel zu langes Label",zza;"B",1]']),
    ("label-length", ['Return ["Ein viel zu langes Label",zza,1;"B",1,2]']),
    ("label-char", ['Return ["a,b",zza;"B",1]']),
    ("label-char", ['Return ["a;b",zza;"B",1]']),
    ("label-char", ['Return ["a[b]",zza;"B",1]']),
    ("label-table", ["Local zzt", 'zzt:=["A",zza;"B",1]', "Return zzt"]),
    ("label-table", ['Return colAugment(["A",zza],["B",1])']),
    ("label-value", ['Return ["A",{zza,1};"B",1]']),
    ("string-quote", ['Return "a""b"']),
    ("gettype-compare", ['If getType(zza)="STR" Then', "Return 1", "EndIf", "Return 0"]),
    ("gettype-compare", ["Local zzt", "zzt:=getType(zza)", "Return zzt"]),
    ("constraint-left", ["Local zzv", "zzv:=1", "Return zza|zzv=3"]),
    ("constraint-left", ["Return zza|sin(yy1)=1"]),
    ("forbidden-function", ["Return sign(zza)"]),
    ("tvm-cpy", ["Return tvmFV(zza,5,0,1,12)"]),
    ("not-whitelisted", ["Return taylor(zza,zza,2)"]),
    ("not-whitelisted", ["Return rand()"]),
    ("unknown-function", ["Return foo(zza)"]),
    ("arity", ["Return mod(zza)"]),
    ("arity", ["Return sin(zza,1)"]),
    ("arity", ["Return seq(zza,zza,1)"]),
])
def test_expression_rules(tmp_path, rule, statements):
    assert rule in variant(tmp_path, "heron", "zza", *statements)


def test_accepted_expression_forms(tmp_path):
    assert variant(tmp_path, "heron", "zza", "Local zzs", 'zzs:="a="&string(zza)&" und "&("b")&format(zza,"f2")',
                   'Return ["Label mit 16 Zch",(0-zza)*(0-1);"s",(zzs)&(mid(zzs,1,2));"t",zza^(0-1)+0-zza]') == []
    assert variant(tmp_path, "heron", "zza", "Return [zza,1;2,3]") == []                 # semicolon form
    assert variant(tmp_path, "heron", "zza", "Return [zza,1,2]") == []                   # row vector
    assert variant(tmp_path, "heron", "zza", 'Return ["A",zza,1;"B",2,3]') == []         # 3-column label table
    assert variant(tmp_path, "heron", "zza,zzv", "Return seq(zza,zzv,1,3)") == []        # the user's variable
    assert variant(tmp_path, "heron", "zza", "Return tvmFV(zza,5,0,1,12,12)") == []


# ----------------------------------------------------------------- sections 5 and 7: modes, errors
@pytest.mark.parametrize("rule,statements", [
    ("angle-mode", ["Return sin(zza)"]),
    ("angle-mode", ["Return arctan(zza)"]),
    ("angle-mode", ["Return derivative(zza^2,zza)"]),
    ("angle-mode", ["Return integral(zza,zza)"]),
    ("angle-mode", ["Local zzm,zzr", "zzr:=cos(zza)", "zzm:=setMode(2,1)", "Return zzr"]),
    ("angle-mode", ["Local zzm", "zzm:=setMode(5,2)", "Return sin(zza)"]),
    ("setmode-form", ["Local zzm", "zzm:=setMode(2,zza)", "Return zza"]),
    ("setmode-form", ["Local zzm", "zzm:=setMode(2,4)", "Return zza"]),
    ("setmode-form", ["Local zzm", "zzm:=setMode(5,3)", "Return zza"]),
    ("setmode-form", ["Local zzm", "zzm:=setMode({2,1})", "Return zza"]),
    ("setmode-form", ["Return setMode(2,1)"]),
    ("error-string", ['Return "Fehler - falsche Eingabe"']),
    ("error-string", ['Return "Fehler:falsch"']),
])
def test_mode_and_error_rules(tmp_path, rule, statements):
    assert rule in variant(tmp_path, "heron", "zza", *statements)


def test_mode_rule_satisfied(tmp_path):
    assert variant(tmp_path, "heron", "zza", "Local zzm", "zzm:=setMode(2,2)", "Return sin(zza)") == []
    assert variant(tmp_path, "heron", "zza", "Local zzm", "zzm:=setMode(2,1)", "zzm:=setMode(5,2)",
                   'Return ["f",derivative(zza^2,zza);"Fehler",0]') == []


def test_lint_cli_and_directories(tmp_path, capsys):
    write(tmp_path, GOOD_META, GOOD_CODE)
    sub = tmp_path / "paket"
    sub.mkdir()
    write(sub, [m.replace("heron", "kreis") for m in GOOD_META],
          [c.replace("heron", "kreis") for c in with_line(GOOD_CODE, "EndIf", "EndIf", "zzs:=2zza")], "kreis")
    assert cli.main(["lint", str(tmp_path / "heron.bas")]) == 0
    capsys.readouterr()
    assert cli.main(["lint", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert f"{sub / 'kreis.bas'}:16: implicit-mult: " in out and "1 problem(s)" in out
    assert cli.main(["lint", str(tmp_path / "heron.bas"), "--catalog", "none", "--no-example"]) == 0


def test_every_rule_has_a_bad_snippet():
    """Each rule id used by the linter appears in at least one test of this file."""
    import re

    from emulator import linter
    source = Path(linter.__file__).read_text(encoding="utf-8")
    rule_ids = set(re.findall(r'self\.add\([^"\n]*?"([a-z]+(?:-[a-z]+)*)"', source))
    rule_ids |= {f"meta-{k}" for k in ("name", "gruppe", "syntax", "kurz", "beispiel")}   # f"meta-{key}"
    rule_ids |= set(re.findall(r'LintMessage\([^)]*?"([a-z-]+)"', source))
    assert len(rule_ids) >= 50
    tests = Path(__file__).read_text(encoding="utf-8")
    missing = sorted(r for r in rule_ids if r and f'"{r}"' not in tests)
    assert missing == []
