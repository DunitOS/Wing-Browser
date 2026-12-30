# WPE WebKit 2.54.5 top-level native configure — 2026-12-30

**FAIL, exit 1.** The actual upstream `PORT=WPE` configure was attempted with
real native x86-64 Dunit C and C++ runtime inputs. No WebKit build or browser
runtime qualification follows from this attempt.

## Observed gates

- CMake recognized Clang 23.1.5 for both C and C++. Its real ABI detection
  executable links passed the unchanged Dunit userspace ELF checker (4 LOAD
  segments, 75 symbols each); C SHA256
  `da8d025cf35b4b1f6f6e93604af0d826245719352feb9e29062d1c62debdfc44`, C++
  `2dab4e9253bc6bfb14721b8573200b97966d03d65541eff68cf1233aec7ce2a1`.
  Host Perl 5.40.1, Python 3.12.16 and Ruby 3.3.8 discovery passed.
- The first fatal error was `Source/cmake/FindGLib.cmake:165: glib-2.0 is required`
  through `Source/cmake/OptionsWPE.cmake:12`. `GLib_LIBRARY`, `GLib_INCLUDE_DIR`
  and `GLib_Config_INCLUDE_DIR` were `NOTFOUND`; the debug search was restricted
  to the native package roots. The full configure did **not** reach Tasn1.
  The separate [Tasn1 finder/link/PIC witness](README.md) remains valid.
- The strict CMake static-native SDK intentionally refuses `-fPIE`. Upstream
  `WebKitCommon.cmake` sets `CMAKE_POSITION_INDEPENDENT_CODE True` and generated
  probe compile commands include `-fPIE`; 81 occurrences of that explicit
  driver rejection were captured in `CMakeConfigureLog.yaml`. Thus a number of
  apparent negative feature/header tests (including `-Wall`, standard-library
  detection and `errno.h`) cannot be interpreted as missing target
  functionality. The atomic/filesystem probe results are likewise unqualified.
  Do not disable upstream position independence, replace `-fPIE` with `-fPIC`,
  loosen the existing SDK's contract, or inject cached positive answers.
- The same strict SDK separately passed the existing QEMU
  `cpp20_cmake_static_native` fixture: marker `[CMAKE-STATIC-PIC] C GNU11 + C++17 PIC + C++20 ET_EXEC; 40/42; exception and ordinary pthread join passed`,
  exit 0 and clean VFS handles. ELF SHA256
  `2fcf92b13be24b62fea04d1b1eaf58fc092ea7f6004a76122bbc7916d0fa2808`;
  ISO SHA256 `4c7bb272636603aff6791f797327f2437ea8b342e33660c2f397e23bbca0be64`.
  This is bounded static/PIC-object runtime evidence, not WPE PIE/shared-library
  qualification.

## Inputs and observed configure profile

DunitOS `734d401529847a450d260bd95e20eb71a627680f`; Dunit musl
`cd16d84424a4ee360659853b979c895868b6ecfe`. Official WPE WebKit release archive
`wpewebkit-2.54.5.tar.xz` SHA256
`f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`.
The existing `jsc-interpreter/webkit-dunit.patch`, `webkit-dunit-entropy.patch`,
`webkit-dunit-stdio.patch` and `memory-telemetry/wpe-2.54.5-dunit-memory-telemetry.patch`
were applied to its separate source directory with `patch --batch --forward --fuzz=0 -p1`.

LLVM source SHA256 `fb50b1eac93ddeb3aa8dab4cfe324dff74f4a9c2bdee6160c9e36188f8d06a6e`;
CMake 3.31.6, Ninja 1.12.1. Actual static C++ profile `dunit-cxx20-runtime-cmake-static-native`,
`CMAKE_SYSTEM_NAME=Dunit`, CPU x86_64, compiler target `x86_64-unknown-dunit`.

| Native input | SHA256 |
| --- | --- |
| musl `libc.a` | `4c018503f82c25b84898206260c2347ff4b5e54f61a284d550953e2e30b3a138` |
| compiler-rt builtins | `510e2761d5daef95e1471638cc59062e848461755715c26cb8be0c2113fb8030` |
| libunwind | `22522e0defadcef10f2e4a506747e56e08fa8a8d4b2944dc03b13b7da534a6bf` |
| libc++abi | `a889143a74082f18d566e179b2a0cc4b540550b4418a9b096012361f06c93e2f` |
| libc++ (filesystem enabled) | `b22910627ab854bc65ea970de2ce256d88ac1ffe366b9b3769f1f68facc88cdb` |
| libtasn1 4.21.0 | `930e363bd47050f96a8e6091380c44c9d8be0ff5a3447c5975713b46a317855f` |
| libatomic | `a3ab0057d29984b8411360781fb80940c20131b8a56370906bfd3122959db491` |

Generate the actual profile with DunitOS `tools/sdk/dunit_cxx_runtime_project.py
--mode static --cmake-static-native --cmake-abi-modules <CMake-3.31.6 Modules>`
and the selected `--sysroot`, `--llvm-bin`, `--source-root`, `--output`,
`--builtins-package`, `--libunwind-package`, `--libcxxabi-package`, `--libcxx-package`.
The observed scratch cross file included the generated `toolchain-runtime.cmake`
then prepended the native dependency staging root to `CMAKE_FIND_ROOT_PATH`, set
`CMAKE_PREFIX_PATH=/system` and `PKG_CONFIG_USE_CMAKE_PREFIX_PATH=FALSE`, exported
only the staged `system/lib/pkgconfig` in `PKG_CONFIG_LIBDIR` with
`PKG_CONFIG_SYSROOT_DIR` equal to that staging root and `PKG_CONFIG_PATH` empty,
and appended `-D__DUNIT__=1` to initial C/C++ flags for the existing source
adapter. The profile's target-only `LIBRARY/INCLUDE/PACKAGE=ONLY`, host program
`PROGRAM=NEVER`, and `CMAKE_TRY_COMPILE_TARGET_TYPE=EXECUTABLE` were retained.
No cached answers were supplied. The actual configure command (paths symbolic):

```sh
export DUNIT_LLVM_BIN=/path/to/llvm-23.1.5/bin
cmake -S "$WPE_SOURCE" -B "$FRESH_BUILD" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$TARGET_CROSS_FILE" -DCMAKE_BUILD_TYPE=Release \
  -DPORT=WPE -DCMAKE_FIND_USE_PACKAGE_REGISTRY=FALSE \
  -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=FALSE \
  -DRUBY_EXECUTABLE="$HOST_RUBY" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
  -DENABLE_JIT=OFF -DENABLE_DFG_JIT=OFF -DENABLE_FTL_JIT=OFF \
  -DENABLE_C_LOOP=ON -DENABLE_WEBASSEMBLY=OFF -DENABLE_SAMPLING_PROFILER=OFF \
  -DUSE_SYSTEM_MALLOC=ON -DUSE_HEADER_MAPS=OFF -DUSE_LIBBACKTRACE=OFF \
  -DENABLE_REMOTE_INSPECTOR=OFF --debug-find-pkg=GLib --debug-find-pkg=Tasn1
```

This records a failed command, not a supported WPE build recipe. Logs retained
outside Git: full configure SHA256
`f047cd05846b92ebbc633da7726aeeaa27047feb138f401b465875fa4cac752c`,
CMakeConfigureLog.yaml SHA256
`97f50a1ff8bade15261e09c530d0a1262e2b1b168f33529a5464d17400ba55f4`.

## Next gates

1. Qualify a separate genuine native PIC/PIE-capable WPE C/C++ SDK profile,
   including real compiler probes, PIE executable and shared ELF linking and
   execution under the existing ABI. Keep the existing static SDK and security
   contracts intact.
2. Rebuild/stage the real Dunit-PB GLib dependency graph (`glib-core`, `gobject`,
   `gio` including GModule/GThread; with `pcre2`, `zlib`, `libffi-call`). Qualify
   the actual native functionality needed by WPE, not merely metadata.
3. Retry clean native WPE configure and record each remaining required target
   dependency. Build actual WebCore/WPE and qualify real page rendering and
   process lifecycle in Dunit before claiming a browser. No host dependency
   fallback, placeholder libraries, fabricated checks or private ABI changes.
