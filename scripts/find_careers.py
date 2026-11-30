"""One-off: scan homepages and careers pages for careers links and ATS boards."""
import json, re, subprocess, html, concurrent.futures as cf
from urllib.parse import urljoin
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
ATS = r"(jobs\.ashbyhq\.com/[\w.-]+|jobs\.lever\.co/[\w.-]+|boards\.greenhouse\.io/[\w.-]+|job-boards\.greenhouse\.io/[\w.-]+|apply\.workable\.com/[\w.-]+|[\w-]+\.workable\.com|careers\.smartrecruiters\.com/[\w.-]+|[\w-]+\.recruitee\.com|[\w-]+\.bamboohr\.com|[\w-]+\.teamtailor\.com|[\w-]+\.breezy\.hr|[\w-]+\.careers-page\.com|app\.mokahr\.com/[\w/.-]+|www\.cake\.me/companies/[\w.-]+|[\w-]+\.zohorecruit\.com|wellfound\.com/company/[\w.-]+)"
CAREER = re.compile(r'href=["\']([^"\']*(?:career|jobs?\b|join|hiring|recruit|vacanc|opportunit|work-with-us|加入|招聘|人才)[^"\']*)["\']', re.I)
def get(u):
    return subprocess.run(["curl","-sL","-m","20","-A",UA,u],capture_output=True,text=True,errors="ignore").stdout
def scan(c):
    out = {"name": c["name"], "careers_url": c.get("careers_url")}
    h = get(c["website"])
    links = sorted({urljoin(c["website"], html.unescape(m)) for m in CAREER.findall(h)})
    links = [l for l in links if not re.search(r"\.(png|jpg|svg|css|js)(\?|$)|linkedin|facebook|instagram|mailto:", l, re.I)]
    out["career_links"] = links[:5]
    ats = set(re.findall(ATS, h))
    if c.get("careers_url"): ats |= set(re.findall(ATS, get(c["careers_url"])))
    out["ats"] = sorted(ats)
    return out
d = json.load(open("data/companies.json"))
with cf.ThreadPoolExecutor(16) as ex:
    res = list(ex.map(scan, d))
json.dump(res, open("data/working/careers_scan.json","w"), indent=1, ensure_ascii=False)
for r in res:
    if r["ats"] or (not r["careers_url"] and r["career_links"]):
        print(f"{r['name'][:30]:30} cur={r['careers_url'] or '-'}\n    ats={r['ats']}\n    links={r['career_links']}")
