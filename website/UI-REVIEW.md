# UI Review

**Audited:** 27 November 2026, fresh review after the outreach workflow was saved.
**Baseline:** existing DESIGN.md, current UI skill and references/visual-audit.md. This is an incremental polish pass, not a replacement of the established research-notebook design.
**Screenshots:** rendered and visually inspected at 1440, 768 and 390 px using the permitted CUA browser controls. Local captures remain in ignored website/qa; no new screenshot binaries committed.

## Pillar scores

| Pillar | Before | After | Evidence and remaining finding |
| --- | ---: | ---: | --- |
| Copywriting | 2/4 | 4/4 | template.html section headings and confidence explanation are shorter; validation and interpretation detail remain expandable; the no-safe-cutoff warning stays visible |
| Visuals | 3/4 | 4/4 | The actual query map remains the main visual; the first five rankings establish comparison hierarchy, with native disclosure for the remaining fifteen |
| Color | 3/4 | 3/4 | Existing approved ink/paper palette retained; rendered body contrast checked; historical SVG colors still repeat literal values rather than deriving entirely from tokens |
| Typography | 3/4 | 3/4 | Interval/control labels raised to 13 px; short headings fit the existing serif hierarchy; some compact ranking/source metadata remains small |
| Spacing | 3/4 | 3/4 | Disclosure controls use 44 px rows, readable methods and consistent internal spacing; inherited stylesheet still has several legacy one-off spacing values |
| Experience design | 2/4 | 3/4 | Fixed an SVG-click/toolbar-drag conflict; checked disclosure keyboard behavior, retained rankings, search/reset, empty threshold and 200% text; actual screen-reader speech remains unverified |

**Overall: 16/24 before; 20/24 after.** These are qualitative UI-review scores, not Lighthouse or WCAG certification.

## Top three fixes implemented

1. Show five ranks first, then expand ranks 6–20. All 40 ranking entries remain in the DOM for each two-method comparison. The full research export is unchanged.
2. Move repeated methodology and interpretation behind labelled native details. Keep observed figures and the no-validated-safe-cutoff caveat visible. Expandable material preserves candidate count, model training provenance, bin definitions, metric definitions and validation criteria.
3. Fix toolbar pointer targeting: clicking an SVG inside a button previously started drag handling. Test the closest button rather than the event target's tag name. Pointer activation now increases 100% to 110%; keyboard activation reaches 200% with no document overflow at 390 px.

## Detailed findings

### Copywriting (4/4)

`website/template.html:395` and `:471`: descriptive, unnumbered section labels replace 03/04 ordering cues. Headings become “Better recall, mixed first answers” and “Which answers should we keep?” The page is a reference explorer rather than a compulsory sequence. `website/app.js` renderConfidence retains predicted and observed figures in one sentence; training provenance remains in the nearby toolbar and candidate/model disclosure.

`website/template.html:382`, `:533`, `:539`: ranking interpretation, coverage definitions and full threshold criteria remain available in named disclosures. No validated safe cutoff remains a persistent caution. No research result was removed from the export or altered.

### Visuals (4/4)

`website/app.js` renderRanking: five preview rows and a native details containing ranks 6–20 replace an immediately dense twenty-row list. Gold highlights, explicit ranks, two-method summaries and entity buttons remain. `website/build.py` continues rendering the actual 98-query hero map; no generic illustration or additional decoration was introduced.

### Color (3/4, warning)

Rendered light-mode pairs: body #272d28 on #f8f7f2; secondary #535b53 on #f8f7f2. Computed WCAG contrast ratios are recorded in the QA verification JSON. The caution uses existing raised/ink/accent tokens. Hardcoded SVG category colors in existing plotting code are a maintainability warning, not a reason to recolor measured categories in this pass.

### Typography (3/4, warning)

`website/style.css:1886` and following rules raise interval/control labels to 13 px and retain scaled sizes. Existing display/body font pairing is part of the approved DESIGN.md, so the newer skill's anti-default warning does not justify replacing it. Small ranking scores/source metadata remain a future readability opportunity, especially for longer entity names.

### Spacing (3/4, warning)

New reading-details and ranking-more controls share readable spacing and 44 px activation rows. Floating toolbar controls are at least 44 px. Existing fixed gutters and historical spacing values remain outside this focused change. No clipping was observed in the inspected desktop/tablet/phone layouts.

### Experience design (3/4, warning)

Native summary activation works by click and Space. Each method exposes 5 preview and 15 expanded entries. Search RBPMS returns one query; Reset returns 98. End on the confidence slider produces the explicit zero-kept/undefined-accuracy state. At 390 px and 200% app text size the document remains 390 px wide. No browser console errors were observed during these checks.

`website/editor.html` pointerdown excludes closest button descendants, preventing drag capture of SVG button clicks. Existing editor infrastructure and source dialog remain; a full regression of every formatting action was not repeated in this UI pass. VoiceOver speech/rotor and a new Lighthouse run were not performed. Prior Lighthouse evidence remains dated in results/site-accessibility-performance.md and must not be presented as a new score for this change.

## Files audited

website/template.html, website/style.css, website/app.js, website/editor.html, website/build.py, website/DESIGN.md; built output rendered locally and public output checked after publication.

## Verification

Node diagnostic tests: 3 passed. JavaScript syntax, project Ruff and git diff whitespace checks passed. Rendered desktop/tablet/phone checks and pointer/keyboard interactions performed. Native disclosure content is exposed for print through print CSS; no new print/PDF rendering was performed in this pass.

## Publication follow-up

Live verification found new HTML paired with a previously cached app.js in a returning browser. The static build now includes a content-derived app.js query version so changed code receives a new resource URL. This was reproduced on the hosted site, not inferred from CI.

## Further visual polish

The opening now uses a framed query atlas, an accent italic phrase, and a contrasting results strip. Example answers sit in inset comparison surfaces; correct/incorrect labels remain visible, so color is supplementary. The main results chart has its own surface and breathing room. Verified desktop, tablet and phone widths, light/dark themes, and query-35 navigation. No new performance score or screen-reader speech result is claimed.

## 28 November: application-lab redesign

Applied UI, Unslop, Clean Slop and Humanizer passes to the new work. Unslop credit: Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, CC BY 4.0, source commit 620163eedb3529d9cd23a3994ed8d287d06f760d. Design decisions and official animation/accessibility references are in REDESIGN.md.

The visual audit used distinct identities, deliberate type hierarchy, quiet reading surfaces, real-data figures and finite SVG marker travel. Motion can be paused and follows reduced-motion preferences. Main text stays visible during animation. Small choices use visible buttons; the retrieval application adds a searchable native popover. No artificial writing errors, stock AI imagery or invented results were introduced.

Fresh browser checks covered phone navigation, desktop and phone application scenes, original explorer filters, empty search, six solver-check buttons, six application examples, retrieval entity inspection, metrics, confidence threshold endpoints, manual routing and frozen-rule reset. Search was retested after editor Cancel. Fixed the No-rule shortcut, missing mobile navigation, heading order, toolbar contrast, a 200%-text results-grid overflow and clipped mobile editor Cancel.

Axe-core 4.10.3 reports zero violations in light and dark modes (development harness suppresses CSS transitions to audit settled colors). Automated contrast still flags SVG/overlapping-chart cases for manual review; zero violations is not a claim of complete WCAG conformance or an actual spoken screen-reader audit. Geometry checks and browser accessibility trees supplement it. Full-page and key-state screenshots are kept locally outside Git in /tmp/professor-redesign-proof.

Copy pass: shortened the opening, connected each visual to an actual saved case, made exploratory and authored-policy limits explicit, and retained Codex assistance disclosure. Code pass: native browser animation, event delegation through editor restoration, shared motion controls, no animation dependency or unnecessary framework migration.

Final hosted lab scores: 98 mobile / 100 desktop performance; 100 automated accessibility on both. See QA.md and results/redesign-quality.json for coverage and limits.

### Current six-pillar grade

| Pillar | Score | Evidence / remaining warning |
|---|---:|---|
| Copywriting | 3/4 | Concrete primary action and explicit study limits; the original evidence sections remain dense when expanded. |
| Visuals | 3/4 | Authored SVG scenes and actual-data comparisons establish hierarchy; small phone diagrams rely on adjacent HTML labels. |
| Color | 3/4 | Quiet paper surfaces and focused data accents; a few authored-scene colors remain local CSS constants rather than shared tokens. |
| Typography | 3/4 | Distinct display/body/technical roles and 200% text support; the inherited editor adds more sizes than the core reading scale. |
| Spacing | 3/4 | Repeated 8/16/24/32px rhythm; diagram coordinates and legacy editor spacing remain exceptions. |
| Experience | 3/4 | Search, empty states, real comparisons, native controls and editor restoration tested; actual speech-reader output and browser clipboard contents remain unverified. |

18/24 is a conservative whole-surface grade, not a performance or accessibility score. No task-blocking visual defect remains in the tested flows. The named warnings are retained rather than rounding the audit up to perfect. Tablet navigation was also brought under the wrapping layout through 900px.


## Shared editor repair, 28 November 2026

The main stylesheet now has an explicit `ui-page-styles` ID. Source editing, rollback and HTML extraction select that style instead of the first style injected into the head. Toolbar/editor SVGs keep their intrinsic widths inside minimum 44px controls. The source dialog header wraps at 390px and 200% text; Back remains reachable. A temporary outline was applied through Styles and removed by Cancel; application controls still responded afterward. Exact scoped evidence is in `results/editor-utility-audit.json`. This is a later utility check, not a new Lighthouse or spoken screen-reader result.
