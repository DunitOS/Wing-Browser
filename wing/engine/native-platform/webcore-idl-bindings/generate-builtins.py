#!/usr/bin/env python3
"""Replay genuine WebCore builtin source/wrapper generation from CMake inputs."""
from pathlib import Path
import re, subprocess, sys
WC, OUT = (Path(p).resolve() for p in sys.argv[1:])
OUT.mkdir(parents=True, exist_ok=True)
cmake = (WC/'CMakeLists.txt').read_text()
m=re.search(r'set\(WebCore_BUILTINS_SOURCES\s+([^)]*)\)',cmake)
assert m
inputs=[]
for line in m[1].splitlines():
    line=line.strip()
    if not line: continue
    assert line.startswith('${WEBCORE_DIR}/')
    path=WC/line.split('/',1)[1]
    assert path.is_file()
    inputs.append(str(path))
assert inputs
generator=WC.parent/'JavaScriptCore/Scripts/generate-js-builtins.py'
base=[sys.executable,str(generator),'--framework','WebCore','--output-directory',str(OUT)]
for path in inputs: subprocess.run([*base,path],check=True)
subprocess.run([*base,'--wrappers-only',*inputs],check=True)
print(f'{len(inputs)} genuine builtin inputs, {len(list(OUT.iterdir()))} output files')
