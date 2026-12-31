# Actual qualified-name runtime integration boundary

This is a compile/link investigation, not a successful DOM runtime.
It builds the real WPE WebKit 2.54.5 WebCore thread timers, main shared
timer, FontCache, MIMETypeRegistry, resource initiator types, qualified-name
cache, generated DOM names, and additional font modules. It also builds
the genuine PAL ThreadGlobalData and ICU codec using PAL's own config
and header include priority (the separate WebCore ThreadGlobalData
must not accidentally be used for the PAL translation unit).

Reproduce with `bash probe-qname.sh WEBKIT_NATIVE_WORK BRIDGE_OUTPUT ACTUAL_DOM_DERIVED OUTPUT_DIR`.
BRIDGE_OUTPUT must be the previously verified webcore-skia-bridge
build output after its probe-font-dom.sh; ACTUAL_DOM_DERIVED is the
actual upstream-derived DOM/settings/font names from preceding stages.
The probe compiles 25 upstream source objects and an ordinary DOM
name witness. These objects are compile-only; the linking step is
expected to fail until the real remaining dependencies are present.
The script captures the exact errors and returns the actual nonzero
link exit, not a false pass.

The first link attempt identified six missing font symbols. Adding
the actual FontCascadeFonts, SkiaSystemFallbackFontCache,
SkiaHarfBuzzFont and FontCustomPlatformDataSkia objects exposes the
next real graph boundary. Full upstream Font.cpp includes CachedFont
which includes CachedResource, which needs the genuine WPE Soup
ResourceError platform header and its appropriate configuration.
The JSC-only/Skia standalone profile does not provide it. No fake
ResourceError or font destructor was created.

The final ordinary link has 18 unresolved symbols. A clean replay
of the compile/link probe reproduces all 18 unresolved symbol names
and the exact Font.cpp missing-header diagnostic. 25 of the 26
compiled objects are byte-identical; FontCascadeFonts contains
different embedded source-header paths and differs in hash.
See proof.json. No executable was produced and no native runtime
verification of the QualifiedName cache or full DOM was performed.
