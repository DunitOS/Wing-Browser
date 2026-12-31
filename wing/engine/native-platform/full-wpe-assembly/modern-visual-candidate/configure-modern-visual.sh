#!/usr/bin/env bash
# Fresh upstream WPE configure for the explicit modern software candidate.
# No cached try_compile answers. No legacy, media or GPU backend claim.
set -euo pipefail
[[ $# == 2 ]] || { echo "Usage: $0 SELECTED_NATIVE_PREFIX FRESH_BUILD" >&2; exit 2; }
W=$(cd "$(dirname "$0")" && pwd -P); ROOT=$(cd "$W/../.." && pwd -P); SDK="$ROOT/.browser-work/sdk"; S="$SDK/webkit-native-work/source-candidate"; T="$SDK/full-wpe-assembly-work/shared-toolchain"; P=$(realpath "$1"); B=$(realpath -m "$2")
[[ "$P" == "$SDK/"* && "$B" == "$SDK/"* && ! -e "$B" && -d "$P/system/lib" ]] || { echo 'Refuse prefix outside SDK or existing build root' >&2; exit 2; }
source "$SDK/env.sh"; H="$W/host-tools"; N="$ROOT/.browser-work/network/host-tools/root"; export PATH="$H/bin:$H/root/usr/bin:$H/meson-1.11.0/bin:$N/usr/bin:$PATH" PYTHONPATH="$H/meson-1.11.0:$N/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}" BISON_PKGDATADIR="$H/root/usr/share/bison" M4="$H/root/usr/bin/m4"
# Isolated extracted host CMake requires its own dynamic loader libraries.
# Scope these to host CMake invocation; target compiler/library search remains explicit.
HOST_CMAKE_LD_PATH=${LD_LIBRARY_PATH:?host tools activation must expose host loader libraries}
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH LIBRARY_PATH LD_LIBRARY_PATH CFLAGS CXXFLAGS LDFLAGS CMAKE_PREFIX_PATH
cmake() { env LD_LIBRARY_PATH="$HOST_CMAKE_LD_PATH" "$ROOT/.cloud-tools/bin/cmake" "$@"; }
export DUNIT_WPE_PREFIX="$P" DUNIT_WPE_BUILD_ROOT="$B" DUNIT_SHARED_RUNTIME="$T/runtime-pic" PKG_CONFIG_SYSROOT_DIR="$P" PKG_CONFIG_LIBDIR="$P/system/lib/pkgconfig" PKG_CONFIG_PATH=''
# Confirm actual compiler, target-only dependency and native TLS signatures.
L="$SDK/llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin"; "$L/clang" --version | head -1; cmake --version | head -1; "$H/bin/ruby" -e 'print RUBY_VERSION'; echo; bison --version | head -1; flex --version; gperf --version | head -1; "$H/bin/glib-compile-resources" --version
sha256sum "$P/system/lib/libtasn1.a" "$P/system/lib/libgioopenssl.a" "$P/system/lib/libssl.a" "$P/system/lib/libcrypto.a" "$P/system/lib/libicuuc.a" "$P/system/lib/libicui18n.a" "$P/system/lib/libicudata.a"
sha256sum "$S/Source/cmake/FindTasn1.cmake" "$S/Source/cmake/OptionsWPE.cmake" "$S/Source/WebKit/Shared/WebKit2Initialize.cpp" "$S/Source/WebKit/PlatformWPE.cmake"
sslactual=6f1edbce395d1a2d2ee8756879c70d25093dbf59bfbe385e3a57500b92f9365b; printf '%s  %s\n' "$sslactual" "$P/system/lib/libssl.a" | sha256sum -c -; crypto=c9fd2ae183828cb8be1e5c8ea573603457bd6ec04daa0262ce70ac1e8e931ed9; printf '%s  %s\n' "$crypto" "$P/system/lib/libcrypto.a" | sha256sum -c -
# The current candidate is WPEPlatform-only, CPU render, no media playback.
# Keep XSLT, WOFF2, upstream required dependencies and security policies.
# Genuine upstream bundled SysProfCapture target selected (not system package or stub).
# Explicit no-GStreamer, bounded visual-only candidate: no ATK/accessibility, speech, JPEG-XL, AVIF, LCMS color management, automatic hyphenation, spellcheck, journald. Keep all mandatory deps/JS/CSS/TLS/XSLT/WOFF2.
# Other upstream optional features retain defaults on this new replay;
# if upstream requires an unavailable feature dependency, expose that result.
args=(-G Ninja "-DCMAKE_TOOLCHAIN_FILE=$T/target-shared.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/system -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_LIBEXECDIR=libexec -DPORT=WPE -DCMAKE_FIND_USE_PACKAGE_REGISTRY=FALSE -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=FALSE -DPKG_CONFIG_USE_CMAKE_PREFIX_PATH=FALSE "-DRUBY_EXECUTABLE=$H/bin/ruby" "-DBISON_EXECUTABLE=$H/root/usr/bin/bison" "-DFLEX_EXECUTABLE=$H/root/usr/bin/flex" "-DGPERF_EXECUTABLE=$N/usr/bin/gperf" "-DGLIB_COMPILE_RESOURCES_EXECUTABLE=$H/bin/glib-compile-resources" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DENABLE_JIT=OFF -DENABLE_DFG_JIT=OFF -DENABLE_FTL_JIT=OFF -DENABLE_C_LOOP=ON -DENABLE_WEBASSEMBLY=OFF -DENABLE_SAMPLING_PROFILER=OFF -DUSE_SYSTEM_MALLOC=ON -DUSE_HEADER_MAPS=OFF -DUSE_LIBBACKTRACE=OFF -DENABLE_REMOTE_INSPECTOR=OFF -DENABLE_WPE_PLATFORM=ON -DENABLE_WPE_LEGACY_API=OFF -DENABLE_WPE_PLATFORM_DRM=OFF -DENABLE_WPE_PLATFORM_WAYLAND=OFF -DUSE_LIBDRM=OFF -DUSE_GBM=OFF -DENABLE_WEBGL=OFF -DENABLE_GPU_PROCESS=OFF -DUSE_SYSTEM_SYSPROF_CAPTURE=OFF -DUSE_SYSPROF_CAPTURE=ON -DUSE_GSTREAMER=OFF -DENABLE_VIDEO=OFF -DENABLE_WEB_AUDIO=OFF -DENABLE_MEDIA_STREAM=OFF -DENABLE_WEB_RTC=OFF -DENABLE_INTROSPECTION=OFF -DENABLE_DOCUMENTATION=OFF -DUSE_ATK=OFF -DENABLE_SPEECH_SYNTHESIS=OFF -DUSE_JPEGXL=OFF -DUSE_LIBHYPHEN=OFF -DUSE_AVIF=OFF -DENABLE_JOURNALD_LOG=OFF -DUSE_LCMS=OFF -DENABLE_SPELLCHECK=OFF -DENABLE_XSLT=ON -DUSE_WOFF2=ON "-DDUNIT_GIO_OPENSSL_ARCHIVE=$P/system/lib/libgioopenssl.a" "-DDUNIT_GIO_OPENSSL_SSL_SHA256=$sslactual" "-DDUNIT_GIO_OPENSSL_CRYPTO_SHA256=$crypto" --debug-find-pkg=GLib --debug-find-pkg=Tasn1)
# Preserve exact command and status. CMAKE_TRY_COMPILE_TARGET_TYPE is the
# genuine shared toolchain's EXECUTABLE; no override or forced answers.
printf 'cmake -S %q -B %q ' "$S" "$B"; printf '%q ' "${args[@]}"; printf '\n'
set +e
cmake -S "$S" -B "$B" "${args[@]}"
rc=$?
set -e
printf 'CMAKE_EXIT=%s\n' "$rc"; if [[ -f "$B/build.ninja" ]]; then echo 'BUILD_GRAPH_EXISTS=1'; else echo 'BUILD_GRAPH_EXISTS=0'; fi
if [[ -f "$B/CMakeFiles/CMakeConfigureLog.yaml" ]]; then sha256sum "$B/CMakeFiles/CMakeConfigureLog.yaml"; fi
exit "$rc"
