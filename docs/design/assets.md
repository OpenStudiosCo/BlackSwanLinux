# Assets and licensing

The repository software licence is GPL-3.0. That licence does not automatically cover separately sourced artwork, photography or fonts.

## Policy

Preferred sources:

- Original human-created artwork produced by Open Studios.
- Photography owned or supplied by the project.
- Existing open-source icon libraries with suitable licences.
- Appropriately licensed third-party assets with documented provenance.

Do not introduce AI-generated imagery, logos, illustrations, wallpapers or decorative artwork.

Do not create improvised replacement graphics when suitable licensed assets exist.

Functional interface geometry, layout, borders, controls and data visualisation remain legitimate implementation work.

Uncertain provenance or redistribution rights must be flagged for review. An unverified asset must not be represented as cleared.

## Temporary launcher artwork

The swan graphic used for the Services launcher in Cygnet v0.2 is a temporary placeholder asset. It is the Cygnet v0.1 drawing, recoloured for Dark and Light.

It is not the approved Black Swan logo. It is not the final launcher artwork. It must not establish the final brand identity.

The final graphic will be designed and produced by hand by Open Studios.

The placement, interaction, dimensions and visual treatment of the launcher can be evaluated independently of this temporary artwork.

Do not design a replacement logo in this milestone. Do not generate a replacement graphic. Do not trace, reinterpret or elaborate upon the placeholder. Do not promote it into distribution branding, application icons, boot screens, login screens or marketing assets.

The placeholder may remain visible in prototype screenshots, provided its status is clear.

Cygnet v0.1 contains the same temporary swan drawing and remains unchanged. Cygnet Studies contains a different temporary swan drawing and remains a historical record.

## Register

| Asset | Purpose | Origin and author | Source | Licence | Attribution | Modification | Status | Production redistribution | Outstanding verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Temporary swan mark | Services launcher and Services window brand | Drawing from Cygnet v0.1; author not recorded in the file | Inline SVG reused by the v0.2 build | Unstated; not covered merely by GPL-3.0 | Unknown | Recoloured for Dark and Light | Temporary placeholder | No | Keep out of branding until Open Studios supplies the hand-produced mark |
| Lucide sidebar icons | Nine Services section symbols | Lucide Contributors; portions from Cole Bemis / Feather | `src/shell/icons/`, copied from lucide-static 0.468.0 | ISC, with Feather MIT notice | Keep Lucide-LICENSE.txt and Feather-LICENSE.txt | Unmodified files | Production Services navigation | Yes, with notices | Preserve the notices |
| Cygnet v0.1 interface glyphs | Window, tray and application symbols | Inline path data in v0.1 | `Cygnet v0.1.html` | Unstated beyond prototype presence | Unknown | Unchanged in v0.2 | Inherited prototype glyphs | Unverified | Confirm provenance before production reuse |
| DM Sans | Everyday interface type | The DM Sans Project Authors | `src/platform/fonts/DMSans.ttf`, extracted from the v0.1 embed | SIL OFL 1.1 | Keep `DMSans-OFL.txt` | Bundled Regular | Production default interface face | Yes, with OFL terms | SHA-256 `20ccb90498d8ca511bb0be31a74eccd5f29fbe1161852ef72781b703929e98ec` |
| Bodoni Moda | Display headings | The Bodoni Moda Project Authors | `src/platform/fonts/BodoniModa-Italic.ttf`, extracted from the v0.1 embed | SIL OFL 1.1 | Keep `BodoniModa-OFL.txt` | Bundled Italic | Production Services headings while DM Sans is the interface font | Yes, with OFL terms | SHA-256 `2593329ba8033b1ec0ec49e6135c0d1b478f6e97e4af6e6efe8cc5341eb312a0` |
| DM Mono | Labels, clock, metrics | The DM Mono Project Authors | `src/platform/fonts/DMMono-Regular.ttf`, from the v0.2 source | SIL OFL 1.1 | Keep `DMMono-OFL.txt` | Bundled Regular | Production clock and technical readings | Yes, with OFL terms | SHA-256 `f98ada968dc3b6b2c08d3f5caaf266977df0bfe0929372b93df5a06cf2ace450` |
| Perth photographs | Dark and Light wallpapers | Scaled copies of project wallpapers; photographer not fully recorded | `wallpapers/DSC_0080.JPG`, `wallpapers/DSC_0054.JPG`; build inputs in `cygnet-v0.2/` | Unstated beyond repository presence. Source notes that no separate stock licence is asserted | Unknown | 1920×1277 JPEG copies for the HTML prototype | Project photography, provenance incomplete | Flag for review | Record photographer, ownership and redistribution terms |
| Cygnet photograph | Original comparison wallpaper | William Croucher on Unsplash | Embedded in v0.1 | Unsplash License, as cited in v0.1 | Keep the existing credit | Unchanged | Historical and Original comparison asset | Follow Unsplash terms | Preserve the v0.1 notice |
| Cygnet Studies fonts and drawings | Historical study faces and decorative SVG | Embedded in the studies file | `Cygnet-Studies.html` | OFL notices in that file; drawings unstated | Keep the studies notices | Historical | Not the selected design | Studies only | Do not treat study faces as the production default |
| GPL-3.0 text | Project licence notice in the built HTML | Free Software Foundation | Repository `LICENSE` | GPL-3.0 | Keep the licence text | Embedded | Project software licence | Yes | Does not cover fonts, photographs or the swan |

Font, Lucide and Feather notices are embedded at the end of `Cygnet-v0.2.html` and kept as files in `prototypes/desktop/cygnet-v0.2/`. They must be preserved.

## Notes

The nine sidebar SVG files match lucide-static 0.468.0 byte for byte. Each file carries the lucide-static ISC licence header.

The Perth build inputs are 1920×1277 scaled copies of the repository photographs. Matching a repository file does not by itself prove copyright ownership. Photographer and redistribution terms remain unresolved.

The selected prototype does not introduce new artwork. The ZIP archive supplied with Study 04 is not stored in the repository.

No AI-generated wallpaper or logo was added for this documentation milestone.
