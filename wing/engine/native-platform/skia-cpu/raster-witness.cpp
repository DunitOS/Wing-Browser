#include "include/core/SkSurface.h"
#include "include/core/SkCanvas.h"
#include "include/core/SkPaint.h"
#include "include/core/SkPixmap.h"
#include "include/core/SkColor.h"
#include "include/core/SkImageInfo.h"
#include "include/core/SkRect.h"
#include <cstdio>

__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
int main() {
    auto surface = SkSurfaces::Raster(SkImageInfo::MakeN32Premul(8, 8));
    if (!surface) return 1;
    auto* canvas = surface->getCanvas();
    constexpr SkColor base = SkColorSetARGB(255,17,34,51);
    constexpr SkColor red = SkColorSetARGB(255,200,30,40);
    constexpr SkColor green = SkColorSetARGB(255,20,180,60);
    canvas->clear(base);
    SkPaint p; p.setAntiAlias(false); p.setColor(red);
    canvas->drawRect(SkRect::MakeLTRB(1,1,7,5), p);
    canvas->save();
    canvas->clipRect(SkRect::MakeLTRB(3,3,6,6), false);
    canvas->translate(2,2);
    p.setColor(green);
    canvas->drawRect(SkRect::MakeLTRB(0,0,6,6),p);
    canvas->restore();
    SkPixmap pixels;
    if (!surface->peekPixels(&pixels)) return 2;
    unsigned seen[3] = {0,0,0};
    for (int y=0;y<8;++y) for(int x=0;x<8;++x) {
        const bool g=x>=3&&x<6&&y>=3&&y<6;
        const bool r=x>=1&&x<7&&y>=1&&y<5;
        const SkColor want=g?green:r?red:base;
        if(pixels.getColor(x,y)!=want) {
            std::printf("SKIA_NATIVE_PIXEL_FAIL %d,%d\n", x,y); return 3;
        }
        ++seen[g?2:r?1:0];
    }
    if(seen[0]!=37||seen[1]!=18||seen[2]!=9) return 4;
    std::puts("SKIA_NATIVE_RASTER_64_PIXELS_PASS");
    return 0;
}
