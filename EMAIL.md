From: harsh.kashyap2001@gmail.com
To: jure@cs.stanford.edu
Subject: STaRK-Prime: higher recall, persistent confidence shift
Status: Unsent local draft. Website and repository links added; nothing has been sent.

Dear Professor Leskovec,

I'm Harsh Kashyap, a software engineer studying retrieval reliability. I extended a small STaRK-Prime experiment with BM25 and fixed reciprocal rank fusion.

Over the full 129,375 candidates, full-text fusion raised human Recall@20 from 35.58% to 45.65% on the 98 human queries. The exploratory paired bootstrap interval for the gain was 2.80 to 17.74 percentage points. BM25 alone still had the highest observed top-1 accuracy, by one query over fusion.

The confidence shift persisted: fusion's confidence model, fitted only on synthetic training queries, predicted 11.96% correctness on human queries, versus 21.43% observed. Its calibration error was 0.0033 on synthetic test queries and 0.0947 on human queries.

I kept matched-context controls, saved every prediction and inspected the changed hits and errors. These are exploratory results on a small human set. Codex handled implementation and execution on my Mac.

I built a small explorer so the cases are easy to inspect:
https://harsh23kashyap.github.io/stark-prime-retrieval-study/

Query 35 is fixed by fusion, while query 40 regresses from a protein to its associated syndrome. The explorer includes all 98 queries, rankings, source descriptions, and verified graph context. Code, protocols, and saved results are here:
https://github.com/Harsh23Kashyap/stark-prime-retrieval-study

Would answer-type consistency be worth testing as a confidence feature before moving to graph-aware retrieval? I'd be glad to take on a small evaluation or tooling task in this direction.

Best regards,
Harsh Kashyap
