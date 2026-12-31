# Native ICU 79.1 PIC archive build prerequisite

The existing native ICU port uses static archives and its historical
compiler driver forced `-fno-pic`, producing absolute 32/32S text
relocations. A full WPE shared output cannot use those objects unchanged.
This separate build retains the original pinned ICU release, original
Dunit target-triplet/ELF make-rule port, compiler/SDK/runtime header inputs,
real host configure metadata, and the original feature set. Only the
native compiler driver's code-generation mode is changed to `-fPIC`.
The output remains a static archive of native position-independent objects
for inclusion in a later shared link, not a purported shared ICU runtime.

The full release-supplied little-endian resource package is preserved as
native ELF `.rodata` with the same symbol/alignment and digest as the
qualified SDK data recipe. The previously documented reduced guest data
qualification profiles remain separate. This does not claim that a full
32 MiB ICU data object has been loaded or used by the guest.

Replay in a fresh native work/stage directory:

```sh
source "$RESUME_DIR/env.sh"
export DUNIT_SYSROOT="$RESUME_DIR/sysroot-strict-sdk"
export DUNIT_CXX_PREFIX="$RESUME_DIR/clang-locale-work/build"
export DUNIT_BUILTINS="$RESUME_DIR/runtime/packages/builtins/libclang_rt.builtins-x86_64.a"
export ICU_SRC="$RESUME_DIR/webkit-native-work/icu4c-79.1-sources.tgz"
export ICU_PIC_WORK="$WORK_DIR/build" DESTDIR="$WORK_DIR/stage" JOBS=2
bash recipe/build-pic.sh
python3 record-pic-proof.py "$RESUME_DIR" "$WORK_DIR" > proof.json
```

The original static archive SHA checks for the two changed code archives
are replaced by recording their new exact hashes and ELF member/relocation
metadata; the immutable data hash check is retained. The final metadata
counts absolute R_X86_64_32/32S relocation entries in text, data, rodata
and init/fini-array names as a conservative PIC indicator, not a complete
shared-link proof. No individual guest tests or full WPE link are claimed.
