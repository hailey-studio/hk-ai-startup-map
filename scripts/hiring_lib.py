"""Shared helpers for checking careers pages."""
import re, json, html, subprocess, urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
ROLE = re.compile(
    r"\b(engineer|developer|intern(ship)?|scientist|analyst|manager|designer|specialist|executive|officer|"
    r"associate|consultant|researcher|architect|lead|director|coordinator|assistant|administrator|"
    r"technician|accountant|representative|trainee|graduate|programmer|head of|post-?doc|contributor|teacher|tutor|writer)\b"
    r"|工程師|工程师|實習|实习|經理|经理|分析師|分析师|設計師|设计师|研究員|研究员|主管|專員|专员|助理|開發|开发|老師|老师|教師|導師",
    re.I)
NONE = re.compile(r"no (current |open )?(openings|vacanc|positions? (available|open))|currently no|not hiring|"
                  r"no job openings|暫無|暂无|沒有空缺|没有空缺|no results", re.I)
BLOCK = re.compile(r"</?(li|h[1-6]|p|div|a|td|tr|section|article|br|span|button|strong|b)\b[^>]*>", re.I)


def fetch(url, timeout=25):
    r = subprocess.run(["curl", "-sL", "-m", str(timeout), "-A", UA, "-w", "\n__STATUS__%{http_code}", url],
                       capture_output=True, text=True, errors="ignore")
    body, _, code = r.stdout.rpartition("\n__STATUS__")
    return int(code or 0), body


def page_lines(raw):
    raw = re.sub(r"<(script|style|noscript|svg|nav|footer|header)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = BLOCK.sub("\n", raw)
    txt = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return [re.sub(r"\s+", " ", l).strip() for l in txt.split("\n") if l.strip()]


def role_titles(lines):
    """Short lines that look like job titles. Deduplicated, order kept."""
    seen, out = set(), []
    for l in lines:
        if 3 <= len(l) <= 70 and ROLE.search(l) and not re.search(r"[.!?:]$|©|cookie|privacy|we are|our |you will|join us|apply now|view details|learn more", l, re.I):
            k = l.lower()
            if k not in seen:
                seen.add(k); out.append(l)
    return out


def _json(url):
    code, body = fetch(url)
    if code != 200:
        raise RuntimeError(f"HTTP {code}")
    return json.loads(body)


def ats_jobs(url):
    """Return list of job titles for boards with a public JSON API, or None if not an API board."""
    m = re.search(r"jobs\.ashbyhq\.com/([\w.-]+)", url)
    if m:
        d = _json(f"https://api.ashbyhq.com/posting-api/job-board/{m.group(1)}")
        return [j["title"] + (f" ({j.get('location')})" if j.get("location") else "") for j in d.get("jobs", []) if j.get("isListed", True)]
    m = re.search(r"jobs\.lever\.co/([\w.-]+)", url)
    if m:
        d = _json(f"https://api.lever.co/v0/postings/{m.group(1)}?mode=json")
        return [j["text"] for j in d]
    m = re.search(r"(?:job-)?boards\.greenhouse\.io/([\w.-]+)", url)
    if m:
        d = _json(f"https://boards-api.greenhouse.io/v1/boards/{m.group(1)}/jobs")
        return [j["title"] for j in d.get("jobs", [])]
    m = re.search(r"apply\.workable\.com/([\w.-]+)", url)
    if m:
        d = _json(f"https://apply.workable.com/api/v1/widget/accounts/{m.group(1)}")
        return [j["title"] for j in d.get("jobs", [])]
    return None


def render_lines(url):
    """Render a JavaScript page with Playwright (only available in CI). Returns None if unavailable."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(user_agent=UA)
        try:
            pg.goto(url, wait_until="networkidle", timeout=45000)
        except Exception:
            pass
        pg.wait_for_timeout(2000)
        t = pg.inner_text("body")
        b.close()
    return [re.sub(r"\s+", " ", l).strip() for l in t.split("\n") if l.strip()]
