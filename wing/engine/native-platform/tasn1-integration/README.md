# WPE WebKit 2.54.5 — native Tasn1 dependency witness

This bounded integration uses the official WPE WebKit release archive (SHA256
`f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`) and its
unmodified `Source/cmake/FindTasn1.cmake`. It verifies target-only dependency
discovery and real static/PIC linking, **not** complete WPE configuration,
WebCore, a WebKit shared library or native guest execution.

Build the real upstream libtasn1 4.21.0 package in Dunit-PB first, then point
this replay at its package root and the native x86-64 Dunit musl SDK. No host
libtasn1 or C runtime is linked. The compiler's own `libgcc.a` is the only
non-staged runtime input; its actual path and digest are recorded separately.

```sh
export WPE_SOURCE_ARCHIVE=/path/to/wpewebkit-2.54.5.tar.xz
export DUNIT_DEP_ROOT=/path/to/libtasn1/stage # contains system/include, system/lib
export DUNIT_SYSROOT=/path/to/dunit-musl/sysroot
export DUNIT_OS_ROOT=/path/to/dunit-os
export WPE_TASN1_WORK=/path/to/new-work-directory
bash replay.sh
```

The empty-target control must reproduce `Could NOT find Tasn1 (missing:
Tasn1_LIBRARY)`. Two fresh positive configurations exercise the pkg-config
target and the fallback library/header search. Their exact target header and
archive paths are checked; both link the real `asn1_check_version` symbol into
a Dunit static executable and pass the stock userspace ELF checker. Link maps
are checked against every permitted input and the resulting ELFs compared
byte-for-byte. A separate target DSO link forces every member of that same
archive into a shared object without undefined link references or text
relocations. The DSO is a PIC witness, not a package or a WebKit library.

The WPE build must use equivalent target-only search policy: `CMAKE_FIND_ROOT_PATH`
containing the actual package staging root and native sysroot, `CMAKE_PREFIX_PATH=/system`,
`CMAKE_FIND_ROOT_PATH_MODE_{LIBRARY,INCLUDE,PACKAGE}=ONLY`,
`CMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER`, `PKG_CONFIG_LIBDIR` set to the target
`system/lib/pkgconfig`, `PKG_CONFIG_SYSROOT_DIR` set to the package root, and
`PKG_CONFIG_PATH` cleared. These settings are exercised by the replay; do not
set `Tasn1_FOUND`, inject a substitute FindTasn1 or link against host archives.
Full WPE additionally requires a genuine Dunit C++ runtime and every mandatory
native package from its upstream `OptionsWPE.cmake`; those are separate gates.

Fresh cloud replay on 2026-12-30 succeeded using CMake 3.31.6, Ninja 1.12.1,
GCC 14.2.0 and GNU ld 2.44. The initial negative and both positive controls
passed; the entire checked-in replay was then run from the final source path.
See `proof.json` for exact artifacts and evidence hashes. No QEMU run or full
WebKit configure is implied. The package's own native function acceptance
remains a separate Dunit-PB test.
