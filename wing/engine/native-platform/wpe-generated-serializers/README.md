# WPE WebKit generated serializers and HTTP header names

This is a reproducible host-generation milestone for the WPE WebKit 2.54.5
source tree, Skia and `USE_GBM=OFF`. It is not a full configured WPE build.
The source archive SHA-256 is recorded in `proof.json`. Use genuine host Ruby
3.3.14 and GNU gperf 3.3 (its upstream test suite passed); Python 3 is required.

`replay.sh WEBKIT_SOURCE_ROOT RUBY_EXECUTABLE GPERF_EXECUTABLE OUTPUT_DIR`
uses upstream WebKit and WebCore preference templates, the real gperf-based HTTP
header generator and both upstream document/frame synchronization generators.
It then invokes the actual split serializer generator for 313 input schemas,
including Skia/WPE additions in CMake order and generated dependencies. The
manifest records the SHA-256 of every schema and each of the 20 serializer
outputs. Two clean runs produced byte-identical complete directory contents
(52 files in the manifest of output files). No required schema is omitted in
this isolated generation profile. The 15 generated Settings/Preferences files
are real upstream output, not substitutes.

`build-probe.sh WEBKIT_NATIVE_WORK GENERATED_REPLAY_DIR` syntax-checks the
genuine GeneratedSerializers.h with the native Dunit C++23 compiler and existing
JSC-only configuration, and compiles/links the real generated HTTP header name
table against native WTF/bmalloc and ICU. The ordinary local witness tests all
100 canonical names plus lower-case ASCII and UTF-16 forms. QEMU x86-64,
256 MiB, NIC disabled: exit 0, clean VFS, all markers satisfied. The first run
printed its pass message across two kernel stdout log records; the replay
matches both records and preserves required exit and VFS markers. The witness
does not exercise network traffic or parse HTTP messages.

Scope: serializer *generation* and header syntax only; the generated serializer
implementation bundles, IPC dispatch, complete WebCore, WPE runtime, external
HTTPS and real page rendering have not been qualified.
