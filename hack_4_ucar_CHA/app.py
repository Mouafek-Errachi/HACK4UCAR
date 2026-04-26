from __future__ import annotations

import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="UCAR Intelligence", layout="wide", page_icon="🎓")

# Navigation
page = st.sidebar.radio("Navigation", ["📊 Tableau de Bord", "🤖 Assistant IA (Chat)"])

if page == "🤖 Assistant IA (Chat)":
    st.title("UCAR AI — Assistant Intelligent")
    st.markdown("""
        <style>
        iframe {
            border-radius: 15px;
            border: 1px solid #333;
        }
        </style>
    """, unsafe_allow_html=True)
    # The chatbot is running in Docker at http://chatbot:8501
    # But for the user browser, we proxy it through Nginx at /chatbot/
    # If they are running locally without Docker, this might fail, so we'll try to handle both.
    chatbot_url = "/chatbot/" if os.getenv("IS_DOCKER") else "http://localhost:8501"
    st.components.v1.iframe(chatbot_url, height=800, scrolling=True)
    st.stop()

st.title("HACK4UCAR — KPI Temps Réel")

role = st.sidebar.radio("Rôle", ["Université", "Faculté"], index=0)
scope = "university" if role == "Université" else "faculty"

faculty_id = None
if scope == "faculty":
    faculty_resp = requests.get(f"{API_URL}/faculties", timeout=20)
    faculty_resp.raise_for_status()
    faculties = faculty_resp.json().get("items", [])
    faculty_map: dict[str, str] = {}
    for idx, faculty in enumerate(faculties, start=1):
        raw_id = faculty.get("faculty_id")
        if not raw_id:
            continue
        raw_name = faculty.get("faculty_name")
        base_name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else f"Faculté {idx}"
        label = base_name if base_name not in faculty_map else f"{base_name} ({raw_id[:8]})"
        faculty_map[label] = raw_id

    if not faculty_map:
        st.error("Aucune faculté disponible. Veuillez d'abord charger les données.")
        st.stop()

    selected = st.sidebar.selectbox("Faculté", list(faculty_map.keys()))
    faculty_id = faculty_map.get(selected)
    if not faculty_id:
        st.error("Faculté sélectionnée invalide. Veuillez réessayer.")
        st.stop()

params = {"scope": scope}
if faculty_id:
    params["faculty_id"] = faculty_id

data = requests.get(f"{API_URL}/insights", params=params, timeout=30).json()
st.caption(f"Dernière génération: {data['generated_at']}")

tab1, tab2, tab3 = st.tabs(["KPIs", "Tendances", "Alertes & Recommandations"])

with tab1:
    kpis = data.get("kpis", {})
    for axis, metrics in kpis.items():
        st.subheader(axis.capitalize())
        if not metrics:
            st.info("Aucune donnée")
            continue
        cols = st.columns(min(4, len(metrics)))
        for i, (key, value) in enumerate(metrics.items()):
            cols[i % len(cols)].metric(key.replace("_", " ").title(), value)

with tab2:
    for axis, points in data.get("trends", {}).items():
        if not points:
            continue
        df = pd.DataFrame(points)
        if not {"period", "value"}.issubset(df.columns):
            continue
        fig = px.line(df, x="period", y="value", markers=True, title=f"Tendance — {axis}")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Anomalies")
    anomalies = data.get("anomalies", [])
    if anomalies:
        st.dataframe(pd.DataFrame(anomalies), use_container_width=True)
    else:
        st.success("Aucune anomalie critique détectée.")

    st.subheader("Recommandations IA")
    recommendations = data.get("recommendations", [])
    if recommendations:
        for rec in recommendations:
            st.write(
                f"**[{rec['priority'].upper()}] {rec['axis']} — {rec['title']}**\n\n{rec['details']}"
            )
    else:
        st.info("Aucune recommandation pour le moment.")

