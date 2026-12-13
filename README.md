# The USH Report

Usher Syndrome News, Research and Trials

A live feed of Usher syndrome news, clinical trials, publications and funding updates, with a Resources page (research, donate, learn more), a plain-language summary tab and a directory of notable researchers, clinicians and advocates.

- `index.html` is the site itself: no build step.
- `feed.json` holds the newest PubMed papers and ClinicalTrials.gov trials, which the page merges into the feed with the hand-curated items. A GitHub Action (`.github/workflows/update-feed.yml`, running `scripts/update_feed.py`) refreshes it every day at 12 am and 12 pm New York time.
- Each item has a short AI summary button. Summaries for the hand-curated items and for the papers and trials already in `feed.json` were written when they were added. New items get an AI summary only if a repository secret named `ANTHROPIC_API_KEY` exists (Settings, Secrets and variables, Actions). Without it, new items appear without a summary button.
- News, funding and people entries are curated by hand in `index.html`.
- This is general information, not medical advice.

## Run locally

Serve the folder (for example `python3 -m http.server`) and open `http://localhost:8000`. Opening `index.html` directly works, but the PubMed and trial entries need a web address to load `feed.json`.

## Publish with GitHub Pages

In the repository, go to Settings, then Pages. Under "Build and deployment," choose "Deploy from a branch," select the `main` branch and the `/ (root)` folder, and save. The site appears at `https://<owner>.github.io/<repo>/` after a minute or two.
