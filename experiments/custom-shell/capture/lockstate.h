// Session lock state as reported by a lock service.
//
// The state is Unknown until the service confirms it. Each query carries a
// token, and any later notification or change of service makes older tokens
// obsolete.
#pragma once

#include <cstdint>

namespace blackswan {

enum class LockState { Unknown, Locked, Unlocked };
const char *lockStateName(LockState state);

class LockTracker
{
public:
    using Token = std::uint64_t;

    // absentIsUnlocked is for isolated test sessions that have no lock service.
    explicit LockTracker(bool absentIsUnlocked = false) : m_absentIsUnlocked(absentIsUnlocked) {}

    LockState state() const { return m_state; }

    // A lock service is present, newly or after a restart. Returns the token of
    // the query that should now be sent.
    Token serviceAppeared();
    void serviceGone();
    void busLost();

    bool awaits(Token t) const { return m_present && t == m_token; }
    void answered(Token t, bool locked);
    void queryFailed(Token t);
    void notified(bool locked);

private:
    bool m_absentIsUnlocked;
    bool m_present = false;
    LockState m_state = LockState::Unknown;
    Token m_token = 0;
};

} // namespace blackswan
