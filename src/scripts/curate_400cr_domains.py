import json
from pathlib import Path

INPUT_FILE = Path("src/job_search_results/leads_and_startups/funded_startups_400cr_oct2026.json")
OUTPUT_FILE = Path("src/job_search_results/leads_and_startups/company_domain_map_400cr.json")

# Hand-curated, authoritative domains and search terms for all 54 Indian startups & unicorns
CURATED_MAP = {
    "Emergent": {"domain": "emergentai.com", "search_term": "Emergent"},
    "Uniphore": {"domain": "uniphore.com", "search_term": "Uniphore"},
    "MoEngage": {"domain": "moengage.com", "search_term": "MoEngage"},
    "Fractal Analytics": {"domain": "fractal.ai", "search_term": "Fractal Analytics"},
    "Impetus Technologies": {"domain": "impetus.com", "search_term": "Impetus Technologies"},
    "Kore.ai": {"domain": "kore.ai", "search_term": "Kore.ai"},
    "Sirion (SirionLabs)": {"domain": "sirion.ai", "search_term": "SirionLabs"},
    "Darwinbox": {"domain": "darwinbox.com", "search_term": "Darwinbox"},
    "Innovaccer": {"domain": "innovaccer.com", "search_term": "Innovaccer"},
    "InMobi (& Glance)": {"domain": "inmobi.com", "search_term": "InMobi"},
    "KuKu FM": {"domain": "kukufm.com", "search_term": "Kuku FM"},
    "CRED": {"domain": "cred.club", "search_term": "CRED"},
    "KreditBee": {"domain": "kreditbee.in", "search_term": "KreditBee"},
    "Navi Technologies": {"domain": "navi.com", "search_term": "Navi Technologies"},
    "Slice": {"domain": "sliceit.com", "search_term": "Slice"},
    "Raise Financial (Dhan)": {"domain": "dhan.co", "search_term": "Dhan Raise Financial"},
    "Juspay": {"domain": "juspay.in", "search_term": "Juspay"},
    "Moneyview": {"domain": "moneyview.in", "search_term": "Moneyview"},
    "Pine Labs (& Setu)": {"domain": "pinelabs.com", "search_term": "Pine Labs"},
    "Kissht (Ring)": {"domain": "kissht.com", "search_term": "Kissht"},
    "InCred": {"domain": "incred.com", "search_term": "InCred"},
    "Fibe (EarlySalary)": {"domain": "fibe.in", "search_term": "Fibe EarlySalary"},
    "OneCard (FPL Tech)": {"domain": "fpl.tech", "search_term": "OneCard FPL"},
    "BharatPe": {"domain": "bharatpe.com", "search_term": "BharatPe"},
    "InsuranceDekho": {"domain": "insurancedekho.com", "search_term": "InsuranceDekho"},
    "Yubi (CredAvenue)": {"domain": "go-yubi.com", "search_term": "Yubi CredAvenue"},
    "NeoGrowth Credit": {"domain": "neogrowth.in", "search_term": "NeoGrowth Credit"},
    "M2P Fintech": {"domain": "m2pfintech.com", "search_term": "M2P Fintech"},
    "Finnable": {"domain": "finnable.com", "search_term": "Finnable Technologies"},
    "Zepto": {"domain": "zeptonow.com", "search_term": "Zepto"},
    "Lenskart": {"domain": "lenskart.in", "search_term": "Lenskart"},
    "Porter": {"domain": "porter.in", "search_term": "Porter"},
    "Spinny": {"domain": "spinny.com", "search_term": "Spinny"},
    "Udaan": {"domain": "udaan.com", "search_term": "Udaan"},
    "Shadowfax": {"domain": "shadowfax.in", "search_term": "Shadowfax"},
    "PhysicsWallah (PW)": {"domain": "pw.live", "search_term": "PhysicsWallah"},
    "Ather Energy": {"domain": "atherenergy.com", "search_term": "Ather Energy"},
    "Square Yards": {"domain": "squareyards.com", "search_term": "Square Yards"},
    "upGrad": {"domain": "upgrad.com", "search_term": "upGrad"},
    "Shiprocket": {"domain": "shiprocket.in", "search_term": "Shiprocket"},
    "Ripplr": {"domain": "ripplr.in", "search_term": "Ripplr"},
    "Rapido": {"domain": "rapido.bike", "search_term": "Rapido"},
    "IntrCity SmartBus": {"domain": "intrcity.com", "search_term": "IntrCity SmartBus"},
    "River Mobility": {"domain": "rideriver.com", "search_term": "River Mobility"},
    "Euler Motors": {"domain": "eulermotors.com", "search_term": "Euler Motors"},
    "Infra.Market": {"domain": "infra.market", "search_term": "Infra.Market"},
    "Zetwerk": {"domain": "zetwerk.com", "search_term": "Zetwerk"},
    "Captain Fresh": {"domain": "captainfresh.in", "search_term": "Captain Fresh"},
    "DeHaat": {"domain": "agrevolution.in", "search_term": "DeHaat"},
    "Tessolve": {"domain": "tessolve.com", "search_term": "Tessolve"},
    "Wakefit": {"domain": "wakefit.co", "search_term": "Wakefit"},
    "AgroStar": {"domain": "agrostar.in", "search_term": "AgroStar"},
    "GIVA": {"domain": "giva.co", "search_term": "GIVA Jewellery"},
    "Arya.ag": {"domain": "arya.ag", "search_term": "Arya.ag"},
}

def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    companies = data.get("indian_startups_and_unicorns", [])
    print(f"Total companies in dataset: {len(companies)}")
    
    missing = [c["name"] for c in companies if c["name"] not in CURATED_MAP]
    if missing:
        print(f"ERROR: Missing entries for: {missing}")
        return
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(CURATED_MAP, f, indent=2)
    
    print(f"Successfully verified and saved all {len(CURATED_MAP)} companies to {OUTPUT_FILE}!")

if __name__ == "__main__":
    main()
