# Coherent native WebCore PAL text encoding and codec modules

All fourteen actual upstream WPE WebKit 2.54.5 PAL translation units compiled successfully with coherent Release C++23, native GLib WTF/GLib event loop, GLib-specific JSC private headers, AT-SPI selection, Soup and HarfBuzz, generated upstream IDL and JS builtin headers, real native XML and XSLT headers, and verified native ICU headers. Genuine PAL root/header ordering and BUILDING_PAL=1 are used. All fourteen outputs are native ELF64 x86-64 ET_REL objects. The actual upstream CJK, Latin1 and SingleByte units emit Unicode code-unit conversion warnings, recorded in the proof without suppression. Eleven logs are empty; no errors.

Includes PAL ThreadGlobalData, TextCodec, genuine TextCodecICU and UTF8, CJK, Latin1, UTF16, Replacement, SingleByte, UserDefined, EncodingTables, TextEncoding, TextEncodingRegistry and TextEncodingDetectorICU. No older generic-event-loop artifacts are reused.

The `nm` symbol inventory (not a link) confirms all four direct PAL undefined references in the ten coherent HTML parser/tree/element units are present in these object definitions. The only remaining direct PAL namespaced undefined symbol from this object union is `PAL::threadGlobalDataSingleton()`, genuinely supplied by the separate upstream WebCore/platform/ThreadGlobalData.cpp (not a local substitute).

Replay once all existing coherent profile dependencies and actual generated WebCore sources are prepared:

```sh
bash probe-pal-coherent.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$PAL_OUTPUT" > "$PAL_BUILD_LOG" 2>&1
python3 record-pal-proof.py "$RESUME_DIR" "$PAL_OUTPUT" "$PAL_BUILD_LOG" > proof.json
```

This is compile-only proof. No successful DOM link, native HTML tree runtime, complete rendering or network/website result is claimed. Do not mix with prior generic-event-loop objects or libraries. The earlier codec runtime qualification does not alone qualify this new whole-profile combination; `proof.json` records exact source and native object hashes.
