#!/usr/bin/env python3
"""Extend a selected native WPE prefix with the verified Dunit-PB Tasn1 package.

This copies selected native artifacts into a fresh root, checks exact Tasn1
receipt identities, and does not change the historical staging or PIC proof.
It is an assembly operation, not a full configure, shared-link or runtime test.
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

# Dunit-PB c8207c891b4e039bc8849467130d8c493c7b2cd3,
# libtasn1/proofs/x86_64.json. The 2026-12-31 clean build on updated musl
# reproduced all five staged files. Never accept a host archive or arbitrary
# substitute merely because its .pc file names the expected version.
TASN1_FILES = {
    "include/libtasn1.h": (18034, "bc559605c9937a397057cbdac3c8237b46fab0d75bb0b73d09e4cd28917bceab"),
    "lib/libtasn1.a": (138962, "930e363bd47050f96a8e6091380c44c9d8be0ff5a3447c5975713b46a317855f"),
    "lib/pkgconfig/libtasn1.pc": (1032, "9c64fa7b9674caac0a401b3186641a7809a88e820f4e0f847315d42148d53367"),
    "share/licenses/libtasn1/AUTHORS": (456, "34384e8860c713e31e9339a5d4eb0727a9a93d2a5bb74b36053d9a66920bff9e"),
    "share/licenses/libtasn1/COPYING.LESSERv2": (26419, "20e50fe7aae3e56378ebf0417d9de904f55a0e61e4df315333e632a4d3555d95"),
}
RECEIPT = "c8207c891b4e039bc8849467130d8c493c7b2cd3:libtasn1/proofs/x86_64.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def contained(path, root):
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root):
        raise ValueError(f"input outside selected resume root: {path}")
    return resolved


def inventory(system, root):
    """Existing assembly uses per-file links to selected native artifacts."""
    if system.is_symlink() or not contained(system, root).is_dir():
        raise ValueError(f"not a regular system directory: {system}")
    files = {}
    for path in sorted(system.rglob("*")):
        if path.is_symlink() and not path.exists():
            raise ValueError(f"dangling stage link: {path}")
        if path.is_dir():
            if path.is_symlink():
                raise ValueError(f"directory symlink is not a selected artifact: {path}")
            continue
        real = contained(path, root)
        if not real.is_file():
            raise ValueError(f"not a regular staged file: {path}")
        files[path.relative_to(system).as_posix()] = real
    return files


def add_tasn1(root, base, package, output):
    root = root.resolve(strict=True)
    base, package = contained(base, root), contained(package, root)
    output = output.absolute()
    parent = contained(output.parent, root)
    output = parent / output.name
    if output.exists() or output.is_symlink():
        raise ValueError("choose a fresh output directory; no existing stage overwritten")
    if output.is_relative_to(base) or output.is_relative_to(package):
        raise ValueError("output must be separate from input stages")
    base_files = inventory(base / "system", root)
    package_files = inventory(package / "system", root)
    if not base_files:
        raise ValueError("selected base prefix has no artifacts")
    if any("tasn1" in name.lower() for name in base_files):
        raise ValueError("base already contains Tasn1; no implicit replacement")
    if package_files.keys() != TASN1_FILES.keys():
        raise ValueError("Tasn1 package does not match the five receipt paths")
    artifacts = {}
    for name, (size, sha) in TASN1_FILES.items():
        path = package_files[name]
        if (path.stat().st_size, digest(path)) != (size, sha):
            raise ValueError(f"Tasn1 receipt mismatch: {name}")
        artifacts[name] = {"bytes": size, "sha256": sha}
    # Copy, rather than forwarding symlinks out of the compiler's root. Every
    # source is still restricted to the explicitly selected resume root.
    with tempfile.TemporaryDirectory(prefix=".tasn1-extension-", dir=parent) as tmp:
        temporary = Path(tmp) / "stage"
        system = temporary / "system"
        system.mkdir(parents=True)
        base_manifest = hashlib.sha256()
        for name, source in base_files.items():
            destination = system / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            sha = digest(destination)
            base_manifest.update(f"{name}\t{destination.stat().st_size}\t{sha}\n".encode())
        for name, source in package_files.items():
            destination = system / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            if (destination.stat().st_size, digest(destination)) != TASN1_FILES[name]:
                raise ValueError(f"Tasn1 copy mismatch: {name}")
        receipt = {
            "scope": "qualified Tasn1 assembly only; no full WPE configure or runtime claim",
            "base": str(base.relative_to(root)),
            "base_file_count": len(base_files),
            "base_inventory_sha256": base_manifest.hexdigest(),
            "tasn1_receipt": RECEIPT,
            "tasn1_artifacts": artifacts,
        }
        (temporary / "tasn1-extension.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        if output.exists() or output.is_symlink():
            raise ValueError("output appeared during assembly; refusing replacement")
        temporary.rename(output)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="selected native resume root")
    parser.add_argument("base", type=Path, help="existing selected native prefix (system/)")
    parser.add_argument("package", type=Path, help="qualified Dunit-PB Tasn1 stage (system/)")
    parser.add_argument("output", type=Path, help="new prefix; must not exist")
    args = parser.parse_args()
    try:
        result = add_tasn1(args.root, args.base, args.package, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Tasn1 assembly: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
