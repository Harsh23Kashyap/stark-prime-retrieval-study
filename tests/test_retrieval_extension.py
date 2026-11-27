import numpy as np
import pytest
from transformers import AutoTokenizer

from stark_confidence.data import MODEL, MODEL_REVISION
from stark_confidence.retrieval_extension import compare, fuse, visible_spans


def test_rrf_rewards_agreement_and_handles_missing_documents():
    ids, scores = fuse([10, 20], [20, 30])
    assert ids == [20, 10, 30]
    assert scores[0] == pytest.approx(1 / 61 + 1 / 62)
    assert scores[1] == pytest.approx(1 / 61)


def test_rrf_depth_and_id_ties():
    ids, _ = fuse([4, 9], [2, 8], depth=1)
    assert ids == [2, 4]


def test_visible_span_preserves_source_punctuation():
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=MODEL_REVISION, local_files_only=True)
    short = "APEX1-independent: GTF2F2 / COX-2 (beta)."
    long = "Gene/protein: APEX1-independent. " * 700
    spans = visible_spans([short, long], tokenizer)
    assert spans[0] == short
    assert long.startswith(spans[1]) and len(spans[1]) < len(long)
    original = tokenizer(long, truncation=True, max_length=512, return_offsets_mapping=True)
    assert len(spans[1]) == max(end for _, end in original["offset_mapping"])


def test_paired_bootstrap_preserves_known_differences():
    def rows(value):
        return [
            {"split": split, "hit1": value, "recall20": value}
            for split in ["test", "test", "human", "human"]
        ]

    methods = {"dense": rows(0.0), "bm25_span": rows(0.0), "bm25_full": rows(1.0), "rrf": rows(1.0)}
    results, samples = compare(methods)
    for split in ["test", "human"]:
        for pair in results[split].values():
            for metric in pair.values():
                assert metric["difference"] == 1.0
                assert metric["ci95"] == [1.0, 1.0]
                assert metric["wins"] == 2 and metric["losses"] == 0
    assert np.all([r["difference"] == 1.0 for r in samples])


def test_bm25_scores_match_hand_computed_lucene_formula():
    import bm25s

    corpus = ["kinase kinase gene", "kinase protein", "gene"]
    model = bm25s.BM25(k1=1.5, b=0.75, method="lucene")
    model.index(bm25s.tokenize(corpus, stopwords=None, show_progress=False), show_progress=False)
    idf = np.log(1 + (3 - 2 + 0.5) / (2 + 0.5))
    expected = [idf * 2 / (2 + 1.5 * (0.25 + 0.75 * 3 / 2)), idf / (1 + 1.5), 0.0]
    assert np.allclose(model.get_scores(["kinase"]), expected)
