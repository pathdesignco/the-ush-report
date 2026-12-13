# The USH Report

Usher Syndrome News, Research and Trials

A single-page site that collects news, clinical trials, publications and funding updates on Usher syndrome in one timeline, with a summary tab and a directory of notable researchers, clinicians and advocates.

- `index.html` is the site itself: no build step.
- `feed.json` holds the newest PubMed papers and ClinicalTrials.gov trials shown on the "Latest (auto)" tab. A scheduled GitHub Action (`.github/workflows/update-feed.yml`, running `scripts/update_feed.py`) refreshes it about every 12 hours. The Timeline and Notable people tabs are curated by hand.
- Compiled December 12, 2026 from public web sources. It is not a live feed, so entries need to be updated by hand.
- This is general information, not medical advice.

## Run locally

Serve the folder (for example `python3 -m http.server`) and open `http://localhost:8000`. Opening `index.html` directly works except for the Latest tab, which needs a web address to load `feed.json`.

## Publish with GitHub Pages

In the repository, go to Settings, then Pages. Under "Build and deployment," choose "Deploy from a branch," select the `main` branch and the `/ (root)` folder, and save. The site appears at `https://<owner>.github.io/<repo>/` after a minute or two.
