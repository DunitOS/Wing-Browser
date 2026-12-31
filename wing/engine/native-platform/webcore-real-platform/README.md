# Coherent native GLib WTF, actual HTML parser and DOM name runtime

This milestone replaces the previous isolated generic-WTF probes with
an actual CMake-configured JSCOnly GLib event loop. The genuine native
GLib 2.90.3 and ICU 79.1 were found by the cross toolchain. With the
existing Dunit source adaptations, the full WTF target completed all
758 build/header actions and produced a native archive with 177
members and a separate bmalloc archive. This is a JSCOnly support
library build; neither JavaScriptCore with this new event loop nor the
complete WPE CMake target has been built here.

Reproduction:
1. `configure-wtf-glib.sh WEBKIT_NATIVE_WORK GLIB_WTF_BUILD`.
   Selects the upstream GLib event loop and interpreter configuration;
   matches the prior no-header-map build approach (the tarball lacks
   hmaptool). No fallback to host GLib or safety changes.
2. `build-witnesses.sh WEBKIT_NATIVE_WORK GLIB_WTF_BUILD ACTUAL_DOM_DERIVED GPERF OUTPUT_DIR`.
   The WebCore probe uses actual native Soup, Skia and HarfBuzz
   headers, upstream private header lists, and true generated DOM,
   settings, and HTTP header names. The isolated copy of the real
   CMake profile turns on Skia because its actual native archive is
   available. The previously generated JSC private headers are used
   for declarations only; the old generic event loop JSC archive
   is not linked.
3. `probe-fonts.sh WEBKIT_NATIVE_WORK OUTPUT_DIR GPERF`.
   Generates the real CSS pseudo selectors and property source files,
   then compiles ten full font/thread source units.
4. `build-qname.sh WEBKIT_NATIVE_WORK GLIB_WTF_BUILD ACTUAL_DOM_DERIVED OUTPUT_DIR`.
   Links actual upstream ThreadGlobalData, font cache, shared timers,
   qualified-name cache and generated namespaces with 41 additional
   native WebCore/PAL units and the real native 510-member Skia CPU
   library. The vendored ANGLE GLES declarations satisfy a header
   dependency of the actual display-list source; no GL driver is linked.
5. `probe-tree.sh WEBKIT_NATIVE_WORK OUTPUT_DIR`.
   Compile-only full upstream HTML parser tree construction modules.

## Native results

- Real WTF::RunLoop with GLib: dispatch, one-shot timer and reentry,
  four checks, ordinary guest process.
- Real PAL UTF-8 decoding fed one byte at a time into the original
  HTMLTokenizer, with the original HTMLParserOptions.cpp compiled,
  including its default constructor. An ordinary Unicode
  token fixture checks DOCTYPE, tag, entity/attribute, text, comment
  and EOF. This replaces the earlier copied-default constructor probe.
  HTMLParserOptions(Document&) compiles but is not executed.
- Real WebCore thread-global state, generated HTML/MathML/SVG/XML
  namespace initialization and QualifiedName cache: eight native
  checks, including stable interned identity and event name lookup.
  Success is for qualified names, not creation of a full DOM Document
  or a working font/render tree.

All three witnesses passed in actual x86-64 Dunit QEMU twice at
256 MiB with the NIC disabled: exit zero, clean VFS handles, all
expected markers. The witness-build replay reproduces the GLib and
tokenizer ELFs byte-for-byte; the qualified-name replay used the same
source with different compilation paths (see actual object hashes)
and also passed. The native WTF thin archive is the actual single
CMake build, not a second rebuilt archive. Unsupported brk/gettid
attempts remain visible in the serial output.

## Remaining real Document and graphics boundary

Seven complete upstream HTML tree and parser modules now compile,
including HTMLDocumentParser, HTMLTreeBuilder, HTMLConstructionSite,
HTMLDocumentParserFastPath, HTMLElementStack, HTMLFormattingElementList
and HTMLMetaCharsetParser. No actual DOM document/page or full parser
tree runtime is claimed.

The actual Font.cpp and FontCascadeCache.cpp now compile in the same
GLib-based profile. Qualified-name native linking no longer has the
18 unresolved font symbols from the previous milestone.

The next full Document/Node/Element/ContainerNode compile attempts
need the genuine WPE AT-SPI accessibility declarations and generated
JavaScriptCore WebCore IDL bindings. With the real AT-SPI headers
selected, the exact remaining first failures are missing JSDOMWindow.h,
JSNode.h and JSCustomElementRegistry.h. The actual HTMLDocument.cpp
also compiles. GraphicsContextSkia still encounters unrecognized
Dunit native platform types in the real EGL headers; no fake platform
or GPU support was added.

No missing dependency, runtime authority, compiler assertion or
platform requirement has been removed. This is not a full native
WPE browser, network/HTTPS result or website screenshot.
