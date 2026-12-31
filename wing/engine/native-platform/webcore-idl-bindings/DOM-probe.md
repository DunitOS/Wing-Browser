# Full upstream DOM translation-unit boundary

The previously missing JS wrapper interfaces are genuine upstream output.
The initial probe includes actual AT-SPI headers and the older private
JavaScriptCore declarations used in the existing compile-only native
profile. The subsequent coherent probe substitutes the new GLib JSC
private header root at exactly the existing include position, avoiding
accidental shadowing of WebCore's configuration header, and uses the
upstream generated WebCore builtin wrappers.

These are isolated translation-unit compilation witnesses, not a linked
WebCore library and not native page rendering. No old JSC runtime is
linked and no WebKit bridge or placeholder is used.

Replay on the existing native probe workspace, with fresh probe output directories:

```sh
R=$(realpath dunit-resume)
C="$R/webcore-real-platform-work"
WC="$R/webkit-native-work/wpewebkit-2.54.5/Source/WebCore"
D="$R/webcore-idl-bindings-work"
python3 generate.py "$WC" "$C" "$D/exact-generated"
python3 generate-builtins.py "$WC" "$D/builtins"
bash probe-coherent.sh "$R" "$D"
python3 record-dom-proof.py "$D"
```

All compiled objects are checked as x86-64 ET_REL with hashes in
`dom-proof.json`. A compile error is not marked as a successful module.

Initial objects: Node 221,896 bytes, ContainerNode 150,600 bytes,
HTMLDocument 92,024 bytes. Document and Element required real
WebCoreJSBuiltins.h, now generated. The coherent Node object was
byte-identical to the initial object (SHA-256
85c6ea257d2b4e380191c6e7a502bbb3f5942d6d6302e09f42129d7a497de3f6).

With actual builtins present, Document proceeded to a new dependency
include (`libxml/tree.h`). The native staged libxml2 header root is
provided explicitly in the third independent probe:

```sh
bash probe-document-xml.sh "$R" "$D"
```

Coherent ContainerNode output also matched its initial object
byte-for-byte (SHA-256
934ba163a046457fb6dd887447b01a9a825a0644501190238a92f5470e50a532).

The native libxml2 include corrected the first XML header boundary.
Document.cpp then progressed through its line 470 to the genuine
`XSLStyleSheet.h` requirement for `libxslt/transform.h`. At that point, no native
libxslt include root or archive was staged in the workspace.
Upstream WPE enables XSLT by default and requires LibXslt >=1.1.13;
this was a real port dependency. The witness does not disable
XSLT or use host libxslt headers.

The coherent Element.cpp compile succeeded without upstream source edits:
722,664-byte x86-64 ET_REL, SHA-256
ab5dd8d3b87a7ba0a858e378fbbec21f99832d43ebd89d4ba59642a7a765016a,
with an empty compiler log. The three original DOM units Node,
ContainerNode and Element therefore compile in the same genuine
header-based platform profile. Their successful compilation is not
evidence of a linked Document tree or actual rendering.

Coherent HTMLDocument also compiled, byte-identical to the initial
92,024-byte native object (SHA-256
449462836ed7fa4f9c00b1dbb5ac74af2a2650c94f291b3065bce08398d29746).
The native probe thus qualifies four unchanged translation units
(Node, ContainerNode, Element and HTMLDocument) at compile-only scope.

A separate native libxslt cross-build stage became available after the
earlier missing-header boundary. The installed real libxslt/transform.h
is used only for the next standalone compile probe, not native runtime
link or qualification:

```sh
bash probe-document-xslt.sh "$R" "$D"
```

Final Document.cpp compile with this genuine libxslt header stage
completed (exit 0, empty compiler log), with an unchanged upstream
translation unit and 1,452,840-byte x86-64 ET_REL (SHA-256
aa8020c354efa5e01d53093f9bd3c747f30e775e378216253900b07cecb4fcc9).
All five requested full DOM units now compile; this does not demonstrate
a complete WebCore link, live DOM, page layout, native JavaScript binding
runtime, or a displayed webpage.
