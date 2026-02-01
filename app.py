import uuid
from typing import Any, Dict

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from tokens import issue_token, verify_token
from rate_limiter import ingest_bucket, token_bucket
from storage import init_db, store_raw_batch
from feature_extractor import extract_features
from model_store import load_model, ensure_vector, is_ready
from decision import decide

# ---------- FastAPI ----------
app = FastAPI(title="AI Invisible CAPTCHA")

# CORS: whitelist your Firebase site and any custom domain
ALLOWED_ORIGINS = [
    "https://onix-f9f09.web.app",  # Firebase Hosting
    # "https://<your-custom-domain>"  # add if any
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Schemas ----------
class TokenResp(BaseModel):
    token: str
    session_id: str
    exp_seconds: int

class IngestReq(BaseModel):
    token: str
    payload: Dict[str, Any]

class ScoreResp(BaseModel):
    score: float | None
    decision: str
    friction_level: float | None = None
    flags: Dict[str, bool] | None = None
    reason: str | None = None

# ---------- Startup ----------
@app.on_event("startup")
def startup():
    init_db()
    try:
        load_model()  # optional: ignore if not available yet
    except Exception:
        pass

# ---------- Helpers ----------
def client_ip(req: Request) -> str:
    fwd = req.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else req.client.host

def is_spoofed_ua(ua: str) -> bool:
    if not ua or ua.strip() == "":
        return True
    bads = ["python-requests", "curl", "wget", "libwww", "headlesschrome"]
    ua_l = ua.lower()
    return any(b in ua_l for b in bads)

def replay_cache_seen(batch_id: str) -> bool:
    # With SQLite PK on batch_id, we just rely on DB conflict (handled in store_raw_batch)
    # Here we return False; the DB insert will reject duplicates.
    return False

def ip_on_blocklist(ip: str) -> bool:
    # Stub: integrate with reputation service or list
    return False

# ---------- Routes ----------
@app.get("/token", response_model=TokenResp)
def get_token(req: Request):
    ip = client_ip(req)
    if not token_bucket.allow(f"token:{ip}"):
        raise HTTPException(429, "too many token requests")
    session_id = str(uuid.uuid4())
    t = issue_token(session_id)
    return TokenResp(token=t, session_id=session_id, exp_seconds=90)

@app.post("/ingest", response_model=ScoreResp)
def ingest(body: IngestReq, req: Request):
    ip = client_ip(req)
    if not ingest_bucket.allow(f"ingest:{ip}"):
        raise HTTPException(429, "rate limited")

    try:
        claims = verify_token(body.token)
    except Exception:
        raise HTTPException(401, "invalid token")

    payload = body.payload
    if "batch_id" not in payload or "events" not in payload:
        raise HTTPException(400, "bad payload")

    # Store raw (DB PK on batch_id prevents duplicate replays)
    store_raw_batch(payload, ip)

    # Extract features
    features = extract_features(payload)

    # Build env signals for rules
    env = {
        "navigator_webdriver": req.headers.get("Sec-CH-UA-Model","").lower().find("headless") >= 0,
        "user_agent_missing_or_spoofed": is_spoofed_ua(req.headers.get("User-Agent","")),
        "ip_blocklisted": ip_on_blocklist(ip),
        "replay_detected": replay_cache_seen(payload["batch_id"]),
        "negative_timestamps": (payload["ts_end"] - payload["ts_start"]) < 0,
    }

    # Score if model is available
    if is_ready():
        from model_store import _model
        X = ensure_vector(features)
        prob_human = float(_model.predict_proba(X)[0][1])
    else:
        prob_human = None

    decision, flags, reason = decide(prob_human, features, env)
    friction = 0.5 if decision == "captcha" else (1.0 if decision == "block" else 0.0)

    return ScoreResp(score=prob_human, decision=decision, friction_level=friction, flags=flags, reason=reason)

@app.post("/score", response_model=ScoreResp)
def score(body: Dict[str, Any]):
    from model_store import _model
    if not is_ready():
        raise HTTPException(503, "model not loaded")
    feats = body.get("features", {})
    X = ensure_vector(feats)
    prob_human = float(_model.predict_proba(X)[0][1])
    decision, flags, reason = decide(prob_human, feats, env={})
    friction = 0.5 if decision == "captcha" else (1.0 if decision == "block" else 0.0)
    return ScoreResp(score=prob_human, decision=decision, friction_level=friction, flags=flags, reason=reason)
