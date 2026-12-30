#include "config.h"
#include "CSSTokenizer.h"
#include "CSSParserTokenRange.h"
#include <wtf/text/WTFString.h>
#include <wtf/text/StringView.h>
#include <array>
#include <cstdio>
using namespace WebCore;

__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

int main()
{
    String input="a#hero{/*x*/width:12.5px;opacity:50%;content:\"hi\";transform:translateX(-2px)}"_s;
    CSSTokenizer css(input);
    auto range=css.tokenRange();
    auto tokens=range.span();
    const std::array<CSSParserTokenType,21> expected={IdentToken,HashToken,LeftBraceToken,IdentToken,ColonToken,DimensionToken,SemicolonToken,IdentToken,ColonToken,PercentageToken,SemicolonToken,IdentToken,ColonToken,StringToken,SemicolonToken,IdentToken,ColonToken,FunctionToken,DimensionToken,RightParenthesisToken,RightBraceToken};
    if(tokens.size()!=expected.size()){std::printf("CSS_COUNT %zu\n",tokens.size());return 1;}
    for(size_t i=0;i<expected.size();++i) if(tokens[i].type()!=expected[i]) {std::printf("CSS_TYPE %zu %d\n",i,tokens[i].type());return 2;}
    if(tokens[0].value()!="a"_s || tokens[1].value()!="hero"_s || tokens[1].getHashTokenType()!=HashTokenId ||
       tokens[3].value()!="width"_s || tokens[7].value()!="opacity"_s || tokens[11].value()!="content"_s ||
       tokens[13].value()!="hi"_s || tokens[15].value()!="transform"_s || tokens[17].value()!="translateX"_s)return 3;
    if(tokens[2].getBlockType()!=CSSParserToken::BlockStart || tokens[17].getBlockType()!=CSSParserToken::BlockStart ||
       tokens[19].getBlockType()!=CSSParserToken::BlockEnd || tokens[20].getBlockType()!=CSSParserToken::BlockEnd)return 4;
    if(tokens[5].numericValue()!=12.5 || tokens[5].unitType()!=CSSUnitType::CSS_PX || tokens[5].unitString()!="px"_s ||
       tokens[9].numericValue()!=50 || tokens[9].unitType()!=CSSUnitType::CSS_PERCENTAGE ||
       tokens[18].numericValue()!=-2 || tokens[18].unitType()!=CSSUnitType::CSS_PX || tokens[18].unitString()!="px"_s)return 5;
    std::puts("CSS_NATIVE_21_TOKEN_KINDS_PASS");
    std::puts("CSS_NATIVE_NAMES_UNITS_NUMBERS_BLOCKS_PASS");
    return 0;
}
