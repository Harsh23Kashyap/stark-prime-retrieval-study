# Five highest-confidence incorrect human retrievals

Cases were selected by the predeclared score+margin confidence model, descending probability, with query ID as the tie-breaker. These are the highest-confidence errors in this set, but their probabilities are only 15% to 19%. They are not examples of 90%-confidence mistakes. Full questions, predicted documents and gold examples are in `results/human-error-cases.json`.

| Query ID | Predicted correctness | Retrieval | Labelled answer | Interpretation |
|---|---:|---|---|---|
|89|0.1919|HOXD1|HOXD11|Both descriptions discuss homeobox genes and limb development. The question's deletion-of-nearby-HOXD constraint is more specific than that shared wording. This is fine-grained entity confusion.|
|78|0.1886|Signaling by FLT3 ITD and TKD mutants|STAT5 activation downstream of FLT3 ITD mutants|The result matches the named mutation context; the label identifies a downstream activation pathway. The retriever favored a broader subject match.|
|47|0.1734|GTF2F2|RNA Polymerase II pathway entities|The result repeats the entity named in the question, rather than returning the labelled target. The question asks for a polymerase while labels identify pathways, so task conventions and label interpretation also deserve inspection. This alone does not establish an annotation error.|
|93|0.1589|Major pathway of rRNA processing in the nucleolus and cytosol|RNA Polymerase I Transcription|Both share nucleolar/rRNA language. The predicted name emphasizes processing, while the label emphasizes transcription.|
|36|0.1530|APEX1-Independent Resolution of AP Sites via the Single Nucleotide Replacement Pathway|Abasic sugar-phosphate removal via the single-nucleotide replacement pathway|The query requires APEX1 and POLB; the retrieved title explicitly says APEX1-independent. Shared pathway wording can outweigh a decisive qualifier in this embedding baseline.|

These explanations come from the query wording, entity names and released document text. They are interpretations, not causal findings from an ablation, and they do not independently validate the biological labels. The representation omits explicit edges and can truncate documents. A follow-up could test query-target typing and constraint checks, holding the corpus and evaluation splits fixed.
