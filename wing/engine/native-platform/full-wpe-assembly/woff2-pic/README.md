# Native Brotli / WOFF2 PIC dependency stage

Official releases: [Brotli v1.2.1](https://github.com/google/brotli/releases/tag/v1.2.1)
and [WOFF2 v1.0.2](https://github.com/google/woff2/releases/tag/v1.0.2).
Brotli v1.2.1 is the upstream security-fix release, not v1.2.0.
The exact official HTTPS source archive URLs and observed SHA256 hashes are
recorded in `proof.json`; these are local archive receipts, not separately
published upstream checksum signatures.

```sh
bash build-native.sh /path/to/dunit-resume /path/to/shared-toolchain /path/to/source-archives /path/to/output
python3 audit-build.py /path/to/output
```

All libraries were built from original upstream CMake targets with the
native Dunit x86-64 PIC compiler and genuine shared localized C++ runtime.
No source patch, fake symbol, host dependency, or optional WOFF2 feature
disable is required. Upstream WOFF2's CMake requires both Brotli decoder and
encoder, so both true libraries were built. CLI and guest execution were
not part of this assembly task.

The useful integration profile is the staged shared libraries under
`stage/system/lib`, with actual versioned files and linker selectors,
`stage/system/include/{brotli,woff2}`, and six upstream pkg-config modules.
The WOFF2 decoder DSO records its actual common/decoder dependency graph:
`libwoff2common.so.1.0.2`, `libbrotlidec.so.1`, the native shared C++
runtime and `libc.so`. Brotli's decoder DSO itself needs
`libbrotlicommon.so.1`. This preserves Brotli dependency resolution even
though WebKit's FindWOFF2 imported target does not model the static
transitive Brotli closure. Install the exact SONAME-bearing files in
guest /system/lib alongside the native runtime when assembling.

Actual build logs: Brotli 79/79 actions, WOFF2 shared 16/16, existing optional
static WOFF2 13/13. The audit checked 90 genuine native PIC x86-64 ET_REL
objects (zero absolute-32/32S relocations in allocated sections), all six
DSO SONAME/NEEDED sets, RELRO, NOW and EH frame; no RPATH/RUNPATH/TEXTREL.
All six pkg-config modules report the real versions. These are compiler,
linker and metadata results only, no guest execution or browser page claim.
