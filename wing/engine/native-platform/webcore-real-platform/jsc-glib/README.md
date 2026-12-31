# Native JavaScriptCore with the GLib event loop

This lane reuses the actual CMake JSCOnly GLib configuration and native WTF
build from the parent directory. No generic-event-loop JSC object was linked.
The native interpreter is the upstream C_LOOP configuration
(`ENABLE_JIT=0`, `ENABLE_WEBASSEMBLY=0`). CMake's separately named
JavaScriptCoreJIT object target still supplies upstream bytecode and LLInt
helpers in that configuration; compiling it does not enable JIT.

From the same authorized target source/sysroot used by the existing build:

```sh
bash configure-wtf-glib.sh /path/to/webkit-native-work /path/to/wtf-glib-build
bash jsc-glib/build-native.sh /path/to/webkit-native-work /path/to/wtf-glib-build /path/to/output
bash jsc-glib/run-native.sh /path/to/dunit-resume /path/to/output
```

The previous GLib-WTF configuration and all target dependency archives must be
provided by the existing native port, not host archives. The incremental
build used at most two Ninja jobs. Original main CMake target completed
1865/1865 actions, helper target 54/54 actions. All 141 JSC archive members and
53 separately linked helper objects are genuine x86-64 ELF relocatables.

The combined witness initializes the native WTF main loop, creates a real JSC
global context, evaluates arithmetic, arrays/JSON, regular expression and a
closure, then invokes JSC from GLib-backed RunLoop dispatch and a one-shot timer
to mutate and verify the same JS global value. Two local Dunit QEMU runs passed
all five required result markers at 256 MiB with no NIC, exit code zero, and
clean process VFS handles. An incremental relink in a separate output directory
recreated the exact same 27,418,592-byte ELF. A clean full CMake recompilation
was **not** repeated.

Both runs report GLib user-database/home warnings and unsupported syscalls.
These are recorded, not silently suppressed. This does not qualify all JSC
features, JIT, Wasm, general graphics, networking, WebCore/DOM, WPE or a page.
See `proof.json` for hashes and test evidence.
