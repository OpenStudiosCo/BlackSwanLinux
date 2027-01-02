# Desktop specification

This is the canonical record of the behaviour established by the Black Swan desktop. It describes [PresentationShell.qml](../src/shell/PresentationShell.qml) as of M3.9.6.2. The architecture notes explain how each part works, and the [vision](vision.md) describes what is still intended. Visual design references are recorded separately in [design](design/README.md). Cygnet v0.2 is the production visual reference. Popup containment is in [architecture/popup-placement.md](architecture/popup-placement.md). Taskbar order and manual stacks are in [architecture/taskbar-organisation.md](architecture/taskbar-organisation.md). Window inventory is in [architecture/window-inventory.md](architecture/window-inventory.md). The expanded-stack flyout presents each member from reusable preview content. The taskbar count badge stays on the taskbar anchor.

Every behaviour names the regression checks that protect it. `tests/desktop/m341.py regression` is the Extended suite that runs all suites at 1280x720 and 1920x1080 and fails if a check named here is missing or fails. Ordinary development uses proportionate Quick or Standard checks and focused reproduction. A change to established behaviour updates this document and its checks together.

Desktop tests may also write screenshot files. Checks named `*_screenshot_captured` record that a PNG was written. Checks named `*_screenshot_shows_content` record that the PNG is not an empty grab. Those checks are capture evidence, not a visual review of the desktop. A missing screenshot still fails. Coarse-pointer checks are skipped when the nested session reports hover effects; a skipped check is not treated as a pass.

| Prefix | Suite |
| --- | --- |
| `capture` | `m341.py capture`, the M3.2 capture checks on the presentation shell |
| `presentation` | `m33.py test` |
| `lifecycle` | `m331.py test` |
| `theme` | `m340.py test` |
| `desktop` | `m341.py test` |
| `persist` | `m341.py persist` |
| `scripts` | `m342.py scripts` |
| `animations` | `m342.py animations` |
| `display` | `m342.py display` |
| `controls` | `m35.py test` |
| `tray` | `m36.py test` |
| `providers` | `m36.py providers` |
| `experience` | `m37.py test` |
| `launch` | `m371.py test` |
| `layout` | `m38.py test` |
| `organise` | `m39.py test` |
| `stack` | `m391.py test` |
| `compose` | `m392.py test` |
| `inventory` | `m394.py test` |
| `angled` | `m395.py test` |
| `place` | `m396.py test` |
| `boundaries` | `m342.py boundaries` |
| `unit` | Isolated unit tests run by `tools/build.py tests` and `tools/isolated.py` |
| `vm` | `provisioning/ubuntu-26.04/vm.py test --only blackswan-session,blackswan-lifecycle` |
| `flight` | `provisioning/ubuntu-26.04/vm.py test --only blackswan-flight`, with KWin animations forced on |
| `monitor` | `provisioning/ubuntu-26.04/vm.py test --only blackswan-monitor` |

`m342.py regression` runs the same suites, including `m37.py test`. `m32.py test` repeats the capture checks on the historical `ScheduledShell` and is part of the regression run. `vm`, `flight` and `monitor` checks need the Ubuntu virtual machine and run separately.

Checks describe portable behaviour that any platform should provide, except those listed under [Platform implementation checks](#platform-implementation-checks), which test how the current KWin, KDE and Ubuntu platform provides it.

## Desktop and taskbar

| Behaviour | Checks |
| --- | --- |
| The desktop surface fills the output. It shows the selected wallpaper, or the theme desktop colour when no image is available. | `desktop:desktop_fills_output` `experience:wallpaper_resolves_default` `vm:desktop_surface` `vm:desktop_rendered` |
| Taskbar height changes update the closed taskbar surface and restore to 136 px. | `experience:taskbar_height_updates_closed_geometry` `experience:taskbar_height_restores_default` |
| The default Compact taskbar sits centred at the bottom edge. Its layer surface is 136 px tall and 24 px narrower than the output. Full Width and Floating Islands remain optional arrangements. The default height stays 136 px so live previews remain readable. | `desktop:taskbar_centred_at_bottom` `desktop:taskbar_closed_height` `vm:taskbar_surface` `vm:taskbar_at_bottom` |
| The taskbar can be placed on the bottom, top, left or right edge. Orientation follows that edge. Runtime placement changes keep open applications, stacks and presentation. Bottom remains the default. | `place:default_edge_bottom` `place:top_edge_applies` `place:left_edge_applies` `place:right_edge_applies` `place:bottom_edge_applies` |
| Dark, Light and Neon appearance modes share one shell. Dark remains the compatibility default. Effects can be disabled without changing the selected theme. | `place:default_appearance_dark` `place:appearance_light` `place:appearance_neon` `place:effects_can_disable` |
| Adaptive thickness is optional and does not replace an explicit manual preference. | `place:adaptive_reports_thickness` `unit:metrics` |
| Compact remains the default arrangement. Full Width and Floating Islands are selectable at runtime. Arrangement, height and preview presentation stay independent. | `compose:default_composition_is_compact` `compose:default_height_is_136` `compose:presentation_changes_independently` `compose:arrangement_does_not_reset_presentation` `compose:runtime_preferences_apply_without_restart` |
| Compact chrome stays centred and inside its surface, grows with windows and contracts after a close. | `compose:compact_is_centred` `compose:compact_stays_inside_surface` `compose:compact_grows_with_windows` `compose:compact_contracts_after_close` |
| Full Width uses the output width and anchors Services left and System right. | `compose:full_width_uses_output_width` `compose:full_width_anchors_services_left` `compose:full_width_anchors_system_right` |
| Floating Islands keep Services and System available, hide an empty Tasks island, and keep populated islands separate and aligned. | `compose:empty_tasks_island_hidden` `compose:empty_islands_keep_services_and_system` `compose:islands_left_anchored` `compose:islands_right_anchored` `compose:islands_do_not_overlap` `compose:islands_centre_when_space_allows` `compose:islands_share_vertical_alignment` |
| Height presets 80, 104, 136 and 168 change the closed surface. Invalid composition names are ignored. Preferences survive a shell restart and Restore defaults returns Compact at 136 px. | `compose:height_80_closed_surface` `compose:height_104_closed_surface` `compose:height_136_closed_surface` `compose:height_168_closed_surface` `compose:invalid_composition_is_ignored` `compose:composition_persists_across_shell_restart` `compose:restore_defaults_keeps_compact_136` |
| Floating Islands keep a clickable gap between islands. Maximised windows still stop above the closed taskbar height. | `compose:island_gap_click_reaches_desktop_or_window` `compose:maximized_respects_taskbar_height` |
| The taskbar stays visible on an empty desktop. | `capture:empty_taskbar_visible` `vm:empty_taskbar_visible` |
| The taskbar grows to hold its cells, and each cell keeps the aspect ratio of its window. | `desktop:taskbar_grows_with_cells` |
| Maximized windows end above the taskbar. | `desktop:maximized_respects_taskbar` `vm:maximized_respects_exclusion_zone` |
| Each window has its own cell, including several windows of one process. Closed windows lose their cells. | `capture:two_windows_one_process` `capture:closed_windows_removed` `unit:qml` |
| The active window's cell uses an accent border and underline, other visible windows the raised surface and minimized windows the sunken surface. Each cell shows its application icon. | `desktop:active_cell_highlighted` `desktop:minimized_cell_marked` |
| Windows on other workspaces remain in the taskbar and carry a mark in the secondary colour. | `desktop:current_workspace_unmarked` `desktop:other_workspace_marked` `desktop:workspace_mark_cleared` |

## Interaction

| Behaviour | Checks |
| --- | --- |
| Clicking an inactive cell activates its window. | `desktop:cell_click_activates` `vm:taskbar_click_activates` |
| Clicking the active cell minimizes its window, and clicking a minimized cell restores it. | `desktop:active_cell_click_minimizes` `desktop:minimized_cell_click_restores` |
| Clicking a cell on another workspace switches to that workspace and activates the window. | `desktop:other_workspace_click_switches` |
| Taskbar window menus stay inside the output, including the first and last visible cells. | `organise:menu_first_stays_on_output` `organise:menu_last_stays_on_output` `desktop:menu_fits_at_right_edge` |
| Show Desktop uses the compositor and restores the previous working state, including windows that were already minimised. | `organise:show_desktop_activates` `organise:show_desktop_restores` `organise:show_desktop_preserves_previously_minimized` `organise:show_desktop_collapses_expanded_stack` |
| Desktop context menus stay inside the output at every corner. | `organise:desktop_menu_tl_stays_on_output` `organise:desktop_menu_tr_stays_on_output` `organise:desktop_menu_bl_stays_on_output` `organise:desktop_menu_br_stays_on_output` |
| Large-font and fractional-scale window menus stay inside the output. | `organise:large_font_menu_stays_on_output` `organise:fractional_scale_menu_stays_on_output` |
| Users can reorder taskbar windows and create manual stacks without changing application identity. Escape cancels a drag. Ctrl+Left and Ctrl+Right move the focused entry. | `organise:window_reorder_moves_last_to_front` `organise:pointer_drag_reorders` `organise:drag_cancellation_restores_order` `organise:manual_stack_creates_group` `organise:ungroup_restores_independent_windows` `organise:overflow_drag_reorders_visible_cells` `organise:mixed_icon_and_preview_can_reorder` `organise:keyboard_alternative_nudges_order` |
| Expanding a manual stack keeps the group, and clicking a member activates that window. M3.9.1 also closes the flyout after that activation. Closing the last extra member collapses the stack. | `organise:stack_expands` `organise:expanded_stack_flyout_stays_on_output` `organise:expanded_stack_member_activates` `organise:expanded_member_click_keeps_stack` `organise:window_can_be_added_to_stack` `organise:member_can_be_removed_from_stack` `organise:stack_moves_as_one_entry` `organise:closing_member_collapses_single_member_stack` `organise:expanded_stack_reuses_capture_streams` `organise:collapsed_stack_representative_keeps_preview_size` `organise:hidden_application_keeps_stack_membership` `organise:restored_hidden_application_returns_stack` |
| A manual stack keeps a visible taskbar anchor while expanded. The flyout is a transient popup: clicking the origin, another entry, the desktop, another application, Services, quick settings, Show Desktop, a workspace change, Escape or a member activation dismisses it. Escape while the flyout is open does not close Services. The flyout representative shows the window preview without the taskbar count badge. The taskbar anchor keeps that badge while the flyout is open. | `stack:group_stays_collapsed_after_create` `stack:collapsed_stack_count_is_visible` `stack:stack_anchor_remains_visible_after_expansion` `stack:stack_anchor_keeps_original_position` `stack:neighbouring_cells_keep_their_position` `stack:expanded_stack_count_remains_visible` `stack:expanded_members_are_individually_accessible` `stack:flyout_bounds_remain_on_screen` `stack:expand_creates_no_duplicate_capture_streams` `stack:clicking_originating_stack_collapses_it` `stack:taskbar_surface_returns_to_closed_height` `stack:clicking_unrelated_taskbar_entry_dismisses_flyout` `stack:clicking_desktop_dismisses_flyout` `stack:clicking_native_application_dismisses_flyout` `stack:stack_can_expand_above_open_services` `stack:clicking_services_dismisses_flyout` `stack:services_remains_open_after_outside_click` `stack:collapsed_stack_remains_after_services_click` `stack:origin_click_collapses_stack_after_services` `stack:services_remains_interactive_after_dismissal` `stack:clicking_another_stack_switches_groups` `stack:opening_window_menu_dismisses_flyout` `stack:opening_services_dismisses_expanded_stack` `stack:opening_quick_settings_dismisses_flyout` `stack:escape_dismisses_flyout_only` `stack:show_desktop_dismisses_flyout` `stack:workspace_change_dismisses_flyout` `stack:member_activation_dismisses_flyout` `stack:ungroup_while_expanded_cleans_up` `stack:window_closure_while_expanded_cleans_up` `stack:hidden_members_retain_stack_organisation` `stack:no_orphaned_or_invisible_taskbar_cells` `stack:closed_taskbar_has_no_stale_expanded_input_region` `angled:expanded_anchor_keeps_count_badge` `angled:flyout_members_are_front_facing` `angled:flyout_reuses_existing_capture_streams` |
| Every eligible window remains accounted for as exactly one independent task or stack member. Activating another window, launching an unrelated application, activating a collapsed stack member or closing an unrelated window keeps the remaining windows accessible. A failed preview does not remove the task. Expanding a stack keeps a visible anchor. Focus changes do not dissolve manual stacks. | `inventory:scenario_a_stack_survives_unrelated_activation` `inventory:scenario_a_stack_survives_launch` `inventory:scenario_a_stack_survives_member_activation` `inventory:scenario_a_stack_survives_unrelated_close` `inventory:scenario_a_stack_survives_relayout_after_member_activation` `inventory:scenario_a_no_invalid_frames` `inventory:scenario_b_two_stacks` `inventory:scenario_c_last_member_restored` `inventory:scenario_f_tasks_remain_accessible` `inventory:scenario_g_islands_keep_logical_tasks` `inventory:scenario_h_stack_anchor_or_member_accessible` `inventory:scenario_i_failed_preview_keeps_task` `inventory:m394_no_qml_warnings` `unit:organisation` |
| Show Desktop follows compositor state even when another client changes it. | `organise:external_show_desktop_updates_indicator` `organise:external_show_desktop_restore_updates_indicator` `organise:window_opened_during_show_desktop_remains` |
| Middle-clicking a cell closes its window. | `desktop:cell_middle_click_closes` |
| Right-clicking a cell opens the window menu with Open or Minimize, Close, and the presentation choices Default, Scale and Reflow. New Window appears when the application can launch another instance. | `desktop:cell_right_click_opens_menu` `presentation:context_menu_entries` `controls:menu_control_opens_window_menu` |
| Hovering or focusing a preview reveals close, and when they fit, menu and new-window controls. The controls stay inside the cell and do not overlap. | `controls:hover_reveals_close` `controls:hover_controls_do_not_overlap` `controls:hover_controls_leave_preview_visible` `controls:keyboard_focus_reveals_controls` |
| Clicking a hover control does not activate or minimize the preview underneath. | `controls:close_control_does_not_toggle_preview` `controls:menu_control_does_not_toggle_preview` `controls:new_window_does_not_toggle_preview` |
| Close asks the application to close the window and leaves unsaved-document prompts to the application. Cancelling the prompt keeps the window. Discarding the unsaved document closes it. | `controls:menu_close_closes_window` `controls:kate_close_prompts_for_unsaved_document` `controls:kate_unsaved_close_can_be_cancelled` `controls:kate_overlay_close_closes_after_discard` |
| New Window appears only when the window reports that another instance can be launched. | `controls:new_window_control_shown_when_supported` `controls:new_window_opens_another_instance` `controls:new_window_omitted_when_unsupported` |
| Narrow cells keep a usable close control. When menu or new-window do not fit, a window-actions control opens the window menu so secondary actions remain discoverable. | `controls:narrow_cell_keeps_close_control` `controls:narrow_cell_controls_do_not_overlap` `controls:narrow_cell_menu_keeps_secondary_actions` `layout:narrow_or_overlapped_cell_keeps_menu_access` |
| Flat remains the default taskbar preview layout. Stacked overlaps live previews. Angled presents live cards with Isometric or Perspective treatment. Layout is independent of Preview, Icon, Hidden and Scale or Reflow. Isometric cards share a parallel upright-plane projection with vertical side edges. Perspective cards turn across the row. The Angled style persists in `desktop.toml`. | `layout:layout_defaults_to_flat` `layout:stacked_layout_applies_without_restart` `layout:stacked_previews_overlap` `layout:angled_layout_applies` `layout:angled_cards_use_depth_rotation` `layout:flat_layout_can_be_restored` `layout:layout_persists_in_desktop_toml` `unit:layout` `unit:config` `angled:isometric_layout_applies` `angled:isometric_cards_share_orientation` `angled:isometric_cards_have_pitch` `angled:isometric_vertical_edges` `angled:isometric_face_near_reference` `angled:perspective_layout_applies` `angled:perspective_cards_turn_across_the_row` `angled:isometric_click_activates_window` `angled:angled_style_persists` |
| Visible task surfaces receive compositor pointer input, including hover-elevated Isometric cards, exposed overlapping portions and blade titles. Transparent overflow stays click-through. Blade titles default to on interaction, persist as `blade_titles`, update with the application title, and can be shown always or never without restarting the shell. A missing `blade_titles` key migrates from the older `show_window_titles` value. Projected Angled titles can be sharpened; `blade_title_sharpness` defaults to true and can be turned off. Compositor pointer checks live in `tests/desktop/m3961.py` and `tests/desktop/m3962.py`. The configuration default is also protected by the existing config unit tests. Geometry, visibility and title checks live in `tests/desktop/m3962.py`. Partial retraction, exposure and direct activation checks live in `tests/desktop/m3963.py`. | `unit:config` `unit:layout` |
| Angled blades mount on a shared housing edge on every screen edge. The integrated bezel belongs to the projected display. Live previews cover-fill the remaining face. Vertical Isometric titles follow the same projection as the card and stay left-to-right readable. | `unit:layout` |
| The taskbar uses Screen edge visibility by default and can be set to Taskbar boundary or Always visible. Screen edge retracts the assembly toward the display edge while leaving a persistent strip of application icons, blade tips, Services and System. Taskbar boundary keeps the housing and retracts the blades into it. Always visible keeps the deployed taskbar. A click on an exposed icon activates that application immediately. Hover deploys after `reveal_delay_ms` (default 1000). Capture suspends while retracted. A legacy `retractable` value migrates to `screen_edge`. The settings persist as `taskbar_visibility`, `retracted_exposure`, `reveal_delay_ms` and `retract_delay_ms`. | `unit:config` |
| Changing preview layout reuses existing capture streams and keeps one cell per window. | `layout:stacked_keeps_one_cell_per_window` `layout:stacked_reuses_capture_streams` `layout:layout_change_preserves_active_window` |
| Keyboard focus can move between cells. Enter or Space activates or minimizes. The Menu key opens the window menu. Delete does not close a window. | `controls:keyboard_moves_to_next_cell` `controls:keyboard_space_minimizes_active` `controls:keyboard_return_restores` `controls:keyboard_menu_opens_window_menu` `controls:delete_does_not_close_window` |
| When more windows are open than the taskbar can show, the window area scrolls. Services stays reachable. Wheel, unused-space drag and keyboard focus reveal off-screen cells, and scrolling stops at the ends. Dragging a window reorders it. | `controls:overflow_starts_when_cells_exceed_bar` `controls:overflow_keeps_services_visible` `controls:overflow_wheel_reveals_later_cells` `controls:overflow_drag_scrolls` `controls:overflow_keyboard_reveals_focused_cell` `controls:overflow_clamps_at_ends` `controls:overflow_absent_when_cells_fit` `tray:overflow_keeps_tray_visible` `tray:overflow_keeps_services_and_tray` `organise:overflow_drag_reorders_visible_cells` |
| Preview is the default representation. Icon shows a compact icon cell for every window of that application. Hidden removes the application from the taskbar. Widget is omitted until an application exposes a genuine capability. | `controls:preview_is_default_representation` `controls:representation_menu_lists_preview_icon_hidden` `controls:icon_representation_compacts_the_cell` `controls:hidden_removes_application_from_taskbar` |
| Hidden windows remain reachable from Services, which can activate them or restore the application to the taskbar. | `controls:hidden_windows_remain_reachable_from_services` `controls:services_activates_hidden_window` `controls:services_can_restore_hidden_application` |
| Application presentation preferences use a desktop-entry identity and persist in `~/.config/blackswan/desktop.toml`. Closing a window does not change those preferences. | `controls:application_identity_ignores_window_ids` `controls:presentation_preferences_written_to_toml` `controls:presentation_preferences_survive_shell_restart` `controls:closing_does_not_change_presentation_preferences` `unit:config` |
| The taskbar keeps Services on the left, the window area in the centre, the system tray on the right and Show Desktop at the far right. The default closed height is 136 px; Small, Medium, Large and Spacious presets remain available. | `tray:tray_closed_height` `tray:tray_on_the_right` `tray:services_remain_on_the_left` |
| The tray shows the clock and date. A tooltip gives the long locale date, time and timezone. Clicking the clock, the status indicators or the overflow count opens compact quick settings. | `tray:clock_and_date_rendered` `tray:clock_tooltip_includes_timezone` `tray:clock_opens_quick_settings` `tray:quick_settings_stay_on_screen` `tray:quick_settings_usable_at_this_size` |
| Escape or a click outside dismisses quick settings and taskbar configuration. | `tray:quick_settings_escape_closes` `tray:quick_settings_outside_click_closes` `tray:taskbar_configuration_escape_closes` `tray:keyboard_navigation_and_escape` |
| Taskbar configuration changes the default presentation and can restore defaults. Unknown TOML keys stay in their original sections. | `tray:taskbar_configuration_opens` `tray:configuration_round_trip_preserves_unknown_keys` `unit:config` |
| Audio volume, mute and output device, network connection state, and battery presence, charge and low-battery state are shown from live providers. Missing providers are reported as unavailable. | `tray:audio_state_transitions` `tray:network_state_transitions` `tray:ethernet_status_reported` `tray:battery_omitted_without_battery` `tray:low_battery_indicated` `tray:charging_state_reported` `tray:missing_network_provider` `tray:missing_power_provider` `tray:unavailable_controls_not_presented_as_working` `tray:provider_restart_restores_state` `unit:tray` |
| Third-party StatusNotifier items can register, activate, open a context menu and disappear. Passive items stay hidden. At most four items are shown; the rest sit behind an overflow count. | `tray:tray_application_registered` `tray:tray_application_activation` `tray:tray_application_secondary_activation` `tray:tray_application_context_menu` `tray:tray_application_removed` `tray:tray_overflow_caps_visible_items` `tray:passive_tray_items_omitted` |
| A tray click does not activate or minimize the active window. The tray remains usable with a large font and at 1.25 output scale. | `tray:tray_click_does_not_toggle_windows` `tray:large_font_tray_fits` `tray:fractional_scale_tray_fits` |
| A nested production session keeps the clock, reports NetworkManager and UPower as unavailable on the dummy system bus, and hosts StatusNotifier items without plasmashell. An unresponsive StatusNotifier item must not freeze the shell. | `providers:production_clock_rendered` `providers:production_session_is_not_fake` `providers:nested_network_provider_unavailable` `providers:nested_power_provider_unavailable` `providers:status_notifier_watcher_available` `providers:production_quick_settings_open` `providers:hung_tray_item_registers` `providers:unresponsive_tray_item_does_not_freeze_shell` |
| Choosing an entry with the pointer or the keyboard applies it and closes the menu. | `desktop:menu_click_selects_choice` `desktop:menu_keyboard_reaches_last_entry` `desktop:menu_keyboard_selects` `presentation:context_menu_selects_reflow` |
| Escape or a click outside dismisses the menu, and the taskbar returns to its closed height. | `desktop:menu_escape_closes` `desktop:menu_outside_click_closes` `desktop:taskbar_returns_after_menu` |
| From 6 to 32 pt the menu opens above its cell. When it cannot fit, it scrolls and remains reachable. | `desktop:menu_fits_at_*` `theme:menu_fits_above_taskbar` `vm:presentation_menu_fits` |
| A menu opened near the right edge stays inside the output. | `desktop:menu_fits_at_right_edge` |
| A menu taller than the space available scrolls, and keyboard navigation follows the current entry. | `desktop:menu_scrolls_when_constrained` `desktop:menu_scrolls_to_last_entry` |

## Services

| Behaviour | Checks |
| --- | --- |
| Services lists the curated applications that are installed and omits the others. | `capture:services_lists_available_apps` `capture:unavailable_apps_omitted` `unit:services` |
| Clicking the Services button opens the Services manager on Overview with search focused. | `desktop:services_click_opens` `vm:services_click_opens_drawer` |
| Escape or a second click on the button closes the manager. A click on the desktop does not dismiss the manager window. | `desktop:services_escape_closes` `desktop:services_window_stays_open` `desktop:services_click_toggles_closed` |
| Launching from Services opens the application and closes the manager. | `desktop:services_row_click_launches` `capture:services_launch_opens_window` `capture:services_launch_closes_drawer` `vm:services_mouse_launches_konsole` |
| The manager follows the user's font size and stays on screen from 6 to 32 pt. | `theme:services_follow_font_scale` `desktop:services_fit_at_*` |
| The taskbar Services button opens the manager directly. Escape closes it. | `experience:launcher_still_opens` `experience:launcher_escape_closes` |
| The Services manager is one conventional window. Reopening it raises the same instance. | `experience:services_window_is_listed` `experience:services_reopens_without_second_instance` `experience:services_manager_closes` |
| Programs lists installed desktop entries. Overview reads live processes and samples only while a live view is open. Sampling stays idle until a live view is shown. | `experience:programs_catalogue_lists_entries` `experience:overview_reads_processes` `experience:overview_samples_while_visible` `experience:sampling_stops_when_closed` `experience:sampling_idle_before_manager` |
| Programs launches an installed application by desktop-entry ID. A failed catalogue load is unavailable, not an empty catalogue. | `boundaries:services_launch_by_id` `unit:services` `unit:capabilities` |
| Launching uses a stable application identity. A second window, a preferred terminal, a terminal working directory, a preferred file manager, a resource open and a missing application are reported through the launch contract. | `launch:launch_application_from_services` `launch:launch_second_application_window` `launch:launch_preferred_terminal` `launch:launch_terminal_in_working_directory` `launch:launch_preferred_file_manager` `launch:open_resource_with_preferred_application` `launch:missing_application_is_rejected` `unit:services` |
| Settings opens Appearance as a panel inside the manager. | `experience:settings_view_opens` `experience:appearance_panel_opens` |
| Nested sessions report systemd as unavailable rather than touching host services. | `experience:system_units_view_opens` `experience:nested_systemd_does_not_invent_availability` |
| Overview groups running windows by catalogue identity when that identity is confirmed. Multiple windows of one application stay independently listed. Unresolved identities stay unresolved. Background processes remain separate. Grouped measurements sum unique processes. | `layout:services_groups_multiple_windows_of_one_application` `layout:grouped_measurements_count_unique_processes` `layout:unresolved_windows_are_not_silently_assigned` `layout:background_processes_remain_separate` `layout:services_details_opens` `layout:services_details_shows_application_windows` `unit:relations` |

The historical `ScheduledShell` still uses the compact launcher. PresentationShell now matches Cygnet v0.1 and Cygnet v0.2 by opening the manager directly.

## Wallpaper and desktop menu

| Behaviour | Checks |
| --- | --- |
| A missing wallpaper is reported and restore returns the default image and fill mode. | `experience:missing_wallpaper_is_reported` `experience:wallpaper_restore_defaults` `experience:wallpaper_mode_persists` |
| Right-clicking the desktop opens a menu of implemented actions, including Services and Show desktop. | `experience:desktop_menu_opens` `experience:desktop_menu_closes` `experience:desktop_menu_opens_services` |
| Desktop terminal and file-manager actions use the preferred applications. | `launch:desktop_menu_opens_preferred_terminal` `launch:desktop_menu_opens_preferred_file_manager` `boundaries:preferred_terminal_launch` |
| A fresh Black Swan Konsole profile follows Dark and Light scheme changes. Personal Konsole profiles stay unchanged. | `launch:konsole_profile_follows_light_scheme` `launch:konsole_profile_follows_dark_scheme` |

## Previews and capture

| Behaviour | Checks |
| --- | --- |
| Each cell shows a live preview of its window. | `capture:scheduled_startup` `capture:second_window_startup` `capture:live_pixels` `vm:previews_match_their_windows` `vm:live_preview_updates` |
| Hovered previews get priority and visible previews are rate limited. | `capture:hover_priority` `capture:hover_released` `capture:restored_is_limited` |
| Minimized windows and windows on other workspaces refresh periodically. | `capture:minimized_is_intermittent` `capture:intermittent_refreshes` `desktop:other_workspace_is_intermittent` |
| Cached previews hold their last frame and stop the hidden client. An unchanged periodic preview becomes stale and resumes on the same stream. | `capture:cached_content` `capture:cached_releases_offscreen` `capture:cached_is_not_live` `capture:static_window_goes_stale` `capture:static_window_resumes` |
| Previews outside the visible taskbar are cached, including overflow cells that scroll out of view. Those off-screen cells destroy their capture streams. Visible overflow cells restore live or periodic frames, and cached overflow cells keep a readable label when the cell is at least 36 px wide. | `capture:offscreen_preview_cached` `capture:onscreen_preview_restored` `capture:overflow_offscreen_previews_stay_cached` `capture:overflow_cached_cells_labelled` `capture:overflow_visible_previews_restore` |
| A fullscreen window or a hidden taskbar suspends capture until it ends. | `capture:fullscreen_suspends` `capture:fullscreen_restores` `capture:hidden_taskbar_suspends` `capture:shown_taskbar_restores` |
| All previews share one frame budget. | `capture:bounded_budget` `unit:capture` |
| Periodic previews are labelled `periodic`. Cached previews are dimmed and labelled. Excluded previews show `hidden` and suspended ones `off`. | `desktop:periodic_preview_labelled` `desktop:cached_preview_dimmed` `desktop:excluded_cell_placeholder` `desktop:suspended_cell_placeholder` |
| Capture retries transient failures, stops after repeated failure and starts over when the window identity changes. Empty, malformed and null window identifiers fail without a screencast request. New streams are opened in small batches, and retired streams release their PipeWire nodes one at a time. | `capture:transient_failure_recovers` `capture:retry_exhaustion` `capture:recovery_after_rebind` `capture:identity_replacement` `capture:identity_restored` `unit:capture` |
| Repeated suspension, pausing, closure and shell restarts leave no streams behind. | `capture:repeated_suspend_resume` `capture:repeated_pause_resume` `capture:closed_during_negotiation` `capture:no_leftover_streams` `capture:repeated_shell_restarts` |

## Privacy

| Behaviour | Checks |
| --- | --- |
| A window excluded from capture loses its stream and cached image at once, and no policy restores them. Other windows are unaffected. | `capture:exclusion_while_streaming` `capture:exclusion_releases_offscreen` `capture:exclusion_while_cached` `capture:policy_cannot_override_exclusion` `capture:sibling_unaffected` `capture:eligibility_restored` |
| Capture runs only while the session is confirmed unlocked. | `capture:unknown_lock_state_blocks_capture` `capture:simulated_lock_releases` `capture:simulated_unlock_restores` `capture:restart_while_locked` `capture:lost_lock_service_releases` `unit:lock` `vm:lock_releases_live` `vm:lock_releases_cached` `vm:restart_while_locked_captures_nothing` |
| Exclusion, locking and fullscreen also withdraw the landing geometry and end a pending resize. | `presentation:exclusion_withdraws_geometry` `presentation:fullscreen_withdraws_geometry` `presentation:lock_withdraws_geometry` `lifecycle:exclusion_during_refresh_releases_capture` `lifecycle:lock_during_refresh_releases_capture` `lifecycle:fullscreen_during_refresh_suspends` |

## Presentation

| Behaviour | Checks |
| --- | --- |
| Scale is the default mode. It keeps the window's geometry while minimized. | `presentation:scale_is_default` `presentation:window_defaults_to_scale` `presentation:scale_keeps_geometry` `presentation:scale_restores` |
| Reflow resizes a minimized window once, keeping its aspect ratio, and updates the preview on the same stream. | `presentation:reflow_resizes` `presentation:reflow_updates_preview` `presentation:reflow_reuses_stream` `vm:reflow_resizes` |
| A reflowed window has its original geometry again before it is shown. | `presentation:geometry_back_when_shown` `presentation:reflow_restores` `presentation:external_restore_keeps_geometry` `vm:reflow_restores` |
| Changing the mode of a minimized window takes effect immediately. | `presentation:switching_to_scale_restores` `presentation:switching_to_reflow_while_minimized` |
| Maximized and other unsuitable windows fall back to Scale and keep their state. | `presentation:maximized_falls_back` `presentation:maximized_state_kept` `presentation:exclusion_disables_reflow` `unit:presentation` |
| Geometry saved for a reflowed window is restored after a shell crash. | `presentation:crash_while_reflowed_restores` `presentation:bridge_reconnects` `presentation:restarted_shell_restores_leftover` |
| Geometry control starts alongside other compositor scripts, recovers when its script is unloaded and reconnects after repeated shell and session restarts. | `scripts:starts_after_other_script_unloaded` `scripts:reflow_after_other_script_unloaded` `scripts:starts_unstarted_script` `scripts:reloads_unloaded_script` `scripts:reflow_after_reload` `scripts:usable_after_reload_while_reflowed` `scripts:repeated_restarts_reconnect` `scripts:reflow_after_repeated_restarts` `scripts:session_*_connects` |
| The geometry script stays loaded for the life of the compositor. | `scripts:script_outlives_shell` `scripts:geometry_survives_other_unloads` |
| The capture refresh used for resizing is bounded and returns to the normal schedule. | `lifecycle:reflow_refresh_ends_on_frame` `lifecycle:refresh_returns_to_schedule` `lifecycle:refresh_releases_offscreen_rendering` `lifecycle:refresh_reuses_stream` |

## Transitions

| Behaviour | Checks |
| --- | --- |
| Minimizing and restoring fly the window between the desktop and its preview. | `presentation:flight_effect_loaded` `presentation:preview_geometry_published` `presentation:minimize_starts_flight` `lifecycle:minimize_elevates_in_compositor` `lifecycle:restore_elevates_in_compositor` `vm:flight_effect_installed` `flight:flight_effect_loaded` `flight:minimize_flies` `flight:restore_flies` |
| The preview is hidden in flight and shown as the window lands. | `lifecycle:preview_revealed_under_landed_window` `lifecycle:no_placeholder_while_minimizing` `lifecycle:no_placeholder_while_restoring` |
| Reversing or repeating a transition continues from the current position and ends in a consistent state. | `presentation:interrupted_animation` `presentation:rapid_toggle_scale` `presentation:rapid_toggle_reflow` `lifecycle:reversal_releases_compositor_state` `lifecycle:double_reversal_releases_compositor_state` |
| Every flight releases its compositor state. | `lifecycle:minimize_releases_compositor_state` `lifecycle:restore_releases_compositor_state` `lifecycle:geometry_change_in_flight_releases` `lifecycle:closure_in_flight_clears_compositor` `lifecycle:shell_crash_releases_elevation` |
| Closing a window or losing the shell during a transition leaves the desktop usable. | `presentation:closed_during_scale_transition` `presentation:closed_during_reflow_transition` `presentation:closed_while_reflowing` `presentation:window_usable_after_crash` `presentation:shell_recovers_after_crash` |
| Transitions follow the system animation speed and can be disabled. | `lifecycle:system_speed_scales_flight` `lifecycle:system_disabled_animations_respected` `presentation:no_flight_when_disabled` `presentation:reflow_without_animation` `presentation:restore_without_animation` |
| Without the flight effect, including when KWin disables animations on software rendering, windows minimize and restore immediately. | `lifecycle:effect_load_failure_detected` `lifecycle:no_flight_without_effect` `lifecycle:effect_recovers` `vm:flight_follows_kwin_animations` |
| Window management, Reflow, the menu and taskbar state settle with animations on and with them off. | `animations:enabled_*` `animations:system_off_*` `animations:shell_off_*` `animations:compositor_off_*` |
| The animation speed chosen in System Settings reaches the shell. | `animations:settings_disable_animations` `animations:settings_restore_animations` |
| If the flight effect is unloaded from outside, transitions become immediate. | `animations:unloaded_effect_noticed` `animations:immediate_after_effect_unloaded` `animations:effect_reloaded` |
| Provisioning never forces compositor animations on. | `boundaries:animations_not_forced` |

## Display and accessibility

| Behaviour | Checks |
| --- | --- |
| The desktop, taskbar, menu and Services manager fit the output. | `display:display_layout` `display:display_maximized_above_taskbar` `display:display_menu_and_drawer_fit` |
| Cell labels and placeholders stay inside their cells. | `display:display_labels_inside_cell` |
| From 40 to 72 pt the menu and Services manager stay on screen, every menu entry is reachable and cell text stays inside its cell. | `display:large_font_*_contained` |
| At output scales of 1.25, 1.5 and 2 the taskbar, menu and Services manager fit the logical output. | `display:scale_*_layout` `display:scale_restored` |
| Reflow uses the output's scale and matches the resized frame at fractional scales. | `display:scale_*_reported` `display:scale_*_reflow` |

## Appearance

| Behaviour | Checks |
| --- | --- |
| Dark is the default colour scheme for a new user. Fresh configurations use the Black Swan swan treatment. | `theme:dark_is_default` `vm:dark_scheme_default` |
| Nested fresh configurations use DM Sans, Bodoni Moda and DM Mono when those bundled fonts are available. A user font choice still overrides the interface face. Session fontconfig can discover the bundled families. | `theme:default_fonts` `theme:session_fonts_discoverable` `theme:runtime_font_change` `theme:runtime_fixed_font_change` |
| Dark and Light are complete KDE colour schemes with at least 4.5:1 contrast. | `theme:dark_identity` `theme:light_identity` `theme:dark_has_breeze_roles` `theme:light_has_breeze_roles` `theme:dark_contrast` `theme:light_contrast` |
| The shell follows any KDE colour scheme while running, including Breeze. Muted text follows the scheme's inactive foreground. | `theme:runtime_switch_to_light` `theme:third_party_scheme` `theme:breeze_light_scheme` `theme:blackswan_restored_after_breeze` `theme:capture_survives_switch` |
| A user accent colour replaces the accent and focus colours and leaves the secondary colour alone. | `theme:user_accent_colour` `theme:accent_restored` |
| The shell follows the KDE fonts and icon theme while running. | `theme:runtime_font_change` `theme:small_font_preference` `theme:runtime_icon_theme_change` `theme:icon_theme_restored` |
| Changes applied in KDE System Settings reach the running shell without the theme review window. | `desktop:settings_without_review_window` `desktop:settings_colour_scheme` `desktop:settings_accent_colour` `desktop:settings_icon_theme` `desktop:settings_fonts` `desktop:capture_after_settings` |
| Appearance settings persist across session and shell restarts. | `persist:settings_written` `persist:persisted_*` |
| Noto Sans and Hack remain installed as fallbacks. A freshly provisioned Black Swan session uses DM Sans and DM Mono; the Plasma reference session keeps Noto Sans and Hack. | `vm:kde_fonts_installed` `vm:kde_default_fonts` |
| The installed session has a colour emoji font. | `vm:emoji_font_installed` |
| Presentation works in either scheme. | `theme:minimize_in_light` `theme:restore_in_light` `theme:services_open_in_light` |

## Diagnostics

| Behaviour | Checks |
| --- | --- |
| Debug badges and controls appear only with `--debug`. | `presentation:debug_off_by_default` `desktop:debug_badges_and_controls` |
| The debug controls switch the default mode, animations and slow motion. | `desktop:debug_default_mode_toggle` `desktop:debug_animations_toggle` `desktop:debug_slow_motion_toggle` |
| The shell reports no QML warnings. | `desktop:no_qml_warnings` `desktop:no_debug_qml_warnings` `theme:no_qml_warnings` |
| The Cygnet v0.1 prototype is unchanged. | `desktop:prototype_preserved` |
| Test scripts finish before they are unloaded. | `scripts:test_scripts_complete` `scripts:declarative_script_loads` |

## Installed session

| Behaviour | Checks |
| --- | --- |
| The Black Swan session starts the presentation shell on KWin without plasmashell. | `vm:no_plasmashell` `vm:shell_started_by_session` `vm:session_runs_presentation_shell` `vm:geometry_bridge_connected` |
| The historical `ScheduledShell` remains installed for reference. | `vm:scheduled_shell_retained` |
| The session restarts the shell while applications keep running, and recovers when KWin restarts. | `vm:session_restarts_shell` `vm:application_survives_shell_restart` `vm:kwin_restarts` `vm:one_shell_after_kwin_restart` |
| Only the declared shell executable can list and capture windows. | `vm:undeclared_executable_lists_nothing` |
| Ctrl+Alt+T opens Konsole. | `vm:terminal_shortcut` |
| Ending the session releases the display for the login greeter. | `monitor:sddm_greeter_visible` |
| Repeated shell restarts in the session keep one shell and the open applications. | `vm:repeated_session_shell_restarts` `vm:application_survives_repeated_restarts` |
| Geometry control returns after KWin restarts. | `vm:geometry_script_after_kwin_restart` `vm:bridge_after_kwin_restart` `vm:reflow_after_kwin_restart` |
| Appearance settings persist across a reboot. | `vm:settings_persist_across_reboot` `vm:reflow_after_reboot` |
| Ending the session leaves no compositor, shell or capture streams behind. | `vm:session_ends_cleanly` `vm:no_streams_after_session` |

## Platform boundaries

| Behaviour | Checks |
| --- | --- |
| Presentation code reaches windows, themes, capture and compositor animation only through their adapters. | `boundaries:window_handle_boundary` `boundaries:cell_theme_boundary` `boundaries:controller_boundary` `boundaries:capture_boundary` `boundaries:tray_presentation_boundary` `boundaries:presentation_capability_boundary` `boundaries:services_launch_by_id` `boundaries:preferred_terminal_launch` `boundaries:preferred_file_manager_launch` `boundaries:presentation_adapter_injection` |
| Every provisioning requirement maps to distribution packages, and one task installs them. | `boundaries:requirements_mapped` `boundaries:single_package_installer` |
| Virtual machine settings are applied only when requested. | `boundaries:vm_settings_opt_in` |
| Compilation uses a bounded job count. | `boundaries:build_parallelism_bounded` |

## Platform implementation checks

These checks test the current platform integration. A different platform would replace them with its own.

| Area | Checks |
| --- | --- |
| KWin scripting | `scripts:starts_after_other_script_unloaded` `scripts:starts_unstarted_script` `scripts:reloads_unloaded_script` `scripts:script_outlives_shell` `scripts:geometry_survives_other_unloads` `scripts:test_scripts_complete` `scripts:declarative_script_loads` `presentation:bridge_reconnects` `vm:geometry_bridge_connected` |
| KWin effects | `presentation:flight_effect_loaded` `lifecycle:minimize_elevates_in_compositor` `lifecycle:restore_elevates_in_compositor` `lifecycle:minimize_releases_compositor_state` `lifecycle:restore_releases_compositor_state` `lifecycle:reversal_releases_compositor_state` `lifecycle:double_reversal_releases_compositor_state` `lifecycle:geometry_change_in_flight_releases` `lifecycle:closure_in_flight_clears_compositor` `lifecycle:shell_crash_releases_elevation` `lifecycle:effect_load_failure_detected` `lifecycle:effect_recovers` `animations:unloaded_effect_noticed` `animations:effect_reloaded` `vm:flight_effect_installed` `flight:flight_effect_loaded` `vm:flight_follows_kwin_animations` |
| KWin capture | `presentation:preview_geometry_published` `capture:cached_releases_offscreen` `capture:exclusion_releases_offscreen` `lifecycle:refresh_releases_offscreen_rendering` `vm:undeclared_executable_lists_nothing` |
| KDE appearance | `theme:dark_has_breeze_roles` `theme:light_has_breeze_roles` `theme:third_party_scheme` `desktop:settings_without_review_window` `vm:kde_fonts_installed` `vm:kde_default_fonts` `vm:emoji_font_installed` |
| Session and provisioning | `vm:no_plasmashell` `vm:shell_started_by_session` `vm:session_runs_presentation_shell` `vm:scheduled_shell_retained` `vm:kwin_restarts` `vm:geometry_script_after_kwin_restart` `monitor:sddm_greeter_visible` `boundaries:requirements_mapped` `boundaries:single_package_installer` `boundaries:vm_settings_opt_in` `boundaries:animations_not_forced` |
| Nested production providers | `providers:production_clock_rendered` `providers:production_session_is_not_fake` `providers:nested_network_provider_unavailable` `providers:nested_power_provider_unavailable` `providers:status_notifier_watcher_available` `providers:production_quick_settings_open` `providers:hung_tray_item_registers` `providers:unresponsive_tray_item_does_not_freeze_shell` |
