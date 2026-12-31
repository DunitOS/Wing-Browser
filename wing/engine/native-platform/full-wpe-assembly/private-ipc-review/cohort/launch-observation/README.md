# Observe the selected native process lifecycle

This candidate delta applies AFTER `upstream-launch/deferred-proxy-selection.patch` from Wing main b64e9ce21b9386c64ae58e7a673b31c7e1ab4d2e. The five patched preimages are pinned in `selection-base.sha256`. It adds no new process creation or connection mechanism.

The selected WebProcessProxy and NetworkProcessProxy each retain a weak reference to the same guard, owned by their exact typed selector. The existing AuxiliaryProcessProxy::connect reports an actual launch attempt. Only the ordinary successful ProcessLauncher callback, whose launcher and control connection match the proxy, records confirmation. Invalid identifiers, launch failure, ordinary termination, shutdown and destruction retire the guard. The observer never grants authority, admits a connection, sends an IPC message, exposes a descriptor, or changes any network, cookie, sandbox or process isolation check. The unselected proxy path has no live observer.

A future native launcher still has to arrange the private endpoints, session registration, actual cohort-wide teardown and status-only handshake. The selector is not called by production launch code. Retirement here records the failure; it is not itself child teardown. This source delta is not automatically applied by the normal build.

## Verified
- Existing selector delta applied to the pinned upstream source and all five new preimage hashes checked.
- The new delta dry-applies to all five files.
- Actual shared/weak guard ownership, retirement on failure, stale callbacks, both launch orders and one-shot admission tested using the pure guard (host executable).
- Both the existing compile-time guard and the new ownership check pass the Dunit target C++20 syntax check with warnings as errors.

## Not verified
No full WPE configuration, compilation of the five affected upstream translation units, child execution, endpoint passing, browser page or public network access is claimed. The previously recorded full WPE configuration blocker remains. Do not promote this candidate into the production engine before full validation.
