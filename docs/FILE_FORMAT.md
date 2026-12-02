# How `mathe.tns` is made and what is inside

`mathe.tns` is one document for the calculator. It holds a single Lua script: the app
`src/lua/app.lua` with a generated `DATA` block. When the document is opened, the app
defines the library functions on the device itself (installer), runs a self-test and offers
the guided mode. The document contains no pre-stored Basic functions.

The document is packed by Luna (see the Third-party section of the README; built by
`tools/get_tools.sh`). The build never writes the container itself and never decodes its
entries; it only checks the container structure of Luna's output with
`tools/buildlib/tnscheck.py`. Usage of the build: `tools/README.md`.

Identifiers in code font such as `*TIMLP`, `TIPD` and `TI.ScriptApp` are document-format
identifiers required by the device and must be written exactly so.

## 1. Build steps that produce the document

1. `tools/appdata.py` turns the library into the `DATA` table (section 4) and emits it as
   pure-ASCII Lua.
2. `tools/buildlib/luabuild.py` replaces the line `--@@DATA@@` of `app.lua` by that block
   and writes `build/mathe.lua`. Line 1 must be `platform.apilevel = '2.0'`; the script
   must not contain `]]>` (it is stored in a CDATA section).
3. `luac -p` (Lua 5.1.5, the Lua version of the device) checks the syntax.
4. `luna build/mathe.lua mathe.tns` packs the script (plain Lua mode).
5. `tnscheck.check_container` checks the container of the new document: signatures, the
   entries `Document.xml` and `Problem1.xml`, the CRC-32 of every stored entry, the central
   directory and the end record. If anything does not match, the `.tns` is deleted and the
   build fails.
6. The end-to-end check runs `build/mathe.lua`, the script that Luna packed, in the PC
   harness (`tools/lua_harness`) against the emulator: installation, self-test, guided mode
   for every function.

The build is deterministic: the same input gives a byte-identical `mathe.lua` and
`mathe.tns`.

## 2. The container

A `.tns` file is a ZIP archive with two changed signatures:

```
first local header : "*TIMLP" + 4 ASCII digits (format version)   replaces "PK\3\4"
                     then the 26 bytes of a standard local header, name, payload
further entries    : "PK\3\4" ... (standard)
central directory  : "PK\1\2" ... (standard)
end record         : "TIPD" + the 18 bytes of a standard end record  replaces "PK\5\6"
```

- All offsets in the central directory and the end record are real file offsets; the
  10-byte `*TIMLP` header counts.
- Luna writes the version `0500` (`*TIMLP0500`). Both handheld generations write this
  version themselves, so it is a safe minimum for a document that must open on both.
- Entries, in this order: `Document.xml`, `Problem1.xml`. Luna stores both in the
  device's own encoded entry format (method 13: a compressed XML stream in an encoded
  wrapper). This project does not decode it; `tnscheck` checks only the container around it.
- Header fields as Luna writes them: version needed 20, flags 0, DOS time 0, DOS date
  0x0020; central directory: version made by 0, attributes 0. The CRC-32 and size fields
  describe the stored (encoded) data, so `tnscheck` checks the CRC-32 of the stored bytes.

## 3. The XML inside

Luna compresses the XML text of both entries. The script is kept pure ASCII (non-ASCII
bytes in Lua strings are written as decimal escapes `\ddd`), because Luna's XML
compression mistakes a non-ASCII character whose encoding contains the byte `0x3C` (`<`)
for a tag start.

### `Document.xml`

Luna's built-in default: `<doc ver="1.0">` with `<settings>` (language `en`, angle,
auto/approximate, real/complex, display digits and further settings), an empty `<rights>`,
`<nps>1</nps>` (one problem) and `<imgsize>0</imgsize>`. These are the document settings;
the self-test of the app therefore skips expectations that depend on the angle mode.

### `Problem1.xml`

```xml
<?xml version="1.0" encoding="UTF-8" ?><prob xmlns="urn:TI.Problem" ver="1.0" pbname="">
<sym></sym>
<card clay="0" h1="10000" h2="10000" w1="10000" w2="10000"><isDummyCard>0</isDummyCard><flag>0</flag>
<wdgt xmlns:sc="urn:TI.ScriptApp" type="TI.ScriptApp" ver="1.0"><sc:mFlags>0</sc:mFlags><sc:value>-1</sc:value>
<sc:script version="512" id="0"><![CDATA[ ...the Lua script... ]]></sc:script></wdgt></card></prob>
```

(one line in the file; broken up here). One page (`card`) with one Lua script widget; the
symbol table `<sym>` is empty.

## 4. The `DATA` block

`appdata.emit` writes `DATA = { version = "...", groups = {}, funcs = {}, defs = {}, tests = {} }`
and fills the lists in chunks of 40 entries, each chunk in its own Lua function, so that the
Lua 5.1 limits (2^18 constants per function, 200 locals) are never reached. Fields whose value
is `nil` are left out. The output is pure ASCII.

| Field | Content |
|---|---|
| `version` | library version, also returned by the generated `ueber()` |
| `groups` | `{id=1, title="..."}` from `src/meta/groups.json` |
| `funcs` | per function: `name`, `group`, `syntax`, `kurz`, `params` (`{n=display name, d=explanation, e=example value}`), `example`, `ret` (`"table"` for a label table), `K` (columns of the label table, 2 or 3), `spalten`, `hinweis` |
| `defs` | per function: `name`, `head` (e.g. `zinseszins(zzk0,zzi,zzn,zzkn)`), `cmt` (the `©` help line), `lines` (body lines), `alt` (`{[line number] = list-form line}` or nil) |
| `tests` | the device self-test set (below) |

### Installer variants

`appdata.install_text` mirrors how the app builds a definition. Lines are joined with
`"\r:"` (CR followed by `:`) or with `":"`:

| Variant | Command | Separator | `©` line |
|---|---|---|---|
| A | `Define LibPub head=Func` ... `EndFunc` | `\r:` | yes |
| B | `Define LibPub head=Func` ... `EndFunc` | `:` | no |
| C | `Define head=Func` ... `EndFunc` | `\r:` | no |
| D | `Define head=Func` ... `EndFunc` | `:` | no |

The app tries them in this order and keeps the first one that works. It also probes whether
the device accepts strings inside a matrix (matrix form). If not (list form), every line
listed in `alt` replaces the original line: a label table `Return ["L1",v1;"L2",v2]` becomes
`Return {"L1",v1,"L2",v2}`. The generated help functions `hilfe()`, `kapitel(n)` and
`suche(text)` return the list form on every device and are marked `ret="table"`, `K=2`.

### Self-test entries (`DATA.tests`)

Built by `tools/buildlib/selftest.py`; every entry carries `f` (function name):

| Form | Meaning |
|---|---|
| `{f, c, r, k, v, t, rel[, K]}` | cell of a label table: `c[r,k]` in matrix form, `c[(r-1)*K+k]` in list form (`K` default 2) |
| `{f, e, v, t, rel}` | numeric expression `e` (also `call[i]`, `real(...)`, `imag(...)`, `limit(call,x,value)`) |
| `{f, e, s}` | string result, compared exactly (booleans as `"true"` / `"false"`) |
| `{f, e, p}` | string result that must start with `p` |

`v` is the expected number, `t` the tolerance and `rel` whether it is relative. Every entry
has passed through the app's own `Test.runOne` against the emulator on a matrix-form and a
list-form device before it is written.
