import json
import time
from duckduckgo_search import DDGS

companies = [
    ("Navi", "navi.com", 'site:linkedin.com/in/ "Navi" "Talent Acquisition"'),
    ("Perfios", "perfios.com", 'site:linkedin.com/in/ "Perfios" "Talent Acquisition"'),
    ("Slice", "sliceit.com", 'site:linkedin.com/in/ "Slice" "Talent Acquisition"'),
    ("Whatfix", "whatfix.com", 'site:linkedin.com/in/ "Whatfix" "Talent Acquisition"'),
    ("Emergent", "emergent.sh", 'site:linkedin.com/in/ "Emergent" "Talent Acquisition"'),
    ("UnifyApps", "unifyapps.com", 'site:linkedin.com/in/ "UnifyApps" "Talent Acquisition"'),
    ("Rocketlane", "rocketlane.com", 'site:linkedin.com/in/ "Rocketlane" "Talent Acquisition"'),
    ("MoEngage", "moengage.com", 'site:linkedin.com/in/ "MoEngage" "Talent Acquisition"'),
    ("Mintifi", "mintifi.com", 'site:linkedin.com/in/ "Mintifi" "Talent Acquisition"'),
    ("Porter", "porter.in", 'site:linkedin.com/in/ "Porter" "Talent Acquisition"'),
    ("Jumbotail", "jumbotail.com", 'site:linkedin.com/in/ "Jumbotail" "Talent Acquisition"'),
    ("Qure.ai", "qure.ai", 'site:linkedin.com/in/ "Qure.ai" "Talent Acquisition"'),
    ("Even", "even.in", 'site:linkedin.com/in/ "Even Healthcare" "Talent Acquisition"'),
    ("Pixxel", "pixxel.space", 'site:linkedin.com/in/ "Pixxel" "Talent Acquisition"')
]

ddgs = DDGS()
all_data = {}

for comp, dom, query in companies:
    print(f"[*] Querying DDG for {comp}...")
    try:
        res = list(ddgs.text(query, max_results=5))
        profiles = []
        for r in res:
            href = r.get("href", "")
            title = r.get("title", "")
            snippet = r.get("body", "")
            if "linkedin.com/in/" in href:
                profiles.append({"title": title, "link": href, "snippet": snippet})
        all_data[comp] = {"domain": dom, "profiles": profiles}
        print(f"    Found {len(profiles)} profiles for {comp}")
    except Exception as e:
        print(f"    Error for {comp}: {e}")
    time.sleep(1.0)

with open("src/job_search_results/leads_and_startups/ddg_hr_leads.json", "w", encoding="utf-8") as f:
    json.dump(all_data, f, indent=2)

print("\nSaved to src/job_search_results/leads_and_startups/ddg_hr_leads.json")
