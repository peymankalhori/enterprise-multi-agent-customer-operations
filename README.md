# Enterprise Multi-Agent AI Customer Operations Platform

A multi-agent AI platform for intelligent customer support operations, combining database investigation, Retrieval-Augmented Generation (RAG), workflow orchestration, and Human-in-the-Loop approval.

## Overview

The platform processes customer requests through specialized AI agents.

It combines operational customer data with internal knowledge retrieval to generate grounded responses and route sensitive requests through an approval workflow.

The system is designed with explicit separation between information retrieval, decision support, and sensitive operational actions.

## Architecture

The application uses a layered architecture:

- **API Layer:** FastAPI REST endpoints.
- **Orchestration Layer:** LangGraph workflow management.
- **Agent Layer:** Manager, Investigation, and Knowledge agents.
- **LLM Layer:** Cloudflare Workers AI.
- **Operational Database:** PostgreSQL.
- **Vector Database:** ChromaDB.
- **Infrastructure:** Docker and Docker Compose.

## Agents

### Manager Agent

Coordinates the workflow, reviews agent outputs, and synthesizes the final response.

### Investigation Agent

Retrieves customer-related operational information from PostgreSQL using controlled tools.

Available tools:

- `lookup_customer`
- `lookup_orders`
- `lookup_payments`
- `lookup_tickets`

### Knowledge Agent

Uses Retrieval-Augmented Generation to retrieve relevant policy documents from ChromaDB.

## Workflow

The current LangGraph workflow:

1. Manager planning
2. Parallel Investigation and Knowledge execution
3. Manager review
4. Response synthesis
5. Human approval gate
6. Workflow completion or suspension

The initial execution plan is currently predefined.

## Human-in-the-Loop

Sensitive requests can trigger an approval workflow.

The system supports:

- Approval request creation
- Workflow interruption
- Persistent checkpointing
- Operator approval and rejection
- Workflow resumption
- Idempotent decision handling
- Conflicting decision protection

**Important:** Financial execution is disabled. Approval does not trigger a real refund or payment operation.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| API | FastAPI |
| Validation | Pydantic |
| ORM | SQLAlchemy 2 |
| Database | PostgreSQL 17 |
| Migrations | Alembic |
| Orchestration | LangGraph |
| Vector Database | ChromaDB |
| LLM | Cloudflare GLM-4.7-Flash |
| Embeddings | Cloudflare BGE-M3 |
| Containerization | Docker Compose |

## Project Structure

```text
multi agent/
├── app/
│   ├── agents/
│   ├── graph/
│   ├── api/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   ├── providers/
│   └── ...
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── engineering/
│   ├── security/
│   ├── reports/
│   └── demo/
├── knowledge_base/
│   └── policies/
├── scripts/
├── scripts/  # Validation and test scripts
├── Dockerfile
├── compose.yaml
├── alembic.ini
└── README.md
