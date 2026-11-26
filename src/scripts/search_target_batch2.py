import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from serpapi_search import run_search

queries = [
    ("Mintifi", 'site:in.linkedin.com/in/ "Mintifi"'),
    ("Qure.ai", 'site:in.linkedin.com/in/ "Qure.ai"'),
    ("Perfios HR", 'site:in.linkedin.com/in/ "Perfios" "Human Resources" OR "HR" OR "Recruiter"'),
    ("Porter HR", 'site:in.linkedin.com/in/ "Porter" "Resfeber" "HR" OR "Recruiter" OR "Talent"'),
    ("Jumbotail HR", 'site:in.linkedin.com/in/ "Jumbotail" "HR" OR "Recruiter" OR "Talent"'),
    ("Emergent Tech", 'site:in.linkedin.com/in/ "emergent.sh" OR "Emergent" "Talent Acquisition"'),
    ("UnifyApps Hiring", 'site:in.linkedin.com/in/ "UnifyApps" "Recruiter" OR "HR" OR "People" OR "Talent"')
]

for label, q in queries:
    raw = run_search(q, num_pages=1, gl="in", hl="en")
    try:
        data = json.loads(raw)
        items = data.get("response", [])
        profiles = [i for i in items if "linkedin.com/in/" in i.get("link", "")]
        print(f"\n==================== {label} ({len(profiles)} profiles) ====================")
        for p in profiles[:5]:
            print(f"  * {p.get('title')} -> {p.get('link')}")
            print(f"    {p.get('snippet')[:100]}")
    except Exception as e:
        print(f"Error {label}: {e}")
