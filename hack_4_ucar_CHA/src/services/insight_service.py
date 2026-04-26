from __future__ import annotations

from statistics import mean, pstdev
from dataclasses import dataclass
from typing import Any
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge, ElasticNet
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.svm import SVR


@dataclass(frozen=True)
class Recommendation:
    axis: str
    title: str
    details: str
    priority: str


def _predict_next(trend: list[dict[str, Any]]) -> dict[str, Any] | None:
    if len(trend) < 3:
        return None

    values = [float(p["value"]) for p in trend]
    x_values = list(range(len(values)))
    x_mean = mean(x_values)
    y_mean = mean(values)
    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, values))
    denominator = sum((x - x_mean) ** 2 for x in x_values)
    if denominator == 0:
        return None
    slope = numerator / denominator
    intercept = y_mean - slope * x_mean
    next_value = float(round(slope * len(values) + intercept, 2))
    return {
        "next_period_estimate": next_value,
        "slope": float(round(slope, 4)),
    }


def _detect_anomalies(axis: str, series: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if len(series) < 3:
        return []

    # Get all metric keys (ignore 'period')
    metric_keys = [k for k in series[0].keys() if k != "period"]
    anomalies: list[dict[str, Any]] = []

    for metric_key in metric_keys:
        values = []
        periods = []
        for p in series:
            if metric_key in p and p[metric_key] is not None:
                try:
                    values.append(float(p[metric_key]))
                    periods.append(p["period"])
                except (ValueError, TypeError):
                    pass
        
        if len(values) < 3:
            continue

        # 1. Générer mock data pour l'entraînement
        mean_val = float(np.mean(values))
        std_val = float(np.std(values))
        if std_val == 0:
            std_val = abs(mean_val * 0.1) if mean_val != 0 else 1.0

        np.random.seed(sum(ord(c) for c in axis) + sum(ord(c) for c in metric_key))
        X_train_mock = np.arange(-100, 0).reshape(-1, 1)
        
        # Simuler une tendance passée avec du bruit
        slope = (values[-1] - values[0]) / max(1, len(values) - 1)
        y_train_mock = mean_val + (X_train_mock.flatten() * slope * 0.5) + np.random.normal(0, std_val, 100)

        # 2. Choisir et générer le modèle selon la section
        if axis == "academic":
            model = DecisionTreeRegressor(max_depth=3, random_state=42)
        elif axis == "finance":
            model = Ridge(alpha=1.0)
        elif axis == "esg":
            model = RandomForestRegressor(n_estimators=10, random_state=42)
        elif axis == "hr":
            model = GradientBoostingRegressor(n_estimators=10, random_state=42)
        elif axis == "research":
            model = SVR(kernel='linear')
        elif axis == "infrastructure":
            model = ElasticNet(alpha=0.1)
        elif axis == "employment":
            model = KNeighborsRegressor(n_neighbors=5)
        elif axis == "iso":
            model = DecisionTreeRegressor(max_depth=4, random_state=42)
        else:
            model = LinearRegression()

        model.fit(X_train_mock, y_train_mock)

        # 3. Faire une prédiction sur les données actuelles
        X_current = np.arange(0, len(values)).reshape(-1, 1)
        y_pred = model.predict(X_current)

        # Calculer le seuil d'anomalie basé sur les résidus de l'entraînement
        train_pred = model.predict(X_train_mock)
        residuals = np.abs(y_train_mock - train_pred)
        threshold = np.mean(residuals) + 2.5 * np.std(residuals)

        # 4. Déterminer s'il y a anomalie ou non
        for period, value, pred in zip(periods, values, y_pred):
            diff = abs(value - pred)
            if diff > threshold:
                anomalies.append(
                    {
                        "axis": axis,
                        "metric": metric_key,
                        "period": period,
                        "value": float(round(value, 2)),
                        "predicted": float(round(pred, 2)),
                        "baseline": float(round(mean_val, 2)),
                        "severity": "high" if diff > threshold * 1.5 else "medium",
                    }
                )
    return anomalies


def _rule_recommendations(
    kpis: dict[str, dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    anomalies: list[dict[str, Any]],
) -> list[Recommendation]:
    recs: list[Recommendation] = []
    finance = kpis.get("finance", {})
    academic = kpis.get("academic", {})
    esg = kpis.get("esg", {})

    execution_rate = float(finance.get("execution_rate", 100))
    if execution_rate < 75:
        recs.append(
            Recommendation(
                axis="finance",
                title="Réviser l’exécution budgétaire",
                details="Le taux d’exécution est faible. Revoir les engagements et prioriser les dépenses critiques.",
                priority="high",
            )
        )

    dropout_rate = float(academic.get("dropout_rate", 0))
    if dropout_rate > 12:
        recs.append(
            Recommendation(
                axis="academic",
                title="Plan anti-abandon",
                details="Le taux de dropout est élevé. Déployer mentorat ciblé et suivi d’assiduité hebdomadaire.",
                priority="high",
            )
        )

    co2 = float(esg.get("total_co2_kg", 0))
    if co2 > 0 and _has_negative_slope(predictions.get("esg")) is False:
        recs.append(
            Recommendation(
                axis="esg",
                title="Accélérer la transition énergétique",
                details="Le signal ESG reste stable/haussier. Planifier un mix énergétique plus durable et réduire les pics.",
                priority="medium",
            )
        )
    
    iso = kpis.get("iso", {})
    non_conformities = int(iso.get("non_conformities", 0))
    if non_conformities > 4:
        recs.append(
            Recommendation(
                axis="iso",
                title="Plan de remédiation ISO urgent",
                details=f"{non_conformities} non-conformités détectées. Corrigez les écarts avant l'audit de certification.",
                priority="high",
            )
        )

    if anomalies:
        recs.append(
            Recommendation(
                axis=anomalies[0]["axis"],
                title="Traiter les anomalies détectées",
                details="Des valeurs hors tendance sont détectées. Déclencher une revue métier et un audit des données.",
                priority="high",
            )
        )

    return recs


def _has_negative_slope(prediction: dict[str, Any] | None) -> bool:
    if not prediction:
        return False
    return float(prediction.get("slope", 0)) < 0


def generate_insights(payload: dict[str, Any]) -> dict[str, Any]:
    trends = payload["trends"]
    axis_details = payload.get("axis_details", {})
    predictions: dict[str, Any] = {}
    anomalies: list[dict[str, Any]] = []

    for axis, trend in trends.items():
        pred = _predict_next(trend)
        if pred:
            predictions[axis] = pred
        
        series = axis_details.get(axis, {}).get("series", [])
        if series:
            anomalies.extend(_detect_anomalies(axis, series))

    recommendations = _rule_recommendations(payload["kpis"], predictions, anomalies)
    return {
        "predictions": predictions,
        "anomalies": anomalies,
        "recommendations": [r.__dict__ for r in recommendations],
    }

