#!/bin/sh
# Stage the actual production sources only. Does not compile, link, execute
# or replace the existing production Wing tree.
set -eu
: "${WING_SOURCE:?authoritative Wing-Browser checkout at inventory commit}"
: "${DUNIT_OS:?native SDK checkout}"
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
wing=$(realpath "$WING_SOURCE")
os=$(realpath "$DUNIT_OS")
[ "$(git -C "$wing" rev-parse HEAD)" = 6f54015328fe67c59960f05a2101a3fd711baa33 ]
# Existing Cargo paths are relative to a crate directly under DunitOS/build.
stage="$os/build/wing-native-frontend-candidate"
[ ! -e "$stage" ] || { echo "Refuse overwriting existing candidate stage" >&2; exit 1; }
mkdir -p "$stage/src" "$stage/assets"
cp "$wing/wing/src/model.rs" "$wing/wing/src/paint.rs" "$wing/wing/src/theme.rs" "$stage/src/"
cp "$here/src/"*.rs "$stage/src/"
cp "$here/Cargo.toml" "$stage/"
cp "$wing/wing/Cargo.lock" "$stage/"
cp "$wing/wing/assets/"*.svg "$wing/wing/assets/"*.toml "$stage/assets/"
cp "$wing/wing/engine/native-platform/keymap-data/evdev-pc105-us.xkb" "$stage/native-keymap.xkb"
cp "$here/main.cpp" "$stage/native-main.cpp"
printf 'Staged source-only candidate: %s\n' "$stage"
