"""Build index.html from template.html + company data + data/hiring.json.

Usage: python3 scripts/build.py
Company data comes from data/working/companies_full.json (local research notes,
with excluded.json and overrides.json applied) when present, otherwise from the
published data/companies.json (this is what the nightly job on GitHub uses).
"""
import json, os, sys, datetime
sys.path.insert(0, os.path.dirname(__file__))
from merge import SECTORS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIRING_FRESH_DAYS = 14
KEEP = ["name", "website", "description", "sectors", "founded", "founded_source",
        "funding", "careers_url", "hiring", "hiring_checked", "hiring_count"]


def p(*parts):
    return os.path.join(ROOT, *parts)


def load_companies():
    full = p("data", "working", "companies_full.json")
    if not os.path.exists(full):
        return json.load(open(p("data", "companies.json")))
    data = json.load(open(full))
    if os.path.exists(p("data", "working", "excluded.json")):
        drop = set(json.load(open(p("data", "working", "excluded.json"))))
        data = [c for c in data if c["name"] not in drop]
    if os.path.exists(p("data", "working", "overrides.json")):
        ov = json.load(open(p("data", "working", "overrides.json")))
        for c in data:
            for k, v in ov.get(c["name"], {}).items():
                if not k.startswith("_"):
                    c[k] = v
    return data


def fmt(d):
    d = datetime.date.fromisoformat(d)
    return f"{d.day} {d.strftime('%B %Y')}"


def main():
    today = datetime.date.today()
    data = load_companies()
    hiring = json.load(open(p("data", "hiring.json")))
    meta = json.load(open(p("data", "meta.json")))
    for c in data:
        e = hiring["companies"].get(c["name"])
        c["hiring"], c["hiring_checked"], c["hiring_count"] = None, None, None
        if not e:
            continue
        c["careers_url"] = e["url"]
        conf = e.get("confirmed")
        fresh = conf and (today - datetime.date.fromisoformat(conf)).days <= HIRING_FRESH_DAYS
        if fresh and e.get("hiring") is not None:
            c["hiring"], c["hiring_checked"] = e["hiring"], conf
            if e.get("mode") == "api" and e.get("hiring"):
                c["hiring_count"] = e.get("count") or len(e.get("roles") or [])
    slim = [{k: c.get(k) for k in KEEP} for c in data]
    last_check = hiring["meta"].get("last_run") or hiring["meta"]["baseline"]
    html = open(p("template.html")).read()
    html = (html.replace("/*DATA*/[]", json.dumps(slim, ensure_ascii=False))
                .replace("/*SECTORS*/[]", json.dumps(SECTORS))
                .replace("__UPDATED__", fmt(meta["data_updated"]))
                .replace("__HIRING_CHECKED__", fmt(last_check)))
    for ch in "–—":
        if ch in html:
            print(f"warning: dash character {ch!r} found in output")
    open(p("index.html"), "w").write(html)
    json.dump(slim, open(p("data", "companies.json"), "w"), ensure_ascii=False, indent=1)
    print(f"index.html built: {len(slim)} companies, {sum(c['hiring'] is True for c in slim)} hiring, "
          f"data {meta['data_updated']}, hiring check {last_check}")


if __name__ == "__main__":
    main()
