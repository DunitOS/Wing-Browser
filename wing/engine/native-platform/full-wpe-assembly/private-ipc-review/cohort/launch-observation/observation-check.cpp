#include "DunitPrivateCohort.h"
#include <cassert>
#include <memory>

using Wing::NativeIPC::PrivateCohort;
using Wing::NativeIPC::Role;
using Wing::NativeIPC::State;

// Test the actual guard's ownership shape and event ordering; not a proxy,
// process, endpoint or production browser test.
int main()
{
    auto owner = std::make_shared<PrivateCohort>();
    std::weak_ptr<PrivateCohort> web = owner, network = owner;
    assert(owner->prepare(11, 22));
    assert(web.lock()->beginLaunch(Role::Web, 11));
    assert(network.lock()->beginLaunch(Role::Network, 22));
    assert(web.lock()->confirmLaunch(Role::Web, 11));
    network.lock()->retire();
    assert(owner->state() == State::Retired);
    assert(!web.lock()->admit(11, 22));
    assert(!network.lock()->confirmLaunch(Role::Network, 22));
    owner.reset();
    assert(web.expired() && network.expired());
    auto ok = std::make_shared<PrivateCohort>();
    assert(ok->prepare(31, 32));
    assert(ok->beginLaunch(Role::Network, 32));
    assert(ok->beginLaunch(Role::Web, 31));
    assert(ok->confirmLaunch(Role::Network, 32));
    assert(ok->confirmLaunch(Role::Web, 31));
    assert(ok->admit(31, 32));
    ok->retire();
    assert(!ok->admit(31, 32));
}
