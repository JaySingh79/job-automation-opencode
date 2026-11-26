#!/usr/bin/env python3
"""Consolidate 50+ new HR and Talent Acquisition leads across 14 target companies with all permutations."""

import json
from pathlib import Path
from email_permutation_engine import generate_permutations, parse_full_name

ROSTER_WAVE2 = [
    # 1. Navi (navi.com)
    {"company": "Navi", "domain": "navi.com", "name": "Diya Kamava", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/diyakamava"},
    {"company": "Navi", "domain": "navi.com", "name": "Nikhat Nasim", "title": "Talent Acquisition Professional", "linkedin": "https://in.linkedin.com/in/nikhatnasim"},
    {"company": "Navi", "domain": "navi.com", "name": "Deepshikha Sharma", "title": "Talent Acquisition Scout", "linkedin": "https://in.linkedin.com/in/deepshikha-sharma-254224189"},
    {"company": "Navi", "domain": "navi.com", "name": "Rishabh Shrimali", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/rishabh-shrimali"},

    # 2. Perfios (perfios.com)
    {"company": "Perfios", "domain": "perfios.com", "name": "Himani Agrawal", "title": "HR Executive / Talent Acquisition", "linkedin": "https://in.linkedin.com/in/himani-agrawal-b50a31248"},
    {"company": "Perfios", "domain": "perfios.com", "name": "Zia R", "title": "HR Recruitment Specialist", "linkedin": "https://in.linkedin.com/in/zia-r-431872126"},
    {"company": "Perfios", "domain": "perfios.com", "name": "A Vinith", "title": "Manager HR Business Partner", "linkedin": "https://in.linkedin.com/in/a-vinith-361958b9"},
    {"company": "Perfios", "domain": "perfios.com", "name": "Arpitha Reddy", "title": "Talent Acquisition & Employee Engagement", "linkedin": "https://in.linkedin.com/in/arpitha-reddy-166299166"},

    # 3. Slice (sliceit.com)
    {"company": "Slice", "domain": "sliceit.com", "name": "Pavan Kumar Sankarasetty", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/pavan-kumar-sankarasetty"},
    {"company": "Slice", "domain": "sliceit.com", "name": "Nikhil Sharma", "title": "Talent Partner", "linkedin": "https://in.linkedin.com/in/nikhil-sharma-878242207"},
    {"company": "Slice", "domain": "sliceit.com", "name": "N Shiny", "title": "Lead HRBP", "linkedin": "https://in.linkedin.com/in/n-shiny-61a177170"},
    {"company": "Slice", "domain": "sliceit.com", "name": "Kusum Yadav", "title": "Officer - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/kusum-yadav-8756a5217"},

    # 4. Whatfix (whatfix.com)
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Ashwini Basavaraj", "title": "Talent Acquisition Partner", "linkedin": "https://in.linkedin.com/in/ashwini-basavaraj-68b37611a"},
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Kumar Ayush", "title": "Senior Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/kumar-ayush-8083b4b5"},
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Nagaraj K P", "title": "Product & Tech Leadership Hiring Strategist", "linkedin": "https://in.linkedin.com/in/nagarajkp"},
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Saumya Singh", "title": "Technical Recruiter / Talent Acquisition", "linkedin": "https://in.linkedin.com/in/saumya-singh"},

    # 5. Emergent (emergent.sh)
    {"company": "Emergent", "domain": "emergent.sh", "name": "Shreya Shandilya", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/shreya-shandilya"},
    {"company": "Emergent", "domain": "emergent.sh", "name": "Sutapa Mandal", "title": "Recruiter / Talent Specialist", "linkedin": "https://in.linkedin.com/in/sutapa-mandal-5a133b194"},
    {"company": "Emergent", "domain": "emergent.sh", "name": "Vinay Kumar Baburao", "title": "AI Native Recruiting / Talent", "linkedin": "https://in.linkedin.com/in/vinay-kumar-baburao-21443657"},
    {"company": "Emergent", "domain": "emergent.sh", "name": "Udeshna Boruah Kalita", "title": "Talent Partner", "linkedin": "https://in.linkedin.com/in/udeshna-boruah-kalita-3700085a"},

    # 6. UnifyApps (unifyapps.com)
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "Sudhir Yadav", "title": "Director - HR / People Operations", "linkedin": "https://in.linkedin.com/in/sudhir-yadav-a1288514"},
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "John P Kuriyen", "title": "Technical Hiring Manager & Lead", "linkedin": "https://in.linkedin.com/in/johnpkuriyen"},
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "Prashast Srivastava", "title": "Engineering & Product Hiring Lead", "linkedin": "https://in.linkedin.com/in/prashast-srivastava-380761130"},
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "Manas Salunke", "title": "Product & Tech Talent Lead", "linkedin": "https://in.linkedin.com/in/manassalunke"},

    # 7. Rocketlane (rocketlane.com)
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Prakash Selvakumar", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/prakash-selvakumar-a62482199"},
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Sudarshan Anand", "title": "HR / Talent Acquisition", "linkedin": "https://in.linkedin.com/in/sudarshan-anand-63a3b41a3"},
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Kannan Shanmugam", "title": "People & Operations Lead", "linkedin": "https://in.linkedin.com/in/kannansh"},
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Madhusudhan Venkatesan", "title": "People Partner", "linkedin": "https://in.linkedin.com/in/madhu-venkat"},

    # 8. MoEngage (moengage.com)
    {"company": "MoEngage", "domain": "moengage.com", "name": "Steffi Garg", "title": "Technical Recruiter (IT Roles)", "linkedin": "https://in.linkedin.com/in/steffi-garg-418a99149"},
    {"company": "MoEngage", "domain": "moengage.com", "name": "Sandip Mohanty", "title": "Manager, Talent Acquisition & Employer Branding", "linkedin": "https://in.linkedin.com/in/sandip-mohanty-84241412b"},
    {"company": "MoEngage", "domain": "moengage.com", "name": "Shreyas Hari", "title": "Talent Strategist", "linkedin": "https://in.linkedin.com/in/shreyas-hari"},
    {"company": "MoEngage", "domain": "moengage.com", "name": "Mohammed Ismail", "title": "Global Talent Partner", "linkedin": "https://in.linkedin.com/in/mohammed-ismail-746218210"},

    # 9. Mintifi (mintifi.com)
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Ameya Iyer", "title": "Lead Talent Acquisition", "linkedin": "https://in.linkedin.com/in/ameya-iyer-70b59918"},
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Jasmeet Singh", "title": "Regional HR Manager", "linkedin": "https://in.linkedin.com/in/jasmeet-singh-61266023"},
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Mihir Jadhav", "title": "Associate Vice President / Talent Operations", "linkedin": "https://in.linkedin.com/in/mihirjadhav"},
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Kirti Poddaar", "title": "People & Business Transformation Lead", "linkedin": "https://in.linkedin.com/in/kirti-poddaar-3221588"},

    # 10. Porter (porter.in)
    {"company": "Porter", "domain": "porter.in", "name": "Roopa Chaki", "title": "Senior HR Professional / Head of HR", "linkedin": "https://in.linkedin.com/in/roopa-chaki-8b9b8b1b"},
    {"company": "Porter", "domain": "porter.in", "name": "Poonam Gupta", "title": "People and Culture Leader", "linkedin": "https://in.linkedin.com/in/poonam-gupta-22a94411"},
    {"company": "Porter", "domain": "porter.in", "name": "Sayantan Banerjee", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/sayantan-banerjee-016467138"},
    {"company": "Porter", "domain": "porter.in", "name": "S Thirunarayan Sharma", "title": "Senior Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/thirunarayan-sharma-5136a541"},

    # 11. Jumbotail (jumbotail.com)
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Akshita Kochar", "title": "Manager – Talent Acquisition", "linkedin": "https://in.linkedin.com/in/akshita-kochar-94a89999"},
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Tazeen Fathima", "title": "Talent Acquisition Associate", "linkedin": "https://in.linkedin.com/in/tazeen-fathima-019904221"},
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Shefali Bhardwaj", "title": "People Experience & HR Specialist", "linkedin": "https://in.linkedin.com/in/shefali-bhardwaj-761a291b8"},
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Rikita Borah", "title": "People Partner / Recruiter", "linkedin": "https://in.linkedin.com/in/rikita-borah-1b9181156"},

    # 12. Qure.ai (qure.ai)
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Vibha Bhola", "title": "Human Resources / Talent Acquisition", "linkedin": "https://in.linkedin.com/in/vibha-bhola-3a65608"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Manoj Siddam", "title": "Assistant Manager - People Operations", "linkedin": "https://in.linkedin.com/in/manojkumarsiddam"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Vivek Joseph", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/vivek-joseph-shrm-cp-a93540167"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Aditi Priyadarshni", "title": "HR Business Partner", "linkedin": "https://in.linkedin.com/in/aditi-priyadarshni-55411a139"},

    # 13. Even (even.in)
    {"company": "Even", "domain": "even.in", "name": "Siddharth Parashar", "title": "Head of Talent Acquisition", "linkedin": "https://in.linkedin.com/in/siddharthparasharr"},
    {"company": "Even", "domain": "even.in", "name": "Lia Kariappa K", "title": "Talent & People Operations Associate", "linkedin": "https://in.linkedin.com/in/lia-kariappa-k-a8a3952ab"},
    {"company": "Even", "domain": "even.in", "name": "Gawin Paul", "title": "People Operations Lead", "linkedin": "https://in.linkedin.com/in/gawin-paul-53190242"},

    # 14. Pixxel (pixxel.space)
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Awais Ahmed", "title": "Founder & CEO (Exec & Talent Hiring)", "linkedin": "https://in.linkedin.com/in/awaisahmedna"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Kshitij Khandelwal", "title": "Founder & CTO (Tech & Eng Hiring)", "linkedin": "https://in.linkedin.com/in/khandelwalkshitij"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Effy John", "title": "People & Operations Consultant", "linkedin": "https://in.linkedin.com/in/effyjohn"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Neerja Shah", "title": "Director, Talent Brand & Communications", "linkedin": "https://in.linkedin.com/in/neerjashah"}
]

def main():
    print(f"[*] Processing Wave 2: {len(ROSTER_WAVE2)} leads across 14 companies...")
    processed_wave2 = []
    
    for item in ROSTER_WAVE2:
        name = item["name"]
        dom = item["domain"]
        first, last = parse_full_name(name)
        perms = generate_permutations(first, last, dom)
        
        # Build permutations dict with label and email
        permutations_list = [
            {
                "pattern_name": p["pattern_name"],
                "email": p["email"],
                "weight": p["weight"]
            }
            for p in perms
        ]
        
        top_email = perms[0]["email"] if perms else ""
        
        lead_entry = {
            "company": item["company"],
            "domain": dom,
            "name": name,
            "title": item["title"],
            "linkedin_url": item["linkedin"],
            "top_candidate_email": top_email,
            "all_permutations": permutations_list
        }
        processed_wave2.append(lead_entry)

    out_file_wave2 = Path("src/job_search_results/leads_and_startups/target_14_startups_hr_wave2.json")
    out_file_wave2.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file_wave2, "w", encoding="utf-8") as f:
        json.dump(processed_wave2, f, indent=2)
    print(f"[✓] Saved {len(processed_wave2)} Wave 2 leads to {out_file_wave2}")

    # Build Master merged roster (Wave 1 + Wave 2)
    with open("src/job_search_results/leads_and_startups/target_14_startups_hr.json", encoding="utf-8") as f:
        wave1_data = json.load(f)

    # Standardize wave1 items so they also have full all_permutations list with patterns
    master_list = []
    seen_names = set()

    for item in wave1_data:
        name = item["name"]
        dom = item["domain"]
        first, last = parse_full_name(name)
        perms = generate_permutations(first, last, dom)
        item["all_permutations"] = [
            {"pattern_name": p["pattern_name"], "email": p["email"], "weight": p["weight"]}
            for p in perms
        ]
        master_list.append(item)
        seen_names.add(name.strip().lower())

    for item in processed_wave2:
        if item["name"].strip().lower() not in seen_names:
            master_list.append(item)
            seen_names.add(item["name"].strip().lower())

    out_master = Path("src/job_search_results/leads_and_startups/target_14_startups_hr_master.json")
    with open(out_master, "w", encoding="utf-8") as f:
        json.dump(master_list, f, indent=2)
    print(f"[✓] Master list saved with {len(master_list)} total contacts to {out_master}")

if __name__ == "__main__":
    main()
