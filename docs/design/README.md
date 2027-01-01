# Design

Black Swan’s visual identity is represented by [Cygnet v0.2](../../prototypes/desktop/Cygnet-v0.2.html), the selected synthesis of Study 04. Interaction behaviour remains grounded in [Cygnet v0.1](<../../prototypes/desktop/Cygnet v0.1.html>). The historical Still Water, Metropolis and Afterglow explorations are recorded in [Cygnet Studies](../../prototypes/desktop/Cygnet-Studies.html). The production desktop is documented independently in the [desktop specification](../specification.md).

This section records design methodology, visual language, assets and the relationship among the prototypes and the running shell. M3.6 applies the Cygnet v0.2 language to the production desktop. M3.6.1 refines that production appearance. Later milestones keep that identity while adding taskbar organisation and composition. Current public production screenshots are listed in [docs/screenshots/README.md](../screenshots/README.md).

The central philosophy remains:

Minimalism and elegance on the surface. Depth and sophistication beneath it.

Serenity at rest. Sophistication on demand.

The three overarching principles — function informs form, the user remains in control, and computers should be exciting — are stated in [philosophy.md](../philosophy.md) and [CONVENTIONS.md](../../CONVENTIONS.md).

## Authority

| Artefact | Role |
| --- | --- |
| [Cygnet v0.1](prototypes.md#cygnet-v01) | Original functional and interaction reference. Preserved unchanged. Authoritative for established interaction behaviour unless a later decision explicitly supersedes it. |
| [Cygnet Studies](prototypes.md#cygnet-studies) | Historical design exploration of Still Water, Metropolis and Afterglow. |
| [Cygnet v0.2](prototypes.md#cygnet-v02) | Selected visual synthesis and current visual design reference. Study 04. |
| Production desktop | The functioning implementation. Its capabilities, tests and limitations are recorded in the specification, independently of the prototypes. |

Where a prototype and production disagree, record the discrepancy for review. Do not treat the newest artefact as automatically correct.

## Documents

- [Methodology](methodology.md) — design philosophy, research, historical studies and the selected synthesis
- [Visual language](visual-language.md) — observed Cygnet v0.2 values, proposed production roles and accessibility notes
- [Assets and licensing](assets.md) — sourcing policy, temporary launcher artwork and the asset register
- [Prototypes and discrepancies](prototypes.md) — authority, behaviour differences and outstanding design decisions
- [Production implementation](implementation.md) — how M3.6 maps Cygnet v0.2 onto the Qt/QML desktop, including M3.9 taskbar organisation, M3.9.2 composition, M3.9.4 window inventory, M3.9.4.1 flyout preview content, M3.9.5 Angled cards, M3.9.5.1 isometric display geometry and M3.9.6 placement, appearance and effects
- [Prototype gallery](gallery.md) — genuine browser captures of Cygnet v0.2, with historical study captures identified separately

The [interactive Cygnet v0.2 desktop](https://raw.githack.com/OpenStudiosCo/BlackSwanLinux/main/prototypes/desktop/Cygnet-v0.2.html) can be opened in a browser without installing the repository. The reproducible source and licence notices are in [`prototypes/desktop/cygnet-v0.2/`](../../prototypes/desktop/cygnet-v0.2/README.md).
