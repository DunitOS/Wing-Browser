# Native ordinary dependency discovery audit

The existing strict WPE target build cache is x86_64 Dunit with WPEPlatform
headless enabled and legacy API, Wayland/DRM, video, WebGL, GTK/ATK, GStreamer,
XSLT, JPEG XL, AVIF, LCMS, WOFF2 and several other optional facilities disabled.
This audit did not run the full WebKit configure/build or change that profile.

The native merged dependency stage already contained GLib/GIO/Object/Module/
Thread 2.90.3; HarfBuzz/ICU companion 15.2.0; ICU 79.1; libjpeg-turbo 3.2.2;
Epoxy 1.5.10; LibGcrypt 1.12.5 and libgpg-error 1.62; libsoup 3.8.2;
xkbcommon 1.13.2; libxml2 2.15.4; PNG 1.6.59; SQLite 3.55.0; WebP and demux
1.6.0; zlib 1.4; FreeType 2.15.0 (pkg-config uses library ABI 26.7.20);
Fontconfig 2.19.0; Expat 2.11.0; nghttp2 1.72.0; PSL 0.23.3; OpenSSL 3.5.10.
Separate libwpe native recipe already exists; legacy WPE API was disabled in
that profile. Existing per-package evidence is narrow; discovery does not
establish full engine or socket behavior.

Skia's upstream `USE_SKIA_ENCODERS` defaults ON and its target additionally
requires `WebP::mux`. This was genuinely absent from the merged stage, so the
new libwebpmux 1.6.0 candidate supplies it. The isolated overlay combines the
existing native stage and new candidate without mutating either shared tree.
The ordinary standalone CMake discovery project found every requested family
(16 library families plus Threads, 27 imported targets), and 29 static
pkg-config modules resolve. `archive-audit.json` checks every member of 32
relevant archives for x86-64 ET_REL and records their exact digests.

See `cmake-discovery-final.log`, `pkg-discovery.txt`, `archive-audit.json`,
`discovery-probe/CMakeLists.txt`, `discovery-probe/toolchain.cmake`, and the PB
candidate's native proof. Compilation/metadata witnesses are not equivalent
to the full native WPE/WebCore link or real page rendering. Existing socket
facade integration is a separate task; no rights or permissions were changed.
