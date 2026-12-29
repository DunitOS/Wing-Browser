#ifndef WING_CONTENT_BLIT_H
#define WING_CONTENT_BLIT_H
#include <stdint.h>
#include <stddef.h>
int wing_content_blit_argb(uint32_t *frame,size_t frame_words,uint32_t frame_width,
                       uint32_t frame_height,uint32_t left,uint32_t top,
                       const void *argb,size_t bytes,uint32_t content_width,
                       uint32_t content_height,size_t stride);
#endif
