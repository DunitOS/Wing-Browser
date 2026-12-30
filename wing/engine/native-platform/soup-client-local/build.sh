#!/bin/bash
set -euo pipefail
: "${TARGET_CC:?native Dunit compile wrapper}"
: "${TARGET_CXX:?native Dunit link wrapper}"
: "${SOUP_PREFIX:?staged native libsoup system prefix}"
: "${DEPS_PREFIX:?staged native dependency system prefix}"
: "${OUT_DIR:?build output}"
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT_DIR"
"$TARGET_CC" -std=c17 -O2 -Wall -Werror -I"$SOUP_PREFIX/include/libsoup-3.0" \
    -isystem "$DEPS_PREFIX/include/glib-2.0" -isystem "$DEPS_PREFIX/lib/glib-2.0/include" \
    -c "$here/soup-session-local-witness.c" -o "$OUT_DIR/witness.o"
"$TARGET_CXX" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-debug -o "$OUT_DIR/soup-local-witness" \
    "$OUT_DIR/witness.o" -Wl,--start-group "$SOUP_PREFIX/lib/libsoup-3.0.a" \
    "$DEPS_PREFIX/lib/"lib{nghttp2,sqlite3,psl,gio-2.0,gobject-2.0,gmodule-2.0,glib-2.0,ffi-call,pcre2-8,z,icuuc,icudata}.a \
    -Wl,--end-group
