import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.environ.get("APP_DB") or os.path.join(os.path.dirname(__file__), "data", "app.db")


def _get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed=True):
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
    CREATE TABLE IF NOT EXISTS campaigns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        objective TEXT,
        start_date TEXT,
        end_date TEXT,
        kpis TEXT,
        hypothesis TEXT,
        status TEXT DEFAULT 'draft',
        created_at TEXT,
        updated_at TEXT
    )
    """
    )
    conn.commit()

    # seed sample campaigns if table empty
    if seed:
        cur.execute("SELECT COUNT(1) as c FROM campaigns")
        row = cur.fetchone()
        if row and row[0] == 0:
            now = datetime.utcnow().isoformat()
            samples = [
                {
                    "name": "Q1 Brand Awareness Campaign",
                    "objective": "Increase brand awareness by 10%",
                    "start_date": "2025-01-01",
                    "end_date": "2025-03-31",
                    "kpis": ["Brand Awareness", "Engagement Rate"],
                    "hypothesis": "Personalized subject lines will increase open rates by 15%",
                    "status": "active",
                },
                {
                    "name": "Summer Promotion Test",
                    "objective": "Increase conversion rate by 5%",
                    "start_date": "2025-06-01",
                    "end_date": "2025-08-31",
                    "kpis": ["Conversion Rate", "ROAS"],
                    "hypothesis": "Discount offers will increase conversions",
                    "status": "completed",
                },
                {
                    "name": "Email Re-engagement",
                    "objective": "Reduce churn by 2%",
                    "start_date": "2025-09-01",
                    "end_date": "2025-10-15",
                    "kpis": ["Churn Rate", "Open Rate"],
                    "hypothesis": "Targeted win-back emails will bring back 8% of inactive users",
                    "status": "draft",
                },
            ]
            for s in samples:
                cur.execute(
                    "INSERT INTO campaigns (name, objective, start_date, end_date, kpis, hypothesis, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        s["name"],
                        s.get("objective"),
                        s.get("start_date"),
                        s.get("end_date"),
                        json.dumps(s.get("kpis", [])),
                        s.get("hypothesis"),
                        s.get("status", "draft"),
                        now,
                        now,
                    ),
                )
            conn.commit()
    return conn


def get_campaigns(limit=100):
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM campaigns ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    res = []
    for r in rows:
        rec = dict(r)
        try:
            rec["kpis"] = json.loads(rec.get("kpis") or "[]")
        except Exception:
            rec["kpis"] = []
        res.append(rec)
    return res


def get_campaign(cid):
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM campaigns WHERE id = ?", (cid,))
    r = cur.fetchone()
    if not r:
        return None
    rec = dict(r)
    try:
        rec["kpis"] = json.loads(rec.get("kpis") or "[]")
    except Exception:
        rec["kpis"] = []
    return rec


def create_campaign(data: dict):
    conn = _get_conn()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute(
        "INSERT INTO campaigns (name, objective, start_date, end_date, kpis, hypothesis, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (
            data.get("name"),
            data.get("objective"),
            data.get("start_date"),
            data.get("end_date"),
            json.dumps(data.get("kpis", [])),
            data.get("hypothesis"),
            data.get("status", "draft"),
            now,
            now,
        ),
    )
    conn.commit()
    return get_campaign(cur.lastrowid)


def update_campaign(cid, data: dict):
    conn = _get_conn()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    # build set clause
    fields = []
    vals = []
    for k in ("name", "objective", "start_date", "end_date", "kpis", "hypothesis", "status"):
        if k in data:
            if k == "kpis":
                vals.append(json.dumps(data.get(k) or []))
            else:
                vals.append(data.get(k))
            fields.append(f"{k} = ?")
    if not fields:
        return get_campaign(cid)
    fields.append("updated_at = ?")
    vals.append(now)
    vals.append(cid)
    sql = f"UPDATE campaigns SET {', '.join(fields)} WHERE id = ?"
    cur.execute(sql, tuple(vals))
    conn.commit()
    return get_campaign(cid)


def delete_campaign(cid):
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM campaigns WHERE id = ?", (cid,))
    conn.commit()
    return cur.rowcount > 0
