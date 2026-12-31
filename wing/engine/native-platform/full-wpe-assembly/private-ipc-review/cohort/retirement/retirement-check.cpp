#include "DunitPrivateRetirementPlan.h"
#include <cassert>

using Wing::NativeIPC::PrivateRetirementPlan;
using Wing::NativeIPC::Role;

constexpr bool withoutFailure()
{
    PrivateRetirementPlan plan;
    return !plan.take(Role::Web)
        && !plan.take(Role::Network)
        && plan.schedule()
        && !plan.schedule()
        && plan.take(Role::Web)
        && !plan.take(Role::Web)
        && plan.take(Role::Network)
        && !plan.take(Role::Network)
        && !plan.schedule();
}

constexpr bool alreadyEnding(Role role)
{
    PrivateRetirementPlan plan;
    plan.markEnding(role);
    const auto other = role == Role::Web ? Role::Network : Role::Web;
    return plan.schedule() && !plan.take(role)
        && plan.take(other) && !plan.take(other);
}

constexpr bool arrivesBeforeDispatch()
{
    PrivateRetirementPlan plan;
    if (!plan.schedule())
        return false;
    plan.markEnding(Role::Network);
    plan.markEnding(Role::Web);
    return !plan.take(Role::Web) && !plan.take(Role::Network);
}

constexpr bool reentrantCounterpart()
{
    PrivateRetirementPlan plan;
    if (!plan.schedule() || !plan.take(Role::Web))
        return false;
    plan.markEnding(Role::Network);
    return !plan.schedule() && !plan.take(Role::Network)
        && !plan.take(Role::Web);
}

static_assert(withoutFailure());
static_assert(alreadyEnding(Role::Web));
static_assert(alreadyEnding(Role::Network));
static_assert(arrivesBeforeDispatch());
static_assert(reentrantCounterpart());

int main()
{
    assert(withoutFailure());
    assert(alreadyEnding(Role::Web));
    assert(alreadyEnding(Role::Network));
    assert(arrivesBeforeDispatch());
    assert(reentrantCounterpart());
}
