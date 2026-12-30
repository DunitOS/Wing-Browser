# Native upstream WTF URL witness

This test links the genuine WTF archive from WPE WebKit 2.54.5's previously
qualified JSCOnly native interpreter profile, along with native ICU and
libatomic. It uses reserved example domains as inert strings; it does not
resolve them or perform network requests. There is no substitute URL parser,
WebCore render, TLS, or full page navigation claim.

The actual x86-64 Dunit executable passed at 256 MiB QEMU with trusted local
VirtIO entropy: HTTPS scheme/host/path/query/fragment, default port elision,
relative URL resolution, dot-segment normalization, explicit nondefault HTTP
port and an international domain converted to ASCII IDNA. The program
exited zero with clean VFS handles and zero missing/forbidden markers.
Legacy unqualified syscall diagnostics remain; see proof.json.

Use build.sh with the actual qualified native WTF build directory and the
same ICU/atomic/Dunit SDK libraries as the JSC interpreter witness. The
script extracts the original upstream CMake URL compile flags from the
existing build. Actual compile/link was performed as constituent commands;
a clean full WTF rebuild is not claimed. A generated witness can run in the
existing ordinary local Dunit terminal fixture with markers.json.
