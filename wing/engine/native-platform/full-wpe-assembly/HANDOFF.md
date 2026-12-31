# Native Wing handoff — 2026-12-31

## Current state

This handoff records the last development checkpoint, not a finished browser release. The exact source checkpoint is `52520bbcb7e962713b6bd2c857bc59d342cacee3`. The Dunit-PB checkpoint verified at handoff is `6939b539b0d672b9cb384154c91b20be61a9de94`.

The production browser still uses the existing host bridge. The native Rust shell and standalone upstream components (JavaScriptCore interpreter, WPEPlatform, Skia CPU rasterization, text and HTTP/TLS components) have separate evidence in this repository. None of those witnesses proves a native WebKit page. Do not remove the working host bridge until a real guest page has been rendered through the native engine.

## Build evidence

The assembly directory contains the target PIC dependency recipes, shared C++ runtime, host tools, dependency inventories and full configuration proof. The last full WPE 2.54.5 configuration did not generate a build.ninja file: CMake reported `Could NOT find Tasn1 (missing: Tasn1_LIBRARY)`. A published libtasn1 recipe is not equivalent to a usable dependency in the particular configured build. The complete native WPE shared engine and external HTTPS page were not linked or tested. Review the existing `README.md`, `full-configure-proof.json` and `manifest.json` for the established evidence.

## Source candidates saved in main

Relative to `private-ipc-review/cohort/`, the source deltas were checked in this exact order against WPE 2.54.5:

1. `upstream-launch/deferred-proxy-selection.patch` — `b64e9ce21b9386c64ae58e7a673b31c7e1ab4d2e`
2. `launch-observation/launch-observation.patch` — `0ace690fd88353245c4195398138093df988c9d7`
3. `retirement/retire-selected-cohort.patch` — `1ddb338b91abe2ea5aaec00798575b1cc7878e7d`
4. `session-registration/session-registration.patch` — `866ad289c0ea581fa92c84a15eb3901ab7ae2a2c`
5. `launch-cancellation/selected-launch-cancellation.patch` — `52520bbcb7e962713b6bd2c857bc59d342cacee3`

The per-stage preimage hashes and source/unit checks are alongside each patch. All five apply together on the pinned source snapshot; affected files were checked by hash. They are source-only candidates, not an automatically enabled runtime. Actual WebKit translation-unit compilation, private endpoint inheritance for the real selected processes, initial session readiness, and real process termination are unverified.

## Acceptance

The remaining work is to complete the ordinary native build and validate the combined browser lifecycle and rendering on DunitOS. Retain the existing security boundaries and real session authorization. A successful native Google page rendered by Wing, followed by a real screenshot, is the owner's first acceptance milestone; opening a YouTube page without requiring audio/video playback follows. A synthetic HTML mock, host bridge screenshot, a compiled individual library, or an isolated witness is not that milestone.

No new binaries are included in this handoff. The committed recipes, patches and their evidence are the authoritative development record.
