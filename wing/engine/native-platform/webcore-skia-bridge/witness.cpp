#include "config.h"
#include "Color.h"
#include "ColorSpaceSkia.h"
#include "FloatRect.h"
#include "FloatRoundedRect.h"
#include "IntRect.h"
#include "AffineTransform.h"
#include "TransformationMatrix.h"
#include <wtf/MainThread.h>
#include <wtf/text/StringView.h>
#include <skia/core/SkCanvas.h>
#include <skia/core/SkColor.h>
#include <skia/core/SkColorSpace.h>
#include <skia/core/SkM44.h>
#include <skia/core/SkMatrix.h>
#include <skia/core/SkPaint.h>
#include <skia/core/SkPixmap.h>
#include <skia/core/SkRRect.h>
#include <skia/core/SkSurface.h>
#include <cstdio>

static_assert(USE_SKIA == 1 && !ASSERT_ENABLED && sizeof(WTF::StringView)==16);
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[WC-SKIA] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    using namespace WebCore;
    unsigned checks=0;
    WTF::initializeMainThread();
    for (unsigned i=0;i<256;++i) {
        auto packed=SkColorSetARGB(i,255-i,(i*73)%256,(i*41)%256);
        Color color(packed);
        CHECK(static_cast<SkColor>(color)==packed);
        Color fromFloat(static_cast<SkColor4f>(color));
        CHECK(static_cast<SkColor>(fromFloat)==packed);
    }
    auto srgb=sRGBColorSpaceSingleton();
    auto linear=linearSRGBColorSpaceSingleton();
    CHECK(srgb && srgb->isSRGB());
    CHECK(linear && linear->gammaIsLinear());
    FloatRect r(1,1,6,4);
    CHECK(static_cast<SkRect>(r)==SkRect::MakeLTRB(1,1,7,5));
    CHECK(FloatRect(static_cast<SkRect>(r))==r);
    IntRect ir(3,3,3,3);
    CHECK(static_cast<SkIRect>(ir)==SkIRect::MakeLTRB(3,3,6,6));
    CHECK(IntRect(static_cast<SkIRect>(ir))==ir);
    AffineTransform translate(1,0,0,1,2,2);
    auto skTranslate=static_cast<SkMatrix>(translate);
    CHECK(AffineTransform(skTranslate)==translate);
    CHECK(skTranslate.mapPoint({0,0})==SkPoint::Make(2,2));
    TransformationMatrix tm(2,0,0,3,5,7);
    auto m44=static_cast<SkM44>(tm);
    CHECK(TransformationMatrix(m44)==tm);
    CHECK(m44.rc(0,0)==2 && m44.rc(1,1)==3 && m44.rc(0,3)==5 && m44.rc(1,3)==7);
    auto rounded=SkRRect::MakeRectXY(SkRect::MakeLTRB(1,1,7,7),2,2);
    FloatRoundedRect wr(rounded);
    CHECK(wr.rect()==FloatRect(1,1,6,6));
    CHECK(wr.hasNonZeroRadii());
    CHECK(static_cast<SkRRect>(wr)==rounded);
    Color base{SRGBA<uint8_t>{17,34,51,255}};
    Color red{SRGBA<uint8_t>{200,30,40,255}};
    Color green{SRGBA<uint8_t>{20,180,60,255}};
    auto surface=SkSurfaces::Raster(SkImageInfo::MakeN32Premul(8,8,srgb));
    CHECK(surface);
    auto* canvas=surface->getCanvas();
    canvas->clear(static_cast<SkColor>(base));
    SkPaint paint; paint.setAntiAlias(false); paint.setColor(static_cast<SkColor>(red));
    canvas->drawRect(static_cast<SkRect>(r),paint);
    canvas->save();
    canvas->clipRect(static_cast<SkRect>(FloatRect(3,3,3,3)),false);
    canvas->concat(skTranslate);
    paint.setColor(static_cast<SkColor>(green));
    canvas->drawRect(static_cast<SkRect>(FloatRect(0,0,6,6)),paint);
    canvas->restore();
    SkPixmap pixels;
    CHECK(surface->peekPixels(&pixels));
    unsigned seen[3]={0,0,0};
    for (int y=0;y<8;++y) for(int x=0;x<8;++x) {
        bool g=x>=3&&x<6&&y>=3&&y<6;
        bool rr=x>=1&&x<7&&y>=1&&y<5;
        const Color& want=g?green:rr?red:base;
        CHECK(Color(pixels.getColor(x,y))==want);
        ++seen[g?2:rr?1:0];
    }
    CHECK(seen[0]==37 && seen[1]==18 && seen[2]==9);
    canvas->clear(static_cast<SkColor>(base));
    paint.setColor(static_cast<SkColor>(red));
    canvas->drawRRect(static_cast<SkRRect>(wr),paint);
    CHECK(Color(pixels.getColor(4,4))==red);
    CHECK(Color(pixels.getColor(0,0))==base);
    CHECK(Color(pixels.getColor(1,1))==base);
    std::printf("[WC-SKIA] checks=%u\n",checks);
    std::puts("[WC-SKIA] WebCore raster PASS");
    return 0;
}
