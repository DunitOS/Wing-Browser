#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); R=$(dirname "$W")
WC="$W/wpewebkit-2.54.5/Source/WebCore"; SK="$W/wpewebkit-2.54.5/Source/ThirdParty/skia"
B="$W/configure-jsc-native"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
# This is an isolated CPU raster profile; do not modify the upstream or the JSC CMake configuration.
archive="$W/skia-native-cpu/libSkiaCPU.a"
test "$(sha256sum "$archive" | cut -d' ' -f1)" = 52b00308d31421d4547b1d78912caf8eeb0a8fa233186d76a35a87f3c4a372a7
mkdir -p "$D/profile" "$D/headers/Skia"
python3 "$here/../webcore-dom-event-metadata/stage-headers.py" "$WC" "$D"
python3 - "$B/cmakeconfig.h" "$D/profile/cmakeconfig.h" <<'PY'
import pathlib,sys
src,dst=map(pathlib.Path,sys.argv[1:])
s=src.read_text(); assert s.count('#define USE_SKIA 0\n')==1
dst.write_text(s.replace('#define USE_SKIA 0\n','#define USE_SKIA 1\n'))
PY
ln -sfn "$SK/include" "$D/headers/Skia/skia"
mapfile -t dirs < <(python3 - "$WC" <<'PY'
import pathlib,re,sys
wc=pathlib.Path(sys.argv[1]); text=(wc/'CMakeLists.txt').read_text(); block=re.search(r'^set\(WebCore_PRIVATE_INCLUDE_DIRECTORIES\s+(.*?)\)',text,re.M|re.S).group(1)
for tok in re.findall(r'"\$\{WEBCORE_DIR\}([^"]*)"',block):
    p=wc/tok.lstrip('/')
    if p.is_dir(): print(str(p))
PY
)
flags=(-I"$D/profile" -I"$D/headers/Skia" -I"$SK" -I"$WC/platform/graphics/skia" -DSK_BUILD_FOR_UNIX -DSK_RELEASE -DSK_R32_SHIFT=16 -DSK_DISABLE_TRACING -DSK_DISABLE_LEGACY_INIT_DECODERS -DSK_DISABLE_LEGACY_IMAGE_READBUFFER -DSK_DISABLE_LEGACY_PNG_WRITEBUFFER -DSK_DISABLE_LEGACY_GL_MAKE_NATIVE_INTERFACE -DSK_DISABLE_WEBGL_INTERFACE -DSK_ENABLE_OPTIMIZE_SIZE -DSKCMS_PORTABLE -std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$D/headers" -I"$D/headers/WebCore" -I"$WC/PAL" -I"$W/staged/system/include")
for dir in "${dirs[@]}"; do flags+=(-I"$dir"); done
names=(AffineTransform Color ColorBlending ColorConversion ColorLuminance ColorSerialization ColorSkia ColorSpace ColorSpaceSkia ColorUtilities CornerRadii FloatPoint FloatPoint3D FloatQuad FloatRect FloatRectSkia FloatRoundedRect FloatRoundedRectSkia FloatSize IntPoint IntRect IntRectSkia IntSize TransformationMatrix TransformationMatrixSkia)
pids=(); objects=()
for n in "${names[@]}"; do
  mapfile -t found < <(find "$WC/platform/graphics" -maxdepth 2 -name "$n.cpp")
  test "${#found[@]}" = 1
  objects+=("$D/$n.o")
  "$W/target-cxx" "${flags[@]}" -c "${found[0]}" -o "$D/$n.o" &
  pids+=("$!")
  if (( ${#pids[@]} >= 4 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$D/witness.o"
L="$R/gtk-lane-work/deps/system/lib"
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-debug -o "$D/bridge-native" "${objects[@]}" "$D/witness.o" -Wl,--start-group "$archive" "$L/libfontconfig.a" "$L/libfreetype.a" "$L/libharfbuzz.a" "$L/libjpeg.a" "$L/libpng.a" "$L/libexpat.a" "$L/libz.a" "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
