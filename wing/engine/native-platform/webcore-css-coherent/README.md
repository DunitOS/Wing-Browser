# Native WebCore CSS parsing compile preparation

The 14 complete, unchanged upstream translation units compiled successfully
with the native Dunit x86-64 compiler, actual WebCore generated headers,
AT-SPI selected, and the newly generated private headers from the coherent
GLib JavaScriptCore CMake build. The source group includes the main CSS parser,
property parser, fast paths, selector parser, selector AST/list, tokenizer,
custom property syntax and StyleSheetContents. All 14 outputs are ELF64
x86-64 relocatable objects; logs empty, compile exit zero. The initial
five-source compile using the older JSC declarations also succeeded; four
of its objects match the coherent result byte-for-byte, one differs.

Replay after generating the real coherent profile, CSS tables, IDL outputs
and the matching GLib JSC private headers (see sibling recipes):

```sh
bash probe-css.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$CSS_OUTPUT"
```

This is compile-only evidence, not a linked CSS/DOM engine, layout test,
network test or rendered web page. The older generic-event-loop library
must not be linked with these objects.
