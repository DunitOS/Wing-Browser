/* Private WPE SHM to Dunit XRGB bridge. No public SDK ABI. */
#ifndef WPE_DUNIT_RASTER_H
#define WPE_DUNIT_RASTER_H
#include <stddef.h>
#include <stdint.h>
#include "dunit_qpa_private.h"
/* WPE's premultiplied ARGB8888 over opaque white, native little-endian.
 * Caller owns the returned XRGB allocation; no source storage is retained. */
int wpe_dunit_copy_argb(const void *src, size_t bytes, uint32_t width,
                        uint32_t height, size_t stride, uint32_t **pixels);
/* 0=actual frame presented, 1=geometry changed, 2=retired, <0 native errno.
 * Only real dunit_qpa_multi_present can report completion. */
int wpe_dunit_present_argb(uint64_t surface, const void *src, size_t bytes,
                          uint32_t width, uint32_t height, size_t stride);
#endif
