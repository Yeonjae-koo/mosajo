#델 레지스트리(모델/피처 관리자) 파일
import os, pickle
from pathlib import Path

def _project_root() -> Path:
    # backend/app/ml/registry.py -> ... -> mosajo/
    return Path(__file__).resolve().parents[3]

def _resolve(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else (_project_root() / p)

class ModelRegistry:
    def __init__(self):
        self.models = {}        # {"xgboost": obj, "gboost": obj}
        self.feature_cols = {}  # {"xgboost": [...], "gboost": [...]}

    def _safe_load_pickle(self, path: Path):
        with open(path, "rb") as f:
            return pickle.load(f)

    def load(self):
        xgb_path = _resolve(os.getenv("XGB_PATH", "ai-2/xgboost-per_prediction_model.pkl"))
        gb_path  = _resolve(os.getenv("GB_PATH",  "ai-2/gradientboosting-per_prediction_model.pkl"))
        xgb_feat = _resolve(os.getenv("XGB_FEATURES_PATH", "ai-2/xgboost-feature_cols.pkl"))
        gb_feat  = _resolve(os.getenv("GB_FEATURES_PATH",  "ai-2/gradientboosting-feature_cols.pkl"))

        if xgb_path.exists():
            self.models["xgboost"] = self._safe_load_pickle(xgb_path)
        if gb_path.exists():
            self.models["gboost"]  = self._safe_load_pickle(gb_path)

        if xgb_feat.exists():
            self.feature_cols["xgboost"] = self._safe_load_pickle(xgb_feat)
        if gb_feat.exists():
            self.feature_cols["gboost"]  = self._safe_load_pickle(gb_feat)

    def get(self, key: str):
        return self.models.get(key)

    def features(self, key: str):
        return self.feature_cols.get(key)

registry = ModelRegistry()
