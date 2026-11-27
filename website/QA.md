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
- Threshold slider at 0% accepts all 98 queries at 21.43% accuracy; 100% accepts none and reports accuracy as undefined. This is explicitly a descriptive replay.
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
