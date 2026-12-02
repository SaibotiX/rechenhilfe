"""Step 3 of the build: the generated help functions ``ueber()``, ``hilfe()``, ``kapitel(n)``
and ``suche(text)`` (group 30), written as ordinary ``.bas`` files into ``build/generated/``.

Representation (see also the notes in tools/README.md)
-------------------------------------------------------
``hilfe()``, ``kapitel(n)`` and ``suche(text)`` return a FLAT LIST OF TEXT PAIRS
``{"label 1","text 1","label 2","text 2",...}``, built with short statements
``zzl:=augment(zzl,{...})``.  This is exactly the "list form" of a label table, so

* the same code runs on every device - no matrix with strings is ever created, nothing has
  to be rewritten at install time (the functions have no ``alt`` lines);
* the app shows the result as a two-column table on every device (the build marks the three
  functions with ``ret="table"``, ``K=2`` in DATA.funcs);
* CONVENTIONS.md is obeyed literally: a label table may only be a literal in a ``Return``
  statement, and a literal is limited to one line of 250 characters - that is 2 to 3 rows of
  this kind of text, while the real tables have up to 34 rows (hilfe) or one row per match
  (suche, unknown before the call).  Building a string matrix row by row with colAugment would
  need variables that hold label tables, which the conventions (and the linter) forbid.

Nothing here lower-cases at run time (Basic has no such function): ``suche`` compares the
search text with lower-cased copies of "name kurz" that are produced here.  The user types
the search text in lower case.

The expected values of the generated vectors are computed here from the metadata, not by the
emulator.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .common import BuildError, Report, write_text
from . import sources, vectorrun
from .sources import Func, Library

import appdata                                                        # noqa: E402

HELP_GROUP = 30
MAX_LINE = 250                                  # CONVENTIONS / linter: characters per code line
LARGE_DEFINITION = 8000                         # bytes; reported (large single definitions are untried on a handheld)
COMMENT = "©"
ERR_GROUP = "Fehler: Gruppe nicht vorhanden – hilfe() zeigt die Nummern"
ERR_NOT_TEXT = "Fehler: Suchtext in Anführungszeichen eingeben"
ERR_EMPTY = "Fehler: Suchtext ist leer"
NOT_FOUND = "Keine Funktion gefunden – Suchtext klein schreiben"
SEARCH_HEADER = "Suche"
PREFERRED_QUERIES = ("zins", "kreis", "mittel", "gleich")
LIST_TABLE_FUNCTIONS = ("hilfe", "kapitel", "suche")       # results are flat lists of pairs (K = 2)


@dataclass
class Entry:
    """What the help functions know about one library function."""

    name: str
    group: int
    syntax: str
    kurz: str

    @property
    def text(self) -> str:
        """``(params): kurz`` - shown next to the name."""
        params = self.syntax[len(self.name):] if self.syntax.startswith(self.name) else self.syntax
        return clean("%s: %s" % (params, self.kurz))

    @property
    def haystack(self) -> str:
        """Lower-cased text that suche() searches: name and short description."""
        return clean("%s %s" % (self.name, self.kurz)).lower()


def clean(text: str) -> str:
    """Text that may stand inside a Basic string literal (no ``"``, no comment sign)."""
    return " ".join(text.replace('"', "'").replace(COMMENT, "(c)").split())


def lit(text: str) -> str:
    return '"' + clean(text) + '"'


def pack_pairs(var: str, pairs: list[tuple[str, str]], start: bool) -> list[str]:
    """Statements that put ``pairs`` into the list ``var``: ``var:={...}`` (when ``start``) and
    ``var:=augment(var,{...})``, each at most MAX_LINE characters, as many pairs per line as fit."""
    lines: list[str] = []
    current: list[str] = []

    def line_for(items: list[str], first: bool) -> str:
        body = ",".join(items)
        return "%s:={%s}" % (var, body) if first else "%s:=augment(%s,{%s})" % (var, var, body)

    for label, text in pairs:
        item = "%s,%s" % (lit(label), lit(text))
        first = start and not lines
        if current and len(line_for(current + [item], first)) > MAX_LINE:
            lines.append(line_for(current, first))
            current = []
            first = False
        if len(line_for([item], first)) > MAX_LINE:
            raise BuildError("help functions: the entry %s is too long for one code line of %d characters"
                             % (item, MAX_LINE))
        current.append(item)
    if current:
        lines.append(line_for(current, start and not lines))
    return lines


def header(name: str, syntax: str, kurz: str, params: list[tuple[str, str, str]], beispiel: str,
           hinweis: str | None = None) -> list[str]:
    lines = ["## name: %s" % name, "## gruppe: %d" % HELP_GROUP, "## syntax: %s" % syntax, "## kurz: %s" % kurz]
    lines += ["## param: %s | %s | %s" % p for p in params]
    lines += ["## beispiel: %s" % beispiel]
    if hinweis:
        lines.append("## hinweis: %s" % hinweis)
    return lines


# --------------------------------------------------------------------- functions
def hilfe_rows(entries: list[Entry], groups: list[dict], version: str) -> list[tuple[str, str]]:
    used = sorted({e.group for e in entries})
    titles = {g["id"]: g["title"] for g in groups}
    rows = [
        ("mathe", "Version %s – %d Funktionen in %d Gruppen" % (version, len(entries), len(used))),
        ("kapitel(n)", "zeigt die Funktionen der Gruppe n"),
        ("suche(text)", "sucht text in Namen und Beschreibungen (klein, in Anführungszeichen)"),
        ("x", "x = gesuchte Größe: die Unbekannte als x eingeben"),
    ]
    return rows + [(str(g), titles[g]) for g in used]


def hilfe_bas(entries: list[Entry], groups: list[dict], version: str) -> str:
    lines = header("hilfe", "hilfe()", "Übersicht: Bedienung der Bibliothek und Liste der Gruppen", [], "hilfe()")
    lines += ["Define LibPub hilfe()=Func", COMMENT + "hilfe(): Übersicht – Bedienung und Liste der Gruppen", "Local zzl"]
    lines += pack_pairs("zzl", hilfe_rows(entries, groups, version), start=True)
    lines += ["Return zzl", "EndFunc"]
    return "\n".join(lines) + "\n"


def kapitel_rows(entries: list[Entry], group: int) -> list[tuple[str, str]]:
    return [(e.name, e.text) for e in entries if e.group == group]


def kapitel_bas(entries: list[Entry], example_group: int) -> str:
    lines = header("kapitel", "kapitel(n)", "Liste der Funktionen der Gruppe n (Nummern: siehe hilfe())",
                   [("n", "Nummer der Gruppe (siehe hilfe())", str(example_group))], "kapitel(%d)" % example_group)
    lines += ["Define LibPub kapitel(zzn)=Func", COMMENT + "kapitel(n): Liste der Funktionen der Gruppe n (siehe hilfe())",
              "Local zzl",
              # kapitel(x) or kapitel("5"): an If on "x=5" would stop with an error instead of the hint
              'If getType(zzn)/="NUM" Then', 'Return "%s"' % ERR_GROUP, "EndIf"]
    for i, group in enumerate(sorted({e.group for e in entries})):
        lines.append("%s zzn=%d Then" % ("If" if i == 0 else "ElseIf", group))
        lines += pack_pairs("zzl", kapitel_rows(entries, group), start=True)
    lines += ["Else", 'Return "%s"' % ERR_GROUP, "EndIf", "Return zzl", "EndFunc"]
    return "\n".join(lines) + "\n"


def suche_matches(entries: list[Entry], query: str) -> list[Entry]:
    """What suche(query) must find (Python model of the generated code)."""
    return [e for e in entries if query in e.haystack]


def suche_bas(entries: list[Entry], example_query: str) -> str:
    lines = header("suche", "suche(text)", "Sucht einen Text in den Namen und Beschreibungen aller Funktionen",
                   [("text", "Suchtext in Kleinbuchstaben und in Anführungszeichen", '"%s"' % example_query)],
                   'suche("%s")' % example_query,
                   hinweis='Suchtext klein schreiben und in Anführungszeichen setzen, z. B. suche("%s")' % example_query)
    lines += [
        "Define LibPub suche(zzt)=Func",
        COMMENT + "suche(text): Sucht text (klein geschrieben) in Namen und Beschreibungen",
        "Local zzl",
        'If getType(zzt)="NUM" Then', 'Return "%s"' % ERR_NOT_TEXT, "EndIf",
        "If dim(zzt)=0 Then", 'Return "%s"' % ERR_EMPTY, "EndIf",
        'zzl:={"%s",zzt}' % SEARCH_HEADER,
    ]
    for e in entries:
        test = "If inString(%s,zzt)>0 Then" % lit(e.haystack)
        add = "zzl:=augment(zzl,{%s,%s})" % (lit(e.name), lit(e.text))
        for line in (test, add):
            if len(line) > MAX_LINE:
                raise BuildError("help functions: the suche() line for %s has %d characters (maximum %d)"
                                 % (e.name, len(line), MAX_LINE))
        lines += [test, add, "EndIf"]
    lines += ["If dim(zzl)=2 Then", 'Return "%s"' % NOT_FOUND, "EndIf", "Return zzl", "EndFunc"]
    return "\n".join(lines) + "\n"


def help_entries(example_group: int, example_query: str, version: str) -> list[Entry]:
    """Entries of the four help functions themselves (from the metadata lines written above)."""
    out = []
    for text in (hilfe_bas([], [], version), kapitel_bas([], example_group), suche_bas([], example_query),
                 appdata.ueber_bas(version, HELP_GROUP)):
        src = appdata.parse_bas(text, "<generated>")
        out.append(Entry(src.name, src.group, src.syntax, src.kurz))
    return out


def choose_query(entries: list[Entry]) -> str:
    for q in PREFERRED_QUERIES:
        if suche_matches(entries, q):
            return q
    return entries[0].name


# ----------------------------------------------------------------------- vectors
def nonsense_query(entries: list[Entry]) -> str:
    """A search text that occurs in no name and no description."""
    for q in ("qqqq", "xqzy", "zzqqzz", "qxqxqxqx"):
        if not suche_matches(entries, q):
            return q
    raise BuildError("help functions: no search text without a match found for the vectors")


def help_vectors(entries: list[Entry], groups: list[dict], version: str, query: str) -> list[dict]:
    """Vectors of the generated functions; expected values come from the metadata.

    Order matters: for each function the first vectors become its device self-tests (step 5).
    They avoid indexing a call result (``f()[i]``), which the app cannot work around for text
    results if a handheld should refuse it: ``dim(...)`` of the whole list and whole-result
    texts come first."""
    used = sorted({e.group for e in entries})
    hilfe = hilfe_rows(entries, groups, version)
    found = suche_matches(entries, query)
    exact = {"tol": "abs 0"}
    first = kapitel_rows(entries, used[0])
    vectors = [
        {"fn": "ueber", "call": "ueber()", "source": "build", "checks": [{"string": version}]},
        {"fn": "hilfe", "call": "dim(hilfe())", "source": "build", "checks": [{"value": 2 * len(hilfe), **exact}]},
        {"fn": "kapitel", "call": "dim(kapitel(%d))" % used[0], "source": "build",
         "checks": [{"value": 2 * len(first), **exact}]},
        {"fn": "kapitel", "call": "kapitel(0)", "source": "build", "checks": [{"string": ERR_GROUP}]},
        {"fn": "kapitel", "call": "kapitel(y)", "source": "build", "checks": [{"string": ERR_GROUP}]},
        {"fn": "suche", "call": 'dim(suche("%s"))' % query, "source": "build",
         "checks": [{"value": 2 + 2 * len(found), **exact}]},
        {"fn": "suche", "call": 'suche("%s")' % nonsense_query(entries), "source": "build",
         "checks": [{"string": NOT_FOUND}]},
        {"fn": "hilfe", "call": "hilfe()[1]", "source": "build", "checks": [{"string": hilfe[0][0]}]},
        {"fn": "hilfe", "call": "hilfe()[%d]" % (2 * len(hilfe)), "source": "build",
         "checks": [{"string": clean(hilfe[-1][1])}]},
    ]
    for g in used[1:]:
        rows = kapitel_rows(entries, g)
        vectors.append({"fn": "kapitel", "call": "dim(kapitel(%d))" % g, "source": "build",
                        "checks": [{"value": 2 * len(rows), **exact}]})
    for g in used:
        rows = kapitel_rows(entries, g)
        vectors.append({"fn": "kapitel", "call": "kapitel(%d)[1]" % g, "source": "build", "checks": [{"string": rows[0][0]}]})
        vectors.append({"fn": "kapitel", "call": "kapitel(%d)[%d]" % (g, 2 * len(rows)), "source": "build",
                        "checks": [{"string": rows[-1][1]}]})
    vectors += [
        {"fn": "suche", "call": 'suche("%s")[2]' % query, "source": "build", "checks": [{"string": query}]},
        {"fn": "suche", "call": 'suche("%s")[3]' % query, "source": "build", "checks": [{"string": found[0].name}]},
        {"fn": "suche", "call": 'suche("%s")[%d]' % (query, 2 + 2 * len(found)), "source": "build",
         "checks": [{"string": found[-1].text}]},
        {"fn": "suche", "call": "suche(5)", "source": "build", "checks": [{"string": ERR_NOT_TEXT}]},
        {"fn": "suche", "call": 'suche("")', "source": "build", "checks": [{"string": ERR_EMPTY}]},
        {"fn": "suche", "call": 'dim(suche("suche"))', "source": "build",
         "checks": [{"value": 2 + 2 * len(suche_matches(entries, "suche")), **exact}]},
    ]
    return vectors


# -------------------------------------------------------------------------- step
def generate(lib: Library, version: str, out_dir: Path) -> tuple[dict[str, str], list[dict], list[Entry]]:
    """Texts of the four ``.bas`` files, their vectors and the entry list (all functions)."""
    if HELP_GROUP not in {g["id"] for g in lib.groups}:
        raise BuildError("groups.json has no group %d for the help functions" % HELP_GROUP)
    clash = sorted(sources.HELP_NAMES & {f.name for f in lib.funcs})
    if clash:
        raise BuildError("the source tree defines %s; these names are generated by the build" % ", ".join(clash))
    own = [Entry(f.name, f.group, f.meta["syntax"], f.meta["kurz"]) for f in lib.funcs]
    example_group = min(e.group for e in own)
    query = choose_query(own)
    helpers = help_entries(example_group, query, version)
    order = {name: i for i, name in enumerate(lib.catalog)}
    entries = sorted(own + helpers, key=lambda e: (e.group, order.get(e.name, len(order)), e.name))
    texts = {
        "hilfe": hilfe_bas(entries, lib.groups, version),
        "kapitel": kapitel_bas(entries, example_group),
        "suche": suche_bas(entries, query),
        "ueber": appdata.ueber_bas(version, HELP_GROUP),
    }
    return texts, help_vectors(entries, lib.groups, version, query), entries


def build_help(lib: Library, version: str, out_dir: Path, report: Report, jobs: int = 1) -> tuple[list[Func], vectorrun.VectorFile]:
    """Step 3: write, lint and execute the help functions.  Returns their ``Func`` objects (not
    yet part of ``lib``) and their vector file."""
    texts, vectors, _entries = generate(lib, version, out_dir)
    out_dir = Path(out_dir)
    if out_dir.exists():
        for old in list(out_dir.glob("*.bas")) + list(out_dir.glob("*.json")):
            old.unlink()
    for name, text in sorted(texts.items()):
        write_text(out_dir / (name + ".bas"), text)
    vector_path = out_dir / "generated.json"
    write_text(vector_path, json.dumps(vectors, ensure_ascii=False, indent=1) + "\n")
    funcs, problems = sources.read_funcs(out_dir, generated=True)
    problems += sources.lint_funcs(funcs, lib.catalog)
    problems += sources.check_consistency(funcs, lib.groups)
    if not problems:
        problems += sources.evaluate_examples(funcs)
    if problems:
        raise BuildError("the generated help functions are not clean (bug in tools/buildlib/helpgen.py)", problems)
    for f in funcs:
        code = f.newline_form()
        report.info("%-8s %5d lines, %6d bytes, longest line %d characters" % (
            f.name + "()", len(f.emu.code_lines), len(code.encode("utf-8")), max(len(t) for _, t in f.emu.code_lines)))
    vfiles = vectorrun.load_files([vector_path])
    vectorrun.execute(out_dir, vfiles, jobs=1)
    failures = [ln for v in vfiles for ln in vectorrun.vector_report(v.failed).split("\n")[:-1] if v.failed]
    if failures:
        raise BuildError("vectors of the generated help functions FAILED (bug in tools/buildlib/helpgen.py)", failures)
    report.info("lint OK; %d generated vectors passed in all %d runs" % (
        len(vectors), sum(r.runs for r in vfiles[0].results)))
    big = ["%s() %.1f KB" % (f.name, len(f.newline_form().encode("utf-8")) / 1000) for f in sorted(funcs, key=lambda f: f.name)
           if len(f.newline_form().encode("utf-8")) > LARGE_DEFINITION]
    report.put("help_sizes", {f.name: len(f.newline_form().encode("utf-8")) for f in funcs})
    if big:
        report.warn("large generated definitions: %s.  No size limit for a Define through math.eval is documented, "
                    "and nothing this large has been tried on a handheld (the largest definition known to work has "
                    "about 0.7 KB); they cannot be split, because every library function must be self-contained "
                    "and its name must be one of CATALOG.md.  If a handheld refuses one, the installation report "
                    "names it and only that help function is missing - the app's own menus and search do not use "
                    "them (simulated in tools/buildlib/tests: EmuDevice(max_define=...)).  The German guide should "
                    "say so" % ", ".join(big))
    return sources.sort_funcs(funcs, lib.catalog), vfiles[0]
