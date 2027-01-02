# Wing owned HTTPS resources after one WebProcess transition

This is an isolated developer-only fixture on the original historical sealed
CPU visual image. It is not a current release/browser/media build or public
site certification. The original positive control, stock DunitOS harness,
original independent guard, developer CA, protocol and production roles remain
unchanged.

The same click navigates /start → /coop. Once its document has loaded, ordinary
HTML/JS loads a same-origin CSS file, JS file, 96×96 PNG and JSON with fetch.
There are four fixed valid resources per document ordinal, no outside origins.
The native document sets the original `COOP 1` or `COOP 2` title **only after**
it observes every asset and the secure context. The same mark button and F5
are used. JSON/script colored badges differ by ordinal. Full local captions
and image must be visibly correct on the real QMP captures.

## Inputs and run

Use the exact isolated developer image (1,024,196,608 bytes), identity seal,
pinned OS checkout and existing test CA from [the receipt](proof-2027-01-02.json).
The artifacts are not in Git. Neither a public-trust image nor a current
release can substitute. The OS checkout is
`4823dfa57f34622b99f161e6bfdd88cf4be26b46` with its exact stock harness,
peer transport and existing developer PKI. Use a separate checkout, not a
workspace with ongoing changes.

From this directory, set `OS_ROOT`, `ISO` and `SEAL` to absolute paths.
Python 3.11+, Git, QEMU, Pillow for the host-only PNG test, and optionally
Node for JS syntax checking are required.

```sh
export PYTHONDONTWRITEBYTECODE=1
PYTHONPATH="$PWD:$PWD/..:$OS_ROOT/tools" python3 -m unittest -v \
  test_resources test_fixture.Controls.test_exact_authenticated_documents \
  test_fixture.Controls.test_icon_is_not_a_document
python3 resource_guest.py --prepare-only --os-root "$OS_ROOT" \
  --out /path/to/fresh/source-preflight
```

Source preflight checks the pins, copies only the exact existing baseline
sources into the original conventional layout and obtains the unmodified
77-action manifest. It starts no guest or peer. The action and required/
forbidden marker sets match the executed manifest, except the six output
screenshot destinations. There is no copy of the already tracked common guard
in this directory.

When the sole native VM slot, KVM and memory are available:

```sh
python3 resource_guest.py --os-root "$OS_ROOT" --iso "$ISO" --seal "$SEAL" \
  --accel kvm --out /path/to/fresh/native-resources
```

The coordinator accepts the exact historical developer image and seal only.
It starts the separate additive site peer using the original isolated
E1000/TLS stack and invokes only stock tools/qemu_test.py. For cloud TCG
select `--accel tcg` and the exact prepared firmware directory if needed.
The bounded runner never retries a failed VM and does not access public sites.
Retain all artifacts on failure. The original independent native gate must
pass; then the additive gate verifies the ordinary asset receipts and actual
QMP screenshot color geometry. Requests or title alone never establish native
rendering. Review actual visible secure-context Start, COOP1, CSS tile,
Script1, four-color image, Status1, Resources ready1, Marked, then fresh
COOP2/Script2/Status2/Resources ready2 and normal desktop close.

## Actual and repository verification

The 2027-01-02 CachyOS/KVM run on the historical image passed: stock harness,
peer and independent resource verifier were all exit 0. Old Web11 was actually
reaped before promotion, Web32 replaced it, Network12 was retained, UI6 and
all required roles retired with zero wait status. The three real load serials,
four distinct presented content hashes, four resources per ordinal, actual
captures and visual review are recorded in the dated receipt.

The prepublication portable test package executed the same original gate and
identical resource page, peer, resource checker and tests. The only source
difference in this repository is the coordinator's path-only adaptation to
reuse already tracked baseline/common helpers. In the repo layout: 5/5
host-positive tests and source preflight passed. The independent resource gate
replayed the full real retained serial/peer and QMP evidence, exit 0, with
byte-identical JSON result. This is not a second native run. The actual
native result qualifies only this owned local test matrix; Google, YouTube,
video, public connectivity and current-media stability remain unqualified.
