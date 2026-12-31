#!/usr/bin/env python3
"""Build the exact current Dunit localized runtime in a fresh, isolated resume root."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "proof.json").read_text())

def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def pinned(path, digest):
    require(sha(path) == digest, f"identity changed: {path}")

def tree_identity(root):
    paths = sorted((p for p in root.rglob("*") if p.is_file()), key=lambda p: p.relative_to(root).as_posix())
    result = hashlib.sha256()
    for path in paths:
        result.update(path.relative_to(root).as_posix().encode() + b"\0")
        result.update(bytes.fromhex(sha(path)))
    return {"files": len(paths), "sha256": result.hexdigest()}

def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)

def text(*args):
    return subprocess.check_output(args, text=True).strip()

def checked_inputs(osrepo, pb, sysroot, llvm, source):
    require(text("git", "-C", osrepo, "rev-parse", "HEAD") == PINS["dunit_os"], "different OS source")
    require(text("git", "-C", osrepo / "toolchains/dunit-musl", "rev-parse", "HEAD") == PINS["dunit_musl"], "different musl submodule")
    run("git", "-C", osrepo, "diff", "--exit-code", "HEAD", "--", "tools/sdk/runtime", "abi/include")
    run("git", "-C", osrepo / "toolchains/dunit-musl", "diff", "--exit-code", "HEAD", "--", "src/linux/gettid.c", "src/dunit/cxa_thread_atexit.c")
    run("git", "-C", osrepo / "toolchains/dunit-musl", "diff", "--exit-code", "cd16d84424a4ee360659853b979c895868b6ecfe.." + PINS["dunit_musl"], "--", "src/linux/gettid.c", "src/dunit/cxa_thread_atexit.c")
    for name, digest in PINS["sysroot"].items():
        pinned(sysroot / name, digest)
    require((sysroot / "lib/libc.so").read_bytes() == (sysroot / "lib/ld-musl-x86_64.so.1").read_bytes(), "unmatched native libc/loader")
    for header in sorted((osrepo / "abi/include").rglob("*.h")):
        require(header.read_bytes() == (sysroot / "include" / header.relative_to(osrepo / "abi/include")).read_bytes(), f"outdated native header: {header}")
    require(tree_identity(sysroot / "include") == PINS["headers"]["stock_native"], "different full native header tree")
    for name, digest in PINS["host_tools"].items():
        pinned(llvm / name, digest)
    resource = Path(text(llvm / "clang", "--no-default-config", "-print-resource-dir")) / "include"
    require(tree_identity(resource) == PINS["headers"]["clang_resource"], "different compiler resource headers")
    require("clang version 23.1.5" in text(llvm / "clang", "--version"), "wrong Clang")
    require("LLD 23.1.5" in text(llvm / "ld.lld", "--version"), "wrong LLD")
    require(text("cmake", "--version").splitlines()[0] == "cmake version 3.31.6", "wrong CMake")
    require(text("ninja", "--version") == "1.12.1", "wrong Ninja")
    pinned(source, PINS["llvm_source_sha256"])
    locale = pb / "libcxx-localization-candidate/patches/libcxx-dunit-locale.patch"
    pinned(locale, PINS["locale_patch_sha256"])
    for name, digest in PINS["historical_producer"].items():
        pinned(HERE.parent / name, digest)
    sys.path.insert(0, str(osrepo / "tools/sdk/runtime"))
    import build_libcxxabi as abi
    import build_libcxxabi_shared as shared
    env = os.environ.copy()
    for name in ("gettid", "__cxa_thread_atexit_impl"):
        require(abi.strong_archive_function(llvm / "llvm-nm", sysroot / "lib/libc.a", name, env), f"missing strong native {name}")
        require(shared.strong_dynamic_function(shared.dynamic_symbols(sysroot / "lib/libc.so", env), name, defined=True), f"missing strong dynamic native {name}")
    return locale

def replace_once(content, old, new):
    require(content.count(old) == 1, f"unexpected historical producer text: {old}")
    return content.replace(old, new, 1)

def build(osrepo, pb, sysroot, llvm, source, root, locale):
    require(not root.exists(), "resume root must be new")
    require(not any(c.isspace() or c in "\"';" for p in (osrepo, pb, sysroot, llvm, source, root) for c in str(p)), "paths must not contain spaces or quotes")
    root.mkdir(parents=True)
    logs = root / "logs"; logs.mkdir()
    # Copy only the native sysroot, never the older unmatched static candidate.
    stock = root / "sysroot-strict-sdk"; shutil.copytree(sysroot, stock, symlinks=True)
    llvmroot = root / "llvm-host/llvm"; llvmroot.mkdir(parents=True)
    (llvmroot / "LLVM-23.1.5-Linux-X64").symlink_to(llvm.parent, target_is_directory=True)
    # The validated host tools are already supplied. No download or host target library fallback.
    (root / "env.sh").write_text("export PYTHONDONTWRITEBYTECODE=1\n")
    package = root / "runtime/packages/builtins"; package.parent.mkdir(parents=True)
    run(sys.executable, osrepo / "tools/sdk/runtime/build_compiler_rt.py", "--source-archive", source, "--sysroot", stock, "--llvm-bin", llvm, "--output", package, "--jobs", "3")
    pinned(package / "libclang_rt.builtins-x86_64.a", PINS["builtins_sha256"])
    import build_libcxx as libcxx
    import build_libcxxabi as abi
    source_parent = root / "clang-locale-work"; source_parent.mkdir(); tree = source_parent / "tree"
    libcxx.extract_source(source, source_parent).rename(tree)
    with locale.open("rb") as patch:
        run("patch", "--batch", "--forward", "--fuzz=0", "-d", tree, "-p1", stdin=patch)
    pinned(tree / abi.GUARD_HEADER, PINS["source_adapters"]["before"][abi.GUARD_HEADER])
    pinned(tree / abi.TLS_SOURCE, PINS["source_adapters"]["before"][abi.TLS_SOURCE])
    abi.enable_native_guard(tree)
    abi.enable_native_tls_wrapper(tree)
    for name, digest in PINS["source_adapters"]["after"].items():
        pinned(tree / name, digest)
    target = root / "full-wpe-assembly-work/shared-toolchain"
    target.mkdir(parents=True)
    for name in ("driver.py", "target-cc", "target-cxx", "target-shared.cmake", "configure-runtime-pic.sh", "build-runtime-pic.py"):
        shutil.copy2(HERE.parent / name, target / name, follow_symlinks=False)
    shutil.copytree(HERE.parent / "cmake", target / "cmake")
    # Keep historical producer and its evidence untouched. The private copy has explicit current features.
    configure = target / "configure-runtime-pic.sh"
    content = replace_once(configure.read_text(), "-DLIBCXXABI_HAS_CXA_THREAD_ATEXIT_IMPL=OFF", "-DLIBCXXABI_HAS_CXA_THREAD_ATEXIT_IMPL=ON")
    for name in ("LIBCXX", "LIBCXXABI", "LIBUNWIND"):
        content = replace_once(content, f"-D{name}_ENABLE_STATIC=OFF", f"-D{name}_ENABLE_STATIC=ON")
    configure.write_text(content)
    pic = target / "build-runtime-pic.py"
    pic.write_text(replace_once(pic.read_text(), "assert old.read_bytes()==new.read_bytes(), 'libc++ header ABI configuration differs'", "assert hashlib.sha256(new.read_bytes()).hexdigest()=='621d3383effe61fe2df7b40f4394e660c581b09765697d2f7a7014a7e91b69e7', 'libc++ header ABI configuration differs from prior proof'"))
    for name, digest in PINS["adapted_producer"].items():
        pinned(target / name, digest)
    include = root / "webkit-native-work/native-abi-include"
    shutil.copytree(osrepo / "abi/include", include)
    builddir = target / "runtime-pic-build"; output = target / "runtime-pic"
    run("bash", configure, root, builddir)
    run(sys.executable, pic, root, builddir, output)
    localized = root / "clang-localized-runtime/libcxx"
    (localized / "include/c++").mkdir(parents=True)
    shutil.copytree(builddir / "include/c++/v1", localized / "include/c++/v1")
    run("cmake", "--build", builddir, "--target", "unwind_static", "cxxabi_static", "cxx_static", "--parallel", "3")
    (localized / "lib").mkdir()
    for name in ("libunwind.a", "libc++abi.a", "libc++.a"):
        shutil.copyfile(builddir / "lib" / name, localized / "lib" / name)
    run(sys.executable, HERE / "verify.py", osrepo, root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dunit_os", "dunit_pb", "stock_sysroot", "llvm_bin", "source_archive", "resume_root"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--check-only", action="store_true", help="verify all inputs without creating the resume root")
    args = parser.parse_args()
    osrepo, pb, stock, llvm, source = (getattr(args, name).resolve(strict=True) for name in ("dunit_os", "dunit_pb", "stock_sysroot", "llvm_bin", "source_archive"))
    locale = checked_inputs(osrepo, pb, stock, llvm, source)
    if args.check_only:
        print("[CURRENT-WPE-RUNTIME] pinned source, tools, stock native libc/loader, all headers, and historical producer inputs verified")
    else:
        build(osrepo, pb, stock, llvm, source, args.resume_root.resolve(), locale)

if __name__ == "__main__":
    main()
