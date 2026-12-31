# Native PIC prerequisites for libsoup in the WPE shared-link build

Two original, previously qualified static packages were compiled in a PIC object profile. The maintained Dunit-PB/main `nghttp2/build.sh`, target-name patch, `libpsl/build.sh` and actual Meson config header were fetched and all four byte-compared against their prior local recipe versions. The existing official source archives and exact ICU library fingerprint matched. Only object emission was changed: nghttp2's existing CFLAGS add `-fPIC`, and libpsl's two original native compile commands add `-fPIC`. All original feature options, configure checks, native build compilers and original source inputs remain; no stub/host libraries. No guest tests are repeated.

- nghttp2 1.72.0: 26 native x86-64 ET_REL members. Old 552 absolute32/32S relocations, new 0; remaining absolute64 only in ordinary writable/relocatable-read-only data tables. Complete globally defined symbol inventory, public headers and pkg-config exactly match previous native archive.
- libpsl 0.23.3: two native x86-64 ET_REL members. Old 28 absolute32/32S relocations, new 0; no absolute64 relocations. Complete globally defined symbol inventory and public headers match previous native archive. Retains actual Meson-generated ICU feature config, PSL table generation and native feature link probe. pkg-config byte-identical to previous maintained recipe replay (older combined staging differed only in Description).

Replay in a new directory:

```sh
bash build-pic-http.sh "$RESUME_DIR" "$VERIFIED_ORIGINAL_RECIPES" "$OUTPUT"
```

This is compile/ELF metadata only. It does not claim successful full shared WebKit linking, a native browser runtime or a rendered page. Separate output stages preserve the original static qualified packages. See `proof.json`.
