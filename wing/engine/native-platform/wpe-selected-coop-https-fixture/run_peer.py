"""Start the isolated server only; exit 0 does NOT certify a browser/guest."""
import argparse
import json
from pathlib import Path

from coop_peer import CoopHttpsPeer
from qemu_test import network_peer_arguments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory for server observations")
    parser.add_argument("--timeout", type=int, default=600, help="bounded run time in seconds (1..1800)")
    args = parser.parse_args()
    if not 1 <= args.timeout <= 1800:
        parser.error("--timeout must be in 1..1800")
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    peer = CoopHttpsPeer(args.out)
    peer.start()
    try:
        # Official qemu_test argv for exactly one isolated E1000 peer. The
        # coordinator passes each argument separately, never through a shell.
        nic = network_peer_arguments("e1000", (peer.endpoint,))
        dest = args.out / "qemu-network-args.json"
        tmp = args.out / "qemu-network-args.tmp"
        tmp.write_text(json.dumps(nic) + "\n")
        tmp.replace(dest)
        print(f"Isolated peer ready: {dest}", flush=True)
        if not peer._done.wait(args.timeout):
            peer.errors.append("timeout waiting for end of QEMU link")
    except KeyboardInterrupt:
        peer.errors.append("peer interrupted")
    finally:
        result = peer.stop()
    print("Server observations only:", json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
