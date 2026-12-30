# Native upstream WebCore HTML character references
This component compiles and executes the original WebCore 2.54.5
HTMLEntityParser, HTMLEntitySearch, generated HTMLEntityTable from upstream
HTMLEntityNames.in, and SegmentedString. It uses real Dunit-target WTF and
bmalloc archives and native C++ runtime. It is not a full HTML parser, DOM,
layout engine, WebKit UI process, or web page render.

`build-native.sh` expects this directory beside the established
`webkit-native-work` and `env.sh` in the Dunit build workspace. It generates
the pinned upstream table and links the witness; no upstream file changes or
feature stubs. The WPE 2.54.5 tarball and archive identity are in proof.json.
The fixture calls both the Latin-1 and UTF-16 StringParsingBuffer entry
points and XML-name lookup. Exact named references, numeric decimal and hex,
surrogate pair, combined code units, and unconsumed suffix are checked.
Run the ELF in a normal isolated Dunit terminal boot with markers.json,
256 MiB QEMU, NIC disabled. Full results are summarized in proof.json.
