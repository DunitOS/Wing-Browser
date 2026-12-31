#include "config.h"
#include "DocumentType.h"
#include "Element.h"
#include "HTMLBodyElement.h"
#include "HTMLDocument.h"
#include "HTMLNames.h"
#include "NodeInlines.h"
#include "ParserContentPolicy.h"
#include "ProcessWarming.h"
#include "Settings.h"
#include <JavaScriptCore/InitializeThreading.h>
#include <wtf/MainThread.h>
#include <wtf/URL.h>
#include <wtf/text/StringView.h>
#include <cstdio>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView) == 16);
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[WC-DOM] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)

int main()
{
    using namespace WebCore;
    unsigned checks = 0;
    JSC::initialize();
    WTF::initializeMainThread();
    ProcessWarming::initializeNames();

    auto settings = Settings::create(nullptr);
    settings->setScriptEnabled(false);
    settings->setLoadsImagesAutomatically(false);
    auto document = HTMLDocument::create(nullptr, settings.get(), URL { "about:blank"_s });
    CHECK(document->isHTMLDocument());
    CHECK(!document->documentElement());

    // Self-contained static data only. No script, external references, or
    // network. The complete HTML document and table force genuine tree
    // construction rather than a pre-made tree.
    document->setMarkupUnsafe(
        "<!DOCTYPE html><html><head><title>Dunit DOM</title></head>"
        "<body><main id='root'><p id='text' title='local'>A &amp; B</p>"
        "<table id='table'><tr><td id='cell'>C</td></tr></table>"
        "</main></body></html>"_s, { });
    CHECK(document->doctype() && document->doctype()->name() == "html"_s);
    CHECK(document->documentElement() && document->documentElement()->hasTagName(HTMLNames::htmlTag));
    CHECK(document->body() && document->body()->hasTagName(HTMLNames::bodyTag));
    CHECK(document->title() == "Dunit DOM"_s);
    auto root = document->getElementById(AtomString("root"_s));
    auto text = document->getElementById(AtomString("text"_s));
    auto table = document->getElementById(AtomString("table"_s));
    auto cell = document->getElementById(AtomString("cell"_s));
    CHECK(root && root->hasTagName(HTMLNames::mainTag));
    CHECK(text && text->hasTagName(HTMLNames::pTag));
    CHECK(text->parentElement() == root.get());
    CHECK(text->getAttribute(HTMLNames::titleAttr) == "local"_s);
    CHECK(text->textContent() == "A & B"_s);
    CHECK(table && table->hasTagName(HTMLNames::tableTag));
    CHECK(cell && cell->hasTagName(HTMLNames::tdTag));
    CHECK(cell->textContent() == "C"_s);
    auto* row = cell->parentElement();
    CHECK(row && row->hasTagName(HTMLNames::trTag));
    auto* tbody = row->parentElement();
    CHECK(tbody && tbody->hasTagName(HTMLNames::tbodyTag));
    CHECK(tbody->parentElement() == table.get());
    CHECK(!document->getElementById(AtomString("missing"_s)));
    std::printf("[WC-DOM] checks=%u\n", checks);
    std::puts("[WC-DOM] genuine static document PASS");
    return 0;
}
