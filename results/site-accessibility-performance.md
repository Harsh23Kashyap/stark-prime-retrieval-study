# Hosted accessibility and performance results

27 November 2026. Deployed commit `1eefbc2`; GitHub Pages run 46044463656 succeeded. All 23 deployed files returned HTTP 200 and matched the local build by SHA-256.

[Final Lighthouse report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-stark-prime-retrieval-study/niqn3osao6grnwggqi2fz6) · [Baseline report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-stark-prime-retrieval-study/e2vceteza6n0bk8fv0clah) · [Detailed checks](../website/ACCESSIBILITY_PERFORMANCE.md) · [Machine-readable evidence](site-accessibility-performance.json)

| Metric | Mobile before | Mobile after | Desktop before | Desktop after |
| --- | ---: | ---: | ---: | ---: |
| Performance | 99 | 100 | 98 | 100 |
| Automated accessibility | 97 | 100 | 97 | 100 |
| Largest contentful paint | 1.7 s | 0.9 s | 0.4 s | 0.3 s |
| Total blocking time | 0 ms | 0 ms | 0 ms | 0 ms |
| Layout shift | 0.017 | 0.004 | 0.095 | 0.008 |
| Speed Index | 1.7 s | 2.4 s | 0.5 s | 0.4 s |

Lighthouse 13.6.0, mobile Moto G Power emulation with slow 4G; desktop uses PSI custom throttling. Both final runs also score 100 Best Practices and 100 SEO. These are single-run lab results; PSI has no field data for this URL. Mobile Speed Index remains slower than the baseline. The first intermediate run had 3.9 s Speed Index; pre-rendering the actual query map reduced that to 2.4 s in the final run. No across-the-board speedup is claimed.

The final contrast fix removes the toolbar label's inline half-opacity, in addition to using readable theme colors. The hero map now renders from the committed research export during the build, before the full dataset downloads. All 98 IDs and outcome totals were independently checked against the export.

Screen-reader audit is partial: VoiceOver was actually started, Safari navigation commands attempted, and browser accessibility trees inspected. Its speech/caption output could not be captured or inspected through the available native controls. Spoken announcements and rotor behavior therefore remain unverified. VoiceOver was restored to off. Keyboard focus, skip links, native dialog handling, labelled controls, ranking lists and concise status regions were checked separately. A Lighthouse score of 100 does not certify screen-reader compatibility or WCAG conformance.

The implementation keeps the existing design and research results. Font licenses are included; fonts are hosted locally. UI Skills was used through npx. See the detailed report for the selected guidance and Unslop credit.
