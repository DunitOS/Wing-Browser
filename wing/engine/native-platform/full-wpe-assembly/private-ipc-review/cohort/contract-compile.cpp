#include "PrivateCohort.h"

using Wing::NativeIPC::PrivateCohort;
using Wing::NativeIPC::Role;
using Wing::NativeIPC::State;

// Compile-time verification of the pure state machine, no descriptors,
// child process, network, guest test or runtime authority is involved.
constexpr bool validOrder(bool reverse)
{
    PrivateCohort cohort;
    const auto first = reverse ? Role::Network : Role::Web;
    const auto last = reverse ? Role::Web : Role::Network;
    const auto firstId = reverse ? 22 : 11;
    const auto lastId = reverse ? 11 : 22;
    return cohort.prepare(11, 22)
        && cohort.beginLaunch(first, firstId)
        && cohort.confirmLaunch(first, firstId)
        && cohort.beginLaunch(last, lastId)
        && cohort.confirmLaunch(last, lastId)
        && cohort.admit(11, 22)
        && cohort.state() == State::Admitted
        && !cohort.admit(11, 22)
        && cohort.state() == State::Retired
        && !cohort.prepare(11, 22);
}

constexpr bool refusesMismatches()
{
    PrivateCohort duplicate;
    if (duplicate.prepare(11, 11) || duplicate.state() != State::Retired)
        return false;
    PrivateCohort wrongRole;
    if (!wrongRole.prepare(11,22) || wrongRole.beginLaunch(Role::Web,22)
        || wrongRole.state() != State::Retired)
        return false;
    PrivateCohort invalidRole;
    if (!invalidRole.prepare(11,22)
        || invalidRole.beginLaunch(static_cast<Role>(9),11)
        || invalidRole.state() != State::Retired)
        return false;
    PrivateCohort early;
    if (!early.prepare(11,22) || early.admit(11,22)
        || early.state() != State::Retired)
        return false;
    PrivateCohort unstarted;
    if (!unstarted.prepare(11,22) || unstarted.confirmLaunch(Role::Web,11)
        || unstarted.state() != State::Retired)
        return false;
    PrivateCohort repeated;
    if (!repeated.prepare(11,22) || !repeated.beginLaunch(Role::Web,11)
        || repeated.beginLaunch(Role::Web,11)
        || repeated.state() != State::Retired)
        return false;
    PrivateCohort aborted;
    if (!aborted.prepare(11,22) || !aborted.beginLaunch(Role::Web,11))
        return false;
    aborted.retire();
    return !aborted.confirmLaunch(Role::Web,11)
        && !aborted.prepare(33,44) && aborted.state() == State::Retired;
}
constexpr bool overlapsAndWrongConfirmation()
{
    PrivateCohort overlapping;
    if (!overlapping.prepare(11,22) || !overlapping.beginLaunch(Role::Web,11)
        || !overlapping.beginLaunch(Role::Network,22)
        || !overlapping.confirmLaunch(Role::Network,22)
        || !overlapping.confirmLaunch(Role::Web,11) || !overlapping.admit(11,22))
        return false;
    PrivateCohort wrongConfirm;
    if (!wrongConfirm.prepare(11,22) || !wrongConfirm.beginLaunch(Role::Web,11)
        || wrongConfirm.confirmLaunch(Role::Web,33)
        || wrongConfirm.state() != State::Retired)
        return false;
    PrivateCohort different;
    if (!different.prepare(11,22) || different.prepare(33,44)
        || different.state() != State::Retired)
        return false;
    return true;
}
static_assert(overlapsAndWrongConfirmation());
static_assert(validOrder(false));
static_assert(validOrder(true));
static_assert(refusesMismatches());
