# Native bundled Skia PNG/JPEG
This fixture exercises the exact WPE WebKit 2.54.5 bundled Skia CPU archive
(the same digest as the earlier qualified raster profile), with native
libpng, libjpeg and zlib. It calls SkPngDecoder and SkJpegDecoder directly,
then decodes via SkCodec::getPixels to RGBA. Synthetic PNG 7×5 with varied
alpha is compared byte-for-byte, and a synthetic uniform 16×16 grayscale
JPEG is checked for all 256 RGBA pixels. No external images or network.
This verifies two native image-codec paths, not WebCore ImageDecoder,
a full browser, animated media, or arbitrary web input.

Reproduce in the established native workspace beside webkit-native-work:
generate-fixtures.py uses Python/Pillow to create the synthetic fixture
(header checked in). Run link-native.sh after completing the pinned
Skia CPU profile, then run codec-witness in an ordinary local QEMU
Dunit terminal fixture, 256 MiB with no NIC, using markers.json.
See proof.json for pinned digests and actual result.
