# Generated CSS property parser translation unit

The complete unmodified WPE WebKit 2.54.5 CSSPropertyParsing.cpp generated
with the preceding minimal optional-feature profile (empty --defines) now
compiles natively with Clang C++23, actual WebCore private headers and
upstream base CMake include directories. Real WebCore config.h must take
precedence over the PAL config.h. No substitute class or parser implementation.

A local native witness directly calls the genuine generated keyword fast-path
eligibility functions for style properties, @font-face and @property
descriptors. Twelve expected checks pass in DunitOS QEMU x86-64, 256 MiB,
NIC disabled, exit zero and clean VFS. This is classification only; value
construction, full token consumption, shorthand expansion, CSSParserContext
runtime, DOM and browser layout are not linked or qualified. The complete
generated translation unit was compiled but section GC removes unused
functions in the witness.

First replay wpe-generated-serializers and webcore-css-property-semantics
into the same work directory. Run build.sh WEBKIT_NATIVE_WORK WORK_DIR.

Replaying the published build script reproduced the generated parser object
byte-for-byte. The independently linked witness ELF differs (source filename
changes), but both passed the same QEMU markers.
