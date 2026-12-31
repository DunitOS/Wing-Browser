#!/usr/bin/env bash
# Current localized static+PIE/DSO candidate fixtures; use original unchanged source and markers.
set -euo pipefail
[[ $# -eq 2 ]] || { echo "Usage: $0 DUNIT_OS RESUME_ROOT" >&2; exit 2; }
O=$(realpath "$1"); R=$(realpath "$2"); HERE=$(cd "$(dirname "$0")" && pwd); export PYTHONDONTWRITEBYTECODE=1
T="$R/full-wpe-assembly-work/shared-toolchain"; S="$R/sysroot-strict-sdk"; C="$R/clang-localized-runtime/libcxx"; RT="$T/runtime-pic"; L="$R/llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin"; B="$R/runtime/packages/builtins/libclang_rt.builtins-x86_64.a"
F="$R/current-fixtures"; test ! -e "$F" || { echo "Fixture output already exists" >&2; exit 1; }; export DUNIT_WPE_PREFIX="$F/prefix" DUNIT_SHARED_RUNTIME="$RT" DUNIT_WPE_BUILD_ROOT="$F"
mkdir -p "$F/overlay/app" "$F/overlay/system/lib" "$F/obj" "$F/prefix/system/lib" "$F/prefix/system/include" "$F/cmake-source" "$F/logs"
A="$F/overlay/app"; SYS="$F/overlay/system/lib"; J="$F/obj"
cp "$S/lib/libc.so" "$S/lib/ld-musl-x86_64.so.1" "$RT/lib/"{libc++.so.1,libc++abi.so.1,libunwind.so.1} "$SYS/"
CC="$T/target-cc"; CXX="$T/target-cxx"
compile() { "$CXX" -std=c++20 -O2 -Werror -D_GNU_SOURCE -frtti -fexceptions "$@"; }
GUARD="$O/tests/fixtures/cpp20-guard/native.cpp"
for m in static pie; do
 if [ "$m" = static ]; then n=0; mode=-static; libs=("$C/lib/libc++abi.a" "$C/lib/libunwind.a"); else n=1; mode=-pie; libs=("$RT/lib/libc++abi.so.1" "$RT/lib/libunwind.so.1"); fi
 compile -DDUNIT_NATIVE_GUARD_PIE=$n -c "$GUARD" -o "$J/guard-$m.o"
 "$CC" "$mode" -Wl,--trace -o "$A/cpp20_guard_$m" "$J/guard-$m.o" "${libs[@]}" > "$F/logs/guard-$m.link" 2>&1
 if [ "$m" = static ]; then python3 "$O/tools/check_userspace_elf.py" "$A/cpp20_guard_$m"; else python3 "$O/tools/check_userspace_elf.py" --allow-dynamic "$A/cpp20_guard_$m"; fi
done
# Native TLS destructor tests use the real original resident DSO and both ordinary modes.
TLS="$O/tests/fixtures/cpp20-native-tls"; DSO=libdunit_native_cxx_tls.so.1
compile -fvisibility=hidden -c "$TLS/main.cpp" -o "$J/tls-main.o"
compile -fvisibility=hidden -c "$TLS/tls.cpp" -o "$J/tls-impl.o"
"$CC" -shared "-Wl,-soname,$DSO" -Wl,--trace "$J/tls-impl.o" "$RT/lib/libc++abi.so.1" "$RT/lib/libunwind.so.1" -o "$SYS/$DSO" > "$F/logs/tls-dso.link" 2>&1
"$CXX" -static -Wl,--trace "$J/tls-main.o" "$J/tls-impl.o" -o "$A/cpp20_native_tls_static" > "$F/logs/tls-static.link" 2>&1
"$CXX" -pie -Wl,--trace "$J/tls-main.o" "$SYS/$DSO" -o "$A/cpp20_native_tls_pie" > "$F/logs/tls-pie.link" 2>&1
# Original cross-DSO exception and RTTI fixture, no synthetic success path.
APP=cpp20_cxxabi_shared; BRIDGE=libdunit_cxxabi_bridge.so.1; CTEST="$O/userspace/ctests"
compile -c "$CTEST/${APP}_bridge.cpp" -o "$J/bridge.o"
compile -c "$CTEST/${APP}.cpp" -o "$J/exception-main.o"
"$CC" -shared "-Wl,-soname,$BRIDGE" -Wl,--trace "$J/bridge.o" "$RT/lib/libc++abi.so.1" "$RT/lib/libunwind.so.1" -o "$SYS/$BRIDGE" > "$F/logs/exception-dso.link" 2>&1
"$CC" -pie -Wl,--trace "$J/exception-main.o" "$SYS/$BRIDGE" "$RT/lib/libc++abi.so.1" "$RT/lib/libunwind.so.1" -o "$A/$APP" > "$F/logs/exception-pie.link" 2>&1
# Existing exact metadata/oracle contracts for all fixture outputs.
python3 - "$O" "$F" "$HERE/proof.json" <<'PY'
import sys,os,hashlib,json,re
from pathlib import Path
O,F,P=map(Path,sys.argv[1:]);sys.path.insert(0,str(O/'tools/sdk/runtime'))
import build_libcxxabi_shared as sh
from prepare_native_tls import require_tls_extent
from build_compiler_rt import sdk
E=os.environ.copy();A=F/'overlay/app';S=F/'overlay/system/lib'; logs=F/'logs'
deps={'libdunit_cxxabi_bridge.so.1':['libc++abi.so.1','libunwind.so.1','libc.so'],'libdunit_native_cxx_tls.so.1':['libc++abi.so.1','libunwind.so.1','libc.so']}
for n,libraries in deps.items():
  hdr=sh.verify_image(S/n,n,libraries,E)
  if n=='libdunit_native_cxx_tls.so.1':
    require_tls_extent(hdr); sym=sh.dynamic_symbols(S/n,E); assert sh.strong_dynamic_function(sym,'dunit_tls_fixture_touch',defined=True) and sh.strong_dynamic_function(sym,'__cxa_thread_atexit',defined=False)
for n,libraries in [('cpp20_guard_pie',['libc++abi.so.1','libunwind.so.1','libc.so']),('cpp20_cxxabi_shared',['libdunit_cxxabi_bridge.so.1','libc++abi.so.1','libunwind.so.1','libc.so']),('cpp20_native_tls_pie',['libdunit_native_cxx_tls.so.1','libc++.so.1','libc++abi.so.1','libunwind.so.1','libc.so'])]:
  sh.verify_image(A/n,None,libraries,E,pie=True)
for n in ('cpp20_guard_static','cpp20_native_tls_static'):
  sdk.require_profile_image(A/n,False)
  import subprocess
  subprocess.run([sys.executable,O/'tools/check_userspace_elf.py',A/n],env=E,check=True)
# The traced static link must select genuine guard and destructor archive members.
text=(logs/'guard-static.link').read_text(); assert 'libc++abi.a(cxa_guard.cpp.o)' in text
text=(logs/'tls-static.link').read_text(); assert 'libc++abi.a(cxa_thread_atexit.cpp.o)' in text and 'libc.a(cxa_thread_atexit.lo)' in text
for n in ('cpp20_guard_pie','cpp20_cxxabi_shared','cpp20_native_tls_pie'):
  d=sh.dynamic_symbols(A/n,E)
  if n=='cpp20_guard_pie': assert all(sh.strong_dynamic_function(d,s,defined=False) for s in ('__cxa_guard_acquire','__cxa_guard_release'))
paths=sorted(p for p in (F/'overlay').rglob('*') if p.is_file()); receipt={str(p.relative_to(F/'overlay')):hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() for p in paths}
assert receipt==json.load(open(P))['fixture_overlay'], 'fixture bytes differ from measured evidence'
(F/'fixture-overlay-sha256.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,indent=2))
PY
# The actual application build path through Wing's CMake toolchain must link C/C++ and create a DSO, not only compile probes.
cat > "$F/cmake-source/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.24)
project(DunitRuntimeMetadata LANGUAGES C CXX)
if(NOT CMAKE_CROSSCOMPILING OR NOT CMAKE_SYSTEM_NAME STREQUAL "Dunit" OR NOT CMAKE_C_ABI_COMPILED OR NOT CMAKE_CXX_ABI_COMPILED OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8 OR NOT CMAKE_C_BYTE_ORDER STREQUAL "LITTLE_ENDIAN" OR NOT CMAKE_CXX_BYTE_ORDER STREQUAL "LITTLE_ENDIAN")
 message(FATAL_ERROR "Real native Dunit C/C++ ELF ABI links required")
endif()
add_library(metadata SHARED metadata.c metadata.cpp)
set_target_properties(metadata PROPERTIES VERSION 1.0 SOVERSION 1 CXX_STANDARD 20 CXX_STANDARD_REQUIRED ON)
add_executable(metadata-app metadata-app.cpp)
set_target_properties(metadata-app PROPERTIES CXX_STANDARD 20 CXX_STANDARD_REQUIRED ON)
target_link_libraries(metadata-app PRIVATE metadata)
CMAKE
cat > "$F/cmake-source/metadata.c" <<'C'
int dunit_c_runtime(void) { return 7; }
C
cat > "$F/cmake-source/metadata.cpp" <<'CPP'
#include <string>
extern "C" int dunit_c_runtime(void);
extern "C" int dunit_metadata(void) { std::string s("native Dunit"); return dunit_c_runtime() + static_cast<int>(s.size()); }
CPP
cat > "$F/cmake-source/metadata-app.cpp" <<'CPP'
extern "C" int dunit_metadata(void);
int main() { return dunit_metadata() == 19 ? 0 : 1; }
CPP
cmake -S "$F/cmake-source" -B "$F/cmake-build" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$T/target-shared.cmake" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON > "$F/logs/cmake-configure.log" 2>&1
cmake --build "$F/cmake-build" --parallel 3 > "$F/logs/cmake-build.log" 2>&1
for p in "$F/cmake-build/libmetadata.so.1.0" "$F/cmake-build/metadata-app"; do python3 "$O/tools/check_userspace_elf.py" --allow-dynamic "$p"; readelf -W -h -l -d "$p" > "$F/logs/$(basename "$p").elf.txt"; done
python3 - "$F/cmake-build" "$HERE/proof.json" <<'PY'
import hashlib,json,sys
from pathlib import Path
D,P=map(Path,sys.argv[1:]); pins=json.load(open(P))['host']
for name,key in (('libmetadata.so.1.0','cmake_dso_sha256'),('metadata-app','cmake_pie_sha256')):
 digest=hashlib.sha256((D/name).read_bytes()).hexdigest(); assert digest==pins[key], 'CMake fixture bytes differ: '+name
 print(digest,name)
PY
