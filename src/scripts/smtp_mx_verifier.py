#!/usr/bin/env python3
"""Async DNS MX Resolution and SMTP Handshake Existence Verifier.

Features:
- Async DNS MX record resolution and provider classification
- In-memory MX record caching
- Catch-all canary detection (probe with a random nonexistent address)
- IP-block / Spamhaus PBL detection (e.g. Microsoft 365 residential block)
- Polite SMTP handshake verification (HELO -> MAIL FROM -> RCPT TO -> RSET/QUIT)
"""

from __future__ import annotations

import asyncio
import os
import random
import re
import string
from typing import Dict, List, Optional, Tuple
import aiosmtplib
import dns.asyncresolver


def classify_provider(mx_host: str) -> str:
    """Classify email service provider based on MX host."""
    host = mx_host.lower()
    if "google.com" in host or "googlemail.com" in host or "aspmx" in host:
        return "Google Workspace"
    if "outlook.com" in host or "protection.outlook.com" in host:
        return "Microsoft 365"
    if "zoho.com" in host or "zoho.in" in host:
        return "Zoho Mail"
    if "mimecast" in host:
        return "Mimecast"
    if "pphosted" in host or "proofpoint" in host:
        return "Proofpoint"
    return "Custom / Generic"


class AsyncDNSResolver:
    """Handles asynchronous DNS MX record lookups with in-memory caching."""

    def __init__(self, timeout: float = 6.0):
        self.resolver = dns.asyncresolver.Resolver()
        self.resolver.timeout = timeout
        self.resolver.lifetime = timeout
        self._cache: Dict[str, List[Tuple[str, int]]] = {}

    async def get_mx_hosts(self, domain: str) -> List[Tuple[str, int]]:
        """Resolve and return list of (mx_host, preference) sorted by preference."""
        d = domain.strip().lower()
        if d in self._cache:
            return self._cache[d]

        try:
            answers = await self.resolver.resolve(d, "MX")
            hosts = [
                (r.exchange.to_text().rstrip("."), int(r.preference))
                for r in answers
            ]
            hosts.sort(key=lambda x: x[1])
            self._cache[d] = hosts
            return hosts
        except Exception:
            self._cache[d] = []
            return []


class AsyncSMTPVerifier:
    """Validates email mailbox existence via SMTP handshake probes."""

    def __init__(
        self,
        dns_resolver: Optional[AsyncDNSResolver] = None,
        sender_email: str = "verify@validator.local",
        helo_host: str = "validator.local",
        timeout: float = 10.0,
    ):
        self.dns_resolver = dns_resolver or AsyncDNSResolver()
        self.sender_email = sender_email
        self.helo_host = helo_host
        self.timeout = timeout
        self._domain_status_cache: Dict[str, Dict[str, any]] = {}

    async def inspect_domain(self, domain: str) -> Dict[str, any]:
        """Inspect domain for MX validity, primary MX host, catch-all, and IP-block status."""
        d = domain.strip().lower()
        if d in self._domain_status_cache:
            return self._domain_status_cache[d]

        mx_hosts = await self.dns_resolver.get_mx_hosts(d)
        if not mx_hosts:
            res = {
                "domain": d,
                "has_mx": False,
                "primary_mx": None,
                "provider": "None",
                "is_catch_all": False,
                "is_ip_blocked": False,
            }
            self._domain_status_cache[d] = res
            return res

        primary_mx = mx_hosts[0][0]
        provider = classify_provider(primary_mx)

        # Pre-flight Canary Test: check catch-all and host IP blocking
        rand_str = "".join(random.choices(string.ascii_lowercase + string.digits, k=16))
        canary_email = f"canary_probe_{rand_str}@{d}"
        canary_res = await self.probe_single_address(canary_email, primary_mx)

        is_catch_all = canary_res.get("status") == "VERIFIED"
        is_ip_blocked = canary_res.get("status") == "IP_BLOCKED"

        res = {
            "domain": d,
            "has_mx": True,
            "primary_mx": primary_mx,
            "provider": provider,
            "is_catch_all": is_catch_all,
            "is_ip_blocked": is_ip_blocked,
        }
        self._domain_status_cache[d] = res
        return res

    async def probe_single_address(
        self, email: str, mx_host: str
    ) -> Dict[str, any]:
        """Conducts an SMTP handshake against an MX host without sending data."""
        smtp = aiosmtplib.SMTP(
            hostname=mx_host,
            port=25,
            timeout=self.timeout,
        )

        try:
            await smtp.connect()
            await smtp.ehlo(hostname=self.helo_host)
            await smtp.mail(self.sender_email)

            # Probe recipient
            code, msg = await smtp.rcpt(email)
            await smtp.quit()

            if code in (250, 251):
                return {
                    "email": email,
                    "status": "VERIFIED",
                    "code": code,
                    "message": msg.strip().replace("\n", " "),
                }
            return {
                "email": email,
                "status": "UNKNOWN",
                "code": code,
                "message": msg.strip().replace("\n", " "),
            }

        except aiosmtplib.errors.SMTPRecipientRefused as exc:
            try:
                await smtp.quit()
            except Exception:
                pass

            msg_str = str(exc.message)
            # Detect client IP blocks (Spamhaus PBL, 5.7.1 Service unavailable, access denied)
            if any(
                k in msg_str.lower()
                for k in [
                    "blocked",
                    "spamhaus",
                    "service unavailable",
                    "access denied",
                    "relay denied",
                    "5.7.1",
                ]
            ):
                return {
                    "email": email,
                    "status": "IP_BLOCKED",
                    "code": exc.code,
                    "message": msg_str.strip().replace("\n", " "),
                }

            # Standard mailbox non-existence
            return {
                "email": email,
                "status": "REJECTED",
                "code": exc.code,
                "message": msg_str.strip().replace("\n", " "),
            }

        except aiosmtplib.errors.SMTPServerDisconnected:
            return {
                "email": email,
                "status": "DISCONNECTED",
                "code": None,
                "message": "Mail server disconnected unexpectedly",
            }

        except (asyncio.TimeoutError, aiosmtplib.errors.SMTPTimeoutError):
            return {
                "email": email,
                "status": "TIMEOUT",
                "code": None,
                "message": "Connection timed out",
            }

        except Exception as exc:
            try:
                await smtp.quit()
            except Exception:
                pass
            return {
                "email": email,
                "status": "ERROR",
                "code": None,
                "message": str(exc),
            }

    async def verify_email(self, email: str) -> Dict[str, any]:
        """High-level verification of a single email address."""
        if "@" not in email:
            return {"email": email, "status": "INVALID_FORMAT"}

        domain = email.split("@")[1].strip().lower()
        info = await self.inspect_domain(domain)
        if not info["has_mx"]:
            return {
                "email": email,
                "status": "NO_MX_RECORD",
                "provider": "None",
                "is_catch_all": False,
            }

        if info["is_catch_all"]:
            return {
                "email": email,
                "status": "CATCH_ALL",
                "mx_host": info["primary_mx"],
                "provider": info["provider"],
                "is_catch_all": True,
            }

        if info["is_ip_blocked"]:
            return {
                "email": email,
                "status": "IP_BLOCKED",
                "mx_host": info["primary_mx"],
                "provider": info["provider"],
                "is_catch_all": False,
            }

        probe_res = await self.probe_single_address(email, info["primary_mx"])
        probe_res["mx_host"] = info["primary_mx"]
        probe_res["provider"] = info["provider"]
        probe_res["is_catch_all"] = False
        return probe_res


if __name__ == "__main__":
    import sys

    test_addr = sys.argv[1] if len(sys.argv) > 1 else "atish.munje@cred.club"

    async def run_test():
        verifier = AsyncSMTPVerifier()
        print(f"Inspecting and probing: {test_addr}...")
        res = await verifier.verify_email(test_addr)
        print("Result:", res)

    asyncio.run(run_test())
