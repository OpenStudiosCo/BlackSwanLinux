#include "lockstate.h"

namespace blackswan {

const char *lockStateName(LockState state)
{
    switch (state) {
    case LockState::Unknown: return "unknown";
    case LockState::Locked: return "locked";
    case LockState::Unlocked: return "unlocked";
    }
    return "unknown";
}

LockTracker::Token LockTracker::serviceAppeared()
{
    m_present = true;
    m_state = LockState::Unknown;
    return ++m_token;
}

void LockTracker::serviceGone()
{
    m_present = false;
    ++m_token;
    m_state = m_absentIsUnlocked ? LockState::Unlocked : LockState::Unknown;
}

void LockTracker::busLost()
{
    m_present = false;
    ++m_token;
    m_state = LockState::Unknown;
}

void LockTracker::answered(Token t, bool locked)
{
    if (!m_present || t != m_token)
        return;
    ++m_token;
    m_state = locked ? LockState::Locked : LockState::Unlocked;
}

void LockTracker::queryFailed(Token t)
{
    if (!m_present || t != m_token)
        return;
    ++m_token;
    m_state = LockState::Unknown;
}

void LockTracker::notified(bool locked)
{
    if (!m_present)
        return;
    ++m_token;
    m_state = locked ? LockState::Locked : LockState::Unlocked;
}

} // namespace blackswan
