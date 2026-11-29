"""Fetch a URL and print sentences containing any keyword. Usage: grep_page.py URL kw1 kw2 ..."""
import sys, subprocess, re, html
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
url, kws = sys.argv[1], [k.lower() for k in sys.argv[2:]]
raw = subprocess.run(["curl", "-sL", "-m", "25", "-A", UA, url], capture_output=True, text=True, errors="ignore").stdout
raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
txt = html.unescape(re.sub(r"<[^>]+>", " ", raw)); txt = re.sub(r"\s+", " ", txt)
print(f"[{len(txt)} chars] {url}")
hits = 0
for s in re.split(r"(?<=[.!?])\s+", txt):
    if any(k in s.lower() for k in kws):
        print("  >", s[:300]); hits += 1
        if hits >= 6: break
if not hits: print("  (no keyword hits)")
