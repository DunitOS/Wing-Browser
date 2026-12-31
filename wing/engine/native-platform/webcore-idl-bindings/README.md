# Genuine WebCore JavaScript binding generation (compile preparation)

WPE WebKit 2.54.5, native Dunit x86-64 development profile from
`../webcore-real-platform`. This is the upstream production non-Apple IDL
pipeline for the isolated feature profile, not a fully configured WPE build.

Replay after generating the real coherent CSS/property headers and profile:

```sh
python3 generate.py "$WEBKIT_NATIVE_WORK/wpewebkit-2.54.5/Source/WebCore" "$COHERENT_OUTPUT" "$BUILD_A"
python3 generate.py "$WEBKIT_NATIVE_WORK/wpewebkit-2.54.5/Source/WebCore" "$COHERENT_OUTPUT" "$BUILD_B"
python3 compare.py "$BUILD_A" "$BUILD_B"
```

The scripts take the actual production WebCore CMake IDL lists and call
upstream `preprocess-idls.pl` and `generate-bindings.pl`. Two independent
runs succeeded: 1,732 input IDLs; 1,620 supplemental dependency targets;
1,620 JS headers and 1,621 JS implementation files. Of 3,256 output and
inventory files, 3,255 are byte-identical; the remaining dependency file
is identical after replacing its generated output directory. In particular
`JSDOMWindow.h`, `JSNode.h` and `JSCustomElementRegistry.h` are no longer
missing. See `generation-proof.json` for hashes.

These are genuinely generated sources, not stand-in headers. This change
only records generation and reproduction; it does not claim DOM linking,
JavaScript binding runtime, a native web page, or network readiness.

## WebCore JS builtins

The production CMake list contains 17 source inputs. Run
`python3 generate-builtins.py "$WEBKIT_NATIVE_WORK/wpewebkit-2.54.5/Source/WebCore" "$BUILTINS_OUTPUT"`
to invoke the genuine JavaScriptCore generator for each source and the shared
wrappers, including `WebCoreJSBuiltins.h`. Two independent runs produced all
38 files byte-identically; `builtins-proof.json` records their hashes. The
exact IDL language define `LANGUAGE_JAVASCRIPT` was also included in the
successful second pair of IDL-generation runs, with unchanged key JS hashes.
