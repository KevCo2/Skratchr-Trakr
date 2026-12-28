# Michigan Scratch-Off Tracker (self-updating)

- `index.html`: the page. Loads `data.json` and shows when it was last updated.
- `data.json`: prize counts. Seeded with the Oct 8, 2026 snapshot; replaced by the daily refresh.
- `scripts/update.py`: fetches every game from ScratchOdds, validates, rewrites `data.json`. Standard library only.
- `.github/workflows/refresh.yml`: runs the script daily on GitHub and commits the new file.

## Run it
- GitHub: push this folder to a repo, turn on GitHub Pages (branch root). The workflow keeps it fresh.
- Anywhere else (Manus, a server): host the folder as static files and schedule `python scripts/update.py` once a day.

## First run
`python scripts/update.py --selftest` checks the parser. The first live run has not been tested against the real site's HTML.
Run it once by hand and read the WARN lines. If it fails validation, `data.json` stays as it was.
