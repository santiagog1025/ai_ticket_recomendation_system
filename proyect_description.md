# AI Ticket Intelligence – Advisory System (Notion-based)

## Overview
**AI Ticket Intelligence** is a decision-support system that analyzes internal tickets created in Notion and **suggests improvements based on company policies**, without automatically modifying user-entered data.

The system combines **Generative AI, Retrieval-Augmented Generation (RAG), and explicit business rules** to help teams **prioritize correctly, comply with SLAs, and reduce human error**, while keeping final decisions under human control.

This is not a chatbot.  
It is an **operational governance copilot**.

---

## Problem Statement
In many organizations:
- Users are not fully aware of internal policies
- Tickets are created with incorrect priorities
- SLAs are missed due to misclassification
- Decisions rely heavily on senior staff
- There is little traceability explaining why a decision was made

This results in:
- Rework and delays
- Operational risk
- Lack of standardization
- Loss of productivity

---

## Solution
The system **reviews and validates** user-created tickets and:

- Detects inconsistencies between ticket content and internal policies
- Suggests changes to priority, category, or SLA
- Justifies each suggestion by referencing the relevant policy
- Logs auditable evidence
- Returns the final decision to a human reviewer

---

## Functional Flow

### 1. Ticket Creation (Notion)
A user creates a ticket in a Notion database with fields such as:
- Title
- Description
- Category
- Priority
- Status

All fields are filled manually by the user.

---

### 2. Event Ingestion
The system detects new or updated tickets via:
- Scheduled polling (fully free)
- Or a manual “Process with AI” action

---

### 3. Semantic Analysis
The AI analyzes:
- Free-text description
- User-selected metadata
- Operational context

Example:
> The user sets priority to “Low” but describes a production outage.

---

### 4. Knowledge Retrieval (RAG)
The system queries indexed internal policies, such as:
- IT Incident Policy
- HR SLA Policy
- Internal Support Guidelines

The RAG layer returns:
- Relevant rule
- Policy excerpt
- Exact reference (document and section)

---

### 5. Business Logic Engine
Outputs from the AI model are combined with explicit rules.

Example logic:
´´´json
IF ticket_category == "IT"
AND description indicates "production outage"
AND policy_requires_high_priority == true
THEN suggest_priority = "High"
```


This ensures decisions are not based solely on the LLM.


### 6. Recommendation Generation

The system produces a structured recommendation:

```json
{
  "suggested_priority": "High",
  "reason": "According to IT Policy section 3.2, production incidents must be high priority.",
  "confidence": 0.92,
  "policy_reference": "IT_Policy.pdf#section3.2"
}
```


### 7. User Feedback (Notion)

Recommendations are added to the ticket as:

Automated comments

Optional properties (e.g. AI Suggested Priority, Confidence)

No fields are overwritten.
The human remains the decision-maker.

### 8. Audit and Traceability

The system stores:

Original ticket data

AI recommendation

Applied policy reference

Confidence score

Timestamp

This enables compliance review and continuous improvement.

### High-Level Architecture

Notion (Tickets Database)
        ↓
FastAPI (Event Handler)
        ↓
Semantic Analysis
        ↓
RAG (Policies Vector Database)
        ↓
Business Rules Engine
        ↓
Recommendation Generator
        ↓
Notion Comment + Audit Log

## Business Logic Summary

- The AI never makes final decisions  
- Business rules take precedence over model output  
- RAG provides policy-level context  
- All recommendations are explainable  
- The system is advisory by design  

---

## Tech Stack

### Backend
- Python  
- FastAPI  
- LangChain (RAG orchestration)  
- PostgreSQL + pgvector (knowledge base)  
- MongoDB (audit logs)  

### Integrations
- Notion API (ticket management)  
- LLM API (OpenAI-compatible)  

### Infrastructure
- Docker  
- GitHub Actions (CI/CD)  
- Environment-based configuration  

---

## Security and Privacy
- No unnecessary sensitive data storage  
- Policies and documents can be anonymized  
- Processes only internal client data  
- No interaction with critical external systems  

---

## Key Benefits
- Reduced human error  
- Improved policy compliance  
- Standardized decision-making  
- Lower dependency on senior staff  
- Full auditability and transparency  

---

## Target Use Cases
- IT support teams  
- Human Resources  
- Internal operations  
- Corporate support functions  

---

## Freelance Project Value

This project demonstrates:
- Production-grade applied AI  
- Correct use of RAG  
- Real business logic integration  
- Enterprise-friendly design  
- Product-oriented thinking  

**Estimated market value:** USD 800 – 1,500  
