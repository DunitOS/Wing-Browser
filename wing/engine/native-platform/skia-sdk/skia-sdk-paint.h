#pragma once
#include <stddef.h>
#include <stdint.h>
#include "include/core/SkCanvas.h"

// Draw only inside the SDK-owned unpublished content rectangle. The canvas
// and all references to its pixels expire before the callback returns.
// Drawing functions must not retain the canvas or snapshot its backing.
using WingSkiaDraw = void (*)(SkCanvas&, void*);
int wing_skia_paint(uint32_t* frame, size_t words, uint32_t width,
                   uint32_t height, uint32_t chrome, WingSkiaDraw draw,
                   void* context);
