#include "blit.h"
#include <errno.h>
#define MAX_DIM 4096u
#define MAX_BYTES ((size_t)MAX_DIM*MAX_DIM*4)
static unsigned over_white(unsigned c,unsigned a) {
    unsigned out=c+255u-a;
    return out>255u?255u:out;
}
int wing_content_blit_argb(uint32_t *frame,size_t frame_words,uint32_t fw,
                       uint32_t fh,uint32_t left,uint32_t top,const void *argb,
                       size_t bytes,uint32_t w,uint32_t h,size_t stride) {
    if (!frame || !argb || !fw || !fh || !w || !h || fw>MAX_DIM || fh>MAX_DIM
        || w>fw || h>fh || left>fw-w || top>fh-h || frame_words!=(size_t)fw*fh
        || (uintptr_t)frame % _Alignof(uint32_t) || bytes>MAX_BYTES
        || stride<(size_t)w*4 || stride>(size_t)MAX_DIM*4 || stride%4
        || (size_t)(h-1)*stride+(size_t)w*4>bytes)
        return -EINVAL;
    /* WebKit SHM and the unpublished SDK frame are disjoint allocations.
     * Reject even partial overlap instead of making copy order significant. */
    uintptr_t src=(uintptr_t)argb,dst=(uintptr_t)frame;
    size_t dst_bytes=frame_words*4;
    if (src>UINTPTR_MAX-bytes || dst>UINTPTR_MAX-dst_bytes ||
        (src<dst+dst_bytes && dst<src+bytes))
        return -EINVAL;
    const unsigned char *p=argb;
    for (uint32_t y=0;y<h;++y) {
        const unsigned char *row=p+(size_t)y*stride;
        uint32_t *out=frame+(size_t)(top+y)*fw+left;
        for (uint32_t x=0;x<w;++x) {
            unsigned b=row[4*x],g=row[4*x+1],r=row[4*x+2],a=row[4*x+3];
            out[x]=UINT32_C(0xff000000)|(over_white(r,a)<<16)|(over_white(g,a)<<8)|over_white(b,a);
        }
    }
    return 0;
}
