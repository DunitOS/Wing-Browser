#!/usr/bin/env bash
# Genuine host-only WebKit generators, separate from target sysroot and WPE config.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2")
source "$R/env.sh"
U="$R/webkit-native-work/wpewebkit-2.54.5/Source/ThirdParty/unifdef"
G="$R/webcore-dom-integration-work/host/bin/gperf"
H="$R/gtk-lane-work/hostglib/usr/bin"
mkdir -p "$D/source" "$D/bin"
test -f "$U/CMakeLists.txt" && test -f "$U/unifdef.c" && test -x "$G"
for f in glib-compile-resources glib-mkenums; do test -x "$H/$f"; done
# Use the actual vendored CMake target (sets C_STANDARD 99), not a substitute.
cat > "$D/source/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.18)
project(WebKitHostUnifdef LANGUAGES C)
add_subdirectory("${UNIFDEF_SOURCE_DIR}" unifdef-source)
CMAKE
cmake -S "$D/source" -B "$D/build" -G Ninja -DCMAKE_C_COMPILER=/usr/bin/cc -DCMAKE_BUILD_TYPE=Release \
  -DUNIFDEF_SOURCE_DIR="$U" -DCMAKE_RUNTIME_OUTPUT_DIRECTORY="$D/bin" -DUNIFDEF_EXECUTABLE="$D/bin/unifdef" > "$D/configure.log" 2>&1
cmake --build "$D/build" --target unifdef --parallel 2 > "$D/build.log" 2>&1
ln -sfn "$G" "$D/bin/gperf"
for f in glib-compile-resources glib-mkenums; do ln -sfn "$H/$f" "$D/bin/$f"; done
# Ordinary host metadata only; do not install these generators in target root.
"$D/bin/unifdef" -V > "$D/unifdef-version.txt" 2>&1
"$D/bin/gperf" --version > "$D/gperf-version.txt"
"$D/bin/glib-compile-resources" --version > "$D/glib-compile-resources-version.txt"
"$D/bin/glib-mkenums" --version > "$D/glib-mkenums-version.txt"
file -L "$D/bin/"* > "$D/host-tools-file.txt"
sha256sum "$D/bin/"* > "$D/host-tools.sha256"
