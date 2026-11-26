import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from serpapi_search import run_search

tests = [
    ("Mintifi All", 'site:in.linkedin.com/in/ "Mintifi" "Recruiter"'),
    ("Qure AI", 'site:in.linkedin.com/in/ "Qure ai" OR "Qure.ai" "Talent" OR "HR" OR "Recruiter" OR "People"'),
    ("Qure AI 2", 'site:in.linkedin.com/in/ "Qure ai" OR "Qure.ai"'),
    ("Perfios Solutions", 'site:in.linkedin.com/in/ "Perfios" "Human Resources"'),
    ("Perfios Recruitment", 'site:in.linkedin.com/in/ "Perfios Software" "Recruiter" OR "Talent"'),
    ("Porter Recruitment", 'site:in.linkedin.com/in/ "Porter" "Resfeber" OR "Smartr" "Talent" OR "HR"'),
    ("Porter 2", 'site:in.linkedin.com/in/ "Porter" "Talent Acquisition Specialist" Bengaluru'),
    ("UnifyApps All", 'site:in.linkedin.com/in/ "UnifyApps" "hiring" OR "recruiting" OR "talent" OR "people"')
]

for label, q in tests:
    raw = run_search(q, num_pages=1, gl="in", hl="en")
    try:
        data = json.loads(raw)
        items = data.get("response", [])
        profiles = [i for i in items if "linkedin.com/in/" in i.get("link", "")]
        print(f"\n===== {label} ({len(profiles)} profiles) =====")
        for p in profiles:
            print(f"  * {p.get('title')} -> {p.get('link')}")
            print(f"    {p.get('snippet')[:110]}")
    except Exception as e:
        print(f"Error {label}: {e}")
