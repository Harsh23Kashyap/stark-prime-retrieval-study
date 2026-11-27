# Code and writing review

The code uses small modules for data, encoding, metrics, experiment analysis and reporting. Comments explain the query-ID namespace, crash recovery, tie handling and source attribution. Decorative headings, restated-code comments and placeholder TODOs are absent.

Removed unused encoder counters and an unused method list. Fixed the smoke report so its smaller candidate universe and bootstrap count are stated accurately. Kept standard indentation and readable names. The code is not presented as handwritten.

README and report prose use direct descriptions of the experiment and its limits. The source attribution and Codex disclosure remain. Source paper notes preserve unresolved discrepancies. No positive result is assumed in the protocol or reporting code.

Editorial self-assessment: 46/50 (directness 9, rhythm 9, trust 10, authenticity 8, density 10). This is a subjective editing check, not an AI detector or evidence of human authorship. The report is necessarily repetitive in its method comparisons; tables make that easier to scan.

Automated checks: see `results/tests.log`, `results/lint.log`, `results/clean-tests.log` and `results/clean-lint.log`. Scientific verification and reproduction evidence are recorded separately with the final results.
