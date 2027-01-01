# Design methodology

“Minimalism and elegance on the surface. Depth and sophistication beneath it.”

“Serenity at rest. Sophistication on demand.”

The black swan is a conceptual reference. Apparently effortless movement above the water conceals considerable activity beneath the surface. The desktop should work the same way.

This page is a design case study. It records principles, influences, the historical visual exploration and the selected synthesis that became Cygnet v0.2. It does not implement production appearance. Related behavioural principles remain in [philosophy.md](../philosophy.md).

## Principles

### A tranquil desktop when idle

At rest the screen should be quiet: wallpaper, a restrained taskbar and little chrome. The selected synthesis keeps photography and live windows in the foreground and leaves unused desktop as interval. Production later added Full Width and Floating Islands arrangements without changing that visual aim.

### A clear working environment

When work begins, windows, the taskbar and Services should be immediately understandable. Experienced users should not have to decode decoration in order to find a window, a program or a measurement.

### Sophisticated functionality on request

Depth belongs behind a request. Hover or keyboard focus reveals preview controls. Services opens launching, inspection and settings. Quick settings and window menus appear when asked for.

### Progressive disclosure

The idle desktop stays simple. Selecting, hovering, expanding and inspecting reveal more. This continues the existing [progressive disclosure](../philosophy.md#progressive-disclosure) principle.

### Direct access to information and control

Once requested, information should be close at hand. Live previews, Services lists and measurements should not hide behind ornamental navigation.

### Respect for experienced users

The intended audience already knows computers. Shortcuts, dense lists, inspectable state and readable configuration are part of the product, not optional extras.

### Visual identity without unnecessary decoration

Identity comes from proportion, type, colour, photography and a few distinctive marks. Ornament that does not organise or identify can be omitted.

### Performance and responsiveness as elegance

A beautiful desktop that stutters is not elegant. Perceived quality includes immediate input, economical previews and behaviour that remains usable on the Dell 1280×720 target.

## Application to the desktop

| Area | At rest | On demand |
| --- | --- | --- |
| Live taskbar | A low band of miniatures | Focus, overflow, presentation choices |
| Application previews | Readable window content | Close, menu and related controls |
| Services | A calm manager when opened | Programs, measurements, settings, later inspection |
| Desktop background | Photography or a solid colour | Wallpaper choice and appearance settings |
| Window management | Overlapping windows and a clear active state | Move, resize, minimise, restore, close |
| Future inspection | Hidden | Process, configuration and capability detail |

## Historical visual exploration

The three named studies Still Water, Metropolis and Afterglow were an exploration of visual direction. They are preserved in [Cygnet Studies](../../prototypes/desktop/Cygnet-Studies.html). Earlier standalone study files were not present in the repository, so this account uses the inspected studies source, its in-file study notes and genuine captures of that file.

Those studies tested different weights of light, geometry, type and atmosphere on the same desktop. The choice among them is resolved. They remain useful as a record of what was tried and why the later synthesis did not adopt any one study unchanged.

### Still Water

Still Water was the opening light study. Warm paper, marine ink and a terracotta sun sat on a quiet river photograph. Services navigation dropped to a low pill bar so the page stayed clear. Overlapping curves in the Overview hero were described in the prototype as tracing a wake. The study explored light, paper-like surfaces and restraint.

### Metropolis

Metropolis was a dark study. Square corners, a brass line, centred uppercase titles and a skyline engraving gave the window a formal rhythm. Double rules and a stepped index made hierarchy explicit. The study explored precision, silhouette and civic geometry.

### Afterglow

Afterglow was a second dark study. Side navigation stayed in place like a bank of instruments. Cyan marked interaction and rose marked activity. The Overview hero used a sunset grid described as borrowing colour from Perth after dark. The study explored atmosphere, luminous accents and technological colour.

## Study 04 and Cygnet v0.2

Cygnet v0.2 is Study 04, the selected visual synthesis. It keeps the Cygnet v0.1 interaction model and applies a single visual language with Dark, Light and Original comparison controls.

The selected design incorporates:

- Nordic restraint and natural photography.
- Bauhaus functional geometry.
- Swiss typographic hierarchy.
- Art Deco elegance and distinctive geometry.
- Restrained synthwave-inspired colour and atmosphere.
- The original Cygnet interaction philosophy.

The synthesis leaves landscape and live windows in the foreground. Taskbar and window frames share a raised right-corner silhouette. Red marks focus and selection. The active Services section also carries a vertical rule. Bodoni Moda changes pace at section headings. DM Sans carries everyday text. DM Mono aligns readings and time. The sidebar keeps text beside each Lucide icon.

Dark opens on Perth at dusk. Light opens on the river-sky photograph. Original restores the Cygnet v0.1 appearance for comparison. The comparison strip sits outside the desktop.

This is why the direction was selected: the earlier studies each isolated a useful quality, while Study 04 keeps Cygnet’s functional model, photography and restraint, and uses geometry, type hierarchy and a restrained red accent to make the desktop recognisable without turning the idle screen into a poster.

## Influences

These influences are used as sources of principle. Black Swan should develop its own visual language rather than reproduce historical styles.

### Northern European and Scandinavian design

The Victoria and Albert Museum describes Alvar and Aino Aalto’s work as remaining rationally modern while using human emotion, natural form, wood and comfort, rather than treating modernism as strict geometry alone ([V&A](https://www.vam.ac.uk/articles/modernism-and-the-natural-world-the-designs-of-alvar-aalto-andaino-aalto)). MoMA’s Aalto catalogues likewise place his furniture with functional construction, suitability to use and a sense of style, including the wish for “simple, good, undecorated things” in harmony with the human being.

Designmuseum Danmark presents Danish Modern as a methodical rejection of crowded decoration, with designers such as Arne Jacobsen among the figures who shaped that tradition ([Danish Modern](https://designmuseum.dk/en/exhibition/danish-modern/)). German industrial design is a related but distinct strand. Dieter Rams’s ten principles, published by Vitsœ and the Rams Foundation, emphasise usefulness, understandability, restraint, honesty and “as little design as possible” ([Vitsœ](https://www.vitsoe.com/us/about/good-design)).

**Learn:** human-centred functionalism, warmth, natural materials as a source of colour and calm, and the idea that utility and beauty can coincide.

**Desktop translation:** quiet idle surfaces, readable type, comfortable contrast, photography of real places, and controls that feel usable for long sessions.

**Do not reproduce literally:** furniture silhouettes, birch-and-wool pastiche, or a generic “Scandi beige” theme. Rams’s industrial product language is not a Scandinavian folk style and should not be flattened into one.

### Bauhaus and modernist design

MoMA’s Bayer poster notes describe the “new typography” as sans-serif type, an underlying grid, asymmetrical composition and clarity over decorative lettering ([MoMA](https://www.moma.org/collection/works/5101)). The Bauhaus Dessau building was conceived as functional parts in steel, concrete and glass, with colour used as a material that orients and structures space ([Stiftung Bauhaus Dessau](https://bauhaus-dessau.de/en/venues/bauhaus-building/)).

**Learn:** functional geometry, proportion, visual hierarchy, integration of craft and technology, and typography as organisation.

**Desktop translation:** aligned taskbar cells, consistent window chrome, type roles that separate titles, body and measurements, and reduction of unused ornament.

**Do not reproduce literally:** primary-colour Bauhaus branding, universal lowercase experiments, or workshop motifs as interface decoration.

### Swiss and International Typographic Style

The Swiss National Library describes the International Typographic Style through precision, grids, sans-serif type, simple typography, rational composition and restrained colour ([Swiss National Library](https://www.nb.admin.ch/en/the-international-style-1950-1970)). Josef Müller-Brockmann’s grid writing treats the grid as a means of compact, intelligible information.

**Learn:** grids, alignment, information hierarchy, legibility and consistent spatial relationships, including the presentation of dense information.

**Desktop translation:** Services lists, measurements in a monospaced face, stable navigation, and previews that keep a regular rhythm.

**Do not reproduce literally:** Helvetica-only dogma, poster layouts used as window chrome, or a refusal of photography and warmth.

### Art Deco and Streamline Moderne

Carnegie Magazine describes Art Deco as a modern decorative language of geometry, stylisation and technological optimism associated with the 1925 Paris exposition, later simplified into Streamline Moderne’s curves, smooth surfaces and machine-age materials ([Carnegie Museums](https://carnegiemuseums.org/magazine-archive/1998/novdec/feat5d.htm)). SFO Museum records Streamline Moderne as an aesthetic of speed, rounded form and a better tomorrow through technology ([SFO Museum](https://www.sfomuseum.org/exhibitions/streamlines-air-age-aesthetics-industrial-design)).

**Learn:** precision, distinctive silhouettes, controlled geometric ornament, elegance through proportion and material contrast.

**Desktop translation:** the shared raised-right-corner silhouette of the taskbar, launcher and windows, and a controlled accent rather than applied luxury.

**Do not reproduce literally:** sunbursts, chevrons, chrome speed stripes or movie-palace ornament.

### Synthwave and retrofuturism

Afterglow used atmospheric colour, luminous accents and a night-city photograph. MoMA’s “Bold Is Better” exhibition frames 1980s and 1990s design as a period of technological and cultural transformation in which designers quoted and remixed history ([MoMA](https://press.moma.org/exhibition/bold-is-better-80s-and-90s-design/)). That institutional record is about the broader decades, not a museum definition of synthwave. Synthwave itself is treated here as a contemporary retrofuturist language of neon contrast and technological excitement.

**Learn:** atmosphere, luminous accents used sparingly, expressive contrast and a sense of possibility in computing.

**Desktop translation:** the selected Dark appearance can carry a restrained red focus and activity colour over Perth photography without turning the idle desktop into a poster.

**Do not reproduce literally:** perspective grids as wallpaper defaults, chrome typography, or neon as the whole identity. Afterglow remains a historical study.

### Japanese concepts of space and restraint

Japanese design is considered here for negative space, restraint and the relationship between elements. The V&A’s Japanese collections show a long tradition of craft, empty interval and carefully judged relation among objects, even where a single named concept page is not available. These ideas support leaving the wallpaper visible and keeping chrome low.

**Learn:** ma as meaningful interval, restraint, and objects understood through neighbouring space.

**Desktop translation:** unused desktop is not wasted space; the taskbar and windows should sit in a calm field.

**Do not reproduce literally:** borrowed cultural motifs, calligraphy, or a costume of Japanese graphic tropes.

### Distinctive workstation desktops

The Computer History Museum describes NeXTSTEP as a graphical Unix environment whose AppKit and Interface Builder made interface construction a first-class activity ([CHM](https://computerhistory.org/blog/the-deep-history-of-your-apps-steve-jobs-nextstep-and-early-object-oriented-programming/)). Be’s own documentation describes Tracker and the Deskbar as the everyday workspace ([BeOS basics](https://asleson.org/public/mirrors/www-classic.be.com/documentation/user_docs/01_beos_basics.html)). IRIX Indigo Magic and Enlightenment are part of the project’s existing research context: distinctive workstation or Linux desktops that treated appearance and interaction as a coherent environment. Enlightenment’s history is recorded in this repository’s [Enlightenment study](../architecture/enlightenment.md).

**Learn:** a desktop can have a recognisable identity while remaining a tool; workstations often exposed more of the machine than consumer shells did.

**Desktop translation:** Services, live previews and later inspection can make the system visible without abandoning calm.

**Do not reproduce literally:** NeXT dock chrome, Be yellow tabs, IRIX toolchests or Enlightenment themes.

## Coherence

The influences overlap where they favour function, hierarchy and restraint, and they diverge where Deco, synthwave or workstation spectacle invite more expression. Black Swan should keep the idle desktop closer to Scandinavian calm, Swiss order and Japanese interval, and keep expressive colour, silhouette and atmosphere for identity and on-demand surfaces. The selected synthesis is recognisable as Black Swan, rather than as a collage of historical styles or as any one of the earlier studies.
