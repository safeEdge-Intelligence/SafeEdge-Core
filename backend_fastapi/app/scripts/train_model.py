"""
Train Random Forest Model for SafeEdge AI

Author: Dev Bansal
"""

from pathlib import Path
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder


# =====================================================
# Paths
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

DATASET_PATH = BASE_DIR / "training_dataset.csv"

MODEL_DIR = BASE_DIR / "saved_models"

MODEL_DIR.mkdir(exist_ok=True)

MODEL_PATH = MODEL_DIR / "risk_model.pkl"

ENCODER_PATH = MODEL_DIR / "label_encoder.pkl"


# =====================================================
# Load Dataset
# =====================================================

print("Loading Dataset...")

df = pd.read_csv(DATASET_PATH)

print(df.shape)


# =====================================================
# Remove Leakage Columns
# =====================================================

DROP_COLUMNS = [

    "event_id",
    "zone_id",
    "permit_id",      # add this
    "detected_at",

    "a_score",
    "b_multiplier",
    "c_floor",

    "risk_score"
]

X = df.drop(columns=DROP_COLUMNS + ["decision"])

y = df["decision"]


# =====================================================
# Encode Labels
# =====================================================

encoder = LabelEncoder()

y = encoder.fit_transform(y)

joblib.dump(encoder, ENCODER_PATH)

print("\nClasses")

for i, cls in enumerate(encoder.classes_):
    print(i, "->", cls)


# =====================================================
# Train Test Split
# =====================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y,
)


# =====================================================
# Model
# =====================================================

model = RandomForestClassifier(
    n_estimators=500,
    max_depth=15,
    class_weight="balanced",
    random_state=42
)

print("\nTraining Model...")

model.fit(X_train, y_train)


# =====================================================
# Prediction
# =====================================================

pred = model.predict(X_test)


# =====================================================
# Metrics
# =====================================================

print("\nAccuracy")

print(accuracy_score(y_test, pred))

print("\nPrecision")

print(precision_score(
    y_test,
    pred,
    average="weighted"
))

print("\nRecall")

print(recall_score(
    y_test,
    pred,
    average="weighted"
))

print("\nF1 Score")

print(f1_score(
    y_test,
    pred,
    average="weighted"
))


print("\nClassification Report\n")

print(classification_report(
    y_test,
    pred,
    target_names=encoder.classes_
))


print("\nConfusion Matrix\n")

print(confusion_matrix(
    y_test,
    pred
))


# =====================================================
# Feature Importance
# =====================================================

importance = pd.DataFrame({

    "Feature": X.columns,

    "Importance": model.feature_importances_

})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

print("\nTop Features\n")

print(importance.head(15))


# =====================================================
# Save Model
# =====================================================

joblib.dump(model, MODEL_PATH)

print("\nModel Saved")

print(MODEL_PATH)

print("\nLabel Encoder Saved")

print(ENCODER_PATH)