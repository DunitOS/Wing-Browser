"""Read guest outputs only. Never infer a feature result from a server response."""

from pathlib import Path
import argparse, collections, json, re
from PIL import Image
import modern_profile as m

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("out", type=Path)
parser.add_argument("--xy", nargs=2, type=int, help="same observed physical button center as run")
args = parser.parse_args()
out = args.out.resolve()
full = args.xy is not None
require = m.require
identity = json.loads((out / "prelaunch.json").read_text())
require(
    identity["exact_boot_sha256"] == m.ISO_HASH
    and identity["harness_sha256"] == m.H_HASH
    and (identity["exact_seal_sha256"] == m.SEAL_HASH)
    and (identity["qemu_sha256"] == m.QEMU_HASH),
    "wrong observed test profile",
)
ex = json.loads((out / "exits.json").read_text())
require(ex["harness_exit"] == 0 and ex["peer_ok"], "guest harness or isolated server failed")
log = (out / "harness/qemu-serial.full.log").read_text()
fw = json.loads((out / "markers.json").read_text())


def normalized(manifest):
    for action in manifest["run"]["actions"]:
        if action.get("execute") == "screendump":
            # Preserve the actual file identity, not the original computer-specific directory.
            action["arguments"]["filename"] = Path(action["arguments"]["filename"]).name
    return manifest


require(
    normalized(fw) == normalized(m.manifest(out, args.xy)), "wrong marker/physical-input sequence"
)
required_shots = {
    action["arguments"]["filename"]
    for action in fw["run"]["actions"]
    if action.get("execute") == "screendump"
}
require(
    {p.name for p in out.glob("*.ppm")} == required_shots, "missing or unexpected raw QMP screen"
)
result = json.loads((out / "harness.stdout").read_text())
require(
    result["ok"]
    and result["booted"]
    and result["reason"] == "completed"
    and not result["missing_markers"]
    and not result["forbidden_hits"],
    "stock harness did not report clean completion",
)
require(
    not [x for x in fw["forbidden"] if x in log] and all((x in log for x in fw["required"])),
    "serial marker mismatch",
)
lifecycle = m.a.verify_serial(log, m.URI, "modern")
grace = m.g.verify_graceful_serial(log, lifecycle)
serials = lifecycle["nav_serials"]
peer = json.loads((out / "peer/net-peer.json").read_text())
require(
    peer["ok"]
    and (not peer["errors"])
    and ({"dns_resolved", "tls_handshake_ok"} <= set(peer["stages"]))
    and (peer["transport"] == "localhost-tcp-qemu-socket"),
    "missing genuine controlled TLS observations",
)
counts = collections.Counter()
rows = peer.get("served_assets", peer["responses"])
require(isinstance(rows, list), "missing controlled HTTP resource list")
for row in rows:
    require(row["path"].startswith("/modern/"), "incorrect peer route")
    asset = row["path"][len("/modern/") :]
    require(
        asset in m.ASSETS
        and (row["mime"], row["sha256"]) == m.ASSETS[asset]
        and row["bytes"] == (m.MODERN / asset).stat().st_size,
        "wrong asset bytes/MIME",
    )
    counts[asset] += 1
require(
    set(counts) == set(m.ASSETS) and min(counts.values()) == counts["index.html"] == 2,
    "incomplete two fixture loads",
)
titles = {s: [] for s in serials}
frames = {s: [] for s in serials}
for match in re.finditer(
    "WING-ACCEPT load phase=(started|committed|finished) uri=([a-f0-9-]+) serial=(\\d+) title=([a-f0-9-]+)",
    log,
):
    n = int(match[3])
    require(n in serials, "unexpected navigation")
for match in re.finditer(
    "WING-ACCEPT title value=([a-f0-9-]+) uri=([a-f0-9-]+) serial=(\\d+)", log
):
    n = int(match[3])
    if n in serials:
        require(m.a.decoded_field(match[2]) == m.URI, "wrong title origin")
        titles[n].append((match.start(), m.a.decoded_field(match[1])))
for match in re.finditer(
    "WING-ACCEPT present serial=(\\d+) frame=(\\d+) phase=(\\d+) width=(\\d+) height=(\\d+) stride=(\\d+) hash=([a-f0-9]{16})",
    log,
):
    n = int(match[1])
    require(
        n in serials and int(match[4]) == 1440 and (int(match[5]) == 771), "wrong viewport serial"
    )
    frames[n].append((match.start(), match[7]))
shots = {}
for fn in sorted(out.glob("*.ppm")):
    with Image.open(fn) as img:
        require(img.size == (1920, 1080) and img.format == "PPM", "not original QMP geometry")
        col = {rgb: n for n, rgb in img.getcolors(img.width * img.height)}
        c = {
            k: col.get(tuple(bytes.fromhex(k)), 0)
            for k in ("101724", "6ea8fe", "3fd193", "81f7b3", "ff9a9a")
        }
        shots[fn.name] = {"sha256": m.sha(fn), "colors": c}
        if fn.name.startswith(("result", "input")):
            require(
                c["101724"] > 50000 and c["6ea8fe"] > 1500 and (c["3fd193"] > 1500),
                "expected rendered CSS and colored geometry absent",
            )
        if fn.name.startswith(("closed", "before")):
            require(c["101724"] < 1500, "fixture appears before load or after close")

statuses = []
for n in serials:
    labels = [t for _, t in titles[n]]
    outcomes = [(p, t) for p, t in titles[n] if t.startswith("WING_MODERN_WEB_AUTO_")]
    require(outcomes, "no automatic result observed")
    state = outcomes[-1][1]
    require(
        state in ("WING_MODERN_WEB_AUTO_PASS", "WING_MODERN_WEB_AUTO_FAIL"), "incomplete result"
    )
    auto = next((p for p, t in outcomes if t == state))
    require(
        any((p > auto for p, _ in frames[n])),
        "no corresponding WPE/SDK rendering after automatic result",
    )
    if full:
        inp = next(
            (p for p, t in titles[n] if p > auto and t == "WING_MODERN_WEB_INPUT_PASS"), None
        )
        require(
            inp and any((p > inp for p, _ in frames[n])),
            "no trusted input result/frame after automatic pass",
        )
    statuses.append(
        {
            "serial": n,
            "titles": labels,
            "auto": state,
            "input_after_automatic": full,
            "native_present_count": len(frames[n]),
            "present_hashes": [v for _, v in frames[n]],
        }
    )
require(
    all((r["auto"] == "WING_MODERN_WEB_AUTO_PASS" for r in statuses)),
    "one or both native loads failed an automatic feature check",
)
print(
    json.dumps(
        {
            "scope": "controlled developer TLS1.3, same-origin native DunitOS CPU browser only; not IPInt, media, public website or production qualification",
            "lifecycle": lifecycle,
            "grace": grace,
            "stages": peer["stages"],
            "resource_counts": counts,
            "navigation_outcomes": statuses,
            "captures": shots,
        },
        indent=2,
    )
)
