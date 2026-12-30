#include "cmakeconfig.h"
#include <wtf/MainThread.h>
#include <wtf/URL.h>
#include <wtf/text/WTFString.h>
#include <cstdio>

using namespace WTF;
using namespace WTF::StringLiterals;
#define CHECK(v) do { if (!(v)) { std::printf("WTF_URL_FAIL line=%d\n", __LINE__); return 1; } } while (0)
int main() {
    initializeMainThread();
    URL base("https://example.invalid:443/a/b/index.html?base=1#old"_s);
    CHECK(base.isValid());
    CHECK(base.protocol()=="https"_s);
    CHECK(base.host()=="example.invalid"_s);
    CHECK(!base.port());
    CHECK(base.path()=="/a/b/index.html"_s);
    URL relative(base,"../images/./logo.png?size=2#top"_s);
    CHECK(relative.isValid());
    CHECK(relative.string()=="https://example.invalid/a/images/logo.png?size=2#top"_s);
    CHECK(relative.query()=="size=2"_s);
    CHECK(relative.fragmentIdentifier()=="top"_s);
    std::puts("WTF_URL_RELATIVE_AND_COMPONENTS_PASS");
    URL explicitPort("http://example.invalid:8080/a%20b"_s);
    CHECK(explicitPort.isValid());
    CHECK(explicitPort.port().value_or(0)==8080);
    CHECK(explicitPort.path()=="/a%20b"_s);
    URL international(String::fromUTF8("https://bücher.invalid/"));
    CHECK(international.isValid());
    CHECK(international.host()=="xn--bcher-kva.invalid"_s);
    std::puts("WTF_URL_PORT_AND_IDNA_PASS");
    return 0;
}
