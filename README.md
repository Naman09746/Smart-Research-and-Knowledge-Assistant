# 🧠 AI-Powered Research Assistant — Multi-Agent Architecture

## 📘 Overview

The **AI-Powered Research Assistant** is a production-ready, modular system built using **FastAPI**, **PostgreSQL**, and **Hugging Face models**.  
It’s designed for **enterprise-grade document intelligence**, capable of ingesting, embedding, retrieving, analyzing, and summarizing research documents — powered by a **multi-agent orchestration pipeline**.

The architecture is modular, secure, and scalable — following best practices used in real-world AI platforms.

---

## 🚀 Key Features

- **Multi-Agent Orchestration** — Reader, Analyzer, Summarizer, and Reporter agents coordinate through a unified orchestrator.
- **Hybrid Retrieval** — Combines vector search (FAISS/Chroma) with keyword-based BM25 for high recall and precision.
- **Embeddings & Caching** — Efficient embedding management with Redis and model version tracking.
- **Secure FastAPI Backend** — JWT authentication, structured logging, and request throttling.
- **Observability Ready** — Prometheus metrics, logging configuration, and monitoring hooks.
- **Scalable Infrastructure** — Docker, Docker Compose, PostgreSQL, and Redis integration.
- **Extensible** — Easily plug in new models or retrieval engines (Hugging Face, OpenAI, or custom).
- **Data Compliance** — Supports GDPR features (data export, deletion) and per-user access control.

---

## 🏗️ System Architecture

```bash
app/
├── __init__.py
├── main.py                    # FastAPI entry point
├── config.py                  # Environment variables and settings
│
├── models/                    # Database + Pydantic schemas
│   ├── db_models.py
│   └── schemas.py
│
├── routers/                   # API endpoints
│   ├── upload.py              # Document upload endpoint
│   ├── query.py               # Intelligent document query interface
│   ├── compare.py             # Cross-document comparison endpoint
│   └── auth.py                # Authentication and authorization
│
├── services/                  # Core logic and business services
│   ├── ingestion_service.py   # Document ingestion & chunking
│   ├── retrieval_service.py   # Vector + keyword retrieval
│   ├── summarization_service.py # Summarization logic (LLM)
│   └── reporting_service.py   # Report generation with citations
│
├── agents/                    # Multi-agent orchestration layer
│   ├── orchestrator.py        # Orchestrator coordinating all agents
│   ├── reader.py              # Context builder
│   ├── analyzer.py            # Analytical insights extractor
│   ├── summarizer.py          # Hugging Face LLM summarizer
│   └── reporter.py            # Structured report generator
│
└── utils/                     # Helper utilities
    ├── logging_config.py
    ├── security.py
    ├── file_handler.py
    └── prompt_templates.py


---

## 🧩 Workflow Overview

### 1️⃣ Ingestion Phase
**User uploads PDF/text through `/upload`**

**`ingestion_service.py`**:
- Extracts and preprocesses raw text.  
- Splits documents into semantic chunks.  
- Generates embeddings using Hugging Face Sentence Transformers.  
- Stores embeddings in a vector store (FAISS/Chroma).  
- Saves metadata (source, embedding version) in PostgreSQL.

---

### 2️⃣ Retrieval Phase
**User sends a query to `/query`**

**`retrieval_service.py`**:
- Embeds the user query using the same embedding model.  
- Performs hybrid retrieval:
  - Vector similarity search (FAISS/Chroma)
  - BM25 keyword match (ElasticSearch optional)
- Returns the top-k relevant chunks with similarity scores.

---

### 3️⃣ Multi-Agent Pipeline
The **Orchestrator** coordinates four core agents:

| Agent | Role |
|--------|------|
| **ReaderAgent** | Compiles a clean, concise context from retrieved chunks. |
| **AnalyzerAgent** | Extracts insights, entities, and patterns from context. |
| **SummarizerAgent** | Generates a human-like summary using a Hugging Face LLM. |
| **ReporterAgent** | Produces a structured response with citations and confidence metrics. |

The orchestrator ensures **observability**, **consistency**, and **fault isolation** between each stage.

---

### 4️⃣ Response Delivery
Example API output:
```json
{
  "answer": "Summarized explanation with citations",
  "citations": [
    {"chunk_id": 12, "score": 0.87, "text_snippet": "..."},
    {"chunk_id": 15, "score": 0.79, "text_snippet": "..."}
  ],
  "model_version": "huggingface/all-MiniLM-L6-v2",
  "retrieved_chunk_ids": [12, 15]
}

🛡️ Security & Compliance
JWT-based authentication (auth.py)
Rate limiting via middleware
Prompt injection defense (sanitization + context isolation)
Structured logging for every query with traceable metadata
Data deletion/export endpoints for GDPR compliance
⚙️ Tech Stack
Layer	Technology
Backend API	FastAPI
Database	PostgreSQL
Vector Store	FAISS / Chroma
Cache / Queue	Redis
AI Models	Hugging Face Transformers
Containerization	Docker + Docker Compose
ORM & Migrations	SQLAlchemy + Alembic
Monitoring	Prometheus + Grafana (optional)
🧰 Prerequisites
Python 3.10+
Docker and Docker Compose
PostgreSQL 14+
Redis (optional, for caching)
Hugging Face Account (optional for API-based models)
🔧 Setup Instructions
1️⃣ Clone the Repository
git clone https://github.com/yourusername/ai-research-assistant.git
cd ai-research-assistant
2️⃣ Setup Environment
cp .env.example .env
Then edit .env:
DATABASE_URL=postgresql+asyncpg://user:password@db:5432/ai_research
REDIS_URL=redis://redis:6379
HF_MODEL=sentence-transformers/all-MiniLM-L6-v2
SECRET_KEY=supersecret
ACCESS_TOKEN_EXPIRE_MINUTES=30
3️⃣ Install Dependencies (for local development)
pip install -r requirements.txt
4️⃣ Run with Docker Compose
docker-compose up --build
This launches:
app → FastAPI backend
db → PostgreSQL database
redis → Cache + async task queue
vector_db → FAISS/Chroma container
5️⃣ Access the API
Docs → http://localhost:8000/docs
Health Check → http://localhost:8000/health
🧪 Testing
Run tests with:
pytest -v
Test layers include:
Unit tests (agents, chunkers, retrievers)
Integration tests (upload → retrieve → summarize pipeline)
Regression tests for reproducibility
🧠 Future Enhancements
🔄 Add reranker (cross-encoder) for precision.
📈 Implement retrieval metrics (Recall@K, MRR).
🧩 Add multi-modal ingestion (images, tables).
🔐 Integrate OAuth2 + RBAC.
🧰 Build Streamlit/React frontend for interactive querying.
🌩️ Deploy on Kubernetes with monitoring and autoscaling.
🧾 License
This project is released under the MIT License.
💡 Author
Naman Joshi
AI/ML Engineer • B.Tech (CSE - AI & ML)
LinkedIn | GitHub
