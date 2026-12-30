#include "include/codec/SkPngDecoder.h"
#include "include/codec/SkJpegDecoder.h"
#include "include/core/SkData.h"
#include "include/core/SkImageInfo.h"
#include <array>
#include <cstdio>
#include <cstring>
#include "fixtures.h"

__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

int main() {
    SkCodec::Result result;
    auto png = SkPngDecoder::Decode(SkData::MakeWithoutCopy(png_bytes, sizeof(png_bytes)), &result);
    if (!png || result != SkCodec::kSuccess || png->dimensions().width() != 7 || png->dimensions().height() != 5) return 1;
    auto pi = SkImageInfo::Make(7, 5, kRGBA_8888_SkColorType, kUnpremul_SkAlphaType);
    std::array<unsigned char, 140> rgba{};
    if (png->getPixels(pi, rgba.data(), 7*4) != SkCodec::kSuccess) return 2;
    if (std::memcmp(rgba.data(), png_expected, rgba.size()) != 0) {
        for (size_t i=0; i<rgba.size(); ++i)
            if (rgba[i]!=png_expected[i]) {std::printf("SKIA_PNG_PIXEL_MISMATCH %zu %u %u\n",i,rgba[i],png_expected[i]); break;}
        return 3;
    }
    std::puts("SKIA_PNG_RGBA_140_BYTES_PASS");

    auto jpeg = SkJpegDecoder::Decode(SkData::MakeWithoutCopy(jpeg_bytes, sizeof(jpeg_bytes)), &result);
    if (!jpeg || result != SkCodec::kSuccess || jpeg->dimensions().width()!=16 || jpeg->dimensions().height()!=16) return 4;
    auto ji=SkImageInfo::Make(16, 16, kRGBA_8888_SkColorType,kOpaque_SkAlphaType);
    std::array<unsigned char,1024> rgb{};
    if (jpeg->getPixels(ji,rgb.data(),16*4)!=SkCodec::kSuccess) return 5;
    for (size_t i=0; i<rgb.size(); i+=4) {
        if (rgb[i]!=93 || rgb[i+1]!=93 || rgb[i+2]!=93 || rgb[i+3]!=255) {
            std::printf("SKIA_JPEG_PIXEL_MISMATCH %zu %u %u %u %u\n",i/4,rgb[i],rgb[i+1],rgb[i+2],rgb[i+3]); return 6;
        }
    }
    std::puts("SKIA_JPEG_GRAY_256_PIXELS_PASS");
    std::puts("SKIA_IMAGE_CODECS_NATIVE_PASS");
    return 0;
}
