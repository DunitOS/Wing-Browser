#!/usr/bin/env python3
"""Exercise the TASN1 extension against real staged artifacts, never fake libraries."""

import argparse
import importlib.util
from pathlib import Path
import shutil
import tempfile

spec = importlib.util.spec_from_file_location("tasn1_extension", Path(__file__).with_name("add-qualified-tasn1.py"))
extension = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extension)


def refused(action, output, message):
    try:
        action()
    except (OSError, ValueError) as error:
        if message not in str(error):
            raise AssertionError(f"wrong refusal: {error}") from error
    else:
        raise AssertionError("unsafe stage was accepted")
    if output.exists() or output.is_symlink():
        raise AssertionError("refused operation left an output stage")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    base, package = args.base.resolve(strict=True), args.package.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="tasn1-extension-test-", dir=root) as tmp:
        work = Path(tmp)
        output = work / "combined"
        base_files = extension.inventory(base / "system", root)
        package_files = extension.inventory(package / "system", root)
        first = extension.add_tasn1(root, base, package, output)
        assert first["base_file_count"] == len(base_files)
        copied = extension.inventory(output / "system", root)
        assert copied.keys() == (base_files | package_files).keys()
        for name, source in (base_files | package_files).items():
            assert not (output / "system" / name).is_symlink()
            assert extension.digest(copied[name]) == extension.digest(source)
        second = extension.add_tasn1(root, base, package, work / "combined-repeat")
        assert first == second, "same inputs must yield the same receipt"
        refused(lambda: extension.add_tasn1(root, output, package, work / "duplicate"),
                work / "duplicate", "already contains Tasn1")
        bad = work / "tampered"
        shutil.copytree(package, bad, symlinks=False)
        with (bad / "system/lib/libtasn1.a").open("ab") as stream:
            stream.write(b"tamper")
        refused(lambda: extension.add_tasn1(root, base, bad, work / "bad"),
                work / "bad", "receipt mismatch")
        # A symlink to a genuine file outside the selected root, not an actual
        # host dependency: its content must never be accepted or copied.
        with tempfile.TemporaryDirectory(prefix="tasn1-outside-") as outer:
            escaped = Path(outer) / "outside"
            escaped.write_bytes(b"not a target artifact")
            external = work / "external"
            (external / "system/lib").mkdir(parents=True)
            (external / "system/lib/foreign").symlink_to(escaped)
            refused(lambda: extension.add_tasn1(root, external, package, work / "escape"),
                    work / "escape", "outside selected resume root")
        try:
            extension.add_tasn1(root, base, package, output)
        except ValueError as error:
            assert "fresh output directory" in str(error)
        else:
            raise AssertionError("existing stage was overwritten")
        print("Tasn1 extension: exact stage identities, repeat, duplicate, tamper, root escape and overwrite gates PASS")


if __name__ == "__main__":
    main()
