"""
EdgeFootball AI
Module 06 — Machine Learning engine (optional).

Trains gradient-boosted trees on engineered match features to predict
1X2 outcomes. Requires the optional ML dependencies:

    pip install -r backend/requirements-ml.txt

Without them the module reports unavailable and the platform falls back
to the statistical engines (Poisson / Dixon-Coles / Elo).
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import pandas as pd

from .types import Prediction, build_market_probs

try:  # pragma: no cover - exercised only when ML deps are installed
    import numpy as np
    import xgboost as xgb
    from sklearn.model_selection import train_test_split

    ML_AVAILABLE = True
    ML_IMPORT_ERROR: Optional[str] = None
except Exception as exc:  # pragma: no cover
    np = None  # type: ignore
    xgb = None  # type: ignore
    train_test_split = None  # type: ignore
    ML_AVAILABLE = False
    ML_IMPORT_ERROR = str(exc)


LABELS = {"H": 0, "D": 1, "A": 2}
LABEL_NAMES = {0: "home", 1: "draw", 2: "away"}


def ml_available() -> bool:
    """True when xgboost + scikit-learn are importable."""
    return ML_AVAILABLE


def availability_message() -> str:
    if ML_AVAILABLE:
        return "Machine learning engine available."
    return (
        "Machine learning engine unavailable. "
        "Install with: pip install -r backend/requirements-ml.txt "
        f"(import error: {ML_IMPORT_ERROR})"
    )


def build_features(matches: pd.DataFrame) -> pd.DataFrame:
    """
    Engineer model features from a historical match frame.

    Expected columns: home, away, home_goals, away_goals, date (optional),
    plus optional elo_home / elo_away columns computed upstream.
    """
    required = {"home", "away", "home_goals", "away_goals"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for feature engineering: {sorted(missing)}")

    df = matches.copy().reset_index(drop=True)
    if "date" in df.columns:
        df = df.sort_values("date").reset_index(drop=True)

    df["goal_diff"] = df["home_goals"] - df["away_goals"]
    df["total_goals"] = df["home_goals"] + df["away_goals"]

    # Rolling form: points from the last 5 matches per team (home/away combined)
    df = _add_form_features(df)

    # Rest days between a team's consecutive matches
    if "date" in df.columns and pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["rest_home"] = _rest_days(df, side="home")
        df["rest_away"] = _rest_days(df, side="away")

    return df


def _add_form_features(df: pd.DataFrame) -> pd.DataFrame:
    """Append last-5 form points for home and away sides."""
    records: Dict[str, List[Tuple[pd.Timestamp, int]]] = {}

    form_home: List[float] = []
    form_away: List[float] = []

    date_col = df["date"] if "date" in df.columns else None

    for idx, row in df.iterrows():
        h, a = row["home"], row["away"]
        hg, ag = int(row["home_goals"]), int(row["away_goals"])
        stamp = row[date_col] if date_col is not None else idx

        form_home.append(_form_points(records.get(h, [])))
        form_away.append(_form_points(records.get(a, [])))

        records.setdefault(h, []).append((stamp, 3 if hg > ag else 1 if hg == ag else 0))
        records.setdefault(a, []).append((stamp, 3 if ag > hg else 1 if ag == hg else 0))

    df = df.copy()
    df["form_home"] = form_home
    df["form_away"] = form_away
    return df


def _form_points(history: List[Tuple[object, int]], window: int = 5) -> float:
    if not history:
        return 0.0
    recent = history[-window:]
    return sum(p for _, p in recent) / len(recent)


def _rest_days(df: pd.DataFrame, side: str) -> pd.Series:
    last: Dict[str, object] = {}
    rest: List[float] = []
    for _, row in df.iterrows():
        team = row[side]
        stamp = row["date"]
        prev = last.get(team)
        if prev is None:
            rest.append(7.0)
        else:
            delta = (stamp - prev).days
            rest.append(float(min(max(delta, 0), 30)))
        last[team] = stamp
    return pd.Series(rest, index=df.index)


class XGBoostModel:
    """Three-class XGBoost classifier behind the platform's Prediction type."""

    name = "xgboost"

    def __init__(self, model=None):
        if not ML_AVAILABLE and model is None:
            raise RuntimeError(availability_message())
        self.model = model
        self.feature_columns: List[str] = []
        self.classes_: List[str] = ["home", "draw", "away"]

    # ------------------------------------------------------------------ #

    @staticmethod
    def _label(row: pd.Series) -> str:
        if row["home_goals"] > row["away_goals"]:
            return "home"
        if row["home_goals"] < row["away_goals"]:
            return "away"
        return "draw"

    def fit(self, matches: pd.DataFrame, test_size: float = 0.2, seed: int = 42) -> Dict[str, float]:
        if not ML_AVAILABLE:
            raise RuntimeError(availability_message())

        df = build_features(matches)
        df["label"] = df.apply(self._label, axis=1)

        exclude = {"home", "away", "home_goals", "away_goals", "label", "date", "ftr"}
        self.feature_columns = [c for c in df.columns if c not in exclude and pd.api.types.is_numeric_dtype(df[c])]
        if not self.feature_columns:
            raise ValueError("No numeric features available for training.")

        X = df[self.feature_columns].to_numpy()
        y = df["label"].to_numpy()

        X_train, X_valid, y_train, y_valid = train_test_split(
            X, y, test_size=test_size, random_state=seed, stratify=y
        )

        counts = pd.Series(y_train).value_counts()
        self.model = xgb.XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=seed,
            n_jobs=-1,
        )
        self.model.fit(
            X_train,
            y_train,
            eval_set=[(X_valid, y_valid)],
            verbose=False,
        )

        valid_pred = self.model.predict(X_valid)
        accuracy = float((valid_pred == y_valid).mean())
        return {
            "validation_accuracy": round(accuracy, 4),
            "train_rows": int(len(X_train)),
            "valid_rows": int(len(X_valid)),
            "features": len(self.feature_columns),
        }

    def feature_importance(self) -> List[Dict[str, float]]:
        if self.model is None:
            raise RuntimeError("Model has not been trained.")
        scores = self.model.feature_importances_
        pairs = sorted(
            ({"feature": f, "importance": float(s)} for f, s in zip(self.feature_columns, scores)),
            key=lambda r: r["importance"],
            reverse=True,
        )
        return pairs

    def predict(self, home: str, away: str, context: Optional[Dict[str, float]] = None) -> Prediction:
        """
        Predict a fixture. `context` supplies numeric features for this match
        (elo diff, form, rest days …); without it the model falls back to
        neutral feature values.
        """
        if self.model is None:
            raise RuntimeError("Model has not been trained.")

        context = context or {}
        vector = [float(context.get(col, 0.0)) for col in self.feature_columns]
        import numpy as np

        probs = self.model.predict(np.asarray([vector]))[0]
        classes = list(getattr(self.model, "classes_", ["home", "draw", "away"]))

        prob_map = {str(c): float(p) for c, p in zip(classes, probs)}
        p_home = prob_map.get("home", 0.0)
        p_draw = prob_map.get("draw", 0.0)
        p_away = prob_map.get("away", 0.0)
        total = p_home + p_draw + p_away
        if total > 0:
            p_home, p_draw, p_away = p_home / total, p_draw / total, p_away / total

        # Bridge to lambdas for the shared market set (neutral totals)
        total_goals = 2.65
        win_share = p_home + 0.5 * p_draw
        win_share = min(max(win_share, 0.05), 0.95)
        home_lambda = total_goals * win_share
        away_lambda = total_goals - home_lambda

        matrix_probs = _poisson_like_market_probs(home_lambda, away_lambda)
        return Prediction(
            home=home,
            away=away,
            home_lambda=home_lambda,
            away_lambda=away_lambda,
            prob_home=p_home,
            prob_draw=p_draw,
            prob_away=p_away,
            market_probs=matrix_probs,
            model=self.name,
            meta={"features": len(self.feature_columns)},
        )


def _poisson_like_market_probs(home_lambda: float, away_lambda: float) -> Dict[str, float]:
    from .poisson import score_matrix, over_under_probability, btts_probability, clean_sheet_probability
    from ..analytics import probabilities as prob_engine

    matrix = score_matrix(home_lambda, away_lambda)
    return {
        "over_2.5": over_under_probability(matrix, 2.5),
        "btts": btts_probability(matrix),
        "home_clean_sheet": clean_sheet_probability(matrix, "home"),
        "away_clean_sheet": clean_sheet_probability(matrix, "away"),
        "double_chance_1X": prob_engine.double_chance(matrix, "1X"),
        "double_chance_X2": prob_engine.double_chance(matrix, "X2"),
        "double_chance_12": prob_engine.double_chance(matrix, "12"),
    }
