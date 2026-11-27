# Explorer verification

Checked locally on 27 November 2026. The public deployment is verified separately after publishing.

## Research data

- All 98 human query IDs exported, with five methods and 20 ranked entities per method: 9,800 ranking entries.
- Top-1 correctness and individual ranking labels agree with released gold IDs. Every ranked entity has an exported source-description record.
- All five displayed human Hit@1 and Recall@20 aggregates were independently recomputed from the exported query rows and match the saved summary.
- Dense → full-text fusion outcomes: 5 fixes, 1 regression, 16 correct under both, 76 incorrect under both.
- Featured RBPMS/function and HPS5/syndrome edges verified from pinned graph artifacts. Sample limits and stored direction are displayed.
- Source download contains 41 whitelisted research files and excludes caches, datasets, credentials, local hosting identity, and the unsent email draft. The GitHub repository also contains the full saved research results and website source.

## Browser checks

- Desktop at 1440 × 1000; mobile at 390 × 844. No horizontal page overflow at 390 px. Rankings stack vertically on narrow screens; the query list becomes horizontally scrollable.
- Method controls exercised across all five methods. The synthetic test comparison matches saved Recall@20 values (30.69%, 29.88%, 31.21%, 34.63%, 36.33%). Human Hit@1 values also match.
- Outcome filter returns 5 fixes for dense → full-text fusion, and 0 fixes for dense → dense. An empty comparison shows an explicit empty state. When filtering removes the selected query, selection moves to an available query.
- Searching RBPMS returns the single matching query for the default comparison. Reset restores all 98.
- Query 40 deep link displays the actual HPS5 → syndrome regression, its five gold answers, two top-20 lists, and method-specific confidence.
- Entity inspector loads HPS5's NCBI/RefSeq description and 8 of its 167 unique graph neighbors. Escape closes the native dialog.
- The original 0–100% slider was replaced in the refinement pass below. The current full-text fusion range is 0–18%, with saved scores from 1.10% to 17.95%.
- Light/dark toggle and text scaling checked. Local WYSIWYG and source editor open. Cancel restores the page and preserves query controls.
- No browser console errors observed during these checks. All relative asset/download links resolve locally. Native focus outlines, semantic controls, dialog focus handling, reduced-motion CSS, and print styles are included; a dedicated screen-reader audit has not been performed.

## Code and publication hygiene

- `uv run pytest -q`: 23 passed.
- `uv run ruff check stark_confidence scripts tests website/build.py`: passed.
- `node --check website/app.js`: passed.
- A broader lint invocation also inspects the unchanged upstream reference snapshot and reports its existing lint issues. Those files are preserved as source evidence.
- Checked 121 existing tracked files and 122 historical blobs for credential patterns before publication; no matches. New publishable files were scanned separately with no matches. Local `.openai/` identity is ignored.
- No live inference, backend, analytics, or outgoing email is part of the website.

## Design review

The Unslop pass follows the direction in DESIGN.md: research notebook, exact/candid/warm, actual query outcomes as the main visual. Spacing uses a shared scale; surfaces stay quiet; the accent identifies fixes and the strongest observed chart value. No gradient, glow, stock AI illustration, looping animation, tracked uppercase labels, or invented metric is used. Typography uses Instrument Serif and Libre Franklin, with weights from 400 to 600. Small mobile map labels are suppressed rather than shrunk; the links retain accessible query labels.

Unslop process credit: Damir Sokolovsky (@heydamir), CC BY 4.0, https://heydamir.design/unslop.

Publication history: the first push was blocked by GitHub email privacy protection. The original commits remain intact on the local `local-study-history` branch. The public `main` branch starts with a fresh snapshot using the account’s verified GitHub no-reply address. No account privacy settings were changed.

## Refinement verification

The dated eyebrow is removed. The narrative headings describe the experiment directly. Arrow icons use inline SVG. The lighter paper surfaces, tighter section spacing, and smaller desktop headings preserve the existing design direction.

Three diagnostic plots were added: per-query Recall@20 changes, observed versus predicted correctness by occupied confidence bin, and accuracy versus coverage at every distinct confidence cutoff. All values are computed from the committed export. The confidence method selector supports all five methods.

- `node --test website/analysis.test.mjs`: 3 passed, including tied scores, boundary values, empty selections, and agreement with saved metrics for all five methods.
- Existing Python suite: 23 passed. Project-code lint passed.
- Full-text fusion replay: 0% keeps all 98 at 21.43% accuracy; the 18% endpoint keeps none. The observed score range is displayed.
- All five confidence selectors exercised in the browser. Their all-answer accuracies match the saved counts: 17, 20, 22, 19, and 21 correct out of 98. Dense replay displays 2.97% to 19.19% confidence; mean prediction 9.02%, observed accuracy 17.35%.
- Recall changes: full-text fusion has 18 gains, 9 losses, and 71 ties; dense compared with itself has 98 ties.
- Keyboard activation of the query 40 recall point opens the saved dense/fusion comparison.
- At 390 px, document width is 390 px. The dense recall plot scrolls within its own container; calibration and coverage plots fit their containers.
- No browser console errors observed during these checks.

A dedicated screen-reader audit remains unperformed. The recall SVG uses a group role so its query links remain accessible; other plots expose a title and adjacent numerical readouts.

## Follow-up review

See REVIEW.md for reproduced bugs, fixes, and the UI Skills guidance used. Browser checks confirmed that Cancel restores both live selectors and CSS, query selection retains keyboard focus, and full-text BM25 calibration labels no longer overlap. The source editor is now a native dialog, and calibration data has a table alternative. Keyboard slider input does not animate the marker; pointer input enables a transform transition. The static curve is retained during slider changes.

Reduced-motion rules were checked in source. A forced reduced-motion browser emulation was not available through the current browser controls. No screen-reader compliance or frame-rate benchmark is claimed.

At 390 px and 200% text size, the final layout reports a 390 px document width. Numeric chart columns scale with the text; controls and confidence summaries wrap. Calibration bin spacing responds to the text-size control and the dense plot scrolls within its own container. The normal 100% layout was restored after testing.

## Application redesign, 28 November 2026

Hosted commit 13927fa, deployment run 46061913442. PageSpeed: mobile 98, desktop 100; automated accessibility, best practices and SEO 100 on both. Mobile CLS 0; desktop CLS 0.007. Report: https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-stark-prime-retrieval-study/vof2cardkgdik1lejqcud4. These are lab snapshots, with no field-user data.

Fresh light/dark axe checks report zero violations; remaining incomplete SVG contrast cases and manual limits are recorded in results/redesign-quality.json. Browser checks cover the new application controls, the original filters and data views, phone navigation, enlarged text, and editor restoration. Full-page screenshots include every section; representative state screenshots include application, explorer, findings/results and evidence. Browser clipboard contents were not independently confirmed, and actual VoiceOver speech remains unverified.
