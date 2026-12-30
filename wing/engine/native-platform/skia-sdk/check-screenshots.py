#!/usr/bin/env python3
"""Verify actual QEMU screen captures for the SDK/Skia composition witness."""
from pathlib import Path
from collections import Counter
import json
import sys

colors = [(0x44,0x22,0x88),(0x16,0x28,0x3a),(0xd0,0x40,0x60),(0x30,0xb8,0x78)]

def ppm(path):
    with path.open('rb') as f:
        assert f.readline().strip() == b'P6'
        line = f.readline()
        while line.startswith(b'#'):
            line = f.readline()
        width,height = map(int,line.split())
        assert f.readline().strip() == b'255'
        pixels = f.read()
    assert len(pixels) == width*height*3
    return width,height,pixels

def check(path, expected, bounds=None, shaded=None):
    width,height,pixels = ppm(path)
    counts=Counter(tuple(pixels[i:i+3]) for i in range(0,len(pixels),3))
    actual=[counts[c] for c in colors]
    shaded = shaded or set()
    if not shaded: assert actual==expected,(str(path),expected,actual)
    observed=set()
    if bounds:
        left,top,w,h=bounds
        content=h-20
        # Independently verify the exact layout in the compositor output.
        for dy in range(h):
            for dx in range(w):
                i=((dy+top)*width+dx+left)*3
                y=dy-20
                color=colors[0] if dy<20 else colors[3] if w//4<=dx<w*3//4 and content//4<=y<content*3//4 else colors[2] if dx<w//2 else colors[1]
                actual_color=tuple(pixels[i:i+3])
                if actual_color != color:
                    point=(dx+left,dy+top)
                    assert point in shaded and all(a<=b for a,b in zip(actual_color,color)),(point,color,actual_color)
                    observed.add(point)
        assert observed==shaded,(observed,shaded)
    return dict(resolution=[width,height],colors=actual,bounds=bounds,shaded_compositor_pixels=len(observed))

def expected(w,c):
    left=w//2; gx=w*3//4-w//4; gy=c*3//4-c//4
    a=left-w//4
    return [w*20,(w-left)*c-(gx-a)*gy,left*c-a*gy,gx*gy]

directory=Path(sys.argv[1])
proof={
    'present':check(directory/'present.ppm',expected(320,200),(300,133,320,220)),
    'resized':check(directory/'resized.ppm',expected(1022,608),(1,59,1022,628),
                    {(x,685) for x in range(495,527)} | {(x,686) for x in range(491,532)}),
    'closed':check(directory/'closed.ppm',[0,0,0,0]),
}
print(json.dumps(proof,indent=2))
