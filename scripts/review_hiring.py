"""Record a person's decision on a flagged hiring check.

Usage:
  python3 scripts/review_hiring.py "Company" hiring     # page really lists open roles
  python3 scripts/review_hiring.py "Company" not-hiring # page lists none (titles found were noise)
  python3 scripts/review_hiring.py "Company" unknown    # cannot tell; hide status
Then run scripts/build.py and commit.
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "hiring.json")
name, decision = sys.argv[1], sys.argv[2]
state = json.load(open(PATH))
e = state["companies"][name]
today = datetime.date.today().isoformat()
if "pending_roles" in e:
    e["roles"], e["roles_since"] = e.pop("pending_roles"), today
e["hiring"] = {"hiring": True, "not-hiring": False, "unknown": None}[decision]
e["status"] = "ok"
e["reviewed"] = today
if e["hiring"] is None:
    e.pop("confirmed", None)
else:
    e["confirmed"] = today
json.dump(state, open(PATH, "w"), ensure_ascii=False, indent=1)
print(f"{name}: hiring={e['hiring']}, roles recorded: {len(e.get('roles') or [])}")
