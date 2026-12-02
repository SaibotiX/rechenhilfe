#!/usr/bin/env python3
"""anleitung.html -> ANLEITUNG.md (the same content as plain Markdown).

The converter knows exactly the building blocks that anleitung.html uses (see README.md):

* ``<kbd>ctrl</kbd>``                 -> ``[ctrl]``           (key)
* ``<span class="ui">Text</span>``    -> ``**Text**``         (text on the screen)
* ``<code>``, ``<pre class="term|calc">`` -> code / code block
* ``<ol class="steps">`` with ``p.do`` / ``p.see`` / ``p.else`` -> numbered steps with
  "**Du siehst:**" and "**Sonst:**"
* ``<aside class="box tipp|achtung|anders|info">`` -> block quote with heading
* ``<figure class="shot">``           -> image + caption
* tables with a header row -> Markdown table; tables without one -> bullet list
* ``<span class="tag">``              -> rating in italics

The labels it inserts ("Du siehst", "Einstufung", "Bild", box titles) are German because the
guide is German.  Only the standard library is used.

    python docs/anleitung/html2md.py anleitung.html ANLEITUNG.md
"""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"}
BLOCK = {"section", "nav", "div", "aside", "ol", "ul", "li", "p", "h1", "h2", "h3", "h4", "h5", "h6", "table",
         "thead", "tbody", "tr", "td", "th", "pre", "figure", "figcaption", "dl", "dt", "dd", "header", "footer",
         "main", "article", "blockquote", "hr"}
SUP = str.maketrans("0123456789+-−=()nixyk", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱˣʸᵏ")
SUB = str.maketrans("0123456789+-−=()aeoxhklmnpst", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜ")
BOX_LABEL = {"tipp": "Tipp", "achtung": "Achtung", "anders": "Wenn es anders aussieht", "info": "Info"}


# --------------------------------------------------------------------------- DOM
class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict, parent: "Node | None"):
        self.tag, self.attrs, self.children, self.parent = tag, attrs, [], parent

    def cls(self) -> set[str]:
        return set((self.attrs.get("class") or "").split())

    def has(self, name: str) -> bool:
        return name in self.cls()

    def elements(self) -> list["Node"]:
        return [c for c in self.children if isinstance(c, Node)]

    def text(self) -> str:
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)


class Builder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, {k: (v or "") for k, v in attrs}, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(html: str) -> Node:
    b = Builder()
    b.feed(html)
    b.close()
    return b.root


# ------------------------------------------------------------------------ inline
def esc(text: str) -> str:
    """Escape characters that Markdown would otherwise read as formatting."""
    return re.sub(r"([*_`])", r"\\\1", text)


SUP_SET = set("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱˣʸᵏ")
SUB_SET = set("₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜ")


def sup(text: str) -> str:
    """Superscript: Unicode superscript characters if all exist, else ^(...)."""
    t = text.strip()
    conv = t.translate(SUP)
    if conv and all(ch in SUP_SET for ch in conv):
        return conv
    return "^" + (t if len(t) == 1 else "(" + t + ")")


def sub(text: str) -> str:
    """Subscript: Unicode subscript characters if all exist, else _x or _(...)."""
    t = text.strip()
    conv = t.translate(SUB)
    if conv and all(ch in SUB_SET for ch in conv):
        return conv
    return "_" + (t if re.fullmatch(r"\w+", t) else "(" + t + ")")


def code_span(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    if "`" in text:
        return "`` " + text + " ``"
    return "`" + text + "`"


class Inline:
    def __init__(self, bold: bool = False, table: bool = False):
        self.bold, self.table = bold, table

    def render(self, node: Node) -> str:
        out: list[str] = []
        prev_tag = False
        for c in node.children:
            if isinstance(c, str):
                out.append(esc(re.sub(r"\s+", " ", c)))
                if c.strip():
                    prev_tag = False
                continue
            if c.tag == "span" and c.has("tag"):
                if prev_tag:
                    out.append(" · ")
                out.append("*" + c.text().strip() + "*")
                prev_tag = True
                continue
            prev_tag = False
            out.append(self.element(c))
        return "".join(out)

    def element(self, n: Node) -> str:
        t = n.tag
        if t == "kbd":
            return "[" + Inline(table=self.table).render(n).replace("\\", "").strip() + "]"
        if t == "code":
            return code_span(n.text())
        if t in ("b", "strong"):
            if self.bold:
                return self.render(n)
            inner = Inline(bold=True, table=self.table).render(n)
            return wrap(inner, "**")
        if t in ("em", "i"):
            return wrap(self.render(n), "*")
        if t == "sup":
            return sup(n.text())
        if t == "sub":
            return esc(sub(n.text()))
        if t == "br":
            return " " if self.table else "  \n"
        if t == "a":
            href = n.attrs.get("href", "")
            inner = self.render(n)
            return "[%s](%s)" % (inner.strip(), href) if href.startswith("#") else inner
        if t == "img":
            return "![%s](%s)" % (n.attrs.get("alt", ""), n.attrs.get("src", ""))
        if t == "small":
            return self.render(n)
        if t == "span":
            if n.has("ui"):
                if self.bold:
                    return self.render(n)
                return wrap(Inline(bold=True, table=self.table).render(n), "**")
            if n.has("pc"):
                return " (" + n.text().strip() + ")"
            if n.has("ref"):
                return " (" + n.text().strip() + ")"
            if n.has("dots") or n.has("pg"):
                return ""
            return self.render(n)
        return self.render(n)


def wrap(inner: str, mark: str) -> str:
    """Put **...** around the text; leading/trailing spaces stay outside (Markdown ignores it otherwise)."""
    if not inner.strip():
        return inner
    lead = inner[: len(inner) - len(inner.lstrip())]
    trail = inner[len(inner.rstrip()):]
    return lead + mark + inner.strip() + mark + trail


def inline(node: Node, **kw) -> str:
    return re.sub(r"[ \t]+", " ", Inline(**kw).render(node)).strip()


# ------------------------------------------------------------------------- block
def indent(text: str, prefix: str) -> str:
    return "\n".join((prefix + line) if line.strip() else "" for line in text.split("\n"))


class Blocks:
    def __init__(self) -> None:
        self.anchors_done: set[str] = set()

    # helpers -----------------------------------------------------------------
    def children(self, node: Node) -> list[str]:
        out: list[str] = []
        loose: list = []

        def flush() -> None:
            if loose:
                tmp = Node("p", {}, node)
                tmp.children = list(loose)
                txt = inline(tmp)
                if txt:
                    out.append(txt)
                loose.clear()

        for c in node.children:
            if isinstance(c, str) or c.tag not in BLOCK:
                loose.append(c)
                continue
            flush()
            out.extend(self.block(c))
        flush()
        return out

    def anchor(self, node: Node) -> str | None:
        ident = node.attrs.get("id")
        if ident and ident not in self.anchors_done:
            self.anchors_done.add(ident)
            return '<a id="%s"></a>' % ident
        return None

    # building blocks ---------------------------------------------------------
    def block(self, n: Node) -> list[str]:
        t = n.tag
        if t in ("section", "div", "header", "footer", "main", "article"):
            if t == "div" and n.has("shots"):
                return [b for fig in n.elements() for b in self.block(fig)]
            out = []
            a = self.anchor(n) if t == "section" else None
            body = self.children(n)
            if a and body and body[0].startswith("#"):
                body[0] = a + "\n\n" + body[0]
            elif a:
                out.append(a)
            return out + body
        if t == "nav" and n.has("toc"):
            return self.toc(n)
        if t == "aside":
            return [self.box(n)]
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            return [self.heading(n)]
        if t == "p":
            return self.para(n)
        if t in ("ol", "ul"):
            return [self.listing(n)]
        if t == "table":
            return [self.table(n)]
        if t == "pre":
            lang = "bash" if n.has("term") else ""
            return ["```%s\n%s\n```" % (lang, n.text().strip("\n"))]
        if t == "figure":
            return self.figure(n)
        if t == "dl":
            out = []
            for c in n.elements():
                if c.tag == "dt":
                    out.append("**%s**" % inline(c, bold=True))
                elif c.tag == "dd":
                    out.extend(self.children(c))
            return out
        if t == "hr":
            return ["---"]
        return self.children(n)

    def heading(self, n: Node) -> str:
        level = int(n.tag[1])
        if n.has("title"):
            level = 1
        num = ""
        rest = Node(n.tag, n.attrs, n.parent)
        for c in n.children:
            if isinstance(c, Node) and c.tag == "span" and c.has("num"):
                num = c.text().strip()
            elif isinstance(c, Node) and c.tag == "small":
                rest.children.append(" – " + c.text().strip())
            else:
                rest.children.append(c)
        text = inline(rest)
        line = "#" * level + " " + ((num + " ") if num else "") + text
        a = self.anchor(n)
        return (a + "\n\n" + line) if a else line

    def para(self, n: Node) -> list[str]:
        if n.has("tags"):
            tags = [c.text().strip() for c in n.elements() if c.has("tag")]
            return ["*Einstufung: " + " · ".join(tags) + "*"]
        if n.has("see") or n.has("else"):
            parts = list(n.children)
            label = "Du siehst" if n.has("see") else "Sonst"
            for i, c in enumerate(parts):
                if isinstance(c, Node) and c.tag == "b":
                    label = c.text().strip()
                    del parts[i]
                    break
                if isinstance(c, str) and c.strip():
                    break
            tmp = Node("p", {}, n.parent)
            tmp.children = parts
            return ["**%s:** %s" % (label, inline(tmp))]
        txt = inline(n)
        if not txt:
            return []
        if n.has("kicker") or n.has("subtitle"):
            return ["*" + txt + "*"]
        return [txt]

    def listing(self, n: Node) -> str:
        ordered = n.tag == "ol"
        start = int(n.attrs.get("start") or 1)
        items = [c for c in n.elements() if c.tag == "li"]
        out = []
        for i, li in enumerate(items):
            marker = ("%d. " % (start + i)) if ordered else "- "
            body = self.children(li)
            if not body:
                continue
            pad = " " * len(marker)
            first = body[0]
            text = marker + indent(first, pad)[len(pad):] if first else marker
            for b in body[1:]:
                text += "\n\n" + indent(b, pad)
            out.append(text)
        loose = any("\n\n" in o for o in out)
        return ("\n\n" if loose else "\n").join(out)

    def table(self, n: Node) -> str:
        head, rows = None, []
        for sect in n.elements():
            trs = [sect] if sect.tag == "tr" else [r for r in sect.elements() if r.tag == "tr"]
            for tr in trs:
                cells = [c for c in tr.elements() if c.tag in ("td", "th")]
                texts = [self.cell(c) for c in cells]
                if sect.tag == "thead" and head is None:
                    head = texts
                else:
                    rows.append(texts)
        if head is None:
            # no header row: bullet list "first column - rest"
            lines = []
            for r in rows:
                r = [x for x in r if x]
                if not r:
                    continue
                lines.append("- " + r[0] + ((" – " + " – ".join(r[1:])) if len(r) > 1 else ""))
            return "\n".join(lines)
        width = len(head)
        lines = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] * width) + "|"]
        for r in rows:
            r = (r + [""] * width)[:width]
            lines.append("| " + " | ".join(r) + " |")
        return "\n".join(lines)

    def cell(self, c: Node) -> str:
        parts = []
        for b in self.children(c) if any(isinstance(x, Node) and x.tag in BLOCK for x in c.children) else [inline(c, table=True)]:
            parts.append(b.replace("\n", " "))
        return " ".join(parts).replace("|", "\\|").strip()

    def figure(self, n: Node) -> list[str]:
        img = next((c for c in n.elements() if c.tag == "img"), None)
        cap = next((c for c in n.elements() if c.tag == "figcaption"), None)
        out = []
        if img is not None:
            out.append("![%s](%s)" % (img.attrs.get("alt", ""), img.attrs.get("src", "")))
        if cap is not None:
            out.append("*Bild:* " + inline(cap))
        return out

    def box(self, n: Node) -> str:
        kind = next((k for k in BOX_LABEL if n.has(k)), "info")
        title, body = BOX_LABEL[kind], []
        for c in n.children:
            if isinstance(c, Node) and c.tag == "h4":
                h = c.text().strip()
                title = h if (h.lower().startswith(BOX_LABEL[kind].lower()) or kind == "info") else (BOX_LABEL[kind] + " – " + h)
            elif isinstance(c, Node):
                body.extend(self.block(c))
            elif c.strip():
                body.append(esc(c.strip()))
        text = "**%s**\n\n%s" % (title, "\n\n".join(body))
        return indent(text, "> ").replace("\n\n", "\n>\n")

    def toc(self, n: Node) -> list[str]:
        out = []
        h = next((c for c in n.elements() if c.tag == "h1"), None)
        out.append("## " + (h.text().strip() if h else "Inhalt"))
        lines = []
        for ol in (c for c in n.elements() if c.tag == "ol"):
            for li in (c for c in ol.elements() if c.tag == "li"):
                a = next((c for c in li.elements() if c.tag == "a"), None)
                if a is None:
                    continue
                num = " ".join(s.text().strip() for s in a.elements() if s.has("n"))
                title = " ".join(s.text().strip() for s in a.elements() if s.has("t"))
                label = ((num + " ") if num else "") + title
                pre = "  - " if li.has("sub") else "- "
                lines.append("%s[%s](%s)" % (pre, label, a.attrs.get("href", "")))
        out.append("\n".join(lines))
        for c in n.elements():
            if c.tag == "div":
                out.extend(self.children(c))
        return out


def convert(html: str) -> str:
    root = parse(html)
    body = next((c for c in root.elements() if c.tag == "html"), root)
    body = next((c for c in body.elements() if c.tag == "body"), body)
    blocks = Blocks().children(body)
    md = "\n\n".join(b.rstrip() for b in blocks if b.strip())
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = "\n".join(line.rstrip() if not line.endswith("  ") else line for line in md.split("\n"))
    return md.strip() + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().split("\n\n")[-1], file=sys.stderr)
        return 2
    src, dst = Path(argv[0]), Path(argv[1])
    dst.write_text(convert(src.read_text(encoding="utf-8")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
