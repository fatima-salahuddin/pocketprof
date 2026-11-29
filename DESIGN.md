---
name: PocketProf
description: Your course's own assistant. A whiteboard and four inks, each with one job.
colors:
  wall: "#eef1f5"
  board: "#ffffff"
  board-inset: "#f5f7fa"
  ink: "#15181e"
  ink-secondary: "#39424e"
  ink-muted: "#5a6472"
  rule: "#c9d1da"
  rule-soft: "#e1e6ec"
  rule-control: "#7f8a99"
  marker-blue: "#1b4ddb"
  marker-blue-deep: "#153fb8"
  marker-green: "#0b7d47"
  marker-green-wash: "#e3f4ea"
  marker-red: "#cf2b23"
  marker-red-wash: "#fdebe9"
  on-shell-soft: "#d6e0ff"
  mark-box: "#6fe3a6"
typography:
  display:
    fontFamily: "Bricolage Grotesque, Figtree, system-ui, sans-serif"
    fontSize: "clamp(1.75rem, 1.45rem + 1.4vw, 2.25rem)"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Bricolage Grotesque, Figtree, system-ui, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Bricolage Grotesque, Figtree, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.01em"
  class-code:
    fontFamily: "Bricolage Grotesque, Figtree, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Figtree, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  reading:
    fontFamily: "Figtree, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.65
  label:
    fontFamily: "Figtree, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 700
    lineHeight: 1.5
rounded:
  mark: "2px"
  board: "4px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
  page: "32px"
components:
  button-primary:
    backgroundColor: "{colors.marker-blue}"
    textColor: "{colors.board}"
    rounded: "{rounded.mark}"
    padding: "0 16px"
    height: "40px"
  button-primary-hover:
    backgroundColor: "{colors.marker-blue-deep}"
  button-secondary:
    backgroundColor: "{colors.board}"
    textColor: "{colors.ink}"
    rounded: "{rounded.mark}"
    padding: "0 16px"
    height: "40px"
  button-danger:
    textColor: "{colors.marker-red}"
    rounded: "{rounded.mark}"
    padding: "0 16px"
    height: "40px"
  input:
    backgroundColor: "{colors.board}"
    textColor: "{colors.ink}"
    rounded: "{rounded.mark}"
    padding: "8px 12px"
    height: "40px"
  board:
    backgroundColor: "{colors.board}"
    textColor: "{colors.ink}"
    rounded: "{rounded.board}"
    padding: "20px"
  top-bar:
    backgroundColor: "{colors.marker-blue}"
    textColor: "{colors.board}"
    height: "56px"
  source-mark:
    textColor: "{colors.marker-green}"
    rounded: "{rounded.mark}"
    height: "24px"
  source-mark-open:
    backgroundColor: "{colors.marker-green}"
    textColor: "{colors.board}"
  status-tag:
    backgroundColor: "{colors.board}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.mark}"
    padding: "1px 8px"
  segment-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.board}"
---

# Design System: PocketProf

## Overview

**Creative North Star: "Board & Marker"**

PocketProf looks like the class whiteboard after a good lecture: a bright board on a cool wall, a handful of marker inks, and the important results boxed. It is a working tool first. Students, teachers and administrators should find everything where a study tool keeps it; the world shows up only in the type, the palette, the density and one signature move.

Every ink has exactly one job. Ink black is text, structure, selection and every routine status. Marker blue is the shell and every action. Marker green means "from your class material" and "right". Marker red means "not in the class material", "not right", failed and destructive. Because the jobs never overlap, a student can read the state of a screen from its colour and still find a word beside every colour that says the same thing.

The signature is the boxed result. A source mark is a small green ruled box; it fills when its source is open, and the open source card takes the same box, ruled in once from left to right. Selection anywhere is a 2px ink box. Nothing is a pill, nothing glows, and nothing is drawn to look hand-made.

**Key Characteristics:**
- A marker-blue top bar is the only large field of colour; work surfaces are white boards with hairline edges on a cool grey wall.
- Near-square corners everywhere (2px on marks and controls, 4px on boards).
- Class codes and week numbers are set large in the display face; hierarchy comes from scale, not decoration.
- Flat surfaces. Depth appears only when something slides over the page.
- One authored motion: the source box ruling in.

## Colors

A cool, bright board palette: neutral whites and greys carry the page, and three saturated marker inks carry meaning. Dark-scheme values for every token live beside the light ones in `web/src/styles.css`.

### Primary
- **Marker Blue** (`marker-blue`): the top bar, the sign-in panel, primary buttons, links, focus rings, the caret and text selection. Blue always means "you can act on this" or "this is the product's shell".
- **Marker Blue Deep** (`marker-blue-deep`): hover and pressed state of blue controls and of buttons on the shell.

### Secondary
- **Marker Green** (`marker-green`): source marks, the open source box, the scope tag on an answer or a set of notes, the "answered" tag on a student question, a right answer, mastery bars, filled spacing boxes.
- **Marker Green Wash** (`marker-green-wash`): the background behind those green tags and a right option.
- **Mark Box Green** (`mark-box`): the filled bowl of the logo where it sits on blue.

### Tertiary
- **Marker Red** (`marker-red`): the "Not in the class material" box and label, a wrong answer, and the things that have gone wrong or cannot be undone: failed and needs-attention tags, error notes, destructive buttons.
- **Marker Red Wash** (`marker-red-wash`): the background behind red tags, error notes and a wrong option.

### Neutral
- **Wall** (`wall`): the page ground, the conversation rail and the sources column.
- **Board** (`board`): every work surface, input and secondary button.
- **Board Inset** (`board-inset`): table hover and detail rows, quoted passages, neutral notes, disabled inputs.
- **Ink** (`ink`): text, table header rules, routine status tags, and the 2px selection box; filled as the selected segment and the student's own message. In the dark scheme those fills drop to a quiet slate and the selected segment takes the 2px box instead, so a selection never outweighs the answer.
- **Ink Secondary** (`ink-secondary`) and **Ink Muted** (`ink-muted`): supporting and tertiary text.
- **Rule** (`rule`) and **Rule Soft** (`rule-soft`): board edges and inner separators.
- **Rule Control** (`rule-control`): the border of inputs and secondary buttons, dark enough to meet 3:1 as a control boundary.
- **On-Shell Soft** (`on-shell-soft`): secondary text on the blue shell.

### Named Rules
**The One Ink, One Job Rule.** Blue acts, green is backed by the class material, red is not backed or has failed, ink selects and reports routine status. A colour is never borrowed for decoration or for a second meaning.

**The Quiet Success Rule.** Ready, Indexed, Done, Reading and Due are ink tags. Only an exception takes colour, so a failed row is the one thing that stands out in a full table.

**The Label Beside the Ink Rule.** Colour never carries a state alone. Every tag, box and verdict has its word.

## Typography

**Display Font:** Bricolage Grotesque (with Figtree, system-ui)
**Body Font:** Figtree (with system-ui, Segoe UI)
**Label/Mono Font:** the system monospace stack, for join codes, hashes and code only

**Loading:** Both fonts are self-hosted variable fonts that ship with the app (`@fontsource-variable/bricolage-grotesque`, optical-size and weight axes; `@fontsource-variable/figtree`, upright and italic), imported in `web/src/main.tsx`. The CSS family names are `Bricolage Grotesque Variable` and `Figtree Variable`. Nothing is requested from a font CDN, so the app looks the same with no internet connection.

**Character:** A confident, slightly condensed grotesque for the things you scan for (class codes, page titles, verdicts) over a plain, open text face for the things you read.

### Hierarchy
- **Display** (800, clamp(1.75rem, 1.45rem + 1.4vw, 2.25rem), 1.15): page titles. The sign-in headline goes up to 3.5rem.
- **Class code** (800, 2rem, 1): the code of the class in a workspace header (1.5rem on phones) and on class cards (1.625rem). A class title that repeats its own code is shown without it.
- **Headline** (700, 1.375rem, 1.15): section and card headings.
- **Title** (700, 1.125rem, 1.15): sub-headings, empty-state titles.
- **Body** (400, 1rem, 1.55): interface text. Tables and dense forms step down to 0.875rem.
- **Reading** (400, 1.0625rem, 1.65): answers and notes, held to a 60ch column (about 70 characters a line).
- **Label** (700, 0.8125rem): tags, table headers, field labels (600), list labels. Sentence case, no tracking.

### Named Rules
**The Scale Rule.** The class code is the largest thing in a class workspace. Emphasis comes from size and weight; there is no gradient text, no tracked capitals, no eyebrow above a heading.

**The Mono Is For Codes Rule.** Monospace appears only on join codes, config hashes and code, never as a "technical" costume.

## Layout

Pages sit in a centred column (1120px, 1360px for administration) with 32px top and 24px side padding. A class workspace (ask, notes, practice) fills the viewport under the 56px top bar and scrolls inside itself: a 272px rail of past items on the wall, the board in the middle, and a 380px column of source cards that appears when a source is opened.

Spacing runs on 4, 8, 12, 16, 24 and 32px. Groups are tight (8 to 12px) and sections are separated (24 to 36px), with more space above a heading than below it.

Responsive behaviour:
- At 1280px and below, opening sources folds the rail into a drawer so the board keeps a readable width.
- At 960px and below, the rail is always a drawer with a scrim, sources become a full-height overlay on the right, the board goes edge to edge, and two-column forms stack.
- At 640px and below, page padding drops to 16px, the wordmark and user name leave the top bar, the class header collapses to one row (drawer button, tabs, icon-only download), tables scroll sideways at a 600px minimum width, and sources take the lower 54% of the screen while the conversation keeps the rest, with the tapped mark scrolled into view, so the answer stays above its boxed passage. The question box steps aside until the source is closed.
- Wherever the pointer is coarse, controls grow to 44px.

## Elevation & Depth

The system is flat. Surfaces are told apart by tone (board on wall) and by hairlines, not by shadow. Selection and emphasis use a 2px box, never a glow.

### Shadow Vocabulary
- **Lift** (`box-shadow: 0 18px 40px -14px rgba(21, 24, 30, 0.3), 0 2px 6px rgba(21, 24, 30, 0.08)`): only on a surface that slides over the page, the rail drawer and the sources overlay or sheet on small screens.

### Named Rules
**The Flat Board Rule.** Nothing at rest has a shadow. If it is not sliding over other content, it is flat.

## Shapes

Ruled and near-square. Marks, tags, buttons, inputs and options take a 2px radius; boards and tables take 4px. Borders are 1px hairlines; the 2px box is reserved for selection, the open source and the refusal. There are no pills and no circles apart from the loading spinner. The logo is a ruled P whose bowl is a filled source box.

## Components

### Buttons
- **Shape:** near-square (2px), 40px tall, 16px side padding; small buttons are 32px.
- **Primary:** marker blue with white text, for the one main action of a form or bar.
- **Secondary:** white board with a control-grey border; the border turns ink on hover.
- **Ghost:** no border until hover; for quiet row actions.
- **Danger:** red text and red border; red wash on hover.
- **On the shell:** transparent with a soft white border, deep blue on hover.
- **Focus:** a 2px blue outline offset by 2px (white on the blue shell).

### Tags
- **Style:** a ruled box (1px border in the tag's own ink, 2px radius, 0.75rem bold). Never a pill.
- **States:** ink for ready, indexed, done and due; ink with a spinner for reading and running; red wash for failed and needs attention; dashed muted border for skipped and withdrawn; muted for queued. Green wash only where the tag means "from the class material" (the scope of an answer, an answered question).

### Boards and tables
- **Corner Style:** 4px.
- **Background:** board on wall.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Border:** 1px rule. A board that states a guarantee (anonymous by design, nothing reaches a student until you approve it) takes a 2px ink box.
- **Internal Padding:** 20px (16px on phones, 24px for a practice question).
- **Tables:** compact rows (10px by 14px), a 2px ink rule under the header, soft rules between rows, tabular numerals.

### Inputs
- **Style:** white, 1px control-grey border, 2px radius, 40px tall.
- **Focus:** blue border plus a 2px blue outline.
- **Disabled:** inset background, muted text.
- **The question box:** a 2px ink border, the one input that is boxed like a selection.

### Navigation
- **Top bar:** marker blue, 56px. The mark and wordmark, then links in soft white; the current link is white with a 3px white stroke along the bottom edge.
- **Class tabs (Ask, Notes, Practice):** text links; the current one sits in a 2px ink box.
- **Page tabs:** text buttons over a hairline; the current one takes a 3px ink underline.
- **Segments (answer mode, filters):** joined boxes; the selected segment is filled ink (a boxed slate in the dark scheme).

### Source mark (signature)
A source reference is a green ruled box holding its number (S1, S2), at least 28 by 24px and a real button. Hovering or opening it fills the box green. When a source is open, every mark for it in the answer is filled, its chip in the Sources row is filled, and its card in the sources column takes a 2px green box that rules in once, left to right, over 0.45s. Reduced motion removes the animation and keeps the box. The card shows the passage as running text; where a saved item kept only the reference, it says so and points to the source.

### Refusal
"Not in the class material" is a first-class outcome: the message sits in a 2px red box with a filled red label. It is never styled as an error toast.

### Practice
The question leads; its kind, topic and week sit under it, never above. Options are ruled rows with a lettered square. Picked is a 2px ink box; right is a green box on green wash; wrong is a red box on red wash. The spaced-practice position is drawn as a row of small boxes, filled green up to the current one.

## Do's and Don'ts

### Do:
- **Do** keep each ink to its job: blue for actions and the shell, green for "from the class material" and right, red for "not in the material" and wrong, ink for selection.
- **Do** put a word beside every colour-coded state.
- **Do** use the 2px box for selection and for the open source, and hairlines for everything else.
- **Do** set class codes and week numbers large in the display face.
- **Do** keep boards flat; reserve the lift shadow for drawers and overlays.
- **Do** keep answers and notes to a 60ch column, about 70 characters a line.
- **Do** keep routine status in ink, so that red is the only tag colour a table ever needs.

### Don't:
- **Don't** bring back cream paper, dark green or serif headings; that identity was replaced in full.
- **Don't** make it playful or childish: no mascots, no handwriting fonts, no hand-drawn wobble.
- **Don't** use the generic AI look: no purple gradients, no glowing dark mode, no sparkle icons.
- **Don't** let it go cold and corporate or flatten into a plain university portal: keep the blue shell, the boxed marks and the large class codes.
- **Don't** use pills, glows, gradient text, or a coloured stripe down one side of a card.
- **Don't** put a label or tag above a heading; the heading leads and its details follow.
- **Don't** stand a text glyph in for an icon; use the authored 2px-stroke set in `web/src/components/icons.tsx`.
