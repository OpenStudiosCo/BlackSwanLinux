# Remaining limitations

- Nested KWin starts with `--no-global-shortcuts`. Meta+D and Alt+Tab were not validated in the nested session. Installed-session shortcut checks remain outstanding. Host shortcuts were not modified.
- Organisation survives a shell restart in the same compositor session. It does not survive logout or reboot.
- Nested stacks are not supported.
- Hover dwell for stack creation was not adopted. Dropping onto the centre of another entry creates or joins a stack.
- A complete multi-monitor redesign was not undertaken.
- Lock, logout, restart, shutdown and suspend were not exercised against the host.
- There is still no session menu for logout or shutdown.
- Move, resize, snap, tile and always-on-top remain KWin behaviour without extra Black Swan chrome.
- Application tab transfer is unavailable. Nested D-Bus inspection found no detach/attach interface.
- Widget presentation remains omitted until a real provider such as MPRIS is present.
- Continuous nested recording remains unavailable. Chronological compositor frames were captured instead.
- Public `docs/screenshots/` stay unchanged pending review.
- VM, Dell hardware and installed-session validation remain separate.
- Inspect remains deferred.
