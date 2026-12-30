#include "config.h"
#include "HTMLTokenizer.h"
#include "HTMLInputStream.h"
#include <wtf/text/WTFString.h>
#include <wtf/text/StringView.h>
#include <algorithm>
#include <cstdio>
#include <string_view>
#include <string>
using namespace WebCore;

__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

template<typename T> static bool match_token(const T& input, std::u16string_view expected)
{
    return std::ranges::equal(input,expected);
}

int main()
{
    HTMLInputStream stream;
    stream.appendToEnd(SegmentedString(StringView("<!DOCTYPE html><P title='a&amp;b'>Hello &amp; world</P><!--done-->"_s)));
    stream.markEndOfFile();
    HTMLTokenizer tokenizer;
    using Type=HTMLToken::Type;
    unsigned stage=0;
    std::u16string text;
    for (unsigned i=0;i<32;++i) {
        auto token=tokenizer.nextToken(stream.current());
        if (!token) return 1;
        switch(token->type()) {
        case Type::DOCTYPE:
            if (stage!=0 || !match_token(token->name(),u"html")) return 2;
            stage=1;
            break;
        case Type::StartTag:
            if (stage!=1 || !match_token(token->name(),u"p") || token->attributes().size()!=1
                || !match_token(token->attributes()[0].name,u"title") || !match_token(token->attributes()[0].value,u"a&b")) return 3;
            stage=2;
            break;
        case Type::Character:
            if (stage!=2) return 4;
            for (auto c:token->characters()) text.push_back(c);
            break;
        case Type::EndTag:
            if (stage!=2 || !match_token(token->name(),u"p") || text!=u"Hello & world") return 5;
            stage=3;
            break;
        case Type::Comment:
            if (stage!=3 || !match_token(token->comment(),u"done")) return 6;
            stage=4;
            break;
        case Type::EndOfFile:
            if(stage!=4) return 7;
            std::puts("WEBCORE_TOKENIZER_DOCTYPE_TAG_ATTRIBUTE_PASS");
            std::puts("WEBCORE_TOKENIZER_TEXT_COMMENT_EOF_PASS");
            return 0;
        default: return 8;
        }
    }
    return 9;
}
