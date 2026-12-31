# Coherent native WebCore HTML parser/tree and concrete elements

All ten actual upstream WPE WebKit 2.54.5 translation units compiled successfully with the same coherent Release C++23, native GLib WTF/GLib event loop, GLib-specific JSC private headers, AT-SPI selection, Soup and HarfBuzz, generated upstream IDL and JS builtin headers, real native XML and XSLT headers used by the DOM core probes. All ten outputs are x86-64 native ELF64 ET_REL objects; compiler diagnostics empty. The upstream implementation and source profile are not replaced with stubs.

Includes all seven earlier parser/tree modules (`HTMLTreeBuilder`, `HTMLConstructionSite`, `HTMLDocumentParser`, `HTMLDocumentParserFastPath`, `HTMLElementStack`, `HTMLFormattingElementList`, `HTMLMetaCharsetParser`) and the three concrete element classes `HTMLHtmlElement`, `HTMLBodyElement`, and `HTMLHeadElement`. The earlier parser objects built before coherent AT-SPI selection were not reused.

Replay once the coherent GLib JSC private headers, actual generated IDL and builtins and native XML/XSLT packages are prepared:

```sh
bash probe-html-coherent.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$HTML_OUTPUT" > "$HTML_BUILD_LOG" 2>&1
python3 record-html-proof.py "$RESUME_DIR" "$HTML_OUTPUT" "$HTML_BUILD_LOG" > proof.json
```

This is compile-only proof. No successful DOM link, native HTML tree runtime, complete rendering or network/website result is claimed. Do not mix these objects with previously compiled generic-event-loop objects or libraries. `proof.json` records exact source and native object hashes.
