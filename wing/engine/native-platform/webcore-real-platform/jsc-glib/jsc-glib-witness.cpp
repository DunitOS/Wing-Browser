#include "config.h"
#include <JavaScriptCore/JavaScript.h>
#include <wtf/MainThread.h>
#include <wtf/RunLoop.h>
#include <wtf/text/StringView.h>
#include <cstdio>
#include <cstring>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16);
static_assert(USE_GLIB == 1 && USE_GLIB_EVENT_LOOP == 1);
static_assert(ENABLE_C_LOOP && !ENABLE_JIT && !ENABLE_WEBASSEMBLY);

/* Same native main-stack request contract as the previous JSC witness. */
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

static bool expect(JSGlobalContextRef ctx, const char* source, const char* wanted)
{
    auto script = JSStringCreateWithUTF8CString(source);
    JSValueRef exception = nullptr;
    auto value = JSEvaluateScript(ctx, script, nullptr, nullptr, 1, &exception);
    JSStringRelease(script);
    if (exception || !value) return false;
    auto str = JSValueToStringCopy(ctx, value, &exception);
    if (exception || !str) return false;
    char out[128] = {};
    auto n = JSStringGetUTF8CString(str, out, sizeof(out));
    JSStringRelease(str);
    return n && !std::strcmp(out, wanted);
}

int main()
{
    using namespace WTF;
    WTF::initializeMainThread();
    auto& loop = RunLoop::mainSingleton();
    if (!loop.isCurrent() || !loop.mainContext()) return 1;
    auto ctx = JSGlobalContextCreate(nullptr);
    if (!ctx) return 2;
    if (!expect(ctx, "1+2*3", "7")) return 3;
    if (!expect(ctx, "JSON.stringify([1,2,3].map(x=>x*x))", "[1,4,9]")) return 4;
    if (!expect(ctx, "/^[a-z]+$/u.test('dunit')", "true")) return 5;
    if (!expect(ctx, "(()=>{const o={a:5};const get=()=>o.a;return get()+8})()", "13")) return 6;
    std::puts("JSC_GLIB_INTERPRETER_PASS");
    unsigned phase = 0;
    loop.dispatch([&] {
        if (expect(ctx, "globalThis.n=41; n", "41")) phase = 1;
    });
    RunLoop::Timer timer(Ref{loop}, "JSC witness"_s, [&] {
        if (phase==1 && expect(ctx, "++n", "42")) phase = 2;
        loop.stop();
    });
    RunLoop::Timer deadline(Ref{loop}, "JSC deadline"_s, [&] {
        phase=99;
        loop.stop();
    });
    timer.startOneShot(0.01_s);
    deadline.startOneShot(1_s);
    RunLoop::run();
    deadline.stop();
    if (phase!=2 || timer.isActive() || deadline.isActive()) return 7;
    std::puts("JSC_GLIB_RUNLOOP_PASS");
    JSGlobalContextRelease(ctx);
    std::puts("JSC_GLIB_NATIVE_PASS");
    return 0;
}
