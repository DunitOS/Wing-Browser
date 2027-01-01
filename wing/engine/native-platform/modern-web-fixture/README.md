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

## Native verification status

The independent [controlled HTTPS profile](controlled/README.md) served these
six unmodified resources on a historical sealed developer image. In the first
run, the UI exited with EAGAIN before native SDK connection. On an identical
second boot, initial navigation and F5 reload each passed all nine automatic
checks; native frames were captured and Web, Network and UI retired cleanly.
These runs did not exercise the button + A, public sites, media, or WebAssembly.
See the [positive and negative receipt](controlled/proof-2027-01-01.json).
The original controlled-COOP fixture, certificate policy and gates are unchanged.
