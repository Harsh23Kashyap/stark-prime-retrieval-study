import argparse
import json
import platform
import subprocess
import time
from pathlib import Path

import torch

from .data import prepare, write_json
from .encode import encode_all
from .report import report
from .study import analyze, retrieve, select_queries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "encode", "reproduce", "analyze"])
    parser.add_argument("--device", choices=["auto", "cpu", "mps"], default="auto")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    root = Path.cwd()
    started = time.monotonic()
    torch.set_num_threads(8)
    from threadpoolctl import threadpool_limits

    threadpool_limits(limits=8)
    if args.command == "analyze":
        output = root / "smoke" if args.smoke else root
        records = [
            json.loads(line)
            for line in (output / "results/rankings.jsonl").read_text().splitlines()
        ]
        nodes, _ = prepare(root)
        summary = analyze(output, records, resamples=50 if args.smoke else 2000)
        report(output, records, summary, nodes)
        return
    nodes, all_rows = prepare(root)
    if args.command == "prepare":
        return
    rows = select_queries(all_rows)
    if args.smoke:
        rows = [
            r
            for split in ["train", "val", "test", "human"]
            for r in [q for q in rows if q["split"] == split][:12]
        ]
    output = root / "smoke" if args.smoke else root
    write_json(output / "results/query-selection.json", rows)
    docs, queries, ids = encode_all(root, nodes, rows, args.device, args.smoke)
    if args.command == "encode":
        return
    (output / "results").mkdir(parents=True, exist_ok=True)
    records = retrieve(output, docs, queries, ids, rows)
    summary = analyze(output, records, resamples=50 if args.smoke else 2000)
    report(output, records, summary, nodes)
    write_json(
        output / "results/run.json",
        {
            "seconds": time.monotonic() - started,
            "python": platform.python_version(),
            "platform": platform.platform(),
            "torch": torch.__version__,
            "selected_queries": len(rows),
            "candidate_count": len(ids),
            "smoke": args.smoke,
            "packages": subprocess.check_output(["uv", "pip", "freeze"], text=True).splitlines(),
        },
    )


if __name__ == "__main__":
    main()
