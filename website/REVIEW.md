# Follow-up review

Reviewed the query explorer, confidence plots, local editor, and publishing path on 27 November 2026. The original research calculations and saved predictions are unchanged.

## Reproduced issues and fixes

| Issue | Reproduction | Fix |
| --- | --- | --- |
| Cancel reset selectors without updating displayed results | Open the editor with full-text fusion on the right and BM25 full-text selected for confidence, then cancel. Both selectors reset to dense while their earlier results remain visible. | Capture and restore live control values and disabled states. Keep analysis controls disabled during local editing. |
| Cancel retained applied CSS | Apply a temporary red text rule in the source editor, then cancel the edit. The text remained red. | Capture the original stylesheet and restore it on Cancel. |
| Query selection lost keyboard focus | Activate query 40 with Enter. Replacing the query buttons moved focus to the document body. | Restore focus to the selected query button after rendering. |
| Calibration labels overlapped for more occupied bins | Select full-text BM25. Neighboring range labels overlapped in the rendered SVG. | Allocate more space per bin and let the plot scroll within its own container. Measured the labels again with no overlap. |
| Mobile text scaling caused horizontal overflow | At 390 px and 200% text size, percentages exceeded fixed chart-value columns. Confidence figures also needed to stack. | Scale the numeric columns, wrap chart controls and summary figures, and reserve space for enlarged SVG labels. Retested at 200% with a 390 px document width and no overlapping calibration labels. |

## Additional changes

The source editor now uses a native dialog, initially focuses its text area, traps focus, and returns focus to Source on close. Save and Cancel return focus to the editor button. Color controls and the source text area have accessible names. Calibration values are also available in a labelled HTML table.

Unknown query IDs now show a message and normalize the address to the displayed query. The confidence slider updates the existing SVG marker rather than rebuilding all curve points on every input.

## Motion

Used the UI Skills CLI (`ui-skills@0.2.4`) to route to [Emil Kowalski's animation guidance](https://www.ui-skills.com/) and ibelick's accessibility checklist. The existing design direction remains in DESIGN.md.

Motion has two purposes: introduce a plot once when it enters view, and show a confidence marker moving after pointer input. Plot entrances use opacity and a 6 px translation over 250 ms. The curve fades over 250 ms. Pointer-driven marker changes use a 180 ms transform transition. Keyboard changes are immediate. Hover motion is limited to fine pointers. Reduced-motion CSS removes the entrances and position transitions while preserving the marker's data position.

No motion package or frontend runtime was added. The CLI was used for guidance, not included in the deployed site.

## Verification

- Browser reproduction and retest of the five issues above.
- Source dialog focus, close/return behaviour, control names, and calibration table values checked.
- All existing Python and diagnostic calculation tests run before publication; exact results are recorded with the live verification artifact.
- A dedicated screen-reader audit and throttled performance trace were not performed.
