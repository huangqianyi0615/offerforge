"""Offline deterministic Pro Activation Key generator & verifier.

Format: OFFER-PRO-<4ALNUM>-<4ALNUM>-<4HEX_CHECKSUM>
Verified identically offline in Python and browser JS (zero server required).
"""

from __future__ import annotations

import argparse
import re
import secrets

_KEY_RE = re.compile(r"^OFFER-(PRO|MAX)-([A-Z0-9]{4})-([A-Z0-9]{4})-([A-F0-9]{4})$")
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_SALT = "OFFERFORGE-2026-V1"


def compute_checksum(tier: str, seg1: str, seg2: str) -> str:
    """Deterministic FNV-1a 16-bit checksum (matches web/app.js identically)."""
    payload = f"{_SALT}:{tier}:{seg1}:{seg2}"
    h = 0x811C9DC5
    for ch in payload.encode("utf-8"):
        h ^= ch
        h = (h * 0x01000193) & 0xFFFFFFFF
    val = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"{val:04X}"


def generate_key(tier: str = "PRO") -> str:
    t = tier.strip().upper()
    if t not in {"PRO", "MAX"}:
        raise ValueError("tier must be PRO or MAX")
    seg1 = "".join(secrets.choice(_ALPHABET) for _ in range(4))
    seg2 = "".join(secrets.choice(_ALPHABET) for _ in range(4))
    chk = compute_checksum(t, seg1, seg2)
    return f"OFFER-{t}-{seg1}-{seg2}-{chk}"


def verify_key(raw_key: str) -> tuple[bool, str]:
    clean = (raw_key or "").strip().upper()
    m = _KEY_RE.match(clean)
    if not m:
        return False, "激活码格式应为 OFFER-PRO-XXXX-XXXX-CCCC"
    tier, seg1, seg2, chk = m.groups()
    expected = compute_checksum(tier, seg1, seg2)
    if chk != expected:
        return False, "激活码校验未通过，请核对是否输错字符"
    return True, tier


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="offerforge.license", description="OfferForge Offline License Utility")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_gen = sub.add_parser("gen", help="Generate offline Pro activation keys")
    p_gen.add_argument("--tier", choices=["PRO", "MAX"], default="PRO")
    p_gen.add_argument("--count", type=int, default=5)
    p_ver = sub.add_parser("verify", help="Verify an activation key")
    p_ver.add_argument("key")
    args = parser.parse_args(argv)
    if args.cmd == "gen":
        for _ in range(max(1, min(args.count, 50))):
            print(generate_key(args.tier))
        return 0
    ok, msg = verify_key(args.key)
    print(f"VALID ({msg})" if ok else f"INVALID: {msg}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
