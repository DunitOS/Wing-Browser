#include "config.h"
#include "CSSValueKeywords.h"
#include <cstdio>
#include <span>
#include <string_view>
using namespace WebCore;
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
int main()
{
    const struct { std::string_view text; CSSValueID id; } checks[] {
        {"none", CSSValueNone}, {"grid", CSSValueGrid}, {"block", CSSValueBlock},
        {"flex", CSSValueFlex}, {"red", CSSValueRed}, {"transparent", CSSValueTransparent},
        {"inherit", CSSValueInherit}, {"absolute", CSSValueAbsolute}
    };
    for (auto check : checks)
        if (findCSSValueKeyword(std::span(check.text.data(), check.text.size())) != check.id)
            return 1;
    unsigned count=0;
    for (unsigned i=1; i<numCSSValueKeywords; ++i) {
        auto id=static_cast<CSSValueID>(i);
        auto text=nameLiteralForSerialization(id);
        if (!text.length() || findCSSValueKeyword(std::span(text.characters(),text.length()))!=id) {
            std::printf("CSS_KEYWORD_FAIL %u %s\n",i,text.characters());
            return 2;
        }
        ++count;
    }
    std::printf("CSS_NATIVE_KEYWORDS_ROUNDTRIP %u\n",count);
    std::puts("CSS_NATIVE_GENERATED_KEYWORDS_PASS");
    return 0;
}
