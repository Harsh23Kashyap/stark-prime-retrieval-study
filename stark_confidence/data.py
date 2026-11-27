import ast
import csv
import hashlib
import json
import pickle
import urllib.request
import zipfile
from pathlib import Path

DATA_REVISION = "88269e23e90587f99476c5dd74e235a0877e69be"
CODE_REVISION = "b246b9490b1dc216892ce78303140014506932c1"
MODEL = "BAAI/bge-small-en-v1.5"
MODEL_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        temp = path.with_suffix(path.suffix + ".part")
        with urllib.request.urlopen(url, timeout=120) as source, temp.open("wb") as out:
            while chunk := source.read(1024 * 1024):
                out.write(chunk)
        temp.replace(path)
    return {"url": url, "path": str(path), "bytes": path.stat().st_size, "sha256": sha256(path)}


def prepare(root):
    root = Path(root)
    source = root / "data/source"
    paths = ["skb/prime/processed.zip"] + [
        f"qa/prime/{name}"
        for name in [
            "stark_qa/stark_qa.csv",
            "stark_qa/stark_qa_human_generated_eval.csv",
            "split/train.index",
            "split/val.index",
            "split/test.index",
            "split/test-0.1.index",
        ]
    ]
    manifest = []
    for name in paths:
        manifest.append(
            download(
                f"https://huggingface.co/datasets/snap-stanford/stark/resolve/{DATA_REVISION}/{name}",
                source / name,
            )
        )
    for name in ["LICENSE", "stark_qa/skb/prime.py", "stark_qa/tools/process_text.py"]:
        manifest.append(
            download(
                f"https://raw.githubusercontent.com/snap-stanford/stark/{CODE_REVISION}/{name}",
                root / "sources/upstream" / name,
            )
        )
    write_json(root / "results/source-manifest.json", manifest)
    target = root / "data/prime"
    with zipfile.ZipFile(source / paths[0]) as archive:
        for member in archive.infolist():
            dest = (target / member.filename).resolve()
            if not dest.is_relative_to(target.resolve()):
                raise ValueError(f"Unsafe archive member: {member.filename}")
        if not (target / "processed/node_info.pkl").exists():
            archive.extractall(target)
    # This pickle is from the pinned official release, not a user-supplied object.
    with (target / "processed/node_info.pkl").open("rb") as stream:
        nodes = clean_dict(pickle.load(stream))
    ids = sorted(nodes)
    assert len(ids) == 129375 and len(set(ids)) == len(ids)
    candidates = set(ids)
    rows = []
    qa_root = source / "qa/prime"
    split_ids = {}
    for split in ["train", "val", "test"]:
        split_ids[split] = set(map(int, (qa_root / f"split/{split}.index").read_text().split()))
    assert not (split_ids["train"] & split_ids["val"])
    assert not (split_ids["train"] & split_ids["test"])
    assert not (split_ids["val"] & split_ids["test"])
    for query_set, filename in [
        ("synthetic", "stark_qa.csv"),
        ("human", "stark_qa_human_generated_eval.csv"),
    ]:
        with (qa_root / "stark_qa" / filename).open() as stream:
            for row in csv.DictReader(stream):
                qid = int(row["id"])
                gold = sorted(set(ast.literal_eval(row["answer_ids"])))
                assert gold and set(gold) <= candidates
                split = (
                    "human"
                    if query_set == "human"
                    else next(s for s, indices in split_ids.items() if qid in indices)
                )
                rows.append(
                    dict(
                        query_set=query_set,
                        query_id=qid,
                        split=split,
                        query=row["query"],
                        answer_ids=gold,
                    )
                )
    keys = [(r["query_set"], r["query_id"]) for r in rows]
    assert len(set(keys)) == len(keys)
    assert len(rows) == 11204 + 98
    assert sum(r["query_set"] == "synthetic" for r in rows) == sum(map(len, split_ids.values()))
    write_json(
        root / "results/data-check.json",
        {
            "candidates": len(ids),
            "queries": len(rows),
            "splits": {s: sum(r["split"] == s for r in rows) for s in [*split_ids, "human"]},
            "dataset_revision": DATA_REVISION,
            "upstream_revision": CODE_REVISION,
        },
    )
    return nodes, rows


def clean_dict(data):
    return {
        key: clean_dict(value) if isinstance(value, dict) else value
        for key, value in data.items()
        if isinstance(value, dict) or str(value) not in ["", "nan"]
    }


def document(node):
    """Text-only PrimeSKB.get_doc_info, adapted under the upstream MIT license."""
    text = f"- name: {node['name']}\n- type: {node['type']}\n- source: {node['source']}\n"
    labels = {
        "name": "gene name",
        "type_of_gene": "gene types",
        "alias": "other gene names",
        "other_names": "extended other gene names",
        "genomic_pos": "genomic position",
        "generif": "PubMed text",
        "interpro": "protein family and classification information",
        "summary": "protein summary text",
    }
    features = []
    for key, value in node.get("details", {}).items():
        if str(value) in ["", "nan"] or key.startswith("_") or "_id" in key:
            continue
        if node["type"] == "gene/protein" and key in labels:
            if key == "interpro":
                value = [value] if isinstance(value, dict) else value
                value = [v["desc"] for v in value]
            if key == "generif":
                value = "; ".join(v["text"] for v in value)
                value = " ".join(value.split(" ")[:50000])
            if key == "genomic_pos" and isinstance(value, list):
                value = value[0]
            features.append(f"  - {key} ({labels[key]}): {value}\n")
        else:
            features.append(f"  - {key}: {value}\n")
    return text + ("- details:\n" + "".join(features) if features else "")
