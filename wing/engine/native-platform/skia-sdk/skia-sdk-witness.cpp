#include "skia-sdk-paint.h"
#include "include/core/SkPaint.h"
#include "include/core/SkRect.h"
#include <cstdio>
#include <cerrno>
#include <cstdint>

extern "C" {
typedef int (*WingContentPaint)(void *,uint32_t *,size_t,uint32_t,uint32_t,uint32_t);
int wing_sdk_witness_run(void *,WingContentPaint);
}
static unsigned ctor_count;
struct Life {
    Life() {++ctor_count;}
    ~Life() {std::puts("WING_SKIA_CXX_DTOR_PASS");}
};
static Life crt_lifecycle;
struct Owner {unsigned callbacks=0; uint32_t width=0, height=0;};
constexpr uint32_t header=0xff442288, base=0xff16283a, red=0xffd04060, green=0xff30b878;

static void draw(SkCanvas& canvas, void* ctx) {
    auto& o=*static_cast<Owner*>(ctx);
    canvas.clear(base);
    SkPaint p; p.setAntiAlias(false); p.setColor(red);
    canvas.drawRect(SkRect::MakeLTRB(0,0,o.width/2,o.height),p);
    canvas.save();
    canvas.clipRect(SkRect::MakeLTRB(o.width/4,o.height/4,o.width*3/4,o.height*3/4), false);
    canvas.translate(float(o.width/4),float(o.height/4));
    p.setColor(green);
    canvas.drawRect(SkRect::MakeWH(o.width,o.height),p);
    canvas.restore();
}
extern "C" int content(void* opaque, uint32_t* frame, size_t words,
                       uint32_t w, uint32_t h, uint32_t top) noexcept {
    if (!opaque || !frame || !w || h<=top || words!=size_t(w)*h) return -EINVAL;
    auto& o=*static_cast<Owner*>(opaque);
    o.width=w; o.height=h-top;
    for (size_t i=0;i<size_t(w)*top;++i) if(frame[i]!=header) return -EIO;
    int rc=wing_skia_paint(frame,words,w,h,top,draw,&o);
    if (rc) return rc;
    for (size_t i=0;i<size_t(w)*top;++i) if(frame[i]!=header) return -EIO;
    for(uint32_t y=0;y<o.height;++y) for(uint32_t x=0;x<w;++x) {
        const bool g=x>=w/4 && x<w*3/4 && y>=o.height/4 && y<o.height*3/4;
        if(frame[size_t(y+top)*w+x]!=(g?green:x<w/2?red:base)) return -EIO;
    }
    ++o.callbacks;
    std::printf("WING_SKIA_DIRECT_PIXELS_PASS %ux%u\n",w,o.height);
    return 0;
}
int main() {
    std::setvbuf(stdout,nullptr,_IONBF,0);
    if(ctor_count!=1) return 1;
    uint32_t test[]={header,base};
    Owner owner;
    if(wing_skia_paint(test,2,1,2,2,draw,&owner)!=-EINVAL ||
       wing_skia_paint(test,1,1,2,1,draw,&owner)!=-EINVAL ||
       test[0]!=header || test[1]!=base) return 4;
    std::puts("WING_SKIA_CXX_CRT_CTOR_PASS");
    int rc=wing_sdk_witness_run(&owner,content);
    if(rc || owner.callbacks<2) {std::printf("WING_SKIA_MAIN_FAIL rc=%d callbacks=%u\n",rc,owner.callbacks);return 2;}
    if(wing_sdk_witness_run(&owner,content)!=-EPIPE) return 3;
    std::printf("WING_SKIA_MUSL_MAIN_PASS callbacks=%u second_owner_refused\n",owner.callbacks);
    return 0;
}
