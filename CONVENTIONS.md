# Conventions

Shared craft, architecture and design for human and automated contributors to Black Swan Linux.

Black Swan is a long-running Open Studios desktop and distribution project. Its architecture has grown through research, nested experimentation, production implementation and successive milestones.

Prefer comprehensibility, craftsmanship and collaboration over merely producing code that works.

The objective is software that is coherent, understandable, maintainable and appropriate to a desktop that people can inspect, configure and enjoy.

Contributor workflow lives in [AGENTS.md](AGENTS.md). The public introduction is [README.md](README.md). Established behaviour is in the [desktop specification](docs/specification.md).

## 1. Engineering philosophy

Black Swan adopts three overarching principles.

### Function informs form

Every visual element should contribute to the usability, comprehension or enjoyment of the desktop.

Aesthetic decisions should complement functionality, and functionality should be expressed through thoughtful design. Familiar conventions are retained where they serve the user well. Alternatives are explored where they offer a meaningful improvement.

Black Swan does not seek to reinvent established technologies without good reason. Its purpose is to explore how existing and new technologies can work together to produce a more useful, expressive and enjoyable computing experience.

### The user remains in control

The desktop should respect the user's ownership of their computer.

Users should retain meaningful control over their environment, preferences, applications, resources and workflows. Where practical:

- Provide understandable configuration.
- Preserve explicit user preferences.
- Make important behaviour discoverable.
- Support reversible experimentation.
- Avoid unnecessary restrictions.
- Avoid silently overriding user decisions.
- Make system behaviour understandable.
- Prefer interoperable and open technologies.
- Respect privacy and local ownership.
- Allow users to adapt the desktop to their circumstances.

Automation should support the user's intentions. Preserve manual control where it remains useful.

### Computers should be exciting

A computer is also a creative instrument. Enjoyment, personal expression, curiosity and experimentation are legitimate design objectives.

Black Swan should encourage users to explore their computing environment and discover new ways of working. Consider visual character, delightful interaction, meaningful animation, spatial understanding, personalisation, creative experimentation, discoverability, responsiveness and the satisfaction of mastering an interface.

Productivity and enjoyment are compatible objectives.

Preserve the established project statement:

> A Linux distribution for experienced users who still want computers to be exciting.

When these principles meet older project practice, keep the established precedence in [docs/philosophy.md](docs/philosophy.md): compatibility and operating-system security first, then computational economy, then expression. Accessibility belongs with compatibility.

### Code as architectural storytelling

Treat code as architectural storytelling.

The structure of the software should communicate what the desktop is, how its elements relate to one another and how behaviour emerges from their interaction. A developer encountering Black Swan for the first time should be able to explore the codebase and gradually understand the desktop through its organisation, names and responsibilities.

The architecture should communicate concepts such as:

- A desktop contains and presents applications.
- Applications can own multiple windows.
- Windows retain individual identities.
- Windows may be organised into tasks and stacks.
- Stacks retain their membership independently of presentation.
- Taskbars present organised windows.
- Previews represent the contents of windows.
- Capture provides visual information.
- Scheduling determines when that information is refreshed.
- Presentation determines how information is displayed.
- Interaction translates user intent into desktop behaviour.
- Sessions establish the environment in which these elements operate.

These statements describe the intended story. Verify the current owners in the implementation and in [docs/architecture/assessment.md](docs/architecture/assessment.md).

- Choose names that reveal the purpose of a concept.
- Group related responsibilities where contributors can discover them.
- Make ownership and relationships apparent.
- Prefer methods that describe meaningful actions.
- Make important behaviour easy to locate.
- Write operations as understandable sequences.
- Explain architectural constraints where they are not obvious.
- Prefer clarity when compactness would obscure intent.
- Preserve architectural knowledge for future contributors.

Code should be satisfying to read and straightforward to reason about.

Architectural storytelling does not require fictional narratives, decorative prose or theatrical terminology in source code. The story is the operation of the software itself.

### Elemental architecture

Compose the desktop from meaningful elements with clear identities and responsibilities.

Black Swan's architecture should reflect the concepts of a desktop environment and operating system. Useful domain vocabulary includes desktop, session, window, application, workspace, task, stack, taskbar, preview, capture, presentation, selection, launcher, Services, system tray, notification, appearance and configuration.

These examples describe potential vocabulary. Do not create a class, directory or subsystem for every listed noun. Do not rename existing components merely to match this list.

Inspect actual implementations and use vocabulary that accurately describes their responsibilities. Prefer extending an existing concept when it naturally accommodates the new behaviour. Introduce a new concept where it improves ownership, clarity or the ability to reason about the system.

Avoid architectural layers introduced only because they are common elsewhere. A new Manager, Controller, Service, Factory, Repository or Utility needs a clear responsibility that justifies its existence. Such patterns remain appropriate where they genuinely solve a problem or fit established Qt, KDE or platform conventions.

Avoid speculative generalisation. Simplicity is the effort required to understand and maintain the software. It does not mean the shortest possible code.

### Collaboration and continuity

Black Swan should remain understandable to contributors who have no access to the original author's memories, conversations or development environment.

Architectural knowledge should survive changes in contributors, agents, development machines, long gaps between sessions, refactoring and changes in underlying technologies.

- Prefer discoverability over documentation that merely compensates for unclear code.
- Preserve useful architectural knowledge when modifying existing systems.
- Explain non-obvious decisions and trade-offs.
- Avoid relying on undocumented context from previous conversations.
- Record significant architectural constraints in the appropriate repository documentation.
- Make the next developer's work easier through the contribution.

The codebase should preserve the accumulated understanding of the project.

### Evolution over conformity

Black Swan is an evolving research and development project. Some decisions represent deliberate architectural intent. Others reflect temporary experiments, historical constraints or earlier implementation generations.

- Inspect neighbouring implementations and understand existing behaviour.
- Review relevant architectural decisions and consult git history where necessary.
- Distinguish current contracts from historical experiments.
- Recognise technical debt without automatically reproducing it.
- Preserve working behaviour when making focused changes.
- Document discoveries that may help future contributors.
- Do not automatically rewrite unfamiliar code.
- Do not preserve an awkward implementation solely because it already exists when the task specifically concerns improving that design.

Major architectural migrations need their own scope, acceptance criteria and validation. Do not attach them to unrelated feature work.

## 2. Design philosophy

The lasting design statement remains in [docs/philosophy.md](docs/philosophy.md). Visual methodology is in [docs/design/methodology.md](docs/design/methodology.md). Cygnet v0.2 remains the visual design reference. The production desktop is documented independently.

Function-first visual design still leaves room for character. Before introducing a new treatment, consider:

- What user need does this address?
- What information does it communicate?
- Does it improve recognition, interaction or spatial understanding?
- Does it preserve accessibility?
- Does it remain usable at different display sizes?
- Does it respect user preferences?
- What resources does it consume?
- Is it enjoyable to use?

Novelty alone does not establish an improvement. An unconventional idea remains worth exploring where it offers a meaningful functional or experiential benefit.

Apply the same questions to current and planned desktop ideas:

- **Live previews.** Do application contents improve window recognition and switching?
- **Manual stacks.** Can users organise related work while retaining access to individual applications?
- **Floating Islands.** Do independent regions improve visual organisation and preserve useful desktop space?
- **Angled presentation.** Does orientation improve distinction, density, recognisability and enjoyment without harming pointer accuracy, legibility or resource use?
- **High-resolution layouts.** Is additional workspace used effectively, with comfortable density and remaining application space?

Those later ideas are evaluation examples. They are not an instruction to implement them here.

### Storytelling through the interface

The user should be able to understand what the desktop is doing through its behaviour and visual feedback.

A complete interaction should communicate, where relevant:

- What the user can interact with.
- What action is available.
- Which object is affected.
- What transition is taking place.
- What has changed.
- What remains available.
- What the user can do next.
- How to reverse or recover from an action.

Apply this to launching, activation, minimisation, restoration, stacking, dragging, reordering, taskbar configuration, preview availability, overflow, desktop settings and session transitions.

Grouping two windows should give enough visual continuity for the user to understand where both windows went and how to recover them. An application disappearing unexpectedly breaks that continuity, even if its process remains alive.

Animation should communicate relationships, cause and effect, spatial movement or changes in state. Keep interactions responsive and respect reduced-motion preferences. Avoid transitions that obscure important information or delay access.

## 3. Architectural storytelling in the current desktop

The production path is:

```mermaid
flowchart TD
  Session[Session and sandbox] --> Shell[PresentationShell]
  Shell --> Org[TaskbarOrganisation]
  Shell --> Bar[PresentationBar]
  Bar --> Engine[ScheduledBar]
  Engine --> Cells[PresentationCell]
  KWin[KWinAdapter and KWinWindow] --> Engine
  Cells --> Capture[PreviewCapture and CaptureRuntime]
  Capture --> Scheduler[Capture scheduler]
  Org --> Engine
  Config[DesktopConfig] --> Shell
```

Read the current implementation as this sequence of responsibilities:

1. The session or sandbox starts a compositor and the production shell.
2. [`KWinAdapter`](src/platform/kwin/qml/BlackSwan/KWinAdapter.qml) lists windows. Each [`KWinWindow`](src/platform/kwin/qml/BlackSwan/KWinWindow.qml) keeps a durable UUID.
3. [`TaskbarOrganisation`](src/lib/presentation/taskbarorganisation.cpp) owns user order and manual stacks.
4. [`ScheduledBar`](src/shell/qml/ScheduledBar.qml) creates cells and applies organisation as presentation flags.
5. [`PresentationCell`](src/shell/qml/PresentationCell.qml) shows a window, its preview and its taskbar chrome.
6. Capture scheduling decides when visual information is refreshed.
7. [`PresentationShell`](src/shell/PresentationShell.qml) composes the taskbar, Services, tray, flyout and overlays.
8. Interaction on a cell, flyout or menu asks the window handle or organisation model to carry out the user's intent.

[`ScheduledShell.qml`](src/shell/ScheduledShell.qml) and [`ScheduledCell.qml`](src/shell/qml/ScheduledCell.qml) remain historical runners. `ScheduledBar` is still the production engine, even though its name comes from M3.2.

## 4. Desktop domain and ownership

Document responsibilities from the implementation. Do not impose an artificial architecture on working code.

### Window identity and lifecycle

Window identity describes which window exists and how long that identity remains valid. KWin owns lifetime, focus and minimisation. Black Swan keeps the KWin UUID on `KWinWindow`. A temporary presentation or capture failure must not erase the identity of an otherwise valid window.

### Window organisation

[`TaskbarOrganisation`](src/lib/presentation/taskbarorganisation.cpp) owns user order and manual stacks for the current compositor session. Presentation must not become a competing authority over those relationships. Derived cell flags such as `organisationHidden`, `flyoutMember` and `stackAnchor` are a projection of that model.

### Stack representation

A stack has a logical identity and membership. Its displayed representative is a presentation of that group. Changing the representative must preserve the underlying group. Expanding a stack keeps the originating taskbar anchor. See [window inventory](docs/architecture/window-inventory.md) and [taskbar organisation](docs/architecture/taskbar-organisation.md).

### Capture

Capture acquires visual information from an application window. A capture stream is a resource associated with a window. Its lifecycle may differ from the window's lifecycle. [`CaptureView`](src/shell/qml/CaptureView.qml) shows a live stream or a cached frame. A missing, suspended or failed preview must not remove the window from the inventory.

### Scheduling

Scheduling determines how available capture resources are allocated. [`scheduler.cpp`](src/lib/capture/scheduler.cpp) is a pure policy function. [`capture.cpp`](src/lib/capture/capture.cpp) owns eligibility and the lifecycle of one capture. [`runtime.cpp`](src/lib/capture/runtime.cpp) binds that lifecycle to QML, the shared timer and lock state. Scheduling decisions must respect visibility, resource budgets, application state and existing privacy controls.

### Presentation

Presentation determines how the desktop communicates its state. Arrangement, height, preview layout and chrome belong to presentation. Changing those preferences should preserve the underlying logical organisation. [`TaskbarMetrics`](src/lib/presentation/taskbarmetrics.cpp) supplies shared tokens. [`TaskbarLayout`](src/lib/presentation/taskbarlayout.cpp) places Flat, Stacked and Angled cells.

### Interaction

Interaction expresses user intent through pointer, keyboard and other supported input. Where practical, equivalent interactions should reach the same underlying domain operations. Clicking, keyboard activation, overlay close and the window menu should all ask the same handle or organisation model to act.

### Configuration

Configuration represents user preferences. [`DesktopConfig`](src/lib/config/desktopconfig.cpp) stores them in `~/.config/blackswan/desktop.toml`. Session-scoped organisation restore uses `$XDG_RUNTIME_DIR/blackswan-taskbar.json`. Keep durable preferences distinct from temporary runtime state.

### Platform integration

KWin, Wayland, Qt, KPipeWire and operating-system integration should have understandable responsibilities and boundaries. Platform-specific code lives in named adapters. Respect the platform's lifecycle and ownership contracts. See [desktop capabilities](docs/architecture/desktop-capabilities.md) and [platform independence](docs/architecture/platform-independence.md).

### Distribution provisioning

Operating-system provisioning, package management, desktop runtime behaviour and user preferences have different responsibilities. Ansible and package lists belong to provisioning. Nested sessions and the Ubuntu virtual machine belong to development. `desktop.toml` belongs to the user. Do not collapse those layers into one mechanism.

## 5. Content, presentation and interaction

The same underlying information may appear in several contexts. Each context may need different visual treatments, controls, decorations and interaction behaviour.

An application window may be represented as a standalone taskbar preview, a collapsed stack representative, an expanded stack member, an overflow entry, a future desktop overview item or a future interactive widget. These representations may share identity and capture resources while presenting different interface elements.

**Content** includes window identity, application identity, title, captured window contents, icon and relevant application state.

**Presentation** includes preview dimensions, perspective, rotation, borders, shadows, selection indicators, stack badges, labels and visual emphasis.

**Interaction** includes activation, selection, dragging, reordering, grouping, closing, minimisation and context menus.

Before reusing a visual, ask whether the new context needs the underlying content or a complete context-specific representation.

The M3.9.4.1 flyout preview is the concrete example. The taskbar representative correctly displays a stack count badge. The representative preview inside the expanded stack represents one application window, so it uses reusable preview content rather than a grab of the decorated taskbar cell. See [taskbar organisation](docs/architecture/taskbar-organisation.md#m3941-flyout-preview).

## 6. Reference implementations

Prefer these current production references for new work. Understand the principles they demonstrate. Do not copy them mechanically into unrelated subsystems.

| Implementation | Responsibility | Qualities worth following | Limitations | Reuse |
| --- | --- | --- | --- | --- |
| [`taskbarorganisation.cpp`](src/lib/presentation/taskbarorganisation.cpp) | User order and manual stacks | Single membership model, explicit representative query, invariants, session persistence | `load` does not currently validate invariants | Follow for organisation changes |
| [`scheduler.cpp`](src/lib/capture/scheduler.cpp), [`capture.cpp`](src/lib/capture/capture.cpp) | Capture policy and per-window lifecycle | Pure scheduling, eligibility before policy, generation tags, explicit denial reasons | Runtime binding in [`runtime.cpp`](src/lib/capture/runtime.cpp) is large | Follow for capture and privacy work |
| [`desktopconfig.cpp`](src/lib/config/desktopconfig.cpp) | Persistent desktop preferences | Human-readable TOML, independent keys, unknown keys preserved | Session organisation is stored separately, which is intentional | Follow for durable preferences |
| [`KWinWindow.qml`](src/platform/kwin/qml/BlackSwan/KWinWindow.qml), [`KWinAdapter.qml`](src/platform/kwin/qml/BlackSwan/KWinAdapter.qml) | Neutral window identity and compositor contract | UUID stickiness, grouping disabled, narrow handle methods | `minimize` follows the Qt/KWin spelling | Follow for new platform window access |
| [`sandbox.py`](tools/sandbox.py) | Isolated nested sessions | Host read-only, private home and bus, scoped devices, fail-closed start | Some historical experiment scripts still need review before reuse | Follow for tests, reviews and screenshots |
| [`m394.py`](tests/desktop/m394.py) | Inventory regression | Named specification checks, compositor identity, nested execution | Does not inspect flyout pixels | Follow for new inventory checks |

Do not nominate [`ScheduledShell.qml`](src/shell/ScheduledShell.qml), historical candidate experiments, or the flyout `grabToImage` path as standards for new production work.

Recently written code is not automatically a good reference. Experimental or superseded implementations need a clear reason before they guide new production work.

## 7. Composition and ownership

[`PresentationShell.qml`](src/shell/PresentationShell.qml) is the production composition root. It owns the organisation model, metrics, Services, tray and stack flyout. [`PresentationBar.qml`](src/shell/qml/PresentationBar.qml) specialises `ScheduledBar` with production cells, presentation control and stack expansion.

The composition root is an integration mechanism. It is not permission for every module to depend on every other module. Prefer explicit local dependencies while remaining compatible with the established shell.

Follow the family already used by neighbouring code:

- Production cells are `PresentationCell` instances created by `PresentationBar`.
- Historical `m32.py` still uses `ScheduledCell` through `ScheduledBar`.
- Tests may inject a fixture adapter. Production loads `KWinAdapter`.

Do not introduce a parallel global application singleton to avoid working with the existing composition.

## 8. Modules and naming

Follow local conventions for casing and file names.

- C++ types use PascalCase domain nouns, such as `TaskbarOrganisation` and `DesktopConfig`.
- QML files for visual types use PascalCase, such as `PresentationCell.qml`.
- Python and shell tools use the established lowercase or `snake_case` of their directory.
- Ansible and provisioning keep the existing Ubuntu 26.04 layout.
- Prefer domain nouns for types and meaningful actions for methods.

Illustrative names, not a mandatory API:

- `activateWindow()`
- `restoreWindow()`
- `addWindowToStack()`
- `removeWindowFromStack()`
- `selectRepresentative()`
- `dissolveStack()`
- `suspendCapture()`
- `resumeCapture()`
- `reserveWorkArea()`
- `dismissFlyout()`

Do not rename existing working interfaces merely to reproduce these examples. Preserve established identifiers, including Qt and KWin spellings such as `minimize`.

A name should make apparent what operation is performed, which concept owns it, what information is required, what state may change and what outcome the caller can expect.

Vague names such as `process()`, `handle()`, `update()`, `sync()` or `refresh()` may be appropriate inside a clear context or framework contract. Use judgement. Prefer a more descriptive name when it would improve comprehension.

## 9. Readable logic

Write logic that can be followed naturally from beginning to end.

- Prefer clear entry conditions and early returns where they help.
- Use descriptive intermediate values where they reveal intent.
- Separate meaningful stages of an operation.
- Make ownership and transitions explicit.
- Clean up the resources the operation acquired.
- Leave a clear outcome.

Avoid dense one-liners that obscure behaviour. Avoid creating unnecessary intermediate functions merely to make a method appear shorter. The objective is to reduce the effort required to understand the operation.

A contributor following a stack-member close should be able to discover how the window is identified, how membership is updated, how remaining members are evaluated, how a representative is selected, how the stack position is preserved, how capture resources are retired and how the revised state reaches the user. The actual implementation may span compositor events and QML delegates. Make those relationships understandable.

## 10. Comments, documentation and British English

Use British English for new documentation, explanatory comments, commit messages, contributor-facing guidance and general project prose.

Examples: colour, behaviour, minimisation, organisation, centre.

Preserve established APIs, external terminology and existing identifiers where changing them would introduce unnecessary churn. User-visible strings in older menus may still say `Minimize`. Do not start a spelling migration as part of unrelated work.

Comments should explain design intent, architectural ownership, non-obvious decisions, platform constraints, performance trade-offs, lifecycle dependencies, deliberate compromises, and why an apparently simpler implementation is unsuitable.

Avoid comments that merely restate clearly expressed code. Do not use extensive comments to compensate for an unnecessarily confusing implementation. Maintain useful historical context where it helps future contributors.

Code should explain what it does. Comments should explain why it does it.

## 11. Interactive and real-time systems

The desktop is a continuously interactive graphical system. Engineering quality includes runtime responsiveness, resource ownership, rendering behaviour and predictable interaction.

Before introducing new runtime behaviour, identify:

- Which subsystem owns the lifecycle.
- Which subsystem owns the relevant state.
- Which event initiates the operation.
- Which resources are acquired and released.
- Which conditions suspend or terminate the operation.
- What happens when the operation fails.

Avoid competing update loops, duplicate event subscriptions, repeated capture initialisation, unnecessary frame-by-frame allocations, unbounded event queues, repeated complete model reconstruction, persistent orphaned resources, unnecessary continuous rendering, and hidden work without an identifiable owner.

Respect the existing Qt event loop, QML lifecycle, rendering architecture, compositor integration and capture scheduler. Avoid additional polling where reliable event-driven mechanisms already exist. Where polling is appropriate, make frequency, ownership and cleanup explicit.

Preserve privacy and lock-state safeguards. Capture waits until the session is confirmed unlocked, except for the documented sandbox stand-in.

## 12. Performance and resource management

Performance is part of the design of the desktop.

- Identify actual bottlenecks.
- Establish reproducible baselines.
- Measure representative workloads.
- Compare before and after behaviour.
- Evaluate resource trade-offs.
- Preserve readability in performance-sensitive code.
- Explain necessary complexity.
- Understand the effect of optimisation on the user.

Consider CPU, GPU, memory, frame pacing, capture frequency, rendering latency, interaction latency, application responsiveness, resource contention and battery impact where measurable.

Keep these distinct: logical application state, capture scheduling, preview refresh rate, compositor refresh rate, display refresh rate and application rendering rate. They may interact. They do not share identical requirements.

Optimisation should have a clear purpose and an understandable implementation. A theoretically faster implementation is not automatically better if its complexity makes further development difficult.

## 13. Failure handling and recovery

Failures must be understandable and proportionate to their impact.

Distinguish expected absence, invalid user input, temporarily unavailable services, recoverable runtime conditions, platform limitations, broken architectural assumptions and programming errors.

Where an operation cannot succeed:

- Preserve valid existing state.
- Avoid presenting false success.
- Provide meaningful diagnostic information.
- Preserve user access where possible.
- Release resources appropriately.
- Support recovery where practical.

Examples:

- A failed preview must not remove an application from the taskbar.
- A temporarily unavailable representative must not destroy a stack.
- Invalid settings must not corrupt unrelated preferences.
- A failed sandbox must not trigger unrestricted host execution.
- A failed benchmark must not be reported as successful.
- A missing dependency must not silently change the intended test into an unrelated workload.

Avoid broad error handling that conceals defects. Use failure-handling conventions appropriate to each language and subsystem. Use early returns for expected absence, invalid input and recoverable conditions. Do not silently conceal programming errors.

## 14. Experimentation and maintainability

Black Swan is an Open Studios research and development project. Experimentation is part of its identity.

Contributors may explore alternative interaction models, spatial window organisation, real-time previews, three-dimensional presentation, responsive composition, personalisation, rendering techniques, accessibility improvements and resource-efficient graphical experiences.

An experiment should have an identifiable objective, a comprehensible implementation, clear boundaries, appropriate testing, an opportunity for human evaluation, a practical route to removal or revision, and documented findings where useful.

Avoid introducing dependencies or architectural complexity without a demonstrated purpose. Preserve the freedom to try unconventional ideas. An experiment that shows an idea is unsuitable can still produce valuable engineering knowledge.

## 15. Testing and host isolation

Development time, computational resources, agent tokens and owner attention are finite. Their efficient use is part of computational economy. Test proportionately to the change. Prefer focused reproduction over repeated regression. Preserve existing coverage while making expensive execution optional. Avoid unnecessary rebuilding, repeated environment setup and indefinite correction loops. Return usable implementations for human evaluation promptly.

Ordinary development uses the Quick tier. Milestone acceptance uses Standard once. Extended runs only when the owner explicitly requests it, and never follows Quick or Standard automatically. The one-hour automated testing campaign limit is a hard safety boundary, enforced by [`tools/test_budget.py`](tools/test_budget.py) through the isolated runners. Details are in [AGENTS.md](AGENTS.md) and [docs/development/environment.md](docs/development/environment.md).

All testing must remain inside an approved isolated environment. This includes unit tests, integration tests, rendering workloads, desktop sessions, benchmarks, screenshot generation, interactive review, and installation or deployment validation.

Preserve:

- Host operating system integrity.
- Parent KDE environment integrity.
- Filesystem isolation.
- Configuration isolation.
- Session isolation.
- Scoped GPU access.
- Controlled display access.
- Private credentials.
- Explicit writable directories.
- Fail-closed execution.

The default isolated path is the nested sandbox in [`tools/sandbox.py`](tools/sandbox.py). The Ubuntu virtual machine is the path for installed-session validation. Unit tests may run without a display. Integration checks belong in the sandbox. See [development environment](docs/development/environment.md) and [tools/README.md](tools/README.md).

An inability to run a test within isolation must never result in automatic fallback to unrestricted host execution. If bubblewrap or the sandbox cannot start, stop and report the failure.

Yoga and Bender remain valid development hosts subject to mandatory isolation. The Dell remains the designated future physical deployment target, subject to separate authorisation.

Do not modify the parent KDE environment or host system configuration as part of ordinary development. Do not install experimental components into a primary session.

## 16. Historical architecture

Black Swan contains several generations of implementation. Candidate studies for Enlightenment, Plasma and compositor-native previews remain in the architecture notes. `ScheduledShell` remains the M3.2 reference. Cygnet prototypes remain design references.

Historical implementations help explain why the code evolved. Git history provides context. It is not architectural authority. Removed or paused architectures are not precedents for new production work.

When extending an existing family, follow its established pattern. Do not invent a new generation merely to avoid understanding the current one.

## 17. Collaboration

Approach the repository as a thoughtful collaborator.

Investigate before implementing. Prefer focused changes. Protect architectural coherence. Respect existing design intent. Validate and communicate what changed, what was verified and what remains unverified.

If instructions appear to conflict, use this order:

1. Preserve correct behaviour, host safety and established architectural contracts.
2. Respect the responsibilities and composition of the affected subsystem.
3. Follow local conventions when extending an existing family.
4. Prefer the nominated reference implementations for new work.
5. Apply broader craftsmanship preferences where they do not conflict with the above.

When a change requires breaking an existing convention, make the reason explicit.

## 18. Completing a contribution

Use this checklist to support judgement. Routine contributions do not need a ceremonial report for every heading.

**Purpose**

- What user or engineering need does the contribution address?
- Does the implementation serve that purpose?

**Architecture**

- Does the responsibility belong here?
- Is ownership clear?
- Are lifecycle boundaries preserved?
- Are existing domain concepts being used appropriately?

**Storytelling**

- Can another developer follow the operation?
- Do names communicate intent?
- Are significant relationships discoverable?
- Are non-obvious decisions explained?

**Interaction**

- Can the user understand what happened?
- Is the next action discoverable?
- Are transitions coherent?
- Can the user recover from failure?

**Performance**

- Is runtime work appropriate?
- Are resource lifecycles understood?
- Are significant performance claims supported by evidence?

**Safety**

- Has mandatory testing isolation been preserved?
- Are host configuration and user data protected?

**Validation**

- Have relevant behaviours and integration points been tested proportionately?
- Have failure conditions been considered?
- Are outstanding limitations accurately reported?
- Was expensive historical regression reserved for explicit Extended validation?

**Continuity**

- Is documentation current?
- Are public screenshots still representative?
- Can future contributors understand and extend the change?

Summarise meaningful changes and any unverified behaviour. Do not manufacture confidence, unnecessary documentation or additional work to make a contribution appear more substantial.

## Guiding principle

Black Swan should be understandable as a desktop of interacting concepts: windows, tasks, stacks, previews, capture and presentation.

Its architecture should reflect the things it represents, its code should communicate its intentions, and its development should preserve knowledge for the people who build upon it.

Build software that works, makes sense, and is worth continuing.
