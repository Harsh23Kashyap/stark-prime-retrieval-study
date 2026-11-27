import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

from stark_confidence.data import clean_dict, document


def test_formatter_matches_pinned_upstream_on_all_nodes():
    root = Path(__file__).resolve().parents[1]
    path = root / "sources/upstream/stark_qa/skb/prime.py"
    nodes_path = root / "data/prime/processed/node_info.pkl"
    if not path.exists() or not nodes_path.exists():
        pytest.skip("Run prepare to download official data and formatter")
    import pickle

    with nodes_path.open("rb") as stream:
        nodes = clean_dict(pickle.load(stream))
    tree = ast.parse(path.read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "PrimeSKB")
    method = next(
        n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "get_doc_info"
    )
    namespace = {}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), "exec"), namespace)

    class Adapter:
        node_info = nodes

        def __getitem__(self, key):
            return SimpleNamespace(**nodes[key])

    adapter = Adapter()
    for key, value in nodes.items():
        assert document(value) == namespace["get_doc_info"](
            adapter, key, add_rel=False, compact=False
        )


def test_formatter_omits_internal_fields_and_preserves_gene_descriptions():
    node = {
        "name": "X",
        "type": "gene/protein",
        "source": "Y",
        "details": {
            "summary": "Description",
            "_private": "secret",
            "some_id": 1,
            "generif": [{"text": "one"}, {"text": "two"}],
        },
    }
    text = document(node)
    assert "protein summary text" in text and "one; two" in text
    assert "secret" not in text and "some_id" not in text
