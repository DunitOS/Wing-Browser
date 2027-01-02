# Fresh CPU media + scoped process replacement: native link, 2027-01-02

**Build result: PASS. Guest result: not tested with these binaries.** The original four-target CMake/Ninja graph produced distinct static Dunit x86-64 executables for the Wing UI, WebProcess, NetworkProcess and headless test probe. This is the fresh 1,412-file dependency candidate, not an update to the frozen historical role seal. The [build observation](receipts/fresh-cpu-coop-four-role-ninja-2027-01-02.json) records the exact source, configuration, target SDK, compiler, linker and output identities.

## What was rerun

The first link used 1,082 independently qualified prior objects and 525 newly compiled objects for the 1,607-entry common response, plus the 13 separate role inputs. It did **not** manufacture Ninja metadata or count as a completed Ninja build. After saving those ELFs and maps, the original Ninja ran all four targets in one invocation:

```sh
ninja -C "$BUILD" -j3 -v \
  bin/WPENetworkProcess-dunit-static-scoped-media-fresh-candidate \
  bin/WPEWebProcess-dunit-static-scoped-media-fresh-candidate \
  bin/Wing-dunit-static-scoped-media-fresh-candidate \
  bin/Wing-headless-pagecheck-dunit-static-scoped-media-fresh-candidate
```

All **8,512 actions completed**, exit 0. The graph's original pool serialized the four final links (steps 8509–8512). A separate final `ninja -n` listed only the known output-less WPE forwarding-header command: no compilation, link or CMake regeneration. All 1,607 common object hashes, all four ELF hashes and all four map hashes matched the independent link. Ninja's final per-role link dependency sets also matched. The generated graph hashes bind this run's build paths; they need not be identical in a relocated checkout.

## Binary footprint

| Role | Original bytes | Offline `--strip-unneeded` copy, bytes |
|---|---:|---:|
| NetworkProcess | 159,723,680 | 130,505,016 |
| WebProcess | 168,016,976 | 136,046,904 |
| Wing UI | 170,012,208 | 137,521,512 |
| Headless test only | 168,351,768 | 136,108,344 |

The three non-test roles total **497,752,864 bytes** before stripping, versus **404,073,432 bytes** for measurement copies. Allocated sections, notes, load segments and entry points were unchanged. The copies were not deployed or executed. This is a file-size measurement, not a package-size, RAM or cold-start result. All original ELFs passed the stock native static checks, have no interpreter, dynamic dependencies or runtime relocations, and retain the one-MiB application stack note.

## Handoff

Use the original ELF hashes in the receipt. Do not mix the separate headless test probe into a distribution payload or identify these files as the historical staged roles. No GPU, JIT or WebAssembly was enabled. Next gate: use a separately declared native engineering stage, verify its exact role/OS identities, then boot it and test controlled HTTPS, the scoped WebProcess replacement, PCM, reload and clean exit. Public websites, playback, a package and a bootable ISO are **not** established by these links.
