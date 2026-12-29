/* Keep only the explicit private C roots. Native Rust symbols and allocator
 * remain local; musl/C++ CRT continues to own process entry and exit. */
SECTIONS {
  .text : { *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  .data.rel.ro : { *(.data.rel.ro .data.rel.ro.*) }
  .data : { *(.data .data.*) }
  .bss : { *(.bss .bss.*) *(COMMON) }
}
