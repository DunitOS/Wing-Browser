# Upstream WPE 2.54.5: deferred real-proxy selection

This is a source-only delta for the first native Dunit Wing cohort. It is
additive to the approved guard in the parent directory. The patch targets the
actual WPE 2.54.5 UI process sources, and is not automatically applied to the
normal engine build. All five existing upstream inputs are pinned by
`upstream.sha256`. Dry application to the exact source tree succeeds for all
seven files. The full runtime compilation and guest startup are not verified.

## Why this change is needed

The stock creation order is not guaranteed:

- `WebProcessPool::createWebPage` can construct an unlaunched dummy or launch
  a web process immediately. `createNewWebProcess` constructs and launches the
  actual process before queuing initialization.
- `WebsiteDataStore::networkProcess` lazily constructs or shares an existing
  NetworkProcessProxy. Its constructor calls `connect()` immediately and sends
  network creation parameters. Other data-store calls can cause this launch
  before the first page.
- A speculative WebProcess may have no store; a worker, prewarmed process,
  older NetworkProcess or independently restarted process must not be used as
  a member of a newly prepared private pair.
- The web child requests its network connection during
  `WebProcess::setWebsiteDataStoreParameters`, before page loading. It needs
  real session setup and cookie/page authorization; the existence of an
  endpoint is not sufficient.

## What this delta changes

- Split the actual WebProcessProxy launch logic from construction while
  retaining the previous LRU/cache and launch behavior of the ordinary public
  factory. The private Dunit-only factory creates a selected non-prewarmed
  proxy with the actual data store, without calling `connect()`.
- Split the actual NetworkProcessProxy native construction and launch steps.
  The normal factory still starts immediately and performs its actual
  initialization, assertions, registration and observer setup. The private
  native selection factory does not start or register a network proxy.
- Include the approved pure cohort guard in the actual WebProcessPool
  translation unit and introduce an internal typed selector. It can only
  select a single pair of real, unlaunched proxies, retaining the actual store
  and using their core identifiers as consistency checks. It refuses already
  present network processes and live/speculative non-dummy web proxies.
  It is not a public application API, no process launches on this path yet.
- Ordinary non-Dunit creation remains unchanged in behavior. No generic FD
  handling, kernel API, permission, sandbox, site isolation, cookie policy,
  session behavior or network rights changed.

The separate native launcher must next establish its private pair through
already permitted initial child inheritance, bind the actual successful
launch callbacks, and update the status-only bootstrap schema coherently.
The selection object deliberately cannot hand out descriptors or launch on
its own. A late web member or independent network replacement must not inherit
the old cohort. Once a cohort is retired, tear down both members via existing
lifecycle instead of reopening it.

Direct integration of selected proxies, child endpoints and schema has not
yet been performed. The patch is not a working IPC transport. CMake full
WebKit remains blocked at mandatory Tasn1 lookup independently of this work.

## Review and reproduction

From the exact WPE 2.54.5 tree:

    sha256sum -c <candidate>/upstream.sha256
    patch --dry-run -p1 < <candidate>/deferred-proxy-selection.patch

Do not apply only part of the future native launch/registration changes and
claim a functioning page. The acceptance test is the actual full Wing build
and local native browsing, not this source delta.
