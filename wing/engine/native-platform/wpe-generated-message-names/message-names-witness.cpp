#include "config.h"
#include "MessageNames.h"
#include <cstdio>
#include <cstring>
using namespace IPC;
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
int main()
{
    const struct { MessageName name; ReceiverName receiver; const char* text; } checks[] {
        {MessageName::WebPage_SetBackgroundColor, ReceiverName::WebPage, "WebPage_SetBackgroundColor"},
        {MessageName::WebPageProxy_DidChangeProgress, ReceiverName::WebPageProxy, "WebPageProxy_DidChangeProgress"},
        {MessageName::WebPageProxy_DidFinishDocumentLoadForFrame, ReceiverName::WebPageProxy, "WebPageProxy_DidFinishDocumentLoadForFrame"}
    };
    for (auto check : checks) {
        if (receiverName(check.name) != check.receiver || std::strcmp(description(check.name).characters(), check.text) || messageIsSync(check.name))
            return 1;
    }
    std::puts("WPE_GENERATED_MESSAGE_NAMES_NATIVE_PASS");
    std::printf("WPE_GENERATED_MESSAGE_TABLE_COUNT %zu\n", static_cast<size_t>(MessageName::Count));
    return 0;
}
