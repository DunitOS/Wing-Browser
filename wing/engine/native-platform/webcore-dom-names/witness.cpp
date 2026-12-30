#include "config.h"
#include "TagName.h"
#include "NodeName.h"
#include "Namespace.h"
#include <wtf/text/WTFString.h>
#include <cstdio>
template<size_t N> constexpr std::span<const char16_t> literal16(const char16_t (&v)[N]) { return { v, N - 1 }; }
#define CHECK(x) do { if (!(x)) { std::printf("[DOM-NAMES] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    using namespace WebCore;
    unsigned checks = 0;
    CHECK(findTagName(literal16(u"html")) == TagName::html);
    CHECK(findTagName(literal16(u"body")) == TagName::body);
    CHECK(findTagName(literal16(u"div")) == TagName::div);
    CHECK(findTagName(literal16(u"input")) == TagName::input);
    CHECK(findTagName(literal16(u"script")) == TagName::script);
    CHECK(findTagName(literal16(u"lineargradient")) == TagName::lineargradientCaseUnadjusted);
    CHECK(adjustSVGTagName(TagName::lineargradientCaseUnadjusted) == TagName::linearGradient);
    CHECK(findTagName(literal16(u"custom-element")) == TagName::Unknown);
    CHECK(findHTMLElementName("html"_s) == ElementName::HTML_html);
    CHECK(findHTMLElementName("div"_s) == ElementName::HTML_div);
    CHECK(findHTMLElementName(literal16(u"input")) == ElementName::HTML_input);
    CHECK(findHTMLElementName("a"_s) == ElementName::HTML_a);
    CHECK(findSVGElementName("a"_s) == ElementName::SVG_a);
    CHECK(findSVGElementName("circle"_s) == ElementName::SVG_circle);
    CHECK(findSVGElementName("linearGradient"_s) == ElementName::SVG_linearGradient);
    CHECK(findMathMLElementName("math"_s) == ElementName::MathML_math);
    CHECK(findNodeName(Namespace::None, "id"_s) == NodeName::idAttr);
    CHECK(findNodeName(Namespace::None, "class"_s) == NodeName::classAttr);
    CHECK(findNodeName(Namespace::None, "viewBox"_s) == NodeName::viewBoxAttr);
    CHECK(findNodeName(Namespace::XLink, "href"_s) == NodeName::XLink_hrefAttr);
    CHECK(findNodeName(Namespace::XML, "lang"_s) == NodeName::XML_langAttr);
    CHECK(findNodeName(Namespace::Unknown, "div"_s) == NodeName::Unknown);
    CHECK(elementNameForTag(Namespace::HTML, TagName::a) == ElementName::HTML_a);
    CHECK(elementNameForTag(Namespace::SVG, TagName::a) == ElementName::SVG_a);
    CHECK(tagNameForElementName(ElementName::SVG_a) == TagName::a);
    CHECK(tagNameForElementName(ElementName::HTML_a) == TagName::a);
    std::printf("[DOM-NAMES] checks=%u\n", checks);
    std::puts("[DOM-NAMES] lookup PASS");
    return 0;
}
