#include "config.h"
#include "QualifiedName.h"
#include "ThreadGlobalData.h"
#include "CommonAtomStrings.h"
#include "HTMLNames.h"
#include "MathMLNames.h"
#include "SVGNames.h"
#include "XMLNames.h"
#include "XMLNSNames.h"
#include "XLinkNames.h"
#include "NodeName.h"
#include "EventNames.h"
#include <wtf/MainThread.h>
#include <wtf/text/StringView.h>
#include <cstdio>
static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16);
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[WC-QNAME] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    using namespace WebCore;
    unsigned checks=0;
    WTF::initializeMainThread();
    QualifiedName::init();
    initializeCommonAtomStrings();
    HTMLNames::init();
    MathMLNames::init();
    SVGNames::init();
    XMLNames::init();
    XMLNSNames::init();
    XLinkNames::init();
    auto& globals=threadGlobalDataSingleton();
    CHECK(&globals==&threadGlobalDataSingleton());
    QualifiedName div(nullAtom(),AtomString("div"_s),HTMLNames::xhtmlNamespaceURI);
    CHECK(div.localName()=="div"_s);
    CHECK(div.nodeNamespace()==Namespace::HTML);
    CHECK(div.matches(HTMLNames::divTag.get()));
    CHECK(div.impl()==HTMLNames::divTag.get().impl());
    QualifiedName another(nullAtom(),AtomString("div"_s),HTMLNames::xhtmlNamespaceURI);
    CHECK(another.impl()==div.impl());
    QualifiedName viewBox(nullAtom(),AtomString("viewBox"_s),nullAtom());
    CHECK(viewBox.localNameLowercase()=="viewbox"_s);
    CHECK(globals.eventNames().clickEvent=="click"_s);
    std::printf("[WC-QNAME] checks=%u\n",checks);
    std::puts("[WC-QNAME] actual DOM names PASS");
    return 0;
}
