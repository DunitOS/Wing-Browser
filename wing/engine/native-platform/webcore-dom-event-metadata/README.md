# Native WebCore DOM event metadata and ordinary name validation

Real WPE WebKit 2.54.5 generated EventNames.cpp and complete upstream
NameValidation.cpp compile under the same Release WTF C++23 ABI. The
upstream QualifiedName.cpp, QualifiedNameCache.cpp and
CommonAtomStrings.cpp also compile, but they are not linked into this
isolated witness and their runtime behavior is not qualified.

Use the real DOM name generator from the preceding
webcore-dom-names milestone, then the upstream make-event-names.py.
Run build.sh WEBKIT_NATIVE_WORK OUTPUT_DIR DOM_GENERATOR, where
DOM_GENERATOR is ../webcore-dom-names/generate.sh. The build stages
available actual WebCore private headers and takes the real source
directory include paths from the base CMake list. Missing derived
headers are recorded, not silently synthesized.

The native local witness calls EventNames::create and verifies the event
metadata map/name round-trip for every active EventType, categories and
default-handler metadata for ordinary click, wheel and animation events,
and ordinary element/attribute/doctype/XML name validation, including
Unicode names. The isolated Release profile has Apple Pay coupon code
disabled: 334 active event types, 335 slots in the generated array.
The trailing slot is null. An initial witness incorrectly iterated
over the padded array size and faulted on that null entry; the final
witness checks both the exact active enum limit and the null padding,
with a non-null assertion before each lookup. No production table or
lookup code was modified. The QEMU result is 1028 checks, exit zero,
clean VFS handles, 256 MiB, NIC disabled. The logs contain unsupported
brk/gettid attempts; no claim of those syscalls or general thread
support.

This is generated metadata and primitive DOM name validation, not
runtime event dispatch, QualifiedName cache initialization or an HTML DOM.
The independent attempts to compile HTMLParserOptions.cpp and
ThreadGlobalData.cpp from unmodified upstream source did not complete:
the actual WPE Soup ResourceError header/platform configuration and
FontPlatformSerializedData/graphics platform configuration remain
required. They were not substituted or treated as working.

A clean-directory replay of the published build script reproduced both
event generated files, all five source objects, the witness object and
its ELF byte-for-byte; the exact replay ELF matches the QEMU-tested
binary.
