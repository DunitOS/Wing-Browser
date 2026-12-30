# Generated WebCore DOM names

Genuine WPE WebKit 2.54.5 DOM name generation, using the platform-independent
CMake argument lists for HTML, SVG, MathML, XLink, XML and XMLNS. The Perl
generator also emits TagName, NodeName and Namespace tables and element
factory sources. Two clean runs produced 36 byte-identical generated files.
No feature stubs or replacement tables.

Run generate.sh WEB_CORE_SOURCE_DIR WORK_DIR/a, then
build.sh WEBKIT_NATIVE_WORK WORK_DIR against the pinned native JSC/WTF
configuration. Nine complete name translation units compile for x86-64
Dunit. The local witness links the upstream TagName.cpp and NodeName.cpp
sections for actual name lookup, namespace-qualified element/attribute
classification, SVG case adjustment and HTML/SVG element/tag round-trip.
QEMU x86-64, 256 MiB, NIC disabled: 26 checks passed, process exit zero,
clean VFS handles. The first run passed guest checks but its long stdout
line was split by kernel logging, so the final witness prints two shorter
success markers. In both runs the kernel logs two unsupported brk syscall
attempts (native syscall ID maps to SYS_brk); the local musl allocator has
an mmap fallback and the witness exits successfully. This is not a claim
that brk is implemented.

The other seven translation units are compiled but not linked into the
witness; runtime QualifiedName initialization/cache, DOM construction,
element factories and browser rendering are not yet qualified. Dead code
with unresolved DOM references is removed by section GC for this
isolated test; it is not replaced.

Replaying the complete build script reproduced all nine generated objects
and the native witness ELF byte-for-byte.
