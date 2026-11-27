# STaRK-Prime Failure Explorer

[Live site](https://harsh23kashyap.github.io/stark-prime-retrieval-study/)

An independent research notebook for the saved STaRK-Prime study. It runs as a static website: no backend, model inference, account, API key, or paid hosting service is required.

## Build and preview

From the repository root:

```sh
python3 website/build.py
python3 -m http.server 8766 --directory website/dist
```

Open http://localhost:8766. The generated data exports are committed, so ordinary website changes require only Python's standard library. Do not open `index.html` through `file://`; browsers restrict JSON loading there.

- `template.html`: page structure and research narrative
- `style.css`: responsive paper-and-ink design, light/dark themes, print styles
- `app.js`: query filtering, method comparison, deep links, entity inspection, and chart rendering
- `analysis.mjs`: calibration bins, recall changes, and accuracy/coverage calculations
- `analysis.test.mjs`: boundary checks and agreement with the saved study summaries
- `editor.html`: local preview/editor infrastructure required by the UI skill; edits never change the repository or published site
- `dist/`: deployed files, including saved data and downloads
- `DESIGN.md`: design direction and Unslop attribution
- `QA.md`: verification and limitations

The floating toolbar changes local text size and opens a local page editor. Its download is a static HTML snapshot, not a replacement research dataset. Use the repository to make lasting changes. Browser preferences are stored locally; no analytics or tracking is installed. Google Fonts supplies the display and body fonts, with local fallbacks if blocked.

## Rebuild research data

After following the root reproduction instructions and obtaining the pinned data and graph artifacts:

```sh
uv run python scripts/export_site_data.py
uv run pytest -q tests/test_site_data_export.py
python3 website/build.py
```

The exporter checks all 98 human query IDs and recomputes the displayed aggregates from saved predictions. The entity descriptions load separately when an entity is first opened. Graph context is a capped sample for inspection, not a retrieval feature; the inspector reports sampled and total counts.

## Publish

The GitHub Actions workflow `.github/workflows/pages.yml` builds the HTML and deploys only `website/dist` to GitHub Pages after changes on `main`. It does not rerun the model or download the benchmark. The repository includes the underlying research code, protocols, reports, and saved results. Large caches, downloaded datasets, virtual environments, and local hosting credentials are excluded.

All asset paths are relative so the site works under the repository's Pages subdirectory. A selected query and comparison can be shared as `#q=40&left=dense&right=rrf_full`.

## Interpretation

“Correct” means membership in the released gold labels. Confidence concerns top-1 correctness, not Recall@20. The threshold slider is a descriptive replay of the human split, with no safety guarantee. Full-context fusion and the related comparisons are exploratory. Graph orientation is stored dataset direction, not causality. See the original protocols and reports for uncertainty and limits.

The public repository starts from a fresh snapshot. The original local research commits are retained on the local `local-study-history` branch because GitHub blocked their private commit email. Public commits use GitHub’s no-reply address. Provenance hashes naming the local research baseline refer to that retained history, not a public GitHub commit. The website’s contact address remains the project Gmail address.

## Diagnostic plots

The recall-change plot links each of the 98 points to its saved query. It compares the selected method with dense retrieval. The confidence section supports all five methods and includes observed accuracy by confidence bin, plus accuracy versus coverage at each distinct cutoff. Tied confidence scores are accepted together. The slider uses the observed range, with one empty-selection endpoint above the highest score.

Run the plot calculation checks with `node --test website/analysis.test.mjs`. These checks recompute the reported calibration error and mean recall change for each method from the exported rows. The website build and these checks also run in the Pages workflow.

The follow-up [review](REVIEW.md) records editor rollback, keyboard focus, calibration label spacing, and 200% mobile text reflow fixes. Motion uses CSS and IntersectionObserver, with reduced-motion rules and immediate keyboard updates. The source editor uses a native dialog. Calibration values also have a table view.
