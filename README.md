# AI Ticket Intelligence System

**Enterprise-grade AI-powered ticket recommendation system combining RAG, business rules, and deterministic decision-making**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Overview

AI Ticket Intelligence is an operational governance copilot that analyzes tickets created in Notion and suggests improvements based on company policies without automatically modifying user data. The system combines:

- **Retrieval-Augmented Generation (RAG)** for policy-based context retrieval
- **Explicit Business Rules Engine** for deterministic decision-making
- **Large Language Models (LLM)** for semantic analysis
- **Comprehensive Audit Trail** for compliance and transparency

### Core Principles

1. **Advisory, Not Autonomous**: System suggests, humans decide
2. **Policy-Driven**: All recommendations grounded in documented policies
3. **Explainable**: Every suggestion includes rationale and policy reference
4. **Auditable**: Complete traceability of all system actions
5. **Non-Intrusive**: Never overwrites user-entered data
6. **Deterministic Constraints**: LLM produces signals; business rules make decisions

## Architecture

### Four-Layer Decision Stack

```
┌─────────────────────────────────────────────────────┐
│  Layer 4: Recommendation Composer (Deterministic)   │
│  ├─ Merges Rule + AI outputs                        │
│  ├─ Applies precedence: Rules > RAG > LLM          │
│  └─ Calculates composite confidence                │
├─────────────────────────────────────────────────────┤
│  Layer 3: Business Rules Engine (Deterministic)     │
│  ├─ Evaluates explicit rules                        │
│  ├─ Returns: APPLIED | NOT_APPLICABLE              │
│  └─ 100% confidence when applied                   │
├─────────────────────────────────────────────────────┤
│  Layer 2: RAG Context Layer (Semi-Deterministic)    │
│  ├─ Retrieves relevant policies                     │
│  ├─ Reranks by semantic relevance                  │
│  └─ Provides policy context with similarity scores │
├─────────────────────────────────────────────────────┤
│  Layer 1: LLM Inference Layer (Probabilistic)       │
│  ├─ Semantic analysis of ticket content            │
│  ├─ Produces signals, not decisions                │
│  └─ Output constrained by JSON schema              │
└─────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ with pgvector extension
- MongoDB 5+
- Redis 6+
- OpenAI API key
- Notion API key

### Installation

1. **Clone the repository**

```bash
git clone <repository-url>
cd ai_ticket_recomendation_system
```

2. **Create virtual environment**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**

Using pip:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # For development
```

Or using Poetry:
```bash
poetry install
```

4. **Set up environment variables**

```bash
cp .env.example .env
# Edit .env with your configuration
```

Required environment variables:
- `OPENAI_API_KEY`: Your OpenAI API key
- `NOTION_API_KEY`: Your Notion integration key
- `NOTION_TICKETS_DATABASE_ID`: Notion tickets database ID
- `POSTGRES_PASSWORD`: PostgreSQL password
- `SECRET_KEY`: Secret key for JWT (generate with `openssl rand -hex 32`)

5. **Set up databases**

PostgreSQL with pgvector:
```bash
# Install pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

# Run migrations
alembic upgrade head
```

6. **Run the application**

```bash
# Development mode
python src/main.py

# Or using uvicorn directly
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

7. **Access the application**

- API: http://localhost:8000
- Interactive API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Project Structure

```
ai_ticket_intelligence_system/
├── src/
│   ├── core/                    # Core configuration & settings
│   │   ├── config.py            # Environment settings
│   │   ├── constants.py         # Application constants
│   │   ├── exceptions.py        # Custom exceptions
│   │   └── logging_config.py    # Logging setup
│   │
│   ├── api/                     # API layer
│   │   ├── routes/              # API endpoints
│   │   └── schemas/             # Pydantic models
│   │
│   ├── domain/                  # Domain layer (business logic)
│   │   ├── entities/            # Core business entities
│   │   ├── value_objects/       # Immutable value objects
│   │   ├── repositories/        # Abstract repository interfaces
│   │   └── services/            # Domain services
│   │
│   ├── application/             # Application layer (use cases)
│   │   ├── use_cases/           # Use case implementations
│   │   └── dto/                 # Data transfer objects
│   │
│   ├── infrastructure/          # Infrastructure implementations
│   │   ├── database/            # Database implementations
│   │   ├── vector_store/        # Vector DB (pgvector)
│   │   ├── rag/                 # RAG pipeline
│   │   ├── llm/                 # LLM clients (OpenAI)
│   │   ├── notion/              # Notion integration
│   │   ├── business_rules/      # Business rules engine
│   │   └── audit/               # Audit logging
│   │
│   └── shared/                  # Shared utilities
│       ├── logging/
│       ├── cache/
│       ├── monitoring/
│       └── utils/
│
├── tests/                       # Test suite
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── configs/                     # Configuration files
├── scripts/                     # Utility scripts
├── docker/                      # Docker configuration
└── docs/                        # Documentation
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_config.py

# Run with verbose output
pytest -v
```

## Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Key Features

### 1. Confidence Score System

Three-component composite confidence:
- **Rule Confidence** (1.0 if applied): Deterministic business rules
- **Policy Match Strength** (0.7 weight): Cosine similarity to policies
- **LLM Consistency** (0.3 weight): Validated through multi-sampling

### 2. Feedback Loop & Continuous Learning

- Tracks user acceptance/rejection of recommendations
- Automatically adjusts confidence thresholds
- Suggests new business rules based on patterns
- Improves LLM prompts with few-shot examples

### 3. Failure Modes & Graceful Degradation

- **RAG No Results**: Fallback to business rules only
- **Policy Conflicts**: Use most recent policy or flag for review
- **Low LLM Confidence**: Multi-sample consensus
- **Database Errors**: Redis cache fallback
- **API Rate Limits**: Exponential backoff retry

### 4. Complete Audit Trail

Every recommendation includes:
- Source layer (business rule, RAG context, or LLM)
- Confidence breakdown with calculation formula
- Policy references
- Timestamp and trace ID
- User actions (accepted/rejected/modified)

## Configuration

Key configuration options in `.env`:

```bash
# RAG Settings
RAG_CHUNK_SIZE=512              # Document chunk size
RAG_TOP_K=5                     # Number of policies to retrieve

# Confidence Thresholds
CONFIDENCE_VERY_HIGH=0.90       # Very high confidence threshold
CONFIDENCE_HIGH=0.75            # High confidence threshold

# Business Rules
RULES_PRIORITY_OVERRIDE_AI=True # Rules always override AI
```

## API Documentation

Once running, visit:
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Example: Process a Ticket

```bash
curl -X POST "http://localhost:8000/api/v1/tickets" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Email system not working",
    "description": "Users cannot send emails since morning",
    "category": "IT",
    "priority": "Medium",
    "created_by": "john.doe@company.com"
  }'
```

Response:
```json
{
  "id": "ticket_123",
  "recommendations": [
    {
      "type": "priority",
      "suggested_value": "High",
      "confidence": 0.95,
      "reason": "According to IT Policy section 4.2, email system outages affecting multiple users should be prioritized as High.",
      "policy_reference": "IT_Policy.pdf#section4.2"
    }
  ]
}
```

## Development

### Code Quality

```bash
# Format code
black src tests
isort src tests

# Lint
flake8 src tests
pylint src

# Type checking
mypy src
```

### Pre-commit Hooks

```bash
# Install pre-commit
pip install pre-commit
pre-commit install

# Run manually
pre-commit run --all-files
```

## Documentation

- **[Implementation Plan](IMPLEMENTATION_PLAN.md)**: Complete 22-week development roadmap
- **[Project Description](proyect_description.md)**: Original project specification
- **API Documentation**: Available at `/docs` when running

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- LLM integration via [LangChain](https://www.langchain.com/)
- Vector search with [pgvector](https://github.com/pgvector/pgvector)
- Notion integration via [notion-sdk-py](https://github.com/ramnes/notion-sdk-py)

## Support

For questions or issues, please:
- Open an issue on GitHub
- Check the [Implementation Plan](IMPLEMENTATION_PLAN.md) for detailed architecture
- Review the API documentation at `/docs`

---

**Version**: 0.1.0
**Status**: Phase 1 - Foundation Complete
