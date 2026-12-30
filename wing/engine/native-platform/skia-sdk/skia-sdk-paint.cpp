#include "skia-sdk-paint.h"
#include "include/core/SkSurface.h"
#include "include/core/SkImageInfo.h"
#include <cerrno>
#include <climits>
#include <limits>

int wing_skia_paint(uint32_t* frame, size_t words, uint32_t width,
                   uint32_t height, uint32_t chrome, WingSkiaDraw draw,
                   void* context) {
    if (!frame || !draw || !width || height <= chrome ||
        width > INT_MAX || height - chrome > INT_MAX ||
        width > SIZE_MAX / height || words != size_t(width) * height ||
        words > SIZE_MAX / sizeof(uint32_t))
        return -EINVAL;
    // DunitSDK ARGB8888 words on x86-64 are byte-order BGRA. Do not rely
    // on Skia's platform-dependent N32 alias. The SDK keeps allocation ownership.
    static_assert(sizeof(uint32_t) == 4);
    const auto info = SkImageInfo::Make(int(width), int(height-chrome),
                                       kBGRA_8888_SkColorType, kPremul_SkAlphaType);
    auto surface = SkSurfaces::WrapPixels(info, frame + size_t(width)*chrome,
                                         size_t(width)*sizeof(uint32_t));
    if (!surface) return -ENOMEM;
    draw(*surface->getCanvas(), context);
    return 0;
}
