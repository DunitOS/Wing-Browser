// One real musl C++ CRT owns the executable. Rust SDK owns its Window and
// private allocator only. No second _start or host transport.
extern "C" int wing_sdk_native_run();

#if defined(WING_DUNIT_SELECTED_UI)
#include "config.h"
#include "DunitPrivateCohortLauncher.h"
#include "DunitPrivateSupervisorClient.h"
#include "WebKitInitialize.h"
#include "WebKitNetworkSessionPrivate.h"
#include "dunit-wing-fonts.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <string_view>
#include <dunit/posix-sockets.h>
#include <memory>
#include <sys/socket.h>
#include <unistd.h>
#include <utility>
#include <wtf/StdLibExtras.h>

extern "C" int wing_sdk_native_run_selected(uint32_t expected_dwm_pid);

namespace {
using Owner = Wing::NativeIPC::DunitPrivateSupervisorClient;
// One fixed PID1-supplied owner; consumed exactly once by the actual private
// GObject network session. No Rust FFI changes or generic FD/PID map.
std::shared_ptr<Owner> pendingOwner;

// Selected developer entry only; fixed diagnostic stages, not acceptance.
void traceStartup(const char* stage)
{
    std::fputs(stage, stdout);
    std::fflush(stdout);
}
}

extern "C" WebKitNetworkSession* wing_dunit_selected_session_new()
{
    auto owner = std::exchange(pendingOwner, { });
    if (!owner)
        return nullptr;
    traceStartup("WING-INIT font-install begin\n");
    if (!dunit_wing_fonts_install()) {
        owner->retire();
        return nullptr;
    }
    traceStartup("WING-INIT font-install ready\n");
    traceStartup("WING-INIT webkit-initialize begin\n");
    WebKit::webkitInitialize(); // actual WebKit/RunLoop, before lazy network lookup
    traceStartup("WING-INIT webkit-initialize returned\n");
    traceStartup("WING-INIT private-session-factory begin\n");
    auto* session = webkitNetworkSessionNewDunitPrivate(WTF::move(owner));
    traceStartup(session ? "WING-INIT private-session-factory returned\n" : "WING-INIT private-session-factory null\n");
    return session;
}

extern "C" int wing_dunit_selected_session_begin_close(WebKitNetworkSession* session)
{
    auto owner = webkitNetworkSessionDunitPrivateCohort(session).lock();
    return owner && owner->beginGracefulClose() ? 0 : -1;
}

extern "C" int wing_dunit_selected_session_poll_close(WebKitNetworkSession* session)
{
    auto owner = webkitNetworkSessionDunitPrivateCohort(session).lock();
    if (!owner)
        return -1;
    using Result = WebKit::DunitPrivateCohortLifecycle::CloseResult;
    switch (owner->pollGracefulClose()) {
    case Result::Pending: return 0;
    case Result::Complete: return 1;
    case Result::Failed: return -1;
    }
    return -1;
}

extern "C" int wing_dunit_selected_session_expected_web_close(WebKitNetworkSession* session)
{
    auto owner = webkitNetworkSessionDunitPrivateCohort(session).lock();
    return owner && owner->isExpectedWebClose();
}

int main(int argc, char** argv)
{
    if (argc != 3)
        return EXIT_FAILURE;
    auto args = unsafeMakeSpan(argv, argc);
    if (std::string_view(args[1]) != "--dunit-private-cohort")
        return EXIT_FAILURE;
    std::string_view expectedText(args[2]);
    if (expectedText.empty() || expectedText.front() == '0')
        return EXIT_FAILURE;
    uint32_t expectedDwmPid = 0;
    for (char c : expectedText) {
        if (c < '0' || c > '9')
            return EXIT_FAILURE;
        auto digit = static_cast<uint32_t>(c - '0');
        if (expectedDwmPid > (UINT32_MAX - digit) / 10)
            return EXIT_FAILURE;
        expectedDwmPid = expectedDwmPid * 10 + digit;
    }
    if (expectedDwmPid <= 1 || expectedDwmPid == UINT32_MAX)
        return EXIT_FAILURE;
    const char* root = std::getenv("DUNIT_NET_ROOT");
    const char* pid1 = std::getenv("DUNIT_NET_SUPERVISOR");
    const char* count = std::getenv("DUNIT_NET_COUNT");
    if (!root || *root || !pid1 || *pid1 || !count || *count || dunit_socket_use_grant(0))
        return EXIT_FAILURE;
    for (int family : { AF_INET, AF_INET6 }) {
        int fd = socket(family, SOCK_STREAM, 0);
        if (fd >= 0) {
            close(fd);
            return EXIT_FAILURE;
        }
        if (errno != EACCES)
            return EXIT_FAILURE;
    }
    auto owner = std::make_shared<Owner>();
    if (!owner->adoptInitialEndpoints())
        return EXIT_FAILURE;
    pendingOwner = owner;
    int status = wing_sdk_native_run_selected(expectedDwmPid);
    pendingOwner.reset();
    owner->retire(); // PID1 owns all child termination and reap
    return status;
}
#else
int main() { return wing_sdk_native_run(); }
#endif
