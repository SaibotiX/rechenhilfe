#!/usr/bin/env bash
# get_tools.sh - fetch and build the two binary tools of the build into tools/bin/ (no sudo).
#
#   luna   Luna (repository: LUNA_REPO below): packs a Lua script into a .tns document
#   luac   Lua 5.1.5 compiler: "luac -p" is the syntax check of build/mathe.lua
#          (the handheld runs Lua 5.1; a newer luac would accept other syntax)
#
# Luna needs zlib (zlib.h + libz).  The development package is usually not installed and
# installing it needs root, so zlib 1.3.1 is built here as a static library and linked in.
#
# Usage:   tools/get_tools.sh            build what is missing
#          tools/get_tools.sh --force    build everything again
# The sources are built in a NEW temporary folder (tools/bin/.build.XXXXXX, or below the folder
# named by the environment variable MATHE_TOOLS_WORK) that is deleted again at the end; an
# existing folder is never emptied or deleted.
# Needs:   git, make, a C compiler (cc/gcc), tar, sha256sum and curl or wget.
# The downloads are checked against fixed SHA-256 sums; Luna is pinned to one commit.
# The upstream license files are copied next to the binaries: LICENSE.luna, LICENSE.zlib
# (zlib is linked into luna) and COPYRIGHT.lua.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$HERE/bin"
WORK_PARENT="${MATHE_TOOLS_WORK:-$BIN}"

LUNA_REPO="https://github.com/ndless-nspire/Luna"
LUNA_COMMIT="a9924a9a968954eba9adcc161a58ac607f97ce8c"
ZLIB_VERSION="1.3.1"
ZLIB_SHA256="9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23"
ZLIB_URLS=(   # zlib.net keeps every release in fossils/; the top level only has the newest one
  "https://zlib.net/fossils/zlib-$ZLIB_VERSION.tar.gz"
  "https://zlib.net/zlib-$ZLIB_VERSION.tar.gz"
  "https://github.com/madler/zlib/releases/download/v$ZLIB_VERSION/zlib-$ZLIB_VERSION.tar.gz"
)
LUA_VERSION="5.1.5"
LUA_SHA256="2640fc56a795f29d28ef15e13c34a47e223960b0240e8cb0a82d9b0738695333"
LUA_URLS=("https://www.lua.org/ftp/lua-$LUA_VERSION.tar.gz")

FORCE=0
[ "${1:-}" = "--force" ] && FORCE=1

say() { printf '%s\n' "$*"; }
die() { printf 'get_tools.sh: %s\n' "$*" >&2; exit 1; }

for tool in git make tar sha256sum; do
  command -v "$tool" >/dev/null 2>&1 || die "'$tool' is required but not installed"
done
CC_BIN="${CC:-}"
if [ -z "$CC_BIN" ]; then
  if command -v gcc >/dev/null 2>&1; then CC_BIN=gcc
  elif command -v cc >/dev/null 2>&1; then CC_BIN=cc
  else die "a C compiler (gcc or cc) is required but not installed"; fi
fi
command -v curl >/dev/null 2>&1 || command -v wget >/dev/null 2>&1 || die "curl or wget is required"

fetch() {   # fetch <output file> <sha256> <url>...
  local out="$1" sum="$2" url
  shift 2
  for url in "$@"; do
    say "  download $url"
    rm -f "$out"
    if command -v curl >/dev/null 2>&1; then
      curl -fsSL --retry 2 --max-time 300 -o "$out" "$url" || continue
    else
      wget -q -T 300 -O "$out" "$url" || continue
    fi
    if printf '%s  %s\n' "$sum" "$out" | sha256sum -c --status -; then
      return 0
    fi
    say "  checksum mismatch, trying the next address"
  done
  die "could not download $(basename "$out") with the expected SHA-256 $sum"
}

luna_works() { [ -x "$BIN/luna" ] && "$BIN/luna" 2>&1 | grep -qi "luna"; }
luac_works() { [ -x "$BIN/luac" ] && "$BIN/luac" -v 2>&1 | grep -q "Lua 5\.1"; }

mkdir -p "$BIN"
if [ "$FORCE" -eq 0 ] && luna_works && luac_works; then
  say "tools/bin/luna and tools/bin/luac are already there (use --force to build them again)"
  exit 0
fi

mkdir -p "$WORK_PARENT"
# a fresh folder of our own: only this one is deleted again (never a folder that existed before)
WORK="$(mktemp -d "$WORK_PARENT/.build.XXXXXX")" || die "cannot create a work folder below $WORK_PARENT"
trap 'rm -rf -- "$WORK"' EXIT

# ----------------------------------------------------------------------------- luna
if [ "$FORCE" -eq 1 ] || ! luna_works; then
  say "zlib $ZLIB_VERSION (static library for Luna)"
  fetch "$WORK/zlib.tar.gz" "$ZLIB_SHA256" "${ZLIB_URLS[@]}"
  tar -xzf "$WORK/zlib.tar.gz" -C "$WORK"
  ZDIR="$WORK/zlib-$ZLIB_VERSION"
  ( cd "$ZDIR" && CC="$CC_BIN" ./configure --static >"$WORK/zlib-configure.log" 2>&1 \
      && make libz.a >"$WORK/zlib-make.log" 2>&1 ) \
    || { tail -20 "$WORK"/zlib-*.log >&2; die "building zlib failed"; }

  say "Luna (commit ${LUNA_COMMIT:0:7})"
  git clone --quiet "$LUNA_REPO" "$WORK/Luna"
  git -C "$WORK/Luna" -c advice.detachedHead=false checkout --quiet "$LUNA_COMMIT"
  # the Makefile's own flags plus the paths of the local zlib
  make -C "$WORK/Luna" CC="$CC_BIN" \
      CFLAGS="-O2 -flto -Wall -Wextra -DNOCRYPT -DUSE_FILE32API -Wno-unused-parameter -I$ZDIR" \
      LDFLAGS="-flto -L$ZDIR -lz" >"$WORK/luna-make.log" 2>&1 \
    || { tail -30 "$WORK/luna-make.log" >&2; die "building Luna failed"; }
  install -m 755 "$WORK/Luna/luna" "$BIN/luna"
  cp "$WORK/Luna/LICENSE" "$BIN/LICENSE.luna" || die "Luna's LICENSE file is missing"
  # zlib 1.3.1 ships LICENSE; its README carries the same license text
  cp "$ZDIR/LICENSE" "$BIN/LICENSE.zlib" 2>/dev/null || cp "$ZDIR/README" "$BIN/LICENSE.zlib" \
    || die "zlib's license file is missing"
fi

# ----------------------------------------------------------------------------- luac
if [ "$FORCE" -eq 1 ] || ! luac_works; then
  say "Lua $LUA_VERSION (luac for the syntax check)"
  fetch "$WORK/lua.tar.gz" "$LUA_SHA256" "${LUA_URLS[@]}"
  tar -xzf "$WORK/lua.tar.gz" -C "$WORK"
  # "posix" needs no readline headers (unlike "linux")
  make -C "$WORK/lua-$LUA_VERSION" posix CC="$CC_BIN" >"$WORK/lua-make.log" 2>&1 \
    || { tail -30 "$WORK/lua-make.log" >&2; die "building Lua failed"; }
  install -m 755 "$WORK/lua-$LUA_VERSION/src/luac" "$BIN/luac"
  install -m 755 "$WORK/lua-$LUA_VERSION/src/lua" "$BIN/lua"
  cp "$WORK/lua-$LUA_VERSION/COPYRIGHT" "$BIN/COPYRIGHT.lua" || die "Lua's COPYRIGHT file is missing"
fi

# ----------------------------------------------------------------------------- check
luac_works || die "tools/bin/luac does not report Lua 5.1"
printf "platform.apilevel = '2.0'\nfunction on.paint(gc) gc:drawString('ok', 10, 10, 'top') end\n" >"$WORK/probe.lua"
"$BIN/luac" -p "$WORK/probe.lua" || die "luac -p failed on a trivial script"
"$BIN/luna" "$WORK/probe.lua" "$WORK/probe.tns" >/dev/null 2>&1 || die "luna failed on a trivial script"
[ -s "$WORK/probe.tns" ] || die "luna wrote no .tns file"
# "*TIMLP": document-format identifier required by the device (first 6 bytes of every .tns)
head -c 6 "$WORK/probe.tns" | grep -q '\*TIMLP' || die "luna output does not look like a .tns document"

say "ready:"
say "  $BIN/luna   ($(wc -c <"$BIN/luna") bytes)"
say "  $BIN/luac   ($("$BIN/luac" -v 2>&1 | head -1))"
