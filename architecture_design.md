# UCAR Strategic Intelligence Platform - Architecture & Design

## 1. System Architecture Overview

The UCAR Strategic Intelligence Platform is a distributed ecosystem designed to transform raw university data into actionable insights for administrative and executive decision-making.

```mermaid
graph TD
    subgraph "Data Ingestion (Track 1)"
        Docs[Raw Documents: CSV, Excel, Images] --> T1[AI Ingestion Pipeline]
        T1 --> Ollama[Local LLM - Ollama/Mistral]
        Ollama --> T1
    end

    subgraph "Storage & Processing"
        T1 --> DB[(PostgreSQL / Supabase)]
        H4U_API[FastAPI Backend] <--> DB
        AI_Eng[AI Insights Engine] <--> H4U_API
    end

    subgraph "Dashboards & Visualization"
        DB --> T4[Chancellor Dashboard - Track 4]
        H4U_API --> H4U_FE[KPI Platform - Track 2/CHA]
        DB --> H4U_FE
    end

    subgraph "Intelligence & Interaction"
        T4 --> Chat[AI Chatbot]
        H4U_FE --> Insights[Trend Predictions & Recommendations]
    end
```

## 2. Track Breakdown

### 📂 Track 1: AI Data Ingestion Pipeline
**Purpose**: Automated extraction of structured data from heterogeneous sources.
- **Key Tech**: Python, FastAPI, Tesseract OCR, Ollama (Mistral).
- **Core Feature**: AI-powered header mapping and document structuring. It handles the "dirty work" of importing academic, financial, and ESG data.

### 📂 Track 2 (hack_4_ucar_CHA): University KPI Platform
**Purpose**: Operational dashboard and real-time KPI monitoring.
- **Key Tech**: FastAPI, React, Recharts, Pandas.
- **Core Feature**: Real-time ESG data streaming (CO2, Energy) and domain-specific KPI tabs (Academic, Finance, HR, Research).

### 📂 Track 4: UCAR Nexus - Chancellor Dashboard
**Purpose**: Strategic high-level overview for the University Chancellor.
- **Key Tech**: Vite, React, Supabase.
- **Core Feature**: Strategic KPI cards, faculty profiling, executive alerts, and an integrated AI Assistant for natural language querying.

## 3. Data Flow Architecture

```mermaid
sequenceDiagram
    participant User
    participant Track1 as Ingestion (T1)
    participant DB as Central Database
    participant AI as AI Engine
    participant Dash as Dashboards (T4/CHA)

    User->>Track1: Upload Documents (CSV/PDF)
    Track1->>Track1: OCR & AI Mapping
    Track1->>DB: Store Structured Data
    DB->>AI: Trigger Insight Recalculation
    AI->>DB: Store Predictions & Alerts
    Dash->>DB: Fetch Aggregated KPIs
    Dash->>User: Display Strategic Dashboards
```

## 4. Domain Coverage
The platform provides a 360-degree view of the university:
- **Academic**: Success rates, enrollment, dropout prevention.
- **Financial**: Budget execution, cost per student, allocation.
- **ESG & Sustainability**: Carbon footprint, energy efficiency, mobility.
- **HR & Research**: Faculty performance, research funding, publications.
- **Infrastructure**: Facility occupation and IT availability.
