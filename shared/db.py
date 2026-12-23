import hashlib
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SEED_PATH = BASE_DIR / "seed_data.json"
DB_PATH = Path(os.getenv("MOCK_PORTALS_DB", BASE_DIR / "mock_portals.db")).resolve()

STARTER_DEV_KEY = "err404_dev_2026"

PORTAL_REGISTRY = [
    {"id": "udyam",      "name": "Udyam Registration Portal",     "short": "Udyam",      "code": "UD", "port": 8101, "color": "#1e3a8a", "accent": "#f59e0b"},
    {"id": "jansamarth", "name": "JanSamarth Portal",             "short": "JanSamarth", "code": "JS", "port": 8102, "color": "#0f4c81", "accent": "#10b981"},
    {"id": "digilocker", "name": "DigiLocker",                    "short": "DigiLocker", "code": "DL", "port": 8103, "color": "#1d4ed8", "accent": "#38bdf8"},
    {"id": "gst",        "name": "GST Portal",                    "short": "GST",        "code": "GS", "port": 8104, "color": "#0b2d5c", "accent": "#d97706"},
    {"id": "itr",        "name": "Income Tax e-Filing Portal",    "short": "ITR",        "code": "IT", "port": 8105, "color": "#312e81", "accent": "#818cf8"},
    {"id": "cibil",      "name": "TransUnion CIBIL",              "short": "CIBIL",      "code": "CB", "port": 8106, "color": "#0f172a", "accent": "#00a6ca"},
    {"id": "bank",       "name": "Demo Bank of India",            "short": "Bank",       "code": "BK", "port": 8107, "color": "#064e3b", "accent": "#34d399"},
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS api_keys (
    key_id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    scope TEXT NOT NULL,
    key_prefix TEXT NOT NULL,
    key_hash TEXT UNIQUE NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    last_used_at TEXT
);

CREATE TABLE IF NOT EXISTS applicants (
    pan TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    business TEXT NOT NULL,
    gstin TEXT NOT NULL,
    udyam_number TEXT NOT NULL,
    bank_account TEXT NOT NULL,
    ifsc TEXT NOT NULL,
    mobile TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portal_records (
    portal_id TEXT NOT NULL,
    pan TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    PRIMARY KEY (portal_id, pan)
);

CREATE TABLE IF NOT EXISTS portal_meta (
    portal_id TEXT PRIMARY KEY,
    meta_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS consent_logs (
    consent_id TEXT PRIMARY KEY,
    pan TEXT NOT NULL,
    requester TEXT NOT NULL,
    scopes_json TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

def get_conn(readonly: bool = False) -> sqlite3.Connection:
    if not DB_PATH.exists():
        init_db()
    target = f"{DB_PATH.resolve().as_uri()}?mode=ro" if readonly else str(DB_PATH)
    conn = sqlite3.connect(target, uri=readonly, check_same_thread=False, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    with sqlite3.connect(DB_PATH, timeout=5.0) as conn:
        conn.execute("PRAGMA journal_mode=DELETE;")
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM applicants").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO applicants (pan,name,business,gstin,udyam_number,bank_account,ifsc,mobile,email) VALUES (?,?,?,?,?,?,?,?,?)",
                [(a["pan"], a["name"], a["business"], a["gstin"], a["udyam_number"], a["bank_account"], a["ifsc"], a["mobile"], a["email"]) for a in seed["applicants"]],
            )
            for pid in ("udyam", "jansamarth", "digilocker", "gst", "itr", "cibil", "bank"):
                for rec in seed[pid]:
                    conn.execute(
                        "INSERT INTO portal_records (portal_id, pan, payload_json) VALUES (?,?,?)",
                        (pid, rec["pan"], json.dumps(rec)),
                    )
            for bsum in seed["bank_summaries"]:
                conn.execute(
                    "INSERT INTO portal_records (portal_id, pan, payload_json) VALUES (?,?,?)",
                    ("bank_summary", bsum["pan"], json.dumps(bsum)),
                )
            for meta_key, pid in (("udyam_meta", "udyam"), ("gst_meta", "gst"), ("itr_meta", "itr"), ("cibil_meta", "cibil"), ("bank_meta", "bank")):
                conn.execute("INSERT INTO portal_meta (portal_id, meta_json) VALUES (?,?)", (pid, json.dumps(seed[meta_key])))
        # Backfill bank portal records/meta when upgrading an existing v4 SQLite DB
        if conn.execute("SELECT COUNT(*) FROM portal_records WHERE portal_id='bank'").fetchone()[0] == 0:
            for rec in seed.get("bank", []):
                conn.execute(
                    "INSERT OR IGNORE INTO portal_records (portal_id, pan, payload_json) VALUES (?,?,?)",
                    ("bank", rec["pan"], json.dumps(rec)),
                )
        if conn.execute("SELECT COUNT(*) FROM portal_meta WHERE portal_id='bank'").fetchone()[0] == 0 and "bank_meta" in seed:
            conn.execute(
                "INSERT OR IGNORE INTO portal_meta (portal_id, meta_json) VALUES (?,?)",
                ("bank", json.dumps(seed["bank_meta"])),
            )
        if conn.execute("SELECT COUNT(*) FROM api_keys").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO api_keys (key_id, label, scope, key_prefix, key_hash, is_active, created_at, last_used_at) VALUES (?,?,?,?,?,1,?,NULL)",
                (
                    "KEY-ERR40401",
                    "Starter Error 404 Dev Key",
                    "all",
                    STARTER_DEV_KEY[:11] + "...",
                    hash_key(STARTER_DEV_KEY),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
        conn.commit()

def fetch_applicants() -> list[dict]:
    conn = get_conn(readonly=True)
    rows = [dict(r) for r in conn.execute("SELECT * FROM applicants ORDER BY pan")]
    # Keep original dataset order (Yuvaraj -> Mohanapriya -> Sowmiya -> Sathiya -> Nithya)
    order = {"ZZZPY0001A": 1, "ZZZPM0002A": 2, "ZZZPS0003A": 3, "ZZZPS0004A": 4, "ZZZPN0005A": 5}
    rows.sort(key=lambda r: order.get(r["pan"], 99))
    conn.close()
    return rows

def fetch_record(portal_id: str, pan: str) -> dict | None:
    conn = get_conn(readonly=True)
    row = conn.execute(
        "SELECT payload_json FROM portal_records WHERE portal_id=? AND pan=?",
        (portal_id, pan.upper()),
    ).fetchone()
    conn.close()
    return json.loads(row["payload_json"]) if row else None

def fetch_all_records(portal_id: str) -> list[dict]:
    conn = get_conn(readonly=True)
    rows = conn.execute("SELECT pan, payload_json FROM portal_records WHERE portal_id=?", (portal_id,)).fetchall()
    conn.close()
    order = {"ZZZPY0001A": 1, "ZZZPM0002A": 2, "ZZZPS0003A": 3, "ZZZPS0004A": 4, "ZZZPN0005A": 5}
    data = [json.loads(r["payload_json"]) for r in rows]
    data.sort(key=lambda d: order.get(d.get("pan", ""), 99))
    return data

def fetch_meta(portal_id: str) -> dict:
    conn = get_conn(readonly=True)
    row = conn.execute("SELECT meta_json FROM portal_meta WHERE portal_id=?", (portal_id,)).fetchone()
    conn.close()
    return json.loads(row["meta_json"]) if row else {}

def create_api_key(label: str, scope: str = "all") -> dict:
    clean_label = (label or "Agent Key").strip()[:60]
    valid_scopes = {"all"} | {p["id"] for p in PORTAL_REGISTRY}
    if scope not in valid_scopes:
        raise ValueError(f"Invalid scope: {scope}")
    tag = "all" if scope == "all" else scope[:4]
    raw_key = f"mock_{tag}_{secrets.token_hex(16)}"
    key_id = f"KEY-{secrets.token_hex(4).upper()}"
    prefix = raw_key[:13] + "..."
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = get_conn(readonly=False)
    conn.execute(
        "INSERT INTO api_keys (key_id, label, scope, key_prefix, key_hash, is_active, created_at, last_used_at) VALUES (?,?,?,?,?,1,?,NULL)",
        (key_id, clean_label, scope, prefix, hash_key(raw_key), ts),
    )
    conn.commit()
    conn.close()
    return {"key_id": key_id, "label": clean_label, "scope": scope, "key_prefix": prefix, "api_key": raw_key, "created_at": ts}

def list_api_keys() -> list[dict]:
    conn = get_conn(readonly=True)
    rows = [dict(r) for r in conn.execute(
        "SELECT key_id, label, scope, key_prefix, is_active, created_at, last_used_at FROM api_keys ORDER BY created_at DESC"
    )]
    conn.close()
    return rows

def revoke_api_key(key_id: str) -> bool:
    conn = get_conn(readonly=False)
    cur = conn.execute("UPDATE api_keys SET is_active=0 WHERE key_id=?", (key_id,))
    conn.commit()
    changed = cur.rowcount > 0
    conn.close()
    return changed

def list_consents(pan: str | None = None) -> list[dict]:
    conn = get_conn(readonly=True)
    if pan:
        rows = [dict(r) for r in conn.execute("SELECT * FROM consent_logs WHERE pan=? ORDER BY created_at DESC LIMIT 10", (pan.upper(),))]
    else:
        rows = [dict(r) for r in conn.execute("SELECT * FROM consent_logs ORDER BY created_at DESC LIMIT 20")]
    conn.close()
    return rows

if __name__ == "__main__":
    init_db()
    print(f"Seeded {DB_PATH}")
    print(f"Starter X-API-Key: {STARTER_DEV_KEY}")
