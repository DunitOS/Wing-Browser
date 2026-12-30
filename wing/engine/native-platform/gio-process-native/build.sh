#!/bin/bash
set -euo pipefail
: "${TARGET_CC:?native Dunit compile wrapper}"
: "${SPAWN_OBJECT:?native object from updated musl}"
: "${DEPS_PREFIX:?native GLib/GIO prefix}"
: "${LIBATOMIC:?native libatomic archive}"
: "${OUT_DIR:?build output}"
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT_DIR"
for n in signal-child gio-child gio-fd-child; do
    "$TARGET_CC" -O2 -Wl,--gc-sections -Wl,--strip-all "$here/$n.c" -o "$OUT_DIR/$n"
done
"$TARGET_CC" -O2 -Wall -Wextra -Werror -c "$here/signal-parent.c" -o "$OUT_DIR/signal-parent.o"
"$TARGET_CC" -Wl,--gc-sections -Wl,--strip-all "$OUT_DIR/signal-parent.o" "$SPAWN_OBJECT" -o "$OUT_DIR/signal-parent"
for n in gio-launcher-webkit gio-fd-parent; do
    "$TARGET_CC" -O2 -ffunction-sections -fdata-sections -I"$DEPS_PREFIX/include/glib-2.0" -I"$DEPS_PREFIX/lib/glib-2.0/include" -c "$here/$n.c" -o "$OUT_DIR/$n.o"
    "$TARGET_CC" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all "$OUT_DIR/$n.o" "$SPAWN_OBJECT" -Wl,--start-group "$DEPS_PREFIX/lib/"lib{gio-2.0,gobject-2.0,gmodule-2.0,glib-2.0,ffi-call,pcre2-8,z}.a "$LIBATOMIC" -Wl,--end-group -o "$OUT_DIR/$n"
done
