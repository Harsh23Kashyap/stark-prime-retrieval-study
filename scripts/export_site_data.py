"""Export the saved STaRK study for the static failure explorer."""

import gzip
import hashlib
import html
import json
import pickle
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "website/dist"
EXT = ROOT / "results/retrieval-extension"
METHODS = [
    {"id": "dense", "label": "Dense BGE", "short": "Dense"},
    {"id": "bm25_span", "label": "BM25 · matched context", "short": "BM25 span"},
    {"id": "bm25_full", "label": "BM25 · full text", "short": "BM25 full"},
    {"id": "rrf", "label": "Fusion · matched context", "short": "Fusion span"},
    {"id": "rrf_full", "label": "Fusion · full text", "short": "Fusion full"},
]


def read_json(path):
    return json.loads(path.read_text())


def jsonl(path, human_only=False):
    rows = []
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            if not human_only or row["split"] == "human":
                rows.append(row)
    return rows


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def excerpt(node):
    details = node.get("details", {})
    if not isinstance(details, dict):
        return "No descriptive text in the released node metadata."
    texts = []
    keys = [
        "summary",
        "description",
        "mondo_definition",
        "umls_description",
        "orphanet_definition",
        "definition",
    ]
    for key in keys:
        value = details.get(key)
        if isinstance(value, str) and value.strip() and value.lower() != "nan":
            texts.append(value)
    process = details.get("goBiologicalProcess")
    if isinstance(process, dict) and isinstance(process.get("definition"), str):
        texts.append(process["definition"])
    text = " ".join(dict.fromkeys(texts))
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "No descriptive text in the released node metadata."
    return text if len(text) <= 600 else text[:597].rsplit(" ", 1)[0] + "…"


def node_record(node_id, source):
    node = source[int(node_id)]
    return {
        "id": int(node_id),
        "name": str(node["name"]),
        "type": str(node["type"]),
        "source": str(node.get("source", "")),
        "excerpt": excerpt(node),
    }


def graph_context(source, target_ids):
    folder = ROOT / "data/prime/processed"
    edge_path, type_path = folder / "edge_index.pt", folder / "edge_types.pt"
    edges = torch.load(edge_path, map_location="cpu", weights_only=True).numpy()
    edge_types = torch.load(type_path, map_location="cpu", weights_only=True).numpy()
    with (folder / "edge_type_dict.pkl").open("rb") as stream:
        names = pickle.load(stream)
    targets = set(target_ids)
    selected = np.isin(edges[0], list(targets)) | np.isin(edges[1], list(targets))
    indices = np.flatnonzero(selected)
    by_node = defaultdict(set)
    raw_counts = Counter()
    for index in indices:
        start, end = int(edges[0, index]), int(edges[1, index])
        relation = str(names[int(edge_types[index])])
        if start in targets:
            by_node[start].add((end, relation, "outgoing"))
            raw_counts[start] += 1
        if end in targets and end != start:
            by_node[end].add((start, relation, "incoming"))
            raw_counts[end] += 1
    preferred = {2257: [55462], 55462: [2257], 7437: [27618], 27618: [7437]}
    contexts, neighbors_used = {}, set()
    for node_id in sorted(targets):
        records = sorted(by_node[node_id], key=lambda r: (r[1], source[r[0]]["type"], r[0], r[2]))
        # Show reciprocal stored edges once in the preview; retain their directions.
        combined = {}
        for other, relation, direction in records:
            combined.setdefault((other, relation), []).append(direction)
        groups = defaultdict(list)
        for (other, relation), directions in combined.items():
            groups[(relation, source[other]["type"])].append((other, relation, directions))
        chosen, seen = [], set()
        for preferred_id in preferred.get(node_id, []):
            for (other, relation), directions in combined.items():
                if other == preferred_id:
                    chosen.append((other, relation, directions))
                    seen.add((other, relation))
        while len(chosen) < 8 and any(groups.values()):
            for group in sorted(groups):
                while groups[group] and (groups[group][0][0], groups[group][0][1]) in seen:
                    groups[group].pop(0)
                if groups[group] and len(chosen) < 8:
                    item = groups[group].pop(0)
                    chosen.append(item)
                    seen.add((item[0], item[1]))
        preview = []
        for other, relation, directions in chosen[:8]:
            neighbors_used.add(other)
            preview.append(
                {
                    "id": other,
                    "name": str(source[other]["name"]),
                    "type": str(source[other]["type"]),
                    "relation": relation,
                    "direction": "both" if len(set(directions)) == 2 else directions[0],
                }
            )
        contexts[str(node_id)] = {
            "neighbors": preview,
            "total": len(combined),
            "shown": len(preview),
            "rawEdgeCount": raw_counts[node_id],
            "partial": len(preview) < len(combined),
        }
    return (
        contexts,
        neighbors_used,
        {
            "edge_index.pt": digest(edge_path),
            "edge_types.pt": digest(type_path),
            "edge_type_dict.pkl": digest(folder / "edge_type_dict.pkl"),
        },
    )


def write_packet():
    downloads = DIST / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    reports = {
        "FINDINGS.md": "findings.md",
        "RETRIEVAL_CONTROLS.md": "retrieval-controls.md",
        "PROTOCOL.md": "protocol.md",
        "RETRIEVAL_PROTOCOL.md": "retrieval-protocol.md",
        "CONTEXT_FUSION_ADDENDUM.md": "context-fusion-addendum.md",
        "REPORT.md": "report.md",
        "FOLLOWUP.md": "followup.md",
        "NOTES.md": "paper-notes.md",
        "CASES.md": "cases.md",
        "LICENSE": "LICENSE",
    }
    for source, target in reports.items():
        shutil.copy2(ROOT / source, downloads / target)
    shutil.copy2(DIST / "research-data.json", downloads / "research-data.json")
    shutil.copy2(DIST / "node-data.json", downloads / "node-data.json")
    chosen = [
        ROOT / name
        for name in ["README.md", "LICENSE", "pyproject.toml", "uv.lock", ".python-version"]
    ]
    chosen += [ROOT / name for name in reports if name != "LICENSE"]
    for folder in ["stark_confidence", "tests", "scripts"]:
        chosen += sorted((ROOT / folder).glob("*.py"))
    chosen += [
        ROOT / "sources/upstream/LICENSE",
        ROOT / "sources/upstream/stark_qa/skb/prime.py",
        ROOT / "sources/upstream/stark_qa/tools/process_text.py",
    ]
    chosen += [
        ROOT / "results/data-check.json",
        ROOT / "results/summary.json",
        ROOT / "results/followup-summary.json",
        EXT / "summary.json",
        EXT / "rrf_full-summary.json",
    ]
    packet_readme = (
        "# Research packet\n\nThis source snapshot excludes downloaded data, models, vector caches, "
        "Git metadata, email drafts and machine-specific logs. Install uv, run `uv sync --locked`, "
        "then follow README.md. The public data/model downloads are pinned in the code. "
        "The website export additionally needs the saved benchmark outputs from those commands.\n"
    )
    with zipfile.ZipFile(downloads / "source.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("PACKET.md", packet_readme)
        for path in sorted(set(chosen)):
            archive.write(path, path.relative_to(ROOT))
    return downloads


def source_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unversioned source snapshot"


def main():
    sys.path.insert(0, str(ROOT))
    from stark_confidence.data import CODE_REVISION, DATA_REVISION, MODEL, MODEL_REVISION

    DIST.mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/prime/processed/node_info.pkl").open("rb") as stream:
        source = pickle.load(stream)
    aggregate = read_json(EXT / "summary.json")
    aggregate["methods"]["rrf_full"] = read_json(EXT / "rrf_full-summary.json")
    rankings, confidence = {}, {}
    for method in METHODS:
        name = method["id"]
        path = ROOT / "results/rankings.jsonl" if name == "dense" else EXT / f"{name}.jsonl"
        rankings[name] = {row["query_id"]: row for row in jsonl(path, human_only=True)}
        confidence_rows = jsonl(EXT / f"{name}-confidence.jsonl", human_only=True)
        confidence[name] = {}
        for row in confidence_rows:
            assert bool(row["correct"]) == bool(rankings[name][row["query_id"]]["hit1"])
            confidence[name][row["query_id"]] = row["confidence"]["score_margin_logistic"]
        assert set(rankings[name]) == set(confidence[name]) == set(range(98))
    used, targets, cases = set(), {2257, 55462, 7437, 27618}, []
    for query_id in range(98):
        baseline, fused = rankings["dense"][query_id], rankings["rrf_full"][query_id]
        a, b = bool(baseline["hit1"]), bool(fused["hit1"])
        outcome = "both_right" if a and b else "regressed" if a else "fixed" if b else "both_wrong"
        gold = set(baseline["answer_ids"])
        used.update(gold)
        case = {
            "id": query_id,
            "query": baseline["query"],
            "gold": [
                {k: v for k, v in node_record(node, source).items() if k in ["id", "name", "type"]}
                for node in sorted(gold)
            ],
            "outcome": outcome,
            "methods": {},
        }
        for method in METHODS:
            name = method["id"]
            row = rankings[name][query_id]
            assert row["answer_ids"] == baseline["answer_ids"] and row["query"] == baseline["query"]
            ids = row["ranked_ids"][:20]
            values = row["scores"][:20]
            assert len(ids) == len(set(ids)) == 20
            used.update(ids)
            targets.add(ids[0])
            case["methods"][name] = {
                "rankings": [
                    {
                        "id": int(node),
                        "name": str(source[node]["name"]),
                        "type": str(source[node]["type"]),
                        "score": float(score),
                        "correct": node in gold,
                    }
                    for node, score in zip(ids, values)
                ],
                "correct": bool(row["hit1"]),
                "recall20": float(row["recall20"]),
                "confidence": float(confidence[name][query_id]),
            }
        cases.append(case)
    outcomes = Counter(case["outcome"] for case in cases)
    assert outcomes == {"fixed": 5, "regressed": 1, "both_wrong": 76, "both_right": 16}
    for method in METHODS:
        name = method["id"]
        actual = aggregate["methods"][name]["retrieval"]["human"]
        assert np.isclose(np.mean([c["methods"][name]["correct"] for c in cases]), actual["hit1"])
        assert np.isclose(
            np.mean([c["methods"][name]["recall20"] for c in cases]), actual["recall20"]
        )
    context, neighbors, graph_hashes = graph_context(source, targets)
    used.update(neighbors)
    summary = {
        method["id"]: {
            "retrieval": {
                split: aggregate["methods"][method["id"]]["retrieval"][split]
                for split in ["test", "human"]
            },
            "confidence": {
                split: aggregate["methods"][method["id"]]["confidence"]["score_margin_logistic"][
                    split
                ]
                for split in ["test", "human"]
            },
        }
        for method in METHODS
    }
    detailed_nodes = {str(node): node_record(node, source) for node in sorted(used)}
    (DIST / "node-data.json").write_text(
        json.dumps(detailed_nodes, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        + "\n"
    )
    payload = {
        "meta": {
            "title": "STaRK-Prime Failure Explorer",
            "updated": "2026-11-27",
            "counts": {"human": 98, "train": 2000, "val": 2241, "test": 2801, "candidates": 129375},
            "outcomes": dict(outcomes),
            "dataRevision": DATA_REVISION,
            "codeRevision": CODE_REVISION,
            "model": MODEL,
            "modelRevision": MODEL_REVISION,
            "sourceCommit": source_commit(),
            "datasetUrl": f"https://huggingface.co/datasets/snap-stanford/stark/tree/{DATA_REVISION}",
            "paperUrl": "https://arxiv.org/abs/2404.13207",
            "repoUrl": "https://github.com/Harsh23Kashyap/stark-prime-retrieval-study",
            "license": "CC-BY-4.0 data; MIT implementation",
            "studyStatus": "Independent, exploratory study; no affiliation or endorsement implied.",
            "graphNote": "Verified one-hop dataset edges for inspection only. Not used by these retrievers. Direction denotes stored graph orientation, not causality.",
            "graphHashes": graph_hashes,
            "nodeDetailsFile": "node-data.json",
            "nodeDetailsSha256": digest(DIST / "node-data.json"),
        },
        "methods": METHODS,
        "summary": summary,
        "cases": cases,
        "nodes": {
            key: {field: value for field, value in node.items() if field in ["id", "name", "type"]}
            for key, node in detailed_nodes.items()
        },
        "context": context,
        "pairedComparisons": {
            "controls": aggregate["paired_comparisons"],
            "fullFusion": aggregate["methods"]["rrf_full"]["paired_comparisons"],
        },
    }
    canonical = json.dumps(
        payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()
    payload["meta"]["outputHash"] = hashlib.sha256(canonical).hexdigest()
    payload["meta"]["outputHashScope"] = (
        "Canonical payload before adding outputHash and outputHashScope."
    )
    (DIST / "research-data.json").write_text(
        json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n"
    )
    downloads = write_packet()
    qa = {
        "humanQueries": len(cases),
        "methodCount": len(METHODS),
        "rankings": 98 * 5 * 20,
        "outcomes": dict(outcomes),
        "uniqueNodes": len(used),
        "contextNodes": len(context),
        "graphEdgesVerified": True,
        "aggregateMetricsVerified": True,
        "researchDataBytes": (DIST / "research-data.json").stat().st_size,
        "researchDataSha256": digest(DIST / "research-data.json"),
        "researchDataGzipBytes": len(
            gzip.compress((DIST / "research-data.json").read_bytes(), compresslevel=9)
        ),
        "nodeDataBytes": (DIST / "node-data.json").stat().st_size,
        "nodeDataSha256": digest(DIST / "node-data.json"),
        "downloads": {
            p.name: {"bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(downloads.iterdir())
        },
    }
    with zipfile.ZipFile(downloads / "source.zip") as archive:
        names = archive.namelist()
        assert all(
            not name.startswith((".git/", ".venv/", "data/", "cache/", ".openai/"))
            for name in names
        )
        assert not any(name.endswith("EMAIL.md") for name in names)
        qa["sourceZipFiles"] = len(names)
    (ROOT / "website/qa").mkdir(exist_ok=True)
    (ROOT / "website/qa/data-export.json").write_text(json.dumps(qa, indent=2) + "\n")
    print(json.dumps(qa, indent=2))


if __name__ == "__main__":
    main()
