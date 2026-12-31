# Exact coherent native DOM names providers

The existing official DOM name generator recipe calls upstream
make_names.pl. This replay also invokes upstream make-event-names.py and
the real make_names.pl --fonts route for WebKitFontFamilyNames. All 22
selected newly generated .cpp/.h files are required to compare byte-for-
byte with the existing proven upstream outputs; no replacement name
tables are created.

The compile-only profile is the same established coherent AT-SPI,
GLib-specific JSC/Skia DOM profile used by the full Document and
detached HTMLDocument witness. Only the new byte-identical actual names
include root is introduced, and the same-build JSC public header root
used by TreeScope is retained. The compilation uses at most two
concurrent jobs, not old generic event-loop runtime objects or the
separate WPE graphics probe.

Replay:

```sh
R=$(realpath dunit-resume)
D="$R/webcore-names-coherent-work"
bash generate-names.sh "$R" "$D"
bash compile-names.sh "$R" "$D"
python3 record-proof.py "$R" "$D"
```

All compiled objects are checked as x86-64 ET_REL and recorded by hash.
This is a native compilation milestone, not final WebCore linkage or
actual webpage rendering. The real HTMLNames definitions include the
witness-direct p, td, tr, body, html, main, table, tbody, and title
attribute globals; these are not symbol stand-ins.

Final: all 15 target translation units compiled successfully (aggregate
1,368,456 bytes of native ET_REL objects). ThreadGlobalData.o is 30,456
bytes, SHA-256 2759f1b4279f469237815771993d0480b68650da33baf0023e282a69cfe9a64b.

An exact static direct symbol-provider audit:

```sh
python3 provider-proof.py "$R" "$D"
```

All ten relocation references in the actual
ProcessWarming::initializeNames function section have matching definitions
among these genuine native compilation objects. Across the direct
undefined symbols in the detached document witness, 21 of 32 names now
have exact definitions among the coherent native DOM/support/name
translation units; the other 11 are JSC/WTF/libc. No WebCore direct
reference remains unmatched at this boundary. The transitive graph
through those implementations is still broader; this is neither a link
nor a claim that the full document is running.
