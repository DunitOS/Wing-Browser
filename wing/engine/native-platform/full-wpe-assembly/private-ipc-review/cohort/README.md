# Approved private WebKit cohort (first native Wing profile)

## Scope and implementation status

This is an additive source candidate for the existing native Wing profile, not
an enabled transport or a kernel patch. The owner approved a narrow private
channel between WebKit's actual supervised children, without generic FD passing
or additional network privileges. A single WebProcess + NetworkProcess cohort
is the initial scope. No general-packet or sealed-buffer ABI changed.

`PrivateCohort.h` implements the one-shot UI-supervisor lifecycle bookkeeping.
It is intentionally not an authority object: it handles no descriptor, process
lookup, kernel call, or network access. The compile-time assertions in
`contract-compile.cpp` pass the existing Dunit target Clang C++20 with warnings
as errors. No process has been launched on this new path. No full WPE library
or final Wing binary is available.

## Native integration boundary

The existing private AF_UNIX sequenced-packet pair and explicit initial child
inheritance are already proved separately in the published
[private packet witness](../../../gio-private-packet/README.md). Use the same
ordinary launch mechanism, not a new rights-transfer API. The trusted UI
supervisor must own the pre-created private pair before either actual child
starts. It must coordinate selection of exactly one real WebProcessProxy and
one real NetworkProcessProxy before creating the pair. Each endpoint stays
private until selected for the corresponding normal child launch. It must not
be forwarded after launch or exposed as an ambient registry entry. All existing
sandbox, cookie policy, page ownership, storage session, and network authority
checks remain unchanged.

The bookkeeping object is kept exclusively by the owning UI launcher on its
main thread. Before either launch, register both actual core-process IDs.
Use the normal launcher callbacks to confirm the respective child starts.
Identifiers in this class validate the already-authenticated local objects;
they are not authority, tokens, credentials or PID lookup keys. An unexpected
transition permanently retires the cohort. The owner must close any remaining
endpoint, cancel any pending connection reply, and retire the actual child
cohort through the existing process lifecycle. No child is permitted to issue,
rebind, or export endpoints.

## Required upstream WebKit 2.54.5 integration

- `UIProcess/AuxiliaryProcessProxy.cpp`, `UIProcess/Launcher/glib/ProcessLauncherGLib.cpp`:
  coordinate both ordinary selected launches and their genuine completion.
  No general extra FD or external selector should be exposed. A missing
  launch, failure, duplicate request or partial setup must close the cohort.
- `Shared/unix/AuxiliaryProcessMain.cpp` and the respective child startup:
  accept only the endpoint belonging to that child's supervised launch, then
  keep the usual close-on-exec/ownership semantics. Do not recover endpoints
  from arbitrary payloads, PIDs, or environment authority.
- `NetworkProcess/NetworkProcess.cpp:406-450`: preserve the genuine connection
  registration, cookie policy, allowed page and data-store/session checks.
  The connection must use the previously assigned endpoint instead of a
  freshly manufactured handle to send to UI.
- `UIProcess/Network/NetworkProcessProxy.cpp:330-367` and
  `UIProcess/WebProcessProxy.cpp:1232-1240`: the UI control connections
  coordinate readiness within the admitted cohort. A reply is status only,
  never a descriptor or grant. A payload identifier may not select another
  process's endpoint.
- `WebProcess/WebProcess.cpp:1368-1404`: use the actual already-inherited
  endpoint only after successful coordinated registration; keep all cookie
  and network initialization semantics. The Dunit-specific generated message
  schemas must describe readiness rather than the old handle.
- `NetworkProcess/NetworkProcess.messages.in` and
  `WebProcess/Network/NetworkProcessConnectionInfo.serialization.in`:
  require a distinct Dunit bootstrap schema; the ordinary non-Dunit path stays
  unchanged. Do not encode FD integers, use fabricated peer credentials, or
  accept an absent handle as success in the existing protocol.

## Deliberate limit

The initial-only inheritance contract cannot attach a new WebProcess to an
already running NetworkProcess. First profile must terminate the cohort on
member death, replacement, partial initialization, or restart request; recreate
both through the normal supervised launch flow rather than add generic FD
transfer. This is not a complete multi-tab or multiprocess browsing policy.
The full upstream needs coherent lifecycle and schema changes before this
state guard is used. Other attachment-bearing messages still require review.
Existing sealed-memory attachments remain limited to the approved read-only
contract; no additional rights or network authority are inferred.

Full assembly remains separately gated by the mandatory Tasn1 lookup. This
candidate does not change, substitute, or retry that dependency. No full browser
launch, Google page, external HTTPS, or screenshot is claimed.

## Compile-stage reproduction

Run the existing native shared-toolchain's target-cxx driver against
`contract-compile.cpp` with
`-std=c++20 -Wall -Wextra -Werror -fsyntax-only`.
The actual compile-time assertions cover successful launch in both orders,
one-shot admission, invalid role, wrong member, duplicate member/launch,
premature confirmation/admission, permanent retirement and stale callbacks.
They exercise no runtime or security boundary. The final acceptance remains
a genuine whole browser build and startup, with ordinary process provenance
and successful page display.
