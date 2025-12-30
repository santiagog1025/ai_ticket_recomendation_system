# AI Ticket Intelligence System - Implementation Plan

**Document Version:** 2.0 (Enterprise-Ready Edition)
**Created:** 2025-12-30
**Last Updated:** 2025-12-30
**Project Type:** RAG-Based Advisory System for Notion Ticket Management

**Document Updates:**
- v2.0: Added Decision Layer Architecture, Confidence Score System, Feedback Loop, and Failure Modes
- v1.0: Initial architecture and implementation plan

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture Overview](#system-architecture-overview)
3. [Decision Layer Architecture](#decision-layer-architecture)
4. [SOLID Principles & Folder Structure](#solid-principles--folder-structure)
5. [Design Principles & Patterns](#design-principles--patterns)
6. [Business Logic Specification](#business-logic-specification)
7. [Confidence Score System](#confidence-score-system)
8. [RAG Pipeline Implementation](#rag-pipeline-implementation)
9. [Component Implementation Guide](#component-implementation-guide)
10. [Feedback Loop & Continuous Learning](#feedback-loop--continuous-learning)
11. [Failure Modes & Error Handling](#failure-modes--error-handling)
12. [Data Models & Schemas](#data-models--schemas)
13. [API Specification](#api-specification)
14. [Deployment & Infrastructure](#deployment--infrastructure)
15. [Testing Strategy](#testing-strategy)
16. [Development Roadmap](#development-roadmap)

---

## Executive Summary

The **AI Ticket Intelligence System** is an operational governance copilot that analyzes tickets created in Notion and suggests improvements based on company policies without automatically modifying user data. The system combines:

- **Retrieval-Augmented Generation (RAG)** for policy-based context retrieval
- **Explicit Business Rules Engine** for deterministic decision-making
- **Large Language Models (LLM)** for semantic analysis
- **Comprehensive Audit Trail** for compliance and transparency

### Core Principles

1. **Advisory, Not Autonomous**: System suggests, humans decide
2. **Policy-Driven**: All recommendations are grounded in documented policies
3. **Explainable**: Every suggestion includes rationale and policy reference
4. **Auditable**: Complete traceability of all system actions
5. **Non-Intrusive**: Never overwrites user-entered data
6. **Deterministic Constraints**: The LLM produces semantic signals, never final decisions. A deterministic rules engine validates and constrains all outputs.

---

## System Architecture Overview

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Notion Database                           │
│                    (Tickets & Documents)                         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Application                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   API Layer  │  │  Use Cases   │  │    Domain    │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                  │                  │                  │
│         └──────────────────┴──────────────────┘                  │
└────────────────────────────┬────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│  RAG Pipeline   │  │ Business Rules  │  │  Audit Logger   │
│                 │  │     Engine      │  │                 │
│ ┌─────────────┐ │  │ ┌─────────────┐ │  │ ┌─────────────┐ │
│ │  Retriever  │ │  │ │    Rules    │ │  │ │  MongoDB    │ │
│ │  Reranker   │ │  │ │  Evaluator  │ │  │ │  Storage    │ │
│ │   Context   │ │  │ │  Priority   │ │  │ └─────────────┘ │
│ └─────────────┘ │  │ │  Routing    │ │  └─────────────────┘
└────────┬────────┘  │ │   SLA       │ │
         │           │ └─────────────┘ │
         ▼           └─────────────────┘
┌─────────────────┐
│  Vector Store   │
│  (PostgreSQL +  │
│   pgvector)     │
│                 │
│ - Policies      │
│ - Documents     │
│ - Embeddings    │
└─────────────────┘
         │
         ▼
┌─────────────────┐
│   LLM Service   │
│  (OpenAI API)   │
│                 │
│ - Analysis      │
│ - Generation    │
│ - Explanation   │
└─────────────────┘
```

### Data Flow

```
1. Ticket Created/Updated (Notion)
         ↓
2. Webhook/Polling Detection
         ↓
3. Ticket Ingestion (FastAPI)
         ↓
4. Semantic Analysis (LLM)
         ↓
5. Policy Retrieval (RAG)
         ↓
6. Business Rules Evaluation
         ↓
7. Recommendation Generation
         ↓
8. Audit Log Creation
         ↓
9. Notion Comment/Property Update
         ↓
10. Human Review & Decision
```

---

## Decision Layer Architecture

### Overview

The system's decision-making is **explicitly layered** to ensure transparency, testability, and enterprise credibility. Each layer has a distinct responsibility and produces verifiable outputs.

**Critical Principle**: **The LLM produces semantic signals, never final decisions. A deterministic rules engine validates and constrains all outputs.**

### Four-Layer Decision Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DECISION LAYER STACK                          │
│                                                                  │
│  Layer 4: Recommendation Composer (Deterministic)               │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ - Merges Rule + AI outputs                             │    │
│  │ - Applies precedence: Rules > AI                       │    │
│  │ - Calculates final confidence score                    │    │
│  │ - Generates explainable recommendation                 │    │
│  └────────────────────────────────────────────────────────┘    │
│                           ▲                                      │
│                           │                                      │
│  Layer 3: Business Rules Engine (Deterministic)                 │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ - Evaluates explicit rules                             │    │
│  │ - Returns: APPLIED | NOT_APPLICABLE | CONDITIONAL      │    │
│  │ - 100% confidence when applied                         │    │
│  │ - Complete audit trail                                 │    │
│  └────────────────────────────────────────────────────────┘    │
│                           ▲                                      │
│                           │                                      │
│  Layer 2: RAG Context Layer (Semi-Deterministic)                │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ - Retrieves relevant policies                          │    │
│  │ - Reranks by semantic relevance                        │    │
│  │ - Provides policy context with similarity scores       │    │
│  │ - Deterministic retrieval, scored ranking              │    │
│  └────────────────────────────────────────────────────────┘    │
│                           ▲                                      │
│                           │                                      │
│  Layer 1: LLM Inference Layer (Probabilistic)                   │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ - Semantic analysis of ticket content                  │    │
│  │ - Classification and entity extraction                 │    │
│  │ - Produces signals, not decisions                      │    │
│  │ - Output constrained by JSON schema                    │    │
│  └────────────────────────────────────────────────────────┘    │
│                           ▲                                      │
│                           │                                      │
│                    [Ticket Input]                               │
└─────────────────────────────────────────────────────────────────┘
```

### Layer 1: LLM Inference Layer (Probabilistic)

**Purpose**: Extract semantic meaning and patterns that rules cannot detect.

**Responsibilities**:
- Analyze ticket description for semantic intent
- Classify ticket category based on content
- Extract entities (customer impact, urgency indicators, technical terms)
- Identify sentiment and tone

**Key Constraint**: **Never produces final recommendations** — only semantic signals.

**Output Format**:
```python
{
    "semantic_analysis": {
        "detected_category": "IT",
        "urgency_indicators": ["production", "down", "critical"],
        "customer_impact": "high",
        "technical_entities": ["email server", "SMTP"],
        "sentiment": "urgent",
        "confidence": 0.87  # Model confidence only
    }
}
```

**Implementation**:
```python
class LLMInferenceLayer:
    """
    Layer 1: Probabilistic semantic analysis.

    CRITICAL: This layer NEVER makes final decisions.
    It only provides semantic signals for higher layers.
    """

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    async def analyze_ticket(self, ticket: Ticket) -> SemanticSignals:
        """
        Analyze ticket semantically.

        Returns semantic signals, NOT recommendations.
        """
        prompt = f"""
        Analyze this support ticket and extract semantic information.

        Ticket: {ticket.title}
        Description: {ticket.description}

        Return JSON with:
        - detected_category: Most likely category
        - urgency_indicators: Keywords suggesting urgency
        - customer_impact: low/medium/high
        - technical_entities: Technical terms mentioned
        - sentiment: calm/concerned/urgent/critical
        - confidence: Your confidence in this analysis (0-1)

        DO NOT recommend actions. Only analyze semantics.
        """

        response = await self.llm_client.generate(
            prompt=prompt,
            temperature=0.3,
            response_format="json"
        )

        return SemanticSignals(**response)
```

---

### Layer 2: RAG Context Layer (Semi-Deterministic)

**Purpose**: Retrieve relevant policy context using deterministic vector search.

**Responsibilities**:
- Query vector database for similar policy chunks
- Rerank results by semantic relevance
- Calculate similarity scores
- Provide policy excerpts with exact references

**Deterministic Components**:
- Vector similarity calculation (cosine distance)
- Top-K retrieval algorithm
- Policy metadata extraction

**Probabilistic Components**:
- Embedding generation (stable but model-dependent)
- Reranking scores

**Output Format**:
```python
{
    "retrieved_policies": [
        {
            "policy_name": "IT_Policy.pdf",
            "section": "4.2 - Email System Incidents",
            "content": "Email system outages affecting >10 users...",
            "similarity_score": 0.92,  # Deterministic cosine similarity
            "chunk_id": "IT_Policy_chunk_42"
        }
    ],
    "retrieval_metadata": {
        "query_embedding_model": "text-embedding-3-small",
        "total_chunks_searched": 1547,
        "retrieval_time_ms": 23
    }
}
```

**Implementation**:
```python
class RAGContextLayer:
    """
    Layer 2: Policy retrieval with deterministic scoring.

    Provides factual policy context without interpretation.
    """

    async def retrieve_context(
        self,
        ticket: Ticket,
        semantic_signals: SemanticSignals,
        top_k: int = 5
    ) -> PolicyContext:
        """
        Retrieve relevant policies using vector search.

        Returns policy chunks with similarity scores.
        """
        # Build query from ticket + semantic signals
        query = self._build_query(ticket, semantic_signals)

        # Deterministic vector search
        chunks = await self.vector_store.search(
            query_embedding=await self.embeddings.generate(query),
            top_k=top_k * 2,
            filters={"category": semantic_signals.detected_category}
        )

        # Rerank with cross-encoder
        reranked = await self.reranker.rerank(query, chunks, top_k)

        return PolicyContext(
            retrieved_policies=reranked,
            retrieval_metadata={
                "embedding_model": self.embeddings.model_name,
                "total_searched": len(chunks),
                "filters_applied": {"category": semantic_signals.detected_category}
            }
        )
```

---

### Layer 3: Business Rules Engine (Deterministic)

**Purpose**: Apply explicit, testable business logic.

**Responsibilities**:
- Evaluate predefined business rules
- Return deterministic outcomes (APPLIED, NOT_APPLICABLE)
- Provide 100% confidence when rule matches
- Generate audit trail of rule execution

**Key Characteristic**: **Completely deterministic** — same input always produces same output.

**Output Format**:
```python
{
    "rules_evaluation": {
        "PriorityAssignmentRule": {
            "status": "APPLIED",
            "output": {
                "suggested_priority": "Critical",
                "reason": "Production outage keywords detected in IT category"
            },
            "confidence": 1.0,  # Always 1.0 for deterministic rules
            "audit_trail": [
                "Matched keywords: ['production', 'down', 'outage']",
                "Category: IT (matches rule condition)",
                "Applied: Priority = Critical"
            ]
        },
        "SLAComplianceRule": {
            "status": "APPLIED",
            "output": {
                "required_sla_hours": 1,
                "reason": "Critical priority + Enterprise tier = 1 hour SLA"
            },
            "confidence": 1.0
        }
    }
}
```

**Implementation**:
```python
class BusinessRulesEngine:
    """
    Layer 3: Deterministic rule evaluation.

    Rules ALWAYS take precedence over AI suggestions.
    """

    def __init__(self, rules: List[Rule]):
        self.rules = rules

    async def evaluate(
        self,
        ticket: Ticket,
        semantic_signals: SemanticSignals,
        policy_context: PolicyContext
    ) -> RulesEvaluation:
        """
        Evaluate all business rules deterministically.

        Returns results with 100% confidence when applied.
        """
        results = {}

        for rule in self.rules:
            context = EvaluationContext(
                ticket=ticket,
                semantic_signals=semantic_signals,
                policy_context=policy_context,
                suggested_changes={},
                audit_trail=[]
            )

            status = await rule.evaluate(context)

            results[rule.name] = {
                "status": status.value,
                "output": context.suggested_changes,
                "reason": rule.get_reason(context),
                "confidence": 1.0 if status == RuleStatus.APPLIED else 0.0,
                "audit_trail": context.audit_trail
            }

        return RulesEvaluation(rules_evaluation=results)
```

---

### Layer 4: Recommendation Composer (Deterministic)

**Purpose**: Merge all inputs into final, explainable recommendations with clear precedence rules.

**Responsibilities**:
- Apply precedence: Business Rules > RAG Context > LLM Signals
- Calculate composite confidence score
- Generate final recommendation with complete justification
- Ensure all recommendations are explainable and traceable

**Precedence Rules**:
1. **Business Rule Applied (confidence = 1.0)**: Use rule output, ignore AI
2. **Business Rule Not Applicable + High Policy Match (similarity > 0.85)**: Use RAG + LLM with policy reference
3. **No Rule + Low Policy Match**: Use LLM signal with low confidence warning
4. **Conflicting Signals**: Flag for human review

**Output Format**:
```python
{
    "recommendation": {
        "type": "priority",
        "current_value": "Medium",
        "suggested_value": "Critical",
        "final_confidence": 0.95,
        "confidence_breakdown": {
            "rule_confidence": 1.0,
            "policy_match_strength": 0.92,
            "llm_consistency": 0.87
        },
        "reason": "According to IT Policy section 4.2, production email outages affecting multiple users require Critical priority. This is enforced by PriorityAssignmentRule.",
        "policy_reference": "IT_Policy.pdf#section4.2",
        "source_layer": "business_rule",
        "precedence_applied": "rule_override"
    }
}
```

**Implementation**:
```python
class RecommendationComposer:
    """
    Layer 4: Deterministic recommendation composition.

    Applies precedence rules and calculates composite confidence.
    """

    def compose_recommendation(
        self,
        ticket: Ticket,
        semantic_signals: SemanticSignals,
        policy_context: PolicyContext,
        rules_evaluation: RulesEvaluation
    ) -> List[Recommendation]:
        """
        Compose final recommendations with clear precedence.
        """
        recommendations = []

        # Priority recommendation
        priority_rec = self._compose_priority(
            ticket, semantic_signals, policy_context, rules_evaluation
        )
        recommendations.append(priority_rec)

        # Similar for category, SLA, routing...

        return recommendations

    def _compose_priority(
        self,
        ticket: Ticket,
        semantic_signals: SemanticSignals,
        policy_context: PolicyContext,
        rules_evaluation: RulesEvaluation
    ) -> Recommendation:
        """
        Compose priority recommendation with precedence logic.
        """
        # Check if business rule applied
        priority_rule = rules_evaluation.get("PriorityAssignmentRule")

        if priority_rule and priority_rule["status"] == "APPLIED":
            # PRECEDENCE 1: Business rule overrides everything
            return Recommendation(
                type="priority",
                current_value=ticket.priority,
                suggested_value=priority_rule["output"]["suggested_priority"],
                final_confidence=1.0,
                confidence_breakdown={
                    "rule_confidence": 1.0,
                    "policy_match_strength": None,
                    "llm_consistency": None
                },
                reason=priority_rule["reason"],
                policy_reference=None,
                source_layer="business_rule",
                precedence_applied="rule_override"
            )

        # PRECEDENCE 2: High policy match
        elif policy_context.top_similarity > 0.85:
            top_policy = policy_context.retrieved_policies[0]

            # Calculate composite confidence
            confidence = self._calculate_confidence(
                rule_confidence=0.0,
                policy_match=top_policy["similarity_score"],
                llm_confidence=semantic_signals.confidence
            )

            return Recommendation(
                type="priority",
                suggested_value=self._extract_priority_from_policy(top_policy),
                final_confidence=confidence,
                confidence_breakdown={
                    "rule_confidence": 0.0,
                    "policy_match_strength": top_policy["similarity_score"],
                    "llm_consistency": semantic_signals.confidence
                },
                reason=f"Based on {top_policy['policy_name']} section {top_policy['section']}: {top_policy['content'][:200]}...",
                policy_reference=f"{top_policy['policy_name']}#section{top_policy['section']}",
                source_layer="rag_context",
                precedence_applied="policy_match"
            )

        # PRECEDENCE 3: LLM signal only (low confidence)
        else:
            return Recommendation(
                type="priority",
                suggested_value=semantic_signals.detected_priority,
                final_confidence=semantic_signals.confidence * 0.6,  # Penalty for no policy match
                confidence_breakdown={
                    "rule_confidence": 0.0,
                    "policy_match_strength": 0.0,
                    "llm_consistency": semantic_signals.confidence
                },
                reason="AI semantic analysis suggests this priority, but no matching policy found. Manual review recommended.",
                policy_reference=None,
                source_layer="llm_inference",
                precedence_applied="ai_only_low_confidence",
                flags=["NEEDS_HUMAN_REVIEW"]
            )

    def _calculate_confidence(
        self,
        rule_confidence: float,
        policy_match: float,
        llm_confidence: float
    ) -> float:
        """
        Calculate composite confidence score.

        See "Confidence Score System" section for detailed methodology.
        """
        # Weighted average with precedence
        if rule_confidence > 0:
            return rule_confidence  # Rules are always 1.0

        # Combine policy match + LLM confidence
        return (policy_match * 0.7) + (llm_confidence * 0.3)
```

---

### Why This Layered Architecture Matters

#### 1. **Explainability**
Every recommendation traces back through layers:
- "Business rule applied" → 100% confidence
- "Policy matched at 92% similarity" → Evidence-based
- "AI analysis only" → Flagged for review

#### 2. **Testability**
Each layer can be tested independently:
- Layer 1: Test LLM outputs against ground truth
- Layer 2: Test retrieval precision/recall
- Layer 3: Test rules with unit tests (deterministic)
- Layer 4: Test precedence logic

#### 3. **Enterprise Credibility**
Clear separation shows:
- AI is constrained, not autonomous
- Business rules are enforceable
- Decisions are auditable
- System is defensible in compliance reviews

#### 4. **Debuggability**
When recommendations are incorrect:
- Check which layer produced the output
- Verify layer inputs/outputs
- Adjust specific layer without affecting others

---

## SOLID Principles & Folder Structure

### Folder Structure (Following SOLID Principles)

```
ai_ticket_intelligence_system/
│
├── src/                                    # Source code root
│   ├── __init__.py
│   ├── main.py                             # FastAPI app entry point
│   │
│   ├── core/                               # [S] Core configurations (Single responsibility)
│   │   ├── __init__.py
│   │   ├── config.py                       # Environment & settings (Pydantic BaseSettings)
│   │   ├── constants.py                    # Application-wide constants
│   │   ├── exceptions.py                   # Custom exception definitions
│   │   └── logging_config.py               # Centralized logging setup
│   │
│   ├── api/                                # [I] API layer (Interface segregation)
│   │   ├── __init__.py
│   │   ├── dependencies.py                 # FastAPI Depends() factory functions
│   │   ├── middleware.py                   # Custom middleware (audit, auth, etc.)
│   │   │
│   │   ├── routes/                         # API endpoints organized by resource
│   │   │   ├── __init__.py
│   │   │   ├── health.py                   # /health endpoint
│   │   │   ├── tickets.py                  # /api/v1/tickets/*
│   │   │   ├── documents.py                # /api/v1/documents/*
│   │   │   ├── recommendations.py          # /api/v1/recommendations/*
│   │   │   └── audit.py                    # /api/v1/audit/*
│   │   │
│   │   └── schemas/                        # Pydantic request/response models
│   │       ├── __init__.py
│   │       ├── ticket.py                   # TicketCreateRequest, TicketResponse
│   │       ├── document.py                 # DocumentRequest, DocumentResponse
│   │       ├── recommendation.py           # RecommendationResponse
│   │       └── common.py                   # Shared schemas (Pagination, etc.)
│   │
│   ├── domain/                             # [S] Domain layer - Business entities and logic
│   │   ├── __init__.py
│   │   │
│   │   ├── entities/                       # Core business entities
│   │   │   ├── __init__.py
│   │   │   ├── ticket.py                   # Ticket domain entity
│   │   │   ├── document.py                 # Policy document entity
│   │   │   ├── recommendation.py           # Recommendation entity
│   │   │   └── audit_event.py              # Audit event entity
│   │   │
│   │   ├── value_objects/                  # [S] Immutable business values
│   │   │   ├── __init__.py
│   │   │   ├── priority.py                 # Priority enum (Low, Medium, High, Critical)
│   │   │   ├── ticket_status.py            # Status enum (Open, InProgress, etc.)
│   │   │   ├── confidence_score.py         # Confidence value object (0.0-1.0)
│   │   │   └── policy_reference.py         # Policy reference value object
│   │   │
│   │   ├── repositories/                   # [D] Abstract repository interfaces (Dependency Inversion)
│   │   │   ├── __init__.py
│   │   │   ├── ticket_repository.py        # Abstract TicketRepository
│   │   │   ├── document_repository.py      # Abstract DocumentRepository
│   │   │   ├── audit_repository.py         # Abstract AuditRepository
│   │   │   └── vector_repository.py        # Abstract VectorRepository
│   │   │
│   │   └── services/                       # Domain services (orchestration logic)
│   │       ├── __init__.py
│   │       ├── ticket_service.py           # Ticket business logic
│   │       ├── recommendation_service.py   # Recommendation generation logic
│   │       └── policy_service.py           # Policy management logic
│   │
│   ├── application/                        # [S] Application layer - Use cases
│   │   ├── __init__.py
│   │   │
│   │   ├── use_cases/                      # Use case implementations
│   │   │   ├── __init__.py
│   │   │   ├── create_ticket.py            # CreateTicketUseCase
│   │   │   ├── process_ticket.py           # ProcessTicketUseCase (main workflow)
│   │   │   ├── get_recommendations.py      # GetRecommendationsUseCase
│   │   │   ├── index_document.py           # IndexDocumentUseCase
│   │   │   └── sync_notion_tickets.py      # SyncNotionTicketsUseCase
│   │   │
│   │   └── dto/                            # Data Transfer Objects
│   │       ├── __init__.py
│   │       ├── ticket_dto.py               # TicketDTO
│   │       ├── recommendation_dto.py       # RecommendationDTO
│   │       └── audit_dto.py                # AuditDTO
│   │
│   ├── infrastructure/                     # [O][L] Infrastructure implementations (Open/Closed, Liskov)
│   │   ├── __init__.py
│   │   │
│   │   ├── database/                       # Database implementations
│   │   │   ├── __init__.py
│   │   │   ├── connection.py               # Database connection management
│   │   │   │
│   │   │   ├── postgres/                   # PostgreSQL implementation
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py               # SQLAlchemy ORM models
│   │   │   │   ├── ticket_repository_impl.py    # Concrete TicketRepository
│   │   │   │   └── document_repository_impl.py  # Concrete DocumentRepository
│   │   │   │
│   │   │   └── migrations/                 # Alembic migrations
│   │   │       ├── env.py
│   │   │       ├── script.py.mako
│   │   │       └── versions/
│   │   │
│   │   ├── vector_store/                   # [O][L] Vector database abstraction
│   │   │   ├── __init__.py
│   │   │   ├── base.py                     # Abstract VectorStore interface
│   │   │   ├── pgvector_store.py           # pgvector implementation
│   │   │   ├── pinecone_store.py           # Pinecone implementation (alternative)
│   │   │   ├── embeddings.py               # Embedding generation (OpenAI)
│   │   │   └── vector_repository_impl.py   # Concrete VectorRepository
│   │   │
│   │   ├── rag/                            # RAG pipeline components
│   │   │   ├── __init__.py
│   │   │   ├── retriever.py                # Document retrieval logic
│   │   │   ├── reranker.py                 # Result reranking
│   │   │   ├── chunker.py                  # Document chunking strategies
│   │   │   ├── indexer.py                  # Document indexing pipeline
│   │   │   └── context_assembler.py        # Context assembly for LLM
│   │   │
│   │   ├── llm/                            # [O][L] LLM abstraction
│   │   │   ├── __init__.py
│   │   │   ├── base.py                     # Abstract LLM interface
│   │   │   ├── openai_client.py            # OpenAI implementation
│   │   │   ├── anthropic_client.py         # Anthropic implementation (alternative)
│   │   │   └── prompt_templates.py         # Prompt template management
│   │   │
│   │   ├── notion/                         # Notion integration
│   │   │   ├── __init__.py
│   │   │   ├── client.py                   # Notion API client wrapper
│   │   │   ├── sync_service.py             # Bidirectional sync logic
│   │   │   ├── transformer.py              # Notion ↔ Domain transformations
│   │   │   └── webhook_handler.py          # Webhook event handling
│   │   │
│   │   ├── business_rules/                 # Business rules engine
│   │   │   ├── __init__.py
│   │   │   ├── engine.py                   # Rules engine orchestrator
│   │   │   ├── evaluator.py                # Rule evaluation coordinator
│   │   │   │
│   │   │   └── rules/                      # [O][S] Individual rule implementations
│   │   │       ├── __init__.py
│   │   │       ├── base.py                 # Abstract Rule interface
│   │   │       ├── priority_rule.py        # Priority assignment rule
│   │   │       ├── sla_rule.py             # SLA compliance rule
│   │   │       ├── routing_rule.py         # Team routing rule
│   │   │       └── category_rule.py        # Category validation rule
│   │   │
│   │   └── audit/                          # Audit logging system
│   │       ├── __init__.py
│   │       ├── logger.py                   # Audit logger implementation
│   │       ├── audit_repository_impl.py    # MongoDB audit storage
│   │       ├── event_models.py             # Audit event schemas
│   │       └── context.py                  # Audit context manager
│   │
│   └── shared/                             # Shared utilities and helpers
│       ├── __init__.py
│       │
│       ├── logging/                        # Logging utilities
│       │   ├── __init__.py
│       │   └── logger.py                   # Structured logging setup
│       │
│       ├── cache/                          # Caching layer
│       │   ├── __init__.py
│       │   ├── base.py                     # Abstract cache interface
│       │   └── redis_cache.py              # Redis implementation
│       │
│       ├── monitoring/                     # Observability
│       │   ├── __init__.py
│       │   ├── metrics.py                  # Prometheus metrics
│       │   └── tracing.py                  # OpenTelemetry tracing
│       │
│       └── utils/                          # General utilities
│           ├── __init__.py
│           ├── validators.py               # Custom validators
│           ├── date_utils.py               # Date/time utilities
│           └── text_utils.py               # Text processing utilities
│
├── tests/                                  # Test suite
│   ├── __init__.py
│   ├── conftest.py                         # Pytest fixtures
│   │
│   ├── unit/                               # Unit tests (isolated)
│   │   ├── domain/
│   │   │   ├── test_entities.py
│   │   │   ├── test_value_objects.py
│   │   │   └── test_services.py
│   │   ├── application/
│   │   │   └── test_use_cases.py
│   │   └── infrastructure/
│   │       ├── test_rag_pipeline.py
│   │       └── test_business_rules.py
│   │
│   ├── integration/                        # Integration tests
│   │   ├── test_api_endpoints.py
│   │   ├── test_notion_integration.py
│   │   ├── test_database_operations.py
│   │   └── test_end_to_end_workflow.py
│   │
│   └── fixtures/                           # Test data
│       ├── __init__.py
│       ├── sample_tickets.py
│       ├── sample_policies.py
│       └── mock_responses.py
│
├── configs/                                # Configuration files
│   ├── development.yml                     # Development environment
│   ├── staging.yml                         # Staging environment
│   ├── production.yml                      # Production environment
│   └── test.yml                            # Testing environment
│
├── migrations/                             # Database migrations (Alembic)
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_initial_schema.py
│
├── scripts/                                # Utility scripts
│   ├── setup_database.py                   # Database initialization
│   ├── init_vector_store.py                # Vector store setup
│   ├── sync_notion_policies.py             # Sync policies from Notion
│   ├── seed_test_data.py                   # Test data seeding
│   └── run_migrations.py                   # Migration runner
│
├── docker/                                 # Docker configuration
│   ├── Dockerfile                          # Application container
│   ├── docker-compose.yml                  # Multi-container setup
│   ├── docker-compose.dev.yml              # Development overrides
│   └── .dockerignore
│
├── docs/                                   # Documentation
│   ├── api/                                # API documentation
│   │   └── openapi.yml                     # OpenAPI specification
│   ├── architecture/                       # Architecture diagrams
│   │   └── system_design.md
│   └── guides/                             # User guides
│       ├── deployment.md
│       └── configuration.md
│
├── .github/                                # GitHub configuration
│   └── workflows/
│       ├── ci.yml                          # Continuous Integration
│       └── cd.yml                          # Continuous Deployment
│
├── .env.example                            # Environment variables template
├── .gitignore
├── pyproject.toml                          # Poetry dependencies & config
├── requirements.txt                        # Pip requirements (generated)
├── README.md                               # Project overview
├── IMPLEMENTATION_PLAN.md                  # This document
└── LICENSE
```

### SOLID Principles Mapping

#### **S - Single Responsibility Principle**

Each module/class has ONE reason to change:

- **`core/config.py`**: Only changes when configuration requirements change
- **`domain/entities/ticket.py`**: Only changes when ticket business logic changes
- **`infrastructure/postgres/ticket_repository_impl.py`**: Only changes when PostgreSQL implementation details change
- **`api/routes/tickets.py`**: Only changes when API contract changes

#### **O - Open/Closed Principle**

Open for extension, closed for modification:

- **Vector Store**: New vector databases can be added by implementing `VectorStore` interface without modifying existing code
- **LLM Clients**: New LLM providers can be added by implementing `LLMClient` interface
- **Business Rules**: New rules can be added by extending `Rule` base class

```python
# Example: Adding a new rule doesn't modify existing code
class NewComplianceRule(Rule):
    def evaluate(self, context: EvaluationContext) -> RuleResult:
        # New rule logic
        pass
```

#### **L - Liskov Substitution Principle**

Subtypes can replace base types without breaking the system:

- Any `VectorStore` implementation (pgvector, Pinecone, Weaviate) can be swapped
- Any `LLMClient` implementation (OpenAI, Anthropic) can be swapped
- Any `Repository` implementation can be swapped

```python
# Can swap implementations without changing business logic
vector_store: VectorStore = PgVectorStore()  # or PineconeStore()
llm_client: LLMClient = OpenAIClient()       # or AnthropicClient()
```

#### **I - Interface Segregation Principle**

Specific interfaces instead of monolithic ones:

- **Repositories**: Separate `TicketRepository`, `DocumentRepository`, `AuditRepository`
- **API Schemas**: Separate request/response models per endpoint
- **Services**: Focused services (`TicketService`, `RecommendationService`, `PolicyService`)

#### **D - Dependency Inversion Principle**

Depend on abstractions, not concrete implementations:

- **Domain layer** depends on abstract `Repository` interfaces
- **Application layer** depends on abstract `Service` interfaces
- **API layer** receives implementations via dependency injection

```python
# High-level module depends on abstraction
class ProcessTicketUseCase:
    def __init__(
        self,
        ticket_repo: TicketRepository,      # Abstract interface
        rag_pipeline: RAGPipeline,          # Abstract interface
        rules_engine: BusinessRulesEngine,  # Abstract interface
    ):
        self.ticket_repo = ticket_repo
        self.rag_pipeline = rag_pipeline
        self.rules_engine = rules_engine
```

---

## Design Principles & Patterns

### 1. Clean Architecture (Layered Architecture)

```
┌─────────────────────────────────────────┐
│         API Layer (FastAPI)             │  ← User Interface
├─────────────────────────────────────────┤
│      Application Layer (Use Cases)      │  ← Application Business Rules
├─────────────────────────────────────────┤
│      Domain Layer (Entities/Services)   │  ← Enterprise Business Rules
├─────────────────────────────────────────┤
│   Infrastructure Layer (Implementations) │  ← Frameworks & Drivers
└─────────────────────────────────────────┘
```

**Dependency Rule**: Dependencies point inward. Inner layers know nothing about outer layers.

### 2. Repository Pattern

Abstracts data access logic:

```python
# Abstract interface in domain layer
class TicketRepository(ABC):
    @abstractmethod
    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        pass

    @abstractmethod
    async def save(self, ticket: Ticket) -> Ticket:
        pass

# Concrete implementation in infrastructure layer
class PostgresTicketRepository(TicketRepository):
    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        # PostgreSQL-specific implementation
        pass
```

### 3. Dependency Injection

Using FastAPI's dependency injection:

```python
# dependencies.py
def get_ticket_repository() -> TicketRepository:
    db_session = get_db_session()
    return PostgresTicketRepository(db_session)

def get_ticket_service(
    repo: Annotated[TicketRepository, Depends(get_ticket_repository)]
) -> TicketService:
    return TicketService(repo)

# routes/tickets.py
@router.post("/tickets")
async def create_ticket(
    ticket_data: TicketCreateRequest,
    service: Annotated[TicketService, Depends(get_ticket_service)]
):
    return await service.create_ticket(ticket_data)
```

### 4. Strategy Pattern (Business Rules)

Different strategies for rule evaluation:

```python
class Rule(ABC):
    @abstractmethod
    def evaluate(self, context: EvaluationContext) -> RuleResult:
        pass

class PriorityRule(Rule):
    def evaluate(self, context: EvaluationContext) -> RuleResult:
        # Priority-specific logic
        pass

class SLARule(Rule):
    def evaluate(self, context: EvaluationContext) -> RuleResult:
        # SLA-specific logic
        pass
```

### 5. Chain of Responsibility (RAG Pipeline)

Processing stages chained together:

```
Query → Retrieval → Reranking → Context Assembly → LLM Generation
```

### 6. Adapter Pattern (External Integrations)

Adapting external APIs to internal interfaces:

```python
# domain/repositories/ticket_repository.py (interface)
class TicketRepository(ABC):
    pass

# infrastructure/notion/notion_ticket_repository.py (adapter)
class NotionTicketRepository(TicketRepository):
    def __init__(self, notion_client: NotionClient):
        self.notion_client = notion_client

    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        # Adapt Notion API to our interface
        notion_page = await self.notion_client.get_page(ticket_id)
        return self._transform_to_domain(notion_page)
```

### 7. Observer Pattern (Audit Logging)

Events trigger audit log entries:

```python
class AuditEventPublisher:
    def __init__(self):
        self.subscribers = []

    def subscribe(self, subscriber: AuditLogger):
        self.subscribers.append(subscriber)

    async def publish(self, event: AuditEvent):
        for subscriber in self.subscribers:
            await subscriber.log(event)
```

---

## Business Logic Specification

### Core Business Requirements

#### 1. **Advisory System Behavior**

**Rule**: The system MUST NEVER automatically modify user-entered ticket data.

**Implementation**:
- All recommendations are stored as separate properties or comments
- Original ticket fields remain unchanged
- Human reviewer must manually apply suggestions

**Validation**:
```python
class RecommendationService:
    async def apply_recommendation(
        self,
        ticket_id: str,
        recommendation_id: str,
        user_id: str  # Must be human user, not system
    ):
        # Only humans can apply recommendations
        if not self._is_human_user(user_id):
            raise UnauthorizedError("Only human users can apply recommendations")

        # Log the decision
        await self.audit_logger.log_recommendation_applied(
            ticket_id, recommendation_id, user_id
        )
```

#### 2. **Policy-Driven Decision Making**

**Rule**: Every recommendation MUST reference a specific policy document and section.

**Implementation**:
```python
@dataclass
class Recommendation:
    ticket_id: str
    suggested_priority: Optional[Priority]
    suggested_category: Optional[str]
    reason: str
    confidence: ConfidenceScore
    policy_reference: PolicyReference  # REQUIRED
    timestamp: datetime

    def __post_init__(self):
        if not self.policy_reference:
            raise ValueError("Policy reference is required for all recommendations")
```

#### 3. **Explainability**

**Rule**: Every recommendation MUST include a human-readable explanation.

**Implementation**:
```python
class RecommendationGenerator:
    async def generate_recommendation(
        self,
        ticket: Ticket,
        retrieved_policies: List[PolicyChunk],
        rule_results: Dict[str, RuleResult]
    ) -> Recommendation:
        # Generate explanation using LLM
        explanation = await self.llm_client.generate_explanation(
            ticket=ticket,
            policies=retrieved_policies,
            rules=rule_results
        )

        return Recommendation(
            ticket_id=ticket.id,
            reason=explanation,  # Human-readable explanation
            policy_reference=self._extract_policy_reference(retrieved_policies),
            confidence=self._calculate_confidence(retrieved_policies, rule_results)
        )
```

#### 4. **Business Rules Precedence**

**Rule**: Explicit business rules take precedence over LLM suggestions.

**Implementation**:
```python
class TicketProcessor:
    async def process_ticket(self, ticket: Ticket) -> ProcessingResult:
        # 1. Apply business rules first
        rule_results = await self.rules_engine.evaluate(ticket)

        # 2. Get LLM analysis
        llm_analysis = await self.llm_client.analyze_ticket(ticket)

        # 3. Combine results with rule precedence
        final_recommendation = self._merge_results(
            rule_results,      # Higher priority
            llm_analysis,      # Lower priority
            policy_context=await self.rag_pipeline.retrieve(ticket)
        )

        return ProcessingResult(
            ticket=ticket,
            recommendation=final_recommendation,
            rule_results=rule_results,
            llm_analysis=llm_analysis
        )

    def _merge_results(self, rule_results, llm_analysis, policy_context):
        # Rules override LLM suggestions
        recommendation = Recommendation()

        # Priority from rules if available, else from LLM
        recommendation.suggested_priority = (
            rule_results.get('priority') or llm_analysis.priority
        )

        # Always include both perspectives in explanation
        recommendation.reason = f"""
        Business Rule Analysis: {rule_results.get('explanation', 'No explicit rule applied')}

        AI Analysis: {llm_analysis.explanation}

        Policy Context: {policy_context[0].content if policy_context else 'No policy found'}
        """

        return recommendation
```

### Business Rules Specification

#### Rule 1: Priority Assignment Rule

**Name**: `PriorityAssignmentRule`

**Description**: Assigns priority based on keywords and ticket metadata.

**Logic**:
```
IF description contains ["production down", "critical", "urgent", "outage"]
   AND category in ["IT", "Engineering"]
   THEN suggested_priority = "Critical"

ELSE IF description contains ["high priority", "important"]
   AND sla_tier = "Premium"
   THEN suggested_priority = "High"

ELSE IF description contains ["low priority", "nice to have"]
   THEN suggested_priority = "Low"

ELSE
   suggested_priority = current_priority  # Keep user's choice
```

**Implementation**:
```python
class PriorityAssignmentRule(Rule):
    CRITICAL_KEYWORDS = ["production down", "critical", "urgent", "outage", "security breach"]
    HIGH_KEYWORDS = ["high priority", "important", "blocking"]
    LOW_KEYWORDS = ["low priority", "nice to have", "enhancement"]

    def evaluate(self, context: EvaluationContext) -> RuleResult:
        ticket = context.ticket
        description_lower = ticket.description.lower()

        # Critical priority check
        if any(kw in description_lower for kw in self.CRITICAL_KEYWORDS):
            if ticket.category in ["IT", "Engineering", "Security"]:
                context.suggested_changes['priority'] = Priority.CRITICAL
                context.audit_trail.append(
                    f"PriorityAssignmentRule: Set priority to CRITICAL (keywords: {self.CRITICAL_KEYWORDS})"
                )
                return RuleResult.APPLIED

        # High priority check
        elif any(kw in description_lower for kw in self.HIGH_KEYWORDS):
            if ticket.metadata.get('sla_tier') == 'Premium':
                context.suggested_changes['priority'] = Priority.HIGH
                context.audit_trail.append(
                    f"PriorityAssignmentRule: Set priority to HIGH (premium SLA)"
                )
                return RuleResult.APPLIED

        # Low priority check
        elif any(kw in description_lower for kw in self.LOW_KEYWORDS):
            context.suggested_changes['priority'] = Priority.LOW
            context.audit_trail.append(
                f"PriorityAssignmentRule: Set priority to LOW (keywords: {self.LOW_KEYWORDS})"
            )
            return RuleResult.APPLIED

        return RuleResult.NOT_APPLICABLE
```

#### Rule 2: SLA Compliance Rule

**Name**: `SLAComplianceRule`

**Description**: Validates SLA requirements based on priority and customer tier.

**Logic**:
```
SLA_REQUIREMENTS = {
    ("Critical", "Enterprise"): 1 hour,
    ("Critical", "Premium"): 2 hours,
    ("High", "Enterprise"): 4 hours,
    ("High", "Premium"): 8 hours,
    ("Medium", "*"): 24 hours,
    ("Low", "*"): 72 hours
}

IF ticket.priority and customer.tier mapped to requirement
   THEN suggested_sla = requirement
   AND alert_if_current_sla > requirement
```

**Implementation**:
```python
class SLAComplianceRule(Rule):
    SLA_MATRIX = {
        (Priority.CRITICAL, "Enterprise"): timedelta(hours=1),
        (Priority.CRITICAL, "Premium"): timedelta(hours=2),
        (Priority.CRITICAL, "Standard"): timedelta(hours=4),
        (Priority.HIGH, "Enterprise"): timedelta(hours=4),
        (Priority.HIGH, "Premium"): timedelta(hours=8),
        (Priority.HIGH, "Standard"): timedelta(hours=24),
        (Priority.MEDIUM, "*"): timedelta(hours=24),
        (Priority.LOW, "*"): timedelta(hours=72),
    }

    def evaluate(self, context: EvaluationContext) -> RuleResult:
        ticket = context.ticket
        customer_tier = context.metadata.get('customer_tier', 'Standard')

        # Get SLA requirement
        sla_key = (ticket.priority, customer_tier)
        if sla_key not in self.SLA_MATRIX:
            sla_key = (ticket.priority, "*")

        required_sla = self.SLA_MATRIX.get(sla_key)

        if required_sla:
            context.suggested_changes['sla_response_time'] = required_sla

            # Check if current SLA violates requirement
            if ticket.sla_response_time and ticket.sla_response_time > required_sla:
                context.warnings.append(
                    f"SLA violation: Current SLA ({ticket.sla_response_time}) "
                    f"exceeds required SLA ({required_sla})"
                )

            context.audit_trail.append(
                f"SLAComplianceRule: Required SLA = {required_sla} "
                f"(Priority: {ticket.priority}, Tier: {customer_tier})"
            )
            return RuleResult.APPLIED

        return RuleResult.NOT_APPLICABLE
```

#### Rule 3: Routing Rule

**Name**: `TeamRoutingRule`

**Description**: Routes tickets to appropriate teams based on category and keywords.

**Logic**:
```
ROUTING_MAP = {
    "IT": {
        "keywords": ["server", "network", "database"],
        "team": "IT_Infrastructure"
    },
    "Security": {
        "keywords": ["breach", "vulnerability", "phishing"],
        "team": "Security_Team"
    },
    "HR": {
        "keywords": ["payroll", "benefits", "onboarding"],
        "team": "HR_Operations"
    }
}

IF ticket.category in ROUTING_MAP
   OR ticket.description contains ROUTING_MAP[category].keywords
   THEN suggested_team = ROUTING_MAP[category].team
```

**Implementation**:
```python
class TeamRoutingRule(Rule):
    ROUTING_CONFIG = {
        "IT": {
            "keywords": ["server", "network", "database", "vpn", "access"],
            "team": "IT_Infrastructure",
            "escalation_team": "IT_Leadership"
        },
        "Security": {
            "keywords": ["breach", "vulnerability", "phishing", "malware", "incident"],
            "team": "Security_Operations",
            "escalation_team": "CISO_Office"
        },
        "HR": {
            "keywords": ["payroll", "benefits", "onboarding", "termination", "leave"],
            "team": "HR_Operations",
            "escalation_team": "HR_Management"
        },
        "Finance": {
            "keywords": ["invoice", "payment", "expense", "budget"],
            "team": "Finance_Team",
            "escalation_team": "CFO_Office"
        }
    }

    def evaluate(self, context: EvaluationContext) -> RuleResult:
        ticket = context.ticket
        description_lower = ticket.description.lower()

        # Check category-based routing
        if ticket.category in self.ROUTING_CONFIG:
            config = self.ROUTING_CONFIG[ticket.category]

            # Check for escalation keywords
            if ticket.priority == Priority.CRITICAL:
                context.suggested_changes['assigned_team'] = config['escalation_team']
                context.audit_trail.append(
                    f"TeamRoutingRule: Critical ticket routed to escalation team "
                    f"({config['escalation_team']})"
                )
            else:
                context.suggested_changes['assigned_team'] = config['team']
                context.audit_trail.append(
                    f"TeamRoutingRule: Routed to {config['team']} based on category"
                )

            return RuleResult.APPLIED

        # Keyword-based routing (fallback)
        for category, config in self.ROUTING_CONFIG.items():
            if any(kw in description_lower for kw in config['keywords']):
                context.suggested_changes['assigned_team'] = config['team']
                context.suggested_changes['category'] = category
                context.audit_trail.append(
                    f"TeamRoutingRule: Routed to {config['team']} based on keywords "
                    f"(suggested category: {category})"
                )
                return RuleResult.APPLIED

        return RuleResult.NOT_APPLICABLE
```

#### Rule 4: Category Validation Rule

**Name**: `CategoryValidationRule`

**Description**: Validates that ticket category matches content using AI analysis.

**Logic**:
```
expected_category = llm_classify(ticket.description)

IF ticket.category != expected_category
   AND confidence > 0.8
   THEN suggest_category_change(expected_category)
```

**Implementation**:
```python
class CategoryValidationRule(Rule):
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    async def evaluate(self, context: EvaluationContext) -> RuleResult:
        ticket = context.ticket

        # Use LLM to classify ticket
        classification = await self.llm_client.classify_ticket(
            description=ticket.description,
            title=ticket.title
        )

        expected_category = classification['category']
        confidence = classification['confidence']

        # Only suggest if high confidence and mismatch
        if ticket.category != expected_category and confidence > 0.8:
            context.suggested_changes['category'] = expected_category
            context.warnings.append(
                f"Category mismatch: Ticket categorized as '{ticket.category}', "
                f"but content suggests '{expected_category}' (confidence: {confidence:.2%})"
            )
            context.audit_trail.append(
                f"CategoryValidationRule: Suggested category change from "
                f"'{ticket.category}' to '{expected_category}' (AI confidence: {confidence:.2%})"
            )
            return RuleResult.APPLIED

        return RuleResult.NOT_APPLICABLE
```

---

## Confidence Score System

### Overview

The confidence score is a **critical metric** that communicates the system's certainty in its recommendations. Unlike opaque "black box" AI systems, our confidence score has a **clearly defined methodology** that combines multiple signals.

**Key Principle**: Confidence is not just "model confidence" — it's a composite score that reflects rule certainty, policy match strength, and LLM consistency.

### Confidence Score Definition

```
Confidence Score (0.0 - 1.0) represents the system's certainty that a recommendation is:
1. Correct according to policies
2. Supported by evidence
3. Consistent across evaluation layers
```

### Three-Component Confidence Model

The final confidence score combines three distinct components:

```
┌─────────────────────────────────────────────────────────────┐
│              COMPOSITE CONFIDENCE SCORE                      │
│                                                              │
│  Component 1: Rule Confidence (Weight: 1.0 if applied)     │
│  ┌────────────────────────────────────────────────────┐    │
│  │ - Deterministic: 1.0 when rule matches             │    │
│  │ - Deterministic: 0.0 when rule doesn't match       │    │
│  │ - No probability — explicit logic only             │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  Component 2: Policy Match Strength (Weight: 0.7)          │
│  ┌────────────────────────────────────────────────────┐    │
│  │ - Cosine similarity of query vs. policy embedding  │    │
│  │ - Range: 0.0 - 1.0                                 │    │
│  │ - Threshold: 0.85+ = high confidence               │    │
│  │ - Threshold: 0.70-0.84 = medium confidence         │    │
│  │ - Threshold: <0.70 = low confidence                │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
│  Component 3: LLM Consistency Score (Weight: 0.3)          │
│  ┌────────────────────────────────────────────────────┐    │
│  │ - Model's self-reported confidence                 │    │
│  │ - Validated through multiple sampling              │    │
│  │ - Consistency check across re-runs                 │    │
│  └────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Calculation Methodology

#### Scenario 1: Business Rule Applied

When a business rule fires:

```python
final_confidence = 1.0  # Rules are deterministic

confidence_breakdown = {
    "rule_confidence": 1.0,          # Rule matched
    "policy_match_strength": None,   # Not used (rule overrides)
    "llm_consistency": None          # Not used (rule overrides)
}
```

**Rationale**: Business rules are explicit logic. If the rule matches, we have 100% confidence in the output.

#### Scenario 2: High Policy Match + No Rule

When RAG retrieves highly relevant policy but no rule fires:

```python
# Weighted average
final_confidence = (policy_similarity * 0.7) + (llm_confidence * 0.3)

# Example: policy_similarity = 0.92, llm_confidence = 0.85
final_confidence = (0.92 * 0.7) + (0.85 * 0.3)
                 = 0.644 + 0.255
                 = 0.899  # High confidence

confidence_breakdown = {
    "rule_confidence": 0.0,
    "policy_match_strength": 0.92,   # Strong policy match
    "llm_consistency": 0.85           # High LLM confidence
}
```

**Rationale**: Policy match is more reliable than LLM alone (70% weight), but LLM provides semantic understanding (30% weight).

#### Scenario 3: Low Policy Match + LLM Only

When RAG returns weak matches and no rule fires:

```python
# Penalty applied for weak policy support
base_confidence = llm_confidence * 0.6  # 40% penalty

# Example: llm_confidence = 0.88, policy_similarity = 0.65
final_confidence = 0.88 * 0.6 = 0.528  # Medium-low confidence

confidence_breakdown = {
    "rule_confidence": 0.0,
    "policy_match_strength": 0.65,   # Weak policy match
    "llm_consistency": 0.88           # Model confidence
}

# Flag for human review
flags = ["NEEDS_HUMAN_REVIEW", "WEAK_POLICY_SUPPORT"]
```

**Rationale**: Without strong policy backing, we penalize the confidence score to signal uncertainty.

#### Scenario 4: Conflicting Signals

When different layers disagree:

```python
# Example: Rule suggests "High", RAG context suggests "Critical"
if rule_output != rag_suggested_output:
    final_confidence = rule_confidence  # Rule wins precedence
    flags = ["CONFLICTING_SIGNALS"]

    conflict_details = {
        "rule_suggestion": "High",
        "policy_suggestion": "Critical",
        "conflict_resolution": "rule_precedence",
        "human_review_recommended": True
    }
```

### LLM Consistency Score Calculation

The LLM consistency component is **not just raw model probability**. We validate it through multiple techniques:

#### Technique 1: Self-Consistency Sampling

```python
async def calculate_llm_consistency(
    self,
    ticket: Ticket,
    num_samples: int = 3
) -> float:
    """
    Run LLM analysis multiple times and check for consistency.

    High consistency = High confidence
    Low consistency = Low confidence
    """
    responses = []

    for i in range(num_samples):
        response = await self.llm_client.analyze_ticket(
            ticket=ticket,
            temperature=0.3  # Low but not zero
        )
        responses.append(response)

    # Check agreement
    priority_votes = [r.suggested_priority for r in responses]
    most_common = Counter(priority_votes).most_common(1)[0]
    agreement_rate = most_common[1] / num_samples

    # Combine with model's self-reported confidence
    avg_model_confidence = sum(r.confidence for r in responses) / num_samples

    # Final consistency score
    consistency_score = (agreement_rate * 0.6) + (avg_model_confidence * 0.4)

    return consistency_score
```

**Example**:
- 3 runs: ["High", "High", "Critical"]
- Agreement rate: 2/3 = 0.67
- Avg model confidence: 0.85
- Consistency score: (0.67 * 0.6) + (0.85 * 0.4) = 0.742

#### Technique 2: Logit-Based Confidence

```python
async def calculate_logit_confidence(
    self,
    ticket: Ticket,
    response: LLMResponse
) -> float:
    """
    Use logits/probabilities from LLM for confidence.

    Higher logit spread = lower confidence
    """
    # If LLM API provides logprobs
    if hasattr(response, 'logprobs'):
        top_token_prob = response.logprobs[0]  # Probability of top choice
        entropy = self._calculate_entropy(response.logprobs)

        # High probability + low entropy = high confidence
        confidence = top_token_prob * (1 - entropy)
        return confidence

    # Fallback to self-reported confidence
    return response.confidence
```

### Confidence Thresholds & Actions

Different confidence levels trigger different system behaviors:

| Confidence Range | Label | System Action | UI Indicator |
|-----------------|-------|---------------|-------------|
| 0.90 - 1.00 | **Very High** | Auto-suggest with high visibility | Green checkmark |
| 0.75 - 0.89 | **High** | Standard suggestion | Blue info icon |
| 0.60 - 0.74 | **Medium** | Suggest with caveat | Yellow warning |
| 0.40 - 0.59 | **Low** | Flag for review | Orange alert |
| 0.00 - 0.39 | **Very Low** | Suppress or require justification | Red warning |

### Implementation

```python
from dataclasses import dataclass
from typing import Optional
from enum import Enum

class ConfidenceLevel(Enum):
    VERY_HIGH = "very_high"  # 0.90+
    HIGH = "high"            # 0.75-0.89
    MEDIUM = "medium"        # 0.60-0.74
    LOW = "low"              # 0.40-0.59
    VERY_LOW = "very_low"    # <0.40

@dataclass
class ConfidenceBreakdown:
    """Detailed breakdown of confidence calculation."""
    rule_confidence: float
    policy_match_strength: Optional[float]
    llm_consistency: Optional[float]
    final_confidence: float
    level: ConfidenceLevel
    calculation_method: str  # "rule_override", "weighted_average", "llm_only"
    flags: list[str] = None

    def __post_init__(self):
        if self.flags is None:
            self.flags = []

class ConfidenceCalculator:
    """
    Calculates composite confidence scores for recommendations.
    """

    WEIGHTS = {
        "policy_match": 0.7,
        "llm_consistency": 0.3
    }

    THRESHOLDS = {
        "very_high": 0.90,
        "high": 0.75,
        "medium": 0.60,
        "low": 0.40
    }

    def calculate(
        self,
        rule_applied: bool,
        rule_confidence: float,
        policy_similarity: Optional[float],
        llm_confidence: Optional[float]
    ) -> ConfidenceBreakdown:
        """
        Calculate final confidence score with full breakdown.
        """
        flags = []

        # Scenario 1: Business rule applied
        if rule_applied:
            return ConfidenceBreakdown(
                rule_confidence=rule_confidence,
                policy_match_strength=None,
                llm_consistency=None,
                final_confidence=1.0,
                level=ConfidenceLevel.VERY_HIGH,
                calculation_method="rule_override",
                flags=[]
            )

        # Scenario 2: High policy match
        elif policy_similarity and policy_similarity >= 0.85:
            final_confidence = (
                (policy_similarity * self.WEIGHTS["policy_match"]) +
                (llm_confidence * self.WEIGHTS["llm_consistency"])
            )

            return ConfidenceBreakdown(
                rule_confidence=0.0,
                policy_match_strength=policy_similarity,
                llm_consistency=llm_confidence,
                final_confidence=final_confidence,
                level=self._get_level(final_confidence),
                calculation_method="weighted_average",
                flags=[]
            )

        # Scenario 3: Low policy match (LLM only)
        else:
            # Apply penalty
            final_confidence = llm_confidence * 0.6
            flags.append("WEAK_POLICY_SUPPORT")

            if final_confidence < 0.60:
                flags.append("NEEDS_HUMAN_REVIEW")

            return ConfidenceBreakdown(
                rule_confidence=0.0,
                policy_match_strength=policy_similarity or 0.0,
                llm_consistency=llm_confidence,
                final_confidence=final_confidence,
                level=self._get_level(final_confidence),
                calculation_method="llm_only_penalized",
                flags=flags
            )

    def _get_level(self, confidence: float) -> ConfidenceLevel:
        """Determine confidence level from score."""
        if confidence >= self.THRESHOLDS["very_high"]:
            return ConfidenceLevel.VERY_HIGH
        elif confidence >= self.THRESHOLDS["high"]:
            return ConfidenceLevel.HIGH
        elif confidence >= self.THRESHOLDS["medium"]:
            return ConfidenceLevel.MEDIUM
        elif confidence >= self.THRESHOLDS["low"]:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
```

### Confidence Score Transparency

Every recommendation includes complete confidence transparency:

```json
{
  "recommendation": {
    "type": "priority",
    "suggested_value": "Critical",
    "confidence": {
      "final_score": 0.92,
      "level": "very_high",
      "breakdown": {
        "rule_confidence": 0.0,
        "policy_match_strength": 0.95,
        "llm_consistency": 0.82
      },
      "calculation_method": "weighted_average",
      "formula": "(0.95 * 0.7) + (0.82 * 0.3) = 0.92",
      "flags": [],
      "threshold_info": {
        "current_level": "very_high",
        "next_threshold": 1.0,
        "previous_threshold": 0.90
      }
    }
  }
}
```

### Why This Matters

1. **Client Trust**: Clients understand *why* the system is confident or uncertain
2. **Debugging**: Low confidence scores point to specific issues (weak policies, inconsistent LLM, no rules)
3. **Continuous Improvement**: Track confidence scores over time to identify areas needing better policies or rules
4. **Legal/Compliance**: Auditors can verify confidence calculations are transparent and defensible

---

## RAG Pipeline Implementation

### RAG Architecture

```
┌────────────────────────────────────────────────────────────┐
│                    RAG Pipeline                             │
│                                                             │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐     │
│  │   Query     │   │  Retrieval  │   │  Reranking  │     │
│  │ Processing  │→→→│   Stage     │→→→│    Stage    │     │
│  └─────────────┘   └─────────────┘   └─────────────┘     │
│         ↓                  ↓                  ↓            │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐     │
│  │  Embedding  │   │   Vector    │   │  Semantic   │     │
│  │ Generation  │   │   Search    │   │  Scoring    │     │
│  └─────────────┘   └─────────────┘   └─────────────┘     │
│                                               ↓            │
│                                     ┌─────────────┐       │
│                                     │  Context    │       │
│                                     │  Assembly   │       │
│                                     └─────────────┘       │
│                                               ↓            │
│                                     ┌─────────────┐       │
│                                     │     LLM     │       │
│                                     │ Generation  │       │
│                                     └─────────────┘       │
└────────────────────────────────────────────────────────────┘
```

### Component Specifications

#### 1. Document Chunking (`infrastructure/rag/chunker.py`)

**Purpose**: Split policy documents into semantically meaningful chunks for embedding.

**Strategy**: Recursive text splitting with overlap

```python
from typing import List
from dataclasses import dataclass

@dataclass
class DocumentChunk:
    content: str
    metadata: dict
    chunk_id: str
    document_id: str
    chunk_index: int

class DocumentChunker:
    """
    Splits documents into chunks for embedding.

    Uses recursive character splitting with overlap to maintain context.
    """

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 128,
        separators: List[str] = None
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", ". ", " ", ""]

    def chunk_document(self, document: str, metadata: dict) -> List[DocumentChunk]:
        """
        Split document into overlapping chunks.

        Args:
            document: Full document text
            metadata: Document metadata (title, source, etc.)

        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        current_position = 0
        chunk_index = 0

        while current_position < len(document):
            # Extract chunk
            chunk_end = min(current_position + self.chunk_size, len(document))
            chunk_text = document[current_position:chunk_end]

            # Find natural break point
            if chunk_end < len(document):
                for separator in self.separators:
                    last_separator = chunk_text.rfind(separator)
                    if last_separator != -1:
                        chunk_end = current_position + last_separator + len(separator)
                        chunk_text = document[current_position:chunk_end]
                        break

            # Create chunk
            chunk = DocumentChunk(
                content=chunk_text.strip(),
                metadata=metadata,
                chunk_id=f"{metadata['document_id']}_chunk_{chunk_index}",
                document_id=metadata['document_id'],
                chunk_index=chunk_index
            )
            chunks.append(chunk)

            # Move to next chunk with overlap
            current_position = chunk_end - self.chunk_overlap
            chunk_index += 1

        return chunks

    def chunk_with_headers(self, document: str, metadata: dict) -> List[DocumentChunk]:
        """
        Advanced chunking that preserves document structure (headers, sections).

        Better for policy documents with clear structure.
        """
        import re

        # Split by markdown headers
        sections = re.split(r'\n(#{1,6})\s', document)

        chunks = []
        current_section = ""
        current_header = ""
        chunk_index = 0

        for i in range(0, len(sections), 2):
            if i + 1 < len(sections):
                header_level = sections[i + 1]
                section_title = sections[i + 2] if i + 2 < len(sections) else ""

                # Reset on new top-level header
                if header_level == "#":
                    if current_section:
                        chunks.extend(
                            self._split_section(current_section, current_header, metadata, chunk_index)
                        )
                        chunk_index += len(chunks)
                    current_section = section_title
                    current_header = section_title.split('\n')[0]
                else:
                    current_section += f"\n{header_level} {section_title}"

        # Handle last section
        if current_section:
            chunks.extend(
                self._split_section(current_section, current_header, metadata, chunk_index)
            )

        return chunks

    def _split_section(
        self,
        section: str,
        header: str,
        metadata: dict,
        start_index: int
    ) -> List[DocumentChunk]:
        """Split a section into chunks while preserving header context."""
        if len(section) <= self.chunk_size:
            return [DocumentChunk(
                content=section,
                metadata={**metadata, "section_header": header},
                chunk_id=f"{metadata['document_id']}_chunk_{start_index}",
                document_id=metadata['document_id'],
                chunk_index=start_index
            )]

        # Split long section
        sub_chunks = self.chunk_document(section, metadata)

        # Add header context to each chunk
        for chunk in sub_chunks:
            chunk.metadata["section_header"] = header
            chunk.content = f"[Section: {header}]\n{chunk.content}"

        return sub_chunks
```

#### 2. Embedding Generation (`infrastructure/vector_store/embeddings.py`)

**Purpose**: Generate vector embeddings for text chunks.

```python
from typing import List
import numpy as np
from openai import OpenAI

class EmbeddingGenerator:
    """
    Generates vector embeddings using OpenAI's embedding models.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536
    ):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.dimensions = dimensions

    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Input text

        Returns:
            Embedding vector
        """
        response = await self.client.embeddings.create(
            input=text,
            model=self.model
        )
        return response.data[0].embedding

    async def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 100
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.

        Args:
            texts: List of input texts
            batch_size: Number of texts per API call

        Returns:
            List of embedding vectors
        """
        embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]

            response = await self.client.embeddings.create(
                input=batch,
                model=self.model
            )

            batch_embeddings = [item.embedding for item in response.data]
            embeddings.extend(batch_embeddings)

        return embeddings

    def calculate_similarity(
        self,
        embedding1: List[float],
        embedding2: List[float]
    ) -> float:
        """
        Calculate cosine similarity between two embeddings.

        Returns:
            Similarity score (0-1)
        """
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        return dot_product / (norm1 * norm2)
```

#### 3. Vector Store (`infrastructure/vector_store/pgvector_store.py`)

**Purpose**: Store and retrieve embeddings using PostgreSQL with pgvector extension.

```python
from typing import List, Optional
import asyncpg
from pgvector.asyncpg import register_vector

class PgVectorStore:
    """
    PostgreSQL + pgvector implementation for vector storage.
    """

    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.pool: Optional[asyncpg.Pool] = None

    async def initialize(self):
        """Initialize connection pool and create tables."""
        self.pool = await asyncpg.create_pool(self.connection_string)

        async with self.pool.acquire() as conn:
            # Register vector type
            await register_vector(conn)

            # Create tables
            await conn.execute("""
                CREATE EXTENSION IF NOT EXISTS vector;

                CREATE TABLE IF NOT EXISTS document_embeddings (
                    id SERIAL PRIMARY KEY,
                    chunk_id VARCHAR(255) UNIQUE NOT NULL,
                    document_id VARCHAR(255) NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector(1536) NOT NULL,
                    metadata JSONB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_embedding_cosine
                ON document_embeddings
                USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);

                CREATE INDEX IF NOT EXISTS idx_document_id
                ON document_embeddings(document_id);
            """)

    async def insert_embedding(
        self,
        chunk_id: str,
        document_id: str,
        content: str,
        embedding: List[float],
        metadata: dict
    ):
        """Insert a single embedding."""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO document_embeddings
                (chunk_id, document_id, content, embedding, metadata)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (chunk_id)
                DO UPDATE SET
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata,
                    updated_at = CURRENT_TIMESTAMP
            """, chunk_id, document_id, content, embedding, metadata)

    async def insert_embeddings_batch(
        self,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]]
    ):
        """Insert multiple embeddings in batch."""
        async with self.pool.acquire() as conn:
            await conn.executemany("""
                INSERT INTO document_embeddings
                (chunk_id, document_id, content, embedding, metadata)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (chunk_id)
                DO UPDATE SET
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata,
                    updated_at = CURRENT_TIMESTAMP
            """, [
                (
                    chunk.chunk_id,
                    chunk.document_id,
                    chunk.content,
                    embedding,
                    chunk.metadata
                )
                for chunk, embedding in zip(chunks, embeddings)
            ])

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        similarity_threshold: float = 0.7,
        filters: Optional[dict] = None
    ) -> List[dict]:
        """
        Search for similar embeddings.

        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            filters: Optional metadata filters

        Returns:
            List of matching chunks with similarity scores
        """
        async with self.pool.acquire() as conn:
            # Build filter clause
            filter_clause = ""
            filter_params = []

            if filters:
                filter_conditions = []
                param_index = 2  # Start after query_embedding and top_k

                for key, value in filters.items():
                    filter_conditions.append(f"metadata->>'{key}' = ${param_index}")
                    filter_params.append(value)
                    param_index += 1

                if filter_conditions:
                    filter_clause = "AND " + " AND ".join(filter_conditions)

            query = f"""
                SELECT
                    chunk_id,
                    document_id,
                    content,
                    metadata,
                    1 - (embedding <=> $1) AS similarity
                FROM document_embeddings
                WHERE 1 - (embedding <=> $1) > {similarity_threshold}
                {filter_clause}
                ORDER BY embedding <=> $1
                LIMIT $2
            """

            rows = await conn.fetch(query, query_embedding, top_k, *filter_params)

            return [
                {
                    "chunk_id": row["chunk_id"],
                    "document_id": row["document_id"],
                    "content": row["content"],
                    "metadata": row["metadata"],
                    "similarity": float(row["similarity"])
                }
                for row in rows
            ]

    async def delete_document(self, document_id: str):
        """Delete all chunks for a document."""
        async with self.pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM document_embeddings WHERE document_id = $1",
                document_id
            )

    async def close(self):
        """Close connection pool."""
        if self.pool:
            await self.pool.close()
```

#### 4. Retriever (`infrastructure/rag/retriever.py`)

**Purpose**: Orchestrate retrieval process with query processing and filtering.

```python
from typing import List, Optional

class RAGRetriever:
    """
    Orchestrates the retrieval process for RAG pipeline.
    """

    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        vector_store: PgVectorStore,
        chunker: DocumentChunker
    ):
        self.embedding_generator = embedding_generator
        self.vector_store = vector_store
        self.chunker = chunker

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[dict] = None,
        similarity_threshold: float = 0.7
    ) -> List[dict]:
        """
        Retrieve relevant document chunks for a query.

        Args:
            query: Search query (ticket description)
            top_k: Number of results
            filters: Metadata filters (e.g., document_type, category)
            similarity_threshold: Minimum similarity score

        Returns:
            List of relevant chunks with metadata
        """
        # 1. Generate query embedding
        query_embedding = await self.embedding_generator.generate_embedding(query)

        # 2. Search vector store
        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
            filters=filters
        )

        return results

    async def retrieve_with_expansion(
        self,
        query: str,
        top_k: int = 5
    ) -> List[dict]:
        """
        Retrieve with query expansion for better recall.

        Uses LLM to generate alternative phrasings of the query.
        """
        # Generate query variations
        expanded_queries = await self._expand_query(query)

        # Retrieve for each variation
        all_results = []
        for expanded_query in expanded_queries:
            results = await self.retrieve(expanded_query, top_k=top_k)
            all_results.extend(results)

        # Deduplicate and rerank
        unique_results = self._deduplicate_results(all_results)
        return unique_results[:top_k]

    async def _expand_query(self, query: str) -> List[str]:
        """Generate query variations using LLM."""
        # This would use LLM to rephrase query
        # For now, return original query
        return [query]

    def _deduplicate_results(self, results: List[dict]) -> List[dict]:
        """Remove duplicate chunks and average similarity scores."""
        seen_chunks = {}

        for result in results:
            chunk_id = result['chunk_id']
            if chunk_id not in seen_chunks:
                seen_chunks[chunk_id] = result
            else:
                # Average similarity scores
                existing = seen_chunks[chunk_id]
                existing['similarity'] = (
                    existing['similarity'] + result['similarity']
                ) / 2

        # Sort by similarity
        return sorted(
            seen_chunks.values(),
            key=lambda x: x['similarity'],
            reverse=True
        )
```

#### 5. Reranker (`infrastructure/rag/reranker.py`)

**Purpose**: Rerank retrieved results using cross-encoder for better relevance.

```python
from typing import List

class SemanticReranker:
    """
    Reranks retrieval results using semantic similarity.

    Uses cross-encoder models for better ranking than cosine similarity.
    """

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        # In production, you would load a cross-encoder model
        # For now, we'll use a simple scoring function
        self.model_name = model_name

    async def rerank(
        self,
        query: str,
        results: List[dict],
        top_k: int = 5
    ) -> List[dict]:
        """
        Rerank results based on semantic relevance.

        Args:
            query: Original query
            results: Retrieved chunks
            top_k: Number of top results to return

        Returns:
            Reranked results
        """
        # Calculate rerank scores
        scored_results = []

        for result in results:
            # In production, use cross-encoder model
            # For now, combine vector similarity with keyword matching
            rerank_score = self._calculate_rerank_score(
                query,
                result['content'],
                result['similarity']
            )

            result['rerank_score'] = rerank_score
            scored_results.append(result)

        # Sort by rerank score
        scored_results.sort(key=lambda x: x['rerank_score'], reverse=True)

        return scored_results[:top_k]

    def _calculate_rerank_score(
        self,
        query: str,
        content: str,
        similarity: float
    ) -> float:
        """
        Calculate rerank score combining multiple signals.

        Factors:
        - Vector similarity (0.7 weight)
        - Keyword overlap (0.2 weight)
        - Document structure (0.1 weight)
        """
        # Vector similarity component
        similarity_score = similarity * 0.7

        # Keyword overlap component
        query_terms = set(query.lower().split())
        content_terms = set(content.lower().split())
        overlap = len(query_terms & content_terms) / max(len(query_terms), 1)
        keyword_score = overlap * 0.2

        # Structure component (prefer chunks with headers)
        structure_score = 0.1 if '[Section:' in content else 0.05

        return similarity_score + keyword_score + structure_score
```

#### 6. Context Assembler (`infrastructure/rag/context_assembler.py`)

**Purpose**: Assemble retrieved chunks into coherent context for LLM.

```python
class ContextAssembler:
    """
    Assembles retrieved chunks into structured context for LLM.
    """

    def __init__(self, max_context_length: int = 4000):
        self.max_context_length = max_context_length

    def assemble_context(
        self,
        ticket: Ticket,
        retrieved_chunks: List[dict]
    ) -> str:
        """
        Assemble context for LLM prompt.

        Args:
            ticket: The ticket being analyzed
            retrieved_chunks: Relevant policy chunks

        Returns:
            Formatted context string
        """
        context_parts = []

        # Add ticket information
        context_parts.append("# Ticket Information")
        context_parts.append(f"Title: {ticket.title}")
        context_parts.append(f"Description: {ticket.description}")
        context_parts.append(f"Category: {ticket.category}")
        context_parts.append(f"Priority: {ticket.priority}")
        context_parts.append(f"Status: {ticket.status}")
        context_parts.append("")

        # Add relevant policies
        context_parts.append("# Relevant Policies")

        for i, chunk in enumerate(retrieved_chunks, 1):
            # Extract document name and section
            doc_name = chunk['metadata'].get('document_name', 'Unknown')
            section = chunk['metadata'].get('section_header', '')
            similarity = chunk.get('similarity', 0)

            context_parts.append(f"## Policy {i}: {doc_name}")
            if section:
                context_parts.append(f"Section: {section}")
            context_parts.append(f"Relevance: {similarity:.2%}")
            context_parts.append(f"Content:\n{chunk['content']}")
            context_parts.append("")

        # Join and truncate if needed
        full_context = "\n".join(context_parts)

        if len(full_context) > self.max_context_length:
            full_context = full_context[:self.max_context_length] + "\n...[truncated]"

        return full_context

    def create_prompt(
        self,
        ticket: Ticket,
        context: str,
        instruction: str = "default"
    ) -> str:
        """
        Create complete prompt for LLM.

        Args:
            ticket: The ticket
            context: Assembled context
            instruction: Type of analysis requested

        Returns:
            Complete prompt
        """
        instructions = {
            "default": """
You are an AI assistant that analyzes support tickets and provides recommendations
based on company policies. Your task is to:

1. Analyze the ticket description and metadata
2. Compare against the relevant policies provided
3. Identify any discrepancies or policy violations
4. Suggest corrections with clear justification
5. Reference specific policy sections

Guidelines:
- Be specific and cite exact policy references
- Provide clear, actionable recommendations
- Explain your reasoning
- Include confidence level for each suggestion
""",
            "priority_check": """
Analyze if the ticket priority aligns with company policy based on the description.
Suggest changes if needed with policy justification.
""",
            "category_check": """
Verify if the ticket category is correct based on the content.
Suggest recategorization if needed with reasoning.
"""
        }

        prompt = f"""
{instructions.get(instruction, instructions['default'])}

{context}

# Analysis Request
Please analyze this ticket and provide:
1. Priority recommendation (if different from current)
2. Category recommendation (if different from current)
3. SLA recommendation
4. Team routing recommendation
5. Any policy violations or concerns

Format your response as JSON:
{{
    "priority": {{
        "current": "{ticket.priority}",
        "recommended": "...",
        "reason": "...",
        "policy_reference": "...",
        "confidence": 0.0-1.0
    }},
    "category": {{ ... }},
    "sla": {{ ... }},
    "routing": {{ ... }},
    "concerns": [...]
}}
"""

        return prompt
```

### Complete RAG Pipeline Workflow

```python
class RAGPipeline:
    """
    Complete RAG pipeline orchestration.
    """

    def __init__(
        self,
        retriever: RAGRetriever,
        reranker: SemanticReranker,
        context_assembler: ContextAssembler,
        llm_client: LLMClient
    ):
        self.retriever = retriever
        self.reranker = reranker
        self.context_assembler = context_assembler
        self.llm_client = llm_client

    async def process_ticket(
        self,
        ticket: Ticket,
        top_k: int = 5
    ) -> dict:
        """
        Complete RAG pipeline for ticket processing.

        Workflow:
        1. Retrieve relevant policies
        2. Rerank results
        3. Assemble context
        4. Generate LLM response

        Returns:
            Analysis results with recommendations
        """
        # 1. Retrieve relevant policies
        query = f"{ticket.title}\n{ticket.description}"
        retrieved_chunks = await self.retriever.retrieve(
            query=query,
            top_k=top_k * 2,  # Retrieve more for reranking
            filters={"category": ticket.category} if ticket.category else None
        )

        # 2. Rerank for relevance
        reranked_chunks = await self.reranker.rerank(
            query=query,
            results=retrieved_chunks,
            top_k=top_k
        )

        # 3. Assemble context
        context = self.context_assembler.assemble_context(
            ticket=ticket,
            retrieved_chunks=reranked_chunks
        )

        # 4. Create prompt
        prompt = self.context_assembler.create_prompt(
            ticket=ticket,
            context=context
        )

        # 5. Generate LLM response
        llm_response = await self.llm_client.generate(
            prompt=prompt,
            temperature=0.3,  # Lower temperature for more deterministic output
            response_format="json"
        )

        return {
            "ticket_id": ticket.id,
            "retrieved_policies": reranked_chunks,
            "llm_analysis": llm_response,
            "context_used": context
        }
```

---

## Component Implementation Guide

### 1. Core Configuration (`src/core/config.py`)

```python
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "AI Ticket Intelligence"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # API
    API_V1_PREFIX: str = "/api/v1"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # Database
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # MongoDB (Audit Logs)
    MONGO_URI: str
    MONGO_DB_NAME: str = "ticket_audit"

    # Vector Store
    VECTOR_DIMENSION: int = 1536
    VECTOR_SIMILARITY_THRESHOLD: float = 0.7

    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_CHAT_MODEL: str = "gpt-4-turbo-preview"

    # Notion
    NOTION_API_KEY: str
    NOTION_TICKETS_DATABASE_ID: str
    NOTION_POLICIES_DATABASE_ID: Optional[str] = None

    # RAG Settings
    RAG_CHUNK_SIZE: int = 512
    RAG_CHUNK_OVERLAP: int = 128
    RAG_TOP_K: int = 5
    RAG_RERANK_TOP_K: int = 3

    # Business Rules
    RULES_ENGINE_ENABLED: bool = True
    RULES_PRIORITY_OVERRIDE_AI: bool = True

    # Caching
    REDIS_URL: Optional[str] = None
    CACHE_TTL_SECONDS: int = 3600

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

### 2. Main Application (`src/main.py`)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.core.config import settings
from src.api.routes import tickets, documents, recommendations, health
from src.api.middleware import AuditMiddleware
from src.infrastructure.database.connection import init_database
from src.infrastructure.vector_store.pgvector_store import init_vector_store

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.add_middleware(AuditMiddleware)

# Routes
app.include_router(health.router, tags=["Health"])
app.include_router(tickets.router, prefix=f"{settings.API_V1_PREFIX}/tickets", tags=["Tickets"])
app.include_router(documents.router, prefix=f"{settings.API_V1_PREFIX}/documents", tags=["Documents"])
app.include_router(recommendations.router, prefix=f"{settings.API_V1_PREFIX}/recommendations", tags=["Recommendations"])

@app.on_event("startup")
async def startup():
    """Initialize services on startup."""
    await init_database()
    await init_vector_store()

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown."""
    # Close database connections
    pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG
    )
```

### 3. API Route Example (`src/api/routes/tickets.py`)

```python
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Annotated, List
from src.api.schemas.ticket import TicketCreateRequest, TicketResponse
from src.api.dependencies import get_process_ticket_use_case
from src.application.use_cases.process_ticket import ProcessTicketUseCase

router = APIRouter()

@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_and_process_ticket(
    ticket_data: TicketCreateRequest,
    use_case: Annotated[ProcessTicketUseCase, Depends(get_process_ticket_use_case)]
):
    """
    Create a new ticket and process it with AI recommendations.

    Workflow:
    1. Create ticket in database
    2. Analyze with RAG pipeline
    3. Apply business rules
    4. Generate recommendations
    5. Log audit trail
    """
    try:
        result = await use_case.execute(ticket_data)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: str):
    """Get ticket by ID with recommendations."""
    pass

@router.post("/{ticket_id}/process")
async def reprocess_ticket(ticket_id: str):
    """Reprocess existing ticket with AI."""
    pass
```

### 4. Use Case Example (`src/application/use_cases/process_ticket.py`)

```python
from typing import Optional
from src.domain.entities.ticket import Ticket
from src.domain.entities.recommendation import Recommendation
from src.domain.repositories.ticket_repository import TicketRepository
from src.infrastructure.rag.retriever import RAGPipeline
from src.infrastructure.business_rules.engine import BusinessRulesEngine
from src.infrastructure.audit.logger import AuditLogger

class ProcessTicketUseCase:
    """
    Use case: Process ticket with AI recommendations.

    Orchestrates the complete ticket processing workflow.
    """

    def __init__(
        self,
        ticket_repository: TicketRepository,
        rag_pipeline: RAGPipeline,
        rules_engine: BusinessRulesEngine,
        audit_logger: AuditLogger
    ):
        self.ticket_repository = ticket_repository
        self.rag_pipeline = rag_pipeline
        self.rules_engine = rules_engine
        self.audit_logger = audit_logger

    async def execute(self, ticket_data: dict) -> dict:
        """
        Execute ticket processing.

        Steps:
        1. Create ticket entity
        2. Apply business rules
        3. Run RAG analysis
        4. Generate recommendations
        5. Save and audit

        Returns:
            Complete processing result
        """
        # 1. Create ticket
        ticket = await self.ticket_repository.create(ticket_data)

        await self.audit_logger.log_ticket_creation(
            ticket_id=ticket.id,
            ticket_data=ticket_data
        )

        # 2. Apply business rules
        rule_results = await self.rules_engine.evaluate(ticket)

        # 3. Run RAG analysis
        rag_results = await self.rag_pipeline.process_ticket(ticket)

        # 4. Generate recommendations (combining rules + RAG)
        recommendations = self._merge_results(
            ticket=ticket,
            rule_results=rule_results,
            rag_results=rag_results
        )

        # 5. Save recommendations
        for rec in recommendations:
            await self.ticket_repository.add_recommendation(ticket.id, rec)

        # 6. Audit log
        await self.audit_logger.log_ticket_processing(
            ticket_id=ticket.id,
            rules_applied=rule_results,
            recommendations=recommendations,
            ai_model_used=self.rag_pipeline.llm_client.model_name,
            processing_time_ms=0  # Calculate actual time
        )

        return {
            "ticket": ticket,
            "recommendations": recommendations,
            "rule_results": rule_results,
            "rag_analysis": rag_results
        }

    def _merge_results(
        self,
        ticket: Ticket,
        rule_results: dict,
        rag_results: dict
    ) -> List[Recommendation]:
        """Merge business rules and RAG results into recommendations."""
        recommendations = []

        # Priority recommendation
        if rule_results.get('priority'):
            recommendations.append(
                Recommendation(
                    ticket_id=ticket.id,
                    type="priority",
                    current_value=ticket.priority,
                    suggested_value=rule_results['priority'],
                    reason=rule_results.get('priority_reason', ''),
                    confidence=1.0,  # Rules have 100% confidence
                    source="business_rule",
                    policy_reference=None
                )
            )
        elif rag_results['llm_analysis'].get('priority'):
            # Use RAG if no rule matched
            recommendations.append(
                Recommendation(
                    ticket_id=ticket.id,
                    type="priority",
                    current_value=ticket.priority,
                    suggested_value=rag_results['llm_analysis']['priority']['recommended'],
                    reason=rag_results['llm_analysis']['priority']['reason'],
                    confidence=rag_results['llm_analysis']['priority']['confidence'],
                    source="ai_analysis",
                    policy_reference=rag_results['llm_analysis']['priority'].get('policy_reference')
                )
            )

        # Similar logic for category, SLA, routing...

        return recommendations
```

---

## Feedback Loop & Continuous Learning

### Overview

The system isn't just a decision-making tool — it's a **learning system** that improves over time based on human feedback. Every time a user accepts or rejects a recommendation, that decision becomes labeled training data for system improvement.

**Key Principle**: Human decisions are the ground truth. The system learns from them to reduce errors and increase accuracy.

### Feedback Loop Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FEEDBACK LOOP CYCLE                           │
│                                                                  │
│  1. System generates recommendation                             │
│      ↓                                                           │
│  2. Human accepts/rejects/modifies                              │
│      ↓                                                           │
│  3. Decision logged with complete context                       │
│      ↓                                                           │
│  4. Labeled data stored                                         │
│      ↓                                                           │
│  5. Analysis & Learning:                                        │
│     - Identify patterns in rejections                           │
│     - Adjust confidence thresholds                              │
│     - Refine business rules                                     │
│     - Improve prompt engineering                                │
│     - Update policy index                                       │
│      ↓                                                           │
│  6. System improvement deployed                                 │
│      ↓                                                           │
│  [Loop back to step 1 with improved system]                    │
└─────────────────────────────────────────────────────────────────┘
```

### Feedback Collection

#### User Action Types

Every recommendation can have one of these outcomes:

| Action | Description | Learning Value |
|--------|-------------|----------------|
| **Accepted** | User applies recommendation as-is | High positive signal |
| **Modified** | User applies with changes | Medium positive signal + improvement opportunity |
| **Rejected** | User dismisses recommendation | Negative signal (requires analysis) |
| **Ignored** | User doesn't act within 7 days | Low signal (ambiguous) |

#### Feedback Data Model

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class FeedbackAction(Enum):
    ACCEPTED = "accepted"
    MODIFIED = "modified"
    REJECTED = "rejected"
    IGNORED = "ignored"

@dataclass
class RecommendationFeedback:
    """Stores human feedback on a recommendation."""

    feedback_id: str
    ticket_id: str
    recommendation_id: str
    recommendation_type: str  # priority, category, sla, routing

    # Original recommendation
    original_value: str
    suggested_value: str
    confidence_score: float

    # Human decision
    action: FeedbackAction
    final_value: Optional[str]  # What user actually chose (if modified)
    user_id: str
    timestamp: datetime

    # Context at time of recommendation
    context: dict  # Includes: rule_results, policy_matches, llm_analysis

    # Optional user feedback
    rejection_reason: Optional[str] = None
    user_comment: Optional[str] = None

    # Metadata
    processing_time_ms: float = 0
    decision_time_seconds: float = 0  # How long user took to decide
```

#### Implementation

```python
class FeedbackCollector:
    """
    Collects and stores user feedback on recommendations.
    """

    def __init__(
        self,
        feedback_repository: FeedbackRepository,
        audit_logger: AuditLogger
    ):
        self.feedback_repo = feedback_repository
        self.audit = audit_logger

    async def record_feedback(
        self,
        recommendation_id: str,
        action: FeedbackAction,
        final_value: Optional[str],
        user_id: str,
        rejection_reason: Optional[str] = None,
        user_comment: Optional[str] = None
    ):
        """
        Record user feedback on a recommendation.
        """
        # Retrieve original recommendation
        recommendation = await self._get_recommendation(recommendation_id)

        # Create feedback record
        feedback = RecommendationFeedback(
            feedback_id=str(uuid.uuid4()),
            ticket_id=recommendation.ticket_id,
            recommendation_id=recommendation_id,
            recommendation_type=recommendation.type,
            original_value=recommendation.current_value,
            suggested_value=recommendation.suggested_value,
            confidence_score=recommendation.confidence.final_score,
            action=action,
            final_value=final_value,
            user_id=user_id,
            timestamp=datetime.utcnow(),
            context={
                "rule_results": recommendation.rule_results,
                "policy_matches": recommendation.policy_matches,
                "llm_analysis": recommendation.llm_analysis,
                "source_layer": recommendation.source_layer
            },
            rejection_reason=rejection_reason,
            user_comment=user_comment
        )

        # Store feedback
        await self.feedback_repo.save(feedback)

        # Audit log
        await self.audit.log_feedback(
            recommendation_id=recommendation_id,
            action=action.value,
            user_id=user_id
        )

        return feedback
```

### Learning Pipeline

#### Phase 1: Feedback Analysis

**Goal**: Identify patterns in user decisions to understand system weaknesses.

```python
class FeedbackAnalyzer:
    """
    Analyzes feedback data to identify improvement opportunities.
    """

    async def analyze_rejection_patterns(
        self,
        time_period_days: int = 30
    ) -> dict:
        """
        Analyze why recommendations are being rejected.

        Returns insights for system improvement.
        """
        # Get rejected recommendations
        rejections = await self.feedback_repo.get_by_action(
            action=FeedbackAction.REJECTED,
            since=datetime.utcnow() - timedelta(days=time_period_days)
        )

        analysis = {
            "total_rejections": len(rejections),
            "rejection_rate": 0.0,
            "patterns": {},
            "recommendations": []
        }

        # Pattern 1: Low confidence recommendations being rejected
        low_conf_rejections = [
            r for r in rejections
            if r.confidence_score < 0.75
        ]

        if low_conf_rejections:
            analysis["patterns"]["low_confidence"] = {
                "count": len(low_conf_rejections),
                "avg_confidence": sum(r.confidence_score for r in low_conf_rejections) / len(low_conf_rejections),
                "recommendation": "Consider suppressing recommendations below 0.75 confidence"
            }

        # Pattern 2: Specific rule consistently rejected
        rule_rejection_count = {}
        for rejection in rejections:
            source_layer = rejection.context.get("source_layer")
            if source_layer == "business_rule":
                rule_name = rejection.context.get("rule_name")
                rule_rejection_count[rule_name] = rule_rejection_count.get(rule_name, 0) + 1

        if rule_rejection_count:
            problematic_rules = {
                rule: count for rule, count in rule_rejection_count.items()
                if count > 5  # Rejected more than 5 times
            }

            if problematic_rules:
                analysis["patterns"]["problematic_rules"] = {
                    "rules": problematic_rules,
                    "recommendation": f"Review and adjust rules: {list(problematic_rules.keys())}"
                }

        # Pattern 3: Category mismatches
        category_errors = [
            r for r in rejections
            if r.recommendation_type == "category"
        ]

        if len(category_errors) > 10:
            analysis["patterns"]["category_misclassification"] = {
                "count": len(category_errors),
                "recommendation": "Retrain category classification model or add more training examples"
            }

        return analysis

    async def calculate_accuracy_metrics(self) -> dict:
        """
        Calculate system accuracy over time.
        """
        all_feedback = await self.feedback_repo.get_all(
            since=datetime.utcnow() - timedelta(days=30)
        )

        total = len(all_feedback)
        accepted = len([f for f in all_feedback if f.action == FeedbackAction.ACCEPTED])
        modified = len([f for f in all_feedback if f.action == FeedbackAction.MODIFIED])
        rejected = len([f for f in all_feedback if f.action == FeedbackAction.REJECTED])

        return {
            "total_recommendations": total,
            "acceptance_rate": accepted / total if total > 0 else 0,
            "modification_rate": modified / total if total > 0 else 0,
            "rejection_rate": rejected / total if total > 0 else 0,
            "accuracy": (accepted + modified) / total if total > 0 else 0
        }
```

#### Phase 2: Prompt Improvement

**Goal**: Use feedback to refine LLM prompts.

```python
class PromptOptimizer:
    """
    Uses feedback data to improve LLM prompts.
    """

    async def optimize_prompts(
        self,
        feedback_data: List[RecommendationFeedback]
    ):
        """
        Analyze feedback to identify prompt improvements.
        """
        # Group by recommendation type
        priority_feedback = [f for f in feedback_data if f.recommendation_type == "priority"]

        # Identify common errors
        errors = []
        for feedback in priority_feedback:
            if feedback.action == FeedbackAction.REJECTED:
                errors.append({
                    "suggested": feedback.suggested_value,
                    "correct": feedback.original_value,  # User kept original
                    "context": feedback.context
                })

        # Generate few-shot examples from accepted recommendations
        good_examples = [
            f for f in priority_feedback
            if f.action == FeedbackAction.ACCEPTED
            and f.confidence_score > 0.85
        ]

        # Update prompt template with examples
        updated_prompt = self._generate_improved_prompt(
            errors=errors,
            good_examples=good_examples[:5]
        )

        return updated_prompt

    def _generate_improved_prompt(
        self,
        errors: List[dict],
        good_examples: List[RecommendationFeedback]
    ) -> str:
        """Generate improved prompt with few-shot examples."""
        prompt = """
Analyze this support ticket and classify its priority.

IMPORTANT: Learn from these examples where the system was correct:

"""
        # Add few-shot examples
        for example in good_examples:
            prompt += f"""
Example:
Ticket: {example.context['ticket_description']}
Correct Priority: {example.suggested_value}
Reason: {example.context['reasoning']}
"""

        prompt += """

Common mistakes to avoid:
"""
        # Add error patterns
        error_patterns = self._extract_error_patterns(errors)
        for pattern in error_patterns:
            prompt += f"- {pattern}\n"

        return prompt
```

#### Phase 3: Threshold Adjustment

**Goal**: Automatically adjust confidence thresholds based on feedback.

```python
class ThresholdOptimizer:
    """
    Adjusts confidence thresholds based on feedback data.
    """

    def __init__(self, feedback_analyzer: FeedbackAnalyzer):
        self.analyzer = feedback_analyzer

    async def optimize_thresholds(self) -> dict:
        """
        Calculate optimal confidence thresholds.

        Goal: Maximize acceptance rate while minimizing false positives.
        """
        feedback_data = await self.analyzer.get_feedback_with_outcomes()

        # Group by confidence bands
        bands = {
            "0.90-1.00": [],
            "0.75-0.89": [],
            "0.60-0.74": [],
            "0.40-0.59": [],
            "0.00-0.39": []
        }

        for feedback in feedback_data:
            conf = feedback.confidence_score
            if conf >= 0.90:
                band = "0.90-1.00"
            elif conf >= 0.75:
                band = "0.75-0.89"
            elif conf >= 0.60:
                band = "0.60-0.74"
            elif conf >= 0.40:
                band = "0.40-0.59"
            else:
                band = "0.00-0.39"

            bands[band].append(feedback)

        # Calculate acceptance rate per band
        results = {}
        for band, feedbacks in bands.items():
            if feedbacks:
                accepted = len([f for f in feedbacks if f.action in [FeedbackAction.ACCEPTED, FeedbackAction.MODIFIED]])
                acceptance_rate = accepted / len(feedbacks)

                results[band] = {
                    "count": len(feedbacks),
                    "acceptance_rate": acceptance_rate,
                    "should_show": acceptance_rate > 0.60  # Only show if 60%+ accepted
                }

        return results
```

#### Phase 4: Business Rule Refinement

**Goal**: Update business rules based on patterns in human decisions.

```python
class RuleRefiner:
    """
    Proposes business rule updates based on feedback.
    """

    async def suggest_rule_updates(
        self,
        feedback_data: List[RecommendationFeedback]
    ) -> List[dict]:
        """
        Analyze feedback to suggest new rules or rule modifications.
        """
        suggestions = []

        # Pattern: Users consistently override AI for specific conditions
        # Example: All "email" tickets with "production" are upgraded to Critical
        pattern = self._find_consistent_user_patterns(feedback_data)

        if pattern:
            suggestions.append({
                "type": "new_rule",
                "name": "EmailProductionCriticalRule",
                "condition": pattern["condition"],
                "action": pattern["action"],
                "confidence": pattern["consistency"],
                "supporting_cases": len(pattern["examples"])
            })

        return suggestions

    def _find_consistent_user_patterns(
        self,
        feedback_data: List[RecommendationFeedback],
        min_consistency: float = 0.85
    ) -> Optional[dict]:
        """
        Find patterns where users consistently make the same override.
        """
        # Group similar tickets
        patterns = {}

        for feedback in feedback_data:
            if feedback.action in [FeedbackAction.ACCEPTED, FeedbackAction.MODIFIED]:
                # Extract key features
                key = self._extract_pattern_key(feedback)

                if key not in patterns:
                    patterns[key] = []

                patterns[key].append(feedback)

        # Find consistent patterns
        for key, feedbacks in patterns.items():
            if len(feedbacks) >= 5:  # At least 5 examples
                # Check consistency
                actions = [f.final_value or f.suggested_value for f in feedbacks]
                most_common_action = Counter(actions).most_common(1)[0]
                consistency = most_common_action[1] / len(actions)

                if consistency >= min_consistency:
                    return {
                        "condition": key,
                        "action": most_common_action[0],
                        "consistency": consistency,
                        "examples": feedbacks
                    }

        return None
```

### Continuous Improvement Cycle

#### Weekly Analysis

```python
async def weekly_feedback_review():
    """
    Automated weekly feedback analysis and system improvements.
    """
    analyzer = FeedbackAnalyzer()
    prompt_optimizer = PromptOptimizer()
    threshold_optimizer = ThresholdOptimizer(analyzer)
    rule_refiner = RuleRefiner()

    # 1. Analyze rejection patterns
    rejection_analysis = await analyzer.analyze_rejection_patterns(time_period_days=7)

    # 2. Calculate accuracy metrics
    accuracy_metrics = await analyzer.calculate_accuracy_metrics()

    # 3. Optimize prompts if accuracy < 80%
    if accuracy_metrics["accuracy"] < 0.80:
        feedback_data = await get_recent_feedback(days=30)
        new_prompts = await prompt_optimizer.optimize_prompts(feedback_data)
        # Deploy new prompts to staging for testing

    # 4. Adjust thresholds
    threshold_recommendations = await threshold_optimizer.optimize_thresholds()

    # 5. Suggest new rules
    feedback_data = await get_recent_feedback(days=30)
    rule_suggestions = await rule_refiner.suggest_rule_updates(feedback_data)

    # 6. Generate report
    report = {
        "period": "Last 7 days",
        "accuracy_metrics": accuracy_metrics,
        "rejection_analysis": rejection_analysis,
        "threshold_recommendations": threshold_recommendations,
        "proposed_rules": rule_suggestions,
        "action_items": [
            # Auto-generated action items for dev team
        ]
    }

    # Send report to team
    await send_feedback_report(report)
```

### Metrics Dashboard

Track these KPIs over time:

- **Acceptance Rate**: % of recommendations accepted/modified
- **Rejection Rate**: % of recommendations rejected
- **Confidence Calibration**: Are 90% confidence recommendations actually 90% accurate?
- **Time to Decision**: How long users take to accept/reject
- **Coverage**: % of tickets receiving recommendations
- **Business Rule Hit Rate**: % of tickets matched by rules vs. AI-only

---

## Failure Modes & Error Handling

### Overview

Production systems must gracefully handle failures. This section defines **failure modes** and **recovery strategies** for enterprise credibility.

**Key Principle**: The system should degrade gracefully, never silently fail, and always provide actionable error messages.

### Failure Mode 1: RAG Returns No Results

**Scenario**: Vector search finds no relevant policy chunks (similarity < threshold).

**Impact**: No policy context for recommendations.

**Detection**:
```python
if not retrieved_policies or all(p["similarity"] < 0.70 for p in retrieved_policies):
    # No relevant policies found
```

**Recovery Strategy**:

**Option A: Fallback to Business Rules Only**
```python
class RAGPipeline:
    async def retrieve_with_fallback(
        self,
        ticket: Ticket,
        top_k: int = 5
    ) -> PolicyContext:
        """
        Retrieve policies with fallback handling.
        """
        try:
            policies = await self.retriever.retrieve(ticket, top_k)

            if not policies or policies[0]["similarity"] < 0.70:
                # FAILURE MODE: No relevant policies
                logger.warning(
                    f"No relevant policies found for ticket {ticket.id}. "
                    f"Top similarity: {policies[0]['similarity'] if policies else 0}"
                )

                return PolicyContext(
                    retrieved_policies=[],
                    fallback_mode=True,
                    fallback_reason="no_relevant_policies",
                    recommendation="System will rely on business rules only"
                )

            return PolicyContext(retrieved_policies=policies, fallback_mode=False)

        except Exception as e:
            logger.error(f"RAG retrieval failed: {e}")
            return PolicyContext(
                retrieved_policies=[],
                fallback_mode=True,
                fallback_reason="retrieval_error",
                error=str(e)
            )
```

**Option B: Broaden Search Criteria**
```python
# If no results with category filter, try without filter
if not retrieved_policies:
    retrieved_policies = await self.retriever.retrieve(
        ticket,
        top_k,
        filters=None  # Remove category filter
    )
```

**User Communication**:
```json
{
  "recommendation": null,
  "warning": "No matching policies found for this ticket type. Recommendation based on business rules only.",
  "confidence": 0.5,
  "flags": ["NO_POLICY_MATCH", "RULES_ONLY"]
}
```

---

### Failure Mode 2: Conflicting Policies

**Scenario**: Multiple policies suggest different actions.

**Example**:
- IT Policy: "Email outages = High priority"
- General Support Policy: "Email issues = Medium priority"

**Detection**:
```python
if len(set(policy["suggested_priority"] for policy in top_policies)) > 1:
    # Conflicting policies detected
```

**Recovery Strategy**:

**Option A: Use Most Recent Policy**
```python
class PolicyConflictResolver:
    def resolve_conflict(
        self,
        conflicting_policies: List[PolicyChunk]
    ) -> PolicyChunk:
        """
        Resolve policy conflicts by precedence rules.

        Precedence:
        1. Most recent policy (by effective_date)
        2. Higher specificity (category-specific > general)
        3. Highest similarity score
        """
        # Sort by effective date
        sorted_by_date = sorted(
            conflicting_policies,
            key=lambda p: p.metadata.get("effective_date", "1900-01-01"),
            reverse=True
        )

        return sorted_by_date[0]
```

**Option B: Flag for Human Review**
```python
if conflicting_policies:
    return Recommendation(
        type="priority",
        suggested_value=None,  # Can't confidently suggest
        confidence=0.0,
        reason="Multiple conflicting policies found. Manual review required.",
        flags=["POLICY_CONFLICT", "NEEDS_HUMAN_REVIEW"],
        conflict_details={
            "conflicting_policies": [
                {
                    "policy": p["policy_name"],
                    "suggestion": p["suggested_action"],
                    "similarity": p["similarity"]
                }
                for p in conflicting_policies
            ]
        }
    )
```

---

### Failure Mode 3: Low LLM Confidence

**Scenario**: LLM returns low confidence score (<0.50) or inconsistent results.

**Detection**:
```python
if llm_response.confidence < 0.50:
    # Low LLM confidence
```

**Recovery Strategy**:

**Option A: Multi-Sample Consensus**
```python
async def handle_low_confidence(
    self,
    ticket: Ticket,
    initial_response: LLMResponse
) -> LLMResponse:
    """
    If initial LLM response has low confidence, sample multiple times.
    """
    if initial_response.confidence >= 0.50:
        return initial_response

    # Sample 5 times
    responses = [initial_response]
    for _ in range(4):
        response = await self.llm_client.analyze_ticket(ticket, temperature=0.3)
        responses.append(response)

    # Check for consensus
    suggestions = [r.suggested_priority for r in responses]
    most_common = Counter(suggestions).most_common(1)[0]

    if most_common[1] >= 3:  # At least 3/5 agree
        # Consensus reached
        return LLMResponse(
            suggested_priority=most_common[0],
            confidence=most_common[1] / 5,
            reason="Consensus from multiple samples"
        )

    # No consensus
    return LLMResponse(
        suggested_priority=None,
        confidence=0.0,
        flags=["NO_LLM_CONSENSUS", "NEEDS_HUMAN_REVIEW"]
    )
```

---

### Failure Mode 4: Database Connection Error

**Scenario**: Vector database or PostgreSQL unavailable.

**Detection**:
```python
try:
    results = await self.vector_store.search(query_embedding, top_k)
except ConnectionError as e:
    # Database unavailable
```

**Recovery Strategy**:

**Option A: Cache Fallback**
```python
class ResilientRAGPipeline:
    def __init__(self, vector_store, cache):
        self.vector_store = vector_store
        self.cache = cache  # Redis cache

    async def retrieve_with_cache_fallback(
        self,
        ticket: Ticket,
        top_k: int
    ) -> PolicyContext:
        """
        Try cache if vector database is unavailable.
        """
        cache_key = f"rag:{ticket.category}:{hash(ticket.description[:200])}"

        try:
            # Try vector database first
            results = await self.vector_store.search(ticket, top_k)
            # Cache successful result
            await self.cache.set(cache_key, results, ttl=3600)
            return PolicyContext(retrieved_policies=results)

        except ConnectionError:
            logger.error("Vector database unavailable, attempting cache fallback")

            # Try cache
            cached_results = await self.cache.get(cache_key)
            if cached_results:
                return PolicyContext(
                    retrieved_policies=cached_results,
                    fallback_mode=True,
                    fallback_reason="cache_fallback"
                )

            # No cache available
            return PolicyContext(
                retrieved_policies=[],
                fallback_mode=True,
                fallback_reason="database_unavailable",
                error="Vector database unavailable and no cached results"
            )
```

---

### Failure Mode 5: LLM API Rate Limit / Timeout

**Scenario**: OpenAI API rate limit hit or request timeout.

**Detection**:
```python
try:
    response = await self.llm_client.generate(prompt)
except RateLimitError:
    # Rate limit hit
except TimeoutError:
    # Request timed out
```

**Recovery Strategy**:

**Option A: Exponential Backoff + Retry**
```python
async def llm_generate_with_retry(
    self,
    prompt: str,
    max_retries: int = 3
) -> LLMResponse:
    """
    Retry LLM API calls with exponential backoff.
    """
    for attempt in range(max_retries):
        try:
            response = await self.llm_client.generate(prompt, timeout=30)
            return response

        except RateLimitError:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 1s, 2s, 4s
                logger.warning(f"Rate limit hit, waiting {wait_time}s before retry")
                await asyncio.sleep(wait_time)
            else:
                raise

        except TimeoutError:
            if attempt < max_retries - 1:
                logger.warning(f"Request timeout, retry attempt {attempt + 1}")
            else:
                raise
```

**Option B: Fallback to Rules Only**
```python
try:
    llm_analysis = await self.llm_client.analyze_ticket(ticket)
except (RateLimitError, TimeoutError) as e:
    logger.error(f"LLM unavailable: {e}. Falling back to rules-only mode.")

    return ProcessingResult(
        ticket=ticket,
        recommendation=None,
        fallback_mode=True,
        fallback_reason="llm_unavailable",
        message="AI analysis unavailable. Using business rules only."
    )
```

---

### Error Response Format

All errors follow a consistent format:

```json
{
  "success": false,
  "error": {
    "code": "RAG_NO_RESULTS",
    "message": "No relevant policies found for this ticket",
    "severity": "warning",
    "recovery_action": "System will rely on business rules only",
    "fallback_mode": true,
    "user_action_required": false,
    "support_info": {
      "trace_id": "abc-123-def",
      "timestamp": "2025-12-30T10:00:00Z",
      "component": "RAGPipeline"
    }
  },
  "partial_result": {
    "recommendations": []  # May include partial results
  }
}
```

### Monitoring & Alerting

Set up alerts for these failure conditions:

| Failure Mode | Alert Threshold | Severity | Action |
|--------------|-----------------|----------|--------|
| RAG No Results | >10% of requests | Medium | Review policy coverage |
| Policy Conflicts | >5 conflicts/day | Medium | Review policy docs |
| Low LLM Confidence | >20% of requests | Medium | Review prompts |
| Database Errors | Any occurrence | Critical | Page on-call engineer |
| LLM API Errors | >5 consecutive failures | Critical | Switch to fallback mode |

---

## Data Models & Schemas

### Domain Entities

#### `src/domain/entities/ticket.py`

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from src.domain.value_objects.priority import Priority
from src.domain.value_objects.ticket_status import TicketStatus

@dataclass
class Ticket:
    """Ticket domain entity."""

    id: str
    title: str
    description: str
    category: str
    priority: Priority
    status: TicketStatus
    created_by: str
    created_at: datetime
    updated_at: datetime

    # Optional fields
    sla_response_time: Optional[int] = None  # In hours
    assigned_team: Optional[str] = None
    assigned_to: Optional[str] = None
    metadata: dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
```

#### `src/domain/entities/recommendation.py`

```python
@dataclass
class Recommendation:
    """Recommendation entity."""

    id: str
    ticket_id: str
    type: str  # priority, category, sla, routing
    current_value: any
    suggested_value: any
    reason: str
    confidence: float  # 0.0-1.0
    source: str  # business_rule, ai_analysis
    policy_reference: Optional[str]
    created_at: datetime
    applied: bool = False
    applied_by: Optional[str] = None
    applied_at: Optional[datetime] = None
```

### API Schemas

#### `src/api/schemas/ticket.py`

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class TicketCreateRequest(BaseModel):
    """Request schema for creating a ticket."""

    title: str = Field(..., min_length=1, max_length=500)
    description: str = Field(..., min_length=1)
    category: str
    priority: str = Field(..., pattern="^(Low|Medium|High|Critical)$")
    created_by: str

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Production server down",
                "description": "Main application server is not responding",
                "category": "IT",
                "priority": "High",
                "created_by": "user@example.com"
            }
        }

class RecommendationResponse(BaseModel):
    """Response schema for recommendation."""

    type: str
    current_value: str
    suggested_value: str
    reason: str
    confidence: float
    policy_reference: Optional[str]

class TicketResponse(BaseModel):
    """Response schema for ticket with recommendations."""

    id: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    created_at: datetime
    recommendations: list[RecommendationResponse] = []
```

---

## API Specification

### Endpoints

#### **POST /api/v1/tickets**
Create and process a new ticket.

**Request**:
```json
{
  "title": "Email system not working",
  "description": "Users cannot send emails since morning",
  "category": "IT",
  "priority": "Medium",
  "created_by": "john.doe@company.com"
}
```

**Response**:
```json
{
  "id": "ticket_123",
  "title": "Email system not working",
  "description": "Users cannot send emails since morning",
  "category": "IT",
  "priority": "Medium",
  "status": "Open",
  "created_at": "2025-12-30T10:00:00Z",
  "recommendations": [
    {
      "type": "priority",
      "current_value": "Medium",
      "suggested_value": "High",
      "reason": "According to IT Policy section 4.2, email system outages affecting multiple users should be prioritized as High.",
      "confidence": 0.95,
      "policy_reference": "IT_Policy.pdf#section4.2"
    },
    {
      "type": "routing",
      "current_value": null,
      "suggested_value": "IT_Infrastructure",
      "reason": "Email infrastructure issues are handled by IT Infrastructure team per Support Guidelines.",
      "confidence": 1.0,
      "policy_reference": "Support_Guidelines.pdf#section2.1"
    }
  ]
}
```

#### **GET /api/v1/tickets/{ticket_id}**
Get ticket details with recommendations.

#### **POST /api/v1/tickets/{ticket_id}/process**
Reprocess existing ticket.

#### **POST /api/v1/documents/index**
Index a new policy document.

**Request**:
```json
{
  "document_name": "IT_Policy_2025.pdf",
  "content": "...",
  "metadata": {
    "category": "IT",
    "version": "2.0",
    "effective_date": "2025-01-01"
  }
}
```

#### **GET /api/v1/audit/{ticket_id}**
Get complete audit trail for a ticket.

---

## Deployment & Infrastructure

### Docker Compose Setup

```yaml
# docker/docker-compose.yml
version: '3.8'

services:
  api:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
    env_file:
      - ../.env
    depends_on:
      - postgres
      - mongodb
      - redis

  postgres:
    image: ankane/pgvector:latest
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  mongodb:
    image: mongo:7
    environment:
      MONGO_INITDB_ROOT_USERNAME: ${MONGO_USER}
      MONGO_INITDB_ROOT_PASSWORD: ${MONGO_PASSWORD}
    volumes:
      - mongo_data:/data/db
    ports:
      - "27017:27017"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  mongo_data:
  redis_data:
```

---

## Testing Strategy

### Unit Tests

```python
# tests/unit/domain/test_value_objects.py
def test_priority_validation():
    assert Priority.from_string("High") == Priority.HIGH

    with pytest.raises(ValueError):
        Priority.from_string("Invalid")

# tests/unit/infrastructure/test_business_rules.py
@pytest.mark.asyncio
async def test_priority_assignment_rule():
    rule = PriorityAssignmentRule()

    ticket = Ticket(
        id="test_1",
        title="Test",
        description="Production server is down and critical",
        category="IT",
        priority=Priority.LOW,
        ...
    )

    context = EvaluationContext(ticket=ticket, metadata={}, audit_trail=[])
    result = rule.evaluate(context)

    assert result == RuleResult.APPLIED
    assert context.suggested_changes['priority'] == Priority.CRITICAL
```

### Integration Tests

```python
# tests/integration/test_rag_pipeline.py
@pytest.mark.asyncio
async def test_complete_rag_pipeline():
    # Setup
    rag_pipeline = setup_rag_pipeline()

    # Create test ticket
    ticket = create_test_ticket()

    # Process
    result = await rag_pipeline.process_ticket(ticket)

    # Assert
    assert result['retrieved_policies']
    assert result['llm_analysis']
    assert 'priority' in result['llm_analysis']
```

---

## Development Roadmap

### Phase 1: Foundation (Weeks 1-2)
1. Project setup and folder structure
2. Core configuration and dependencies
3. Database schema design and migrations
4. Basic FastAPI application with health check

### Phase 2: Domain Layer (Weeks 3-4)
1. Define entities and value objects
2. Create repository interfaces
3. Implement domain services
4. Write unit tests for domain logic

### Phase 3: Infrastructure - Data (Weeks 5-6)
1. PostgreSQL repository implementations
2. pgvector setup and vector store
3. MongoDB audit repository
4. Database integration tests

### Phase 4: RAG Pipeline (Weeks 7-9)
1. Document chunking implementation
2. Embedding generation
3. Vector search and retrieval
4. Reranking and context assembly
5. LLM client integration
6. RAG pipeline orchestration

### Phase 5: Business Rules Engine (Weeks 10-11)
1. Rules engine architecture
2. Implement core business rules (Priority, SLA, Routing, Category)
3. Rule evaluation coordinator
4. Rules integration tests

### Phase 6: Notion Integration (Weeks 12-13)
1. Notion API client
2. Bidirectional sync service
3. Webhook handling
4. Data transformation layer

### Phase 7: API Layer (Weeks 14-15)
1. API routes implementation
2. Request/response schemas
3. Dependency injection setup
4. API integration tests
5. OpenAPI documentation

### Phase 8: Use Cases (Weeks 16-17)
1. ProcessTicketUseCase
2. IndexDocumentUseCase
3. GetRecommendationsUseCase
4. SyncNotionTicketsUseCase
5. End-to-end workflow tests

### Phase 9: Audit & Monitoring (Week 18)
1. Audit logging system
2. Metrics collection
3. Error tracking
4. Performance monitoring

### Phase 10: Deployment (Week 19)
1. Docker containerization
2. Docker Compose setup
3. CI/CD pipeline (GitHub Actions)
4. Environment configuration

### Phase 11: Documentation & Polish (Week 20)
1. API documentation
2. Deployment guide
3. Configuration guide
4. Code cleanup and refactoring

### Phase 12: Testing & Launch (Week 21-22)
1. Comprehensive testing
2. Performance optimization
3. Security audit
4. Production deployment

---

## Summary

This implementation plan provides a complete blueprint for building the AI Ticket Intelligence System with:

- **SOLID-compliant architecture** with clear separation of concerns
- **Production-ready RAG pipeline** with retrieval, reranking, and context assembly
- **Explicit business rules engine** that takes precedence over AI suggestions
- **Comprehensive audit logging** for compliance and traceability
- **Clean, maintainable codebase** following best practices
- **Complete testing strategy** covering unit, integration, and end-to-end tests

The system is designed to be:
- **Advisory**: Never overwrites user data
- **Explainable**: Every recommendation includes policy references
- **Auditable**: Complete traceability of all actions
- **Extensible**: Easy to add new rules, integrations, or LLM providers
- **Scalable**: Architecture supports growth and increased load

---

**Next Steps**:
1. Review and approve this implementation plan
2. Set up development environment
3. Begin Phase 1: Foundation
4. Iterate based on feedback and requirements

---

*End of Implementation Plan*
