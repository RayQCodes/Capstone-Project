import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
from joblib import dump

FEATURES = [
    "total_duration_ms",
    "mousemove_count",
    "click_count",
    "keydown_count",
    "avg_mouse_speed",
    "max_mouse_speed",
    "mouse_path_entropy",
    "keystroke_intervals_mean",
    "keystroke_intervals_std",
    "focus_blur_count",
    "scroll_event_stats",
    "fraction_of_idle_time",
]

df = pd.read_csv("features_labeled.csv")
X = df[FEATURES].copy()
y = df["label"].astype(int)

Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)

clf = RandomForestClassifier(
    n_estimators=300,
    max_depth=None,
    min_samples_leaf=2,
    class_weight="balanced_subsample",
    random_state=42,
    n_jobs=-1
)
clf.fit(Xtr, ytr)
auc = roc_auc_score(yte, clf.predict_proba(Xte)[:,1])
print(f"ROC-AUC: {auc:.3f}")

dump({"model": clf, "features": FEATURES}, "model.joblib")
print("Saved model.joblib")
