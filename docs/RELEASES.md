# Package and release plan

Three crates are on crates.io: `tilewright-ui`, `tilewright-app` and
`tilewright-ui-render`, first published at `0.1.0` on 2026-11-23 (UTC) under the
owner's approval of 2026-11-17. They set `publish = ["crates-io"]`, and every
other package `publish = false`. Releases and publication run as
[RELEASING.md](RELEASING.md) describes; the owner's one-time first-publication
steps are in [CRATE-FIRST-PUBLICATION.md](CRATE-FIRST-PUBLICATION.md). From
0.1.1 on, a new crate version reaches crates.io through trusted publishing
alone, with no stored token. The renderer crates are pinned at exactly `0.26.1`
through a committed registry-only `Cargo.lock`.

## What is published

| Package | Direct shared-library dependencies | crates.io |
| --- | --- | --- |
| `tilewright-ui` | Unicode segmentation | Published, `0.1.0` to `0.1.4`, `0.2.0`, `0.3.0` and `0.4.0`; `0.5.0` with the release that owns it |
| `tilewright-app` | `tilewright-ui` | Published, `0.1.0` to `0.1.4`, `0.2.0`, `0.3.0` and `0.4.0`; `0.5.0` with the release that owns it |
| `tilewright-ui-render` | `tilewright-ui`, released renderer `0.26.1` APIs | Published, `0.1.0` to `0.1.4`, `0.2.0`, `0.3.0` and `0.4.0`; `0.5.0` with the release that owns it |
| `tilewright-ui-ffi` | `tilewright-ui`, `tilewright-app`; optional UI renderer | Not published; the C library and header are a separate track |

The native demo (`tilewright-ui-native-demo`) and the browser adapter
(`tilewright-ui-web`) are workspace examples and are not published either.

The three published crates share one version, the workspace version. While
they are at 0.x, a breaking change to a public API, or a move to the renderer's
next minor version, takes the next minor version; anything else takes the next
patch version. They are published in dependency order: `tilewright-ui`, then
`tilewright-app` and `tilewright-ui-render`.

Publishing follows the model of `tilewright-world`. The owner published the
first version of each new crate name herself, from a browser, with a
short-lived token used once by the publish workflow
([CRATE-FIRST-PUBLICATION.md](CRATE-FIRST-PUBLICATION.md)), then added a
trusted publisher for each crate; after that, releases publish through trusted
publishing only, with no stored token. CI packages the three crates with
Cargo's verification build on every pull request and tests them on Linux and
Windows.

## Crate versions

What each crate version changes for a host, newest first. Every entry keeps
the C ABI and header as they were. `0.1.0` to `0.1.3` pin the renderer at
`0.7.2`, `0.1.4` at `0.7.3`, `0.2.0` at `0.8.0`, `0.3.0` at `0.9.0`,
`0.4.0` at `0.10.0`, and `0.5.0` at `0.26.1`. Source release
tags (`vX.Y.Z`) and crate versions are numbered separately; each release's
notes say which crate version it owns: `v0.1.0` owns crate 0.1.0 and
`v0.2.0` owns crate 0.1.1, `v0.3.0` owns crate 0.1.2, `v0.4.0` owns crate
0.1.3, `v0.5.0` owns crate 0.1.4, `v0.11.0` owns crate 0.2.0, `v0.15.0` owns
crate 0.3.0 and `v0.16.0` owns crate 0.4.0; crate 0.5.0 is owned by the source
release cut by merging the change that introduced it.

### 0.5.0

A minor release, because `tilewright-ui-render` moves to a later renderer minor
version: the renderer types it re-exports or accepts (`TextSystem`, `FontPack`,
`UnicodeLayout`, `UiLimits`, `SceneBundle` and the others) are now the `0.26.1`
types, which Rust treats as different from the `0.10.0` ones. A host on 0.4.0
moves to `=0.5.0` (all three crates together); a host that also pins renderer
crates itself moves those pins to `=0.26.1` with it. No function of the three
crates changes its signature.

- **Renderer `0.26.1`** (`tilewright-ui-render`). The renderer crates move from
  `=0.10.0` to `=0.26.1`, and the scene contract from version 3 to version 10,
  which adds light, spots, bloom, water, grading, quads that show through what
  covers them, and a vignette. All of them are off unless a host asks for them,
  and the frames this crate compiles use none. See
  [renderer dependency provenance](#renderer-dependency-provenance).
- **Composing over a lit world** (`tilewright-ui-render`).
  `CompiledFrame::compose` and `compose_with_limits` keep the world's light
  field, bloom, grade and vignette, which `SceneBundle` now carries beside its
  quads. Without the field a lit quad would be refused, and the others would be
  lost. The interface draws over them unchanged. A world without them composes
  as before.
- **For a host's own code**, the renderer's breaks are: `Quad` literals need
  `shade: [1.0; 4]`, `light: None`, `spot: false`, `water: None` and
  `reveal: Reveal::None`; `WorldObject` and `WorldView` literals need their new
  fields (`WorldObject::new` fills in the former); `SceneBundle::from_quads`
  refuses lit quads with `Error::InvalidValue`, and a host that rebuilds a scene
  from another one's quads with it silently loses the bloom, grade and vignette,
  so it uses `from_lit_quads`, `with_bloom`, `with_grade` and `with_vignette`;
  and in `tilewright-render-resources`, `for_each_quad_pixel` and
  `shade_quad_rgba8` changed signature, while `sample_frame_rgba8` and
  `sample_quad_rgba8` take `&impl Texels`, so an `Arc<Rgba8Image>` needs an
  explicit dereference.
- `tilewright-ui` and `tilewright-app` change only their version.

### 0.4.0

A minor release, because `tilewright-ui-render` moves to the renderer's next
minor version: the renderer types it re-exports or accepts (`TextSystem`,
`FontPack`, `UnicodeLayout`, `UiLimits` and the others) are now the `0.10.0`
types, which Rust treats as different from the `0.9.0` ones. No code in the
three crates changes (only versions, documentation and a doc comment). A host
on 0.3.0 moves to `=0.4.0` (all three crates together); a host that also pins
renderer crates itself moves those pins to `=0.10.0` with it.

- **Renderer `0.10.0`** (`tilewright-ui-render`). The renderer crates move
  from `=0.9.0` to `=0.10.0`. Its break is in `tilewright-render-world`:
  `Animation` now holds `frames: Vec<AnimationFrame>` (a texture, an optional
  sheet rectangle and a duration each), a `mode` (`Loop`, `PingPong` or
  `Once`) and `phase_millis`, and `frame_millis` is gone; it adds frame
  queries, `Animation::validate` and `AnimationError`, and `compile` now refuses
  an animation whose frame durations sum past 2³²−1 ms or that mixes a 0 ms
  frame with timed ones. No crate here builds or
  reads an `Animation`, and UI scenes and every other public API are
  unchanged. See [renderer dependency provenance](#renderer-dependency-provenance).
- `tilewright-ui` and `tilewright-app` change only their version.

### 0.3.0

A minor release, because `tilewright-ui-render` moves to the renderer's next
minor version: the renderer types it re-exports or accepts (`TextSystem`,
`FontPack`, `UnicodeLayout`, `UiLimits` and the others) are now the `0.9.0`
types, which Rust treats as different from the `0.8.0` ones. No code in the
three crates changes (only versions, documentation and a doc comment). A host
on 0.2.0 moves to `=0.3.0` (all three crates together); a host that also pins
renderer crates itself moves those pins to `=0.9.0` with it.

- **Renderer `0.9.0`** (`tilewright-ui-render`). The renderer crates move from
  `=0.8.0` to `=0.9.0`. Its one behaviour change is in
  `tilewright-render-world`: isometric views draw flat ground before the
  standing art behind it. No crate here draws an isometric world, and
  top-down ordering, UI scenes and every other public API are unchanged. See
  [renderer dependency provenance](#renderer-dependency-provenance).
- `tilewright-ui` and `tilewright-app` change only their version.

### 0.2.0

A minor release, because `tilewright-ui-render` moves to the renderer's next
minor version: the renderer types it re-exports or accepts (`TextSystem`,
`FontPack`, `UnicodeLayout`, `UiLimits` and the others) are now the `0.8.0`
types, which Rust treats as different from the `0.7.3` ones. No code in the
three crates changes (only versions, documentation and a doc comment), and no
renderer source changes. A host on
0.1.4 moves to `=0.2.0` (all three crates together); a host that also pins
renderer crates itself moves those pins to `=0.8.0` with it.

- **Renderer `0.8.0`** (`tilewright-ui-render`). The renderer crates move from
  `=0.7.3` to `=0.8.0`, which changes no renderer crate source.
  `tilewright-render-sdl3`, which no package here uses, moves to
  `sdl3 ^0.23.0`, and the renderer took a minor version because its
  `present_existing` exposes `sdl3::video::Window`. See
  [renderer dependency provenance](#renderer-dependency-provenance).
- `tilewright-ui` and `tilewright-app` change only their version.

### 0.1.4

A patch release: nothing is removed or changed in meaning, so a host on 0.1.3
can move to `=0.1.4` (all three crates together) without code changes. A host
that also pins renderer crates itself moves those pins to `=0.7.3` with it.

- **Renderer `0.7.3`** (`tilewright-ui-render`). The renderer crates move from
  `=0.7.2` to `=0.7.3`. In `tilewright-render-ui` that moves text layout from
  Parley `0.12` to `0.13`, and the layout now sets the paragraph alignment
  before breaking lines. Parley `0.13` holds the ICU crates at `2.3.0`, so the
  renderer's grapheme, line-break and property data move back from Unicode 18
  (CLDR 49) to Unicode 17 (CLDR 48.2.1): characters new in Unicode 18 segment as
  unassigned. That matches the Unicode 17 tables `tilewright-ui` already uses
  through `unicode-segmentation`. No public API changes. See
  [renderer dependency provenance](#renderer-dependency-provenance).
- `tilewright-ui` and `tilewright-app` change only their version.

### 0.1.3

A patch release: nothing is removed or changed in meaning, so a host on 0.1.2
can move to `=0.1.3` (all three crates together) without code changes. Only
`TextGeometry::step_caret` (and the C `twui_move_visual`) changes, and only
next to a stored-break marker's guard in mixed-direction text.

- **Caret steps beside a marker's guard go the pressed way**
  (`tilewright-ui-render`). A guard gives one committed position two display
  positions, and the layout can stop at the inner one, beside the glyph.
  That position maps to the committed position at the marker unit's edge,
  and in a right-to-left paragraph the edge can be drawn far from the inner
  position. In `RLM กำ b U+0600 U+2028 U+0300 가`, End then Left visited
  12, 10, 9, 12, 10, ... for ever: Left from 9 put the caret at the right
  end. A layout stop inside a marker unit, beside its guard, is now not a
  stop when its committed position is drawn at another place and no further
  than where the press began in the pressed direction; the step goes on
  (Left from 9 now reaches 20, then 17, the left end). A press changes only
  where 0.1.2 moved the caret against the press or left it where it was
  drawn. On every value of up to five
  pieces from the step tests' alphabet, and on generated mixed-direction
  values with combining marks, stored breaks, emoji and direction controls,
  no press that moved the caret the pressed way in 0.1.2 changes, Home and
  End do not change, and no walk of repeated Left or Right presses cycles (on
  the four-piece enumeration at 18 and 20 px, 104 cycled in 0.1.2).
- `tilewright-ui` and `tilewright-app` change only their version.

### 0.1.2

A patch release: nothing is removed or changed in meaning, so a host on 0.1.1
can move to `=0.1.2` (all three crates together) without code changes, and
with default options every layout, frame and render is the same as with
0.1.1.

- **A styled single field** (`tilewright-ui`, `tilewright-ui-render`).
  `LayoutOptions::field_style` takes a `FieldStyle`: the composer's text size,
  the box's height and inset, the text's left and top padding and a right
  margin for the scrolled caret, and the colours of the text, the box (or no
  box), the selection, the caret and the preedit underline. A host can lay
  the field out to match its own rows, for example an 18 px field in a flat
  30 px row on its own background. The layout keeps the style
  (`Layout::field_style`) and the compiler shapes, hit-tests and draws the
  text with it, so caret steps, clicks and the IME area follow the chosen
  size. Only `SingleField` takes a non-default style; nonsensical values are
  refused with `InvalidInput`. See `docs/CONTRACT.md`, Embedded panels.
- **A raster-sample count** (`tilewright-ui-render`).
  `CompiledFrame::raster_sample_count` gives the samples a frame adds to a
  composed scene, counted as `SceneLimits::maximum_raster_samples` counts
  them, so a host can reserve samples before composing as it reserves
  `quad_count` quads.
- `tilewright-app` changes only its version.

### 0.1.1

A patch release: nothing is removed or changed in meaning, so a host on 0.1.0
can move to `=0.1.1` (all three crates together) without code changes.

- **Caret steps no longer stall at rounding-equal stops**
  (`tilewright-ui-render`). The renderer's layout can give one position two
  caret stops whose x differ only by floating-point rounding (97.700005 and
  97.7). `TextGeometry::step_caret` took the step between them, a change of
  affinity alone, as a direction-boundary stop, so an arrow press did nothing:
  next to a stored-break marker at 20 px (`Trail⏎mar⏎ker¶`, Left from End
  visited 9 twice) and in plain right-to-left text (`אבג`, 2, 4, 4, 6). A step
  that changes only the affinity is now a stop only when the caret is drawn
  more than 1/64 logical pixel away on either axis; otherwise it steps on.
  Genuine direction-boundary stops, which lie a glyph advance apart, are kept.
  Hosts that call `step_caret` (and the C `twui_move_visual`) get this with
  no change.
- **Scene limits for hosts** (`tilewright-ui-render`).
  `CompiledFrame::quad_count` gives the number of quads a frame adds to a
  composed scene, and `CompiledFrame::compose_with_limits` composes under the
  host's `SceneLimits` instead of the defaults. `compose` is unchanged.
- **Reads without a snapshot** (`tilewright-ui`). `Ui::composer_text`
  (borrowed committed text), `Ui::composer_revision`, `Ui::composer_selection`
  and `Ui::is_composing` read the current composer state without cloning a
  `UiSnapshot`.
- **A single field without its Apply control** (`tilewright-ui`).
  `layout_in_with` takes `LayoutOptions`; with `submit_control = false` an
  embedded panel lays out the composer across the whole inner width with no
  submit paint or hit region, for a host that draws its own control and sends
  `Input::Activate(SUBMIT)`. `layout_in` is `layout_in_with` with the
  defaults and lays out the control as before.
- `tilewright-app` changes only its version.

### 0.1.0

The first publication.

## Renderer dependency provenance

Renderer `0.26.1` was published from immutable source release `v1.60.0`
(release ID `496558713`), revision
`fa463f4bcaef70bc97a1e5920ba03bcbc6c85c6e`. Its `crate-release.json` SHA-256 is
`6ab1905f3e151a2c258f3deea64a5f9df8d49cea0c44a9c2da7a77094ed78994`.
All eight released crate archive digests match the release manifest, its `SHA256SUMS`
and the crates.io sparse-index checksums. Every intra-family dependency requires
`=0.26.1`.

The lock contains seven family packages, all from crates.io at `0.26.1` with the
verified archive checksums. The eighth, `tilewright-render-sdl3`, is pinned in
workspace dependencies but unused by current workspace packages; its index
entry requires `sdl3 ^0.23.0`, matching the native example's direct `=0.23.0`,
and the lock holds a single `sdl3`, `0.23.0`.

`0.26.1` changes no external requirement or feature against `0.10.0`. The source
releases between them are `v1.47.0` to `v1.60.0` (renderer #100 to #130). They
add levels, cutaways, fog, slopes, cliffs, light, sky, contact shadows, bloom,
water, grading, show-through and shapes to `tilewright-render-world`, and what
those draw with to `tilewright-scene`, `tilewright-render-resources`,
`tilewright-render-wgpu` and `tilewright-render-testkit`.
`tilewright-render-ui` only fills in the new `Quad` fields with their neutral
values; `tilewright-render-api` and `tilewright-render-sdl3` do not change.
The renderer reports that the reference corpus cases that existed before each
change keep their digests. Against the previous commit, which is `v0.16.0` and
owns crate 0.4.0, the lockfile delta is the seven family versions and checksums
and the workspace's own package versions.

`0.10.0` changed no external requirement or feature against `0.9.0`. Its
source change is in `tilewright-render-world` (renderer #98): animation frames
from sprite sheets and atlases, per-frame durations and loop modes. That breaks
its public API (`Animation` takes `frames: Vec<AnimationFrame>`, `mode` and
`phase_millis`; `frame_millis` is gone) and adds frame queries, validation and
`AnimationError`. `tilewright-render-testkit` adds a test-only module and
builds its top-down scene's two-frame walker with `Animation::uniform`, which
selects the same frames as before; the renderer's reference corpus output is
byte-identical. No other published crate's source changes (the renderer's
unpublished CLI gains the new view-file forms). No code here names an
`Animation`: `tilewright-ui-render` compiles UI scenes, and the browser
adapter's world backdrop is the testkit's top-down scene. Against the previous
commit and against `v0.15.0`, which owns crate 0.3.0 and is that commit, the
lockfile delta is the seven family versions and checksums and the workspace's
own package versions. No renderer source release came between `v1.45.0` and
`v1.46.0`.

`0.9.0` changed no public API and no external requirement or feature against
`0.8.0`. Its source change is in `tilewright-render-world` (renderer #97):
isometric painter order walks diagonal slots and draws flat ground-anchored art
before the standing art behind it, so isometric frames and their semantic,
depth and coverage planes change wherever standing art meets flat ground on the
next diagonal; top-down order is unchanged. `tilewright-render-testkit` adds a
test-only module. No other crate's source changes. No crate here compiles an
isometric world: `tilewright-ui-render` compiles UI scenes, and the browser
adapter's world backdrop is the testkit's top-down scene. Against the previous
commit the lockfile delta is the seven family versions and checksums and the
workspace's own package versions. Against `v0.11.0`, which owns crate 0.2.0,
the lock packaged with crate 0.3.0 also moves `serde`, `serde_core` and
`serde_derive` from the yanked `1.0.229` to `1.0.230` (#28) and `serde_json`
from `1.0.154` to `1.0.157` (#27). Renderer source releases `v1.40.0` to `v1.44.0` published no new
crate version.

`0.8.0` changed no crate source against `0.7.3`. Between them, renderer crate
versions `0.7.4` (`v1.33.0`) and `0.7.5` (`v1.35.0`) were lockfile-only
releases that this repository did not pin. In `0.8.0` the renderer workspace
moved `sdl3` from `0.22.1` to `0.23.0`, which only `tilewright-render-sdl3`
requires; it is a minor version because that crate's `present_existing` exposes
`sdl3::video::Window`. Every other external requirement and feature equals
`0.7.3`'s, so against the previous commit the lockfile delta is the seven
family versions and checksums and the workspace's own package versions.
Against `v0.5.0`, which owns crate 0.1.4, the lock packaged with crate 0.2.0
also moves `pin-project-lite` from the yanked `0.2.17` to `0.2.19` (#23) and
the native example's `sdl3` from `0.22.1` to `0.23.0` (#24).

`0.7.3` changed no public API. Its one source change was in
`tilewright-render-ui`'s text layout: Parley moved from `=0.12.0` to `=0.13.0`,
and the layout sets the paragraph alignment (start, which right-aligns a
right-to-left paragraph) before breaking lines instead of aligning after
breaking. No other crate's source and no other external requirement changed.
The renderer's own move to wgpu and naga `30.0.2` and pollster `1.0.3` is in its
lockfile only; its crates still require `30.0.1` and `1.0.1`, so this lock keeps
wgpu, naga and pollster as they were. Its lockfile delta was the seven family
versions and checksums; Parley's crates (`parley`, `parley_data`,
`parley_emoji`, `parley_engine`, `fontique`) to `0.13.0` and `harfrust` from
`0.12.0` to `0.15.0`; a second `read-fonts` (`0.46.0`) and `skrifa` (`0.49.0`)
beside the versions `swash` uses; and the ICU crates that Parley's
`icu_segmenter ~2.3.0` requirement holds at `2.3.0` instead of `2.4.0`, as in
the renderer's own lock.

`0.7.2` changed no public API and no rendering. In `tilewright-render-ui`, a
text system now keeps an unchanged atlas's exact identity per atlas ID,
whatever other IDs were compiled in between, for a small fixed number of
recently used IDs; `0.7.1` kept it only when the previous compile used the same
ID. No other crate's source changed. Its external dependency requirements and
features equal `0.7.1`'s, so its lockfile delta was the seven family versions and
checksums alone.

`0.7.1` changed no public API and no rendering. It added tests inside the
crates, bounded the ground-grid tile side in `tilewright-render-testkit` (an
out-of-range side returns `LimitExceeded`) and added comments.

The earlier update from `0.6.2` to `0.7.0` skipped the intermediate `0.6.3`
cohort. `0.6.3` moved `tilewright-render-ui` text layout from cosmic-text to
Parley `0.12` (fontique without system-font discovery, swash rasterization),
which removed cosmic-text, fontdb and ttf-parser from the lock. `0.7.0` moved
`tilewright-render-sdl3` to `sdl3 0.22.1`. From `0.6.3` on, each host-supplied
font's declared family must equal the face's primary family name exactly (its
typographic family name, else its family name); `0.6.2` also accepted any other
family name the face carried. Fonts that loaded under a secondary family name,
or the same font bytes supplied twice under different names, are refused as
invalid fonts. SDL itself stays at `sdl3-sys 0.7.2+SDL-3.4.18`. Future updates
must preserve a verified, compatible renderer cohort and review the full
lockfile delta.

## Package boundaries

Avoid creating separate public chat, focus, theme or platform crates until
independent consumers or release needs justify them. Domain-specific client
executables and adapters stay in their consuming projects. Check the crate
names again just before the first publication; a previous registry 404 is not a
reservation.

## Required evidence before publication

1. The committed lock resolves the published renderer `0.26.1` crates from the
   registry. A task-local renderer patch or generated candidate lock is not
   registry-consumer evidence.
2. Reconcile implemented APIs with the documented contracts; retain independent
   review and the passing required `Source checks` status at the exact release
   revision. Report platform and accessibility limits explicitly.
3. Verify standalone crate contents (`cargo package --list` shows each crate's
   sources, README, `LICENSE` and, where present, `PROVENANCE.md`), licenses,
   provenance, dependency order and checksums. Releases carry no SBOM yet; one would be
   separate future work. Font bytes remain separate licensed data with their
   original notices; no application/game content enters the packages.
4. Cut a source release (`release.yml`). C headers and native library assets are a separate,
   later track. Rust package versions and the C ABI version have distinct
   compatibility contracts. The prototype currently negotiates ABI 2; no stable
   C release has been made.
5. The release policy, producer identity, immutable source assets and
   first-publication flow are this repository's own (`tools/release/`),
   modelled on World's design. Renderer or World publication tooling is bound
   to its own repository and is never invoked for this one.
6. First publication of each new name and the trusted-publisher setup are owner
   operations, done from the first-publication checklist; credentials never
   belong in source or chat.

Future automatic reconciliation must be enabled only for a reviewed set of
releases. Do not import the renderer's historical unpublished cohorts or its
version policy into this repository.

## Consumer adoption

Released Rust consumers pin compatible versions and a verified lockfile. C
consumers consume a checked header/library pair and validate ABI negotiation.
Browser consumers use the maintained JavaScript facade around its matching WASM
artifact, preserving checked string and integer conversion. Local prototype
overrides never become production dependencies.

Archive decisions for superseded application repositories and full Classic
cutover remain separate work. A shared UI release does not imply either has
already happened.
