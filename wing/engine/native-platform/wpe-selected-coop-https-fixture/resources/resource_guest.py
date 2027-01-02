"""Portable coordinator for the original stock harness and a positive HTTPS fixture.

The only accepted boot input is the historical sealed developer image. The
original runner supplies its exact action manifest; original verifier remains
unchanged. No external network or alternate browser runtime.
"""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parent
COMMON_GUARD = HERE.parent.parent / "wpe-selected-graceful-close/acceptance-guard"
FIX = ".browser-work/scoped-replacement-fixture/wing/engine/native-platform/wpe-selected-coop-https-fixture"
RUN = ".browser-work/scoped-replacement-guest-acceptance"
GUARD = "Wing-Browser/wing/engine/native-platform/wpe-selected-graceful-close/acceptance-guard"
OS_COMMIT = "4823dfa57f34622b99f161e6bfdd88cf4be26b46"
ISO_SHA = "8d3b6c4cfbf08fe34a6a3721df82959e130fcb45523387618f6face39addeda2"
INITRD_SHA = "258349c48dc5e0d4a3dec33702f8ceb14d052eae8bc0494f491dda71fd6d6ccc"
SEAL_SHA = "5f483aa74e172e09b2df623853f8036b35c6bc91012ab297de8a80a3a4e77849"
PINS = {
    f"{FIX}/fixture_pages.py": "b26a3302fdcdbf9e920ee113e4b2fffadee6a6c6ef845a282647d0cafafc257d",
    f"{FIX}/coop_peer.py": "07ee8056c2aef8124c5db8bfb7f53367dbbcbe916f4da0315224142024936879",
    f"{FIX}/run_peer.py": "323672f27d82cfec19d9fbde2be77104eeba982af61f6583831c3842515bb8a0",
    f"{FIX}/test_fixture.py": "7c5e7c64af23dbb4bab23226b7c5c30655258c32f664590e64bdb7854757a1d5",
    f"{RUN}/controlled_guest.py": "5f12cef3952c29dd426a07da9e644d553468bbe705a787d380e567e6057a14a1",
    f"{RUN}/check_observation.py": "63cbb3bf5d784029586b00586d988afe533aa953d72c498d018015b2762a2853",
    f"{GUARD}/wing_acceptance.py": "c5fe2d0d6bf8032b86db86acff56fa0c7b63e757902fb1ed15fae694a1804d51",
    f"{GUARD}/wing_graceful_gate.py": "c3238018df329387f948ad4e0adc382828a5a3158e1925698781547f5092fcca",
}
OS_PINS = {
    "tools/qemu_test.py": "8cccc0fbf4e8f1a2340fc4e2c454159b689e1c33ec8e8e57c89a0ba2f54d9a07",
    "tools/net_https_transport.py": "83068812f707636b181b487603042da8f866bbbfb172ba063ffc5c3b051d5248",
    "tests/fixtures/net-https/system/etc/ssl/roots.dcrt": "bb269253bf951def1ba4442c883f6e210acf5f5eff1579760f14aec15bf58188",
}


def sha(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def historical_source(path):
    if path.startswith(FIX + "/"):
        return FIXTURE / Path(path).name
    if path.startswith(RUN + "/"):
        return FIXTURE / "acceptance-guard" / Path(path).name
    if path.startswith(GUARD + "/"):
        return COMMON_GUARD / Path(path).name
    raise ValueError(f"unrecognized historical source {path}")


def prepare(os_root, out, env):
    need(subprocess.check_output(["git", "-C", str(os_root), "rev-parse", "HEAD"],
                                 text=True).strip() == OS_COMMIT, "wrong historical OS checkout")
    for path, digest in OS_PINS.items():
        need(sha(os_root / path) == digest, f"wrong historical OS input: {path}")
    for path, digest in PINS.items():
        need(sha(historical_source(path)) == digest, f"wrong historical fixture input: {path}")
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    baseline = out / "baseline"
    for path in PINS:
        dest = baseline / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(historical_source(path), dest)
    (baseline / "dunit-os").symlink_to(os_root, target_is_directory=True)
    runner = baseline / RUN / "controlled_guest.py"
    manifest = json.loads(subprocess.check_output(
        [sys.executable, str(runner), "--manifest-only", "--out", str(out)], env=env))
    save(out / "markers.json", manifest)
    save(out / "source-preflight.json", {"claim": "source and manifest pins only",
        "original_inputs": PINS, "OS_commit": OS_COMMIT, "OS_inputs": OS_PINS,
        "asset_fixture_inputs": {p.name: sha(p) for p in sorted(HERE.glob("*.py"))},
        "manifest_sha256": sha(out / "markers.json"),
        "original_action_count": len(manifest["run"]["actions"])})
    return baseline


def finite_run(args, out, os_root, baseline, env):
    iso, seal = args.iso.resolve(), args.seal.resolve()
    need(iso.is_file() and iso.stat().st_size == 1024196608 and sha(iso) == ISO_SHA,
         "wrong actual historical developer ISO")
    need(seal.is_file() and sha(seal) == SEAL_SHA and INITRD_SHA in seal.read_text()
         and ISO_SHA in seal.read_text(), "wrong actual historical developer seal")
    mem = int(re.search(r"^MemAvailable:\s*(\d+) kB", Path("/proc/meminfo").read_text(), re.M)[1])*1024
    disk = shutil.disk_usage(out).free
    need(mem >= 8*1024**3 and disk >= 1536*1024**2, "insufficient guest resources")
    if args.firmware:
        args.firmware = args.firmware.resolve()
        need((args.firmware/"bios-256k.bin").is_file(), "missing supplied firmware")
    need(shutil.which("qemu-system-x86_64") is not None, "QEMU not found")
    shutil.copyfile(seal, out / "source-identity-sealed.json")
    save(out / "prelaunch.json", {"scope": "owned offline developer HTTPS only",
        "iso_sha256": ISO_SHA, "initrd_sha256": INITRD_SHA, "seal_sha256": SEAL_SHA,
        "resource_guard": {"available_memory": mem, "available_disk": disk},
        "accel": args.accel, "runner_sha256": sha(Path(__file__))})
    peer_dir = out / "peer"
    peer_command = [sys.executable, str(HERE / "run_resource_peer.py"),
                    "--out", str(peer_dir), "--timeout", "1200"]
    with (out / "peer-process.log").open("x") as peer_log:
        peer = subprocess.Popen(peer_command, stdout=peer_log, stderr=subprocess.STDOUT, env=env)
        try:
            until = time.monotonic() + 12
            while not (peer_dir/"qemu-network-args.json").exists() and time.monotonic() < until and peer.poll() is None:
                time.sleep(.05)
            nic = json.loads((peer_dir/"qemu-network-args.json").read_text())
            need(len(nic) == 6 and nic[:3] == ["-nic", "none", "-netdev"]
                 and re.fullmatch(r"socket,id=dunit-test,connect=127\.0\.0\.1:[1-9][0-9]{0,4}", nic[3])
                 and nic[4:] == ["-device", "e1000,netdev=dunit-test,mac=52:54:00:12:34:56"],
                 "unexpected isolated NIC")
            cmd = [sys.executable, str(os_root/"tools/qemu_test.py"), "--iso", str(iso),
                   "--image-profile", "minimal", "--accel", args.accel,
                   "--cpus", "4", "--mem", "6G", "--qmp-transport", "stdio",
                   "--markers-file", str(out/"markers.json"), "--workdir", str(out/"harness"),
                   "--boot-timeout", "210", "--timeout", "1000", "--post-boot-delay", "0",
                   "--cmd-timeout", "30", "--json"]
            if args.firmware:
                cmd += ["--qemu-arg=-L", "--qemu-arg="+str(args.firmware)]
            cmd += ["--qemu-arg="+v for v in nic]
            save(out/"command.json", {"qemu_harness": cmd, "peer": peer_command,
                                     "qemu_binary": shutil.which("qemu-system-x86_64")})
            with (out/"harness.stdout").open("x") as stdout, (out/"harness.stderr").open("x") as stderr:
                rc = subprocess.run(cmd, cwd=os_root, stdout=stdout, stderr=stderr, env=env).returncode
            try:
                pc = peer.wait(timeout=10)
            except subprocess.TimeoutExpired:
                peer.send_signal(signal.SIGINT)
                pc = peer.wait(timeout=8)
            save(out/"exits.json", {"stock_harness_exit": rc, "peer_exit": pc,
                                   "claim": "executions only; independently verify full serial/pixels/peer"})
        finally:
            if peer.poll() is None:
                peer.terminate()
                peer.wait(timeout=8)
    if rc or pc:
        return 1
    with (out/"resource-gate.json").open("x") as verdict, (out/"resource-gate.stderr").open("x") as errors:
        cmd = [sys.executable, str(HERE/"check_resources.py"), str(out),
               "--original-guard", str(baseline/RUN/"check_observation.py")]
        return subprocess.run(cmd, env=env, stdout=verdict, stderr=errors).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--os-root", type=Path, required=True)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--iso", type=Path)
    parser.add_argument("--seal", type=Path)
    parser.add_argument("--accel", choices=("kvm", "tcg"), default="kvm")
    parser.add_argument("--firmware", type=Path)
    args = parser.parse_args()
    if not args.prepare_only and (args.iso is None or args.seal is None):
        parser.error("exact --iso and --seal are mandatory for a native run")
    out, os_root = args.out.resolve(), args.os_root.resolve()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env["PYTHONPATH"] = os.pathsep.join(map(str, (HERE, FIXTURE, os_root/"tools")))
    baseline = prepare(os_root, out, env)
    if args.prepare_only:
        print("Source pins and original marker manifest PASS; no guest or peer launch")
        return 0
    return finite_run(args, out, os_root, baseline, env)


if __name__ == "__main__":
    raise SystemExit(main())
