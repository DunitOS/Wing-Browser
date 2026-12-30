#!/usr/bin/env python3
"""Generate ordinary, synthetic image files. No third-party image inputs."""
from io import BytesIO
from pathlib import Path
import struct
import zlib
from PIL import Image

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data)&0xffffffff)
width, height = 7, 5
raw = bytes(v for y in range(height) for x in range(width)
            for v in (x*29+7, y*43+11, (x+y)*17+3, 60+x*25+y*8))
filtered = b''.join(b'\0'+raw[y*width*4:(y+1)*width*4] for y in range(height))
png = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(filtered,9))+chunk(b'IEND',b'')
stream=BytesIO()
Image.new('L',(16,16),93).save(stream,format='JPEG',quality=95,optimize=False,progressive=False)
jpeg=stream.getvalue()
out = []
for name, data in [('png_bytes',png),('png_expected',raw),('jpeg_bytes',jpeg)]:
    out.append('static constexpr unsigned char '+name+'[] = {\n'+',\n'.join('    '+', '.join(str(x) for x in data[i:i+16]) for i in range(0,len(data),16))+'\n};\n')
Path('fixtures.h').write_text('\n'.join(out))
