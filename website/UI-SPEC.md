# Retrieval review queue design contract

30 November 2026. Scope: the completed-project pilot. Preserve the established research notebook and its evidence; add an application that performs a review task.

## Task and layout

A lab member selects a saved benchmark query, inspects the original and typed candidate order, records a decision with a cited candidate and note, then exports a review packet. The first example is labeled a selected explanation; the queue also exposes abstentions and unchanged/failed cases. Saved retrieval is labeled replay. Manual overrides remain separate from frozen totals.

Desktop: query tray, wide rank correspondence/evidence pane, decision footer. Phone: filters then query list then full-width selected evidence and decision; no shrunken desktop diagram. The signature is the actual candidate-ID correspondence between two ranked lists, not a graph of inferred biomedical relationships. A semantic table exposes all20 positions and scores; displayed method scores are not compared across retrievers. A reveal explicitly distinguishes released labels from clinical truth.

## Existing design system

Plain HTML/CSS/JavaScript; no component package or build-framework migration. Existing Instrument Serif display and Libre Franklin interface fonts, locally licensed. Custom inline SVG icons with1.5 stroke. Existing light/dark page tokens supply surface,text,muted,border and accent values. New states use existing semantic positive/caution/negative roles with text labels. One accent marks current selection and primary action; no glow or hue gradient. Existing page tools,local editor and original explorer remain.

Spacing4/8/12/16/24/32/48/64px; at least44px controls. Interface font14/16px,body16px,section heading32px,display56px desktop/36px phone,all scaled through --font-scale. Numeric results use tabular figures. New panel radius16px,inner controls8px. Body measure72ch. Distinct selection and focus outlines; status never conveyed by color alone.

## Copy and states

Primary action: Save review. Secondary: Export review packet. Pending decisions: Unreviewed; Keep original; Use typed order; Inspect further. A review is a personal analysis note, never an automatic clinical acceptance.

Loading: Loading saved queries. Error: Saved queries could not load. Retry or download the study below. Empty filter: No queries match. Clear filters. No records: Your review queue is empty. Save a decision to include it in the export. Storage failure: Saved for this tab only. Export your packet before closing. Corrupt stored data: Previous local notes could not be read; the page retains the raw value and starts an empty in-memory session without overwriting it. Explicitly saved decisions replace only their query key. Save success names the query. Clear current review requires a named confirmation or reversible Undo. Export uses a stable schema with original source hashes,cohort IDs,original/routed candidate IDs,override,selected candidate,note and reviewer decision.

All user content uses textContent or escaped interpolation. Notes are retained perquery; filter changes preserve focus and selections. No external writes,accounts,uploads,model calls or fabricated progress. Search,long questions,zero/one/many collections and absent evidence have explicit states.

## Motion and verification

User-started finite four-step sequence: read question,match phrase,compare ranks,record decision. Direct Previous/Next/step buttons and Play/Pause/Resume keep text visible and support reduced-motion static stepping. Reset on case change,stop offscreen and when hidden,no ambient loop. Explain stage in an atomic status; avoid announcing all40 ranking items. Table alternative shows final state at every step.

Acceptance: actual native interactions at desktop/tablet/phone,light/dark,200%text,keyboard,empty/retry,manual override,decision persistence/export,editor/source/Cancel restoration and reduced motion. Whole-document axe retains incomplete checks. Spoken screen-reader and first official hosted mobile/desktop performance remain separate gates. Design targets30 seconds to understand and90 seconds to inspect are unmeasured goals.

Unslop credit: Damir Sokolovsky (@heydamir),https://github.com/heydamir/unslop,CC BY4.0,revision620163eedb3529d9cd23a3994ed8d287d06f760d. UI/Clean Slop/Humanizer apply to the new work without removing uncertainty or Codex attribution. Established notebook fonts/palette win over conflicting generic style recipes.

## Professor-facing reading order

The opening now answers three questions before asking for a long read: what fails, what was measured, and what can the visitor inspect? The selected human example shows a protein question whose fusion result is a disease. The adjacent 512-query synthetic result is a separately labeled cohort: 75 to 79 correct first answers, four fixes and no regressions versus fusion, with uncertainty against lexical controls visible at the top.

The default page then offers four ordered disclosures: review a query; compare the new five-method experiment; explore the original human-query study; inspect reproduction material. One top-level section opens at a time. Native fragment links reveal their containing section, and the existing query links continue to open the original explorer. Hidden content remains in the document and source download. The primary skip link opens and focuses the review region. Source-editor cancellation restores the overview and working listeners.

Measured default reading length at 1200px is 1,895px versus the previous published 12,578px; at 390px it is 2,951px versus 19,180px. This measures page geometry, not professor attention or usability. At the tested 390×648 frame, the complete primary action fits between y=556 and y=604. New native checks and explicit incomplete accessibility checks are recorded in reading-verification.json. Original research results, seals and experimental claims are unchanged.
