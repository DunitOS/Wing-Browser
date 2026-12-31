# Genuine native supporting translation units

This extends the detached HTMLDocument compile witness; no executable
link or runtime test has been attempted. The sources are chosen from
actual unresolved native DOM object references and upstream
constructor/initialization code. The scripts use the established native
coherent GLib/AT-SPI profile and genuine generated bindings.

Replay the initial compiler probe. The historical compiler errors for
TreeScope and ScriptExecutionContext are retained in the evidence:

```sh
R=$(realpath dunit-resume)
D="$R/webcore-dom-witness-work"
bash compile-support.sh "$R" "$D"
```

Both initial failures were the real public JSC header
`JavaScriptCore/WebKitAvailability.h`, a header listed by upstream in
JavaScriptCore_PUBLIC_FRAMEWORK_HEADERS. The genuine public header is
already present in the same coherent CMake build's JavaScriptCore/Headers
root. The corrected replays append this exact root after the original
include list, preserving the existing configuration include precedence:

```sh
bash compile-tree-scope.sh "$R" "$D"
bash compile-script-context.sh "$R" "$D"
python3 support-proof.py "$D"
python3 symbol-inventory.py "$R" "$D" --with-support
python3 section-dependencies.py "$R" "$D" --with-support
```

No old runtime objects, fake symbols or host headers are substituted.
The compile-only supported source paths and original/replayed failures
are recorded in support-proof.json; generated source files are the
existing upstream-generated variants, not handwritten substitutes.

The static section dependency graph is not a link simulator. When
actual supporting objects are added, newly discovered referenced
dependencies can increase the frontier. The count is not a progress
percentage. No page is claimed rendered.

Final results: all eight targeted supporting translation units compile
as genuine native x86-64 ET_REL (including corrected TreeScope and
ScriptExecutionContext). The final static dependency graph over the 14
native objects visits 1,072 allocatable sections and reports 565 strong
external references plus one weak reference, before actual native linking
and other libraries. The larger frontier reflects real new implementation
edges, not a failed link. The compact support-section-summary records
hashes for reproducible full graph and inventory output.
