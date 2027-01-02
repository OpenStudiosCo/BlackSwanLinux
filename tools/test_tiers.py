"""Permanent Quick, Standard and Extended testing tiers.

These helpers describe default execution strategy. They do not remove any
historical test. Extended runs only when the owner or an explicit command
requests it, and never follows Quick or Standard automatically.
"""

from __future__ import annotations

QUICK_CLICKS = 20
STANDARD_CLICKS = 100
EXTENDED_CLICKS = 500
PRIMARY = "1920x1080"
CONSTRAINED = "1280x720"
SMOKE_SIZES = ("1920x1200", "3840x2160")
TIERS = ("quick", "standard", "extended")


def click_count(tier="quick", override=None, smoke=False):
    if smoke:
        return 0
    if override is not None:
        return max(0, int(override))
    if tier == "extended":
        return EXTENDED_CLICKS
    if tier == "standard":
        return STANDARD_CLICKS
    return QUICK_CLICKS


def select_tier(requested=None, owner_extended=False):
    tier = (requested or "quick").strip().lower()
    if tier not in TIERS:
        raise ValueError(f"unknown testing tier: {requested}")
    if tier == "extended" and not owner_extended:
        raise ValueError("Extended runs only when explicitly requested")
    return tier


def replay_window(index, radius=8):
    index = max(0, int(index))
    start = max(0, index - int(radius))
    return start, index
