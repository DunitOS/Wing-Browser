/* Ordinary native musl C++ CRT main. Rust SDK shell owns the one Window.
 * No WebKit API or generated webpage pixels. The C++ callback exercises the
 * real embedded content blitter synchronously on the SDK Frame borrow. */
#include <cstdio>
#include <cstdint>
#include <cstddef>
#include <cerrno>
#include <vector>
extern "C" {
#include "blit.h"
typedef int (*WingContentPaint)(void *,uint32_t *,size_t,uint32_t,uint32_t,uint32_t);
int wing_sdk_witness_run(void *,WingContentPaint);
}
static unsigned ctor_count;
struct Life {
    Life() {++ctor_count;}
    ~Life() {std::puts("WING_MIXED_CXX_DTOR_PASS");}
};
static Life crt_lifecycle;
struct Owner {
    std::vector<unsigned char> source;
    unsigned callbacks=0;
};
extern "C" int content(void *opaque,uint32_t *frame,size_t words,uint32_t w,uint32_t h,
                       uint32_t top) noexcept {
    auto *o=static_cast<Owner*>(opaque);
    if (!o || !frame || !w || w>4094 || h<=top || words!=(size_t)w*h) return -EINVAL;
    for (size_t i=0;i<(size_t)w*top;++i)
        if (frame[i]!=UINT32_C(0xff442288)) return -EIO;
    size_t height=h-top,stride=(size_t)w*4+8;
    o->source.assign(stride*height,0xee);
    for (size_t y=0;y<height;++y) for (uint32_t x=0;x<w;++x) {
        auto *p=o->source.data()+y*stride+x*4;
        if (x<w/2) {p[0]=0x66;p[1]=0xcc;p[2]=0x33;p[3]=0xff;}
        else {p[0]=0x18;p[1]=0x40;p[2]=0x60;p[3]=0x80;}
    }
    int rc=wing_content_blit_argb(frame,words,w,h,0,top,o->source.data(),o->source.size(),w,h-top,stride);
    if (rc) return rc;
    for (size_t i=0;i<(size_t)w*top;++i)
        if (frame[i]!=UINT32_C(0xff442288)) return -EIO;
    if (frame[(size_t)top*w]!=UINT32_C(0xff33cc66) ||
        frame[(size_t)top*w+w-1]!=UINT32_C(0xffdfbf97)) return -EIO;
    ++o->callbacks;
    // The Rust SDK still owns the frame; no pointer is retained.
    return 0;
}
int main() {
    std::setvbuf(stdout,nullptr,_IONBF,0);
    if (ctor_count!=1) return 1;
    std::puts("WING_MIXED_CXX_CRT_CTOR_PASS");
    Owner owner;
    int rc=wing_sdk_witness_run(&owner,content);
    if (rc || owner.callbacks<2) {
        std::printf("WING_MIXED_MAIN_FAIL rc=%d callbacks=%u\n",rc,owner.callbacks);
        return 2;
    }
    if (wing_sdk_witness_run(&owner,content)!=-EPIPE) return 3;
    std::printf("WING_MIXED_MUSL_MAIN_PASS callbacks=%u second_owner_refused\n",owner.callbacks);
    return 0;
}
