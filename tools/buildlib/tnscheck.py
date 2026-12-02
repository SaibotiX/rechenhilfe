"""tnscheck - structural check of the ``.tns`` container that Luna writes (build verification).

The check reads only the container layer, never the content of an entry: the entries are
stored in the device's own encoded form (method 13), and this project contains no decoder
for it.  It verifies

  * the signatures: ``*TIMLP`` + 4 ASCII digits instead of the first ``PK\\3\\4`` and ``TIPD``
    instead of ``PK\\5\\6`` (document-format identifiers required by the device),
  * the local headers: the expected entry names in order, known methods, sizes within the
    file, and the CRC-32 of every stored payload (Luna writes the CRC of the stored bytes),
  * the central directory against the local headers (names, offsets, sizes, CRC-32),
  * the end record (entry count, directory offset and size) and that nothing follows it.

The format is described in docs/FILE_FORMAT.md.
"""
from __future__ import annotations

import re
import struct
import zlib

EXPECTED_ENTRIES = ("Document.xml", "Problem1.xml")
KNOWN_METHODS = (0, 8, 13)

_LOCAL = struct.Struct("<HHHHHIIIHH")             # after the signature: 26 bytes
_CENTRAL = struct.Struct("<HHHHHHIIIHHHHHII")     # after "PK\1\2": 42 bytes
_END = struct.Struct("<HHHHIIH")                  # after "TIPD": 18 bytes


class TnsError(ValueError):
    """The bytes are not a well-formed ``.tns`` container."""


def _need(data: bytes, pos: int, n: int, what: str) -> None:
    if pos + n > len(data):
        raise TnsError("file ends inside the %s at offset %d" % (what, pos))


def check_container(data: bytes, expected=EXPECTED_ENTRIES) -> dict:
    """Check the container structure; return ``{"magic", "entries": [(name, method, size)]}``.

    Raises ``TnsError`` with the first problem found."""
    m = re.match(rb"\*TIMLP[0-9]{4}", data[:10])
    if not m:
        raise TnsError("the file does not start with *TIMLP and a 4-digit version")
    magic = data[:10]
    pos, local = 0, []
    while True:
        if pos == 0:
            sig_len = 10
        elif data[pos:pos + 4] == b"PK\x03\x04":
            sig_len = 4
        else:
            break
        _need(data, pos + sig_len, _LOCAL.size, "local header")
        (_ver, flags, method, _t, _d, crc, csize, _usize, nlen, xlen) = \
            _LOCAL.unpack_from(data, pos + sig_len)
        start = pos + sig_len + _LOCAL.size
        _need(data, start, nlen + xlen + csize, "entry")
        name = data[start:start + nlen].decode("utf-8", "replace")
        if flags & 8:
            raise TnsError("%s: entries with a data descriptor are not expected" % name)
        if method not in KNOWN_METHODS:
            raise TnsError("%s: unknown method %d" % (name, method))
        payload = data[start + nlen + xlen:start + nlen + xlen + csize]
        if zlib.crc32(payload) & 0xFFFFFFFF != crc:
            raise TnsError("%s: CRC-32 of the stored data does not match" % name)
        local.append({"name": name, "offset": pos, "method": method, "crc": crc, "csize": csize})
        pos = start + nlen + xlen + csize
    names = tuple(e["name"] for e in local)
    if names != tuple(expected):
        raise TnsError("entries %s, expected %s" % (", ".join(names) or "none", ", ".join(expected)))

    cd_start, central = pos, []
    while data[pos:pos + 4] == b"PK\x01\x02":
        _need(data, pos + 4, _CENTRAL.size, "central directory")
        (_vm, _vn, _fl, method, _t, _d, crc, csize, _us, nlen, xlen, clen, _disk, _ia, _ea, lho) = \
            _CENTRAL.unpack_from(data, pos + 4)
        start = pos + 4 + _CENTRAL.size
        _need(data, start, nlen + xlen + clen, "central directory")
        name = data[start:start + nlen].decode("utf-8", "replace")
        central.append({"name": name, "offset": lho, "method": method, "crc": crc, "csize": csize})
        pos = start + nlen + xlen + clen
    if central != local:
        raise TnsError("the central directory does not match the local headers")

    if data[pos:pos + 4] != b"TIPD":
        raise TnsError("no TIPD end record at offset %d" % pos)
    _need(data, pos + 4, _END.size, "end record")
    (_d1, _d2, n_disk, n_total, cd_size, cd_off, clen) = _END.unpack_from(data, pos + 4)
    if n_disk != len(local) or n_total != len(local):
        raise TnsError("the end record counts %d entries, the file has %d" % (n_total, len(local)))
    if cd_off != cd_start or cd_size != pos - cd_start:
        raise TnsError("the end record points to a different central directory")
    end = pos + 4 + _END.size + clen
    if end != len(data):
        raise TnsError("%d unexpected bytes after the end record" % (len(data) - end))
    return {"magic": magic, "entries": [(e["name"], e["method"], e["csize"]) for e in local]}
