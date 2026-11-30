# Hong Kong AI Startup Map

A single page directory of AI startups based in Hong Kong, for job seekers and recruiters.

Live site: https://hailey-studio.github.io/hk-ai-startup-map/

## What is included

Private companies headquartered in Hong Kong (or founded here with a team still here) where AI is central to the product. Listed, acquired and closed companies are left out.

Each company has a one line description, sectors, founding year, latest known funding, a careers link and its website. Funding and founding year are shown only when a dated public source was found, and every figure links to that source. Nothing is guessed: if no source was found, the field is blank.

"Hiring" means at least one open role was listed on the company's careers page when it was last checked.

## Nightly hiring check

A GitHub Actions job (`.github/workflows/nightly-hiring.yml`) runs every night at 02:00 Hong Kong time:

- Job boards with a public API (Ashby, Lever, Greenhouse, Workable) are counted directly.
- Other careers pages are loaded (with a headless browser when needed) and the job titles on them are compared with the previous night.
- A status only moves to "hiring" automatically when the company was already confirmed as hiring. New openings at other companies are listed in `data/hiring_review.md` for a person to confirm.
- A "hiring" status that has not been confirmed for 14 days is no longer shown.
- When pages need a person to look, the job opens (or updates) a GitHub issue labelled `hiring-review`, and closes it once nothing is left to review.

State lives in `data/hiring.json`. The job commits its changes, so run `git pull` before editing locally.

## Data

`data/companies.json` holds the published data. `index.html` is generated from `template.html` and that file:

```
python3 scripts/build.py
```

## Corrections

Spotted something wrong or missing? Email hailey.qiu@connect.hku.hk or open an issue.
