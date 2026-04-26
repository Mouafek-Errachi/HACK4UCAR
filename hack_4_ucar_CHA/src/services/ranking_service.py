import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from typing import Any
import os
import re

_model = None

def _clean_rank(val):
    if pd.isna(val):
        return 500.0
    if isinstance(val, str):
        match = re.findall(r'\d+', val)
        if match:
            return sum(int(x) for x in match) / len(match)
    return float(val)

def _get_ranking_model():
    global _model
    if _model is not None:
        return _model
    
    csv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "shanghaiData.csv")
    df = pd.read_csv(csv_path)
    
    # Fill missing feature values with 0
    features = ['alumni', 'award', 'hici', 'ns', 'pub', 'pcp']
    df[features] = df[features].fillna(0)
    
    df['clean_rank'] = df['world_rank'].apply(_clean_rank)
    
    X = df[features]
    y = df['clean_rank']
    
    _model = RandomForestRegressor(n_estimators=50, random_state=42)
    _model.fit(X, y)
    return _model

def calculate_university_rank(payload: dict[str, Any]) -> dict[str, Any]:
    research = payload.get("kpis", {}).get("research", {})
    academic = payload.get("kpis", {}).get("academic", {})
    employment = payload.get("kpis", {}).get("employment", {})
    
    # Proxy mapping based on Shanghai metrics
    # Alumni winning Nobel Prizes and Fields Medals
    alumni = float(employment.get("startup_created", 0)) * 2
    # Staff winning Nobel Prizes and Fields Medals
    award = float(research.get("patents_filed", 0)) * 5
    # Highly cited researchers
    hici = float(research.get("intl_pub_count", 0)) / 2
    # Papers published in Nature and Science
    ns = float(research.get("intl_pub_count", 0)) / 4
    # Papers indexed in Science Citation Index-Expanded and Social Science Citation Index
    pub = float(research.get("publication_count", 0)) / 10
    # Per capita academic performance of an institution
    pcp = float(academic.get("success_rate", 0)) / 2
    
    features = np.array([[alumni, award, hici, ns, pub, pcp]])
    
    model = _get_ranking_model()
    predicted_rank = int(model.predict(features)[0])
    
    # Generate explainability
    from src.services.agent_service import _groq_generate_text
    prompt = f"""Tu es un expert en classement académique (Shanghai Ranking).
Nous avons évalué notre université avec un modèle Machine Learning entraîné sur le dataset de Shanghai.
Les métriques estimées sont : Alumni={alumni}, Award={award}, HiCi={hici}, NS={ns}, PUB={pub}, PCP={pcp}.
Le modèle ML a prédit que notre université serait classée au rang mondial : {predicted_rank}.
Rédige une interprétation concise (3 phrases max) expliquant ce rang (les forces et faiblesses qui ont influencé le modèle ML) et donne une recommandation pour l'améliorer."""

    explanation = _groq_generate_text(prompt, os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"), temperature=0.3)
    
    return {
        "predicted_rank": predicted_rank,
        "explanation": explanation,
        "metrics_used": {
            "alumni": alumni,
            "award": award,
            "hici": hici,
            "ns": ns,
            "pub": pub,
            "pcp": pcp
        }
    }
