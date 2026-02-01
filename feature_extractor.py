import numpy as np
import math
from typing import Dict, Any, List

def _mouse_speeds(mouse: List[Dict[str, Any]]) -> List[float]:
    v = []
    for i in range(1, len(mouse)):
        dx = mouse[i]["x"] - mouse[i-1]["x"]
        dy = mouse[i]["y"] - mouse[i-1]["y"]
        dt_ms = (mouse[i]["t"] - mouse[i-1]["t"])
        if dt_ms > 0:
            v.append(math.hypot(dx, dy) / dt_ms)  # px per ms
    return v

def extract_features(batch: Dict[str, Any]) -> Dict[str, float]:
    ev = sorted(batch["events"], key=lambda e: e["t"])
    ts_start = batch["ts_start"]
    ts_end   = batch["ts_end"]
    duration = float(ts_end - ts_start)

    # Buckets
    mouse = [e for e in ev if e["type"] in ("m","mousemove")]
    clicks= [e for e in ev if e["type"] in ("c","click")]
    keys  = [e for e in ev if e["type"] in ("k","keydown")]
    scrl  = [e for e in ev if e["type"] in ("s","scroll")]
    focus = [e for e in ev if e["type"] in ("f","focus")]
    blur  = [e for e in ev if e["type"] in ("b","blur")]

    # Mouse speeds
    speeds = _mouse_speeds(mouse)
    avg_speed = float(np.mean(speeds)) if speeds else 0.0
    max_speed = float(np.max(speeds)) if speeds else 0.0

    # Mouse "entropy" via histogram of speeds
    if speeds:
        hist, _ = np.histogram(speeds, bins=10, density=True)
        p = hist[hist > 0]
        mouse_entropy = float(-np.sum(p * np.log2(p)))
    else:
        mouse_entropy = 0.0

    # Keystroke intervals
    key_ts = [e["t"] for e in keys]
    key_intervals = np.diff(key_ts) if len(key_ts) > 1 else np.array([])
    key_mean = float(np.mean(key_intervals)) if key_intervals.size else 0.0
    key_std  = float(np.std(key_intervals))  if key_intervals.size else 0.0

    # Idle fraction: gaps > 500ms
    idle = 0.0
    if ev:
        times = [e["t"] for e in ev]
        gaps = [times[i]-times[i-1] for i in range(1, len(times))]
        idle = float(sum(g for g in gaps if g > 500))
    idle_fraction = float(idle / duration) if duration > 0 else 0.0

    return {
        "total_duration_ms": duration,
        "mousemove_count": len(mouse),
        "click_count": len(clicks),
        "keydown_count": len(keys),
        "avg_mouse_speed": avg_speed,
        "max_mouse_speed": max_speed,
        "mouse_path_entropy": mouse_entropy,
        "keystroke_intervals_mean": key_mean,
        "keystroke_intervals_std":  key_std,
        "focus_blur_count": len(focus) + len(blur),
        "scroll_event_stats": len(scrl),
        "fraction_of_idle_time": idle_fraction,
    }
