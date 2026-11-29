"""Check every public URL in the working data. Writes data/working/url_status.json"""
import json, os, subprocess, concurrent.futures as cf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT, "data", "working", "companies_full.json")))
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
jobs = []
for c in data:
    jobs.append((c["name"], "website", c["website"]))
    if c.get("careers_url"): jobs.append((c["name"], "careers", c["careers_url"]))
    if c.get("funding"): jobs.append((c["name"], "funding_src", c["funding"]["source_url"]))
    if (c.get("founded_source") or {}).get("url") and c.get("founded"): jobs.append((c["name"], "founded_src", c["founded_source"]["url"]))
def check(j):
    out = subprocess.run(["curl", "-sL", "-o", "/dev/null", "-m", "20", "-A", UA, "-w", "%{http_code} %{url_effective}", j[2]], capture_output=True, text=True).stdout
    code, _, final = out.partition(" ")
    return (*j, code, final)
with cf.ThreadPoolExecutor(16) as ex:
    res = list(ex.map(check, jobs))
json.dump(res, open(os.path.join(ROOT, "data", "working", "url_status.json"), "w"), indent=1)
bad = [r for r in res if not r[3].startswith(("2", "3"))]
print(f"{len(res)} urls, {len(bad)} not 2xx/3xx")
for r in bad: print(f"  {r[3]:>3} {r[1]:12} {r[0]:35} {r[2]}")
