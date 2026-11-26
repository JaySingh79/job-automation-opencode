import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from serpapi_search import run_search

searches = [
    ("Navi", 'site:in.linkedin.com/in/ "Navi" "Talent Acquisition" OR "Recruiter"'),
    ("Perfios", 'site:in.linkedin.com/in/ "Perfios" "HR" OR "Recruiter" OR "Talent"'),
    ("Slice", 'site:in.linkedin.com/in/ "sliceit" OR "Garagepreneurs" "Talent" OR "Recruiter" OR "HR"'),
    ("Whatfix", 'site:in.linkedin.com/in/ "Whatfix" "Talent Acquisition" OR "Recruiter" OR "HR"'),
    ("Emergent", 'site:in.linkedin.com/in/ "Emergent" "Talent Acquisition" OR "Recruiter" India'),
    ("UnifyApps", 'site:in.linkedin.com/in/ "UnifyApps"'),
    ("Rocketlane", 'site:in.linkedin.com/in/ "Rocketlane" "Talent Acquisition" OR "Recruiter" OR "People"'),
    ("MoEngage", 'site:in.linkedin.com/in/ "MoEngage" "Talent Acquisition" OR "Recruiter"'),
    ("Mintifi", 'site:in.linkedin.com/in/ "Mintifi" "HR" OR "Talent" OR "People" OR "Recruiter"'),
    ("Porter", 'site:in.linkedin.com/in/ "Porter" "Talent Acquisition" OR "HRBP" OR "Recruiter" Bengaluru'),
    ("Jumbotail", 'site:in.linkedin.com/in/ "Jumbotail" "Talent Acquisition" OR "HR" OR "Recruiter"'),
    ("Qure.ai", 'site:in.linkedin.com/in/ "Qure.ai"'),
    ("Even", 'site:in.linkedin.com/in/ "Even Healthcare" OR "Even" "HR" OR "Talent"'),
    ("Pixxel", 'site:in.linkedin.com/in/ "Pixxel" "People" OR "Talent" OR "HR"')
]

results = {}

for comp, q in searches:
    print(f"[*] Searching for {comp}...")
    raw = run_search(q, num_pages=1, gl="in", hl="en")
    try:
        data = json.loads(raw)
        items = data.get("response", [])
        profiles = []
        for it in items:
            l = it.get("link", "")
            t = it.get("title", "")
            s = it.get("snippet", "")
            if "linkedin.com/in/" in l:
                profiles.append({"title": t, "link": l, "snippet": s})
        results[comp] = profiles
        print(f"    -> Found {len(profiles)} profiles for {comp}")
    except Exception as e:
        print(f"    Error {comp}: {e}")
    time.sleep(1.0)

with open("src/job_search_results/leads_and_startups/all_14_hr_profiles_raw.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print("\nDone! Output written to all_14_hr_profiles_raw.json")
