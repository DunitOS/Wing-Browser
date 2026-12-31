# Native selected NetworkProcess: actual supervisor PID and authenticated ACK

**Bounded real selected Network startup gate passed in the third native
KVM browser guest. The full controlled page run still FAILED later; no
website, browser stability, or general network authority claim.**

## Concrete prior failure and correction

The second real native Wing guest reached its actual authenticated DWM/SDK
window, WPE engine-mapped and two real auxiliary children. The logical boot
supervisor was explicitly observed as numeric PID **2**; only NetworkProcess
(pid12) obtained the scoped TCP/DNS grant. It exited code 1 before the real
supervisor ACK, and the actual owner cleaned up Web/UI and all three private
roles. The old selected Network source incorrectly required environment value
`DUNIT_NET_SUPERVISOR=1`, filtered actual authenticated IPC sender against
literal PID 1, and addressed the ACK to literal PID 1. The actual old linked
ELF disassembly shows the initial `cmpb $0x31` of the environment byte before the
trust prepare call, the old receive-filter constant, and the old ACK address.
Dunit's boot service is logical PID1, not necessarily numeric kernel task 1.
The existing exact developer-only `WingCohortLaunch::Network` producer obtains
its own kernel `GetPid` and places its canonical decimal value into the exact
replacement environment; the actual supervisor grants only to the actual live
selected direct child. No additional parent-query or identity syscall is
required.

The included upstream-source patch changes two exact files and adds one narrow
private header. It is the whitespace-clean zero-context representation of the
actual contextual primary patch, with identical checked postimages:

- Capture the positive canonical u32 expected supervisor PID once from the
  existing sealed metadata. Reject zero, leading zero, malformed characters,
  overflow, actual self, and duplicate capture. This metadata grants no rights.
- Receive from **actual kernel-authenticated sender**, compare that sender to
  the expected PID, retain the existing payload/attachment checks, exact
  `NET_CONNECT` rights check and `dunit_socket_use_grant`. Only after the
  genuine checks succeed, bind the actual sender once. No outside sender can
  rebind it or acquire a grant. ACK the bound authenticated numeric sender.
- Preserve the exact existing trust environment and sealed CA checks, OpenSSL
  no-config prepare before WebKit initialization, actual GIO DB installation
  before selecting or using the queued grant, scope2 datagram denial, bounded
  TCP readiness, exact `WNGN` role/core ACK schema and failure/cleanup behavior.
  Fixed selected developer startup diagnostics report actual stages only.

No hardcoded PID 1 or 2 routing, fake Unix identity, weakened TLS/CA, generic
PID/FD registry or grant transfer, new environment, syscall or public ABI.
UI/Web retain native network denial. The actual kernel direct-child capability
contract and supervisor's authenticated selected-role acceptance remain intact.

## Independent exact code controls

- Actual common native WPE C++23 `UnifiedSource-NetworkProcess-12.cpp` compiled
  with the exact current selected graph, genuine generated headers and all
  unchanged real unity sources. The isolated depfile proves the corrected
  Network startup/main/new identity header and genuine unchanged Session TU
  were selected. Actual main graph object subsequently rebuilt and all three
  selected static role ELFs passed the unchanged strict Dunit ELF checker.
- `network-supervisor-identity-control.cpp` tests the exact production identity
  helper, including positive 1/2/non1/full-u32 range, malformed strings, leading
  zero, overflow, zero/self, wrong sender, one-shot capture and immutable bind.
  Host PASS, and the real native C++20 standalone control includes native
  `GetPid` to reject its actual own PID. This synthetic sender state test does
  **not** itself exercise real kernel grant authentication or ACK.
- Actual native static control ELF is 50,944 B SHA
  `37c6e1cc912a3b294871faa6ee1f77a9b0adc8684b323f74a4cd6386a7b4215c`, unchanged
  strict native ELF checker PASS (x86-64 ET_EXEC, 4 LOAD, 216 symbols), existing
  exact 1 MiB main-stack note PASS. Official no-NIC native QEMU parser fixture
  **exit 0; 4 required, 4 forbidden, zero missing/hits**; actual embedded app
  matched the ELF, actual native self `GetPid` and pure state boundaries passed,
  app exit0 and VFS clean. Separate fresh `build-control.py` replay produced
  byte-identical native parser ELF/object and isolated actual common unity
  ET_REL. Compatibility-only AT_RANDOM, no crypto claim.

## Actual corrected selected Network gate in third native browser guest

The exact corrected selected Network ELF SHA
`a808c6d8aec52a043311efc84bdf5d9c7a79c7dee6b5768cdd827ea75c594fe1` was placed in
the reconciled real static role ISO and executed in QEMU KVM on the separate
native developer lane. Actual raw ordered witness includes:

```
WING-NET-INIT typed-endpoints ready
WING-NET-INIT expected-supervisor pid=2
WING-NET-INIT trust-prepare ready
WING-NET-INIT webkit-initialize returned
WING-NET-INIT trust-install ready
WING-NET-INIT grant-authenticated sender=2
WING-NET-INIT tcp-readiness ready
WING-NET-INIT ack-send accepted
[INIT] WING-COHORT: authentic Network role ACK; selected children ready
WING-NET-INIT actual-session-trust attached
```

This is the actual selected role's trust/authority/startup progress, not the
pure helper emulating an ACK. Actual PID2/child authentication and real
GIO trust/session attachment occurred in the whole native browser guest.
The original strict local page gate still returned exit1: thereafter actual
Web printed `Couldn't open libEGL.so.1: Dynamic loading not supported`, Web
was reaped SIGABRT kind6/-6, Network returned code1, the owner retired the UI,
and all three roles/private endpoints closed. Zero document, resource or
favicon requests/replies; no load commit and no loaded page. The precise Web
upper caller/Network teardown causality is separately investigated, not
inferred from this serial. This source receipt does not contain or activate
the separate CPU EGL startup correction.

Both original full-run failure receipts and exact strict marker inputs are
preserved. Full raw/normalized serial and native parser serial are losslessly
Base64 encoded under `receipts/`; compare exact SHA in `proof.json`. Display
summaries have host path prefixes/trailing whitespace normalized and unrelated
Library identifiers omitted. Do not relax the original whole-browser gate,
claim a successful page, or substitute this bounded Network gate for TLS,
HTTP, visible rendering, input or public site qualification.

## Reproduction

Use the previously built selected native WPE graph and matching exact Dunit
OS/SDK/prefix/runtime. The script accepts the exact upstream preimages/new
path absent or exact corrected postimages, applies a zero-fuzz source patch
only to isolated copies, repeats the host and exact native parser control,
and compiles the actual common selected NetworkProcess unity owner with its
real graph flags and generated headers. No active source/build graph or
system contract modification; no host target-library fallback.

```sh
python3 build-control.py \
    --sdk "$SDK_ROOT" --source "$WPE_SOURCE" --build "$WPE_BUILD" \
    --prefix "$SELECTED_NATIVE_PREFIX" --runtime "$DUNIT_SHARED_RUNTIME" \
    --out "$SDK_ROOT/webkit-native-work/network-pid-control-fresh" \
    --dunit-os "$DUNIT_OS_ROOT"
python3 ../wpe-selected-font-stack/verify-selected-main-stack.py \
    "$SDK_ROOT/webkit-native-work/network-pid-control-fresh/native-control"
```

Run the exact `native-control` under official `tools/qemu_test.py` with the
ordinary explicit SDK terminal fixture `limine_sdk_terminal.conf`, exact
overlay `/app/wing_network_pid_control`, no NIC, and `markers.json` (the
helper state control is not a real grant test). Requalify the complete actual
selected browser with its unchanged strict gate separately after any new
engine changes. The next known blocker is actual CPU-profile eager EGL probe;
fix that independently without a fabricated EGL provider or fake page.
