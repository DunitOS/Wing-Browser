# Real coherent DOM link boundary

The detached trusted HTMLDocument witness was actually passed through the
native linker with the newly compiled coherent DOM, names, tokenizer,
parser, PAL codecs, CSS parser, JS wrapper, font/timer objects and actual
GLib JSC/WTF archives. The prior generic event-loop runtime and the
separate WPE-selected graphics object probe were not mixed in. This is
not a full WPE configuration or an external browsing test.

The native link failed with 710 undefined-symbol reports, covering 709
distinct demangled symbols. Missing WebCore providers include style,
HTMLElement, InspectorInstrumentation, FrameLoader, rendering and events.
No missing implementation was substituted. The real linker output is
summarized in `link-proof.json`; no ELF or runtime was claimed. The
full-engine build should replace piecemeal module assembly when its
mandatory native dependency configuration is available.
