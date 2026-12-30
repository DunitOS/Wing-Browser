#!/usr/bin/env python3
"""Replay WPE 2.54.5 serializer generation, CPU profile USE_GBM=OFF."""
import hashlib
import pathlib
import re
import subprocess
import sys
import json

source = pathlib.Path(sys.argv[1]).resolve() / "Source"
generated = pathlib.Path(sys.argv[2]).resolve()
out = pathlib.Path(sys.argv[3]).resolve()
out.mkdir(parents=True, exist_ok=True)
webkit = source / "WebKit"
cmake = (webkit / "CMakeLists.txt").read_text()
wpe = (webkit / "PlatformWPE.cmake").read_text()
skia = (webkit / "Platform/Skia.cmake").read_text()
def base_list(name):
    (contents,) = re.findall(r"(?m)^set\(" + name + r"\s+(.*?)\)", cmake, re.S)
    values = contents.split()
    assert all(v.endswith(".serialization.in") for v in values)
    return values
def additions(text):
    blocks = re.findall(r"(?m)^list\(APPEND WebKit_SERIALIZATION_IN_FILES\s+(.*?)\)", text, re.S)
    values = " ".join(blocks).split()
    assert all(v.endswith(".serialization.in") for v in values)
    return values
base = base_list("WebKit_SERIALIZATION_IN_FILES")
platform = additions(skia) + additions(wpe)
assert "Shared/gbm/DRMDevice.serialization.in" not in platform
assert "Shared/glib/RendererBufferFormat.serialization.in" in platform
assert len(set(base + platform)) == len(base + platform)
paths = [webkit / v for v in base + platform]
for name in base_list("WebCore_GENERATED_SERIALIZATION_IN_FILES"):
    paths.append(generated / name)
for name in base_list("WebCore_SERIALIZATION_IN_FILES"):
    if name in ("DocumentSyncData.serialization.in", "FrameTreeSyncData.serialization.in"):
        paths.append(generated / name)
    else:
        (path,) = (source / "WebCore").rglob(name)
        paths.append(path)
paths.append(generated / "SharedPreferencesForWebProcess.serialization.in")
assert all(p.is_file() for p in paths)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
subprocess.run([sys.executable, str(webkit / "Scripts/generate-serializers.py"), "cpp", "--split-by-directory", *map(str, paths), "--output-dir", str(out)], check=True)
manifest = {"profile": "WPE + Skia; USE_GBM=OFF; generation only", "input_count": len(paths), "inputs": {str(p.relative_to(source) if p.is_relative_to(source) else p.relative_to(generated)):digest(p) for p in paths}, "outputs": {p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file() and p.suffix in (".h",".cpp")}}
(out / "manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
print(f"{len(paths)} inputs; {len(manifest['outputs'])} output files")
