# Coherent native font and timer source units

All 13 original upstream font/cache/timer translation units compiled
successfully with the same coherent AT-SPI/GLib/WebCore profile as the
DOM and parser witnesses. The matching native JSC public/private header
roots and genuine generated IDL/builtins and libxml2/libxslt headers are
used. All objects are ELF64 x86-64 ET_REL and compiler logs are empty.
ThreadGlobalData is compiled separately in the coherent DOM names group.

Replay in a fresh output directory with verified native dependencies:

```sh
bash probe-fonts-coherent.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$OUTPUT_DIR"
```

This is compile-only proof; no complete linked WebCore or page rendering.
