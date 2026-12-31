// Real native LocalPacket/SealedBuffer fixture for the exact body wire/state.
// This does not instantiate WebKit Encoder/Decoder or execute a browser.
#include "DunitBodyProtocol.h"
#include <dunit/syscall.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
using namespace IPC;
extern char** environ;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "BODY_NATIVE_FAIL line=%d errno=%d\n", __LINE__, errno); return false; } } while (0)
#define MARK(s) do { static const char text[] = s "\n"; CHECK(write(1, text, sizeof text - 1) == static_cast<ssize_t>(sizeof text - 1)); } while (0)
static constexpr uint32_t sizes[2][2] = { {dunitBodyMaxBytes, dunitBodyInlineLimit + 1}, {1000001, 100003} };
static constexpr uint8_t prelude = 0x35;
static constexpr uint8_t donePacket = 0xe7;
static uint8_t payload(unsigned direction, uint64_t serial, uint32_t offset)
{
    return static_cast<uint8_t>((offset * 17U + (offset >> 7U) + 71U * direction + 31U * serial) % 251U);
}
static long packet(long op, int fd, void* data, size_t len, long attachment = 0)
{
    return syscall(SYS_LOCAL_PACKET_OP, op, static_cast<long>(fd), data, static_cast<long>(len), 0L, attachment);
}
static long makeSealed(const void* data, size_t len)
{
    return syscall(SYS_SEALED_BUFFER_OP, 0L, data, static_cast<long>(len), 0L, 0L, 0L);
}
static long sealedSize(int fd)
{
    return syscall(SYS_SEALED_BUFFER_OP, 1L, static_cast<long>(fd), 0L, 0L, 0L, 0L);
}
static unsigned long elapsedMs(const struct timespec& start, const struct timespec& end)
{
    auto ns = (end.tv_sec - start.tv_sec) * 1000000000L + end.tv_nsec - start.tv_nsec;
    return static_cast<unsigned long>(ns / 1000000L);
}
struct Lane {
    unsigned direction;
    DunitBodySenderState sender;
    DunitBodyReceiverState receiver;
    DunitBodyBudgetState budget;
    int retainedFD { -1 };
    uint8_t* incoming { nullptr };
    uint32_t incomingSize { 0 };
    unsigned outgoingComplete { 0 }, incomingComplete { 0 };
    unsigned chunksCopied { 0 }, sealedRetries { 0 };
    bool sentDone { false }, receivedDone { false };
    bool begin()
    {
        CHECK(outgoingComplete < 2);
        return sender.begin(static_cast<uint16_t>(111 + direction), 0x1234U + direction,
            !!direction, sizes[direction][outgoingComplete]);
    }
    bool pump(int fd, bool& progress)
    {
        if (auto ack = receiver.pendingAck()) {
            auto wire = encodeDunitBodyPacket(*ack);
            auto n = packet(1, fd, wire.data(), wire.size());
            if (n == -1 && errno == EAGAIN)
                return true;
            CHECK(n == static_cast<long>(wire.size()));
            CHECK(receiver.didSendAck(*ack));
            progress = true;
        }
        if (auto chunk = sender.next()) {
            if (retainedFD == -1) {
                auto* bytes = static_cast<uint8_t*>(malloc(chunk->length));
                CHECK(bytes);
                for (uint32_t i = 0; i < chunk->length; ++i)
                    bytes[i] = payload(direction, chunk->identity.serial, chunk->offset + i);
                long sealed = makeSealed(bytes, chunk->length);
                CHECK(sealed >= 0 && sealed < INT32_MAX);
                retainedFD = static_cast<int>(sealed);
                memset(bytes, 0xfe, chunk->length); // real immutable snapshot survives source mutation.
                free(bytes);
                CHECK(sealedSize(retainedFD) == chunk->length && fcntl(retainedFD, F_GETFD) == FD_CLOEXEC);
            }
            auto wire = encodeDunitBodyPacket(*chunk);
            auto n = packet(3, fd, wire.data(), wire.size(), retainedFD);
            if (n == -1 && errno == EAGAIN) {
                ++sealedRetries;
                return true; // do not reseal, advance or release.
            }
            CHECK(n == static_cast<long>(wire.size()));
            CHECK(sender.didSend(*chunk));
            CHECK(close(retainedFD) == 0);
            retainedFD = -1;
            progress = true;
        }
        if (outgoingComplete == 2 && incomingComplete == 2 && !receiver.active() && !sentDone) {
            uint8_t byte = donePacket;
            long n = packet(1, fd, &byte, 1);
            if (n == -1 && errno == EAGAIN)
                return true;
            CHECK(n == 1);
            sentDone = true;
            progress = true;
        }
        return true;
    }
    bool receive(int fd, bool& progress)
    {
        DunitBodyWire wire { };
        auto n = packet(2, fd, wire.data(), wire.size());
        uint32_t received = UINT32_MAX;
        bool attached = false;
        if (n == -1 && errno == EOPNOTSUPP) {
            n = packet(4, fd, wire.data(), wire.size(), reinterpret_cast<long>(&received));
            CHECK(n == static_cast<long>(wire.size()) && received < INT32_MAX);
            attached = true;
        } else if (n == -1 && errno == EAGAIN)
            return true;
        if (n == 1) {
            CHECK(!attached && wire[0] == donePacket && incomingComplete == 2 && !receiver.active() && !receivedDone);
            receivedDone = true;
            progress = true;
            return true;
        }
        CHECK(n == static_cast<long>(wire.size()));
        auto header = decodeDunitBodyPacket(wire);
        CHECK(header);
        if (header->kind == DunitBodyKind::Ack) {
            CHECK(!attached && sender.acknowledge(*header));
            if (!sender.active()) {
                ++outgoingComplete;
                CHECK(outgoingComplete <= 2);
                if (outgoingComplete < 2)
                    CHECK(begin());
            }
        } else {
            CHECK(attached && receiver.accepts(*header));
            auto other = 1U - direction;
            CHECK(incomingComplete < 2 && header->identity.serial == incomingComplete + 1
                && header->identity.total == sizes[other][incomingComplete]
                && header->identity.message == 111U + other && header->identity.destination == 0x1234U + other
                && header->identity.sync == !!other);
            if (!receiver.active()) {
                CHECK(!incoming && budget.reserve(header->identity.total));
                incomingSize = header->identity.total;
                incoming = static_cast<uint8_t*>(malloc(incomingSize));
                CHECK(incoming);
            }
            CHECK(incoming && incomingSize == header->identity.total);
            int sealed = static_cast<int>(received);
            CHECK(sealedSize(sealed) == header->length && fcntl(sealed, F_GETFD) == FD_CLOEXEC);
            void* mapped = mmap(nullptr, header->length, PROT_READ, MAP_SHARED, sealed, 0);
            CHECK(mapped != MAP_FAILED);
            memcpy(incoming + header->offset, mapped, header->length);
            CHECK(munmap(mapped, header->length) == 0 && close(sealed) == 0);
            CHECK(receiver.didCopy(*header));
            ++chunksCopied;
            if (receiver.complete()) {
                for (uint32_t i = 0; i < incomingSize; ++i)
                    CHECK(incoming[i] == payload(other, header->identity.serial, i));
                free(incoming); incoming = nullptr;
                CHECK(budget.release(incomingSize)); incomingSize = 0;
                ++incomingComplete;
            }
        }
        progress = true;
        return true;
    }
    bool run(int fd)
    {
        struct timespec start, end;
        CHECK(clock_gettime(CLOCK_MONOTONIC, &start) == 0);
        while (!(sentDone && receivedDone)) {
            bool progress = false;
            CHECK(pump(fd, progress));
            if (sentDone && receivedDone)
                break;
            CHECK(receive(fd, progress));
            if (!progress) {
                short events = POLLIN;
                if (receiver.pendingAck() || sender.next() || (outgoingComplete == 2 && incomingComplete == 2 && !sentDone))
                    events |= POLLOUT;
                struct pollfd poller { fd, events, 0 };
                int result = poll(&poller, 1, 20000);
                CHECK(result == 1 && (poller.revents & events) && !(poller.revents & (POLLERR | POLLNVAL)));
            }
            CHECK(clock_gettime(CLOCK_MONOTONIC, &end) == 0 && elapsedMs(start, end) < 120000);
        }
        CHECK(clock_gettime(CLOCK_MONOTONIC, &end) == 0);
        CHECK(outgoingComplete == 2 && incomingComplete == 2 && !sender.active() && !receiver.active() && !incoming
            && !budget.bytes() && !budget.messages() && retainedFD == -1);
        printf("BODY_NATIVE_DIRECTION_PASS side=%u chunks=%u retries=%u elapsed_ms=%lu\n", direction, chunksCopied, sealedRetries, elapsedMs(start, end));
        fflush(stdout);
        return true;
    }
};
static bool child()
{
    for (unsigned i = 0; i < 8; ++i) {
        struct pollfd poller { 10, POLLIN, 0 };
        CHECK(poll(&poller, 1, 20000) == 1 && (poller.revents & POLLIN));
        uint8_t byte = 0;
        CHECK(packet(2, 10, &byte, 1) == 1 && byte == prelude);
    }
    Lane lane { 1, {}, {} , {} };
    CHECK(lane.begin() && lane.run(10));
    CHECK(close(10) == 0);
    MARK("BODY_NATIVE_CHILD_PASS exact bidirectional immutable body protocol");
    return true;
}
static bool malformedControl()
{
    int pair[2];
    CHECK(socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_NONBLOCK | SOCK_CLOEXEC, 0, pair) == 0);
    DunitBodyPacket header { DunitBodyKind::Chunk, {1, 0x1234, dunitBodyInlineLimit + 1, 111, false}, 0, dunitBodyInlineLimit + 1 };
    auto wire = encodeDunitBodyPacket(header);
    auto corrupted = wire; corrupted[47] = 1;
    uint8_t bytes[17] { };
    long sealed = makeSealed(bytes, sizeof bytes);
    CHECK(sealed >= 0 && sealed < INT32_MAX && packet(3, pair[0], corrupted.data(), corrupted.size(), sealed) == static_cast<long>(corrupted.size()));
    CHECK(close(static_cast<int>(sealed)) == 0);
    DunitBodyWire readWire { };
    CHECK(packet(2, pair[1], readWire.data(), readWire.size()) == -1 && errno == EOPNOTSUPP);
    uint32_t received = UINT32_MAX;
    CHECK(packet(4, pair[1], readWire.data(), readWire.size(), reinterpret_cast<long>(&received)) == static_cast<long>(readWire.size()) && received < INT32_MAX);
    CHECK(readWire == corrupted && !decodeDunitBodyPacket(readWire) && sealedSize(static_cast<int>(received)) == sizeof bytes);
    CHECK(close(static_cast<int>(received)) == 0);
    CHECK(packet(1, pair[0], wire.data(), wire.size()) == static_cast<long>(wire.size()));
    CHECK(packet(2, pair[1], readWire.data(), readWire.size()) == static_cast<long>(readWire.size()));
    // Canonical chunk via ordinary op1 lacks required sealed attachment; a
    // protocol recipient cannot accept it despite its valid pure wire header.
    CHECK(decodeDunitBodyPacket(readWire) == header && decodeDunitBodyPacket(readWire)->kind == DunitBodyKind::Chunk);
    DunitBodySenderState sender;
    CHECK(sender.begin(111, 0x1234, false, dunitBodyInlineLimit + 1));
    CHECK(sender.didSend(header));
    auto wrong = header.acknowledgement(); wrong.identity.destination++;
    wire = encodeDunitBodyPacket(wrong);
    CHECK(packet(1, pair[0], wire.data(), wire.size()) == static_cast<long>(wire.size()));
    CHECK(packet(2, pair[1], readWire.data(), readWire.size()) == static_cast<long>(readWire.size()));
    CHECK(decodeDunitBodyPacket(readWire) == wrong && !sender.acknowledge(wrong) && sender.waiting());
    CHECK(close(pair[0]) == 0 && packet(2, pair[1], readWire.data(), readWire.size()) == 0 && close(pair[1]) == 0);
    MARK("BODY_NATIVE_MALFORMED_EOF_PASS actual malformed sealed header wrong ACK attachmentless chunk and EOF");
    return true;
}
static bool parent()
{
    int endpoints[2];
    CHECK(socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_NONBLOCK | SOCK_CLOEXEC, 0, endpoints) == 0);
    CHECK(endpoints[0] != 10 && endpoints[1] != 10);
    for (unsigned i = 0; i < 8; ++i) {
        uint8_t byte = prelude;
        CHECK(packet(1, endpoints[0], &byte, 1) == 1);
    }
    Lane lane { 0, {}, {}, {} };
    CHECK(lane.begin());
    bool progress = false;
    CHECK(lane.pump(endpoints[0], progress) && !progress && lane.retainedFD >= 0 && lane.sealedRetries == 1 && lane.sender.next());
    MARK("BODY_NATIVE_EAGAIN_PASS full queue retained exact sealed chunk and serial");
    posix_spawn_file_actions_t actions;
    CHECK(posix_spawn_file_actions_init(&actions) == 0);
    CHECK(posix_spawn_file_actions_adddup2(&actions, endpoints[1], 10) == 0);
    char path[] = "/app/body_transport"; char arg[] = "child"; char* args[] = { path, arg, nullptr };
    pid_t pid; int status;
    CHECK(posix_spawn(&pid, path, &actions, nullptr, args, environ) == 0);
    CHECK(posix_spawn_file_actions_destroy(&actions) == 0 && close(endpoints[1]) == 0);
    CHECK(lane.run(endpoints[0]) && lane.sealedRetries >= 1);
    CHECK(waitpid(pid, &status, 0) == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0);
    CHECK(close(endpoints[0]) == 0 && malformedControl());
    MARK("BODY_NATIVE_PASS full duplex four bodies max4MiB exact contents and per-chunk ACKs");
    return true;
}
int main(int argc, char**) { return (argc > 1 ? child() : parent()) ? 0 : 1; }
