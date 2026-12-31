#include "config.h"
#include "Color.h"
#include "ColorBlending.h"
#include "ColorInterpolation.h"
#include "ColorLuminance.h"
#include "ColorSerialization.h"
#include <wtf/MainThread.h>
#include <wtf/text/StringView.h>
#include <cstdio>
#include <cmath>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16, "Match Release WTF ABI");
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[WC-COLOR] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    using namespace WebCore;
    unsigned checks = 0;
    WTF::initializeMainThread();
    Color invalid;
    CHECK(!invalid.isValid());
    CHECK(!invalid.data());
    Color red { SRGBA<uint8_t>{255,0,0,255} };
    Color blue { SRGBA<uint8_t>{0,0,255,255} };
    Color black { SRGBA<uint8_t>{0,0,0,255} };
    Color white { SRGBA<uint8_t>{255,255,255,255} };
    CHECK(red.isValid() && red.isOpaque());
    CHECK(red.colorSpace() == ColorSpace::SRGB);
    CHECK(serializationForCSS(red) == "rgb(255, 0, 0)"_s);
    CHECK(serializationForHTML(red) == "#ff0000"_s);
    CHECK(serializationForRenderTreeAsText(blue) == "#0000FF"_s);
    CHECK(serializationForCSS(red.colorWithAlpha(0.f)) == "rgba(255, 0, 0, 0)"_s);
    CHECK(serializationForRenderTreeAsText(red.colorWithAlpha(.5f)) == "#FF000080"_s);
    CHECK(std::abs(contrastRatio(black,white)-21.)<1e-4);
    CHECK(std::abs(relativeLuminance(red)-.2126)<.0002);
    CHECK(std::abs(relativeLuminance(blue)-.0722)<.0002);
    CHECK(blendSourceOver(blue,red)==red);
    CHECK(blendSourceOver(blue,red.colorWithAlpha(0.f))==blue);
    CHECK(blendSourceOver(blue,red.colorWithAlpha(.5f)).tryGetAsSRGBABytes()==SRGBA<uint8_t>{128,0,127,255});
    ColorInterpolationMethod gamma { ColorInterpolationMethod::SRGB{}, AlphaPremultiplication::Premultiplied };
    auto mixed=interpolateColors(gamma,red,.5,blue,.5).toColorTypeLossy<SRGBA<uint8_t>>();
    CHECK(mixed.resolved().red==128 && mixed.resolved().green==0 && mixed.resolved().blue==128);
    ColorInterpolationMethod linear { ColorInterpolationMethod::SRGBLinear{}, AlphaPremultiplication::Premultiplied };
    mixed=interpolateColors(linear,red,.5,blue,.5).toColorTypeLossy<SRGBA<uint8_t>>();
    CHECK(mixed.resolved().red==188 && mixed.resolved().green==0 && mixed.resolved().blue==188);
    for (unsigned i=0;i<256;++i) {
        SRGBA<uint8_t> rgb { static_cast<uint8_t>(i), static_cast<uint8_t>(255-i), static_cast<uint8_t>((i*73)%256), 255 };
        Color value { rgb };
        CHECK(value.tryGetAsSRGBABytes()==rgb);
        CHECK(Color(value.data())==value);
        auto roundtrip=convertColor<SRGBA<uint8_t>>(convertColor<LinearSRGBA<float>>(rgb));
        CHECK(roundtrip==rgb);
        auto p3=convertColor<DisplayP3<float>>(rgb);
        auto srgb=convertColor<SRGBA<uint8_t>>(p3);
        CHECK(srgb==rgb);
        auto alpha=red.colorWithAlpha(i/255.f);
        CHECK(alpha.alphaByte()==i);
        auto composite=blendSourceOver(blue,alpha).tryGetAsSRGBABytes();
        CHECK(composite==SRGBA<uint8_t>{static_cast<uint8_t>(i),0,static_cast<uint8_t>(255-i),255});
    }
    Color wide { DisplayP3<float>{.25f,.5f,.75f,.6f} };
    CHECK(wide.colorSpace()==ColorSpace::DisplayP3);
    CHECK(Color(wide.data())==wide);
    CHECK(wide.colorWithAlpha(.25f).alphaAsFloat()==.25f);
    CHECK(serializationForCSS(wide).startsWith("color(display-p3 "_s));
    std::printf("[WC-COLOR] checks=%u\n",checks);
    std::printf("[WC-COLOR] native color PASS\n");
    return 0;
}
