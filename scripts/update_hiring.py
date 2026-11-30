"""Nightly hiring check. Updates data/hiring.json.

Rules (quality first, never guess "hiring"):
- mode "api": job board with a public API (Ashby, Lever, Greenhouse, Workable).
  hiring = at least one listed job. Confirmed every run.
- mode "page": a careers page. Job-title-like lines are extracted and compared
  with the list recorded last time.
    same titles                       -> status kept, confirmed today
    page says "no openings", no roles -> hiring false, confirmed today
    titles changed, was hiring        -> still hiring, new titles recorded
    titles gone, was hiring           -> hiring null, flagged for review
    titles appear, was not hiring     -> unchanged, flagged for review (a person decides)
- mode "off": not checked (no usable page).
- A page that cannot be loaded keeps its last status; build.py stops showing
  "hiring" once the last confirmation is older than 14 days.

Usage: python3 scripts/update_hiring.py [--only NAME]
"""
import json, os, re, sys, datetime
sys.path.insert(0, os.path.dirname(__file__))
from hiring_lib import fetch, page_lines, role_titles, ats_jobs, render_lines, NONE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "hiring.json")
STALE_DAYS = 120
today = datetime.date.today()
TODAY = today.isoformat()


def check_page(url, always_render=False):
    """Return (ok, roles, says_none, how)."""
    lines, how = None, "curl"
    if not always_render:
        code, body = fetch(url)
        if 200 <= code < 400:
            lines = page_lines(body)
    roles = role_titles(lines) if lines else []
    if always_render or not roles:
        rendered = render_lines(url)
        if rendered:
            lines, how = rendered, "browser"
            roles = role_titles(lines)
    if not lines:
        return False, [], False, how
    return True, roles, bool(NONE.search(" ".join(lines))), how


def main():
    state = json.load(open(PATH))
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    log = []
    for name, e in state["companies"].items():
        if e.get("mode", "off") == "off" or (only and name != only):
            continue
        before = (e.get("hiring"), e.get("status"))
        try:
            if e["mode"] == "api":
                roles = ats_jobs(e["url"])
                ok, says_none, how = True, False, "api"
            else:
                ok, roles, says_none, how = check_page(e["url"], e.get("render", False))
        except Exception as ex:  # network or parse problem
            ok, roles, says_none, how = False, [], False, f"error: {ex}"[:80]
        roles = [re.sub("[\u2012-\u2015]", "-", r) for r in roles]
        e["checked"] = TODAY
        if not ok:
            e["status"] = "unreachable"
            e["fail_count"] = e.get("fail_count", 0) + 1
            log.append((name, "unreachable", how))
            continue
        e["fail_count"] = 0
        old = set(e.get("roles") or [])
        new = set(roles)
        e.pop("pending_roles", None)

        if e.get("baseline_pending"):
            # First automated look at a page a person already verified: record what the
            # script sees as the baseline, keep the human-verified status.
            e.pop("baseline_pending")
            e["roles"], e["roles_since"] = roles, TODAY
            if e["mode"] == "api":
                e["hiring"] = bool(roles); e["confirmed"] = TODAY; e["status"] = "ok"
            elif e.get("hiring") is True and not roles:
                e["status"] = "needs_review"  # human saw roles, script cannot: needs a look
            else:
                e["status"] = "ok"
        elif e["mode"] == "api":
            e["hiring"] = bool(roles); e["confirmed"] = TODAY; e["status"] = "ok"
            if new != old:
                e["roles"], e["roles_since"] = roles, TODAY
        elif new == old and (roles or not says_none):
            e["status"] = "ok"
            if e.get("hiring") is not None:
                e["confirmed"] = TODAY
        elif says_none and not roles:
            e["hiring"], e["confirmed"], e["status"] = False, TODAY, "ok"
            e["roles"], e["roles_since"] = [], TODAY
        elif not roles:
            if e.get("hiring") is True:
                e["hiring"], e["status"] = None, "roles_gone"
            e["roles"], e["roles_since"] = [], TODAY
        else:  # titles present and different from last time
            if e.get("hiring") is True:
                e["roles"], e["roles_since"], e["confirmed"], e["status"] = roles, TODAY, TODAY, "ok"
            else:
                e["status"], e["pending_roles"] = "needs_review", roles
        e["how"] = how
        if e["mode"] == "api":
            e["count"] = len(roles)
        if (e.get("hiring"), e.get("status")) != before:
            log.append((name, f"{before} -> {(e.get('hiring'), e.get('status'))}", how))

    state["meta"]["last_run"] = TODAY
    json.dump(state, open(PATH, "w"), ensure_ascii=False, indent=1)

    review = []
    for name, e in state["companies"].items():
        if e.get("status") in ("needs_review", "roles_gone") or e.get("fail_count", 0) >= 3:
            review.append((name, e.get("status"), e["url"], e.get("pending_roles") or ""))
        elif e.get("hiring") and e.get("roles_since") and \
                (today - datetime.date.fromisoformat(e["roles_since"])).days > STALE_DAYS:
            review.append((name, f"same roles since {e['roles_since']}", e["url"], ""))
    issue_items = list(review)
    if os.environ.get("TEST_REVIEW_ITEM"):  # manual test of the review issue; not saved anywhere else
        issue_items.append(("TEST ITEM", "test run, ignore", "https://example.com", ""))
    json.dump([{"name": n, "status": s, "url": u, "roles": p} for n, s, u, p in issue_items],
              open(os.path.join(ROOT, ".hiring_review_items.json"), "w"), ensure_ascii=False, indent=1)
    hiring = sum(1 for e in state["companies"].values() if e.get("hiring") is True)
    lines = [f"## Hiring check {TODAY}", f"{hiring} companies hiring.", ""]
    lines += ["### Changes"] + [f"- {n}: {c} ({h})" for n, c, h in log] + [""] if log else ["No changes.", ""]
    lines += ["### Needs a person to look"] + [f"- {n}: {s} {u} {p}" for n, s, u, p in review] if review else ["Nothing to review."]
    report = "\n".join(lines)
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(report + "\n")
    open(os.path.join(ROOT, "data", "hiring_review.md"), "w").write(report + "\n")


if __name__ == "__main__":
    main()
