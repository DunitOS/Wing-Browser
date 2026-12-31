#!/usr/bin/env python3
"""Compile prior upstream objects from exact current source; negative metadata only."""
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
from replay import PINS, pinned, require

def main():
    O, R = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    T = R / "clang-locale-work/tree"; B = R / "full-wpe-assembly-work/shared-toolchain/runtime-pic-build"
    L = R / "llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin"
    N = R / "prior-object-check"; require(not N.exists(), "negative output already exists"); N.mkdir()
    sys.path.insert(0, str(O / "tools/sdk/runtime"))
    import build_libcxxabi as abi
    rows = json.loads((B / "compile_commands.json").read_text())
    for key, name, changed in (("cxa_guard", "cxa_guard.cpp", abi.GUARD_HEADER), ("cxa_thread_atexit", "cxa_thread_atexit.cpp", abi.TLS_SOURCE)):
        folder = N / key; folder.mkdir()
        original = T / changed
        pinned(original, PINS["source_adapters"]["after"][changed])
        data = original.read_bytes()
        if key == "cxa_guard":
            require(data.count(abi.GUARD_DUNIT) == 1, "unexpected guard adaptation")
            data = data.replace(abi.GUARD_DUNIT, abi.GUARD_UPSTREAM, 1)
            restored = folder / "cxa_guard_impl.h"; restored.write_bytes(data)
            source = folder / name; source.write_bytes((original.parent / name).read_bytes())
        else:
            needle = (abi.TLS_GUARD + " || defined(HAVE___CXA_THREAD_ATEXIT_IMPL)").encode()
            require(data.count(needle) == 1, "unexpected TLS adaptation")
            data = data.replace(needle, abi.TLS_GUARD.encode(), 1)
            source = folder / name; source.write_bytes(data); restored = source
        pinned(restored, PINS["source_adapters"]["before"][changed])
        entries = [r for r in rows if "cxxabi_shared_objects.dir" in r.get("output", "") and Path(r["file"]).name == name]
        require(len(entries) == 1, f"missing exact positive compile: {name}")
        row = entries[0]; args = shlex.split(row["command"]); input_path = str(Path(row["file"]).resolve()); require(args.count(input_path) == 1, "unexpected compile source")
        args[args.index(input_path)] = str(source)
        output = folder / (name + ".o"); args[args.index("-o") + 1] = str(output)
        args.extend(["-I", str(original.parent)])
        if key == "cxa_thread_atexit":
            require(args.count("-DHAVE___CXA_THREAD_ATEXIT_IMPL") == 1, "missing actual positive native TLS option")
            args.remove("-DHAVE___CXA_THREAD_ATEXIT_IMPL")
        subprocess.run(args, cwd=row["directory"], check=True)
        pinned(output, PINS["negative_compile_only"][key]["actual_upstream_sha256"])
        symbols = subprocess.check_output([L / "llvm-nm", "--extern-only", "--format=posix", output], text=True)
        rows_ = [r.split()[:2] for r in symbols.splitlines() if len(r.split()) >= 2]
        names = {name: kind for name, kind in rows_}
        if key == "cxa_guard":
            require(names.get("syscall") == "U" and "gettid" not in names, "historical raw syscall negative did not reproduce")
        else:
            require("__cxa_thread_atexit" not in names and "__cxa_thread_atexit_impl" not in names, "historical TLS negative did not reproduce")
        (folder / "symbols.txt").write_text(symbols)
        print(f"[PRIOR-WPE-RUNTIME] {name}: exact prior object reproduced; compile-only negative")

if __name__ == "__main__":
    main()
