# WPEPlatform direct vector include and prerequisite gate

Status: verified native compile/real predecessor graph only. This is not a shared WebKit library, static role executable, loaded page, graphics, or guest runtime proof.

The selected modern WPE 2.54.5 graph reached step 1330/1336 on the actual Dunit x86-64 build. `Source/WebKit/WPEPlatform/wpe/WPESettings.cpp:92` uses `std::vector<Setting>` without directly including `<vector>`. With the actual Dunit LLVM/libc++ 23.1.5 headers the name was unavailable; the subsequent incomplete `WTF::Vector` was a compiler diagnostic cascade, not a missing implementation or a reason to alter libc++. The original upstream file from the pinned release archive matched the current source byte-for-byte. Add the normal standard C++ header, leaving data, settings logic, flags, ABI and other platforms untouched. No compatibility macros or dependency shortcuts.

Apply the included patch to that predecessor source only, after validating exact SHA-256 preimage `3a22258fede6bc1c16ce0cc73b7df1e47d9df8c3626fca73dcba88b6ee04a3d6` and the selected current dependency profile documented in this directory:

```sh
patch --batch --fuzz=0 -p1 < /path/to/wpe-settings-vector-include.patch
sha256sum Source/WebKit/WPEPlatform/wpe/WPESettings.cpp
# exact postimage: 5642f1d75ca0a42f471e9071da60c27bf18fac4cf0b5cd1cb6d114938f95fe0e
```

Using the same actual selected/native configured build, not a fresh cache or borrowed objects, resume:

```sh
ninja -C "$BUILD" -j3 \
  DerivedSources/WebKit/MessageNames.h \
  DerivedSources/WebKit/AcceleratedBackingStoreMessages.h \
  DerivedSources/WebKit/AcceleratedSurfaceMessages.h \
  DerivedSources/WebKit/WebProcessMessages.h \
  DerivedSources/WebKit/NetworkProcessMessages.h
```

Actual remaining gate 6/6 completed exit 0, including native `WPESettings.cpp.o` (44,984 bytes, ELF64 little-endian x86-64 ET_REL), actual forwarding headers and upstream message/serializer generation. The six named targets `JavaScriptCore`, `WebCore`, `WPEPlatform`, `WTF`, `PAL`, `Skia` all subsequently reported `ninja: no work to do` in this exact graph. JavaScriptCore, WebCore and WPEPlatform are named object-target closures, not all split-object owners or complete libraries. The Skia and PAL outputs are real thin archives referring to included native graph object paths; the thin index alone is not standalone. A structural inventory counted 1,708 ELF64 LE x86-64 ET_REL files (including two compiler-ID objects), 93,470,632 bytes; no claim that ELF identity alone qualifies native behavior. The actual generated IPC header and archive digests, graph flags/receipt digests and failed/passed log hashes are in the adjacent JSON.

The preceding accepted profile still has the explicitly documented media, GPU and other optional feature reductions; this gate does not broaden them. The original full executable targets were NOT built as part of this receipt. A separate selected three-role/OOL/CPU-frame/strict trust source candidate requires exact source-layer replay, actual regeneration of this graph, ordinary Ninja invalidation and genuine target link/guest gates before any browser claim. Do not copy old objects into a different graph or force stale prerequisite success.
