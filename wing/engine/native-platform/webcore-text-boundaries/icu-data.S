/* Release-supplied ICU data, packaged as upstream little-endian ELF symbol. */
.section .rodata,"a",@progbits
.balign 16
.globl icudt79_dat
.type icudt79_dat,@object
icudt79_dat:
.incbin "icudt79l.dat"
.size icudt79_dat,.-icudt79_dat
.section .note.GNU-stack,"",@progbits
