// Real WebCore standard UA and validity, with genuine WTF initialization.
#include "config.h"
#include "HTTPParsers.h"
#include "UserAgent.h"
#include <wtf/MainThread.h>
#include <wtf/text/CString.h>
#include <wtf/text/WTFString.h>
#include <dunit/main-stack.h>
#include <cstdio>
#include <cstring>
DUNIT_REQUEST_MAIN_STACK_BYTES(1048576u);
int main()
{
    WTF::initializeMainThread();
    String agent = WebCore::standardUserAgent();
    auto utf8 = agent.utf8();
    if (!WebCore::isValidUserAgentHeaderValue(agent) || !utf8.length())
        return 1;
    static constexpr char prefix[] = "Mozilla/5.0 (DunitOS; x86_64) ";
    if (std::strncmp(utf8.data(), prefix, sizeof(prefix)-1))
        return 2;
    if (!std::strstr(utf8.data(), "AppleWebKit/605.1.15") || !std::strstr(utf8.data(), "Version/60.5 Safari/605.1.15"))
        return 3;
    String branded = WebCore::standardUserAgent("WingNativeControl"_s, "1"_s);
    auto brandedUTF8 = branded.utf8();
    if (!WebCore::isValidUserAgentHeaderValue(branded) || !std::strstr(brandedUTF8.data(), "WingNativeControl/1"))
        return 4;
    std::printf("WING_NATIVE_UA_VALUE '%s'\n", utf8.data());
    std::puts("WING_NATIVE_UA_PASS: real WebCore default and branded UA valid, Dunit x86-64 identity");
    return 0;
}
