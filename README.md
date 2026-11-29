# Hong Kong AI Startup Map

A single page directory of AI startups based in Hong Kong, for job seekers and recruiters.

Live site: https://hailey-studio.github.io/hk-ai-startup-map/

## What is included

Private companies headquartered in Hong Kong (or founded here with a team still here) where AI is central to the product. Listed, acquired and closed companies are left out.

Each company has a one line description, sectors, founding year, latest known funding, a careers link and its website. Funding and founding year are shown only when a dated public source was found, and every figure links to that source. Nothing is guessed: if no source was found, the field is blank.

"Hiring" means at least one open role was listed on the company's careers page on the last update date.

## Data

`data/companies.json` holds the published data. `index.html` is generated from `template.html` and that file:

```
python3 scripts/build.py
```

## Corrections

Spotted something wrong or missing? Email hailey.qiu@connect.hku.hk or open an issue.
