#include "DunitBodyProtocol.h"
#include <cassert>
#include <cstdint>
using namespace IPC;

static void transfer(uint32_t size, uint64_t expectedSerial, DunitBodySenderState& sender, DunitBodyReceiverState& receiver)
{
    assert(sender.begin(0, 0x1234, true, size)); // MessageName zero is legal.
    assert(!sender.begin(1, 0, false, size));
    uint32_t offset = 0;
    while (sender.active()) {
        auto next = sender.next();
        assert(next && next->valid() && next->offset == offset && next->identity.serial == expectedSerial);
        auto wire = encodeDunitBodyPacket(*next);
        assert(dunitBodyHasMagic(wire) && decodeDunitBodyPacket(wire) == next);
        assert(wire[16] == static_cast<uint8_t>(expectedSerial));
        for (auto index : { 8U, 11U, 14U, 44U, 47U }) {
            auto malformed = wire; malformed[index] ^= 0x80;
            assert(!decodeDunitBodyPacket(malformed));
        }
        assert(!decodeDunitBodyPacket(std::span<const uint8_t>(wire).first(wire.size() - 1)));
        auto badKind = wire; badKind[9] = 3; assert(!decodeDunitBodyPacket(badKind));
        auto badSync = wire; badSync[10] = 2; assert(!decodeDunitBodyPacket(badSync));
        auto bad = *next; bad.identity.serial++; assert(!receiver.accepts(bad));
        bad = *next; bad.offset++; assert(!receiver.accepts(bad));
        bad = *next; bad.length--; assert(!receiver.accepts(bad));
        assert(sender.next() == next); // EAGAIN: state/bytes unchanged until wire-send.
        assert(!sender.acknowledge(next->acknowledgement())); // ACK before actual send.
        assert(sender.didSend(*next) && !sender.didSend(*next) && !sender.next());
        assert(receiver.accepts(*next) && receiver.didCopy(*next));
        assert(!receiver.accepts(*next)); // no second chunk before wire ACK.
        auto ack = receiver.pendingAck();
        assert(ack == next->acknowledgement() && ack->valid());
        bad = *ack; bad.identity.destination++; assert(!sender.acknowledge(bad) && !receiver.didSendAck(bad));
        bad = *ack; bad.identity.sync = !bad.identity.sync; assert(!sender.acknowledge(bad));
        bad = *ack; bad.identity.message++; assert(!sender.acknowledge(bad));
        bad = *ack; bad.offset--; assert(!sender.acknowledge(bad));
        assert(receiver.pendingAck() == ack); // EAGAIN: resume exact ACK.
        assert(receiver.didSendAck(*ack) && !receiver.didSendAck(*ack));
        assert(sender.acknowledge(*ack) && !sender.acknowledge(*ack));
        offset = ack->offset;
        assert(!receiver.accepts(*next));
    }
    assert(offset == size && !receiver.active() && !receiver.pendingAck());
}
int main()
{
    DunitBodySenderState sender;
    DunitBodyReceiverState receiver;
    assert(!sender.begin(0, 0, false, dunitBodyInlineLimit));
    assert(!sender.begin(0, 0, false, dunitBodyMaxBytes + 1));
    transfer(dunitBodyInlineLimit + 1, 1, sender, receiver);
    transfer(dunitBodyChunkBytes, 2, sender, receiver);
    transfer(dunitBodyChunkBytes + 1, 3, sender, receiver);
    transfer(dunitBodyMaxBytes, 4, sender, receiver);
    sender.close(); receiver.close();
    assert(!sender.begin(0, 0, false, dunitBodyChunkBytes));
    assert(!receiver.accepts({ DunitBodyKind::Chunk, {5, 0, dunitBodyChunkBytes, 0, false}, 0, dunitBodyChunkBytes }));

    DunitBodyBudgetState budget;
    assert(!budget.reserve(dunitBodyInlineLimit));
    assert(budget.reserve(dunitBodyMaxBytes) && budget.reserve(dunitBodyMaxBytes));
    assert(budget.bytes() == dunitBodyBudgetBytes && budget.messages() == 2);
    assert(!budget.reserve(dunitBodyInlineLimit + 1));
    assert(budget.release(dunitBodyMaxBytes) && budget.release(dunitBodyMaxBytes));
    assert(!budget.release(dunitBodyMaxBytes));
    for (unsigned i = 0; i < dunitBodyBudgetMessages; ++i)
        assert(budget.reserve(dunitBodyInlineLimit + 1));
    assert(!budget.reserve(dunitBodyInlineLimit + 1));
    for (unsigned i = 0; i < dunitBodyBudgetMessages; ++i)
        assert(budget.release(dunitBodyInlineLimit + 1));
    assert(!budget.bytes() && !budget.messages());

    // Independent directions can make progress concurrently; raw ACK on each
    // direction is orthogonal to that direction's outstanding sender state.
    DunitBodySenderState a, b;
    DunitBodyReceiverState ar, br;
    assert(a.begin(1, 1, false, 100000) && b.begin(2, 2, true, 200000));
    while (a.active() || b.active()) {
        auto ac = a.next(), bc = b.next();
        if (ac) assert(a.didSend(*ac) && br.didCopy(*ac));
        if (bc) assert(b.didSend(*bc) && ar.didCopy(*bc));
        if (auto ack = br.pendingAck()) assert(br.didSendAck(*ack) && a.acknowledge(*ack));
        if (auto ack = ar.pendingAck()) assert(ar.didSendAck(*ack) && b.acknowledge(*ack));
    }
    assert(!ar.active() && !br.active());
}
