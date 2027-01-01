# Modern Web feature fixture

This development-only, self-contained page probes actual browser features,
rather than assuming compatibility from a User-Agent token. It is not a
replacement for Google, YouTube or any other public site. It neither changes
Wing's User-Agent nor requests additional network or process privileges.

The current selected native Wing proof pins WPE WebKit 2.54.5, truthful Dunit
platform identity, its default WebKit compatibility UA, CPU rendering and
interpreter JavaScriptCore. The previous controlled page exercises fetch,
basic CSS, JavaScript and native input; this fixture extends the coverage:

* CSS Grid and Flexbox are compared by actual element dimensions, positions,
  and computed display value. The samples are visible. A CSS custom property
  must resolve to the expected computed color; Canvas 2D must read back the
  exact pixels just drawn.
* A static ES-module import must succeed. Optional chaining, nullish
  coalescing, Object.fromEntries, Promise.all, async/await, custom elements and
  Shadow DOM exercise actual browser behavior, not API names alone.
* A same-origin Fetch must return the exact bytes in `resource.txt`. A 404,
  altered response, or unsupported Fetch is a failure.
* A real trusted click followed by a trusted A/a key event is a separate
  interaction check. A synthetic DOM event does not meet it.

The table records actual per-feature outcomes. A classic runner reports module
or other missing results after 30 seconds; late results cannot overwrite a
failure. `WING_MODERN_WEB_AUTO_PASS` requires all nine automatic checks;
`WING_MODERN_WEB_INPUT_PASS` additionally requires real interaction.
`WING_MODERN_WEB_AUTO_FAIL` means at least one check failed or never returned.
Without JavaScript the initial pending page never passes. The actual
`navigator.userAgent` is printed as text. WebAssembly, WebGL and MediaSource
API exposure is informational only: their presence does not qualify execution,
media playback or GPU support, and their absence does not alter this fixture's
automatic result.

## Host checks

```sh
node --check probe.js
node --check module-probe.mjs
node --check module-values.mjs
node --test host-test.mjs
```

The host tests use the actual pure JS module and simulated runner inputs to
test pass/fail aggregation, missing module outcomes, Fetch response validation
and trusted-event requirements. They are **not** tests of browser layout,
physical input, real WPE, native ELF, or QEMU. The actual page may be inspected
using an available host browser served on loopback:

```sh
python3 -m http.server 19763 --bind 127.0.0.1 --directory .
```

Open `http://127.0.0.1:19763/` in that host browser. All files are local;
do not expose the HTTP fixture to the Internet. Serve `.mjs` with a
JavaScript MIME type and serve the external CSS and resource bytes unchanged.

## Native verification (pending)

Do not modify the exact historical selected-control or graceful-close local
HTML, peer, manifests, expected hashes or gate. Their original test remains
required. This independent page must be served by its own explicitly approved
controlled same-origin peer in a **new** developer test profile. The existing
isolated peer only accepts its pinned old document and resource; it is not
configured to serve this fixture. Use the existing DunitOS
`tools/qemu_test.py` harness, with the same native role isolation and strict
TLS policy. Bind the new fixture and peer bytes into the new evidence receipt.

Once genuinely built native Wing artifacts and controlled guest-origin
routing are available, navigate to the fixture, sample the actual table and
rendered examples in a QMP capture, click the button and press A, observe both
required titles and actual frame/input evidence, reload and repeat the
checks, and verify clean process retirement separately. Keep the actual
failure outcomes. Only a fresh actual native runtime run can establish the
feature result. Real public-site rendering, HTTPS/TLS, process swaps,
WebAssembly, WebGL, media and persistence need their own independent gates.
