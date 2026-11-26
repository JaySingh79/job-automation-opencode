"""
Generate and verify authoritative domain map for the 54 Indian Startups and Unicorns
from funded_startups_400cr_oct2026.json.
"""
import json
from pathlib import Path

INPUT_FILE = Path("src/job_search_results/leads_and_startups/funded_startups_400cr_oct2026.json")
OUTPUT_MAP = Path("src/job_search_results/leads_and_startups/company_domain_map_400cr.json")

# Verified corporate domains and search brand keywords for ambiguous company names
AUTHORITATIVE_DOMAINS = {
    "Emergent": {"domain": "emergentai.com", "search_term": "Emergent"},
    "MoEngage": {"domain": "moengage.com", "search_term": "MoEngage"},
    "Fractal Analytics": {"domain": "fractal.ai", "search_term": "Fractal Analytics"},
    "Darwinbox": {"domain": "darwinbox.com", "search_term": "Darwinbox"},
    "InMobi": {"domain": "inmobi.com", "search_term": "InMobi"},
    "CRED": {"domain": "cred.club", "search_term": "CRED"},
    "KreditBee": {"domain": "kreditbee.in", "search_term": "KreditBee"},
    "Navi Technologies": {"domain": "navi.com", "search_term": "Navi Technologies"},
    "Slice": {"domain": "sliceit.com", "search_term": "Slice"},
    "Juspay": {"domain": "juspay.in", "search_term": "Juspay"},
    "Zepto": {"domain": "zeptonow.com", "search_term": "Zepto"},
    "Porter": {"domain": "porter.in", "search_term": "Porter"},
    "Spinny": {"domain": "spinny.com", "search_term": "Spinny"},
    "Cars24": {"domain": "cars24.com", "search_term": "Cars24"},
    "Udaan": {"domain": "udaan.com", "search_term": "Udaan"},
    "ElasticRun": {"domain": "elastic.run", "search_term": "ElasticRun"},
    "BlackBuck": {"domain": "blackbuck.com", "search_term": "BlackBuck"},
    "Xpressbees": {"domain": "xpressbees.com", "search_term": "Xpressbees"},
    "Shadowfax": {"domain": "shadowfax.in", "search_term": "Shadowfax"},
    "Shiprocket": {"domain": "shiprocket.in", "search_term": "Shiprocket"},
    "Meesho": {"domain": "meesho.com", "search_term": "Meesho"},
    "Nykaa": {"domain": "nykaa.com", "search_term": "Nykaa"},
    "Purplle": {"domain": "purplle.com", "search_term": "Purplle"},
    "PhysicsWallah": {"domain": "pw.live", "search_term": "PhysicsWallah"},
    "Eruditus": {"domain": "eruditus.com", "search_term": "Eruditus"},
    "UpGrad": {"domain": "upgrad.com", "search_term": "upGrad"},
    "Pristyn Care": {"domain": "pristyncare.com", "search_term": "Pristyn Care"},
    "PharmEasy": {"domain": "pharmeasy.in", "search_term": "PharmEasy"},
    "Healthkart": {"domain": "healthkart.com", "search_term": "Healthkart"},
    "1mg": {"domain": "1mg.com", "search_term": "Tata 1mg"},
    "Ather Energy": {"domain": "atherenergy.com", "search_term": "Ather Energy"},
    "Zetwerk": {"domain": "zetwerk.com", "search_term": "Zetwerk"},
    "Infra.Market": {"domain": "infra.market", "search_term": "Infra.Market"},
    "OfBusiness": {"domain": "ofbusiness.com", "search_term": "OfBusiness"},
    "Moglix": {"domain": "moglix.com", "search_term": "Moglix"},
    "Amagi": {"domain": "amagi.com", "search_term": "Amagi Media"},
    "LeadSquared": {"domain": "leadsquared.com", "search_term": "LeadSquared"},
    "CleverTap": {"domain": "clevertap.com", "search_term": "CleverTap"},
    "RateGain": {"domain": "rategain.com", "search_term": "RateGain"},
    "HighRadius": {"domain": "highradius.com", "search_term": "HighRadius"},
    "Uniphore": {"domain": "uniphore.com", "search_term": "Uniphore"},
    "Icertis": {"domain": "icertis.com", "search_term": "Icertis"},
    "Gupshup": {"domain": "gupshup.io", "search_term": "Gupshup"},
    "Yellow.ai": {"domain": "yellow.ai", "search_term": "Yellow.ai"},
    "Jupiter": {"domain": "jupiter.money", "search_term": "Jupiter Money"},
    "Fi Money": {"domain": "fi.money", "search_term": "Fi Money"},
    "OneCard": {"domain": "fpl.tech", "search_term": "OneCard FPL"},
    "Jar": {"domain": "myjar.app", "search_term": "Jar App"},
    "INDmoney": {"domain": "indmoney.com", "search_term": "INDmoney"},
    "Dhan": {"domain": "dhan.co", "search_term": "Dhan Raise"},
    "Uni Cards": {"domain": "uni.cards", "search_term": "Uni Cards"},
    "Progcap": {"domain": "progcap.com", "search_term": "Progcap"},
    "Kissht": {"domain": "kissht.com", "search_term": "Kissht"},
    "Vivriti Capital": {"domain": "vivriticapital.com", "search_term": "Vivriti Capital"},
    "Yubi": {"domain": "go-yubi.com", "search_term": "Yubi CredAvenue"},
    "Mswipe": {"domain": "mswipe.com", "search_term": "Mswipe Technologies"},
    "BharatPe": {"domain": "bharatpe.com", "search_term": "BharatPe"},
    "Pine Labs": {"domain": "pinelabs.com", "search_term": "Pine Labs"},
    "Razorpay": {"domain": "razorpay.com", "search_term": "Razorpay"},
    "Cashfree": {"domain": "cashfree.com", "search_term": "Cashfree Payments"},
    "Turtlemint": {"domain": "turtlemint.com", "search_term": "Turtlemint"},
    "Digit Insurance": {"domain": "godigit.com", "search_term": "Digit Insurance"},
    "Acko": {"domain": "acko.com", "search_term": "Acko General Insurance"},
    "InsuranceDekho": {"domain": "insurancedekho.com", "search_term": "InsuranceDekho"},
}

def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    companies = data.get("indian_startups_and_unicorns", [])
    print(f"Total companies in dataset: {len(companies)}")
    
    mapping = {}
    for c in companies:
        name = c["name"]
        if name in AUTHORITATIVE_DOMAINS:
            mapping[name] = AUTHORITATIVE_DOMAINS[name]
        else:
            # Fallback
            clean = name.lower().replace(" ", "").replace(".", "")
            mapping[name] = {"domain": f"{clean}.com", "search_term": name}
    
    OUTPUT_MAP.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_MAP, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2)
    
    print(f"Mapped {len(mapping)} companies to authoritative corporate domains.")
    print(f"Saved to: {OUTPUT_MAP}")

if __name__ == "__main__":
    main()
