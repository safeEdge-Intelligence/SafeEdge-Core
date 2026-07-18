from pathlib import Path

import joblib
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[3]

MODEL_PATH = BASE_DIR / "saved_models" / "risk_model.pkl"
ENCODER_PATH = BASE_DIR / "saved_models" / "label_encoder.pkl"


class MLEngine:

    def __init__(self):
        self.model = joblib.load(MODEL_PATH)
        self.encoder = joblib.load(ENCODER_PATH)

    def predict(self, df: pd.DataFrame):

        pred = self.model.predict(df)[0]

        label = self.encoder.inverse_transform([pred])[0]

        return label