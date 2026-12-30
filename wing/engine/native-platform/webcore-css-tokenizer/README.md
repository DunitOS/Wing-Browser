# Native upstream WebCore CSS tokenizer
This narrow native lexical profile compiles actual WPE WebKit 2.54.5
CSSTokenizer, CSSTokenizerInputStream, CSSParserToken lexical methods and
CSSUnits. An isolated source overlay separates the exact original lexical
predicates and retains all generated-keyword-dependent semantic methods
verbatim in a separate TU, not linked by this witness. It declares only
the two genuine opaque enum types (verified against upstream generators).
No fabricated CSS tables, replacement semantics, host engine or altered
upstream checkout. This does not qualify property grammar, CSSOM, style
resolution, DOM, or layout.

The witness processes a trusted ordinary CSS rule and checks all 21 token
kinds plus identifiers, hash id, quoted string, function, exact numerical
units and block boundaries. Run build-native.sh in the established native
workspace beside webkit-native-work, then run css-tokenizer-witness in
an ordinary native QEMU Dunit terminal fixture, 256 MiB, NIC disabled,
with markers.json. See proof.json.
