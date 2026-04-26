# Setup Guide - University KPI Ingestion System

## Overview

This project implements a document ingestion pipeline for university data extraction with AI-powered field mapping. It uses a **free LLM backend (Ollama by default)** for intelligent header mapping and OCR text structuring.

## Prerequisites

- Python 3.12+
- PostgreSQL 16+ (Docker or local)
- Node.js 18+ (for frontend)
- Docker (for Ollama and PostgreSQL)

## Installation Steps

### 1. Backend Setup

```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/Scripts/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. PostgreSQL Setup (Docker)

```bash
# Start PostgreSQL container (if not already running)
docker compose up -d

# Initialize database schema
python setup_db.py
```

### 3. Ollama Setup (Free LLM Backend)

Ollama is the default LLM provider for mapping and text structuring. It runs locally and is completely free.

#### Option A: Docker (Recommended)

```bash
# Start Ollama server
docker run -d -p 11434:11434 ollama/ollama

# Download model (examples)
docker exec -it ollama-container ollama pull mistral        # ~5GB (default)
docker exec -it ollama-container ollama pull neural-chat    # ~4GB
docker exec -it ollama-container ollama pull llama2         # ~4GB
```

#### Option B: Direct Install (Windows/Mac/Linux)

1. Download from: https://ollama.ai/download
2. Install and run Ollama
3. Pull a model:
   ```bash
   ollama pull mistral          # or neural-chat, llama2
   ollama serve                 # Starts on http://localhost:11434
   ```

### 4. Environment Configuration

Update `.env` file with your LLM provider settings:

```bash
# Default configuration (uses Ollama)
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# Optional: Fallback providers
# OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...
```

### 5. Frontend Setup

```bash
cd frontend
npm install
npm run dev    # Development server at http://localhost:5173
```

## Running the Application

### Start Backend
```bash
# Terminal 1: Backend server (with auto-reload)
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Start Frontend
```bash
# Terminal 2: Frontend development server
cd frontend
npm run dev
```

### Verify Services
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/docs (Swagger)
- PostgreSQL: localhost:5432
- Ollama: http://localhost:11434/api/tags (check running models)

## Usage

### File Ingestion

1. **Navigate to Ingest page** (http://localhost:5173/ingest)
2. **Upload file**: CSV, Excel, or Image (PDF/JPEG/PNG)
3. **Preview extraction**: See extracted data before saving
4. **Review mapping**: AI suggests header mappings; correct if needed
5. **Save to database**: Validated rows saved to appropriate tables
6. **View results**: Extracted and saved data displayed in preview panels

### Data Preview

The ingest UI provides three preview sections:

- **Input Preview**: Original file content (CSV table or image preview)
- **Extracted Input**: Data after extraction and mapping (before validation)
- **Saved Data**: Rows successfully inserted into database

## Supported Domains

- **Academic**: Grades, enrollment, attendance
- **HR**: Staff, training, department assignments
- **Finance**: Budget allocation and tracking
- **Research**: Publications, projects, patents
- **ESG**: Energy, waste, mobility, facilities
- **Infrastructure**: Rooms, equipment, maintenance
- **Employment**: Graduate outcomes, employer partnerships
- **Partnerships**: International agreements, mobility, networks

## AI Mapping Behavior

### Header Mapping Process

1. **Deterministic** (fast):
   - Exact matches (case-insensitive)
   - English/French aliases (configurable per domain)
   
2. **AI Fallback** (flexible):
   - If deterministic fails, uses configured LLM to suggest mapping
   - Claude→OpenAI→Anthropic fallback if provider unavailable
   - Returns best match or `null` if confident match not found

### OCR Text Structuring

For scanned images:
1. **Tesseract** extracts raw text
2. **LLM** analyzes text and identifies domain context
3. **Structured output** maps to appropriate domain tables
4. **Validation** ensures type compliance before DB insert

## Troubleshooting

### Issue: "Connection refused" for Ollama
**Solution:**
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama if needed
docker restart ollama-container

# Or verify your OLLAMA_BASE_URL in .env
```

### Issue: "Model not found" error
**Solution:**
```bash
# List available models
ollama list

# Pull additional models if needed
ollama pull mistral
```

### Issue: No headers mapped, 0 rows validated
**Solution:**
1. Check file format (CSV must have headers in first row)
2. Verify domain detection (check debug output in response)
3. Review header normalization (Unicode/special characters?)
4. Add custom aliases to mapper if needed

### Issue: Tesseract not found for OCR
**Solution:**
```bash
# Windows: Explicit path in .env
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe

# Or install: https://github.com/UB-Mannheim/tesseract/wiki
# Linux: sudo apt-get install tesseract-ocr
# Mac: brew install tesseract
```

## Performance Tuning

### LLM Model Selection

| Model | Speed | Quality | VRAM | Use Case |
|-------|-------|---------|------|----------|
| `mistral` | Fast | Good | 7GB | Default, balanced |
| `neural-chat` | Fast | Good | 4GB | Fast extraction |
| `llama2` | Medium | Better | 7GB | Complex mapping |

### Batch Processing

For large files (>1000 rows):
- Split into chunks (500-1000 rows per file)
- Upload sequentially to avoid memory issues
- Monitor DB transaction logs

## API Reference

### Ingest Endpoint

```bash
POST /api/ingest/upload
Content-Type: multipart/form-data

# Response includes:
{
  "files": [
    {
      "filename": "data.csv",
      "detected_domain": "academic",
      "rows_extracted": 100,
      "rows_validated": 95,
      "rows_saved": 95,
      "mapping_confidence": 0.92
    }
  ],
  "summary": { ... },
  "preview": {
    "input": [ ... ],
    "extracted": [ ... ],
    "saved": [ ... ]
  }
}
```

## Development

### Adding a New Domain Mapper

1. Create `agents/mappers/your_domain_mapper.py`
2. Implement `detect()` and `map_()` functions
3. Register in `agents/orchestrator.py`
4. Add domain tables to `schema.sql`
5. Add row handlers to `agents/db_writer.py`

### Testing

```bash
# Run validation tests
python -m pytest tests/

# Run ingest smoke tests
python run_pipeline.py
```

## Documentation

- [API Documentation](http://localhost:8000/docs)
- [Database Schema](schema.sql)
- [Agent Architecture](agents/ARCHITECTURE.md) (if available)
- [LLM Configuration Guide](SETUP.md#ai-mapping-behavior)

## Support

For issues or questions:
1. Check `.env` configuration
2. Review application logs (`LOG_LEVEL=DEBUG` for verbose output)
3. Verify all services running (`docker ps`, Ollama check)
4. Check database connectivity: `psql postgresql://user:pass@localhost:5432/university_kpi`

---

**Last Updated:** 2025  
**Status:** Production-ready with free LLM backend
