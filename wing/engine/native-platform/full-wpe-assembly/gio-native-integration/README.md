# Dunit WPE built-in upstream GIO OpenSSL TLS integration (source-only)

## Why a built-in archive in the current WPE assembly

Current native WPE assembly links selected PIC static GLib/GObject/GIO/GModule archives into the WebKit DSO. A separate `libgioopenssl.so` linked against its own copies of those static archives can create separate GType and extension-point registries; its registration in that separate registry would not establish real TLS support in the registry used by WPE. Do not duplicate GLib or assume a dynamic module can use the current static registry. Do not put an archive in `gio/modules` and expect GIO to dynamically load it. A future ordinary `libgioopenssl.so` installation requires a shared GLib/GObject/GIO/GModule ABI all users actually link against, functioning Dunit dynamic loader and GModule discovery with one registry (upstream module name `libgioopenssl.so`, `g_io_openssl_load/query/unload`), target module directory/correct runtime cache/discovery. A host `gio-querymodules` is not valid for native target DSOs. Those are not current architecture assumptions.

The genuine original upstream glib-networking 2.90.1 static backend has already been tested on trusted private native TLS streams: its registration explicitly called `g_io_openssl_load(NULL)` before the first GIO TLS default selection. The complete regular 15-member archive `libgioopenssl-original-nodebug.a` and independent normalized replay are byte-identical with hash `ab27565eafdf060f67b3bf98e713d3ebaeb321420b496781878913d95c307a98`, prebuilt genuine PIC, no absolute32 relocations. Its remaining absolute64 relocations are ordinary data/relro. The original source SHA256 is `ea95636590098355a05e3027579dba1a9a950b05e456b2488ea03d82e4b6c18a`; original recipe and proofs at Dunit-PB `glib-networking`. Only reuse that exact existing normalized native archive after checking its provenance rather than repeat a per-module guest test.

## Native integration patch

`dunit-gio-static-init.patch` is a source-only Dunit+WPE change to original WPE WebKit 2.54.5 `Source/WebKit/Shared/WebKit2Initialize.cpp` and `Source/WebKit/PlatformWPE.cmake` (dry-run only). Real `InitializeWebKit2()` is called by WPE UI API `webkitInitialize()` and `API::Object`, and by all auxiliary process entry points before constructing/initializing their process. Register the actual static backend exactly once per process before WebKit creates TLS-dependent sessions or objects. This reuses the same imported GLib/GIO targets as WebKit, not a second registry; no forced backend environment override. If an external application independently caches a TLS backend before calling WebKit, this patch does not change that selection.

Stage the existing verified PIC archive at `/system/lib` (not a discoverable DSO) using `stage-existing-pic-backend.sh` and add it to the explicitly selected native dependency build prefix alongside the eventual PIC OpenSSL 3.5.10 `libssl.a`, `libcrypto.a`. Pass the named archive and independently recorded actual PIC OpenSSL artifact hashes to WPE configure:

```sh
bash stage-existing-pic-backend.sh "$RESUME_DIR" "$BACKEND_STAGE"
# In the already authorized combined native dependency stage select the existing archive:
# $DUNIT_WPE_PREFIX/system/lib/libgioopenssl.a
# Also select the real PIC OpenSSL archives there, never the older non-PIC originals.
# Full WPE build receives these additional CMake arguments after applying the patch:
# -DDUNIT_GIO_OPENSSL_ARCHIVE="$DUNIT_WPE_PREFIX/system/lib/libgioopenssl.a"
# -DDUNIT_GIO_OPENSSL_SSL_SHA256="$QUALIFIED_PIC_SSL_SHA256"
# -DDUNIT_GIO_OPENSSL_CRYPTO_SHA256="$QUALIFIED_PIC_CRYPTO_SHA256"
```

The patch requires exact PIC backend archive and original native GLib ABI fingerprints, plus the explicitly provided actual PIC OpenSSL archive fingerprints. It preserves all existing required upstream WPE build/configuration gates; not a substitute for any mandatory dependency. The archive is private to the WebKit target and all referenced GLib target names are the actual existing FindGLib imported targets. OpenSSL is directly named from the same selected native dependency directory, never a host or unspecified fallback.

Certificate verification, X509 default trust path selection, hostname validation, entropy and network/permission policy remain unchanged. Actual default browser trust still requires the ordinary authorized trusted CA store for OpenSSL's configured `/system/etc/ssl` paths; the prior private CA fixture is not a production trust store. No external traffic or new native guest test has run. The new shared WPE whole link and native process/TLS runtime are not verified; `proof.json` records exact archive, source and dry-run metadata, not success of full WebKit.
