# Native PIC libgpg-error and Libgcrypt build preparation

Both maintained Dunit-PB/main recipe/build.sh and source/target-cc pairs were
checked byte-for-byte against the repository. The native PIC variants retain
all pinned upstream source, libc/compiler-rt and build/feature choices from
those recipes. The only compiler-wrapper change is `-fPIC` replacing
`-fno-pic`. The libgcrypt recipe dependency hash now pins the real newly
built PIC libgpg-error archive (headers and API names unchanged). Both
builds succeeded with a maximum of two build jobs, in isolated staging dirs.

The actual native source configure summary from libgcrypt matches the prior
qualified recipe summary byte-for-byte. Its upstream getentropy-only entropy
selection and generic software profile remain unchanged; no fallback or
security settings have changed. The configuration still verifies the
native generated gpg-error pthread lock ABI and rejects unexpected entropy
modules as in the maintained recipe.

Results:

- `gpg-stage/system/lib/libgpg-error.a`: 21 native ELF64 x86-64 ET_REL members,
  295,752 bytes, SHA256 `e2d3e146ca0dbdaf707b913796ed784c8b9bf12bde52452065c7549fdb4cf4c4`.
  538 selected-section absolute 32/32S relocations in prior archive -> 0;
  415 global names and symbol types retained exactly. Public headers
  `gpg-error.h`, `gpgrt.h` match the previous qualified package exactly.
- `gcrypt-stage/system/lib/libgcrypt.a`: 127 native ELF64 x86-64 ET_REL members,
  2,084,706 bytes, SHA256 `5d7b00abefddcdb1ee700ab951a805188b745b5591f1218b6caca1112e81e62f`.
  6,612 selected-section absolute 32/32S relocations in prior archive -> 0;
  999 global definition names retained exactly. 96 pointer-containing table
  definitions use relocation-bearing data rather than plain R-type storage
  in the PIC build. Public `gcrypt.h` matches prior qualified package exactly.

Replay in a fresh output directory with the maintained native workspace:

```sh
bash replay.sh "$RESUME_DIR" "$OUTPUT_DIR"
```

The independent artifact hashes in this single build are recorded in
`proof.json`. No repeated guest tests, shared link, runtime qualification,
or full WPE build were attempted for these PIC variants.
