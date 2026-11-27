# STaRK-Prime Failure Explorer

Audience: a researcher reviewing a small independent contribution. First screen explains the finding; one click opens the evidence. Warm ivory, dark green ink, saffron highlights, serif display and a readable sans serif. No Stanford branding or implied endorsement.

Buildless static site. All interactions replay saved benchmark results in the browser. All 98 human queries, five methods, top-20 rankings, correctness labels, source node names/types and selected true graph neighbors. Context nodes and edges are for inspection, not features used by the retrievers. Download the source package and reports without sign-in once shared publicly.

Sections: editorial hero; featured gene-vs-function case; searchable full query explorer with outcome filters; retrieval comparison; confidence calibration; reproducibility/limitations; a concrete next experiment and personal contact.

Data export must verify aggregate metrics and all 98 IDs against raw results. Display calibrated top-1 correctness separately from Recall@20. Scores across methods are not directly comparable. Correctness means membership in released gold labels, not clinical truth. Report the human-set size, exploratory extensions, omitted graph traversal, truncation and assistant contribution.

Interactions: saved method comparison, corrected/regressed/both-wrong/both-right filters, text search, query deep links, top-20 ranking inspection, gold-answer inspection, selected dataset context, dataset/metric chart controls, probability threshold exploration (descriptive replay, not validated risk guarantee). Keyboard-accessible and 390px-responsive. No model calls or invented progress.

Quality: desktop/mobile screenshots, no layout overflow, data checks, links/downloads, keyboard focus and reduced motion. User approved design and asked to assume routine choices on 27 November 2026.

## Unslop direction

Product: A researcher can inspect all 98 human STaRK-Prime queries and compare five saved retrieval runs.
Character: Exact, candid, warm.
World: An open research notebook, with paper surfaces and dark green ink.
Moments: The 98-query outcome map, then the contrast between a gene/function fix and a protein/disease regression.
Signature: Query IDs act as the shared reference across the map, rankings, and permanent links.

New-build audit: no existing rendered screen was supplied for this pass. Guard against generic marketing copy, decorative medical imagery, equal feature-card grids, tracked uppercase labels, heavy type, gradients, and looping motion. Richness belongs in actual query outcomes. Review order: spacing, color, icons, copy, type, layout, details, visuals, motion.

Unslop process credit: Damir Sokolovsky (@heydamir), https://heydamir.design/unslop, CC BY 4.0. The skill informed the design review; no generated scene or stock illustration is used.

## Refinement pass

Product: Inspect how retrieval and confidence change across saved STaRK-Prime queries.
Character: Candid, readable, exact.
World: A working research notebook, with the existing paper and ink palette.
Moments: Query outcomes in the hero, then per-query recall changes and the accuracy/coverage curve.
Signature: Every plotted recall change links to its query ID and saved rankings.

Audit: the dated eyebrow adds no research information; several headings use artificial contrasts; small labels and large section gaps weaken the hierarchy; Unicode arrows vary across controls; the confidence slider allocates most of its travel above the highest observed score. Keep the established palette, fonts, sections, and evidence. Use polish mode, with additional graphs explicitly requested by the user.

Passes: reduce section spacing and align chart controls; lighten the paper surfaces while keeping text contrast; use consistent inline SVG arrows; rewrite headings and explanations around measured findings; reduce headline size and raise small labels; preserve section order and stack diagnostic plots on phones; mark empty selections and small samples explicitly; add plots computed from saved predictions; keep motion limited to control feedback and reduced-motion support.

The confidence cutoff spans zero through the first tenth of a percentage point above the maximum observed score. That preserves an empty-selection endpoint without spending most of the control on impossible cutoffs. The coverage curve includes whole groups of tied confidence scores. Calibration uses ten fixed bins and omits empty bins from the plot, with their omission stated in its caption.

## Motion refinement

Keep the paper-and-ink design. Use first-entry plot motion for orientation and pointer-driven marker movement to connect a cutoff change with its plotted result. Keyboard navigation and threshold changes remain immediate. The controls, values, and text stay readable while any motion runs. Reduced motion keeps the final static state. UI Skills CLI guidance supplemented the existing UI and Unslop direction; see REVIEW.md.

## Query atlas polish

Keep the approved paper, green ink, serif display, and actual-data signature. Give the opening map an inset surface and a clear atlas heading; emphasize the question in the headline with the existing accent. Use a dark ink results strip to separate the headline from the examples. Frame the two case studies and their answer pairs, with correct/incorrect text retained alongside semantic colors. Give the results chart a paper surface. No additional dependencies, images, or looping animation.

Checked at 1440, 768, and 390 pixels. Narrow screens stack the cases, keep the atlas interactive, and have no document overflow. Both themes were visually inspected. Query 35 atlas navigation and saved ranking values were verified. Three diagnostic tests and the static build pass. This visual pass does not constitute a new Lighthouse or screen-reader speech audit.
