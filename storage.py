from sqlalchemy import create_engine, text
import json, os

DB_URL = os.getenv("DB_URL", "sqlite:///./events.db")
engine = create_engine(DB_URL, future=True)

def init_db():
    with engine.begin() as con:
        con.execute(text("""
        CREATE TABLE IF NOT EXISTS raw_batches (
            batch_id TEXT PRIMARY KEY,
            ts_start INTEGER,
            ts_end   INTEGER,
            page     TEXT,
            ip       TEXT,
            ua       TEXT,
            viewport_w INTEGER,
            viewport_h INTEGER,
            events_json TEXT,
            created_at INTEGER
        )"""))

def store_raw_batch(batch: dict, ip: str):
    with engine.begin() as con:
        con.execute(
            text("""INSERT OR REPLACE INTO raw_batches
                (batch_id, ts_start, ts_end, page, ip, ua, viewport_w, viewport_h, events_json, created_at)
                VALUES (:batch_id, :ts_start, :ts_end, :page, :ip, :ua, :vw, :vh, :events_json, strftime('%s','now'))"""),
            {
                "batch_id": batch["batch_id"],
                "ts_start": batch["ts_start"],
                "ts_end": batch["ts_end"],
                "page": batch.get("page", ""),
                "ip": ip,
                "ua": batch.get("meta", {}).get("ua", ""),
                "vw": batch.get("meta", {}).get("viewport", {}).get("w", 0),
                "vh": batch.get("meta", {}).get("viewport", {}).get("h", 0),
                "events_json": json.dumps(batch["events"]),
            }
        )
