"""Controlled native Wing feature qualification; never a public network or host browser."""

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MODERN = HERE.parent
GUARDS = MODERN.parent / "wpe-selected-graceful-close" / "acceptance-guard"
OS_COMMIT = "4823dfa57f34622b99f161e6bfdd88cf4be26b46"
if not os.environ.get("DUNIT_OS"):
    raise SystemExit("set DUNIT_OS to the historical DunitOS source checkout")
OS = Path(os.environ["DUNIT_OS"]).resolve()
HOST = "https.du.net.test"
URI = "https://" + HOST + "/modern/index.html"
ISO_HASH = "8d3b6c4cfbf08fe34a6a3721df82959e130fcb45523387618f6face39addeda2"
SEAL_HASH = "5f483aa74e172e09b2df623853f8036b35c6bc91012ab297de8a80a3a4e77849"
H_HASH = "8cccc0fbf4e8f1a2340fc4e2c454159b689e1c33ec8e8e57c89a0ba2f54d9a07"
FIRMWARE = {
    "bios-256k.bin": "fc6d2ea888862e6b26d53fb877ab712324726eb8f44eb6baf076c64a31f1c3fb",
    "vgabios-stdvga.bin": "88277c3ebff60fe83696d99d44b7eee4426112ee1763c87347c30a5b75781932",
    "efi-e1000.rom": "44735d93746211ae3c8ad0f71fea13537ea832e8b4e286e2c9ac1375a52a8439",
    "pxe-e1000.rom": "33230a07267534f98b22a9817b62860ed0ddc82eab38fd1e4e6fd58ce25a5c9a",
}
QEMU_HASH = "d3c1a558ad220e77a4412048c8d96b44f8c2b41c7ad2a4ecfe522a4b122fe067"
ASSETS = {
    "index.html": (
        "text/html; charset=utf-8",
        "f6e7983fb3484425154e22db31aa7ec74dec55cb8d3512b9a0f51ceeae4eec03",
    ),
    "style.css": (
        "text/css; charset=utf-8",
        "dbcba77f7a5bfacb79823169b34a55e036571a937262eaf280ec45ee9f41a38a",
    ),
    "probe.js": (
        "text/javascript; charset=utf-8",
        "aa629ead53ef3b45ba14d930d9d33c8f536a97fe7a680af6a2515d1791bd6689",
    ),
    "module-probe.mjs": (
        "text/javascript; charset=utf-8",
        "9c9450de7688da61d022a12c39e1578faf27e70dfd6fd0422a82dfc4a566704b",
    ),
    "module-values.mjs": (
        "text/javascript; charset=utf-8",
        "2a5719ce9c6b0b770eec9897081f853e0e86da060255837726c99a8ddf4fbe26",
    ),
    "resource.txt": (
        "text/plain; charset=utf-8",
        "e04b2e25860e80d6b2ca7a96ae8736d078f55a263c6b8be84d879234a18ebc2b",
    ),
}


def sha(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write_json(path, obj):
    with path.open("x") as stream:
        json.dump(obj, stream, indent=2)
        stream.write("\n")


# Source provenance is checked before importing executable helpers from the chosen OS.
def check_sources():
    require(
        subprocess.check_output(["git", "-C", OS, "rev-parse", "HEAD"], text=True).strip()
        == OS_COMMIT,
        "select the exact historical developer OS checkout",
    )
    require(sha(OS / "tools/qemu_test.py") == H_HASH, "modified official harness")
    require(
        sha(GUARDS / "wing_acceptance.py")
        == "c5fe2d0d6bf8032b86db86acff56fa0c7b63e757902fb1ed15fae694a1804d51",
        "changed historical SDK/GUI acceptance helper",
    )
    require(
        sha(GUARDS / "wing_graceful_gate.py")
        == "c3238018df329387f948ad4e0adc382828a5a3158e1925698781547f5092fcca",
        "changed historical graceful-reap verifier",
    )
    require(
        not subprocess.check_output(
            ["git", "-C", OS, "diff", "HEAD", "--", "tools", "tests/net-https-pki"]
        ),
        "modified tracked harness, transport or test PKI",
    )
    for name, (_, expected) in ASSETS.items():
        require(sha(MODERN / name) == expected, f"changed fixture asset: {name}")


check_sources()
sys.path[:0] = [str(OS / "tools"), str(GUARDS)]
import net_https_transport as tls
import qemu_test as q
import wing_acceptance as a
import wing_graceful_gate as g


def preflight(iso, seal_file, firmware, out):
    require(sha(seal_file) == SEAL_HASH, "wrong developer seal")
    seal = json.loads(seal_file.read_text())
    require(
        seal["schema"] == "dunit-scoped-isolated-https-developer-sealed-v1"
        and seal["profile"] == "scoped-one-web-transition-isolated-https-test-ca"
        and seal["iso_sha256"] == sha(iso) == ISO_HASH
        and iso.stat().st_size == seal["iso_bytes"] == 1024196608,
        "not the exact previously sealed developer image",
    )
    require(
        seal["actual_test_ca_sha256"]
        == "0fe25df21adf2fbc8dca669aa5533390af26dd719a11ac893f231faf93a47fb6",
        "incorrect developer CA",
    )
    exe = shutil.which("qemu-system-x86_64")
    require(
        exe and sha(exe) == QEMU_HASH and all(sha(firmware / f) == h for f, h in FIRMWARE.items()),
        "expected the original signed QEMU and BIOS",
    )
    version = subprocess.check_output([exe, "--version"], text=True).splitlines()[0]
    available = (
        int(
            re.search(
                r"^MemAvailable:\s*(\d+) kB", Path("/proc/meminfo").read_text(), re.MULTILINE
            )[1]
        )
        * 1024
    )
    require(
        available >= 8 * 1024**3 and shutil.disk_usage(out.parent).free >= 1536 * 1024**2,
        "insufficient live resources for 6-GiB TCG guest",
    )
    return {
        "version": version,
        "qemu_sha256": sha(exe),
        "harness_sha256": H_HASH,
        "exact_boot_sha256": ISO_HASH,
        "exact_seal_sha256": SEAL_HASH,
        "root_archive_sha256": seal["root_archive_sha256"],
        "roles": seal["actual_roles"],
        "modern_source": "9cd9e71242f8e938cfe2121e379b48c07b1cdd77",
        "fixture": ASSETS,
        "peer_and_runner_sha256": sha(__file__),
        "actual_mem_before": available,
    }


class EndFrames(Exception):
    """Clean QEMU disconnection between complete Ethernet frames."""


class Modern(tls.NetHttpsPeer):
    """Stock guest Ethernet/DNS/TLS transport; only this profile's owned static responses."""

    def __init__(self, out):
        super().__init__(out)
        self._contexts = {443: self._contexts[443]}
        self.rows = []
        self.bodies = {
            "/modern/" + f: (mime, (MODERN / f).read_bytes()) for f, (mime, h) in ASSETS.items()
        }
        for f, (_, h) in ASSETS.items():
            require(
                hashlib.sha256(self.bodies["/modern/" + f][1]).hexdigest() == h, "wrong peer input"
            )

    def _pop_http_request(self, buf):
        end = buf.find(b"\r\n\r\n")
        if end < 0:
            return None
        headers = [x.partition(b":") for x in buf[:end].split(b"\r\n")[1:]]
        hosts = [v.strip().lower() for k, _, v in headers if k.lower() == b"host"]
        require(
            hosts in ([HOST.encode()], [(HOST + ":443").encode()]), "outside controlled authority"
        )
        method, path = super()._pop_http_request(buf)
        require(
            method == "GET" and (path in self.bodies or path == "/favicon.ico"),
            "outside controlled paths",
        )
        return (method, path)

    def _handle_http(self, method, path):
        if path == "/favicon.ico":
            return b"HTTP/1.1 204 No Content\r\nCache-Control: no-store\r\n\r\n"
        mime, body = self.bodies[path]
        self.rows.append(
            {
                "path": path,
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "mime": mime,
            }
        )
        return (
            f"HTTP/1.1 200 OK\r\nContent-Type: {mime}\r\nContent-Length: {len(body)}\r\nCache-Control: no-store\r\n\r\n".encode(
                "ascii"
            )
            + body
        )

    def _read(self, conn, n):
        data = super()._read(conn, n)
        if n == 4 and data is None:
            raise EndFrames()
        return data

    def _exchange(self, conn):
        try:
            self._serve(conn)
        except EndFrames:
            pass
        finally:
            self._done.set()

    def _finish_exchange(self):
        counts = collections.Counter((r["path"] for r in self.rows))
        if (
            counts["/modern/index.html"] != 2
            or set(counts) != set(self.bodies)
            or min(counts.values()) < 2
        ):
            self.errors.append("two complete default no-store fixture fetches not observed")
        if not {"dns_resolved", "tls_handshake_ok"} <= self._stages:
            self.errors.append("owned DNS/TLS1.3 not observed")
        return {
            **super()._finish_exchange(),
            "served_assets": self.rows,
            "claim": "server observation only, never a browser feature verdict",
        }


def manifest(out, xy):
    """Do not edit historical gates. Build a separate action plan at the same security boundary."""

    def wait(s, n=1, t=145):
        return a.wait(s, n, t)

    def shot(name):
        return [{"delay_ms": 2000}] + a.capture(out / (name + ".ppm"))

    def navi(p):
        return f"WING-ACCEPT load phase={p} uri={URI.encode().hex()} "

    def title(s):
        return f"WING-ACCEPT title value={s.encode().hex()} uri={URI.encode().hex()} "

    def pause(seconds):
        return [{"delay_ms": 5000}] * (seconds // 5)

    route = "[NETD] IPv4 static bound 192.0.2.12"
    req = [
        route,
        a.INIT_READY,
        a.DWM_SPAWN,
        a.DWM_BOOTSTRAP,
        a.INIT_SPAWN,
        a.INIT_BOOT,
        a.SDK_CONNECT,
        "WING-ACCEPT engine-mapped",
        a.DEV_SPAWN,
        a.COHORT_READY,
        "WING-NET-INIT actual-session-trust attached",
        navi("committed"),
        navi("finished"),
        "WING-ACCEPT sdk-draw-ok",
        "WING-ACCEPT present serial=",
        "WING-ACCEPT reload-request",
        "WING-ACCEPT clean-close",
        a.INIT_REAP,
        a.COHORT_DONE,
    ] + g.REQUIRED
    forbidden = sorted(
        set(
            a.FAILURES
            + g.FORBIDDEN
            + ["WING_REPLACEMENT_FIXTURE", "[INIT] WING-DWM-COHORT: replacement actual old="]
        )
    )
    steps = (
        [wait("gui_server: desktop ready"), wait(a.INIT_READY), wait(route)]
        + a.key("meta_l", "spc")
        + a.key("ret")
    )
    steps += [
        wait(s)
        for s in (
            a.DWM_SPAWN,
            a.DWM_BOOTSTRAP,
            a.INIT_SPAWN,
            a.INIT_BOOT,
            a.SDK_CONNECT,
            "[GUI-PRESENT] app=wing",
            "WING-ACCEPT window-ready",
            "WING-ACCEPT engine-mapped",
        )
    ] + shot("before")
    steps += (
        a.key("ctrl", "l")
        + a.key("ctrl", "a")
        + [{"type_text": URI, "key_interval_ms": 85, "submit": True}]
        + [wait(a.DEV_SPAWN), wait(a.COHORT_READY)]
    )
    for i in [1, 2]:
        if i == 2:
            steps += a.key("f5") + [wait("WING-ACCEPT reload-request")]
        steps += [wait(navi("committed"), i), wait(navi("finished"), i)] + shot(f"initial-{i}")
        if xy:
            steps += (
                [wait(title("WING_MODERN_WEB_AUTO_PASS"), i)]
                + shot(f"result-{i}")
                + a.click(*xy)
                + a.key("a")
                + [wait(title("WING_MODERN_WEB_INPUT_PASS"), i)]
                + shot(f"input-{i}")
            )
        else:
            steps += pause(35) + shot(f"result-{i}")
    if xy:
        req += [title("WING_MODERN_WEB_AUTO_PASS"), title("WING_MODERN_WEB_INPUT_PASS")]
    steps += (
        a.key("meta_l", "q")
        + [wait("WING-ACCEPT clean-close"), wait(a.INIT_REAP), wait(a.COHORT_DONE)]
        + shot("closed")
    )
    return {
        "description": "Separate isolated offline modern web "
        + ("native input acceptance" if xy else "feature discovery, NOT a feature verdict"),
        "run": {
            "ready_marker": "gui_server: desktop ready",
            "trusted_entropy": True,
            "actions": steps,
        },
        "required": req,
        "forbidden": forbidden,
    }


def run(out, xy, iso, seal_file, firmware):
    identity = preflight(iso, seal_file, firmware, out)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    write_json(out / "prelaunch.json", identity)
    write_json(out / "markers.json", manifest(out, xy))
    pd = out / "peer"
    pd.mkdir()
    peer = Modern(pd)
    peer.start()
    try:
        nic = q.network_peer_arguments("e1000", (peer.endpoint,))
        require(
            nic[:3] == ["-nic", "none", "-netdev"]
            and re.fullmatch("socket,id=dunit-test,connect=127\\.0\\.0\\.1:[1-9][0-9]{0,4}", nic[3])
            and (nic[4:] == ["-device", "e1000,netdev=dunit-test,mac=52:54:00:12:34:56"]),
            "not a single isolated local link",
        )
        cmd = [
            sys.executable,
            str(OS / "tools/qemu_test.py"),
            "--iso",
            str(iso),
            "--image-profile",
            "minimal",
            "--accel",
            "tcg",
            "--cpus",
            "4",
            "--mem",
            "6G",
            "--qmp-transport",
            "stdio",
            "--markers-file",
            str(out / "markers.json"),
            "--workdir",
            str(out / "harness"),
            "--boot-timeout",
            "210",
            "--timeout",
            "1000",
            "--post-boot-delay",
            "0",
            "--cmd-timeout",
            "30",
            "--json",
            "--qemu-arg=-L",
            "--qemu-arg=" + str(firmware),
        ] + ["--qemu-arg=" + v for v in nic]
        write_json(out / "command.json", cmd)
        with (out / "harness.stdout").open("x") as so, (out / "harness.stderr").open("x") as se:
            rc = subprocess.run(cmd, cwd=OS, stdout=so, stderr=se).returncode
    finally:
        result = peer.stop()
    write_json(
        out / "exits.json",
        {
            "harness_exit": rc,
            "peer_ok": result["ok"],
            "feature_claim": "only after separate evidence review",
        },
    )
    return int(rc != 0 or not result["ok"])


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--iso", type=Path, required=True)
    args.add_argument("--seal", type=Path, required=True)
    args.add_argument("--firmware", type=Path, required=True)
    args.add_argument("--out", type=Path, required=True, help="fresh result directory")
    args.add_argument("--xy", nargs=2, type=int, help="observed physical button center")
    args.add_argument("--preflight", action="store_true")
    ns = args.parse_args()
    iso, seal, firmware, out = (p.resolve() for p in (ns.iso, ns.seal, ns.firmware, ns.out))
    if ns.preflight:
        print(json.dumps(preflight(iso, seal, firmware, out), indent=2))
    else:
        sys.exit(run(out, ns.xy, iso, seal, firmware))
