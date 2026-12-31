# Native shared WPE assembly toolchain

This is a distinct Dunit x86-64 ELF toolchain. It compiles actual upstream
sources with the native target, no host C/C++ headers, PIC by default,
and uses LLVM `ld.lld` **directly** for DSO and PIE links. A DSO has
`crti.o/crtn.o` but no executable entry CRT. A PIE has the native `Scrt1.o`
and `/system/lib/ld-musl-x86_64.so.1` interpreter. Both link the qualified
native `libc.so` by name, preserve RELRO, NOW, noexecstack and unwind headers,
require all symbols to resolve, and embed no host search path. The static
link mode is explicit; it is not a fallback for shared objects.

The genuine shared C++ runtime is built from the same existing localized
LLVM 23.1.5 source tree and configuration used for the native static port,
except selecting upstream shared PIC object targets. The public
`__config_site` is byte-identical to the previous localized ABI. The DSO
graph is libunwind.so.1 -> libc.so; libc++abi.so.1 -> libunwind.so.1/libc.so;
libc++.so.1 -> libc++abi.so.1/libunwind.so.1/libc.so. No separate static
runtime copies are linked into downstream DSO/PIE targets.

Use the existing pinned native source tree, qualified sysroot, compiler-rt
archive and native dependency stage:

```sh
ROOT=/path/to/dunit-resume
T=$ROOT/full-wpe-assembly-work/shared-toolchain
bash "$T/configure-runtime-pic.sh" "$ROOT" "$T/runtime-pic-build"
python3 "$T/build-runtime-pic.py" "$ROOT" "$T/runtime-pic-build" "$T/runtime-pic"
# Install actual lib*.so.1 files from runtime-pic/lib into guest /system/lib.
export DUNIT_SHARED_RUNTIME="$T/runtime-pic"
export DUNIT_WPE_PREFIX=/path/to/coherent-PIC-dependency-prefix
export DUNIT_WPE_BUILD_ROOT=/path/to/same-native-WPE-build-directory
cmake -S /path/to/WPE-source -B "$DUNIT_WPE_BUILD_ROOT" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$T/target-shared.cmake" [remaining full WPE profile options]
```

Dependency stage roots are explicit; DSO/PIE mode never searches the old
static staged dependency roots. A stage may intentionally contain symlinks
to already selected native artifacts; only those selected artifacts are
accepted. A missing dependency, static C++ runtime, foreign search path or
unsupported unsafe linker flag is a failure, not a workaround.

Validation here is **compile/link metadata only**: the three native runtime
DSOs and a genuine CMake-generated C++ DSO/PIE link succeeded with the new
wrappers, SONAME/NEEDED/interpreter and hardening verified. No executable from
this lane was run in the guest. Full WPE configuration, linking and launch
still need independent completion with the coherent target dependency stage.
