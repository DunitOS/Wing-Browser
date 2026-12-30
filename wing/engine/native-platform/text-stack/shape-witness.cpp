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
#include <harfbuzz/hb.h>
#include <harfbuzz/hb-ot.h>
#include <harfbuzz/hb-icu.h>
#include <unicode/ubidi.h>
#include <unicode/uscript.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>

extern "C" const unsigned char font_start[], font_end[];
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

int main() {
    constexpr size_t bytes=343140;
    constexpr int width=128,height=48,fontSize=20,originX=20,baseline=30;
    if(reinterpret_cast<uintptr_t>(font_end)-reinterpret_cast<uintptr_t>(font_start)!=bytes) return 1;

    // "A SALAM B", with the Arabic word comprised of seen, lam, alef, meem.
    const UChar line[]={0x41,0x20,0x633,0x644,0x627,0x645,0x20,0x42};
    UErrorCode status=U_ZERO_ERROR;
    UBiDi* bidi=ubidi_openSized(8,3,&status);
    if(U_FAILURE(status)||!bidi) return 2;
    ubidi_setPara(bidi,line,8,UBIDI_LTR,nullptr,&status);
    if(U_FAILURE(status)||ubidi_countRuns(bidi,&status)!=3||U_FAILURE(status)) return 3;
    int32_t start=0,len=0;
    if(ubidi_getVisualRun(bidi,0,&start,&len)!=UBIDI_LTR||start!=0||len!=2) return 4;
    if(ubidi_getVisualRun(bidi,1,&start,&len)!=UBIDI_RTL||start!=2||len!=4) return 5;
    const int32_t rtlStart=start,rtlLen=len;
    if(ubidi_getVisualRun(bidi,2,&start,&len)!=UBIDI_LTR||start!=6||len!=2) return 6;
    ubidi_close(bidi);
    if(uscript_getScript(line[rtlStart],&status)!=USCRIPT_ARABIC||U_FAILURE(status)) return 7;
    std::puts("WING_TEXT_ICU_BIDI_PASS");

    uint16_t units[8];
    for(size_t i=0;i<8;i++) units[i]=static_cast<uint16_t>(line[i]);
    hb_blob_t* blob=hb_blob_create(reinterpret_cast<const char*>(font_start),bytes,HB_MEMORY_MODE_READONLY,nullptr,nullptr);
    hb_face_t* face=hb_face_create(blob,0);
    hb_font_t* hbfont=hb_font_create(face);
    hb_ot_font_set_funcs(hbfont);
    hb_font_set_scale(hbfont,fontSize*64,fontSize*64);
    hb_buffer_t* buffer=hb_buffer_create();
    hb_buffer_set_unicode_funcs(buffer,hb_icu_get_unicode_funcs());
    hb_buffer_add_utf16(buffer,units,8,rtlStart,rtlLen);
    hb_buffer_set_direction(buffer,HB_DIRECTION_RTL);
    hb_buffer_set_script(buffer,HB_SCRIPT_ARABIC);
    hb_buffer_set_language(buffer,hb_language_from_string("ar",2));
    hb_shape(hbfont,buffer,nullptr,0);
    unsigned count=0,posCount=0;
    auto* info=hb_buffer_get_glyph_infos(buffer,&count);
    auto* pos=hb_buffer_get_glyph_positions(buffer,&posCount);
    constexpr uint32_t expectedIds[]={1142,3255,3182},expectedClusters[]={5,3,2};
    if(!info||!pos||count!=3||posCount!=3) return 8;
    SkGlyphID glyphs[3];
    SkPoint positions[3];
    int pen=0;
    for(unsigned i=0;i<count;++i) {
        if(info[i].codepoint!=expectedIds[i]||info[i].cluster!=expectedClusters[i]||
           pos[i].x_advance!=771||pos[i].y_advance||pos[i].x_offset||pos[i].y_offset) return 9;
        glyphs[i]=static_cast<SkGlyphID>(info[i].codepoint);
        positions[i]=SkPoint::Make((pen+32)/64,0);
        pen+=pos[i].x_advance;
    }
    std::printf("WING_TEXT_HB_SHAPING_PASS version=%s glyphs=%u advance=%d\n",hb_version_string(),count,pen);
    hb_buffer_destroy(buffer); hb_font_destroy(hbfont); hb_face_destroy(face); hb_blob_destroy(blob);

    auto scanner=SkFontScanner_Make_FreeType();
    auto typeface=scanner->MakeFromStream(std::make_unique<SkMemoryStream>(font_start,bytes,false),SkFontArguments{});
    if(!typeface) return 10;
    SkFont font(typeface,fontSize);
    font.setEdging(SkFont::Edging::kAlias);
    font.setHinting(SkFontHinting::kFull);
    font.setSubpixel(false); font.setLinearMetrics(false); font.setEmbeddedBitmaps(false);
    font.setForceAutoHinting(false); font.setBaselineSnap(true);
    auto surface=SkSurfaces::Raster(SkImageInfo::MakeN32Premul(width,height));
    if(!surface) return 11;
    auto* canvas=surface->getCanvas();
    canvas->clear(SK_ColorWHITE);
    SkPaint paint; paint.setColor(SK_ColorBLACK); paint.setAntiAlias(false);
    canvas->drawGlyphs(glyphs,positions,SkPoint::Make(originX,baseline),font,paint);
    SkPixmap pixels;
    if(!surface->peekPixels(&pixels)) return 12;

    // Independent FreeType raster path uses the shaped glyph IDs and the same
    // integer baseline positions, not pixels obtained from Skia.
    FT_Library library{};
    if(FT_Init_FreeType(&library)) return 13;
    FT_Face ftface{};
    if(FT_New_Memory_Face(library,font_start,bytes,0,&ftface)) return 14;
    if(FT_Set_Pixel_Sizes(ftface,0,fontSize)) return 15;
    std::array<bool,width*height> expected{};
    for(unsigned i=0;i<count;++i) {
        if(FT_Load_Glyph(ftface,glyphs[i],FT_LOAD_TARGET_MONO|FT_LOAD_NO_BITMAP|FT_LOAD_IGNORE_GLOBAL_ADVANCE_WIDTH) ||
           FT_Render_Glyph(ftface->glyph,FT_RENDER_MODE_MONO)) return 16;
        const auto& b=ftface->glyph->bitmap;
        if(b.pixel_mode!=FT_PIXEL_MODE_MONO||b.pitch<0) return 17;
        unsigned n=0;
        for(unsigned y=0;y<b.rows;++y) for(unsigned x=0;x<b.width;++x) {
            if(!(b.buffer[y*b.pitch+(x>>3)]&(0x80>>(x&7)))) continue;
            const int px=originX+static_cast<int>(positions[i].x())+ftface->glyph->bitmap_left+static_cast<int>(x);
            const int py=baseline-ftface->glyph->bitmap_top+static_cast<int>(y);
            if(px<0||px>=width||py<0||py>=height) return 18;
            expected[py*width+px]=true; ++n;
        }
        if(!n) return 19;
    }
    FT_Done_Face(ftface); FT_Done_FreeType(library);
    unsigned black=0,mismatches=0;
    for(int y=0;y<height;++y) for(int x=0;x<width;++x) {
        const auto c=pixels.getColor(x,y);
        const auto target=expected[y*width+x]?SK_ColorBLACK:SK_ColorWHITE;
        if(c==SK_ColorBLACK) ++black;
        if(c!=target) ++mismatches;
    }
    std::printf("WING_TEXT_SKIA black=%u mismatch=%u total=%d\n",black,mismatches,width*height);
    if(!black||mismatches) return 20;
    std::puts("WING_TEXT_STACK_EXACT_PIXELS_PASS");
    return 0;
}
