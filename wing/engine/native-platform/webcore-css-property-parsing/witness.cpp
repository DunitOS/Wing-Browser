#include "config.h"
#include "CSSPropertyParsing.h"
#include <cstdio>
#define CHECK(x) do { if (!(x)) { std::printf("[CSS-PARSER] FAIL line=%d\n", __LINE__); return 1; } } while (0)
int main()
{
    using namespace WebCore;
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyDirection));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyPosition));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyVisibility));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyOverflowX));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyBorderTopStyle));
    CHECK(!CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyInvalid));
    CHECK(!CSSPropertyParsing::isKeywordFastPathEligibleStyleProperty(CSSPropertyCustom));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleFontFaceDescriptor(CSSPropertyFontDisplay));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligibleFontFaceDescriptor(CSSPropertyFontWeight));
    CHECK(!CSSPropertyParsing::isKeywordFastPathEligibleFontFaceDescriptor(CSSPropertyMarginTop));
    CHECK(CSSPropertyParsing::isKeywordFastPathEligiblePropertyDescriptor(CSSPropertyInherits));
    CHECK(!CSSPropertyParsing::isKeywordFastPathEligiblePropertyDescriptor(CSSPropertySyntax));
    std::puts("[CSS-PARSER] generated fast-path dispatch 12 checks PASS");
    return 0;
}
