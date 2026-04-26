# Detailed Architecture & Interaction Diagrams

## 1. AI Insights Engine - Component Detail

This diagram illustrates how the AI engine processes raw data to generate strategic insights.

```mermaid
graph LR
    subgraph "Data Layer"
        DB[(PostgreSQL)]
    end

    subgraph "AI Engine"
        C[Collector] --> P[Processor]
        P --> ML[Pandas/NumPy Predictors]
        ML --> R[Recommender]
        R --> A[Alert Generator]
    end

    subgraph "Output"
        A --> Notif[Executive Alerts]
        R --> Rec[Actionable Recommendations]
    end

    DB --> C
    A --> DB
    Rec --> DB
```

## 2. AI Chatbot Interaction Flow

How the natural language query is processed across the stack.

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant ChatbotSvc as Chatbot Service
    participant LLM as AI Model (Ollama/Groq)
    participant DB as SQL Database

    User->>Frontend: "What is the success rate for ENSTAB in 2024?"
    Frontend->>ChatbotSvc: POST /chat (query)
    ChatbotSvc->>LLM: Generate SQL from Natural Language
    LLM-->>ChatbotSvc: SELECT success_rate FROM academic WHERE...
    ChatbotSvc->>DB: Execute SQL
    DB-->>ChatbotSvc: Data Result (85.5%)
    ChatbotSvc->>LLM: Summarize result in human language
    LLM-->>ChatbotSvc: "The success rate for ENSTAB in 2024 was 85.5%."
    ChatbotSvc->>Frontend: JSON Response
    Frontend->>User: Display Message
```

## 3. Technology Stack Matrix

| Layer | Technology | Usage |
|-------|------------|-------|
| **Frontend** | React / Vite | Interactive dashboards & Chatbot UI |
| **Backend** | FastAPI | High-performance API endpoints |
| **Database** | PostgreSQL / Supabase | Structured KPI storage |
| **AI / ML** | Ollama, Pandas, Groq | Data mapping, predictions, and NLP |
| **DevOps** | Docker Compose | Containerization & Orchestration |
| **OCR** | Tesseract | Document text extraction |
