# Native WebCore text boundaries and bidi primitives

Five complete upstream WPE WebKit 2.54.5 translation units compile for
x86-64 Dunit: TextBoundaries, UnicodeHelpers, LocaleToScriptMapping,
BidiContext and UnicodeBidi. The witness calls genuine WebCore functions
and the existing native WTF/ICU implementation.

A real ICU 79.1 test-data subset is rebuilt using the official icupkg
tool from the previously downloaded release-supplied full data. It
retains the pinned existing i18n subset and every brkitr resource,
including rule files/dictionaries; 71 items. Dependency checking is
enabled (no ignore-deps), exact input and output hashes are pinned.
This is a bounded test profile, not full ICU locale data.

**ABI diagnosis:** the first mixed-mode executable faulted inside
ubrk_following. A checked diagnostic established that ICU could open
word iterators, but the upstream WTF wordBreakIterator returned null.
The native Release WTF archive had been built with NDEBUG, while the
probe used assertion-mode StringView. Its header conditionally adds a
lifetime-check pointer, changing the x86-64 ABI across by-value calls.
Rebuilding all five units and the witness with the same Release
NDEBUG, hardening, no-exception and no-RTTI flags resolved the failure.
The witness asserts assertion mode is off and sizeof(StringView)==16.
Other isolated probes must be rebuilt with a consistent release ABI
before their objects are mixed into a production WebCore build.

On a normal local Dunit terminal fixture, QEMU x86-64, 256 MiB, NIC
disabled, the final test checks real 8-bit word selection, next/previous
word, CJK context, UTF-16 grapheme clusters, CRLF, line break positions,
LTR/RTL/neutral direction, locale-to-script mapping, and immutable bidi
context copying. 32 checks passed, process exit zero and clean VFS.
Root ICU word rules opened; en and C emitted ICU's default fallback
warning. The kernel logged unsupported brk and gettid attempts;
the known native allocator fallback and existing single-process
threading path allowed this witness to finish. No claim of those
syscalls or multi-threaded browser support.

Run build.sh WEBKIT_NATIVE_WORK OUTPUT_DIR against the pinned native
WTF/bmalloc stack and use markers.json in the normal local QEMU
fixture. The additional TextSpacing source attempted in this probe
still requires the full graphics platform configuration (unresolved
FontPlatformSerializedData and PlatformPathPtr/Impl); no fake types.
Font shaping, full line layout, CSS rendering, process launch, network
and real browser pages remain unqualified.

Replaying the published build script reproduced the data package/object
and all five upstream objects byte-for-byte. The witness was rebuilt
with the added ABI compile-time guard and passed the same QEMU markers.
