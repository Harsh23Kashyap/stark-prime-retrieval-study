# Run history

## Attempt01: preservation gate, before encoding or scoring

Command: `PYTHONPATH=. .venv/bin/python experiments/type-routing-v2/run.py run`, implementation260b28d.

The preservation check stopped because an experiment-cache exclusion had been added to the tracked `.gitignore`, which the baseline seal also covers. No query was encoded or scored and no primary output or run seal was created. Log: `runs/01/results/first-run.log`.

Restored the original `.gitignore` byte-for-byte. Local cache exclusions now use `.git/info/exclude`. Kept the original baseline seal and registered protocol unchanged. Attempt02 writes to a separate `runs/02` directory. The cohort, methods, metrics and bootstrap are unchanged; this correction follows a pre-scoring integrity failure.
