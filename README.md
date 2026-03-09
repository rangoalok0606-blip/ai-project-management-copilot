# AI Project Management Copilot

An AI-powered Project Management Copilot that helps project managers plan, monitor, and make better decisions across the full lifecycle.

## What this implementation includes

This repository now contains a functional reference architecture and working backend pipeline for:

- **Project data ingestion & NLP extraction** from charter/scope/requirements/emails/transcripts.
- **Scope management automation**:
  - Structured scope statement generation.
  - Work Breakdown Structure (WBS) generation.
  - Scope change signal detection from communications.
- **Risk management intelligence**:
  - Multi-category risk identification (technical, schedule, financial, resource, stakeholder, compliance, external).
  - Risk scoring (probability, impact, severity) and priority ranking.
  - Mitigation suggestion templates.
- **Communication & stakeholder monitoring**:
  - Communication signal alerts (escalations, scope changes).
  - Stakeholder sentiment and engagement insight generation.
- **Knowledge management foundation**:
  - In-memory vector-like store abstraction for semantic retrieval prototypes.
- **Decision support / adaptive recommendations**:
  - Recommendation engine with reinforcement-learning-inspired feedback memory.
- **Monitoring & alerting**:
  - High-risk and communication-triggered alert generation.
- **API orchestration**:
  - End-to-end `/analyze` endpoint producing project artifacts in one call.

---

## Architecture

```text
Data Sources (PDF, DOCX, XLSX, Email, Notes, Reports)
        |
        v
[Ingestion + NLP Extraction]
        |
        +--> [Scope Planning Engine] ----> Scope Statement + WBS
        |
        +--> [Risk Engine] -------------> Risk Register + Ranking
        |
        +--> [Communication Intelligence] -> Signals + Sentiment
        |
        +--> [Recommendation Engine] ----> Decision Advice
        |
        +--> [Monitoring] --------------> Alerts / Early Warnings
        |
        +--> [Knowledge Store] ---------> Lessons Learned Retrieval
```

### Module map

- `src/copilot/ingestion.py` – extraction of structured project entities.
- `src/copilot/scope_engine.py` – scope statement and WBS generation.
- `src/copilot/risk_engine.py` – risk identification and risk register scoring.
- `src/copilot/communication.py` – communication signal and stakeholder sentiment analysis.
- `src/copilot/recommendation.py` – adaptive recommendation generation.
- `src/copilot/knowledge.py` – vector-store style knowledge lookup primitive.
- `src/copilot/monitoring.py` – proactive alert generation.
- `src/copilot/main.py` – core orchestration pipeline.
- `src/copilot/api.py` – FastAPI service layer and request models.

---

## API

### Health check

```bash
GET /health
```

### Analyze project

```bash
POST /analyze?project_id=P1&project_name=Payments%20Modernization
```

Body: list of `IngestedDocument` objects.

Response: `ProjectState` containing:

- Extracted objectives, deliverables, milestones, constraints, assumptions, stakeholders, dependencies.
- Scope statement.
- WBS hierarchy.
- Ranked risk register.
- Communication signals.
- Stakeholder sentiment insights.
- Decision recommendations.
- Consolidated alerts.

---

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
pip install -e .[api]
uvicorn copilot.api:app --reload
```

---

## How this maps to requested capabilities

- **Scope Management**: automated scope statement + WBS + change signal detection.
- **Risk Management**: automatic risk discovery, categorization, scoring, and prioritization.
- **Communication Management**: NLP-style pattern scanning for escalation and scope-change signals.
- **Knowledge Management**: retrievable repository abstraction for lessons learned and historical context.
- **Decision Support**: risk-adjusted recommendations with adaptive scoring memory.
- **Stakeholder Monitoring**: sentiment and engagement inference from communication streams.

---

## Next enhancements (production hardening)

1. Replace rule-based NLP with model-based extraction (spaCy/transformer pipelines).
2. Add real parsers for PDF, DOCX, XLSX, and email containers.
3. Integrate persistent vector DB (pgvector, Pinecone, Weaviate, Milvus).
4. Add RL loop using explicit reward from project KPIs and manager feedback.
5. Build web dashboards (risk heatmaps, scope changes, stakeholder trend charts).
6. Add auth, multi-tenancy, audit logging, and governance controls.
