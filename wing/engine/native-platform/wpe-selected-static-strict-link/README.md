# WPE 2.54.5 / Dunit selected static role link and strict ELF gates

**Status:** three real selected native x86-64 static ELF executables linked. Unchanged Dunit stock ELF checker and existing selected 1 MiB main-stack note checker passed for all three. No actual Wing guest navigation, external site, stable browser, or screenshot is proved by this receipt. The separate developer-only DWM/private role profile and exact source chain, selected dependency inputs, runtime and boot authorization must remain in force.

## Exact bounded corrections

1. Actual first static Network role LLD link stopped on two duplicate private symbols, `_xdg_binary_or_text_fallback` and `_caches`, from the real bundled WebKit `libxdgmime.a` and native `libgio-2.0.a`. Upstream already selects `XDG_PREFIX=_wk_xdg`. Complete the existing `XDG_RESERVED_ENTRY` mapping in its two internal headers, leaving their definitions/consumers and the genuine GIO archive intact. Actual 8 C objects plus archive rebuilt (9/9 exit 0); strong definitions remained 77, native GIO 2839, intersection 2 -> 0. Only those two defined and referenced names changed to `__wk_xdg_binary_or_text_fallback` and `__wk_xdg_caches`. Do not suppress duplicate definitions, drop either implementation, or invent replacements.
2. The next genuine three-role links succeeded, but the stock strict ELF gate refused all three because of a weak undefined `_ZTHN7WebCore21ScriptDisallowedScope7s_countE` C++ TLS dynamic-init probe; actual symbols also included a weak undefined `pthread_cancel`. The real WebCore scalar `thread_local unsigned s_count = 0` is trivially constant initialized. Mark its actual declaration and definition `constinit` (standard C++); no change to per-thread state, count semantics, guards, or compiler-wide TLS rules. Actual selected source consumer/definition gate 3/3 passed, real TLS definition remains 4 bytes, full dependent common owner graph 63/63 passed. Scan all 1587 actual common object inputs: zero weak `_ZTH...` references (30 formerly weak consumers now refer directly to actual `s_count`). Do not fabricate an initializer or accept unresolved weak symbols.
3. The old genuine libgpg-error 1.62 archive used its upstream weak pthread-availability heuristic `!!pthread_cancel`; absent weak reference can skip actual locks. The Dunit libc has a real `pthread_cancel` function with the existing ENOTSUP contract, not supported cancellation. A separate actual static `-u` link control proved extraction of this real provider, but the final selected roles **do not use that workaround**. The corrected archive is the genuine upstream explicit static configure profile (`LDFLAGS=-static`, POSIX threads, static library), which disables weak detection and compiles actual direct `pthread_mutex_*` calls. Exact new archive SHA `33200ffdecd7ea356cc702695b46d878c70ab7c6ebd6eec3ded3752c07dc48c8`; both public generated headers `gpg-error.h` / `gpgrt.h` match the existing selected compile-facing ABI exactly (SHA `82c0258212edc703d0a93514bd611f96ede3965fb411cca9bf7db9dd241d88b4` each), old/new exported symbol sets both 415 identical. A separate actual native two-thread contended-lock witness passed with the corrected archive. Keep the historical qualified PIC/shared prefix unchanged. Only the explicit selected static role archive closure uses the corrected separate pinned producer stage. Actual selected CMake `pkg-config` closure selects one libgpg-error; CMake repeats the same exact corrected archive path twice in each final Ninja link line, one unique provider, no old archive or force-undefined flag. Actual final maps contain corrected `libgpg_error_la-posix-lock.o`, no original GPG archive. Actual native mutex symbols are defined: init/destroy GLOBAL, lock/trylock/unlock existing native defined weak aliases. No claim pthread cancellation works.

## Reproduction gate

These are exact source-layer patches, not an independent engine source distribution. Apply after the documented selected modern visual predecessor, then the exact integrated private three-role/OOL/CPU-frame/strict trust/DWM/font/stack/serial-link source layers. The aggregate gate patch requires its exact source preimage SHA recorded in `proof.json`. Use the real pinned WPE source archive and strict native selected SDK/staging, never host libraries or cross-graph cached engine objects. The published nested patch files use zero-context hunks solely to avoid contextual blank-line whitespace in the enclosing source-only Git patch. Each was independently replayed and reversed against all exact source pre/post bytes without fuzz or offsets; the original executed patch hashes and the published zero-context hashes are recorded separately in `proof.json`. Verify exact preimages and use zero-fuzz patch application, e.g. from the selected source root:

```sh
patch --batch --fuzz=0 -p1 < /path/to/xdgmime-private-prefix.patch
patch --batch --fuzz=0 -p1 < /path/to/script-disallowed-scope-constinit.patch
patch --batch --fuzz=0 -p1 < /path/to/selected-native-static-strong-gpg-error-link.patch
cmake -S "$SOURCE" -B "$BUILD" \
  -DDUNIT_SELECTED_GPG_ERROR_STAGE="$EXACT_STATIC_GPG_ERROR_STAGE" \
  -DDUNIT_SELECTED_GPG_ERROR_ARCHIVE_SHA256=33200ffdecd7ea356cc702695b46d878c70ab7c6ebd6eec3ded3752c07dc48c8
```

Retain the complete prior selected modern WPE configure flags (C-loop, JIT/WASM off, modern WPEPlatform, explicit visual-only/media/GPU reductions), real dependency roots, and strict target driver. Let ordinary Ninja invalidate dependent xdgmime/WebCore objects (the actual final correction rebuilt 63 remaining true common-owner actions, no broad graph/object copy). Verify no weak undefined TLS dynamic-init thunk across the actual full 1587 common object response. Then actual final links, serial memory-safe pool:

```sh
ninja -C "$BUILD" -j1 \
  bin/WPENetworkProcess-dunit-static-candidate \
  bin/WPEWebProcess-dunit-static-candidate \
  bin/Wing-dunit-static-candidate
python3 "$OS/tools/check_userspace_elf.py" \
  "$BUILD/bin/WPENetworkProcess-dunit-static-candidate" \
  "$BUILD/bin/WPEWebProcess-dunit-static-candidate" \
  "$BUILD/bin/Wing-dunit-static-candidate"
python3 "$WING/wing/engine/native-platform/wpe-selected-font-stack/verify-selected-main-stack.py" \
  "$BUILD/bin/WPENetworkProcess-dunit-static-candidate" \
  "$BUILD/bin/WPEWebProcess-dunit-static-candidate" \
  "$BUILD/bin/Wing-dunit-static-candidate"
```

Actual final LLD 4/4 exit 0 (real forwarding generator and three real links). Unchanged stock OS checker (commit `821d808d5701a4f0cd996497fe7c384cfc6aa225`) passed all three, 4 LOAD segments each, symbol counts 240468/260499/263112. Existing selected stack verifier passed one 1 MiB Dunit note per role. The exact final unstripped ELF/maps sizes and SHA-256, strict checker and source/graph evidence digests are recorded in `proof.json`. Actual final role files are large (149–159 MB ELF each); do not infer general large-file installation, memory sufficiency, or successful guest startup. Separate strict paired boot/host verifier, exact sealed role/font/cert/launch manifests, actual guest controlled-local page and public egress/site/screenshot gates follow. Do not copy previously rejected bytes or reuse artifacts from different source/configuration graphs.
