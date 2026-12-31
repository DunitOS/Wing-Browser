# Native PIC prerequisites for full WPE shared-link build

Two original, previously qualified static packages were compiled in a PIC object profile for the eventual native WPE shared-library link. No source patches, substitute implementations, changed feature profile, host library, or changed system privileges.

- libwpe 1.16.3: exact source tarball and Khronos header fingerprints, full static native runtime fingerprints match the earlier recipe. SDK's explicit CMake static-native profile permits `-fPIC` for compile steps (original 13 upstream translation units, same flags/features). All 91 public `wpe_*` definitions, installed headers, and pkg-config match previous archive. PIC adds one compiler-generated weak EH data symbol. Old 42 ABS32/ABS32S relocations, new zero. Remaining absolute64 relocations are in ordinary writable data function-pointer tables/EH data, not text.
- libatomic compiler-rt 23.1.5: exact existing `atomic.c` and `assembly.h` hashes, native libc fingerprint, original pthread fallback, changed only PIC emission. Global defined symbol inventory matches prior archive. Old 59 ABS32/ABS32S relocations, new zero.

Replay in new directories using the existing qualified source/runtime workspace:

```sh
bash build-wpe-pic.sh "$RESUME_DIR" "$WPE_PIC_OUTPUT"
bash build-atomic-pic.sh "$RESUME_DIR" "$ATOMIC_PIC_OUTPUT"
```

This is compile/ELF metadata only. It does not claim successful full shared WebKit linking, a native browser runtime or a rendered page. Separate output stages preserve the original static qualified packages. See `proof.json`.
