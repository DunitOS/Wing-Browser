#include "config.h"
#include "EventNames.h"
#include "NameValidation.h"
#include <wtf/MainThread.h>
#include <wtf/text/AtomString.h>
#include <wtf/text/StringView.h>
#include <cstdio>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16, "Match Release WTF ABI");
template<size_t N> constexpr std::span<const char16_t> literal16(const char16_t (&v)[N]) { return { v, N - 1 }; }
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[DOM-EVENT] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    using namespace WebCore;
    unsigned checks = 0;
    WTF::initializeMainThread();
    auto names=EventNames::create();
    auto list=names->allEventNames();
    CHECK(list.size()==335);
    auto activeCount=static_cast<unsigned>(EventType::zoom);
    CHECK(activeCount==334); // Coupon event disabled in this profile.
    for (unsigned i=0;i<activeCount;++i) {
        CHECK(!list[i].isNull());
        auto type=static_cast<EventType>(i+1);
        CHECK(names->typeInfoForEvent(list[i]).type()==type);
        CHECK(names->eventNameFromEventType(type)==list[i]);
    }
    for (unsigned i=activeCount;i<list.size();++i)
        CHECK(list[i].isNull());
    auto click=names->typeInfoForEvent(names->clickEvent);
    CHECK(click.isInCategory(EventCategory::MouseClickRelated));
    CHECK(click.isInCategory(EventCategory::EventTimingEligible));
    CHECK(click.hasDefaultEventHandler());
    auto wheel=names->typeInfoForEvent(names->wheelEvent);
    CHECK(wheel.isInCategory(EventCategory::Wheel));
    CHECK(wheel.hasDefaultEventHandler());
    auto animation=names->typeInfoForEvent(names->animationendEvent);
    CHECK(animation.isInCategory(EventCategory::CSSAnimation));
    CHECK(!animation.hasDefaultEventHandler());
    CHECK(names->typeInfoForEvent(AtomString("dunit-custom"_s)).type()==EventType::custom);
    CHECK(isEventHandlerAttributeName(StringView("onclick"_s)));
    CHECK(isEventHandlerAttributeName(StringView("onload"_s)));
    CHECK(!isEventHandlerAttributeName(StringView("class"_s)));
    CHECK(NameValidation::isValidElementName(StringView("div"_s)));
    CHECK(NameValidation::isValidElementName(StringView("custom-element"_s)));
    CHECK(NameValidation::isValidElementName(StringView(literal16(u"ページ"))));
    CHECK(!NameValidation::isValidElementName(StringView("3div"_s)));
    CHECK(!NameValidation::isValidElementName(StringView("div tag"_s)));
    CHECK(NameValidation::isValidAttributeName(StringView("aria-label"_s)));
    CHECK(!NameValidation::isValidAttributeName(StringView("two words"_s)));
    CHECK(NameValidation::isValidDoctypeName(StringView("html"_s)));
    CHECK(!NameValidation::isValidDoctypeName(StringView("html body"_s)));
    CHECK(NameValidation::isValidXMLName(StringView("chapter-2"_s)));
    CHECK(NameValidation::isValidXMLName(StringView(literal16(u"章節"))));
    CHECK(!NameValidation::isValidXMLName(StringView("42"_s)));
    std::printf("[DOM-EVENT] checks=%u\n",checks);
    std::puts("[DOM-EVENT] event and name lookup PASS");
    return 0;
}
