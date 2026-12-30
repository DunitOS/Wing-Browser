#include "config.h"
#include "CSSPropertyNames.h"
#include "CSSProperty.h"
#include "CSSValueKeywords.h"
#include <wtf/text/ASCIILiteral.h>
#include <algorithm>
#include <cstdio>
#define CHECK(x) do { if (!(x)) { std::printf("[CSS-SEMANTICS] FAIL line=%d\n", __LINE__); return 1; } } while (0)
int main()
{
    using namespace WebCore;
    for (unsigned i = firstCSSProperty; i < firstCSSProperty + numCSSProperties; ++i) {
        auto id = static_cast<CSSPropertyID>(i);
        auto name = nameLiteral(id);
        CHECK(findCSSProperty(name.characters(), name.length()) == id);
    }
    CHECK(CSSProperty::isInheritedProperty(CSSPropertyColor));
    CHECK(CSSProperty::isInheritedProperty(CSSPropertyFontSize));
    CHECK(!CSSProperty::isInheritedProperty(CSSPropertyDisplay));
    CHECK(!CSSProperty::isInheritedProperty(CSSPropertyMarginTop));
    CHECK(CSSProperty::isMarginProperty(CSSPropertyMarginTop));
    CHECK(!CSSProperty::isMarginProperty(CSSPropertyPaddingTop));
    CHECK(CSSProperty::isPaddingProperty(CSSPropertyPaddingTop));
    CHECK(cascadeAliasProperty(CSSPropertyWebkitBoxShadow) == CSSPropertyBoxShadow);
    CSSPropertySettings settings {};
    CHECK(isExposed(CSSPropertyDisplay, settings));
    CHECK(!isExposed(CSSPropertyInvalid, settings));
    CHECK(!isExposed(CSSPropertyAccentColor, settings));
    settings.accentColorEnabled = true;
    CHECK(isExposed(CSSPropertyAccentColor, settings));
    auto display = CSSProperty::validKeywordsForProperty(CSSPropertyDisplay);
    CHECK(std::ranges::find(display, CSSValueBlock) != display.end());
    CHECK(std::ranges::find(display, CSSValueFlex) != display.end());
    CHECK(std::ranges::find(display, CSSValueGrid) != display.end());
    CHECK(std::ranges::find(display, CSSValueRed) == display.end());
    std::printf("[CSS-SEMANTICS] full generated property unit names=%u\n", numCSSProperties);
    std::puts("[CSS-SEMANTICS] inherited aliases exposure keyword tables PASS");
    return 0;
}
