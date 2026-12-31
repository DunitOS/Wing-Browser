#!/usr/bin/env python3
"""Dunit native isolated compiler/linker wrapper: direct LLVM ld.lld for links."""
from pathlib import Path
import os, shlex, subprocess, sys, tempfile

H=Path(__file__).resolve().parent
R=H.parent.parent
W=R/'webkit-native-work'
L=R/'llvm-host/llvm/LLVM-23.1.5-Linux-X64'
S=R/'sysroot-strict-sdk'
C=R/'clang-localized-runtime/libcxx'
B=R/'runtime/packages/builtins/libclang_rt.builtins-x86_64.a'
P=Path(os.environ.get('DUNIT_WPE_PREFIX',str(H.parent/'prefix-v2'))).resolve()
DR=Path(os.environ.get('DUNIT_SHARED_RUNTIME',str(H/'runtime-pic'))).resolve()
BUILD=Path(os.environ.get('DUNIT_WPE_BUILD_ROOT',str(H.parent))).resolve()
CXX=Path(sys.argv[0]).name=='target-cxx'
CC=L/'bin'/('clang++' if CXX else 'clang')
for name in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','LIBRARY_PATH'):
    os.environ.pop(name,None)
def fail(message):
    raise SystemExit('dunit-native: '+message)
def within(p,root):
    return p==root or p.is_relative_to(root)
for p in (P,DR,BUILD):
    if not within(p,R): fail(f'input root outside Dunit source/build: {p}')
base=['--target=x86_64-unknown-dunit','--no-default-config',f'--sysroot={S}','-nostdinc','-D__DUNIT__=1','-D_GNU_SOURCE','-fno-stack-protector','-fasynchronous-unwind-tables']
if CXX: base += ['-nostdinc++','-isystem',str(C/'include/c++/v1')]
base += ['-I',str(W/'native-abi-include'),'-isystem',str(S/'include'),'-isystem',str(L/'lib/clang/23/include')]

# Response arguments originate only in this native build. No compiler response
# file is interpreted as shell code.
def expand(args,depth=0):
    if depth>8: fail('response nesting too deep')
    out=[]
    for arg in args:
        if arg.startswith('@'):
            p=Path(arg[1:]).resolve(strict=True)
            if not within(p,BUILD): fail(f'response file outside native build: {p}')
            out.extend(expand(shlex.split(p.read_text()),depth+1))
        else: out.append(arg)
    return out
args=expand(sys.argv[1:])
# Strip the duplicate exact target/sysroot options from CMake; no foreign target.
clean=[]; i=0
while i<len(args):
    a=args[i]; i+=1
    if a in ('-target','--target','--sysroot','-isysroot'):
        if i>=len(args): fail(f'missing value for {a}')
        value=args[i]; i+=1
        if a in ('-target','--target') and value=='x86_64-unknown-dunit': continue
        if a in ('--sysroot','-isysroot') and Path(value).resolve()==S: continue
        fail(f'foreign target/sysroot: {value}')
    if a.startswith('--target='):
        if a=='--target=x86_64-unknown-dunit': continue
        fail(f'foreign target: {a}')
    if a.startswith('--sysroot='):
        if Path(a.split('=',1)[1]).resolve()==S: continue
        fail(f'foreign sysroot: {a}')
    if a in ('-fno-pic','-fno-PIC','-fno-pie','-fno-PIE'): fail(f'non-PIC compile flag in shared profile: {a}')
    clean.append(a)
args=clean
pic='-fPIE' if any(a in ('-fPIE','-fpie') for a in args) else '-fPIC'
compile_only=any(a in ('-c','-S','-E','-M','-MM','-fsyntax-only') for a in args)
query=any(a=='--version' or a.startswith(('-print-','--print-')) for a in args) or args==['-v']
if compile_only or query:
    os.execv(CC,[str(CC),*base,*args,pic])
shared='-shared' in args
static='-static' in args
if shared and static: fail('conflicting static/shared')
if '-no-pie' in args and not static: fail('non-PIE dynamic executable unsupported')
dry='-###' in args
if not shared and not static: pic='-fPIE'
# The only permissible DSO/PIE input roots are the selected stage, SDK,
# actual shared runtime, compiler-rt and this explicitly selected build.
roots=[S,DR,P,BUILD,B.parent]
if static: roots += [C,W/'atomic',W/'staged',W/'webkit-deps']
stage_lib=P/'system/lib'
stage_map={}
if stage_lib.is_dir():
    for item in stage_lib.iterdir():
        if item.is_file() and (item.suffix=='.a' or '.so' in item.name):
            actual=item.resolve()
            if within(actual,R): stage_map[actual]=item
def native_path(arg,*,directory=False):
    original=Path(os.path.abspath(arg)); actual=original.resolve()
    # The stage explicitly selects a set of native archives (often symlinks).
    # No unspecified fallback root is searched.
    if not directory and actual in stage_map:
        original=stage_map[actual]
    elif not any(within(actual,root) for root in roots):
        fail(f'undeclared native link input: {arg}')
    if not within(actual,R): fail(f'link input resolves outside Dunit: {arg}')
    if not static and original.name in ('libc++.a','libc++abi.a','libunwind.a','libc.a'):
        fail(f'static runtime not permitted in a DSO/PIE: {arg}')
    return str(original)
# Linker arguments are passed to actual LLVM ld.lld, not to the host GCC
# driver. CMake's normal options are unwrapped, and source-only link commands
# compile with the genuine native clang frontend into a temporary object.
link_args=[]; compile_args=[]; sources=[]; output=None; i=0
while i<len(args):
    a=args[i]; i+=1
    if a in ('-shared','-static','-pie','-no-pie','-v','-###','-fPIC','-fpic','-fPIE','-fpie','-pthread','-rdynamic'):
        if a=='-rdynamic': link_args.append('--export-dynamic')
        if a=='-pthread': compile_args.append(a)
        continue
    if a in ('-o','-L','-l','-Xlinker'):
        if i>=len(args): fail(f'missing value for {a}')
        b=args[i]; i+=1
        if a=='-o': output=b
        elif a=='-Xlinker': link_args.append(b)
        else: link_args.append(a+b)
        continue
    if a.startswith('-Wl,'): link_args.extend(a[4:].split(',')); continue
    if a.startswith(('-L','-l')): link_args.append(a); continue
    # WebKit's CMake passes global frontend flags to both compile and link
    # steps. Preserve their actual values when a source is compiled here; an
    # object-only ld.lld link has no frontend to receive these arguments.
    if a in ('-mllvm','-Xassembler','-Xpreprocessor'):
        if i>=len(args): fail(f'missing compiler argument for {a}')
        compile_args.extend((a,args[i])); i+=1; continue
    if a in ('-pipe','-Qunused-arguments','-no-canonical-prefixes'):
        compile_args.append(a); continue
    if a.startswith(('-fuse-ld=','-stdlib=')) or a in ('-nostdlib','-nodefaultlibs','-nostartfiles','-static-libgcc','-static-libstdc++'):
        if a not in ('-fuse-ld=lld','-stdlib=libc++','-nostdlib'): fail(f'unsupported runtime/driver option: {a}')
        continue
    if a in ('-I','-isystem','-iquote','-include','-imacros','-D','-U','-x','-Xclang','-B'):
        if i>=len(args): fail(f'missing compiler argument for {a}')
        b=args[i]; i+=1
        if a=='-B': fail('external compiler search root denied')
        compile_args.extend((a,b)); continue
    if a.startswith('-'):
        if a in ('-s','-r','--strip-debug','--strip-all'):
            if a=='-r': fail('relocatable link requires an explicit native build rule')
            link_args.append(a)
        elif a.startswith(('-f','-m','-O','-g','-D','-U','-I','-W','-std=','--std=','-isystem','-include')):
            compile_args.append(a)
        else:
            fail(f'unsupported driver link option: {a}')
        continue
    if Path(a).suffix in ('.c','.cc','.cpp','.cxx','.C','.s','.S'):
        sources.append((len(link_args),a)); link_args.append(None)
    elif a.endswith(('.o','.a','.so','.obj')) or '.so.' in Path(a).name:
        link_args.append(native_path(a))
    else: fail(f'unsupported direct link input: {a}')
if output is None: output='a.out'
# Flattened linker arguments are audited for embedded search paths, missing
# native -l entries and forbidden weakening of DSO requirements.
extra_dirs=[]; cooked=[]; i=0
while i<len(link_args):
    a=link_args[i]; i+=1
    if a is None: cooked.append(None); continue
    if a in ('-rpath','--rpath','-R','--dynamic-linker','-dynamic-linker','--allow-shlib-undefined','--allow-undefined','--unresolved-symbols=ignore-all','-znotext','--noinhibit-exec','--warn-unresolved-symbols','--allow-multiple-definition','--sysroot') or a.startswith(('-rpath=','--rpath=','-R/','--dynamic-linker=','--unresolved-symbols=','--sysroot=')):
        fail(f'unsupported host path or weaker link requirement: {a}')
    if a=='-z':
        if i>=len(link_args): fail('missing -z value')
        b=link_args[i]; i+=1
        if b in ('notext','lazy','norelro','execstack','undefs','muldefs'): fail(f'weakened link requirement: -z {b}')
        cooked.extend((a,b)); continue
    if a in ('-L','--library-path'):
        if i>=len(link_args): fail('missing library search path')
        b=native_path(link_args[i],directory=True); i+=1; extra_dirs.append(b); continue
    if a.startswith('-L'):
        extra_dirs.append(native_path(a[2:],directory=True)); continue
    if a.startswith('--library-path='):
        extra_dirs.append(native_path(a.split('=',1)[1],directory=True)); continue
    if a in ('-rpath-link','--rpath-link'):
        if i>=len(link_args): fail('missing rpath-link')
        cooked.extend((a,native_path(link_args[i],directory=True))); i+=1; continue
    if a.startswith(('-rpath-link=','--rpath-link=')):
        k,b=a.split('=',1); cooked.append(k+'='+native_path(b,directory=True)); continue
    if a in ('-l','--library'):
        if i>=len(link_args): fail('missing library name')
        cooked.append('-l'+link_args[i]); i+=1; continue
    if a.startswith('--library='): cooked.append('-l'+a.split('=',1)[1]); continue
    cooked.append(a)
# Link sources are replaced sequentially, since auditing can move their slots.
search=[str(S/'lib'),str(DR/'lib'),str(stage_lib),*extra_dirs]
if static: search += [str(W/'atomic'),str(W/'staged/system/lib'),str(W/'webkit-deps/system/lib')]
runtime=[]
if CXX:
    if static: runtime=[str(C/'lib'/name) for name in ('libc++.a','libc++abi.a','libunwind.a')]
    else:
        for name in ('libc++.so.1','libc++abi.so.1','libunwind.so.1'):
            path=DR/'lib'/name
            if not path.is_file(): fail(f'missing native shared C++ runtime: {path}')
            runtime.append(native_path(str(path)))
aliases={'c++':'libc++.so.1','c++abi':'libc++abi.so.1','unwind':'libunwind.so.1'}
for idx,a in enumerate(cooked):
    if a is None or not a.startswith('-l'): continue
    name=a[2:]
    if not static and name in aliases:
        p=DR/'lib'/aliases[name]
        if not p.is_file(): fail(f'missing native shared C++ runtime: {p}')
        cooked[idx]=native_path(str(p)); continue
    names=[name[1:]] if name.startswith(':') else [f'lib{name}.{ext}' for ext in (('a',) if static else ('so','a'))]
    found=next((Path(d)/n for d in search for n in names if (Path(d)/n).is_file()),None)
    if found is None: fail(f'missing native target library: {a}')
    # libc.so lacks SONAME: keep exact named link through selected SDK so no
    # absolute build path is written into DT_NEEDED.
    if found.resolve()==(S/'lib/libc.so').resolve(): cooked[idx]='-l:libc.so'
    else: cooked[idx]=native_path(str(found))
lld=[str(L/'bin/ld.lld'),'-m','elf_x86_64',f'--sysroot={S}','--fatal-warnings','--no-undefined','-z','separate-loadable-segments','-z','noexecstack','-z','relro','-z','now','--eh-frame-hdr']
for d in search: lld+=['-L',d]
if shared: lld+=['-shared','--no-allow-shlib-undefined']; start=['crti.o']; libc='-l:libc.so'
elif static: lld+=['-static']; start=['crt1.o','crti.o']; libc=str(S/'lib/libc.a')
else: lld+=['-pie','--dynamic-linker','/system/lib/ld-musl-x86_64.so.1','--no-allow-shlib-undefined']; start=['Scrt1.o','crti.o']; libc='-l:libc.so'
def run(command):
    if dry or '-v' in args: print(shlex.join(map(str,command)),file=sys.stderr)
    if not dry: subprocess.run(command,check=True)
try:
    with tempfile.TemporaryDirectory(prefix='dunit-link-') as tmp:
        positions=[i for i,a in enumerate(cooked) if a is None]
        assert len(positions)==len(sources)
        for n,(pos,(_,source)) in enumerate(zip(positions,sources)):
            obj=str(Path(tmp)/f'source-{n}.o')
            run([str(CC),*base,*compile_args,pic,'-c',source,'-o',obj])
            cooked[pos]=obj
        run([*lld,'-o',output,*(str(S/'lib'/s) for s in start),*cooked,'--start-group',*runtime,libc,str(B),'--end-group',str(S/'lib/crtn.o')])
except subprocess.CalledProcessError as e:
    raise SystemExit(e.returncode)
