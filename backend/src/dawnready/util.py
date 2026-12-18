"""Small shared helpers: IST time, ids, JSON/Decimal conversion."""
from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

IST = timezone(timedelta(hours=5, minutes=30), name="Asia/Kolkata")


def now_ist() -> datetime:
    return datetime.now(IST)


def parse_iso(s: str) -> datetime:
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=IST)


def new_id(prefix: str = "", n: int = 8) -> str:
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return prefix + "".join(secrets.choice(alphabet) for _ in range(n))


def new_token() -> str:
    return secrets.token_urlsafe(18)


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def to_ddb(obj):
    """Python → DynamoDB-safe (floats → Decimal, drop None in dicts)."""
    return json.loads(json.dumps(obj, default=str), parse_float=Decimal)


def from_ddb(obj):
    if isinstance(obj, list):
        return [from_ddb(v) for v in obj]
    if isinstance(obj, dict):
        return {k: from_ddb(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    return obj
