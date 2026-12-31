#include "DunitFrameGeometry.h"
#include <cassert>
using IPC::DunitFrameLayout;
int main() {
    constexpr DunitFrameLayout l{960,400,3840,1536000};
    static_assert(l.isValid());
    static_assert(l.nextLength(0)==65536);
    uint32_t offset=0, count=0;
    while (auto n=l.nextLength(offset)) {
        assert(l.isChunk(offset,n,offset));
        assert(!l.isChunk(offset+1,n,offset));
        assert(!l.isChunk(offset,n-1,offset));
        offset+=n; ++count;
    }
    assert(offset==1536000 && count==24);
    assert(!l.isChunk(offset,0,offset));
    assert(!l.isChunk(0,65536,65536));
    static_assert(!DunitFrameLayout{0,400,0,0}.isValid());
    static_assert(!DunitFrameLayout{960,400,3839,1535600}.isValid());
    static_assert(!DunitFrameLayout{960,400,3840,1535999}.isValid());
    static_assert(!DunitFrameLayout{UINT32_MAX,UINT32_MAX,UINT32_MAX,UINT32_MAX}.isValid());
    static_assert(!DunitFrameLayout{2048,2048,8192,16777216}.isValid());
    static_assert(DunitFrameLayout{2048,1024,8192,8388608}.isValid());
    IPC::DunitFrameCreditState credit;
    const IPC::DunitFrameCredit a{5,17,1,65536}, wrongOffset{5,17,1,65537};
    const IPC::DunitFrameCredit wrongGeneration{5,17,2,65536}, b{9,17,1,65536};
    assert(!credit.reserve(5) && !credit.release(a));
    assert(credit.select(5) && !credit.select(5) && !credit.select(9)); // even equal active ID cannot claim another owner
    assert(credit.reserve(5) && !credit.reserve(5)); // pre-op4 admission is bounded
    assert(!credit.install(b)); // incorrect destination cannot install credit
    assert(credit.install(a) && credit.matches(a));
    assert(!credit.install(a) && !credit.reserve(5)); // queued decoder still owns the credit
    assert(!credit.release(wrongOffset) && !credit.release(wrongGeneration));
    assert(!credit.reserve(5)); // queued ACK is not sufficient; only exact successful wire release
    assert(credit.release(a) && !credit.release(a) && credit.reserve(5));
    credit.cancel(9); assert(!credit.reserve(5)); // stale cancel cannot clear admission
    credit.cancel(5); assert(credit.reserve(5) && credit.install(a));
    credit.retire(9); assert(credit.matches(a)); // stale retire cannot clear another surface
    assert(credit.release(a)); // actual wire ACK before normal retirement
    credit.retire(5); assert(!credit.matches(a) && !credit.select(5) && credit.select(9));
    assert(credit.reserve(9) && credit.install(b));
    assert(!credit.release(a) && credit.matches(b)); // delayed old ACK cannot clear new credit
    credit.retire(9); assert(!credit.matches(b) && !credit.reserve(9) && !credit.select(10)); // admitted Decoder may still own FD; terminal
    IPC::DunitFrameCreditState admission;
    assert(admission.select(5) && admission.reserve(5));
    admission.retire(5); assert(!admission.select(9) && !admission.install(a)); // pre-op4 retirement terminal
    IPC::DunitFrameCreditState closed;
    assert(closed.select(9) && closed.reserve(9) && closed.install(b));
    closed.close(); assert(!closed.matches(b) && !closed.reserve(9) && !closed.select(10));
}
