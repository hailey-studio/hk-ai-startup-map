"""Build index.html from template.html + data/companies.json.

Usage: python3 scripts/build.py [YYYY-MM-DD]
"""
import json, os, sys, datetime
sys.path.insert(0, os.path.dirname(__file__))
from merge import SECTORS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = ["name", "website", "description", "sectors", "founded", "founded_source",
        "funding", "careers_url", "hiring"]

day = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today()
full = os.path.join(ROOT, "data", "working", "companies_full.json")
data = json.load(open(full if os.path.exists(full) else os.path.join(ROOT, "data", "companies.json")))
drop = set(json.load(open(os.path.join(ROOT, "data", "working", "excluded.json"))).keys()) if os.path.exists(os.path.join(ROOT, "data", "working", "excluded.json")) else set()
data = [c for c in data if c["name"] not in drop]
ov_path = os.path.join(ROOT, "data", "working", "overrides.json")
if os.path.exists(ov_path):
    ov = json.load(open(ov_path))
    for c in data:
        for k, v in ov.get(c["name"], {}).items():
            if not k.startswith("_"): c[k] = v
slim = [{k: c.get(k) for k in KEEP} for c in data]
html = open(os.path.join(ROOT, "template.html")).read()
html = (html.replace("/*DATA*/[]", json.dumps(slim, ensure_ascii=False))
            .replace("/*SECTORS*/[]", json.dumps(SECTORS))
            .replace("__UPDATED__", f"{day.day} {day.strftime('%B %Y')}"))
for ch in "–—":
    if ch in html:
        print(f"warning: dash character {ch!r} found in output")
open(os.path.join(ROOT, "index.html"), "w").write(html)
json.dump(slim, open(os.path.join(ROOT, "data", "companies.json"), "w"), ensure_ascii=False, indent=1)
print(f"index.html built with {len(slim)} companies, updated {day}")
