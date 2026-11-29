---
version: 1
slug: "web-src"
primary_target: "web/src"
related_targets: []
---

# Surface brief: PocketProf web app (all screens)

Scope: every route under web/src (sign-in, student classes, ask, notes, practice, teacher classes, course management, practice review, teaching style, administration). Visitor mode: Operate.

Audience and job: students asking about one class and checking the source; teachers linking a class and approving what reaches students; administrators running accounts and evaluation. Phones and laptops are equals. Constraints: preserve all state, routing and API logic; WCAG 2.1 AA; light and dark schemes; no lint step (user decision, 16 Nov 2026).

Chosen direction: Board & Marker, chosen by the user in chat on 16 Nov 2026. Memorable moment: opening a source and seeing its green box rule in beside the answer.

Adaptation recorded after the finish review (16 Nov 2026): routine status tags (Ready, Indexed, Done, Reading, Due) are ink, so green stays reserved for "from the class material" and "right". Red also marks failed syncs, error notes and destructive actions; this extends "not right" and is kept because PRODUCT.md's status vocabulary needs a failure to stand out in a dense table without relying on reading every label (WCAG use of colour is still met by the label).

Resolved 16 Nov 2026 (user's decision): the display and text fonts are self-hosted. They ship with the app from the `@fontsource-variable/bricolage-grotesque` and `@fontsource-variable/figtree` packages, imported in `web/src/main.tsx`; nothing is requested from Google Fonts.

## Direction contract

THESIS: The class whiteboard after a good lecture. Every ink has exactly one job and whatever the class material backs gets boxed. It refuses both the cream-and-serif academic look and the white-cards-with-one-accent study tool.

OWN-WORLD: Cool board-white wall; pure white boards edged with aluminium hairlines; ink-black text and 2px ruled boxes for selection; marker blue for the shell and every action; marker green only for "from your class material" and "right"; marker red only for "not in the material" and "not right". Bricolage Grotesque for display, Figtree for text. Near-square corners, no pills, thick marker underlines for the current place.

STORY: A student sees which class they are in, asks, reads an answer whose claims carry green boxed source marks, opens one, and sees the passage boxed beside the line it supports. A refusal is boxed in red with the same care.

FIRST VIEWPORT: Marker-blue top bar with the mark, wordmark and navigation. Left: a rail of past conversations on the cool wall. Centre: a white board with the class code at display scale, Ask / Notes / Practice tabs, the conversation, then the mode switch and a blue Ask button. Right: a column of source cards.

FORM: Board & Marker, position 5 of 7 on the grounded list; seed:c1cc07584eee7a77. Signature move: the boxed result (green ruled source marks that fill when their source is open; the open source card takes the same box). Motion grammar: one moment, the box ruling in when a source opens; everything else is instant state.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
