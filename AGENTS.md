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

## Development efficiency

Development time, computational resources, agent tokens and owner attention are finite. Treat their efficient use as an extension of computational economy.

- Test proportionately to the change.
- Prefer focused reproduction over repeated regression.
- Preserve existing test coverage while making expensive execution optional.
- Avoid unnecessary rebuilding and repeated environment setup.
- Avoid indefinite correction and regression loops.
- Maintain concise documentation and reporting.
- Return usable implementations for human evaluation promptly.

Ordinary feature development should finish substantially sooner than the testing safety limit. Do not consume an available hour merely because it exists.

### Testing tiers

Use **Quick** for ordinary development. Target under two minutes where practical. Run relevant unit tests, targeted functional checks, 1920×1080, at most 20 pointer stress interactions, and focused reproduction. Do not run complete historical regression, comprehensive configuration matrices, extensive performance benchmarking or a complete screenshot gallery.

Use **Standard** once the implementation is ready for milestone acceptance. Target under ten minutes where practical. Include relevant unit and integration tests, 100 deterministic pointer interactions where relevant, functional acceptance at 1920×1080, constrained layout at 1280×720, lightweight smoke checks at 1920×1200 and 3840×2160, relevant historical scenarios, screenshots of changed functionality, and targeted performance comparisons where justified. Run Standard once. If a failure occurs, reproduce and correct the affected scenario. Do not automatically repeat every passing test.

Use **Extended** only when the owner explicitly requests it. Extended includes 500 or more pointer stress interactions, complete historical regression, comprehensive matrices, full rendering workloads, extensive performance comparisons, comprehensive screenshot galleries and extended compatibility testing. Extended never follows Quick or Standard automatically. Individual historical tests remain independently invocable.

A documentation-only change ordinarily requires documentation validation. A visual adjustment ordinarily requires focused rendering and geometry checks. A configuration change ordinarily requires relevant configuration and persistence checks.

Select tiers with the suite commands documented in [docs/development/environment.md](docs/development/environment.md). `m3962.py quick`, `standard` and `extended` are the current milestone entry points. `m341.py regression` and `m342.py regression` are Extended.

### One-hour testing limit

No automated testing campaign may run for more than 60 minutes without explicit owner approval. This is a hard maximum, not a recommended duration.

The limit covers unit tests, integration tests, nested desktop tests, regression suites, stress tests, performance benchmarks, configuration matrices, automated visual validation, repeated failure investigation, automatically chained commands and agent-initiated automated testing. It applies to the cumulative duration of the campaign. Starting another command, changing suites, restarting a compositor or launching another subprocess does not reset the budget. Parallel tests share the same wall-clock budget. Do not split a large suite into smaller invocations to bypass the limit.

`tools/isolated.py` and budgeted `tools/sandbox.py` sessions enforce the campaign through [`tools/test_budget.py`](tools/test_budget.py). Exit status 75 means the budget is exhausted.

At 45 minutes the runner warns, reports completed checks and remaining work, estimates remaining duration where practical, and the agent must notify the owner. At 55 minutes, stop scheduling additional expensive scenarios, preserve evidence and finish bounded in-flight work. At 60 minutes, stop automated testing, terminate remaining test-owned workloads, preserve completed results, record incomplete tests separately, return control to the owner and request explicit approval before continuing.

Do not assume permission because the owner is unavailable. Do not automatically resume after a cooldown. Do not create a new campaign to bypass the limit. Each approved continuation receives a further bounded 60-minute budget unless the owner specifies otherwise:

```sh
python3 tools/test_budget.py status
python3 tools/test_budget.py continue --approve
python3 tools/test_budget.py end --approve
```

Human-operated interactive review desktops, ordinary source editing, documentation editing, source investigation and waiting for owner instructions are outside automated testing time. A review desktop is not exempt while automated tests or benchmarks are actively running against it. Do not terminate an unrelated interactive desktop or user application when enforcing the limit.

### Failure reproduction and retries

A failure at interaction 444 should not automatically require repeating the preceding 443 interactions. Preserve seed, interaction index, intended and actual targets, window inventory, stack membership, taskbar configuration, pointer coordinates, animation and visibility state, relevant preceding interactions and timing where practical. Replay with `--replay-index` or `m3962.py probe-miss`. Where a failure depends on accumulated state, document that dependency and use the bounded reproduction window.

Before repeating an expensive test, identify what changed, which failure is being investigated, why the proposed test is necessary, and whether a smaller reproduction is available.

- Do not repeat a passing suite without a relevant reason.
- Do not rerun an unchanged failing suite merely to obtain a clean result.
- Do not silently retry failed interactions.
- Do not repeat comprehensive acceptance for isolated cosmetic corrections.
- Do not start another expensive suite while an equivalent suite is running.
- Do not enter indefinite correction loops.

After two unsuccessful focused correction attempts for the same defect, preserve diagnostics, summarise the remaining problem, explain the attempted corrections, continue independent work where possible, and request owner direction before further expensive investigation. Unresolved failures remain visible. Do not discard failed results or weaken assertions to obtain a passing result.

### Agent token economy

- Inspect Git status and relevant diffs before investigating.
- Read applicable project instructions once per working context.
- Avoid repeatedly reading unchanged documentation.
- Inspect relevant functions and sections instead of repeatedly printing complete source files.
- Avoid repeatedly reviewing unchanged screenshots.
- Keep detailed test logs on disk.
- Summarise successful output.
- Quote only relevant failure diagnostics.
- Avoid regenerating unchanged evidence.
- Avoid verbose progress reports that repeat existing findings.
- Avoid unnecessary architectural assessments during feature implementation.
- Avoid speculative scope expansion.
- Prefer completing the requested functionality over inventing additional milestones.

Keep completion reports concise and actionable. Detailed engineering evidence belongs in the appropriate repository documentation and results directories.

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
