"""Additive verifier: real prior guard remains mandatory; no native run here."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from resource_pages import (
    ASSET_PATHS, QUADRANTS, SCRIPT_COLORS, STATUS_COLORS, TILE, asset_body, response
)

ORIGINAL_GUARD = "63cbb3bf5d784029586b00586d988afe533aa953d72c498d018015b2762a2853"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_asset_receipt(peer):
    need(peer["ok"] and not peer["errors"], "peer did not complete successfully")
    found = set()
    for row in peer["prepared_assets"]:
        path = row["path"]
        need(path in ASSET_PATHS, "unexpected asset route")
        ordinal, name = ASSET_PATHS[path]
        need(row["ordinal"] == ordinal, "unexpected asset ordinal")
        mime, body = asset_body(ordinal, name)
        need(row["response_sha256"] == sha256(response(mime, body)).hexdigest(),
             "prepared asset mismatch")
        found.add(path)
    need(found == set(ASSET_PATHS), "resource receipt incomplete")
    return sorted(found)


def ppm(path):
    # Stock harness QMP P6 captures; strict expected screen dimensions.
    raw = path.read_bytes()
    need(raw.startswith(b"P6\n1920 1080\n255\n"), f"unexpected QMP P6 header: {path.name}")
    pixels = raw[len(b"P6\n1920 1080\n255\n"):]
    need(len(pixels) == 1920 * 1080 * 3, "unexpected QMP P6 byte count")
    return pixels


def geometry(pixels, color):
    rgb = bytes.fromhex(color)
    count, xmin, ymin, xmax, ymax = 0, 1920, 1080, -1, -1
    for y in range(0, 1080, 2):
        for x in range(0, 1920, 2):
            at = (y * 1920 + x) * 3
            if pixels[at:at+3] == rgb:
                count += 1
                xmin, ymin, xmax, ymax = min(xmin, x), min(ymin, y), max(xmax, x), max(ymax, y)
    return count, (xmin, ymin, xmax, ymax)


def verify_resource_capture(path, ordinal):
    pixels = ppm(path)
    colors = [TILE, SCRIPT_COLORS[ordinal], *QUADRANTS, STATUS_COLORS[ordinal]]
    regions = {c: geometry(pixels, c) for c in colors}
    for c in colors:
        count, _ = regions[c]
        need(count >= (100 if c in QUADRANTS else 500), f"resource color absent: {path.name} {c}")
    _, tl = regions[QUADRANTS[0]]
    _, tr = regions[QUADRANTS[1]]
    _, bl = regions[QUADRANTS[2]]
    _, br = regions[QUADRANTS[3]]
    # Four distinct, aligned quadrants in the actual native screenshot.
    need(tl[2] < tr[0] and bl[2] < br[0] and tl[3] < bl[1] and tr[3] < br[1]
         and abs(tl[0]-bl[0]) <= 4 and abs(tr[0]-br[0]) <= 4
         and abs(tl[1]-tr[1]) <= 4 and abs(bl[1]-br[1]) <= 4,
         f"visible image geometry not established: {path.name}")
    return regions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--original-guard", type=Path, required=True)
    arg = parser.parse_args()
    out, guard = arg.out.resolve(), arg.original_guard.resolve()
    need(sha256(guard.read_bytes()).hexdigest() == ORIGINAL_GUARD, "wrong historical guard")
    # Call the exact original independent checker. The ordinary CSS/JS/PNG/fetch
    # gates are additional; an old gate failure can never become a PASS.
    original = subprocess.run([sys.executable, str(guard), str(out)], check=True,
                              capture_output=True, text=True)
    old = json.loads(original.stdout)
    assets = verify_asset_receipt(json.loads((out / "peer/net-peer.json").read_text()))
    pixels = {name: verify_resource_capture(out / f"{name}.ppm", ordinal)
              for name, ordinal in (("coop", 1), ("marked", 1), ("reload", 2))}
    print(json.dumps({"scope": "owned offline HTTPS resource fixture only",
                      "prior_gate": old, "prepared_assets": assets, "actual_colors": pixels,
                      "manual_required": "Review actual screenshots and glyphs: CSS tile, Script N, "
                                         "four-color image, Status N, resources ready N, "
                                         "Marked, fresh F5, closed desktop."}, indent=2))


if __name__ == "__main__":
    main()
