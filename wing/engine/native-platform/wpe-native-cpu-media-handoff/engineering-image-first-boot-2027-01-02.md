# 2027-01-02: fresh engineering image first boot

## Image: PASS (packing/readback only)

The current CPU-media/scoped-replacement engineering image was packed and independently read back, including the live root, installer, EFI and BIOS contents. The root contains 125 files; this is not a stock/release or guest qualification.

- OS source: `0d907772cb0ee82dc66ec2f0ae4901661e10cb33`.
- ISO: 1,089,964,032 bytes, SHA-256 `21aa6b792cce88c72567897a0d551ccbb6d562c4851bc5e0fcdc4d53d7b00a7c`.
- Root archive: SHA-256 `321d5ecbe5138d6d3840c234829ab870eb7dee5984896e7c6374c71b965d93bc`.
- Compressed ISO: SHA-256 `ef576ec55f6a90cf244aa486b828d1c154dd73af5e0337e2857a30377daf8056`; pack/readback proof: `001b8b1686782c467850d2b61292cb35b164800248b753bb3c6e220d56199424`.

## First native boot: FAIL

The exact image genuinely booted on QEMU 10.0.13 TCG (4 vCPU, 6 GiB; restricted E1000 user networking, DHCP `10.0.2.15`, no external traffic). Normal physical launcher input opened DWM-owned Wing UI PID 6, connected to DWM PID 3. Window geometry was 1440×841; `WING-ACCEPT engine-mapped` and a genuine 1920×1080 QMP capture showed the empty New Tab. This is native UI only, not a document/frame or media qualification.

Actual startup/retirement evidence: Audio PID 11 and Web PID 12 existed. The UI reported `wing: selected native SDK failed EIO`; PID1 reported `WING-COHORT: partial launch or grant failure; retiring`. Actual waits: Audio11=-9, Web12=-9, UI6=-5 (kind 0); aggregate actual roles=3 and private endpoints closed by cleanup. Network ownership/readiness was not established; no authenticated Network ACK, no committed/finished document, no accepted content frame. The trace cannot establish the originating errno or the causal relationship to the scheduled close action.

Stock harness exit 1 (the QEMU process's exit 0 does not change this verdict). Missing: `WING-ACCEPT clean-close`, `[GUI-EXIT] app=wing kind=0 code=0`. Forbidden: `wing: selected native SDK failed`, `WING-COHORT: partial launch or grant failure`.

- Full serial SHA-256 `9959543a23c89f8a5eea394a14c6b9d0ccf4c41858c37881eaae288f88a0fa1d`.
- Raw/QMP/exit/tool proof archive: 7,807,740 bytes, SHA-256 `449f7b108acdeb79757802dd051aaf6f20897fa0be4c67d308e98df23cc6345d`.
- Original-pixel New Tab PNG: SHA-256 `fde2478be5572c0a095e3765f4dc8ecd71d7b0e36cbd7de647ba94ba61981ff1`.

## Next independent readiness gate

A separate source/manifest preflight passed with 35 actions, 28 required and 17 forbidden markers: authenticated Network ACK at zero-based action 20, sole physical close at action 22. The cloud executor disconnected before a confirmed launch; no second guest evidence or verdict exists, and no retry was attempted. Preserve the first FAIL. On available CachyOS, verify the same image and use restricted networking; hold the UI open until the genuine full Audio/Web/Network readiness or a bounded failure. Only then perform normal close and require actual matching role identities and four zero waits. A separate owned document/render test is conditional on this gate. No HTTP, HTTPS, Google, YouTube, video, or public-site stability claim is made. No production source, trust or isolation changes in this report.

## Independent readiness-gated boot: startup observed, retirement FAIL

A separate real TCG boot of the **same verified engineering ISO** (`21aa6b792cce88c72567897a0d551ccbb6d562c4851bc5e0fcdc4d53d7b00a7c`) was completed after restoring the exact stock OS/harness and signed QEMU 10.0.13/firmware. Restricted E1000 DHCP, 4 vCPU, 6 GiB; no navigation/HTTP/public traffic. The first boot FAIL remains unchanged; the intervening infrastructure-disconnected launch remains unconfirmed, with no guest verdict.

The 35-action manifest requires actual authenticated Network readiness at action 20, saves a real ready capture, then permits the sole normal physical close at action 22. In this execution, DWM3 and UI6 authenticated; the scoped Audio11/Web12 peer setup succeeded; actual Web CPU startup and Network13 startup/trust setup were observed. PID1 reported both actual auxiliaries started and `authentic Network role ACK; selected children ready`, followed by the actual Network session-trust attachment. The QMP capture shows genuine empty New Tab, not a document or WebKit content frame. This directly witnesses full startup readiness on this image; it does not prove playback, a public connection, TLS handshake, content or stable operation.

Normal retirement was genuinely admitted: `authenticated graceful retirement admitted; actual children live; bounded READY sent`. Later in the observed log: `WING-ACCEPT failure event=web-process-terminated serial=0 reason=0`, UI SDK EIO, UI kernel exit -5, and `graceful retirement failed; canceling remaining actual roles`. Actual named waits (kind 0): Audio11=-9, Web12=-9, Network13=-9, UI6=-5. The aggregate four roles/endpoints were cleaned up. The earlier UI callback is not the later Web kernel wait. The upstream WPE 2.54.5 GLib classification of numeric reason 0 is `WEBKIT_WEB_PROCESS_CRASHED`, not proof of a kernel crash or the initiating cause. The admitted close did not reach authenticated RETIRED or zero-status retirement.

Stock harness exit 1, booted=true; QEMU process exit 0 is not a test pass. Six missing markers: clean-close, GUI exit0, authenticated RETIRED and Audio/Web/Network zero reaps. Three forbidden markers: `WING-ACCEPT failure event=`, graceful retirement failed, SDK failed. No closed screenshot because the strict zero-wait gate was not satisfied. No subsequent guest or HTTP test.

Evidence SHA-256:
- Preflight archive (saved before launch): `9a55aaa907f03da5ec84914b754a25c4effe0a326943cbb557f3f6c1d1e0cc1c`.
- Full serial: `4745b706131a219de5823f38efe86dea82a9072d572b0d3d9bd2391cbe7e4950`.
- Raw/QMP/exit/tool/manifest and independent read-only classifier archive (7,815,201 B): `8f5320f483decb5979dd29d1085d29d3605d9bc56c9dc31786226f9aed800929`.
- Ready QMP PNG (actual 1920×1080, lossless conversion): `b22a520f4be0f1326128642a04d2ee6a394094d077fdfdec16f96defd0d80b2b`.

Next prerequisite: review the exact current producer's ordinary close/callback sequence and PID1 retirement ordering; establish genuine zero retirement before advancing to a separate owned document gate. Do not mask an event, weaken waits or change authority. No production source/security/trust change in this addendum.
