# Controlled native modern Web test

This is a **separate developer-only test profile**, not a new browser build.
The stock DunitOS harness boots the exact historical sealed developer ISO.
The guest's existing dedicated test CA, fixed address, Network-only grant,
PID1/DWM roles and real TLS validation remain unchanged. The host peer
serves only the six tracked assets at `https://https.du.net.test/modern/`
and a bodyless optional favicon. Only the guest renders content. No Internet,
proxy, host browser, general file server, or guest keys are used.

## Reproduce

Use the prebuilt **developer** ISO and original identity seal matching
[the receipt](proof-2027-01-01.json). This repository does not include them.
A current release image, an unrelated WPE build or a public-root image is
not interchangeable. Point `DUNIT_OS` at a clean checkout of
`4823dfa57f34622b99f161e6bfdd88cf4be26b46` with its stock tools and
developer PKI; the obsolete controlled peer and its routes are not needed.
Use the release-matching Debian QEMU 10.0.13 and its BIOS/ROM directory;
the runner checks hashes. Python 3.11+, Pillow (for checking screenshots),
OpenSSL (host controls) and Git are required. Reserve the VM slot before
launching: TCG q35, 4 vCPU, 6 GiB guest RAM, ≥8 GiB MemAvailable beforehand.

From this directory, set the shell variables `ISO`, `SEAL`, `FIRMWARE` and
`OUT` to absolute paths. The containing output directory must already exist;
the run itself must have a fresh output directory. Set `DUNIT_OS` as above
and put the selected `qemu-system-x86_64` and shared libraries on the path.

```sh
export DUNIT_OS PYTHONDONTWRITEBYTECODE=1
python3 -m unittest -v test_profile
node --test ../host-test.mjs
python3 modern_profile.py --iso "$ISO" --seal "$SEAL" --firmware "$FIRMWARE" --out "$OUT" --preflight
python3 modern_profile.py --iso "$ISO" --seal "$SEAL" --firmware "$FIRMWARE" --out "$OUT"
python3 verify.py "$OUT"
```

Discovery deliberately captures **actual** outcomes, including failures.
A completed leaf request, title, fixed elapsed time, API name, or a zero VM
exit is not success. The separate verifier requires the matching original
harness policy, both native navigations, their successful feature titles,
actual later SDK presentations, all raw QMP images including a clean desktop,
and actual strict role reaps. The new page requires six separately served
assets, not six synthetic responses injected into the guest. Inspect the
actual row text and samples in each result image. To test trusted interaction,
use a **fresh output** and pass the same `--xy X Y` to the runner and verifier,
using the visible center of the actual button (`470 822` in the recorded
1920×1080 display). This adds a physical QMP left click, then keyboard A,
on initial load and reload. Discovery screenshots cannot certify that step.

## Handoff

The [receipt](proof-2027-01-01.json) records both attempts. The first UI
returned EAGAIN before SDK connection and before DNS, TLS or HTTP. This
prevents an unconditional startup-stability claim. It does not show which
SDK operation returned EAGAIN. On an identical retry the secure page and
a real F5 reload each rendered **9/9**; both original QMP result frames,
their serials (1, 2), 12 HTTP asset responses, and native Web, Network and UI
zero waits were checked independently. This is not a public-site, Wasm, video
or CPU-media-profile result.

Both boots used the same prepublication runner, whose exact digest is in the
receipt. This repository version accepts explicit paths, pins the same
inputs and preserves the Ethernet packet count separately from the served
asset list. Host controls and an independent replay against both raw runs
verify those changes. The first recorded discovery also remains red under
replay; the successful discovery cannot qualify physical input.
