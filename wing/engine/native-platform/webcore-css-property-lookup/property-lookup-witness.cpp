#include "config.h"
#include "CSSPropertyNames.h"
#include <cstdio>
#include <string_view>
using namespace WebCore;
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
int main()
{
    const struct { std::string_view text; CSSPropertyID id; } checks[] {
        {"display", CSSPropertyDisplay}, {"color", CSSPropertyColor},
        {"width", CSSPropertyWidth}, {"margin-top", CSSPropertyMarginTop},
        {"background-color", CSSPropertyBackgroundColor}, {"font-size", CSSPropertyFontSize},
        {"opacity", CSSPropertyOpacity}, {"transform", CSSPropertyTransform},
        {"-webkit-transform", CSSPropertyTransform}
    };
    for (auto check : checks)
        if (findCSSProperty(check.text.data(), check.text.size()) != check.id)
            return 1;
    unsigned count=0;
    for (unsigned i=firstCSSProperty; i<cssPropertyIDEnumValueCount; ++i) {
        auto id=static_cast<CSSPropertyID>(i);
        auto text=nameLiteral(id);
        if (!text.length() || findCSSProperty(text.characters(),text.length())!=id) {
            std::printf("CSS_PROPERTY_FAIL %u %s\n",i,text.characters());
            return 2;
        }
        ++count;
    }
    std::printf("CSS_NATIVE_PROPERTY_ROUNDTRIP %u\n",count);
    std::puts("CSS_NATIVE_PROPERTY_NAMES_AND_ALIAS_PASS");
    return 0;
}
