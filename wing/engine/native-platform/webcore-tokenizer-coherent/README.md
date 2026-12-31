# Coherent native WebCore HTML tokenizer and entity modules

Six actual upstream WPE WebKit 2.54.5 translation units compiled successfully with the coherent Release C++23, native GLib WTF/GLib event loop, GLib-specific JSC private headers, AT-SPI selection, Soup and HarfBuzz, generated upstream IDL and JS builtin headers, real native XML and XSLT headers used by the DOM core and HTML parser probes. All six outputs are native ELF64 x86-64 ET_REL objects; five compiler logs empty; HTMLEntityParser emits the upstream char32_t-to-char16_t conversion warning recorded in the proof.

Includes unchanged upstream HTMLTokenizer.cpp, HTMLParserOptions.cpp (including its original Document-taking constructor), HTMLEntityParser.cpp, HTMLEntitySearch.cpp, SegmentedString.cpp, and the actual upstream-generated HTMLEntityTable.cpp. TagName (separately handled by the coherent generated DOM names work) and PAL codecs are excluded from this batch. The earlier tokenizer objects built before coherent AT-SPI selection were not reused.

Replay once all existing coherent profile dependencies and actual generated WebCore sources are prepared:

```sh
bash probe-tokenizer-coherent.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$TOKENIZER_OUTPUT" > "$TOKENIZER_BUILD_LOG" 2>&1
python3 record-tokenizer-proof.py "$RESUME_DIR" "$TOKENIZER_OUTPUT" "$TOKENIZER_BUILD_LOG" > proof.json
```

This is compile-only proof. No successful DOM link, native HTML tree runtime, complete rendering or network/website result is claimed. Do not mix these objects with previously compiled generic-event-loop objects or libraries. The separate earlier tokenizer-name runtime proof does not qualify this new whole-profile combination; `proof.json` records exact source and native object hashes.
