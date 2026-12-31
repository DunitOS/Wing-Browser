#!/usr/bin/env python3
"""Independent selected x86-64 ET_EXEC note gate; not the kernel validator.
Run the stock check_userspace_elf.py separately, then this on each real role.
"""
import argparse
import hashlib
import pathlib
import struct
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(path):
    data = path.read_bytes()
    require(len(data) >= 64 and data[:7] == b'\x7fELF\x02\x01\x01', 'not ELF64 little-endian v1')
    require(struct.unpack_from('<HH', data, 16) == (2, 62), 'not x86-64 ET_EXEC')
    phoff = struct.unpack_from('<Q', data, 32)[0]
    phsize, phnum = struct.unpack_from('<HH', data, 54)
    require(phsize == 56 and phnum and phoff + phsize * phnum <= len(data), 'malformed PHDR bounds')
    notes, stack = [], []
    for i in range(phnum):
        kind, flags, offset, _va, _pa, filesz, memsz, alignment = struct.unpack_from('<IIQQQQQQ', data, phoff + i * phsize)
        require(kind not in (2, 3), 'dynamic section/interpreter in selected static role')
        if kind == 0x6474e551:
            stack.append(flags)
        if kind != 4:
            continue
        require(filesz <= 65536 and offset + filesz <= len(data), 'oversized/out-of-range PT_NOTE')
        require(alignment in (0, 1, 2, 4, 8), 'ambiguous note alignment')
        align = max(4, alignment)
        up = lambda n: (n + align - 1) & ~(align - 1)
        segment = memoryview(data)[offset:offset + filesz]
        pos = 0
        while pos + 12 <= len(segment):
            namesz, descsz, typ = struct.unpack_from('<III', segment, pos)
            name_start = pos + 12
            name_end = name_start + namesz
            desc_start = up(name_end)
            desc_end = desc_start + descsz
            next_pos = up(desc_end)
            require(name_end <= len(segment) and next_pos <= len(segment), 'malformed note record')
            if typ == 0x4453544b and bytes(segment[name_start:name_end]) == b'DUNIT\0':
                require(alignment == 4 and offset % 4 == 0 and filesz == memsz and namesz == 6 and descsz == 16, 'malformed Dunit stack record')
                require(struct.unpack_from('<IIQ', segment, desc_start) == (1, 0, 1048576), 'incorrect Dunit v1 requested main-stack size')
                notes.append(i)
            pos = next_pos
        require(not any(segment[pos:]), 'ambiguous trailing PT_NOTE bytes')
    require(len(notes) == 1, f'wanted exactly one Dunit stack note, got {len(notes)}')
    require(stack and all(not (flags & 1) for flags in stack), 'missing/non-NX GNU_STACK')
    print(f'[DUNIT-SELECTED-STACK] PASS {path} note_phdr={notes[0]} requested=1048576 sha256={hashlib.sha256(data).hexdigest()}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('elf', nargs='+', type=pathlib.Path)
    args = p.parse_args()
    result = 0
    for path in args.elf:
        try:
            verify(path)
        except (ValueError, OSError, struct.error) as error:
            print(f'[DUNIT-SELECTED-STACK] FAIL {path}: {error}', file=sys.stderr)
            result = 1
    return result

if __name__ == '__main__':
    raise SystemExit(main())
