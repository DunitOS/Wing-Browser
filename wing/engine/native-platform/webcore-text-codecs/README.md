# Native PAL streaming text codecs and real ICU converter data

This is nine unchanged upstream PAL translation units from WPE WebKit
2.54.5, built against the native Release C++23 WTF ABI: EncodingTables,
TextCodec, TextCodecUTF8, TextCodecUTF16, TextCodecLatin1, TextCodecCJK,
TextCodecSingleByte, TextCodecUserDefined and TextCodecReplacement.
The witness calls actual upstream codec registration callbacks and their
codec instances; it is not the full TextEncodingRegistry nor
TextResourceDecoder/HTML integration.

The previous reduced ICU data profile lacked the actual conversion
tables. In the first local synthetic fixture, CJK table initialization
failed upstream's unchanged jis0208() count assertion. The failing ELF
faulted at the corresponding UD2; it was not treated as passing.
The correction retains the prior 35 release data entries plus all 190
actual .cnv converter resources from the exact ICU 79.1 release package
(225 entries, 7.8 MiB). icupkg dependency checking remains enabled.
No WebKit source, assertion or system limit was changed. The new witness
explicitly opens real EUC-JP, Big-5, windows-949 and gb18030 converters
before exercising the unchanged PAL table construction.

Run `bash build.sh WEBKIT_NATIVE_WORK OUTPUT_DIR` with the native
workspace, its proven ICU libraries, original ICU release data package
and previous base profile. The script checks both input hashes and
the resulting profile SHA256, then assembles the actual little-endian
data under its upstream ELF symbol, compiles all nine source units
and links a genuine x86-64 Dunit executable.

The witness verifies 15 ordinary encoding fixtures through all possible
two-chunk split positions and byte-exact encoding: UTF-8, UTF-16LE/BE,
Windows-1252, Shift_JIS, EUC-JP, ISO-2022-JP, EUC-KR, Big5, GBK,
GB18030, IBM866, KOI8-U, Windows-1253 and x-user-defined. It also checks
ordinary BOM stripping and the replacement codec. Unicode samples
include Cyrillic, Japanese, Chinese, Korean, Greek and supplementary
characters. No external input or network access.

There were 262 checks in each successful native QEMU run (256 MiB,
NIC disabled, exit zero and clean VFS). All nine source objects,
the witness, actual ICU data archive, data package and final ELF
match byte-for-byte on the clean replay. Unsupported brk/gettid
attempts remain in the serial output. The native source compiler
also emits upstream character-conversion warnings; no broad claim
about arbitrary malformed inputs or full ICU data is made.

This is genuine PAL text decoding/encoding and a larger real ICU data
profile, not an HTML document, full WebCore, WPE runtime or website.
