#!/usr/bin/env python3
"""Email Permutation Engine.

Generates standardized, statistically prioritized candidate email permutations
given a person's first name, last name, and corporate domain.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional, Tuple

# Statistical weights based on empirical global B2B corporate email distribution
PERMUTATION_TEMPLATES: List[Tuple[str, str, float]] = [
    ("first.last", "{first}.{last}@{domain}", 0.477),
    ("flast", "{f}{last}@{domain}", 0.268),
    ("first", "{first}@{domain}", 0.081),
    ("first.l", "{first}.{l}@{domain}", 0.035),
    ("firstlast", "{first}{last}@{domain}", 0.023),
    ("first_last", "{first}_{last}@{domain}", 0.023),
    ("f.last", "{f}.{last}@{domain}", 0.021),
    ("last.first", "{last}.{first}@{domain}", 0.012),
    ("firstl", "{first}{l}@{domain}", 0.010),
    ("last", "{last}@{domain}", 0.008),
]


def clean_name_part(part: str) -> str:
    """Sanitize a name component: strip titles, lowercase, remove diacritics and special characters."""
    if not part:
        return ""
    # Strip common titles and prefixes
    cleaned = re.sub(
        r"^(mr|mrs|ms|dr|prof)\.?\s+", "", part.strip(), flags=re.IGNORECASE
    )
    # Remove accents/diacritics (e.g., é -> e)
    nfkd_form = unicodedata.normalize("NFKD", cleaned)
    ascii_str = nfkd_form.encode("ASCII", "ignore").decode("utf-8")
    # Retain only alphabetic characters
    only_alpha = re.sub(r"[^a-zA-Z]", "", ascii_str)
    return only_alpha.lower()


def sanitize_domain(domain: str) -> str:
    """Clean domain string (remove https://, trailing slashes, www.)."""
    d = domain.strip().lower()
    d = re.sub(r"^https?://", "", d)
    d = re.sub(r"^www\.", "", d)
    d = d.split("/")[0]
    return d


def parse_full_name(full_name: str) -> Tuple[str, str]:
    """Parse a full name string into (first_name, last_name)."""
    parts = [clean_name_part(p) for p in full_name.split() if p]
    parts = [p for p in parts if p]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[-1]


def generate_permutations(
    first_name: str,
    last_name: str,
    domain: str,
    preferred_pattern: Optional[str] = None,
) -> List[Dict[str, str]]:
    """Generate prioritized email permutations.

    If a preferred_pattern is provided (e.g., 'first.last'), it will be placed first.

    Returns:
        List of dicts: [{"pattern_name": "...", "email": "...", "weight": 0.477}, ...]
    """
    first = clean_name_part(first_name)
    last = clean_name_part(last_name)
    dom = sanitize_domain(domain)

    if not first or not dom:
        return []

    f = first[0]
    l = last[0] if last else ""

    results: List[Dict[str, str]] = []
    seen_emails = set()

    # Reorder templates if preferred_pattern is specified
    ordered_templates = list(PERMUTATION_TEMPLATES)
    if preferred_pattern:
        ordered_templates.sort(
            key=lambda t: 0 if t[0] == preferred_pattern else 1
        )

    for pattern_name, template, weight in ordered_templates:
        # Skip templates that require last name if not present
        if not last and any(tag in template for tag in ("{last}", "{l}")):
            continue

        try:
            email = template.format(first=first, last=last, f=f, l=l, domain=dom)
            if email not in seen_emails:
                seen_emails.add(email)
                results.append(
                    {
                        "pattern_name": pattern_name,
                        "email": email,
                        "weight": weight,
                    }
                )
        except KeyError:
            continue

    return results


if __name__ == "__main__":
    import sys

    fname = sys.argv[1] if len(sys.argv) > 1 else "Atish"
    lname = sys.argv[2] if len(sys.argv) > 2 else "Munje"
    dname = sys.argv[3] if len(sys.argv) > 3 else "cred.club"

    perms = generate_permutations(fname, lname, dname)
    print(f"Generated {len(perms)} candidate emails for {fname} {lname} @ {dname}:")
    for i, p in enumerate(perms, 1):
        print(f"  {i:2d}. {p['pattern_name']:<12} -> {p['email']} (weight: {p['weight']:.3f})")
