#!/usr/bin/env python3
"""Consolidate HR and Talent Acquisition leads for 14 target companies and generate email permutations."""

import json
from pathlib import Path
from email_permutation_engine import generate_permutations, parse_full_name

ROSTER = [
    # 1. Navi (navi.com)
    {"company": "Navi", "domain": "navi.com", "name": "Ajaay Kiran", "title": "Principal Recruiter (Engineering & Data Science)", "linkedin": "https://in.linkedin.com/in/aj-researcher"},
    {"company": "Navi", "domain": "navi.com", "name": "Subhashis Dash", "title": "Senior Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/subhashis-dash-0309aa135"},
    {"company": "Navi", "domain": "navi.com", "name": "Kriti Nagar", "title": "Talent Acquisition Partner", "linkedin": "https://in.linkedin.com/in/13-kriti-nagar"},
    {"company": "Navi", "domain": "navi.com", "name": "Atri Paul", "title": "Associate Manager - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/atri-paul-23991a195"},
    {"company": "Navi", "domain": "navi.com", "name": "Ayushi Jain", "title": "Associate Manager II - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/ayushi-jain-99383914b"},
    {"company": "Navi", "domain": "navi.com", "name": "Srishti Basu", "title": "Associate Manager II - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/srishtibasu"},

    # 2. Perfios (perfios.com)
    {"company": "Perfios", "domain": "perfios.com", "name": "Meera Nayak", "title": "HR Business Partner", "linkedin": "https://in.linkedin.com/in/meera-nayak-b44008370"},
    {"company": "Perfios", "domain": "perfios.com", "name": "Santhosh S", "title": "Human Resource Executive", "linkedin": "https://in.linkedin.com/in/santhosh-s-13a7a7a3"},

    # 3. Slice (sliceit.com)
    {"company": "Slice", "domain": "sliceit.com", "name": "Sumanth Halageri", "title": "Lead Talent Partner", "linkedin": "https://in.linkedin.com/in/sumanth-halageri-1518ab23a"},
    {"company": "Slice", "domain": "sliceit.com", "name": "Divyanshu Saxena", "title": "Talent Acquisition / People Ops", "linkedin": "https://in.linkedin.com/in/divyanshusaxena"},

    # 4. Whatfix (whatfix.com)
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Sundar H R", "title": "Manager - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/sundar-h-r-928135184"},
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Arijit Bhattacharjee", "title": "Regional Head of Talent Acquisition", "linkedin": "https://in.linkedin.com/in/arijitbhattacharjee"},
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Ramsha Meraj", "title": "Talent Acquisition Lead", "linkedin": "https://in.linkedin.com/in/ramshameraj"},
    {"company": "Whatfix", "domain": "whatfix.com", "name": "Gaurav Bali", "title": "HR Leader - People Success", "linkedin": "https://in.linkedin.com/in/gauravbali333"},

    # 5. Emergent (emergent.sh)
    {"company": "Emergent", "domain": "emergent.sh", "name": "Aarti Jha", "title": "Head of HR / Talent Acquisition Lead", "linkedin": "https://in.linkedin.com/in/aarti-jha-b2947410"},
    {"company": "Emergent", "domain": "emergent.sh", "name": "Mukund Jha", "title": "Co-Founder & CEO (Engineering Hiring)", "linkedin": "https://in.linkedin.com/in/mukundjha"},
    {"company": "Emergent", "domain": "emergent.sh", "name": "Sangeeta Chakravorty", "title": "HR Recruiter", "linkedin": "https://in.linkedin.com/in/sangeeta-chakravorty-02a6a6b"},

    # 6. UnifyApps (unifyapps.com)
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "Pavitar Singh", "title": "Founder & CEO (Executive & Eng Hiring)", "linkedin": "https://in.linkedin.com/in/pavitarsingh"},
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "Abhishek Singh", "title": "Co-Founder & VP Product (Product Hiring)", "linkedin": "https://in.linkedin.com/in/a19singh"},
    {"company": "UnifyApps", "domain": "unifyapps.com", "name": "Abhinav Singi", "title": "Co-Founder & Engineer (Tech Hiring)", "linkedin": "https://in.linkedin.com/in/abhinavsingi"},

    # 7. Rocketlane (rocketlane.com)
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Mariam Khatoon", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/mariam-khatoon-ba89a9430"},
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Janani Saravanan", "title": "Talent Acquisition Specialist (GTM Hiring)", "linkedin": "https://in.linkedin.com/in/janani-saravanan-779513186"},
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Ramesh Kumar", "title": "Head of HR @ Rocketlane", "linkedin": "https://in.linkedin.com/in/rk-ramesh-kumar-62505819"},
    {"company": "Rocketlane", "domain": "rocketlane.com", "name": "Vidhya Madhusudan", "title": "HR Operations", "linkedin": "https://in.linkedin.com/in/vidhya-madhusudan-438b2a1ba"},

    # 8. MoEngage (moengage.com)
    {"company": "MoEngage", "domain": "moengage.com", "name": "Pavan Rao", "title": "Director - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/pavan-rao-1a936a284"},
    {"company": "MoEngage", "domain": "moengage.com", "name": "Shubham Patel", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/shubham-patel-b40689ba"},
    {"company": "MoEngage", "domain": "moengage.com", "name": "Abhay Menon", "title": "Senior Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/abhay-menon-"},
    {"company": "MoEngage", "domain": "moengage.com", "name": "Sunetra P", "title": "Talent Partner", "linkedin": "https://in.linkedin.com/in/sunetra-p-18b360112"},

    # 9. Mintifi (mintifi.com)
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Karthik R", "title": "HRBP & Talent Management Lead", "linkedin": "https://in.linkedin.com/in/karthik-r-55914989"},
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Sanjoy Shome", "title": "Co-Founder (Executive & Team Hiring)", "linkedin": "https://in.linkedin.com/in/sanjoy-shome-609a995"},
    {"company": "Mintifi", "domain": "mintifi.com", "name": "Anup Agarwal", "title": "Co-Founder & CEO", "linkedin": "https://in.linkedin.com/in/anup-agarwal-2033222"},

    # 10. Porter (porter.in)
    {"company": "Porter", "domain": "porter.in", "name": "Nishith Monteiro", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/nishith-monteiro-525446b9"},
    {"company": "Porter", "domain": "porter.in", "name": "Yukta Singh", "title": "Human Resources Manager", "linkedin": "https://in.linkedin.com/in/yukta-singh-958899321"},
    {"company": "Porter", "domain": "porter.in", "name": "Pramod Kumar", "title": "HR Admin", "linkedin": "https://in.linkedin.com/in/pramod-kumar-0b611a104"},

    # 11. Jumbotail (jumbotail.com)
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Rohan Lohekar", "title": "Human Resources Executive (TA & Ops)", "linkedin": "https://in.linkedin.com/in/rohan-lohekar"},
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Shree Kala MS", "title": "Human Resources Executive", "linkedin": "https://in.linkedin.com/in/shree-kala-ms-290704362"},
    {"company": "Jumbotail", "domain": "jumbotail.com", "name": "Madhob Gour", "title": "Human Resources Specialist", "linkedin": "https://in.linkedin.com/in/madhob-gour-78a3b5383"},

    # 12. Qure.ai (qure.ai)
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Neha Shah", "title": "Global Talent Acquisition Leader", "linkedin": "https://in.linkedin.com/in/neha-shah-6311b1100"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Alistair Almeida", "title": "Manager - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/almeidaalistair"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Poonam Ajgaonkar", "title": "Chief People Officer", "linkedin": "https://in.linkedin.com/in/poonam-ajgaonkar-5a60477"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Akansha Roy", "title": "Assistant Manager - Talent Acquisition", "linkedin": "https://in.linkedin.com/in/royakansha"},
    {"company": "Qure.ai", "domain": "qure.ai", "name": "Divya Sharma", "title": "HR Professional", "linkedin": "https://in.linkedin.com/in/divya-sharma-65b03a1b2"},

    # 13. Even (even.in)
    {"company": "Even", "domain": "even.in", "name": "Akhila Shiva", "title": "Head of HR & Talent Acquisition", "linkedin": "https://in.linkedin.com/in/akhila-shiva-80815936"},
    {"company": "Even", "domain": "even.in", "name": "Ashmita Kumari", "title": "Talent Acquisition Specialist", "linkedin": "https://in.linkedin.com/in/ashmita-kumari-ta"},
    {"company": "Even", "domain": "even.in", "name": "Prerna Jajoo", "title": "HR Business Partner", "linkedin": "https://in.linkedin.com/in/prerna-jajoo-6b754922b"},
    {"company": "Even", "domain": "even.in", "name": "Kajal Kumari", "title": "HRBP / People Partner", "linkedin": "https://in.linkedin.com/in/kajal-kumari-442238222"},

    # 14. Pixxel (pixxel.space)
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Tanya Pallavi", "title": "Head of People Practice", "linkedin": "https://in.linkedin.com/in/tanya-pallavi-she-her-b3180425"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Neha Sinha", "title": "Talent Acquisition Advisor", "linkedin": "https://in.linkedin.com/in/neha-sinha-3a49676a"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Rishika Shetty", "title": "People Experience Advisor", "linkedin": "https://in.linkedin.com/in/rishika-shetty-42937a92"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Shivakshi Singhal", "title": "People Experience Partner", "linkedin": "https://in.linkedin.com/in/shivakshi-singhal-60ab44b0"},
    {"company": "Pixxel", "domain": "pixxel.space", "name": "Dibangana Kalita", "title": "People Experience Partner", "linkedin": "https://in.linkedin.com/in/dibangana-kalita-38793797"}
]

def main():
    processed = []
    print(f"[*] Processing {len(ROSTER)} leads across 14 companies...")
    for item in ROSTER:
        name = item["name"]
        dom = item["domain"]
        first, last = parse_full_name(name)
        perms = generate_permutations(first, last, dom)
        top_email = perms[0]["email"] if perms else ""
        processed.append({
            "company": item["company"],
            "domain": dom,
            "name": name,
            "title": item["title"],
            "linkedin_url": item["linkedin"],
            "top_candidate_email": top_email,
            "all_permutations": [p["email"] for p in perms[:5]]
        })

    out_file = Path("src/job_search_results/leads_and_startups/target_14_startups_hr.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(processed, f, indent=2)

    print(f"[✓] Successfully wrote {len(processed)} leads to {out_file}")

if __name__ == "__main__":
    main()
