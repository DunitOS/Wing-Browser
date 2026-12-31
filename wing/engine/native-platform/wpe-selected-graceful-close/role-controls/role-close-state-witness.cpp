#include "DunitPrivateAuxiliaryEndpoint.h"
#include <cstdio>
#include <cstdlib>
using Wing::NativeIPC::DunitPrivateAuxiliaryEndpoint;
static void require(bool b) { if (!b) { std::fputs("WING_ROLE_CLOSE_STATE_FAIL\n",stderr); std::exit(1); } }
constexpr uint64_t own=101, peer=202;
template<typename F> static void withConsumed(F&& f)
{
    int a[2],b[2];
    require(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0,a)==0);
    require(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0,b)==0);
    require(dup2(a[0],DunitPrivateAuxiliaryEndpoint::uiFD)==DunitPrivateAuxiliaryEndpoint::uiFD);
    require(dup2(b[0],DunitPrivateAuxiliaryEndpoint::dataFD)==DunitPrivateAuxiliaryEndpoint::dataFD);
    close(a[0]);close(b[0]);
    DunitPrivateAuxiliaryEndpoint e;
    require(e.adopt(own,peer));int data=e.take(peer);require(data==DunitPrivateAuxiliaryEndpoint::dataFD);
    f(e);close(data);close(DunitPrivateAuxiliaryEndpoint::uiFD);close(a[1]);close(b[1]);
}
int main()
{
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,false));require(!e.cleanComplete()&&!e.readyForCleanExit());require(e.authorizeNormalShutdown());require(e.readyForCleanExit()&&!e.cleanComplete());require(e.completeNormalClose()&&e.cleanComplete());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(e.authorizeNormalShutdown());require(!e.readyForCleanExit());require(e.networkDataCleaned(peer,true));require(e.readyForCleanExit()&&e.completeNormalClose()&&e.cleanComplete());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(e.networkDataCleaned(peer,true));require(!e.readyForCleanExit());require(e.authorizeNormalShutdown());require(e.completeNormalClose()&&e.cleanComplete());});
    withConsumed([](auto& e){require(!e.authorizeNormalShutdown()&&e.failed()&&!e.cleanComplete());});
    withConsumed([](auto& e){require(!e.networkDataCleaned(peer,true)&&e.failed());});
    withConsumed([](auto& e){require(!e.prepareNormalClose(own+1,peer,false)&&e.failed());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(!e.networkDataCleaned(peer,false)&&e.failed());require(!e.authorizeNormalShutdown());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(!e.networkDataCleaned(peer+1,true)&&e.failed());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(!e.prepareNormalClose(own,peer,true)&&e.failed());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,false));e.retire();require(!e.authorizeNormalShutdown()&&e.failed());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(e.authorizeNormalShutdown());require(!e.authorizeNormalShutdown()&&e.failed());});
    withConsumed([](auto& e){require(e.prepareNormalClose(own,peer,true));require(!e.completeNormalClose()&&e.failed());});
    std::puts("WING_ROLE_CLOSE_STATE_PASS: prepared Web; both Network orders; early EOF, wrong IDs, missing EOF, duplicate, parent EOF, unauthorized shutdown rejected");
    return 0;
}
