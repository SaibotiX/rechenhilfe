"""Step 7 of the build: the definitions as plain text.

``dist/mathe_definitionen.txt``   all definitions in newline form, a blank line between two
                                  functions, after a German header that explains how to paste
                                  them into a Calculator page of the manufacturer's computer
                                  software
``dist/einzeln/<name>.txt``       exactly one definition per file, nothing else

The code uses only spellings that exist on a PC keyboard (``:=``, ``<=``, ``/=``, ``sqrt(``,
``pi`` ...); the build checks that again.  Special characters occur only inside string
literals and in the (c) help line.  The files are UTF-8 with a byte-order mark and CR LF line
ends, so that every Windows editor shows them correctly.
"""
from __future__ import annotations

from pathlib import Path

from .common import BuildError, Report, remove
from .sources import Library

COMMENT = "©"
RULE = "=" * 78


def header(version: str, count: int) -> list[str]:
    return [
        "mathe – alle Funktionsdefinitionen als Text",
        "Version %s, %d Funktionen" % (version, count),
        RULE,
        "",
        "Diese Datei ist ein ERSATZWEG. Der normale Weg ist die fertige Datei mathe.tns",
        "(siehe Anleitung): Sie installiert alle Funktionen von selbst. Diese Textdatei",
        "brauchen Sie nur, wenn mathe.tns auf Ihrem Gerät nicht funktioniert und Sie die",
        "Computer-Software des Herstellers (Windows oder macOS) zur Verfügung haben.",
        "",
        "So fügen Sie die Funktionen in der Computer-Software des Herstellers ein:",
        "",
        "  1. Neues Dokument anlegen und eine Calculator-Seite einfügen",
        "     (Menü Einfügen > Calculator).",
        "  2. In dieser Datei EINE Definition markieren – von der Zeile",
        "     \"Define LibPub ...\" bis einschließlich der Zeile \"EndFunc\" – und",
        "     kopieren (Strg+C). Im Ordner \"einzeln\" liegt jede Definition auch als",
        "     eigene Datei; dort können Sie einfach alles markieren (Strg+A).",
        "  3. In die Eingabezeile der Calculator-Seite klicken, einfügen (Strg+V) und",
        "     die Eingabetaste drücken. Die Meldung \"Fertig\" bestätigt, dass die",
        "     Funktion definiert wurde.",
        "  4. Für die nächste Funktion wiederholen: immer nur eine Definition pro",
        "     Einfügen. Die Reihenfolge ist egal, keine Funktion braucht eine andere.",
        "  5. Dokument unter dem Namen mathe.tns im Bibliotheksordner speichern",
        "     (den Ordner MyLib, den die Software in Ihrem Dokumente-Ordner anlegt)",
        "     und im Menü Extras den Punkt \"Bibliotheken aktualisieren\" wählen.",
        "     Danach das Dokument auf den Taschenrechner in den Ordner MyLib übertragen.",
        "",
        "Wichtig – das konnten wir NICHT ausprobieren (wir haben weder die Software noch",
        "einen Taschenrechner):",
        "",
        "  * Das Handbuch beschreibt mehrzeilige Definitionen in der Eingabezeile",
        "    nur getippt (neue Zeile: Alt gedrückt halten und die Eingabetaste",
        "    drücken). Ob die Software einen kopierten mehrzeiligen Text mit seinen",
        "    Zeilenumbrüchen annimmt, steht in keinem Handbuch. Klappt das Einfügen",
        "    nicht, die Definition Zeile für Zeile eingeben und jede Zeile mit",
        "    Alt+Eingabetaste abschließen, erst nach \"EndFunc\" die Eingabetaste",
        "    allein drücken.",
        "  * Die Zeile mit dem Zeichen © ist der Hilfetext, der später im Katalog",
        "    erscheint. Nimmt die Software diese Zeile nicht an, kann sie weggelassen",
        "    werden; die Funktion rechnet ohne sie genauso.",
        "",
        "Schreibweise: Der Programmtext verwendet nur Zeichen einer PC-Tastatur",
        "(:= <= >= /= sqrt() pi). Sonderzeichen (ä, ö, ü, ß, ², α, π ...) kommen nur in",
        "Texten zwischen Anführungszeichen und in der ©-Zeile vor.",
        "",
        RULE,
        "",
    ]


def check_ascii(lib: Library) -> list[str]:
    """Code lines whose text outside string literals is not plain ASCII (the (c) line excepted)."""
    problems = []
    for f in lib.funcs:
        for no, text in f.emu.code_lines:
            if text.startswith(COMMENT):
                continue
            outside, in_string = [], False
            for c in text:
                if c == '"':
                    in_string = not in_string
                elif not in_string:
                    outside.append(c)
            bad = sorted({c for c in outside if ord(c) > 126 or (ord(c) < 32 and c != "\t")})
            if bad:
                problems.append("%s:%d: non-ASCII outside a string: %s" % (
                    f.path, no, " ".join("U+%04X" % ord(c) for c in bad)))
    return problems


def write_crlf(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8-sig"))


def write_definitions(lib: Library, version: str, dist: Path, report: Report) -> None:
    """Step 7.  ``dist``: the (staging) dist folder."""
    problems = check_ascii(lib)
    if problems:
        raise BuildError("the definitions are not typeable on a PC keyboard", problems)
    funcs = sorted(lib.funcs, key=lambda f: f.name)
    lines = header(version, len(funcs))
    single = dist / "einzeln"
    remove(single)
    for i, f in enumerate(funcs):
        code = [text for _, text in f.emu.code_lines]
        if i:
            lines.append("")
        lines += code
        write_crlf(single / (f.name + ".txt"), code)
    all_file = dist / "mathe_definitionen.txt"
    write_crlf(all_file, lines)
    report.info("%s: %d definitions, %d lines, %d bytes" % (all_file, len(funcs), len(lines), all_file.stat().st_size))
    report.info("%s: %d files" % (single, len(funcs)))
