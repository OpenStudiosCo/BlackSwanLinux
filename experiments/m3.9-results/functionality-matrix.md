# Standard desktop functionality matrix

Observed in isolated nested Black Swan sessions on the Yoga host. Nested results are not installed-session proof.

| Capability | Classification | Notes |
| --- | --- | --- |
| Window listing | Working and verified | Kate, Konsole and Dolphin appeared in the nested taskbar |
| Activation | Working and verified | Clicking an inactive preview activates that window |
| Minimisation and restore | Working and verified | Clicking the active preview minimises; clicking a minimised preview restores |
| Close | Working and verified | Existing overlay, middle-click and menu close paths |
| Maximisation and restore | Working and verified | Maximised Konsole geometry was `[0, 0, 1280, 584]` above the taskbar |
| Move and resize | Provided natively but not currently integrated as shell chrome | Nested compositor place moved a window from `[184, 16, 911, 552]` to `[96, 72, 520, 360]` |
| Fullscreen | Provided natively | Nested KWin fullscreen was reported by the shell |
| Always on top | Provided natively but not currently integrated | KWin `keepAbove` is available; Black Swan adds no separate control |
| Alt+Tab / reverse Alt+Tab | Provided natively but nested global shortcuts are disabled | Nested KWin starts with `--no-global-shortcuts` |
| Alt+F4 | Provided natively | Nested global shortcuts are disabled, so this was not exercised through the keyboard |
| Snapping and tiling | Provided natively but not currently integrated as shell chrome | KWin continues to own tiling and screen-edge behaviour |
| Workspaces | Working and verified | Nested session created a second workspace, moved a window and switched |
| Show Desktop | Implemented by Black Swan | Uses `org.kde.KWin.showDesktop` and follows `showingDesktop` |
| Show Desktop shortcut | Provided natively but nested global shortcuts are disabled | Installed sessions should keep the existing KWin binding. Host shortcuts were not modified |
| Desktop context menu | Implemented by Black Swan | Overlay layer; Show desktop is included; menus stay on the output |
| Wallpaper, appearance, preferred terminal and files | Implemented by Black Swan | Existing M3.7 / M3.7.1 paths |
| Services activation | Working and verified | Opens Overview directly |
| Taskbar reorder and manual stacks | Implemented by Black Swan | Session organisation model |
| Overflow scrolling | Working and verified | Existing flick and wheel behaviour |
| Hidden applications in stacks | Implemented by Black Swan | Hidden members stay in the stack and return when restored |
| System tray activation and menus | Partially implemented | Nested tray items can be injected by tests |
| Clipboard and application drag-and-drop | Provided natively | Toolkit and compositor behaviour |
| Multi-output redesign | Deliberately deferred | Popup placement uses the current output size |
| Lock | Unavailable in nested testing without the locker in some setups | Nested sessions often pass `--no-lockscreen` |
| Logout, restart, shutdown, suspend | Deliberately deferred | Not triggered on the host |
| Session restoration of organisation | Partially implemented | Runtime file can survive a shell restart in the same compositor session |
| Application tab transfer | Missing | Nested D-Bus inspection found no detach/attach interface |

Evidence: [audit/audit.json](audit/audit.json), [audit/audit-show-desktop.png](audit/audit-show-desktop.png), [audit/audit-desktop-menu.png](audit/audit-desktop-menu.png).

Straightforward additions in this milestone are Show Desktop, contained menus, reordering and manual stacks. Remaining everyday gaps include a visible session menu, installed-session shortcut validation, and native move/resize affordances beyond what KWin already provides.
