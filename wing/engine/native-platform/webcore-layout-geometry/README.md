# Native WebCore layout geometry and transforms

Actual WPE WebKit 2.54.5 source: eighteen complete upstream platform
geometry translation units compile for x86-64 Dunit with the pinned
native C++23/JSC-only probe configuration. The build stages genuine
available private headers from WebCore's CMake list. Missing generated
headers not required by these translation units are recorded, not
fabricated.

Run build.sh WEBKIT_NATIVE_WORK OUTPUT_DIR against the established native
WTF/bmalloc stack. The local witness exercises fixed-point LayoutUnit,
positive/negative device rounding, LayoutRect/FloatRect/IntRect clipping
and enclosing pixel bounds, FloatQuad point containment, non-uniform
affine mapping/inversion, 3D translation/scale matrices
(mapping and inversion, not animation), rotation and Region subtraction
and intersection. All 27 checks pass in DunitOS QEMU x86-64, 256 MiB,
network disabled, exit zero and clean VFS handles.

The kernel logged two unsupported SYS_brk attempts (native syscall ID
1145307140). Native musl mallocng has an mmap fallback and the process
completed; this is not a claim that brk is implemented.
This tests true upstream geometry primitives, not style resolution,
RenderTree layout, graphics painting, hardware acceleration or real
browser pages. Unused functions are dropped by section GC for this
isolated witness.

Replaying the complete build script reproduced all eighteen upstream
objects, the witness object and its ELF byte-for-byte.
