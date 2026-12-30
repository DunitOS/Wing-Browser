#include "include/core/SkCanvas.h"
#include "include/core/SkColor.h"
#include "include/core/SkFont.h"
#include "include/core/SkFontArguments.h"
#include "include/core/SkImageInfo.h"
#include "include/core/SkPaint.h"
#include "include/core/SkPixmap.h"
#include "include/core/SkStream.h"
#include "include/core/SkSurface.h"
#include "include/core/SkTypeface.h"
#include "include/ports/SkFontScanner_FreeType.h"
#include <ft2build.h>
#include FT_FREETYPE_H
#include <array>
#include <cstdio>
#include <cstddef>
#include <cstdint>
extern "C" const unsigned char font_start[], font_end[];
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
int main() {
    constexpr int width=160, height=40, baseline=30, fontSize=20;
    constexpr std::array<SkUnichar,4> chars={65,65,66,937};
    constexpr std::array<SkGlyphID,4> ids={36,36,37,759};
    constexpr size_t bytes=343140;
    if(reinterpret_cast<uintptr_t>(font_end)-reinterpret_cast<uintptr_t>(font_start)!=bytes) return 14;
    auto scanner=SkFontScanner_Make_FreeType();
    auto typeface=scanner->MakeFromStream(std::make_unique<SkMemoryStream>(font_start,bytes,false),SkFontArguments{});
    if(!typeface) return 1;
    for(size_t i=0;i<chars.size();++i) if(typeface->unicharToGlyph(chars[i])!=ids[i]) return 2;
    std::puts("SKIA_NATIVE_TEXT_CMAP_PASS");
    SkFont font(typeface,fontSize);
    font.setEdging(SkFont::Edging::kAlias);
    font.setHinting(SkFontHinting::kFull);
    font.setSubpixel(false); font.setLinearMetrics(false); font.setEmbeddedBitmaps(false);
    font.setForceAutoHinting(false); font.setBaselineSnap(true);
    auto surface=SkSurfaces::Raster(SkImageInfo::MakeN32Premul(width,height));
    if(!surface) return 3;
    auto* canvas=surface->getCanvas();
    canvas->clear(SK_ColorWHITE);
    SkPaint paint; paint.setColor(SK_ColorBLACK); paint.setAntiAlias(false);
    for(size_t i=0;i<chars.size();++i)
        canvas->drawSimpleText(&chars[i],sizeof(chars[i]),SkTextEncoding::kUTF32,8+38*i,baseline,font,paint);
    SkPixmap pixels;
    if(!surface->peekPixels(&pixels)) return 4;
    FT_Library library{};
    if(FT_Init_FreeType(&library)) return 5;
    FT_Face face{};
    if(FT_New_Memory_Face(library,font_start,bytes,0,&face)) return 6;
    if(FT_Set_Pixel_Sizes(face,0,fontSize)) return 7;
    std::array<bool,width*height> expected{};
    unsigned black=0;
    for(size_t i=0;i<chars.size();++i) {
        if(FT_Get_Char_Index(face,chars[i])!=ids[i]) return 8;
        if(FT_Load_Glyph(face,ids[i],FT_LOAD_TARGET_MONO|FT_LOAD_NO_BITMAP|FT_LOAD_IGNORE_GLOBAL_ADVANCE_WIDTH) ||
           FT_Render_Glyph(face->glyph,FT_RENDER_MODE_MONO)) return 9;
        auto& b=face->glyph->bitmap;
        if(b.pixel_mode!=FT_PIXEL_MODE_MONO || b.pitch<0) return 10;
        unsigned n=0;
        for(unsigned y=0;y<b.rows;++y) for(unsigned x=0;x<b.width;++x) {
            if(!(b.buffer[y*b.pitch+(x>>3)]&(0x80>>(x&7)))) continue;
            int px=8+38*static_cast<int>(i)+face->glyph->bitmap_left+static_cast<int>(x);
            int py=baseline-face->glyph->bitmap_top+static_cast<int>(y);
            if(px<0||px>=width||py<0||py>=height) return 11;
            expected[py*width+px]=true; ++n;
        }
        if(!n) return 12;
    }
    FT_Done_Face(face); FT_Done_FreeType(library);
    unsigned mismatches=0;
    for(int y=0;y<height;++y) for(int x=0;x<width;++x) {
        auto c=pixels.getColor(x,y);
        auto target=expected[y*width+x]?SK_ColorBLACK:SK_ColorWHITE;
        if(c==SK_ColorBLACK) ++black;
        if(c!=target) ++mismatches;
    }
    std::printf("SKIA_NATIVE_TEXT black=%u mismatch=%u total=%d\n",black,mismatches,width*height);
    if(!black||mismatches) return 13;
    std::puts("SKIA_NATIVE_TEXT_EXACT_PIXELS_PASS");
    return 0;
}
