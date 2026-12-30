.section .rodata
.balign 16
.globl fixture_map
.globl fixture_map_end
fixture_map:
.incbin "candidate/keymap-data/evdev-pc105-us.xkb"
fixture_map_end:
.byte 0
.section .note.GNU-stack,"",@progbits
