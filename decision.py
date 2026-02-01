import os

THRESHOLD_ALLOW = float(os.getenv("THRESHOLD_ALLOW", "0.85"))
THRESHOLD_GRAY  = float(os.getenv("THRESHOLD_GRAY",  "0.55"))
THRESHOLD_BLOCK = float(os.getenv("THRESHOLD_BLOCK", "0.35"))

FORM_FILL_FAST_MS     = int(os.getenv("FORM_FILL_FAST_MS", "500"))
KEY_INT_STD_LOW_MS    = int(os.getenv("KEY_INT_STD_LOW_MS", "10"))
MOUSE_SPEED_MAX_PX_S  = int(os.getenv("MOUSE_SPEED_MAX_PX_S", "3000"))
MOUSE_ENTROPY_LOW     = float(os.getenv("MOUSE_ENTROPY_LOW", "0.02"))

def rule_flags(features: dict, env: dict) -> dict:
    tdur = features.get("total_duration_ms", 0)
    neg_ts = bool(env.get("negative_timestamps", False)) or (tdur < 0)

    return {
        "webdriver": bool(env.get("navigator_webdriver", False)),
        "bad_ua": bool(env.get("user_agent_missing_or_spoofed", False)),
        "ip_blocklisted": bool(env.get("ip_blocklisted", False)),
        "replay_detected": bool(env.get("replay_detected", False)),
        "negative_timestamps": neg_ts,

        "fast_form_fill": features.get("form_fill_time_ms", 1e12) < FORM_FILL_FAST_MS,
        "mouse_entropy_low": features.get("mouse_path_entropy", 1.0) < MOUSE_ENTROPY_LOW,
        "key_variation_low": features.get("keystroke_intervals_std", 1e12) < KEY_INT_STD_LOW_MS,
        "mouse_speed_unreal": features.get("max_mouse_speed", 0) > MOUSE_SPEED_MAX_PX_S,
    }

def decide(ml_score: float | None, features: dict, env: dict):
    flags = rule_flags(features, env)

    strong = ["webdriver", "replay_detected", "bad_ua", "ip_blocklisted", "negative_timestamps"]
    if any(flags[f] for f in strong):
        return "block", flags, "strong_flag"

    medium = ["fast_form_fill", "mouse_entropy_low", "key_variation_low", "mouse_speed_unreal"]
    medium_hits = sum(1 for f in medium if flags[f])

    if ml_score is not None:
        if ml_score < THRESHOLD_BLOCK:
            return "block", flags, "low_ml"
        if ml_score < THRESHOLD_GRAY and medium_hits >= 1:
            return "captcha", flags, "ml_gray_plus_flag"
        if ml_score >= THRESHOLD_ALLOW and medium_hits == 0:
            return "allow", flags, "high_ml"
        return "captcha", flags, "ml_uncertain"

    return "captcha", flags, "no_ml"
