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
