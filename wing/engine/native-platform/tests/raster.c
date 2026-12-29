#include "raster.h"
#include <errno.h>
#include <stdlib.h>

#define MAX_DIM 4096u
#define MAX_BYTES ((size_t)MAX_DIM * MAX_DIM * 4)
static unsigned over_white(unsigned c, unsigned a) {
    unsigned out = c + 255u - a;
    return out > 255u ? 255u : out;
}
int wpe_dunit_copy_argb(const void *src, size_t bytes, uint32_t w, uint32_t h,
                        size_t stride, uint32_t **out) {
    if (!out) return -EINVAL;
    *out = NULL;
    if (!src || !w || !h || w > MAX_DIM || h > MAX_DIM || bytes > MAX_BYTES
        || stride < (size_t)w * 4 || stride > (size_t)MAX_DIM * 4 || stride % 4
        || (size_t)(h - 1) * stride + (size_t)w * 4 > bytes)
        return -EINVAL;
    uint32_t *dst = malloc((size_t)w * h * 4);
    if (!dst) return -ENOMEM;
    const unsigned char *p = src;
    for (uint32_t y = 0; y < h; ++y) {
        const unsigned char *row = p + (size_t)y * stride;
        for (uint32_t x = 0; x < w; ++x) {
            unsigned b=row[4*x], g=row[4*x+1], r=row[4*x+2], a=row[4*x+3];
            dst[(size_t)y*w+x] = UINT32_C(0xff000000)
                | (over_white(r,a)<<16) | (over_white(g,a)<<8) | over_white(b,a);
        }
    }
    *out = dst;
    return 0;
}
int wpe_dunit_present_argb(uint64_t surface, const void *src, size_t bytes,
                          uint32_t w, uint32_t h, size_t stride) {
    uint32_t *pixels;
    if (!surface) return -EINVAL;
    int rc = wpe_dunit_copy_argb(src,bytes,w,h,stride,&pixels);
    if (rc) return rc;
    rc = dunit_qpa_multi_present(surface,pixels,(size_t)w*h*4,w,h,(size_t)w*4);
    free(pixels);
    return rc;
}
