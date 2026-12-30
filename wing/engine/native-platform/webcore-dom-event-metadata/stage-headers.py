#!/usr/bin/env python3
"""Stage available upstream private headers from its CMake list."""
import pathlib,sys,re
wc,d=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
out=d/'headers'/'WebCore';out.mkdir(parents=True,exist_ok=True)
text=(wc/'Headers.cmake').read_text()
listing=re.search(r'^set\(WebCore_PRIVATE_FRAMEWORK_HEADERS\s+(.*?)\)',text,re.M|re.S).group(1).split()
missing=[]
for f in listing:
    if f.startswith('${WebCore_DERIVED_SOURCES_DIR}/'):
        missing.append(f); continue
    src=wc/f
    if not src.is_file(): missing.append(f);continue
    dest=out/src.name
    if dest.exists(): assert dest.resolve()==src.resolve(), (dest,src)
    else:dest.symlink_to(src)
print('staged',len(list(out.iterdir())),'real headers; unavailable generated headers:',len(missing))
(d/'headers-missing.txt').write_text('\n'.join(missing)+'\n')
