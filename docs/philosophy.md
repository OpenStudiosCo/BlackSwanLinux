# Design philosophy

"A Linux distribution for experienced users who still want computers to be exciting."

Black Swan is guided by three overarching principles. They sit with the established precedence below. Engineering craftsmanship is in [CONVENTIONS.md](../CONVENTIONS.md).

### Function informs form

Every visual element should contribute to the usability, comprehension or enjoyment of the desktop. Aesthetic decisions should complement functionality, and functionality should be expressed through thoughtful design. Familiar conventions are retained where they serve the user well. Alternatives are explored where they offer a meaningful improvement. Black Swan does not seek to reinvent established technologies without good reason.

### The user remains in control

The desktop should respect the user's ownership of their computer. Users should retain meaningful control over their environment, preferences, applications, resources and workflows. Configuration should be understandable. Explicit preferences should be preserved. Important behaviour should be discoverable. Experimentation should be reversible. Automation should support the user's intentions.

This principle continues the existing [user sovereignty](#user-sovereignty) practice.

### Computers should be exciting

A computer is also a creative instrument. Enjoyment, personal expression, curiosity and experimentation are legitimate design objectives. Productivity and enjoyment are compatible. This principle continues the existing [delight](#delight) practice.

## Disciplines

Black Swan reconsiders desktop behaviour using three disciplines together:

- **The web** contributes responsive design. Content adapts to the space it has, and the same application can have several appropriate presentations.
- **Games** contribute spatial rendering and interaction. Objects persist in space, move continuously and spend rendering effort only where it matters.
- **Unix** contributes composability and inspectability. Small parts cooperate through defined interfaces, and the user can look inside.

The desktop should be understated, highly functional, visually expressive, computationally efficient and deeply customisable. Existing software should keep working without changes. Project goals and the Cygnet references are in [vision.md](vision.md). Visual methodology is in [design/methodology.md](design/methodology.md): minimalism and elegance on the surface, depth and sophistication beneath it. Cygnet v0.2 is the selected visual synthesis of that work.

## Precedence

When principles conflict, this order applies:

1. Compatibility with existing software and the integrity of operating system security boundaries.
2. Computational economy, so the desktop remains usable on modest hardware and alongside heavy workloads.
3. Expression and delight.

Accessibility sits with compatibility. A presentation that cannot be reached by keyboard or assistive technology is incomplete.

## Principles

### Spatial continuity

Windows are persistent visual objects that move between presentation states. Minimising, restoring, grouping, switching and rearranging keep a comprehensible spatial relationship, and a window travels between its desktop position and its taskbar representation where practical.

- **Consequences:** motion explains a change of state or location. A new input retargets an animation from where it currently is.
- **Violation:** windows that vanish and reappear elsewhere, or animations that queue input until they finish.

### Responsive presentation

Each application can be presented differently at different sizes. The desktop distinguishes scaling an existing surface, changing an application's logical size, combining the two and replacing the surface with controls from existing application interfaces.

- **Consequences:** applications that already adapt, especially web applications, are allowed to use that behaviour. Scaling an unaltered surface is the safe default.
- **Violation:** forcing every application through one miniature treatment.

### Progressive disclosure

The desktop starts simple. Hovering, selecting, expanding and inspecting reveal more detail.

- **Consequences:** every hover path has a keyboard equivalent, and the deepest level is available on demand.
- **Violation:** controls that are only discoverable by accident, or a default view crowded with advanced functions.

### Capability-driven integration

Applications and services are understood through what they can do: media playback, audio routing, file transfer, rendering, recording, notifications, background processing and resource consumption.

- **Consequences:** capabilities are discovered through existing standards and application interfaces, so developers need not support Black Swan. A plain window preview or icon remains a complete fallback.
- **Violation:** depending on a Black Swan-only application API, or showing controls for capabilities that are absent.

### Computational economy

Rendering effort and resource use reflect how useful the result is to the user.

- **Consequences:** borrow scene graphs, shared graphics resources, texture reuse, damage-driven updates, level of detail, visibility determination, occlusion culling, resource budgets, frame pacing, adaptive rendering and explicit resource lifecycles from game engines. Measure the whole session, including the applications being presented.
- **Violation:** a desktop that looks light while keeping background applications busy.

### Inspectability

Any desktop component can answer what it represents, which processes are responsible, which interfaces provide its functionality, which configuration controls it, what it consumes and how to change it.

- **Consequences:** state is kept with its source, in the spirit of browser developer tools.
- **Violation:** hidden state that only the implementation can explain.

### Composability

Desktop components cooperate through well-defined interfaces and can be developed, replaced and extended independently.

- **Consequences:** compositor access goes through one adapter, and integrations run as separate adapters.
- **Violation:** a component that reaches into another's internals.

### Platform independence

The desktop's behaviour and appearance are defined independently of the distribution, desktop environment and compositor that currently host them.

- **Consequences:** platform-specific code lives in named adapters, portable code asks for capabilities, and a missing capability degrades to a simpler behaviour. This is an ongoing requirement for every new dependency.
- **Violation:** compositor, distribution or desktop environment identifiers spread through presentation code, or abstractions added for a platform nobody is porting to.

### Reproducibility

Configuration is human-readable, declarative, portable and version-controlled, so that the environment can eventually be reconstructed from it.

- **Consequences:** preferences live in text files, and configuration contains data only.
- **Violation:** essential state stored only in opaque or machine-specific form.

### User sovereignty

Users own and control their environment, preferences and data.

- **Consequences:** no mandatory accounts, and no unnecessary dependence on proprietary services or external infrastructure.
- **Violation:** core desktop behaviour that stops working without a remote service.

### Delight

Computing should be pleasurable, expressive and occasionally surprising.

- **Consequences:** visual sophistication coexists with utility, accessibility and performance. Every expressive feature can degrade to a static or flat form and respects reduced-motion preferences.
- **Violation:** effects that cost frames during games, recording or work on a low-powered laptop.

## Practice for a small project

Black Swan is developed by one person, so principles are adopted in proportion to what can be maintained.

- Reproducibility, inspectability and progressive disclosure are inexpensive and should be present from the first implementations.
- Capability-driven integration covers only applications that expose an interface. Start with a few common ones.
- Spatial continuity between desktop and taskbar is drawn by the compositor where it already supports that.
- Rebuilding a whole environment from configuration remains a long-term aim, because compositor settings and application session state belong to upstream software.

The architecture that follows from these principles is described in [presentation.md](architecture/presentation.md), [rendering.md](architecture/rendering.md) and [object-model.md](architecture/object-model.md). The post-M3.9.4 assessment of how the current implementation reflects these conventions is in [architecture/assessment.md](architecture/assessment.md).
