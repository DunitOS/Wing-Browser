#!/usr/bin/env python3
"""Replay the exact real Skia native object / threaded witness link.
Requires the genuine configured native WPE graph and corrected SkFeatures.h.
This only builds and validates guest files; QEMU is a separate gate.
"""
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_exact(source, destination, expected, executable=False):
    require(source.is_file() and not source.is_symlink() and sha(source) == expected,
            f'actual pinned source differs: {source}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    require(sha(destination) == expected, f'copy digest differs: {destination}')
    if executable:
        destination.chmod(0o755)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('resume', type=Path)
    parser.add_argument('build', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    resume = args.resume.resolve(strict=True)
    sdk = resume / 'sdk'
    build = args.build.resolve(strict=True)
    out = args.output.resolve()
    require(build.is_relative_to(sdk) and out.is_relative_to(sdk) and not out.exists(),
            'select genuine native build and fresh output inside SDK')
    tc = sdk / 'full-wpe-assembly-work/shared-toolchain'
    prefix = sdk / 'full-wpe-assembly-work/prefix-modern-candidate-tasn1'
    runtime = tc / 'runtime-pic'
    source = sdk / 'webkit-native-work/source-candidate/Source/ThirdParty/skia'
    header = source / 'include/private/SkFeatures.h'
    require(sha(header) == '0ae53d869416593407db5b321ecbdae1db21d61caf2985fce0fb8e2f4c75ef84',
            'corrected actual SkFeatures header differs')
    obj = build / 'Source/ThirdParty/skia/CMakeFiles/Skia.dir/src/core/SkSemaphore.cpp.o'
    obj_sha = '2d58f095fe8ce4b2f80ac6bcc101da94a5055a0071860b182870f8d547a98330'
    require(sha(obj) == obj_sha, 'actual native SkSemaphore object differs; do not claim old fixture')
    commands = json.loads((build / 'compile_commands.json').read_text())
    rows = [r for r in commands if Path(r['file']).resolve() == source / 'src/core/SkSemaphore.cpp']
    require(len(rows) == 1, 'select one genuine current SkSemaphore compile command')
    row = rows[0]
    command = shlex.split(row['command'])
    require(Path(command[0]).resolve() == (tc / 'target-cxx').resolve() and '-c' in command,
            'actual SkSemaphore compiler identity differs')
    index = [i for i, x in enumerate(command) if x == row['file']]
    require(len(index) == 1, 'actual source operand not unique')
    own = Path(__file__).parent
    out.mkdir()
    copy_exact(own / 'skia-native-semaphore-witness.cpp', out / 'witness.cpp',
               'ba51f60eaee845c93fe102b83ce14ac74c0ab7d0b258a46e6715bbaca133331a')
    copy_exact(obj, out / 'SkSemaphore.cpp.o', obj_sha)
    command[index[0]] = str(out / 'witness.cpp')
    for flag, name in (('-o', 'witness.o'), ('-MT', 'witness.o'), ('-MF', 'witness.d')):
        if flag in command:
            command[command.index(flag)+1] = str(out / name)
    env = dict(os.environ)
    env.update(DUNIT_WPE_PREFIX=str(prefix), DUNIT_WPE_BUILD_ROOT=str(out),
               DUNIT_SHARED_RUNTIME=str(runtime), PKG_CONFIG_SYSROOT_DIR=str(prefix),
               PKG_CONFIG_LIBDIR=str(prefix/'system/lib/pkgconfig'), PKG_CONFIG_PATH='')
    for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','LIBRARY_PATH',
                'CFLAGS','CXXFLAGS','LDFLAGS','CMAKE_PREFIX_PATH'):
        env.pop(key, None)
    (out/'witness-compile-command.txt').write_text(shlex.join(command)+'\n')
    subprocess.run(command, cwd=row['directory'], env=env, check=True)
    elf = out/'skia-semaphore-witness'
    require(sha(out/'witness.o') == 'b6d7ae9768014e96123de5dbb71484c0e197bcf263d93d921b7f8ab6c838d5ab',
            'actual witness object differs; new candidate needs its own receipt')
    subprocess.run([str(tc/'target-cxx'), '-pthread', str(out/'witness.o'), str(out/'SkSemaphore.cpp.o'),
                    '-o', str(elf)], env=env, check=True)
    elf_sha = '4afb43405cc6541db91c935d15377e0e2d1ac249868d557d1b9fb0cf33ddf261'
    require(sha(elf) == elf_sha, 'actual witness ELF differs; new candidate needs own receipt')
    overlay = out/'overlay'
    copy_exact(elf, overlay/'app/skia-semaphore-witness', elf_sha, executable=True)
    libs = {'libc.so':'bfdebe880cbda8b236e682292ee58cb67a23a4846770dea78d2459f13ddfc216',
            'ld-musl-x86_64.so.1':'bfdebe880cbda8b236e682292ee58cb67a23a4846770dea78d2459f13ddfc216',
            'libc++.so.1':'e4b43fb3b56105e20c1eba3c04c6766b524eaeaa25a3ba03835f179f33bb7b5a',
            'libc++abi.so.1':'a4dd7c8cce47a73f96bfb0edb740f39da62382c43275eb38e4b391084bb6955b',
            'libunwind.so.1':'aae9ea3540f0cc445297e66fc3ceb35334b6247075f6e886afebc36db484fc03'}
    for name,digest in libs.items():
        lib = sdk/'sysroot-strict-sdk/lib'/name if name in ('libc.so','ld-musl-x86_64.so.1') else runtime/'lib'/name
        copy_exact(lib, overlay/'system/lib'/name, digest, executable=True)
    copy_exact(own/'skia-native-semaphore-markers.json', out/'markers.json',
               'effc048a07a55411aa52816e0269cbe6312148defd8ab2be8f8d3395f73c4a44')
    files = sorted(x for x in overlay.rglob('*') if x.is_file())
    subprocess.run([sys.executable,str(resume.parent/'dunit-os/tools/check_userspace_elf.py'),
                    '--allow-dynamic', *map(str,files)], check=True)
    print('PASS exact native witness ELF + six frozen guest file identities; guest QEMU still separate')


if __name__ == '__main__':
    main()
