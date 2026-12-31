/* Exact release-supplied little-endian ICU data, same ELF symbol/alignment as upstream pkg_genc.cpp. */
.section .rodata,"a",@progbits
.balign 16
.globl icudt79_dat
.type icudt79_dat,@object
icudt79_dat:
.incbin "icu/source/data/in/icudt79l.dat"
.size icudt79_dat,.-icudt79_dat
.section .note.GNU-stack,"",@progbits
