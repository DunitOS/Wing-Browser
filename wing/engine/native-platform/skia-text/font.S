.section .rodata,"a",@progbits
.balign 16
.globl font_start
.globl font_end
font_start:
.incbin "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
font_end:
.section .note.GNU-stack,"",@progbits
