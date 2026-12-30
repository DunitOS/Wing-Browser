#!/usr/bin/env python3
"""Generate a standalone CPU-only subset of the exact bundled upstream Skia list.
No WebKit full configure, no GPU/media/UI or host target library substitution.
"""
import pathlib,re,shlex
w=pathlib.Path(__file__).resolve().parent.parent; build=w/'skia-native-cpu'; s=w/'wpewebkit-2.54.5/Source/ThirdParty/skia'; deps=w.parent/'gtk-lane-work/deps/system/include'
text=(s/'CMakeLists.txt').read_text().split('if (WIN32)')[0]
sources=list(dict.fromkeys(re.findall(r'^\s+((?:src|modules)/[^ ]+\.(?:cpp|cc))$',text,re.M)))
sources=[p for p in sources if not p.startswith(('src/gpu/','src/pdf/'))]
sources.extend(['src/ports/SkFontHost_FreeType.cpp','src/ports/SkFontHost_FreeType_common.cpp','src/ports/SkOSFile_posix.cpp','src/ports/SkTypeface_proxy.cpp','src/ports/SkFontConfigInterface.cpp','src/ports/SkFontConfigInterface_direct.cpp','src/ports/SkFontConfigInterface_direct_factory.cpp','src/ports/SkFontMgr_fontconfig.cpp','src/ports/SkLog_stdio.cpp'])
assert all((s/p).is_file() for p in sources)
flags=['-std=c++20','-O2','-DNDEBUG','-DSK_BUILD_FOR_UNIX','-DSK_RELEASE','-DSKIA_IMPLEMENTATION=1','-DSK_R32_SHIFT=16','-DSK_CODEC_DECODES_PNG','-DSK_GAMMA_APPLY_TO_A8','-DSK_DISABLE_TRACING','-DSK_DISABLE_LEGACY_INIT_DECODERS','-DSK_DISABLE_LEGACY_IMAGE_READBUFFER','-DSK_DISABLE_LEGACY_PNG_WRITEBUFFER','-DSK_DISABLE_LEGACY_GL_MAKE_NATIVE_INTERFACE','-DSK_DISABLE_WEBGL_INTERFACE','-DSK_TYPEFACE_FACTORY_FREETYPE','-DSK_ENABLE_OPTIMIZE_SIZE','-DSKCMS_PORTABLE','-ffp-contract=off','-fstrict-aliasing','-ffunction-sections','-fdata-sections','-I',str(s),'-isystem',str(deps),'-isystem',str(deps/'freetype2')]
# A portable CPU-only profile for this initial qualification, not the WebKit GPU CMake target.
objects=['obj/'+p.replace('/','_')+'.o' for p in sources]
(build/'obj').mkdir(exist_ok=True)
lines=['ninja_required_version = 1.8','rule cxx',f'  command = {shlex.quote(str(w/"target-cxx"))} {shlex.join(flags)} -MMD -MF $out.d -c $in -o $out','  depfile = $out.d','  deps = gcc','  description = CXX $in','rule ar',f'  command = {shlex.quote(str(w.parent/"llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin/llvm-ar"))} rcs $out $in','  description = AR $out']
for src,obj in zip(sources,objects): lines.append(f'build {obj}: cxx {s/src}')
lines.append('build libSkiaCPU.a: ar '+' '.join(objects));lines.append('default libSkiaCPU.a')
(build/'build.ninja').write_text('\n'.join(lines)+'\n');(build/'sources.txt').write_text('\n'.join(sources)+'\n');(build/'flags.txt').write_text(shlex.join(flags)+'\n');print(len(sources),'native CPU candidate sources')
