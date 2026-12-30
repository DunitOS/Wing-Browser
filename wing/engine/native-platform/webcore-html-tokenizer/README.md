# Upstream WebCore HTML tokenizer
Native local witness of the actual WPE WebKit 2.54.5 HTMLTokenizer and its
HTMLInputStream/SegmentedString, entity search, and authentic upstream names
and entity table generators. The witness tokenizes a trusted synthetic
complete HTML snippet, checking DOCTYPE, lowercase tag name, decoded
attribute, character content, end tag, comment, EOF. It does not parse a DOM,
apply CSS, execute page script, or launch a full WebKit process.
A deliberately isolated copy of HTMLParserOptions makes the upstream default
constructor inline with exactly the original four false booleans and 512
depth. The generator verifies the original values before preparing the
isolated copy. No DOM constructor TU is linked; no upstream source is modified.
The uncalled tree-builder approximation is dead-stripped, not replaced.
Reproduce by placing this directory beside the pinned native
webkit-native-work and env.sh and running build-native.sh. Run the resulting
tokenizer-witness in an ordinary local Dunit terminal fixture, QEMU 256 MiB,
NIC disabled, using markers.json. Proven hashes and serial output in proof.json.
