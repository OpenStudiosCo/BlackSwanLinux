# Agent instructions

Guidance for coding agents working in the Black Swan Linux repository.

Shared craft, architecture and design live in [CONVENTIONS.md](CONVENTIONS.md). Read that document before implementing. Follow it for how Black Swan software should be shaped.

An agent should approach this repository as a thoughtful collaborator.

## Investigate before implementing

Before writing or modifying code:

1. Read the relevant implementation and neighbouring modules.
2. Identify existing ownership.
3. Locate callers and consumers.
4. Understand lifecycle responsibilities.
5. Inspect relevant tests.
6. Consult git history when intent is unclear.
7. Consider whether the requested change fits an existing concept or warrants a new one.

Do not replace code simply because its structure is unfamiliar.

Do not assume an apparent inconsistency is a mistake without understanding its context.

## Prefer focused changes

Keep changes relevant to the requested work.

- Keep the task appropriately scoped.
- Preserve unrelated work, including uncommitted changes that belong to another task.
- Avoid unrelated refactoring and formatting churn.
- Avoid speculative architectural layers.
- Preserve public contracts unless intentionally changing them.
- Consider indirect integration points.
- Do not rewrite neighbouring systems to accommodate a small feature unless their existing contracts genuinely prevent it.
- Do not hitchhike large architectural migrations onto feature work.

A contribution should leave the codebase more coherent.

## Protect architectural coherence

A contribution must preserve the integrity of surrounding systems.

A feature that appears functional while introducing ambiguous ownership, competing state or unnecessary coupling requires further review.

Prefer revising an unsuitable approach early. Do not continue expanding a flawed architecture simply because implementation effort has already been invested.

Functional behaviour is not acceptable if the architecture has been damaged.

Before reverting unsuccessful work, identify which changes belong to the current task. Never discard unrelated or pre-existing modifications.

## Respect existing design intent

- Understand the user need.
- Apply function-first design.
- Preserve user control.
- Consider enjoyment and creative expression.
- Validate the complete interaction.
- Explain important trade-offs.

See the three overarching principles in [CONVENTIONS.md](CONVENTIONS.md) and the established precedence in [docs/philosophy.md](docs/philosophy.md).

## Validate and communicate

- Use the mandatory isolated testing infrastructure.
- Verify affected integration points, not only the modified function.
- Preserve existing regression coverage.
- Add coverage for newly discovered defects.
- Identify unverified behaviour.
- Report relevant limitations.
- Keep documentation current.
- Do not claim to have tested behaviour that has not been tested.

Prefer concise, meaningful reports that explain decisions, evidence and remaining work.

Use the completing-a-contribution checklist in [CONVENTIONS.md](CONVENTIONS.md) before considering the work finished.

## Testing isolation and host safety

All testing must remain inside an approved isolated environment. This includes unit tests, integration tests, rendering workloads, desktop sessions, benchmarks, screenshot generation, interactive review, and installation or deployment validation.

Preserve host operating system integrity, parent KDE environment integrity, filesystem isolation, configuration isolation, session isolation, scoped GPU access, controlled display access, private credentials, explicit writable directories and fail-closed execution.

The default isolated path is [`tools/sandbox.py`](tools/sandbox.py). Installed-session validation belongs in the Ubuntu virtual machine. See [docs/development/environment.md](docs/development/environment.md) and [tools/README.md](tools/README.md).

An inability to run a test within isolation must never result in automatic fallback to unrestricted host execution.

Yoga and Bender remain valid development hosts subject to mandatory isolation. The Dell remains the designated future physical deployment target, subject to separate authorisation.

Do not modify the parent KDE environment or host system configuration. Do not install host packages, modify host services, or replace the host desktop as part of ordinary repository work.

## Prototypes and visual design

Cygnet v0.1 is the original functional and interaction reference. Preserve it unchanged. It remains authoritative for established interaction behaviour unless a later decision explicitly supersedes it.

Cygnet Studies (`prototypes/desktop/Cygnet-Studies.html`) records the historical exploration of Still Water, Metropolis and Afterglow. Those studies are not the current visual default.

Cygnet v0.2 is the selected visual synthesis and current visual design reference. It establishes the Black Swan visual identity. Do not treat its HTML/CSS values as mandatory Qt/QML values. M3.6 implements that language in the production Qt/QML desktop.

The production desktop is the functioning implementation. Document its capabilities and limitations independently of the prototypes. Preserve implemented and tested behaviour. Record discrepancies for review instead of assuming the newest artefact is correct. Both Cygnet v0.1 and Cygnet v0.2 open the Services manager directly, and PresentationShell now does the same.

The swan graphic reused from Cygnet v0.1 for the Cygnet v0.2 Services launcher is a temporary placeholder. It is not the approved logo. Do not redesign, generate, trace or promote it into branding.

Follow the asset policy in [docs/design/assets.md](docs/design/assets.md). Do not introduce AI-generated imagery, logos, illustrations or wallpapers. Keep prototype screenshots, production screenshots and proposed functionality distinct.

## Screenshots

Milestones that change the visible desktop must refresh the matching files in `docs/screenshots/` after the new appearance has been reviewed. The current public set uses descriptive names such as `desktop-signature.webp`, `desktop-compact.webp`, `desktop-full-width.webp`, `desktop-floating-islands.webp`, `taskbar-flat.webp` and `taskbar-stacked.webp`. The full current list and metadata live in [docs/screenshots/README.md](docs/screenshots/README.md). M3.6.2 reliability evidence lives under `experiments/m3.6.2-results/`. M3.7 capability evidence lives under `experiments/m3.7-results/`. M3.9.2 showcase captures live under `experiments/m3.9.2-results/desktop-showcase/` and remain generated artefacts.

Public product screenshots, acceptance evidence and regression screenshots are separate. Capture public shots from the running native nested desktop with repository content in Kate, Dolphin and Konsole. Do not use mockups, composites, OpenGL workloads, debug badges or invented system information. The capture workflow is in [docs/development/environment.md](docs/development/environment.md#screenshots).

Prototype captures belong in `docs/screenshots/prototypes/` and must not replace the production files above. Historical study captures belong in `docs/screenshots/prototypes/studies/`.

## Documentation maintenance

Documentation is part of implementation work.

For every milestone, feature addition, architectural change or user-visible behaviour change:

1. Review the root README for accuracy.
2. Update the README where functionality, capabilities, architecture, status or usage has changed.
3. Update relevant technical documentation.
4. Update applicable specifications and milestone records.
5. Review configuration examples and development commands.
6. Review public screenshots for accuracy.
7. Refresh affected public screenshots when the interface changes materially and suitable verified captures are available.
8. Check internal links and referenced files.
9. Preserve historical research and decision records.
10. Report documentation changes in the final implementation report.

Keep public documentation aligned with verified implementation. Do not describe planned or incomplete functionality as finished. Do not require meaningless README edits for internal changes that have no effect on its accuracy.

### Screenshot maintenance

Maintain a clear distinction between curated public screenshots, technical documentation screenshots, temporary regression captures, and generated benchmark and showcase artefacts.

Curated public screenshots belong in `docs/screenshots/` and should be version controlled. Temporary and bulk-generated regression artefacts should remain outside tracked source files.

When updating public screenshots:

- Use genuine Black Swan desktop captures.
- Inspect them for visual quality.
- Check them for private information.
- Preserve meaningful configuration metadata.
- Optimise file sizes appropriately.
- Update captions and references.
- Remove or replace obsolete public assets carefully.
- Avoid unnecessary repository growth.

Do not use AI-generated screenshots or fabricated desktop functionality.

### Completion reporting

Future implementation reports should include README changes, technical documentation changes, specification changes, screenshot changes, and any documentation or screenshot updates deferred and why.

These requirements do not authorise automatic commits or pushes.
