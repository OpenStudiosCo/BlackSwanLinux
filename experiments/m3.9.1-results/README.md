# M3.9.1 results

Taskbar stack usability and interaction corrections.

## Confirmed root causes

Manual testing found defects that the M3.9 suite missed because it checked the internal `expandedStack` value and the grown taskbar height.

1. Expanding a stack reparented every member, including the representative, into the flyout. `visibleCells()` then skipped the expanded stack, so the taskbar entry disappeared and neighbouring windows shifted.
2. The count badge was hidden while the stack was expanded.
3. The flyout lived on the grown taskbar window. The shell dismissal `MouseArea` ignored expanded stacks, and clicks on separate native windows never reached the taskbar surface. The flyout stayed open above Services.
4. Escape closed Services and the flyout together.
5. Clicking an expanded member activated the window and left the flyout open.

M3.9 before captures of those defects are in `before/1280x720/`. Nested captures show the missing taskbar anchor and the flyout surviving a Services click. `expanded-stack-live-review.png` is a host grab and is not nested evidence.

## Implementation

- The representative stays in the taskbar while the stack is expanded. Position, neighbours and count remain visible. Overlapping surface edges mark the group.
- Other visible members move into the flyout and keep their capture streams. The representative remains on the taskbar with its live stream. The flyout uses a cached grab of that same cell, so no second capture stream is opened.
- The flyout is a transient anchored popup. A temporary overlay receives outside clicks while it is open. It is removed when the flyout closes.
- Opening Services, quick settings, menus, Show Desktop or another stack dismisses the flyout. Escape closes the flyout before Services.
- Member activation closes the flyout. Dragging a member from the flyout onto the taskbar detaches it.

## Evidence

- Before: `before/1280x720/`
- After: `after/1280x720/`, `after/1920x1080/`, `after/1024x600/`, `after/1280x720-scale1.25/`

Public screenshots and prototypes were not changed.

## Tests

`tests/desktop/m391.py` checks the visible anchor, neighbour stability, pointer dismissal against native windows and Services, Escape, Show Desktop, workspace changes, stack switching and window-menu dismissal. Both target resolutions passed 34/34.

M3.9 remains 56/56 at both target resolutions. Sequential regression passed 461 specification checks at 1280x720 and 1920x1080. That includes the M3.9 baseline of 428 checks plus the new stack checks named in `docs/specification.md`.

Sequential regression output is in `regression/`. The first sequential pass, before the extra stack-switch and menu checks, is in `regression-first-pass/` and passed 458 specification checks.

## Review session

```sh
python3 tools/sandbox.py kwin --name m391-review-1280x720 --size 1280x720 \
  --env KDE_FULL_SESSION=true --setup src/platform/kwin/setup.sh \
  --env QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins \
  -- python3 /home/repo/experiments/m3.9.1-results/review_session.py
```

The review desktop opens two Kate windows, two Konsole windows, Dolphin, System Settings and Services. One three-member stack starts collapsed. Remaining windows stay independent.

## Remaining limitations

- The temporary overlay consumes the dismissing outside click, matching typical native popup grab behaviour. A later click reaches the application.
- The flyout representative tile is a cached grab of the taskbar cell rather than a second live view. Later M3.9.4.1 work presents that representative from reusable preview content, so the taskbar count badge stays on the taskbar anchor.
- While the flyout is open, the overlay takes keyboard focus so Escape closes the flyout and does not also close Services.
- Continuous recording remains unavailable. Chronological stills are used instead.
- Automated coverage is strongest for three-member stacks at 1280x720 and 1920x1080. Five- and eight-member groups, mixed Icon/Preview stacks, and Flat/Stacked/Angled switches were reviewed as presentation cases rather than as a full extra suite.
