# Fresh media dependency controls (developer-only, offline)

Source-only test witnesses for the independently built candidate in
../../independent-fresh-dependency-controls.md. Do not patch the previous
historical media inventory, release packaging, or old audio owner gates.
These test applications require no private launch grants or GPU.

Use Dunit-PB cf58ffbecd3b6bd914c2831d42112bf146d9369e; its original
openssl/tests/openssl_witness.c and libsoup/tests/soup_tls_pipe_witness.c
(including original disposable local certificate generator) remain unchanged.
The parser-local.c test derives from
gstreamer-core/experiments/wpe-media-components/playbin.c (input SHA256
e4e4276a3cd488e00ea71112fa4c6b83bbee041fe8cb50197912e5ead14dd509),
keeps independent sample checks, and explicitly inserts and counts real
VP9 and Opus parser output. Use the same exact synthetic five input files
from webm-av/proof.json. No copyright media or real network input required.
The PCM test preserves the endpointless branch of pcm-client/native_lease_fixture.c,
not its separately authorized private lease/device path.

With an independently verified fresh target-only prefix, native compiler-rt
and actual SDK, compile parser-local.c using libgstcodecparsers, gstopusparse,
gstvideoparsersbad, GStreamer core/base/audio/video/app and actual static
VPX/Opus/Matroska/plugin closure. Compile pcm-endpointless.c with the genuine
new libwing-pcm-sink and static app/corecomponents. Link strict native ET_EXEC,
audit actual archive maps, native runtime and no host paths. Do not accept
an ordinary GCC runtime search into host libgcc.a. The original OpenSSL and
Soup witnesses are linked against the coherent fresh OpenSSL pair and actual
static GIO backend, native libsoup and target dependency closure. Keep all
strict runtime trust/hostname/negative checks: no public socket or trust bypass.
The actual detailed verified input/output build recipes are retained in the
separate proof capsule named in the independent report.

Run all four actual applications in the official stock QEMU harness using
markers.json, trusted entropy and **no NIC**, and independently verify each
actual PID/zero exit/VFS. Native parser packets plus decoded pixel/PCM checks
are not Wing playback or a replacement for the genuine MSE/owner/HDA goals.
