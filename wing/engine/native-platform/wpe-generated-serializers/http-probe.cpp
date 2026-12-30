#include "config.h"
#include "HTTPHeaderNames.h"
#include <wtf/text/StringView.h>
#include <cstdio>
#include <array>
#define CHECK(x) do { if (!(x)) { std::printf("[HTTP-NAMES] FAIL line=%d\n", __LINE__); return 1; } } while (0)
int main()
{
    using namespace WebCore;
    for (unsigned i = 0; i < numHTTPHeaderNames; ++i) {
        auto expected = static_cast<HTTPHeaderName>(i);
        auto literal = httpHeaderNameString(expected);
        HTTPHeaderName actual {};
        CHECK(findHTTPHeaderName(WTF::StringView(literal), actual) && actual == expected);
        std::array<char, maxHTTPHeaderNameLength> lower {};
        std::array<char16_t, maxHTTPHeaderNameLength> wide {};
        unsigned j = 0;
        for (char c : literal.span()) {
            lower[j] = c >= 'A' && c <= 'Z' ? c + ('a' - 'A') : c;
            wide[j] = static_cast<char16_t>(lower[j]);
            ++j;
        }
        CHECK(findHTTPHeaderName(WTF::StringView(std::span<const char>(lower.data(), j)), actual) && actual == expected);
        CHECK(findHTTPHeaderName(WTF::StringView(std::span<const char16_t>(wide.data(), j)), actual) && actual == expected);
    }
    std::printf("[HTTP-NAMES] generated upstream native roundtrips=%u case=lower utf16=PASS\n", numHTTPHeaderNames);
    return 0;
}
