import os
import json
from dotenv import load_dotenv
import hashlib
import hmac
import secrets
import re
from datetime import datetime


def load_env(env_path=None):
    if env_path:
        load_dotenv(env_path)
    else:
        load_dotenv()


def read_campaign_data(path):
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(obj, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)


def ensure_hash_salt(env_path=None):
    """Ensure an HMAC salt exists in the .env file; return the salt string."""
    load_dotenv(env_path)
    salt = os.getenv("HASH_SALT")
    if salt:
        return salt
    # generate a new random 32-byte hex salt
    salt = secrets.token_hex(32)
    env_file = env_path or os.path.join(os.path.dirname(__file__), ".env")
    # append to .env
    with open(env_file, "a", encoding="utf-8") as f:
        f.write(f"\nHASH_SALT={salt}\n")
    # load into env for this process
    os.environ["HASH_SALT"] = salt
    return salt


def hash_pii(value, salt=None):
    if value is None:
        return value
    if salt is None:
        salt = os.getenv("HASH_SALT")
    if salt is None:
        salt = ensure_hash_salt()
    if not isinstance(value, str):
        value = str(value)
    digest = hmac.new(salt.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest


def normalize_date_series(series):
    # parse ambiguous dates to ISO; try common formats then fallback to pandas parse
    def _parse(v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return None
        s = str(v).strip()
        # try ISO first
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m-%d-%Y", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M"):
            try:
                return datetime.strptime(s, fmt).date().isoformat()
            except Exception:
                pass
        # last resort: let pandas try
        try:
            return pd.to_datetime(s, errors="coerce").date().isoformat()
        except Exception:
            return None

    import pandas as pd
    return series.apply(lambda x: _parse(x))


def split_r_score(val):
    # Examples: '5(Risk)' -> (5, 'Risk')
    if val is None:
        return (None, None)
    s = str(val)
    m = re.match(r"(\d+)(?:\((.*)\))?", s)
    if not m:
        return (None, s)
    num = int(m.group(1))
    label = m.group(2) or ""
    return (num, label)
