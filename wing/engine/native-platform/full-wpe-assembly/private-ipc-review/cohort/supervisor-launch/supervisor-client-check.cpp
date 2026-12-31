#include "DunitPrivateSupervisorClient.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

using Client = Wing::NativeIPC::DunitPrivateSupervisorClient;
using Role = Client::Role;
using Result = Client::Result;
static constexpr uint64_t webCore = 0x1122334455667788ULL;
static constexpr uint64_t netCore = 0x8877665544332211ULL;
static constexpr uint32_t webPID = 1001;
static constexpr uint32_t netPID = 1002;

static void put(uint8_t* out, uint64_t value, unsigned n)
{
    for (unsigned i = 0; i < n; ++i)
        out[i] = static_cast<uint8_t>(value >> (i * 8));
}

static void packet(uint8_t* out, unsigned op, uint32_t wpid, uint32_t npid)
{
    memset(out, 0, WING_COHORT_PACKET_BYTES);
    memcpy(out, WING_COHORT_MAGIC, 4);
    put(out + 4, WING_COHORT_VERSION, 2);
    put(out + 6, op, 2);
    put(out + WING_COHORT_WEB_CORE_OFFSET, webCore, 8);
    put(out + WING_COHORT_NET_CORE_OFFSET, netCore, 8);
    put(out + WING_COHORT_WEB_PID_OFFSET, wpid, 4);
    put(out + WING_COHORT_NET_PID_OFFSET, npid, 4);
}

struct Peer {
    int control = -1;
    int web = -1;
    int network = -1;
    static int pair(int fd)
    {
        int fds[2];
        assert(!socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC | SOCK_NONBLOCK, 0, fds));
        // Fixture has only low numbered fresh descriptors; no peer may be
        // overwritten by the exact production UI slot.
        assert(fds[0] != fd && fds[1] != fd);
        assert(dup2(fds[0], fd) == fd);
        assert(!close(fds[0]));
        return fds[1];
    }
    Peer()
        : control(pair(WING_SUPERVISOR_FD))
        , web(pair(WING_UI_WEB_FD))
        , network(pair(WING_UI_NETWORK_FD))
    {
    }
    ~Peer()
    {
        if (control >= 0)
            close(control);
        close(web);
        close(network);
    }
    void select(Client& c, bool reverse)
    {
        assert(c.adoptInitialEndpoints());
        assert((fcntl(WING_SUPERVISOR_FD, F_GETFD) & FD_CLOEXEC));
        assert((fcntl(WING_UI_WEB_FD, F_GETFD) & FD_CLOEXEC));
        assert((fcntl(WING_UI_NETWORK_FD, F_GETFD) & FD_CLOEXEC));
        assert(c.prepare(webCore, netCore));
        uint8_t actual[WING_COHORT_PACKET_BYTES + 1], expected[WING_COHORT_PACKET_BYTES];
        auto first = reverse ? Role::Network : Role::Web;
        auto second = reverse ? Role::Web : Role::Network;
        auto firstID = reverse ? netCore : webCore;
        auto secondID = reverse ? webCore : netCore;
        assert(c.begin(first, firstID));
        assert(recv(control, actual, sizeof actual, MSG_DONTWAIT) < 0 && errno == EAGAIN);
        Client::Launch l;
        assert(c.take(first, firstID, l) == Result::Pending && l.endpoint == -1 && l.pid == 0);
        assert(c.begin(second, secondID));
        assert(recv(control, actual, sizeof actual, MSG_DONTWAIT) == WING_COHORT_PACKET_BYTES);
        packet(expected, WING_COHORT_SELECT, 0, 0);
        assert(!memcmp(expected, actual, sizeof expected));
        assert(recv(control, actual, sizeof actual, MSG_DONTWAIT) < 0 && errno == EAGAIN);
    }
    void ack()
    {
        uint8_t wire[WING_COHORT_PACKET_BYTES];
        packet(wire, WING_COHORT_STARTED, webPID, netPID);
        assert(send(control, wire, sizeof wire, MSG_DONTWAIT | MSG_NOSIGNAL) == sizeof wire);
    }
    static void sameEndpoint(int fd, int peer, uint8_t value)
    {
        uint8_t actual = 0;
        assert(send(peer, &value, 1, MSG_DONTWAIT | MSG_NOSIGNAL) == 1);
        assert(recv(fd, &actual, 1, MSG_DONTWAIT) == 1 && actual == value);
    }
};

static void positive(bool reverse)
{
    Peer p;
    Client c;
    p.select(c, reverse);
    p.ack();
    Client::Launch web, network;
    if (reverse) {
        assert(c.take(Role::Network, netCore, network) == Result::Ready);
        assert(c.take(Role::Web, webCore, web) == Result::Ready);
    } else {
        assert(c.take(Role::Web, webCore, web) == Result::Ready);
        assert(c.take(Role::Network, netCore, network) == Result::Ready);
    }
    assert(web.pid == webPID && network.pid == netPID);
    assert(web.endpoint == WING_UI_WEB_FD && network.endpoint == WING_UI_NETWORK_FD);
    Peer::sameEndpoint(web.endpoint, p.web, 0xA1);
    Peer::sameEndpoint(network.endpoint, p.network, 0xB2);
    // Duplicate take retires but cannot close already transferred FDs.
    Client::Launch duplicate;
    assert(c.take(Role::Web, webCore, duplicate) == Result::Failed && duplicate.endpoint == -1);
    Peer::sameEndpoint(web.endpoint, p.web, 0xC3);
    Peer::sameEndpoint(network.endpoint, p.network, 0xD4);
    assert(!close(web.endpoint));
    assert(!close(network.endpoint));
}

static void malformed(unsigned test)
{
    Peer p;
    Client c;
    p.select(c, false);
    uint8_t wire[WING_COHORT_PACKET_BYTES + 1] = {};
    packet(wire, WING_COHORT_STARTED, webPID, netPID);
    size_t size = WING_COHORT_PACKET_BYTES;
    switch (test) {
    case 0: wire[0] = 0; break; // magic
    case 1: wire[4] = 2; break; // version
    case 2: wire[6] = WING_COHORT_FAILED; break;
    case 3: wire[WING_COHORT_WEB_CORE_OFFSET] ^= 1; break;
    case 4: put(wire + WING_COHORT_WEB_PID_OFFSET, netPID, 4); break; // same PID
    case 5: wire[WING_COHORT_STATUS_OFFSET] = 1; break;
    case 6: wire[WING_COHORT_RESERVED_OFFSET] = 1; break;
    case 7: --size; break;
    case 8: ++size; break;
    case 9: p.ack(); break; // duplicate STARTED queued
    case 10: put(wire + WING_COHORT_WEB_PID_OFFSET, 0, 4); break;
    case 11: put(wire + WING_COHORT_NET_PID_OFFSET, 0xffffffffu, 4); break;
    }
    assert(send(p.control, wire, size, MSG_DONTWAIT | MSG_NOSIGNAL) == static_cast<ssize_t>(size));
    Client::Launch l;
    assert(c.take(Role::Web, webCore, l) == Result::Failed && l.endpoint == -1 && l.pid == 0);
    assert(c.take(Role::Network, netCore, l) == Result::Failed);
    assert(fcntl(WING_UI_WEB_FD, F_GETFD) == -1 && errno == EBADF);
    assert(fcntl(WING_UI_NETWORK_FD, F_GETFD) == -1 && errno == EBADF);
}

static void cancelAndEOF()
{
    {
        Peer p;
        Client c;
        p.select(c, false);
        assert(!close(p.control));
        p.control = -1;
        Client::Launch l;
        assert(c.take(Role::Web, webCore, l) == Result::Failed);
        assert(fcntl(WING_UI_WEB_FD, F_GETFD) == -1 && errno == EBADF);
    }
    {
        Peer p;
        Client c;
        p.select(c, true);
        p.ack();
        c.retire();
        Client::Launch l;
        assert(c.take(Role::Network, netCore, l) == Result::Failed);
        assert(fcntl(WING_UI_WEB_FD, F_GETFD) == -1 && errno == EBADF);
    }
    {
        Peer p;
        Client c;
        assert(c.adoptInitialEndpoints());
        assert(c.prepare(webCore, netCore));
        assert(c.begin(Role::Web, webCore));
        assert(!c.begin(Role::Web, webCore));
        assert(!c.begin(Role::Network, netCore));
    }
    {
        Peer p;
        Client c;
        assert(c.adoptInitialEndpoints());
        assert(!c.prepare(UINT64_MAX - 1, netCore));
    }
}

int main()
{
    positive(false);
    positive(true);
    for (unsigned i = 0; i < 12; ++i)
        malformed(i);
    cancelAndEOF();
    puts("WING_SUPERVISOR_CLIENT_PASS: exact select, both orders, actual private pair ownership, malformed/duplicate/EOF/cancel rejected");
    return 0;
}
