# Pilot interaction and accessibility record

30 November 2026. Local application review by Codex through native Chrome controls. This record distinguishes observed behavior, automated findings, and remaining checks. It is not a usability study or accessibility certification.

## Observed application behavior

The queue loaded all 98 known human questions and the separately labeled 512 unused synthetic questions. Native interactions covered collection changes, query search, an empty search and clearing it, the abstention filter, loading the remaining query rows, manual type preview, released-label reveal, and returning to the frozen rule. Manual preview never changes the published metric totals.

The four-step explanation reached its final state. Play and immediate pause were exercised; a precisely timed pause midway through a later phase was not established. The full-rank disclosure opened all 20 positions with candidate IDs and original source scores. Selecting HPS6 instead of HPS5 loaded the HPS6 source excerpt. The original workbench and preserved study remain on the page.

A required decision produced the browser's native validation message. Saving a decision, reloading, removing it, undoing the removal, and downloading a review packet were exercised. The downloaded JSON retained the cited candidate and study provenance. That initial native packet predates the added per-review source revision field; the current export model's revision check has a separate unit test. An older local note is now explicitly rejected as unsupported, with its raw stored value preserved and a visible warning. It is not silently migrated into study evidence.

Keyboard Tab and the skip-to-selected-query link reached the selected question. The page editor's Source and Styles views were opened; a temporary outline was applied, then Cancel restored the original page. The queue still responded to search after restoration.

With the data file temporarily withheld, a real HTTP 404 displayed the retry state and blocked the evidence workspace. Restoring the file and pressing Retry recovered the queue without a reload. The first error screenshot retains a stale loading phrase. A subsequent source change replaces that phrase with an explicit unavailable-evidence message; this exact copy change has not yet received another native failure-state capture.

## Reduced motion

Chrome's native DevTools Rendering panel was set to `prefers-reduced-motion: reduce`. The live inspected button read `Reduced motion: use steps` and had the disabled attribute. The page accessibility tree separately reported that disabled label. Clicking Next still advanced from step 1 to step 2 and announced the actual matched phrase. The preference was then reset to No emulation and DevTools closed. The two text receipts retain these observations. No console script or hidden browser evaluation was used.

The stop handler now preserves the reduced-motion or page-level pause label when the explanation leaves the viewport or the tab is hidden. This latest correction is source-reviewed; the native reduced-motion check above exercised the rebuilt version.

## Layout, contrast, and axe

Native screenshots cover desktop, tablet, phone, light/dark appearance, and 200% text. The initial tablet screenshot exposed a diagram that was too small. The responsive implementation now substitutes readable rank lists below 1100px. The before screenshot remains as failure history.

`axe-index.json` indexes nine original whole-document axe 4.10.3 exports, including failures. The development harness loaded the actual built application in a same-origin frame; its audit and download controls were activated through native UI. The harness is not shipped with the application. Later reports show zero axe violations at desktop light/dark, tablet light/dark, phone light, and phone dark with 200% text. Layout measurements at 390px and 768px found no document overflow or overflowing review controls.

The first reports found a nested complementary landmark and a phone scroll region without keyboard focus. Those were corrected. An early audit also ran during a theme transition; its contrast findings remain in the record. The application now suppresses color interpolation while switching themes.

The exports retain unresolved color-contrast checks: 254 desktop nodes, 240 tablet nodes, and 142–151 phone nodes depending on the state. Many concern SVG plots. `review-contrast-pairs.json` separately records 32 actual rendered text foreground/background pairs for the new review area; each met 4.5:1. This does not resolve every incomplete SVG check or establish whole-site WCAG conformance.

## Remaining gates

- Hosted smoke interactions and deployed artifact/runtime byte equality.
- First official hosted mobile and desktop performance reports.
- Final phone/tablet screenshots after all changes and a native recapture of the revised failure copy.
- Actual spoken screen-reader navigation remains unverified. Accessibility-tree inspection is not speech testing.
- Review task completion time, blind review agreement, and clinical usefulness are unmeasured; no benefit is claimed for them.

Scientific validation is separate: `../runs/02/results/independent-validation.json` checks the saved cohort, hashes, ranking algebra, routing, and statistics. It does not independently rerun the dense encoder or a second BM25 implementation.
