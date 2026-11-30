"""Keep one GitHub issue in sync with the hiring review list (runs in GitHub Actions).

- Items to review, no open issue  -> open an issue (GitHub emails the repo owner).
- Items changed, issue open        -> update the issue and add a comment (another email).
- Same items as before             -> do nothing.
- Nothing to review, issue open    -> close it with a comment.

Reads .hiring_review_items.json written by update_hiring.py. Needs the gh CLI and GH_TOKEN.
"""
import json, os, subprocess, sys, hashlib, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = "hiring-review"
TITLE = "Hiring status needs review"
GH = os.environ.get("GH_BIN", "gh")


def gh(*args):
    r = subprocess.run([GH, *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"gh {' '.join(args[:2])} failed: {r.stderr.strip()}")
    return r.stdout


def body_for(items, key):
    rows = []
    for it in items:
        roles = ", ".join(it["roles"][:8]) if it["roles"] else ""
        rows.append(f"- **{it['name']}** ({it['status']}): {it['url']}" + (f"\n  Titles found: {roles}" if roles else ""))
    return "\n".join([
        "The nightly hiring check found careers pages it will not decide on by itself.",
        "Open each page and record what you see, then rebuild and push:",
        "",
        "```",
        'python3 scripts/review_hiring.py "Company" hiring      # real open roles',
        'python3 scripts/review_hiring.py "Company" not-hiring  # the titles were not jobs',
        'python3 scripts/review_hiring.py "Company" unknown     # cannot tell',
        "python3 scripts/build.py",
        "```",
        "",
        *rows,
        "",
        "This issue updates itself every night and closes when nothing is left to review.",
        f"<!-- review-key:{key} -->",
    ])


def main():
    items = json.load(open(os.path.join(ROOT, ".hiring_review_items.json")))
    key = hashlib.sha1(json.dumps(sorted((i["name"], i["status"]) for i in items)).encode()).hexdigest()[:12]
    found = json.loads(gh("issue", "list", "--label", LABEL, "--state", "open", "--json", "number,body", "--limit", "5"))
    issue = found[0] if found else None
    today = datetime.date.today().isoformat()

    if not items:
        if issue:
            gh("issue", "close", str(issue["number"]), "--comment", f"Nothing left to review as of {today}. Closing.")
            print(f"closed issue #{issue['number']}")
        else:
            print("nothing to review, no open issue")
        return

    body = body_for(items, key)
    if not issue:
        gh("label", "create", LABEL, "--color", "d6331f", "--description", "Nightly hiring check needs a person", "--force")
        url = gh("issue", "create", "--title", TITLE, "--label", LABEL, "--body", body).strip()
        print(f"opened {url}")
    elif f"review-key:{key}" in issue["body"]:
        print(f"issue #{issue['number']} already up to date")
    else:
        gh("issue", "edit", str(issue["number"]), "--body", body)
        names = ", ".join(i["name"] for i in items)
        gh("issue", "comment", str(issue["number"]), "--body", f"Review list changed on {today}: {names}")
        print(f"updated issue #{issue['number']}")


if __name__ == "__main__":
    main()
