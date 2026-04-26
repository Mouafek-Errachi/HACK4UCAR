# 🏛️ UCAR Strategic Intelligence Platform

> **Intelligence Artificielle au service du pilotage stratégique de l'Université de Carthage.**

Bienvenue sur la plateforme unifiée d'intelligence de l'UCAR. Ce projet est une solution "end-to-end" conçue pour automatiser l'ingestion de données universitaires et fournir des tableaux de bord analytiques avancés pour les décideurs.

---

## 📌 Vue d'ensemble des Modules (Tracks)

### 📂 [Track 1 - AI Data Ingestion Pipeline](./track1)
Moteur d'ingestion intelligent capable de transformer des documents bruts en données structurées.
- **Extraction Intelligente** : Utilisation d'OCR (Tesseract) et de LLM (Ollama/Mistral) pour comprendre la structure des documents.
- **Auto-Mapping** : Mapping automatique des colonnes vers le schéma de base de données universitaire.
- **Support Multi-format** : CSV, Excel, PDF, et Images.

### 📂 [Track 2 - KPI Operation Platform](./hack_4_ucar_CHA)
Tableau de bord opérationnel pour le suivi quotidien des performances.
- **Axes Métiers** : Académique, Finance, ESG/CSR, RH, Recherche, Infrastructure, Partenariats.
- **Moteur d'Insights IA** : Prédiction de tendances, détection d'anomalies et recommandations automatiques.
- **Flux Temps Réel** : Générateur de flux ESG (Énergie, CO2) pour une surveillance en direct.

### 📂 [Track 4 - UCAR Nexus (Chancellor Dashboard)](./track4)
Interface executive "Premium" pour la haute direction de l'université.
- **Strategic KPI Cards** : Vue consolidée des indicateurs critiques.
- **Faculty Profiling** : Comparaison et analyse détaillée par établissement (ENSTAB, FSB, EPT, etc.).
- **Assistant IA Conversationnel** : Interrogez vos données en langage naturel via un Chatbot intégré.

---

## 🏗️ Architecture Technique

Le système repose sur une architecture moderne et modulaire :

```mermaid
graph LR
    Documents --> T1[Track 1: Ingestion]
    T1 --> DB[(Base de Données)]
    DB --> AI[Moteur IA / Insights]
    DB --> T2[Track 2: Ops Dashboard]
    DB --> T4[Track 4: Chancellor App]
    AI --> T2
    AI --> T4
```

### Stack Technologique
- **Frontend** : React, Vite, Recharts, Vanilla CSS (Premium Design).
- **Backend** : FastAPI (Python 3.12+).
- **Base de Données** : PostgreSQL / Supabase.
- **Intelligence Artificielle** : Ollama (Mistral/Llama), Pandas, NumPy.

---

## 🚀 Démarrage Rapide

### Prérequis
- Docker & Docker Compose
- Python 3.12+
- Node.js 18+

### Installation via Docker (Recommandé)
```bash
# Lancer l'ensemble des services (API, Frontends, DB)
docker compose up --build -d
```

### Installation Manuelle
1. **Track 1** : `cd track1 && pip install -r requirements.txt && python setup_db.py`
2. **Track 2** : `cd hack_4_ucar_CHA && pip install -r requirements.txt`
3. **Track 4** : `cd track4 && npm install && npm run dev`

---

## 📊 Domaines de Données Couverts
- **Académique** : Taux de réussite, progression des étudiants, assiduité.
- **Finance** : Exécution budgétaire, allocation de ressources.
- **ESG & RSE** : Empreinte carbone, consommation énergétique, mobilité.
- **RH** : Gestion des effectifs, formations, turnover.
- **Recherche** : Publications, brevets, financements externes.

---
*Pour une documentation technique approfondie, veuillez consulter les rapports et fichiers de conception dans chaque sous-répertoire.*
