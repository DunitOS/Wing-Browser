#include "config.h"
#include <wtf/MainThread.h>
#include <wtf/RunLoop.h>
#include <wtf/text/StringView.h>
#include <glib.h>
#include <cstdio>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16);
static_assert(USE_GLIB == 1 && USE_GLIB_EVENT_LOOP == 1);
int main()
{
    using namespace WTF;
    unsigned checks=0;
    WTF::initializeMainThread();
    auto& loop=RunLoop::mainSingleton();
    if (!loop.isCurrent() || !loop.mainContext()) return 1;
    ++checks;
    unsigned phase=0;
    loop.dispatch([&] { if (phase==0) phase=1; });
    RunLoop::Timer timer(Ref{loop},"native one shot"_s,[&] {
        if (phase==1) phase=2;
        loop.stop();
    });
    timer.startOneShot(0.01_s);
    if (!timer.isActive()) return 2;
    ++checks;
    RunLoop::Timer deadline(Ref{loop},"native deadline"_s,[&] {
        phase=99;
        loop.stop();
    });
    deadline.startOneShot(1_s);
    RunLoop::run();
    deadline.stop();
    if (phase!=2 || timer.isActive() || deadline.isActive()) return 3;
    ++checks;
    loop.dispatch([&] { if (phase==2) phase=3; loop.stop(); });
    RunLoop::run();
    if (phase!=3) return 4;
    ++checks;
    std::printf("[WTF-GLIB] checks=%u\n",checks);
    std::puts("[WTF-GLIB] native runloop PASS");
    return 0;
}
