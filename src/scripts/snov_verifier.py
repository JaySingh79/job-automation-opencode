#!/usr/bin/env python3
"""Snov.io API v2 Client for Domain Search, Email Verification, and Name+Domain Lookup.

Reads SNOV_API_USER_ID and SNOV_API_SECRET from environment / .env via python-dotenv.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

WORKSPACE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(WORKSPACE_DIR / ".env")

BASE_URL = "https://api.snov.io"


class SnovClient:
    def __init__(self) -> None:
        self.client_id = os.environ.get("SNOV_API_USER_ID", "").strip()
        self.client_secret = os.environ.get("SNOV_API_SECRET", "").strip()
        if not self.client_id or not self.client_secret:
            raise RuntimeError("SNOV_API_USER_ID or SNOV_API_SECRET not set in environment/.env")
        self.token: Optional[str] = None

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        use_auth: bool = True,
    ) -> Dict[str, Any]:
        url = f"{BASE_URL}{path}"
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if use_auth:
            if not self.token:
                self.authenticate()
            headers["Authorization"] = f"Bearer {self.token}"

        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
            return {"error": True, "status_code": exc.code, "detail": err_body}

    def authenticate(self) -> str:
        res = self._request(
            "POST",
            "/v1/oauth/access_token",
            {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            use_auth=False,
        )
        tok = res.get("access_token")
        if not tok:
            raise RuntimeError(f"Snov.io auth failed: {res}")
        self.token = tok
        return tok

    def get_balance(self) -> Dict[str, Any]:
        return self._request("GET", "/v1/get-balance")

    def poll_task(self, result_path: str, max_wait: int = 30) -> Dict[str, Any]:
        deadline = time.time() + max_wait
        while time.time() < deadline:
            res = self._request("GET", result_path)
            status = res.get("status")
            if status in ("completed", "done", "finished") or (
                "data" in res and status not in ("in_progress", "pending", "processing")
            ):
                return res
            if res.get("error"):
                return res
            time.sleep(2.0)
        return {"error": True, "detail": f"Timed out polling {result_path}"}

    def _extract_task_hash(self, res: Dict[str, Any]) -> Optional[str]:
        data = res.get("data")
        if isinstance(data, dict) and data.get("task_hash"):
            return str(data["task_hash"])
        meta = res.get("meta")
        if isinstance(meta, dict) and meta.get("task_hash"):
            return str(meta["task_hash"])
        if res.get("task_hash"):
            return str(res["task_hash"])
        return None

    def domain_search(self, domain: str) -> Dict[str, Any]:
        start = self._request("POST", "/v2/domain-search/start", {"domain": domain})
        if start.get("error"):
            return start
        task_hash = self._extract_task_hash(start)
        if not task_hash:
            return start
        return self.poll_task(f"/v2/domain-search/result/{task_hash}")

    def domain_emails(self, domain: str) -> Dict[str, Any]:
        start = self._request("POST", "/v2/domain-search/domain-emails/start", {"domain": domain})
        if start.get("error"):
            return start
        task_hash = self._extract_task_hash(start)
        if not task_hash:
            return start
        return self.poll_task(f"/v2/domain-search/domain-emails/result/{task_hash}")

    def verify_emails(self, emails: List[str]) -> Dict[str, Any]:
        start = self._request("POST", "/v2/email-verification/start", {"emails": emails})
        if start.get("error"):
            return start
        task_hash = self._extract_task_hash(start)
        if not task_hash:
            return start
        return self.poll_task(f"/v2/email-verification/result?task_hash={urllib.parse.quote(str(task_hash))}", max_wait=120)


def infer_pattern_from_samples(emails: List[str]) -> Optional[str]:
    """Infer dominant corporate email pattern from 2-3 sample emails."""
    counts: Dict[str, int] = {}
    for em in emails:
        local = em.split("@")[0].lower()
        # Skip generic/role or numeric-prefixed addresses
        if local in {"hr", "admin", "info", "support", "contact", "careers", "jobs"} or any(ch.isdigit() for ch in local):
            continue
        if "." in local:
            parts = local.split(".")
            if len(parts) == 2:
                if len(parts[1]) == 1:
                    pat = "first.l"
                elif len(parts[0]) == 1:
                    pat = "f.last"
                else:
                    pat = "first.last"
                counts[pat] = counts.get(pat, 0) + 1
        elif "_" in local:
            counts["first_last"] = counts.get("first_last", 0) + 1
        else:
            counts["first"] = counts.get("first", 0) + 1
    if not counts:
        return None
    return max(counts.items(), key=lambda x: x[1])[0]


def save_domain_pattern(domain: str, pattern: str, samples: List[str], source: str = "snov_domain_search") -> None:
    """Persist inferred pattern to src/contacts/domain_patterns.json (0-credit cache for future runs)."""
    patterns_path = WORKSPACE_DIR / "src/contacts/domain_patterns.json"
    patterns_path.parent.mkdir(parents=True, exist_ok=True)
    if patterns_path.exists():
        reg = json.loads(patterns_path.read_text(encoding="utf-8"))
    else:
        reg = {"updated_at": None, "domains": {}}
    domains = reg.setdefault("domains", {})
    entry = domains.setdefault(domain, {})
    entry["verified_pattern"] = pattern
    entry["pattern_source"] = source
    entry["sample_emails"] = samples[:5]
    reg["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    patterns_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Snov.io API v2 credit-frugal pattern discovery.")
    parser.add_argument("--discover-pattern", help="Discover pattern for a domain from 2-3 sample emails (1 credit) and cache it")
    parser.add_argument("--domain", help="Domain to inspect via Snov.io Domain Search v2")
    parser.add_argument("--verify-files", nargs="+", help="Lead JSON files containing confirmed_pattern_email")
    parser.add_argument("--limit", type=int, default=3, help="Max emails to verify if --verify-files is used (default: 3)")
    parser.add_argument("--save-results", action="store_true", help="Write snov_status back into verify-files")
    args = parser.parse_args()

    client = SnovClient()
    client.authenticate()
    print("Authenticated with Snov.io API.")
    print("Balance:", json.dumps(client.get_balance(), indent=2))

    if args.discover_pattern:
        dom = args.discover_pattern.strip().lower()
        patterns_path = WORKSPACE_DIR / "src/contacts/domain_patterns.json"
        if patterns_path.exists():
            reg = json.loads(patterns_path.read_text(encoding="utf-8"))
            cached = reg.get("domains", {}).get(dom, {}).get("verified_pattern")
            if cached:
                print(f"[CACHE HIT - 0 credits] {dom} already has verified_pattern: {cached}")
                return

        emails_res = client.domain_emails(dom)
        raw_emails = [
            row.get("email", "").lower()
            for row in emails_res.get("data", [])
            if isinstance(row, dict) and row.get("email")
        ]
        # Only inspect first 10 non-generic emails to infer pattern (no bulk extract)
        samples = [
            e for e in raw_emails
            if e.split("@")[0] not in {"hr", "admin", "info", "support", "contact", "careers", "jobs"}
            and not any(ch.isdigit() for ch in e.split("@")[0])
        ][:5]
        inferred = infer_pattern_from_samples(samples)
        if inferred:
            save_domain_pattern(dom, inferred, samples)
            print(f"[LEARNED] {dom} -> pattern: {inferred} (samples: {samples[:3]})")
        else:
            print(f"[WARN] Could not infer pattern for {dom} from samples: {samples}")
        return

    if args.domain:
        print(f"\n--- Domain Search v2: {args.domain} ---")
        info = client.domain_search(args.domain)
        print("Domain Info:", json.dumps(info, indent=2)[:2000])
        emails_res = client.domain_emails(args.domain)
        print("Domain Emails:", json.dumps(emails_res, indent=2)[:2000])

    if args.verify_files:
        to_verify: List[str] = []
        loaded_files: List[tuple[Path, List[Dict[str, Any]]]] = []
        for fp in args.verify_files:
            p = Path(fp)
            data = json.loads(p.read_text(encoding="utf-8"))
            loaded_files.append((p, data))
            for item in data:
                if item.get("snov_status"):
                    continue
                em = item.get("confirmed_pattern_email") or item.get("top_candidate_email")
                if em and em not in to_verify:
                    to_verify.append(em)

        batch = to_verify[: args.limit]
        print(f"\n--- Verifying {len(batch)} emails via Snov.io v2 ---")
        status_map: Dict[str, Dict[str, Any]] = {}
        for i in range(0, len(batch), 10):
            chunk = batch[i : i + 10]
            vres = client.verify_emails(chunk)
            for row in vres.get("data", []):
                em = (row.get("email") or "").lower()
                res = row.get("result") or {}
                status_map[em] = {
                    "smtp_status": res.get("smtp_status", "unknown"),
                    "reason": res.get("unknown_status_reason", ""),
                }

        valid_cnt = sum(1 for v in status_map.values() if v["smtp_status"] == "valid")
        print(f"Verified {len(status_map)} emails -> valid: {valid_cnt}, catchall/unknown: {len(status_map) - valid_cnt}")
        for em, info in status_map.items():
            print(f"  {em:40s} -> {info['smtp_status']} {info['reason']}")

        if args.save_results:
            for p, data in loaded_files:
                for item in data:
                    em = (item.get("confirmed_pattern_email") or item.get("top_candidate_email") or "").lower()
                    if em in status_map:
                        item["snov_status"] = status_map[em]["smtp_status"]
                        item["snov_reason"] = status_map[em]["reason"]
                p.write_text(json.dumps(data, indent=2), encoding="utf-8")
            print("Updated lead files with snov_status.")


if __name__ == "__main__":
    main()
