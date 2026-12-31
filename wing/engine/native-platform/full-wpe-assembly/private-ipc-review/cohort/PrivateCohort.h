#pragma once

#include <stdint.h>

// Main-thread launcher bookkeeping, deliberately not an authority object.
// Only the UI supervisor can call these transitions after its ordinary
// launch/registration checks. No FD, PID lookup, syscall or IPC is exposed.
namespace Wing::NativeIPC {

enum class Role : uint8_t { Web, Network };
enum class State : uint8_t { Empty, Prepared, Admitted, Retired };
enum class Launch : uint8_t { Waiting, Starting, Confirmed };

class PrivateCohort final {
public:
    using Identifier = uint64_t;

    PrivateCohort() = default;
    PrivateCohort(const PrivateCohort&) = delete;
    PrivateCohort& operator=(const PrivateCohort&) = delete;
    PrivateCohort(PrivateCohort&&) = delete;
    PrivateCohort& operator=(PrivateCohort&&) = delete;

    [[nodiscard]] constexpr State state() const { return state_; }

    // The supervisor must already have selected both real WebKit process
    // objects before obtaining an extra pair. These identifiers are
    // consistency checks, never bearer credentials or PIDs.
    [[nodiscard]] constexpr bool prepare(Identifier web, Identifier network)
    {
        if (state_ != State::Empty || !web || !network || web == network)
            return reject();
        web_.identifier = web;
        network_.identifier = network;
        state_ = State::Prepared;
        return true;
    }

    // Call before handing the role's pre-created endpoint to its own
    // normal child launcher. Always close both pending ends on refusal.
    [[nodiscard]] constexpr bool beginLaunch(Role role, Identifier id)
    {
        auto* member = select(role);
        if (state_ != State::Prepared || !matches(member, id)
            || member->launch != Launch::Waiting)
            return reject();
        member->launch = Launch::Starting;
        return true;
    }

    // Call only from the actual successful launcher completion at the
    // selected child proxy, never in response to a web content message.
    [[nodiscard]] constexpr bool confirmLaunch(Role role, Identifier id)
    {
        auto* member = select(role);
        if (state_ != State::Prepared || !matches(member, id)
            || member->launch != Launch::Starting)
            return reject();
        member->launch = Launch::Confirmed;
        return true;
    }

    // A one-shot readiness assertion for the initial network connection.
    // The arguments come from existing authenticated parent control
    // connections / proxy objects, not from payload fields or PID routing.
    [[nodiscard]] constexpr bool admit(Identifier web, Identifier network)
    {
        if (state_ != State::Prepared || !matches(&web_, web)
            || !matches(&network_, network)
            || web_.launch != Launch::Confirmed
            || network_.launch != Launch::Confirmed)
            return reject();
        state_ = State::Admitted;
        return true;
    }

    // The owner handles all resources: close pending ends, retire both
    // members using the existing child lifecycle and cancel pending replies.
    // An instance can never be reopened after retirement.
    constexpr void retire()
    {
        state_ = State::Retired;
        web_ = {};
        network_ = {};
    }

private:
    struct Member {
        Identifier identifier { 0 };
        Launch launch { Launch::Waiting };
    };

    constexpr Member* select(Role role)
    {
        switch (role) {
        case Role::Web: return &web_;
        case Role::Network: return &network_;
        }
        return nullptr;
    }
    static constexpr bool matches(const Member* member, Identifier id)
    {
        return member && id && member->identifier == id;
    }
    constexpr bool reject()
    {
        retire();
        return false;
    }

    State state_ { State::Empty };
    Member web_;
    Member network_;
};

} // namespace Wing::NativeIPC
