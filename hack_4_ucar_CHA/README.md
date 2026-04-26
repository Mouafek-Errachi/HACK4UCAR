# HACK4UCAR — Plateforme KPI Université (temps réel)

Solution livrée: **backend API FastAPI + frontend React (tabs par axe KPI) + moteur d’insights IA (prédiction de tendance, anomalies, recommandations)**, branchée sur `schema.sql` PostgreSQL.

## 1) Architecture logicielle et matérielle

```mermaid
flowchart LR
    U[Utilisateurs<br/>Pilotage Université] --> FE[Frontend React<br/>Dashboards temps réel par axe]
    FE --> API[Backend FastAPI<br/>/insights /health]
    API --> AIS[AI Insights Engine<br/>Predictions + Anomalies + Recommendations]
    API --> DB[(PostgreSQL<br/>schema.sql)]
    AIS --> API
    DB --> API

    subgraph Infra
      FE
      API
      DB
    end
```

**Composants open-source utilisés**
1. **PostgreSQL**: stockage et calcul KPI.
2. **FastAPI + Uvicorn**: API scalable (stateless).
3. **React + Recharts**: visualisation métier interactive et personnalisable.
4. **Pandas + NumPy**: prédictions linéaires et détection d’anomalies.
5. **Docker Compose**: déploiement local/serveur reproductible.

## 2) Plan de déploiement

1. Initialiser la base via `schema.sql` (automatique via docker compose).
2. Lancer `postgres`, `api`, `frontend` et `energy_generator`.
3. Charger les données de démonstration (optionnel) via `scripts/seed_demo_data.py`.
4. Exposer:
- API: `http://localhost:8000`
- Dashboard: `http://localhost:8501`

### Commandes

```bash
docker compose up --build -d
docker compose exec api python scripts/seed_demo_data.py
```

Le service `energy_generator` injecte ensuite des mesures ESG temps réel (énergie/CO2/occupation) toutes les 15 secondes.

## 3) Plan de migration

1. Versionner `schema.sql` (V1 = actuel).
2. Pour chaque évolution, créer un script SQL incrémental `migrations/Vx__*.sql`.
3. Déployer migration sur préproduction puis production.
4. Vérifier compatibilité API (réponses stables) avant bascule.
5. Prévoir rollback par script inverse.

## 4) Plan de maintenance

1. Monitoring disponibilité (`/health`) et latence API.
2. Rotation logs API/Frontend + sauvegarde DB quotidienne.
3. Recalcul KPI summaries (job planifié) et contrôle qualité des données.
4. Mise à jour dépendances mensuelle + correctifs sécurité.

## 5) Plan de sécurisation

1. Variables sensibles via environnement (`DATABASE_URL`, clés API).
2. Principe moindre privilège DB (compte lecture pour dashboard).
3. CORS contrôlé en production (origines frontend connues).
4. Chiffrement TLS au niveau reverse proxy.
5. Audit d’accès et journalisation des appels API.

## 6) Plan de scalabilité

1. API stateless horizontalement scalable (plusieurs réplicas).
2. PostgreSQL optimisé: index existants + partitionnement futur par année/faculté.
3. Cache applicatif possible pour KPI globaux à fort trafic.
4. Séparation workloads:
   - API lecture temps réel.
   - Jobs batch pour agrégations et enrichissement IA.

## 7) Code exécutable livré

### Backend API
- `api/main.py`
- `src/services/kpi_service.py`
- `src/services/insight_service.py`
- `src/db.py`, `src/config.py`

### Frontend
- `frontend/src/App.jsx` (tabs par axe KPI, charts séparés par objectif métier, personnalisation du type de chart)

### Données de démonstration
- `scripts/seed_demo_data.py`
- `scripts/energy_stream_generator.py` (flux temps réel ESG)

### Conteneurs
- `Dockerfile.api`
- `Dockerfile.app`
- `docker-compose.yml`

## 8) Démarrage local sans Docker

```bash
pip install -r requirements.txt
uvicorn api.main:app --reload
cd frontend
npm install
npm run dev
```

## 9) Couverture métier (axes KPI)

1. Academic (inscription, réussite, assiduité, dropout, progression)
2. Finance (budget alloué/consommé, exécution, coût par étudiant)
3. ESG/CSR (énergie, CO2, recyclage, mobilité verte, accessibilité)
4. HR (effectifs, absentéisme, formation, charge d’enseignement, turnover)
5. Research (publications, projets, financement, brevets, partenariats académiques)
6. Infrastructure (occupation salles, disponibilité IT, maintenance)
7. Partnerships (accords actifs, mobilité entrante/sortante, projets internationaux)
