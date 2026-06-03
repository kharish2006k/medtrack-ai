"""
Behavior Prediction Model (scikit-learn)
─────────────────────────────────────────
Predicts the probability a user will MISS their next scheduled dose.

Input features:
  - hour_of_day (0-23)
  - day_of_week (0=Mon, 6=Sun)
  - adherence_rate (0.0 - 1.0)

Output:
  - probability of missing the next dose (float 0-1)
  - risk_flag: True if probability > 0.50

The model is pre-trained on synthetic data for demonstration.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression

# ── Generate synthetic training data ──────────────────────
np.random.seed(42)
N = 500

hours = np.random.randint(0, 24, N)
days = np.random.randint(0, 7, N)
adherence = np.random.uniform(0.0, 1.0, N)

# Simulate: higher miss probability when adherence is low, late night, or weekends
miss_prob = (
    0.3 * (1 - adherence)
    + 0.2 * ((hours > 22) | (hours < 6)).astype(float)
    + 0.15 * (days >= 5).astype(float)
    + np.random.uniform(0, 0.35, N)
)
labels = (miss_prob > 0.5).astype(int)

X_train = np.column_stack([hours, days, adherence])

# ── Train model ───────────────────────────────────────────
model = LogisticRegression(max_iter=1000)
model.fit(X_train, labels)


def predict_miss_probability(hour: int, day_of_week: int, adherence_rate: float) -> dict:
    """
    Returns prediction dict:
      { "miss_probability": float, "risk_flag": bool }
    """
    X = np.array([[hour, day_of_week, adherence_rate]])
    prob = model.predict_proba(X)[0]

    # prob[1] is the probability of class 1 (miss)
    miss_p = float(round(prob[1], 3))
    return {
        "miss_probability": miss_p,
        "risk_flag": miss_p > 0.50,
        "suggested_action": "⚠️ High risk of missing dose — consider an earlier reminder!"
        if miss_p > 0.50
        else "✅ On track — keep it up!",
    }
