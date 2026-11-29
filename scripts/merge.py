"""Merge raw agent outputs into data/companies.json and validate.

Usage: python3 scripts/merge.py
"""
import json, re, sys, glob, os
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data", "working", "companies_full.json")

SECTORS = ["Fintech", "Insurtech", "Healthcare & Biotech", "Robotics & Hardware",
           "Enterprise Software", "Generative AI", "Computer Vision", "Speech & Language",
           "Logistics & Supply Chain", "PropTech & Construction", "Education",
           "Legal & Compliance", "Climate & Energy", "Retail & Marketing", "Mobility",
           "Cybersecurity", "Media & Entertainment", "Data & Infrastructure"]

DASHES = re.compile("[‒–—―−]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?<![\d-])(?:\+852[ -]?)?\d{4}[ ]?\d{4}(?![\d-])")
DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def domain(url):
    h = urlparse(url or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def clean_text(s):
    if not isinstance(s, str):
        return s
    s = DASHES.sub(",", s)  # flagged below anyway
    return re.sub(r"\s+", " ", s).strip()


def main():
    merged, problems, seen = [], [], {}
    for path in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        try:
            rows = json.load(open(path))
        except Exception as e:
            problems.append(f"{os.path.basename(path)}: cannot parse ({e})")
            continue
        for r in rows:
            name = r.get("name", "?")
            tag = f"{name} [{os.path.basename(path)}]"
            for k in ("description", "name"):
                if isinstance(r.get(k), str) and DASHES.search(r[k]):
                    problems.append(f"{tag}: dash in {k} (auto-replaced, review wording)")
                r[k] = clean_text(r.get(k))
            blob = json.dumps(r, ensure_ascii=False)
            if EMAIL.search(blob):
                problems.append(f"{tag}: contains an email address")
            if PHONE.search(r.get("description") or "") or PHONE.search(r.get("notes") or ""):
                problems.append(f"{tag}: possible phone number")
            if not r.get("website", "").startswith("http"):
                problems.append(f"{tag}: missing website"); continue
            r["sectors"] = [s for s in r.get("sectors", []) if s in SECTORS]
            if not r["sectors"]:
                problems.append(f"{tag}: no valid sector")
            f = r.get("funding")
            if f and not (f.get("source_url") and f.get("source_date")):
                problems.append(f"{tag}: funding without source/date, dropped")
                r["funding"] = None
            elif f and not DATE.match(str(f["source_date"])):
                problems.append(f"{tag}: odd funding date {f['source_date']}")
            if r.get("founded") and not (r.get("founded_source") or {}).get("url"):
                problems.append(f"{tag}: founded without source, dropped")
                r["founded"] = None
            if r.get("hiring") and not r.get("careers_url"):
                problems.append(f"{tag}: hiring true but no careers_url, set null")
                r["hiring"] = None
            d = domain(r["website"])
            if d in seen:
                problems.append(f"{tag}: duplicate of {seen[d]['name']}, merged sectors")
                seen[d]["sectors"] = list(dict.fromkeys(seen[d]["sectors"] + r["sectors"]))[:2]
                continue
            r["_source_file"] = os.path.basename(path)
            seen[d] = r
            merged.append(r)
    merged.sort(key=lambda r: r["name"].lower())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(merged, open(OUT, "w"), ensure_ascii=False, indent=1)
    n = len(merged)
    print(f"{n} companies -> {OUT}")
    print(f"  with funding source: {sum(1 for r in merged if r.get('funding'))}")
    print(f"  with founded year:   {sum(1 for r in merged if r.get('founded'))}")
    print(f"  hiring true:         {sum(1 for r in merged if r.get('hiring') is True)}")
    from collections import Counter
    c = Counter(s for r in merged for s in r["sectors"])
    for s in SECTORS:
        print(f"    {c.get(s,0):3d}  {s}")
    if problems:
        print(f"\n{len(problems)} issues:")
        for p in problems:
            print("  -", p)


if __name__ == "__main__":
    main()
