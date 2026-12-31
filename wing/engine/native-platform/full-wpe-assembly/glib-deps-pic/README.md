# WPE target PIC GLib call-only dependency archives

Original pinned native Dunit-PB PCRE2 10.50 and libffi-call 3.8.3 recipes,
with `-fPIC` added to exactly their original native compiler flags. Source
hashes, source patches, supported ABI and feature restrictions are not
changed. PCRE2 remains 8-bit interpreter with JIT and executable allocator
disabled. libffi remains the existing restricted four-object SysV call-only
subset with closures, executable trampoline and raw API unavailable. No
host library is substituted and no guest tests are run.

Replay in a fresh output stage after supplying the exact pinned source archives:

```sh
bash build-pic-glibdeps.sh "$RESUME_DIR" "$WORK_DIR" pcre2 libffi-call
python3 record-proof.py "$RESUME_DIR" "$WORK_DIR" > proof.json
```

Proof records native x86-64 ET_REL members and selected absolute relocation
counts (text/data/rodata section names). A zero count is metadata evidence,
not full shared-link or runtime qualification.

PIC libffi's initial fail-closed external-call audit identified precisely one
additional undefined symbol, `_GLOBAL_OFFSET_TABLE_`, with the same five
runtime function symbols. The corrected recipe separates this linker anchor
from callable APIs only after requiring ELF GLOBAL DEFAULT UND NOTYPE symbol
entries, allowing any explicit anchor relocation only GOTPC32/GOTPC64, and
checking that actual GOTPCREL relocations exist. The original callable
whitelist is then compared exactly; no callable symbol was added and the
original closure/executable-trampoline prohibition and NX/W^X audits remain.
