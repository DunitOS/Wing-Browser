#include "config.h"
#include "HTMLTokenizer.h"
#include "HTMLInputStream.h"
#include "HTMLParserOptions.h"
#include "TextCodecUTF8.h"
#include "TextCodec.h"
#include <wtf/MainThread.h>
#include <wtf/text/WTFString.h>
#include <wtf/text/StringView.h>
#include <algorithm>
#include <cstdio>
#include <string_view>
#include <string>

using namespace WebCore;
static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16);
static_assert(USE_GLIB_EVENT_LOOP == 1 && USE_SKIA == 1);
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

template<typename T> static bool match_token(const T& input, std::u16string_view expected)
{
    return std::ranges::equal(input,expected);
}
int main()
{
    WTF::initializeMainThread();
    HTMLParserOptions actualOptions;
    if (actualOptions.scriptingFlag || actualOptions.usePreHTML5ParserQuirks || !actualOptions.maximumDOMTreeDepth) return 1;
    constexpr char8_t html[]=u8"<!DOCTYPE html><P title='a&amp;b'>Hello &amp; €猫😀</P><!--done-->";
    auto input=std::span<const uint8_t>(reinterpret_cast<const uint8_t*>(html),sizeof(html)-1);
    std::unique_ptr<PAL::TextCodec> codec=PAL::TextCodecUTF8::codec();
    HTMLInputStream stream;
    bool sawError=false;
    // Feed the actual UTF8 codec in byte-sized chunks, including inside
    // supplementary characters; only complete decoded text reaches the tokenizer.
    for (size_t i=0;i<input.size();++i) {
        auto decoded=codec->decode(input.subspan(i,1),i+1==input.size(),false,sawError);
        if (!decoded.isEmpty()) stream.appendToEnd(SegmentedString(decoded));
        if (sawError) return 2;
    }
    stream.markEndOfFile();
    HTMLTokenizer tokenizer(actualOptions);
    using Type=HTMLToken::Type;
    unsigned stage=0;
    std::u16string text;
    for (unsigned i=0;i<32;++i) {
        auto token=tokenizer.nextToken(stream.current());
        if (!token) return 3;
        switch(token->type()) {
        case Type::DOCTYPE:
            if (stage!=0 || !match_token(token->name(),u"html")) return 4;
            stage=1;
            break;
        case Type::StartTag:
            if (stage!=1 || !match_token(token->name(),u"p") || token->attributes().size()!=1
                || !match_token(token->attributes()[0].name,u"title") || !match_token(token->attributes()[0].value,u"a&b")) return 5;
            stage=2;
            break;
        case Type::Character:
            if (stage!=2) return 6;
            for (auto c:token->characters()) text.push_back(c);
            break;
        case Type::EndTag:
            if (stage!=2 || !match_token(token->name(),u"p") || text!=u"Hello & €猫😀") return 7;
            stage=3;
            break;
        case Type::Comment:
            if (stage!=3 || !match_token(token->comment(),u"done")) return 8;
            stage=4;
            break;
        case Type::EndOfFile:
            if(stage!=4) return 9;
            std::puts("[HTML-REAL] default options PASS");
            std::puts("[HTML-REAL] UTF8 and tokens PASS");
            return 0;
        default: return 10;
        }
    }
    return 11;
}
