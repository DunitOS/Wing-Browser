#include "DunitPrivateSupervisorClient.h"
#include <cassert>
#include <cstdio>

using Client = Wing::NativeIPC::DunitPrivateSupervisorClient;
using Role = Client::Role;
using CloseResult = Client::CloseResult;
// Pure client/wire controls with a host socketpair. No claim of actual
// Dunit authority or process waits; those belong to actual guest proof.
static void put(uint8_t* p, uint64_t value, unsigned n)
{
    for (unsigned i=0; i<n; ++i) p[i] = static_cast<uint8_t>(value >> (8*i));
}
using Packet = std::array<uint8_t,40>;
static Packet packet(unsigned op, uint32_t web=0, uint32_t net=0, uint32_t status=0)
{
    Packet out{ 'W','N','G','C',1,0,static_cast<uint8_t>(op),0 };
    put(out.data()+8,101,8);
    put(out.data()+16,102,8);
    put(out.data()+24,web,4);
    put(out.data()+28,net,4);
    put(out.data()+32,status,4);
    return out;
}
static void sendPacket(int fd,const Packet& p)
{
    assert(send(fd,p.data(),p.size(),MSG_NOSIGNAL)==static_cast<ssize_t>(p.size()));
}
struct Fixture {
    Client client;
    int peers[3]{-1,-1,-1};
    int endpoints[2]{-1,-1};

    Fixture(bool takeBoth=true)
    {
        for(int i=0;i<3;i++) {
            int pair[2];
            assert(socketpair(AF_UNIX,SOCK_SEQPACKET,0,pair)==0);
            assert(dup2(pair[0],20+i)==20+i);
            close(pair[0]);
            peers[i]=pair[1];
        }
        assert(client.adoptInitialEndpoints());
        assert(client.prepare(101,102));
        assert(client.begin(Role::Web,101));
        assert(client.begin(Role::Network,102));
        Packet got;
        assert(recv(peers[0],got.data(),got.size(),0)==40);
        assert(got==packet(WING_COHORT_SELECT));
        sendPacket(peers[0],packet(WING_COHORT_STARTED,11,12));
        Client::Launch web,net;
        assert(client.take(Role::Web,101,web)==Client::Result::Ready && web.pid==11 && web.endpoint==21);
        endpoints[0]=web.endpoint;
        if(takeBoth) {
            assert(client.take(Role::Network,102,net)==Client::Result::Ready && net.pid==12 && net.endpoint==22);
            endpoints[1]=net.endpoint;
            assert(client.beginGracefulRetirement());
            assert(recv(peers[0],got.data(),got.size(),0)==40);
            assert(got==packet(WING_COHORT_GRACEFUL_RETIRE));
            assert(client.pollGracefulRetirement()==CloseResult::Pending);
        }
    }
    void ready()
    {
        sendPacket(peers[0],packet(WING_COHORT_GRACEFUL_READY,11,12));
        assert(client.pollGracefulRetirement()==CloseResult::Ready);
        assert(client.pollGracefulRetirement()==CloseResult::Pending);
    }
    void retire()
    {
        sendPacket(peers[0],packet(WING_COHORT_RETIRED));
        assert(client.pollGracefulRetirement()==CloseResult::Retired);
        assert(client.pollGracefulRetirement()==CloseResult::Retired);
    }
    ~Fixture()
    {
        client.retire();
        for(int fd:peers) if(fd>=0)close(fd);
        for(int fd:endpoints) if(fd>=0)close(fd);
    }
};
int main()
{
    { Fixture f; f.ready();f.retire(); }
    { Fixture f(false);assert(!f.client.beginGracefulRetirement()); }
    { Fixture f; sendPacket(f.peers[0],packet(WING_COHORT_RETIRED));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; sendPacket(f.peers[0],packet(WING_COHORT_GRACEFUL_READY,12,11));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; auto bad=packet(WING_COHORT_GRACEFUL_READY,11,12);bad[36]=1;sendPacket(f.peers[0],bad);assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; auto bad=packet(WING_COHORT_GRACEFUL_READY,11,12);bad[8]=103;sendPacket(f.peers[0],bad);assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; sendPacket(f.peers[0],packet(WING_COHORT_GRACEFUL_READY,11,12,1));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; sendPacket(f.peers[0],packet(WING_COHORT_GRACEFUL_READY,11,12));sendPacket(f.peers[0],packet(WING_COHORT_RETIRED));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; f.ready();sendPacket(f.peers[0],packet(WING_COHORT_GRACEFUL_READY,11,12));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; f.ready();sendPacket(f.peers[0],packet(WING_COHORT_RETIRED,11,12));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; f.ready();close(f.peers[0]);f.peers[0]=-1;assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; f.ready();f.retire();sendPacket(f.peers[0],packet(WING_COHORT_RETIRED));assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; f.ready();f.retire();close(f.peers[0]);f.peers[0]=-1;assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    { Fixture f; f.ready();auto p=packet(WING_COHORT_RETIRED);assert(send(f.peers[0],p.data(),39,MSG_NOSIGNAL)==39);assert(f.client.pollGracefulRetirement()==CloseResult::Failed); }
    std::puts("UI graceful WNGC host wire controls 14/14 PASS (not guest process waits)");
}
