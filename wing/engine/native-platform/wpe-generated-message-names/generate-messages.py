#!/usr/bin/env python3
"""Run the upstream message receiver generator for a declared WPE input profile.
This is isolated source generation, NOT a configured WPE build."""
import hashlib,json,os,pathlib,re,subprocess,sys
root=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
cmake=(root/'CMakeLists.txt').read_text()
wpe=(root/'PlatformWPE.cmake').read_text()
# Upstream CMake base list and WPE-specific unconditional plus ENABLE_WPE_PLATFORM list.
m=re.findall(r'(?ms)^set\(WebKit_MESSAGES_IN_FILES\s*\n(.*?)^\)',cmake)
assert len(m)==1
base=m[0].split()
blocks=re.findall(r'(?ms)^\s*list\(APPEND WebKit_MESSAGES_IN_FILES\s*\n(.*?)^\s*\)',wpe)
assert len(blocks)==3
extra=[b.split() for b in blocks]
assert extra[0]==['WebProcess/glib/SystemSettingsManager']
assert extra[1]==['UIProcess/glib/AcceleratedBackingStore','WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface']
assert extra[2]==['WebProcess/glib/UserMediaCaptureManager']
# Explicit profile modern native WPE platform enabled, media stream and deprecated legacy API off.
inputs=base+extra[0]+extra[1]
assert len(inputs)==len(set(inputs))
for name in inputs:
 assert re.fullmatch(r'[A-Za-z0-9_/]+',name)
 assert (root/(name+'.messages.in')).is_file(),name
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
script=root/'Scripts/generate-message-receiver.py'
subprocess.run([sys.executable,str(script),'--preserve-subdirs',str(root),*inputs,'--output-dir',str(out)],cwd=out,env=env,check=True)
subprocess.run([sys.executable,str(script),'--preserve-subdirs','--output-sources',str(out/'SourcesMessageReceivers.txt'),str(root),*inputs],cwd=out,env=env,check=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest={'profile':{'ENABLE_WPE_PLATFORM':True,'ENABLE_MEDIA_STREAM':False,'ENABLE_WPE_LEGACY_API':False,'type':'isolated declared input generation, not configured WPE build'},'base_count':len(base),'wpe_specific_count':len(extra[0])+len(extra[1]),'input_sha256':{name+'.messages.in':digest(root/(name+'.messages.in')) for name in inputs},'cmake_sha256':{name:digest(root/name) for name in ['CMakeLists.txt','PlatformWPE.cmake']},'outputs':{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file()}}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f"Generated {len(manifest['outputs'])} actual outputs from {len(inputs)} actual message inputs")
