#!/usr/bin/env python3
"""Verify exact measured current-profile native static and shared artifacts, not guest status."""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from replay import PINS, pinned, require, tree_identity

def main():
    O, R = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    S = R / "sysroot-strict-sdk"; L = R / "llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin"
    B = R / "full-wpe-assembly-work/shared-toolchain/runtime-pic-build"
    D = B.parent / "runtime-pic"; C = R / "clang-localized-runtime/libcxx"
    sys.path.insert(0, str(O / "tools/sdk/runtime"))
    import build_libcxxabi as abi
    import build_libcxxabi_shared as shared
    env = os.environ.copy(); tools = {"llvm-nm": L / "llvm-nm", "llvm-ar": L / "llvm-ar"}
    for name, digest in PINS["runtime_inputs"].items():
        pinned(R / name, digest)
    require(tree_identity(C / "include/c++/v1") == PINS["headers"]["localized_native"], "different localized header tree")
    rows = json.loads((B / "compile_commands.json").read_text())
    for name in ("cxa_guard.cpp", "cxa_thread_atexit.cpp"):
        for mode in ("static", "shared"):
            entries = [r for r in rows if f"cxxabi_{mode}_objects.dir" in r.get("output", "") and Path(r["file"]).name == name]
            require(len(entries) == 1, f"missing unique native {mode} {name} compile")
            flags = shlex.split(entries[0]["command"])
            require({"--target=x86_64-unknown-dunit", f"--sysroot={S}", "--no-default-config", "-nostdinc", "-D_GNU_SOURCE", "-DHAVE___CXA_THREAD_ATEXIT_IMPL"} <= set(flags), f"incorrect target/provider flags: {name}")
            require(not any(f.startswith("-D__linux__") for f in flags), "Linux target masquerade")
    guard, tls = (B / "libcxxabi/src/CMakeFiles/cxxabi_shared_objects.dir" / name for name in ("cxa_guard.cpp.o", "cxa_thread_atexit.cpp.o"))
    def syms(path):
        return [r.split()[:2] for r in subprocess.check_output([tools["llvm-nm"], "--extern-only", "--format=posix", path], env=env, text=True).splitlines() if len(r.split()) >= 2]
    def kinds(rows, symbol):
        return [kind for name, kind in rows if name == symbol]
    g, t = syms(guard), syms(tls)
    require(kinds(g, "gettid") == ["U"] and not kinds(g, "syscall"), "guard uses raw syscall rather than native identity")
    require(kinds(t, "__cxa_thread_atexit") == ["T"] and kinds(t, "__cxa_thread_atexit_impl") == ["U"], "missing native TLS destructor forwarding")
    dynamic = shared.dynamic_symbols(D / "lib/libc++abi.so.1", env)
    require(all(shared.strong_dynamic_function(dynamic, name, defined=defined) for name, defined in (("gettid", False), ("__cxa_thread_atexit", True), ("__cxa_thread_atexit_impl", False))), "incorrect final shared ABI symbols")
    for name, needed in {"libunwind.so.1": ["libc.so"], "libc++abi.so.1": ["libunwind.so.1", "libc.so"], "libc++.so.1": ["libc++abi.so.1", "libunwind.so.1", "libc.so"]}.items():
        shared.verify_image(D / "lib" / name, name, needed, env)
    abi.verify_guard_archive(tools, C / "lib/libc++abi.a", env)
    abi.verify_tls_archive(tools["llvm-nm"], C / "lib/libc++abi.a", True, env)
    print("[CURRENT-WPE-RUNTIME] exact measured output hashes, native headers, strong guard/TLS symbols and ELF hardening verified")

if __name__ == "__main__":
    main()
