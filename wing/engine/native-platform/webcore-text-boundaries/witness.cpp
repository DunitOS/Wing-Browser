#include "config.h"
#include "TextBoundaries.h"
#include "UnicodeHelpers.h"
#include "LocaleToScriptMapping.h"
#include "BidiContext.h"
#include "UnicodeBidi.h"
#include "WritingMode.h"
#include <unicode/uclean.h>
#include <unicode/ubrk.h>
#include <clocale>
#include <wtf/MainThread.h>
#include <wtf/text/StringView.h>
#include <wtf/text/WTFString.h>
#include <wtf/text/TextBreakIterator.h>
#include <cstdio>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16, "Match Release WTF ABI");
template<size_t N> constexpr std::span<const char16_t> literal16(const char16_t (&v)[N]) { return { v, N - 1 }; }
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[TEXT] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    using namespace WebCore;
    unsigned checks = 0;
    UErrorCode status=U_ZERO_ERROR;
    u_init(&status);
    CHECK(U_SUCCESS(status));
    WTF::initializeMainThread();
    const char* locale=std::setlocale(LC_MESSAGES,nullptr);
    std::printf("[TEXT] locale=%s\n",locale?locale:"(null)");
    for (const char* l : { "root", "en", locale ? locale : "en_us" }) {
        UErrorCode err=U_ZERO_ERROR;
        UBreakIterator* it=ubrk_open(UBRK_WORD,l,nullptr,0,&err);
        std::printf("[TEXT] ICU word %s %s\n",l,u_errorName(err));
        if (it) ubrk_close(it);
    }
    auto latin = StringView("hello world"_s);
    CHECK(WTF::wordBreakIterator(latin));
    int start=-1,end=-1;
    findWordBoundary(latin,2,&start,&end);
    CHECK(start==0 && end==5);
    findWordBoundary(latin,8,&start,&end);
    CHECK(start==6 && end==11);
    CHECK(findNextWordFromIndex(latin,0,true)==5);
    CHECK(findNextWordFromIndex(latin,11,false)==6);
    findEndWordBoundary(latin,7,&end);
    CHECK(end==11);
    auto cjkStart=StringView(literal16(u"你好A"));
    auto cjkEnd=StringView(literal16(u"A你好"));
    CHECK(endOfFirstWordBoundaryContext(cjkStart)==2);
    CHECK(startOfLastWordBoundaryContext(cjkEnd)==1);
    auto graphemes=StringView(literal16(u"a\u0301\U0001F600b"));
    CHECK(WTF::numGraphemeClusters(graphemes)==3);
    CHECK(WTF::numCodeUnitsInGraphemeClusters(graphemes,2)==4);
    CHECK(WTF::numGraphemeClusters(StringView("x\r\ny"_s))==3);
    {
        WTF::CachedLineBreakIteratorFactory factory(latin);
        auto& iterator=factory.get();
        CHECK(iterator.isBoundary(6));
        CHECK(!iterator.isBoundary(3));
        CHECK(iterator.following(0)==6);
    }
    CHECK(baseTextDirection(latin)==TextDirection::LTR);
    CHECK(baseTextDirection(StringView(literal16(u"مرحبا")))==TextDirection::RTL);
    CHECK(baseTextDirection(StringView(literal16(u"שלום")))==TextDirection::RTL);
    CHECK(!baseTextDirection(StringView(literal16(u"123"))).has_value());
    CHECK(localeToScriptCode("en-US"_s)==USCRIPT_LATIN);
    CHECK(localeToScriptCode("ru"_s)==USCRIPT_CYRILLIC);
    CHECK(localeToScriptCode("ar"_s)==USCRIPT_ARABIC);
    CHECK(localeToScriptCode("ja"_s)==USCRIPT_KATAKANA_OR_HIRAGANA);
    CHECK(localeToScriptCode("zh-TW"_s)==USCRIPT_TRADITIONAL_HAN);
    CHECK(scriptNameToCode(StringView("cyrl"_s))==USCRIPT_CYRILLIC);
    auto root=BidiContext::create(0,U_LEFT_TO_RIGHT);
    auto unicode=BidiContext::create(1,U_RIGHT_TO_LEFT,false,FromUnicode,root.ptr());
    auto style=BidiContext::create(2,U_LEFT_TO_RIGHT,true,FromStyleOrDOM,unicode.ptr());
    CHECK(style->parent()==unicode.ptr() && style->level()==2);
    auto collapsed=style->copyStackRemovingUnicodeEmbeddingContexts();
    CHECK(collapsed->parent()==root.ptr() && collapsed->level()==2);
    CHECK(collapsed->override() && collapsed->source()==FromStyleOrDOM);
    CHECK(style->parent()==unicode.ptr());
    CHECK(isIsolated(UnicodeBidi::IsolateOverride));
    CHECK(isOverride(UnicodeBidi::IsolateOverride));
    CHECK(!isIsolated(UnicodeBidi::Normal));
    std::printf("[TEXT] checks=%u\n",checks);
    std::puts("[TEXT] native WebCore text boundaries PASS");
    // Upstream WTF retains cached ICU iterators. Let process exit destroy the
    // address space rather than calling u_cleanup while cache objects remain.
    return 0;
}
