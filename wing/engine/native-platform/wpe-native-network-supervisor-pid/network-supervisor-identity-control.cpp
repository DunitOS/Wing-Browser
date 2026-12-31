// Pure exact production helper control. A numeric test sender is not a
// kernel-authenticated grant; real scope/ACK is only the selected-role guest.
#include "DunitPrivateNetworkSupervisorIdentity.h"
#include <cstdio>
#include <initializer_list>
#ifdef __DUNIT__
#include <dunit/syscall.h>
#include <unistd.h>
#include <dunit/main-stack.h>
DUNIT_REQUEST_MAIN_STACK_BYTES(1048576u);
#endif
using Identity = Wing::NativeIPC::DunitPrivateNetworkSupervisorIdentity;
static unsigned failures;
static void check(bool result, const char* stage)
{
    if (!result) { std::printf("WING_NET_SUPERVISOR_PID_FAIL %s\n",stage); ++failures; }
}
int main()
{
    const char* rejected[] { nullptr, "", "0", "00", "01", "02", "+2", "-2", " 2", "2 ", "2abc", "2\n", "4294967296", "12345678901234567890" };
    for (auto value : rejected) {
        Identity state;
        check(!state.captureExpected(value, 12) && !state.expected() && !state.authenticated(),"invalid canonical decimal");
        check(!state.bindAuthenticated(2) && !state.captureExpected("2",12),"sticky invalid capture");
    }
    Identity wrongSelf;
    check(!wrongSelf.captureExpected("12",12) && !wrongSelf.expected(),"self rejected");
    Identity badSelf;
    check(!badSelf.captureExpected("2",0),"zero self rejected");
    struct Valid { const char* text; uint32_t value; };
    for (auto input : { Valid{"1",1}, Valid{"2",2}, Valid{"56789",56789}, Valid{"4294967295",UINT32_MAX} }) {
        Identity state;
        check(state.captureExpected(input.text,12) && state.expected()==input.value && !state.authenticated(),"full positive u32 domain");
        check(!state.captureExpected("11",12) && state.expected()==input.value,"expected single use");
        uint32_t wrong = input.value == 1 ? 2 : 1;
        check(!state.matchesExpected(0) && !state.matchesExpected(wrong) && !state.bindAuthenticated(wrong) && !state.authenticated(),"wrong sender rejected");
        check(state.matchesExpected(input.value) && state.bindAuthenticated(input.value) && state.authenticated()==input.value,"bind exact sender only");
        check(!state.bindAuthenticated(input.value) && !state.bindAuthenticated(wrong) && state.authenticated()==input.value,"auth binding immutable");
    }
#ifdef __DUNIT__
    auto own=syscall(SYS_GET_PID,0L,0L,0L,0L,0L,0L);
    check(own>0 && static_cast<uint64_t>(own)<=UINT32_MAX,"actual native own pid");
    if (own>0 && static_cast<uint64_t>(own)<=UINT32_MAX) {
        char pidText[16]; std::snprintf(pidText,sizeof(pidText),"%u",static_cast<uint32_t>(own));
        Identity self;
        check(!self.captureExpected(pidText,static_cast<uint32_t>(own)),"actual native self rejected");
        Identity expected;
        auto peer=own==2 ? 3u:2u; std::snprintf(pidText,sizeof(pidText),"%u",peer);
        check(expected.captureExpected(pidText,static_cast<uint32_t>(own)) && expected.expected()==peer && !expected.authenticated(),"native non1 expected metadata only");
    }
#endif
    if (failures) return 1;
    std::puts("WING_NET_SUPERVISOR_PID_PASS: canonical u32, non1, overflow, self, wrong sender, one-shot identity");
    return 0;
}
