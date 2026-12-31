# Generated WebCore binding implementations (native compile-only)

Genuine generated JSNode, JSElement, JSDocument, JSCustomElementRegistry
and JSDOMWindow translation units all compile under the same coherent
native Dunit GLib JSC declarations/AT-SPI profile. JSNode, JSDOMWindow,
JSCustomElementRegistry succeeded initially. JSElement and JSDocument
required the authentic generated DOMJITAbstractHeapRepository.h include.
The original WebCore CMake rule invokes `domjit/generate-abstract-heap.rb`
on its checked-in YAML; using that rule generated the real file twice,
byte-identically. The two corrected units compiled with exit zero, empty
logs and the authentic matching JSC public/private header roots. The
five resulting x86-64 ET_REL files are identified by `proof.json`.

Replay in a fresh output directory with the earlier real generated
bindings and builtins, native libxml2 and qualified libxslt headers, and
coherent GLib JSC headers:

```sh
bash probe-js-wrappers-replay.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$OUTPUT_DIR"
```

This is source compilation only. JIT stays disabled in the coherent
interpreter configuration; the genuine generated metadata is required
as an include and is not executed. There is no JavaScript binding runtime,
full WebCore link, screenshot, external browsing or security claim.
