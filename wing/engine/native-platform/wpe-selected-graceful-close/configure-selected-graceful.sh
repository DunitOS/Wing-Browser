#!/usr/bin/env bash
# Fresh exact selected graceful-close native WPE configure; explicit opt-in only.
# No cached try_compile answers. No legacy, media or GPU backend claim.
set -euo pipefail
[[ $# == 8 ]] || { echo "Usage: $0 DUNIT_WORK_ROOT SOURCE SELECTED_NATIVE_PREFIX UI_INPUT HEADLESS_SOURCE POSIX_SOCKET_STAGE GPG_ERROR_STAGE FRESH_BUILD" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd -P)
ROOT=$(realpath "$1"); W="$ROOT/.browser-work/assembly"; SDK="$ROOT/.browser-work/sdk"; S=$(realpath "$2"); T="$SDK/full-wpe-assembly-work/shared-toolchain"; P=$(realpath "$3"); UI=$(realpath "$4"); HEADLESS=$(realpath "$5"); SOCKET_STAGE=$(realpath "$6"); GPG_STAGE=$(realpath "$7"); B=$(realpath -m "$8")
[[ "$S" == "$SDK/"* && "$P" == "$SDK/"* && "$UI" == "$SDK/"* && "$HEADLESS" == "$SDK/"* && "$SOCKET_STAGE" == "$ROOT/.browser-work/"* && "$GPG_STAGE" == "$SDK/"* && "$B" == "$SDK/"* && ! -e "$B" && -d "$P/system/lib" ]] || { echo 'Refuse source/stages outside native workspace or existing build root' >&2; exit 2; }
python3 "$HERE/verify-final-source.py" "$S"
python3 "$HERE/../full-wpe-assembly/modern-visual-candidate/verify-selected-prefix.py" "$ROOT/.browser-work" "$SDK/full-wpe-assembly-work/prefix-modern-candidate-base" "$P"
(cd "$UI" && sha256sum -c "$HERE/selected-ui-final-inputs.sha256")
printf '%s  %s\n' 45ac8c4752577ac4fb132143dc27d0adbb1b7096b116e9d20c5f6b290130649e "$HEADLESS" | sha256sum -c -
printf '%s  %s\n' d084a83b287e9150adede7ef4a42ea5063c04cdd9c07194d5adccaaf2a6155a5 "$SOCKET_STAGE/system/lib/libdunit_posix_sockets.a" | sha256sum -c -
printf '%s  %s\n' 470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938 "$SOCKET_STAGE/system/include/dunit/posix-sockets.h" | sha256sum -c -
printf '%s  %s\n' 33200ffdecd7ea356cc702695b46d878c70ab7c6ebd6eec3ded3752c07dc48c8 "$GPG_STAGE/system/lib/libgpg-error.a" | sha256sum -c -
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
args=(-G Ninja "-DCMAKE_TOOLCHAIN_FILE=$T/target-shared.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/system -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_LIBEXECDIR=libexec -DPORT=WPE -DCMAKE_FIND_USE_PACKAGE_REGISTRY=FALSE -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=FALSE -DPKG_CONFIG_USE_CMAKE_PREFIX_PATH=FALSE "-DRUBY_EXECUTABLE=$H/bin/ruby" "-DBISON_EXECUTABLE=$H/root/usr/bin/bison" "-DFLEX_EXECUTABLE=$H/root/usr/bin/flex" "-DGPERF_EXECUTABLE=$N/usr/bin/gperf" "-DGLIB_COMPILE_RESOURCES_EXECUTABLE=$H/bin/glib-compile-resources" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DENABLE_JIT=OFF -DENABLE_DFG_JIT=OFF -DENABLE_FTL_JIT=OFF -DENABLE_C_LOOP=ON -DENABLE_WEBASSEMBLY=OFF -DENABLE_SAMPLING_PROFILER=OFF -DUSE_SYSTEM_MALLOC=ON -DUSE_HEADER_MAPS=OFF -DUSE_LIBBACKTRACE=OFF -DENABLE_REMOTE_INSPECTOR=OFF -DENABLE_WPE_PLATFORM=ON -DENABLE_WPE_LEGACY_API=OFF -DENABLE_WPE_PLATFORM_DRM=OFF -DENABLE_WPE_PLATFORM_WAYLAND=OFF -DUSE_LIBDRM=OFF -DUSE_GBM=OFF -DENABLE_WEBGL=OFF -DENABLE_GPU_PROCESS=OFF -DUSE_SYSTEM_SYSPROF_CAPTURE=OFF -DUSE_SYSPROF_CAPTURE=ON -DUSE_GSTREAMER=OFF -DENABLE_VIDEO=OFF -DENABLE_WEB_AUDIO=OFF -DENABLE_MEDIA_STREAM=OFF -DENABLE_WEB_RTC=OFF -DENABLE_INTROSPECTION=OFF -DENABLE_DOCUMENTATION=OFF -DUSE_ATK=OFF -DENABLE_SPEECH_SYNTHESIS=OFF -DUSE_JPEGXL=OFF -DUSE_LIBHYPHEN=OFF -DUSE_AVIF=OFF -DENABLE_JOURNALD_LOG=OFF -DUSE_LCMS=OFF -DENABLE_SPELLCHECK=OFF -DENABLE_XSLT=ON -DUSE_WOFF2=ON "-DDUNIT_GIO_OPENSSL_ARCHIVE=$P/system/lib/libgioopenssl.a" "-DDUNIT_GIO_OPENSSL_SSL_SHA256=$sslactual" "-DDUNIT_GIO_OPENSSL_CRYPTO_SHA256=$crypto" -DDUNIT_STATIC_ROLE_AGGREGATE=ON -DDUNIT_SELECTED_COHORT_RUNTIME_CANDIDATE=ON -DENABLE_DUNIT_CPU_FRAME_TRANSPORT=ON -DDUNIT_SELECTED_DWM_UI_ACCEPTANCE=ON "-DDUNIT_STATIC_WING_UI_ROOT=$UI" "-DDUNIT_STATIC_WING_HEADLESS_PROBE_SOURCE=$HEADLESS" -DDUNIT_STATIC_WING_HEADLESS_PROBE_SHA256=45ac8c4752577ac4fb132143dc27d0adbb1b7096b116e9d20c5f6b290130649e "-DDUNIT_SELECTED_POSIX_SOCKET_STAGE=$SOCKET_STAGE" -DDUNIT_SELECTED_POSIX_SOCKET_ARCHIVE_SHA256=d084a83b287e9150adede7ef4a42ea5063c04cdd9c07194d5adccaaf2a6155a5 -DDUNIT_SELECTED_POSIX_SOCKET_HEADER_SHA256=470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938 "-DDUNIT_SELECTED_GPG_ERROR_STAGE=$GPG_STAGE" -DDUNIT_SELECTED_GPG_ERROR_ARCHIVE_SHA256=33200ffdecd7ea356cc702695b46d878c70ab7c6ebd6eec3ded3752c07dc48c8 --debug-find-pkg=GLib --debug-find-pkg=Tasn1)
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
