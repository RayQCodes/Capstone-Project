import os, time, jwt
from dotenv import load_dotenv
load_dotenv()

SECRET = os.getenv("SECRET", "dev-secret-change-me")
ISSUER = os.getenv("JWT_ISSUER", "ai-captcha")
TTL_SECONDS = int(os.getenv("JWT_TTL_SECONDS", "90"))

def issue_token(session_id: str) -> str:
    now = int(time.time())
    payload = {"iss": ISSUER, "iat": now, "exp": now + TTL_SECONDS, "sid": session_id, "v": 1}
    return jwt.encode(payload, SECRET, algorithm="HS256")

def verify_token(token: str) -> dict:
    return jwt.decode(token, SECRET, algorithms=["HS256"], issuer=ISSUER)
