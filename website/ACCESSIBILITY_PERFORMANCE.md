# Accessibility and performance audit

27 November 2026. Existing research notebook design retained; UI and Unslop guidance applied. UI Skills was read through `npx --yes ui-skills@0.2.4`, using `wshobson/screen-reader-testing` and `ibelick/fixing-motion-performance`.

## Hosted baseline

Google PageSpeed Insights, Lighthouse 13.6.0, initial navigation, single session, HeadlessChromium 157.0.8103.38. Mobile: emulated Moto G Power, slow 4G. Desktop: emulated desktop, custom throttling. These are lab measurements, not field Core Web Vitals; PSI reports no field data.

Baseline report: https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-stark-prime-retrieval-study/e2vceteza6n0bk8fv0clah

| Measurement | Mobile before | Desktop before |
| --- | ---: | ---: |
| Performance | 99 | 98 |
| Accessibility | 97 | 97 |
| First contentful paint | 1.7 s | 0.4 s |
| Largest contentful paint | 1.7 s | 0.4 s |
| Total blocking time | 0 ms | 0 ms |
| Cumulative layout shift | 0.017 | 0.095 |
| Speed index | 1.7 s | 0.5 s |

The automatic accessibility failure identifies the floating toolbar's `size-label` contrast. Render-blocking requests estimate 730 ms mobile / 180 ms desktop potential savings; savings estimates are not promises.

## Changes

- Toolbar text and buttons use the theme's readable text color in both themes.
- The rankings panel no longer announces all 40 entries as a live region. A separate atomic status gives the selected query, outcome, and compared methods. Empty selections have a short status too.
- A link skips the 98 query buttons directly to the selected rankings, with focusable destination.
- Explicit list semantics preserve the ranking lists when Safari suppresses unstyled list semantics.
- Header and footer have explicit landmark roles inside the required editable main wrapper.
- The existing two fonts are served locally as WOFF2 and preloaded, removing the external render-blocking font stylesheet. Font licenses are included. The outcome map reserves its aspect ratio before data arrives.
- Search strings are indexed once per query/method. Empty searches skip text matching; unchanged rankings are retained instead of replacing their DOM on each keystroke.

## Manual checks and limits

Browser accessibility trees were inspected in Chrome and Safari. Local keyboard/DOM checks confirmed labelled native method/search/slider controls; skip-link focus reaches `query-detail`; two ranking lists remain exposed; the entity dialog has an accessible title, starts on Close, closes with Escape and returns focus to the invoking RBPMS button; search RBPMS gives 1 query, an unmatched search gives 0, and Reset restores 98. At 390 px the document remains 390 px wide. No browser console errors were observed.

Actual macOS VoiceOver was enabled in System Settings, its first-launch welcome accepted, and its running process verified. Safari rotor commands were attempted. The available native application surface could not expose VoiceOver's caption panel or spoken output (VoiceOver app inspection timed out), so announcements and rotor behavior were not independently verified. VoiceOver was returned to its original off setting, confirmed in System Settings. This is a partial screen-reader audit, not a screen-reader pass or WCAG certification. NVDA, JAWS, and mobile screen readers were not tested.

Unslop process credit: Damir Sokolovsky (@heydamir), CC BY 4.0, https://heydamir.design/unslop.
