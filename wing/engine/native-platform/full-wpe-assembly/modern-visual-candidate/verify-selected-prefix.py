#!/usr/bin/env python3
"""Verify exact observed current candidate prefix before configuring.
No writes to inputs, no symlinks, no unlisted files or digest changes.
A different legitimate artifact set requires a new separately qualified receipt.
"""
import argparse
import hashlib
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regular_tree(path):
    require(path.is_dir() and not path.is_symlink(), f'invalid tree {path}')
    actual = {}
    for child in path.rglob('*'):
        require(not child.is_symlink(), f'unexpected symlink {child}')
        if child.is_file():
            actual[child.relative_to(path).as_posix()] = child
        else:
            require(child.is_dir(), f'not a regular file or directory: {child}')
    return actual


def verify(expected, actual, label):
    require(set(actual) == set(expected),
            f'{label}: file inventory differs; missing={sorted(set(expected)-set(actual))[:5]} extra={sorted(set(actual)-set(expected))[:5]}')
    for rel, item in expected.items():
        path = actual[rel]
        require(path.stat().st_size == item['bytes'] and sha(path) == item['sha256'],
                f'{label}: selected file differs: {rel}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('resume', type=Path)
    parser.add_argument('base', type=Path)
    parser.add_argument('prefix', type=Path)
    args = parser.parse_args()
    sdk = args.resume.resolve(strict=True) / 'sdk'
    base, prefix = args.base.resolve(strict=True), args.prefix.resolve(strict=True)
    require(base != prefix and base.is_relative_to(sdk) and prefix.is_relative_to(sdk),
            'prefixes must be distinct and inside the declared SDK root')
    receipt = json.loads((Path(__file__).parent / 'receipt.json').read_text())['stage']
    base_manifest = base / 'selected-native-stage.json'
    extension_manifest = prefix / 'tasn1-extension.json'
    require(base_manifest.is_file() and not base_manifest.is_symlink() and
            sha(base_manifest) == receipt['base_manifest_sha256'], 'base receipt digest differs')
    require(extension_manifest.is_file() and not extension_manifest.is_symlink() and
            sha(extension_manifest) == receipt['tasn1_extension_receipt_sha256'], 'Tasn1 extension receipt differs')
    base_data = json.loads(base_manifest.read_text())['files']
    extension = json.loads(extension_manifest.read_text())
    require(extension['base_inventory_sha256'] == receipt['base_inventory_sha256'] and
            extension['tasn1_artifacts'] == receipt['tasn1_artifacts'], 'extension provenance differs')
    require(not set(base_data).intersection(extension['tasn1_artifacts']), 'unexpected duplicate Tasn1')
    base_actual = regular_tree(base / 'system')
    verify(base_data, base_actual, 'base')
    require(len(extension['tasn1_artifacts']) == 5, 'expected exactly five qualified Tasn1 artifacts')
    final = dict(base_data, **extension['tasn1_artifacts'])
    require(len(final) == receipt['final_files'], 'final receipt count differs')
    final_actual = regular_tree(prefix / 'system')
    verify(final, final_actual, 'final')
    # Recompute the exact existing add-qualified-tasn1 inventory algorithm
    # using the actual files in both selected roots, rather than trusting its
    # stored digest. Path ordering matches the producer's sorted Path walk.
    for actual in (base_actual, final_actual):
        inventory = hashlib.sha256()
        for path in sorted(map(Path, base_data)):
            name = path.as_posix()
            file = actual[name]
            inventory.update(f'{name}\t{file.stat().st_size}\t{sha(file)}\n'.encode())
        require(inventory.hexdigest() == receipt['base_inventory_sha256'],
                'recomputed base inventory digest differs')
    print(f'PASS exact selected native candidate prefix: {len(base_data)} base / {len(final)} final regular files; recomputed base inventory and all five Tasn1 digests match')


if __name__ == '__main__':
    main()
