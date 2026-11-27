import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import snapshot_download
from transformers import AutoModel, AutoTokenizer

from .data import MODEL, MODEL_REVISION, document, sha256, write_json

INSTRUCTION = "Represent this sentence for searching relevant passages: "


class Encoder:
    def __init__(self, root, device="auto"):
        self.root = Path(root)
        self.device = (
            ("mps" if torch.backends.mps.is_available() else "cpu") if device == "auto" else device
        )
        path = snapshot_download(
            MODEL,
            revision=MODEL_REVISION,
            allow_patterns=[
                "config.json",
                "model.safetensors",
                "tokenizer.json",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "vocab.txt",
            ],
        )
        write_json(
            self.root / "results/model-manifest.json",
            {
                "model": MODEL,
                "revision": MODEL_REVISION,
                "files": [
                    {"name": asset.name, "sha256": sha256(asset), "bytes": asset.stat().st_size}
                    for asset in sorted(Path(path).iterdir())
                    if asset.is_file()
                ],
            },
        )
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModel.from_pretrained(path, local_files_only=True).eval().to(self.device)
        self.batch_size = 32

    def batch(self, texts):
        tokens = self.tokenizer(
            texts, padding=True, truncation=True, max_length=512, return_tensors="pt"
        )
        with torch.inference_mode():
            out = self.model(**{k: v.to(self.device) for k, v in tokens.items()})
            vectors = torch.nn.functional.normalize(out.last_hidden_state[:, 0].float(), p=2, dim=1)
        return vectors.cpu().numpy()

    def checked_device(self):
        texts = [
            "A protein involved in cell signaling.",
            INSTRUCTION + "Which drugs target this gene?",
        ]
        accelerated = self.batch(texts)
        chosen = self.device
        if chosen != "cpu":
            self.model.to("cpu")
            self.device = "cpu"
            reference = self.batch(texts)
            difference = float(np.max(np.abs(reference - accelerated)))
            if np.allclose(reference, accelerated, atol=2e-4, rtol=2e-3):
                self.device = chosen
                self.model.to(chosen)
            write_json(
                self.root / "results/device-check.json",
                {
                    "requested_device": chosen,
                    "selected_device": self.device,
                    "max_abs_difference": difference,
                    "tolerance_atol": 2e-4,
                },
            )
        else:
            write_json(self.root / "results/device-check.json", {"selected_device": "cpu"})

    def encode(self, texts, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        progress = path.with_suffix(".progress.json")
        signature = hashlib.sha256()
        signature.update((MODEL_REVISION + ":cls:l2:512").encode())
        for text in texts:
            encoded_text = text.encode()
            signature.update(len(encoded_text).to_bytes(8, "little"))
            signature.update(encoded_text)
        fingerprint = signature.hexdigest()
        start = 0
        truncated = 0
        previous_seconds = 0.0
        if progress.exists():
            state = json.loads(progress.read_text())
            if state.get("fingerprint") != fingerprint:
                raise ValueError(f"Encoding inputs changed: clear {path.parent} before rerunning")
            start, truncated = state["completed"], state["truncated"]
            previous_seconds = state["seconds"]
        if start == len(texts):
            return np.load(path, mmap_mode="r")
        if start:
            matrix = np.lib.format.open_memmap(path, mode="r+")
        else:
            matrix = np.lib.format.open_memmap(
                path, mode="w+", dtype="float32", shape=(len(texts), 384)
            )
        before = time.monotonic()
        i = start
        while i < len(texts):
            batch = texts[i : i + self.batch_size]
            try:
                vectors = self.batch(batch)
            except RuntimeError:
                if self.batch_size > 1:
                    self.batch_size = max(1, self.batch_size // 2)
                    if self.device == "mps":
                        torch.mps.empty_cache()
                    continue
                if self.device != "cpu":
                    self.device = "cpu"
                    self.model.to("cpu")
                    continue
                raise
            assert vectors.shape == (len(batch), 384) and np.isfinite(vectors).all()
            assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=2e-5)
            lengths = self.tokenizer(batch, truncation=False, verbose=False)["input_ids"]
            truncated += sum(len(ids) > 512 for ids in lengths)
            matrix[i : i + len(batch)] = vectors
            i += len(batch)
            matrix.flush()
            write_json(
                progress,
                {
                    "completed": i,
                    "total": len(texts),
                    "truncated": truncated,
                    "fingerprint": fingerprint,
                    "seconds": previous_seconds + time.monotonic() - before,
                    "device": self.device,
                    "batch_size": self.batch_size,
                },
            )
            if i % (self.batch_size * 32) == 0 or i == len(texts):
                print(f"{path.name}: {i}/{len(texts)} on {self.device}", flush=True)
        return matrix


def encode_all(root, nodes, rows, device="auto", smoke=False):
    root = Path(root)
    cache = root / ("cache/smoke" if smoke else "cache/full")
    cache.mkdir(parents=True, exist_ok=True)
    ids = np.array(sorted(nodes), dtype=np.int64)
    if smoke:
        ids = ids[:512]
    texts = [document(nodes[int(node)]) for node in ids]
    output = root / "smoke" if smoke else root
    encoder = Encoder(output, device)
    encoder.checked_device()
    pilot_size = min(512, len(texts))
    encoder.encode(texts[:pilot_size], cache / "pilot.npy")
    state = json.loads((cache / "pilot.progress.json").read_text())
    write_json(
        output / "results/encoding-pilot.json",
        {
            **state,
            "projected_corpus_seconds": state["seconds"] / pilot_size * len(ids),
            "candidate_count": len(ids),
            "model": MODEL,
            "model_revision": MODEL_REVISION,
        },
    )
    print("Encoding pilot:", (output / "results/encoding-pilot.json").read_text(), flush=True)
    docs = encoder.encode(texts, cache / "documents.npy")
    np.save(cache / "candidate_ids.npy", ids)
    queries = [INSTRUCTION + row["query"] for row in rows]
    query_vectors = encoder.encode(queries, cache / "queries.npy")
    write_json(cache / "query-keys.json", [[r["query_set"], r["query_id"]] for r in rows])
    manifest = {
        "model": MODEL,
        "revision": MODEL_REVISION,
        "documents_sha256": sha256(cache / "documents.npy"),
        "queries_sha256": sha256(cache / "queries.npy"),
        "query_keys_sha256": sha256(cache / "query-keys.json"),
        "candidate_ids_sha256": sha256(cache / "candidate_ids.npy"),
        "document_count": len(ids),
        "query_count": len(rows),
        "representation": "PrimeSKB text-only; add_rel=False, compact=False; max_tokens=512",
    }
    manifest_path = cache / "manifest.json"
    if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
        raise ValueError("Cached encoding artifacts changed; archive the cache before rerunning")
    write_json(manifest_path, manifest)

    return docs, query_vectors, ids
