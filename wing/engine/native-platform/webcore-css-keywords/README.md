# Native upstream CSS keyword generation and lookup
This isolated milestone uses genuine WPE WebKit 2.54.5 generators and
GNU gperf 3.3, built as a **host-only** tool from the official release:
https://ftp.gnu.org/gnu/gperf/gperf-3.3.tar.gz .
Archive SHA256: fd87e0aba7e43ae054837afd6cd4db03a3f2693deb3619085e6ed9d8d9604ad8.
The host build, upstream make check, and installation completed successfully.
The generators run with an explicitly minimal optional-feature profile
(empty --defines), not a claim about a complete configured WPE build.
The property, value and pseudo-selector source artifacts are generated
with the real upstream inputs; no fabricated tables. Only the generated
CSSValueKeywords.cpp translation unit was compiled and linked for Dunit,
using the existing genuine native WTF/bmalloc and C++ runtime.
The native witness verifies eight familiar CSS keywords and all 1,215
non-invalid IDs via their serialization literal and real keyword lookup.
QEMU 256 MiB, NIC disabled, verified kernel 11dba33a6b84521d70632439bb29e1238e294103:
exit 0, VFS handles clean. No full semantic grammar, CSSOM, DOM or page layout
claim. Property tables were generated but not compiled or linked.
Run generate-css.sh and build-css-keywords.sh in the established native
workspace layout beside webkit-native-work and env.sh; use markers.json
with the ordinary local terminal fixture. See proof.json.
