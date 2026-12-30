#include "config.h"
#include "HTMLEntityParser.h"
#include <wtf/text/StringParsingBuffer.h>
#include <wtf/text/Latin1Character.h>
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>
#include <span>

__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

static bool check(const char* body, std::span<const char16_t> expected) {
    auto chars = reinterpret_cast<const Latin1Character*>(body);
    StringParsingBuffer<Latin1Character> input(std::span{chars,std::strlen(body)});
    auto entity=WebCore::consumeHTMLEntity(input);
    return !entity.failed() && std::ranges::equal(entity.span(),expected)
        && input.lengthRemaining()==1 && *input=='!';
}
int main() {
    const std::array<char16_t,1> amp{u'&'}, euro{u'\u20ac'};
    const std::array<char16_t,2> grin{0xd83d,0xde00}, ne{0x2242,0x0338};
    if (!check("amp;!",amp) || !check("NotEqualTilde;!",ne)) return 1;
    auto xml=WebCore::decodeNamedHTMLEntityForXMLParser("amp");
    if (xml.failed() || !std::ranges::equal(xml.span(),amp)) return 2;
    std::puts("WEBCORE_HTML_NAMED_ENTITIES_PASS");
    if (!check("#x1F600;!",grin) || !check("#8364;!",euro)) return 3;
    std::puts("WEBCORE_HTML_NUMERIC_ENTITIES_PASS");
    static constexpr char16_t utf16[]=u"amp;!";
    StringParsingBuffer<char16_t> input(std::span<const char16_t>{utf16,5});
    auto entity=WebCore::consumeHTMLEntity(input);
    if (entity.failed() || !std::ranges::equal(entity.span(),amp) || input.lengthRemaining()!=1 || *input!=u'!') return 4;
    std::puts("WEBCORE_HTML_UTF16_SUFFIX_PASS");
    return 0;
}
